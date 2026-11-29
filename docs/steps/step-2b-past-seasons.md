# Step 2b: Past seasons

**Result:** Four past seasons (2022/23 to 2025/26) become clean tables, in the same form as step 2.

**Status:** Built. Done when the job has run once and the check reports OK (see the watch list in `README.md`).

**Depends on:** nothing in this repo. It uses a public source.

## Why
- Step 3a has only 11 gameweeks of data. Its lead over a simple average is small.
- Clean sheets: the model predicts too few (24% against a real 29%). The spread of goals from match to match must come from many past matches, not from this season.
- Season start: GW1 of 2027/28 needs start ratings from last season.
- Steps 3b (minutes) and 3c (player rates) need data to learn from, and whole seasons to test on.

## Inputs
The vaastav/Fantasy-Premier-League repository on GitHub, folder `data/<season>/`:
`gws/merged_gw.csv` (one row per player per match), `fixtures.csv`, `teams.csv`, `players_raw.csv`.
Also `teams.csv` of 2021/22 and 2026/27, to mark promoted and relegated clubs.

What the files hold (read on 29 Nov 2026, source commit `7ca01d3`):
| Season | Matches | xG, xA, xGC, starts | Defensive stats (CBIT, recoveries, tackles, DC) | Source problems |
|---|---|---|---|---|
| 2022/23 | 380 | from GW16 (0 before: not saved yet) | none | GW7 has no matches (all postponed) |
| 2023/24 | 380 | from GW1 | none | none |
| 2024/25 | 380 | from GW1 | none | 322 assistant-manager rows (position "AM") |
| 2025/26 | 380 | from GW1 | from GW1 | 10 rows are exact copies. Without the fix, GW6, GW8 and GW9 have too many goals. |

The source has no deadlines. FPL's deadline is 90 minutes before the first kickoff: all 38 deadlines of 2026/27 follow this rule.

The source gives ownership as a number of managers (`selected`), not a percentage. Every squad has 15 players,
so the number of managers in a gameweek = the sum of `selected` ÷ 15. At GW38 this gives FPL's own season-end
ownership (in `players_raw.csv`) to within 0.03 points on average, in each season. Prices at GW38 match exactly.

## Outputs (contract)
1. **Files:** a job saves the raw files once to `data/past/<season>/`, compressed. Only this job writes there.
   - Four seasons: `merged_gw.csv.gz`, `fixtures.csv.gz`, `teams.csv.gz`, `players_raw.csv.gz`.
   - 2021-22 and 2026-27: `teams.csv.gz` only (club lists).
   - Each folder has `meta.json`: the source commit, the save time and a SHA-256 fingerprint of each file.
2. **Tables:** functions in `src/fpl/past/` that return the same tables as step 2, with one extra column, `season`.
   Also one table that step 2 does not have: `past_players` (added 29 Nov 2026 at the owner's request).

Use: `from src.fpl import past`, then for example `past.player_gameweeks(season="2024-25")`.
- Table functions: `teams`, `gameweeks`, `fixtures`, `player_gameweeks`, `players`. Each takes `season=None` (one season, for example `"2024-25"`; None = all), `as_of=None` and `data_dir`.
- `load_all(season, as_of)`: the five tables in a dict, keyed by the names without "past_". For one season, it works where step 2's tables work, for example in step 3a's `fit()`.
- `deadline(season, gw)`: the deadline of one gameweek, for use as `as_of`.
- `saved_seasons()`: the seasons in `data/past`.

| Table | Same columns as step 2 | Columns (in this order) |
|---|---|---|
| `past_teams` = `past.teams()` | `teams` + season | season, team_id, name, short_name, **club**, **promoted**, **relegated** |
| `past_gameweeks` = `past.gameweeks()` | `gameweeks` + season | season, gameweek, deadline_time, finished |
| `past_fixtures` = `past.fixtures()` | `fixtures` + season | season, fixture_id, gameweek, kickoff_time, home_team_id, away_team_id, home_goals, away_goals, finished |
| `past_player_gameweeks` = `past.player_gameweeks()` | `player_gameweeks` + season | season, step 2's 26 columns, **player_code** |
| `past_players` = `past.players()` | (no step 2 table) | season, gameweek, player_id, player_code, name, club, position, price, selected_pct |

`past_players` has one row per player per gameweek: the same rows as `past_player_gameweeks`. All values come from `merged_gw.csv`, for that gameweek.
- `name`: the full name in the source, for example "Erling Haaland". Step 2's `name` is FPL's short name ("Haaland"). Join seasons by `player_code`, not by name.
- `club`: the stable club name (as in `past_teams`) of the club he played for that gameweek.
- `position`: GK, DEF, MID or FWD. `price`: £m, FPL's price in that gameweek.
- `selected_pct`: % of managers with the player in their squad in that gameweek = `selected` ÷ managers × 100 (see Inputs).
  In a gameweek where a club has no match, its players have no row, so the number of managers is unknown. There `selected_pct` stays empty:
  2022/23 GW8, 12, 25, 28, 32; 2023/24 GW2, 17, 18, 26, 29, 34; 2024/25 GW15, 29, 34; 2025/26 GW31, 34.

- A club's `team_id` changes between seasons in FPL. The `club` column gives one stable name per club: FPL's newest name for the club code.
  Example: "Ipswich" in 2024/25 is "Ipswich Town" in 2026/27, so `club` is "Ipswich Town". It matches step 2's `name` for clubs in the league now.
- `promoted`: the club was not in the league the season before. `relegated`: not in the league the season after.
- A player's `player_id` also changes between seasons. `player_code` is FPL's stable player code.

Rules (the same as step 2 where step 2 has a rule):
- A double gameweek gives one row with `n_fixtures` = 2 and summed stats.
- A player whose club has no match in a gameweek has **no row**. (Step 2 gives a row with `n_fixtures` = 0.)
- A stat that a season does not have stays empty. A stat that FPL added during a season stays empty before its first non-zero gameweek.
- A player's club in a match comes from the fixture (home or away). Assistant managers are not players: they are removed.
- A row that is an exact copy of another row is removed. Two different rows for one player in one match stay, and the check reports a PROBLEM.
- `deadline_time` = first kickoff − 90 minutes. A gameweek with no matches has no deadline.

`as_of` rules (step 2's rules):
| Data | Known from |
|---|---|
| Match score and fixture `finished` | kickoff + 3 hours |
| `player_gameweeks` rows and gameweek `finished` | the next gameweek's deadline that exists. Last gameweek: last kickoff + 1 day. |
| `relegated` | the end of the season. Before that it is empty. |
| `past_players` rows of a gameweek | its deadline: the price and ownership are known then |
Club names and the fixture list are the final ones. The source keeps no older versions.

## Package
- `src/fpl/past/fetch.py`: the job that saves the files. It uses only Python's own modules and requests.
- `src/fpl/past/tables.py`: the table functions.
- `src/fpl/past/check.py`: the check.
- `tests/past/`: tests with small fake files.
- `.github/workflows/past.yml`: the job. It runs once, when you start it by hand.

## Done when
A scratch run of the job (source commit `7ca01d3`, 29 Nov 2026) made each line true. The lines are ticked when the job has run on GitHub.
- [ ] The raw files for the four seasons are in `data/past/`.
- [ ] Each season has 380 matches and 38 gameweeks.
- [ ] For each gameweek: player goals + own goals = match goals.
- [ ] The check lists which columns each season has (for example: xG from which gameweek).
- [ ] Each club has one stable name across seasons. Promoted and relegated clubs are marked.
- [ ] `past_players`: one row per player-gameweek, positions GK/DEF/MID/FWD. At GW38, ownership matches FPL's season-end ownership.
- [x] All tests pass. The check reports "all checks OK" (scratch run; on `data/past/` after the job).

## How to check
`python -m src.fpl.past.check`. It prints one block per season: matches, gameweeks, goal totals, columns, clubs, fixes.
Then one OK, PROBLEM or INFO line per rule: files unchanged since the job, matches and gameweeks, goals,
player IDs and minutes, the player list (positions, prices, ownership and its proof against FPL), clubs,
the as-of rule at each season's GW10 deadline.

## Out of scope
- No model changes. Step 3a.1 uses these tables.
- Seasons before 2022/23. They have no xG.
- Status, news and FPL's `ep_next` for past seasons. The source does not have them.

## How to revise
You can add a season. Later steps see no difference if the tables keep their columns.
