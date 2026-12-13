import ast
import datetime
import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
LOCALES = ROOT / "locales"


def test_imports(app_module):
    home = os.environ["HOME"]
    assert app_module.TALELLE_DIR == os.path.join(home, "TalelleApps")
    assert os.path.isdir(app_module.TALELLE_DIR)


def test_window_constructs(window):
    assert window.windowTitle() == "Project creator"
    assert window.langComboBox.count() == 3


def test_locales_same_keys():
    codes = json.loads((LOCALES / "language_codes.json").read_text(encoding="utf-8"))
    keys = {
        code: set(json.loads((LOCALES / f"{code}.json").read_text(encoding="utf-8")))
        for code in codes.values()
    }
    reference = keys["en"]
    for code, found in keys.items():
        assert found == reference, f"{code}: {found ^ reference}"


def test_every_translate_key_exists():
    tree = ast.parse((ROOT / "ProjectCreator.py").read_text(encoding="utf-8"))
    used = {
        node.args[0].value
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "translate_key"
        and node.args
        and isinstance(node.args[0], ast.Constant)
        and isinstance(node.args[0].value, str)
    }
    assert used
    codes = json.loads((LOCALES / "language_codes.json").read_text(encoding="utf-8"))
    for code in codes.values():
        defined = set(json.loads((LOCALES / f"{code}.json").read_text(encoding="utf-8")))
        assert used <= defined, f"{code}: missing {sorted(used - defined)}"


def test_settings_json_valid():
    settings = json.loads((ROOT / "settings.json").read_text(encoding="utf-8"))
    codes = json.loads((LOCALES / "language_codes.json").read_text(encoding="utf-8"))
    assert settings["language"] in codes


def test_get_project_path_and_images_folder_defaults(app_module):
    cls = app_module.HierarchyMaker
    assert cls.get_project_path({}) == (os.path.expanduser("~"), "projects")
    assert cls.get_project_path({"projectPath": "/a", "projectFolder": "b"}) == ("/a", "b")
    assert cls.get_images_folder({}) == "images"
    assert cls.get_images_folder({"imagesFolder": "pics"}) == "pics"


def test_get_current_date_format(app_module):
    assert app_module.HierarchyMaker.get_current_date() == datetime.date.today().isoformat()


def test_load_translations_per_language(app_module):
    cls = app_module.HierarchyMaker
    assert cls.load_translations("English")["title"] == "Project creator"
    assert cls.load_translations("Русский")["title"] == "Создание Проекта"
    assert cls.load_translations("עברית")["title"] == "יצירת הפרויקט"


def test_settings_roundtrip(window, app_module):
    window.project_path = "/some/path"
    window.save_settings()
    loaded = window.load_settings()
    assert loaded["projectPath"] == "/some/path"
    assert loaded["language"] == window.current_language


@pytest.fixture
def quiet_boxes(monkeypatch, app_module):
    calls = []
    box = app_module.QMessageBox
    monkeypatch.setattr(box, "warning", lambda *a, **k: calls.append(("warning", a[2])))
    monkeypatch.setattr(box, "information", lambda *a, **k: calls.append(("information", a[2])))
    return calls


def test_create_project_builds_tree(window, quiet_boxes, tmp_path, monkeypatch):
    monkeypatch.setattr(window, "get_current_date", lambda: "2026-01-02")
    window.project_path = str(tmp_path)
    window.project_folder = "projects"
    window.projNameLineEdit.setText("demo")
    window.create_project()

    project = tmp_path / "projects" / "2026-01-02" / "demo"
    assert (project / "images").is_dir()
    assert window.newProjPath.text() == str(project)
    assert not window.newProjPath.isHidden()
    assert quiet_boxes[-1][0] == "information"


def test_create_project_rejects_empty_and_duplicate(window, quiet_boxes, tmp_path, monkeypatch):
    monkeypatch.setattr(window, "get_current_date", lambda: "2026-01-02")
    window.project_path = str(tmp_path)

    window.projNameLineEdit.setText("")
    window.create_project()
    assert quiet_boxes[-1][0] == "warning"
    assert not (tmp_path / "projects").exists()

    window.projNameLineEdit.setText("demo")
    window.create_project()
    quiet_boxes.clear()
    window.create_project()
    assert [kind for kind, _ in quiet_boxes] == ["warning"]
