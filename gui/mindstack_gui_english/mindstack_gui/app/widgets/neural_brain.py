"""Procedural animated 'Working Brain' neural network renderer and app backdrop."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ..state import AppState
from ..theme import current_palette, is_dark_theme

# 14 anatomically balanced normalized nodes inside the right hemisphere (mirrored for left).
_RIGHT_NODES: tuple[tuple[float, float], ...] = (
    (0.24, -0.74),  # 0  prefrontal medial
    (0.55, -0.68),  # 1  frontal superior
    (0.76, -0.44),  # 2  frontal lateral
    (0.32, -0.42),  # 3  frontal inner
    (0.54, -0.22),  # 4  motor cortex
    (0.84, -0.06),  # 5  parietal outer
    (0.28, -0.08),  # 6  cingulate upper
    (0.62,  0.14),  # 7  parietal center
    (0.88,  0.28),  # 8  temporal outer
    (0.36,  0.24),  # 9  thalamus / deep core
    (0.66,  0.48),  # 10 temporal lower
    (0.26,  0.54),  # 11 limbic lower
    (0.48,  0.74),  # 12 occipital outer
    (0.18,  0.76),  # 13 occipital medial
)

_HEMI_EDGES: tuple[tuple[int, int], ...] = (
    (0, 1), (1, 2), (0, 3), (1, 3), (2, 4),
    (3, 4), (2, 5), (4, 5), (3, 6), (4, 6),
    (4, 7), (5, 7), (5, 8), (6, 9), (7, 9),
    (7, 8), (7, 10), (8, 10), (9, 10), (9, 11),
    (10, 12), (11, 12), (11, 13), (12, 13),
)

# Corpus-callosum bridges connecting left <-> right hemispheres (index into _RIGHT_NODES)
_CALLOSUM_BRIDGES: tuple[int, ...] = (0, 3, 6, 9, 13)


def _hemisphere_path(cx: float, cy: float, rx: float, ry: float, side: float) -> QPainterPath:
    """Build one smooth anatomical cerebral hemisphere path (side = +1 right, -1 left)."""
    def pt(nx: float, ny: float) -> QPointF:
        return QPointF(cx + side * nx * rx, cy + ny * ry)

    path = QPainterPath()
    path.moveTo(pt(0.055, -0.80))
    # Frontal lobe top arch
    path.cubicTo(pt(0.18, -0.98), pt(0.56, -0.97), pt(0.76, -0.76))
    # Lateral frontal -> parietal bulge
    path.cubicTo(pt(0.94, -0.56), pt(0.99, -0.26), pt(0.96, -0.02))
    # Temporal lobe curve
    path.cubicTo(pt(1.03, 0.22), pt(0.98, 0.52), pt(0.78, 0.72))
    # Occipital base -> cerebellum notch
    path.cubicTo(pt(0.64, 0.90), pt(0.36, 0.96), pt(0.12, 0.84))
    # Medial longitudinal fissure back up
    path.cubicTo(pt(0.05, 0.72), pt(0.045, -0.10), pt(0.055, -0.80))
    path.closeSubpath()
    return path


def _cortical_folds(cx: float, cy: float, rx: float, ry: float, side: float) -> list[QPainterPath]:
    """Return subtle sulci/gyri fold curves inside one hemisphere."""
    def pt(nx: float, ny: float) -> QPointF:
        return QPointF(cx + side * nx * rx, cy + ny * ry)

    specs = (
        ((0.20, -0.68), (0.44, -0.76), (0.64, -0.58), (0.72, -0.34)),
        ((0.18, -0.26), (0.42, -0.36), (0.68, -0.24), (0.82, -0.04)),
        ((0.22,  0.10), (0.48,  0.02), (0.74,  0.16), (0.84,  0.38)),
        ((0.18,  0.46), (0.40,  0.40), (0.58,  0.56), (0.52,  0.76)),
    )
    folds: list[QPainterPath] = []
    for p0, p1, p2, p3 in specs:
        fp = QPainterPath()
        fp.moveTo(pt(*p0))
        fp.cubicTo(pt(*p1), pt(*p2), pt(*p3))
        folds.append(fp)
    return folds


def draw_neural_brain(
    p: QPainter,
    center: QPointF,
    rx: float,
    ry: float,
    phase: float,
    activity: float,
    primary: QColor,
    secondary: QColor,
    spark: QColor,
    dark: bool,
    opacity: float = 1.0,
    draw_outline: bool = True,
) -> None:
    """Draw a twin-hemisphere animated neural brain with travelling synaptic pulses."""
    if rx < 12 or ry < 12 or opacity <= 0.01:
        return

    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.setOpacity(max(0.0, min(1.0, opacity)))

    cx, cy = center.x(), center.y()
    act = max(0.2, min(1.0, activity))
    t_rad = 2.0 * math.pi * phase
# 1. Ambient neural aura behind both hemispheres
    aura_r = max(rx, ry) * 1.18
    aura = QRadialGradient(center, aura_r)
    a0 = QColor(primary)
    a0.setAlpha(int((55 + 45 * act) if dark else (30 + 25 * act)))
    a1 = QColor(secondary)
    a1.setAlpha(int(18 if dark else 10))
    a2 = QColor(primary)
    a2.setAlpha(0)
    aura.setColorAt(0.0, a0)
    aura.setColorAt(0.55, a1)
    aura.setColorAt(1.0, a2)
    p.setPen(Qt.NoPen)
    p.setBrush(aura)
    p.drawEllipse(center, rx * 1.20, ry * 1.15)

    # 2. Twin cerebral hemispheres + cortical folds + descending brainstem filaments
    for side in (-1.0, 1.0):
        hemi = _hemisphere_path(cx, cy, rx, ry, side)
        if draw_outline:
            fill_grad = QLinearGradient(cx, cy - ry, cx + side * rx, cy + ry)
            f0 = QColor(primary)
            f0.setAlpha(int((22 + 22 * act) if dark else (14 + 14 * act)))
            f1 = QColor(secondary)
            f1.setAlpha(int((14 + 16 * act) if dark else (8 + 10 * act)))
            fill_grad.setColorAt(0.0, f0)
            fill_grad.setColorAt(1.0, f1)
            p.setBrush(fill_grad)

            rim = QColor(primary)
            rim.setAlpha(int((95 + 85 * act) if dark else (70 + 65 * act)))
            p.setPen(QPen(rim, max(1.1, rx * 0.015)))
            p.drawPath(hemi)

        fold_col = QColor(secondary)
        fold_col.setAlpha(int((48 + 42 * act) if dark else (36 + 30 * act)))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(fold_col, max(0.9, rx * 0.010)))
        for fp in _cortical_folds(cx, cy, rx, ry, side):
            p.drawPath(fp)

    # Descending neural stem filaments at bottom center
    stem_col = QColor(secondary)
    stem_col.setAlpha(int((70 + 70 * act) if dark else (55 + 50 * act)))
    p.setPen(QPen(stem_col, max(1.0, rx * 0.011)))
    for sx in (-0.11, 0.0, 0.11):
        stem = QPainterPath()
        stem.moveTo(QPointF(cx + sx * rx * 0.7, cy + ry * 0.78))
        stem.cubicTo(
            QPointF(cx + sx * rx * 1.15, cy + ry * 0.94),
            QPointF(cx + sx * rx * 0.65, cy + ry * 1.04),
            QPointF(cx + sx * rx * 0.90, cy + ry * 1.14),
        )
        p.drawPath(stem)
        p.setBrush(stem_col)
        p.drawEllipse(QPointF(cx + sx * rx * 0.90, cy + ry * 1.14), max(1.6, rx * 0.016), max(1.6, rx * 0.016))
        p.setBrush(Qt.NoBrush)

    # 3. Compute world positions of all 28 nodes
    nodes_by_side: dict[float, list[QPointF]] = {}
    for side in (-1.0, 1.0):                                  # 4 مسافات
        pts: list[QPointF] = []                               # 8 مسافات
        for idx, (nx, ny) in enumerate(_RIGHT_NODES):         # 8 مسافات
            # Tiny organic breathing offset per neuron
            jitter = math.sin(t_rad + idx * 0.7 + side) * (rx * 0.006)       # 12 مسافة
            pts.append(QPointF(cx + side * nx * rx + jitter, cy + ny * ry))  # 12 مسافة
        nodes_by_side[side] = pts    
    # 4. Draw corpus-callosum bridge edges (left <-> right)
    bridge_col = QColor(primary)
    bridge_col.setAlpha(int((52 + 58 * act) if dark else (40 + 42 * act)))
    p.setPen(QPen(bridge_col, max(0.9, rx * 0.009)))
    for bi, n_idx in enumerate(_CALLOSUM_BRIDGES):
        p_l = nodes_by_side[-1.0][n_idx]
        p_r = nodes_by_side[1.0][n_idx]
        p.drawLine(p_l, p_r)

        # Cross-hemisphere thought spark
        bt = (phase * (1.2 + act) + bi * 0.21) % 1.0
        if bi % 2 == 1:
            bt = 1.0 - bt
        bx = p_l.x() + (p_r.x() - p_l.x()) * bt
        by = p_l.y() + (p_r.y() - p_l.y()) * bt
        sp_col = QColor(spark)
        sp_col.setAlpha(int(175 * act))
        p.setPen(Qt.NoPen)
        p.setBrush(sp_col)
        p.drawEllipse(QPointF(bx, by), max(1.8, rx * 0.018), max(1.8, rx * 0.018))
        p.setPen(QPen(bridge_col, max(0.9, rx * 0.009)))

    # 5. Intra-hemisphere synaptic edges + travelling neural impulses + node blooms
    edge_base = QColor(primary)
    edge_base.setAlpha(int((36 + 44 * act) if dark else (28 + 32 * act)))
    edge_pen = QPen(edge_base, max(0.85, rx * 0.0085))

    node_energy: dict[tuple[float, int], float] = {}
    for side in (-1.0, 1.0):
        pts = nodes_by_side[side]
        for ei, (a_i, b_i) in enumerate(_HEMI_EDGES):
            pa = pts[a_i]
            pb = pts[b_i]
            p.setPen(edge_pen)
            p.setBrush(Qt.NoBrush)
            p.drawLine(pa, pb)

            # Active travelling pulse on selected edges (all edges animate when activity is high)
            step_stride = 1 if act >= 0.72 else 2
            if (ei + (0 if side > 0 else 1)) % step_stride == 0:
                speed = 1.0 + round(act * 1.5)
                u = (phase * speed + ei * 0.137 + (0.0 if side > 0 else 0.43)) % 1.0
                sx = pa.x() + (pb.x() - pa.x()) * u
                sy = pa.y() + (pb.y() - pa.y()) * u

                glow_r = max(3.6, rx * 0.042)
                pg = QRadialGradient(QPointF(sx, sy), glow_r)
                sc0 = QColor(spark)
                sc0.setAlpha(int(170 + 80 * act))
                sc1 = QColor(primary)
                sc1.setAlpha(0)
                pg.setColorAt(0.0, sc0)
                pg.setColorAt(1.0, sc1)
                p.setPen(Qt.NoPen)
                p.setBrush(pg)
                p.drawEllipse(QPointF(sx, sy), glow_r, glow_r)

                core_r = max(1.3, rx * 0.014)
                p.setBrush(spark)
                p.drawEllipse(QPointF(sx, sy), core_r, core_r)

                if u < 0.22:
                    node_energy[(side, a_i)] = max(node_energy.get((side, a_i), 0.0), 1.0 - u / 0.22)
                elif u > 0.78:
                    node_energy[(side, b_i)] = max(node_energy.get((side, b_i), 0.0), (u - 0.78) / 0.22)

            # 6. Draw cortical neuron nodes
            p.setPen(Qt.NoPen)
            base_nr = max(1.8, rx * 0.020)
            for side in (-1.0, 1.0):
                pts = nodes_by_side[side]
                for ni, pt in enumerate(pts):
                    pulse = 0.5 + 0.5 * math.sin(t_rad * 2.0 + ni * 0.9 + side)
                    charge = min(1.0, 0.28 + 0.35 * pulse * act + 0.75 * node_energy.get((side, ni), 0.0))

            if charge > 0.52:
                halo_r = base_nr * (2.2 + charge)
                nh = QRadialGradient(pt, halo_r)
                hc0 = QColor(spark if charge > 0.78 else primary)
                hc0.setAlpha(int(140 * charge))
                hc1 = QColor(primary)
                hc1.setAlpha(0)
                nh.setColorAt(0.0, hc0)
                nh.setColorAt(1.0, hc1)
                p.setBrush(nh)
                p.drawEllipse(pt, halo_r, halo_r)

            nc = QColor(spark if charge > 0.75 else (primary if ni % 2 == 0 else secondary))
            nc.setAlpha(int(130 + 125 * charge))
            p.setBrush(nc)
            nr = base_nr * (0.85 + 0.45 * charge)
            p.drawEllipse(pt, nr, nr)

            p.restore()


class NeuralBackdrop(QWidget):
    """Full-area animated cosmic-violet backdrop with a subtle working neural brain."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("NeuralBackdrop")
        self.setAttribute(Qt.WA_StyledBackground, False)

        self.content_layout = QVBoxLayout(self)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(0)

        self._state = AppState.IDLE
        self._phase = 0.0

        self._timer = QTimer(self)
        self._timer.setInterval(40)  # smooth 25fps ambient neural drift
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def set_state(self, state: AppState) -> None:
        if state is not self._state:
            self._state = state
            self.update()

    def _tick(self) -> None:
        step = 0.011 if self._state is AppState.PROCESSING else 0.0065
        self._phase = (self._phase + step) % 1.0
        self.update()

    def _brain_style(self, pal: dict, dark: bool) -> tuple[float, QColor, QColor, QColor]:
        if self._state is AppState.PROCESSING:
            return 0.95, QColor("#3B82F6"), QColor("#38BDF8"), QColor("#E0F2FE" if dark else "#1D4ED8")
        if self._state is AppState.LISTENING:
            return 0.72, QColor("#38BDF8"), QColor("#2563EB"), QColor("#F0F9FF" if dark else "#0284C7")
        if self._state is AppState.SPEAKING:
            return 0.75, QColor("#0EA5E9"), QColor(pal["success"]), QColor("#CCFBF1" if dark else "#059669")
        if self._state is AppState.ERROR:
            return 0.80, QColor(pal["danger"]), QColor("#3B82F6"), QColor("#FFE4E6" if dark else "#E11D48")
        return 0.42, QColor(pal["accent"]), QColor("#2563EB"), QColor("#BAE6FD" if dark else "#0284C7")

    def paintEvent(self, _event) -> None:
        pal = current_palette()
        dark = is_dark_theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w = float(self.width())
        h = float(self.height())
        if w < 10 or h < 10:
            p.end()
            return

        # 1. Cosmic deep-violet gradient base
        base_grad = QLinearGradient(0, 0, w, h)
        base_grad.setColorAt(0.0, QColor(pal["bg"]))
        base_grad.setColorAt(0.55, QColor(pal["bg_glow"] if dark else pal["bg"]))
        base_grad.setColorAt(1.0, QColor(pal["bg"]))
        p.fillRect(self.rect(), base_grad)

        # 2. Soft nebula violet blooms
        for nx, ny, nr_f, hex_col, alpha in (
            (0.32, 0.28, 0.46, pal["accent"], 34 if dark else 22),
            (0.76, 0.68, 0.50, pal["accent2"], 26 if dark else 16),
        ):
            c = QPointF(w * nx, h * ny)
            rad = max(w, h) * nr_f
            neb = QRadialGradient(c, rad)
            c0 = QColor(hex_col)
            c0.setAlpha(alpha)
            c1 = QColor(hex_col)
            c1.setAlpha(0)
            neb.setColorAt(0.0, c0)
            neb.setColorAt(1.0, c1)
            p.setPen(Qt.NoPen)
            p.setBrush(neb)
            p.drawEllipse(c, rad, rad)

        # 3. Subtle architectural neural lattice dots across the canvas
        dot_col = QColor(pal["accent"])
        dot_col.setAlpha(28 if dark else 22)
        p.setBrush(dot_col)
        spacing = 46
        for gx in range(24, int(w), spacing):
            for gy in range(24, int(h), spacing):
                p.drawEllipse(QPointF(gx, gy), 1.0, 1.0)

        # 4. Large ambient 'Working Brain' watermark pulsing gently behind all pages
        activity, c_prim, c_sec, c_spark = self._brain_style(pal, dark)
        brain_center = QPointF(w * 0.50, h * 0.50)
        brain_rx = min(w * 0.34, h * 0.46)
        brain_ry = brain_rx * 0.88
        draw_neural_brain(
            p,
            brain_center,
            brain_rx,
            brain_ry,
            self._phase,
            activity,
            c_prim,
            c_sec,
            c_spark,
            dark,
            opacity=0.34 if dark else 0.24,
            draw_outline=True,
        )

        p.end()
