# Step 4: Track record

**Result:** The system shows how good its projections were, and where it was wrong.

**Status:** Planned.

**Depends on:** steps 2 and 3d.

## Inputs
- Step 3d: `data/projections/gwNN.csv.gz` (frozen projections).
- Step 2: `player_gameweeks` (actual points), `players` (FPL's `ep_next` as a benchmark).

## Outputs (contract)
| Table | Content |
|---|---|
| `errors` | One row per player per gameweek: projected, actual, error, minute bucket projected vs actual, miss reason |
| `summary` | Per gameweek and overall: average error, bias, top-10 hit rate, FPL `ep_next` error |
| `calibration` | Per projection group (0–2, 2–4, 4–6, 6–8, 8+): average projected, average actual, count |
| `bias_by_position` | GK, DEF, MID, FWD: average error |
| `biggest_misses` | The largest errors, with reason |

Miss reasons (rules, in this order):
1. **Minutes and rotation:** the actual minute bucket differs from the most likely bucket.
2. **Injury after the deadline:** the player had a 75%+ chance at the deadline and played 0 minutes.
3. **Finishing luck:** goals and assists differ from xG and xA by 1 or more.
4. **Cards and other:** everything else.

## Two kinds of record
- **Live:** projections saved at real deadlines. This is the true record.
- **Back-test:** projections made afterwards for past gameweeks, with only data from before each gameweek.
  The dashboard labels these as "back-test".

## Done when
- [ ] Every table fills for each gameweek that has saved projections and results.
- [ ] A hand-checked example of 10 players matches the `errors` table.
- [ ] Live and back-test rows never mix.
- [ ] All tests pass. The check reports "all checks OK".

## How to check
`python -m src.fpl.record.check`. It prints the summary in plain English, for example "Average error: ±2.1 points. FPL's error: ±2.3."

## Out of scope
Changes to the model. This step only measures.

## How to revise
You can add new measures. The dashboard sees no difference if the existing tables keep their columns.
