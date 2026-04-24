import json
from pathlib import Path
from .config import CONFIG_DIR, SETTINGS_FILE

DEFAULTS = {
    "theme": "Dark",
    "color_theme": "blue",
    "default_preset": "Standard",
    "default_char_set": "Classic",
    "invert": False,
    "colored_output": False,
    "background_color": "#0b0f14",
    "recent_files": [],
    "output_dir": str(Path.home()),
    "first_launch": True,
    "window_geometry": "1280x820",
}


class Settings:
    def __init__(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        self._data = dict(DEFAULTS)
        self.load()

    def load(self):
        if not SETTINGS_FILE.exists():
            return
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                self._data.update(json.load(f))
        except (OSError, json.JSONDecodeError):
            pass

    def save(self):
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2)
        except OSError:
            pass

    def get(self, key, default=None):
        if key in self._data:
            return self._data[key]
        return default if default is not None else DEFAULTS.get(key)

    def set(self, key, value):
        self._data[key] = value
        self.save()

    def update(self, **kwargs):
        self._data.update(kwargs)
        self.save()

    def add_recent(self, path):
        path = str(path)
        recents = list(self._data.get("recent_files", []))
        if path in recents:
            recents.remove(path)
        recents.insert(0, path)
        self._data["recent_files"] = recents[:10]
        self.save()

    def clear_recent(self):
        self._data["recent_files"] = []
        self.save()
