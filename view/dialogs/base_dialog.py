import customtkinter

from core.window_icon import apply_window_icon

SCREEN_X_RATIO = 0.4
SCREEN_Y_RATIO = 0.25
GRAB_DELAY_MS = 100


class BaseDialog(customtkinter.CTkToplevel):
    def __init__(self, parent, title: str, width: int, height: int):
        super().__init__(parent)
        apply_window_icon(self)

        x_position = int(parent.winfo_screenwidth() * SCREEN_X_RATIO)
        y_position = int(parent.winfo_screenheight() * SCREEN_Y_RATIO)

        self.title(title)
        self.geometry(f"{width}x{height}+{x_position}+{y_position}")
        self.resizable(False, False)
        self.transient(parent)
        self.after(GRAB_DELAY_MS, self.grab_set)