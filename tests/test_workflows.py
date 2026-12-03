"""The jobs that push to data/: their run groups and their push step.

Step 5b (risk R2): no run cancels another. GitHub keeps one waiting run per group by default: a newer run cancels it.
queue: max keeps up to 100 waiting runs, in order. queue: max with cancel-in-progress: true is a validation error
(GitHub's concurrency docs, read 30 Nov 2026).
Step 1.7: the collector has its own group ("collect"), so it never waits behind the model. The save, rebuild and
past-seasons jobs keep "collect-data". The jobs can now push at the same time, so every push goes through
.github/scripts/push.sh: up to 3 tries, each a "git pull --rebase" and a push. A test runs the script against a real
race in a local git repo (no network).
The workflow files are read as text: the tests job has no YAML package.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
PUSH = ROOT / ".github" / "scripts" / "push.sh"
GROUPS = {"collect.yml": "collect", "past.yml": "collect-data", "projections.yml": "collect-data",
          "rebuild.yml": "collect-data"}
# The data each job pushes: the paths after the message of its push.sh call. Step 6a.1: the save job also pushes the
# model team's decisions.
PUSHES = {"collect.yml": "data", "past.yml": "data/past", "projections.yml": "data/projections data/model_team",
          "rebuild.yml": "data/rebuilt"}


def concurrency_block(text: str) -> str:
    """The top-level concurrency block of a workflow file ("" if it has none)."""
    m = re.search(r"^concurrency:\n((?:[ \t]+.*\n)+)", text, flags=re.M)
    return m.group(1) if m else ""


def group(path: Path) -> str | None:
    m = re.search(r"^\s+group: (\S+)", concurrency_block(path.read_text()), flags=re.M)
    return m.group(1) if m else None


def test_the_collector_has_its_own_group_and_the_others_share_one():
    assert {p.name: group(p) for p in WORKFLOWS if group(p)} == GROUPS


def test_every_data_job_queues_and_cancels_nothing():
    for path in WORKFLOWS:
        if path.name not in GROUPS:
            continue
        block = concurrency_block(path.read_text())
        assert re.search(r"^\s+queue: max\b", block, flags=re.M), path.name
        assert re.search(r"^\s+cancel-in-progress: false\b", block, flags=re.M), path.name


def test_the_rule_sees_a_missing_queue():
    text = "on: push\nconcurrency:\n  group: collect-data\n  cancel-in-progress: false\njobs: {}\n"
    block = concurrency_block(text)
    assert "group: collect-data" in block and not re.search(r"^\s+queue: max\b", block, flags=re.M)


def test_every_push_goes_through_the_retry_script():
    """Each data job pushes once, through push.sh, and only its own folders. No workflow pushes on its own."""
    for path in WORKFLOWS:
        text = path.read_text()
        calls = re.findall(r'bash \.github/scripts/push\.sh "[^"\n]+" ([^\n]+)\n', text)
        if path.name in PUSHES:
            assert calls == [PUSHES[path.name]], path.name
        else:
            assert calls == [], path.name
        assert "git push" not in text and "git commit" not in text, path.name


def test_the_script_tries_3_times_after_a_pull():
    text = PUSH.read_text()
    assert "tries=3" in text and 'git pull --rebase --quiet && git push --quiet' in text
    assert "set -uo pipefail" in text and 'exit 1' in text.rsplit("PROBLEM", 1)[1]


# ---------- every workflow file is valid YAML ----------

def plain_values_with_colons(text: str) -> list[str]:
    """One-line values that YAML refuses: an unquoted value with ": " inside (for example run: x "a: b").
    GitHub then rejects the whole file ("Invalid workflow file") and never runs it: no error in the tests, no run.
    Standard library only (the tests job has no YAML package). Block scalars (| and >) and quoted values are skipped."""
    out, block = [], None  # block: the indent of a | or > key; deeper lines are its text
    for n, line in enumerate(text.splitlines(), 1):
        indent = len(line) - len(line.lstrip())
        if block is not None:
            if not line.strip() or indent > block:
                continue
            block = None
        m = re.match(r"^(\s*)(?:- )?[A-Za-z0-9_.-]+: (.+)$", line)
        if not m or line.lstrip().startswith("#"):
            continue
        value = m.group(2).split(" #")[0].strip()
        if re.match(r"^[|>][-+]?\d*$", value):
            block = indent
        elif value[0] not in "\"'[{" and ": " in value:
            out.append(f"line {n}: {line.strip()}")
    return out


def test_no_workflow_has_a_value_that_yaml_refuses():
    """Step 1.7's first push failed this way: run: bash push.sh "data: collect ..." on one line. All four data
    workflows were rejected by GitHub. Each push call now sits in a block (run: |)."""
    for path in WORKFLOWS:
        assert plain_values_with_colons(path.read_text()) == [], path.name


def test_the_rule_sees_the_step_1_7_mistake():
    bad = 'jobs:\n  a:\n    steps:\n      - name: Commit\n        run: bash x.sh "data: collect" data\n'
    good = 'jobs:\n  a:\n    steps:\n      - name: Commit\n        run: |\n          bash x.sh "data: collect" data\n'
    assert plain_values_with_colons(bad) == ['line 5: run: bash x.sh "data: collect" data']
    assert plain_values_with_colons(good) == []


def test_every_workflow_parses_where_a_yaml_package_exists():
    """A full parse, where PyYAML is installed (not in the tests job: there the rule above stands in)."""
    yaml = pytest.importorskip("yaml")
    for path in WORKFLOWS:
        assert isinstance(yaml.safe_load(path.read_text()), dict), path.name


# ---------- the script against a real race (local git repos, no network) ----------

def git(cwd: Path, *args: str) -> str:
    out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True)
    return out.stdout.strip()


@pytest.fixture
def repos(tmp_path):
    """origin (bare), job (the run that pushes) and other (another job that pushes first)."""
    if shutil.which("git") is None:
        pytest.skip("git is not installed")
    origin = tmp_path / "origin.git"
    git(tmp_path, "init", "--quiet", "--bare", "--initial-branch=main", str(origin))
    seed = tmp_path / "seed"
    git(tmp_path, "clone", "--quiet", str(origin), str(seed))
    git(seed, "config", "user.name", "t")
    git(seed, "config", "user.email", "t@example.com")
    (seed / "data").mkdir()
    (seed / "data" / "start.txt").write_text("start\n")
    git(seed, "add", ".")
    git(seed, "commit", "--quiet", "-m", "start")
    git(seed, "push", "--quiet", "origin", "HEAD:main")
    out = {}
    for name in ("job", "other"):
        git(tmp_path, "clone", "--quiet", str(origin), str(tmp_path / name))
        git(tmp_path / name, "config", "user.name", "t")
        git(tmp_path / name, "config", "user.email", "t@example.com")
        out[name] = tmp_path / name
    out["origin"] = origin
    return out


def race_hook(job: Path, other: Path, times: int) -> None:
    """A pre-push hook in the job's repo: on each of its first `times` pushes, the other job pushes first.
    So the job's push is refused (the branch moved), as on GitHub when two jobs push at the same time."""
    hook = job / ".git" / "hooks" / "pre-push"
    count = job / ".git" / "race-count"
    hook.write_text(f"""#!/usr/bin/env bash
n=$(cat "{count}" 2>/dev/null || echo 0)
n=$((n + 1)); echo "$n" > "{count}"
if [ "$n" -le {times} ]; then
  cd "{other}" && echo "$n" > "data/other-$n.txt" && git add data >/dev/null && \\
    git commit --quiet -m "other $n" && git push --quiet origin HEAD:main
fi
exit 0
""")
    hook.chmod(0o755)


def push(job: Path, *paths: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "PUSH_WAIT_SECONDS": "0"}
    return subprocess.run(["bash", str(PUSH), "data: test run", *paths], cwd=job, capture_output=True, text=True,
                          env=env)


def origin_files(origin: Path) -> set[str]:
    return set(git(origin, "ls-tree", "-r", "--name-only", "main").splitlines())


def test_a_lost_race_is_retried_and_no_file_is_lost(repos):
    """Another job pushes between this run's pull and push. The script pulls again and pushes: both files land."""
    race_hook(repos["job"], repos["other"], times=1)
    (repos["job"] / "data" / "mine.txt").write_text("mine\n")
    res = push(repos["job"], "data")
    assert res.returncode == 0, res.stdout + res.stderr
    assert "Push try 1 of 3 failed" in res.stdout and "(try 2 of 3)" in res.stdout
    assert {"data/start.txt", "data/mine.txt", "data/other-1.txt"} <= origin_files(repos["origin"])


def test_two_lost_races_still_land_on_the_third_try(repos):
    race_hook(repos["job"], repos["other"], times=2)
    (repos["job"] / "data" / "mine.txt").write_text("mine\n")
    res = push(repos["job"], "data")
    assert res.returncode == 0 and "(try 3 of 3)" in res.stdout
    assert {"data/mine.txt", "data/other-1.txt", "data/other-2.txt"} <= origin_files(repos["origin"])


def test_three_lost_races_turn_the_step_red(repos):
    race_hook(repos["job"], repos["other"], times=3)
    (repos["job"] / "data" / "mine.txt").write_text("mine\n")
    res = push(repos["job"], "data")
    assert res.returncode == 1
    assert "PROBLEM: the push failed 3 times" in res.stdout
    assert "data/mine.txt" not in origin_files(repos["origin"])


def test_nothing_new_means_no_commit(repos):
    head = git(repos["origin"], "rev-parse", "main")
    res = push(repos["job"], "data", "data/rebuilt")  # a folder that does not exist is skipped
    assert res.returncode == 0 and "Nothing new to push" in res.stdout
    assert git(repos["origin"], "rev-parse", "main") == head


def test_only_the_named_paths_are_pushed(repos):
    (repos["job"] / "data" / "projections").mkdir()
    (repos["job"] / "data" / "projections" / "gw14.csv").write_text("x\n")
    (repos["job"] / "data" / "stray.txt").write_text("not mine\n")
    assert push(repos["job"], "data/projections").returncode == 0
    files = origin_files(repos["origin"])
    assert "data/projections/gw14.csv" in files and "data/stray.txt" not in files


def test_two_paths_are_pushed_in_one_commit(repos):
    """Step 6a.1: the save job pushes the projections and the model team's files together."""
    head = git(repos["origin"], "rev-parse", "main")
    for folder, name in (("projections", "gw14.csv"), ("model_team/model", "gw14.json")):
        (repos["job"] / "data" / folder).mkdir(parents=True)
        (repos["job"] / "data" / folder / name).write_text("x\n")
    assert push(repos["job"], "data/projections", "data/model_team").returncode == 0
    files = origin_files(repos["origin"])
    assert {"data/projections/gw14.csv", "data/model_team/model/gw14.json"} <= files
    assert git(repos["origin"], "rev-list", "--count", f"{head}..main") == "1"
