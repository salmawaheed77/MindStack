"""MindStack full test: does every part work, AND how fast is it?

Put this file in the project root (next to main.py) and run:
    python3 diagnose.py                      # everything
    python3 diagnose.py --no-live            # skip the microphone test
    python3 diagnose.py --models tiny,base,small   # also compare model speeds

Most tests need no speaking: it makes Arabic and English test sentences with
espeak-ng and feeds them to Whisper. Only the last test uses your microphone.
"""
import argparse
import contextlib
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import wave

BASE = os.path.dirname(os.path.abspath(__file__))
results = []          # (status, name, detail)
advice = []


def record(status, name, detail=""):
    icon = {"OK": "✅", "WARN": "⚠️ ", "FAIL": "❌", "INFO": "ℹ️ "}[status]
    print(f"  {icon} {name}" + (f"  -> {detail}" if detail else ""))
    results.append((status, name, detail))


def section(title):
    print(f"\n=== {title} ===")


def safe(name, fn):
    try:
        return fn()
    except Exception as e:
        record("FAIL", name, f"{type(e).__name__}: {str(e)[:120]}")
        traceback.print_exc(limit=3)
        return None


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def find(*candidates):
    for c in candidates:
        p = os.path.join(BASE, *c)
        if os.path.isfile(p):
            return p
    raise FileNotFoundError(" or ".join("/".join(c) for c in candidates))


def rate_seconds(sec, good, ok):
    return "OK" if sec <= good else ("WARN" if sec <= ok else "FAIL")


def ram_gb():
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemTotal"):
                return int(line.split()[1]) / 1024 / 1024
    except OSError:
        pass
    return None


def wav_seconds(path):
    with wave.open(path) as w:
        return w.getnframes() / float(w.getframerate())


def quiet(fn, *a, **k):
    """Run fn while hiding its prints (the [stt] lines etc.)."""
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a, **k)


ap = argparse.ArgumentParser()
ap.add_argument("--no-live", action="store_true", help="skip microphone test")
ap.add_argument("--models", default="", help="compare models, e.g. tiny,base,small")
args = ap.parse_args()

# --------------------------------------------------------------------------- #
section("1. Environment")
cpus = os.cpu_count() or 1
ram = ram_gb()
record("INFO", "Python", f"{sys.version.split()[0]}  venv={sys.prefix}")
record("INFO", "Project folder", BASE)
record("OK" if cpus >= 4 else "WARN", "CPU cores", str(cpus))
if cpus < 4:
    advice.append("Only %d CPU core(s) for the VM. Give it more: VirtualBox > "
                  "Settings > System > Processor (about half your real cores)." % cpus)
if ram:
    record("OK" if ram >= 3.5 else "WARN", "RAM", f"{ram:.1f} GB")
    if ram < 3.5:
        advice.append("Little RAM for the VM. Give it 4 GB or more for the 'small' model.")
for tool in ("ffmpeg", "espeak-ng", "aplay"):
    record("OK" if shutil.which(tool) else "FAIL", f"{tool} installed",
           shutil.which(tool) or "missing (sudo apt install %s)" %
           {"aplay": "alsa-utils"}.get(tool, tool))


def _fw():
    import faster_whisper
    record("OK", "faster-whisper", getattr(faster_whisper, "__version__", "installed"))


safe("faster-whisper", _fw)


def _mic():
    import sounddevice as sd
    dev = sd.query_devices(kind="input")
    with sd.InputStream(samplerate=16000, channels=1, dtype="float32"):
        time.sleep(0.3)
    record("OK", "Microphone", dev["name"])


safe("Microphone", _mic)
print("  MINDSTACK_WHISPER =", os.environ.get("MINDSTACK_WHISPER", "(not set)"))

# --------------------------------------------------------------------------- #
section("2. Loading the project files")
stt = ch = tts = None
def _load_stt():
    global stt
    stt = load(find(("stt", "speech_to_text.py"), ("speech_to_text.py",)),
               "speech_to_text")
    record("OK", "speech_to_text.py",
           f"model={stt.MODEL_NAME} lang={stt.DEFAULT_LANGUAGE or 'auto'} "
           f"beam={getattr(stt, 'BEAM_SIZE', 'old file!')}")
    if not hasattr(stt, "set_hint_words"):
        record("WARN", "speech_to_text.py is an OLD version",
               "copy the newest one into the stt folder")
    if not stt._FAST:
        record("FAIL", "Backend", "openai-whisper (very slow). pip install faster-whisper")
        advice.append("faster-whisper is not being used, so everything is slow. "
                      "Run: pip install faster-whisper")


def _load_ch():
    global ch
    ch = load(find(("stt", "command_helpers.py"), ("command_helpers.py",)),
              "command_helpers")
    record("OK", "command_helpers.py")


def _load_tts():
    global tts
    tts = load(find(("tts", "tts.py"), ("tts.py",)), "tts_module")
    record("OK", "tts.py", "bilingual" if hasattr(tts, "_split_by_language")
           else "OLD version (English only)")
    if not hasattr(tts, "_split_by_language"):
        advice.append("tts.py is the old version: copy the new bilingual one.")


safe("speech_to_text.py", _load_stt)
safe("command_helpers.py", _load_ch)
safe("tts.py", _load_tts)

# --------------------------------------------------------------------------- #
section("3. Whisper: model loading and transcription speed")
tmp = tempfile.mkdtemp(prefix="mindstack_test_")
CLIPS = [
    ("English", "en-us", "stack create a folder named reports"),
    ("Arabic", "ar", "ستاك اعمل فولدر اسمه تقارير"),
]
clip_paths = []

if stt is not None:
    def _model_load():
        t = time.perf_counter()
        print("  loading model (first time downloads it, needs internet)...")
        quiet(stt._get_model)
        sec = time.perf_counter() - t
        record(rate_seconds(sec, 15, 60), f"Model '{stt.MODEL_NAME}' load", f"{sec:.1f}s (once, at startup)")
        return True

    loaded = safe("Model load", _model_load)

    if loaded and shutil.which("espeak-ng"):
        for label, voice, text in CLIPS:
            path = os.path.join(tmp, f"{label}.wav")
            r = subprocess.run(["espeak-ng", "-v", voice, "-s", "150", "-w", path, text],
                               capture_output=True)
            if r.returncode == 0 and os.path.isfile(path) and os.path.getsize(path) > 1000:
                clip_paths.append((label, text, path))
            else:
                record("WARN", f"{label} test clip", f"espeak-ng voice '{voice}' missing")

        stt_times = []
        for label, text, path in clip_paths:
            def _bench(label=label, text=text, path=path):
                dur = wav_seconds(path)
                quiet(stt._run_model, path)           # warm-up, not counted
                times, out = [], ""
                for _ in range(2):
                    t = time.perf_counter()
                    out = quiet(stt._run_model, path)
                    times.append(time.perf_counter() - t)
                avg = sum(times) / len(times)
                stt_times.append(avg)
                cmd = stt.extract_command(out)
                record(rate_seconds(avg, 2.0, 4.0), f"{label} clip ({dur:.1f}s audio)",
                       f"{avg:.2f}s  | heard: {out!r}")
                record("OK" if cmd is not None else "WARN", f"{label} wake word",
                       f"command after wake word = {cmd!r}" if cmd is not None
                       else "wake word NOT recognised in the text above")
            safe(f"{label} clip", _bench)

        if stt_times:
            worst = max(stt_times)
            if worst > 2.0:
                advice.append(
                    "Speech recognition takes %.1fs per sentence. Faster options: "
                    "export MINDSTACK_WHISPER=base  (or tiny), give the VM more CPU "
                    "cores, keep MINDSTACK_BEAM=1." % worst)
# --------------------------------------------------------------------------- #
section("4. Command understanding: correctness and speed")
if ch is not None:
    def _understand():
        cases = [
            ("امسح الفولدر الذي اسمه test", ("delete", "folder", "test")),
            ("delete folder reports", ("delete", "folder", "reports")),
            ("اعمل فولدر اسمه مشروع", ("create", "folder", "مشروع")),
            ("open the file notes", ("open", "file", "notes")),
        ]
        bad = []
        for text, exp in cases:
            r = ch.understand(text)
            got = (r["action"], r["kind"], r["name"])
            if got != exp:
                bad.append((text, got, exp))
        record("OK" if not bad else "FAIL", f"understand() {len(cases) - len(bad)}/{len(cases)} correct",
               "" if not bad else str(bad[0]))
        n = 500
        t = time.perf_counter()
        for _ in range(n):
            ch.understand("امسح الفولدر الذي اسمه تقارير")
        ms = (time.perf_counter() - t) / n * 1000
        record("OK" if ms < 5 else "WARN", "understand() speed", f"{ms:.2f} ms")

    def _resolve():
        d = tempfile.mkdtemp(prefix="names_")
        for n in ["Reports", "my_project", "holiday photos", "alpha", "alfa_old"]:
            os.makedirs(os.path.join(d, n))
        for i in range(200):
            os.makedirs(os.path.join(d, f"item_{i}_data"))
        cases = [("ريبورتس", "Reports"), ("ماي بروجكت", "my_project"),
                 ("هوليداي فوتوز", "holiday photos"), ("reports", "Reports")]
        ok = sum(1 for s, e in cases if ch.resolve_name(s, d) == e)
        record("OK" if ok == len(cases) else "WARN",
               f"resolve_name() {ok}/{len(cases)} correct (Arabic<->English names)")
        t = time.perf_counter()
        for _ in range(20):
            ch.resolve_name("ريبورتس", d)
        ms = (time.perf_counter() - t) / 20 * 1000
        record("OK" if ms < 100 else "WARN", "resolve_name() speed (205 items)", f"{ms:.1f} ms")
        shutil.rmtree(d, ignore_errors=True)

    safe("understand()", _understand)
    safe("resolve_name()", _resolve)

# --------------------------------------------------------------------------- #
section("5. Text to speech: works and speed")
synth_ms = None
if tts is not None and shutil.which("espeak-ng"):
    def _tts():
        global synth_ms
        for label, voice, text in [("English", "en-us", "Folder created successfully"),
                                   ("Arabic", "ar", "تم إنشاء الفولدر بنجاح")]:
            t = time.perf_counter()
            r = subprocess.run(["espeak-ng", "-v", voice, "--stdout", text],
                               capture_output=True)
            ms = (time.perf_counter() - t) * 1000
            if r.returncode != 0 or len(r.stdout) < 1000:
                record("WARN", f"{label} voice", f"voice '{voice}' not available")
                continue
            record("OK" if ms < 500 else "WARN", f"{label} synthesis", f"{ms:.0f} ms to prepare the sound")
            synth_ms = max(synth_ms or 0, ms)
        ok = tts.speak("Test. اختبار.")
        record("OK" if ok else "FAIL", "speak() played sound (did you hear it?)")

    safe("tts", _tts)

# --------------------------------------------------------------------------- #
section("6. Whole pipeline: from end of sentence to reply (estimate)")
if stt is not None and clip_paths:
    try:
        silence = getattr(stt, "END_SILENCE_BLOCKS", 5) * getattr(stt, "BLOCK_SECONDS", 0.1)
        stt_s = sum(stt_times) / len(stt_times)
        total = silence + stt_s + 0.05 + (synth_ms or 300) / 1000
        record(rate_seconds(total, 2.5, 5.0), "Estimated delay after you stop talking",
               f"{total:.1f}s  (silence wait {silence:.1f}s + recognition {stt_s:.1f}s "
               f"+ understanding ~0.05s + voice reply {(synth_ms or 300) / 1000:.1f}s)")
        record("INFO", "Not measured", "your nlp / executor code (send me the nlp folder to check it)")
    except Exception as e:
        record("WARN", "Estimate", str(e))
# --------------------------------------------------------------------------- #
if args.models and stt is not None and clip_paths:
    section("7. Model comparison (speed per sentence)")
    for m in [x.strip() for x in args.models.split(",") if x.strip()]:
        def _cmp(m=m):
            t = time.perf_counter()
            quiet(stt._get_model, m)
            load_s = time.perf_counter() - t
            times = []
            for label, text, path in clip_paths:
                quiet(stt._run_model, path, None, m)
                t = time.perf_counter()
                out = quiet(stt._run_model, path, None, m)
                times.append(time.perf_counter() - t)
                print(f"      {label}: {out!r}")
            record(rate_seconds(sum(times) / len(times), 2.0, 4.0), f"model {m}",
                   f"load {load_s:.0f}s, avg {sum(times) / len(times):.2f}s per sentence")
        safe(f"model {m}", _cmp)

# --------------------------------------------------------------------------- #
if not args.no_live and stt is not None:
    section("8. Live microphone test")
    print("  Speak now: 'ستاك اعمل فولدر'  or  'stack create a folder'  (6 seconds)")
    try:
        t = time.perf_counter()
        text = stt.listen_and_transcribe(seconds=6)
        total = time.perf_counter() - t
        cmd = stt.extract_command(text) if text else None
        record("OK" if text else "WARN", "Heard", repr(text))
        record("OK" if cmd is not None else "WARN", "Wake word recognised",
               repr(cmd) + f"  (whole test {total:.1f}s)")
        if text and cmd is None:
            advice.append("Whisper heard you but not the wake word. Send me the "
                          "'Heard' line so I can add that spelling to WAKE_WORDS.")
    except Exception:
        traceback.print_exc(limit=4)
        record("FAIL", "Live test")

shutil.rmtree(tmp, ignore_errors=True)

# --------------------------------------------------------------------------- #
section("SUMMARY")
for st, name, detail in results:
    if st in ("WARN", "FAIL"):
        print(f"  {'❌' if st == 'FAIL' else '⚠️ '} {name}  {detail}")
n_ok = sum(1 for s, _, _ in results if s == "OK")
n_bad = sum(1 for s, _, _ in results if s == "FAIL")
n_warn = sum(1 for s, _, _ in results if s == "WARN")
print(f"\n  {n_ok} passed, {n_warn} warnings, {n_bad} failed")
if advice:
    print("\nWhat to do:")
    for a in dict.fromkeys(advice):
        print("  -", a)
print("\nSend me a screenshot of this summary.")
