import os
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

# Must be set before ProjectCreator/talelle_setup are imported: talelle_setup
# creates ~/TalelleApps at import time.
os.environ["QT_QPA_PLATFORM"] = "offscreen"
_HOME = tempfile.mkdtemp(prefix="projectcreator-home-")
os.environ["HOME"] = _HOME
os.environ["USERPROFILE"] = _HOME

sys.path.insert(0, str(ROOT))


@pytest.fixture(autouse=True)
def repo_cwd(monkeypatch):
    # The app opens locales/, images/ and logging.conf relative to the CWD.
    monkeypatch.chdir(ROOT)


@pytest.fixture(scope="session")
def qapp():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


@pytest.fixture
def app_module(qapp):
    import ProjectCreator

    return ProjectCreator


@pytest.fixture
def window(app_module):
    win = app_module.HierarchyMaker()
    yield win
    win.close()
