"""Instant path for short, harmless, very common commands (English + Arabic).
No model is called for these, so they answer in milliseconds. Dangerous actions
(delete, shutdown, restart, logout) are deliberately NOT here: they always go through
the model and then through the executor's confirmation step.
"""
from __future__ import annotations

import re
from typing import Optional

_NEGATION = {"dont", "don't", "not", "no", "never", "stop",
             "لا", "ماتفتحش", "متفتحش", "بلاش", "ما"}
_FILLER = {"please", "can", "you", "could", "the", "a", "my", "it", "now", "just", "hey",
           "mindstack", "me",
           "لو", "سمحت", "ممكن", "من", "فضلك", "يا", "دلوقتي", "بس", "انا", "عايز", "عايزة",
           "عاوز", "عاوزة", "الـ", "ال"}
MAX_WORDS = 6

# Arabic helpers ---------------------------------------------------------------
_AR_DIACRITICS = re.compile(r"[\u064B-\u0652\u0640]")   # tashkeel + tatweel


def _normalize_arabic(text: str) -> str:
    text = _AR_DIACRITICS.sub("", text)
    text = re.sub("[أإآ]", "ا", text)
    text = text.replace("ى", "ي").replace("ة", "ه")
    return text


def normalize(text: str) -> str:
    text = _normalize_arabic(text.lower())
    text = re.sub(r"[^\w\s']", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _words(text: str) -> list[str]:
    fillers = {_normalize_arabic(f) for f in _FILLER}
    return [w for w in normalize(text).split() if w not in fillers]


# Each pattern is matched against the whole cleaned phrase (fullmatch).
# Arabic text below is written in its normalized form (ا not أ, ي not ى, ه not ة).
_SIMPLE = [
    ("volume_up",
     r"(turn up|raise|increase) volume|volume up|louder"
     r"|(علي|اعلي|زود|ارفع|رفع) (ال)?صوت|(ال)?صوت (عالي|اعلي)"),
    ("volume_down",
     r"(turn down|lower|decrease) volume|volume down|quieter"
     r"|(وطي|وطي|قلل|اخفض|نزل) (ال)?صوت|(ال)?صوت (واطي|اوطي)"),
    ("volume_mute",
     r"(mute|unmute)( volume| sound)?"
     r"|(اكتم|كتم|اسكت) (ال)?صوت|كتم|(الغي|الغاء) كتم (ال)?صوت"),
    ("brightness_up",
     r"brightness up|(increase|raise|turn up) brightness"
     r"|(علي|اعلي|زود|ارفع) (ال)?سطوع|(علي|زود|ارفع) (ال)?اضاءه"),
    ("brightness_down",
     r"brightness down|(decrease|lower|reduce|turn down) brightness"
     r"|(وطي|قلل|نزل|اخفض) (ال)?سطوع|(وطي|قلل|نزل) (ال)?اضاءه"),
    ("wifi_on",
     r"(turn on|enable) wi ?fi|wi ?fi on"
     r"|(شغل|فعل|افتح) (ال)?(واي فاي|وايفاي|wifi|wi fi)"),
    ("wifi_off",
     r"(turn off|disable) wi ?fi|wi ?fi off"
     r"|(اقفل|اطفي|وقف|عطل|اطفئ) (ال)?(واي فاي|وايفاي|wifi|wi fi)"),
    ("lock_screen",
     r"lock( screen| computer)?"
     r"|(اقفل|قفل) (ال)?(شاشه|جهاز|كمبيوتر)|قفل"),
    ("get_cpu_usage",
     r"(cpu|processor)( usage| load)?|how much cpu( usage)?"
     r"|(اعرض|وريني|عرض|اظهر|ورين)? ?(استهلاك|حمل|نسبه) (ال)?(معالج|cpu|بروسيسور)"
     r"|(ال)?(معالج|بروسيسور)"),
    ("get_memory_usage",
     r"(ram|memory)( usage)?"
     r"|(اعرض|وريني|عرض|اظهر|ورين)? ?(استهلاك|استخدام|نسبه) (ال)?(رام|ram|ذاكره)"
     r"|(ال)?(رام|ذاكره)"),
    ("get_disk_usage",
     r"(disk|storage)( usage| space)?"
     r"|(اعرض|وريني|عرض|اظهر|ورين)? ?(استهلاك|مساحه) (ال)?(ديسك|قرص|تخزين|هارد)"
     r"|(ال)?(ديسك|تخزين|هارد)"),
    ("get_date_time",
     r"(what( is|'s|s)? )?(time|date|date and time|time and date)( is)?( now)?"
     r"|(كام|ايه|قول|قولي) (ال)?(ساعه|وقت|تاريخ)|(ال)?(ساعه|تاريخ|وقت)( كام)?"
     r"|(الساعه|الوقت|التاريخ) (كام|ايه)"),
    ("list_running_applications",
     r"(list|show) (running )?(apps|applications|programs)"
     r"|(اعرض|وريني|ورين|عرض) (ال)?(برامج|تطبيقات)( (المفتوحه|الشغاله))?"),
    ("get_system_info",
     r"system info|system information|about this (computer|system)"
     r"|(معلومات|بيانات) (ال)?(نظام|جهاز|سيستم)"),
]

_APP_WORDS = {
    # English
    "calculator": "calculator", "firefox": "firefox", "browser": "browser",
    "web browser": "web_browser", "files": "files", "file manager": "file_manager",
    "text editor": "text_editor", "gedit": "gedit", "vlc": "vlc", "libreoffice": "libreoffice",
    # Arabic (normalized spelling, with and without "ال")
    "الاله الحاسبه": "calculator", "اله حاسبه": "calculator", "حاسبه": "calculator",
    "الحاسبه": "calculator", "كالكيوليتور": "calculator", "الكالكيوليتور": "calculator",
    "فايرفوكس": "firefox", "الفايرفوكس": "firefox", "فاير فوكس": "firefox",
    "فيرفوكس": "firefox", "الفيرفوكس": "firefox", "فايرفكس": "firefox",
    "المتصفح": "browser", "متصفح": "browser", "البراوزر": "browser", "براوزر": "browser",
    "الملفات": "files", "ملفات": "files", "مدير الملفات": "file_manager",
    "محرر النصوص": "text_editor", "المحرر": "text_editor", "جيديت": "gedit",
    "في ال سي": "vlc", "فيلسي": "vlc", "ليبر اوفيس": "libreoffice",
}

_OPEN = r"(open|launch|start|run|افتح|شغل|ابدا|ابدأ|فتح)"
_CLOSE = r"(close|quit|kill|exit|اقفل|اغلق|قفل|اقفلي|سكر)"


_CREATE = re.compile(
    r"^\s*(?:please\s+|لو سمحت\s+|ممكن\s+)?"
    r"(create|make|اعمل|اعملي|انشئ|أنشئ)\s+(?:a\s+|new\s+|جديد\s+)?"
    r"(folder|directory|file|فولدر|مجلد|ملف)\s+"
    r"(?:called\s+|named\s+|اسمه\s+|اسمها\s+|باسم\s+)?(.+?)[\s.,،!؟?]*$",
    re.IGNORECASE)
_FOLDER_WORDS = {"folder", "directory", "فولدر", "مجلد"}


def _match_create(text: str) -> Optional[dict]:
    m = _CREATE.match(text)
    if not m:
        return None
    name = m.group(3).strip()
    if not re.fullmatch(r"[\w\-.]{1,60}", name) or ".." in name or name.startswith("."):
        return None
    kind = "create_folder" if m.group(2).lower() in _FOLDER_WORDS else "create_file"
    return {"action": kind, "path": name}


def match(text: str) -> Optional[dict]:
    """Return an action dict, or None to let the model decide."""
    quick = _match_create(text)
    if quick is not None:
        return quick
    raw_words = normalize(text).split()
    neg = {_normalize_arabic(w) for w in _NEGATION}
    if not raw_words or len(raw_words) > MAX_WORDS + 3 or neg & set(raw_words):
        return None
    phrase = " ".join(_words(text))
    if not phrase or len(phrase.split()) > MAX_WORDS:
        return None

    for action, pattern in _SIMPLE:
        if re.fullmatch(pattern, phrase):
            return {"action": action}

    for verb, name in ((_OPEN, "open_application"), (_CLOSE, "close_application")):
        m = re.fullmatch(rf"{verb} (.+)", phrase)
        if m:
            target = _APP_WORDS.get(m.group(2).strip())
            if target:
                return {"action": name, "target": target}
    return None
