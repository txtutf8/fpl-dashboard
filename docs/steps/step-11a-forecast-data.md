# Step 11a: New data for the Forecast screens

**Result:** two new Outputs: "expected so far" for every player this season, and the 10 runs of every optimizer decision.

**Status:** Built (4 Dec 2026). No screen changes: steps 11c to 11g show the data. Real data: 28.7 s from a cold start; starters' gap +6.1 (193 players); scored so far equals FPL's `total_points` for all 675 players. Dry run 39 to 45 s (main 41 s). Done after the first model-team file with runs (watch list). Eight changes to accept: see "Changes to accept" below.
**On the hourly jobs' path:** yes. The runs change `src/fpl/optimizer/` and the model team's files, which the save job writes. The dry run is the main test.
No change to the collector, the workflows or the push script, so no real run by hand after the merge.

**Depends on:** step 3d (back-test and saved projections), 3d.1 (ranges), 3e (rebuilt files), 4 (the record's rows), 6a and 6b (the optimizer's draws), 6a.1 (the model team's files), 6b.1 (chips). Only their Outputs.

**Decisions it builds** (`docs/design.md`, "Decisions on the open points"): 10 (the runs), and the "Data the screens need" table.

## Why
- Four screens compare points scored with points expected, week by week (the design's "vs model"). Nothing gives "expected so far" today.
- The design draws every decision as 10 runs. Today the optimizer gives only the mean gain and the share ("better in N of 10").

## What it builds
| Chunk | What it does | Why it is necessary |
|---|---|---|
| 1. Expected so far | `src/fpl/record/so_far.py`: per player and per gameweek, the points expected and the points scored this season, and their sum per player | Week, Players, Player and Record show "vs model" |
| 2. Same gameweeks on both sides | A gameweek counts only when it has both a projection and a result. A gameweek with results but no saved or rebuilt file is left out on both sides, and counted | Else "vs model" compares different weeks |
| 3. Starters' average gap | The mean "vs model" of players with 600 or more minutes this season | The screens read a player's gap against it ("regular starters sit about +6") |
| 4. The app's loader | `app/sources.py`: one loader with its key, made in the background (`sources.Background`) | Every later step reads the same result; the page never waits for it |
| 5. The runs | `src/fpl/optimizer/plan.py`: 10 runs for every plan with draws, by decision 10. The chip decision of step 6b.1 too, if it has draws | The call, After this week and Plan draw them |
| 6. Runs in the model team's files | The save job writes the runs next to `share` and `better_in` | Plan's model team view draws them. Old files have none: the page draws the count only |
| 7. A check line | The step 4 check: an INFO line with the count, and PROBLEM when "scored so far" differs from FPL's `total_points` for a player with no gameweek left out | A second source checks the sum |

## Outputs (the contract)
- `src.fpl.record.so_far.tables(data_dir=...)` → a dict:
  - `weeks`: one row per player per gameweek. Columns: `player_id`, `code`, `gameweek`, `expected` (sum of his rows that gameweek), `scored`, `xpts_p10`, `xpts_p90` (empty when the source has no range, or in a double gameweek), `minutes`, `source` ("back-test", "saved" or "rebuilt"), `matches`.
  - `players`: one row per player. Columns: `player_id`, `code`, `gameweeks`, `expected`, `scored`, `vs_model` (scored − expected), `minutes`, `backtest_gameweeks` (how many came from the back-test), `left_out` (gameweeks with results and no projection).
  - `summary`: one row: `first_gameweek`, `last_gameweek`, `live_from` (main's `start_gameweek`), `left_out` (the list of gameweeks), `starters_gap` (the mean `vs_model` of players with 600+ minutes), `starters` (their count).
- Sources by gameweek: the back-test of this season (step 3d, with step 3d.1's ranges) before main's first live gameweek; from it, step 4's live rows (a saved file; else a rebuilt file by rule 5).
- `plan.Candidate.runs`: a tuple of 10 floats, low to high, or `None` with no draws (FPL's numbers team). N of them are above 0, where N = `better_in`.
- Model team file: `runs` next to each saved `share` (a list of 10 numbers, 2 decimals). A file without `runs` still reads.

## Rules
- **The back-test part says so** (risk R4): `source` = "back-test". Every screen labels it ("so-far numbers from the back-test and the saved files").
- **A double gameweek:** the sum of his matches; no range (step 3d.1 has none for a sum).
- **A player who moved clubs in the league:** one player, one row per gameweek (FPL's player ID does not change within a season).
- **A new player:** only his gameweeks with rows. `gameweeks` says how many.
- **Time:** the back-test of this season only (`backtest_season`, this season, from GW1), not the past seasons. The design measured about 40 s.

## Changes to accept (4 Dec 2026)
| # | Change | Why |
|---|---|---|
| 1 | The minutes back-test (step 3b's code) skips a gameweek with no result to test. Same rows out. | It made the history of 26 unplayed gameweeks, then dropped it. The back-test of this season went from 65 s to under 30 s. |
| 2 | The points back-test (step 3d's code) takes `last_gameweek`. Without it, the result is the same as before. | "Expected so far" needs only the gameweeks before `live_from`. The time then stays flat all season. |
| 3 | A player's `left_out` counts only gameweeks with minutes above 0 or points other than 0, and no projection. | 19 player-gameweeks (GW1: 13, GW2: 6) have a match and no back-test row. All have 0 minutes and 0 points: they change neither sum. |
| 4 | The check reads `total_points` from the next gameweek's deadline copy, not the daily file. | The daily file can hold part of a gameweek being played. The deadline copy is saved before its first match. |
| 5 | The middles use the "hazen" quantile rule. | One draw per slice gives that draw; two give the point halfway. A middle stays on its side of 0. |
| 6 | A run above 0 saves as 0.01 at least; −0.0 saves as 0.0. | With 2 decimals, +0.004 would save as 0 and the file would lose one count. |
| 7 | The check reuses step 4's rows, so its back-test ranges can differ from `so_far.tables()` alone by 1 point. | Step 3d.1 simulates per batch of rows. Means, sums and counts are the same. The check runs no second back-test. |
| 8 | One old test changed: the model team file's key set has `runs`. | The new field. |
- "Hold every week" has ten runs at 0: a gain of 0 in every draw, so 0 of 10.
- The starters' gap on real data is +6.1 (193 players); the design saw +5.9.

## Done when
- [x] `so_far.tables()` gives the three tables with the columns above, from step 3d's and step 4's Outputs only.
- [x] Both sides cover the same gameweeks; a gameweek left out is in `summary.left_out`. A test with a missing file proves it.
- [x] On real data: `scored` equals FPL's `total_points` for every player with no gameweek left out, or the pull request lists each difference with its cause.
- [x] The pull request reports `starters_gap` and `starters` on real data (the design saw +5.9 on 4 Dec 2026).
- [x] Time on the build machine: under 60 s for this season, from a cold start. The pull request reports it.
- [x] The app loads it in the background with its own key; no screen shows it yet (11c and later).
- [x] Runs: tests with hand-made draws at the shares 0.0, 0.09, 0.10, 0.69, 0.70, 0.95 and 1.0. Each time exactly N lime runs (above 0), N = `better_in`, the rest at 0 or below, low to high.
- [x] The model team's files from this step hold `runs`; a file of step 6a.1 or 6b still reads and scores.
- [x] The tests pass, the dry run included. The pull request reports the dry run's time (limit 120 s).
- [x] The step 4 check has the new line. `docs/how-it-works.md`, `docs/edge-cases.md` (E45, F40 to F42) and the status table are updated.

## How to check
- `python -m pytest -q` (the dry run included).
- `python -m src.fpl.record.check`: the line "Expected so far: N players, GW1 to GWnn, K gameweeks from the back-test, L left out" (INFO), and no PROBLEM on `total_points`.

## Edge cases (groups D, E and F of `docs/edge-cases.md`)
F40 (a gameweek with results and no projection), F41 (a player who moved clubs), F42 (a new player in the season), E45 (the runs and the margin's count). Add a test for each; set the status.

## What can go wrong, and how it shows
- **The back-test of this season is slow on Streamlit Cloud.** The so-far parts show "loading" longer. The rest of the page works. Measure it after the merge.
- **A wrong sum:** the check's `total_points` line turns PROBLEM.
- **The save job runs longer:** the dry run's time shows it. The runs are a sort of numbers the optimizer already has, so the cost should be small.

## Out of scope
- Any screen. The marks and the words come in 11c to 11g.
- Expected so far for past seasons.
- A saved file of "expected so far": the app makes it from saved data (spheres rule 4: tracking scores, it does not save).

## Risks
R4 (the back-test part is labelled), R7 (a second source checks the sum), R18 (the runs show how sure the advice is). On the job path: R2 (the dry run).

## How to revise
The method inside `so_far.py` and the runs' rule can change, if the Outputs stay. A change of the runs' rule changes `docs/design.md` (decision 10) first.
