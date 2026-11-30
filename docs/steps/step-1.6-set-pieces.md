# Step 1.6: Set-piece takers in the daily file

**Result:** each day's players file saves FPL's order of penalty, corner and free-kick takers, so a change of taker during the season is kept.

**Status:** Built (30 Nov 2026). Done after the first real daily file with orders (the first collector run after 03:00 UTC after the merge).

**Depends on:** steps 1 and 2. Used later by step 4.3 (driver B4, B5) and a possible penalty-taker variant.

## Why
- A penalty is worth about 0.78 xG, and about 0.29 penalties per match were given in 2023/24 (`docs/literature.md`, finding 8).
  For a team's taker that is about 0.11 xG per match: about 0.55 points for a midfielder, 0.45 for a forward.
- The model already counts the penalties a player took in the past. It misses a new taker. Only the order shows the change on the day it happens.
- FPL publishes the order in `bootstrap-static`. The deadline copies hold it, but only on deadline days. The daily file does not hold it.
- Past seasons (step 2b) hold one value per season, from the end of the season. So they cannot show when a taker changed.
- Build-now rule 1: data that is lost if we do not save it.

## Inputs
- FPL's `bootstrap-static`, `elements`: `penalties_order`, `corners_and_indirect_freekicks_order`, `direct_freekicks_order`.
  Each is a whole number (1 = first choice) or empty. Checked 30 Nov 2026: the fields exist in step 2b's `players_raw` for 2025/26.

## Outputs (contract)
- **Step 1:** `data/daily/YYYY-MM-DD.csv.gz` gets three new columns after `code`, in this order:
  `penalties_order`, `corners_and_indirect_freekicks_order`, `direct_freekicks_order`. Empty when FPL gives none.
  They are the last columns, so the older columns keep their place.
- **Step 2:** the `players` table gets the same three columns (whole numbers, empty allowed). Rows from deadline copies take them from the copy.
  Rows from older daily files (before this step) stay empty. The loader never guesses an order.

Rules:
- The time limit (`as_of`) applies as usual: an order is news, unlike the player code. A row shows the order saved in that file.
- The `_text` fields (free text) are not saved. They are often empty.

## Package
No new package. The step changes step 1 and step 2:
- `src/fpl/collect/`: the collector saves the three columns. The check gets one new rule, "Set-piece orders".
- `src/fpl/load/`: the `players` table gets the three columns. The check gets one new rule.
- `tests/collect/`, `tests/load/`: new tests.

## Done when
- [x] The collector saves the three columns as the last columns of the daily players file. A test proves it.
- [x] The `players` table has the three columns. Rows from older files are empty. Tests prove it.
- [x] A scratch run with live data: the orders match FPL's `bootstrap-static` for every player.
- [x] All tests pass.
- [ ] The first real daily file with orders is saved. The step 1 check reports "Set-piece orders" OK.

## Scratch run (30 Nov 2026)
The collector ran on live FPL data into a copy of `data/`, as the first run of 1 Dec 2026.
- 675 of 675 players: the three orders in the daily file match FPL's `bootstrap-static`. 0 differences.
- The deadline copy of GW13 (saved by the same run) gives the same orders in step 2's `players` table.
- Filled values: penalties 64 players, corners and indirect free kicks 95, direct free kicks 72.
- Each of the 20 clubs has exactly one first-choice taker (order 1) for each kind.
- The 2,023 rows from the older daily files have no orders. The loader did not fill them.
- Step 1 check: "Set-piece orders" OK, and INFO for the 3 older files. Step 2 check: OK, and INFO for the 3 older lists. No PROBLEM.

## Choices made while building (30 Nov 2026)
1. **A file without orders after the first file with orders is a PROBLEM** in the step 1 check. The plan did not say this.
   Reason: it is the same rule as the player codes (step 2.1). It shows at once if the collector stops saving the orders.
2. **Clubs with no first-choice taker: the newest file only.** The INFO line names the clubs in the newest file.
   Reason: one line stays short. A gap in an older file is old news.
3. **Club names in the check come from the same day's season file.** If that file is missing, the line says "club N".
4. **The step 2 check counts lists, not rows.** Most players have no order in every list, so a count of empty rows says nothing.
   The OK line gives "N of M saved player lists have orders". The INFO line names the older lists with none.

## How to check
- `python -m src.fpl.collect.check`. Line "Set-piece orders": OK when, in each file with orders, each club has at most one player with order 1 for each kind.
  INFO lists clubs with no order 1 (FPL may not set one). INFO lists the older files with no orders.
- `python -m src.fpl.load.check`: the three columns exist, and each value is empty or a whole number from 1.
- Before the first daily file with orders, both checks report INFO "no set-piece orders yet". This is not a problem.

## Edge cases
- Group A of `docs/edge-cases.md` (availability): a first-choice taker who is injured. The order may not change at once. Step 4.3 decides how to use the second choice.
- Two players with order 1 at one club: INFO in the step 1 check, not PROBLEM (review, 30 Nov 2026). FPL does this at times:
  past seasons' lists had two first-choice corner takers at 2 clubs (2023/24) and two direct free-kick takers at 2 clubs (2024/25).
  A PROBLEM would turn the hourly run red for weeks over FPL's own choice. Step 4.3 decides how to use two takers.

## Out of scope
- No model change. Step 4.3 tests whether the order explains misses. A penalty-taker variant comes after that.
- No penalty xG from shot data. That needs Understat (a later step, see step 4.4 "Later").
