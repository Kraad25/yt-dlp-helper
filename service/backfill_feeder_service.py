import threading
from typing import Callable

from service.error_service import ErrorHandlingService
from service.database_service import (
    claim_next_item, reset_interrupted_items, set_item_status, record_item_failure,
    ITEM_STATUS_QUEUED, ITEM_STATUS_DONE,
)

from core.job_logger import JobLogger

log = JobLogger("backfill")

class BackfillFeeder:
    def __init__(self, push_item: Callable[[dict], bool]):
        self._push_item = push_item  # returns True if the queue took it
        self._fill_lock = threading.Lock()
        self._error = ErrorHandlingService()

        self._again = False

    # Public Methods
    def start(self):
        reset_interrupted_items()
        log.info("Feeder Started")
        self.fill()

    def fill(self):
        if not self._fill_lock.acquire(blocking=False):
            self._again = True  # a fill is running, it will go once more
            return
        try:
            self._again = True
            while self._again:
                self._again = False
                self._push_until_full()
        finally:
            self._fill_lock.release()

    def report_failed(self, item: dict, error: str):
        permanent = self._error.is_permanent(error)
        record_item_failure(item["section_url"], item["item_id"], error, permanent)
        if permanent:
            log.warning('Item Failed Permanently Item:"%s" Error:"%s"', item["item_id"], error)
        else:
            log.warning('Item Failed Item:"%s" Error:"%s"', item["item_id"], error)

    def report_result(self, item: dict, cancelled: bool, error: str | None):
        section_url, item_id = item["section_url"], item["item_id"]
        if cancelled:
            set_item_status(section_url, item_id, ITEM_STATUS_QUEUED)
            log.info('Item Put Back In Line, cancelled Item:"%s"', item_id)
        elif error:
            self.report_failed(item, error)
        else:
            set_item_status(section_url, item_id, ITEM_STATUS_DONE)
            log.info('Item Done Item:"%s"', item_id)

    # Private Methods
    def _push_until_full(self):
        while True:
            item = claim_next_item()
            if item is None:
                return
            if not self._push_item(item):
                set_item_status(item["section_url"], item["item_id"], ITEM_STATUS_QUEUED)
                return