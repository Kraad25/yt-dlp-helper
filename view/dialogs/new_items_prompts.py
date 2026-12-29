from view.dialogs.backfill_dialog import BackFillDialog

PROMPT_GAP_MS = 300


class NewItemsPrompts:
    def __init__(self, parent, theme, on_answered, on_dismissed):
        self._parent = parent
        self._theme = theme
        self._on_answered = on_answered
        self._on_dismissed = on_dismissed

        self._waiting: list = []
        self._is_open = False

    # Public Methods
    def has_waiting(self, section_url: str) -> bool:
        return any(watch["section_url"] == section_url for watch, _ in self._waiting)

    def add(self, watch: dict, items: list):
        self._waiting.append((watch, items))
        self._show_next()

    # Event Handlers
    def _on_answer(self, watch: dict, items: list, selected: list):
        self._on_answered(watch, items, selected)
        self._open_gap()

    def _on_dismiss(self):
        self._on_dismissed()
        self._open_gap()

    # Private Methods
    def _show_next(self):
        if self._is_open or not self._waiting:
            return

        watch, items = self._waiting.pop(0)
        self._is_open = True

        count = len(items)
        if count == 1:
            header = f"Found a new release in {watch['section_name']}"
        else:
            header = f"Found {count} new releases in {watch['section_name']}"

        BackFillDialog(
            self._parent,
            self._theme,
            items=items,
            on_confirm=lambda selected, w=watch, i=items: self._on_answer(w, i, selected),
            on_cancel=self._on_dismiss,
            title="New releases",
            header_text=header,
            skip_text="Cancel",
            confirm_text="Download",
        )

    def _open_gap(self):
        self._is_open = False
        self._parent.after(PROMPT_GAP_MS, self._show_next)