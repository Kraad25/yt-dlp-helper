from unittest.mock import create_autospec

import pytest
import customtkinter

from theme.theme import Theme
from controller.download_controller import DownloadController
from controller.folder_controller import FolderController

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