import os
import shutil
import tempfile

import pytest

_TEST_DATA_DIR = tempfile.mkdtemp(prefix="dexo_tests_")
os.environ["APPDATA"] = _TEST_DATA_DIR


@pytest.fixture(scope="session", autouse=True)
def _remove_temp_data():
    yield
    shutil.rmtree(_TEST_DATA_DIR, ignore_errors=True)