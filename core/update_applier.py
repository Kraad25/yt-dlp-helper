import os
import shutil
import time

from core.paths import ffmpeg_directory, staging_directory
from core.job_logger import JobLogger

log = JobLogger("apply")

FILES = ("ffmpeg.exe", "ffprobe.exe")
STAMP = "ffmpeg_build.txt"
LOCK_STALE_SECONDS = 120

def apply_staged_ffmpeg() -> str | None:
    live_dir = ffmpeg_directory()
    staged_dir = staging_directory() / "ffmpeg"
    lock_path = staging_directory() / "apply.lock"

    _delete_old_files(live_dir)

    if not staged_dir.exists():
        return None

    if not (staged_dir / STAMP).exists():
        log.warning("Staged ffmpeg Has No Stamp, incomplete, removing")
        shutil.rmtree(staged_dir, ignore_errors=True)
        return None

    if not _take_lock(lock_path):
        log.info("Another Instance Is Applying The Update, skipping")
        return None

    try:
        live_dir.mkdir(parents=True, exist_ok=True)
        return _swap(live_dir, staged_dir)
    finally:
        lock_path.unlink(missing_ok=True)

def _swap(live_dir, staged_dir) -> str | None:
    moved_to_old = []
    moved_in = []
    try:
        for name in FILES:
            live = live_dir / name
            if live.exists():
                _retry(lambda: os.replace(live, live_dir / (name + ".old")))
                moved_to_old.append(name)

        for name in FILES:
            _retry(lambda: os.replace(staged_dir / name, live_dir / name))
            moved_in.append(name)

        shutil.copy2(staged_dir / STAMP, live_dir / STAMP)

    except Exception as e:
        log.error('ffmpeg Swap Failed, rolling back Error:"%s"', e)
        _roll_back(live_dir, staged_dir, moved_to_old, moved_in)
        return "Update waiting, close other copies of the app and reopen"

    shutil.rmtree(staged_dir, ignore_errors=True)
    log.info("ffmpeg Update Applied")
    return None

def _roll_back(live_dir, staged_dir, moved_to_old, moved_in):
    for name in moved_in:
        try:
            os.replace(live_dir / name, staged_dir / name)
        except OSError as e:
            log.warning('Roll Back, could not remove new file Name:"%s" Error:"%s"', name, e)

    for name in moved_to_old:
        try:
            os.replace(live_dir / (name + ".old"), live_dir / name)
        except OSError as e:
            log.error('Roll Back, could not restore old file Name:"%s" Error:"%s"', name, e)

def _delete_old_files(live_dir):
    for name in FILES:
        old = live_dir / (name + ".old")
        try:
            old.unlink(missing_ok=True)
        except OSError as e:
            log.info('Old File Still Locked, will try next start Name:"%s" Error:"%s"', old.name, e)

def _retry(action, attempts: int = 5, delay: float = 0.5):
    for attempt in range(attempts):
        try:
            return action()
        except OSError:
            if attempt == attempts - 1:
                raise
            time.sleep(delay)

def _take_lock(lock_path) -> bool:
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        if lock_path.exists() and time.time() - lock_path.stat().st_mtime > LOCK_STALE_SECONDS:
            lock_path.unlink()
        os.close(os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        return True
    except OSError:
        return False