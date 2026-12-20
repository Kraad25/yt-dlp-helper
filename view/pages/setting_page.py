import customtkinter

from view.components.controls import StatusLine, attach_edit_menu
from view.components.layout import ScrollList, Sidebar, FormRows, stack

from model.validators import WatcherValidator

TITLE_FONT_SIZE = 18
NAV_FONT_SIZE = 14
SMALL_FONT_SIZE = 12
VALUE_FONT_SIZE = 13

PAGE_PAD_X = 30
TITLE_PAD_Y = (20, 2)
SUBTITLE_PAD_Y = (0, 12)
PANEL_PAD_Y = (0, 15)
PANEL_INNER_PAD = 6

SUBTITLE_WRAP = 560
UPDATE_STATUS_WRAP = 480
CONTROL_HEIGHT = 28
NAV_BUTTON_HEIGHT = 36
ENCODER_MENU_WIDTH = 200
WATCH_MENU_WIDTH = 110
INTERVAL_ENTRY_WIDTH = 70

REDETECT_TEXT = "Re-detect encoders"
UPDATE_TEXT = "Update"


class SettingsSection:
    GENERAL = "general"
    HOME = "home"
    EXPLORE = "explore"

class SettingPage(customtkinter.CTkFrame):
    SECTION_LABELS = {
        SettingsSection.GENERAL: "General",
        SettingsSection.HOME: "Home View",
        SettingsSection.EXPLORE: "Explore View",
    }

    PARALLEL_DOWNLOAD_CHOICES = [1, 2, 3, 4]
    PARALLEL_TRANSCODING_CHOICES = [1, 2]
    DOWNLOAD_QUEUE_LIMIT_CHOICES = [50, 100, 200]

    def __init__(self, parent, theme, settings_controller, thread_dispatcher, on_restart, startup_notice: str | None = None):
        super().__init__(parent, **theme.style("page"))

        self._theme = theme
        self._settings_controller = settings_controller
        self._ui = thread_dispatcher
        self._on_restart = on_restart

        self._nav_idle = theme.style("button_nav")
        self._nav_active = theme.style("button_nav_active")
        self._nav_font_idle = customtkinter.CTkFont(size=NAV_FONT_SIZE)
        self._nav_font_active = customtkinter.CTkFont(size=NAV_FONT_SIZE, weight="bold")
        self._nav_buttons: dict = {}
        self._pages: dict = {}

        self._encoder_type_by_name: dict = {}
        self._encoder_var = customtkinter.StringVar(value="CPU (default)")
        self._parallel_downloads_var = customtkinter.StringVar(value="2")
        self._parallel_transcodes_var = customtkinter.StringVar(value="1")
        self._queue_limit_var = customtkinter.StringVar(value="200")
        self._watch_mode_var = customtkinter.StringVar(value="MP3")
        self._watch_quality_var = customtkinter.StringVar(value="192 kbps")

        self._encoder_menu = None
        self._redetect_button = None
        self._update_button = None
        self._update_status = None
        self._watch_quality_menu = None
        self._watch_interval_entry = None
        self._watch_interval_error = None

        self._setup_page()

        self._refresh_encoders()
        self._refresh_queue_settings()
        self._refresh_watch_defaults()

        self._settings_controller.detect_encoders(on_done=self._ui.wrap(self._on_encoders_detected))

        if startup_notice:
            self._set_update_status(startup_notice)

    # Private Setter Callbacks
    def _set_redetect_busy(self, busy: bool):
        if busy:
            self._redetect_button.configure(state="disabled", text="Detecting...")
        else:
            self._redetect_button.configure(state="normal", text=REDETECT_TEXT)

    def _set_update_busy(self, busy: bool):
        if busy:
            self._update_button.configure(state="disabled", text="Updating...")
        else:
            self._update_button.configure(state="normal", text=UPDATE_TEXT)

    def _set_update_status(self, message: str):
        self._update_status.set_status(message)

    def _set_watch_interval_text(self, value: int):
        self._watch_interval_entry.delete(0, "end")
        self._watch_interval_entry.insert(0, str(value))

    # Event Handlers
    def _on_general_encoder_changed(self, name: str):
        encoder_type = self._encoder_type_by_name.get(name)
        if not encoder_type:
            return
        
        self._settings_controller.set_general_encoder(encoder_type)

    def _on_redetect_clicked(self):
        self._set_redetect_busy(True)
        self._settings_controller.detect_encoders(
            on_done=self._ui.wrap(self._on_encoders_detected),
            force_refresh=True,
        )

    def _on_encoders_detected(self):
        self._refresh_encoders()
        self._set_redetect_busy(False)

    def _on_parallel_downloads_changed(self, value: str):
        self._settings_controller.set_parallel_downloads(value)

    def _on_parallel_transcodes_changed(self, value: str):
        self._settings_controller.set_parallel_transcodes(value)

    def _on_queue_limit_changed(self, value: str):
        self._settings_controller.set_queue_limit(value)

    def _on_update_clicked(self):
        started = self._settings_controller.check_for_updates(
            on_status=self._ui.wrap(self._set_update_status),
            on_done=self._ui.wrap(self._on_update_finished),
        )
        if not started:
            return

        self._set_update_busy(True)
        self._set_update_status("Checking and Updating")

    def _on_update_finished(self):
        self._set_update_busy(False)

    def _on_restart_clicked(self):
        self._on_restart()

    def _on_watch_mode_changed(self, value: str):
        self._settings_controller.set_watch_mode(value.lower())
        self._refresh_watch_defaults()

    def _on_watch_quality_changed(self, value: str):
        self._settings_controller.set_watch_quality(value)

    def _on_watch_interval_committed(self, event=None):
        ok = self._settings_controller.set_watch_poll_interval(self._watch_interval_entry.get())
        self._watch_interval_error.configure(text="" if ok else f"Enter an interval number, {WatcherValidator.MIN_POLL_INTERVAL} or more")
        self._set_watch_interval_text(self._settings_controller.get_watch_poll_interval())

    # Private Methods
    ## Page setup
    def _setup_page(self):
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        sidebar = Sidebar(self, self._theme, title="Settings")
        sidebar.grid(row=0, column=0, sticky="nsew", padx=(10, 0), pady=10)
        self._create_nav_buttons(sidebar.body)

        self._pages[SettingsSection.GENERAL] = self._create_general_page(self)
        self._pages[SettingsSection.HOME] = self._create_home_page(self)
        self._pages[SettingsSection.EXPLORE] = self._create_explore_page(self)

        for page in self._pages.values():
            page.grid(row=0, column=1, sticky="nsew")

        self._show_section(SettingsSection.GENERAL)

    def _create_nav_buttons(self, parent):
        for section, label in self.SECTION_LABELS.items():
            self._nav_buttons[section] = customtkinter.CTkButton(
                parent, text=label, anchor="w", height=NAV_BUTTON_HEIGHT,
                command=lambda name=section: self._show_section(name),
                **self._nav_idle,
            )
        stack(parent, list(self._nav_buttons.values()), padx=4, pady=2)

    def _show_section(self, section: str):
        for name, page in self._pages.items():
            if name == section:
                page.grid()
            else:
                page.grid_remove()

        for name, button in self._nav_buttons.items():
            is_active = name == section
            button.configure(
                **(self._nav_active if is_active else self._nav_idle),
                font=self._nav_font_active if is_active else self._nav_font_idle,
            )

    def _create_page(self, parent, title: str, subtitle: str):        
        page = customtkinter.CTkFrame(parent)

        title_label = customtkinter.CTkLabel(
            page, text=title, anchor="w",
            font=customtkinter.CTkFont(size=TITLE_FONT_SIZE, weight="bold"),
        )
        subtitle_label = customtkinter.CTkLabel(
            page, text=subtitle, anchor="w", justify="left", wraplength=SUBTITLE_WRAP,
            font=customtkinter.CTkFont(size=SMALL_FONT_SIZE), **self._theme.style("label_muted"),
        )
        panel = customtkinter.CTkFrame(page, **self._theme.style("panel"))
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(0, weight=1)

        scroll = ScrollList(panel)
        scroll.grid(row=0, column=0, sticky="nsew", padx=PANEL_INNER_PAD, pady=PANEL_INNER_PAD)

        stack(page, [title_label, subtitle_label, panel], padx=PAGE_PAD_X, pady=0, stretch=panel)

        title_label.grid_configure(pady=TITLE_PAD_Y)
        subtitle_label.grid_configure(pady=SUBTITLE_PAD_Y)
        panel.grid_configure(pady=PANEL_PAD_Y, sticky="nsew")

        return page, scroll, subtitle_label

    def _create_general_page(self, parent):
        page, scroll, subtitle = self._create_page(parent, "General Settings", "Defaults for the whole app. Home and Explore use these until you change them there.")

        restart_button = customtkinter.CTkButton(page, text="Restart now", width=80, height=CONTROL_HEIGHT, command=self._on_restart_clicked)
        restart_button.grid(row=subtitle.grid_info()["row"], column=0, sticky="e", padx=(0, PAGE_PAD_X), pady=SUBTITLE_PAD_Y)

        self._update_status = StatusLine(scroll, self._theme)
        self._update_status.configure(justify="left", wraplength=UPDATE_STATUS_WRAP)

        encoder_controls = self._create_encoder_controls(scroll)
        update_button = self._create_update_button(scroll)

        rows = FormRows(scroll, self._theme)
        rows.heading("Encoder")
        rows.setting("Video encoder", encoder_controls)
        rows.heading("Updates")
        rows.setting("yt-dlp & ffmpeg", update_button)
        rows.note(self._update_status)

        return page

    def _create_home_page(self, parent):
        page, scroll, _ = self._create_page(parent, "Home Settings", "Settings for Home view or Manual downloads")

        download_workers_label = self._create_value_label(scroll, "1 (fixed)")
        transcode_workers_label = self._create_value_label(scroll, "1 (fixed)")

        rows = FormRows(scroll, self._theme)
        rows.heading("Download Queue")
        rows.setting("Download workers", download_workers_label)
        rows.setting("Transcode workers", transcode_workers_label)

        return page

    def _create_explore_page(self, parent):
        page, scroll, _ = self._create_page(parent, "Explore View & Watcher Settings", "Settings for Explore and Watcher downloads")

        self._watch_interval_error = customtkinter.CTkLabel(scroll, text="", anchor="w", font=customtkinter.CTkFont(size=SMALL_FONT_SIZE), **self._theme.style("label_error"))
        self._watch_quality_menu = self._create_option_menu(scroll, self._watch_quality_var, ["192 kbps"], self._on_watch_quality_changed, WATCH_MENU_WIDTH)

        download_workers_menu = self._create_option_menu(scroll, self._parallel_downloads_var, self.PARALLEL_DOWNLOAD_CHOICES, self._on_parallel_downloads_changed)
        transcode_workers_menu = self._create_option_menu(scroll, self._parallel_transcodes_var, self.PARALLEL_TRANSCODING_CHOICES, self._on_parallel_transcodes_changed)
        download_queue_limit_menu = self._create_option_menu(scroll, self._queue_limit_var, self.DOWNLOAD_QUEUE_LIMIT_CHOICES, self._on_queue_limit_changed)

        mode_menu = self._create_option_menu(scroll, self._watch_mode_var, ["MP3", "MP4"], self._on_watch_mode_changed, WATCH_MENU_WIDTH)
        interval_controls = self._create_interval_controls(scroll)

        rows = FormRows(scroll, self._theme)
        rows.heading("Download Queue", hint="(Changes are applied after restart)")
        rows.setting("Download workers", download_workers_menu)
        rows.setting("Transcode workers", transcode_workers_menu)
        rows.setting("Download Queue limit", download_queue_limit_menu)

        rows.heading("Watch List Defaults")
        rows.setting("Default mode", mode_menu)
        rows.setting("Default quality", self._watch_quality_menu)
        rows.setting("Default poll interval", interval_controls)
        rows.note(self._watch_interval_error)

        return page

    ## Page setup helpers
    def _create_encoder_controls(self, parent):
        controls = customtkinter.CTkFrame(parent)

        self._encoder_menu = self._create_option_menu(controls, self._encoder_var, ["CPU (default)"], self._on_general_encoder_changed, ENCODER_MENU_WIDTH)
        self._encoder_menu.grid(row=0, column=0, sticky="e")

        self._redetect_button = customtkinter.CTkButton(
            controls, text=REDETECT_TEXT, width=80, height=CONTROL_HEIGHT,
            command=self._on_redetect_clicked, **self._theme.style("button_ghost"),
        )
        self._redetect_button.grid(row=0, column=1, sticky="e", padx=(8, 0))

        return controls

    def _create_update_button(self, parent):
        self._update_button = customtkinter.CTkButton(parent, text=UPDATE_TEXT, width=80, height=CONTROL_HEIGHT, command=self._on_update_clicked)
        return self._update_button

    def _create_interval_controls(self, parent):
        controls = customtkinter.CTkFrame(parent)

        self._watch_interval_entry = customtkinter.CTkEntry(controls, width=INTERVAL_ENTRY_WIDTH, height=CONTROL_HEIGHT, justify="center")
        self._watch_interval_entry.grid(row=0, column=0)
        attach_edit_menu(self._watch_interval_entry)

        self._watch_interval_entry.bind("<Return>", self._on_watch_interval_committed)
        self._watch_interval_entry.bind("<FocusOut>", self._on_watch_interval_committed)

        minutes = customtkinter.CTkLabel(controls, text="min", font=customtkinter.CTkFont(size=SMALL_FONT_SIZE), **self._theme.style("label_muted"))
        minutes.grid(row=0, column=1)

        return controls

    def _create_value_label(self, parent, text: str):
        return customtkinter.CTkLabel(parent, text=text, font=customtkinter.CTkFont(size=VALUE_FONT_SIZE), **self._theme.style("label_muted"))

    def _create_option_menu(self, parent, variable, values: list, command, width: int = 80):
        return customtkinter.CTkOptionMenu(
            parent, variable=variable, values=[str(value) for value in values], command=command,
            width=width, height=CONTROL_HEIGHT, dynamic_resizing=False,
        )

    ## Load saved settings into the widgets
    def _refresh_encoders(self):
        available = self._settings_controller.get_available_encoders()
        self._encoder_type_by_name = {info["name"]: info["type"] for info in available}
        self._encoder_menu.configure(values=list(self._encoder_type_by_name))

        name_by_type = {encoder_type: name for name, encoder_type in self._encoder_type_by_name.items()}
        current_type = self._settings_controller.get_general_encoder()
        self._encoder_var.set(name_by_type.get(current_type, "CPU (default)"))

    def _refresh_queue_settings(self):
        self._parallel_downloads_var.set(str(self._settings_controller.get_parallel_downloads()))
        self._parallel_transcodes_var.set(str(self._settings_controller.get_parallel_transcodes()))
        self._queue_limit_var.set(str(self._settings_controller.get_queue_limit()))

    def _refresh_watch_defaults(self):
        mode = self._settings_controller.get_watch_mode()
        self._watch_mode_var.set(mode.upper())
        self._watch_quality_menu.configure(values=self._settings_controller.get_quality_choices(mode))
        self._watch_quality_var.set(self._settings_controller.get_watch_quality())
        self._set_watch_interval_text(self._settings_controller.get_watch_poll_interval())
