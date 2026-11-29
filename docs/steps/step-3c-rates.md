# Step 3c: Player rates

**Result:** For each player, the model gives his rates per 90 minutes: his share of team goals and assists, defensive points, bonus and saves.

**Status:** Planned.

**Depends on:** step 2.

## Inputs
From step 2: `player_gameweeks`, `players`.

## Outputs (contract)
| Table | One row per | Columns |
|---|---|---|
| `player_rates` | player, as at a gameweek | player_id, as_of_gameweek, position, xg_share, xa_share, finishing_factor, dc_prob_90, bonus_90, saves_90, cards_90, minutes_sample |

- `xg_share` and `xa_share`: the player's share of his team's xG and xA when he is on the pitch.
- `dc_prob_90`: the chance to reach the defensive-contribution threshold in a full match.

- `finishing_factor`: goals ÷ xG for the player, pulled hard toward 1.0 (decided 29 Nov 2026).
  Research shows that most of the gap between goals and xG is luck, and that it repeats very little between seasons.
  So the factor moves away from 1.0 only with a lot of data (several seasons, from step 2b).
  Use goals and xG without penalties if the data allows it. Check if FPL's xG includes penalties.

## Method
- Rates come from xG and xA, not goals and assists.
- Players with few minutes move toward the average for their position (shrinkage).
- **Return from absence (owner, 29 Nov 2026):** test if rates are lower in the first matches after an absence, by its length (1, 2–3, 4–7, 8+ missed matches).
  A first look (step 3b.1's file) gave xG + xA per 90 about 10% to 15% lower in the first 3 matches back.
  Part of that is regression to the mean. So compare with players of the same rate who had no absence. Use a return effect only if it lowers the error.

## Done when
- [ ] Finishing factor: a back-test shows that it lowers the error of projected goals. If it does not, set it to 1.0 for all players and keep the column.
- [ ] Finishing factor: a repeat test (first half of a season against the second half) shows how much of the gap repeats. The check prints this number.
- [ ] Back-test: rates "as of" each gameweek predict the next 4 gameweeks' xG and xA better than the season average does.
- [ ] Return from absence: tested against players with no absence. Used only if it lowers the error. The check prints the result.
- [ ] Shrinkage works: a player with 90 minutes in total gets a rate close to the position average.
- [ ] All tests pass. The check reports "all checks OK".

## How to check
`python -m src.fpl.model.rates.check`. It prints the back-test error for the model and for the baseline.

## Out of scope
Minutes, opponents and FPL points. Penalty takers and set pieces come later.

## How to revise
You can change the method. Step 3d sees no difference if `player_rates` keeps its columns.
