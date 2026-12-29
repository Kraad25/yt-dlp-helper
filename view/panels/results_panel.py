import tkinter as tk

import customtkinter

from view.components.controls import attach_edit_menu
from view.components.layout import ScrollList

SEARCH_HINT = "Type something and hit search"
THUMB_SIZE = (112, 63)


class ViewMode:
    SEARCH = "search"
    CHANNEL = "channel"
    SECTION = "section"


class ResultsPanel(customtkinter.CTkFrame):
    def __init__(self, parent, theme, explore_controller, thread_dispatcher, on_status, on_download, on_add_section):
        super().__init__(parent, **theme.style("panel"))

        self._theme = theme
        self._explore_controller = explore_controller
        self._ui = thread_dispatcher
        self._on_status = on_status
        self._on_download = on_download
        self._on_add_section = on_add_section

        self._search_entry = None
        self._back_button = None
        self._tab_bar = None
        self._show_more_button = None
        self._results_list = None
        self._context_menu = None

        self._view_mode = ViewMode.SEARCH
        self._search_entries: list[dict] = []
        self._search_has_more = False
        self._current_sections: list[dict] = []
        self._current_section_title = ""
        self._current_channel_name = ""

        self._rows_shown = 0
        self._render_generation = 0
        self._thumb_refs = []

        self._setup_panel()

    # Event Handlers
    def _on_search_clicked(self):
        query = self._search_entry.get().strip()
        if not query:
            return

        self._set_view_mode(ViewMode.SEARCH)
        self._explore_controller.mark_requests_stale()
        self._search_entries.clear()
        self._clear_results()
        self._on_status(f"Searching for '{query}'...")
        self._explore_controller.search(
            query,
            on_results=self._ui.wrap(self._on_results_ready),
            on_error=self._ui.wrap(self._on_search_error),
        )

    def _on_show_more_clicked(self):
        self._show_more_button.configure(state="disabled")
        self._on_status("Loading more...")
        if self._view_mode == ViewMode.SECTION:
            self._explore_controller.show_more_section(
                on_ready=self._ui.wrap(self._on_section_items_ready),
                on_error=self._ui.wrap(self._on_browse_error),
            )
        else:
            self._explore_controller.show_more_search(
                on_results=self._ui.wrap(self._on_results_ready),
                on_error=self._ui.wrap(self._on_search_error),
            )

    def _on_channel_clicked(self, channel_url: str, channel_name: str = ""):
        if not channel_url:
            self._on_status("This result has no channel link.")
            return

        self._explore_controller.mark_requests_stale()
        self._current_channel_name = channel_name
        self._clear_results()
        self._set_view_mode(ViewMode.CHANNEL)
        self._explore_controller.browse_channel(
            channel_url,
            on_ready=self._ui.wrap(self._on_sections_ready),
            on_error=self._ui.wrap(self._on_browse_error),
        )

    def _on_section_tab_clicked(self, section: dict):
        self._current_section_title = section["title"]

        self._clear_results()
        self._set_view_mode(ViewMode.SECTION)
        self._render_tab_bar(active_title=section["title"])
        self._on_status(f"Loading {section['title']}...")
        self._explore_controller.browse_section(
            section["url"],
            on_ready=self._ui.wrap(self._on_section_items_ready),
            on_error=self._ui.wrap(self._on_browse_error),
        )

    def _on_back_clicked(self):
        self._explore_controller.mark_requests_stale()
        self._clear_results()
        self._set_view_mode(ViewMode.SEARCH)
        self._restore_search_results()

    def _on_item_right_clicked(self, event, item_data: dict):
        self._context_menu.delete(0, "end")

        if item_data.get("type", "video") == "playlist":
            label = f"Download release: {item_data.get('title', 'this release')}"
        else:
            label = f"Download: {item_data.get('title', 'this video')}"

        self._context_menu.add_command(label=label, command=lambda: self._on_download(item_data))

        if self._view_mode == ViewMode.SECTION:
            self._context_menu.add_separator()
            self._context_menu.add_command(
                label=f"Add '{self._current_section_title}' to watch list",
                command=self._on_add_section_clicked,
            )

        try:
            self._context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self._context_menu.grab_release()

    def _on_add_section_clicked(self):
        self._on_add_section(self._current_channel_name, self._current_section_title)

    # Event Completion Handlers
    def _on_results_ready(self, batch: list, has_more: bool):
        if not batch and self._rows_shown == 0:
            self._on_status("No results found")
            return

        self._search_entries.extend(batch)
        self._search_has_more = has_more

        self._add_rows(batch, clickable_channel=True)
        self._on_status(f"{self._rows_shown} results")
        self._set_show_more_visible(has_more)

    def _on_sections_ready(self, sections: list):
        self._current_sections = sections
        self._render_tab_bar()
        self._on_status("Pick a tab to browse" if sections else "No sections found for this channel.")

    def _on_section_items_ready(self, items: list, has_more: bool):
        if not items and self._rows_shown == 0:
            self._on_status(f"{self._current_section_title}: nothing here yet.")
            return

        self._add_rows(items, clickable_channel=False)
        self._on_status(f"{self._current_section_title}: {self._rows_shown} items")
        self._set_show_more_visible(has_more)

    def _on_search_error(self, error_message: str):
        self._show_more_button.configure(state="normal")
        self._on_status(error_message)

    def _on_browse_error(self, error_message: str):
        self._show_more_button.configure(state="normal")
        self._on_status(error_message)

    # Private Methods: setup
    def _setup_panel(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self._create_search_row()

        self._tab_bar = customtkinter.CTkFrame(self, fg_color="transparent")
        self._tab_bar.grid(row=1, column=0, sticky="ew", padx=10, pady=(8, 0))
        self._tab_bar.grid_remove()

        self._create_show_more_button()

        self._results_list = ScrollList(self)
        self._results_list.grid(row=3, column=0, sticky="nsew", padx=6, pady=(8, 6))

        self._context_menu = tk.Menu(self, tearoff=0)

    def _create_search_row(self):
        search_row = customtkinter.CTkFrame(self, fg_color="transparent")
        search_row.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 0))
        search_row.grid_columnconfigure(1, weight=1)

        self._back_button = customtkinter.CTkButton(
            search_row, text="← Back", width=70, height=32,
            command=self._on_back_clicked, **self._theme.style("button_ghost"),
        )
        self._back_button.grid(row=0, column=0, sticky="w", padx=(0, 8))
        self._back_button.grid_remove()

        self._search_entry = customtkinter.CTkEntry(search_row, placeholder_text="Search YouTube", height=32)
        self._search_entry.grid(row=0, column=1, sticky="ew", padx=(0, 8))
        self._search_entry.bind("<Return>", lambda event: self._on_search_clicked())
        attach_edit_menu(self._search_entry)

        search_button = customtkinter.CTkButton(search_row, text="🔍", width=36, height=32, command=self._on_search_clicked)
        search_button.grid(row=0, column=2, sticky="e")

    def _create_show_more_button(self):
        self._show_more_button = customtkinter.CTkButton(
            self, text="Show more", width=80, height=20,
            font=customtkinter.CTkFont(size=12, underline=True),
            command=self._on_show_more_clicked, **self._theme.style("button_link"),
        )
        self._show_more_button.grid(row=2, column=0, sticky="e", padx=14, pady=(4, 0))
        self._show_more_button.grid_remove()

    # Private Methods: navigation
    def _set_view_mode(self, mode: str):
        self._view_mode = mode
        if mode == ViewMode.SEARCH:
            self._back_button.grid_remove()
            self._tab_bar.grid_remove()
        else:
            self._back_button.grid()
            self._tab_bar.grid()

    def _set_show_more_visible(self, visible: bool):
        self._show_more_button.configure(state="normal")
        if visible:
            self._show_more_button.grid()
        else:
            self._show_more_button.grid_remove()

    # Private Methods: rendering
    def _render_tab_bar(self, active_title: str = None):
        for widget in self._tab_bar.winfo_children():
            widget.destroy()

        for section in self._current_sections:
            style = "button_tab_active" if section["title"] == active_title else "button_ghost"
            button = customtkinter.CTkButton(
                self._tab_bar, text=section["title"], height=28, width=90,
                command=lambda s=section: self._on_section_tab_clicked(s),
                **self._theme.style(style),
            )
            button.pack(side="left", padx=(0, 6))

    def _add_rows(self, entries: list, clickable_channel: bool):
        for entry in entries:
            self._render_item_row(entry, self._rows_shown, clickable_channel)
            self._rows_shown += 1

    def _render_item_row(self, entry: dict, index: int, clickable_channel: bool):
        kind = entry.get("type", "video")

        row = customtkinter.CTkFrame(self._results_list, **self._theme.style("result_row"))
        row.grid(row=index, column=0, sticky="ew", pady=4, padx=2)
        row.grid_columnconfigure(1, weight=1)

        thumb_label = customtkinter.CTkLabel(row, text="...", width=THUMB_SIZE[0], height=THUMB_SIZE[1], **self._theme.style("label_placeholder"))
        thumb_label.grid(row=0, column=0, padx=8, pady=8, sticky="w")
        self._start_thumbnail(thumb_label, entry, kind)

        text_frame = customtkinter.CTkFrame(row, fg_color="transparent")
        text_frame.grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=8)
        text_frame.grid_columnconfigure(0, weight=1)

        title_label = customtkinter.CTkLabel(
            text_frame, text=entry.get("title", "Untitled"), font=customtkinter.CTkFont(size=12, weight="bold"),
            anchor="w", justify="left", wraplength=280,
        )
        title_label.grid(row=0, column=0, sticky="w")

        subtitle_label = customtkinter.CTkLabel(
            text_frame, text=self._subtitle_for(entry, kind), font=customtkinter.CTkFont(size=11),
            anchor="w", **self._theme.style("label_secondary"),
        )
        subtitle_label.grid(row=1, column=0, sticky="w")

        if clickable_channel and kind != "playlist" and entry.get("channel_url"):
            channel_url = entry["channel_url"]
            channel_name = entry.get("channel", "")
            subtitle_label.configure(cursor="hand2")
            subtitle_label.bind("<Button-1>", lambda e, url=channel_url, name=channel_name: self._on_channel_clicked(url, name))

        for widget in (row, thumb_label, text_frame):
            widget.bind("<Button-3>", lambda e, data=entry: self._on_item_right_clicked(e, data))

    def _subtitle_for(self, entry: dict, kind: str) -> str:
        if kind == "playlist":
            return "Album / Release"

        channel = entry.get("channel", "")
        duration_text = self._format_duration(entry.get("duration"))
        return f"{channel}  •  {duration_text}" if channel else duration_text

    def _format_duration(self, seconds) -> str:
        if not seconds:
            return ""
        minutes, secs = divmod(int(seconds), 60)
        hours, minutes = divmod(minutes, 60)
        if hours:
            return f"{hours}:{minutes:02d}:{secs:02d}"
        return f"{minutes}:{secs:02d}"

    def _clear_results(self):
        self._render_generation += 1
        self._show_more_button.grid_remove()
        self._show_more_button.configure(state="normal")
        self._rows_shown = 0
        self._thumb_refs.clear()
        self._results_list.clear()

    def _restore_search_results(self):
        if not self._search_entries:
            self._on_status(SEARCH_HINT)
            return

        self._add_rows(self._search_entries, clickable_channel=True)
        self._on_status(f"{self._rows_shown} results")
        self._set_show_more_visible(self._search_has_more)

    # Private Methods: thumbnails
    def _start_thumbnail(self, label, entry: dict, kind: str):
        thumbnail_url = entry.get("thumbnail_url")
        generation = self._render_generation

        if thumbnail_url or kind != "playlist":
            self._load_thumbnail(label, thumbnail_url, generation)
            return

        self._explore_controller.get_playlist_cover(
            entry["url"],
            lambda cover_url, lbl=label, gen=generation: self._ui.post(self._load_thumbnail, lbl, cover_url, gen),
        )

    def _load_thumbnail(self, label, thumbnail_url, generation: int):
        self._explore_controller.get_thumbnail(
            thumbnail_url,
            lambda image, lbl=label, gen=generation: self._ui.post(self._apply_thumbnail, lbl, image, gen),
        )

    def _apply_thumbnail(self, label, image, generation: int):
        if generation != self._render_generation:
            return
        try:
            if not label.winfo_exists():
                return
        except Exception:
            return

        if image is None:
            label.configure(text="No\nImage")
            return

        ctk_image = customtkinter.CTkImage(light_image=image, dark_image=image, size=THUMB_SIZE)
        self._thumb_refs.append(ctk_image)
        label.configure(image=ctk_image, text="")