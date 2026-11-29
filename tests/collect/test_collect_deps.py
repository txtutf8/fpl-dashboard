"""The collector job installs only requirements-collect.txt. These tests keep that safe."""
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ALLOWED = {"requests"}


def test_collector_imports_only_stdlib_and_requests():
    for path in (ROOT / "src" / "fpl" / "collect").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                names = [node.module]
            else:
                continue
            for name in names:
                top = name.split(".")[0]
                assert top in sys.stdlib_module_names or top in ALLOWED, f"{path.name} imports {name}"


def test_collector_requirements_hold_only_requests():
    lines = [l.strip() for l in (ROOT / "requirements-collect.txt").read_text().splitlines()]
    packages = {l.split(">")[0].split("=")[0].split("<")[0].strip() for l in lines if l and not l.startswith("#")}
    assert packages == ALLOWED


def test_collector_job_installs_only_the_collector_requirements():
    workflow = (ROOT / ".github" / "workflows" / "collect.yml").read_text()
    assert "pip install -r requirements-collect.txt" in workflow
    assert "requirements.txt" not in workflow.replace("requirements-collect.txt", "")


def test_collector_job_steps_use_pipefail():
    """GitHub's default shell is "bash -e" without pipefail. Then "check | tee" stays green on a PROBLEM.
    "shell: bash" for all steps adds pipefail, so a PROBLEM makes the run red."""
    workflow = (ROOT / ".github" / "workflows" / "collect.yml").read_text()
    assert "defaults:\n  run:\n    shell: bash\n" in workflow
