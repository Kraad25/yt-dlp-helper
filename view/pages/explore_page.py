import os

import customtkinter
from yt_dlp.utils import sanitize_filename

from view.components.controls import DestinationPicker, ModeQualityBar, StatusLine
from view.components.layout import stack
from view.dialogs.add_watch_dialog import AddWatchDialog
from view.dialogs.backfill_dialog import BackFillDialog
from view.dialogs.new_items_prompts import NewItemsPrompts
from view.panels.results_panel import SEARCH_HINT, ResultsPanel
from view.panels.watchlist_panel import WatchlistPanel

TITLE_FONT_SIZE = 18
PAGE_PAD_X = 30
STATUS_AREA_HEIGHT = 45
REFRESH_DELAY_MS = 150


class ExplorePage(customtkinter.CTkFrame):
    def __init__(self, parent, theme, explore_controller, folder_controller, settings_controller, thread_dispatcher):
        super().__init__(parent, **theme.style("page"))

        self._theme = theme
        self._explore_controller = explore_controller
        self._folder_controller = folder_controller
        self._settings_controller = settings_controller
        self._ui = thread_dispatcher

        self._watchlist_panel = None
        self._destination = None
        self._mode_and_quality = None
        self._results_panel = None
        self._status = None
        self._queue_status = None

        self._new_items = NewItemsPrompts(
            self, theme, on_answered=self._on_new_items_answered, on_dismissed=self._on_new_items_dismissed,
        )

        self._setup_page(theme)
        self._connect_controller_callbacks()
        self._watchlist_panel.refresh()

    # Public Methods
    def set_base_folder_path(self, path: str):
        self._destination.set_destination(path)

    # Private Setter Callbacks
    def _set_status(self, status: str):
        self._status.set_status(status)

    # Event Handlers
    def _on_download_clicked(self, item_data: dict):
        base_path = self._destination.get_destination()
        if not base_path:
            self._set_status("Set a destination folder first.")
            return

        accepted = self._explore_controller.download(
            item_data.get("url"),
            self._mode_and_quality.get_mode(),
            self._mode_and_quality.get_quality(),
            base_path,
            update_status=self._ui.wrap(self._set_status),
        )
        if accepted:
            self._folder_controller.store_destination_path(base_path)

    def _on_queue_update(self):
        self._ui.post(self._refresh_queue_status)

    def _on_add_section_to_watchlist(self, channel_name: str, section_title: str):
        base_folder = self._destination.get_destination()
        safe_name = sanitize_filename(channel_name or "").strip(" .")

        if base_folder and safe_name:
            default_destination = self._folder_controller.normalize_path(os.path.join(base_folder, safe_name))
        else:
            default_destination = base_folder

        AddWatchDialog(
            self, self._theme,
            channel_name=channel_name,
            section_title=section_title,
            default_destination=default_destination,
            default_download_text=self._default_download_text(),
            on_confirm=self._on_watch_channel_confirmed,
        )

    def _on_watch_channel_confirmed(self, section_name, destination, auto_download, poll_interval, mode, quality):
        error = self._explore_controller.start_watch(
            section_name, destination, auto_download, poll_interval, mode, quality,
            on_ready=self._ui.wrap(self._on_section_index_ready),
            on_error=self._ui.wrap(self._set_status),
        )
        if error:
            self._set_status(error)
            return

        self._set_status("Loading all videos...")

    def _on_section_index_ready(self, items: list, truncated: bool):
        self._open_backfill_dialog(items, truncated)

    def _on_backfill_confirmed(self, selected: list):
        ticked_ids = {item["id"] for item in selected}
        error = self._explore_controller.finish_watch(ticked_ids)
        self._set_status(error if error else "Added to your watch list")
        if not error:
            self._watchlist_panel.refresh()

    def _on_backfill_cancelled(self):
        self._set_status("Cancelled, nothing added to your watch list")

    def _on_watch_edit_clicked(self, watch: dict):
        AddWatchDialog(
            self, self._theme,
            channel_name=watch["section_name"],
            section_title="",
            default_destination=watch["destination_path"],
            default_download_text=self._default_download_text(),
            on_confirm=lambda *values: self._on_watch_edit_confirmed(watch, *values),
            initial=watch,
        )

    def _on_watch_edit_confirmed(self, watch, section_name, destination, auto_download, poll_interval, mode, quality):
        error = self._explore_controller.update_watch(
            watch["section_url"], section_name, destination, auto_download, poll_interval, mode, quality,
        )
        self._set_status(error if error else f"Saved: {section_name}")
        if not error:
            self.after(REFRESH_DELAY_MS, self._watchlist_panel.refresh)

    def _on_new_items_found(self, watch: dict, items: list):
        if self._new_items.has_waiting(watch["section_url"]):
            return

        self._watchlist_panel.refresh()
        self._new_items.add(watch, items)

    def _on_new_items_answered(self, watch: dict, items: list, selected: list):
        ticked_ids = {item["id"] for item in selected}
        self._explore_controller.resolve_new_items(
            watch["section_url"], [item["id"] for item in items], ticked_ids,
        )
        if ticked_ids:
            self._set_status(f"Downloading {len(ticked_ids)} new from {watch['section_name']}")
        else:
            self._set_status(f"Ignored new releases in {watch['section_name']}")

        self._watchlist_panel.refresh()

    def _on_new_items_dismissed(self):
        self._watchlist_panel.refresh()

    # Private Methods
    def _setup_page(self, theme):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._watchlist_panel = WatchlistPanel(
            self, theme, self._explore_controller,
            on_edit=self._on_watch_edit_clicked,
            on_new_items=self._on_new_items_found,
            on_status=self._set_status,
        )
        self._watchlist_panel.grid(row=0, column=0, sticky="nsew", padx=(10, 0), pady=10)

        main = customtkinter.CTkFrame(self, fg_color="transparent")
        main.grid(row=0, column=1, sticky="nsew")
        self._setup_main(main, theme)

    def _setup_main(self, main, theme):
        title = customtkinter.CTkLabel(
            main, text="Explore YouTube", font=customtkinter.CTkFont(size=TITLE_FONT_SIZE, weight="bold"),
        )
        self._destination = DestinationPicker(
            main, theme,
            start_dir=self._folder_controller.get_base_directory,
            on_change=self._folder_controller.store_destination_path,
        )
        self._mode_and_quality = ModeQualityBar(main, theme)
        self._results_panel = ResultsPanel(
            main, theme, self._explore_controller, self._ui,
            on_status=self._set_status,
            on_download=self._on_download_clicked,
            on_add_section=self._on_add_section_to_watchlist,
        )
        status_area = self._create_status_area(main, theme)

        stack(
            main,
            [title, self._destination, self._mode_and_quality, self._results_panel, status_area],
            padx=PAGE_PAD_X, stretch=self._results_panel,
        )
        self._results_panel.grid_configure(sticky="nsew")  # stack() uses "ew"; the results must also fill the height

    def _create_status_area(self, parent, theme):
        area = customtkinter.CTkFrame(parent, fg_color="transparent", height=STATUS_AREA_HEIGHT)
        area.grid_propagate(False)
        area.grid_columnconfigure(0, weight=1)
        area.grid_rowconfigure(0, weight=1)

        self._status = StatusLine(area, theme, text=SEARCH_HINT)
        self._status.grid(row=0, column=0, sticky="w")

        self._queue_status = StatusLine(area, theme)
        self._queue_status.grid(row=1, column=0, sticky="sw")
        self._queue_status.grid_remove()
        return area

    def _connect_controller_callbacks(self):
        self._explore_controller.set_on_queue_update_callback(self._on_queue_update)
        self._explore_controller.set_on_new_items_callback(
            lambda watch, items: self._ui.post(self._on_new_items_found, watch, items)
        )

    def _default_download_text(self) -> str:
        mode = self._settings_controller.get_watch_mode()
        quality = self._settings_controller.get_watch_quality()
        return f"{mode.upper()}, {quality}"

    def _open_backfill_dialog(self, items: list, truncated: bool):
        if not items:
            self._set_status("Nothing to back-fill here.")
            return

        self._set_status(f"Showing first {len(items)}" if truncated else f"{len(items)} videos found")
        BackFillDialog(
            self, self._theme,
            items=items,
            on_confirm=self._on_backfill_confirmed,
            on_cancel=self._on_backfill_cancelled,
        )

    def _refresh_queue_status(self):
        status = self._explore_controller.get_queue_status()

        if status["downloading"] == 0 and status["waiting"] == 0 and status["transcoding"] == 0:
            self._queue_status.grid_remove()
            if status["finished"] or status["failed"]:
                text = f"Downloaded: {status['finished']} items"
                if status["failed"]:
                    text += f", Failed: {status['failed']} (check log)"
                self._set_status(text)
            return

        text = (
            f"Downloading: {status['downloading']}   Waiting: {status['waiting']}   "
            f"Transcoding: {status['transcoding']}   Finished: {status['finished']}"
        )
        if status["failed"]:
            text += f"   Failed: {status['failed']}"
        self._queue_status.set_status(text)
        self._queue_status.grid()