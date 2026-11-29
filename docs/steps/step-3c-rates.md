# Step 3c: Player rates

**Result:** For each player, the model gives his rates per 90 minutes: his share of team goals and assists, defensive points, bonus and saves.

**Status:** Done (29 Nov 2026). The check reports "all checks OK". The owner accepted the change on 29 Nov 2026: the Outputs get one column, `dc_prob_60_89` (see "Change of outputs").

**Depends on:** step 2, step 2b (past seasons) and step 2.1 (player codes, to join past seasons to this season).

## Inputs
- Step 2: `player_gameweeks` (the stats), `players` (position, player code), `gameweeks`.
- Step 2b: `past.player_gameweeks` and `past_players` (position) for the saved past seasons.
- Step 2.1: `player_code` joins this season to past seasons. Without it, the rates use this season only.

## Outputs (contract)
Python function `player_rates(as_of=None, data_dir)` in `src/fpl/model/rates/`. It returns a table (pandas DataFrame).
With `as_of`, it uses only data that existed at that time, as in step 2.

Use: `from src.fpl.model import rates`, then for example `rates.player_rates(as_of=load.deadline(13))`.

| Table | One row per | Columns |
|---|---|---|
| `player_rates` | player, as at a gameweek | player_id, as_of_gameweek, position, xg_share, xa_share, finishing_factor, dc_prob_90, **dc_prob_60_89**, bonus_90, saves_90, cards_90, minutes_sample |

- Rows: each player in the newest player list at `as_of`. `as_of_gameweek`: the first gameweek that is not finished (the next gameweek).
- `xg_share` and `xa_share`: the player's share of his team's xG and xA when he is on the pitch.
  "Team xG while on the pitch" = the team's xG in the match × his minutes ÷ 90.
- `finishing_factor`: goals ÷ xG for the player, pulled hard toward 1.0 (decided 29 Nov 2026).
  Research shows that most of the gap between goals and xG is luck, and that it repeats very little between seasons.
  **Result (29 Nov 2026): 1.0 for all players.** The test found no clear gain (see "Result"). The column stays.
- `dc_prob_90`: the chance to reach the defensive-contribution threshold in a full match.
- `dc_prob_60_89` (added and accepted by the owner, 29 Nov 2026): the same chance in a match of 60 to 89 minutes.
- `bonus_90`, `saves_90`: bonus points and saves per 90 minutes. Only goalkeepers have saves; others get 0.
- `cards_90`: card points lost per 90 minutes: yellow cards + 3 × red cards. FPL records a second-yellow red as one red card only.
- `minutes_sample`: all his minutes in the history (this season and the saved past seasons), with no weights.
- `dc_chance(dc_90, minutes, position)`: the formula behind both chances. Step 3d does not need it.

### Change of outputs (accepted by the owner, 29 Nov 2026)
`dc_prob_60_89` is new. Why it is necessary:
- Players taken off between 60 and 89 minutes reach the threshold less often than their minutes suggest.
  In 2025/26 they reached it 6.4% of the time (2,203 matches). The formula with their real minutes said 10.5%; with 65 minutes, 6.2%.
- Step 3d gives each minute bucket its own points. Without this column, step 3d must scale `dc_prob_90` itself, and it does not have the formula.
- Build-now rule 2: it is cheap and makes one rule for every bucket. In 1–59 minutes the chance is about 0 (0.2% in 2025/26): step 3d uses 0.

### Notes for step 3d
- Expected goals in a match = the team's expected goals (step 3a) × `xg_share` × minutes ÷ 90 × `finishing_factor`.
- Expected assists: `xa_share` is a share of team xA, not of team goals. FPL gives more assists than xA suggests:
  0.89 to 0.94 FPL assists per goal in 2022/23 to 2025/26, against 0.60 to 0.65 xA per xG.
  So expected assists ≈ team goals × FPL assists per goal × `xa_share` × minutes ÷ 90. Step 3d's back-test sets the number.
- The per-90 rates fit 60+ minute matches best. Real ÷ predicted, by bucket (past seasons, next gameweek):

| Rate | 1–59 minutes | 60–89 minutes | 90 minutes |
|---|---|---|---|
| xG | 1.21 | 0.95 | 0.97 |
| xA | 1.20 | 0.93 | 1.00 |
| Bonus | 0.46 | 0.98 | 1.05 |
| Saves (goalkeepers) | 1.25 | 0.69 | 0.99 |
| Card points | 2.01 | 0.99 | 0.87 |

  Substitutes get more xG per minute and half the bonus per minute. Step 3d can use these numbers per bucket. Its back-test decides.

## Method
1. **History.** Each player's matches in which he played (minutes > 0): this season and the saved past seasons, joined by player code.
   Matches he missed do not count: they say nothing about his rates (owner, 29 Nov 2026).
2. **Weights.** A match counts half after 20 newer matches that he played. An earlier season counts fully: 50% was not better, because the half-life already fades old matches.
3. **Rates come from xG and xA, not goals and assists.** Each rate = weighted sum ÷ weighted minutes (or team xG on the pitch).
4. **Shrinkage.** Each rate starts with a few matches at the average of his position:
   xG share and xA share 5 matches, bonus 20, saves 10, card points 20, defensive actions 2.
   So a player with 90 minutes in total gets a rate close to the position average: 90 minutes move it at most a third of the way to his own rate.
5. **Defensive contributions.** FPL counts clearances, blocks, interceptions and tackles (CBIT) for defenders, threshold 10.
   Midfielders and forwards also count recoveries (CBIRT), threshold 12. Goalkeepers get no points.
   - The data confirms both rules for 2025/26 and 2026/27 (every row, every position).
   - The count is his position's count now, also in past matches (a player who changes position keeps one rule).
   - The count in a match follows a negative binomial curve with mean = actions per 90 × minutes ÷ 90 and spread 8.
     `dc_prob_90` uses 90 minutes. `dc_prob_60_89` uses 65 minutes: this fits the real rate in 60–89-minute matches best.
6. **Finishing factor.** The step tests (goals + 40) ÷ (xG + 40) over all his saved matches with xG.
   It is used only if it lowers the error of projected goals by more than chance: 2 standard errors. Now it does not, so the factor is 1.0.
   - **Penalties:** FPL's xG includes penalties. All 59 matches with a missed penalty (all seasons) have xG of 0.79 or more (a penalty is 0.79 xG).
     The data has no penalty goals. So goals and xG both include penalties, and penalties add noise but no bias.
7. **Return from absence (owner, 29 Nov 2026):** tested, not used (see "Result").

### How the settings were chosen (past seasons 2023/24 to 2025/26)
`python -m src.fpl.model.rates.tune` repeats the test (about 3 minutes). Each deadline from GW5, the next 4 gameweeks.
Error: the typical error (RMSE) of each player's total. Lower is better.
- Half-life 10, 20, 40 matches and none, earlier seasons at 50% and 100%: xG errors from 0.2938 to 0.2973.
  20 matches at 100% is best or within 0.2% of the best for xG, xA, bonus, card points and defensive actions.
- Prior matches: xG 3.5, 5, 7 gave 0.2946, 0.2942, 0.2945. Bonus 10, 20, 40 gave 1.1463, 1.1436, 1.1478. Saves 5, 10, 20 gave 3.7020, 3.6839, 3.6910.
- Defensive actions: prior 2 matches. With 3, the top group was outside its range (predicted 45%, real 51%). With 1, a single match moves the rate half way.
- Spread 6, 8 and 12 give almost the same log loss in 90 minutes (0.5121, 0.5110, 0.5107). 8 with 65 minutes fits 60–89-minute matches best (0.1992).

## Result (29 Nov 2026)
**This season**, deadlines GW5 to GW11, each player's total over the next 4 gameweeks (2,508 player-deadlines with minutes this season).
Two runs: the repo's data (no player codes yet, so this season only), and a scratch copy with today's player codes (past seasons joined).

| Rate | Model (repo) | Model (with codes) | Season average |
|---|---|---|---|
| xG | 0.2522 | 0.2431 | 0.3535 |
| xA | 0.1599 | 0.1499 | 0.2600 |
| Bonus | 1.1055 | 1.0990 | 1.4994 |
| Saves | 3.3595 | 3.3340 | 3.6029 |
| Card points | 0.7066 | 0.6973 | 1.0757 |
| Defensive actions | 5.2389 | 4.9294 | 8.2129 |

**Past seasons** (2023/24 to 2025/26, 38,111 player-deadlines): the model beats the season average for every rate.
xG 0.2988 against 0.3625, xA 0.1777 against 0.2427, defensive actions 5.54 against 6.60.

**Finishing factor:** projected goals over the next 4 gameweeks.

| Season | With the factor (40 xG) | Without |
|---|---|---|
| 2023/24 | 0.5598 | 0.5616 |
| 2024/25 | 0.5164 | 0.5176 |
| 2025/26 | 0.5181 | 0.5176 |
| 2026/27 (with codes) | 0.4468 | 0.4429 |
| All | 0.5270 | 0.5276 |

- Lower in 2 of 4 seasons. The total gain is 1.1 standard errors (with codes; 1.3 without). Priors of 20 to 160 xG give 0.7 to 1.9. None reaches 2.
- So the factor is 1.0 for all players, as the "Done when" list says. The check tests it again each time.
- **Repeat test:** 1% of a player's first-half gap (goals − xG) repeats in the second half (166 players with 2+ xG in each half; seasons 17%, 2%, −15%).
  A player who scored 50% above his xG in the first half scored less than 1% above it in the second half. The rest is luck.

**Return from absence:** real xG + xA divided by the model's, in the first 3 matches back (past seasons, regular starters).

| Matches missed | Cases | Ratio | ± 2 standard errors |
|---|---|---|---|
| None (control) | 12,314 matches | 1.01 | 0.02 |
| 1 | 583 | 1.01 | 0.06 |
| 2–3 | 227 | 1.05 | 0.10 |
| 4–7 | 157 | 1.10 | 0.14 |
| 8+ | 57 | 0.96 | 0.26 |

- The model uses each player's own rate, with his real minutes and his team's real xG. Against that, returners are not lower.
- Step 3b.1's first look (10% to 15% lower per 90) compared raw rates. The model's shrinkage already removes the regression to the mean.
- A return effect (each season predicted with factors from the other two) made the error higher in all 3 seasons (0.1847 against 0.1833). It is not used.
- Minutes after an absence are a different question: step 3b.1 tests them.

**Defensive contributions** (2025/26 and this season, next gameweek): all groups with 50+ matches are inside their range.
Example: players given 45% in a 90-minute match reached the threshold 48% of the time (725 matches).

## Done when
- [x] Finishing factor: a back-test shows that it lowers the error of projected goals. If it does not, set it to 1.0 for all players and keep the column.
  It does not lower it by more than chance (1.1 standard errors; needs 2). Set to 1.0. The column stays.
- [x] Finishing factor: a repeat test (first half of a season against the second half) shows how much of the gap repeats. The check prints this number: 1%.
- [x] Back-test: rates "as of" each gameweek predict the next 4 gameweeks' xG and xA better than the season average does.
  This season and past seasons, xG and xA, and also bonus, saves, card points and defensive actions.
- [x] Return from absence: tested against players with no absence. Used only if it lowers the error. The check prints the result: not used.
- [x] Shrinkage works: a player with 90 minutes in total gets a rate close to the position average. 90 minutes move a rate 5% to 33% of the way.
- [x] All tests pass. The check reports "all checks OK". Tests: 298 pass (40 new).

## How to check
`python -m src.fpl.model.rates.check` (about 25 seconds). It prints:
- The settings.
- This season and past seasons against the season average: one row per rate.
- The finishing factor per season, and the repeat test per season.
- The return-from-absence table.
- A calibration table of the defensive-contribution chance, for 90-minute and 60–89-minute matches.
- One line per rule: OK, PROBLEM or INFO. Rules: no look-ahead, xG and xA against the season average (this season),
  other rates (this season), every rate (past seasons), finishing factor, repeat test, return from absence,
  defensive contributions, shrinkage, the current table.
- INFO lines: player codes missing, new players with no history, penalties in FPL's xG.

## Package
- `src/fpl/model/rates/model.py`: the history, the weights, the rates, the defensive-contribution chance, `player_rates`.
- `src/fpl/model/rates/backtest.py`: the back-test, the season average, the finishing, repeat and return tests, the calibration.
- `src/fpl/model/rates/tune.py`: repeats the tests that chose the settings. It saves nothing.
- `src/fpl/model/rates/check.py`: the check.
- `tests/model/rates/`: 40 tests with a small fake season (5 player roles) and fake past seasons.

## Out of scope
Minutes, opponents and FPL points. Penalty takers and set pieces come later.
New signings: step 3b.1 (29 Nov 2026) changed the start of the shrinkage. xG share, xA share, bonus and defensive actions now start
from the position's average × the price band's factor. See `docs/steps/step-3b.1-returns.md`.

## How to revise
You can change the method. Step 3d sees no difference if `player_rates` keeps its columns.
- The settings are in `Settings` at the top of `model.py`. A change after step 3d is a new variant (see "Testing a change" in `README.md`).
- Ideas if the Track record shows a need: a finishing factor (if the check's gain reaches 2 standard errors),
  rates per minute bucket (see "Notes for step 3d"), opponent strength for saves and bonus.
