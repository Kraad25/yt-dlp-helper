import tkinter as tk
from tkinter import filedialog

import customtkinter

LABEL_SIZE = 13
STATUS_SIZE = 12
ICON_SIZE = 16
ICON_FONT_SIZE = 11
BROWSE_WIDTH = 32
BROWSE_HEIGHT = 28
MODE_BAR_WIDTH = 180
MODE_BAR_HEIGHT = 36
QUALITY_WIDTH = 130

MODE_LABELS = {"mp3": "🎵 Mp3", "mp4": "🎬 Mp4"}

# Context Menu
def attach_edit_menu(entry: customtkinter.CTkEntry):
    inner = entry._entry  # the tk.Entry inside the CTkEntry
    menu = tk.Menu(inner, tearoff=0)
    menu.add_command(label="Cut", command=lambda: inner.event_generate("<<Cut>>"))
    menu.add_command(label="Copy", command=lambda: inner.event_generate("<<Copy>>"))
    menu.add_command(label="Paste", command=lambda: inner.event_generate("<<Paste>>"))
    menu.add_separator()
    menu.add_command(label="Select All", command=lambda: inner.select_range(0, "end"))

    def show(event):
        inner.focus_set()
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    inner.bind("<Button-3>", show)

# Display Labels
class FieldLabel(customtkinter.CTkLabel):
    def __init__(self, parent, theme, text: str):
        super().__init__(
            parent, text=text, anchor="w",
            font=customtkinter.CTkFont(size=LABEL_SIZE, weight="bold"),
            **theme.style("label_muted"),
        )

class StatusLine(customtkinter.CTkLabel):
    def __init__(self, parent, theme, text: str = ""):
        super().__init__(
            parent, text=text, anchor="w",
            font=customtkinter.CTkFont(size=STATUS_SIZE, slant="italic"),
            **theme.style("label_muted"),
        )

    def set_status(self, text: str):
        self.configure(text=text)

# Entries for Input
class LabeledEntry(customtkinter.CTkFrame):
    def __init__(self, parent, theme, label: str, placeholder: str = "", on_submit=None):
        super().__init__(parent, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)

        FieldLabel(self, theme, label).grid(row=0, column=0, sticky="w")
        self._entry = customtkinter.CTkEntry(self, placeholder_text=placeholder)
        self._entry.grid(row=1, column=0, sticky="ew", pady=(2, 0))
        attach_edit_menu(self._entry)

        if on_submit:
            self._entry.bind("<Return>", lambda event: on_submit())

    def get_entry(self) -> str:
        return self._entry.get().strip()

    def set_entry(self, text: str):
        self._entry.delete(0, "end")
        self._entry.insert(0, text)

    def focus(self):
        self._entry.focus_set()

class DestinationPicker(customtkinter.CTkFrame):
    def __init__(self, parent, theme, label: str = "Destination", start_dir=None, on_change=None):
        super().__init__(parent, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)

        self._start_dir = start_dir
        self._on_change = on_change

        FieldLabel(self, theme, label).grid(row=0, column=0, columnspan=2, sticky="w")

        self._entry = customtkinter.CTkEntry(self, placeholder_text="Select download destination")
        self._entry.grid(row=1, column=0, sticky="ew", padx=(0, 8), pady=(2, 0))
        attach_edit_menu(self._entry)

        customtkinter.CTkButton(
            self, text="📁", width=BROWSE_WIDTH, height=BROWSE_HEIGHT,
            command=self._on_browse, **theme.style("button_ghost"),
        ).grid(row=1, column=1, pady=(2, 0))

    def get_destination(self) -> str:
        return self._entry.get().strip()

    def set_destination(self, path: str):
        self._entry.delete(0, "end")
        self._entry.insert(0, path)

    def _on_browse(self):
        start = self._start_dir() if self._start_dir else self.get_destination()
        selected = filedialog.askdirectory(initialdir=start or None)
        if not selected:
            return
        self.set_destination(selected)
        if self._on_change:
            self._on_change(selected)

# Mode and Quality
class QualitySelector:
    AUDIO_QUALITIES = ["128 kbps", "192 kbps", "256 kbps", "320 kbps"]
    VIDEO_QUALITIES = ["360p", "480p", "720p", "1080p", "2K", "4K"]

    def __init__(self, parent, width: int = 140):
        self._var = customtkinter.StringVar(value=self.AUDIO_QUALITIES[1])
        self.widget = customtkinter.CTkOptionMenu(
            parent, variable=self._var, values=self.AUDIO_QUALITIES, width=width,
        )

    def switch_mode(self, mode: str):
        values = self.AUDIO_QUALITIES if mode == "mp3" else self.VIDEO_QUALITIES
        self.widget.configure(values=values)
        self.set_value(values[0])

    def set_value(self, value: str):
        options = self.widget.cget("values")
        self._var.set(value if value in options else options[0])

    def get_value(self) -> str:
        return self._var.get()

class ModeQualityBar(customtkinter.CTkFrame):
    def __init__(self, parent, theme, on_change=None):
        super().__init__(parent, fg_color="transparent")
        self._on_change = on_change
        self._mode = "mp3"

        self._segmented = customtkinter.CTkSegmentedButton(
            self, values=list(MODE_LABELS.values()), command=self._on_segment_changed,
            width=MODE_BAR_WIDTH, height=MODE_BAR_HEIGHT,
            font=customtkinter.CTkFont(size=14, weight="bold"),
        )
        self._segmented.set(MODE_LABELS[self._mode])
        self._segmented.grid(row=0, column=0, sticky="w")

        FieldLabel(self, theme, "Quality").grid(row=0, column=1, padx=(30, 15))

        self._quality = QualitySelector(self, width=QUALITY_WIDTH)
        self._quality.widget.grid(row=0, column=2, sticky="w")

    def get_mode(self) -> str:
        return self._mode

    def get_quality(self) -> str:
        return self._quality.get_value()

    def set(self, mode: str, quality: str | None = None):
        self._mode = mode
        self._segmented.set(MODE_LABELS[mode])
        self._quality.switch_mode(mode)
        if quality:
            self._quality.set_value(quality)

    def _on_segment_changed(self, label: str):
        mode = next(key for key, text in MODE_LABELS.items() if text == label)
        self.set(mode)
        if self._on_change:
            self._on_change(mode)