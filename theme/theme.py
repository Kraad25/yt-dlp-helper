import logging
import sys
from pathlib import Path

import customtkinter
import yaml

from core.paths import resource_dir

log = logging.getLogger("theme")

DEFAULT_THEME = resource_dir() / "theme" / "warm_refined.yaml"

_PLATFORM_KEYS = {"Windows", "macOS", "Linux"}
_THIS_PLATFORM = {"win32": "Windows", "darwin": "macOS"}.get(sys.platform, "Linux")


class Theme:
    def __init__(self, path: Path = DEFAULT_THEME):
        entries = self._read_with_fallback(path)
        self._ctk_entries = {k: v for k, v in entries.items() if self._is_ctk(k)}
        self._named = {k: v for k, v in entries.items() if not self._is_ctk(k)}

    # Public Methods
    def apply(self):
        customtkinter.set_appearance_mode("light")
        for widget, values in self._ctk_entries.items():
            customtkinter.ThemeManager.theme.setdefault(widget, {}).update(self._flatten_platform(values))

    def style(self, name: str) -> dict:
        if name not in self._named:
            log.warning('Unknown theme name:"%s"', name)
            return {}
        return dict(self._named[name])

    # Private Methods
    def _read_with_fallback(self, path: Path) -> dict:
        try:
            return self._read(path)
        except Exception as e:
            log.warning('Theme not loaded, using default. Path:"%s" Error:"%s"', path, e)
            return self._read(DEFAULT_THEME)

    @staticmethod
    def _read(path: Path) -> dict:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        return data["theme"]

    @staticmethod
    def _is_ctk(name: str) -> bool:
        return name.startswith("CTk") or name == "DropdownMenu"

    @staticmethod
    def _flatten_platform(values: dict) -> dict:
        flat = {k: v for k, v in values.items() if k not in _PLATFORM_KEYS}
        flat.update(values.get(_THIS_PLATFORM, {}))
        return flat