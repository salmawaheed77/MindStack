"""Runs Qwen2.5 locally through llama.cpp, with JSON-schema constrained decoding.

Constrained decoding means the model physically cannot print anything that is not
valid JSON in our schema, so the executor never receives broken output.
"""
from __future__ import annotations

import json
import logging
import threading
from typing import Optional

from . import config
from .prompt import build_messages
from .schema import JSON_SCHEMA

log = logging.getLogger("mindstack.nlp")


class ModelNotAvailable(RuntimeError):
    """The model file or the llama-cpp-python library is missing."""


class QwenBackend:
    def __init__(self) -> None:
        self._llm = None
        self._lock = threading.Lock()   # llama.cpp is not thread-safe; the GUI uses threads

    def _load(self):
        if self._llm is not None:
            return self._llm
        try:
            from llama_cpp import Llama
        except ImportError as exc:
            raise ModelNotAvailable(
                "llama-cpp-python is not installed. Run: pip install -r requirements.txt"
            ) from exc
        if not config.MODEL_PATH.is_file():
            raise ModelNotAvailable(
                f"Qwen model not found at {config.MODEL_PATH}. "
                "Run: python3 -m nlp.download_model"
            )
        log.info("Loading %s ...", config.MODEL_PATH.name)
        llm = Llama(
            model_path=str(config.MODEL_PATH),
            n_ctx=config.N_CTX,
            n_threads=config.N_THREADS,
            verbose=False,
        )
        try:  # reuse the fixed system prompt + examples between calls (big CPU saving)
            from llama_cpp import LlamaRAMCache
            llm.set_cache(LlamaRAMCache())
        except Exception:
            pass
        self._llm = llm
        return llm

    def warm_up(self) -> None:
        """Load the model now (call once at startup) so the first command is not slow."""
        with self._lock:
            self._load()

    def generate(self, text: str) -> Optional[dict]:
        """Return the model's parsed JSON, or None if it could not be parsed."""
        with self._lock:
            llm = self._load()
            out = llm.create_chat_completion(
                messages=build_messages(text),
                response_format={"type": "json_object", "schema": JSON_SCHEMA},
                temperature=0.0,
                max_tokens=config.MAX_TOKENS,
            )
        content = out["choices"][0]["message"]["content"]
        try:
            return json.loads(content)
        except (json.JSONDecodeError, TypeError):
            log.warning("Model returned invalid JSON: %r", content)
            return None
