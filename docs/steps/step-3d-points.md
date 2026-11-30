# Step 3d: Points engine

**Result:** Projected FPL points for every player in every remaining gameweek, saved before each deadline.

**Status:** Built (29 Nov 2026). The check reports "all checks OK". Done after the job saves the first projections (before the GW13 deadline, if the pull request is merged by then): run the check again.
Two changes to the planned Outputs, accepted on 29 Nov 2026 (see "Change of outputs"). One rule in the plan was wrong (see "Changes from the plan").

**Depends on:** steps 2, 2b, 3a, 3b and 3c.

## Inputs
- Step 3a: `match_predictions`. The curve is plain Poisson (step 3a.1), so the engine gets the chance of any number of goals conceded from the expected goals.
- Step 3b: `minute_probs`. The chances are for one match; in a double gameweek they apply to each match.
  `minutes_1_59` and `minutes_60_89` give each bucket's minutes.
- Step 3c: `player_rates`. `dc_prob_60_89` gives the defensive-contribution chance in a 60–89-minute match; in 1–59 minutes the engine uses 0.
- Step 2: `players` (club, position, price; the newest list), `gameweeks` (deadlines).
- The back-test only: steps 2b (real points of past seasons), and the back-test code of steps 3a, 3b and 3c (see "Exception to the contract rule").

## Outputs (contract)
| Output | Content |
|---|---|
| `projections` table | variant, player_id, made_for_gameweek, target_gameweek, fixture_id, opponent_team_id, home, p_0, p_1_59, p_60_89, p_90, pts_appearance, pts_goals, pts_assists, pts_clean_sheet, **pts_saves**, pts_defensive, pts_bonus, pts_deductions, **pts_1_59, pts_60_89, pts_90**, xpts, and from step 3d.1: xpts_sd, xpts_p10, xpts_p50, xpts_p90, p_6plus, confidence, confidence_reason (see `step-3d.1-ranges.md`) |
| `data/projections/<variant>/gwNN.csv.gz` | The `projections` table for one variant, saved before the GW**NN** deadline. Frozen after the deadline. |
| `data/projections/<variant>/gwNN.meta.json` | Save time, deadline, gameweek, variant, role, its settings, row count. The check uses the save time. |
| `config/variants.json` | The variants: name, role (main or challenger), start gameweek, one-line description, active, settings. Max 4 active: 1 main, 3 challengers. |
| `value` table | player_id, made_for_gameweek, xpts_to_gw38, replacement_xpts, replacement_price, pts_per_extra_m, captain_share, pts_per_extra_m_with_captain |

Use: `from src.fpl.model import points`, then `points.projections()` (main, now) or `points.projections(as_of=load.deadline(14), variant="main")`, and `points.value()`.

What the columns mean:
- `made_for_gameweek`: the gameweek of the next deadline at the time (the first deadline at or after `as_of`).
- `target_gameweek`: the gameweek of the match. Only matches from `made_for_gameweek` on. One row per match: a double gameweek gives two rows, a blank gameweek none.
- `home`: 1 at home, 0 away.
- `p_0` to `p_90`: step 3b's chances for this match.
- `pts_*` parts: expected points of each part. They add up to `xpts`.
- `pts_deductions`: cards and goals conceded (negative).
- `pts_1_59`, `pts_60_89`, `pts_90`: the points he scores if he plays that long. `xpts` = p_1_59 × pts_1_59 + p_60_89 × pts_60_89 + p_90 × pts_90.
- A match with no gameweek yet (postponed, no new date) gets no row until FPL gives it a gameweek.

### Change of outputs (accepted 29 Nov 2026)
1. **`pts_saves` (new).** Goalkeepers get 1 point per 3 saves. The plan had no column for it. Without it the parts do not add up to `xpts`.
   Saves are 0.02 points per player-match on average, and about 0.5 per goalkeeper-match. Step 5's bar list ("Where the points come from") needs a "Saves" bar too.
2. **`pts_1_59`, `pts_60_89`, `pts_90` (new).** The dashboard panel "How the number is built" shows "Points if so" for each bucket (`docs/design.md`).
   These columns give it. Build-now rule 2: cheap, and the frozen files then hold the full calculation.
3. **`gwNN.meta.json` (new).** The check proves the save time from it, and from the save time in the file's own header.

## Method
1. **Rows.** Each player in the newest player list gets his club's matches (step 3a) in each gameweek that step 3b gives him.
2. **Points per minute bucket.** For 1–59, 60–89 and 90 minutes, the points he scores if he plays that long.
   The minutes: his average in 1–59 and in 60–89 (step 3b), and 90.

| Part | If he plays m minutes (f = m ÷ 90) | Buckets |
|---|---|---|
| Appearance | 1 point, 2 points at 60+ | all |
| Goals | goal points × team goals (3a) × 0.96 × xG share (3c) × f × bucket factor | all |
| Assists | 3 × team goals × 0.90 × xA share × f × bucket factor | all |
| Clean sheet | clean-sheet points × chance of 0 goals while on the pitch: e^−(opponent goals × f) | 60–89, 90 |
| Saves (GK) | expected value of (saves ÷ 3, rounded down); saves ~ Poisson(saves per 90 × f × bucket factor) | all |
| Defensive | 2 × `dc_prob_60_89` (60–89) or `dc_prob_90` (90) | 60–89, 90 |
| Bonus | bonus per 90 × f × bucket factor | all |
| Deductions | GK, DEF: −(expected value of goals conceded ÷ 2, rounded down), on the same Poisson curve. All: −card points per 90 × f × bucket factor | all |

3. **Weight.** Each part = the sum over the buckets of chance × points. `xpts` = the sum of the parts.
4. **Rules.** FPL's own settings (`game_config.scoring`, read 29 Nov 2026): goals GK 10, DEF 6, MID 5, FWD 4; assists 3; clean sheets GK 4, DEF 4, MID 1; saves 1 per 3; defensive contributions 2; cards −1 and −3. They are in `scoring.py` only.
5. **Value.** `value` uses main's projections.
   - Replacement: the best cheap regular starter at the same position. Cheap = the cheapest price band of step 3b.1 (below the lowest price + £0.5m). If that band has no regular starter, the next band. Regular starter = on average a 50%+ chance of 60+ minutes in his remaining matches.
   - `pts_per_extra_m` = (xpts_to_gw38 − replacement_xpts) ÷ (price − replacement_price). Empty if he does not cost more than the replacement. Negative = "below floor".
   - `captain_share`: the share of the remaining gameweeks in which he has the highest projection of all players. Those gameweeks' points count twice in `pts_per_extra_m_with_captain`.
   - Example (29 Nov 2026): replacements Walton (GK, £4.4m), Thomas (DEF, £4.0m), Schlager (MID, £4.9m), Delap (FWD, £5.3m: no forward below £5.0m is a regular starter).
6. **Not in the engine:** penalties saved and missed, own goals. Together −0.002 points per player-match in past seasons (0.2% of matches).

### Changes from the plan (and why)
- **Goals-conceded deductions count at any minutes, not only at 60+.** The plan (and `CLAUDE.md`, `docs/design.md`) said 60+ only. FPL's real points say otherwise:
  with "any minutes", the rules give FPL's points in all 113,888 single-match rows of 2022/23 to 2026/27. With "60+ only", 95 to 113 rows per season differ (a defender who comes on and sees 2 goals loses 1 point).
  Clean sheets and the second appearance point do need 60+ minutes.
- **Clean sheets in 60–89 minutes** use the minutes on the pitch: a player taken off after 75 minutes needs 0 goals in 75 minutes, not in 90.
- **Bucket factors** (step 3c's "Notes for step 3d"): used. They make each bucket's points right (substitutes get more xG and cards per minute, half the bonus). They change the total error very little (see below).

### How the settings were chosen
`python -m src.fpl.model.points.tune` repeats the test (about 1 minute). Average error / typical error per player per gameweek, lower is better.

| Settings | 2023/24 | 2024/25 | 2025/26 | 2026/27 | All |
|---|---|---|---|---|---|
| **main** (factors on, assists 0.90, goals 0.96) | 0.9573 / 1.9002 | 1.0001 / 1.8918 | 0.9993 / 1.9177 | 1.1861 / 2.1263 | 1.0015 / 1.9223 |
| No bucket factors | 0.9588 / 1.8997 | 1.0023 / 1.8913 | 1.0019 / 1.9178 | 1.1888 / 2.1255 | 1.0037 / 1.9220 |
| Assists per goal 0.85 | 0.9551 / 1.9006 | 0.9978 / 1.8920 | 0.9973 / 1.9177 | 1.1843 / 2.1270 | 0.9994 / 1.9226 |
| Assists per goal 0.95 | 0.9595 / 1.8999 | 1.0024 / 1.8916 | 1.0012 / 1.9178 | 1.1880 / 2.1257 | 1.0037 / 1.9222 |
| Goals per goal 1.00 | 0.9601 / 1.8997 | 1.0030 / 1.8913 | 1.0019 / 1.9178 | 1.1887 / 2.1255 | 1.0043 / 1.9220 |

- Every change moves the errors by less than 0.005. The back-test cannot choose between them, so the settings come from the data:
  - Goals by players per team goal: 0.96. Own goals are 3% to 5% of goals (2022/23 to 2026/27), and they score for no player.
  - FPL assists per team goal: 0.90 in 2025/26 and 0.89 in 2026/27. FPL counts more assists since 2025/26 (0.86 to 0.88 before).
  - Bucket factors: step 3c measured them on 38,111 past player-deadlines. They lower the average error in every season. The typical error is equal (within 0.001).
- The typical error is the fair measure for expected points. The average error favours low projections, because most players score 0 or 1.

## Result (29 Nov 2026)
**Scoring test.** The engine's rules give FPL's real points in every single-match row: 113,888 rows, 2022/23 to 2026/27 (GW1 to GW11).

**Hand examples** (main's settings). The engine matches the hand calculation to 0.0001 points.

| Example | Inputs | Engine | By hand |
|---|---|---|---|
| GK | team goals 1.5, opponent 1.2; chances 10/5/5/80%; saves 3.0 per 90 | 3.1891 | 3.1891 |
| DEF | 1.4 and 0.9; 5/5/20/70%; xG share 0.05, xA share 0.06, defensive 30%/18% | 4.2909 | 4.2909 |
| MID | 1.8 and 1.0; 10/20/30/40%; see below | 4.2319 | 4.2319 |
| FWD | 2.0 and 1.1; 2/8/60/30%; xG share 0.35, xA share 0.15 | 5.0841 | 5.0841 |
| Double gameweek (MID) | 1.6 and 1.3 (home), 1.2 and 1.5 (away); 15/15/30/40% in each match | 3.3549 + 2.9853 = 6.3402 | 6.3402 |

The MID example by hand. Chances: 0 min 10%, 1–59 min 20% (30 minutes, f = 1/3), 60–89 min 30% (72 minutes, f = 0.8), 90 min 40%.
Rates: xG share 0.20, xA share 0.25, defensive 7% (60–89) and 12% (90), bonus 0.35 and card points 0.12 per 90.
- Appearance: 0.2 × 1 + 0.3 × 2 + 0.4 × 2 = **1.6000**.
- Goals: 5 × 1.8 × 0.96 × 0.20 = 1.728 per full match. Buckets: 1.728 × 1/3 × 1.21 = 0.6970; 1.728 × 0.8 × 0.95 = 1.3133; 1.728 × 0.97 = 1.6762.
  Weighted: 0.2 × 0.6970 + 0.3 × 1.3133 + 0.4 × 1.6762 = **1.2038**.
- Assists: 3 × 1.8 × 0.90 × 0.25 = 1.215. Buckets: 1.215 × 1/3 × 1.20 = 0.4860; 1.215 × 0.8 × 0.93 = 0.9040; 1.215. Weighted: **0.8544**.
- Clean sheet (1 point): e^−0.8 = 0.4493 (72 minutes), e^−1.0 = 0.3679 (90). Weighted: 0.3 × 0.4493 + 0.4 × 0.3679 = **0.2820**.
- Defensive: 2 × (0.3 × 0.07 + 0.4 × 0.12) = **0.1380**.
- Bonus: 0.35 × 1/3 × 0.46 = 0.0537; 0.35 × 0.8 × 0.98 = 0.2744; 0.35 × 1.05 = 0.3675. Weighted: **0.2401**.
- Cards: 0.12 × 1/3 × 2.01 = 0.0804; 0.12 × 0.8 × 0.99 = 0.0950; 0.12 × 0.87 = 0.1044. Weighted: **−0.0864**. A midfielder loses no points for goals conceded.
- Total: 1.6000 + 1.2038 + 0.8544 + 0.2820 + 0.1380 + 0.2401 − 0.0864 = **4.2319**.

**Back-test.** Each gameweek projected at its deadline, against FPL's real points in that gameweek. Single-match gameweeks. Average error: points per player per gameweek.

| Season | Player-gameweeks | Engine: average error | Baseline | Engine: typical error | Baseline | Bias | With FPL's number | Engine | FPL |
|---|---|---|---|---|---|---|---|---|---|
| 2023/24 | 27,759 | **0.957** | 1.018 | **1.900** | 2.053 | +0.01 | 25,361 | **0.956** | 1.113 |
| 2024/25 | 26,555 | **1.000** | 1.058 | **1.892** | 2.034 | +0.02 | 23,428 | **1.003** | 1.142 |
| 2025/26 | 28,929 | **0.999** | 1.066 | **1.918** | 2.082 | +0.02 | 7,452 | **1.025** | 1.174 |
| 2026/27 (GW1–11) | 7,217 | **1.186** | 1.277 | **2.126** | 2.411 | −0.11 | 0 | – | – |

- Baseline: the player's average FPL points per match this season so far (0 with no match yet).
- The engine beats the baseline in every season, on both errors.
- **FPL's number.** On the 56,241 rows with FPL's number: engine 0.985 average error and 1.905 typical error; FPL 1.133 and 2.178.
- **Why "FPL's number for the previous gameweek".** The source (vaastav) saved FPL's projection after each gameweek, not before.
  The number for the same gameweek relates to that gameweek's points far more than to the next gameweek's (0.73 against 0.47).
  A forecast made before the deadline relates to both about equally (ours: 0.56 and 0.52). So it knows the result: an unfair test (its error is 0.84).
  The number saved for the previous gameweek uses only data from before the deadline. It is FPL's form-based number; its fixture is the previous match.
  This season, FPL's real `ep_next` (saved before each deadline) gives the true test from GW13 on.
- The source has FPL's number for 37, 35 and 11 of 38 gameweeks (2023/24 to 2025/26). In other gameweeks it saved 0 for every player: the check ignores those.
- This season's error is higher: the repo has no player codes yet, so the minutes and rates use this season only (see step 3b's "Result").

**Calibration** (all back-test rows). FPL's number on the same scale is far too high at the top.

| Projected | Rows | Engine: projected | Real | FPL's number: projected | Real |
|---|---|---|---|---|---|
| 0–2 | 66,363 | 0.47 | 0.44 | 0.38 | 0.60 |
| 2–4 | 21,732 | 2.85 | 2.88 | 2.75 | 2.57 |
| 4–6 | 2,277 | 4.49 | 4.69 | 4.73 | 3.24 |
| 6–8 | 83 | 6.47 | 6.84 | 6.70 | 3.54 |
| 8+ | 5 | 8.64 | 7.20 | 9.71 | 4.93 |

**Parts** (points per player per gameweek, projected against real).

| Part | Past seasons: projected | Real | This season: projected | Real |
|---|---|---|---|---|
| Appearance | 0.672 | 0.669 | 0.736 | 0.785 |
| Goals | 0.182 | 0.181 | 0.196 | 0.194 |
| Assists | 0.106 | 0.103 | 0.112 | 0.113 |
| Clean sheet | 0.165 | 0.157 | 0.178 | 0.231 |
| Saves | 0.017 | 0.020 | 0.018 | 0.021 |
| Defensive | 0.031 | 0.033 | 0.093 | 0.107 |
| Bonus | 0.084 | 0.083 | 0.090 | 0.097 |
| Cards, goals conceded | −0.124 | −0.129 | −0.131 | −0.150 |

- Past seasons: every large part is within 6%. Saves are 13% low (a small part).
- This season: clean sheets are 23% low (step 3a.1's watch item: 29% real against 25% predicted, within chance). Appearance points are 6% low (no player codes yet).
- Defensive points started in 2025/26. Before that, the real points and the engine both give 0 (step 3c has no defensive data then).

**Today's table** (29 Nov 2026, main, GW13 to GW38): 17,524 rows, 674 players. Top for GW13: Haaland 4.98 (LEE home), Rogers 4.97, Wirtz 4.63.
Our GW13 numbers relate to FPL's `ep_next` at 0.80. FPL's top numbers are higher (Ajer 7.5, Wirtz 7.2): FPL's number follows recent form.

## Variants
- Each variant is the same engine with its own settings. All variants use the same inputs at the same deadline (made once per run).
- `config/variants.json` writes out every setting, so a change of the code's defaults cannot change a running variant.
- Version 1 has one variant: `main` (start GW13). The tests run two variants in one job and check the two files.
- A variant that changes an input step (for example new minutes weights) needs a small change to the job first. Build it when the first such variant comes (build-now rule 3).

## The job
`.github/workflows/projections.yml` runs `python -m src.fpl.model.points.save` after each collector run (about every hour), and by hand.
- More than 24 hours before the next deadline: it saves nothing.
- In the last 24 hours: each active variant saves its file once (a safety copy), and again on each run in the last 3 hours (the newest team news). The same rule as the collector's deadline copy.
- After the deadline: never. It checks the time again just before it writes. A run that ends after the deadline writes nothing.
- It uses everything saved at the time (step 2 with no time limit), so the newest finished gameweek counts.
- A table that breaks the contract stops the job (a red run) and is not saved.

## Exception to the contract rule
The Outputs of steps 3a, 3b and 3c give tables for this season only, and only from the first saved player list (28 Nov 2026).
A back-test of past gameweeks needs the inputs as they were at each past deadline. So `backtest.py` takes them from those steps' own back-test code (the code their checks use).
- Only the back-test does this. The engine, the job, `projections` and `value` use the Outputs only.
- If one of those steps changes its back-test code, the step 3d back-test can fail. The check then shows PROBLEM "Back-test: it does not run". The job still works.
- Clean fix (a later step, for example with step 1.4): a `season` argument for the Outputs of steps 3a, 3b and 3c.

## Done when
- [x] Five hand-calculated examples match the engine to 0.01 points (one per position, one double gameweek). Largest difference 0.0001.
- [x] The parts add up to `xpts` for every row. Today's table (17,524 rows), the back-test (90,460 rows) and every saved file.
- [x] Two variants (for example `main` and a test variant with one different setting) run in the same job and save separate files. Tested with fake data (`test_points_save.py`); the repo has one active variant.
- [ ] The Action saves `data/projections/<variant>/gwNN.csv.gz` in the deadline window, and this step's check confirms it was saved before the deadline. After the merge: the first file before the GW13 deadline (Tue 1 Dec 2026, 18:30 UTC).
- [x] Back-test on past gameweeks: our average error is shown next to FPL's error. Past seasons: 0.985 against FPL's 1.133 (FPL's number saved before the deadline).
  This season's `ep_next`: from GW13 (watch list).
- [x] All tests pass. The check reports "all checks OK". Tests: 405 pass (84 new).

## How to check
`python -m src.fpl.model.points.check` (about 70 seconds). It prints:
- The settings of main.
- The scoring test per season, and the hand examples.
- The back-test per season (engine, baseline, FPL), the calibration (engine and FPL), the parts and the bias by position.
- Today's top 10 for the next gameweek, the replacements and the likely captains, and the saved files.
- One line per rule: OK, PROBLEM or INFO. Rules: scoring rules (real points, and FPL's own settings in the newest deadline copy),
  hand examples, variants, current table, clean sheets (step 3a's curve), saved projections, back-test against the baseline
  (past seasons, this season), back-test against FPL, calibration.
- INFO lines: no deadline copy yet, no saved projections yet, no FPL `ep_next` for this season yet, postponed matches, FPL's number knows the result (past seasons).

`python -m src.fpl.model.points.save` runs the job by hand. `python -m src.fpl.model.points.tune` repeats the settings test.

## Package
- `src/fpl/model/points/scoring.py`: FPL's rules, the real points from match stats, the comparison with FPL's settings.
- `src/fpl/model/points/engine.py`: the rows, the points per bucket, `projections`, `value`, the settings.
- `src/fpl/model/points/variants.py`: reads and checks `config/variants.json`.
- `src/fpl/model/points/save.py`: the job.
- `src/fpl/model/points/examples.py`: the five hand examples and the hand numbers.
- `src/fpl/model/points/backtest.py`: the scoring test, the inputs at past deadlines, FPL's number, the baseline, the measures.
- `src/fpl/model/points/tune.py`: repeats the settings test. It saves nothing.
- `src/fpl/model/points/check.py`: the check.
- `config/variants.json`: the variants.
- `.github/workflows/projections.yml`: runs the job after each collector run.
- `tests/model/points/`: 84 tests with a small fake world (4 clubs, a double and a blank gameweek, a postponed match).

## Out of scope
The optimizer (best team, transfers, chips). Market prices. Penalty takers and set pieces. Bonus by fixture. Saves by opponent strength.

## How to revise
You can change the scoring of a part. Steps 4 and 5 see no difference if `projections` keeps its columns.
- If FPL changes its scoring rules, update `scoring.py` only. The check finds a change in two ways: FPL's real points, and FPL's own settings in the deadline copy.
- A new setting or a changed part is a new variant (see "Testing a change" in `README.md`). Never change `main` in `config/variants.json` while it runs.
- Ideas if the Track record shows a need: no bucket factors (the same error in the back-test), saves by opponent strength (saves are 13% low), bonus by fixture, more rotation in the second match of a double gameweek.
