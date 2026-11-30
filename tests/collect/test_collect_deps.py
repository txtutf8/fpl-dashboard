"""The collector job installs only requirements-collect.txt. These tests keep that safe."""
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ALLOWED = {"requests"}
# Step 4.1: the check's shared helper for accepted lines. It is scanned too: standard library only.
LOCAL = {"src.fpl.accepted": ROOT / "src" / "fpl" / "accepted.py",
         "src.fpl.version": ROOT / "src" / "fpl" / "version.py",  # step 3e: the code version in meta.json
         "src.fpl.sanity": ROOT / "src" / "fpl" / "sanity.py"}  # step 5b: the sanity rule of the check


def test_collector_imports_only_stdlib_and_requests():
    for path in [*(ROOT / "src" / "fpl" / "collect").glob("*.py"), *LOCAL.values()]:
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                names = [f"{node.module}.{a.name}" if node.module == "src.fpl" else node.module for a in node.names]
            else:
                continue
            for name in names:
                top = name.split(".")[0]
                assert top in sys.stdlib_module_names or top in ALLOWED or name in LOCAL, f"{path.name} imports {name}"


# Risk R3 (30 Nov 2026): exact versions. Requests' own helper packages are pinned too; pip installs them anyway.
REQUESTS_HELPERS = {"certifi", "charset-normalizer", "idna", "urllib3"}


def test_collector_requirements_hold_only_requests():
    lines = [l.strip() for l in (ROOT / "requirements-collect.txt").read_text().splitlines()]
    specs = [l for l in lines if l and not l.startswith("#")]
    packages = {l.split(">")[0].split("=")[0].split("<")[0].strip() for l in specs}
    assert packages == ALLOWED | REQUESTS_HELPERS


def test_job_requirements_use_exact_versions():
    """Risk R3: a new release must not change a job by surprise. Every package line pins one exact version."""
    for name in ("requirements-collect.txt", "requirements.txt"):
        for line in (ROOT / name).read_text().splitlines():
            spec = line.split("#")[0].strip()
            if spec and not spec.startswith("-r"):
                assert "==" in spec and "<" not in spec and ">" not in spec, f"{name}: {spec}"


def test_collector_job_installs_only_the_collector_requirements():
    workflow = (ROOT / ".github" / "workflows" / "collect.yml").read_text()
    assert "pip install -r requirements-collect.txt" in workflow
    assert "requirements.txt" not in workflow.replace("requirements-collect.txt", "")


def test_collector_job_steps_use_pipefail():
    """GitHub's default shell is "bash -e" without pipefail. Then "check | tee" stays green on a PROBLEM.
    "shell: bash" for all steps adds pipefail, so a PROBLEM makes the run red."""
    workflow = (ROOT / ".github" / "workflows" / "collect.yml").read_text()
    assert "defaults:\n  run:\n    shell: bash\n" in workflow
