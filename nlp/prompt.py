"""Prompt for Qwen. Kept short on purpose: on CPU every prompt token costs time."""
from __future__ import annotations

from .schema import ACTIONS, APP_TARGETS

SYSTEM = f"""You convert a spoken command (English or Arabic, including Egyptian Arabic, possibly with speech-recognition mistakes) into ONE JSON action for a Linux assistant.
Output only JSON. Use "unknown" if the text is not a clear computer command.
Actions: {", ".join(ACTIONS)}.
Fields: target (one of: {", ".join(APP_TARGETS)}), path, source, destination, new_name, folder, content, query, url, limit, sort_by.
Rules:
- Paths are relative to the workspace. Keep file and folder names exactly as spoken (translate nothing).
- Action names, target values and field names are always the English ones from the lists above, even when the command is in Arabic.
- Never invent a file name, URL or app that the user did not say.
- Questions, chat, and anything unclear -> {{"action":"unknown"}}.
- Never output shell commands."""

# (user text, action JSON).
EXAMPLES: list[tuple[str, str]] = [
    ("open the calculator", '{"action":"open_application","target":"calculator"}'),
    ("launch the browser", '{"action":"open_application","target":"browser"}'),
    ("create a folder called College", '{"action":"create_folder","path":"College"}'),
    ("make a file named notes.txt inside College", '{"action":"create_file","path":"College/notes.txt"}'),
    ("move report.txt to College", '{"action":"move_file","source":"report.txt","destination":"College/report.txt"}'),
    ("remove the file notes.txt", '{"action":"delete_file","path":"notes.txt"}'),
    ("search google for python tutorials", '{"action":"google_search","query":"python tutorials"}'),
    ("show me the five biggest processes", '{"action":"get_processes","limit":5,"sort_by":"memory"}'),
    ("lock my screen", '{"action":"lock_screen"}'),
    ("what is the meaning of life", '{"action":"unknown"}'),
    # Arabic (Egyptian) examples
    ("افتح الآلة الحاسبة", '{"action":"open_application","target":"calculator"}'),
    ("اعمل فولدر اسمه College", '{"action":"create_folder","path":"College"}'),
    ("اعمل ملف اسمه notes.txt جوه College", '{"action":"create_file","path":"College/notes.txt"}'),
    ("انقل الملف report.txt إلى College", '{"action":"move_file","source":"report.txt","destination":"College/report.txt"}'),
    ("امسح الملف notes.txt", '{"action":"delete_file","path":"notes.txt"}'),
    ("دوّر في جوجل على python tutorials", '{"action":"google_search","query":"python tutorials"}'),
    ("إيه أكتر خمس برامج بتاكل رام", '{"action":"get_processes","limit":5,"sort_by":"memory"}'),
    ("إيه معنى الحياة", '{"action":"unknown"}'),
]


def build_messages(text: str) -> list[dict]:
    messages = [{"role": "system", "content": SYSTEM}]
    for user, answer in EXAMPLES:
        messages.append({"role": "user", "content": user})
        messages.append({"role": "assistant", "content": answer})
    messages.append({"role": "user", "content": text})
    return messages

