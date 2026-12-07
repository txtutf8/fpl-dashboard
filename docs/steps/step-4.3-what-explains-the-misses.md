# Step 4.3: What explains the misses

**Result:** one ranked list of challenger ideas. Each row is a driver that the model does not use, or a group of players that the model misses. Each row gives its size, its chance of pure luck and its sign this season.

**Status:** Built (7 Dec 2026). Not on the hourly jobs' path: `src/fpl/record/drivers.py` and `app/` only. No model change.
Real data: the check says "all checks OK" in 157 s (limit 300 s). 24 rows, each with a verdict: 3 worth a challenger (B4 penalty taker, D1 bonus, K5 backup keepers), 15 not shown, 2 too few, 4 needs data.
The test rules below are unchanged. Two of them cannot work as written on our data; both stay, and the pull request says why (`docs/how-it-works.md`, "Step 4.3", changes 1 and 2).
What was built, the readings of the group rules and the changes to accept: `docs/how-it-works.md`, "Step 4.3: what explains the misses".

**Depends on:** step 4 and step 4.1 (the record's rows and the gap per part), step 4.2 (the bar, the top end), step 4.4 (`src.fpl.stats`), step 2 and step 2b (the tables, with `as_of`),
step 1.6 (the set-piece orders), step 3a's back-test (`src.fpl.model.teams.backtest`: each match's expected goals, made at its deadline), step 11.1c (Record's Advanced row). Only their Outputs, as their files describe them.

**Decided 6 Dec 2026:**
- **The test rules are fixed in this file, before the first run.** A threshold set after the data is seen can hide a false find (the review of #92, change 4).
- **One list for all ideas.** The challenger slots of the plan (item 10: the top end and rotation forwards, penalty takers, the best idea) are rows of the same list. One rule ranks them all.
- **The list shows in the app:** Advanced › What explains the misses, under Record. It is there when GW18 is scored. Nothing is saved.

## Why
- The model misses for two reasons: luck, and drivers that it does not use (`docs/drivers.md`). Step 4.3 tells them apart.
- The bar's rule (30 Nov 2026): on a fail, no new features, main stays, and step 4.3 finds the cause. So step 4.3 also explains the bar's lost gameweeks.
- Challengers cost time: 3 at most, each with a back-test and 6 live gameweeks. The list gives the 3 ideas with the most evidence.
- The list reads the newest record each time. After the GW18 results it is complete.

## Six chunks

### 1. The misses (the input)
- The rows: step 4's `errors` table for main. Two records that never mix: the back-test (2022/23 to 2026/27 GW12; in-sample, R4) and the live record (from GW13).
- Miss = real points − projected points. Step 4.1's gaps split each miss by part: minutes, finishing, assists, clean sheet, bonus, other.
- Each idea uses the part it acts on, and the total miss.
- A group that needs one match per row uses gameweeks with one match only (step 4.4's rule for double gameweeks). The check counts the rows it leaves out.

### 2. The groups (one per idea)
- A group is a set of player-matches. Its rule uses only data known at the deadline (`as_of` = the deadline).
- One exception: past seasons' set-piece orders are one value from the season's end. Those rows are marked "with hindsight".
- Step 4.4's stats are read with `as_of` = the deadline.

| ID | Idea | Group (known at the deadline) | Part | Data |
|---|---|---|---|---|
| B4 | Penalty taker | The first player in `penalties_order` who is not flagged out | finishing | step 2's and 2b's players; past seasons with hindsight |
| B5 | Corners and free kicks | The first player in `corners_and_indirect_freekicks_order` or `direct_freekicks_order` who is not flagged out | assists | as B4 |
| A6 | Game state | His team's win chance 70% or more (from step 3a's expected goals, Poisson); also step 4.4's early-substitution share in its top 10% | minutes | step 3a's back-test, step 4.4 |
| A7 | One yellow card from a ban | 4 yellow cards before GW19, or 9 before GW32 | minutes | step 2's results |
| B6 | A new role | Step 4.4's threat or creativity ratio (last 5 ÷ season) 1.5 or more, and 0.67 or less | finishing, assists | step 4.4 |
| B3 | A key teammate is out | A key teammate (step 4.4) is flagged out at the deadline; his with-or-without shift, only with 3+ matches without and 30+ minutes in each (edge case B8) | finishing, assists | step 4.4, step 2 |
| C2 | The opponent forces defence | The opponent's club defence factor (step 4.4) in the top 5 or the bottom 5 | defensive | step 4.4 (2025/26 on) |
| B7 | Deserved points | Deserved minus real points over his last 6 matches, top 10% and bottom 10%. Scale xG to goals with step 3a's goal scale first (the review of #92) | total | step 4.4, step 3a |
| D1 | Bonus | The model's chance of a goal involvement or a clean sheet in the top 10% of rows | bonus | the record's rows |
| B9 | A club's level moves fast | Chunk 4 | total | step 2, step 3a's back-test |
| K1 | The top end (R5) | Projected 5 points or more | total | the record's rows |
| K2 | Rotation forwards | FWD with the confidence label medium | total | the record's rows |
| K3 | The minutes group 40–50% (R6) | Chance of 60+ minutes from 40% to 50% | minutes | the record's rows |
| K4 | Low-confidence defenders (R6) | DEF with the confidence label low | total | the record's rows |
| K5 | Backup keepers (step 3b.2) | Every keeper who is not his club's first keeper | minutes | the record's rows |
| A3 | Cup and European matches | Needs data (step 9) | — | — |
| A4 | Team news | Needs data (step 12) | — | — |
| A5 | A new manager | Needs data: the dates of manager changes are not saved | — | — |
| D3 | Noise off the pitch | Not an input (decided 5 Dec 2026) | — | — |

The groups with a top and a bottom (for example B6) give two rows, one for each end.

### 3. The test (rules fixed now)
For each group:
1. The mean miss per match, in its part and in total.
2. The standard error, clustered by player and season. The same player repeats; plain rows overstate the evidence.
3. The chance of pure luck: two-sided, from the mean and its standard error.
4. The mean miss per past season (2022/23 to 2025/26), and this season apart (back-test GW1–12 and live from GW13, each alone).
5. The size: matches per season in the group, and points per season (mean miss × matches per season).
6. The gain: the typical error (RMSE) of all rows, and of the group, when the group's mean miss is removed. This is an upper limit: a challenger gets less.
7. The top end: the group's share of each gameweek's top 20 projected players, and its mean miss there.

**The verdict (fixed now):**
- **Worth a challenger:** the chance of pure luck is under 1%, the sign is the same in at least 3 of the 4 past seasons, and this season's sign is not the opposite (when the group has 100+ matches this season).
- **Not shown:** every other group with data.
- **Too few:** under 200 matches in all seasons together.
- **Needs data:** no data yet.
- A row "with hindsight" is "worth a challenger" only when this season's rows (from the first daily file with orders) have the same sign.

Why 1%: the list has about 25 rows. At 5%, about one false find is likely.

**The order:** "worth a challenger" first, then the gain on all rows, largest first.

### 4. A club's level (driver B9; edge cases A9, C7)
- Per club and match: the total miss of its players, and its xG gap. The xG gap = real xG for and against − step 3a's expected xG for and against, made at the deadline.
- A real fall shows in xG and in points. Bad luck shows in points only.
- Output: the 20 clubs of this season, each with its miss and xG gap per match, over the season and over its last 6 matches. The check prints Man Utd's row (the live case of 5 Dec 2026).
- The B9 row in the list: clubs whose last-6 xG gap and points miss have the same sign, against the others.

### 5. The bar's lost gameweeks
- For each gameweek from GW13 to GW18 that fails a bar rule (step 4.2's `bar_status`):
  - the 20 players where FPL's projection beat ours by the most (our absolute miss − FPL's absolute miss), each with step 4.1's reason;
  - the count of each reason. The largest count is the first place to look.
- For a failed top-20 rule: which of our top 20 scored low, each with step 4.1's reason.
- No lost gameweek: one line, "No gameweek lost so far."

### 6. Advanced › What explains the misses (`app/`)
- A new screen in `app/advanced.py`'s registry, under Record. Record's Advanced row lists it.
- One row per idea: its name, the verdict word, points per season, the chance of pure luck, this season's sign. A tap opens the per-season numbers and the group's rule in one line.
- Two fold-outs: the clubs (chunk 4) and the bar's lost gameweeks (chunk 5).
- R4's line on top: "Past seasons: tuned on these, so flattering." A test checks it.
- Made when the screen opens, then cached. A line says "Built in N s".
- The electric look: existing names in `app/style.py` only, no new colour.

## Outputs (contract)
A new module, `src/fpl/record/drivers.py` (sphere 3). Each function takes `as_of` (None = now).
- `groups(as_of)`: one row per player-match and group: `season`, `gameweek`, `player_id`, `record` (backtest or live), `group_id`, `end` (top, bottom or none), `hindsight`.
- `table(as_of)`: one row per idea and end: `id`, `idea`, `end`, `rule`, `part`, `matches`, `matches_per_season`, `mean_miss`, `se`, `luck_chance`, `past_seasons_same_sign`,
  one column per past season's mean miss, `this_season_backtest_mean`, `this_season_live_mean`, `this_season_matches`, `points_per_season`, `rmse_gain_all`, `rmse_gain_group`,
  `top20_share`, `top20_mean_miss`, `hindsight`, `verdict`.
- `clubs(as_of)`: one row per club this season: `club`, `matches`, `miss_per_match`, `xg_gap_per_match`, `miss_last6`, `xg_gap_last6`.
- `bar_losses(as_of)`: one row per lost gameweek and player: `gameweek`, `rule`, `player_id`, `name`, `our_miss`, `fpl_miss`, `reason`.
- The check: `python -m src.fpl.record.drivers`.

## Package
- `src/fpl/record/drivers.py` (and helpers in `src/fpl/record/` if needed).
- `app/`: the screen and its registry entry.
- `tests/record/`: hand-made rows only. No real team ID anywhere.

## Done when
- [x] Each group in chunk 2 has its rule in `groups`. A test per group with hand-made matches: a later match does not change the group (no look-ahead). The hindsight rows are marked.
      (`tests/record/test_record_drivers.py`: B4, B5, A6, A7, B6, B3, C2, B7, D1, B9 and K1 to K5. Each test also proves that a read at a later deadline does change the group.)
- [x] The test rules on hand-made misses: an effect of +1 point in a group of 500 matches is "worth a challenger"; a group with no effect is "not shown";
      one player repeated 100 times counts as one cluster, not 100; a group with 150 matches is "too few".
- [x] Real data: every row of chunk 2's table is in the list, each with a verdict. The check prints the list, the top 5 with their numbers, and the run time (157 s).
- [x] Club level: the 20 clubs of this season. The check prints Man Utd's row (13 matches, miss −13.70 a match, xG gap −0.55; last 6: −18.05 and −0.96).
- [x] The bar's lost gameweeks: a test with a hand-made failed gameweek gives the 20 players and the reason counts. On real data, "No gameweek lost so far" while the bar has none.
- [x] Advanced › What explains the misses: a screenshot at 390 px, 2× (`docs/img/step-4.3-misses-*-390.png`). R4's line has a test.
- [x] `docs/how-it-works.md` has a "Step 4.3" section. `docs/drivers.md` gets each driver's result and status. The status table and `CLAUDE.md` are updated.
- [x] All tests pass (`-n auto --dist loadfile`). The check runs in under 5 minutes (157 s).

## How to check
`python -m src.fpl.record.drivers`. Its lines:
- "Rows": the back-test and live rows read, and the rows left out (double gameweeks, no club).
- "Groups": the matches per group and season. The hindsight rows.
- "The list": every row with its verdict. The top 5 with their numbers.
- "Clubs": the 20 clubs; Man Utd's row.
- "The bar": the lost gameweeks, or "No gameweek lost so far."
- "Look-ahead": the groups from the full data and from a copy without the later matches are equal.
- "Run time".

## What can go wrong, and how it shows
- **A false find.** About 25 tests: one can pass by luck. The 1% rule and the season rule guard it. A find still needs its challenger's back-test and 6 live gameweeks.
- **In-sample (R4).** Main's settings were chosen on the back-test rows. A group's miss can be smaller or larger live. The screen and the check say so.
- **Hindsight.** Past seasons' set-piece orders come from the season's end. A taker change looks known before it happened. Those rows are marked.
- **Overlap.** A penalty taker is often in the top end. The list shows each group alone. The challenger's back-test tests the fix.
- **Time.** The back-test record takes about 1 minute. Step 3a's back-test adds more. The check must stay under 5 minutes. The screen is cached.
- **Few live rows.** GW13 to GW18 give about 4,000 live rows. A group's live sign is "too few" until it has 100 matches.

## Risks
- R4: the back-test rows are in-sample. Each past-season number is labelled.
- R5: K1 (the top end) is a row of the list.
- R6: K3 and K4 are the two PROBLEM lines of the step checks. The decision after the GW15 results can use their rows.
- R7: the rules are fixed before the first run, so the check does not grade itself on a rule made to pass.
- R22: one step with no change to main.

## Edge cases (read groups A to D of `docs/edge-cases.md`; add new ones)
- B8: with or without at low minutes. B3's group uses only rows with 3+ matches without the teammate and 30+ minutes in each.
- B9: early substitutions use the final margin. A6's row says so.
- A21: the first-choice taker is injured. The group takes the first taker in the order who is not flagged out.
- A player who moved club: club groups use his club at the deadline.
- Double gameweeks: chunk 1's rule.
- 2022/23: xG, xA and starts start at GW16; no defensive data before 2025/26 (step 4.4's check). Groups that need them leave those rows out, and the check says so.

## Out of scope
- No model change. A find becomes a challenger in its own step: a back-test first, 3 challengers at most, 6 live gameweeks each.
- No new data source. A3, A4 and A5 stay "needs data". D3 is not an input (decided 5 Dec 2026).
- Top managers' moves (step 1.5): on hold.
