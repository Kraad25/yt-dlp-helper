import random
import threading
import time
from typing import Callable

from service.youtube_service import YoutubeService
from service.database_service import (
    get_known_item_ids, add_new_items, mark_watch_checked,
    get_next_due_watch, get_next_check_time,
    ITEM_STATUS_NEW, ITEM_STATUS_QUEUED,
)

from core.job_logger import JobLogger

log = JobLogger("poller")

PAGE_SIZE = 50
PLAYLISTS_FETCH = 200
MAX_PAGES = 10

STARTUP_DELAY_SECONDS = 60
PAUSE_MIN_SECONDS = 120
PAUSE_MAX_SECONDS = 300
MAX_IDLE_SECONDS = 60

BACKOFF_MINUTES = [30, 60, 120]
BLOCK_MARKERS = ("429", "too many requests", "not a bot")

class WatchPoller:
    def __init__(self, youtube_service: YoutubeService, on_new_items: Callable[[dict, list[dict]], None] | None = None):
        self._youtube = youtube_service
        self._on_new_items = on_new_items
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

        self._closed_until = 0.0
        self._backoff_step = 0

    # Public Methods
    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        log.info("Poller Started")

    def stop(self):
        self._stop.set()
        log.info("Poller Stop Requested") 

    # Private Methods
    ## Loop
    def _loop(self):
        if self._stop.wait(STARTUP_DELAY_SECONDS):
            return

        while not self._stop.is_set():
            closed_for = self._closed_until - time.time()
            if closed_for > 0:
                self._stop.wait(min(closed_for, MAX_IDLE_SECONDS))
                continue

            watch = get_next_due_watch()
            if watch is None:
                self._stop.wait(self._idle_seconds())
                continue

            self._check_safely(watch)
            self._stop.wait(random.randint(PAUSE_MIN_SECONDS, PAUSE_MAX_SECONDS))

    def _idle_seconds(self) -> int:
        next_time = get_next_check_time()
        if next_time is None:
            return MAX_IDLE_SECONDS
        return max(1, min(MAX_IDLE_SECONDS, next_time - int(time.time())))

    def _check_safely(self, watch: dict):
        try:
            new_items = self._check_watch(watch)
        except Exception as e:
            log.error('Check Failed Name:"%s" Error:"%s"', watch["section_name"], e)
            if self._is_blocked(e):
                self._start_backoff()
            else:
                mark_watch_checked(watch["section_url"])  # retry at its next due time
            return

        self._backoff_step = 0  # one clean check resets the backoff

        if new_items and self._on_new_items:
            try:
                self._on_new_items(watch, new_items)
            except Exception as e:
                log.error('New Items Callback Crashed Name:"%s" Error:"%s"', watch["section_name"], e)

    ## Helper            
    def _check_watch(self, watch: dict) -> list[dict]:
        url = watch["section_url"]
        log.info('Check Start Name:"%s"', watch["section_name"])

        fetched = self._fetch_candidates(url)
        known = get_known_item_ids(url)

        new_items, seen = [], set()
        for item in fetched:
            if item["id"] not in known and item["id"] not in seen:
                seen.add(item["id"])
                new_items.append(item)

        if new_items:
            status = ITEM_STATUS_QUEUED if watch["auto_download"] else ITEM_STATUS_NEW
            if not add_new_items(url, new_items, status):
                raise RuntimeError("Couldn't save new items")

        mark_watch_checked(url)
        log.info('Check Done Name:"%s" New:%s', watch["section_name"], len(new_items))
        return new_items   
    
    def _fetch_candidates(self, url: str) -> list[dict]:
        if url.rstrip("/").endswith("/playlists"):
            items = self._youtube.get_section_contents(url, limit=PLAYLISTS_FETCH)
            if not items:
                raise RuntimeError("Empty result")
            return items

        known = get_known_item_ids(url)
        collected = []
        for page in range(MAX_PAGES):
            items = self._youtube.get_section_contents(url, limit=PAGE_SIZE, offset=page * PAGE_SIZE)
            if not items:
                if page == 0:
                    raise RuntimeError("Empty result")
                break
            collected.extend(items)
            if len(items) < PAGE_SIZE or any(item["id"] in known for item in items):
                break
        return collected

    def _is_blocked(self, error: Exception) -> bool:
        text = str(error).lower()
        return any(marker in text for marker in BLOCK_MARKERS)

    def _start_backoff(self):
        minutes = BACKOFF_MINUTES[min(self._backoff_step, len(BACKOFF_MINUTES) - 1)]
        self._backoff_step += 1
        self._closed_until = time.time() + minutes * 60
        log.warning("Polling Paused Minutes:%s", minutes)