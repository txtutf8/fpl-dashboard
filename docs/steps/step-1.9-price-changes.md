# Step 1.9: Price changes: save and score FPL's price forecast

**Result:** the collector saves FPL's own price forecast every hour, the page shows who rises or falls tonight, and a check scores the forecast against the real changes.

**Status:** Built (1 Dec 2026). Before step 1.8: the forecast's hourly numbers are lost if we do not save them (build-now rule 1).
It changes the collector, so the merge check's real run by hand applies after the merge. Nine changes to accept (below).

**Depends on:** step 1 (collector), step 1.7 (captures), step 2 (loader), step 5 (dashboard). Only their Outputs.
Used later by step 6a: price only breaks a tie between moves inside the margin. It never picks a worse player to make money.

## Why
- FPL changes prices once a day, at 00:00 UK time, from transfers in and out.
- When you sell, you keep half of a rise (`game_settings.transfers_sell_on_fee` = 0.5) and lose all of a fall.
  So a move made before a fall, or a buy made before a rise, saves money. A fall costs twice as much as a missed rise.
- New in 2026/27: FPL's own price forecast. Since the GW1 deadline, `bootstrap-static` holds it for every player.
  Checked in the GW13 deadline copy (30 Nov 2026):
  - `price_change_percent`: progress to the next change, now. 100 or more: a rise is expected. −100 or less: a fall.
  - `price_change_projections`: three entries, `offset` 0, 1 and 2 (tonight and the next two nights).
    Each has `projected_percent` and `likelihood` (values seen: −5 to +5).
  - `price_change_hourly_rate`, `price_change_locked_until` (18 players locked), `price_change_calibrating` (none).
- The collector fetches these fields on every run. It saves them only in the deadline copies, once a week.
  The daily file holds only `now_cost` and the gameweek's transfer counts. So the hourly forecast is lost.
- Example, GW13 deadline copy (30 Nov 2026, 19:50 Oslo): FPL's top four risers for tonight are Wirtz, Jacquet, Tavernier and McBurnie.
- Decision (1 Dec 2026): use FPL's forecast first, and score it. Build our own rule only if the score shows that FPL's forecast often misses.
  This replaces the plan's "a simple price-rise rule from transfer counts".

## Three chunks

### 1. Save (sphere 1: the collector)
- The first collector run in each UTC hour writes `data/prices/YYYY-MM-DD/HH.csv.gz`. It writes a file once and never changes it.
  A later run in the same hour writes nothing. A missing hour (GitHub skipped the runs) stays missing.
- One row per player: `player_id`, `code`, `now_cost`, `price_change_percent`, `price_change_hourly_rate`,
  `price_change_locked_until`, `price_change_calibrating`, `projected_percent_0`, `likelihood_0`, `projected_percent_1`, `likelihood_1`,
  `projected_percent_2`, `likelihood_2`, `transfers_in_event`, `transfers_out_event`, `selected_by_percent`, `fetched_at` (UTC).
- A field that FPL drops is empty. The step 1 check then prints PROBLEM. The collector does not stop.
- Standard library and `requests` only (collector rule).
- Name `data/prices/` in the dry run's folder lists (`tests/test_dry_run.py`).
- Report the size of one day of files. Limit: under 100 MB per season. If it is more, the chat decides how often to save.
- The real changes need no new file: the daily file (`now_cost`, after 03:00 UTC) and the hourly files show them.

### 2. Load and show (sphere 1: the loader; the dashboard)
- Step 2 gets a `prices` table, with `as_of` (no look-ahead).
- The Projections table: a mark next to the price, "▲ tonight" when FPL's forecast for tonight is 100% or more, "▼ tonight" when it is −100% or less.
  A locked player shows "locked". A new sort choice: "Price change" (by `projected_percent_0`).
- A line under the table names the source and the hour: "FPL's price forecast, 22:00 UTC".

### 3. Score FPL's forecast (sphere 3: tracking)
- For each night: the players that FPL's last file before 00:00 UK time forecast to rise (100% or more) or fall (−100% or less),
  against the real change in the first file after it.
- Two numbers per night and in total: the share of forecast changes that happened, and the share of real changes that FPL forecast.
  The same per `likelihood` value.
- Code: `src/fpl/record/prices.py`. The step 4 check prints the totals as INFO. The Track record tab gets a small table, "FPL's price forecast".
- After 4 weeks of data, the chat decides from these numbers whether we need our own rule.

## Outputs (the contract)
- **File** (step 1): `data/prices/YYYY-MM-DD/HH.csv.gz`, one per UTC hour, written once. The 17 columns of chunk 1, in that order.
  The gzip header holds the save time (the same as `fetched_at`). `price_change_calibrating` is "True" or "False".
- **Tables** (step 2, `src.fpl.load`):
  - `price_files(as_of, data_dir)`: one row per file, without reading it: `hour`, `saved_at`, `next_change`, `path`.
  - `prices(as_of, data_dir, hours=None)`: one row per player per file: `hour`, `saved_at`, `next_change`, `player_id`, `player_code`,
    `price` (£m), `price_change_percent`, `price_change_hourly_rate`, `locked_until`, `calibrating`, `projected_percent_0/1/2`,
    `likelihood_0/1/2`, `transfers_in_event`, `transfers_out_event`, `selected_pct`, `forecast`.
    `hours` reads only those files (the page reads the newest one).
  - `forecast`: one rule for the page and the score. "locked" (locked until after `next_change`), "calibrating", "rise" (`projected_percent_0` ≥ 100),
    "fall" (≤ −100), else "none".
  - `next_price_change(when)`: the first UK midnight after a time, in UTC. `UK`, `RISE_AT`, `FALL_AT`: the constants.
  - A file counts from its save time (`as_of`). A header with no time in the file's hour: from the end of the hour.
- **Score** (step 4's package, `src.fpl.record.prices`): `score(data_dir, as_of)` gives `nights` (one row per night: forecast and real rises and falls,
  hits, `happened_share`, `forecast_share`, `first_seen`, status), `likelihood` (the same per likelihood value) and `total`. `summary()` gives one sentence.

## Changes to accept (1 Dec 2026)
1. **The real change uses the first file 3 hours or more after midnight, not the first file after it.** FPL's change deadline is 00:00
   (`price_change_deadlines` in the GW13 copy), but the new prices may show later (past seasons: about 01:30 UK time; not checked for 2026/27).
   A file from before the change would score every forecast as a miss. The price does not change again before the next night, so a later file costs nothing.
   The score names the first file after midnight with a new price (`first_seen`); the step 4 check prints its hour. After a few nights the chat can shorten the rule.
2. **The forecast file is the last file between the night before and midnight.** A file saved after midnight forecasts the next night (FPL's offset 0 moves at 00:00).
3. **Locked and calibrating players have no forecast change in the score.** The score judges the marks the page shows. "Locked" means locked until after tonight's
   midnight: a lock that ends before midnight does not stop tonight's change (Cash on 30 Nov 2026: locked until 1 Dec 12:30, so locked for that night).
4. **No marks from a file that is from before the last price change.** Else, after a stopped collector, last night's forecast would show as "tonight". The line under the table says why.
5. **The line under the table adds the date** when the file is not from today ("12 Aug 10:00 UTC").
6. **`load_all` keeps its six tables.** By the season's end there are about 7,000 hour files. `prices` and `price_files` are their own functions.
7. **The collector writes the price file right after the deadline copy**, before the results and the daily files. The deadline copy stays first.
   A run that fails later pushes nothing; a later run in the same hour writes the file. An answer with no players writes no file (INFO), for the same reason.
8. **A night is listed from the first file on, up to the last midnight that has passed.** Tonight is not a night yet. Not scored nights show why:
   no file before midnight, none 3 hours or more after it, or still waiting.
9. **The size is over the limit for a full season** (see "Size"). Built as planned; the chat decides how often to save.

## Size (1 Dec 2026, FPL's real answer of 30 Nov 2026)
| | Size |
|---|---|
| One hour file (675 players) | 16 KB |
| One full day (24 files) | 0.39 MB |
| The rest of 2026/27 (1 Dec to the end of May) | about 71 MB |
| A full season (August to May, about 290 days) | about 114 MB: **over the 100 MB limit** |
| Options | Leave out `code` (step 2 gets it from the daily file): about 95 MB. One file every 2 hours: about 57 MB. |
GitHub skips many timed runs, so the real size is lower. Check `du -sh data/prices` after a month.

## First real night (scratch run, 1 Dec 2026)
FPL's forecast from the GW13 deadline copy (30 Nov 18:50 UTC, about 5 hours before midnight) against a live hour file (1 Dec 07:51 UTC, scratch copy of `data/`).
- FPL forecast 13 changes: 6 rises, 7 falls. 12 happened (92%). The miss: King (−101.1%) did not fall.
- The real changes: 6 rises, 6 falls. FPL forecast all 12 (100%).
- Every forecast change had likelihood +5 or −5. No other likelihood had a change.
- One night, and not from the last file before midnight. Too little to decide. The live file had 675 players and every field; the step 1 check said OK.

## Not in this step
- Selling prices of your players: step 1.8.
- The optimizer's use of price: step 6a.
- Our own price forecast.

## Done when
- [x] A test with a saved FPL answer: the first run of an hour writes the file; a second run in the same hour writes nothing.
  (`tests/collect/test_collect_prices.py`, with the newest deadline copy's 675 players.)
- [x] The dry run passes, with `data/prices/` named. (Every collector run writes the hour's file with 675 rows, also after the deadline.)
- [x] Step 2's `prices` table has tests, `as_of` included. (`tests/load/test_load_prices.py`.)
- [x] The page shows "▲ tonight", "▼ tonight" and "locked", and sorts by price change. Tests prove it. (`tests/app/test_app_prices.py`, `tests/app/test_app_page.py`.)
- [x] The score: a test with fake hours and known changes. (`tests/record/test_record_prices.py`.)
- [x] All tests pass. `docs/how-it-works.md`, `docs/design.md`, `CLAUDE.md` (what the collector saves) and the status table are updated.
- [ ] After the merge (watch list): one real run by hand. The first hour file exists, with one row per player.
- [ ] After the first night (watch list): the score shows the first night.

## Edge cases (read groups E and F of `docs/edge-cases.md`; add these)
- UK midnight is 00:00 UTC in winter and 23:00 UTC in summer. The score uses UK midnight.
- A locked player (`price_change_locked_until`) cannot change before that time.
- `price_change_calibrating` true: the forecast is not ready. Show no mark.
- Around a deadline, FPL may not answer for some minutes ("The game is being updated"). That hour stays missing.
- A new player mid-season: his first hour file starts his history.
- A field that FPL renames: empty columns and PROBLEM in the step 1 check (see chunk 1).
- Found in the build: FPL writes lock times with and without microseconds. The loader reads each as ISO 8601 (F31).
- Found in the build: the new prices may show after 00:00 UK time. See change 1 (F32).
All are in `docs/edge-cases.md` (E9 to E11, F28 to F32), each with a test.
