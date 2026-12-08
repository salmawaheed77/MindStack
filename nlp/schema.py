"""The single source of truth for which actions and fields the model may produce.

This mirrors executor/executor.py HANDLERS. If you add an action there, add it here.
"""
from __future__ import annotations

APP_TARGETS = [
    "calculator", "firefox", "browser", "web_browser", "files", "file_manager",
    "text_editor", "gedit", "gnome_text_editor", "vlc", "libreoffice",
]

# action -> (required fields, optional fields)
ACTIONS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "open_application": (("target",), ()),
    "close_application": (("target",), ()),
    "list_running_applications": ((), ()),
    "create_folder": (("path",), ()),
    "create_file": (("path",), ("content",)),
    "read_file": (("path",), ()),
    "copy_file": (("source", "destination"), ()),
    "move_file": (("source", "destination"), ()),
    "rename_file": (("path", "new_name"), ()),
    "delete_file": (("path",), ()),
    "delete_folder": (("path",), ()),
    "search_files": (("query",), ("folder",)),
    "list_files": ((), ("folder",)),
    "open_website": (("url",), ()),
    "google_search": (("query",), ()),
    "get_date_time": ((), ()),
    "get_cpu_usage": ((), ()),
    "get_disk_usage": ((), ()),
    "get_memory_usage": ((), ()),
    "get_processes": ((), ("limit", "sort_by")),
    "get_system_info": ((), ()),
    "lock_screen": ((), ()),
    "logout": ((), ()),
    "restart_system": ((), ()),
    "shutdown_system": ((), ()),
    "volume_up": ((), ()),
    "volume_down": ((), ()),
    "volume_mute": ((), ()),
    "brightness_up": ((), ()),
    "brightness_down": ((), ()),
    "wifi_on": ((), ()),
    "wifi_off": ((), ()),
}

UNKNOWN = {"action": "unknown"}

# Constrained-decoding schema. The model cannot emit any other key
# (so never "confirmed", "command", "shell"...). Per-action requirements are
# checked afterwards in validate().
JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "action": {"type": "string", "enum": [*ACTIONS, "unknown"]},
        "target": {"type": "string", "enum": APP_TARGETS},
        "path": {"type": "string"},
        "source": {"type": "string"},
        "destination": {"type": "string"},
        "new_name": {"type": "string"},
        "folder": {"type": "string"},
        "content": {"type": "string"},
        "query": {"type": "string"},
        "url": {"type": "string"},
        "limit": {"type": "integer"},
        "sort_by": {"type": "string", "enum": ["memory", "pid"]},
    },
    "required": ["action"],
    "additionalProperties": False,
}


def validate(raw: object) -> dict:
    """Return a clean executor action, or {"action": "unknown"} if it is not usable."""
    if not isinstance(raw, dict):
        return dict(UNKNOWN)
    name = raw.get("action")
    if name not in ACTIONS:
        return dict(UNKNOWN)
    required, optional = ACTIONS[name]
    clean: dict = {"action": name}
    for key in (*required, *optional):
        value = raw.get(key)
        if key == "limit":
            if isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 100:
                clean[key] = value
        elif isinstance(value, str) and value.strip():
            clean[key] = value.strip()
    if any(key not in clean for key in required):
        return dict(UNKNOWN)      # a required field is missing: do not guess
    return clean
