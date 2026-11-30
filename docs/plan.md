# The plan: build steps and risks in one order

**Result:** one ordered list from now to the optimizer. Each line names its step and the risk items it closes (`docs/risks.md`).
Made 30 Nov 2026. It replaces the "Build order" line in `docs/steps/README.md`. The step files keep the details.

## Rules behind the order
1. **Data that is lost if not saved comes first.** Build it any time; merge it after the merge check.
2. **Main is the live test.** Main runs live from GW13. No change to main before GW18 (R8, decided 30 Nov 2026). Every model idea runs as a challenger: max 3, back-test first, then 6 live gameweeks.
3. **Measure before you add.** The pass/fail bar and the top-end measure come before new features (R4, R5).
4. **Merge check** (R1; 30 Nov 2026, replaces the time-based freeze): before each merge, check what the change can affect. Only changes to what the hourly jobs run (collector, loader, model, past seasons, `config/variants.json`, packages, workflows) need care near a deadline: within 24 hours, merge only after a dry run of the save job passes, else after the deadline. Everything else: any time.
5. **No spend** before the live record passes the bar (R10).

## The order
| # | When | What | Type | Risks |
|---|---|---|---|---|
| 1 | Now, before the GW13 freeze | ✅ Step 1.6 set-piece takers (#23). ✅ Risk register (#24). ✅ Collector timer, four lines per hour (#25). Pin exact package versions (#26). | data, safety | R1, R3, R12 |
| 2 | GW13 window (Mon 19:30 to Tue 19:30 Oslo) | Three runs by hand: Mon 19:50, Tue 17:00, Tue 18:40 Oslo. Check the files after each. | safety | R1 |
| 3 | ✅ 30 Nov 2026, before the GW13 freeze | **Decisions, written before the GW13 results:** the pass/fail bar for GW13–GW18 (R4) with the top 20 and the captain (R5), the rule for accepted check lines (R6), the scope rules (R8). In `docs/steps/README.md` and `config/bar.json`. | decision | R4, R5, R6, R8 |
| 4 | Build in the GW13 window, merge after Tue 19:30 Oslo | **Step 4.2: the live scoreboard.** Ranges and labels in the Track record, the error by outcome band, and top-end pick quality (our top 20 and captain against FPL's and the real best). Built 30 Nov 2026; the merge waits for the deadline. Back-test numbers are marked "in-sample" in the check and on the card (R4, Coder action). | measure | R4, R5 |
| 5 | After the GW13 deadline, before the GW14 deadline (it touches the save job) | **Safety for the save job:** start the projection job only after a green collector run, and check the data before a refresh overwrites a saved file. | safety | R2 |
| 6 | When the GW13 results are saved (about Thu 3 Dec) | First live result: score GW13 against the bar. Spot check 3 players on the dashboard against the FPL site (2 minutes). | measure | R1, R7 |
| 7 | After the GW14 deadline | **Step 4.4 our own stats.** Analysis only: no change to main. | analysis | R8 |
| 8 | Next | **Step 4.3 the residual check.** It tests the drivers and step 4.4's stats against the misses. Output: a ranked list of challenger ideas. | analysis | R8 |
| 9 | Any time (`app/` only) | Dashboard warnings: daily data older than 30 hours, a deadline with no saved projection. Label back-test numbers that chose a setting as "in-sample". | safety | R12, R4 |
| 10 | Before GW20 | **Challengers, max 3, back-test first:** (a) the top end and rotation forwards (9% too low), (b) penalty takers from step 1.6, (c) the best idea from step 4.3. Each runs 6 live gameweeks. | model | R5, R6 |
| 11 | Re-tests on the watch list | After GW15: the minutes line. After GW20: the forwards line, clean sheets. | measure | R6 |
| 12 | After GW18, if the bar passes | Step 6 optimizer (it uses selling prices and the −4 rule), step 12 team news (first a paid-source trial only if the bar passes), step 9 other competitions. | build | R10, R11 |
| 13 | Before 1 Jul 2027 | Step 1.4 season folders. | data | — |
| — | On hold | Step 1.5 top managers (find a cheaper way). Market blend (step 8) after the bar passes; a back-test with Football-Data.co.uk odds first (check its terms, R13). | — | R10, R13 |

## What changed from the old order
- Step 4.2 moves up, to number 4. The GW13 result needs the top-end measure (R5) to be judged against the bar (R4).
- Step 4.4 moves after 4.2. It is analysis and does not change main (R8).
- New: the save-job safety (R2) and the dashboard warnings (R12).
