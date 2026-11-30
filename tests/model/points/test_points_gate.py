"""Step 5b, rule 1 (risk R2): the save job saves only after a collector run whose "Collect data" step passed.

The answers below have the shape of GitHub's real answer ("list jobs for a workflow run"): the steps of the
collector run 46459111356 (30 Nov 2026, all green), read with gh api. Each test changes one step's result.
"""

import copy
import json
import re
from pathlib import Path

import pytest

from src.fpl.model.points import gate

ROOT = Path(__file__).resolve().parents[3]
WORKFLOWS = ROOT / ".github" / "workflows"
STEPS = ["Set up job", "Run actions/checkout@v6", "Run actions/setup-python@v6", "Install packages", "Collect data",
         "Commit new data", "Check the data (step 1 check)", "Post Run actions/setup-python@v6",
         "Post Run actions/checkout@v6", "Complete job"]


def answer(**results) -> dict:
    """GitHub's answer for a collector run. results: step name -> conclusion (default success)."""
    steps = [{"name": n, "number": i, "status": "completed", "conclusion": results.get(n, "success")}
             for i, n in enumerate(STEPS, start=1)]
    return {"total_count": 1, "jobs": [{"name": "collect", "run_attempt": 1, "conclusion": "success", "steps": steps}]}


def test_a_green_run_saves():
    assert gate.decide(answer())[0] is True


def test_a_red_data_check_alone_does_not_stop_the_save():
    """The check runs after the data is pushed. A red check alone must not stop the save (else R1 gets worse)."""
    save, reason = gate.decide(answer(**{"Check the data (step 1 check)": "failure"}))
    assert save is True and "does not stop the save" in reason


@pytest.mark.parametrize("result", ["failure", "cancelled", "skipped", None])
def test_collect_data_that_did_not_pass_stops_the_save(result):
    """A failed step also skips the commit and the check (GitHub's default), as in a real run."""
    later = {"Commit new data": "skipped", "Check the data (step 1 check)": "skipped"}
    save, reason = gate.decide(answer(**{"Collect data": result, **later}))
    assert save is False and "did not pass" in reason


def test_a_failed_commit_after_good_data_still_saves():
    """Rule 1 is about "Collect data" only. The save job checks out main, and step 5b's age rule catches old data."""
    assert gate.decide(answer(**{"Commit new data": "failure", "Check the data (step 1 check)": "skipped"}))[0] is True


def test_no_step_or_two_steps_is_an_error():
    renamed = answer()
    renamed["jobs"][0]["steps"][4]["name"] = "Collect FPL data"
    with pytest.raises(ValueError, match="0 steps"):
        gate.decide(renamed)
    twice = answer()
    twice["jobs"].append(copy.deepcopy(twice["jobs"][0]))
    with pytest.raises(ValueError, match="2 steps"):
        gate.decide(twice)


def test_main_writes_the_answer_for_the_workflow(tmp_path, monkeypatch, capsys):
    out = tmp_path / "github_output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(out))
    jobs = tmp_path / "jobs.json"
    jobs.write_text(json.dumps(answer(**{"Collect data": "failure"})))
    assert gate.main([str(jobs)]) == 0 and out.read_text() == "save=false\n"
    jobs.write_text(json.dumps(answer(**{"Check the data (step 1 check)": "failure"})))
    assert gate.main([str(jobs)]) == 0 and out.read_text().splitlines()[-1] == "save=true"
    assert gate.main(["--hand-run"]) == 0 and out.read_text().splitlines()[-1] == "save=true"
    jobs.write_text("not json")
    assert gate.main([str(jobs)]) == 1 and out.read_text().splitlines()[-1] == "save=false"
    assert "PROBLEM" in capsys.readouterr().out


# ---------- the wiring in the workflow files (read as text: the tests job has no YAML package) ----------

def test_the_collector_has_the_step_the_gate_reads():
    names = re.findall(r"^\s*- name: (.+)$", (WORKFLOWS / "collect.yml").read_text(), flags=re.M)
    assert names.count(gate.STEP) == 1


def test_the_save_job_runs_the_gate_before_the_save_and_the_commit():
    text = (WORKFLOWS / "projections.yml").read_text()
    assert "  actions: read" in text  # the gate reads the collector run's steps
    assert "id: gate" in text and "python -m src.fpl.model.points.gate" in text
    assert 'gh api "repos/$REPO/actions/runs/$RUN_ID/jobs"' in text
    gate_at, save_at, commit_at = (text.index(x) for x in ("id: gate", "- name: Save projections",
                                                            "- name: Commit new projections"))
    assert gate_at < save_at < commit_at
    save_step = text[save_at:commit_at]
    commit_step = text[commit_at:]
    assert "if: steps.gate.outputs.save == 'true'" in save_step
    assert "if: ${{ !cancelled() && steps.gate.outputs.save == 'true' }}" in commit_step
