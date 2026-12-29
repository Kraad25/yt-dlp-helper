import customtkinter
from tkinter import filedialog

from model.validators import WatcherValidator
from view.components.controls import FieldLabel, QualitySelector
from view.dialogs.base_dialog import BaseDialog

DIALOG_WIDTH = 420
DIALOG_START_HEIGHT = 100
PAD_X = 20
WRAP_LENGTH = 380
CLOSE_DELAY_MS = 200


class AddWatchDialog(BaseDialog):
    def __init__(self, parent, theme, channel_name, section_title, default_destination, default_download_text, on_confirm, initial=None):
        super().__init__(parent, "Edit Watch" if initial else "Add to Watch List", DIALOG_WIDTH, DIALOG_START_HEIGHT)

        self._theme = theme
        self._initial = initial
        self._on_confirm = on_confirm
        self._default_download_text = default_download_text

        self._display_name_entry = None
        self._destination_entry = None
        self._mp3_radio = None
        self._mp4_radio = None
        self._quality_selector = None
        self._custom_interval_entry = None
        self._next_button = None
        self._cancel_button = None
        self._error_label = None

        self._auto_download_var = customtkinter.StringVar(value="off")
        self._custom_mode_var = customtkinter.StringVar(value="mp3")
        self._download_as_var = customtkinter.StringVar(value="default")
        self._interval_mode_var = customtkinter.StringVar(value="default")

        self._add_widgets(channel_name, section_title, default_destination)
        self._apply_initial_values()
        self._fit_to_content()

    # Event Handlers
    def _on_interval_mode_change(self):
        is_custom = self._interval_mode_var.get() == "custom"

        self._custom_interval_entry.configure(state="normal")  # a disabled entry can't be cleared
        if not is_custom:
            self._custom_interval_entry.delete(0, "end")
        self._custom_interval_entry.configure(state="normal" if is_custom else "disabled")

        self._error_label.configure(text="")

    def _on_download_as_change(self):
        state = "normal" if self._download_as_var.get() == "custom" else "disabled"
        self._mp3_radio.configure(state=state)
        self._mp4_radio.configure(state=state)
        self._quality_selector.widget.configure(state=state)
        self._error_label.configure(text="")

    def _on_custom_mode_change(self):
        self._quality_selector.switch_mode(self._custom_mode_var.get())

    def _on_browse(self):
        folder = filedialog.askdirectory(initialdir=self._destination_entry.get())
        if folder:
            self._destination_entry.delete(0, "end")
            self._destination_entry.insert(0, folder)

    def _on_submit(self):
        display_name = self._display_name_entry.get().strip()
        destination = self._destination_entry.get().strip()
        auto_download = self._auto_download_var.get() == "on"
        poll_interval = None
        mode = None
        quality = None

        if self._download_as_var.get() == "custom":
            mode = self._custom_mode_var.get()
            quality = self._quality_selector.get_value()

        if self._interval_mode_var.get() == "custom":
            poll_interval = self._custom_interval_entry.get().strip()

        error = WatcherValidator.validate_form(display_name, destination, poll_interval)
        if error:
            self._error_label.configure(text=error)
            return
        if poll_interval is not None:
            poll_interval = int(poll_interval)

        self.withdraw()
        self.after(CLOSE_DELAY_MS, self.destroy)
        self._on_confirm(display_name, destination, auto_download, poll_interval, mode, quality)

    # Private Methods
    def _add_widgets(self, channel_name, section_title, default_destination):
        self.grid_columnconfigure(0, weight=1)

        self._add_header(channel_name, section_title)
        self._display_name_entry = self._add_name_row(channel_name, section_title)
        self._destination_entry = self._add_destination_row(default_destination)
        self._add_download_as_row()
        self._add_auto_download_row()
        self._custom_interval_entry = self._add_poll_interval_row()

        self._error_label = customtkinter.CTkLabel(
            self, text="", wraplength=WRAP_LENGTH, justify="left", **self._theme.style("label_error"),
        )
        self._error_label.grid(row=12, column=0, sticky="w", padx=PAD_X)

        self._cancel_button, self._next_button = self._add_navigation_buttons()

    def _fit_to_content(self):
        self.update_idletasks()
        self.geometry(f"{self.winfo_reqwidth()}x{self.winfo_reqheight()}+{self.winfo_x()}+{self.winfo_y()}")

    def _add_header(self, channel_name, section_title):
        text = f"Editing: {channel_name}" if self._initial else f"Watching: {channel_name} — {section_title}"
        header = customtkinter.CTkLabel(
            self, text=text, font=customtkinter.CTkFont(size=13, weight="bold"), wraplength=WRAP_LENGTH, justify="left",
        )
        header.grid(row=0, column=0, sticky="w", padx=PAD_X, pady=(20, 10))

    def _add_name_row(self, channel_name, section_title):
        FieldLabel(self, self._theme, "Name").grid(row=1, column=0, sticky="w", padx=PAD_X)

        name_entry = customtkinter.CTkEntry(self)
        name_entry.insert(0, f"{channel_name} - {section_title}")
        name_entry.grid(row=2, column=0, sticky="ew", padx=PAD_X, pady=(2, 15))
        return name_entry

    def _add_destination_row(self, default_destination):
        FieldLabel(self, self._theme, "Destination").grid(row=3, column=0, sticky="w", padx=PAD_X)

        dest_row = customtkinter.CTkFrame(self, fg_color="transparent")
        dest_row.grid(row=4, column=0, sticky="ew", padx=PAD_X, pady=(2, 15))
        dest_row.grid_columnconfigure(0, weight=1)

        destination_entry = customtkinter.CTkEntry(dest_row)
        destination_entry.insert(0, default_destination)
        destination_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        browse_button = customtkinter.CTkButton(dest_row, text="📁", width=32, command=self._on_browse)
        browse_button.grid(row=0, column=1)
        return destination_entry

    def _add_download_as_row(self):
        FieldLabel(self, self._theme, "Download as").grid(row=5, column=0, sticky="w", padx=PAD_X)

        choice_row = customtkinter.CTkFrame(self, fg_color="transparent")
        choice_row.grid(row=6, column=0, sticky="w", padx=PAD_X, pady=(2, 6))

        default_radio = customtkinter.CTkRadioButton(
            choice_row, text=f"Default ({self._default_download_text})",
            variable=self._download_as_var, value="default", command=self._on_download_as_change,
        )
        default_radio.pack(side="left", padx=(0, 15))

        custom_radio = customtkinter.CTkRadioButton(
            choice_row, text="Custom",
            variable=self._download_as_var, value="custom", command=self._on_download_as_change,
        )
        custom_radio.pack(side="left")

        custom_row = customtkinter.CTkFrame(self, fg_color="transparent")
        custom_row.grid(row=7, column=0, sticky="w", padx=PAD_X, pady=(0, 15))

        self._mp3_radio = customtkinter.CTkRadioButton(
            custom_row, text="MP3", variable=self._custom_mode_var, value="mp3",
            command=self._on_custom_mode_change, state="disabled",
        )
        self._mp3_radio.pack(side="left", padx=(0, 10))

        self._mp4_radio = customtkinter.CTkRadioButton(
            custom_row, text="MP4", variable=self._custom_mode_var, value="mp4",
            command=self._on_custom_mode_change, state="disabled",
        )
        self._mp4_radio.pack(side="left", padx=(0, 15))

        self._quality_selector = QualitySelector(custom_row, width=110)
        self._quality_selector.widget.configure(state="disabled")
        self._quality_selector.widget.pack(side="left")

    def _add_auto_download_row(self):
        FieldLabel(self, self._theme, "Auto-download").grid(row=8, column=0, sticky="w", padx=PAD_X)

        auto_row = customtkinter.CTkFrame(self, fg_color="transparent")
        auto_row.grid(row=9, column=0, sticky="w", padx=PAD_X, pady=(2, 15))

        off_radio = customtkinter.CTkRadioButton(auto_row, text="Off", variable=self._auto_download_var, value="off")
        off_radio.pack(side="left", padx=(0, 15))

        on_radio = customtkinter.CTkRadioButton(auto_row, text="On", variable=self._auto_download_var, value="on")
        on_radio.pack(side="left")

    def _add_poll_interval_row(self):
        FieldLabel(self, self._theme, "Poll interval").grid(row=10, column=0, sticky="w", padx=PAD_X)

        interval_row = customtkinter.CTkFrame(self, fg_color="transparent")
        interval_row.grid(row=11, column=0, sticky="w", padx=PAD_X, pady=(2, 15))

        default_radio = customtkinter.CTkRadioButton(
            interval_row, text="Default (min)", variable=self._interval_mode_var, value="default",
            command=self._on_interval_mode_change,
        )
        default_radio.pack(side="left", padx=(0, 15))

        custom_radio = customtkinter.CTkRadioButton(
            interval_row, text="Custom (min):", variable=self._interval_mode_var, value="custom",
            command=self._on_interval_mode_change,
        )
        custom_radio.pack(side="left", padx=(0, 6))

        custom_interval_entry = customtkinter.CTkEntry(interval_row, width=60, state="disabled")
        custom_interval_entry.pack(side="left")
        return custom_interval_entry

    def _add_navigation_buttons(self):
        btn_row = customtkinter.CTkFrame(self, fg_color="transparent")
        btn_row.grid(row=13, column=0, sticky="ew", padx=PAD_X, pady=(10, 20))
        btn_row.grid_columnconfigure((0, 1), weight=1)

        cancel_button = customtkinter.CTkButton(
            btn_row, text="Cancel", command=self.destroy, **self._theme.style("button_ghost_dialog"),
        )
        cancel_button.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        next_button = customtkinter.CTkButton(btn_row, text="Next →", command=self._on_submit)
        next_button.grid(row=0, column=1, sticky="ew")
        return cancel_button, next_button

    def _apply_initial_values(self):
        if not self._initial:
            return
        saved = self._initial

        self._display_name_entry.delete(0, "end")
        self._display_name_entry.insert(0, saved["section_name"])
        self._destination_entry.delete(0, "end")
        self._destination_entry.insert(0, saved["destination_path"])
        self._auto_download_var.set("on" if saved["auto_download"] else "off")

        self._custom_mode_var.set(saved["mode"])
        self._quality_selector.switch_mode(saved["mode"])
        self._quality_selector.set_value(saved["quality"])
        self._download_as_var.set("custom")
        self._on_download_as_change()

        self._interval_mode_var.set("custom")
        self._on_interval_mode_change()
        self._custom_interval_entry.insert(0, str(saved["poll_interval_min"]))

        self._next_button.configure(text="Save")