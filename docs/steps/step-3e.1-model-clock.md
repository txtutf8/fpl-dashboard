# Step 3e.1: One model clock per save, recorded in the meta file

**Result:** each save runs the whole model on one fixed clock and writes it in the meta file, so compare mode can make the same file again, ranges included.

**Status:** Planned (1 Dec 2026). Before step 1.8. On the hourly jobs' path (`src/fpl/model/`): the dry run is its main test. No collector or workflow change.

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
- [ ] A test: two save runs on the same data with the same model clock write the same CSV (every column) and the same `model_clock`.
- [ ] A test: each of the four model modules uses the fixed clock during a save (for example: a fixed clock far in the past changes the time decay as expected).
- [ ] A scratch save made with this code, then compare mode on it: every column matches.
- [ ] Compare mode on the real GW13 file: `xpts` OK, the ranges INFO ("saved before step 3e.1"), exit code 0.
- [ ] The dry run passes. All tests pass.
- [ ] `CLAUDE.md` (rule 3 and the projections section), `docs/how-it-works.md`, step 3e's file and the status table are updated.
- [ ] After the merge (watch list): the first real save (GW14's window opens Fri 4 Dec, 12:00 Oslo) has `model_clock` in its meta.
      After the GW14 deadline, compare mode on that file passes on every column. Then step 3e is done.

## Edge cases (group F of `docs/edge-cases.md`; add these)
- A save run that starts just before a whole second: the clock is rounded down, so it is never later than the run.
- A save run that crosses the deadline: the deadline guard still uses the job's real clock at write time (as now), not the model clock.
- Two variants in one save run: both use the same model clock.
