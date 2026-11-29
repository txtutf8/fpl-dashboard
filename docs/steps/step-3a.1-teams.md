# Step 3a.1: Clean sheets and season start

**Result:** Better clean-sheet chances, and team ratings from GW1 of a new season.

**Status:** Planned, after step 2b.

**Depends on:** steps 2, 2b and 3a.

## Why
The review of step 3a (29 Nov 2026) found two gaps:
1. **Clean sheets are too low.** Over 140 club-matches (GW5 to GW11), the model predicted 24% clean sheets. The real rate was 29%.
   - Cause: the model uses a plain Poisson curve for goals. Real goal counts vary more from match to match. So 0 goals happens more often.
   - A test with a wider curve (gamma-Poisson) gave 28% and a lower error (Brier 0.205 against 0.208).
     But the spread was chosen on the same 140 matches. Past seasons must set it.
2. **No season start.** Before GW1, the model has no data and stops with an error. With little data, the ratings are close to average.

## Inputs
- Step 2: this season's tables.
- Step 2b: past seasons' tables.
  - 2022/23 has no xG before GW16: the column is empty there. Step 3a sums the xG of a club's players, and an empty sum gives 0.
    So leave out 2022/23 GW1 to GW15, or use goals there.

## Outputs (contract)
No change. `team_ratings` and `match_predictions` keep the same columns. Steps 3d, 4 and 5 see no difference.

## Method
- **Goals curve:** gamma-Poisson. Chance of 0 goals = (1 + expected goals ÷ k) ^ (−k).
  Estimate k from past seasons, with predictions made before each match (no look-ahead).
- **Start ratings:** last season's final ratings, moved part of the way to average.
  Promoted clubs start at the average rating of last season's relegated clubs.
  Choose "part of the way" with back-tests on past seasons.
- **Weight of the start ratings:** the start ratings replace the "6 matches of average play".
  Choose their weight with back-tests on past seasons.

## Done when
- [ ] Back-test on the past seasons (whole seasons) and on this season.
- [ ] Clean sheets: the average predicted rate is within 2 percentage points of the real rate.
- [ ] Clean sheets: the log loss is lower than with the plain Poisson curve.
- [ ] Goals: the error is lower than step 3a's error, also in GW1 to GW10 of each season.
- [ ] GW1: the model gives predictions before the first match of a season. No error.
- [ ] All tests pass. The check reports "all checks OK".

## How to check
`python -m src.fpl.model.teams.check`. It adds: the back-test on past seasons, k, and the start-rating settings.

## Out of scope
Market prices (step 8). Other competitions (step 9).

## How to revise
You can change k or the start method. Later steps see no difference.
