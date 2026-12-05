"""The dashboard reads the new code after a merge (app/fresh.py, 30 Nov 2026)."""

import os
import sys
import types
from pathlib import Path

from app import fresh

APP = Path(__file__).resolve().parents[2] / "app" / "streamlit_app.py"


def _write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def test_the_fingerprint_follows_code_not_data(tmp_path):
    _write(tmp_path / "src" / "a.py", "x = 1\n")
    _write(tmp_path / "data" / "daily" / "d.csv", "a\n")
    first = fresh.code_fingerprint(tmp_path)
    _write(tmp_path / "data" / "daily" / "d.csv", "a,b\n1,2\n")  # an hourly data commit
    _write(tmp_path / "src" / "__pycache__" / "a.cpython-312.pyc.json", "{}")
    assert fresh.code_fingerprint(tmp_path) == first
    _write(tmp_path / "src" / "a.py", "x = 22\n")  # a merge that changes code
    second = fresh.code_fingerprint(tmp_path)
    assert second != first
    _write(tmp_path / "config" / "accepted.json", "{}")  # a config file counts too
    assert fresh.code_fingerprint(tmp_path) != second


def test_modules_are_forgotten_only_after_a_change(tmp_path):
    _write(tmp_path / "src" / "a.py", "x = 1\n")
    names = ("fakepkg", "fakepkg.sub", "fakepkgx")
    for name in names:
        sys.modules[name] = types.ModuleType(name)
    try:
        state = {}
        assert fresh.reload_if_code_changed(tmp_path, state, ("fakepkg",)) is False  # a new process: save only
        assert all(name in sys.modules for name in names)
        assert fresh.reload_if_code_changed(tmp_path, state, ("fakepkg",)) is False  # no change
        assert all(name in sys.modules for name in names)
        _write(tmp_path / "src" / "a.py", "x = 22\n")
        assert fresh.reload_if_code_changed(tmp_path, state, ("fakepkg",)) is True
        assert "fakepkg" not in sys.modules and "fakepkg.sub" not in sys.modules
        assert "fakepkgx" in sys.modules  # another package with a similar name stays
        assert fresh.reload_if_code_changed(tmp_path, state, ("fakepkg",)) is False
    finally:
        for name in names:
            sys.modules.pop(name, None)


def test_the_real_repo_has_a_fingerprint_and_the_default_state_is_the_process():
    assert len(fresh.code_fingerprint()) == 16
    assert fresh.STATE_KEY not in ("PATH", "HOME") and isinstance(os.environ, os._Environ)


def test_the_page_reloads_before_it_imports_the_project():
    source = APP.read_text()
    check = source.index("fresh.reload_if_code_changed()")
    assert check < source.index("from app import projections_view")
    assert check < source.index("from app import sources")
    assert "if CODE_CHANGED:" in source and "background.clear()" in source
    assert "nav_component.clear()" in source  # else a CSS change shows only after a reboot (step 11.1f: the Players
    assert "tap_component" not in source  # screen draws in nav boxes; step 11e's tap component is gone)
