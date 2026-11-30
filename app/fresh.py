"""Dashboard: read the new code after each merge (30 Nov 2026).

Streamlit Community Cloud pulls each new commit into the running app, but it reloads only the files next to the entry
script (app/). The modules in src/ stay in memory as they were. After step 3b.2's merge, the old minutes code read the
new weights.json and refused it ("weights.json was made with other settings than model.py"), so both tabs failed.

This module keeps a fingerprint of the code: the .py and .json files in src/, app/ and config/ (never data/).
When the fingerprint changes, it removes the project's modules from memory. The page's next imports then read the new
files, and the page clears its slow tables (they were made with the old code). The first page load of a new process only
saves the fingerprint: its modules are new already.
Standard library only: it runs before anything else of the project is imported.
"""

from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE_FOLDERS = ("src", "app", "config")  # never data/: the hourly data commits must not reload the code
SUFFIXES = (".py", ".json")
PACKAGES = ("src", "app")  # the project's modules
STATE_KEY = "FPL_DASHBOARD_CODE"  # in os.environ: one value per process, kept between page loads


def code_fingerprint(root: Path = ROOT, folders=CODE_FOLDERS) -> str:
    """A short hash of the names, sizes and change times of the code files. A pulled commit that changes code
    gives a new fingerprint. Data files do not count."""
    h = hashlib.sha1()
    for folder in folders:
        base = Path(root) / folder
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            if p.suffix in SUFFIXES and "__pycache__" not in p.parts and p.is_file():
                st = p.stat()
                h.update(f"{p.relative_to(root).as_posix()}|{st.st_size}|{st.st_mtime_ns}\n".encode())
    return h.hexdigest()[:16]


def forget_modules(packages=PACKAGES, modules: dict | None = None) -> list[str]:
    """Remove the packages and their modules from memory (sys.modules). The next import reads the files again."""
    modules = sys.modules if modules is None else modules
    gone = [name for name in list(modules) if any(name == p or name.startswith(p + ".") for p in packages)]
    for name in gone:
        modules.pop(name, None)
    return gone


def reload_if_code_changed(root: Path = ROOT, state=None, packages=PACKAGES) -> bool:
    """Call this before the page imports the project. True when the code changed since the last page load of this
    process: the project's modules are then gone from memory, and the caller must clear its slow tables."""
    state = os.environ if state is None else state
    now = code_fingerprint(root)
    before = state.get(STATE_KEY)
    state[STATE_KEY] = now
    if before is None or before == now:  # a new process, or no change
        return False
    forget_modules(packages)
    return True
