# Step 3b: Minutes

**Result:** For each player and future gameweek, the model gives the chance of each minute bucket.

**Status:** Done (30 Nov 2026). With player codes, the check has one PROBLEM line: the accepted 80–90% group from step 3b.1 (see its file).
Two changes, both accepted on 29 Nov 2026: the method adds a formula (see "Change of method"), and the Outputs get two columns.
Step 3d.1 (30 Nov 2026, to accept in its pull request) adds three columns for the confidence label: see "Change of outputs (step 3d.1)". The chances do not change.

**Depends on:** steps 2, 2b and 2.1 (past seasons, joined by player code).

**Step 3b.1 (29 Nov 2026) changed the method inside** (same Outputs): absences, return inputs, FPL's news return dates and
price bands for new players. The formula has 23 inputs now. See `docs/steps/step-3b.1-returns.md`. The tables below are step 3b's.

## Inputs
- Step 2: `player_gameweeks` (minutes), `players` (status, chance of playing, news, club, player code), `gameweeks`, `fixtures`.
- Step 2b: `past.player_gameweeks` for the saved past seasons: history before this season, and whole seasons to learn from.
- Step 2.1: `player_code` joins this season's players to past seasons.
- Not used in version 1: `starts` and `price`. Tests showed no gain (see "Method"). Other competitions come later (step 9).

## Outputs (contract)
Python function `minute_probs(as_of=None, data_dir)` in `src/fpl/model/minutes/`. It returns a table (pandas DataFrame).
With `as_of`, it uses only data that existed at that time, as in step 2.

Use: `from src.fpl.model import minutes`, then for example `minutes.minute_probs(as_of=load.deadline(13))`.

| Table | One row per | Columns |
|---|---|---|
| `minute_probs` | player, future gameweek in which his club plays | player_id, gameweek, p_0, p_1_59, p_60_89, p_90 (sum = 1), expected_minutes, **minutes_1_59**, **minutes_60_89**, **history_matches**, **absence_len**, **match_back** |

What the columns mean:
- `p_0` to `p_90`: the chance of 0, 1–59, 60–89 and 90 minutes **in one match**. In a double gameweek they apply to each of the two matches.
- `expected_minutes`: minutes in one match = p_1_59 × minutes_1_59 + p_60_89 × minutes_60_89 + p_90 × 90.
- `minutes_1_59`, `minutes_60_89` (added 29 Nov 2026): the player's average minutes when he plays 1–59 or 60–89 minutes.
  A substitute plays about 20 minutes, a starter taken off early about 55. Step 3d needs them to give each bucket its own minutes,
  so goals and assists per bucket match `expected_minutes` (build-now rule 2: cheap, one rule for everything).
- Rows: each player in the newest player list at `as_of`, for each gameweek from the first unfinished gameweek on in which his club has a match
  that has not kicked off. A blank gameweek gives no row. A double gameweek gives one row.
- `gameweek` − the first unfinished gameweek = the horizon (0 = the next gameweek).

### Change of outputs (step 3d.1, 30 Nov 2026)
Three new columns. Step 3d.1's confidence label needs them. They do not change the chances.
- `history_matches`: his club matches in the history (this season and the saved past seasons). 0 = a new player.
- `absence_len`: the absence that the formula uses for this gameweek (step 3b.1): the matches he missed (so far, if he is still out). 0 = none.
- `match_back`: this gameweek's match after that absence (1 = the first match back). 0 = he is still out.
  With a return date in FPL's news, the formula counts from 2, and so does this column.

Why: the label must say "back from an absence" with step 3b.1's own rule. A second rule in step 3d would give "absence" two meanings.
Build-now rule 2: cheap, one rule. Later steps that use `minute_probs`: step 3d (it selects its columns), step 5 (it selects `expected_minutes`). Both keep working.

## Method
1. **History.** Each player's past club matches: this season (step 2) and the past seasons (step 2b), joined by player code.
   - One observation per player per club match. A match of an earlier season counts half: players and roles change in the summer.
   - A double gameweek counts as two matches when the minutes show each match's bucket (0 minutes, or 90 in each). Else it is left out.
2. **Three rules** give each player's shares of the four buckets:
   - Recent form: a match counts half after 1.5 newer matches.
   - Long-run role: a match counts half after 15 newer matches.
   - Last match: the bucket of his most recent match.
   - Each share starts with a few matches of a new player's shares (69% 0, 16% 1–59, 6% 60–89, 9% 90, from past seasons).
3. **The formula.** A multinomial logistic regression turns the three rules into the four chances.
   - Its weights come from past seasons (2023/24 to 2025/26, 559,677 player-matches), each made with data from before its deadline.
   - It has weights for "far ahead" and extra "near" weights. The near weights fade by 30% per gameweek ahead.
     So the next gameweek follows recent form, and later gameweeks follow the long-run role.
   - The weights are in `weights.json`. `python -m src.fpl.model.minutes.tune --save` makes it.
4. **FPL's flags** cap the chance to play. The newest player list at `as_of` gives status, chance and news.
   - Status "u" (left the club, on loan elsewhere): 0% in every gameweek.
   - Chance below 100%: the cap applies to the next gameweek (FPL's "next round": the first deadline after the list).
   - Later gameweeks: the cap stays until the return date in the news ("Expected back 20 Dec", "Suspended until 5 Dec").
   - No return date: injured ("i") and suspended ("s") players keep the cap in every gameweek ("Unknown return date").
     Doubtful ("d") and not-eligible ("n") players have the cap in the next gameweek only.
   - FPL gives no chance: "a" and "d" have no cap; "i", "s", "u" and "n" get 0%.
   - The cap scales the three playing buckets down together.
5. **Minutes per bucket:** the player's average in 1–59 and in 60–89 (long-run weights), pulled toward the league average with 2 matches.

### Change of method (accepted 29 Nov 2026)
The step said: "Rules from recent starts and minutes, with more weight on recent matches." Rules alone failed the calibration line:
- Hand-set rules (recent form and long-run role, mixed by hand) were too sure about rotation players.
  Players given 70–80% for 1–59 minutes (regular substitutes) played 1–59 minutes only 56% of the time.
  They played 60+ minutes 22% of the time. The rules said 8%.
  Players given 70–80% for 60–89 minutes (starters taken off early) got 60–89 only 48% of the time.
- 7 simpler fixes were tested: more shrinkage, two staged models (play? 60+? 90? and 60+? on as a substitute? 90?),
  three ways to add the league's "what follows a match like his last one", and per-bucket calibration tables.
  Each one moved the error to another bucket, or made the error larger.
- The formula uses the same rules as inputs. It learns from past seasons how much each rule counts. It is the same kind of model as
  step 3a's team ratings: a regression. It is not step 7's machine learning (for example LightGBM with more inputs).
- Result on seasons the formula did not see (each season predicted by a formula fitted on the other two): lower error at every horizon,
  and all 43 calibration groups of the next gameweek inside their range (hand-set rules: 15 outside).

### How the settings were chosen (past seasons, 2023/24 to 2025/26)
Each gameweek is predicted with data from before its deadline. Error: ranked probability score (0 = perfect). Lower is better.
- Recent form: half-lives of 1.5, 2 and 3 matches gave 0.0905, 0.0913 and 0.0934 (next gameweek). 1.5 is used.
- Long-run role (mixed with recent form): 6, 10, 15 and 25 matches. 15 and 25 gave the lowest error (equal within 0.0001).
  6 and 10 were worse 6 or more gameweeks ahead. 15 is used.
- Earlier seasons at 50% were better than at 100% (0.0913 against 0.0921).
- Starts as a separate stage (start? then minutes) gave the same error as the buckets alone (0.0907 both, 2024/25 and 2025/26).
  So `starts` is not used: 99.5% of 60+ minute matches are starts already.
- Price for new players: only 0.9% of predictions have no history (mostly GW1). Not used in version 1. See the watch list.

`python -m src.fpl.model.minutes.tune` repeats the test. Each season is predicted by a formula fitted on the other two seasons.
"Outside": calibration groups (50+ player-matches) whose real rate is outside the group's range.

| Gameweeks ahead | Player-matches | Formula | Hand-set rules | Baseline | Minutes error: formula | Hand-set rules | Baseline | Groups outside: formula | Hand-set rules |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 82,459 | **0.0862** | 0.0894 | 0.1202 | **22.7** | 23.1 | 25.3 | **0** | 15 |
| 1 | 80,175 | **0.0997** | 0.1018 | 0.1454 | **25.1** | 25.4 | 29.2 | 6 | 14 |
| 2 | 77,812 | **0.1080** | 0.1096 | 0.1615 | **26.5** | 26.7 | 31.4 | 5 | 13 |
| 3 | 75,433 | **0.1141** | 0.1151 | 0.1752 | **27.4** | 27.5 | 33.1 | 6 | 12 |
| 5 | 70,681 | **0.1209** | 0.1215 | 0.1901 | 28.5 | 28.5 | 34.9 | 3 | 12 |
| 8 | 63,657 | **0.1275** | 0.1279 | 0.2034 | 29.4 | 29.4 | 36.4 | 5 | 11 |
| 12 | 54,259 | **0.1330** | 0.1334 | 0.2142 | 30.1 | 30.1 | 37.5 | 4 | 11 |
| 20 | 36,205 | **0.1401** | 0.1410 | 0.2241 | 31.1 | 31.1 | 38.5 | 6 | 13 |

Further ahead, a few groups stay outside: players given 40–70% for 0 minutes play a little more often than predicted (by 5 to 9 points).
Two more horizon terms and separate weights per horizon did not fix it on unseen seasons. The step judges calibration on the next gameweek.

## Result (29 Nov 2026)
This season, GW5 to GW11 (4,679 player-matches with an earlier match). Each gameweek predicted with data from before its deadline.

| Error (lower is better) | Model | Baseline: same minutes as last match |
|---|---|---|
| Buckets: ranked probability score | 0.0914 | 0.1257 |
| Minutes: typical error | 22.9 | 24.7 |

- Calibration: all 41 groups (50+ player-matches, each bucket and 60+ minutes) are inside their range.
  Example: players given 70–80% to play 60+ minutes did so 80% of the time (303 player-matches).
- These numbers come from a scratch copy of `data/` with today's player list and its codes (fetched live, not saved in the repo).
  The repo's daily files get codes from 30 Nov 2026 (step 2.1). Until then the check cannot join past seasons to this season:
  error 0.0931, and 2 groups of the 0-minute bucket are outside their range (PROBLEM).

## Done when
- [x] Back-test on GW5 to the latest gameweek, with data from before each gameweek only. GW5 to GW11, 4,687 player-matches.
- [x] Calibration: players given 70–80% to play 60+ minutes do so 70–80% of the time, approximately. The same for each bucket.
  "Approximately": the real rate is inside the group's range (for example 70–80%), widened by 3 standard errors for small groups.
  Groups with fewer than 50 player-matches are not judged. Past seasons: 43 of 43 groups. This season: 41 of 41 (scratch run with codes).
- [x] The model beats a simple baseline: "the same minutes as last match". Bucket error and minutes error, this season and past seasons.
- [ ] All tests pass. The check reports "all checks OK". Tests: 258 pass. The check: after the first daily file with codes (30 Nov 2026).

## How to check
`python -m src.fpl.model.minutes.check` (about 30 seconds). It prints:
- The settings and the formula's seasons.
- This season against the baseline: bucket error (ranked probability score), minutes error, log loss.
- A calibration table per bucket (0, 1–59, 60–89, 90 and 60+ minutes), for this season and for past seasons.
  The past seasons taught the formula, so their table is not a fair test. The fair test is the tune script (a season left out)
  and this season.
- Past seasons 0, 1, 3 and 10 gameweeks ahead, against the baseline.
- One line per rule: OK, PROBLEM or INFO. Rules: the formula's seasons, no look-ahead, baseline (buckets and minutes),
  calibration (this season, past seasons), further ahead, the current table (contract, sums, flags).
- INFO lines: player codes missing, new players with no history, flags not back-tested.

## Package
- `src/fpl/model/minutes/model.py`: history, the three rules, the formula, `minute_probs`.
- `src/fpl/model/minutes/flags.py`: FPL's flags and the cap.
- `src/fpl/model/minutes/weights.json`: the formula's weights. Made by `tune.py`. Do not edit by hand.
- `src/fpl/model/minutes/backtest.py`: the back-test, the baseline, the errors and the calibration tables.
- `src/fpl/model/minutes/tune.py`: fits the formula on past seasons and tests it on a season left out.
- `src/fpl/model/minutes/check.py`: the check.
- `tests/model/minutes/`: 63 tests with a small fake season (5 player roles) and fake past seasons.

## Out of scope
Goals, assists and points. Other competitions and midweek fatigue (step 9). Machine learning with more inputs (step 7).
Flags in the back-test: past seasons have none, and this season's saved lists start on 28 Nov 2026 (see the watch list).

## How to revise
You can replace the method. Step 3d sees no difference if `minute_probs` keeps its columns.
- The settings are at the top of `model.py`. A change needs new weights: run `python -m src.fpl.model.minutes.tune --save`.
  `model.py` refuses weights made with other settings.
- New weights change a running variant. Test them as a new variant (see "Testing a change" in `README.md`).
- Ideas if the Track record shows a need: price for new players, the flag history (a match he missed while injured
  says nothing about his role), separate chances for each match of a double gameweek.
