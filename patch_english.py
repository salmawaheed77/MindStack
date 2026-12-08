import pathlib
def edit(path, fn):
    p = pathlib.Path(path); p.write_text(fn(p.read_text(encoding="utf-8")), encoding="utf-8")

def intent(s):
    if "_NON_ENGLISH" in s: return s
    s = s.replace("import logging\n", "import logging\nimport re\n", 1)
    s = s.replace("_backend = QwenBackend()", "_backend = QwenBackend()\n_NON_ENGLISH = re.compile(r\"[\\u0600-\\u06FF\\u0750-\\u077F]\")")
    s = s.replace("    if config.USE_RULES:", "    if _NON_ENGLISH.search(text):\n        return dict(UNKNOWN)\n\n    if config.USE_RULES:", 1)
    return s
edit("nlp/intent.py", intent)

def prompt(s):
    s = s.replace("(English or Arabic, possibly Egyptian dialect, possibly with speech-recognition mistakes)", "(English only, possibly with speech-recognition mistakes)")
    for ar, en in [("افتح المتصفح", "launch the browser"), ("اعمل ملف اسمه notes.txt جوه College", "make a file named notes.txt inside College"),
                   ("امسح الملف notes.txt", "remove the file notes.txt"), ("قفل الشاشة", "lock my screen")]:
        s = s.replace(ar, en)
    return s
edit("nlp/prompt.py", prompt)

def tests(s):
    s = s.replace('intent.understand("ارفع الصوت"), {"action": "volume_up"}', 'intent.understand("turn up the volume"), {"action": "volume_up"}')
    s = s.replace('intent.understand("امسح الملف notes.txt")', 'intent.understand("remove the file notes.txt")')
    s = s.replace('        ("اعمل فولدر اسمه College", {"action": "create_folder", "path": "College"}),\n', '')
    return s
edit("nlp/test_nlp.py", tests)

edit("stt/speech_to_text.py", lambda s: s if 'language="en"' in s else s.replace("fp16=False)", 'fp16=False, language="en")'))
print("done")
