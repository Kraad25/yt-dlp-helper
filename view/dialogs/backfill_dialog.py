from tkinter import ttk

import customtkinter

from view.dialogs.base_dialog import BaseDialog

CHECKED = "☑"
UNCHECKED = "☐"
DIALOG_WIDTH = 420
DIALOG_HEIGHT = 420
PAD_X = 20


class BackFillDialog(BaseDialog):
    def __init__(self, parent, theme, items: list, on_confirm, on_cancel, title="Existing Videos", header_text=None, skip_text="Skip (watch only)", confirm_text="Confirm"):
        super().__init__(parent, title, DIALOG_WIDTH, DIALOG_HEIGHT)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._theme = theme
        self._header_text = header_text
        self._skip_text = skip_text
        self._confirm_text = confirm_text

        self._on_confirm = on_confirm
        self._on_cancel = on_cancel
        self._items = {item["id"]: item for item in items}
        self._checked = {item_id: False for item_id in self._items}
        self._tree = None
        self._select_all_var = None

        self._add_widgets(items)

    # Event Handlers
    def _on_tree_clicked(self, event):
        item_id = self._tree.identify_row(event.y)
        if item_id:
            self._set_checked(item_id, not self._checked[item_id])

    def _on_select_all_toggled(self):
        checked = self._select_all_var.get()
        for item_id in self._checked:
            self._set_checked(item_id, checked)

    def _on_close(self):
        self._on_cancel()
        self.destroy()

    # Private Methods
    def _add_widgets(self, items: list):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._add_header(items)
        self._add_select_all_checkbox()
        self._add_videos_found()
        self._add_action_buttons()

    def _add_header(self, items: list):
        text = self._header_text or f"{len(items)} existing videos found. Download now, or leave for later?"
        header = customtkinter.CTkLabel(
            self, text=text, font=customtkinter.CTkFont(size=13, weight="bold"), wraplength=380, justify="left",
        )
        header.grid(row=0, column=0, sticky="w", padx=PAD_X, pady=(20, 10))

    def _add_select_all_checkbox(self):
        self._select_all_var = customtkinter.BooleanVar(value=False)
        checkbox = customtkinter.CTkCheckBox(
            self, text="Select All", variable=self._select_all_var, command=self._on_select_all_toggled,
        )
        checkbox.grid(row=1, column=0, sticky="w", padx=PAD_X, pady=(0, 8))

    def _add_videos_found(self):
        container = customtkinter.CTkFrame(self, fg_color="transparent")
        container.grid(row=2, column=0, sticky="nsew", padx=PAD_X)
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(0, weight=1)

        self._tree = ttk.Treeview(container, columns=("check", "title"), show="headings", selectmode="none")
        self._tree.heading("check", text="")
        self._tree.heading("title", text="Title", anchor="w")
        self._tree.column("check", width=30, anchor="center", stretch=False)
        self._tree.column("title", anchor="w")
        self._tree.grid(row=0, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(container, orient="vertical", command=self._tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self._tree.configure(yscrollcommand=scrollbar.set)

        for item_id, item in self._items.items():
            self._tree.insert("", "end", iid=item_id, values=(UNCHECKED, item.get("title", "Untitled")))

        self._tree.bind("<Button-1>", self._on_tree_clicked)

    def _add_action_buttons(self):
        btn_row = customtkinter.CTkFrame(self, fg_color="transparent")
        btn_row.grid(row=3, column=0, sticky="ew", padx=PAD_X, pady=20)
        btn_row.grid_columnconfigure((0, 1), weight=1)

        skip_button = customtkinter.CTkButton(
            btn_row, text=self._skip_text, command=lambda: self._finish([]), **self._theme.style("button_ghost_dialog"),
        )
        skip_button.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        confirm_button = customtkinter.CTkButton(
            btn_row, text=self._confirm_text, command=lambda: self._finish(self._selected_items()),
        )
        confirm_button.grid(row=0, column=1, sticky="ew")

    def _set_checked(self, item_id: str, checked: bool):
        self._checked[item_id] = checked
        self._tree.set(item_id, "check", CHECKED if checked else UNCHECKED)

    def _selected_items(self) -> list:
        return [self._items[item_id] for item_id, checked in self._checked.items() if checked]

    def _finish(self, selected: list):
        self._on_confirm(selected)
        self.destroy()