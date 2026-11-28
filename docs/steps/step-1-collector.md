# Step 1: Data collector

**Result:** GitHub saves FPL data to `data/` every 2 hours, with no computer on.

**Status:** Done. Version 1.1 adds the check, daily fixtures and daily season info.
Version 1.2 writes the run's start time into each file, checks the save times, and updates the GitHub helpers.

**Depends on:** nothing.

## Inputs
The FPL website: `bootstrap-static`, `fixtures`, `event/NN/live`.

## Outputs (contract)
| File | Content | Written |
|---|---|---|
| `data/deadlines/gwNN/bootstrap.json.gz` | All players, clubs and gameweeks, as at the deadline | In the 3 hours before the deadline. Frozen after it. |
| `data/deadlines/gwNN/fixtures.json.gz` | All fixtures, as at the deadline | Same as above |
| `data/deadlines/gwNN/meta.json` | Gameweek, deadline time, save time | Same as above |
| `data/gameweeks/gwNN.json.gz` | Per-player stats for one finished gameweek: minutes, starts, goals, assists, xG, xA, xG conceded, clean sheets, defensive stats, bonus, cards, saves, points | Once, when FPL marks the gameweek as checked |
| `data/daily/YYYY-MM-DD.csv.gz` | One row per player: price, status, chance of playing, news, ownership, form, FPL's projection (`ep_next`) | Once a day, after 03:00 UTC |
| `data/daily/YYYY-MM-DD-fixtures.json.gz` | All fixtures with dates and scores | Once a day, after 03:00 UTC (from v1.1) |
| `data/daily/YYYY-MM-DD-season.json.gz` | Clubs, gameweeks with deadlines, positions, game settings | Once a day, after 03:00 UTC (from v1.1) |

Each `.gz` file holds its save time (UTC) in its gzip header. From v1.2 this is the run's start time, so it is always on the file's own day.
Step 2 uses this time for the daily files (players, fixtures and season). Keep it. The data check reports PROBLEM if a daily file has no save time on its own day.

No file is ever written twice. The deadline snapshot is the one exception: a second run inside the 3-hour window can replace it. It can never change after the deadline.

## Package
- `src/fpl/collect/collector.py`: the collector.
- `src/fpl/collect/check.py`: the check.
- `tests/collect/`: the tests.
- `.github/workflows/collect.yml`: the timer. It runs the collector, saves the files, then runs the check.
- `requirements-collect.txt`: the only packages the timer installs (requests). The collector uses nothing else.

## Done when
- [x] The Action runs on a timer and shows green runs.
- [x] Gameweek results exist for every finished gameweek, with no gaps.
- [x] A daily players file exists for each day since 2026-11-28.
- [x] A daily fixtures and season file exists for each day since v1.1.
- [ ] A deadline snapshot exists for every deadline from GW13, saved before the deadline.
- [x] All tests pass.
- [x] The check reports "all checks OK".

## How to check
- On GitHub: **Actions › Collect FPL data › the newest run**. The summary shows the check in plain English.
- In a Code session: `python -m src.fpl.collect.check`.

## Out of scope
- No tables, no cleaning, no calculations. Step 2 does that.
- No other sources (Understat, ClubElo, Polymarket). They get their own steps later.

## How to revise
- You can change the timer, the window and the file sizes. Later steps see no difference.
- Do not rename or remove an output file. Step 2 reads them.
- Known risk: GitHub can start timed runs late. If deadline snapshots go missing, run the timer every hour.
