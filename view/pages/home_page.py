import customtkinter

from view.components.controls import DestinationPicker, LabeledEntry, ModeQualityBar, StatusLine
from view.components.layout import stack
from controller.settings_controller import EncoderScope

TITLE_FONT_SIZE = 18
PAGE_PAD_X = 30


class HomePage(customtkinter.CTkFrame):
    def __init__(self, parent, theme, download_controller, folder_controller, thread_dispatcher):
        super().__init__(parent, **theme.style("page"))

        self._download_controller = download_controller
        self._folder_controller = folder_controller
        self._ui = thread_dispatcher

        self._job = None

        self._title = None
        self._url = None
        self._destination = None
        self._mode_and_quality = None
        self._progress = None
        self._status = None
        self._download_button = None
        self._cancel_button = None

        self._setup_page(theme)        

    # Public Methods
    def set_base_folder_path(self, path: str):
        self._destination.set_destination(path)    
    
    # Private Setter Callbacks
    def _set_download_enabled(self, enabled: bool):
        self._download_button.configure(state="normal" if enabled else "disabled")

    def _set_cancel_enabled(self, enabled: bool):
        if enabled:
            self._cancel_button.configure(state="normal")
            self._cancel_button.grid()
            self._progress.set(0)
            self._progress.grid()
        else:
            self._cancel_button.grid_remove()
            self._progress.grid_remove()

    def _set_progress(self, value: int):
        self._progress.set(value / 100)

    def _set_status(self, status: str):
        self._status.set_status(status)

    # Event Handlers
    def _on_download_clicked(self):
        if self._download_button.cget("state") == "disabled":
            return

        data = self._form_data()
        self._job = self._download_controller.download_requested(
            data,
            data["path"],
            EncoderScope.HOME,
            self._ui.wrap(self._set_download_enabled),
            self._ui.wrap(self._set_cancel_enabled),
            self._ui.wrap(self._set_progress),
            self._ui.wrap(self._set_status),
        )
        if self._job:
            self._folder_controller.store_destination_path(data["path"])

    def _on_cancel_clicked(self):
        if self._job:
            self._download_controller.cancel_download(self._job)

    # Private Methods
    def _setup_page(self, theme):
        self._title = customtkinter.CTkLabel(self, text="Media Downloader", font=customtkinter.CTkFont(size=TITLE_FONT_SIZE, weight="bold"),)
        self._url = LabeledEntry(self, theme, label="URL", placeholder="Paste a supported URL", on_submit=self._on_download_clicked,)
        self._destination = DestinationPicker(self, theme, start_dir=self._folder_controller.get_base_directory, on_change=self._folder_controller.store_destination_path,)

        self._mode_and_quality = ModeQualityBar(self, theme)
        spacer = customtkinter.CTkFrame(self, fg_color="transparent", height=0)

        self._progress = customtkinter.CTkProgressBar(self, height=10)
        self._status = StatusLine(self, theme, text="Ready")

        action_row = self._create_action_row(theme)
        
        stack(
            self,
            [
                self._title, self._url, self._destination, self._mode_and_quality, 
                spacer, self._progress, self._status, action_row
            ],
            padx=PAGE_PAD_X, stretch=spacer,
        )

        self._set_cancel_enabled(False)

    def _create_action_row(self, theme):
        row = customtkinter.CTkFrame(self, fg_color="transparent")
        row.grid_columnconfigure(0, weight=1)

        self._download_button = customtkinter.CTkButton(
            row, text="⭳ Download", height=45,
            font=customtkinter.CTkFont(size=15, weight="bold"),
            command=self._on_download_clicked,
        )
        self._download_button.grid(row=0, column=0, sticky="ew")

        self._cancel_button = customtkinter.CTkButton(
            row, text="Cancel", width=110, height=45,
            command=self._on_cancel_clicked, **theme.style("button_ghost"),
        )
        self._cancel_button.grid(row=0, column=1, sticky="e", padx=(10, 0))

        return row

    def _form_data(self) -> dict:
        path = self._folder_controller.normalize_path(self._destination.get_destination())
        return {
            "url": self._url.get_entry(),
            "path": path or "",
            "mode": self._mode_and_quality.get_mode(),
            "quality": self._mode_and_quality.get_quality(),
        }