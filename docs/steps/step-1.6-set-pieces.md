# Step 1.6: Set-piece takers in the daily file

**Result:** each day's players file saves FPL's order of penalty, corner and free-kick takers, so a change of taker during the season is kept.

**Status:** Planned (30 Nov 2026). Small. Build it soon: each day without it loses that day's orders.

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
- [ ] The collector saves the three columns as the last columns of the daily players file. A test proves it.
- [ ] The `players` table has the three columns. Rows from older files are empty. Tests prove it.
- [ ] A scratch run with live data: the orders match FPL's `bootstrap-static` for every player.
- [ ] All tests pass.
- [ ] The first real daily file with orders is saved. The step 1 check reports "Set-piece orders" OK.

## How to check
- `python -m src.fpl.collect.check`. Line "Set-piece orders": OK when, in each file with orders, each club has at most one player with order 1 for each kind.
  INFO lists clubs with no order 1 (FPL may not set one). INFO lists the older files with no orders.
- `python -m src.fpl.load.check`: the three columns exist, and each value is empty or a whole number from 1.
- Before the first daily file with orders, both checks report INFO "no set-piece orders yet". This is not a problem.

## Edge cases
- Group A of `docs/edge-cases.md` (availability): a first-choice taker who is injured. The order may not change at once. Step 4.3 decides how to use the second choice.
- Two players with order 1 at one club: report PROBLEM in the step 1 check (FPL data error, or a club with no clear taker).

## Out of scope
- No model change. Step 4.3 tests whether the order explains misses. A penalty-taker variant comes after that.
- No penalty xG from shot data. That needs Understat (a later step, see step 4.4 "Later").
