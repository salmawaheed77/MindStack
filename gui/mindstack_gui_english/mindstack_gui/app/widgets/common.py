"""Small reusable building blocks."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..theme import current_palette, is_dark_theme


class Card(QFrame):
    """Layered stacked-plate surface with an optional uppercase title and badge."""

    def __init__(
        self,
        title: str = "",
        parent: QWidget | None = None,
        *,
        badge: str = "",
        stacked: bool = True,
    ):
        super().__init__(parent)
        self._stacked = stacked
        self.setObjectName("Card")
        self.setAttribute(Qt.WA_StyledBackground, False)

        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(18, 14, 18, 20 if stacked else 16)
        self.body.setSpacing(10)

        if title or badge:
            hdr = QHBoxLayout()
            hdr.setContentsMargins(0, 0, 0, 0)
            hdr.setSpacing(8)
            if title:
                lbl = QLabel(title.upper())
                lbl.setObjectName("CardTitle")
                hdr.addWidget(lbl)
            hdr.addStretch(1)
            if badge:
                b = QLabel(badge.upper())
                b.setObjectName("CardBadge")
                hdr.addWidget(b)
            self.body.addLayout(hdr)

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

        if self._stacked:
            lip_rect = QRectF(10.5, h - 14.5, max(0.0, w - 21.0), 13.5)
            lip_fill = QColor(pal["stack_lip"])
            lip_fill.setAlpha(205 if dark else 220)
            lip_border = QColor(pal["border"])
            lip_border.setAlpha(165)
            p.setBrush(lip_fill)
            p.setPen(QPen(lip_border, 1.0))
            p.drawRoundedRect(lip_rect, 10.0, 10.0)

        main_h = (h - 5.5) if self._stacked else (h - 1.0)
        main_rect = QRectF(0.5, 0.5, w - 1.0, main_h)
        surface_col = QColor(pal["surface"])
        surface_col.setAlpha(226 if dark else 238)
        p.setBrush(surface_col)
        p.setPen(QPen(QColor(pal["border"]), 1.0))
        p.drawRoundedRect(main_rect, 14.0, 14.0)

        # Delicate top highlight edge giving depth to the top plate
        if w > 40:
            hi_left = 18.0
            hi_right = w - 18.0
            grad = QLinearGradient(hi_left, 0, hi_right, 0)
            edge_clear = QColor(pal["border_top"])
            edge_clear.setAlpha(0)
            edge_mid = QColor(pal["border_top"])
            edge_mid.setAlpha(185)
            grad.setColorAt(0.0, edge_clear)
            grad.setColorAt(0.5, edge_mid)
            grad.setColorAt(1.0, edge_clear)
            p.setPen(QPen(grad, 1.0))
            p.drawLine(int(hi_left), 1, int(hi_right), 1)

        p.end()


def page_header(title: str, subtitle: str = "") -> QWidget:
    box = QWidget()
    box.setObjectName("PageHeader")
    lay = QVBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(2)
    t = QLabel(title)
    t.setObjectName("PageTitle")
    lay.addWidget(t)
    if subtitle:
        s = QLabel(subtitle)
        s.setObjectName("PageSub")
        lay.addWidget(s)
    return box


