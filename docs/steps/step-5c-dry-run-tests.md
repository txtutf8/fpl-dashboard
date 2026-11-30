# Step 5c: The dry run in the tests

**Result:** every pull request runs the collector and the save job on a copy of the real data, with the clock inside a deadline window. A green test run then means the change is safe to merge at any time, also just before a deadline.

**Status:** Planned (30 Nov 2026). PM decision: building must never stop for a deadline. This season is for building and testing for 2027/28, so a breakage is a lesson, not a loss.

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

## Done when
- [ ] The dry-run test passes on the real data in CI, in under 2 minutes, and never writes to the real `data/`.
- [ ] The two break tests fail as expected (proved by the test itself).
- [ ] The test makes no network call (a test proves it).
- [ ] CLAUDE.md, the template, `docs/how-it-works.md` and the status table are updated.

## Edge cases
- No deadline left in the season: the test uses the last one and prints INFO.
- A double gameweek: the save must still pass the contract.
- The real data grows each week: keep the copy fast (copy only the folders the jobs read).
