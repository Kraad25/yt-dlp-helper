ROW_PAD_Y = 6

# Stack creates each widget in a row
def stack(parent, widgets: list, padx=0, pady=ROW_PAD_Y, stretch=None):
    parent.grid_columnconfigure(0, weight=1)
    for row, widget in enumerate(widgets):
        widget.grid(row=row, column=0, sticky="ew", padx=padx, pady=pady)
        if widget is stretch:
            parent.grid_rowconfigure(row, weight=1)