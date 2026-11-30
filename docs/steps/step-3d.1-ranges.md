# Step 3d.1: A range and a confidence label for every projection

**Result:** Each projected match gets a range (10th to 90th percentile), a spread, a chance of 6+ points and a confidence label with its reason.
The expected points (`xpts`) do not change.

**Status:** Built (30 Nov 2026). The three changes from the plan and the rotation forwards' range line were accepted on 30 Nov 2026 (see "Open point").
Done after the first saved deadline file with ranges. Three changes from the plan, to accept in the pull request (see "Changes from the plan").

**Depends on:** steps 3a, 3b, 3b.2, 3c and 3d.

## Why (30 Nov 2026: "design for being wrong")
- No model is perfect. Two kinds of doubt exist:
  1. **Luck:** even a perfect model knows only the average. One player-match scores 1 or 13 points.
  2. **Model doubt:** some projections stand on little data: new signings, rotation players, players back from an absence.
- The optimizer (step 6) needs the ranges for "better in 7 of 10 simulations", the hit rule and the risk mode.
- The saved deadline files are frozen. Each deadline saved without ranges is a gameweek the Track record cannot use to test them. So build this soon.

## Inputs
- Step 3d: the `projections` table (bucket chances, points per bucket, parts).
- Step 3a: each team's expected goals for and against in the match.
- Step 3c: each player's shares, rates and `minutes_sample`.
- Step 3b, 3b.1, 3b.2: the minutes inputs (new player, absence, keeper rule).

## Outputs (contract): new columns in step 3d's `projections` table
| Column | Content |
|---|---|
| `xpts_sd` | The spread (standard deviation) of his points in the match. |
| `xpts_p10`, `xpts_p50`, `xpts_p90` | 10th, 50th and 90th percentile of his points in the match. |
| `p_6plus` | The chance of 6 or more points in the match (a "haul"). |
| `confidence` | `high`, `medium` or `low`: how much data the projection stands on. |
| `confidence_reason` | One short reason, for example "new signing", "back from an absence", "rotation", "few minutes". Empty for `high`. |

The saved files (`data/projections/<variant>/gwNN.csv.gz`) get the same columns from the next deadline on. Old files stay as they are.

What the columns mean (built 30 Nov 2026):
- `xpts_sd`: the spread of his points in the 2,000 draws of the match.
- `xpts_p10`, `xpts_p50`, `xpts_p90`: whole points. p10 is the smallest score with at least 10% of the draws at or below it.
- The range `xpts_p10` to `xpts_p90` includes both ends. Points are whole numbers, so it holds about 93% of the draws, not 80%.
- `confidence_reason`: `new player`, `absence`, `few minutes` or `rotation`. Empty for `high`.
- `gwNN.meta.json` also holds the simulation's settings (draws, seed) and the label's limits.

Step 3b's `minute_probs` gets three columns for the label: `history_matches`, `absence_len`, `match_back` (see step 3b's "Change of outputs (step 3d.1)").

## Method
1. **Simulate each match at team level first, then the players** (for example 2,000 draws).
   - Team goals for and against from step 3a. Then his minutes bucket, then his goals, assists, clean sheet, bonus, cards and saves, given the team's goals.
   - Team first, so teammates' points move together (a clean sheet helps a whole defence). Step 6 needs this for team totals.
   - The mean of the draws must equal `xpts` (within a small tolerance). If not, the simulation is wrong: the check reports PROBLEM.
2. **Confidence label:** simple rules first, for example:
   - `low`: no history (new signing), in the first 3 matches after an absence, or fewer than 450 minutes of history.
   - `medium`: rotation (a chance of 60+ minutes between 30% and 70%).
   - `high`: everything else.
   - Tune the limits on the back-test (below).
3. **No variant needed:** `xpts` does not change. Only columns are added. A test checks that `xpts` is the same as before.

## As built (30 Nov 2026)
### The simulation (`ranges.py`)
1. **Team first.** Each club's goals in a match: one Poisson draw per club per match. All its players use the same draws.
2. **Minutes bucket** from step 3b's chances.
3. **Goals and assists.** Each team goal is his goal, his assist, or neither. The chances are the engine's goals and assists rates.
4. **Goals conceded on the pitch.** Each opponent goal falls in his minutes with the chance minutes ÷ 90. Clean sheet: 60+ minutes and no such goal.
5. **Saves, defensive points, cards** with the engine's chances. Cards: one yellow card.
6. **Bonus follows returns** (goals; assists and GK/DEF clean sheets). The table comes from past seasons (`bonus.json`).
   - Each player's chances are fitted so that his mean bonus is the engine's.
   - If his returns give less bonus than the engine expects, the rest comes in matches with no return (for example a keeper's saves).
7. **Summary** per match: spread, p10, p50, p90, the chance of 6+ points. Fixed seed: the same inputs give the same ranges.
- Every part keeps the engine's expected value. So the mean of the draws is `xpts`, except for chance.
- Time: about 7 seconds for today's table (17,550 matches). `value()` skips the ranges.

### The bonus table (`bonus.json`, past seasons 2022/23 to 2025/26, 43,225 player-matches)
Chance of any bonus. Rows: goals. Columns: other returns (assists, and a clean sheet for GK and DEF).

| Position | 0 goals: 0 / 1 / 2+ other | 1 goal: 0 / 1 / 2+ other | 2+ goals |
|---|---|---|---|
| GK | 3% / 43% / 80% | – | – |
| DEF | 0.5% / 29% / 82% | 42% / 89% / 98% | 94%+ |
| MID | 0.6% / 20% / 76% | 59% / 93% / 97% | 99%+ |
| FWD | 0% / 7% / 72% | 67% / 93% / 98% | 100% |

`python -m src.fpl.model.points.tune --bonus` makes it again. The check reports INFO when the saved past seasons change.

### The labels (`confidence.py`), in this order
| Label | Reason | Rule |
|---|---|---|
| low | new player | No match in the history (this season and the saved past seasons). |
| low | absence | He is out now, or this is one of his first 3 matches back (step 3b.1's absence). |
| low | few minutes | Fewer than 450 minutes in the history, and a 20%+ chance to play. |
| medium | rotation | A 30% to 70% chance of 60+ minutes. |
| high | (empty) | Everything else. |

### Changes from the plan (to accept in the pull request)
1. **The range holds about 93%, not 80%.** Points are whole numbers. A range of whole points includes both ends, so it holds more.
   The check compares the real share with the simulation's own share, within 2 points (plus chance). It also prints both numbers.
2. **"Few minutes" needs a 20%+ chance to play.** With the plan's rule, 40% of all rows were "few minutes".
   Most were bench players: their projections are near 0, and so are their errors. Low had less error than high (1.25 against 2.40).
3. **The labels are compared at the same projected points.** A low row is compared with high rows of the same projection band
   (below 0.5, 0.5–1.5, 1.5–3, 3–4.5, 4.5+). Raw errors mostly measure the size of the projection.
   Both are shown. Raw: low 1.96, high 1.77. Same projected points: low 1.96, high 1.87 (+5%).
- One change of outputs in step 3b: three label columns (see its file). The chances do not change.
- Bonus by returns was not in the plan. Without it the spread was 9% too small (spread 1.74, real error 1.92 points).

## Result (back-test, 30 Nov 2026)
90,460 player-gameweeks: 2023/24 to 2025/26 and 2026/27 GW1 to GW11, each projected at its deadline.

**The mean.** The mean of the draws is `xpts` + 0.0002 points (chance error 0.0001). Largest gap in a row: 3.1 chance errors.

**The spread.** The simulation's spread is 1.89 points. The real typical error is 1.92. Without the bonus link: 1.74.

**The range** (real points inside p10 to p90):

| Position | high: expected / real | medium | low |
|---|---|---|---|
| GK | 95.7% / 96.0% | 91.8% / 91.8% (61 rows) | 93.9% / 94.1% |
| DEF | 93.8% / 93.6% | 91.6% / 91.6% | 92.6% / 92.1% |
| MID | 93.4% / 93.8% | 91.0% / 90.1% | 92.4% / 92.6% |
| FWD | 92.8% / 94.6% | **90.5% / 87.6%** (1,342 rows, floor 88.1%) | 92.0% / 93.5% |

All rows: expected 93.3%, real 93.4%. By projection: below 0.5 points 96.1% / 97.2%; 3–4.5 points 88.1% / 86.0%; 4.5+ 85.7% / 82.6%.

**Hauls** (6+ points): predicted 7.2%, real 7.0%. All 7 groups of `p_6plus` are inside their range.

| p_6plus | Rows | Predicted | Real |
|---|---|---|---|
| 0–10% | 65,755 | 2.1% | 1.9% |
| 10–20% | 13,673 | 14.6% | 14.7% |
| 20–30% | 7,822 | 24.3% | 25.2% |
| 30–40% | 2,632 | 33.9% | 33.9% |
| 40–50% | 499 | 43.4% | 44.1% |

By position: DEF 9.1% predicted, 8.5% real (the engine's clean sheets are 5% high, step 3d). FWD 7.9% and 7.9%. MID 5.8% and 6.0%. GK 5.9% and 5.8%.

**The labels** (back-test, next gameweek):

| Label | Share | Typical error | High rows at the same projections |
|---|---|---|---|
| high | 70% | 1.77 | 1.77 |
| medium | 10% | 2.72 | 2.67 (+2%) |
| low | 20% | 1.96 | 1.87 (+5%) |

By reason: absence 11,236 rows (projected 1.13, real 1.06); few minutes 6,168 (1.19, 1.24); new player 932 (0.69, 0.76); rotation 9,089 (2.27, 2.28).

**Today's table** (30 Nov 2026, GW13): 58% high, 17% medium, 25% low (114 absence, 53 few minutes, 1 new player).
Examples: Haaland 5.2, range 1–13, 42% chance of 6+, high. Gabriel 4.5, range 0–8, high. Saka (back 20 Dec) GW16: 4.6, range 0–12, low (absence).
Over all gameweeks to GW38: 47% high, 31% medium, 22% low. Far ahead, the minutes move toward each player's long-run role, so more rows are "rotation".

### What the result shows
- **The range is right where the projection is right.** The top end is not: players projected 3+ points score above the range more often.
  The engine projects them too low (step 3d's calibration). That is the planned top-end challenger variant, not a range problem.
- **Rotation forwards** (FWD, medium): the engine projects them 9% too low (2.50 against 2.73 real). Their real points pass the range more often.
- The labels mean something, but not much: low has 5% more error than high at the same projections. Most doubt is already in the range:
  a returning player's minutes chances are spread, so his range is wide.

## Open point: rotation forwards' range (accepted 30 Nov 2026, until GW20)
The check reports PROBLEM "Ranges (back-test), FWD medium": 87.6% inside, floor 88.1% (1,342 rows). Two choices:
1. **Accept the line** until a re-test. The cause is the engine's mean, not the range. Proposed entry for `config/accepted.json`:
   check `src.fpl.model.points.check`, rule `Ranges (back-test), FWD medium`, reason "The engine projects rotation forwards 9% too low
   (2.50 against 2.73 real), so their points pass the range more often. A fix of the mean is a variant.", until GW20.
2. **Fix the mean** as a challenger variant (for example more goals for forwards in 1–59 minutes). This changes `xpts`, so it is not step 3d.1.

**Decision (30 Nov 2026):** choice 1. The line is in `config/accepted.json` until GW20's results are saved. The miss is 0.5 points and its cause is the mean.
Test the mean fix together with the top-end challenger. After GW20 the line is a PROBLEM again: re-test, then fix it or renew the entry.

## Done when
- [ ] Back-test (past seasons, next gameweek): about 80% of real points fall between `xpts_p10` and `xpts_p90`, for each position and each confidence label (inside a range the check prints).
  Built: the share is the simulation's own share (about 93%, change 1). 11 of 12 groups are inside. FWD medium (87.6%, floor 88.1%): accepted until GW20.
- [x] `p_6plus` is calibrated in groups (as in step 3b). All 7 groups.
- [x] The error is larger for `low` than for `high`. Low 1.96 against high 1.87 at the same projections (+5%); raw 1.96 against 1.77.
- [x] `xpts` is unchanged (test). The parts still add up to `xpts`. The hand examples still match to 0.0001.
- [ ] The next saved deadline file has the new columns. After the merge: the next refresh before the GW13 deadline, or the GW14 file.
- [ ] All tests pass. The step 3d check reports "all checks OK", with the new rules. Tests: 576 pass (30 new). The check: all checks OK, with FWD medium as an accepted INFO line until GW20.

## How to check
`python -m src.fpl.model.points.check` (about 2.5 minutes). New lines:
- "Bonus table (ranges)": made from the saved past seasons.
- "Ranges: the mean of the draws against xpts": OK when the gap is within chance.
- "Ranges (back-test)": the real share inside the range against the simulation's share. One PROBLEM line per group outside.
- "Ranges at the top end" (INFO): projections of 3+ points, when outside.
- "Hauls (back-test)": `p_6plus` in groups.
- "Confidence labels (back-test)": low against high at the same projections.
- "Saved projections without ranges" (INFO): files saved before this step.
- "Current table": the share of each label. The top 10 shows each range and label.

## Package
- `src/fpl/model/points/ranges.py`: the simulation. `bonus.json`: the bonus table.
- `src/fpl/model/points/confidence.py`: the label rules.
- `src/fpl/model/points/engine.py`: `with_ranges()`; `project(..., ranges=False)` for `value()`.
- `src/fpl/model/points/save.py`: the contract checks of the new columns; old files stay valid; the meta file.
- `src/fpl/model/points/backtest.py`: the label inputs at past deadlines, `add_ranges()`, the measures. `tune.py --bonus`.
- `src/fpl/model/points/check.py`: the new rules.
- `src/fpl/model/minutes/model.py`: `absence_columns()` and the three label columns.
- Tests: `tests/model/points/test_points_ranges.py`, new cases in `test_points_check.py`, `test_points_save.py`, `tests/model/minutes/test_minutes_model.py`.

## Out of scope
- The dashboard's display of ranges and labels: step 11 (dashboard v2). Step 5's page does not show them yet (not built here).
- The Track record's check of ranges on live data: step 4.2.
- A range for a gameweek's sum in a double gameweek: each match has its own range. Step 6 simulates sums.
- Model doubt beyond luck (for example wider ranges for low rows): the back-test shows no need yet (low's range holds its share).

## How to revise
- The ranges do not change `xpts`, so a change of the simulation or the labels needs no variant. Record it in this file and in the meta files.
- New past seasons: `python -m src.fpl.model.points.tune --bonus`. It changes only the ranges of later files.
- Label limits: change `confidence.py`. The check shows whether low still has more error than high.
- Step 4.2 tests the ranges on saved files. If live coverage is off, revise here.
