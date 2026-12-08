"""Download the Qwen2.5 GGUF file into nlp/models/.

    python3 -m nlp.download_model            # 1.5B (default, about 1 GB)
    MINDSTACK_QWEN_SIZE=3b python3 -m nlp.download_model
"""
from __future__ import annotations

import sys

from . import config


def main() -> int:
    try:
        from huggingface_hub import hf_hub_download
    except ImportError:
        print("Install first: pip install huggingface_hub")
        return 1
    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    if config.MODEL_PATH.is_file():
        print(f"Already downloaded: {config.MODEL_PATH}")
        return 0
    print(f"Downloading {config.MODEL_REPO} / {config.MODEL_FILE} ...")
    path = hf_hub_download(
        repo_id=config.MODEL_REPO,
        filename=config.MODEL_FILE,
        local_dir=str(config.MODELS_DIR),
    )
    print(f"Saved to {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
