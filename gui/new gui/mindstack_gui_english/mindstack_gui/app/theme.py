"""Dark / light purple themes (QSS) and small style helpers."""

from __future__ import annotations

import tempfile
from pathlib import Path
from string import Template

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QWidget

PALETTES = {
    "dark": dict(
        bg="#070D19",
        bg_glow="#0F2142",
        surface="#0E1628",
        surface2="#15213A",
        surface_top="#15294A",
        stack_lip="#0B1222",
        border="#1F3358",
        border_top="#3562A8",
        text="#EDF4FF",
        muted="#859CC2",
        accent="#38BDF8",
        accent_hover="#60D0FA",
        accent2="#2563EB",
        accent_grad_start="#2563EB",
        accent_grad_end="#0EA5E9",
        accent_grad_hover_start="#3B82F6",
        accent_grad_hover_end="#38BDF8",
        accent_text="#FFFFFF",
        success="#22D39A",
        danger="#F43F5E",
        warning="#F5B942",
        selection="#1B325B",
        nav_checked="#122444",
    ),
    "light": dict(
        bg="#EFF5FC",
        bg_glow="#DDEBFB",
        surface="#FFFFFF",
        surface2="#F3F7FD",
        surface_top="#E8F3FF",
        stack_lip="#DAE6F5",
        border="#CFDDF0",
        border_top="#AFC8EA",
        text="#0F1B33",
        muted="#566B8E",
        accent="#0284C7",
        accent_hover="#0369A1",
        accent2="#2563EB",
        accent_grad_start="#2563EB",
        accent_grad_end="#0284C7",
        accent_grad_hover_start="#3B82F6",
        accent_grad_hover_end="#0EA5E9",
        accent_text="#FFFFFF",
        success="#0E9F6E",
        danger="#E11D48",
        warning="#D97706",
        selection="#DBEAFE",
        nav_checked="#E6F2FE",
    ),
}

_CURRENT_THEME = "dark"

_QSS = Template("""
* { font-size: 13px; }
QWidget { background: $bg; color: $text; }
QMainWindow, QDialog { background: $bg; }
QStackedWidget, QStackedWidget > QWidget { background: transparent; }
#PageHeader, #PageHeader QLabel { background: transparent; }
QToolTip { background: $surface2; color: $text; border: 1px solid $border; padding: 4px 6px; border-radius: 6px; }
QStatusBar { background: $surface; color: $muted; border-top: 1px solid $border; }
QStatusBar::item { border: none; }

/* ---------- sidebar ---------- */
#Sidebar { background: $surface; border-right: 1px solid $border; }
#Sidebar QWidget, #Sidebar QLabel { background: transparent; }
#Brand { font-size: 20px; font-weight: 800; color: $text; letter-spacing: -0.3px; }
#BrandAccent { font-size: 20px; font-weight: 800; color: $accent; letter-spacing: -0.3px; }
#BrandSub { color: $muted; font-size: 11px; }
#SidebarDivider { background: $border; max-height: 1px; min-height: 1px; border: none; }
QPushButton#NavButton {
    background: transparent; border: none; border-left: 3px solid transparent;
    border-radius: 8px; text-align: left; padding: 10px 12px; color: $muted; font-weight: 600;
}
QPushButton#NavButton:hover { background: $surface2; color: $text; }
QPushButton#NavButton:checked {
    background: $nav_checked; color: $accent; border-left: 3px solid $accent;
}
#StatusChip { background: $surface2; border: 1px solid $border; border-radius: 10px; }
#StatusChip QLabel { background: transparent; }
#ChipLayer {
    font-family: "Cascadia Code", "Consolas", "Segoe UI", monospace;
    font-size: 11px; font-weight: 700; letter-spacing: 0.6px;
}

/* ---------- cards & text ---------- */
QFrame#Card { background: transparent; border: none; }
QFrame#Card QLabel { background: transparent; }
QWidget#TransparentBox { background: transparent; }
#PageTitle { font-size: 22px; font-weight: 700; }
#PageSub { color: $muted; }
#CardTitle { color: $muted; font-size: 11px; font-weight: 700; letter-spacing: 1px; }
#CardBadge {
    background: $surface2; color: $accent; border: 1px solid $border;
    border-radius: 6px; padding: 2px 7px; font-size: 10px; font-weight: 700;
    letter-spacing: 0.8px;
}
#StateLabel { font-size: 18px; font-weight: 700; }
#Muted { color: $muted; background: transparent; }
#BigText { font-size: 17px; font-weight: 600; }
#ResultText {
    font-size: 15px; font-weight: 600;
    font-family: "Cascadia Code", "Consolas", "Segoe UI", "Noto Sans Arabic", monospace;
}
#ResultText[status="ok"] { color: $success; }
#ResultText[status="fail"] { color: $danger; }
#FlowArrow {
    background: $surface2; color: $accent; border: 1px solid $border;
    border-radius: 14px; font-weight: 700; font-size: 14px;
}

/* ---------- command stack (LIFO) ---------- */
QScrollArea#StackScroll { background: transparent; border: none; }
QWidget#StackScrollContent { background: transparent; }
QFrame#StackFrame {
    background: $surface2; border: 1px solid $border; border-radius: 10px;
}
QFrame#StackFrame[top="true"] {
    background: $surface_top; border: 1px solid $accent;
}
QFrame#StackFrame[top="true"][ok="false"] {
    border: 1px solid $danger;
}
QFrame#StackFrame QLabel { background: transparent; }
#StackIndex {
    color: $muted; font-size: 11px; font-weight: 700;
    font-family: "Cascadia Code", "Consolas", monospace;
}
#TopBadge {
    background: $accent; color: #FFFFFF; border-radius: 4px;
    padding: 1px 6px; font-size: 9px; font-weight: 800; letter-spacing: 0.6px;
}
#StackCmd { color: $text; font-size: 13px; font-weight: 600; }
#StackRes {
    color: $muted; font-size: 12px;
    font-family: "Cascadia Code", "Consolas", "Segoe UI", "Noto Sans Arabic", monospace;
}
#StackTime { color: $muted; font-size: 11px; }
#StackStatus { font-size: 13px; font-weight: 800; }
#StackStatus[ok="true"] { color: $success; }
#StackStatus[ok="false"] { color: $danger; }

/* ---------- buttons ---------- */
QPushButton {
    background: $surface2; border: 1px solid $border; border-radius: 9px;
    padding: 8px 16px; font-weight: 600;
}
QPushButton:hover { border-color: $accent; }
QPushButton:pressed { background: $selection; }
QPushButton:disabled { color: $muted; border-color: $border; background: $surface; }
QPushButton[variant="primary"] {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 $accent_grad_start, stop:1 $accent_grad_end);
    color: $accent_text; border: none;
}
QPushButton[variant="primary"]:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 $accent_grad_hover_start, stop:1 $accent_grad_hover_end);
}
QPushButton[variant="primary"]:disabled { background: $border; color: $muted; }
QPushButton[variant="danger"] { background: $danger; color: #FFFFFF; border: none; }
QPushButton[variant="danger"]:hover { background: $danger; }
QPushButton#MicButton { font-size: 14px; padding: 11px 28px; border-radius: 12px; }
QPushButton#MicButton[listening="true"] { background: $danger; }

/* ---------- inputs ---------- */
QLineEdit, QComboBox {
    background: $surface2; border: 1px solid $border; border-radius: 9px;
    padding: 8px 12px; selection-background-color: $accent;
}
QLineEdit:focus, QComboBox:focus { border-color: $accent; }
QComboBox::drop-down { border: none; width: 24px; }
QComboBox QAbstractItemView {
    background: $surface; border: 1px solid $border; selection-background-color: $selection;
    selection-color: $text; outline: none;
}
QCheckBox { spacing: 10px; background: transparent; }
QCheckBox::indicator { width: 18px; height: 18px; border-radius: 5px;
    border: 1px solid $border; background: $surface2; }
QCheckBox::indicator:checked { background: $accent; border-color: $accent; image: url($check_icon); }
QSlider::groove:horizontal { height: 6px; background: $surface2; border-radius: 3px; }
QSlider::sub-page:horizontal { background: $accent; border-radius: 3px; }
QSlider::handle:horizontal { background: $text; width: 16px; margin: -6px 0; border-radius: 8px; }

/* ---------- progress ---------- */
QProgressBar { background: $surface2; border: none; border-radius: 5px; height: 10px;
    text-align: center; color: transparent; }
QProgressBar::chunk { background: $accent; border-radius: 5px; }
QProgressBar[level="high"]::chunk { background: $danger; }
QProgressBar[level="mid"]::chunk { background: $warning; }

/* ---------- lists / tables / trees ---------- */
QTableView, QTreeWidget, QListWidget {
    background: $surface; alternate-background-color: $surface2; border: 1px solid $border;
    border-radius: 10px; gridline-color: transparent; outline: none;
    selection-background-color: $selection; selection-color: $text;
}
QTableView::item, QTreeWidget::item, QListWidget::item { padding: 6px 8px; border: none; }
QListWidget#RecentList { border: none; background: transparent; }
QListWidget#RecentList::item { border-bottom: 1px solid $border; padding: 8px 4px; }
QHeaderView::section {
    background: $surface2; color: $muted; border: none; border-bottom: 1px solid $border;
    padding: 8px; font-weight: 700;
}
QTableCornerButton::section { background: $surface2; border: none; }

/* ---------- group boxes (settings) ---------- */
QGroupBox {
    background: $surface; border: 1px solid $border; border-radius: 14px;
    margin-top: 16px; padding: 20px 16px 14px 16px; font-weight: 700;
}
QGroupBox::title {
    subcontrol-origin: margin; left: 16px; padding: 2px 8px; color: $muted;
    background: $surface; border: 1px solid $border; border-radius: 6px;
}
QGroupBox QLabel, QGroupBox QCheckBox { background: transparent; font-weight: 400; }

/* ---------- scrollbars ---------- */
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: $border; border-radius: 4px; min-height: 28px; }
QScrollBar::handle:vertical:hover { background: $muted; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar:horizontal { background: transparent; height: 8px; margin: 2px; }
QScrollBar::handle:horizontal { background: $border; border-radius: 4px; min-width: 28px; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }

QMessageBox { background: $bg; }
""")


def current_theme_name() -> str:
    return _CURRENT_THEME


def current_palette() -> dict:
    return PALETTES.get(_CURRENT_THEME, PALETTES["dark"])


def is_dark_theme() -> bool:
    return _CURRENT_THEME != "light"


def _check_icon_path() -> str:
    """Draw the white check mark once and return its path (QSS needs a file)."""
    path = Path(tempfile.gettempdir()) / "mindstack_check.png"
    if not path.exists():
        pm = QPixmap(18, 18)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        pen = QPen(QColor("white"), 2.4)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        p.drawPolyline([QPointF(4.5, 9.5), QPointF(7.8, 12.8), QPointF(13.5, 5.8)])
        p.end()
        pm.save(str(path))
    return path.as_posix()


def apply_theme(app: QApplication, name: str) -> dict:
    global _CURRENT_THEME
    _CURRENT_THEME = name if name in PALETTES else "dark"
    palette = PALETTES[_CURRENT_THEME]
    app.setStyleSheet(_QSS.substitute(palette, check_icon=_check_icon_path()))
    return palette


def setup_fonts(app: QApplication) -> None:
    """Pick the first installed family that also renders Arabic well."""
    from PySide6.QtGui import QFontDatabase

    available = set(QFontDatabase.families())
    for family in ("Segoe UI", "Cairo", "Noto Sans Arabic", "Noto Sans", "Ubuntu", "DejaVu Sans"):
        if family in available:
            font = QFont(family)
            font.setPointSize(10)
            app.setFont(font)
            return


def repolish(widget: QWidget) -> None:
    """Re-apply the stylesheet after a dynamic property changed."""
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
    widget.update()
