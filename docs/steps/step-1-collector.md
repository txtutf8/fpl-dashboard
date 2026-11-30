# Step 1: Data collector

**Result:** GitHub saves FPL data to `data/` every hour, with no computer on.

**Status:** Done. Version 1.1 adds the check, daily fixtures and daily season info.
Version 1.2 writes the run's start time into each file, checks the save times, and updates the GitHub helpers.
Version 1.3.1 makes a PROBLEM in the data check turn the run red. Before, GitHub's default shell ignored it.
Version 1.3 runs the timer every hour and saves a safety copy up to 24 hours before each deadline, because GitHub skipped most timed runs.
Step 2.1 adds FPL's stable player code (`code`) as the last column of the daily players file, and a check rule for it.
Step 1.6 adds FPL's three set-piece orders after `code`, and a check rule "Set-piece orders" (see `step-1.6-set-pieces.md`).

**Depends on:** nothing.

## Inputs
The FPL website: `bootstrap-static`, `fixtures`, `event/NN/live`.

## Outputs (contract)
| File | Content | Written |
|---|---|---|
| `data/deadlines/gwNN/bootstrap.json.gz` | All players, clubs and gameweeks, as at the deadline | A safety copy up to 24 hours before the deadline. A fresh copy on each run in the last 3 hours. Frozen after the deadline. |
| `data/deadlines/gwNN/fixtures.json.gz` | All fixtures, as at the deadline | Same as above |
| `data/deadlines/gwNN/meta.json` | Gameweek, deadline time, save time | Same as above |
| `data/gameweeks/gwNN.json.gz` | Per-player stats for one finished gameweek: minutes, starts, goals, assists, xG, xA, xG conceded, clean sheets, defensive stats, bonus, cards, saves, points | Once, when FPL marks the gameweek as checked |
| `data/daily/YYYY-MM-DD.csv.gz` | One row per player: price, status, chance of playing, news, ownership, form, FPL's projection (`ep_next`), FPL's stable player code (`code`, from step 2.1), then the set-piece orders `penalties_order`, `corners_and_indirect_freekicks_order`, `direct_freekicks_order` (last columns, from step 1.6; empty when FPL gives none) | Once a day, after 03:00 UTC |
| `data/daily/YYYY-MM-DD-fixtures.json.gz` | All fixtures with dates and scores | Once a day, after 03:00 UTC (from v1.1) |
| `data/daily/YYYY-MM-DD-season.json.gz` | Clubs, gameweeks with deadlines, positions, game settings | Once a day, after 03:00 UTC (from v1.1) |

Each `.gz` file holds its save time (UTC) in its gzip header. From v1.2 this is the run's start time, so it is always on the file's own day.
Step 2 uses this time for the daily files (players, fixtures and season). Keep it. The data check reports PROBLEM if a daily file has no save time on its own day.

No file is ever written twice. The deadline snapshot is the one exception: a run in the last 3 hours replaces the copy with a fresher one. It can never change after the deadline.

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
- Do not rename or remove an output file or a column. Step 2 reads them. Add a new column at the end.
- Known risk: GitHub skips many timed runs (seen: 3 runs in 14 hours). v1.3 answers this with an hourly timer and a 24-hour safety copy.
  If snapshots still go missing, the next fix is a run started from outside GitHub before each deadline.
- Known gap: season change. See step 1.4. Must be done before 1 July 2027.
