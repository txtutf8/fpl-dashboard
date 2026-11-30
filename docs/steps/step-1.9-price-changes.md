# Step 1.9: Price changes: save and score FPL's price forecast

**Result:** the collector saves FPL's own price forecast every hour, the page shows who rises or falls tonight, and a check scores the forecast against the real changes.

**Status:** Planned (1 Dec 2026). Before step 1.8: the forecast's hourly numbers are lost if we do not save them (build-now rule 1).
It changes the collector, so the merge check's real run by hand applies after the merge.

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

## Not in this step
- Selling prices of your players: step 1.8.
- The optimizer's use of price: step 6a.
- Our own price forecast.

## Done when
- [ ] A test with a saved FPL answer: the first run of an hour writes the file; a second run in the same hour writes nothing.
- [ ] The dry run passes, with `data/prices/` named.
- [ ] Step 2's `prices` table has tests, `as_of` included.
- [ ] The page shows "▲ tonight", "▼ tonight" and "locked", and sorts by price change. Tests prove it.
- [ ] The score: a test with fake hours and known changes.
- [ ] All tests pass. `docs/how-it-works.md`, `docs/design.md`, `CLAUDE.md` (what the collector saves) and the status table are updated.
- [ ] After the merge (watch list): one real run by hand. The first hour file exists, with one row per player.
- [ ] After the first night (watch list): the score shows the first night.

## Edge cases (read groups E and F of `docs/edge-cases.md`; add these)
- UK midnight is 00:00 UTC in winter and 23:00 UTC in summer. The score uses UK midnight.
- A locked player (`price_change_locked_until`) cannot change before that time.
- `price_change_calibrating` true: the forecast is not ready. Show no mark.
- Around a deadline, FPL may not answer for some minutes ("The game is being updated"). That hour stays missing.
- A new player mid-season: his first hour file starts his history.
- A field that FPL renames: empty columns and PROBLEM in the step 1 check (see chunk 1).
