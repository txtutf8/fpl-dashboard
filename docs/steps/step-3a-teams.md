# Step 3a: Team strength

**Result:** For each future match, the model predicts each team's goals and clean-sheet chance.

**Status:** Planned.

**Depends on:** step 2.

## Inputs
From step 2: `teams`, `fixtures`, `player_gameweeks` (summed to team xG for and against per match).

## Outputs (contract)
| Table | One row per | Columns |
|---|---|---|
| `team_ratings` | team, as at a gameweek | team_id, as_of_gameweek, attack, defence, home_advantage |
| `match_predictions` | future match | fixture_id, gameweek, home_team_id, away_team_id, home_goals_pred, away_goals_pred, home_cs_prob, away_cs_prob |

## Method
- Ratings come from xG for and against, not goals. xG is a more stable measure.
- Recent matches count more (time decay).
- A goal model (Poisson or Dixon–Coles) turns ratings into goals and clean-sheet chances.

## Done when
- [ ] Back-test on GW5 to the latest gameweek. Each prediction uses only data from before that gameweek.
- [ ] The model beats a simple baseline (league average goals, with home advantage) on predicted goals and clean sheets.
- [ ] Predicted clean-sheet chances are calibrated: teams given 30–40% keep clean sheets 30–40% of the time, approximately.
- [ ] All tests pass. The check reports "all checks OK".

## How to check
`python -m src.fpl.model.teams.check`. It prints the back-test error for the model and for the baseline, and a calibration table.

## Out of scope
Player data, minutes and FPL points. Market prices (Polymarket) come in a later step.

## How to revise
You can change the method. Steps 3d and 4 see no difference if `match_predictions` keeps its columns.
