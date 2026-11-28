# Step 2: Data loader

**Result:** The saved files become clean tables that every later step can use.

**Status:** Next.

**Depends on:** step 1.

## Inputs
The step 1 Outputs in `data/`. Nothing else.

## Outputs (contract)
Python functions in `src/fpl/load/` that return tables (pandas DataFrames).
Each function takes an optional `as_of` time. With `as_of`, it uses only data that existed at that time.
This stops later steps from "seeing the future" in tests.

| Table | One row per | Columns |
|---|---|---|
| `teams` | club | team_id, name, short_name |
| `gameweeks` | gameweek | gameweek, deadline_time, finished |
| `fixtures` | match | fixture_id, gameweek, kickoff_time, home_team_id, away_team_id, home_goals, away_goals, finished |
| `players` | player on a given day | date, player_id, name, team_id, position (GK/DEF/MID/FWD), price (£m), status, chance_next (%), news, selected_pct, ep_next |
| `player_gameweeks` | player in a gameweek | player_id, gameweek, team_id, n_fixtures, minutes, starts, goals, assists, own_goals, xg, xa, xgc, clean_sheets, goals_conceded, cbit, recoveries, tackles, defensive_contribution, saves, penalties_saved, penalties_missed, yellow_cards, red_cards, bonus, bps, total_points |
| `deadline_snapshots` | saved deadline | gameweek, deadline_time, saved_at, path |

Rules:
- Price is in £m (FPL stores £0.1m units). Position is a word, not a number.
- A double gameweek gives one row with `n_fixtures` = 2 and summed stats.
- Missing values stay empty. The loader never guesses a value.

## Package
- `src/fpl/load/`: the loader functions.
- `src/fpl/load/check.py`: the check.
- `tests/load/`: tests with small fake files.

## Done when
- [ ] Each table above loads from the real `data/` folder.
- [ ] Every `player_id` in `player_gameweeks` exists in `players`.
- [ ] Every `team_id` exists in `teams`.
- [ ] For each finished gameweek: goals + own goals in `player_gameweeks` = goals in `fixtures`.
- [ ] Minutes are between 0 and 90 × `n_fixtures`.
- [ ] `as_of` works: a table loaded "as of GW8" has no data from GW9 or later.
- [ ] All tests pass. The check reports "all checks OK".

## How to check
`python -m src.fpl.load.check`. It prints row counts per table and one OK or PROBLEM line per rule above.

## Out of scope
- No model and no projections.
- No database. Pandas is enough at this data size. DuckDB can come later if speed becomes a problem.

## How to revise
- You can change how the loader reads files. Later steps see no difference if the tables stay the same.
- To add a column: add it, and update this file. Later steps keep working.
- To rename or remove a column: update this file first, then fix each later step that uses it.
