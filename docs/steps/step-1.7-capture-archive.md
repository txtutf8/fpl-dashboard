# Step 1.7: Keep every deadline capture

**Result:** every capture before a deadline is kept in its own folder and never overwritten. The deadline copy that the rest of the system reads is replaced only by a capture that passes the data check. The collector never waits behind the model.

**Status:** Built (30 Nov 2026). PM decision: data gathering is its own sphere. It gets the data and saves it; everything else works from the saved copy.
It touches the collector and the workflows: the tests (with step 5c's dry run) must pass, and the chat watches one real run by hand after the merge.
All tests pass (811 here; on GitHub one is skipped: no YAML package). The dry run writes and checks a capture at 2 hours and 1 hour before GW13's deadline. A scratch run with FPL's real answer: see "Results".
Five changes to accept: see the end.

**Depends on:** step 1 (the collector and its check), step 5b (`src/fpl/sanity.py`), step 5c (the dry run). Only their Outputs.

## Why
- Captures run at 3 hours, 1 hour and 15 minutes before each deadline (project instructions, 30 Nov 2026).
- Today each capture overwrites `data/deadlines/gwNN/`. A bad last capture (a half answer from FPL, a renamed field) replaces a good earlier one and is frozen at the deadline.
- The collector and the projection job share one run queue (`collect-data`). So a capture can wait behind a projection run.
- Build now or later: rule 1 (a capture that is overwritten is lost for good).

## Three chunks

### 1. The capture archive
- Each collector run that saves or refreshes a deadline copy also writes the capture to `data/deadlines/gwNN/captures/<YYYY-MM-DDTHHMMZ>/`: `bootstrap.json.gz`, `fixtures.json.gz` and `meta.json` (save time, `code_version`, and the result of the data check).
- A capture folder is never overwritten or deleted. Frozen after the deadline, like the deadline copy.
- Files saved before this step stay as they are (GW13 has no archive).

### 2. Only a good capture replaces the deadline copy
- The deadline copy (`data/deadlines/gwNN/bootstrap.json.gz`, `fixtures.json.gz`, `meta.json`) keeps its place and its form. Every reader of it stays unchanged.
- Before a refresh replaces it, the capture must pass the sanity rule of step 5b (`src/fpl/sanity.py`, standard library only, so the collector can use it).
- A capture that fails: it stays in the archive only, the deadline copy stays as it was, and the run prints PROBLEM. The first copy of a gameweek is saved as today, with no check (a copy from older data is better than none).
- The deadline copy's `meta.json` names the capture it came from.

### 3. The collector never waits for the model
- Give the collector its own concurrency group (`collect`). The save job and the rebuild job keep `collect-data`. All keep `queue: max`.
- The jobs touch different files, but they push to the same branch. Each push step tries again after `git pull --rebase` (3 times, a short wait between), so a push race never loses a run's files.
- The save job still starts after each collector run (`workflow_run`), as today.

## Readers to check
These read `data/deadlines/` today. Each must ignore the `captures/` folders, and a test must prove it:
the collector and its check, `src/fpl/load/loader.py`, `src/fpl/past/`, the model's back-tests and checks, `src/fpl/model/points/rebuild.py`, `src/fpl/record/`, `app/freshness.py` and the step 5c dry run.

## Done when
- [x] A refresh writes a new capture folder and never overwrites an old one. A test proves it (`tests/collect/test_collect_captures.py`: three runs, the older captures' SHA-256 unchanged; two in one minute).
- [x] A capture that fails the sanity rule does not replace the deadline copy, and the run prints PROBLEM. Tests: a field emptied, 20% of players gone, both together, a club missing, no players.
- [x] Every reader in the list ignores `captures/` (`tests/test_capture_readers.py`: a scan finds every file that opens the folder; each gives the same answer with captures of newer, different data).
      The step 1, 2, 3d and 4 checks report "all checks OK" on the real data with three captures (scratch run, see "Results").
- [x] The collector has its own run group, and each push step retries. `tests/test_workflows.py` proves both, and runs the push script against a real race in local git repos.
- [x] Step 5c's dry run also checks that the refresh at 1 hour before wrote a capture folder (and the save at 2 hours before), and that the deadline copy equals it. The guard after the deadline covers the captures.
- [ ] All tests pass (811, done). After the merge, one real collector run by hand (the chat watches it).
- [x] CLAUDE.md's data section, `docs/how-it-works.md` and the status table are updated.

## Outputs (contract)
- `data/deadlines/gwNN/captures/<YYYY-MM-DDTHHMMZ>/`: `bootstrap.json.gz`, `fixtures.json.gz` (FPL's full answers, the save time in the gzip header) and `meta.json`:
  `gameweek`, `deadline_time`, `saved_at`, `code_version`, `check` (`result`: "not checked", "pass" or "fail"; `problems`, `notes`, `players`, `against`; or `reason` for "not checked"), `deadline_copy` (true when it became the copy).
  The name holds the minute. A second capture in the same minute adds the seconds (`...T090030Z`), a third in the same second `-2`. Names do not sort in time order: sort by `saved_at`.
- The deadline copy: the same three files and keys as before, plus `capture` in `meta.json` (the capture it came from; its files are that capture's files, byte for byte). Copies saved before this step have no `capture`.
- `src.fpl.collect.collector`: `CAPTURES`, `COPY_FILES`, `capture_check(bootstrap, gw_dir)`, `save_capture(...)`, `new_capture_dir(gw_dir, now)`. The run's report adds "deadline capture GWnn <name> (...)" and, on a fail, a "PROBLEM: ..." line. The exit code stays 0.
- Step 1 check: new lines "Deadline captures: ...". `run_checks` takes `now` (for the deadline test of a failed capture).
- `.github/scripts/push.sh "<message>" <path>...`: commit the paths and push, with up to 3 tries. Every data job uses it.

## Results (30 Nov 2026)
- Dry run (real data, GW13): the refresh at 16:30 (deadline − 2 h) and at 17:30 (− 1 h) each wrote a capture that passed (675 players against 675) and became the deadline copy. The guard at 18:31 found GW13's 11 frozen files unchanged and no new capture. 31 seconds.
- Dry run with the clock after GW13 (target GW14): the first copy at 09:00 (not checked), the refresh at 10:00 (passed). The guard: 11 files unchanged, none added. 33 seconds.
- Scratch run with FPL's real answer (a worktree of this branch, `python -m src.fpl.collect --now 2026-12-01T17:00Z`): capture 17:00 passed against the copy of 30 Nov 18:50 (from before this step) and replaced it.
  The same answer with 20% of players removed and the chance of playing emptied, at 17:30: PROBLEM (fell 20.0%, 17 of 20 clubs, field empty in every row). The deadline copy stayed (same SHA-256). The step 1 check: PROBLEM.
  The real answer again at 17:45: passed, replaced the copy. The step 1 check: OK, and INFO for the failed 17:30 capture.
  On that data (three captures): the step 1 and step 2 checks report "all checks OK". Steps 3d and 4: see the pull request.

## Edge cases
- Two captures in the same minute: add the seconds to the folder name. Built and tested (a third in the same second gets `-2`).
- A capture after the deadline: nothing is written, as today. Tested (the collector tests and the dry run's guard).
- Repo size: a capture is about 0.2 MB. At most about 12 captures per gameweek (the first copy and the runs in the last 3 hours): about 2.5 MB a gameweek.
- New in `docs/edge-cases.md`: F23 to F27.
- Found on the first push (F27): the four push calls were one-line values with "data: …" inside. YAML refuses that, so GitHub refused all four data workflows, with no alert.
  The text tests of the workflow files did not see it. Fixed (block style), and a new test checks every workflow file for it.

## Changes to accept
1. **A failed capture keeps the exit code at 0.** The step says "the run prints PROBLEM". Built: the collector prints the PROBLEM line, and the step 1 check (the last step of the run) turns the run red.
   Reason: a red "Collect data" step would skip the push, so the failed capture would be lost (the step says it stays in the archive). It would also stop the save job (the gate), with no gain: the deadline copy did not change.
2. **The step 1 check reports the captures.** New lines: PROBLEM when the newest capture of a coming deadline failed, or a deadline copy differs from the capture it names; INFO for a failed capture after its deadline.
   Reason: the PROBLEM must make the run red (change 1). After the deadline nothing can be done, so the line is INFO: a red check for days would teach people to ignore red.
3. **The deadline copy's files are copied from the capture, byte for byte.** The step says the copy "keeps its place and its form". Built: same files, same gzip header time, same meta keys plus `capture`.
   Reason: one SHA-256 test then proves which capture the copy is. The step 1 check uses it.
4. **The data check compares with the deadline copy, not with the newest capture.** A failed capture never becomes the base of the next check.
   Reason: the copy is what the rest of the system reads. A half answer must not lower the bar for the next one.
5. **One push script for all four data jobs, also the past-seasons job.** The step says "each push step". Built: `.github/scripts/push.sh`, 3 tries, each a `git pull --rebase` and a push, waits 5 s and 10 s.
   Reason: one rule, one test against a real race. It adds `.github/scripts/` to the job path (CLAUDE.md and the pull request template name it now).
