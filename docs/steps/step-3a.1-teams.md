# Step 3a.1: Clean sheets and season start

**Result:** Team ratings from GW1 of a new season, and lower errors early in each season. Clean sheets stay on the plain Poisson curve, because past seasons show no extra spread.

**Status:** Done (29 Nov 2026). The owner accepted new wording for the two clean-sheet lines on 29 Nov 2026: see "Done when".

**Depends on:** steps 2, 2b and 3a.

## Why
The review of step 3a (29 Nov 2026) found two gaps:
1. **Clean sheets are too low.** Over 140 club-matches (GW5 to GW11), the model predicted 24% clean sheets. The real rate was 29%.
   - Expected cause (a guess, rejected by the past seasons: see "Result"): real goal counts vary more from match to match than the plain Poisson curve allows.
   - A test with a wider curve (gamma-Poisson) gave 28% and a lower error (Brier 0.205 against 0.208).
     But the spread was chosen on the same 140 matches. Past seasons must set it.
2. **No season start.** Before GW1, the model has no data and stops with an error. With little data, the ratings are close to average.

## Inputs
- Step 2: this season's tables.
- Step 2b: past seasons' tables (`past.teams`, `gameweeks`, `fixtures`, `player_gameweeks`, `saved_seasons`).
  - 2022/23 has no xG before GW16: the column is empty there. Step 3a summed the xG of a club's players, and an empty sum gave 0.
    Now a club-gameweek with no xG is left out. It is not counted as 0 xG.
- Clubs are matched across seasons by name: step 2b's `club` column is step 2's `name` for the clubs in the league now.

## Outputs (contract)
No change. `team_ratings` and `match_predictions` keep the same columns. Steps 3d, 4 and 5 see no difference.
- The curve is plain Poisson (k is infinite). So step 3d can get the chance of any number of goals conceded from
  `home_goals_pred` and `away_goals_pred` with the Poisson formula. It matches `home_cs_prob` and `away_cs_prob`.

## Method
- **Goals curve:** gamma-Poisson. Chance of 0 goals = (1 + expected goals ÷ k) ^ (−k). A very large k gives plain Poisson.
  k is estimated from past seasons: the k with the lowest clean-sheet log loss, with each prediction made before its match.
- **Start ratings:** last season's final ratings (the fit at the end of last season), moved part of the way to average.
  - The ratings are centred first: the average club gets 0. The league level takes the rest, so no prediction changes.
  - Promoted clubs start at the average rating of last season's relegated clubs.
  - The seasons form a chain: 2022/23 → 2023/24 → 2024/25 → 2025/26 → 2026/27. Each season's final ratings use its own start.
    2022/23 has no season before it. It starts from average, as in step 3a.
- **Weight of the start ratings:** the start ratings replace the "6 matches of average play". They count as 10 matches.
- **League values:** the league level and the home advantage also start at last season's values, with the weight of 38 matches.
  Without them, GW1 has no level and no home advantage. Any weight from 5 to 380 matches gave almost the same error (1.161 to 1.162).
- **No look-ahead:** a season's start uses only seasons that ended before it began.
- **Last season for 2027/28:** 2026/27 is in step 2's files, not in `data/past`. Step 1.4 adds a `season` argument to step 2.
  Then `start.py` must read 2026/27 from step 2 (see step 1.4). Until then, a season without a saved last season starts from average.

### How the settings were chosen (back-test on whole past seasons)
Seasons 2023/24 to 2025/26, GW1 to GW38: 2,280 club-matches. Each gameweek is predicted with data from before its deadline.
`python -m src.fpl.model.teams.tune` repeats this test.

Goals error (RMSE, GW1 to GW38). Rows: share of the way to average. Columns: weight in matches.
| To average | 3 | 6 | 10 | 15 | 20 | 30 |
|---|---|---|---|---|---|---|
| 0% | 1.1655 | 1.1623 | **1.1616** | 1.1623 | 1.1634 | 1.1660 |
| 15% | 1.1658 | 1.1627 | 1.1622 | 1.1631 | 1.1645 | 1.1674 |
| 30% | 1.1665 | 1.1639 | 1.1640 | 1.1655 | 1.1675 | 1.1712 |
| 45% | 1.1677 | 1.1657 | 1.1666 | 1.1690 | 1.1716 | 1.1763 |
| 60% | 1.1693 | 1.1681 | 1.1699 | 1.1733 | 1.1766 | 1.1823 |
| 80% | 1.1719 | 1.1720 | 1.1752 | 1.1798 | 1.1840 | 1.1908 |
| 100% | 1.1751 | 1.1766 | 1.1812 | 1.1870 | 1.1919 | 1.1995 |

- **Chosen: 0% toward average, 10 matches.** 0% was best on the goals error, the GW1–10 goals error and the GW1–10 xG error. 15% was best on the whole-season xG error, by 0.001.
- Why 0% and not more: last season's final ratings are already pulled toward average by the model's shrinkage. A second pull made the early-season error bigger.
- The best area is flat (0% to 15%, 6 to 15 matches). A small change in the settings changes little.
- A negative share (ratings moved away from average) was not better.

## Result (29 Nov 2026)
Each gameweek is predicted with data from before its deadline. Step 3a cannot predict GW1, so the comparison uses GW2 on. Lower is better.

| Season | Goals error | Step 3a | GW2–10 | Step 3a GW2–10 | Clean sheets predicted | Real |
|---|---|---|---|---|---|---|
| 2023/24 | 1.229 | 1.242 | 1.145 | 1.207 | 22.7% | 20.7% |
| 2024/25 | 1.163 | 1.181 | 1.075 | 1.122 | 24.6% | 23.4% |
| 2025/26 | 1.093 | 1.099 | 1.046 | 1.076 | 26.9% | 25.5% |
| 2026/27 (GW1–11) | 1.196 | 1.240 | 1.175 | 1.226 | 25.0% | 29.1% |

**Clean sheets: the past seasons do not confirm the wider curve.**
- Over 2,280 past club-matches, plain Poisson predicted 24.7% clean sheets. The real rate was 23.2%. So Poisson is not too low there.
- Goals vary a little *less* from match to match than Poisson in past seasons, not more (variance ÷ prediction: 0.87 to 0.96; Poisson is 1.0).
- So the best k on past seasons is infinite: plain Poisson. The model uses that. The gamma-Poisson code stays, with k as a setting.
- This season alone gives k = 6.5. But it has 220 club-matches. With 220, chance alone can give a gap of up to 8.8 points. The gap is 4.1.
- The start ratings raised this season's predicted clean sheets (GW2–11) from 23.4% (step 3a) to 24.9%, and lowered the log loss from 0.617 to 0.584.

## Done when
- [x] Back-test on the past seasons (whole seasons) and on this season.
- [x] Clean sheets: past seasons: the average predicted rate is within 2 points of the real rate. This season: within chance (3 standard errors).
  Past seasons: 1.5 points. This season: 4.1 points, within chance (8.6 points). The check shows INFO for this season.
- [x] Clean sheets: the log loss is lower than step 3a's. k comes from past seasons. If they show no extra spread, the curve stays plain Poisson.
  True in every season. The past seasons give k = infinite: plain Poisson.
- [x] Goals: the error is lower than step 3a's error, also in GW1 to GW10 of each season (GW2 to GW10: step 3a cannot predict GW1).
- [x] GW1: the model gives predictions before the first match of a season. No error.
- [x] All tests pass. The check reports "all checks OK".

**Change to the two clean-sheet lines (accepted by the owner, 29 Nov 2026).**
The old lines tested a guess: a wider curve fits better. The past seasons rejected the guess, so the lines now test the method.
- Old line 1: "the average predicted rate is within 2 percentage points of the real rate" (one rule for all seasons).
- Old line 2: "the log loss is lower than with the plain Poisson curve" (this assumed a finite k).
- Review (29 Nov 2026): 2,000 simulated plain-Poisson seasons. The real past seasons spread less than 97.5% of them.
  This season's 4.1-point gap happens by chance in 16% of simulated seasons.

## Package
- `src/fpl/model/teams/model.py`: the fit. New: start ratings in the fit, the goals curve, the settings, no-xG club-gameweeks left out.
- `src/fpl/model/teams/start.py`: new. Last season's final ratings and the start ratings for a season.
- `src/fpl/model/teams/backtest.py`: the back-test for this season and for past seasons, with step 3a and Poisson columns, and the k estimate.
- `src/fpl/model/teams/tune.py`: new. The settings grid above.
- `src/fpl/model/teams/check.py`: the check, with the new rules.
- `tests/model/teams/`: tests with small fake seasons, also fake past seasons.

## How to check
`python -m src.fpl.model.teams.check` (about 15 seconds). It prints:
- The settings: share toward average, weight, league weight, k.
- One table per season: goals error of the model and of step 3a (whole season, GW2–10, GW1), and clean sheets predicted and real.
- k from the past seasons, and k from this season alone, for comparison.
- Step 3a's table: this season against the baseline. Calibration tables for this season and the past seasons.
- One line per rule: OK, PROBLEM or INFO. New rules: start ratings (one promoted club per relegated club), GW1 per season,
  goals against step 3a per season, k against the past seasons, clean sheets within 2 points, log loss against step 3a, calibration of past seasons.

## Out of scope
Market prices (step 8). Other competitions (step 9). A home advantage per club. A goal scale from past seasons.

## How to revise
You can change k or the start method. Later steps see no difference.
- The settings `START_TO_AVERAGE`, `START_MATCHES`, `START_LEAGUE_MATCHES` and `GOALS_K` are at the top of `model.py`.
- If you change k to a finite value, step 3d must use the gamma-Poisson curve for goals conceded too. Then add k to the contract.
- Back-test k again with this season included after GW20 and after GW38 (see the watch list), whatever the check line shows.
  Reason: the chance limit is 3 standard errors. At GW38 that is about 4.7 points, so a steady 4.1-point gap never shows PROBLEM.
