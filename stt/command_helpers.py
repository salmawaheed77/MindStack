"""General helpers that make MindStack understand spoken commands better,
in Arabic and English. Nothing here depends on specific names or programs.

What it does
  1. understand(text)    -> {'action','kind','name'} from a sentence, in any
                            word order, Arabic or English or mixed.
  2. resolve_name(...)   -> finds the REAL file/folder in a directory that
                            sounds like what was heard. Works across scripts:
                            Arabic speech vs. English file names (and back).
  3. hint_words(...)     -> real names from a directory, to feed Whisper so
                            it writes them correctly (see speech_to_text.py).
  4. is_yes / is_no, confirm_delete_message, detect_lang.
"""
import os
import re
from difflib import SequenceMatcher

# --------------------------------------------------------------------------- #
# Generic vocabulary (verbs, object types, filler). Extend freely.
# --------------------------------------------------------------------------- #
ACTIONS = {
    "delete": {"امسح", "احذف", "شيل", "ازل", "ازيل", "مسح", "حذف", "الغي",
               "delete", "remove", "erase", "del", "rm", "trash"},
    "open":   {"افتح", "شغل", "اطلع", "open", "launch", "start", "run"},
    "create": {"اعمل", "انشئ", "انشي", "سوي", "كون", "create", "make", "new",
               "mkdir", "touch"},
    "close":  {"اغلق", "اقفل", "سكر", "close", "quit", "kill", "stop", "exit"},
    "rename": {"غير", "بدل", "rename"},
    "copy":   {"انسخ", "copy", "duplicate"},
    "move":   {"انقل", "حرك", "move"},
    "show":   {"اعرض", "وريني", "اظهر", "show", "list", "display", "ls"},
}

KINDS = {
    "folder": {"فولدر", "فولدار", "مجلد", "دليل", "folder", "directory", "dir"},
    "file":   {"فايل", "ملف", "file", "document"},
}

# Words that carry no meaning for finding the name
FILLER = {
    "الذي", "الذى", "اللي", "اللى", "التي", "اسمه", "اسمها", "اسم", "باسم",
    "يسمى", "ال", "من", "في", "على", "لي", "لو", "سمحت", "ممكن",
    "the", "named", "called", "name", "a", "an", "of", "please", "that", "is",
    "which", "with", "to", "can", "you", "could",
}

DOT_WORDS = {"dot", "نقطه", "نقطة"}

YES_WORDS = {"نعم", "ايوه", "أيوه", "ايوا", "أيوا", "اه", "أه", "تمام",
             "اكيد", "أكيد", "yes", "yeah", "yep", "ok", "okay", "confirm",
             "sure"}
NO_WORDS = {"لا", "لأ", "لاء", "الغاء", "الغي", "no", "nope", "cancel",
            "stop", "never"}

# --------------------------------------------------------------------------- #
# Text normalization
# --------------------------------------------------------------------------- #
_DIACRITICS = re.compile(r"[\u064B-\u0652\u0640]")
_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
_ARABIC_CHARS = re.compile(r"[\u0600-\u06FF]")


def normalize(text):
    """Lowercase, remove tashkeel, unify alef/yaa/taa-marbuta, fix digits."""
    t = _DIACRITICS.sub("", text.lower()).translate(_ARABIC_DIGITS)
    t = re.sub("[أإآ]", "ا", t)
    return t.replace("ى", "ي").replace("ة", "ه")


def _words(text):
    """Original words (kept as spoken) split on spaces and punctuation."""
    return [w for w in re.split(r"[\s,،.!؟?]+", text.strip()) if w]


def detect_lang(text):
    """'ar' if the text is mostly Arabic letters, else 'en'."""
    ar = len(_ARABIC_CHARS.findall(text))
    lat = len(re.findall(r"[a-zA-Z]", text))
    return "ar" if ar >= lat and ar > 0 else "en"


def _norm_set(words):
    return {normalize(w) for w in words}


_ACTIONS_N = {k: _norm_set(v) for k, v in ACTIONS.items()}
_KINDS_N = {k: _norm_set(v) for k, v in KINDS.items()}
_FILLER_N = _norm_set(FILLER)
_DOT_N = _norm_set(DOT_WORDS)
_YES_N = _norm_set(YES_WORDS)
_NO_N = _norm_set(NO_WORDS)

# --------------------------------------------------------------------------- #
# Phonetic key: turns a word into a rough "sound skeleton" so that an Arabic
# spelling and an English spelling of the same sound produce the same key.
# Vowels are dropped (Arabic and English disagree on them the most), similar
# consonants share one symbol. No names are stored anywhere.
# --------------------------------------------------------------------------- #
_AR_PHONEME = {
    "ب": "b", "پ": "b", "ت": "t", "ث": "t", "ج": "j", "گ": "j", "ح": "h",
    "خ": "x", "د": "d", "ذ": "z", "ر": "r", "ز": "z", "س": "s", "ش": "c",
    "چ": "c", "ص": "s", "ض": "d", "ط": "t", "ظ": "z", "غ": "g", "ف": "f",
    "ڤ": "f", "ق": "k", "ك": "k", "ک": "k", "ل": "l", "م": "m", "ن": "n",
    "ه": "h",
    # ا و ي ى ة ء ع ئ ؤ أ إ آ are vowel-like -> dropped
}

_LATIN_TOKEN = re.compile(r"sch|sh|ch|kh|gh|th|ph|ck|dj|[a-z0-9]")
_LATIN_MAP = {
    "sch": "c", "sh": "c", "ch": "c", "kh": "x", "gh": "g", "th": "t",
    "ph": "f", "ck": "k", "dj": "j", "q": "k", "x": "ks", "v": "f",
    "p": "b", "c": "k", "g": "j",
}


def _word_phonemes(word):
    if _ARABIC_CHARS.search(word):
        return "".join(_AR_PHONEME.get(c, c if c.isdigit() else "")
                       for c in word)
    out = []
    for tok in _LATIN_TOKEN.findall(word):
        if tok in _LATIN_MAP:
            out.append(_LATIN_MAP[tok])
        elif tok in "aeiouyw":
            out.append("")
        else:
            out.append(tok)
    return "".join(out)


def phonetic_key(text):
    """Sound skeleton of a word or phrase (separators are ignored)."""
    t = _DIACRITICS.sub("", text.lower()).translate(_ARABIC_DIGITS)
    parts = []
    for w in re.findall(r"[^\W_]+", t):
        p = _word_phonemes(w)
        if len(p) > 1 and p.endswith("h"):     # silent final h / ه
            p = p[:-1]
        parts.append(p)
    return re.sub(r"(.)\1+", r"\1", "".join(parts))


# --------------------------------------------------------------------------- #
# Finding the real file / folder
# --------------------------------------------------------------------------- #
def _ratio(a, b):
    return SequenceMatcher(None, a, b).ratio()


def _score(spoken, name):
    """0..1 similarity between what was heard and a real name."""
    s_low, n_low = normalize(spoken), normalize(name)
    stem = os.path.splitext(name)[0]
    if s_low == n_low or s_low == normalize(stem):
        return 1.0
    best = 0.0
    sk = phonetic_key(spoken)
    for cand in {name, stem}:
        nk = phonetic_key(cand)
        if not sk or not nk:
            continue
        if len(sk) < 2 or len(nk) < 2:
            r = 1.0 if sk == nk else 0.0       # too short to guess safely
        else:
            r = _ratio(sk, nk)
        best = max(best, r)
        best = max(best, _ratio(s_low, normalize(cand)) * 0.95)
    return best


def find_matches(spoken, directory=".", limit=3, cutoff=0.7):
    """Return up to limit (name, score) pairs, best first."""
    if not spoken:
        return []
    try:
        names = os.listdir(directory)
    except OSError:
        return []
    scored = [(n, _score(spoken, n)) for n in names]
    scored = [x for x in scored if x[1] >= cutoff]
    scored.sort(key=lambda x: -x[1])
    return scored[:limit]


def resolve_name(spoken, directory=".", cutoff=0.7, margin=0.08):
    """Real name in directory that matches what was heard, or None.

    None is returned when nothing is close enough OR when two different names
    are almost equally good (ambiguous). Use find_matches() to show the
    candidates to the user and ask which one they meant - important before
    deleting anything.
    """
    m = find_matches(spoken, directory, limit=2, cutoff=cutoff)
    if not m:
        return None
    if len(m) == 1 or m[0][1] - m[1][1] >= margin or m[0][1] == 1.0 and m[1][1] < 1.0:
        return m[0][0]
    return None
def hint_words(directory=".", limit=12):
    """Names of real files/folders (without extensions) that can be added to
    Whisper's prompt so it spells them correctly. Visible items only."""
    try:
        names = [n for n in os.listdir(directory) if not n.startswith(".")]
    except OSError:
        return []
    stems = []
    for n in sorted(names, key=lambda x: (len(x), x)):
        s = os.path.splitext(n)[0]
        if s and s not in stems:
            stems.append(s)
    return stems[:limit]


# --------------------------------------------------------------------------- #
# Understanding a sentence
# --------------------------------------------------------------------------- #
def _build_name(tokens):
    """Join leftover words; 'dot' / 'نقطة' become '.' (test dot py -> test.py)."""
    out = ""
    for tok, is_dot in tokens:
        if is_dot:
            out = out.rstrip() + "."
        elif out and not out.endswith("."):
            out += " " + tok
        else:
            out += tok
    return out.strip() or None


def understand(text):
    """Return {'action': ..., 'kind': ..., 'name': ...} from a sentence.
    Word order does not matter; Arabic, English or mixed. Missing values
    are None."""
    action = kind = None
    leftover = []
    for orig in _words(text):
        w = normalize(orig)
        w_clean = w[2:] if w.startswith("ال") and len(w) > 3 else w
        hit = False
        for a, group in _ACTIONS_N.items():
            if w in group or w_clean in group:
                action = action or a
                hit = True
                break
        if not hit:
            for k, group in _KINDS_N.items():
                if w in group or w_clean in group:
                    kind = kind or k
                    hit = True
                    break
        if hit:
            continue
        if w in _DOT_N:
            leftover.append((".", True))
        elif w not in _FILLER_N and w_clean not in _FILLER_N:
            leftover.append((orig, False))
    return {"action": action, "kind": kind, "name": _build_name(leftover)}


# --------------------------------------------------------------------------- #
# Confirmation
# --------------------------------------------------------------------------- #
def is_yes(text):
    return any(normalize(w) in _YES_N for w in _words(text))


def is_no(text):
    return any(normalize(w) in _NO_N for w in _words(text))


def confirm_delete_message(real_name, kind="folder", lang="en"):
    """Text to speak/show before deleting. lang: 'ar' or 'en'."""
    if lang == "ar":
        k = {"folder": "الفولدر", "file": "الملف"}.get(kind, kind)
        return f"هل تقصد حذف {k} {real_name}؟ قل نعم للتأكيد."
    return f"Do you want to delete the {kind} '{real_name}'? Say yes to confirm."


# --------------------------------------------------------------------------- #
# Self-test:  python3 command_helpers.py
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        for n in ["Reports", "my_project", "holiday photos", "notes.txt",
                  "Backup2024", "alpha", "alfa_old"]:
            os.makedirs(os.path.join(d, n))

        heard = ["ريبورتس", "ماي بروجكت", "هوليداي فوتوز", "نوتس",
                 "باك اب 2024", "reports", "my project", "الفا", "ألفا"]
        print("--- matching spoken names to real names ---")
        for h in heard:
            print(f"{h!r:22} -> {resolve_name(h, d)!r}  {find_matches(h, d, 2)}")

    print("\n--- understanding sentences ---")
    for t in ["امسح الفولدر الذي اسمه ريبورتس", "delete folder reports",
              "احذف الملف test dot py", "can you open the file notes",
              "اعمل فولدر اسمه مشروع جديد", "rename the folder alpha"]:
        print(f"{t!r:42} -> {understand(t)}")

