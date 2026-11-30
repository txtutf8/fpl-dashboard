# Step 2: Data loader

**Result:** The saved files become clean tables that every later step can use.

**Status:** Done. Step 2.1 adds `player_code` to `players` (see `step-2.1-player-codes.md`).
Step 1.6 adds three set-piece order columns to `players` (see `step-1.6-set-pieces.md`).

**Depends on:** step 1.

## Inputs
The step 1 Outputs in `data/`. Nothing else.

## Outputs (contract)
Python functions in `src/fpl/load/` that return tables (pandas DataFrames).
Each function takes an optional `as_of` time. With `as_of`, it uses only data that existed at that time.
This stops later steps from "seeing the future" in tests.

Use: `from src.fpl import load`, then for example `load.player_gameweeks(as_of=load.deadline(9))`.
- Table functions: `teams`, `gameweeks`, `fixtures`, `players`, `player_gameweeks`, `deadline_snapshots`.
  Each takes `as_of=None` and `data_dir` (tests pass a folder with fake files).
- `load_all(as_of)`: all six tables in a dict, keyed by table name.
- `deadline(gw)`: the deadline of one gameweek, for use as `as_of`.
- `as_of` is a datetime, a pandas Timestamp or ISO text. Text or a time with no zone counts as UTC.

| Table | One row per | Columns |
|---|---|---|
| `teams` | club | team_id, name, short_name |
| `gameweeks` | gameweek | gameweek, deadline_time, finished |
| `fixtures` | match | fixture_id, gameweek, kickoff_time, home_team_id, away_team_id, home_goals, away_goals, finished |
| `players` | player in a saved player list (daily file or deadline snapshot) | date, player_id, player_code, name, team_id, position (GK/DEF/MID/FWD), price (£m), status, chance_next (%), news, selected_pct, ep_next, penalties_order, corners_and_indirect_freekicks_order, direct_freekicks_order (step 1.6), saved_at (UTC), source (`daily` or `deadline`) |
| `player_gameweeks` | player in a gameweek | player_id, gameweek, team_id, n_fixtures, minutes, starts, goals, assists, own_goals, xg, xa, xgc, clean_sheets, goals_conceded, cbit, recoveries, tackles, defensive_contribution, saves, penalties_saved, penalties_missed, yellow_cards, red_cards, bonus, bps, total_points |
| `deadline_snapshots` | saved deadline | gameweek, deadline_time, saved_at, path |

Rules:
- Price is in £m (FPL stores £0.1m units). Position is a word, not a number.
- A double gameweek gives one row with `n_fixtures` = 2 and summed stats.
- Missing values stay empty. The loader never guesses a value.
  Example: FPL leaves `chance_next` empty for fit players. It stays empty. It does not become 100.

`as_of` rules: when data counts as known.
| Data | Known from |
|---|---|
| Daily file (players, fixtures or season) for day D | its real save time, from the gzip header. If the header has no time, or a time not on day D: D+1 00:00 UTC (the safe end of the day). |
| Deadline snapshot (also its rows in `players`) | its `saved_at` |
| Match score and fixture `finished` | kickoff + 3 hours |
| `player_gameweeks` rows and gameweek `finished` | the next gameweek's deadline. Last gameweek: last kickoff + 1 day. |

`players.player_code` (step 2.1): FPL's stable player code, the same in every season. Join to step 2b by this code, not by name.
A daily file from before step 2.1 (the first days from 28 Nov 2026) has no code. Its rows get the code of the same `player_id` from another saved list.
A player's ID does not change within a season. The time limit does not apply to this fill: the code is a fixed label, not news.
If no saved list gives a code, it stays empty.

`players.penalties_order`, `corners_and_indirect_freekicks_order`, `direct_freekicks_order` (step 1.6): FPL's order of set-piece takers
at his club in that list (1 = first choice; whole numbers, empty allowed). Deadline rows take them from the copy.
An order is news: the time limit applies as usual, and a row shows the order saved in its own list.
Rows from daily files before step 1.6 stay empty. The loader never fills an order from another list.

`players` rows: `date` is the UTC day of `saved_at`. On a deadline day a player can have two rows,
one `daily` and one `deadline`. Pick by `saved_at` (the newest before your time) or by `source`.

Club names, deadlines and the fixture list come from the newest file that existed at `as_of`.
If no file existed yet, they come from the oldest file, with scores hidden by the rules above.

`team_id` in `player_gameweeks` (the gameweek files have no club column):
1. The player played: his side in the match stats.
2. He did not play: the club that is in a saved player list (daily or deadline) and in each of his fixtures.
3. Otherwise empty. Example: a summer transfer who did not play before the first saved list.

## Package
- `src/fpl/load/`: the loader functions.
- `src/fpl/load/check.py`: the check.
- `tests/load/`: tests with small fake files.

## Done when
- [x] Each table above loads from the real `data/` folder.
- [x] Every `player_id` in `player_gameweeks` exists in `players`.
- [x] Every `team_id` exists in `teams`.
- [x] For each finished gameweek: goals + own goals in `player_gameweeks` = goals in `fixtures`.
- [x] Minutes are between 0 and 90 × `n_fixtures`.
- [x] `as_of` works: a table loaded "as of GW8" has no data from GW9 or later.
- [x] All tests pass. The check reports "all checks OK".

## How to check
`python -m src.fpl.load.check`. It prints row counts per table and one OK or PROBLEM line per rule above.
It also prints INFO lines, for example the number of rows with no club. INFO is not a problem.
The as-of rule loads every table at the GW9 deadline and checks that nothing comes from GW9 or later.

## Out of scope
- No model and no projections.
- No database. Pandas is enough at this data size. DuckDB can come later if speed becomes a problem.

## How to revise
- You can change how the loader reads files. Later steps see no difference if the tables stay the same.
- To add a column: add it, and update this file. Later steps keep working.
- To rename or remove a column: update this file first, then fix each later step that uses it.
