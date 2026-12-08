"""Home: 3D MindStack status, pipeline, recognized command/result, quick input, stats & stack."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..controller import Controller
from ..state import STATE_INFO, AppState
from ..theme import current_palette, is_dark_theme, repolish
from ..widgets.command_stack import CommandStackWidget
from ..widgets.common import Card
from ..widgets.status_orb import StackPipelineBar, StatusOrb
from ..widgets.system_stats import SystemStats


class HeroBrandBanner(QWidget):
    """Floating MindStack wordmark right under the brain, with levitation shadow & OS bus."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(74)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setStyleSheet("background: transparent;")

        self._state = AppState.IDLE
        self._phase = 0.0
        self._boot_ticks = 0

        self._timer = QTimer(self)
        self._timer.setInterval(35)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    @property
    def _revealed_chars(self) -> int:
        return min(9, max(1, 1 + self._boot_ticks // 2))

    def set_state(self, state: AppState) -> None:
        if state is not self._state:
            self._state = state
            self.update()

    def _tick(self) -> None:
        if self._boot_ticks < 20:
            self._boot_ticks += 1
        step = (
            0.014 if self._state is AppState.PROCESSING
            else 0.010 if self._state in (AppState.LISTENING, AppState.SPEAKING, AppState.ERROR)
            else 0.0065
        )
        self._phase = (self._phase + step) % 1.0
        self.update()

    def paintEvent(self, _event) -> None:
        pal = current_palette()
        dark = is_dark_theme()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w = float(self.width())
        px_size = 42 if w >= 415 else 34
        font = QFont(self.font())
        font.setWeight(QFont.Black)
        font.setPixelSize(px_size)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 1.2)

        fm = QFontMetricsF(font)
        w_mind = fm.horizontalAdvance("Mind")
        w_stack = fm.horizontalAdvance("Stack")
        total_w = w_mind + w_stack
        start_x = (w - total_w) / 2.0
        y_base_rest = 42.0 if w >= 415 else 36.0
        t_rad = 2.0 * math.pi * self._phase

        # Gentle vertical levitation motion ("floating under the brain")
        float_y = math.sin(t_rad) * 3.5
        y_base = y_base_rest + float_y
        lift = (3.5 - float_y) / 7.0  # 1.0 at peak height, 0.0 at lowest point

        # 1. Breathing violet radial aura behind floating wordmark
        breath = 0.85 + 0.15 * math.sin(t_rad)
        aura_rx = max(145.0, total_w * 0.72)
        aura_ry = 28.0
        aura_c = QPointF(w / 2.0, y_base - fm.ascent() * 0.36)
        aura = QRadialGradient(aura_c, aura_rx)
        a0 = QColor(pal["accent"])
        a0.setAlpha(int((76 if dark else 34) * breath))
        a1 = QColor(pal["accent"])
        a1.setAlpha(0)
        aura.setColorAt(0.0, a0)
        aura.setColorAt(1.0, a1)
        p.save()
        p.translate(aura_c)
        p.scale(1.0, aura_ry / aura_rx)
        p.translate(-aura_c)
        p.setPen(Qt.NoPen)
        p.setBrush(aura)
        p.drawEllipse(aura_c, aura_rx, aura_rx)
        p.restore()

        # Soft ground-glow levitation shadow directly beneath the floating text
        y_shadow = y_base_rest + 8.0
        sh_rx = max(90.0, total_w * (0.58 - 0.12 * lift))
        sh_ry = 4.5
        sh_c = QPointF(w / 2.0, y_shadow)
        lev_grad = QRadialGradient(sh_c, sh_rx)
        lg0 = QColor(pal["accent"])
        lg0.setAlpha(int((72 - 26 * lift) if dark else (40 - 14 * lift)))
        lg1 = QColor(pal["accent"])
        lg1.setAlpha(0)
        lev_grad.setColorAt(0.0, lg0)
        lev_grad.setColorAt(1.0, lg1)
        p.save()
        p.translate(sh_c)
        p.scale(1.0, sh_ry / sh_rx)
        p.translate(-sh_c)
        p.setPen(Qt.NoPen)
        p.setBrush(lev_grad)
        p.drawEllipse(sh_c, sh_rx, sh_rx)
        p.restore()

        # Linux shell prompt chevron '>' on the left of floating MindStack
        chev_col = QColor("#38BDF8" if dark else "#0284C7")
        chev_col.setAlpha(int((185 + 65 * math.sin(t_rad)) if dark else 220))
        chev_mid_y = y_base - fm.ascent() * 0.36
        chev_x = start_x - (21.0 if w >= 415 else 17.0)
        chev_sz = 8.2 if w >= 415 else 6.8
        chev_path = QPainterPath()
        chev_path.moveTo(QPointF(chev_x, chev_mid_y - chev_sz))
        chev_path.lineTo(QPointF(chev_x + chev_sz * 1.15, chev_mid_y))
        chev_path.lineTo(QPointF(chev_x, chev_mid_y + chev_sz))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(chev_col, 2.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(chev_path)

        # Startup boot-typing reveal (0 -> 9 chars smoothly in place)
        n_chars = self._revealed_chars
        mind_txt = "Mind"[:min(n_chars, 4)]
        stack_txt = "Stack"[:max(0, n_chars - 4)]

        path_mind = QPainterPath()
        if mind_txt:
            path_mind.addText(QPointF(start_x, y_base), font, mind_txt)

        path_stack = QPainterPath()
        if stack_txt:
            path_stack.addText(QPointF(start_x + w_mind, y_base), font, stack_txt)

        # Subtle drop shadow in dark mode for crisp legibility
        if dark:
            shadow = QColor("#030712")
            shadow.setAlpha(155)
            p.save()
            p.translate(0.0, 2.5)
            p.setPen(Qt.NoPen)
            p.setBrush(shadow)
            if mind_txt:
                p.drawPath(path_mind)
            if stack_txt:
                p.drawPath(path_stack)
            p.restore()

        # Fill "Mind"
        p.setPen(Qt.NoPen)
        if mind_txt:
            p.setBrush(QColor("#FFFFFF" if dark else "#0F1B33"))
            p.drawPath(path_mind)

        # Fill "Stack" with vivid electric-blue gradient + gentle moving shimmer highlight
        s_x0 = start_x + w_mind
        if stack_txt:
            s_grad = QLinearGradient(s_x0, y_base - fm.ascent(), start_x + total_w, y_base)
            if dark:
                s_grad.setColorAt(0.0, QColor("#60A5FA"))
                s_grad.setColorAt(0.5, QColor("#38BDF8"))
                s_grad.setColorAt(1.0, QColor("#2563EB"))
            else:
                s_grad.setColorAt(0.0, QColor("#1D4ED8"))
                s_grad.setColorAt(0.5, QColor("#0284C7"))
                s_grad.setColorAt(1.0, QColor("#0EA5E9"))
            p.setBrush(s_grad)
            p.drawPath(path_stack)

            shimmer_pos = (self._phase * 1.45) % 1.45 - 0.22
            sh_cx = s_x0 + w_stack * shimmer_pos
            sh_span = max(32.0, w_stack * 0.34)
            sh_grad = QLinearGradient(sh_cx - sh_span, y_base, sh_cx + sh_span, y_base - fm.ascent() * 0.4)
            sh_clear = QColor("#FFFFFF")
            sh_clear.setAlpha(0)
            sh_peak = QColor("#FFFFFF" if dark else "#BAE6FD")
            sh_peak.setAlpha(125 if dark else 110)
            sh_grad.setColorAt(0.0, sh_clear)
            sh_grad.setColorAt(0.5, sh_peak)
            sh_grad.setColorAt(1.0, sh_clear)
            p.setBrush(sh_grad)
            p.drawPath(path_stack)
# 2. Smooth blinking Linux terminal cursor following floating text
        cur_alpha = 1.0 if n_chars < 9 else (0.18 + 0.82 * (0.5 + 0.5 * math.sin(2.0 * t_rad)))
        cur_col = QColor("#BAE6FD" if dark else "#0284C7")
        cur_col.setAlpha(int(235 * cur_alpha))
        cur_h = fm.ascent() * 0.76
        cur_y = y_base - cur_h + 1.0
        cur_x = start_x + fm.horizontalAdvance(mind_txt + stack_txt) + 6.0
        p.setBrush(cur_col)
        p.drawRoundedRect(QRectF(cur_x, cur_y, 3.2, cur_h), 1.6, 1.6)

        # 3. Animated OS Syscall Bus anchored below the floating shadow
        bar_w = max(110.0, min(195.0, w - 190.0))
        bar_x = (w - bar_w) / 2.0
        y_bar = self.height() - 12.0

        track_grad = QLinearGradient(bar_x, y_bar, bar_x + bar_w, y_bar)
        t_edge = QColor(pal["border"])
        t_edge.setAlpha(120)
        t_mid = QColor(pal["accent"])
        t_mid.setAlpha(185)
        track_grad.setColorAt(0.0, t_edge)
        track_grad.setColorAt(0.5, t_mid)
        track_grad.setColorAt(1.0, t_edge)
        p.setBrush(track_grad)
        p.drawRoundedRect(QRectF(bar_x, y_bar, bar_w, 2.4), 1.2, 1.2)

        if self._state is AppState.SPEAKING:
            pkt_col = QColor(pal["success"])
            reverse = True
            pkt_count = 1
        elif self._state is AppState.ERROR:
            pkt_col = QColor(pal["danger"])
            reverse = False
            pkt_count = 1
        elif self._state is AppState.PROCESSING:
            pkt_col = QColor("#60A5FA" if dark else pal["accent"])
            reverse = False
            pkt_count = 2
        elif self._state is AppState.LISTENING:
            pkt_col = QColor("#38BDF8" if dark else pal["accent"])
            reverse = False
            pkt_count = 1
        else:
            pkt_col = QColor(pal["accent"])
            reverse = False
            pkt_count = 1

        left_arrive = 0.0
        right_arrive = 0.0
        tail_len = 26.0
        for p_i in range(pkt_count):
            u = (self._phase + p_i / pkt_count) % 1.0
            pos_u = (1.0 - u) if reverse else u
            px = bar_x + bar_w * pos_u

            if pos_u < 0.14:
                left_arrive = max(left_arrive, 1.0 - pos_u / 0.14)
            if pos_u > 0.86:
                right_arrive = max(right_arrive, (pos_u - 0.86) / 0.14)

            tail_start = min(bar_x + bar_w, px + tail_len) if reverse else max(bar_x, px - tail_len)
            tail_grad = QLinearGradient(tail_start, y_bar, px, y_bar)
            c_tail0 = QColor(pkt_col)
            c_tail0.setAlpha(0)
            c_tail1 = QColor("#FFFFFF" if dark else pkt_col.name())
            c_tail1.setAlpha(235)
            tail_grad.setColorAt(0.0, c_tail0)
            tail_grad.setColorAt(1.0, c_tail1)
            p.setPen(QPen(tail_grad, 2.4, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(tail_start, y_bar + 1.2), QPointF(px, y_bar + 1.2))

            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#FFFFFF" if dark else pkt_col.name()))
            p.drawEllipse(QPointF(px, y_bar + 1.2), 2.6, 2.6)

        for end_x, arrive in ((bar_x - 3.0, left_arrive), (bar_x + bar_w + 3.0, right_arrive)):
            dot_c = QColor(pkt_col if arrive > 0.1 else pal["accent"])
            dot_c.setAlpha(int(140 + 115 * arrive))
            p.setPen(Qt.NoPen)
            p.setBrush(dot_c)
            r_dot = 2.3 + 1.3 * arrive
            p.drawEllipse(QPointF(end_x, y_bar + 1.2), r_dot, r_dot)

        if w >= 320:
            tag_font = QFont(self.font())
            tag_font.setFamily("Cascadia Code")
            tag_font.setPixelSize(9)
            tag_font.setBold(True)
            tag_font.setLetterSpacing(QFont.AbsoluteSpacing, 0.7)
            p.setFont(tag_font)

            left_col = QColor(pkt_col if left_arrive > 0.25 else pal["muted"])
            p.setPen(left_col)
            p.drawText(
                QRectF(0.0, y_bar - 6.0, bar_x - 10.0, 14.0),
                Qt.AlignRight | Qt.AlignVCenter,
                "USER SPACE",
            )
            right_col = QColor(pkt_col if right_arrive > 0.25 else pal["muted"])
            p.setPen(right_col)
            p.drawText(
                QRectF(bar_x + bar_w + 10.0, y_bar - 6.0, max(64.0, w - (bar_x + bar_w + 10.0)), 14.0),
                Qt.AlignLeft | Qt.AlignVCenter,
                "LINUX OS",
            )

        p.end()


class HomePage(QWidget):
    def __init__(self, controller: Controller, parent=None):
        super().__init__(parent)
        self.ctl = controller

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 16, 22, 16)
        root.setSpacing(12)

        cols = QHBoxLayout()
        cols.setSpacing(14)
        root.addLayout(cols, 1)

        left = QVBoxLayout()
        left.setSpacing(10)
        cols.addLayout(left, 3)
        right = QVBoxLayout()
        right.setSpacing(10)
        cols.addLayout(right, 2)

        # ---- hero stack card -------------------------------------------------
        status = Card(stacked=True)
        status.body.setContentsMargins(18, 12, 18, 18)
        status.body.setSpacing(4)
        self.orb = StatusOrb()
       # hands-free: the orb no longer toggles listening
        # self.orb.clicked.connect(self.ctl.toggle_listening)
        self.hero_banner = HeroBrandBanner()


        self.pipeline = StackPipelineBar()
        self.state_label = QLabel()
        self.state_label.setObjectName("StateLabel")
        self.state_label.setAlignment(Qt.AlignCenter)
        self.hint_label = QLabel()
        self.hint_label.setObjectName("Muted")
        self.hint_label.setAlignment(Qt.AlignCenter)
        self.hint_label.setWordWrap(True)

        self.mic_button = QPushButton()
        self.mic_button.setObjectName("MicButton")
        self.mic_button.setProperty("variant", "primary")
        self.mic_button.setCursor(Qt.PointingHandCursor)
        # hands-free: always listening for "Stack", so the button is hidden
        # self.mic_button.clicked.connect(self.ctl.toggle_listening)
        self.mic_button.hide()
        status.body.addWidget(self.orb, 1)
        status.body.addWidget(self.hero_banner)
        status.body.addWidget(self.pipeline)
        status.body.addWidget(self.state_label)
        status.body.addWidget(self.hint_label)
        status.body.addSpacing(4)
        status.body.addWidget(self.mic_button, 0, Qt.AlignHCenter)
        left.addWidget(status, 1)

        # ---- command -> result -----------------------------------------------
        io_row = QHBoxLayout()
        io_row.setSpacing(8)

        cmd_card = Card("Command", badge="VOICE IN")
        self.cmd_label = QLabel("—")
        self.cmd_label.setObjectName("BigText")
        self.cmd_label.setWordWrap(True)
        self.cmd_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        cmd_card.body.addWidget(self.cmd_label)

        arrow = QLabel("→")
        arrow.setObjectName("FlowArrow")
        arrow.setFixedSize(28, 28)
        arrow.setAlignment(Qt.AlignCenter)

        res_card = Card("Result", badge="LINUX OUT")
        self.result_label = QLabel("—")
        self.result_label.setObjectName("ResultText")
        self.result_label.setWordWrap(True)
        self.result_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        res_card.body.addWidget(self.result_label)

        io_row.addWidget(cmd_card, 1)
        io_row.addWidget(arrow, 0, Qt.AlignVCenter)
        io_row.addWidget(res_card, 1)
        left.addLayout(io_row)

        # ---- typed command ---------------------------------------------------
        type_card = Card("Type a command", badge="CLI · NO MIC")
        row = QHBoxLayout()
        row.setSpacing(8)
        self.input = QLineEdit()
        self.input.setPlaceholderText("$ open browser   /   show cpu usage")
        self.input.returnPressed.connect(self._send_text)
        send = QPushButton("Send")
        send.setProperty("variant", "primary")
        send.setCursor(Qt.PointingHandCursor)
        send.clicked.connect(self._send_text)
        row.addWidget(self.input, 1)
        row.addWidget(send)
        type_card.body.addLayout(row)
        left.addWidget(type_card)
# ---- right column ----------------------------------------------------
        stats_card = Card("Hardware stack", badge="LIVE")
        self.stats = SystemStats()
        stats_card.body.addWidget(self.stats)
        right.addWidget(stats_card)

        stack_card = Card("Command stack", badge="LIFO")
        self.command_stack = CommandStackWidget()
        stack_card.body.addWidget(self.command_stack, 1)
        right.addWidget(stack_card, 1)

        # ---- wiring ----------------------------------------------------------
        self.ctl.state_changed.connect(self._on_state)
        self.ctl.command_recognized.connect(self.cmd_label.setText)
        self.ctl.result_ready.connect(self._on_result)
        self.ctl.record_added.connect(self.command_stack.push_record)
        self.ctl.history.modelReset.connect(self.command_stack.clear_frames)

        self.command_stack.set_records(self.ctl.history.records())
        self._on_state(self.ctl.state)

    # ------------------------------------------------------------------ slots
    def _send_text(self) -> None:
        text = self.input.text()
        if text.strip():
            self.input.clear()
            self.ctl.submit_text(text)

    def _on_state(self, state: AppState) -> None:
        title, hint = STATE_INFO[state]
        self.hero_banner.set_state(state)
        self.orb.set_state(state)
        self.pipeline.set_state(state)
        self.state_label.setText(title)
        self.hint_label.setText(hint)

        listening = state is AppState.LISTENING
        self.mic_button.setText("Stop listening" if listening else "Start listening")
        self.mic_button.setProperty("listening", listening)
        repolish(self.mic_button)
        self.mic_button.setEnabled(
            state in (AppState.IDLE, AppState.LISTENING, AppState.ERROR))

        if listening:
            self.cmd_label.setText("…")
            self._set_result("—", None)
        elif state is AppState.PROCESSING:
            self._set_result("Working on it…", None)

    def _on_result(self, message: str, success: bool) -> None:
        self._set_result(message, success)

    def _set_result(self, text: str, success: bool | None) -> None:
        self.result_label.setText(text)
        self.result_label.setProperty(
            "status", "" if success is None else "ok" if success else "fail")
        repolish(self.result_label)
