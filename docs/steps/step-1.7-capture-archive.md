# Step 1.7: Keep every deadline capture

**Result:** every capture before a deadline is kept in its own folder and never overwritten. The deadline copy that the rest of the system reads is replaced only by a capture that passes the data check. The collector never waits behind the model.

**Status:** Planned (30 Nov 2026). PM decision: data gathering is its own sphere. It gets the data and saves it; everything else works from the saved copy.
It touches the collector and the workflows: the tests (with step 5c's dry run) must pass, and the chat watches one real run by hand after the merge.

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
- [ ] A refresh writes a new capture folder and never overwrites an old one. A test proves it.
- [ ] A capture that fails the sanity rule does not replace the deadline copy, and the run prints PROBLEM. A test with a bad capture (a field emptied, 20% of players gone) proves it.
- [ ] Every reader in the list ignores `captures/`. The step 1, 2, 3d and 4 checks still report "all checks OK" on the real data.
- [ ] The collector has its own run group, and each push step retries. A test of the workflow files proves both.
- [ ] Step 5c's dry run also checks that the refresh at 1 hour before wrote a capture folder.
- [ ] All tests pass. After the merge, one real collector run by hand (the chat watches it).
- [ ] CLAUDE.md's data section, `docs/how-it-works.md` and the status table are updated.

## Edge cases
- Two captures in the same minute: add the seconds to the folder name.
- A capture after the deadline: nothing is written, as today.
- Repo size: a capture is about 0.2 MB. At most about 12 captures per gameweek (the first copy and the runs in the last 3 hours): about 2.5 MB a gameweek.
