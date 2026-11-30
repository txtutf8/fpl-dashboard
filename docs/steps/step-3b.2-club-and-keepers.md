# Step 3b.2: Role at his own club, and one keeper per match

**Result:** A long run on the bench at a player's current club counts as his role, not as an injury. A team's keepers share one place: their chances to play add up to about 1.

**Status:** Done (30 Nov 2026). The check reports "all checks OK". Arrizabalaga: 75% → 11% to play in GW13 (accepted; see "Done when"). The four decisions in "Result" were accepted on 30 Nov 2026.
**Merge before the GW13 deadline (Tue 1 Dec 2026, 18:30 UTC).**
The save job refreshes the GW13 file until the deadline, so the frozen file then includes this fix, and no variant is needed.
After the deadline, a change to the minutes model must run as a variant for 6 gameweeks.

**Depends on:** steps 3b and 3b.1.

## Why
1. **The dashboard showed Arsenal's backup keeper almost level with the starter (30 Nov 2026).**
   - Raya: 90 minutes in GW1 to GW10, 69 in GW11. Fit (status "a", 100%). Chance to play in GW13: 86%.
   - Arrizabalaga: 0 minutes in GW1 to GW10, 20 as a substitute in GW11. Chance to play in GW13: 75%. Projected 2.8 points, Raya 3.3.
   - The two keepers add up to 161% (GW13), 157%, 154%, 152% (GW14 to GW16). One keeper plays in a match.
2. **Cause: the step 3b.1 absence rule.**
   - Arrizabalaga started 31 of 38 matches for Bournemouth in 2024/25. At Arsenal he then had 0 minutes in 36 matches of 2025/26 (1 start, the last one), and in GW1 to GW10 of 2026/27.
   - The rule asks: "was he a regular starter before the 0-minute run?" It counts his Bournemouth matches, so the answer is yes.
   - So the bench runs at Arsenal count as injuries. His start at the end of 2025/26 and his 20 minutes in GW11 count as returns.
     After a return, an absence of 2+ matches leaves the role. His role is then his Bournemouth role: a starter.
   - Past seasons have no FPL flags, so the rule cannot tell an injury from a place on the bench. That is why it needs the "regular starter" test. The test must use his current club only.
3. **The model has no team limit.** Each player's chances are made alone. Two keepers of one team can both get a high chance.
4. **Scan of 30 Nov 2026:** only Arsenal's keepers add up to more than 110% (1 of 20 teams).
   42 fit players have at most 25% of this season's possible minutes but a 50%+ chance to play. Many are correct: players back from injury, or substitutes (low chance of 60+ minutes).
   The check must list them, so a person can look.

## Inputs
- Step 3b and 3b.1: the history, the absence rule, the formula, the flags.
- Step 2 and 2b: the club of each player in each match (this season and past seasons).

## Outputs (contract)
No change. `minute_probs` keeps its columns. Step 3d sees no difference.

## Method (keep each part only if the back-test is not worse)
1. **Same club only.** The "regular starter" test before a 0-minute run counts only matches at the club of that run.
   A 0-minute run at a new club is not an absence, unless FPL flags him. Edge case A8 (a move between clubs), the absence part.
2. **One keeper per match.** For each team and match, the keepers' chances to play add up to 1 plus the small chance of a keeper substitution (measure it in past seasons).
   - Order the team's keepers by their own chance to play (from the formula and the flags).
   - The first keeps his chance. The others share the rest, in proportion to their own chances.
   - If the first keeper is flagged out, the rest goes to the backups. Edge case A15 (a keeper change after an injury).
   - Keep each keeper's bucket split (1–59, 60–89, 90) in proportion.
3. **Check lines.**
   - New rule: no team's keepers add up to more than the limit from method 2.
   - New INFO line: fit players with at most 25% of this season's possible minutes and a 50%+ chance to play, with the reason the model uses (back from an absence, a substitute role, a new player).
4. **Back-test** on past seasons, each season by a formula fitted on the others: typical error, calibration of keepers, and calibration of players after a club move.

## Method as built
### 1. Same club only (`model.mark_absences`, `model.spells`)
- Each match in the history now has the player's club. A club's `team_id` changes between seasons, so the model compares club names.
  Past seasons: step 2b's `club` column. This season: step 2's `name` (step 2b's names match it for clubs in the league now).
- A **spell** is a run of matches at one club. A new spell starts when his club changes. An unknown club continues the spell around it.
- The regular-starter test (60+ minutes in 4 of his last 5 role matches) counts only matches in his current spell.
- A 0-minute run stops at a club change. A run at a new club is an absence only with an FPL flag.
- Setting `SAME_CLUB = True` in `model.py`. The weights depend on it, so `weights.json` was fitted again (`tune --save`, 30 Nov 2026).

### 2. One keeper per match (`model.one_keeper`)
- For each team and gameweek with two or more goalkeepers, order the keepers by their own chance to play from the formula.
- The first keeps his chance (after his FPL cap). The others share the rest: the limit minus the first's chance, in proportion to their own chances.
  No keeper goes above his own FPL cap.
- Each keeper keeps his split of 1–59, 60–89 and 90 minutes. The chance of 0 minutes takes the rest.
- **The limit is 1.0146** keepers per team and match: 1 + keeper substitutions. Past seasons 2023/24 to 2025/26: 32 of 2,194 team-matches had two keepers.
  `tune.py --save` measures it and writes it to `weights.json` ("keepers"). The tune test takes each season's limit from the other seasons.
- So every team with two or more keepers adds up to exactly 101.5%. A team's only keeper does not change.
- The back-test uses the same rule (no FPL flags in it). Step 3d's back-test uses step 3b's back-test, so it gets the rule too.

### 3. Check lines (`check.py`)
- Rule "Keepers": in the current table, no team's keepers add up to more than the limit, in any gameweek.
- Rule "Keepers (calibration, past seasons, next gameweek)": the keepers' calibration groups are inside their ranges.
- INFO "Movers (past seasons)": the error and calibration of players in their first 10 matches at a new club.
- INFO "Few minutes, high chance": fit players with at most 25% of this season's possible minutes and a 50%+ chance to play, with the reason.
  Reasons, the first that fits: new player (fewer than 3 matches), back from an absence, substitute role (most of his chance to play is 1–59 minutes),
  role before this season.
- The report prints each club's keepers for the next gameweek, and the list of "few minutes, high chance" players.

### 4. Back-test (`tune.py`)
- The tune script makes the training rows twice: with and without the club rule. Then it fits each variant on two seasons and predicts the third (left out).
- Variants: step 3b, step 3b.1, step 3b.2, and step 3b.2 without each of its two parts.
- New groups: movers' first 10 matches at the new club (a hindsight label in the back-test), and keepers.

### Changes from the plan (and why)
- **The keepers are ordered by their own chance before FPL's flags.** The plan said "from the formula and the flags".
  With the flags first, a starter who is flagged out (0%) drops to last place. Then a backup with 5% is "first" and keeps 5%,
  and the third keeper gets the rest. With the order before the flags, the flagged starter stays first, keeps 0%, and the backups share the place (edge case A15).
- **The tune script drops step 3b.1's own part tests** ("step 3b.1 without each of its parts"). Those tables are in step 3b.1's file.
  The script now makes the training rows twice (with and without the club rule), and the old tests would make it twice as slow.

## Result (30 Nov 2026)
### Arsenal's keepers (live table, 30 Nov 2026)
| Model | Raya GW13 | Arrizabalaga GW13 | GW14 | GW15 | GW16 | Teams above 110% (GW13) |
|---|---|---|---|---|---|---|
| Step 3b.1 | 86% | 75% | 74% | 73% | 73% | 1 (Arsenal: 166%, with Meslier) |
| Club rule only (new weights) | 86% | 33% | 34% | 35% | 35% | 1 (Arsenal: 131%) |
| Keeper rule only (old weights) | 86% | 14% | 17% | 19% | 20% | 0 |
| **Step 3b.2 (both)** | **86%** | **11%** | **13%** | **14%** | **15%** | **0** |

- **The done-when line "Arrizabalaga below 10%" is missed by about 1 point.** The rule gives the backups what Raya's own chance leaves.
  Raya's own chance is 86%: his last match was 69 minutes (GW11), and the formula reads that as a small risk. So 15% is left, and Arrizabalaga gets 11% of it, Meslier 4%.
- To get below 10%, Raya must be above about 90%. Past seasons: first-choice keepers given 85–90% played 88% of the time, so 86% is not too low on average.
  FPL's "fit" status may say more than that, but the model uses flags only to cap, never to raise. This can be tested with the flag history (watch list).
- Projected points in GW13 (step 3d, 30 Nov 2026): Arrizabalaga 0.36 (was 2.8), Raya 3.27 (unchanged), Meslier 0.15.

### Step 3d's back-test with the new minutes (past seasons and this season)
The same back-test, once with step 3b.1's minutes and once with step 3b.2's. Typical error (RMSE) in points per player per gameweek.

| Rows | Player-gameweeks | Step 3b.1 | Step 3b.2 | Change in squared error (standard error) |
|---|---|---|---|---|
| Past seasons | 83,243 | 1.9036 | 1.9036 | −0.0003 (0.0009) |
| This season, GW1 to GW11 | 7,217 | 2.1164 | 2.1163 | −0.0003 (0.0035) |
| Keepers, past seasons | 9,307 | 1.4578 | 1.4572 | −0.0017 (0.0064) |
| Keepers, this season | 796 | 1.5967 | 1.6010 | +0.0137 (0.0263) |
| Movers, first 10 matches, past seasons | 2,510 | 2.1529 | 2.1529 | −0.0002 (0.0178) |

- No change is larger than its standard error. The keepers' average error rises a little (0.630 to 0.643, past seasons): backups now get a small share instead of almost 0.
  The average error favours projections that are too low (30 Nov 2026), so the typical error decides.
- Step 4's check shows one new INFO line: a hand example's projection moved 0.017 points (Bruno Fernandes, GW20 of 2025/26) because the formula was fitted again.
  Step 4's rules still match the hand example. Updating its numbers belongs to step 4's package.
- Every team's keepers now add up to 101.5% in every gameweek (520 team-gameweeks). Before: Arsenal 166%, the lowest team 87%.

### Past seasons, each season left out
`python -m src.fpl.model.minutes.tune` (about 3 minutes). Ranked probability score (lower is better); minutes error (RMSE) in minutes.

| Group (player-matches) | Step 3b.1 | **Step 3b.2** | Without the club rule | Without the keeper rule | Minutes error: 3b.1 | 3b.2 |
|---|---|---|---|---|---|---|
| All rows, next gameweek (83,243) | 0.0859 | **0.0859** | 0.0858 | 0.0859 | 22.66 | 22.66 |
| All rows, all horizons (559,677) | 0.1119 | **0.1119** | 0.1119 | 0.1119 | 27.11 | 27.11 |
| Keepers, next gameweek (9,307) | 0.0422 | **0.0424** | 0.0421 | 0.0424 | 18.16 | 18.20 |
| Keepers, all horizons (62,465) | 0.0704 | **0.0707** | 0.0704 | 0.0707 | 23.63 | 23.69 |
| Movers, first 10 matches at the new club, next gameweek (2,510) | 0.1331 | **0.1316** | 0.1315 | 0.1333 | 28.71 | 28.51 |
| Movers, first 10 matches, all horizons (21,700) | 0.1778 | **0.1767** | 0.1765 | 0.1781 | 34.73 | 34.62 |
| In an absence at the deadline, next gameweek (7,491) | 0.1017 | **0.1014** | 0.1013 | 0.1017 | 26.45 | 26.41 |
| New players, first 3 matches, next gameweek (2,337) | 0.0840 | **0.0847** | 0.0847 | 0.0840 | 22.43 | 22.57 |
| New players, first 3 matches, all horizons (30,882) | 0.0938 | **0.0951** | 0.0951 | 0.0938 | 24.80 | 25.01 |

| Gameweeks ahead | 0 | 1 | 2 | 3 | 5 | 8 | 12 | 20 |
|---|---|---|---|---|---|---|---|---|
| Step 3b.1 | 0.0856 | 0.0991 | 0.1076 | 0.1138 | 0.1207 | 0.1273 | 0.1330 | 0.1399 |
| Step 3b.2 | 0.0856 | 0.0990 | 0.1076 | 0.1138 | 0.1206 | 0.1273 | 0.1329 | 0.1398 |
| Calibration groups outside: 3b.1 | 0 | 2 | 4 | 3 | 2 | 2 | 2 | 5 |
| Calibration groups outside: 3b.2 | 0 of 43 | 2 of 41 | 4 of 41 | 4 of 38 | 3 of 37 | 3 of 36 | 2 of 36 | 7 of 36 |

**Calibration (left out, next gameweek):**
- Keepers: 32 groups, 0 outside, in both models. The largest gap falls from 10 to 6 points.
- Keepers added up per team and match: above 110% in 9.6% of team-matches with step 3b.1 (highest 220%). With step 3b.2: never (highest 102%).
- Movers, first 10 matches: 39 groups; 4 outside with step 3b.1, 5 with step 3b.2 (largest gap 12% in both). Movers are hard to predict in both models.
- Returning players: all 94 groups inside, as in step 3b.1.

**What each part does:**
- **The keeper rule** removes impossible totals and helps moved keepers. It costs new keepers (see below). On all keepers the error is the same.
- **The club rule** is neutral on all rows and within 0.0003 everywhere. It does not lower the error on past seasons. Kept, for two reasons:
  - It fixes the cause of the Arsenal case: bench runs at a new club counted as injuries. Without it, the keeper rule alone gives Arrizabalaga 14% (GW13) to 20% (GW16).
  - Past seasons have no FPL flags. So the back-test treats an injured new signing as a bench player, and the rule cannot get credit there.
    Live, FPL's flags mark these players as absent. The rule needs the flags, and only this season has them.
  The chat can drop it: set `SAME_CLUB = False` and run `tune --save`.

### Keeper rules tested (left out, rows with the club rule)
Ranked probability score. "New keepers": first 3 matches with no history. "Moved keepers": first 10 matches at a new club.

| Rule | All keepers, next gameweek | All horizons | New keepers, next gameweek | All horizons | Moved keepers, next gameweek | All horizons | Calibration: largest gap |
|---|---|---|---|---|---|---|---|
| No rule | 0.0424 | 0.0707 | 0.0504 | 0.0777 | 0.1065 | 0.1639 | 14% |
| **The plan (built): the first keeps his chance, the others share the rest** | **0.0424** | **0.0707** | **0.0562** | **0.0895** | **0.0911** | **0.1509** | **6%** |
| The others only shrink (never grow) | 0.0423 | 0.0709 | 0.0556 | 0.0877 | 0.0966 | 0.1561 | 12% |
| The first takes what is missing (below the limit) | 0.0419 | 0.0704 | 0.0537 | 0.0847 | 0.0900 | 0.1498 | 5% |
| All keepers scaled together to the limit | 0.0415 | 0.0689 | 0.0495 | 0.0803 | 0.0885 | 0.1368 | 14% |

- **Scaling all keepers together is best on average** (−2.5% on all keepers, all horizons), and it does not hurt new keepers.
  But for Arsenal it gives Raya 67% and Arrizabalaga 25% (GW13): the bug that started this step. In past seasons (step 3b.1's formula), when a team's keepers
  added up to more than 130%, the first keeper played only 65% of the time (49 team-matches). Arsenal's case looks like that to the model.
- **The plan's rule hurts new keepers.** A new No. 1 starts from his price band; the old No. 1 has a higher own chance, so he is first and keeps it.
  The new keeper's error rises by 11% (next gameweek) and 15% (all horizons). This matters most at GW1 of 2027/28 and in January.
- Built: the plan's rule. It fixes the case that started this step and keeps calibration best. Suggested challenger: "all keepers scaled together", tested live as a variant.

## Not in this step
- A team limit for outfield players (about 990 minutes per match for a team). Later: test it as a variant.
- A higher chance for "fit" players (FPL status "a"). Flags only cap. Test it with the flag history after GW13 (watch list).

## Done when
- [x] Arrizabalaga is below 10% to play while Raya is fit. The check prints both keepers' chances.
  Accepted at 11% (30 Nov 2026): Raya's own chance is 86%, so the backups share his risk. Keepers given 85–90% in past seasons played 88%. Projection 2.8 → 0.36 points.
  **Not met: 11% (was 75%).** Raya's own chance is 86%, so 15% is left for the backups. The chat decides: accept, or test a change (see "Result").
- [x] No team's keepers add up to more than the limit (check rule). 520 team-gameweeks, highest 101.5%.
- [x] Back-test (past seasons): the typical error is not higher. Keepers' calibration groups are inside their ranges.
  All rows 0.0859 (next gameweek) and 0.1119 (all horizons), the same as step 3b.1. Minutes error 22.66 both. Keepers: 32 groups, 0 outside.
- [x] Players after a club move: the error in their first 10 matches at the new club is not higher. 0.1316 against 0.1331 (next gameweek), 0.1767 against 0.1778 (all horizons).
  The gain comes from the keeper rule. The club rule alone: 0.1333 and 0.1781.
- [x] `minute_probs` keeps its columns. All tests pass (546). The minutes check reports "all checks OK" (30 Nov 2026).
- [x] Merged before the GW13 deadline, so the frozen GW13 file has the fix (merged 30 Nov 2026, before the first saved file).

## How to check
`python -m src.fpl.model.minutes.check` (about 1.5 minutes). New in its output:
- The table "Keepers in the next gameweek": each club's keepers with their chance to play, and the total. FPL flags show after the name.
- The list "Fit players with at most 25% of this season's possible minutes and a 50%+ chance to play", with the reason.
- Rules: "Keepers" (the limit), "Keepers (calibration, past seasons, next gameweek)". INFO: "Movers (past seasons)", "Few minutes, high chance".

`python -m src.fpl.model.minutes.tune` (about 3 minutes) repeats the left-out test. `--save` writes `weights.json` with the keepers' limit.

## Package
- `src/fpl/model/minutes/model.py`: clubs in the history (`club_names`, `with_club`, `filled_clubs`, `spells`), the club rule in `mark_absences`,
  the keeper rule (`keeper_limit`, `one_keeper`), `SAME_CLUB`, the "keepers" entry of `weights.json`. `load_tables` adds step 2's `teams`.
- `src/fpl/model/minutes/weights.json`: fitted again with the club rule; the keepers' limit 1.0146.
- `src/fpl/model/minutes/backtest.py`: clubs, the keeper rule, the movers' label (`club_state`, `club_labels`), keeper helpers.
- `src/fpl/model/minutes/tune.py`: rows with and without the club rule, the new variants and tables.
- `src/fpl/model/minutes/check.py`: the new rules, the keeper table, the "few minutes" list.
- `tests/model/minutes/test_minutes_club_keepers.py` (17 tests). The fakes now have club names (`teams`).

## How to revise
- The club rule: `SAME_CLUB` in `model.py`. A change needs new weights: `python -m src.fpl.model.minutes.tune --save`.
- The keeper rule: `model.one_keeper`. It needs no new weights. A new rule (for example "all keepers scaled together") is a new variant after the GW13 deadline.
- The limit: `tune --save` measures it from the training seasons.
