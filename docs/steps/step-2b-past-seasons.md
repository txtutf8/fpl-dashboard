# Step 2b: Past seasons

**Result:** Four past seasons (2022/23 to 2025/26) become clean tables, in the same form as step 2.

**Status:** Next.

**Depends on:** nothing in this repo. It uses a public source.

## Why
- Step 3a has only 11 gameweeks of data. Its lead over a simple average is small.
- Clean sheets: the model predicts too few (24% against a real 29%). The spread of goals from match to match must come from many past matches, not from this season.
- Season start: GW1 of 2027/28 needs start ratings from last season.
- Steps 3b (minutes) and 3c (player rates) need data to learn from, and whole seasons to test on.

## Inputs
The vaastav/Fantasy-Premier-League repository on GitHub, folder `data/<season>/`:
`gws/merged_gw.csv` (one row per player per match), `fixtures.csv`, `teams.csv`, `players_raw.csv`.
Read the files first. Check which columns each season has. For example, FPL added xG stats during 2022/23,
and defensive contributions only exist from 2025/26.

## Outputs (contract)
1. **Files:** a job saves the raw files once to `data/past/<season>/`, compressed. Only this job writes there.
2. **Tables:** functions in `src/fpl/past/` that return the same tables as step 2, with one extra column, `season`:

| Table | Same columns as step 2 | Notes |
|---|---|---|
| `past_teams` | `teams` + season | Club names, so that one club has the same name in each season |
| `past_gameweeks` | `gameweeks` + season | |
| `past_fixtures` | `fixtures` + season | |
| `past_player_gameweeks` | `player_gameweeks` + season | Columns that a season does not have stay empty |

- A club's `team_id` changes between seasons in FPL. Add a `club` column with one stable name per club.
- A player's `player_id` also changes between seasons. Add a `player_code` column: FPL's stable player code.

## Package
- `src/fpl/past/`: the job that saves the files, the table functions, and the check.
- `tests/past/`: tests with small fake files.
- `.github/workflows/past.yml`: the job. It runs once, when you start it by hand.

## Done when
- [ ] The raw files for the four seasons are in `data/past/`.
- [ ] Each season has 380 matches and 38 gameweeks.
- [ ] For each gameweek: player goals + own goals = match goals.
- [ ] The check lists which columns each season has (for example: xG from which gameweek).
- [ ] Each club has one stable name across seasons. Promoted and relegated clubs are marked.
- [ ] All tests pass. The check reports "all checks OK".

## How to check
`python -m src.fpl.past.check`. It prints one block per season: matches, gameweeks, goal totals, columns.

## Out of scope
- No model changes. Step 3a.1 uses these tables.
- Seasons before 2022/23. They have no xG.

## How to revise
You can add a season. Later steps see no difference if the tables keep their columns.
