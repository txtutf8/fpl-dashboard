# Step 4: Track record

**Result:** The system shows how good its projections were, and where it was wrong.

**Status:** Built (29 Nov 2026). The check reports "all checks OK". The back-test fills every table now.
The live tables fill after the GW13 results (about 5 Dec 2026): run the check again then (watch list).
Three changes to the plan, accepted on 30 Nov 2026 (see "Changes from the plan").
Step 4.1 done (30 Nov 2026): "Why we missed" by part, and accepted check lines. Its three changes to the plan were accepted on 30 Nov 2026. See "Step 4.1".

**Depends on:** steps 2 and 3d.

## Inputs
- Step 3d: `data/projections/<variant>/gwNN.csv.gz` (frozen projections) and `gwNN.meta.json` (save time, settings). Live record.
- Step 3d: its back-test (`src.fpl.model.points.backtest`). Back-test record.
- Step 2: `player_gameweeks` (actual points), `players` (FPL's `ep_next` from the newest list before each deadline, as a benchmark).

**Build now (29 Nov 2026):** the back-test fills every table today. The live tables fill from GW13: the first saved projections
come before its deadline (1 Dec 2026), and its results after its last match. Test the live part with fake saved files.

## Outputs (contract)
| Table | Content |
|---|---|
| `errors` | One row per player per gameweek: projected, actual, error, minute bucket projected vs actual, miss reason |
| `summary` | Per variant, per gameweek and overall: average error, bias, top-10 hit rate, FPL `ep_next` error |
| `variant_comparison` | Each challenger against `main`, on the same players and gameweeks: error difference, the share of gameweeks it was better, and its calibration |
| `calibration` | Per projection group (0–2, 2–4, 4–6, 6–8, 8+): average projected, average actual, count. Above 3 points also 1-point groups (3–4, 4–5, 5–6, 6+): the top end decides captains and premium picks |
| `pick_quality` | Per gameweek: the average actual points of the top 5, 10 and 20 players, ranked by each variant, by FPL's `ep_next` and by the season-average rule |
| `bias_by_position` | GK, DEF, MID, FWD: average error |
| `biggest_misses` | The largest errors, with reason |
| `luck` | One row per player, for the season so far: goals − xG, assists − xA, points − projected points, and for each gap a luck score (see below) |

Use: `from src.fpl import record`, then `record.tables("live")` or `record.tables("backtest")`. Each gives a dict with the eight tables.
Step 4.2 (30 Nov 2026) adds five scoreboard tables to the same dict (`record.SCOREBOARD`): see `step-4.2-scoreboard.md`. The eight tables keep their columns.
The back-test takes about 1 minute (step 3d's back-test), and about 40 seconds more per variant for step 4.2's ranges. The dashboard (step 5) caches it.

### The columns (built 29 Nov 2026)
Every table starts with `record` ("live" or "backtest"), `variant` and `season` (for example "2026-27"; "all" = all seasons of the record).
Signs: **error** = projected − actual (+ = too high), as step 3d's bias. A **gap** = what happened − what was expected (+ = more than expected).

| Table | Columns after record, variant, season |
|---|---|
| `errors` | gameweek, player_id, name, position, n_fixtures, chance_to_play, projected, actual, error, bucket_projected, bucket_actual, minutes, goals, xg, assists, xa, reason, fpl_projected, season_average, gap_minutes, gap_finishing, gap_assists, gap_clean_sheet, gap_bonus, gap_other |
| `summary` | gameweek (empty = the whole season), gameweeks, rows, mae (average error), rmse (typical error), bias, top10_hit_rate, fpl_rows, mae_on_fpl_rows (ours on FPL's rows), fpl_mae, fpl_bias |
| `variant_comparison` | main, rows, gameweeks, mae, main_mae, mae_difference, rmse, main_rmse, rmse_difference, bias, main_bias, better_gameweeks, share_better, calibration_error, main_calibration_error |
| `calibration` | groups ("2-point" or "1-point above 3"), group, rows, projected, actual, difference, se |
| `pick_quality` | gameweek, ranked_by ("variant", "fpl" or "season_average"), players, top_5, top_10, top_20 |
| `bias_by_position` | position, rows, mae, bias |
| `biggest_misses` | gameweek, rank, player_id, name, position, projected, actual, error, reason (10 per gameweek) |
| `luck` | player_id, name, position, minutes, goals, xg, goals_gap, goals_luck, goals_chance, assists, xa, expected_assists, assists_gap, assists_luck, assists_chance, gameweeks, points, projected, points_gap, points_luck, gap_minutes, gap_finishing, gap_assists, gap_clean_sheet, gap_bonus, gap_other |

- `reason` (step 4.1): `injury`, `minutes`, `goals`, `assists`, `clean_sheet`, `deductions`, `defensive`, `bonus`, `saves` or `other`.
  Labels: "Injury after the deadline", "Minutes and rotation", "Goals", "Assists", "Clean sheets", "Goals conceded and cards",
  "Defensive contributions", "Bonus", "Saves", "Other". `record.REASONS` holds them in this order. Before step 4.1: `injury`, `minutes`, `finishing`, `other`.
- `bucket_projected`: the most likely bucket ("0", "1-59", "60-89", "90"). `bucket_actual`: the real one. Both empty in a double gameweek.
- `gap_*`: actual − projected points per part. They add up to actual − projected. `gap_other` = saves, defensive points, cards and goals conceded.
- `*_chance`: the chance that luck alone gives a gap this large or larger, on the same side.

Miss reasons (step 4.1, rules in this order):
1. **Injury after the deadline:** the player had a 75%+ chance at the deadline and played 0 minutes.
2. **Minutes and rotation:** he played 0 minutes. Every part is then 0 because he did not play.
3. **The part with the largest gap in the direction of the miss.** The gap of a part = real − projected points of that part
   (step 3d's eight parts). For a projection that was too high, the most negative gap; too low, the most positive gap.
   Parts: minutes (appearance points), goals, assists, clean sheets, goals conceded and cards, defensive contributions, bonus, saves.
   Equal gaps: the first in this order. "Other": a gap that no part explains (in a double gameweek: appearance, saves,
   goals conceded and defensive points, which cannot be summed over two matches), and rows with no error.

The rules before step 4.1 (29 Nov 2026): injury; the real minute bucket differs from the most likely bucket; goals or assists differ from xG or xA by 1 or more; other.

## How to measure luck (decided 29 Nov 2026)
1. **The gap:** what happened − what was expected. For example goals − xG.
2. **The luck score:** the gap ÷ the normal spread by chance. For goals, the spread is about √xG.
   Example: 9 goals from 5.0 xG gives +4 ÷ 2.2 = +1.8. A score above +2 or below −2 is rare for one player.
   But with 600 players, some players always look lucky by chance. Show this with the score.
3. **Simulation:** replay the player's chances many times with their xG. The share of replays with this many goals or more = the chance that luck alone explains it.
4. **Repeat test:** compare the first half of a season with the second half. Skill repeats. Luck does not. The check prints how much repeats.

Points luck is split by part: minutes, finishing, assists, clean sheets and bonus. This is the same split as the miss reasons.

## Three checks from the step 3d review (29 Nov 2026)
1. **Pick quality.** FPL decisions use the top of the list, so the average error is not enough.
   Back-test of step 3d (past seasons, next gameweek): top 5 averaged 5.66 points (season-average rule 4.86, FPL's past number 4.87); top 10: 5.14 (4.54, 4.41).
2. **Top end.** Players projected at 5–6 points scored 6.00 on average (302 rows, projected 5.35); 6+ scored 6.86 (88 rows, projected 6.60).
   The order is right, but the top numbers are a little low. The 1-point groups show if this stays.
3. **Live against back-test.** Step 3d's back-test takes its inputs from the back-test code of steps 3a–3c; the live job uses their normal outputs.
   For the same gameweeks, compare the error of the saved projections with the back-test's error. A large gap means the two paths differ.

## Step 4.1: "Why we missed" by part, and accepted check lines (planned and built 30 Nov 2026)
Two small parts in one session.

### Part A: "Why we missed" by part
- Problem: the reason rules ran in order, and "finishing" needed a gap of 1+ between goals and xG. One goal from 0.3 xG was never "finishing".
  Back-test: minutes 37%, injury 9%, finishing 2%, other 52%. "Other" hid goals, clean sheets and bonus.
- Plan: give each miss the part with the largest gap between real and projected points: minutes, goals, assists, clean sheet, bonus, defensive, deductions.
  The parts are already in step 3d's table and step 4's luck split. Keep the injury reason first (it is a fact, not a gap).
- Built: the rules in "Miss reasons" above. `metrics.part_gaps()` gives each part's gap; `metrics.reasons()` picks the reason.
  The check has a new rule line: "Why we missed: 'Other' holds x% of the error size (limit 10%)".
  The dashboard card lists each reason with its share, largest first (see "Changes from the plan of step 4.1").

Result (back-test, main, share of the error size):

| Reason | 2023/24 | 2024/25 | 2025/26 | 2026/27 (GW1–11) | All |
|---|---|---|---|---|---|
| Goals | 32% | 31% | 28% | 27% | 30% |
| Minutes and rotation | 22% | 22% | 20% | 21% | 21% |
| Clean sheets | 19% | 21% | 22% | 23% | 21% |
| Assists | 10% | 9% | 9% | 8% | 9% |
| Injury after the deadline | 9% | 9% | 9% | 8% | 9% |
| Goals conceded and cards | 8% | 7% | 6% | 7% | 7% |
| Defensive contributions | – | – | 5% | 5% | 2% |
| Bonus | 1% | 1% | 1% | 1% | 1% |
| Saves | 1% | 1% | 0% | 0% | 1% |
| Other | 0% | 0% | 0% | 0% | 0% |

- "Other" fell from 52% to 0%. The back-test has single-match gameweeks only; in a live double gameweek, "other" holds the parts that cannot be split by match.
- "Minutes and rotation" fell from 37% to 21%. The old rule named every bucket change "minutes", also 85 minutes instead of 90.
  Now a bucket change is "minutes" only when the appearance points differ most. 29% of the error size has a bucket change and another reason, mostly a goal or a clean sheet.
- Defensive contributions started in 2025/26, so the older seasons have none.

Changes from the plan of step 4.1 (and why):
1. **0 minutes is always "Minutes and rotation"** (after the injury rule). With 0 minutes every part is 0 because he did not play.
   Without this rule 170 of 50,761 such rows (0.2% of the error size) got another part, for example "Goals" for a forward with a large goals part and a 50% chance to play.
2. **The largest gap in the direction of the miss**, not the largest gap of either sign. Example: a goal (+4), no clean sheet (−4.5) and bonus (+1.5): he scored 1 point more than projected.
   The reason is "Goals", not "Clean sheets". This changes 3,160 rows (1.2% of the error size).
3. **Saves is a part too.** The plan listed seven parts; step 3d's table has eight. With saves, every part of step 3d's table is a reason (one rule). Saves hold 1%.
4. **The dashboard card is a list of bars, not one stacked bar.** Nine reasons in one stacked bar give thin slices and nine colours.
   A list with one bar per reason, largest first, reads on a phone. Reasons with no rows are left out.

### Part B: accepted check lines
- Problem: the minutes check reports PROBLEM every run for a line that was accepted on 29 Nov 2026 (players given 80–90% for 0 minutes sat out 91%, limit 90%).
  A check that is always red cannot show a new problem.
- Plan: one file, `config/accepted.json`. Each entry: the check, the exact rule, the date accepted, the reason, and a re-test date (or gameweek).
  An accepted line prints as INFO "accepted until <date>: <reason>". After the re-test date it is PROBLEM again. A different PROBLEM line is never hidden.
  One small shared helper that every check can use. First entry: the minutes calibration line, re-test after GW15.
- Built: `src/fpl/accepted.py` and `config/accepted.json`. All eight checks end with the helper (`accepted.finish(results, "<check module>")`).
  - `check`: the check's module, as you run it. `rule`: the exact start of the PROBLEM line (the numbers after it can change).
    `accepted_on`, `reason`, and one re-test time: `until` (a date, accepted up to and including that day) or `until_gameweek`
    (accepted until step 1 saves that gameweek's results: `data/gameweeks/gwNN.json.gz`).
  - Before the re-test time: INFO "Accepted until GW15's results are saved (accepted on 29 Nov 2026): <reason> The line: <the original line>".
  - After it: the original PROBLEM line, with "that time has passed. Re-test it, then fix it or accept it again".
  - Only PROBLEM lines of the same check that start with the exact rule change. The same group in "past seasons" is a different line.
  - An entry whose line no longer shows gives INFO "Accepted line not seen": remove it after the re-test.
  - A broken file (bad JSON, a missing field, an unknown check, no or two re-test times) is a PROBLEM line in every check.
  - Standard library only: the collector's check uses it, and the collector job installs only requests. The collector's dependency test scans it.
- Result (30 Nov 2026): the minutes check reports "all checks OK". The accepted group shows as one INFO line until GW15's results are saved (about 15 Dec 2026).

### Done when (step 4.1)
- [x] "Other" is below 10%: 0% in every season of the back-test. The check has a rule line for it.
- [x] The hand example still matches: the 10 players through the rules, and in the real back-test (the check's two hand-example lines are OK). Its reasons use the new rules (table above).
- [x] The dashboard card shows the new reasons (one bar per reason, from `record.REASONS`).
- [x] The minutes check reports "all checks OK" with one INFO line for the accepted group.
- [x] A test shows that the line turns PROBLEM after its date (and after its gameweek's results), and that a new PROBLEM in the same check still shows.

## Two kinds of record
- **Live:** projections saved at real deadlines. This is the true record.
- **Back-test:** projections made afterwards for past gameweeks, with only data from before each deadline.
  The dashboard labels these as "back-test".

All tables have a `variant` column.

## Method
1. **Live rows.** Each saved file of each variant (`data/projections/<variant>/gwNN.csv.gz`).
   - Only the rows for the file's own gameweek count: the projection made at that gameweek's deadline (target = made-for gameweek).
   - A file counts only if its meta file proves a save before the deadline. Else the check shows PROBLEM, and the file is left out.
   - A file waits until step 2 has the gameweek's results.
   - One row per player per gameweek. A double gameweek sums the two matches; its chance to play is the first match's.
   - **The real schedule decides (edge case D2).** A player-gameweek counts only if its projected matches are the matches he really played in that gameweek.
     If a match moved after the deadline, the player-gameweek is left out. The check counts these in an INFO line.
   - FPL's number: `ep_next` in the newest list before the deadline (and after the previous deadline). Season average: his points per match before the gameweek.
2. **Back-test rows.** Step 3d's back-test inputs (made once), projected with each active variant's settings.
   Single-match gameweeks of 2023/24 to 2026/27. FPL's number: step 3d's choice (past seasons: the number saved for the previous gameweek).
3. **Tables.** Each record makes its eight tables from its own rows only. A record that gets rows of the other record stops with an error.
4. **Top-10 hit rate.** Per gameweek: the share of our top 10 (by projection) in the real top 10. A player is in the real top 10 if he scored at least the 10th best score (ties count).
5. **Pick quality.** All three rankings rank the same players: in a gameweek where at least half of the rows have FPL's number, the players with FPL's number. Else all players, and no FPL row.
6. **Variant comparison.** On the rows that both variants have. "Better in a gameweek" = a lower typical error in that gameweek (see "Changes from the plan").
   Calibration error = the average gap between projected and actual over the 2-point groups, weighted by rows (0 = perfect).
7. **Luck.** One row per variant, season and player with minutes in the season (the goals and assists columns use every match of the season).
   - Goals: gap = goals − xG; score = gap ÷ √xG; chance = the Poisson chance of this many goals or more (or fewer).
     With xG per match, replays of his matches follow a Poisson curve with his total xG. So the share of replays is calculated exactly, not drawn at random: the same answer, with no noise. A test compares it with 200,000 random replays.
   - Assists: the same with expected assists = xA × the season's FPL assists per xA (see "Changes from the plan").
   - Points: gap = actual − projected in the record's scored gameweeks. Spread: the variance of one player-gameweek is 2.59 × projected + 0.22 × projected²
     (fitted on the back-test of 2023/24 to 2025/26; real ÷ modelled variance 0.98 to 1.07 per season). Empty for a player with no scored gameweek.
   - The check prints how many players have a score beyond ±2, and how many luck alone gives (the sum of each player's Poisson chance; for points 4.55% of players).
8. **Repeat test.** Per gap: the slope b in "second-half gap = b × first-half gap rate × second-half expected value", pooled over the full past seasons (the same form as step 3c).
   Players with at least 2 xG, 2 expected assists or 20 projected points in each half.

### Changes from the plan (and why)
1. **Injury comes before minutes in the miss reasons.** In the planned order the injury rule could never be true.
   A player with a 75%+ chance to play has at most 25% for 0 minutes, so one of his playing buckets is his most likely bucket. 0 minutes then always met the minutes rule first.
   With injury first, 6% to 9% of the error size gets this reason (back-test).
2. **Assists luck uses expected assists, not raw xA.** FPL gives 1.36 to 1.42 assists per xA (2023/24 to 2026/27): it also counts a rebound, a deflection and a won penalty.
   Against raw xA almost every creative player looks lucky. The luck table keeps `xa` and adds `expected_assists`; the gap and the score use expected assists.
   The miss-reason rule keeps raw xA, as planned (a 1-assist threshold; the difference is small there).
3. **"Better in a gameweek" uses the typical error, not the average error.** The average error favours lower projections, because most players score 0 or 1 (step 3d).
   A test challenger with 0.85 assists per goal had a lower average error in all 125 back-test gameweeks, and a higher typical error overall. By the typical error it is better in 49 of 125.

Other choices (no change to the contract):
- **Double gameweeks.** One row with the summed points. No minute buckets (the minutes per match are not in step 2). The appearance part of the luck split goes to `gap_other`.
- **Players with no projection** (a new player, a match added after the deadline) and **projected players with no result row** are left out, and counted in INFO lines.
- **Names** come from the player list before the deadline (live), from step 2b (past seasons) or from step 2's newest list (this season's back-test).

## Result (29 Nov 2026)
The live record has no saved file yet. The back-test record (main, 90,460 player-gameweeks):

| Season | Gameweeks | Average error | Typical error | Bias | Top-10 hit rate | Ours on FPL's rows | FPL |
|---|---|---|---|---|---|---|---|
| 2023/24 | 38 | 0.957 | 1.900 | +0.01 | 17% | 0.956 | 1.113 |
| 2024/25 | 38 | 1.000 | 1.892 | +0.02 | 21% | 1.003 | 1.142 |
| 2025/26 | 38 | 0.999 | 1.918 | +0.02 | 13% | 1.025 | 1.174 |
| 2026/27 (GW1–11) | 11 | 1.186 | 2.126 | −0.11 | 12% | – | from GW13 |
| All | 125 | 1.002 | 1.922 | +0.01 | 16% | 0.985 | 1.133 |

The same numbers as step 3d's back-test. The top-10 hit rate is low for every method: the real top 10 of a gameweek is mostly luck (goals, bonus).

**Pick quality** (average real points of the top players; gameweeks where all three rankings have a list):

| Season | Gameweeks | Ours: top 5 / 10 / 20 | FPL's number | Season average |
|---|---|---|---|---|
| 2023/24 | 35 | 5.71 / 5.13 / 4.67 | 4.65 / 4.31 / 3.83 | 4.90 / 4.68 / 4.14 |
| 2024/25 | 34 | 6.30 / 5.45 / 4.84 | 5.15 / 4.49 / 4.00 | 5.21 / 4.80 / 4.15 |
| 2025/26 | 10 | 5.70 / 5.01 / 4.58 | 4.44 / 4.48 / 4.22 | 5.22 / 4.79 / 4.10 |
| 2026/27 | 11 | 5.69 / 5.11 / 4.86 | from GW13 | 3.44 / 3.85 / 3.85 |

Our top 5 beats both benchmarks by about 1 point per player per gameweek in every season.

**Top end** (all back-test rows): 3–4: projected 3.42, real 3.52 (8,394 rows). 4–5: 4.36, 4.48 (1,958). 5–6: 5.34, 6.00 (319). 6+: 6.60, 6.86 (88).
The order is right. The top is a little low, as the step 3d review found: 5–6 is 0.66 low (2.4 standard errors).

**Bias by position:** GK −0.005, DEF +0.043, MID −0.016, FWD −0.004. No position is off by more than 0.05 points.

**Why we missed** (share of the error size; step 4.1 rules, all seasons): goals 30%, minutes and rotation 21%, clean sheets 21%, assists 9%,
injury after the deadline 9%, goals conceded and cards 7%, defensive contributions 2% (5% from 2025/26, when they started), bonus 1%, saves 1%, other 0%.
Before step 4.1: minutes and rotation 37%, injury 9%, finishing luck 2%, cards and other 52%.

**Luck, 2026/27 (GW1–11, 461 players with minutes):** goals − xG beyond ±2: 11 players (luck alone: about 19). Assists: 26 (about 20). Points: 33 (about 21).
FPL gave 1.36 assists per xA this season.

**Repeat test** (2023/24 to 2025/26): goals − xG 1% repeats (166 players; step 3c: 1%). Assists 13% (153). Points − projected 8% (785): most of a player's gap against our projection is luck.

**Hand example** (2025/26, GW20, main). Worked out by hand from FPL's raw file and step 3d's chances; the `errors` table gives the same values.

The reasons use the step 4.1 rules. Largest gap = the part with the largest gap in the direction of the miss (real − projected points).
The real points per part were worked out from FPL's raw stats (for example Rice: 90 minutes 2, two goals 10, 14 defensive actions 2, bonus 3 = 17).

| Player | Chance to play | Most likely | Minutes | Real bucket | Goals / xG | Assists / xA | Projected | Real points | Error | Largest gap | Reason (4.1) | Before 4.1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Ekitiké (FWD) | 95.1% | 60-89 | 0 | 0 | 0 / 0.00 | 0 / 0.00 | 3.96 | 0 | +3.96 | – | Injury | Injury |
| Ampadu (MID) | 86.4% | 90 | 0 | 0 | 0 / 0.00 | 0 / 0.00 | 3.24 | 0 | +3.24 | – | Injury | Injury |
| Mateus Mané (FWD) | 84.0% | 90 | 85 | 60-89 | 1 / 0.04 | 1 / 0.03 | 2.61 | 12 | −9.39 | goals +3.37 | Goals | Minutes |
| Ben Davies (DEF) | 18.6% | 0 | 87 | 60-89 | 1 / 0.49 | 0 / 0.07 | 0.50 | 9 | −8.50 | goals +5.96 | Goals | Minutes |
| Harrison Reed (MID) | 30.0% | 0 | 1 | 1-59 | 1 / 0.04 | 0 / 0.00 | 0.38 | 8 | −7.62 | goals +4.98 | Goals | Minutes |
| Declan Rice (MID) | 63.4% | 90 | 90 | 90 | 2 / 0.53 | 0 / 0.06 | 2.68 | 17 | −14.32 | goals +9.64 | Goals | Finishing |
| Vitaly Janelt (MID) | 87.5% | 90 | 90 | 90 | 0 / 0.01 | 2 / 0.42 | 2.83 | 11 | −8.17 | assists +5.75 | Assists | Finishing |
| Malick Thiaw (DEF) | 92.4% | 90 | 90 | 90 | 1 / 0.46 | 0 / 0.01 | 3.95 | 17 | −13.05 | goals +5.58 | Goals | Other |
| Nick Pope (GK) | 89.7% | 90 | 90 | 90 | 0 / 0.00 | 0 / 0.00 | 3.18 | 6 | −2.82 | clean sheet +2.95 | Clean sheets | Other |
| Bruno Fernandes (MID) | 48.5% | 0 | 0 | 0 | 0 / 0.00 | 0 / 0.00 | 2.22 | 0 | +2.22 | – | Minutes | Other |

- Ekitiké: 95% to play and 0 minutes. Under the planned order of step 4 the minutes rule would catch him first (his most likely bucket is 60-89).
- Mané: 85 minutes instead of 90 changed little. A goal and an assist from 0.07 xG and xA gave the gap: goals +3.37, bonus +2.74, assists +2.71.
- Ben Davies: a 19% chance to play, then 87 minutes and a goal. The goal is worth more (+5.96) than the appearance (+1.74).
- Thiaw: a goal from 0.46 xG is a gap of 0.54 goals, below the old limit of 1. In points it is +5.58, more than his clean sheet (+2.96).
- Pope: the clean sheet (+2.95) is the largest gap. His saves gap (−0.58) is in the other direction, so it does not count.
- Bruno Fernandes: 0 minutes, but only a 49% chance to play: not "Injury". 0 minutes: "Minutes".

## Done when
- [x] With two variants, every table fills for both, and `variant_comparison` compares them on the same rows.
  Tests: two live variants and two back-test variants (fake world). Scratch run on the real back-test with a test challenger (0.85 assists per goal):
  every table fills for both; the comparison uses all 90,460 shared rows (average error 0.999 against 1.002, typical error 1.9226 against 1.9223).
- [x] The `luck` table fills for each player with minutes this season. Luck scores use the rule above. 461 players (2026/27, GW1–11), live and back-test.
- [ ] Every table fills for each gameweek that has saved projections and results. Back-test: 125 gameweeks. Live: tested with fake files (GW1–4, a double and a blank gameweek, a moved match).
  Open: the real live record starts with GW13's results (about 5 Dec 2026, watch list). Tick this line then.
- [x] A hand-checked example of 10 players matches the `errors` table. See "Hand example".
- [x] Live and back-test rows never mix. Each table holds one record; live rows come only from proven saved files. Tested, and a check rule.
- [x] `pick_quality` fills for each gameweek, for each variant and for the two benchmarks. The season average in every gameweek; FPL's number in 79 of 125 back-test gameweeks (the past-season source missed the rest), and in every live gameweek.
- [x] The check prints the live error against the back-test error for the same gameweeks, and the 1-point groups above 3 points. The live part shows INFO until GW13's results.
- [x] All tests pass. The check reports "all checks OK". Tests: 462 pass (57 new).

## How to check
`python -m src.fpl.record.check` (about 70 seconds; about 3 minutes with step 4.2's ranges). It prints the summary in plain English, for example "Average error: ±1.00 points. FPL's error: ±1.13."
For each record and variant: the summary per season, pick quality, the calibration (2-point and 1-point groups), bias by position, why we missed,
the biggest misses of the newest gameweek, luck (players beyond ±2 against luck alone) and the repeat test. Then the live error against the back-test error.

Rule lines (OK, PROBLEM or INFO):
- Hand example (rules): the 10 rows through the `errors` code give the hand values.
- Hand example (back-test): the same 10 rows in the real back-test. INFO if their projections changed (an input step changed its back-test; update `examples.py`).
- Back-test record / Live record: every table fills for each variant and each scored gameweek; pick quality ranks by each method.
- Variant comparison: INFO with one variant; OK when each challenger is compared with main on all shared rows.
- Luck: a row for each player with minutes this season.
- Live record: INFO before the first file and while files wait for results; PROBLEM for a file with no proof of a save before its deadline; INFO counts of moved matches, missing results and missing projections.
- Never mix.
- Live against back-test: INFO below 1,000 shared player-gameweeks; PROBLEM if the live average error is more than 0.10 points higher.
- Why we missed (step 4.1): OK if "other" holds less than 10% of the error size, for each record with rows.
- Accepted lines (step 4.1): a PROBLEM line in `config/accepted.json` prints as INFO until its re-test time. A broken file is a PROBLEM.

## Package
- `src/fpl/record/__init__.py`: `tables()`, `live_record()`, `backtest_record()`, `build()`.
- `src/fpl/record/rows.py`: the scored rows of each record: the saved files, the real schedule, results, names, FPL's number.
- `src/fpl/record/metrics.py`: `errors` and the per-gameweek and per-season tables, the miss reasons (`part_gaps()`, `reasons()`), the luck split.
- `src/fpl/record/luck.py`: the `luck` table, the Poisson chances and the repeat test.
- `src/fpl/record/examples.py`: the 10 hand-checked players.
- `src/fpl/record/check.py`: the check.
- `tests/record/`: 57 tests with a small fake world (4 clubs, saved files for GW1–4, a double and a blank gameweek, a moved match). Step 4.1: 68 (11 new).
- Step 4.1: `src/fpl/accepted.py` (accepted check lines, used by every check), `config/accepted.json`, `tests/accepted/` (24 tests).

## Out of scope
Changes to the model. This step only measures.
Not built: scores for projections further ahead (a GW13 file's numbers for GW14 to GW38). Only each deadline's next gameweek is scored.

## How to revise
You can add new measures. The dashboard sees no difference if the existing tables keep their columns.
- The live tables grow with each gameweek. Nothing is saved: the tables are made from the frozen files each time.
- After step 1.4 (season folders), the live record must read each season's files: the file names hold only the gameweek.
- The points spread (2.59 and 0.22 in `luck.py`) can be fitted again after each season.
