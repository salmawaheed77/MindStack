import os
import queue
import re
import shutil
import time
import warnings
from collections import deque

import numpy as np
import sounddevice as sd

try:
    from faster_whisper import WhisperModel
    _FAST = True
except Exception:
    WhisperModel = None
    _FAST = False
    import whisper
    if shutil.which("ffmpeg") is None:
        raise RuntimeError(
            "FFmpeg is not installed (needed by openai-whisper). "
            "Better: pip install faster-whisper"
        )

warnings.filterwarnings("ignore", message="FP16 is not supported on CPU")

SAMPLE_RATE = 16000

MODEL_NAME = os.environ.get("MINDSTACK_WHISPER", "small")

ALLOWED_LANGUAGES = ("ar", "en")

_LANG_ENV = os.environ.get("MINDSTACK_LANG", "auto").strip().lower()
DEFAULT_LANGUAGE = _LANG_ENV if _LANG_ENV in ALLOWED_LANGUAGES else None

BEAM_SIZE = int(os.environ.get("MINDSTACK_BEAM", "1"))

_RESHAPE_ENV = os.environ.get("MINDSTACK_RESHAPE", "")
RESHAPE = (_RESHAPE_ENV == "1") if _RESHAPE_ENV in ("0", "1") else (os.name == "nt")


def _show(text):
    if not RESHAPE or not text:
        return text
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(text))
    except Exception:
        return text


def _cpu_threads():
    env = os.environ.get("MINDSTACK_THREADS", "4")
    if env and env.isdigit():
        return max(1, int(env))
    try:
        return max(1, len(os.sched_getaffinity(0)))
    except Exception:
        return os.cpu_count() or 4


_models = {}


def _get_model(model_name=None):
    model_name = model_name or MODEL_NAME
    if model_name not in _models:
        if _FAST:
            model = WhisperModel(
                model_name, device="cpu", compute_type="int8",
                cpu_threads=_cpu_threads())
            try:
                segs, _ = model.transcribe(
                    np.zeros(SAMPLE_RATE, dtype=np.float32), beam_size=1)
                list(segs)
            except Exception:
                pass
            _models[model_name] = model
        else:
            path = os.path.expanduser(f"~/.cache/whisper/{model_name}.pt")
            _models[model_name] = whisper.load_model(
                path if os.path.isfile(path) else model_name)
    return _models[model_name]


COMMAND_HINT = "ستاك. Stack."

_extra_hint = ""


def set_hint_words(words):
    global _extra_hint
    words = [w for w in (words or []) if w]
    _extra_hint = (" " + ". ".join(words) + ".") if words else ""


WAKE_WORDS = ["ستاك", "استاك", "ستك", "ستيك", "stack", "stak", "stuck"]


def _dedupe(text):
    pieces = [p.strip() for p in re.split(r"[،,.!؟?]+", text) if p.strip()]
    out = []
    for p in pieces:
        if out and p == out[-1]:
            continue
        out.append(p)
    return "، ".join(out)


def _run_model(audio, language=None, model_name=None):
    if language is None:
        language = DEFAULT_LANGUAGE
    model = _get_model(model_name)
    _t0 = time.perf_counter()
    if _FAST:
        def _transcribe(lang):
            return model.transcribe(
                audio,
                language=lang,
                task="transcribe",
                beam_size=BEAM_SIZE,
                temperature=0.0,
                condition_on_previous_text=False,
                initial_prompt=COMMAND_HINT + _extra_hint,
                no_speech_threshold=0.5,
                without_timestamps=True,
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=300),
            )

        segments, info = _transcribe(language)
        if language is None and info.language not in ALLOWED_LANGUAGES:
            probs = dict(getattr(info, "all_language_probs", None) or [])
            best = max(ALLOWED_LANGUAGES, key=lambda l: probs.get(l, 0.0))
            segments, info = _transcribe(best)
        text = " ".join(s.text.strip() for s in segments)
    else:
        result = model.transcribe(
            audio,
            fp16=False,
            language=language,
            task="transcribe",
            initial_prompt=COMMAND_HINT + _extra_hint,
            temperature=0,
            condition_on_previous_text=False,
            no_speech_threshold=0.5,
        )
        text = result["text"]
    _dur = f"{len(audio) / SAMPLE_RATE:.1f}s" if isinstance(audio, np.ndarray) else "file"
    print(f"[stt] {time.perf_counter() - _t0:.1f}s  audio={_dur}  "
          f"backend={'faster-whisper' if _FAST else 'openai-whisper (SLOW)'}  "
          f"model={model_name or MODEL_NAME}  threads={_cpu_threads()}  "
          f"beam={BEAM_SIZE}  lang={language or 'auto'}")
    return _dedupe(text.strip())


def transcribe_audio(audio_path, language=None, model_name=None):
    if not os.path.isfile(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    return _run_model(audio_path, language, model_name)


def _transcribe_array(audio, language=None):
    return _run_model(audio, language)


def extract_command(text):
    t = text.strip().lower()
    t = re.sub(r"^[\s,،.!؟?]+", "", t)
    for w in WAKE_WORDS:
        if t.startswith(w):
            return t[len(w):].strip(" ,،.!؟?")
    return None


BLOCK_SECONDS = 0.03
BLOCK_SIZE = int(SAMPLE_RATE * BLOCK_SECONDS)

END_SILENCE_SECONDS = float(os.environ.get("MINDSTACK_SILENCE", "1"))
END_SILENCE_BLOCKS = max(1, int(END_SILENCE_SECONDS / BLOCK_SECONDS))

START_BLOCKS = 3
PRE_ROLL_BLOCKS = 10
MIN_SPEECH_SECONDS = 0.3

START_FACTOR = 3.0
STOP_FACTOR = 1.8
MIN_START_LEVEL = 0.012
MIN_STOP_LEVEL = 0.007


def _rms(block):
    return float(np.sqrt(np.mean(block ** 2)))


class _Mic:
    def __init__(self, device=None):
        self.device = device or None
        self.queue = queue.Queue()
        self.stream = None
        self.src_rate = SAMPLE_RATE
        self.active = False
        self.noise = None

    def _callback(self, indata, frames, time_info, status):
        if not self.active:
            return
        block = indata[:, 0].copy()
        if self.src_rate != SAMPLE_RATE:
            block = np.interp(
                np.linspace(0, len(block) - 1, BLOCK_SIZE),
                np.arange(len(block)), block).astype(np.float32)
        self.queue.put(block)

    def _open(self, rate):
        self.src_rate = rate
        stream = sd.InputStream(
            samplerate=rate, channels=1, dtype="float32",
            blocksize=int(rate * BLOCK_SECONDS), device=self.device,
            callback=self._callback)
        stream.start()
        self.stream = stream

    def start(self):
        if self.stream is not None:
            return
        try:
            self._open(SAMPLE_RATE)
        except Exception:
            info = sd.query_devices(self.device, "input")
            self._open(int(info["default_samplerate"]))

    def activate(self):
        self.start()
        while True:
            try:
                self.queue.get_nowait()
            except queue.Empty:
                break
        self.active = True
        if self.noise is None:
            levels = []
            for _ in range(17):
                levels.append(_rms(self.queue.get()))
            self.noise = float(np.median(levels))

    def deactivate(self):
        self.active = False


_mic = None


def _get_mic(device=None):
    global _mic
    if _mic is None:
        _mic = _Mic(device)
    return _mic


def _capture(mic, wait_seconds=None, should_stop=None):
    pre = deque(maxlen=PRE_ROLL_BLOCKS)
    blocks = []
    started = False
    loud_run = 0
    silent = 0
    t0 = time.time()

    while True:
        if should_stop and should_stop():
           return None
        try:
            data = mic.queue.get(timeout=0.5)
        except queue.Empty:
            if wait_seconds and not started and time.time() - t0 > wait_seconds:
                return None
            continue
        level = _rms(data)
        noise = mic.noise

        if not started:
            pre.append(data)
            if level > max(MIN_START_LEVEL, noise * START_FACTOR):
                loud_run += 1
                if loud_run >= START_BLOCKS:
                    started = True
                    blocks = list(pre)
                    silent = 0
            else:
                loud_run = 0
                mic.noise = 0.97 * noise + 0.03 * level
                if wait_seconds and time.time() - t0 > wait_seconds:
                    return None
            continue

        blocks.append(data)
        if level > max(MIN_STOP_LEVEL, noise * STOP_FACTOR):
            silent = 0
        else:
            silent += 1
        if silent >= END_SILENCE_BLOCKS:
            break

    keep = max(1, len(blocks) - max(0, silent - 2))
    audio = np.concatenate(blocks[:keep])
    if len(audio) < SAMPLE_RATE * MIN_SPEECH_SECONDS:
        return None
    peak = float(np.max(np.abs(audio)))
    if peak < 0.01:
        return None
    return audio / peak * 0.9


def listen_and_transcribe(seconds=None, device=None, language=None):
    _get_model()
    mic = _get_mic(device)
    print("Listening... speak now.")
    try:
        mic.activate()
        audio = _capture(mic, wait_seconds=seconds)
    finally:
        mic.deactivate()
    if audio is None:
        print("I did not hear any speech.")
        return ""
    print("Processing...")
    text = _transcribe_array(audio, language)
    print(f"Heard: {_show(text)}")
    return text


def listen_for_wake_word(chunk_seconds=4, device=None, language=None,
                         should_stop=None):
    _get_model()
    mic = _get_mic(device)
    print(f"Waiting for wake word: {_show('ستاك')} / Stack")
    try:
        mic.activate()
        while True:
            audio = _capture(mic, should_stop=should_stop)
            if audio is None:
                if should_stop and should_stop():
                    return None
                continue

            mic.deactivate()
            text = _transcribe_array(audio, language)
            mic.activate()
            if not text:
                continue
            print(f"Heard: {_show(text)}")

            command = extract_command(text)
            if command is None:
                continue
            if command:
                return command

            print("Yes? Say your command...")
            audio = _capture(mic, should_stop=should_stop)
            if audio is None:
                continue
            mic.deactivate()
            text = _transcribe_array(audio, language)
            rest = extract_command(text)
            return text if rest is None else rest
    finally:
        mic.deactivate()


if __name__ == "__main__":
    print("Say the wake word (Stack / ستاك) followed by a command. Ctrl+C to quit.")
    while True:
        cmd = listen_for_wake_word()
        print(f">>> COMMAND: {_show(cmd or '')}\n")
