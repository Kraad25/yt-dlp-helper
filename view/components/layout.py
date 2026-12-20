import customtkinter

ROW_PAD_Y = 6
SIDEBAR_WIDTH = 200
SIDEBAR_TITLE_SIZE = 16

HEADING_FONT_SIZE = 14
SETTING_FONT_SIZE = 12
SMALL_FONT_SIZE = 12
ROW_PAD_X = 10
HEADING_PAD_Y = (3, 0)

# Stack creates each widget in a row
def stack(parent, widgets: list, padx=0, pady=ROW_PAD_Y, stretch=None):
    parent.grid_columnconfigure(0, weight=1)
    for row, widget in enumerate(widgets):
        widget.grid(row=row, column=0, sticky="ew", padx=padx, pady=pady)
        if widget is stretch:
            parent.grid_rowconfigure(row, weight=1)

class Sidebar(customtkinter.CTkFrame):
    def __init__(self, parent, theme, title: str, width: int = SIDEBAR_WIDTH):
        super().__init__(parent, width=width, **theme.style("sidebar"))
        self.grid_propagate(False)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = customtkinter.CTkLabel(
            self, text=title, font=customtkinter.CTkFont(size=SIDEBAR_TITLE_SIZE, weight="bold"),
        )
        header.grid(row=0, column=0, pady=(15, 10))

        self.body = customtkinter.CTkFrame(self, fg_color="transparent")
        self.body.grid(row=1, column=0, sticky="nsew", padx=6, pady=(0, 10))
        self.body.grid_columnconfigure(0, weight=1)


class ScrollList(customtkinter.CTkScrollableFrame):
    def __init__(self, parent, **kwargs):
        kwargs.setdefault("fg_color", "transparent")
        super().__init__(parent, **kwargs)
        self.grid_columnconfigure(0, weight=1)

    def clear(self):
        for widget in self.winfo_children():
            widget.destroy()
        self._parent_canvas.yview_moveto(0)  # private CTk attribute, no public way to scroll to top

    def refill(self, items: list, build_row):
        self.clear()
        for index, item in enumerate(items):
            build_row(self, index, item)

class FormRows:
    def __init__(self, parent, theme):
        self._parent = parent
        self._muted = theme.style("label_muted")
        self._next_row = 0

    def heading(self, title: str, hint: str | None = None):
        row = self._take_row()
        label = customtkinter.CTkLabel(self._parent, text=title, font=customtkinter.CTkFont(size=HEADING_FONT_SIZE, weight="bold"), **self._muted)
        label.grid(row=row, column=0, columnspan=1 if hint else 2, sticky="w", padx=ROW_PAD_X, pady=HEADING_PAD_Y)

        if hint:
            hint_label = customtkinter.CTkLabel(self._parent, text=hint, font=customtkinter.CTkFont(size=SMALL_FONT_SIZE, slant="italic"), **self._muted)
            hint_label.grid(row=row, column=1, sticky="e", padx=(0, ROW_PAD_X), pady=HEADING_PAD_Y)

    def setting(self, name: str, control):
        row = self._take_row()
        label = customtkinter.CTkLabel(self._parent, text=name, anchor="w", font=customtkinter.CTkFont(size=SETTING_FONT_SIZE, weight="bold"))
        label.grid(row=row, column=0, sticky="w", padx=ROW_PAD_X, pady=1)
        control.grid(row=row, column=1, sticky="e", padx=(0, ROW_PAD_X))

    def note(self, widget):
        widget.grid(row=self._take_row(), column=0, columnspan=2, sticky="w", padx=ROW_PAD_X, pady=(2, 0))

    def _take_row(self) -> int:
        row = self._next_row
        self._next_row += 1
        return row