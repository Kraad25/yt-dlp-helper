import sqlite3
import time

from core.job_logger import JobLogger

from model.watcher_db_model import db_transaction

log = JobLogger("database")

MAX_ATTEMPTS = 3

ITEM_STATUS_NEW = "new"
ITEM_STATUS_QUEUED = "queued"
ITEM_STATUS_DOWNLOADING = "downloading"
ITEM_STATUS_DOWNLOADED = "downloaded"
ITEM_STATUS_FAILED = "failed"
ITEM_STATUS_DONE = "done"
ITEM_STATUS_IGNORED = "ignored"
ITEM_STATUS_REMOVED_UPSTREAM = "removed_upstream"

# Public Methods
## Adders
def add_watch_with_items(section_info: dict, items: list[dict]):
    section_url = _clean_url(section_info["section_url"])
    rows = [
        (
            item["id"],
            item["title"],
            item["url"],
            item["status"],
            item.get("thumbnail_url"),
            section_url,
        )
        for item in items
    ]
    try:
        with db_transaction() as connection:
            connection.execute(
                """
                INSERT INTO watch_list
                    (section_url, section_name, destination_path, auto_download, is_active,
                    poll_interval_min, mode, quality, position, next_check_at)
                VALUES (?, ?, ?, ?, 1, ?, ?, ?,
                    (SELECT COALESCE(MAX(position), 0) + 1 FROM watch_list), ?)
                """,
                (section_url, section_info["section_name"], section_info["destination_path"],
                section_info["auto_download"], section_info["poll_interval"],
                section_info["mode"], section_info["quality"],
                int(time.time()) + int(section_info["poll_interval"]) * 60),
            )
            connection.executemany(
                """
                INSERT OR IGNORE INTO items
                    (item_id, title, url, item_status, thumbnail_url, section_url)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
        return True
    
    except sqlite3.IntegrityError:
        log.info('Watch Not Added, already exists Url:"%s"', section_url)
        return False
    except sqlite3.Error as e:
        log.error('Add Watch Failed Url:"%s" Error:"%s"', section_url, e)
        return False

## Getters
def get_watch_list() -> list[dict]:
    try:
        with db_transaction() as connection:
            rows = connection.execute("SELECT * FROM watch_list ORDER BY position").fetchall()
            return [dict(row) for row in rows]
    except sqlite3.Error as e:
        log.error('Get Watch List Failed Error:"%s"', e)
        return []

def get_active_or_paused_watch_list(is_active: bool) -> list[dict]:
    try:
        with db_transaction() as connection:
            rows = connection.execute(
                "SELECT * FROM watch_list WHERE is_active = ? ORDER BY position", (is_active,)
            ).fetchall()
            return [dict(row) for row in rows]
    except sqlite3.Error as e:
        log.error('Get Active Or Paused Watch List Failed Error:"%s"', e)
        return []

def get_poll_interval_mins() -> list[dict]:
    try:
        with db_transaction() as connection:
            rows = connection.execute(
                "SELECT section_url, poll_interval_min FROM watch_list WHERE is_active = TRUE"
            ).fetchall()
            return [dict(row) for row in rows]
    except sqlite3.Error as e:
        log.error('Get Poll Intervals Failed Error:"%s"', e)
        return []

def get_items_by_section(section_url: str) -> list[dict]:
    try:
        with db_transaction() as connection:
            rows = connection.execute(
                "SELECT * FROM items WHERE section_url = ?", (_clean_url(section_url),)
            ).fetchall()
            return [dict(row) for row in rows]
    except sqlite3.Error as e:
        log.error('Get Items By Section Failed Url:"%s" Error:"%s"', section_url, e)
        return []

def is_watching(section_url: str) -> bool:
    try:
        with db_transaction() as connection:
            row = connection.execute(
                "SELECT 1 FROM watch_list WHERE section_url = ?",
                (_clean_url(section_url),),
            ).fetchone()
            return row is not None
    except sqlite3.Error as e:
        log.error('Is Watching Check Failed, treating as watched Url:"%s" Error:"%s"', section_url, e)
        return True

## Setters
def set_watch_active(section_url: str, is_active: bool) -> bool:
    url = _clean_url(section_url)
    try:
        with db_transaction() as connection:
            if is_active:
                connection.execute(
                    """
                    UPDATE watch_list
                    SET is_active = 1,
                        position = (SELECT COALESCE(MAX(position), 0) + 1 FROM watch_list)
                    WHERE section_url = ?
                    """,
                    (url,),
                )
            else:
                connection.execute(
                    "UPDATE watch_list SET is_active = 0 WHERE section_url = ?", (url,),
                )
        return True
    except sqlite3.Error as e:
        log.error('Set Watch Active Failed Url:"%s" Error:"%s"', url, e)
        return False

def set_item_status(section_url: str, item_id: str, status: str) -> bool:
    try:
        with db_transaction() as connection:
            connection.execute(
                "UPDATE items SET item_status = ? WHERE section_url = ? AND item_id = ?",
                (status, _clean_url(section_url), item_id),
            )
        return True
    except sqlite3.Error as e:
        log.error('Set Item Status Failed Item:"%s" Error:"%s"', item_id, e)
        return False

## Delete
def delete_watch(section_url: str) -> bool:
    url = _clean_url(section_url)
    try:
        with db_transaction() as connection:
            connection.execute("DELETE FROM items WHERE section_url = ?", (url,))
            connection.execute("DELETE FROM watch_list WHERE section_url = ?", (url,))
        return True
    except sqlite3.Error as e:
        log.error('Delete Watch Failed Url:"%s" Error:"%s"', url, e)
        return False

## Reorder
def reorder_watches(section_urls: list[str]) -> bool:
    try:
        with db_transaction() as connection:
            connection.executemany(
                "UPDATE watch_list SET position = ? WHERE section_url = ?",
                [(number, _clean_url(url)) for number, url in enumerate(section_urls, start=1)],
            )
        return True
    except sqlite3.Error as e:
        log.error('Reorder Watches Failed Error:"%s"', e)
        return False

## Update
def update_watch_settings(section_info: dict) -> bool:
    try:
        with db_transaction() as connection:
            connection.execute(
                """
                UPDATE watch_list
                SET section_name = ?, destination_path = ?, auto_download = ?,
                    poll_interval_min = ?, mode = ?, quality = ?,
                    next_check_at = COALESCE(last_checked_at, ?) + ? * 60
                WHERE section_url = ?
                """,
                (section_info["section_name"], section_info["destination_path"],
                 section_info["auto_download"], section_info["poll_interval"],
                 section_info["mode"], section_info["quality"],
                 int(time.time()), section_info["poll_interval"],
                 _clean_url(section_info["section_url"])),
            )
        return True
    except sqlite3.Error as e:
        log.error('Update Watch Failed Url:"%s" Error:"%s"', section_info["section_url"], e)
        return False

## Queue actions
def claim_next_item() -> dict | None:
    try:
        with db_transaction() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                """
                SELECT items.*, watch_list.destination_path,
                       watch_list.mode, watch_list.quality
                FROM items
                JOIN watch_list ON watch_list.section_url = items.section_url
                WHERE items.item_status = ? AND watch_list.is_active = 1
                ORDER BY watch_list.last_claimed_at IS NOT NULL,
                         watch_list.last_claimed_at,
                         items.rowid
                LIMIT 1
                """,
                (ITEM_STATUS_QUEUED,),
            ).fetchone()

            if row is None:
                return None

            connection.execute(
                "UPDATE items SET item_status = ? WHERE section_url = ? AND item_id = ?",
                (ITEM_STATUS_DOWNLOADING, row["section_url"], row["item_id"]),
            )
            connection.execute(
                "UPDATE watch_list SET last_claimed_at = ? WHERE section_url = ?",
                (time.time(), row["section_url"]),
            )
            return dict(row)
    except sqlite3.Error as e:
        log.error('Claim Next Item Failed Error:"%s"', e)
        return None

def reset_interrupted_items() -> int:
    try:
        with db_transaction() as connection:
            cursor = connection.execute(
                "UPDATE items SET item_status = ? WHERE item_status = ?",
                (ITEM_STATUS_QUEUED, ITEM_STATUS_DOWNLOADING),
            )
            if cursor.rowcount:
                log.info("Interrupted Items Put Back In Line Count:%s", cursor.rowcount)
            return cursor.rowcount
    except sqlite3.Error as e:
        log.error('Reset Interrupted Items Failed Error:"%s"', e)
        return 0

def record_item_failure(section_url: str, item_id: str, error: str, permanent: bool = False) -> bool:
    try:
        with db_transaction() as connection:
            connection.execute(
                """
                UPDATE items
                SET attempts = attempts + 1,
                    last_error = ?,
                    item_status = CASE WHEN ? = 1 OR attempts + 1 >= ? THEN ? ELSE ? END
                WHERE section_url = ? AND item_id = ?
                """,
                (error, 1 if permanent else 0, MAX_ATTEMPTS, ITEM_STATUS_FAILED, ITEM_STATUS_QUEUED,
                 _clean_url(section_url), item_id),
            )
        return True
    except sqlite3.Error as e:
        log.error('Record Item Failure Failed Item:"%s" Error:"%s"', item_id, e)
        return False

def retry_failed_items() -> int:
    try:
        with db_transaction() as connection:
            cursor = connection.execute(
                "UPDATE items SET item_status = ?, attempts = 0, last_error = NULL WHERE item_status = ?",
                (ITEM_STATUS_QUEUED, ITEM_STATUS_FAILED),
            )
            log.info("Failed Items Put Back In Line Count:%s", cursor.rowcount)
            return cursor.rowcount
    except sqlite3.Error as e:
        log.error('Retry Failed Items Failed Error:"%s"', e)
        return 0

## Poller actions
def get_next_due_watch() -> dict | None:
    try:
        with db_transaction() as connection:
            row = connection.execute(
                """
                SELECT * FROM watch_list
                WHERE is_active = 1 AND COALESCE(next_check_at, 0) <= ?
                ORDER BY COALESCE(next_check_at, 0)
                LIMIT 1
                """,
                (int(time.time()),),
            ).fetchone()
            return dict(row) if row else None
    except sqlite3.Error as e:
        log.error('Get Next Due Watch Failed Error:"%s"', e)
        return None

def get_next_check_time() -> int | None:
    try:
        with db_transaction() as connection:
            row = connection.execute(
                "SELECT MIN(COALESCE(next_check_at, 0)) FROM watch_list WHERE is_active = 1"
            ).fetchone()
            return row[0]
    except sqlite3.Error as e:
        log.error('Get Next Check Time Failed Error:"%s"', e)
        return None

def get_known_item_ids(section_url: str) -> set[str]:
    try:
        with db_transaction() as connection:
            rows = connection.execute(
                "SELECT item_id FROM items WHERE section_url = ?", (_clean_url(section_url),)
            ).fetchall()
            return {row["item_id"] for row in rows}
    except sqlite3.Error as e:
        log.error('Get Known Item Ids Failed Url:"%s" Error:"%s"', section_url, e)
        return set()

def add_new_items(section_url: str, items: list[dict], status: str) -> bool:
    url = _clean_url(section_url)
    rows = [
        (item["id"], item["title"], item["url"], status, item.get("thumbnail_url"), url)
        for item in items
    ]
    try:
        with db_transaction() as connection:
            connection.executemany(
                """
                INSERT OR IGNORE INTO items
                    (item_id, title, url, item_status, thumbnail_url, section_url)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
        return True
    except sqlite3.Error as e:
        log.error('Add New Items Failed Url:"%s" Error:"%s"', url, e)
        return False

def mark_watch_checked(section_url: str) -> bool:
    now = int(time.time())
    try:
        with db_transaction() as connection:
            connection.execute(
                """
                UPDATE watch_list
                SET last_checked_at = ?, next_check_at = ? + poll_interval_min * 60
                WHERE section_url = ?
                """,
                (now, now, _clean_url(section_url)),
            )
        return True
    except sqlite3.Error as e:
        log.error('Mark Watch Checked Failed Url:"%s" Error:"%s"', section_url, e)
        return False

def get_new_items(section_url: str) -> list[dict]:
    try:
        with db_transaction() as connection:
            rows = connection.execute(
                "SELECT * FROM items WHERE section_url = ? AND item_status = ? ORDER BY rowid",
                (_clean_url(section_url), ITEM_STATUS_NEW),
            ).fetchall()
            return [dict(row) for row in rows]
    except sqlite3.Error as e:
        log.error('Get New Items Failed Url:"%s" Error:"%s"', section_url, e)
        return []

def set_items_status(section_url: str, item_ids: list[str], status: str) -> bool:
    try:
        with db_transaction() as connection:
            connection.executemany(
                "UPDATE items SET item_status = ? WHERE section_url = ? AND item_id = ?",
                [(status, _clean_url(section_url), item_id) for item_id in item_ids],
            )
        return True
    except sqlite3.Error as e:
        log.error('Set Items Status Failed Url:"%s" Error:"%s"', section_url, e)
        return False

def get_new_item_counts() -> dict[str, int]:
    try:
        with db_transaction() as connection:
            rows = connection.execute(
                "SELECT section_url, COUNT(*) AS total FROM items WHERE item_status = ? GROUP BY section_url",
                (ITEM_STATUS_NEW,),
            ).fetchall()
            return {row["section_url"]: row["total"] for row in rows}
    except sqlite3.Error as e:
        log.error('Get New Item Counts Failed Error:"%s"', e)
        return {}

# Private Methods
def _clean_url(url: str) -> str:
    return url.strip().rstrip("/")
