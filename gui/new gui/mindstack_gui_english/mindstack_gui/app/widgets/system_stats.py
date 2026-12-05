"""Live CPU / RAM / Disk segmented hardware stack bars (uses psutil when installed)."""

from __future__ import annotations

import os

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QGridLayout, QLabel, QSizePolicy, QWidget

from ..theme import current_palette, is_dark_theme

try:
    import psutil
except ImportError:  # pragma: no cover
    psutil = None


def _lerp_color(c1: QColor, c2: QColor, t: float) -> QColor:
    return QColor(
        int(c1.red() + (c2.red() - c1.red()) * t),
        int(c1.green() + (c2.green() - c1.green()) * t),
        int(c1.blue() + (c2.blue() - c1.blue()) * t),
    )


class _SegmentedBar(QWidget):
    """20-block segmented meter bar styled like an OS hardware monitor."""

    def __init__(self, segments: int = 20, parent=None):
        super().__init__(parent)
        self._segments = segments
        self._value = 0
        self._level = "ok"
        self.setFixedHeight(14)
        self.setMinimumWidth(110)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setStyleSheet("background: transparent;")

    def setValue(self, value: int, level: str = "ok") -> None:
        clamped = max(0, min(100, int(value)))
        if clamped != self._value or level != self._level:
            self._value = clamped
            self._level = level
            self.update()

    def paintEvent(self, _event) -> None:
        pal = current_palette()
        dark = is_dark_theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w = float(self.width())
        h = float(self.height())
        gap = 3.0
        n = self._segments
        seg_w = max(2.0, (w - gap * (n - 1)) / n)
        seg_h = h - 2.0
        lit_count = round((self._value / 100.0) * n) if self._value > 0 else 0

        c_start = QColor("#2563EB" if dark else "#1D4ED8")
        c_end = QColor("#38BDF8" if dark else "#0EA5E9")
        empty_col = QColor(pal["surface2"] if dark else "#E2ECF7")

        p.setPen(Qt.NoPen)
        for i in range(n):
            x = i * (seg_w + gap)
            rect = QRectF(x, 1.0, seg_w, seg_h)
            if i < lit_count:
                if self._level == "high":
                    col = QColor(pal["danger"])
                elif self._level == "mid":
                    col = QColor(pal["warning"])
                else:
                    col = _lerp_color(c_start, c_end, i / max(1, n - 1))
                if i == lit_count - 1:
                    col = col.lighter(115)
                p.setBrush(col)
            else:
                p.setBrush(empty_col)
            p.drawRoundedRect(rect, 2.0, 2.0)

        p.end()


class SystemStats(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(11)
        grid.setColumnStretch(1, 1)

        mono = QFont(self.font())
        mono.setFamily("Cascadia Code")
        mono.setPointSize(9)
        mono.setBold(True)

        self._bars: dict[str, tuple[_SegmentedBar, QLabel]] = {}
        for row, name in enumerate(("CPU", "RAM", "DISK")):
            label = QLabel(name)
            label.setObjectName("Muted")
            label.setFont(mono)
            bar = _SegmentedBar()
            value = QLabel("—")
            value.setMinimumWidth(40)
            value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            value.setFont(mono)
            grid.addWidget(label, row, 0)
            grid.addWidget(bar, row, 1)
            grid.addWidget(value, row, 2)
            self._bars[name] = (bar, value)

        if psutil is None:
            self._bars["CPU"][1].setText("n/a")
            return
        psutil.cpu_percent(interval=None)  # prime the counter
        self._timer = QTimer(self)
        self._timer.setInterval(2000)
        self._timer.timeout.connect(self.refresh)
        self._timer.start()
        self.refresh()

    def refresh(self) -> None:
        if psutil is None:
            return
        pal = current_palette()
        values = {
            "CPU": psutil.cpu_percent(interval=None),
            "RAM": psutil.virtual_memory().percent,
            "DISK": psutil.disk_usage(os.path.abspath(os.sep)).percent,
        }
        for name, pct in values.items():
            bar, label = self._bars[name]
            level = "high" if pct >= 85 else "mid" if pct >= 65 else "ok"
            bar.setValue(int(pct), level)
            label.setText(f"{pct:.0f}%")
            if level == "high":
                label.setStyleSheet(f"color: {pal['danger']}; background: transparent;")
            elif level == "mid":
                label.setStyleSheet(f"color: {pal['warning']}; background: transparent;")
            else:
                label.setStyleSheet(f"color: {pal['text']}; background: transparent;")
