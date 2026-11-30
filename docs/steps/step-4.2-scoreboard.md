# Step 4.2: The live scoreboard

**Result:** each scored gameweek gets four measures (ranges, error by outcome band, top-end picks, captain) and, once the bar is written, a pass or fail against the bar.

**Status:** Planned (30 Nov 2026). Next build (`docs/plan.md`, number 4). Build in the GW13 window; merge after the GW13 deadline (Tue 1 Dec 18:30 UTC), before the GW13 results.

**Depends on:** steps 3d.1 (ranges and labels in the saved files) and 4 (the Track record). Risk items R4 and R5 (`docs/risks.md`).

## Why
- GW13 is the first test on data the model has not seen (R4). The back-test chose many settings, so its numbers are partly in-sample.
- FPL is decided by about 30 players and the captain (R5). The typical error is mostly the many players who score 0–2.
- Step 4 already has pick quality: the real points of our top 5, 10 and 20 against FPL's and the season-average rule's. It lacks a ceiling (the real best top 20) and the captain.
- Step 3d.1 saves a range and a label for each projection. Nothing scores them yet.
- An error by outcome band (0 points, 1–2, 3–4, 5+) compares us with OpenFPL in its own terms (`docs/literature.md`, finding 12).

## The four measures
| # | Measure | Per gameweek | Compared with |
|---|---|---|---|
| 1 | Ranges | Share of real points inside p10–p90, by position and label. Typical error of low against high labels at the same projected points (step 3d.1's rule). | The file's own expected share (about 93%) |
| 2 | Outcome bands | Typical error (RMSE) for players who scored 0, 1–2, 3–4 and 5+ points. | FPL's projection, the season-average rule |
| 3 | Top-end picks | Real points of our top 20 (by projected points for the gameweek). Also as a share of the real best top 20 of that gameweek. | FPL's top 20, the season-average top 20, the real best top 20 |
| 4 | Captain | Real points × 2 of our number 1. | FPL's number 1, the season-average number 1, the gameweek's best player |

Rules:
- One pool per gameweek: the players with a saved projection and a real result. All rankings use the same pool (step 4's rule for FPL's number).
- Double gameweeks: a player's points for the whole gameweek, as FPL scores them.
- Captain: real points × 2. A captain who does not play scores 0 here (no vice-captain: the optimizer, step 6, adds it).
- Files saved before step 3d.1 have no ranges: measure 1 skips them. GW13 is the first file with ranges.
- Back-test numbers that chose a setting are marked "in-sample" in the check and on the dashboard (R4, Coder action).

## The bar (R4)
- The PM writes the bar for GW13–GW18 before the GW13 results (`docs/plan.md`, number 3). This step reads it from `config/bar.json` and shows pass or fail per gameweek and in total.
- Until the file exists, the check prints INFO "no bar yet" and the dashboard shows the measures without pass or fail.

## Outputs (contract)
New tables in step 4 (`src.fpl.record`), for the live record and the back-test, per variant:
- `ranges_live`: season, gameweek, variant, position, label, rows, real share inside, expected share.
- `outcome_bands`: season, gameweek, variant, band, rows, rmse, rmse_fpl, rmse_season_average.
- `top_end`: season, gameweek, variant, ours_top20, fpl_top20, average_top20, best_top20, ours_share_of_best.
- `captain`: season, gameweek, variant, ours (player and points × 2), fpl, average, best.
- `bar_status`: season, gameweek, variant, each rule of the bar, pass or fail; and a total row.

## Package
- `src/fpl/record/`: the new tables and check rules. `app/`: one "Scoreboard" card at the top of the Track record tab (live record first, back-test below it, marked "in-sample").
- `config/bar.json`: written from the PM's decision (not by this step's code).
- Tests with hand-made gameweeks: a known top 20, a known captain, a known range.

## Done when
- [ ] The five tables exist for the back-test (marked in-sample) and for the live record. Tests prove each rule with hand-made gameweeks.
- [ ] The back-test numbers of measure 3 match step 4's existing top-20 numbers for the same pool.
- [ ] The dashboard shows the scoreboard card. With no scored live gameweek it says so.
- [ ] With `config/bar.json` present, the check prints pass or fail per gameweek. Without it: INFO.
- [ ] All tests pass. `python -m src.fpl.record.check` reports "all checks OK".
- [ ] After the GW13 results: the live scoreboard has GW13 (watch list).

## Edge cases
Read group D (scoring and the Track record) in `docs/edge-cases.md`.
- Two players tie for number 1: take the lower player ID, as step 4 sorts.
- A blank gameweek for our number 1's club cannot happen: the pool holds only players with a match in that gameweek.

## Out of scope
- No change to main's projections. No optimizer: the captain here is simply our number 1.
- The pass/fail bar itself is a PM decision, not this step's.
