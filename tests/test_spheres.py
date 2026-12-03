"""Step 3e, chunk 1: the boundary between the three spheres (CLAUDE.md, "Three spheres").

1. Data (src/fpl/collect, src/fpl/load, src/fpl/past, step 1.8's src/fpl/team and step 4.5's src/fpl/live) imports
   nothing from the model, tracking or the dashboard.
2. Model and optimizer (src/fpl/model, step 6a's src/fpl/optimizer) import nothing from tracking or the dashboard.
3. No file under src/ imports the dashboard (app).
src.fpl.accepted, src.fpl.version and src.fpl.sanity (step 5b) are shared: every sphere may import them.

The test reads the imports of each file with ast. It runs no code. Relative imports count as their full name.
An import made by text at run time (importlib) is not seen: the project has none.
"""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# step 1.8: your team, read live; step 4.5: this gameweek so far, read live
DATA = ("src/fpl/collect", "src/fpl/load", "src/fpl/past", "src/fpl/team", "src/fpl/live")
MODEL = ("src/fpl/model", "src/fpl/optimizer")  # step 6a: the optimizer is sphere 2
TRACKING = ("src.fpl.record", "src.fpl.stats")
DASHBOARD = ("app",)
# folder (sphere) -> the module names that its files must not import
RULES = {
    **{folder: ("src.fpl.model",) + TRACKING + DASHBOARD for folder in DATA},
    **{folder: TRACKING + DASHBOARD for folder in MODEL},
    "src": DASHBOARD,
}


def module_name(path: Path, root: Path) -> str:
    """src/fpl/load/loader.py -> src.fpl.load.loader; src/fpl/load/__init__.py -> src.fpl.load."""
    parts = list(path.relative_to(root).with_suffix("").parts)
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def imported_names(path: Path, root: Path) -> list[str]:
    """Every module name that one file imports, with relative imports made absolute.
    "from src.fpl import model" gives both src.fpl and src.fpl.model."""
    module = module_name(path, root)
    package = module if path.name == "__init__.py" else module.rpartition(".")[0]
    out = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), filename=str(path))):
        if isinstance(node, ast.Import):
            out += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package.split(".")
                base = base[:len(base) - (node.level - 1)] if node.level > 1 else base
                prefix = ".".join(base + ([node.module] if node.module else []))
            else:
                prefix = node.module or ""
            out.append(prefix)
            out += [f"{prefix}.{a.name}" for a in node.names if a.name != "*"]
    return out


def breaks(root: Path = ROOT) -> list[str]:
    """Every import that crosses a sphere's boundary, as "file imports module" lines. Empty: no break."""
    out = []
    for folder, banned in RULES.items():
        base = root / folder
        for path in sorted(base.rglob("*.py")) if base.is_dir() else []:
            for name in imported_names(path, root):
                hit = next((b for b in banned if name == b or name.startswith(b + ".")), None)
                if hit:
                    out.append(f"{path.relative_to(root).as_posix()} imports {name} (the {folder} sphere must not "
                               f"import {hit})")
    return sorted(set(out))


def test_no_import_crosses_a_sphere_boundary():
    assert breaks() == []


def test_the_scan_sees_files_of_every_sphere():
    """A wrong folder name would make the test above pass on nothing."""
    for folder in [*DATA, *MODEL]:
        assert list((ROOT / folder).rglob("*.py")), folder


def test_step_4_5_reads_in_sphere_1_and_scores_in_sphere_3():
    """src/fpl/live/ is data (it reads FPL); src/fpl/record/live.py is tracking (it scores the saved projections)."""
    assert "src/fpl/live" in DATA and list((ROOT / "src/fpl/live").rglob("*.py"))
    tracking = ROOT / "src/fpl/record/live.py"
    assert module_name(tracking, ROOT) == "src.fpl.record.live" and module_name(tracking, ROOT).startswith(TRACKING[0])
    assert "src.fpl.live" in imported_names(tracking, ROOT)  # tracking may read data
    names = [n for f in (ROOT / "src/fpl/live").rglob("*.py") for n in imported_names(f, ROOT)]
    assert not [n for n in names if n.startswith(("src.fpl.record", "src.fpl.model", "app"))]


def test_step_6a_optimizer_is_sphere_2_and_never_reads_fpl():
    """The optimizer takes your team as an argument: it imports no FPL reader (step 1.8's team, step 4.5's live, the
    collector) and no web library. It may read the model (the same sphere)."""
    assert "src/fpl/optimizer" in MODEL and RULES["src/fpl/optimizer"] == TRACKING + DASHBOARD
    names = [n for f in (ROOT / "src/fpl/optimizer").rglob("*.py") for n in imported_names(f, ROOT)]
    readers = ("src.fpl.team", "src.fpl.live", "src.fpl.collect", "requests", "urllib", "http", "socket")
    assert names and not [n for n in names if n.startswith(readers)]
    assert "src.fpl.model.points" in names


def test_step_6a_1_decides_in_sphere_2_and_scores_in_sphere_3():
    """The model team: src/fpl/optimizer/team.py decides and saves (sphere 2, with no FPL reader: the rule above);
    src/fpl/record/model_team.py scores (sphere 3). The save job (sphere 2) calls team.py and nothing in tracking."""
    decide, score, job = (ROOT / "src/fpl/optimizer/team.py", ROOT / "src/fpl/record/model_team.py",
                          ROOT / "src/fpl/model/points/save.py")
    assert module_name(decide, ROOT).startswith("src.fpl.optimizer") and "src/fpl/optimizer" in MODEL
    assert module_name(score, ROOT).startswith(TRACKING[0])
    assert "src.fpl.optimizer.team" in imported_names(score, ROOT)  # tracking reads the saved decisions
    assert "src.fpl.optimizer.team" in imported_names(job, ROOT)
    for path in (decide, job):
        assert not [n for n in imported_names(path, ROOT) if n.startswith(TRACKING + DASHBOARD)], path.name


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_the_check_fails_on_a_bad_import(tmp_path):
    """Hand-made files in a temporary folder: each kind of break is found, and allowed imports are not."""
    _write(tmp_path, "src/fpl/load/good.py", "from src.fpl import accepted, version\nimport pandas as pd\n")
    _write(tmp_path, "src/fpl/load/bad_absolute.py", "from src.fpl.model.points import engine\n")
    _write(tmp_path, "src/fpl/collect/bad_relative.py", "from ..record import rows\n")
    _write(tmp_path, "src/fpl/past/bad_name.py", "from src.fpl import model\n")
    _write(tmp_path, "src/fpl/model/points/bad_tracking.py", "def f():\n    import src.fpl.record.scoreboard\n")
    _write(tmp_path, "src/fpl/model/points/good.py", "from src.fpl import load\nfrom . import engine\n")
    _write(tmp_path, "src/fpl/record/bad_app.py", "from app import render\n")
    _write(tmp_path, "src/fpl/record/good.py", "from src.fpl.model.points import engine\n")
    found = breaks(tmp_path)
    files = {line.split(" imports ")[0] for line in found}
    assert files == {"src/fpl/load/bad_absolute.py", "src/fpl/collect/bad_relative.py", "src/fpl/past/bad_name.py",
                     "src/fpl/model/points/bad_tracking.py", "src/fpl/record/bad_app.py"}
    assert any("bad_relative.py imports src.fpl.record" in line for line in found)


def test_relative_imports_resolve_to_full_names(tmp_path):
    _write(tmp_path, "src/fpl/load/__init__.py", "from .loader import players\nfrom .. import accepted\n")
    names = imported_names(tmp_path / "src/fpl/load/__init__.py", tmp_path)
    assert "src.fpl.load.loader" in names and "src.fpl.accepted" in names
