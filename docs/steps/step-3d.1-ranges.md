# Step 3d.1: A range and a confidence label for every projection

**Result:** Each projected match gets a range (10th to 90th percentile), a spread, a chance of 6+ points and a confidence label with its reason.
The expected points (`xpts`) do not change.

**Status:** Planned (30 Nov 2026). Next build. Cheap, and the later steps need it.

**Depends on:** steps 3a, 3b, 3b.2, 3c and 3d.

## Why (30 Nov 2026: "design for being wrong")
- No model is perfect. Two kinds of doubt exist:
  1. **Luck:** even a perfect model knows only the average. One player-match scores 1 or 13 points.
  2. **Model doubt:** some projections stand on little data: new signings, rotation players, players back from an absence.
- The optimizer (step 6) needs the ranges for "better in 7 of 10 simulations", the hit rule and the risk mode.
- The saved deadline files are frozen. Each deadline saved without ranges is a gameweek the Track record cannot use to test them. So build this soon.

## Inputs
- Step 3d: the `projections` table (bucket chances, points per bucket, parts).
- Step 3a: each team's expected goals for and against in the match.
- Step 3c: each player's shares, rates and `minutes_sample`.
- Step 3b, 3b.1, 3b.2: the minutes inputs (new player, absence, keeper rule).

## Outputs (contract): new columns in step 3d's `projections` table
| Column | Content |
|---|---|
| `xpts_sd` | The spread (standard deviation) of his points in the match. |
| `xpts_p10`, `xpts_p50`, `xpts_p90` | 10th, 50th and 90th percentile of his points in the match. |
| `p_6plus` | The chance of 6 or more points in the match (a "haul"). |
| `confidence` | `high`, `medium` or `low`: how much data the projection stands on. |
| `confidence_reason` | One short reason, for example "new signing", "back from an absence", "rotation", "few minutes". Empty for `high`. |

The saved files (`data/projections/<variant>/gwNN.csv.gz`) get the same columns from the next deadline on. Old files stay as they are.

## Method
1. **Simulate each match at team level first, then the players** (for example 2,000 draws).
   - Team goals for and against from step 3a. Then his minutes bucket, then his goals, assists, clean sheet, bonus, cards and saves, given the team's goals.
   - Team first, so teammates' points move together (a clean sheet helps a whole defence). Step 6 needs this for team totals.
   - The mean of the draws must equal `xpts` (within a small tolerance). If not, the simulation is wrong: the check reports PROBLEM.
2. **Confidence label:** simple rules first, for example:
   - `low`: no history (new signing), in the first 3 matches after an absence, or fewer than 450 minutes of history.
   - `medium`: rotation (a chance of 60+ minutes between 30% and 70%).
   - `high`: everything else.
   - Tune the limits on the back-test (below).
3. **No variant needed:** `xpts` does not change. Only columns are added. A test checks that `xpts` is the same as before.

## Done when
- [ ] Back-test (past seasons, next gameweek): about 80% of real points fall between `xpts_p10` and `xpts_p90`, for each position and each confidence label (inside a range the check prints).
- [ ] `p_6plus` is calibrated in groups (as in step 3b).
- [ ] The error is larger for `low` than for `high`. If not, the labels mean nothing: change the rules.
- [ ] `xpts` is unchanged (test). The parts still add up to `xpts`.
- [ ] The next saved deadline file has the new columns.
- [ ] All tests pass. The step 3d check reports "all checks OK", with the new rules.

## How to check
`python -m src.fpl.model.points.check`

## Out of scope
- The dashboard's display of ranges and labels: step 11 (dashboard v2). Step 5's page may show the range in the "How the number is built" panel if it is cheap.
- The Track record's check of ranges on live data: step 4.2.
