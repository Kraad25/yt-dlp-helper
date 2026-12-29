from tkinter import messagebox

import customtkinter

from view.components.controls import FieldLabel
from view.components.layout import ScrollList, Sidebar

LIST_HEIGHT = 180
ICON_SIZE = 16
ICON_FONT_SIZE = 11
REFRESH_DELAY_MS = 150


class WatchlistPanel(Sidebar):
    def __init__(self, parent, theme, explore_controller, on_edit, on_new_items, on_status):
        super().__init__(parent, theme, title="Watch List")

        self._theme = theme
        self._explore_controller = explore_controller
        self._on_edit = on_edit
        self._on_new_items = on_new_items
        self._on_status = on_status

        self._icon_style = theme.style("button_icon")
        self._icon_color = self._icon_style["text_color"]
        self._icon_hover_color = theme.style("button_icon_text_hover")["text_color"]

        self._active_list = None
        self._paused_list = None
        self._new_counts: dict = {}
        self._watch_rows = {True: [], False: []}
        self._drag_state = None
        self._drop_line = None

        self._active_list = self._add_list("Active", first_row=0)
        self._paused_list = self._add_list("Paused", first_row=2)

    # Public Methods
    def refresh(self):
        self._new_counts = self._explore_controller.get_new_item_counts()
        self._fill(self._active_list, self._explore_controller.get_watches(True), is_active=True)
        self._fill(self._paused_list, self._explore_controller.get_watches(False), is_active=False)

    # Event Handlers
    def _on_pause_clicked(self, watch: dict, is_active: bool):
        paused = is_active
        if not self._explore_controller.set_watch_paused(watch["section_url"], paused):
            self._on_status("Couldn't change that watch, check the log")
            return

        self._on_status(f"{'Paused' if paused else 'Resumed'}: {watch['section_name']}")
        self.after(REFRESH_DELAY_MS, self.refresh)

    def _on_remove_clicked(self, watch: dict):
        confirmed = messagebox.askyesno(
            "Remove watch",
            f"Remove '{watch['section_name']}' from your watch list?\n\n"
            "Its saved video list is deleted too. Files already downloaded stay on disk.",
        )
        if not confirmed:
            return

        if not self._explore_controller.remove_watch(watch["section_url"]):
            self._on_status("Couldn't remove that watch, check the log")
            return

        self._on_status(f"Removed: {watch['section_name']}")
        self.after(REFRESH_DELAY_MS, self.refresh)

    def _on_new_badge_clicked(self, watch: dict):
        rows = self._explore_controller.get_new_items(watch["section_url"])
        if not rows:
            self.refresh()
            return

        items = [{"id": row["item_id"], "title": row["title"]} for row in rows]
        self._on_new_items(watch, items)

    def _on_drag_start(self, frame, row, is_active: bool):
        self._drag_state = {"frame": frame, "row": row, "is_active": is_active, "target": None}

    def _on_drag_move(self, event):
        state = self._drag_state
        if not state:
            return

        others = [r for r, _ in self._watch_rows[state["is_active"]] if r is not state["row"]]
        if not others:
            return

        # The row lands after every other row whose middle is above the pointer
        target = sum(1 for r in others if r.winfo_rooty() + r.winfo_height() / 2 < event.y_root)
        state["target"] = target
        self._show_drop_line(state["frame"], others, target)

    def _on_drag_end(self, event):
        state = self._drag_state
        self._drag_state = None
        self._remove_drop_line()

        if not state or state["target"] is None:
            return

        entries = self._watch_rows[state["is_active"]]
        moved = next(entry for entry in entries if entry[0] is state["row"])
        others = [entry for entry in entries if entry is not moved]
        new_order = others[:state["target"]] + [moved] + others[state["target"]:]

        old_urls = [watch["section_url"] for _, watch in entries]
        new_urls = [watch["section_url"] for _, watch in new_order]
        if new_urls == old_urls:
            return

        if not self._explore_controller.reorder_watches(new_urls):
            self._on_status("Couldn't save the new order, check the log")
            return

        self.after(REFRESH_DELAY_MS, self.refresh)

    # Private Methods
    def _add_list(self, caption: str, first_row: int) -> ScrollList:
        FieldLabel(self.body, self._theme, caption).grid(row=first_row, column=0, sticky="w", padx=6, pady=(5, 2))

        scroll_list = ScrollList(self.body, height=LIST_HEIGHT)
        scroll_list.grid(row=first_row + 1, column=0, sticky="nsew", padx=5, pady=(0, 10))
        self.body.grid_rowconfigure(first_row + 1, weight=1)
        return scroll_list

    def _fill(self, scroll_list: ScrollList, watches: list, is_active: bool):
        self._drop_line = None
        self._watch_rows[is_active] = []
        scroll_list.refill(watches, lambda parent, index, watch: self._create_watch_row(parent, index, watch, is_active))

    def _create_watch_row(self, parent, index: int, watch: dict, is_active: bool):
        row = customtkinter.CTkFrame(parent, **self._theme.style("watch_row"))
        row.grid(row=index, column=0, sticky="ew", pady=2, padx=2)
        row.grid_columnconfigure(1, weight=1)
        self._watch_rows[is_active].append((row, watch))

        handle = self._create_icon(row, "☰", column=0, cursor="fleur", padx=(6, 0))
        handle.bind("<ButtonPress-1>", lambda e: self._on_drag_start(parent, row, is_active), add="+")
        handle.bind("<B1-Motion>", self._on_drag_move, add="+")
        handle.bind("<ButtonRelease-1>", self._on_drag_end, add="+")

        name_label = customtkinter.CTkLabel(
            row, text=watch["section_name"], anchor="w", justify="left",
            wraplength=80, font=customtkinter.CTkFont(size=11),
        )
        name_label.grid(row=0, column=1, sticky="w", padx=(2, 2), pady=4)

        count = self._new_counts.get(watch["section_url"], 0)
        if count:
            self._create_new_badge(row, count, watch)

        self._create_icon(row, "⏸" if is_active else "▶", column=3, command=lambda: self._on_pause_clicked(watch, is_active))
        self._create_icon(row, "✎", column=4, command=lambda: self._on_edit(watch))
        self._create_icon(row, "🗑", column=5, padx=(0, 6), command=lambda: self._on_remove_clicked(watch))

    def _create_icon(self, parent, glyph: str, column: int, cursor: str = "hand2", padx=0, command=None):
        button = customtkinter.CTkButton(
            parent, text=glyph, width=ICON_SIZE, height=ICON_SIZE,
            font=customtkinter.CTkFont(size=ICON_FONT_SIZE), cursor=cursor, command=command,
            **self._icon_style,
        )
        button.grid(row=0, column=column, padx=padx)
        button.bind("<Enter>", lambda e: button.configure(text_color=self._icon_hover_color), add="+")
        button.bind("<Leave>", lambda e: button.configure(text_color=self._icon_color), add="+")
        return button

    def _create_new_badge(self, parent, count: int, watch: dict):
        badge = customtkinter.CTkButton(
            parent, text=str(count), width=22, height=16, cursor="hand2",
            font=customtkinter.CTkFont(size=10, weight="bold"),
            command=lambda: self._on_new_badge_clicked(watch),
            **self._theme.style("button_badge"),
        )
        badge.grid(row=0, column=2, padx=(0, 4))

    def _show_drop_line(self, frame, others: list, target: int):
        if target < len(others):
            y = others[target].winfo_rooty() - frame.winfo_rooty()
        else:
            last = others[-1]
            y = last.winfo_rooty() - frame.winfo_rooty() + last.winfo_height()

        line_width = max(frame.winfo_width() - 4, 10)

        if self._drop_line is None or not self._drop_line.winfo_exists():
            self._drop_line = customtkinter.CTkFrame(frame, width=line_width, height=2, **self._theme.style("drop_line"))

        self._drop_line.place(x=2, y=y - 1)
        self._drop_line.lift()

    def _remove_drop_line(self):
        if self._drop_line is not None and self._drop_line.winfo_exists():
            self._drop_line.destroy()
        self._drop_line = None