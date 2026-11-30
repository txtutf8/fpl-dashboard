# Step 3b.1: Players back from absence, and new signings

**Result:** The minutes model knows about absences. Matches a player missed do not count as his role. A return effect depends on how long he was out. New signings start from their price and position, for minutes and for rates.

**Status:** Done (30 Nov 2026). With player codes, only the accepted line shows: players given 80–90% for 0 minutes sat out 91% (601 player-matches, limit 90%). Test again after GW15.

**Depends on:** steps 2, 2b, 2.1, 3b and 3c.

## Why build it before step 3d
- Step 3d saves the first projections. From then on, a change to the minutes model is a new variant. It must run live for 6 gameweeks before it can replace `main`.
- Built before step 3d, the change goes into `main` from the first saved projection.

## Why
1. **The review of step 3b (29 Nov 2026) found a weak point.**
   - Saka started GW1 to GW7 (67 to 90 minutes), then missed GW8 to GW11 with a thigh injury. FPL's news: "Expected back 20 Dec".
   - Step 3b gives him 31% to 34% to play in GW16 to GW20 (data without player codes).
   - Cause: the 4 missed matches count as his normal role, the same as matches on the bench.
2. **The idea (29 Nov 2026):** the length of an absence shows how bad it was.
   A 75% knock for one round has a small effect. Six months out has a large effect. Test how often players "hit the ground running".
3. **First look at past seasons (29 Nov 2026).**
   - Players: regular starters (60+ minutes in 4 of their last 5 matches) who missed matches, then came back at the same club.
   - Seasons 2023/24 to 2025/26. Matches in double gameweeks are left out.
   - 1st, 2nd and 3rd match after the return: the share with 60+ minutes. "Sub" means 1–59 minutes in the first match back.

| Matches missed | Cases | 1st back: 60+ | 2nd: 60+ | 3rd: 60+ | 1st back: sub |
|---|---|---|---|---|---|
| 1 | 588 | 70% | 72% | 66% | 30% |
| 2–3 | 232 | 56% | 61% | 63% | 44% |
| 4–7 | 159 | 50% | 69% | 62% | 50% |
| 8+ | 60 | 47% | 56% | 59% | 53% |

   - A longer absence gives a slower return. After 4+ missed matches, half the players come back from the bench.
   - Before the gap, these players played 60+ in at least 4 of 5 matches. After the return, they play 60+ in about 3 of 5 matches.
   - A gap of 1 match is not always an injury. It can be rest, rotation or a suspension.
4. **New signings.** A player with no history gets the shares of an average new player: 28% to play. An expensive new signing is too low.
   Step 3c gives him his position's average rates: a £10m forward gets the same share of team xG as a £5m forward (0.29).
   This matters most at GW1 of 2027/28. Decision (29 Nov 2026): all new-signing rules are in this step.

## Inputs
- Step 3b: the history, the three rules, the formula and the flags.
- Step 3c: the rates, the position averages and the shrinkage.
- Step 2: `players` (status, chance of playing, news, price) from each saved list since 28 Nov 2026.
- Step 2b: `past.player_gameweeks` and `past_players` (price and position per gameweek).

## Outputs (contract)
No change. `minute_probs` and `player_rates` keep their columns. Step 3d sees no difference.

## Method as built
### Minutes (`src/fpl/model/minutes/`)
1. **Find absences.** A run of 0-minute matches is an absence when one of these is true:
   - The player was a regular starter before it: 60+ minutes in 4 of his last 5 role matches.
   - This season: FPL flagged him (injured, suspended, doubtful, not eligible) in the newest list before one of its matches, or in the newest list now. The run just before the flag belongs to the same absence.
2. **Role.** Matches inside an absence of 2+ matches, or with a flag, do not count in recent form or in the long-run role.
   - A single missed match still counts as his role. It can be rest or rotation (see "Changes from the plan").
   - While he is still out, every match counts, as in step 3b. The length of the run says most about his next match.
   - When he is back, or when FPL's news gives a return date, the missed matches no longer count.
3. **Return inputs** for the formula:
   - "Out": he is in an absence now. Its length so far, in 4 classes: 1, 2–3, 4–7, 8+ matches.
   - "Back": he came back from an absence. Its length class. The input fades by 30% per match after his 2nd match back, and stops after 10 matches.
   - "Missed before": the share and the number of his matches (long-run weights) inside absences. An injury-prone player is more likely to be out later.
4. **FPL's news.** For a flagged player with a return date ("Expected back 20 Dec", "Suspended until 5 Dec"):
   - Before the date, the flag's cap applies, as in step 3b.
   - After the date, he counts as "back". Missed matches = matches missed so far + his club's matches before the date.
   - The first match after the date counts as his 2nd match back. The formula learned "back" only from players whose first match back was already played.
5. **New players.** Each player's shares start from new players at his price band and position (past seasons), not from one average.
   - Price band: his price above his position's lowest price (£4.0m GK and DEF, £4.5m MID and FWD).
   - Bands: below £0.5m, £0.5–0.9m, £1.0–2.4m, £2.5m or more. Example: a midfielder at £7.0m is in the top band.
   - Each band starts with 10 matches of its position's shares, because some bands have few new players.
     The top band has the fewest, so it starts from the band below it. Else a £10m signing would look like an average new player.
   - Chance to play in his first match (no history): cheap goalkeeper 4%, cheap midfielder 13%, midfielder at £5.5–6.9m 62%, at £7m+ 64%.
   - The table is in `weights.json` ("new_player"). `tune.py` makes it from the same seasons as the formula.
6. **The formula** has 23 inputs now (step 3b: 13), each with a "far" and a "near" weight. `python -m src.fpl.model.minutes.tune --save` fits it.

### Rates (`src/fpl/model/rates/`)
7. **New signings.** For xG share, xA share, bonus and defensive actions, the shrinkage starts at the position's average × the price band's factor.
   - The factor = the band's rate ÷ the position's rate, over all matches with a known price (past seasons; this season from 28 Nov 2026).
   - The bands are the same as in the minutes model. One meaning of "price band" in both steps.
   - Examples (29 Nov 2026): a midfielder at £5.5–6.9m starts 13% above the midfield average; at £4.5–4.9m, 31% below.
   - Forwards differ little by price (0.87 to 1.07): a cheap forward in a weak team takes a large share of its xG.
   - Saves and card points keep the position's average.

### Changes from the plan (and why)
- **A single missed match counts as role.** With every missed match left out, one calibration group of the next gameweek was just outside its range. With runs of 2+ left out: no group outside, at the same error.
- **While he is out, every match counts.** In a first test, the missed matches were left out also while he was out. The error for players in an absence rose from 0.067 to 0.113 (next gameweek). The return inputs alone could not tell a 10-match absence from a 30-match one.
- **"Missed before" inputs.** Without them, the new model was a little worse than step 3b 8 to 20 gameweeks ahead. Leaving out the missed matches also hid how often a player is out.
- **The first match after a news date counts as the 2nd match back.** Past seasons have no news. In the data, the first match back is always played (that is how it is found), so it cannot teach the chance to play.
- **Price is used for every player, not only new ones.** It is the start of the shrinkage, so it matters most for players with few matches. The total error went down (see "Result").

## How the settings were chosen (past seasons 2023/24 to 2025/26)
Each season is predicted by a formula fitted on the other two seasons (left out). Error: ranked probability score. Lower is better.
- Minimum absence length (for the return inputs and the role alike): 1, 2 and 3 matches gave 0.1555, 0.1559 and 0.1565 in matches 2 to 5 after an absence (next gameweek). 1 is used for the return inputs.
- Left out of the role: every absence, or absences of 2+ matches. The same error (0.1555 and 0.1556). With every absence, players given 40–50% for 0 minutes sat out 39.8% of the time: just outside. 2+ is used.
- Fade of the "back" inputs per match: 50%, 30%, 15%, 0% gave 0.1556, 0.1555, 0.1555, 0.1558. 30% is used.
- Price bands for minutes: 3 bands (to £1.0m) gave 0.0839 for new players, 4 bands 0.0842 (0.0840 once the top band starts from the band below). For rates, 4 bands gave the lowest xG error (0.1738; 3 bands 0.1759, 5 bands 0.1752). 4 bands are used in both.

## Result (29 Nov 2026)
### Minutes: past seasons, each season left out
`python -m src.fpl.model.minutes.tune` prints these tables (about 4 minutes).
Variants: step 3b, step 3b.1, and step 3b.1 without each part ("skip" = missed matches do not count as role).

| Group (player-matches) | Step 3b | Step 3b.1 | Without skip | Without returns | Without price |
|---|---|---|---|---|---|
| All rows, next gameweek (83,243) | 0.0867 | **0.0859** | 0.0859 | 0.0861 | 0.0864 |
| All rows, all horizons (559,677) | 0.1130 | **0.1119** | 0.1118 | 0.1121 | 0.1130 |
| 5 matches after an absence, next gameweek (4,637) | 0.1990 | **0.1936** | 0.1952 | 0.1997 | 0.1931 |
| 5 matches after an absence, all horizons (34,977) | 0.2191 | **0.2161** | 0.2160 | 0.2207 | 0.2165 |
| 1st match back, given that he plays, next gameweek (1,024) | 0.1380 | **0.1369** | 0.1368 | 0.1366 | 0.1382 |
| Matches 2 to 5 after an absence, next gameweek (3,613) | 0.1604 | **0.1555** | 0.1588 | 0.1555 | 0.1557 |
| Matches 2 to 5 after an absence, all horizons (27,361) | 0.2184 | **0.2150** | 0.2154 | 0.2189 | 0.2155 |
| In an absence at the deadline, next gameweek (8,411) | 0.0950 | **0.0942** | 0.0949 | 0.0945 | 0.0942 |
| In an absence at the deadline, all horizons (54,839) | 0.1424 | **0.1422** | 0.1421 | 0.1442 | 0.1418 |
| New players, first 3 matches, next gameweek (2,337) | 0.0954 | **0.0840** | 0.0839 | 0.0840 | 0.0957 |
| New players, first 3 matches, all horizons (30,882) | 0.1109 | **0.0938** | 0.0937 | 0.0937 | 0.1110 |

- The first match back is the first match he plays, so it is chosen by the outcome. Its fair test is the split of his minutes, given that he plays.
- Each part lowers the error of its own group. "Skip": matches 2 to 5 after an absence (0.1555 against 0.1588). "Returns": all horizons after and during an absence. "Price": new players (−12%).
- "Without price" is a little better in the 5 matches after an absence (0.1931). Price helps new players far more (0.0840 against 0.0957), so it stays.
- Without "skip", the total is 0.0001 lower at all horizons (0.1118 against 0.1119): within noise. "Skip" stays: it is the agreed rule, it lowers the error where it acts, and it fixes the returners' calibration (below).

| Gameweeks ahead | Player-matches | Step 3b | Step 3b.1 | Baseline | Groups outside: step 3b | Step 3b.1 |
|---|---|---|---|---|---|---|
| 0 | 82,459 | 0.0862 | **0.0856** | 0.1202 | 0 | 0 of 43 |
| 1 | 80,175 | 0.0997 | **0.0991** | 0.1454 | 6 | 2 of 41 |
| 3 | 75,433 | 0.1141 | **0.1138** | 0.1752 | 7 | 3 of 38 |
| 8 | 63,657 | 0.1275 | **0.1273** | 0.2034 | 5 | 2 of 36 |
| 12 | 54,259 | 0.1330 | 0.1330 | 0.2142 | 4 | 2 of 36 |
| 20 | 36,205 | 0.1401 | **0.1399** | 0.2241 | 6 | 5 of 36 |

**Returning players** (left out, next gameweek). Real share → model. "1st back" is given that he plays.

| Matches missed | Cases | 1st back: 60+ | 2nd: 60+ | 3rd: 60+ | 1st back: sub |
|---|---|---|---|---|---|
| 1 | 583 | 70% → 74% | 71% → 66% | 66% → 66% | 30% → 26% |
| 2–3 | 227 | 56% → 65% | 61% → 66% | 64% → 62% | 44% → 35% |
| 4–7 | 157 | 50% → 64% | 70% → 66% | 62% → 63% | 50% → 36% |
| 8+ | 57 | 46% → 60% | 56% → 59% | 61% → 56% | 54% → 40% |

- The case counts differ a little from the first look above (588, 232, 159, 60): the check uses only single-match gameweeks before the gap.
- Step 3b gave the 2nd match back after 4–7 missed 47% for 60+ (real 70%). Step 3b.1 gives 66%.
- In the first match back, the model is still too high for 60+ after long absences (64% against 50%). It does not know that he will be back that week. The news return date helps live, not in this test.
- Calibration of returning players (matches 1 to 5 after an absence): all 94 groups with 50+ player-matches are inside their range. Step 3b: 5 groups outside (4–7 missed).
- Further ahead, a few groups stay outside, as in step 3b (2 to 5 per horizon; step 3b: 4 to 7). The step judges calibration on the next gameweek.

### Minutes: this season and the live table
- Repo data (no player codes yet), GW5 to GW11, 4,672 player-matches: error 0.0920 (step 3b: 0.0931), baseline 0.1258. All 42 calibration groups inside (step 3b: 2 outside).
- Scratch copy with today's codes (fetched live, not saved): error 0.0907 (step 3b: 0.0914). One group is just outside: see "Open point".
- This season's lists start on 28 Nov 2026. The back-test uses each player's first saved price at earlier deadlines (a small look-ahead in the price only).

| Player (29 Nov 2026) | News | Step 3b: chance to play | Step 3b.1 |
|---|---|---|---|
| Saka | Expected back 20 Dec | 0% to GW15, then 31% to 34% | 0% to GW15, then 83% (GW16) to 79% (GW20) |
| Thiago | Suspended until 5 Dec | 0% in GW13, then 60% to 64% | 0% in GW13, then 84% to 80% |

### Rates: new signings, past seasons
Each player's first 4 gameweeks, at a deadline with no match in his history. Typical error (RMSE), lower is better.

| Rate | Players | Start from price and position | Start from the position's average |
|---|---|---|---|
| xG | 1,554 | **0.1738** | 0.1763 |
| xA | 1,554 | **0.1002** | 0.1010 |
| Bonus | 1,554 | **0.5796** | 0.5919 |
| Defensive actions | 399 | **7.464** | 7.527 |

- The gain is small (1% to 2%): a new signing's first window has few matches, and his own matches take over fast.
- All players, past seasons: xG 0.2985 (step 3c: 0.2988), xA 0.1775 (0.1777). The other rates are within 0.1%.
- This season (132 players, first saved prices): xG 0.1665 against 0.1555, xA 0.1013 against 0.1080. Few players: the check shows it as INFO.
- The finishing-factor test moved from 1.1 to 1.0 standard errors. The factor stays 1.0.

## Open point: the first daily file with player codes
- Step 3b's check showed 2 calibration PROBLEM lines without codes, and all OK with codes.
- Step 3b.1 is the other way round on the scratch copy with codes: one group of this season is just outside its range.
  Players given 80–90% for 0 minutes sat out 90.5% of the time (601 player-matches). The range ends at 90%.
- Step 3b on the same data: 88.5% (443 player-matches), inside. Both models are a little too unsure this season at the extremes. Example: players given 90–100% for 0 minutes sat out 97% to 98%.
- The overall error is lower with step 3b.1 (0.0907 against 0.0914). Past seasons left out: all 43 groups inside.
- On the repo's data today (no codes), step 3b.1 has all 42 groups inside, and step 3b had 2 outside.
- What to do: run the minutes check after the first daily file with codes (30 Nov 2026).
- **Decision (29 Nov 2026): if only this line shows, accept it, and test it again after GW15.**
  Reason: these players earn almost no points, so no pick changes. Any other PROBLEM line still needs a fix.

## Not in this step: no extra deduction from expected points for flagged players
- The cap already lowers expected points. A player at 75% gets 75% of his points when he plays. A second deduction counts the same risk twice.
- The risk of a 0 in the starting 11, or of a captain who does not play, belongs to the optimizer (step 6): bench cover and vice-captain.

## Done when
- [x] Back-test on past seasons (each season predicted by a formula fitted on the others): the error is lower for player-matches in the 5 matches after an absence. The total error is not higher.
  0.1936 against 0.1990 (next gameweek), 0.2161 against 0.2191 (all horizons). Total: 0.1119 against 0.1130.
  Every horizon is lower or equal (0.0856 against 0.0862 next gameweek; 0.1330 both 12 gameweeks ahead).
- [x] Calibration of returning players, for each absence length (1, 2–3, 4–7, 8+ matches): inside the range, as in step 3b. All 94 groups (left out); the check: all 95 groups (saved formula).
- [x] New signings, minutes: the error in their first 3 matches is lower than with the average new player's shares. 0.0840 against 0.0954 (left out).
- [x] New signings, rates: the error of xG and xA in their first 4 gameweeks is lower than with the position average. xG 0.1738 against 0.1763, xA 0.1002 against 0.1010.
- [x] The check prints the table above with the model's predictions beside the real shares.
- [x] `minute_probs` and `player_rates` keep their columns. All tests pass (321). Both checks report "all checks OK" (repo data, 29 Nov 2026).
  After the first daily file with codes, run the minutes check again (see "Open point").

## How to check
`python -m src.fpl.model.minutes.check` (about 1 minute): absences, returns and new players. It prints:
- The first-look table with the model beside the real shares (past seasons; they taught the formula, so the fair test is the tune script).
- New players' error in their first 3 matches, with and without the price start.
- Rules: "Returns (past seasons)" (calibration per absence length), "Returns (this season)" (INFO until 50+ player-matches per group), "New players (past seasons)".
- INFO "Absences now": players in an absence, and players with a return date in the news.

`python -m src.fpl.model.rates.check` (about 25 seconds): a new table and rule "New signings" (past seasons: OK or PROBLEM; this season: INFO).

`python -m src.fpl.model.minutes.tune` (about 4 minutes) repeats the left-out test of every variant. `--save` writes `weights.json`.

## Package
- `src/fpl/model/minutes/model.py`: absences, the role without absences, the return inputs, the news return dates, the price bands.
- `src/fpl/model/minutes/weights.json`: the new formula (23 inputs) and the new-player table.
- `src/fpl/model/minutes/backtest.py`: position, price band, absence state and the hindsight labels (matches after an absence, new players).
- `src/fpl/model/minutes/tune.py`: the left-out test of each variant.
- `src/fpl/model/minutes/check.py`: the new rules and tables.
- `src/fpl/model/rates/model.py`, `backtest.py`, `check.py`: the price band factors, the new-signing test and rule.
- `tests/model/minutes/test_minutes_returns.py` (16 tests), `tests/model/rates/test_rates_new_signings.py` (7 tests). The fakes now have prices.

## Out of scope
- Rates after an absence (goals and assists per 90): step 3c tested that (29 Nov 2026). Against each player's own rate, returners' xG + xA are not lower. Not used.
- Flagged players who play (method item 5 of the plan): do 75% and 50% players move toward 1–59 minutes? This needs the flag history. Test it after GW20, as a variant if step 3d is merged by then.
- Other competitions and midweek fatigue (step 9).

## How to revise
New weights or new inputs change the minutes model. Before step 3d, change `main`. After step 3d, test the change as a new variant.
- The settings are at the top of `minutes/model.py`. A change needs new weights: `python -m src.fpl.model.minutes.tune --save`.
- The rates' price start is `Settings.price_prior` in `rates/model.py`. An empty tuple switches it off.
- Ideas if the Track record shows a need: the chance to play in the first match after a news date (from the flag history), more price bands for rates.
