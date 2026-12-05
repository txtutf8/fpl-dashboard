# Step 5c: The dry run in the tests

**Result:** every pull request runs the collector and the save job on a copy of the real data, with the clock inside a deadline window. A green test run then means the change is safe to merge at any time, also just before a deadline.

**Status:** Built (30 Nov 2026). Planned the same day: building must never stop for a deadline. This season is for building and testing for 2027/28, so a breakage is a lesson, not a loss.
The dry run passes on the real data: 23 seconds on GitHub (#39, run 46500839134), 31 seconds local. Every "Done when" line is met.
Three changes to accept: see the end. It touches no file on the job path: merge at any time.

**Depends on:** step 1 (`collector.run`), step 3d and step 5b (`save.run`, the gate, the sanity rule), step 3e (`--now`, `--data-dir`). Only their Outputs.

## Why
- Today the chat runs the merge check's dry run by hand before a job change goes in near a deadline (CLAUDE.md, "Merge check"). It is slow, and it depends on someone remembering it.
- Step 3e's rebuild means a missed save is never a lost gameweek. The remaining risk is a change that breaks the jobs. A dry run on every pull request catches that before the merge.
- Build now or later: rule 2 (cheap, one rule for every change).

## Three chunks

### 1. The dry-run test
A new test, `tests/test_dry_run.py`. It runs with the normal tests (no network).
1. Copy `data/` to a temporary folder. Never touch the real `data/`.
2. Find the next deadline in the copy (step 2's gameweeks table). If none is left this season, use the last one and say so.
3. **Collector:** run `collector.run(now=deadline − 2 h, data_dir=copy)` with FPL's answers replayed from the newest deadline copy in the folder (bootstrap and fixtures), and no other network call. It must write a deadline copy for that gameweek, with `code_version`.
4. **Save job, first save:** remove that gameweek's file from the copy's `projections/<variant>/`. Run `save.run(now=deadline − 2 h, data_dir=copy)`. Each active variant must save a file that passes the step 3d contract (rows, players, columns, ranges, labels).
5. **Save job, refresh:** run it again at `deadline − 1 h`, after the collector step at that time. The refresh must pass the sanity rule (step 5b) and write the file.
6. **The guard:** run it once at `deadline + 1 min`. It must write nothing.
Print one line per part with the times used. Time limit: 2 minutes in CI.

### 2. Proof that it catches a break
A second test breaks the model on purpose (monkeypatch one engine function to raise, and one to return an empty table). The dry run must fail with a clear message each time.

### 3. The rule
- Change CLAUDE.md's "Merge check": a change merges when the tests pass, the dry run included. No hand dry run is needed. A change to the collector or the workflows also gets one real run by hand after the merge, watched by the chat.
- Change the pull request template's merge-check line to match.
- `docs/risks.md` is the risk review's file: say in the pull request's Risks section which line should change. Do not edit it.

## Outputs (contract)
- `tests/test_dry_run.py`: `dry_run(work, source=data/, today=now, variants_file=None)` returns a report (lines, seconds, FPL requests, blocked calls, gameweek), or raises `DryRunFailed`.
  The message names the part, the clock (and its distance to the deadline) and the reason.
- `JOB_FOLDERS` (copied) and `NOT_COPIED` (with a reason): every folder of `data/` is on one list.
- No new code on the job path. No new files in `data/`. The real `data/` is never written.

## Done when
- [x] The dry-run test passes on the real data in CI, in under 2 minutes, and never writes to the real `data/`.
  GitHub (#39, run 46500839134, the pull request's merge commit): 23 seconds for GW13; all 768 tests pass in 3 min 4 s. Local, with the job packages: 31 seconds.
  The test checks that the real `data/` is unchanged (size and change time of every file).
- [x] The two break tests fail as expected (proved by the test itself). A raising points engine and an empty table: each stops part 4 with the clock and the reason.
- [x] The test makes no network call (a test proves it). A guard blocks name lookups and connections and records each try; a test shows that it blocks a real request.
  The dry run ends with 0 blocked calls, and FPL's replayed answer saw only `bootstrap-static` and `fixtures`.
- [x] CLAUDE.md, the template, `docs/how-it-works.md` and the status table are updated.

## Results (30 Nov 2026)
- Real data, next deadline GW13 (Tue 1 Dec 18:30 UTC): first save at 16:30 (17,550 rows, 675 players), refresh at 17:30, guard at 18:31. 31 seconds.
- Robust over time: the same data with the clock after GW13 (target GW14, 16,875 rows): pass, 30 seconds. After the last deadline (target GW38, INFO): pass, 10 seconds.
- Double gameweek (scratch copy, one GW15 match moved into GW14): 58 players with 2 rows in GW14. The contract holds.
- A break that the save job does not see (scratch: the engine drops one player): the save job writes the file; the dry run fails on "one row per match".
- All tests: 768 pass (754 before, 14 new) in 4 min 7 s, local, Python 3.12 with the job packages. The dry-run file adds about 46 seconds.

## Edge cases
- No deadline left in the season: the test uses the last one and prints INFO. Tested (the target rule; the real data with the clock in June 2027).
- A double gameweek: the save must still pass the contract. The contract check counts one row per match of the player's club in FPL's fixtures. Tested with a double and a blank; scratch run above.
- The real data grows each week: keep the copy fast (copy only the folders the jobs read). The copy is 8.2 MB today. A test makes each new folder of `data/` choose a list.
- The newest deadline copy can be days old (after a deadline, before the next window): only the gameweek flags follow the clock. Edge case F22.
- A finished gameweek without a results file: the collector asks for it, and the dry run stops with a clear message (no saved answer).
- The tests run in the last 2 hours before a deadline (found 5 Dec 2026, edge case F52): the real price file of the dry run's hour already exists, so the collector writes none.
  Fixed: the copy leaves out the price files from the hour of deadline − 2 h on. Test: `test_the_copy_leaves_out_the_price_files_of_the_dry_runs_own_hours`.

## Changes to accept
1. **FPL's gameweek flags follow the dry run's clock.** The step says "replayed from the newest deadline copy". Built: the saved answer, with `is_previous`, `is_current` and `is_next` set for the clock.
   Reason: after a deadline the newest copy still names the passed gameweek as next. The collector would then save nothing, and the test would fail with no break.
2. **The model's clock is the job's clock too** (`pd.Timestamp.now`, as in step 3e's compare mode). The step sets only the jobs' clock.
   Reason: the model picks its gameweek from its own "now", and team ratings decay with time. After the last deadline the model would find no gameweek.
3. **The guard runs both jobs and checks the gameweek's frozen files.** The step says "run it (the save job) once at deadline + 1 min. It must write nothing."
   Built: the collector runs too, and the check is that the gameweek's deadline copy and projection files do not change.
   Reason: the collector writes frozen files too. Other writes are allowed: a daily file, or the next gameweek's safety copy when its deadline is less than 24 hours away.
