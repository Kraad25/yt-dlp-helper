import customtkinter

# Public Methods
def find_entry(root, placeholder_part = ""):    
    for entry in _find_all(root, customtkinter.CTkEntry):
        _entry = entry.cget("placeholder_text") or ""
        if placeholder_part in _entry:
            return entry

    found = [entry.cget("placeholder_text") for entry in _find_all(root, customtkinter.CTkEntry)]
    raise AssertionError(f"no entry with placeholder containing {placeholder_part!r}, found: {found}")

def find_button(root, text_part):
    for button in _find_all(root, customtkinter.CTkButton):
        if text_part in button.cget("text"):
            return button
    found = [button.cget("text") for button in _find_all(root, customtkinter.CTkButton)]
    raise AssertionError(f"no button with text containing {text_part!r}, found: {found}")

def find_checkboxes(root, text_part):
    for check_box in _find_all(root, customtkinter.CTkCheckBox):
        if text_part in check_box.cget("text"):
            return check_box
    found = [check_box.cget("text") for check_box in _find_all(root, customtkinter.CTkCheckBox)]
    raise AssertionError(f"no checkboxes with text containing {text_part!r}, found: {found}")

def find_label(root, text_part):
    for label in _find_all(root, customtkinter.CTkLabel):
        if text_part in label.cget("text"):
            return label
    found = [label.cget("text") for label in _find_all(root, customtkinter.CTkLabel)]
    raise AssertionError(f"no label with text containing {text_part!r}, found: {found}")

def find_menu(root, choice):
    for menu in _find_all(root, customtkinter.CTkOptionMenu):
        if choice == menu.cget("values"):
            return menu

    found = [menu.cget("values") for menu in _find_all(root, customtkinter.CTkOptionMenu)]
    raise AssertionError(f"no menu with choices {choice!r}, found: {found}")

def is_shown(widget, view):
    while widget is not view:
        if not widget.winfo_manager():   # empty means it (or a parent) is hidden
            return False
        widget = widget.master
    return True

def choose(menu, value):
    menu._dropdown_callback(value)

# Private Methods
def _find_all(widget, kind):
    found = []
    for child in widget.winfo_children():
        if isinstance(child, kind):
            found.append(child)
        found.extend(_find_all(child, kind))     # look inside this child too
    return found
