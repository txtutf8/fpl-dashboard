# Step 3d: Points engine

**Result:** Projected FPL points for every player in every remaining gameweek, saved before each deadline.

**Status:** Planned.

**Depends on:** steps 2, 3a, 3b, 3c.

## Inputs
- Step 3a: `match_predictions`.
- Step 3b: `minute_probs`.
- Step 3c: `player_rates`.
- Step 2: `players`, `fixtures` (price, position, opponent).

## Outputs (contract)
| Output | Content |
|---|---|
| `projections` table | player_id, made_for_gameweek, target_gameweek, fixture_id, opponent_team_id, home, p_0, p_1_59, p_60_89, p_90, pts_appearance, pts_goals, pts_assists, pts_clean_sheet, pts_defensive, pts_bonus, pts_deductions, xpts |
| `data/projections/gwNN.csv.gz` | The `projections` table, saved before the GW**NN** deadline. Frozen after the deadline. |
| `value` table | player_id, made_for_gameweek, xpts_to_gw38, replacement_xpts, replacement_price, pts_per_extra_m, captain_share, pts_per_extra_m_with_captain |

`value` uses the "points per extra £m" rule in CLAUDE.md. Replacement = the best cheap player at the same position who starts most games.

## Method
- For each minute bucket, compute the points with the FPL scoring rules for the position.
- Weight each bucket's points by its chance. Add the parts to get `xpts`.
- Clean sheets, 2 appearance points and goals-conceded deductions count only at 60+ minutes.
- A double gameweek gives one row per fixture.

## Done when
- [ ] Five hand-calculated examples match the engine to 0.01 points (one per position, one double gameweek).
- [ ] The parts add up to `xpts` for every row.
- [ ] The Action saves `data/projections/gwNN.csv.gz` in the deadline window, and this step's check confirms it was saved before the deadline.
- [ ] Back-test on past gameweeks: our average error is shown next to FPL's `ep_next` error.
- [ ] All tests pass. The check reports "all checks OK".

## How to check
`python -m src.fpl.model.points.check`. It prints the hand examples, the back-test error and FPL's error.

## Out of scope
The optimizer (best team, transfers, chips). Market prices.

## How to revise
You can change the scoring of a part. Steps 4 and 5 see no difference if `projections` keeps its columns.
If FPL changes its scoring rules, update this step only.
