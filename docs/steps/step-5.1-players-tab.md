# Step 5.1: Hide players FPL hides, and show ownership

**Result:** the dashboard shows only players you can pick in FPL, and the Players list shows how many managers own each one.

**Status:** Built (30 Nov 2026, #43). The first build of the "finished version first" order (`docs/plan.md`). Dashboard only: it merges when its tests pass.
Real data, 30 Nov 2026: the table holds 569 players, and the switch shows the other 106. All tests pass. Eight choices to accept: see the end.

**Depends on:** step 2 (`players`: `status`, `selected_by_percent` from the daily file), step 5 (the dashboard). Only their Outputs.

## Why
- On 30 Nov 2026 the spot check showed Uche (Crystal Palace). FPL's app does not list him: FPL marks him "can't be selected" (he returned to Getafe in July).
- 106 of FPL's 675 players are like this. In the saved FPL answer, `can_select` is false for exactly the players with status `u` (unavailable), so the daily file's `status` is enough.
- The design sketch's Players tab shows "Owned". The daily file has it (`selected_by_percent`); the dashboard does not show it yet.

## Two chunks

### 1. Hide players FPL hides
- The Projections table, the value column's replacement player and the spot check leave out players with status `u`.
- A small switch under the table, "Show players FPL hides (N)", shows them again, greyed, with FPL's news.
- The model and the Track record do not change: they keep every player (a player can come back).
- The spot check picks only from players who can be selected and have played this season or are owned by at least 0.1% of managers.

### 2. Ownership
- A new column "Owned": `selected_by_percent` from the newest daily file, for example "61%".
- It sorts like the other columns.

## Done when
- [x] With the real data, the Projections table holds 569 players (675 minus 106), and the switch shows the other 106. Local run, 30 Nov 2026 (see "Result").
- [x] The spot check never picks a player with status `u`, or one with 0 minutes and under 0.1% ownership. A test proves it (`tests/app/test_app_players.py`: 200 seeds, never a left-out player).
- [x] The "Owned" column shows and sorts. A test proves it (the order, the text, ties, unknown last, the column in the HTML, and a sort on the whole page).
- [x] All tests pass. `docs/how-it-works.md`, `docs/design.md` and the status table are updated.

## Result (30 Nov 2026, local run with the repo's data)
- The newest player list: 675 players, 106 with status `u`. In the GW13 deadline copy, `can_select` is false for exactly these 106 (checked again in this build).
- The table: 569 rows. With the switch: 675 rows, 106 greyed. The switch reads "Show players FPL hides (106)".
- The value column is the same for the 569 players: replacements GK Walton (44.4 points, £4.4m), DEF Thomas (63.1, £4.0m), MID Schlager (63.1, £4.9m), FWD Delap (60.9, £5.3m).
  No hidden player was a replacement before: they all have a 0% chance to play. The new rule makes it sure.
  Largest gap against step 3d's own value table: 0.00001 points (the noise between two model runs).
- Sort by Owned: Haaland 76%, Rogers 54%, De Cuyper 51%, Groß 50%, Calafiori 47%.
- The spot check picks from 518 of 675 players (462 played this season). Uche: hidden, so never picked. 38 of the 106 hidden players are owned by 0.1% or more (for example A.García, 1.0%): ownership alone does not keep them out.
- The first page load is faster: one model run less (17.5 s against 24 s, one local run each).

## Edge cases
- A player's status changes from `u` back to available (a loan ends early): he shows again from the next daily file. Tested (the same player, status `u` and then not).
- The replacement player for "Pts per extra £m" must also be selectable. Tested: with the DEF replacement hidden, the next regular DEF becomes the replacement.
- New in `docs/edge-cases.md`: A7 (the dashboard part) and A22 (a loan ends early).
- Found in this build: after a code change, the table kept its old CSS until the app restarted (it is made once per server).
  So the greyed rows' news would not wrap on Streamlit Cloud until a reboot. Fixed: the page makes the table again after a code change, as it clears the slow tables. A test keeps the line.

## Choices to accept
1. **"Owned" comes from the newest player list (step 2), as price and status do.** The step says "the newest daily file". A deadline copy that is newer than the daily file wins.
   Reason: one list for every column. Ownership and status then come from the same save.
2. **"Sorts like the other columns": a sort choice, "To GW38" or "Owned", highest first.** The table had one fixed sort (To GW38). No other column sorts.
   Ties sort by To GW38. A player with no ownership number goes last. Other columns can join the choice later.
3. **The value table runs step 3d's own rule (`value_table`) on the players you can pick.** Before: `points.value()` on every player.
   Reason: the replacement is then a player you can pick, by rule. The model does not change. The page also saves one model run (about 7 seconds).
4. **Players FPL hides show in their sort place.** By To GW38 they come last (0 points). The search finds them.
   An empty search says how many hidden players match, and points to the switch. Reason: without it, "Uche" gives "No player matches", which looks like a fault.
5. **The switch's number is the total (106), not the number for the filter.** Reason: a fixed label; the line under an empty search gives the number for the search.
6. **A hidden player's row:** grey cells, "Hidden by FPL: <FPL's news>" under the name, "–" for value, no captain line. You cannot pick him, so a value means nothing.
7. **"Owned" format:** a whole number from 10% ("61%"), one decimal below ("4.5%", "0.0%"). The column sits next to Price: both are FPL's facts, before the model's numbers.
8. **"Played this season" = minutes in this season's saved gameweeks (step 2).** A list with no ownership column counts minutes only.
