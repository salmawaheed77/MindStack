"""Text to speech for MindStack: speaks Arabic and English.

Each part of a sentence is spoken with the voice of its own language, so a
mixed sentence like "تم إنشاء folder report" is read correctly.

Change voices with environment variables if you like:
    export MINDSTACK_TTS_AR=ar        (e.g. ar+f3 for a different tone)
    export MINDSTACK_TTS_EN=en-us     (e.g. en-gb)
"""
import os
import re
import subprocess

VOICE_AR = os.environ.get("MINDSTACK_TTS_AR", "ar")
VOICE_EN = os.environ.get("MINDSTACK_TTS_EN", "en-us")

_ARABIC = re.compile(r"[\u0600-\u06FF]")
_LATIN = re.compile(r"[A-Za-z]")

_voice_cache = {}


def _voice_exists(voice):
    """True if espeak-ng knows this voice (checked once, then cached)."""
    base = voice.split("+")[0]
    if base not in _voice_cache:
        try:
            out = subprocess.run(
                ["espeak-ng", f"--voices={base}"],
                capture_output=True, text=True, timeout=10).stdout
            # first line is the header; a real voice adds at least one more
            _voice_cache[base] = len(out.strip().splitlines()) > 1
        except Exception:
            _voice_cache[base] = False
    return _voice_cache[base]


def _split_by_language(text):
    """Split text into [(lang, "words ..."), ...]. Numbers and punctuation
    stick to the language of the neighbouring words."""
    langs = []
    words = str(text).split()
    for w in words:
        if _ARABIC.search(w):
            langs.append("ar")
        elif _LATIN.search(w):
            langs.append("en")
        else:
            langs.append(None)          # digits / symbols: decide later
    # fill neutral words from the previous word, else from the next one
    for i, l in enumerate(langs):
        if l is None and i > 0:
            langs[i] = langs[i - 1]
    for i in range(len(langs) - 1, -1, -1):
        if langs[i] is None:
            langs[i] = langs[i + 1] if i + 1 < len(langs) else "en"
    groups = []
    for w, l in zip(words, langs):
        if groups and groups[-1][0] == l:
            groups[-1][1].append(w)
        else:
            groups.append((l, [w]))
    return [(l, " ".join(ws)) for l, ws in groups]


def _speak_one(text, voice, rate):
    espeak = subprocess.Popen(
        ["espeak-ng", "-v", voice, "-s", str(int(rate)), "--stdout", text],
        stdout=subprocess.PIPE,
    )
    subprocess.run(["aplay", "-q"], stdin=espeak.stdout, check=True)
    espeak.stdout.close()
    espeak.wait()


def speak(text, rate=150):
    try:
        parts = _split_by_language(text)
        for lang, chunk in parts:
            voice = VOICE_AR if lang == "ar" else VOICE_EN
            if not _voice_exists(voice):
                print(f"TTS: voice '{voice}' is not installed "
                      f"(try: sudo apt install espeak-ng-data). Using default.")
                voice = "en-us" if lang == "en" else "default"
            _speak_one(chunk, voice, rate)
        return True
    except Exception as e:
        print(f"TTS error: {e}")
        return False


if __name__ == "__main__":
    # Quick test:  python3 tts/tts.py
    print(_split_by_language("تم إنشاء folder report بنجاح 3 مرات"))
    speak("Hello, this is the English voice.")
    speak("مرحبا، هذا هو الصوت العربي.")
    speak("تم إنشاء folder report بنجاح")
