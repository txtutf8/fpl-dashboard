"""The save job installs only requirements-collect.txt (requests), like the collector. These tests keep that safe."""
import ast
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "past.yml"


def _imports(path: Path) -> set[str]:
    out = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            out |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            out.add(node.module.split(".")[0])
    return out


def test_save_job_imports_only_stdlib_and_requests():
    for path in (ROOT / "src" / "fpl" / "past" / "fetch.py", ROOT / "src" / "fpl" / "past" / "__init__.py"):
        for name in _imports(path):
            assert name in sys.stdlib_module_names or name == "requests", f"{path.name} imports {name}"


def test_starting_the_save_job_does_not_load_pandas():
    code = "import sys, src.fpl.past.fetch; print('pandas' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False"


def test_package_still_gives_the_table_functions():
    from src.fpl import past
    assert callable(past.player_gameweeks) and past.SEASONS == ("2022-23", "2023-24", "2024-25", "2025-26")


def test_workflow_runs_only_by_hand_and_saves_before_the_big_install():
    text = WORKFLOW.read_text()
    assert "workflow_dispatch" in text and "schedule" not in text and "push:" not in text
    save = text.index("python -m src.fpl.past.fetch")
    assert text.index("pip install -r requirements-collect.txt") < save < text.index("pip install -r requirements.txt")
    assert "group: collect-data" in text  # the save and rebuild jobs' group; step 1.7: the collector has its own
    assert 'bash .github/scripts/push.sh "data: save past seasons" data/past' in text  # 3 tries (step 1.7)


def test_workflow_passes_the_commit_input_safely():
    """The input goes through an environment variable, never straight into the shell script."""
    run_lines = [l for l in WORKFLOW.read_text().splitlines() if "run:" in l or l.startswith("          ")]
    assert not any("${{ inputs.commit }}" in l for l in run_lines if "COMMIT:" not in l)
