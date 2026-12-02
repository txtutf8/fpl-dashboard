# Step 1.8: Your team (read live from FPL)

**Result:** the dashboard shows your FPL team: 15 players with their projections, the bank, selling prices, free transfers and the chips you have left.

**Status:** Built (2 Dec 2026). A new tab "Your team". 71 new tests with hand-made FPL answers. Dashboard only: it merges when its tests pass.
It is not on the hourly jobs' path. Done after the check by hand against the FPL app (watch list). Twelve changes to accept (below).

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

## Outputs (the contract)
`src.fpl.team` (sphere 1; nothing is saved). Step 6 uses it.
- `read_id(secret=None)`: the team ID from the app's secret, else the `FPL_TEAM_ID` environment variable. `None` when not set. `TeamError(BAD_ID)` when it is not a whole number.
- `fetch(team_id)` → `Answers`: FPL's answers, cleaned. No ID, name, rank or points.
  `history` (gameweek, bank, transfers, transfers_cost; bank in £0.1m), `chips_played` (name, gameweek), `last_gameweek`, `active_chip`,
  `squad_gameweek`, `picks` (player_id, slot, starting, captain, vice_captain), `transfers` (gameweek, time, player_in, cost_in),
  `price_history` (first squad only: gameweek, price), `settings` (sell_on_fee, max_saved, hit, chips: name, start, stop), `fetched_at`.
  Every failure raises `TeamError` with a fixed message: `NO_ANSWER`, `NO_TEAM` or `BAD_ID`.
- `build(answers, prices_now)` → `Team`: `squad` (player_id, slot, starting, captain, vice_captain, buy_price, bought, price_now, selling_price; £m),
  `bank`, `squad_value` (the 15 selling prices; `None` if one is unknown), `free_transfers` (count, for_gameweek, differs), `chips` (set, name, start, stop, status, used_in), `chips_left`.
  `last_gameweek`, `squad_gameweek`, `free_hit`, `fetched_at`. `prices_now`: player_id → price now in £m (the page uses step 2's newest player list).

## Changes to accept (2 Dec 2026)
1. **A third tab, "Your team"**, between Projections and Track record. The step says "a section"; the design's later "My team" tab is the place. The Track record stays last.
2. **A Wildcard or Free Hit keeps the saved free transfers, with no new one.** Source: the Premier League's example (14 Aug 2024): "four free transfers saved ahead of Gameweek 29 ... activate the Free Hit ... still have four free transfers for Gameweek 30".
   The step said "keeps the saved ones", not whether a new one comes. The check by hand settles it (watch list).
3. **FPL's own transfer cost re-syncs the count.** The history has FPL's cost of each gameweek's transfers. A cost above 0 means every free transfer was used: the next gameweek starts from 1.
4. **A gameweek where the rule's cost differs from FPL's cost is listed.** The page then says "Check the free transfers in the FPL app" and names the gameweek.
   Why: FPL can give a one-off top-up (everyone to 5 in GW16 of 2025/26, for AFCON). No rule knows it. Cheap, and the page says when it does not know.
5. **After a Free Hit at the last deadline, the squad, bank and buy prices are from the gameweek before.** That squad comes back. Free Hit transfers never count for a buy price
   (a player sold and bought back in the Free Hit keeps his old buy price).
6. **The first squad's buy price when he had no match in your first gameweek:** his newest earlier match, else his first later one. FPL's price per match can differ from the price at
   your deadline when a price change came in between (a team that started mid-season). The check by hand shows it.
7. **The price now is step 2's newest player list**, the price the Projections table shows. Not a live FPL price: the list can be up to a day old (the header shows the age).
   The selling price then follows the same list.
8. **The confidence label next to the range** ("range 1–9 · high"): the design's rule "a range and a confidence label on every number". A double gameweek shows "2 matches"
   (the sum has no range yet, step 3d.1). Files without ranges show none.
9. **`bootstrap-static` is read live** (1.8 MB, at most once in 10 minutes) for the sell-on fee, the most saved transfers and the chip sets. FPL's values of 1 Dec 2026 stand in for a missing field.
10. **Three more messages:** "FPL has no team with the ID in the app's secrets. Check the ID." (FPL's 404), "The team ID in the app's secrets is not a whole number. Check the ID.",
    and "Your team did not load: FPL's answer was not as expected. Try again later." None holds the ID or FPL's raw answer.
11. **A player step 2's list does not know** (a new player before the next daily file) shows as "Player 123", with "–" for prices and points, and the squad value shows "–".
12. **The line adds the read time:** "Read from FPL at 14:05 UTC." The answers are kept up to 10 minutes.

## Done when
- [x] Tests with hand-made FPL answers (no real manager's data in the repo): squad, bank, selling prices,
      free transfers (saved, the cap of 5, extra transfers, Wildcard and Free Hit), chips per half.
      (`tests/team/`, 56 tests; the hand-made answers are in `tests/team/fake_fpl.py`, with a team ID FPL does not have.)
- [x] With no secret, the page works and says how to add it. With a fake ID, the ID is not in the page's HTML. When FPL fails, the message shows and the rest works.
      (`tests/app/test_app_team.py`: the whole page in Streamlit's test runner; every element of every tab is searched for the ID.)
- [x] All tests pass. `docs/how-it-works.md`, `docs/design.md` and the status table are updated.
- [ ] After the merge, by hand (watch list): with your ID, the page matches the FPL app (the 15 players, bank, free transfers, selling prices, chips).

## Edge cases (read group E of `docs/edge-cases.md`; add these)
All are in `docs/edge-cases.md` (E12 to E18, F28, F36), each with a test.
- A team that started after GW1: its first gameweek is the start for prices and free transfers.
- A Free Hit gameweek: your squad returns the next gameweek. The page uses the squad before the Free Hit and says so.
- Just after a deadline, FPL may not answer for some minutes ("The game is being updated").
- A player in your squad whom FPL now hides (status `u`): show him, flagged. He is still in your squad.
- The start of a season: no history yet.
