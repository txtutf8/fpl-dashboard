# Step C1: Challenger `pen-taker` (penalty takers score more)

**Result:** a challenger variant, `pen-taker`. It raises the projected goals of each club's first available penalty taker by one factor. It runs live next to main, with its own model team.

**Status:** Planned (step file 7 Dec 2026). Build now: live from the first deadline after its merge (the GW15 deadline, Sat 12 Dec 2026 13:30 UTC, if it merges before).
On the hourly jobs' path (`src/fpl/model/points/`, `src/fpl/past/`, `config/variants.json`): the dry run is its main test. The merge starts the live run.

**Depends on:** step 3d (the engine, `Settings`, `config/variants.json`, the back-test and `tune.py`), step 1.6 (the set-piece orders in step 2's `players` table), step 2b (past seasons),
step 3b (FPL's chance of playing), step 4 (the record per variant), step 6a.2 (a model team per challenger), step 4.3 (row B4). Only their Outputs.

**Decided 7 Dec 2026:**
- **Challengers start now, before the bar's verdict.** A challenger does not change main. Each needs 6 live gameweeks; from GW15 it has them by GW20. The bar still judges main alone.
- **The idea comes from step 4.3's row B4:** penalty takers scored 0.173 points a match more than projected from goals (luck 0.18%, the same sign in all 3 past seasons, this season +0.335).
- **The gates below are fixed before the first run.** A rule set after the results are seen can hide a false find.

## Why
- FPL's xG includes penalties, and the data has no penalty goals (step 3c). Step 3c shrinks each player's xG share toward his position's average. So a taker's penalty xG is shrunk with the rest.
- Step 4.3 shows the result: the first takers score more than projected from goals, in every past season and this season.
- One factor is the smallest change that tests the idea. A model of penalties needs data we do not have (penalties taken).

## The one change
- **New setting `penalty_taker_goals`** in `Settings` and in every variant's settings. Main gets 1.0, which changes nothing. `pen-taker` gets the factor from the fit below.
- **Who is a taker:** at the deadline, the first player in his club's `penalties_order` who is not flagged out. Step 4.3's reading: FPL's chance of playing is not 0%, and not empty with status i, s, u or n. Two first takers at one club: both count.
- **What changes:** the goal term of a taker's rows (`pts_goals`, every bucket) × `penalty_taker_goals`. Nothing else changes. The ranges (step 3d.1) follow the new mean as they do today.
- **Past seasons** have one order per season, from the season's end (`players_raw`). Step 2b's past `players` table gets the three order columns. The back-test marks those rows "with hindsight".
- **Main stays the same.** Main's entry in `config/variants.json` gets the new setting with 1.0. This is not a change of main: a test shows that main's projections, model team files and report lines are equal, byte for byte.

## The fit (fixed now)
- The grid: 1.00 to 1.40, in steps of 0.05.
- The fit seasons: the back-test of 2023/24 and 2024/25.
- The choice: the factor with the lowest typical error (RMSE) on the takers' rows. Ties: the smaller factor.
- `python -m src.fpl.model.points.tune` gets one option for this grid. The pull request prints the grid with each error.

## The back-test gate (fixed now)
The test seasons: 2025/26 and this season's back-test (GW1 to GW12). `pen-taker` goes live only if all three are true:
1. The takers' mean miss from goals moves at least half of the way to 0, against main's.
2. The typical error on all rows is not higher than main's (3 decimals).
3. The real points of each gameweek's top 20 projected players are at least main's, over the test seasons.
Else: no live run. The pull request reports the numbers, and `config/variants.json` gets no challenger.

## The live test (fixed now)
- `start_gameweek`: the first gameweek whose deadline comes after the merge. Its model team starts there (step 6a.2).
- After 6 live gameweeks the chat compares `pen-taker` with main on the same players and gameweeks:
  1. The typical error on all rows is lower than main's in at least 4 of the 6 gameweeks. Equal counts as not lower.
  2. The real points of the top 20 projected players, over the 6, are at least main's.
  3. The takers' live mean miss from goals is closer to 0 than main's.
- All three true: the chat proposes to promote it, not before the GW18 results (no change to main before GW18). Else: drop it. The model teams' points are shown, but they do not decide: 6 gameweeks of a team's points are mostly luck.

## Outputs (contract)
- `Settings.penalty_taker_goals` (float, ≥ 1.0). Every variant's settings has it.
- The engine's rows get `penalty_taker` (bool) from the newest player list at `as_of`, with the flag rule above.
- `config/variants.json`: main with `penalty_taker_goals` 1.0; `pen-taker` (role challenger, `start_gameweek` as above, active, all settings written out), only if the back-test gate passes.
- Step 2b's past `players` table: `penalties_order`, `corners_and_indirect_freekicks_order`, `direct_freekicks_order` (one value per season).

## Done when
- [ ] A test: main's projections, model team files and report lines are equal, byte for byte, before and after the change.
- [ ] Tests on hand-made rows: a taker's goal term × the factor; a flagged first taker gives the role to the next; two first takers both count; a non-taker is unchanged.
- [ ] The fit's grid and the back-test gate on real data, in the pull request. The gate passes, or the pull request says it fails and adds no challenger.
- [ ] The dry run passes with `pen-taker` active, and the pull request gives its time (limit 120 s).
- [ ] `docs/how-it-works.md`, the status table and `CLAUDE.md` are updated. All tests pass (`-n auto --dist loadfile`).

## How to check
- `python -m src.fpl.model.points.check`: the variants line lists `pen-taker` as active with its start gameweek.
- After the first live deadline: `data/projections/pen-taker/gwNN.csv.gz` and `data/model_team/model-pen-taker/gwNN.json` exist, saved before the deadline.

## What can go wrong, and how it shows
- **Hindsight.** The past orders come from the season's end, so the back-test knows the taker. The live test uses the order at the deadline. The live test decides.
- **A taker change.** FPL updates the order a day or more after a change. The live rows show the order at the deadline.
- **The dry run grows.** About 20 s per challenger. The pull request gives the time.
- **Overlap.** A taker is often in the top end (row K1). The factor can raise the top end's projections too. The gate's top-20 rule watches it.

## Risks
- R4: the back-test is in-sample for main's settings; the fit seasons and the test seasons are apart. R5: the top-20 rules. R8: main does not change. R22: one change, gates fixed before the run.

## Out of scope
- Penalty goals as their own model part (needs penalties taken). Corners and free kicks (B5: not shown in step 4.3). Penalties missed and saved.
