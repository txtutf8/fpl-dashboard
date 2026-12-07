# Step C2: Challenger `bonus-returns` (bonus follows the match's chances)

**Result:** a challenger variant, `bonus-returns`. Its expected bonus follows the player's chances of a goal, an assist or a clean sheet in each match, not only his bonus per 90 minutes. It runs live next to main, with its own model team.

**Status:** Planned (step file 7 Dec 2026). Build after step C1: live from the first deadline after its merge (the GW15 deadline, Sat 12 Dec 2026 13:30 UTC, if it merges before).
On the hourly jobs' path (`src/fpl/model/points/`, `config/variants.json`): the dry run is its main test. The merge starts the live run.

**Depends on:** step 3d (the engine, `Settings`, `config/variants.json`, the back-test and `tune.py`), step 3d.1 (the bonus table, `bonus.json`, and `ranges.py`), step 4 (the record per variant),
step 6a.2 (a model team per challenger), step 4.3 (row D1), step C1 (the new-setting pattern: main gets the neutral value). Only their Outputs.

**Decided 7 Dec 2026:**
- **Challengers start now, before the bar's verdict** (as step C1).
- **The idea comes from step 4.3's row D1:** players in the top 10% of the model's chance of a goal, an assist or a clean sheet got 0.052 bonus points a match more than projected (luck under 0.01%, the same sign in all 3 past seasons, this season +0.042). Driver D1 in `docs/drivers.md`: the engine's bonus is per 90 minutes, not tied to the match.
- **The gates below are fixed before the first run.**

## Why
- FPL's bonus system rewards goals, assists and clean sheets most. Past seasons: a forward's goal brought bonus in 69% of matches (step 3d.1, `bonus.json`).
- Today the engine's mean bonus is bonus_90 × minutes ÷ 90. It is the same in an easy match and a hard one. The ranges (step 3d.1) tie bonus to the draw's returns, but they keep the engine's mean.
- So the mean is too flat: too low in a good match, too high in a bad one. Step 4.3 measured the first half.

## The one change
- **New setting `bonus_from_returns`** (a weight w from 0 to 1) in `Settings` and in every variant's settings. Main gets 0, which changes nothing.
- **Expected bonus** in each bucket = (1 − w) × today's term (bonus_90 × minutes ÷ 90 × the bucket's factor) + w × the table's term.
- **The table's term:** the bonus table's expected bonus for his position, summed over the 9 cells (goals 0, 1, 2+ × other returns 0, 1, 2+).
  Each cell's chance comes from his row: goals Poisson on the bucket's expected goals; other returns = assists (Poisson on the bucket's expected assists) plus, for GK and DEF at 60+ minutes, the bucket's clean-sheet chance. Goals and other returns are drawn apart.
  Each cell's expected bonus = the table's chance of any bonus × (1 × p1 + 2 × p2 + 3 × p3).
- **The ranges** keep their rule: the draws' mean equals the engine's expected bonus. So they follow the new mean.
- **Main stays the same.** Main's entry in `config/variants.json` gets the new setting with 0. A test shows that main's projections, model team files and report lines are equal, byte for byte.

## The fit (fixed now)
- The grid: w = 0.25, 0.5, 0.75 and 1.0.
- The fit seasons: the back-test of 2023/24 and 2024/25.
- The choice: the weight with the lowest typical error (RMSE) on all rows (bonus touches every row). Ties: the smaller weight.
- `python -m src.fpl.model.points.tune` gets one option for this grid. The pull request prints the grid with each error, and main's (w = 0).

## The back-test gate (fixed now)
The test seasons: 2025/26 and this season's back-test (GW1 to GW12). `bonus-returns` goes live only if all three are true:
1. Step 4.3's D1 group (the top 10% by the chance of returns): its mean miss from bonus moves at least half of the way to 0, against main's.
2. The typical error on all rows is not higher than main's (3 decimals).
3. The real points of each gameweek's top 20 projected players are at least main's, over the test seasons.
Else: no live run. The pull request reports the numbers, and `config/variants.json` gets no challenger.

Note (R4): `bonus.json` was made from 2022/23 to 2025/26, so the table has seen the test season 2025/26. The pull request says so. The live test is clean.

## The live test (fixed now)
- `start_gameweek`: the first gameweek whose deadline comes after the merge. Its model team starts there (step 6a.2).
- After 6 live gameweeks the chat compares `bonus-returns` with main on the same players and gameweeks:
  1. The typical error on all rows is lower than main's in at least 4 of the 6 gameweeks. Equal counts as not lower.
  2. The real points of the top 20 projected players, over the 6, are at least main's.
  3. The D1 group's live mean miss from bonus is closer to 0 than main's.
- All three true: the chat proposes to promote it, not before the GW18 results. Else: drop it. The model teams' points are shown, but they do not decide.

## Outputs (contract)
- `Settings.bonus_from_returns` (float, 0 to 1). Every variant's settings has it.
- `config/variants.json`: main with `bonus_from_returns` 0; `bonus-returns` (role challenger, `start_gameweek` as above, active, all settings written out, `penalty_taker_goals` 1.0), only if the back-test gate passes.

## Done when
- [ ] A test: main's projections, model team files and report lines are equal, byte for byte, before and after the change. Also with `pen-taker` active, if step C1 is merged.
- [ ] Tests on hand-made rows: w = 0 gives today's bonus; w = 1 gives the table's term; a hand-worked row (a forward with known chances) gives the expected number; GK and DEF count the clean sheet, MID and FWD do not.
- [ ] The fit's grid and the back-test gate on real data, in the pull request. The gate passes, or the pull request says it fails and adds no challenger.
- [ ] The dry run passes with every active challenger, and the pull request gives its time (limit 120 s).
- [ ] `docs/how-it-works.md`, the status table and `CLAUDE.md` are updated. All tests pass (`-n auto --dist loadfile`).

## How to check
- `python -m src.fpl.model.points.check`: the variants line lists `bonus-returns` as active with its start gameweek.
- After the first live deadline: `data/projections/bonus-returns/gwNN.csv.gz` and `data/model_team/model-bonus-returns/gwNN.json` exist, saved before the deadline.

## What can go wrong, and how it shows
- **A player's own bonus habit.** Some players earn bonus with no return (passes, tackles). At w = 1 the table gives every player his position's average for that. The blend keeps part of his own rate; the fit chooses how much.
- **Goals and clean sheets drawn apart.** A team that scores tends to concede less, so the two are not quite apart. The error is small next to the change.
- **The dry run grows.** About 20 s per challenger. With C1 and C2 active, about 75 s.

## Risks
- R4: `bonus.json` has seen 2025/26; the fit seasons and the test seasons are apart otherwise. R5: the top-20 rules. R8: main does not change. R22: one change, gates fixed before the run.

## Out of scope
- A new bonus table (`tune.py --bonus` stays as it is). FPL's bonus point system (BPS) itself. Bonus in the ranges beyond their present rule.
