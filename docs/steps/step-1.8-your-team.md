# Step 1.8: Your team (read live from FPL)

**Result:** the dashboard shows your FPL team: 15 players with their projections, the bank, selling prices, free transfers and the chips you have left.

**Status:** Planned (1 Dec 2026). After step 1.9. Dashboard only: it merges when its tests pass. It is not on the hourly jobs' path.

**Decision (1 Dec 2026):** the dashboard reads your team live from FPL. Your team ID is a secret of the app (`FPL_TEAM_ID` in Streamlit's secret settings).
No file in the repo holds your team, your name or your rank.
Reasons: the repo is public. FPL keeps your season's history, so nothing is lost if we do not save it. The step stays out of the hourly jobs.

**Depends on:** step 2 (`players`), step 3d (projections), step 5 (the dashboard), step 1.9 (prices). Only their Outputs.
Used by step 6a (best 11, captain, one move) and step 6b (plan to GW38 and chips).

## Inputs (FPL, public, no login)
- `entry/{id}/history/`: per gameweek `bank`, `value`, `event_transfers`, `event_transfers_cost`; `chips` played (name, gameweek).
- `entry/{id}/event/{gw}/picks/`: the 15 players at the last passed deadline, captain, bench order, active chip.
- `entry/{id}/transfers/`: each transfer's `element_in`, `element_in_cost` and gameweek (the buy prices).
- `element-summary/{player}/`: a player's price per gameweek (the buy price of a player in your first squad).
- `bootstrap-static`, `game_settings`: `transfers_sell_on_fee` (0.5) and `max_extra_free_transfers` (4, so at most 5 saved).
- Do not call `entry/{id}/`: it holds your name, team name, region and rank. Do not call `my-team/{id}/`: it needs your password.

## Limits of public data
- The squad is the squad at the last passed deadline. As far as we know, moves you make in the FPL app show only after the next deadline.
  The page says so. The first real use checks it (watch list).
- Free transfers are not in the public data. The page computes them from the history with FPL's rules.

## Three chunks

### 1. Read (`src/fpl/team/`, sphere 1)
- Fetch the four endpoints with `requests`. Pure functions turn the answers into tables. Nothing is written to a file.
- The ID comes from the app's secrets, or from the `FPL_TEAM_ID` environment variable for a local run.
  It never goes in a file, a log, an error message or the page.
- Keep the answers for 10 minutes (Streamlit's cache).
- The boundary test (`tests/test_spheres.py`) puts `src/fpl/team/` in sphere 1.

### 2. Compute
- **Bank:** the last row of the history.
- **Selling price** per player: the buy price comes from his newest transfer in. For a player from your first squad, it is his price in your first gameweek.
  If the price now is at or below the buy price, he sells at the price now. Else he sells at the buy price plus half the rise, rounded down to £0.1m.
- **Free transfers:** from the history, with FPL's 2026/27 rules: one more per gameweek, at most 5 saved, each extra transfer costs 4 points,
  and a Wildcard or Free Hit gameweek keeps the saved ones. Write the rule with its source (FPL's rules page).
- **Chips:** two sets, one per half (GW1–GW19 and GW20–GW38). The first set ends at the GW19 deadline. Show used and left per half.

### 3. Show (the dashboard)
- A "Your team" section: the starting 11 and the bench as at the deadline. For each player: next gameweek's points with the range,
  To GW38, FPL's flag and news, price, selling price, and step 1.9's "▲ tonight" or "▼ tonight".
- Above it: bank, squad value (selling), free transfers, chips left.
- A line: "Your team at the GW12 deadline. Moves you made since show after the next deadline."
- Never show your name, team name, rank or ID. Anyone with the app's link can see the squad, but not whose it is.
- No secret: the section says how to add it. FPL does not answer: "FPL did not answer. Try again later." The rest of the page works.

## How you add your team ID (once, after the merge)
1. In FPL, open the Points page. The ID is the number after `/entry/` in the address.
2. At share.streamlit.io, open the app's settings, then Secrets. Add the line `FPL_TEAM_ID = "<your ID>"`, and save.

## Done when
- [ ] Tests with hand-made FPL answers (no real manager's data in the repo): squad, bank, selling prices,
      free transfers (saved, the cap of 5, extra transfers, Wildcard and Free Hit), chips per half.
- [ ] With no secret, the page works and says how to add it. With a fake ID, the ID is not in the page's HTML. When FPL fails, the message shows and the rest works.
- [ ] All tests pass. `docs/how-it-works.md`, `docs/design.md` and the status table are updated.
- [ ] After the merge, by hand (watch list): with your ID, the page matches the FPL app (the 15 players, bank, free transfers, selling prices, chips).

## Edge cases (read group E of `docs/edge-cases.md`; add these)
- A team that started after GW1: its first gameweek is the start for prices and free transfers.
- A Free Hit gameweek: your squad returns the next gameweek. The page uses the squad before the Free Hit and says so.
- Just after a deadline, FPL may not answer for some minutes ("The game is being updated").
- A player in your squad whom FPL now hides (status `u`): show him, flagged. He is still in your squad.
- The start of a season: no history yet.
