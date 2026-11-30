"""Step 5b, rule 1 (risk R2): the save job saves only after a collector run whose "Collect data" step passed.

    gh api repos/<owner>/<repo>/actions/runs/<collector run id>/jobs > jobs.json
    python -m src.fpl.model.points.gate jobs.json
    python -m src.fpl.model.points.gate --hand-run

Run by .github/workflows/projections.yml before the save. The collector's run is red in two cases:
- "Collect data" failed (or was cancelled): the data may be partial. Then the save job must not save.
- "Collect data" passed, but the data check after it found a PROBLEM. The data is already saved and pushed, and the
  check is often about older files. A red check alone must not stop the save: else one old problem stops every
  save until someone fixes it (risk R1).
So the gate reads the steps of the collector's run (GitHub's answer for "list jobs for a workflow run", newest
attempt) and looks only at the step "Collect data".
A hand run of the save job (Actions > Save projections) has no collector run: it saves (--hand-run).

Writes save=true or save=false to $GITHUB_OUTPUT (when set) and prints one line.
Exit code 1 (the run turns red, nothing is saved) when the answer cannot be read or has no step "Collect data":
for example after a rename of the step in collect.yml. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

STEP = "Collect data"  # the step's name in .github/workflows/collect.yml (a test keeps the two the same)


def collect_step(jobs: dict) -> dict:
    """The step "Collect data" in GitHub's answer. Raises ValueError if there is not exactly one."""
    steps = [s for job in jobs.get("jobs") or [] for s in job.get("steps") or [] if s.get("name") == STEP]
    if len(steps) != 1:
        raise ValueError(f'{len(steps)} steps named "{STEP}" in the collector run (want 1). '
                         "Was the step renamed in collect.yml?")
    return steps[0]


def decide(jobs: dict) -> tuple[bool, str]:
    """(save or not, the reason) from GitHub's answer for the collector run."""
    step = collect_step(jobs)
    result = step.get("conclusion") or step.get("status") or "unknown"
    if result == "success":
        return True, f'The collector\'s "{STEP}" step passed. Save (a red data check after it does not stop the save).'
    return False, (f'The collector\'s "{STEP}" step did not pass ({result}). Nothing is saved: the data may be '
                   "partial. The next collector run tries again.")


def write_output(save: bool) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"save={'true' if save else 'false'}\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m src.fpl.model.points.gate",
                                     description='Save only after a collector run whose "Collect data" step passed.')
    parser.add_argument("jobs", nargs="?", type=Path, help="GitHub's answer: the jobs of the collector run (JSON)")
    parser.add_argument("--hand-run", action="store_true", help="a hand run of the save job: no collector run")
    args = parser.parse_args(argv)
    if args.hand_run:
        save, reason = True, "A hand run (no collector run to check). Save."
    else:
        if args.jobs is None:
            parser.error("give the jobs file or --hand-run")
        try:
            save, reason = decide(json.loads(args.jobs.read_text(encoding="utf-8")))
        except (OSError, ValueError, AttributeError) as err:
            print(f"PROBLEM: the gate cannot read the collector run: {err} Nothing is saved.")
            write_output(False)
            return 1
    print(f"Gate: {reason}")
    write_output(save)
    return 0


if __name__ == "__main__":
    sys.exit(main())
