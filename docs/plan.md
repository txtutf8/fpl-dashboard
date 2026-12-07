# The plan: build steps and risks in one order

**Result:** one ordered list from now to the optimizer. Each line names its step and the risk items it closes (`docs/risks.md`).
Made 30 Nov 2026. It replaces the "Build order" line in `docs/steps/README.md`. The step files keep the details.

## Rules behind the order
1. **Data that is lost if not saved comes first.** Build it any time; merge it after the merge check.
2. **Main is the live test.** Main runs live from GW13. No change to main before GW18 (R8, decided 30 Nov 2026). Every model idea runs as a challenger: max 3, back-test first, then 6 live gameweeks.
3. **Measure before you add.** The pass/fail bar and the top-end measure come before new features (R4, R5).
4. **Merge check** (R1; 30 Nov 2026, replaces the time-based freeze; step 5c made it automatic the same day): a change merges when the tests pass, the dry run included, at any time. A change to the collector or the workflows also gets one real run by hand after the merge. The full rule is in `CLAUDE.md`, "Merge check".
5. **No spend** before the live record passes the bar (R10).
6. **Three spheres** (30 Nov 2026, CLAUDE.md): 1 data, 2 model and optimizer, 3 tracking. The Sphere column says which one a line changes. Sphere 1 never waits for sphere 2. Sphere 3 changes sphere 2 only through challengers.

## Finished version first (30 Nov 2026, PM decision)
Build every block of the dashboard sketch that real data can feed now. Then run it, and optimize after. One step at a time:
| # | Step | What it adds | Sphere | Tab |
|---|---|---|---|---|
| 1 | 5.1 ✅ built 30 Nov 2026 (#43) | Hide players FPL hides (106 of 675); show ownership | Dashboard | Players |
| 2 | 1.9 built 1 Dec 2026 | Price changes: save FPL's own price forecast (new in 2026/27) every hour (data lost if not saved), show "rises tonight" and "falls tonight", and score the forecast. Our own rule only if FPL's misses often | Data, Tracking | Players, This week |
| 2b | 3e.1 built 1 Dec 2026 | One model clock per save, recorded in the meta file, so compare mode replays the ranges too (rule 3). Found by the first real compare (GW13) | Model | none |
| 3 | 1.8 built 2 Dec 2026 | Your team, read live from FPL: squad, bank, selling prices, free transfers, chips left. The team ID is an app secret; nothing about your team goes in the repo | Data | Team, This week |
| 3b | 4.5 | This gameweek so far: a provisional score, read live from FPL, nothing saved. The Track record card and your team's points fill as each match ends. Before 6a, so it is live for GW14 | Data, Tracking | Record, Team |
| 4 | 6a built 2 Dec 2026 | Best 11, bench order, captain, and the best move with its margin ("better in N of 10"). Alerts when FPL flags one of your players | Model | This week, Team |
| 4b | 6a.1 | The model team: a virtual FPL team run by the model and 6a, saved before each deadline, scored on real results against no transfers and FPL's numbers. Its own tab with the same pitch | Model, Tracking | Model team |
| 5 | 6b built 3 Dec 2026 | A transfer plan over the horizon: saving transfers, several moves, hits (a −4 needs a clear win). Only this week is fixed. Your team and the model team | Model | Team, Model team |
| 5a | 5.2 | The neon space look: a dark star-field page, neon cards, the name FPL·ORBIT. Only the look changes (`docs/img/step-5.2-sketch.png`) | Dashboard | All |
| 5c | 4.5.1 | The projection under the points: during a live gameweek, each player's saved projection under his points so far (asked 3 Dec 2026). Dashboard only | Dashboard | Team |
| 5b | 6b.1 | Chips: Wildcard, Free Hit, Bench Boost, Triple Captain, the best week for each, before each set ends (first set: GW19 deadline, 1 Jan 2027). Split from 6b on 3 Dec 2026 | Model | Team, Model team |
| 5d | 11a to 11f, built 4 Dec 2026 | The Forecast design (`docs/design.md`, decided 4 Dec 2026), one Code session each: 11a new data ("expected so far", the 10 runs; on the hourly jobs' path) → 11b look, header, four sections → 11c Player → 11d Week → 11e Players → 11f Plan. 11g Record is replaced by 11.1c (5 Dec 2026) | Dashboard (11a: Model, Tracking) | All |
| 5e | 11.1a to 11.1g | Lean electric (`docs/design.md`, decided 5 Dec 2026, #76): one answer per screen, a fifth tab Advanced, the electric colours. One Code session each: 11.1a season points by part → 11.1b look, tab bar, Advanced tab → 11.1c Record lean (Spot check, Back-test by season) → 11.1d Week lean (The call: 10 runs) → 11.1e Player lean (20 matches, build-up, minutes) → 11.1f Players lean (Points per extra £m, Hot and cold, Price tonight) → 11.1g Plan lean (Squad lanes). None on the hourly jobs' path. The app works after every step | Dashboard (11.1a: Tracking) | All |
| 6 | 6c: not built (6 Dec 2026) | Was: risk mode, lock/ban/mark-out overrides, decision journal. The model teams' record is the journal; overrides are not needed; risk mode waits for ownership by rank band (`docs/design.md`, "The finished version") | — | — |
| 6.1 | 4.6 | The record, automatic and fair: the bar's captain rule worked out by the code, each trader's bank next to its points, last week's points with FPL's automatic substitutions | Tracking, Dashboard | Record, Week |
| 6.2 | 6a.2 | A model team for each challenger: every model gets a trader, so models are compared on points won | Model, Tracking | Record |
| 6.3 | 4.4 | Our own stats: analysis only, no change to main | Tracking | none |
| 6.4 | 4.3 | What explains the misses: a ranked list of challenger ideas, ready before the bar's verdict (early January 2027). Step file written 6 Dec 2026 (`docs/steps/step-4.3-what-explains-the-misses.md`) | Tracking | Record |
| 7 | 9 | Other competitions in a simple form: cup and European matches from ClubElo (free) | Data, Model | Players |
| 8 | Tuning: challengers, markets (8) | Challengers start now, before the bar's verdict (decided 7 Dec 2026): C1 `pen-taker` (step 4.3's B4), then C2 `bonus-returns` (D1); the third slot is open. Markets (8) after the verdict | Tracking, Model | Record |
Plan (6 Dec 2026): the lean build is done, and step 6c is not built. The order is 4.6 → 6a.2 → 4.4 → 4.3 → the bar's verdict → challengers; 1.4 before 1 Jul 2027.
Changed 7 Dec 2026: every desk is built (4.3 merged, #94), and the challengers start now, before the bar's verdict. Reasons: a challenger does not change main; each needs 6 live gameweeks, so a start at GW15 gives them by GW20. The bar still judges main alone. Order: C1 → C2; the third slot stays open (step 4.3's list after more gameweeks).
Reasons (`docs/design.md`, "The finished version"): every desk must be in place before the quant work starts, and the record must be complete when GW18 is scored. The owner's "merge #N" accepts a pull request's changes to accept.
Plan (5 Dec 2026): lean electric as steps 11.1a to 11.1g, after 11f and before 6c. Step 11g is not built: 11.1c builds Record lean from the start. The decisions on its ten open points are in `docs/design.md` ("Lean electric: decisions on the open points").
Reasons: the Forecast screens show too much at once (Record about four phone screens); the lean screens keep every feature, one tap away on Advanced. Each lean step moves a part to Advanced in the same pull request that removes it from its screen.
Cost: 6c waits for seven more Code sessions. Nothing waits on a deadline: Week (11d) already gives the call, so the GW19 chip deadline (1 Jan 2027) does not depend on the lean steps.
Plan (4 Dec 2026): the Forecast design as steps 11a to 11g, after 6b.1 and before 6c. The decisions on its eleven points are in `docs/design.md`.
One Code session at a time: every step changes `app/streamlit_app.py`. The team ID goes into the app after 11d (decided 4 Dec 2026, risk R18): the advice card then shows R18's two lines from the first real use.
6b.1 does not wait for 2 scored gameweeks (decided 4 Dec 2026, risk R18). Reasons: a finished version first (30 Nov 2026); the model team tests the chips at no risk; the team ID waits for 11d, so chip advice reaches the real team only after 11d.
Cost: the real team's set-1 chips get advice only if 11d is merged before the GW19 deadline (1 Jan 2027); else they are chosen by hand. 6b.1 first: it has a deadline (the GW19 deadline, 1 Jan 2027) and changes the same tabs. 6c after 11.1g (was 11g; 5 Dec 2026): its controls go on the new screens.
Plans (3 Dec 2026): 6b.1, the chips (`docs/steps/step-6b.1-chips.md`), and 4.5.1, the projection under the points. 4.5.1 is dashboard only and can be built next to 6b.1.
Order change (3 Dec 2026): 5.2, the neon space look, after 6b and before 6b.1. Dashboard only; the sketch was approved the same day.
Split (3 Dec 2026): 6b is the transfer plan, 6b.1 the chips, so each session stays small. Both before the GW19 deadline (1 Jan 2027), when the first chip set ends.
Order change (2 Dec 2026): 4.5 before 6a. Feedback as each match ends, live for GW14's matches (5–6 Dec). Dashboard only; the model does not use it.
Order change (1 Dec 2026, evening): 3e.1 before 1.8. A save without its model clock can never replay its ranges (build-now rule 1).
Order change (1 Dec 2026): 1.9 before 1.8. FPL's hourly price forecast is lost until we save it; your team's history stays at FPL (build-now rule 1).
Words (30 Nov 2026): optimizing = picking the best teams over 38 gameweeks (step 6); tuning = making the model and the optimizer's settings better from results.
Build every part now in a simple form, and tune it later. Waits for data we do not have: predicted line-ups (12, no free source) and the top 10k's picks (1.5, cost).
This moves step 6 before the bar (line 12 below). The bar still judges main; the optimizer's advice is scored in the decision journal. Risk R8 (scope before evidence) is touched: the risk review weighs in.

## The order
| # | When | What | Sphere | Type | Risks |
|---|---|---|---|---|---|
| 1 | ✅ 30 Nov 2026 | ✅ Step 1.6 set-piece takers (#23). ✅ Risk register (#24). ✅ Collector timer, four lines per hour (#25). ✅ Exact package versions (#26). | 1 | data, safety | R1, R3, R12 |
| 2 | GW13 window (Mon 19:30 to Tue 19:30 Oslo) | Three runs by hand: Mon 19:50, Tue 17:00, Tue 18:40 Oslo. Check the files after each. | 1, 2 | safety | R1 |
| 3 | ✅ 30 Nov 2026 | **Decisions, written before the GW13 results:** the pass/fail bar for GW13–GW18 (R4) with the top 20 and the captain (R5), the rule for accepted check lines (R6), the scope rules (R8). In `docs/steps/README.md` and `config/bar.json`. | 3 | decision | R4, R5, R6, R8 |
| 4 | ✅ 30 Nov 2026 (#28) | **Step 4.2: the live scoreboard.** Ranges and labels in the Track record, the error by outcome band, and top-end pick quality (our top 20 and captain against FPL's and the real best). Back-test numbers are marked "in-sample". | 3 | measure | R4, R5 |
| 5a | After the GW13 deadline, before the GW14 deadline (it touches the hourly jobs) | **Step 3e: the spheres in code.** A boundary test, the code version in every saved meta, a rebuild of every missing live save (rule 5, changed after the risk review), and a dry-run command (`docs/steps/step-3e-spheres.md`). | 1, 2, 3 | safety | R1, R2 |
| 5b | Built 30 Nov 2026 (`docs/steps/step-5b-save-safety.md`); merge after the GW13 deadline or after the dry run | **Safety for the save job:** do not save after a failed "Collect data" step, and check the data before a refresh overwrites a saved file. Also: `queue: max` on the shared run group, so a new run does not cancel a waiting save (R2), and a field check in the step 1 check (R14). | 1, 2 | safety | R2, R14 |
| 5c | Built 30 Nov 2026 (#39) | **Step 5c: the dry run in the tests** (`docs/steps/step-5c-dry-run-tests.md`). Every pull request runs the collector and the save job on a copy of the real data, inside a deadline window. Green = merge any time. Then: keep every deadline capture (3 h, 1 h and 15 min before), the newest good one counts. | 1, 2 | safety | R1, R2, R12 |
| 5d | Built 30 Nov 2026 (#41) | **Step 1.7: keep every deadline capture** (`docs/steps/step-1.7-capture-archive.md`). Each capture in its own folder; only a capture that passes the data check replaces the deadline copy; the collector's own run queue; every push tries 3 times. | 1 | safety | R2, R12, R14 |
| 6 | When the GW13 results are saved (about Thu 3 Dec) | First live result: score GW13 against the bar. Spot check 3 players on the dashboard against the FPL site (2 minutes). | 3 | measure | R1, R7 |
| 7 | After the GW14 deadline | **Step 4.4 our own stats.** Analysis only: no change to main. | 3 | analysis | R8 |
| 8 | Next | **Step 4.3 the residual check.** It tests the drivers and step 4.4's stats against the misses. Output: a ranked list of challenger ideas. | 3 | analysis | R8 |
| 9 | Any time (`app/` only). Warnings built 30 Nov 2026 | ✅ Dashboard warnings: daily data older than 30 hours, a deadline with no saved projection, a missing or old deadline file in the last 24 hours. ✅ Data age in the header. ✅ Spot check (R7). Open: label back-test numbers that chose a setting as "in-sample" (the Scoreboard has it since #28; the back-test view's key numbers do not). | 1, 3 (shown in `app/`) | safety | R12, R4, R7 |
| 10 | Before GW20 | **Challengers, max 3, back-test first:** (a) the top end and rotation forwards (9% too low), (b) penalty takers from step 1.6, (c) the best idea from step 4.3. Each runs 6 live gameweeks. 7 Dec 2026: step 4.3 ranks them; worth a challenger: B4 penalty takers (C1), D1 bonus (C2), K5 backup keepers (small). The top end (K1, luck 3.4%) and rotation forwards (K2, 1.5%) did not pass | 2 | model | R5, R6 |
| 11 | Re-tests on the watch list | After GW15: the minutes line. After GW20: the forwards line, clean sheets. | 3 | measure | R6 |
| 12 | After GW18, if the bar passes | Step 6 optimizer (it uses selling prices and the −4 rule), step 12 team news (first a paid-source trial only if the bar passes), step 9 other competitions. | 2 (12 and 9 also 1) | build | R10, R11 |
| 13 | Before 1 Jul 2027 | Step 1.4 season folders. | 1 | data | — |
| — | On hold | Step 1.5 top managers (find a cheaper way). Market blend (step 8) after the bar passes; a back-test with Football-Data.co.uk odds first (check its terms, R13). | 1, 2 | — | R10, R13 |

## What changed from the old order
- 30 Nov 2026: new rule 6 (three spheres) and the Sphere column. New line 5a, step 3e, before the save-job safety (5b): with a rebuild, a failed save no longer loses the gameweek, when the collector's deadline copy exists.
- Step 4.2 moves up, to number 4. The GW13 result needs the top-end measure (R5) to be judged against the bar (R4).
- Step 4.4 moves after 4.2. It is analysis and does not change main (R8).
- New: the save-job safety (R2) and the dashboard warnings (R12).
