# MindStack NLP (Qwen2.5)

Turns recognized speech (English / Arabic) into one structured executor action.

```
mic -> stt (Whisper) -> nlp.intent.understand(text) -> executor -> tts
```

## How it works

1. **`rules.py`**: instant path for short harmless commands ("ارفع الصوت", "open calculator", "what time is it"). No model call, milliseconds. Dangerous actions (delete, shutdown, restart, logout) are never handled here.
2. **`qwen_backend.py`**: everything else goes to Qwen2.5 through llama.cpp on CPU. Output is forced into the JSON schema (constrained decoding), so it is always valid JSON and can never contain keys such as `confirmed` or `command`.
3. **`schema.py`**: after generation, unknown keys are dropped and required fields are checked per action. Anything unusable becomes `{"action": "unknown"}`.

Dangerous actions still go through the executor's `confirmed=True` step. The model cannot approve its own action.

## Install

From the project root (`setup.sh` does all of this):

```bash
sudo apt install -y build-essential cmake
source venv/bin/activate
pip install -r requirements.txt     # builds llama-cpp-python, takes a few minutes
python3 -m nlp.download_model       # about 1 GB, one time
```

## Choosing the model size

| Size | Disk | Notes |
|------|------|-------|
| `1.5b` (default) | ~1 GB | Fits the 4 GB VM. Fast. Weaker Arabic. |
| `3b` | ~2 GB | Better Arabic and file names. Slower. Give the VM 6 GB RAM if possible. |

```bash
export MINDSTACK_QWEN_SIZE=3b
python3 -m nlp.download_model
```

Other settings (environment variables): `MINDSTACK_QWEN_THREADS`, `MINDSTACK_QWEN_CTX`, `MINDSTACK_QWEN_PATH`, `MINDSTACK_USE_RULES=0` (send everything to the model).

## Use

```python
from nlp.intent import understand
understand("اعمل فولدر اسمه College")   # {"action": "create_folder", "path": "College"}
```

`main.py` and the GUI backend already call `nlp.intent.understand`.

## Adding a new action

1. Add the handler in `executor/executor.py`.
2. Add it to `ACTIONS` in `nlp/schema.py` (a test fails if the two lists differ).
3. Optionally add an example in `prompt.py`, or a rule in `rules.py` if it is harmless and common.

## Tests

```bash
python3 -m unittest nlp.test_nlp -v                       # no model needed
MINDSTACK_REAL_MODEL=1 python3 -m unittest nlp.test_nlp -v  # real model, after download
```
