"""Animated 3D isometric MindStack visualizer and live pipeline strip."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPen,
    QPolygonF,
    QRadialGradient,
)
from PySide6.QtWidgets import QSizePolicy, QWidget

from ..icons import draw_mic, iso_diamond
from ..state import STATE_COLORS, AppState
from ..theme import current_palette, is_dark_theme
from .neural_brain import draw_neural_brain

_DURATIONS = {
    AppState.IDLE: 3800,
    AppState.LISTENING: 1700,
    AppState.PROCESSING: 1300,
    AppState.SPEAKING: 1200,
    AppState.ERROR: 900,
}

# (code, label, start_hex, end_hex, side_hex)
_STACK_LAYERS = (
    ("L3 · LINUX", "L3", "#0D9488", "#22D39A", "#0F766E"),
    ("L2 · MIND", "L2", "#2563EB", "#60A5FA", "#1D4ED8"),
    ("L1 · VOICE", "L1", "#0EA5E9", "#38BDF8", "#0284C7"),
)


class StatusOrb(QWidget):
    """Interactive 3D isometric 3-layer stack visualizing Voice -> Mind -> Linux."""

    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(250, 140)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet("background: transparent;")
        self.setToolTip("Click to start or stop listening (Ctrl+L)")

        self._state = AppState.IDLE
        self._phase = 0.0

        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setLoopCount(-1)
        self._anim.setDuration(_DURATIONS[AppState.IDLE])
        self._anim.valueChanged.connect(self._tick)
        self._anim.start()

    def set_state(self, state: AppState) -> None:
        self._state = state
        self._anim.setDuration(_DURATIONS.get(state, 2000))
        if self._anim.state() != QVariantAnimation.Running:
            self._anim.start()
        self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def _tick(self, value) -> None:
        self._phase = float(value)
        self.update()

    def _layer_activity(self) -> list[float]:
        """Return 0..1 glow weight for [L3_Linux, L2_Mind, L1_Voice]."""
        if self._state is AppState.IDLE:
            return [0.22, 0.26, 0.34]
        if self._state is AppState.LISTENING:
            pulse = 0.5 + 0.5 * math.sin(2.0 * math.pi * self._phase)
            return [0.18, 0.30, 0.85 + 0.15 * pulse]
        if self._state is AppState.PROCESSING:
            # Wave sweeps top (L1) -> middle (L2) -> bottom (L3)
            pos = (1.0 - self._phase) * 2.0  # 2 -> 0
            weights = []
            for idx in range(3):
                dist = abs(pos - idx)
                weights.append(max(0.20, 1.0 - dist * 0.65))
            return weights
        if self._state is AppState.SPEAKING:
            pulse = 0.5 + 0.5 * math.sin(2.0 * math.pi * self._phase)
            return [0.75 + 0.25 * pulse, 0.55 + 0.25 * pulse, 0.80 + 0.20 * pulse]
        # ERROR
        flash = 0.5 + 0.5 * math.sin(4.0 * math.pi * self._phase)
        return [0.6 + 0.4 * flash, 0.6 + 0.4 * flash, 0.6 + 0.4 * flash]

    # ------------------------------------------------------------------ paint
    def paintEvent(self, _event) -> None:
        pal = current_palette()
        dark = is_dark_theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setClipRect(self.rect())

        w = float(self.width())
        h = float(self.height())
        show_labels = w >= 310

        cx = w * 0.50
        cy = h * 0.51
        rx = min(w * 0.18, h * 0.24)
        rx = max(32.0, min(rx, 78.0))
        ry = rx * 0.42
        thickness = max(5.5, rx * 0.125)

        t_rad = 2.0 * math.pi * self._phase
        base_gap = ry * 1.10
        if self._state is AppState.LISTENING:
            base_gap += 3.0 + 1.2 * math.sin(t_rad)
        elif self._state is AppState.SPEAKING:
            base_gap += 1.8 * math.sin(t_rad)

        shudder_x = 0.0
        if self._state is AppState.ERROR:
            shudder_x = math.sin(6.0 * math.pi * self._phase) * 2.5

        active_color = QColor(STATE_COLORS[self._state])
        weights = self._layer_activity()

        # Seamless ambient radial glow + Working Neural Brain behind the 3D stack
        glow_r = min(w, h) * 0.50
        glow = QRadialGradient(QPointF(cx, cy - 4.0), glow_r)
        g0 = QColor(active_color)
        g0.setAlpha(58 if dark else 36)
        g1 = QColor(active_color)
        g1.setAlpha(18 if dark else 10)
        g2 = QColor(active_color)
        g2.setAlpha(0)
        glow.setColorAt(0.0, g0)
        glow.setColorAt(0.55, g1)
        glow.setColorAt(1.0, g2)
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(cx, cy - 4.0), glow_r, glow_r * 0.85)

        brain_rx = min(rx * 2.05, w * 0.30, h * 0.62)
        brain_ry = min(h * 0.41, brain_rx * 0.85)
        brain_cfg = {
            AppState.IDLE: (0.45, "#38BDF8", "#2563EB", "#E0F2FE" if dark else "#0284C7"),
            AppState.LISTENING: (0.78, "#38BDF8", "#0EA5E9", "#F0F9FF" if dark else "#0369A1"),
            AppState.PROCESSING: (1.00, "#3B82F6", "#38BDF8", "#FFFFFF" if dark else "#1D4ED8"),
            AppState.SPEAKING: (0.82, "#0EA5E9", "#22D39A", "#CCFBF1" if dark else "#059669"),
            AppState.ERROR: (0.90, "#F43F5E", "#3B82F6", "#FFE4E6" if dark else "#E11D48"),
        }[self._state]
        draw_neural_brain(
            p,
            QPointF(cx, cy - 2.0),
            brain_rx,
            brain_ry,
            self._phase,
            brain_cfg[0],
            QColor(brain_cfg[1]),
            QColor(brain_cfg[2]),
            QColor(brain_cfg[3]),
            dark,
            opacity=0.88 if dark else 0.72,
            draw_outline=True,
        )

        # Compute animated vertical positions for L3 (idx 0), L2 (idx 1), L1 (idx 2)
        layer_centers: list[QPointF] = []
        for idx in range(3):
            float_amp = 2.6 if self._state is AppState.IDLE else 3.2
            dy_float = math.sin(t_rad + idx * 0.9) * float_amp
            ly = cy + (1 - idx) * base_gap + dy_float
            layer_centers.append(QPointF(cx + shudder_x, ly))

        # Subtle vertical data spine connecting the 3 layers
        spine_pen_color = QColor(active_color if self._state is not AppState.IDLE else pal["border_top"])
        spine_pen_color.setAlpha(120 if self._state is not AppState.IDLE else 90)
        p.setPen(QPen(spine_pen_color, 1.6, Qt.DashLine))
        p.drawLine(
            QPointF(cx + shudder_x, layer_centers[2].y()),
            QPointF(cx + shudder_x, layer_centers[0].y() + thickness * 0.5),
        )

        # Animated energy pulse travelling along spine during Processing / Speaking
        if self._state in (AppState.PROCESSING, AppState.SPEAKING):
            travel = self._phase if self._state is AppState.PROCESSING else (1.0 - self._phase)
            y_top = layer_centers[2].y()
            y_bot = layer_centers[0].y()
            py = y_top + (y_bot - y_top) * travel
            p.setPen(Qt.NoPen)
            p.setBrush(active_color)
            p.drawEllipse(QPointF(cx + shudder_x, py), 4.0, 4.0)

        # Draw expanding isometric wave ripples in LISTENING / SPEAKING
        if self._state in (AppState.LISTENING, AppState.SPEAKING):
            top_c = layer_centers[2]
            for r_i in range(2):
                rt = (self._phase + r_i * 0.5) % 1.0
                scale = 1.04 + rt * 0.48
                ripple_col = QColor(active_color)
                ripple_col.setAlpha(int((1.0 - rt) * (150 if dark else 120)))
                p.setPen(QPen(ripple_col, 1.8))
                p.setBrush(Qt.NoBrush)
                p.drawPath(iso_diamond(top_c.x(), top_c.y(), rx * scale, ry * scale, 0.14))

        # Paint the 3 isometric stacked slabs bottom-to-top
        for idx, (label, _short, c0, c1, c_side) in enumerate(_STACK_LAYERS):
            center = layer_centers[idx]
            lx, ly = center.x(), center.y()
            w_act = weights[idx]

            # Under-shadow
            shadow = QColor("#000000")
            shadow.setAlpha(75 if dark else 28)
            p.setPen(Qt.NoPen)
            p.setBrush(shadow)
            p.drawPath(iso_diamond(lx, ly + thickness + 3.5, rx * 0.96, ry * 0.96, 0.14))

            # Extruded 3D side bevel
            side_col = QColor("#E11D48" if self._state is AppState.ERROR else c_side).darker(135)
            side_col.setAlpha(int(175 + 75 * w_act))
            side_poly = QPolygonF([
                QPointF(lx - rx * 0.96, ly),
                QPointF(lx, ly + ry * 0.96),
                QPointF(lx + rx * 0.96, ly),
                QPointF(lx + rx * 0.96, ly + thickness),
                QPointF(lx, ly + ry * 0.96 + thickness),
                QPointF(lx - rx * 0.96, ly + thickness),
            ])
            p.setBrush(side_col)
            p.setPen(Qt.NoPen)
            p.drawPolygon(side_poly)

            # Top diamond face
            face_path = iso_diamond(lx, ly, rx, ry, 0.14)
            grad = QLinearGradient(lx - rx, ly - ry, lx + rx, ly + ry)
            if self._state is AppState.ERROR:
                col_a = QColor("#FB7185")
                col_b = QColor("#E11D48")
            else:
                col_a = QColor(c0)
                col_b = QColor(c1)
                if self._state is AppState.IDLE:
                    col_a = col_a.darker(115 if dark else 102)
                    col_b = col_b.darker(110 if dark else 100)
            col_a.setAlpha(int(165 + 88 * w_act))
            col_b.setAlpha(int(175 + 80 * w_act))
            grad.setColorAt(0.0, col_a)
            grad.setColorAt(1.0, col_b)

            edge_col = QColor("white" if dark else pal["surface"])
            edge_col.setAlpha(int(85 + 145 * w_act))
            p.setBrush(grad)
            p.setPen(QPen(edge_col, 1.35 if w_act > 0.6 else 1.0))
            p.drawPath(face_path)

        # Floating microphone core above top Voice layer
        top_c = layer_centers[2]
        mic_r = max(17.0, rx * 0.28)
        mic_c = QPointF(top_c.x(), top_c.y() - ry * 0.55)

        # Dancing equalizer bars beside the floating mic core when Listening or Speaking
        if self._state in (AppState.LISTENING, AppState.SPEAKING):
            bar_col = QColor(active_color)
            p.setPen(Qt.NoPen)
            p.setBrush(bar_col)
            for side in (-1.0, 1.0):
                for b_i in range(4):
                    amp = 0.35 + 0.65 * abs(math.sin(t_rad * 2.0 + b_i * 0.85 + side))
                    bh = 5.0 + amp * 13.0
                    bx = mic_c.x() + side * (mic_r + 8.0 + b_i * 5.8) - 1.5
                    p.drawRoundedRect(QRectF(bx, mic_c.y() - bh / 2.0, 3.0, bh), 1.5, 1.5)

        mic_halo = QRadialGradient(mic_c, mic_r * 1.65)
        mh0 = QColor(active_color)
        mh0.setAlpha(105 if self._state is not AppState.IDLE else 55)
        mh1 = QColor(active_color)
        mh1.setAlpha(0)
        mic_halo.setColorAt(0.0, mh0)
        mic_halo.setColorAt(1.0, mh1)
        p.setPen(Qt.NoPen)
        p.setBrush(mic_halo)
        p.drawEllipse(mic_c, mic_r * 1.65, mic_r * 1.65)

        core_grad = QRadialGradient(
            QPointF(mic_c.x() - mic_r * 0.28, mic_c.y() - mic_r * 0.32),
            mic_r * 1.35,
        )
        base_core = QColor("#0EA5E9" if self._state is AppState.IDLE else active_color)
        core_grad.setColorAt(0.0, base_core.lighter(130))
        core_grad.setColorAt(1.0, base_core.darker(120))
        p.setBrush(core_grad)
        p.setPen(QPen(QColor("white" if dark else "#FFFFFF"), 1.4))
        p.drawEllipse(mic_c, mic_r, mic_r)
        draw_mic(p, mic_c.x(), mic_c.y(), mic_r * 1.05, QColor("white"))

        # Right-side layer callout labels
        if show_labels:
            font = QFont(self.font())
            font.setFamily("Cascadia Code")
            font.setPointSize(8)
            font.setBold(True)
            p.setFont(font)

            for idx, (label, _short, _c0, c1, _side) in enumerate(_STACK_LAYERS):
                center = layer_centers[idx]
                w_act = weights[idx]
                is_lit = w_act >= 0.55
                start_x = center.x() + rx * 0.96
                end_x = center.x() + rx + 14.0
                ly = center.y() + 1.0

                dot_col = QColor("#F43F5E" if self._state is AppState.ERROR else c1)
                line_col = QColor(dot_col if is_lit else pal["border"])
                line_col.setAlpha(190 if is_lit else 140)
                p.setPen(QPen(line_col, 1.1))
                p.drawLine(QPointF(start_x, ly), QPointF(end_x, ly))

                p.setPen(Qt.NoPen)
                dot_col.setAlpha(245 if is_lit else 145)
                p.setBrush(dot_col)
                p.drawEllipse(QPointF(end_x + 4.0, ly), 3.0 if is_lit else 2.3, 3.0 if is_lit else 2.3)

                txt_col = QColor(dot_col if is_lit else pal["muted"])
                p.setPen(txt_col)
                txt_rect = QRectF(end_x + 12.0, ly - 9.0, max(60.0, w - (end_x + 16.0)), 18.0)
                p.drawText(txt_rect, Qt.AlignVCenter | Qt.AlignLeft, label)

        p.end()


class StackPipelineBar(QWidget):
    """Compact 4-stage live indicator: VOICE ▸ MIND ▸ LINUX ▸ SPEAK."""

    _STAGES = (
        ("VOICE", "#38BDF8"),
        ("MIND", "#3B82F6"),
        ("LINUX", "#22D39A"),
        ("SPEAK", "#60A5FA"),
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        self._state = AppState.IDLE
        self.setFixedHeight(30)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setStyleSheet("background: transparent;")

    def set_state(self, state: AppState) -> None:
        self._state = state
        self.update()

    def _active_indices(self) -> set[int]:
        if self._state is AppState.LISTENING:
            return {0}
        if self._state is AppState.PROCESSING:
            return {1, 2}
        if self._state is AppState.SPEAKING:
            return {3}
        if self._state is AppState.ERROR:
            return {0, 1, 2, 3}
        return set()

    def paintEvent(self, _event) -> None:
        pal = current_palette()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        font = QFont(self.font())
        font.setPointSize(8)
        font.setBold(True)
        p.setFont(font)

        pill_w = 56.0
        pill_h = 22.0
        arrow_w = 18.0
        total_w = len(self._STAGES) * pill_w + (len(self._STAGES) - 1) * arrow_w
        start_x = (self.width() - total_w) / 2.0
        top_y = (self.height() - pill_h) / 2.0

        active = self._active_indices()
        is_err = self._state is AppState.ERROR

        for idx, (label, hex_col) in enumerate(self._STAGES):
            x = start_x + idx * (pill_w + arrow_w)
            rect = QRectF(x, top_y, pill_w, pill_h)
            lit = idx in active
            stage_col = QColor(pal["danger"] if (is_err and lit) else hex_col)

            if lit:
                bg = QColor(stage_col)
                bg.setAlpha(44)
                border = stage_col
                txt = QColor(stage_col)
            else:
                bg = QColor(pal["surface2"])
                border = QColor(pal["border"])
                txt = QColor(pal["muted"])

            p.setBrush(bg)
            p.setPen(QPen(border, 1.1 if lit else 1.0))
            p.drawRoundedRect(rect, 7.0, 7.0)

            p.setPen(txt)
            p.drawText(rect, Qt.AlignCenter, label)

            if idx < len(self._STAGES) - 1:
                ax = x + pill_w
                arect = QRectF(ax, top_y, arrow_w, pill_h)
                acol = QColor(stage_col if lit else pal["muted"])
                acol.setAlpha(210 if lit else 120)
                p.setPen(acol)
                p.drawText(arect, Qt.AlignCenter, "▸")

        p.end()
