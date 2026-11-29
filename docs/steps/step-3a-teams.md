# Step 3a: Team strength

**Result:** For each future match, the model predicts each team's goals and clean-sheet chance.

**Status:** Done.

**Depends on:** step 2.

## Inputs
From step 2: `teams`, `gameweeks`, `fixtures`, `player_gameweeks` (summed to team xG for and against per match).
`gameweeks` gives the deadlines and the finished gameweeks.

## Outputs (contract)
Python functions in `src/fpl/model/teams/` that return tables (pandas DataFrames).
Each function takes an optional `as_of` time (None = now) and `data_dir`, as in step 2.
With `as_of`, it uses only data that existed at that time.

Use: `from src.fpl.model import teams`, then for example `teams.match_predictions(as_of=load.deadline(13))`.

| Table | One row per | Columns |
|---|---|---|
| `team_ratings` | team, as at a gameweek | team_id, as_of_gameweek, attack, defence, home_advantage |
| `match_predictions` | future match | fixture_id, gameweek, home_team_id, away_team_id, home_goals_pred, away_goals_pred, home_cs_prob, away_cs_prob |

What the columns mean:
- `as_of_gameweek` = N: the ratings are for GW N. They use the results of GW1 to GW N−1. It is the first gameweek that is not finished at `as_of`. Empty after GW38.
- `attack`: goals per match that the club scores against an average club, at a neutral ground. Higher is better.
- `defence`: goals per match that the club concedes against an average club, at a neutral ground. Lower is better.
- `home_advantage`: a club's goals at home ÷ its goals away, for the same opponent. One value for the whole league.
- `home_goals_pred`, `away_goals_pred`: expected goals in the match.
- `home_cs_prob`, `away_cs_prob`: the chance that the club concedes 0 goals (0 to 1).
- A future match is a match that has not kicked off at `as_of`. A postponed match with no new date counts as future, with an empty `gameweek`.

## Method
- Ratings come from xG for and against, not goals. xG is a more stable measure.
- Recent matches count more (time decay).
- A goal model (Poisson or Dixon–Coles) turns ratings into goals and clean-sheet chances.

How it is built:
- Team xG = the sum of the xG of the club's players in a gameweek. In a double gameweek, it covers both matches.
  The model then expects the sum of the two matches. So a double gameweek needs no split.
- A Poisson model of team xG: level + attack of the club + defence of the opponent ± half the home advantage.
  A club's xG against is in the model too: it is the xG for of its opponents.
- Time decay: a match 120 days old counts half (`HALF_LIFE_DAYS`).
- Shrinkage: each club starts with 6 matches of average play (`PRIOR_MATCHES`). Few matches give no extreme ratings.
- Goals = expected xG × a goal scale. The goal scale = goals ÷ xG in all known matches, shrunk toward 1 with
  300 goals (`SCALE_PRIOR_GOALS`). Own goals are not in xG, and xG can be high or low in a season.
- Clean-sheet chance = exp(−opponent's expected goals): the Poisson chance of 0 goals.
  Dixon–Coles changes only the chances of 0-0, 1-0, 0-1 and 1-1. The chance of 0 goals for one side stays the same.
  So Dixon–Coles gives the same clean-sheet chance, and Poisson is enough.

## Package
- `src/fpl/model/teams/model.py`: the fit and the two tables.
- `src/fpl/model/teams/backtest.py`: the back-test and the baseline.
- `src/fpl/model/teams/check.py`: the check.
- `tests/model/teams/`: tests with a small fake season with known team strengths.

## Done when
- [x] Back-test on GW5 to the latest gameweek. Each prediction uses only data from before that gameweek.
- [x] The model beats a simple baseline (league average goals, with home advantage) on predicted goals and clean sheets.
- [x] Predicted clean-sheet chances are calibrated: teams given 30–40% keep clean sheets 30–40% of the time, approximately.
- [x] All tests pass. The check reports "all checks OK".

Result on 28 Nov 2026 (GW5 to GW11, 70 matches): goals error 1.205 (baseline 1.219). Clean-sheet Brier score
0.208 (baseline 0.210). Teams given 30–40% kept clean sheets 35% of the time (20 matches).
The lead is small. With 70 matches it can still be luck. See the watch list in `README.md`.

## How to check
`python -m src.fpl.model.teams.check`. It prints the back-test error for the model and for the baseline, and a calibration table.
Then one line per rule: OK, PROBLEM or INFO.
- Baseline: league average goals for home and away clubs, and the league's clean-sheet rate for home and away
  clubs, from the same matches the model may use.
- Errors: goals RMSE (typical error in goals), clean-sheet Brier score and log loss, and team xG RMSE. Lower is better.
- "Approximately" calibrated: in each group with 20 or more matches, the real clean-sheet rate is within
  3 standard errors of the average predicted chance. With 2 standard errors, a perfect model failed in 2 of 10 fake seasons.
- INFO "the lead is small": the model leads, but by less than 2 standard errors. It is not a problem.

## Out of scope
Player data, minutes and FPL points. Market prices (Polymarket) come in a later step.
Last season's data. At the start of a season the ratings have few matches. Before the first match they cannot be made.
Step 3a.1 (built 29 Nov 2026) adds start ratings from last season, so GW1 works. It keeps this step's outputs.

## How to revise
You can change the method. Steps 3d and 4 see no difference if `match_predictions` keeps its columns.
- The settings `HALF_LIFE_DAYS`, `PRIOR_MATCHES` and `SCALE_PRIOR_GOALS` are at the top of `model.py`.
  They were set by reasoning before the first back-test, and kept. A small test of other values gave the same
  picture: 3 to 10 prior matches and any half-life gave almost the same errors. 1 prior match lost to the baseline.
  With 70 matches, a value tuned to the back-test would fit luck.
- Ideas if the Track record shows a need: last season's ratings as the start (needed for GW1 of 2027/28),
  a goal model with more 0-goal matches than Poisson (clean sheets were a little low in the back-test),
  or a home advantage per club.
- Step 3a.1 built the first two. The back-test now starts at GW1, and step 3a's baseline rule still starts at GW5.
  Past seasons showed no extra spread, so the curve stays plain Poisson. See `step-3a.1-teams.md`.
