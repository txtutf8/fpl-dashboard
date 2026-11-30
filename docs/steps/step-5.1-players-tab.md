# Step 5.1: Hide players FPL hides, and show ownership

**Result:** the dashboard shows only players you can pick in FPL, and the Players list shows how many managers own each one.

**Status:** Planned (30 Nov 2026). The first build of the "finished version first" order (`docs/plan.md`). Dashboard only: it merges when its tests pass.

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
- [ ] With the real data, the Projections table holds 569 players (675 minus 106), and the switch shows the other 106.
- [ ] The spot check never picks a player with status `u`, or one with 0 minutes and under 0.1% ownership. A test proves it.
- [ ] The "Owned" column shows and sorts. A test proves it.
- [ ] All tests pass. `docs/how-it-works.md`, `docs/design.md` and the status table are updated.

## Edge cases
- A player's status changes from `u` back to available (a loan ends early): he shows again from the next daily file.
- The replacement player for "Pts per extra £m" must also be selectable.
