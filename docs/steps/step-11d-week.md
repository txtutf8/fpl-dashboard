# Step 11d: Week

**Result:** the first screen answers "what do I do before the deadline": the deadline, last week, the call (moves, runs, captain), flags, your lineup and the plan's next weeks.

**Status:** Built (4 Dec 2026). After step 11c. Dashboard only (`app/`): not on the hourly jobs' path. Done after Week loads on Streamlit Cloud and, once the team ID is set, the check against the FPL app (watch list).

**Depends on:** step 11a (expected so far, the runs), 11b (look, sections, time helper), 11c (the Player page), 1.8 (your team), 4.5 and 4.5.1 (this gameweek so far, the projection under the points), 6a, 6b and 6b.1 (the advice, the plan, chips). Only their Outputs.

**Decisions it builds** (`docs/design.md`): "Screen: Week" items 1 to 8, decisions 2 (no pitch, the formation in the title), 3 (time zone), 6 (step 4.5.1's rules), 8 (the segmented control), 9 (lime and magenta for your points), 10 (the runs and the captain tiles).

## Why
- The weekly job is "what do I do before the deadline". Today the answer is spread over the pitch, the move line, the dots, the strip and the tables.
- Risk R18 asks for two lines on the advice: "Settings not yet tested." and "Moves made since the GWnn deadline are not counted." The call shows them always.
- **The team ID waits for this step (decided 4 Dec 2026).** R18 asks for the two lines before the team ID goes into the app. So the ID goes into the app's secrets after this step's merge, not before.
  Reason: the advice then never shows on the real team without the two lines. Cost: the checks that need the ID (step 1.8 against the FPL app, 4.5.1 and 6a on the real team) wait too.

## What it builds
| Chunk | What it does | Why it is necessary |
|---|---|---|
| 1. Deadline | The next deadline in the reader's time zone, the time left, a bar of the time gone since the last deadline | The first thing people check |
| 2. Last week / This week so far | Finished gameweek: your points against the forecast and the average manager, the top scorers, bench points that did not count, "bonus provisional" until FPL checks it. Live gameweek: points so far against the forecast for the same finished players | Was last week's advice good; step 4.5 and 4.5.1 in the new marks |
| 3. The call | One line ("Make 2 transfers. Captain Haaland." / "Save the transfer…" / "Hold…"); the 10 runs with "N of 10 runs come out ahead" and the average; each swap as two bars; one sentence on why; captain and vice with ten tiles; a chip when 6b.1 plays one; R18's two lines; notes in amber | The decision, with how sure it is |
| 4. Flag strip | One line per flagged player in your 15. No strip when no one is flagged | Today's flag box, as a strip |
| 5. Your lineup | 11 rows after this week's moves, the formation in the title. Three views: next gameweek's forecast, last gameweek's result, season so far. The bench under the rows | Today's pitch, with ranges, results and the season |
| 6. After this week | Five tiles (the next gameweeks: moves, free transfers, chip), the whole plan's gain and runs, "Only this week is fixed", a link to Plan | Today's strip, short |
| 7. Fold-outs | Best single moves; Squad, bank and chips; How this was worked out | Today's tables, out of the way |
| 8. Small print | Projection time, runs per decision, the back-test label | Where the numbers come from |
| 9. Today's Your team content out | Deletes the pitch, the move card and the old tables from Week. `app/pitch.py` stays: Plan uses it until step 11f | One drawing of the 11 on Week |

## Rules
- **The call's words** come from step 6a and 6b's move line (appendix of `docs/design.md`), cut to the decision. Chips: step 6b.1's words.
- **The runs:** decision 10. With a move this week: "these moves, then hold". With a saved transfer or a hold: the whole plan. The count in words = the lime runs = the margin's "better in N of 10".
- **The captain tiles:** N = step 6a's captain share, rounded down. "A coin flip" only for 4, 5 or 6 of 10. The words: "scores at least as much as".
- **The sentence on why** names a player out as "running hot" only when his "vs model" is 10 or more points above the regular starters' average (11a's `starters_gap`). The 10 is a guess, in one constant, tuned later. Else the sentence states the swaps' gains only.
- **Last week's forecast for the team:** step 4.5.1's rule (decision 6): main's file that step 4 scores, the players who counted, FPL's multipliers. A test checks the same numbers as 4.5.1's function.
- **Lime and magenta** for your team's points against the forecast (decision 9).
- **The lineup's views:** a segmented control. A tap redraws from the kept advice: it does not run the optimizer again.
- **A blank gameweek:** 0 and "no match". **A double gameweek:** the sum, "2 matches", no range.
- **No team ID:** the deadline, then the card "Your team" with step 1.8's two steps. Nothing else.
- **Messages instead of the call:** step 6a's messages, in a plain card.
- **R18's two lines show always**, with the gameweek of the squad: "Settings not yet tested." · "Moves made since the GW13 deadline are not counted."
- **Privacy (R13):** never the manager's name, team name, rank or ID.

## Done when
- [x] Each chunk shows with hand-made squads and hand-made FPL answers (never a real team ID).
- [x] The runs: tests at a move, a saved transfer and a hold; the words, the lime runs and the margin give the same N.
- [x] The captain tiles: N filled tiles equal step 6a's captain "N of 10".
- [x] "Last week" and "This week so far" give the same numbers as step 4.5.1's line for the same inputs (a test).
- [x] R18's two lines show in every case with a squad.
- [x] The lineup: the three views, the formation in the title, the bench; a blank and a double gameweek.
- [x] A chip from step 6b.1 shows in the call and in "After this week".
- [x] No team ID: only the deadline and the card. A test searches the page for a fake team ID: none.
- [x] "Built in N s" under 30 s on the build machine with real data (6b measured 6 to 7 s). No sideways scroll at 390 px. Screenshots in `docs/img/step-11d-*.png`: a move week, a hold, a live gameweek.
  Real data, 4 Dec 2026: the call 13 s on the first load after a restart (step 11a's tables built at the same time); the whole first load 48 s; a reload 0.5 s. Change 17.
- [x] The appendix's Your team parts (the tab, the pitch view as built in 6a, 6b and 5.2 for your team, 4.5 and 4.5.1's lines) are deleted from `docs/design.md`. `docs/how-it-works.md`, `docs/edge-cases.md` and the status table are updated.

## Changes to accept (built 4 Dec 2026)
| # | Change | Why |
|---|---|---|
| 1 | Your points in "Last week" count as step 4.5 counts them: no automatic substitutions. FPL's total can be higher. The card says so; the result view adds "Bench points count only through FPL's automatic substitutions." | Decision 6: step 4.5.1's rules. The forecast is for the same players, so the comparison stays fair. |
| 2 | FPL's average shows "(provisional)" and an amber note until FPL marks the gameweek finished and checked. During a live gameweek no average shows. | The average comes from the newest saved season file, a day old at most. During a live gameweek it moves every hour. |
| 3 | The runs' axis fits the runs, in steps of 5, with 0 always on it (at least −5 to +5). | The design's −20 to +60 is one example. A fixed axis cuts a large gain or squeezes a small one into a dot. |
| 4 | R18's second line names your squad's last deadline: "Moves made since the GW12 deadline are not counted." | FPL shows a move only after the next deadline (step 1.8). The call itself is for GW13. |
| 5 | A Wildcard or Free Hit this week: no swap bars. Its move line lists the moves, and the chip's own runs decide. | Eleven pairs of bars do not fit a phone, and the pairs mean little in a new squad. |
| 6 | The lineup's rows are the 11 after this week's moves in all three views. The result and season views show how those players did, also a player you buy this week. | One list of 11 on the screen. You judge the team you will field. |
| 7 | The deadline shows before the projections load; last week shows before the advice. The advice has a spinner. | The two cards need no model. The page is useful while the 7-second advice runs. |
| 8 | The fold-outs are HTML `details`, closed at first, not Streamlit expanders. | Same card look; no rerun when opened; screen readers know them. |
| 9 | When the captain and the vice share a first letter, the tiles say "C" (filled) and "V" (outlined). | The design's letters ("H" and "S") would read the same; the tiles must differ without colour. |
| 10 | A chip that plays this week shows its own 10 runs against waiting, above the move's runs. | Decision 10: every decision shows its runs. The chip is a decision of its own (step 6b.1's margin). |
| 11 | No chip this week: the chip line is muted (Slate). | It is information, not a call. |
| 12 | Messages in place of the call are plain cards (no Streamlit warning box). With a squad, R18's two lines go in the card. | One look; the two lines show in every case with a squad. |
| 13 | The result view shows only when your last deadline has results (saved, or live). | Before the first match there is nothing to show. |
| 14 | During a live gameweek, a player whose match has not started shows "–" and no diamond. | A 0 would read as "he scored 0". |
| 15 | Without a team ID, Week makes no projections. | The step: "Nothing else." The projections take about 15 s; Players still makes them. One test changed (`test_week_without_a_team_id_does_not_wait_for_the_projections`). |
| 16 | "Last week" shows only when your last deadline's gameweek is the newest with saved results (or live). | An older card would read as last week's. |
| 17 | The small print says "Call built in N s": the advice's own time, the same as the settings line. | The step's bar and its "What can go wrong" are about the advice. The first load after a restart also makes the projections and step 11a's tables (48 s on real data). |
| 18 | Your team's pitch, the move card and the old order are deleted (`render.advice_card`, `advice_view.cards`, `captain_line`). Best single moves moved into a fold-out. `app/pitch.py` stays for the model team. | Chunk 9: one drawing of your 11 on Week. |

## How to check
- `python -m pytest -q tests/app tests/team tests/optimizer`.
- With the team ID set: open Week on a phone. Compare the squad, bank and free transfers with the FPL app (the watch list check of step 1.8).

## Edge cases (groups D and E of `docs/edge-cases.md`)
E36 (no one flagged), E35 (this week's moves alone), E45 (the runs' count), double and blank gameweeks, a Free Hit week (step 4.5's rule: the squad that comes back).

## What can go wrong, and how it shows
- **The advice takes long on Streamlit Cloud:** "Built in N s" shows it; the deadline and last week show first.
- **"Expected so far" is still loading:** the season view says "loading"; the other views work.
- **The runs and the words disagree:** the tests on N catch it.
- **A sentence claims more than the data shows:** every sentence has a rule in the pull request; the tests cover each rule.

## Out of scope
- Risk mode, overrides, the decision journal (6c).
- The Plan screen's lanes (11f).

## Risks
R18 (the two lines; the runs show how sure the advice is), R13 (privacy), R4 (the back-test label in the season view), R7 (the check against the FPL app).

## How to revise
The order of the cards and the words can change; the numbers keep their sources and the rules above.
