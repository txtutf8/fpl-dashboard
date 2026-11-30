"""Step 5b (risk R2): the jobs that push to data/ share one concurrency group, and no run in it cancels another.

GitHub keeps one waiting run per group by default: a newer run cancels it. queue: max keeps up to 100 waiting runs,
in order. queue: max with cancel-in-progress: true is a validation error (GitHub's concurrency docs, read 30 Nov 2026).
The workflow files are read as text: the tests job has no YAML package.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))


def concurrency_block(text: str) -> str:
    """The top-level concurrency block of a workflow file ("" if it has none)."""
    m = re.search(r"^concurrency:\n((?:[ \t]+.*\n)+)", text, flags=re.M)
    return m.group(1) if m else ""


def in_group(path: Path) -> bool:
    return "group: collect-data" in concurrency_block(path.read_text())


def test_the_four_data_jobs_share_the_group():
    assert {p.name for p in WORKFLOWS if in_group(p)} == {"collect.yml", "past.yml", "projections.yml", "rebuild.yml"}


def test_every_job_in_the_group_queues_and_cancels_nothing():
    for path in WORKFLOWS:
        block = concurrency_block(path.read_text())
        if "group: collect-data" not in block:
            continue
        assert re.search(r"^\s+queue: max\b", block, flags=re.M), path.name
        assert re.search(r"^\s+cancel-in-progress: false\b", block, flags=re.M), path.name


def test_the_rule_sees_a_missing_queue():
    text = "on: push\nconcurrency:\n  group: collect-data\n  cancel-in-progress: false\njobs: {}\n"
    block = concurrency_block(text)
    assert "group: collect-data" in block and not re.search(r"^\s+queue: max\b", block, flags=re.M)
