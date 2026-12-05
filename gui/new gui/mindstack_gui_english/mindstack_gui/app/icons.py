"""Icons and brand marks drawn with QPainter (no external image assets)."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
)


def draw_mic(p: QPainter, cx: float, cy: float, size: float, color: QColor) -> None:
    """Draw a simple microphone glyph centred at (cx, cy); `size` = glyph height."""
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    w = size * 0.36
    body = QRectF(cx - w / 2, cy - size * 0.5, w, size * 0.62)
    p.setPen(Qt.NoPen)
    p.setBrush(color)
    p.drawRoundedRect(body, w / 2, w / 2)

    pen = QPen(color, max(1.5, size * 0.07))
    pen.setCapStyle(Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    arc = QRectF(cx - size * 0.3, cy - size * 0.32, size * 0.6, size * 0.6)
    path = QPainterPath()
    path.arcMoveTo(arc, 180)
    path.arcTo(arc, 180, 180)
    p.drawPath(path)
    p.drawLine(QPointF(cx, cy + size * 0.28), QPointF(cx, cy + size * 0.46))
    p.drawLine(
        QPointF(cx - size * 0.15, cy + size * 0.46),
        QPointF(cx + size * 0.15, cy + size * 0.46),
    )
    p.restore()


def iso_diamond(cx: float, cy: float, rx: float, ry: float, corner: float = 0.14) -> QPainterPath:
    """Return a smooth isometric diamond path centred at (cx, cy)."""
    pts = [
        QPointF(cx, cy - ry),       # top
        QPointF(cx + rx, cy),       # right
        QPointF(cx, cy + ry),       # bottom
        QPointF(cx - rx, cy),       # left
    ]
    path = QPainterPath()
    for i in range(4):
        prev_p = pts[(i - 1) % 4]
        curr_p = pts[i]
        next_p = pts[(i + 1) % 4]
        p_in = QPointF(
            curr_p.x() + (prev_p.x() - curr_p.x()) * corner,
            curr_p.y() + (prev_p.y() - curr_p.y()) * corner,
        )
        p_out = QPointF(
            curr_p.x() + (next_p.x() - curr_p.x()) * corner,
            curr_p.y() + (next_p.y() - curr_p.y()) * corner,
        )
        if i == 0:
            path.moveTo(p_in)
        else:
            path.lineTo(p_in)
        path.quadTo(curr_p, p_out)
    path.closeSubpath()
    return path


def draw_stack_logo(p: QPainter, rect: QRectF) -> None:
    """Draw the 3-layer MindStack isometric emblem inside `rect`."""
    p.save()
    p.setRenderHint(QPainter.Antialiasing)

    cx = rect.center().x()
    cy = rect.center().y()
    s = min(rect.width(), rect.height())
    rx = s * 0.42
    ry = rx * 0.45
    thickness = max(2.2, s * 0.085)
    step = s * 0.22

    layers = [
        (cy + step, "#0D9488", "#22D39A", "#0F766E"),  # L3 Linux (bottom)
        (cy, "#2563EB", "#60A5FA", "#1D4ED8"),         # L2 Mind (middle)
        (cy - step, "#0EA5E9", "#38BDF8", "#0284C7"),  # L1 Voice (top)
    ]

    for ly, c_start, c_end, c_side in layers:
        # 3D extruded slab shadow / thickness
        side_poly = QPolygonF([
            QPointF(cx - rx * 0.96, ly),
            QPointF(cx, ly + ry * 0.96),
            QPointF(cx + rx * 0.96, ly),
            QPointF(cx + rx * 0.96, ly + thickness),
            QPointF(cx, ly + ry * 0.96 + thickness),
            QPointF(cx - rx * 0.96, ly + thickness),
        ])
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(c_side).darker(145))
        p.drawPolygon(side_poly)

        # Top face
        top_path = iso_diamond(cx, ly, rx, ry, corner=0.16)
        grad = QLinearGradient(cx - rx, ly - ry, cx + rx, ly + ry)
        grad.setColorAt(0.0, QColor(c_start))
        grad.setColorAt(1.0, QColor(c_end))
        p.setBrush(grad)
        edge = QColor("white")
        edge.setAlpha(95)
        p.setPen(QPen(edge, max(0.8, s * 0.022)))
        p.drawPath(top_path)

    # Crisp mini voice-wave bars on the top Voice layer
    top_y = cy - step
    bar_w = max(1.4, s * 0.045)
    gap = bar_w * 1.9
    heights = (0.35, 0.72, 1.0, 0.65, 0.35)
    max_h = s * 0.16
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("white"))
    for idx, factor in enumerate(heights):
        bx = cx + (idx - 2) * gap - bar_w / 2
        bh = max(2.0, max_h * factor)
        p.drawRoundedRect(QRectF(bx, top_y - bh / 2, bar_w, bh), bar_w / 2, bar_w / 2)

    p.restore()


def make_logo_pixmap(size: int = 38) -> QPixmap:
    """Return a crisp transparent-background MindStack logo pixmap."""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    draw_stack_logo(p, QRectF(1, 1, size - 2, size - 2))
    p.end()
    return pm


def make_app_icon(size: int = 64) -> QIcon:
    """Return the window / tray / About MindStack icon."""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    bg_rect = QRectF(2, 2, size - 4, size - 4)
    bg_grad = QLinearGradient(0, 0, size, size)
    bg_grad.setColorAt(0.0, QColor("#0F1C36"))
    bg_grad.setColorAt(1.0, QColor("#070D19"))
    p.setBrush(bg_grad)
    p.setPen(QPen(QColor("#274472"), max(1.2, size * 0.03)))
    p.drawRoundedRect(bg_rect, size * 0.24, size * 0.24)

    pad = size * 0.14
    draw_stack_logo(p, QRectF(pad, pad, size - 2 * pad, size - 2 * pad))
    p.end()
    return QIcon(pm)


def _draw_nav_glyph(p: QPainter, kind: str, size: int, color: QColor) -> None:
    p.setRenderHint(QPainter.Antialiasing)
    pen = QPen(color, 1.7)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)

    s = float(size)
    if kind == "home":
        # Three stacked chevrons / layers
        for dy in (-3.8, 0.0, 3.8):
            cy = s * 0.5 + dy
            path = QPainterPath()
            path.moveTo(s * 0.20, cy - 1.2)
            path.lineTo(s * 0.50, cy + 1.8)
            path.lineTo(s * 0.80, cy - 1.2)
            p.drawPath(path)
    elif kind == "log":
        # Stacked list frames
        p.drawRoundedRect(QRectF(s * 0.18, s * 0.18, s * 0.64, s * 0.20), 2.5, 2.5)
        p.drawRoundedRect(QRectF(s * 0.18, s * 0.46, s * 0.64, s * 0.16), 2.0, 2.0)
        p.drawLine(QPointF(s * 0.22, s * 0.78), QPointF(s * 0.78, s * 0.78))
    elif kind == "commands":
        # Terminal prompt >_ inside box
        p.drawRoundedRect(QRectF(s * 0.14, s * 0.18, s * 0.72, s * 0.64), 3.0, 3.0)
        path = QPainterPath()
        path.moveTo(s * 0.30, s * 0.38)
        path.lineTo(s * 0.44, s * 0.50)
        path.lineTo(s * 0.30, s * 0.62)
        p.drawPath(path)
        p.drawLine(QPointF(s * 0.52, s * 0.62), QPointF(s * 0.70, s * 0.62))
    elif kind == "settings":
        # Three horizontal slider tracks with knobs
        for y, kx in ((0.28, 0.62), (0.50, 0.36), (0.72, 0.66)):
            cy = s * y
            p.drawLine(QPointF(s * 0.18, cy), QPointF(s * 0.82, cy))
            p.setBrush(color)
            p.drawEllipse(QPointF(s * kx, cy), 1.9, 1.9)
            p.setBrush(Qt.NoBrush)
    elif kind == "about":
        p.drawEllipse(QRectF(s * 0.16, s * 0.16, s * 0.68, s * 0.68))
        p.drawLine(QPointF(s * 0.50, s * 0.46), QPointF(s * 0.50, s * 0.70))
        p.setBrush(color)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(s * 0.50, s * 0.33), 1.2, 1.2)


def make_nav_icon(kind: str, muted_color: str, active_color: str, size: int = 18) -> QIcon:
    """Build a crisp dual-state sidebar icon (muted when off, accent when checked)."""
    icon = QIcon()
    for state, hex_color in (
        (QIcon.Off, muted_color),
        (QIcon.On, active_color),
    ):
        pm = QPixmap(size, size)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        _draw_nav_glyph(p, kind, size, QColor(hex_color))
        p.end()
        icon.addPixmap(pm, QIcon.Normal, state)
        if state == QIcon.On:
            icon.addPixmap(pm, QIcon.Active, state)
    return icon
