import logging

from core.paths import resource_dir

ICON_FILE_NAME = "flag.ico"

def apply_window_icon(window, delay_ms: int = 250):
    icon_path = resource_dir() / ICON_FILE_NAME

    def set_icon():
        try:
            if window.winfo_exists():
                window.iconbitmap(str(icon_path))
        except Exception as e:
            logging.getLogger("app").warning('Dialog Icon Not Loaded Error:"%s"', e)

    window.after(delay_ms, set_icon)