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
| `summary` | Per variant, per gameweek and overall: average error, bias, top-10 hit rate, FPL `ep_next` error |
| `variant_comparison` | Each challenger against `main`, on the same players and gameweeks: error difference, the share of gameweeks it was better, and its calibration |
| `calibration` | Per projection group (0–2, 2–4, 4–6, 6–8, 8+): average projected, average actual, count |
| `bias_by_position` | GK, DEF, MID, FWD: average error |
| `biggest_misses` | The largest errors, with reason |
| `luck` | One row per player, for the season so far: goals − xG, assists − xA, points − projected points, and for each gap a luck score (see below) |

Miss reasons (rules, in this order):
1. **Minutes and rotation:** the actual minute bucket differs from the most likely bucket.
2. **Injury after the deadline:** the player had a 75%+ chance at the deadline and played 0 minutes.
3. **Finishing luck:** goals and assists differ from xG and xA by 1 or more.
4. **Cards and other:** everything else.

## How to measure luck (decided 29 Nov 2026)
1. **The gap:** what happened − what was expected. For example goals − xG.
2. **The luck score:** the gap ÷ the normal spread by chance. For goals, the spread is about √xG.
   Example: 9 goals from 5.0 xG gives +4 ÷ 2.2 = +1.8. A score above +2 or below −2 is rare for one player.
   But with 600 players, some players always look lucky by chance. Show this with the score.
3. **Simulation:** replay the player's chances many times with their xG. The share of replays with this many goals or more = the chance that luck alone explains it.
4. **Repeat test:** compare the first half of a season with the second half. Skill repeats. Luck does not. The check prints how much repeats.

Points luck is split by part: minutes, finishing, assists, clean sheets and bonus. This is the same split as the miss reasons.

## Two kinds of record
- **Live:** projections saved at real deadlines. This is the true record.
- **Back-test:** projections made afterwards for past gameweeks, with only data from before each gameweek.
  The dashboard labels these as "back-test".

All tables have a `variant` column.

## Done when
- [ ] With two variants, every table fills for both, and `variant_comparison` compares them on the same rows.
- [ ] The `luck` table fills for each player with minutes this season. Luck scores use the rule above.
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
