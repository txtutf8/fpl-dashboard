# Step 3e.1: One model clock per save, recorded in the meta file

**Result:** each save runs the whole model on one fixed clock and writes it in the meta file, so compare mode can make the same file again, ranges included.

**Status:** Built (1 Dec 2026). Before step 1.8. On the hourly jobs' path (`src/fpl/model/`): the dry run is its main test. No collector or workflow change.
Done after the first real save with `model_clock` passes compare mode on every column (GW14, watch list). Five changes to accept: see the end.

**Depends on:** step 3e (compare mode), step 3d.1 (ranges), step 5c (the dry run). Only their Outputs.

## Why
- Rule 3 of the three spheres: the code and data of a commit can make a saved file again.
- The first real compare (GW13, 1 Dec 2026, Actions run 46719422436) found:
  - `xpts` replays: the largest gap is 0.00000033.
  - The ranges do not: `xpts_sd` differs by up to 0.44, `xpts_p10`, `xpts_p50` and `xpts_p90` by 1 to 2 points, `p_6plus` by up to 0.038.
- Cause: the save does not record the clock the model used.
  - The model reads the clock (`pd.Timestamp.now`) in four places: `teams/model.py`, `rates/model.py`, `minutes/model.py`, `points/engine.py`. One save run reads it at four slightly different times.
  - Compare mode sets the clock to `saved_at`. That is the write time, to the second, and later than the model's run.
  - Time decay turns the small clock gap into input gaps of about 0.0000003. The simulation's random draws follow the inputs, so a small gap changes many draws.
- Proof that it is not machine noise: the same compare on a second machine gives exactly the same gaps.
- Build-now rule 1: no save made before this fix can replay its ranges. That cannot be fixed later.
- This is not a model idea. Each number moves by less than 0.000001 (the clock moves by less than a second). "No change to main before GW18" is kept.

## Three chunks

### 1. One clock (sphere 2)
- The save job fixes one model clock at its start: its `now`, rounded down to the whole second (UTC).
- Every place in the model that reads the clock gets this one value for the whole run. Choose one way and use it everywhere (for example one small shared function that returns the fixed clock when it is set).
- With `--now` (dry runs), the model clock is `--now`. This keeps step 5c's rule: the model's clock is the job's clock.
- The checks (`*/check.py`) and other runs outside a save keep the real clock.

### 2. Record it
- Each projection's meta file gets `model_clock` (ISO time, UTC, to the second).
- The rebuild's meta files (`data/rebuilt/`) get it too: there it is the deadline's clock that the rebuild used.

### 3. Compare with it
- Compare mode uses `model_clock` from the meta when it is there.
- A file without `model_clock` (saved before this step): compare uses `saved_at`, as now. It compares `xpts` (tolerance 0.000001) and the other columns as now.
  The range columns give INFO, not PROBLEM: "saved before step 3e.1: no model clock, ranges cannot be replayed". The exit code is 0 if everything else matches.
- A file with `model_clock`: every column must match. `xpts` within 0.000001, ranges equal, labels equal. Else PROBLEM.

## Done when
- [x] A test: two save runs on the same data with the same model clock write the same CSV (every column) and the same `model_clock`.
      (`test_two_save_runs_with_the_same_model_clock_write_the_same_file`: the real clock ticks during each run, the second run is 10 minutes later. A run 1 second later writes another CSV, so the test sees the clock.)
- [x] A test: each of the four model modules uses the fixed clock during a save (for example: a fixed clock far in the past changes the time decay as expected).
      (`test_each_model_module_reads_the_one_fixed_clock_during_a_save`: every read of the four modules in a save gets the one clock, for two variants.
      `test_each_of_the_four_model_modules_reads_the_fixed_clock`. Time decay: `test_a_fixed_model_clock_sets_the_time_decay`, teams: a clock 120 days later pulls the clubs together; a mid-season clock counts only the matches before it.)
- [x] A scratch save made with this code, then compare mode on it: every column matches.
      (Copy of `data/`, commit `9244802`, GW14, 16,875 rows. Model clock 5 Dec 09:00:07.6 → `09:00:07Z`. Written 45 seconds later: compare OK, every column's largest gap 0.
      Control: the same file with `model_clock` removed, so the clock is `saved_at`: PROBLEM, `xpts` gap 0.0000011.)
- [x] Compare mode on the real GW13 file: `xpts` OK, the ranges INFO ("saved before step 3e.1"), exit code 0.
      (Commit `d014af0` from its meta, clock `saved_at`: largest `xpts` gap 0.00000033, labels equal. Range gaps as found: `xpts_sd` 0.44, `xpts_p10` 1, `xpts_p50` 1, `xpts_p90` 2, `p_6plus` 0.038. 17 seconds.)
- [x] The dry run passes. All tests pass. (The dry run no longer sets the model's clock itself: the save job does. It checks `model_clock` in each meta.)
- [x] `CLAUDE.md` (rule 3 and the projections section), `docs/how-it-works.md`, step 3e's file and the status table are updated. Also: the edge cases (F33–F35), the plan and the watch list.
- [x] After the merge (watch list): the first real save (GW14's window opens Fri 4 Dec, 12:00 Oslo) has `model_clock` in its meta.
      After the GW14 deadline, compare mode on that file passes on every column. Then step 3e is done.
      (Done 5 Dec 2026. The final GW14 save: `model_clock` 2026-12-05T10:38:04Z, `saved_at` 10:38:15Z, deadline 11:00Z.
      Actions › Rebuild projections, compare, GW14, main, run 47513989449: OK, every column matches, no INFO line.)

## Edge cases (group F of `docs/edge-cases.md`; add these)
- A save run that starts just before a whole second: the clock is rounded down, so it is never later than the run.
- A save run that crosses the deadline: the deadline guard still uses the job's real clock at write time (as now), not the model clock.
- Two variants in one save run: both use the same model clock.

## What was built (1 Dec 2026)
- `src/fpl/model/clock.py`: `now()` (the fixed clock during a save, else the real clock), `fixed(when)` (rounds down to the whole second, UTC), `text()` (the meta's format).
  The four `_as_of` helpers call `clock.now()` when `as_of` is None. The value is held in a context variable: a fixed clock in one thread never reaches another one (the dashboard runs in threads).
- `save.run` fixes the clock at its start, for the whole run and every variant. The meta adds `model_clock`. The deadline guard and `saved_at` still use the real clock at write time.
- `rebuild.py`: fill fixes the model's clock to the deadline and records it. Compare uses the meta's `model_clock`, else `saved_at`.
- A scan test (`tests/model/test_model_clock.py`): no clock read in `src/fpl/model/`, `src/fpl/load/` or `src/fpl/past/` outside `clock.py`, the checks and a short list (the job's write clock, the rebuild's own clock, `weights.json`'s `made_at`, the past-season fetch).

## Changes to accept (built 1 Dec 2026)
1. **With a model clock, compare mode judges every column with one rule per kind.** Numbers (`xpts` and every other number column): largest gap 0.000001. Ranges: equal. Text (labels, variant): equal.
   This file says "every column must match" and gives the rule for `xpts`, ranges and labels only. The other numbers use the `xpts` limit, because `xpts` is their sum.
   Seen on the scratch save: every gap is 0. On GW13's file (another clock), the chances of playing differ by 0.0000000000000003, so an exact rule for every number would be fragile.
2. **A file without a model clock always gets the INFO line**, also when its ranges happen to be equal. They are not judged, so the report says so every time.
3. **Compare mode uses the commit's own `clock.fixed()`** when the commit has `src/fpl/model/clock.py`. For older commits it sets `pd.Timestamp.now`, as before.
   Reason: a clock read that bypasses the model clock in new code then shows as a gap (PROBLEM), instead of hiding. A test proves it.
4. **Fill mode also fixes the model's clock to the deadline**, not only `as_of`. Then the meta's `model_clock` is true by construction.
   For code from before this step it changes nothing: with `as_of` given, the model never reads the clock.
5. **The dry run (step 5c) no longer sets the model's clock with a test patch.** The save job fixes it itself, from its `now`. The dry run checks that each meta's `model_clock` is the job's clock.
   So the dry run tests the job's own way, as the hourly job and `--now` run it.
