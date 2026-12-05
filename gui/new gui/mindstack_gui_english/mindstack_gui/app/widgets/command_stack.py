"""LIFO Command Stack widget displaying recent commands as stack frames."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..models import CommandRecord

RECENT_COUNT = 6


class _StackFrame(QFrame):
    """Single LIFO stack frame card showing slot #, optional TOP badge, cmd & result."""

    def __init__(self, slot_num: int, rec: CommandRecord, is_top: bool, parent=None):
        super().__init__(parent)
        self.setObjectName("StackFrame")
        self.setProperty("top", "true" if is_top else "false")
        self.setProperty("ok", "true" if rec.success else "false")
        self.setToolTip(rec.timestamp.strftime("%Y-%m-%d %H:%M:%S"))

        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 9, 12, 9)
        lay.setSpacing(4)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(6)

        idx_lbl = QLabel(f"#{slot_num:02d}")
        idx_lbl.setObjectName("StackIndex")
        top_row.addWidget(idx_lbl)

        if is_top:
            top_badge = QLabel("TOP")
            top_badge.setObjectName("TopBadge")
            top_row.addWidget(top_badge)

        top_row.addStretch(1)

        time_lbl = QLabel(rec.timestamp.strftime("%H:%M:%S"))
        time_lbl.setObjectName("StackTime")
        top_row.addWidget(time_lbl)

        status_lbl = QLabel("✓" if rec.success else "✗")
        status_lbl.setObjectName("StackStatus")
        status_lbl.setProperty("ok", "true" if rec.success else "false")
        top_row.addWidget(status_lbl)

        lay.addLayout(top_row)

        cmd_lbl = QLabel(rec.text)
        cmd_lbl.setObjectName("StackCmd")
        cmd_lbl.setWordWrap(True)
        lay.addWidget(cmd_lbl)

        res_lbl = QLabel(f"$ {rec.result}")
        res_lbl.setObjectName("StackRes")
        res_lbl.setWordWrap(True)
        lay.addWidget(res_lbl)


class CommandStackWidget(QWidget):
    """Scrollable LIFO command stack showing newest commands on top."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        self._frames: list[tuple[int, CommandRecord]] = []
        self._seq = 0

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._empty = QLabel("Stack is empty — speak or type a command to push a frame.")
        self._empty.setObjectName("Muted")
        self._empty.setWordWrap(True)
        self._empty.setAlignment(Qt.AlignCenter)
        root.addWidget(self._empty, 1)

        self._scroll = QScrollArea()
        self._scroll.setObjectName("StackScroll")
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self._container = QWidget()
        self._container.setObjectName("StackScrollContent")
        self._box = QVBoxLayout(self._container)
        self._box.setContentsMargins(0, 0, 2, 0)
        self._box.setSpacing(8)
        self._box.addStretch(1)

        self._scroll.setWidget(self._container)
        root.addWidget(self._scroll, 1)

        self._rebuild()

    def set_records(self, records: list[CommandRecord]) -> None:
        """Populate stack from newest-first history records."""
        total = len(records)
        self._seq = total
        newest = records[:RECENT_COUNT]
        self._frames = [(total - i, rec) for i, rec in enumerate(newest)]
        self._rebuild()

    def push_record(self, rec: CommandRecord) -> None:
        """Push a new command onto the top of the LIFO stack."""
        self._seq += 1
        self._frames.insert(0, (self._seq, rec))
        self._frames = self._frames[:RECENT_COUNT]
        self._rebuild()

    def clear_frames(self) -> None:
        self._frames.clear()
        self._seq = 0
        self._rebuild()

    def _rebuild(self) -> None:
        # Remove existing frame widgets while preserving the trailing stretch item
        while self._box.count() > 1:
            item = self._box.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        has_items = bool(self._frames)
        self._empty.setVisible(not has_items)
        self._scroll.setVisible(has_items)

        for pos, (slot_num, rec) in enumerate(self._frames):
            frame = _StackFrame(slot_num, rec, is_top=(pos == 0), parent=self._container)
            self._box.insertWidget(pos, frame)
