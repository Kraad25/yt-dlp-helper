from unittest.mock import create_autospec

import pytest
import customtkinter

from theme.theme import Theme
from controller.download_controller import DownloadController
from controller.explore_controller import ExploreController
from controller.folder_controller import FolderController
from controller.settings_controller import SettingsController

@pytest.fixture(scope="session")
def theme():
    theme = Theme()
    theme.apply()          # must run before any widget exists
    return theme

@pytest.fixture(scope="session")
def tk_root(theme):
    root = customtkinter.CTk()
    root.withdraw()
    yield root
    root.destroy()

class ImmediateDispatcher:
    def post(self, fn, *args, **kwargs):
        fn(*args, **kwargs)

    def wrap(self, fn):
        return lambda *args, **kwargs: fn(*args, **kwargs)


@pytest.fixture
def immediate_dispatcher():
    return ImmediateDispatcher()

@pytest.fixture
def fake_download_controller():
    return create_autospec(DownloadController, instance=True)

@pytest.fixture
def fake_folder_controller():
    fake = create_autospec(FolderController, instance=True)
    fake.get_base_directory.return_value = "C:/dexo-test"
    fake.normalize_path.side_effect = lambda path: path
    return fake

@pytest.fixture
def fake_setting_controller():
    fake = create_autospec(SettingsController, instance=True)

    # Settings some default values
    # Public Methods: versions
    fake.get_ytdlp_version.return_value = "2026.11.23"
    fake.get_ffmpeg_version.return_value = "N-129351-gcfdd2e0b9-20261128"

    # Public Methods: Download & Transcode Queue return values
    fake.get_parallel_downloads.return_value = 3
    fake.get_parallel_transcodes.return_value = 2
    fake.get_queue_limit.return_value = 100

    # Public Methods: encoders return values
    fake.get_available_encoders.return_value = [{"type": "CPU", "name": "CPU (default)"}, {"type": "NVENC", "name": "NVIDIA NVENC"}, {"type": "QSV", "name": "Intel QSV"},]
    fake.get_general_encoder.return_value = "QSV"
    fake.get_encoder.return_value = "QSV"

    # Public Methods: watch list defaults return values
    fake.get_watch_mode.return_value = "mp4"
    fake.get_watch_quality.return_value = "1080p"
    fake.get_quality_choices.side_effect = quality_based_on_mode
    fake.get_watch_poll_interval.return_value = 60

    return fake

@pytest.fixture
def fake_explore_controller():
    return create_autospec(ExploreController, instance=True)

def quality_based_on_mode(mode):
    if mode == "mp3":
        return ["128 kbps", "192 kbps", "256 kbps", "320 kbps"]
    return ["360p", "480p", "720p", "1080p", "2K", "4K"]