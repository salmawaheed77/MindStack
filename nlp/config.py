"""Settings for the Qwen model. Every value can be overridden by an environment variable."""
from __future__ import annotations

import os
from pathlib import Path

NLP_DIR = Path(__file__).resolve().parent
MODELS_DIR = NLP_DIR / "models"

# Default: 1.5B (about 1 GB, fits the 4 GB VirtualBox VM from docs/SETUP.md).
# For better Arabic try: MINDSTACK_QWEN_SIZE=3b (about 2 GB, slower).
SIZE = os.environ.get("MINDSTACK_QWEN_SIZE", "1.5b").lower()

MODEL_REPO = os.environ.get("MINDSTACK_QWEN_REPO", f"Qwen/Qwen2.5-{SIZE.upper()}-Instruct-GGUF")
MODEL_FILE = os.environ.get("MINDSTACK_QWEN_FILE", f"qwen2.5-{SIZE}-instruct-q4_k_m.gguf")
MODEL_PATH = Path(os.environ.get("MINDSTACK_QWEN_PATH", MODELS_DIR / MODEL_FILE))

N_THREADS = int(os.environ.get("MINDSTACK_QWEN_THREADS", max(1, (os.cpu_count() or 2))))
N_CTX = int(os.environ.get("MINDSTACK_QWEN_CTX", 2048))
MAX_TOKENS = int(os.environ.get("MINDSTACK_QWEN_MAX_TOKENS", 160))
MAX_INPUT_CHARS = 300          # longer voice text is refused, not sent to the model
USE_RULES = os.environ.get("MINDSTACK_USE_RULES", "1") != "0"   # fast path, no LLM
