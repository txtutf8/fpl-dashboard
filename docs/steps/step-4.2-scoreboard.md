# Step 4.2: The live scoreboard

**Result:** each scored gameweek gets four measures (ranges, error by outcome band, top-end picks, captain) and, once the bar is written, a pass or fail against the bar.

**Status:** Built and merged (30 Nov 2026, #28). The check reports "all checks OK". Done after the GW13 results.
Nine changes from the plan, to accept in the pull request (see "Changes from the plan"). Done after the GW13 results (watch list).

**Depends on:** steps 3d.1 (ranges and labels in the saved files) and 4 (the Track record). Risk items R4 and R5 (`docs/risks.md`).

## Why
- GW13 is the first test on data the model has not seen (R4). The back-test chose many settings, so its numbers are partly in-sample.
- FPL is decided by about 30 players and the captain (R5). The typical error is mostly the many players who score 0–2.
- Step 4 already has pick quality: the real points of our top 5, 10 and 20 against FPL's and the season-average rule's. It lacks a ceiling (the real best top 20) and the captain.
- Step 3d.1 saves a range and a label for each projection. Nothing scores them yet.
- An error by outcome band (0 points, 1–2, 3–4, 5+) compares us with OpenFPL in its own terms (`docs/literature.md`, finding 12).

## The four measures
| # | Measure | Per gameweek | Compared with |
|---|---|---|---|
| 1 | Ranges | Share of real points inside p10–p90, by position and label. Typical error of low against high labels at the same projected points (step 3d.1's rule). | The file's own expected share (about 93%) |
| 2 | Outcome bands | Typical error (RMSE) for players who scored 0, 1–2, 3–4 and 5+ points. | FPL's projection, the season-average rule |
| 3 | Top-end picks | Real points of our top 20 (by projected points for the gameweek). Also as a share of the real best top 20 of that gameweek. | FPL's top 20, the season-average top 20, the real best top 20 |
| 4 | Captain | Real points × 2 of our number 1. | FPL's number 1, the season-average number 1, the gameweek's best player |

Rules:
- One pool per gameweek: the players with a saved projection and a real result. All rankings use the same pool (step 4's rule for FPL's number).
- Double gameweeks: a player's points for the whole gameweek, as FPL scores them.
- Captain: real points × 2. A captain who does not play scores 0 here (no vice-captain: the optimizer, step 6, adds it).
- Files saved before step 3d.1 have no ranges: measure 1 skips them. GW13 is the first file with ranges.
- Back-test numbers that chose a setting are marked "in-sample" in the check and on the dashboard (R4, Coder action).

## The bar (R4)
- The PM writes the bar for GW13–GW18 before the GW13 results (`docs/plan.md`, number 3). This step reads it from `config/bar.json` and shows pass or fail per gameweek and in total.
- Until the file exists, the check prints INFO "no bar yet" and the dashboard shows the measures without pass or fail.

## Outputs (contract)
New tables in step 4 (`src.fpl.record`), for the live record and the back-test, per variant:
- `ranges_live`: season, gameweek, variant, position, label, rows, real share inside, expected share.
- `outcome_bands`: season, gameweek, variant, band, rows, rmse, rmse_fpl, rmse_season_average.
- `top_end`: season, gameweek, variant, ours_top20, fpl_top20, average_top20, best_top20, ours_share_of_best.
- `captain`: season, gameweek, variant, ours (player and points × 2), fpl, average, best.
- `bar_status`: season, gameweek, variant, each rule of the bar, pass or fail; and a total row.

## Package
- `src/fpl/record/`: the new tables and check rules. `app/`: one "Scoreboard" card at the top of the Track record tab (live record first, back-test below it, marked "in-sample").
- `config/bar.json`: written from the PM's decision (not by this step's code). Format: "The bar file" above.
- Tests with hand-made gameweeks: a known top 20, a known captain, a known range.

## How to check
`python -m src.fpl.record.check` (about 3 minutes: step 3d's back-test and its ranges). The report adds a "Scoreboard" section per record:
top 20 and captain per season, the typical error by real points, the ranges by label. The new rule lines are listed in "The check's new lines".

## How to revise
- New measures: add a table to `scoreboard.py`. The other tables keep their columns.
- A new bar: the chat writes `config/bar.json`. The code does not change. A new measure for the bar needs one line in `MEASURES`.
- After a change of step 3d.1's simulation: `python -m src.fpl.record.shares`, then commit `range_shares.json`.

## As built (30 Nov 2026)
### Package
- `src/fpl/record/scoreboard.py`: the five tables, the pool, the totals, the bar (`load_bar()`, `bar_problems()`, `bar_status()`).
- `src/fpl/record/shares.py` and `range_shares.json`: the expected share of each range (see change 3). `python -m src.fpl.record.shares` makes it again.
- `src/fpl/record/rows.py`: four new row columns: `xpts_p10`, `xpts_p90`, `confidence`, `expected_share`. The back-test adds step 3d.1's ranges (`backtest_rows(..., ranges=True)`).
- `src/fpl/record/__init__.py`: `record.tables()` gives step 4's eight tables (`record.TABLES`) and the five scoreboard tables (`record.SCOREBOARD`). A `bar_file` argument; `Record.bar` and `Record.bar_problems`.
- `src/fpl/record/check.py`: six new rule lines (below) and a scoreboard section per record in the report. The back-test is marked "in-sample".
- `app/`: the Scoreboard card at the top of the Track record tab. `sources.RecordData` carries the bar.
- Tests: `tests/record/test_record_scoreboard.py` (39 cases), 4 cases in `tests/app/test_app_record.py`, the page test. The fake world got ranges, labels and a file without ranges.

### The tables (columns after record, variant, season, gameweek; an empty gameweek = the season total)
| Table | Columns |
|---|---|
| `ranges` | gameweeks, position (GK, DEF, MID, FWD, all), label (high, medium, low, all), rows, inside (real share), expected, low, high, ok (empty below 50 rows), rmse, rmse_high_same |
| `outcome_bands` | gameweeks, band (`did_not_play`, `up_to_2`, `3_to_4`, `5_plus`, `all`), rows, rmse, rmse_fpl, rmse_season_average, mae, mae_fpl, mae_season_average |
| `top_end` | gameweeks, players, ours_top20, fpl_top20, average_top20, best_top20, ours_share_of_best, fpl_share_of_best, average_share_of_best |
| `captain` | gameweeks, players, and for ours, fpl, average and best: player_id, name, points (× 2). Totals: points per gameweek, no names |
| `bar_status` | rule, measure, against, ours, benchmark, result, gameweeks_scored, gameweeks_passed, gameweeks_needed, gameweeks_left |

- `rmse_high_same`: the typical error of "high" rows at the same projected points (step 3d.1's projection bands), weighted by this group's rows. Bands with no high rows are left out.
- `bar_status` rows: one per rule per gameweek (rule = the rule's name; result pass, fail or "no data"); one per gameweek (rule `gameweek`: pass only if every rule passes; any fail: fail);
  one per season (rule `season`: passed and scored gameweeks, no result); and one for the bar's own season and gameweeks (rule `bar`: pass, fail or open).
  A gameweek with "no data" counts as scored, not passed. Open = not decided yet: enough gameweeks are left to pass, and too few have passed.
- Step 3e (30 Nov 2026): a live gameweek whose deadline passed and whose results are saved, with neither a saved file nor a scored rebuilt file, counts as a **fail**:
  one row with rule "No saved or rebuilt file" (fail), and the gameweek row fails. Before step 3e it stayed "left", so a gap kept the bar open and dropped out of the totals (risk review, point 1).
  A rebuilt file (rule 5) is scored like a saved one. `top_end`'s per-gameweek rows hold `source` ("saved" or "rebuilt") and `data_age_hours`; the card shows "rebuilt, data N h old".

### The bar file (`config/bar.json`, written by the chat)
This step reads the file. It does not write it. Example with the bar proposed in risk R4 (pass = main beats FPL and the season average on typical error,
and matches or beats FPL on top-end picks, in 4 of 6 gameweeks):
```json
{
  "_about": "The pass/fail bar for the first live gameweeks (risk R4). Written by the chat before the GW13 results.",
  "decided_on": "2026-12-01",
  "season": "2026-27",
  "first_gameweek": 13,
  "last_gameweek": 18,
  "gameweeks_needed": 4,
  "rules": [
    {"name": "Typical error below FPL's", "measure": "rmse", "against": "fpl", "test": "beats"},
    {"name": "Typical error below the season average's", "measure": "rmse", "against": "season_average", "test": "beats"},
    {"name": "Top 20 at least FPL's", "measure": "top20", "against": "fpl", "test": "matches_or_beats"}
  ],
  "on_fail": "No new features. Find the cause with step 4.3."
}
```
- `measure`: `rmse` or `mae` (all players of the pool; lower is better), `top20` or `captain` (higher is better).
- `against`: `fpl` or `season_average`; for `top20` and `captain` also `best`.
- `test`: `beats` (better by more than `margin`) or `matches_or_beats` (worse by at most `margin`). `margin`: points, 0 or more, default 0.
- A gameweek passes if every rule passes. The bar passes when `gameweeks_needed` of its gameweeks pass.
- A broken file is a PROBLEM in the check and a note on the card. Other keys (for example `_about`) are ignored.

### The check's new lines
- Scoreboard (back-test, in-sample) and Scoreboard (live): the four measures fill for each variant and scored gameweek; ranges for each gameweek with a range.
- Top end: our top 20 is step 4's `pick_quality` top 20 in every gameweek.
- Expected-share table: within 0.5 points of the exact share over all back-test rows, and within 1.5 points for each position and label with 200+ rows.
- Ranges (live): each position and label (season totals, 50+ rows) inside its range (step 3d.1's rule). The back-test's groups are judged by step 3d's check only, so a line is never judged twice.
- Bar: INFO "no bar yet" without the file; PROBLEM for a broken file; INFO per live gameweek ("PASS" or "FAIL", with each rule's numbers) and for the total; INFO for the back-test (in-sample) per season.

### Changes from the plan (to accept in the pull request)
1. **Outcome bands use OpenFPL's exact groups.** OpenFPL's "Zeros" are players who did not play. A player who played and scored 0 (or −1) is in "2 or less" ("Blanks").
   The plan said "0 points". Back-test: 2,406 rows played and scored 0 or less. With OpenFPL's groups the numbers compare with its paper. The table also has the average error, because the paper gives both (RMSE first).
2. **The table is `ranges`, not `ranges_live`.** It exists for both records: one word, one meaning. It also has the limits of step 3d.1's rule (`low`, `high`, `ok`), the label comparison (`rmse`, `rmse_high_same`), and position and label "all".
3. **The expected share of live rows comes from a table.** A saved file has the range, but not the simulation's share inside it. `range_shares.json` gives the simulation's average share per position and range (p10, p90),
   from the back-test (90,460 rows; a cell needs 30 rows, else the cell of all positions). Against the exact share: within 1.0 point for every position and label (in-sample);
   leaving one season out: within 1.4 points (groups of 200+ rows: 1.3); over all rows within 0.25 points. The check's limits are 2 points or more, so this is small.
   The other way, saving the share in step 3d's files, changes step 3d's Outputs. It is not needed now.
4. **One rule for totals.** A season total uses the gameweeks with FPL's number, if the season has any; else all its gameweeks. The plan had no total rule. Risk R5 asks for "per gameweek and in total".
5. **`bar_status` has one row per rule,** not one column per rule. The rules come from the file, so the columns cannot be fixed. A long table keeps one contract.
6. **Pass or fail is INFO, not PROBLEM.** PROBLEM means the system is broken. A failed bar is a decision for the chat (`on_fail`), and it must never be hidden in `config/accepted.json`.
7. **Captain totals are an average per gameweek** (× gameweeks gives the sum). Every total in the scoreboard is an average, so seasons of different length compare.
8. **The back-test record adds step 3d.1's ranges:** about 40 seconds per variant. The dashboard's back-test now loads in about 3 minutes (was about 1).
9. **The bar applies to every variant.** The card and the check's lines show main.

## Result (back-test, 30 Nov 2026, main, in-sample)
Totals over the 79 gameweeks with FPL's number. Past seasons: FPL's number saved for the previous gameweek (step 3d), so FPL is a weak benchmark here. Live gameweeks use `ep_next`.

| Season | GWs | Top 20: ours / FPL / avg / best | Ours of best | Captain: ours / FPL / avg / best |
|---|---|---|---|---|
| 2023/24 | 35 | 4.67 / 3.83 / 4.14 / 10.85 | 43% | 14.9 / 10.9 / 9.9 / 35.2 |
| 2024/25 | 34 | 4.84 / 4.00 / 4.15 / 10.67 | 45% | 15.9 / 14.4 / 16.1 / 34.1 |
| 2025/26 | 10 | 4.57 / 4.22 / 4.10 / 10.88 | 42% | 16.4 / 9.4 / 13.8 / 35.2 |
| 2026/27 (GW1–11, no FPL) | 11 | 4.64 / – / 3.85 / 10.99 | 42% | 16.0 / – / 6.5 / 33.8 |
| All | 79 | 4.73 / 3.95 / 4.14 / 10.77 | 44% | 15.5 / 12.2 / 13.0 / 34.7 |

Typical error by real points (all, 79 gameweeks; average error in brackets):

| Real points | Players | Ours | FPL | Season average |
|---|---|---|---|---|
| Did not play | 33,232 | 0.75 (0.38) | 0.91 (0.39) | 0.90 (0.39) |
| Played, 2 or less | 15,923 | 1.38 (1.08) | 2.12 (1.50) | 1.71 (1.22) |
| 3–4 | 2,076 | 1.42 (1.10) | 2.22 (1.81) | 1.83 (1.44) |
| 5+ | 4,666 | 5.67 (4.91) | 5.78 (4.91) | 5.78 (4.97) |
| All | 55,897 | 1.91 (0.99) | 2.18 (1.13) | 2.06 (1.05) |

Ranges (all 125 gameweeks, 90,460 rows): 93.4% inside, 93.3% expected. High 94.1% (93.8%), medium 90.1% (91.1%), low 92.6% (92.6%). Rotation forwards 87.6%: step 3d's accepted line.
Labels at the same projected points: low 1.96 against high 1.87, medium 2.72 against 2.67. The same numbers as step 3d.1.

What it shows:
- **Our lead is in the low bands.** For players who scored 5+, our typical error is only 0.11 below FPL's, and the average error is the same (4.91). This is risk R5: the top end decides FPL, and it is where we gain least.
- **The captain is the largest lever.** Ours averages 15.5 points per gameweek; the best player 34.7. In 2024/25 the season-average rule's captain (16.1) beat ours (15.9).
- Our top 20 matches step 4's top 20 in all 125 gameweeks (the same pool and sort).
- OpenFPL's paper (one gameweek ahead, typical error): did not play 0.82, 2 or less 1.29, 3–4 1.52, 5+ 5.14. Other seasons and players, so a rough guide only.

## Done when
- [x] The five tables exist for the back-test (marked in-sample) and for the live record. Tests prove each rule with hand-made gameweeks (39 cases; the live record with fake files, one without ranges and a double gameweek).
- [x] The back-test numbers of measure 3 match step 4's existing top-20 numbers for the same pool: 125 of 125 gameweeks (a check line).
- [x] The dashboard shows the scoreboard card. With no scored live gameweek it says so ("No live gameweek is scored yet. The live scoreboard starts when GW13's results are saved.").
- [x] With `config/bar.json` present, the check prints pass or fail per gameweek. Without it: INFO. Tested with fake bar files; the real file waits for the chat.
- [x] All tests pass. `python -m src.fpl.record.check` reports "all checks OK".
- [ ] After the GW13 results: the live scoreboard has GW13 (watch list).

## Edge cases
Read group D (fixtures) and F13 in `docs/edge-cases.md`.
- Two players tie for number 1: take the lower player ID, as step 4 sorts. Tested.
- A blank gameweek for our number 1's club cannot happen: the pool holds only players with a match in that gameweek.
- D2, a match moves after the deadline: step 4 leaves the player-gameweek out, so every measure leaves it out too.
- F13, a file saved before step 3d.1: no range, so measure 1 leaves its rows out. The other three measures use them. Tested (fake GW2 file).
- A double gameweek: the gameweek's points count for measures 2 to 4. Measure 1 leaves it out: each match has its own range, and the sum has none. Tested.
- A gameweek with fewer than 20 players in the pool: no top 20 (empty), as step 4's pick quality.

## Out of scope
- No change to main's projections. No optimizer: the captain here is simply our number 1.
- The pass/fail bar itself is a PM decision, not this step's.
