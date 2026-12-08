"""Public entry point of the NLP layer.

    from nlp.intent import understand
    understand("turn down the volume")   ->  {"action": "volume_down"}
    understand("وطّي الصوت")             ->  {"action": "volume_down"}

Order of work:
  1. rules.match      instant path for short harmless commands (English + Arabic)
  2. Qwen             everything else, with constrained JSON output
  3. schema.validate  strip unknown keys, check required fields

It never raises for bad or unclear text: it returns {"action": "unknown"}.
If the model is not installed it raises ModelNotAvailable with a clear message,
which main.py and the GUI already show to the user.
"""
from __future__ import annotations

import logging

from . import config, rules
from .qwen_backend import ModelNotAvailable, QwenBackend
from .schema import UNKNOWN, validate

log = logging.getLogger("mindstack.nlp")

_backend = QwenBackend()


def understand(text: str) -> dict:
    if not isinstance(text, str) or not text.strip():
        return dict(UNKNOWN)
    text = text.strip()
    if len(text) > config.MAX_INPUT_CHARS:
        log.warning("Input too long (%d chars), ignored.", len(text))
        return dict(UNKNOWN)

    # Arabic and English are both accepted now (Whisper + Qwen handle both).
    if config.USE_RULES:
        quick = rules.match(text)
        if quick is not None:
            log.info("rule match: %s", quick)
            return quick

    raw = _backend.generate(text)       # may raise ModelNotAvailable
    action = validate(raw)
    log.info("qwen: %r -> %s", text, action)
    return action


def warm_up() -> None:
    """Optional: load the model at startup."""
    _backend.warm_up()


__all__ = ["understand", "warm_up", "ModelNotAvailable"]
