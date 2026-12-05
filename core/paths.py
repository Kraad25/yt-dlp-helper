import os
import sys
from pathlib import Path

APP_NAME = "MediaDownloader"
LOG_FILE_NAME = "app.log"

def install_dir()->Path: #ffmpeg,libs
    return Path(sys.executable).parent if getattr(sys,"frozen",False)\
        else Path(__file__).resolve().parent.parent

def resource_dir()->Path: #read-only bundled files(themes,icon)
    return Path(getattr(sys, "_MEIPASS", install_dir()))

def user_data_dir()->Path: #DB,config,caches,logs (writable, survives upgrades)
    base = Path(os.environ.get("APPDATA") or Path.home())
    p=base /APP_NAME
    p.mkdir(parents=True,exist_ok=True)
    return p

def libs_directory() -> Path:
    return install_dir() / "libs"

def ffmpeg_directory() -> Path:
    return install_dir() / "ffmpeg"

def staging_directory() -> Path:
    return install_dir() / "staging"