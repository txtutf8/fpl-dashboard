# Step 5b: Safety for the save job

**Result:** bad data no longer reaches a frozen file. A failed collector run starts no save, and a refresh that fails a sanity rule keeps the older file.

**Status:** Built (30 Nov 2026). Plan item 5b (`docs/plan.md`), risks R2 and R14 (`docs/risks.md`).
It touches the hourly jobs, so the merge check applies: the GW13 window is open until Tue 1 Dec 2026, 18:30 UTC.
The dry run passed (see "Dry run"). Three changes to accept: see the end.

**Depends on:** step 1 (the collector and its check), step 2 (the players table), step 3d (`save.py`), step 3e (`code_version`, `--now`, `--data-dir`). Only their Outputs.

## Why
- R2: the save job started after every collector run, also a failed one. In the last 3 hours it overwrote the safety copy. After the deadline the copy is frozen, also a bad one (step 3e's rule 5 keeps every saved file).
- R2: GitHub keeps one waiting run per concurrency group. A newer run cancels it. The collector and the save job share the group `collect-data`, so a timed run could cancel a waiting save.
- R14: a renamed or dropped FPL field is silent. The collector saves it empty (`el.get`).
- Build now or later: rule 1 (a frozen bad file cannot be fixed later).

## Five rules (the task, 30 Nov 2026)
1. The save job does not save when the collector's "Collect data" step failed. A red data check alone does not stop the save.
2. Before a refresh overwrites a saved file: the player count is within 5% of the saved file, all 20 clubs are present, the newest data is under 6 hours old, and no `xpts` is empty. If one fails: keep the old file and print PROBLEM.
3. `queue: max` on the shared concurrency group.
4. A field check in step 1's check: PROBLEM when a field the model uses is empty in every row, or the player count falls by more than 10% from the day before.
5. One sanity rule for 2 and 4.

## Chunks
1. **Gate** (`src/fpl/model/points/gate.py`, `projections.yml`): the job asks GitHub for the steps of the collector run (`gh api .../runs/<id>/jobs`, permission `actions: read`). Save only when the step "Collect data" passed. A hand run saves. No step "Collect data" in the answer: the step fails, nothing is saved.
2. **Sanity rule** (`src/fpl/sanity.py`, standard library only, shared): players (a fall above the limit; a rise is a note), 20 clubs, empty fields (some-row and every-row fields), data age (6 hours).
3. **Refresh check** (`save.py`): the rule on each variant's refresh. The fields: step 2's players columns that the model reads, and FPL's projection. A fail keeps that variant's file; the others go on. The run ends red (exit code 1). The commit step still pushes the good files.
4. **Field check** (`src/fpl/collect/check.py`, `check_players`): the rule on the newest daily players file, against the daily file before it. FPL's field names.
5. **Run queue**: `queue: max` in `collect.yml`, `projections.yml`, `rebuild.yml` and `past.yml`. GitHub's docs (read 30 Nov 2026): up to 100 waiting runs, first in, first out; not allowed with `cancel-in-progress: true`.

## Outputs (contract)
- `src.fpl.sanity`: `problems(players, clubs, before, max_drop, empty, newest_at, now, what)` → (problems, notes); `empty_fields(rows, some_row, every_row)`; `MODEL_FIELDS`, `CLUBS`, `REFRESH_MAX_DROP`, `DAILY_MAX_DROP`, `MAX_AGE`.
- `src.fpl.model.points.gate`: `decide(jobs)` → (save, reason); `python -m src.fpl.model.points.gate <jobs.json> | --hand-run`, writes `save=true|false` to `$GITHUB_OUTPUT`.
- `save.py`: `refresh_problems(table, players, csv_path, now)`; the save exits with code 1 when it keeps a file.
- Step 1 check: new lines "Player data: ...".
- No new files in `data/`. No change to a saved file's columns or meta.

## Done when
- [x] A failed "Collect data" starts no save; a red check alone does. Proved on GitHub with the real gate (run 46485631833, a temporary workflow on the work branch; see "Proof").
- [x] A refresh that fails each part of the rule keeps the saved file and prints PROBLEM. Tests: 10% fewer players, a missing club, data 6.5 hours old, one empty `xpts`, a renamed field.
- [x] `queue: max` on all four jobs of the group. A test keeps it; GitHub accepted the key (the proof run).
- [x] The step 1 check gives PROBLEM for a renamed field and for a fall of more than 10%. Tests prove both.
- [x] One rule (`src/fpl/sanity.py`) for rules 2 and 4.
- [x] Dry run of the save job on a copy of `data/` with the clock in the GW13 window passes.
- [x] All tests pass (754). The step 1 check on the real data: "all checks OK".
- [ ] After the merge: the first save run's summary says "Gate: The collector's "Collect data" step passed" (the real trigger, the real permission). Watch list.

## Proof of rule 1 (the cheapest safe way)
A real failed collector run on `main` costs a run in the deadline window and can touch the data. So: a temporary workflow on the work branch, deleted in the next commit.
- Job 1 fails a step named "Collect data". Job 2 passes it and fails a step named like the data check.
- Job 3 asks GitHub for the real steps of jobs 1 and 2 (the same API call as `projections.yml`), runs the real gate on each, and has a stub save step with the same condition.
- Result: job 1's answer gave `save=false`, and the stub save was skipped. Job 2's answer gave `save=true`, and the stub save ran.
- Not covered: the `workflow_run` trigger itself, on `main`. The first save run after the merge covers it (watch list).

## Dry run (30 Nov 2026; the merge check)
- Copy A: collector and save at 1 Dec 16:00 UTC (saved, 17,550 rows, 675 players); collector and save at 17:00 (refreshed: the rule passed).
- Copy B: collector and save at 30 Nov 19:30 (safety copy); save at 1 Dec 17:00 with no collector run: PROBLEM "the newest data is 21.5 hours old", the file unchanged, exit code 1.
- Copy C (copy A with the chance of playing emptied in the 1 Dec daily file): step 1 check PROBLEM "chance_of_playing_next_round is empty in every row".

## Edge cases (group F)
F17 to F20 in `docs/edge-cases.md`.

## Changes to accept
1. **A rise in players is a note, not a problem.** The task says "within 5%" for a refresh. Built: a fall of more than 5% keeps the old file; a rise of more than 5% saves the refresh with an INFO line.
   Reason: a rise means the saved file missed players. Blocking it would freeze the worse file. Rule 4 uses "falls" too, so one rule fits both.
2. **The refresh check also checks the fields.** The task lists four refresh checks. Built: the fifth part of the one rule (no field that the model reads is empty in every row of the newest player list) applies to a refresh too.
   Reason: a field renamed on deadline day reaches the deadline copy hours before the next daily file. Without the part, the refresh treats every injured player as fit and overwrites a good safety copy.
3. **The first save is not checked.** The task says "before a refresh". Built as asked. A safety copy from old data is better than none; step 3e cannot fill a gap that has a file.
