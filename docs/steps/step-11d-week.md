# Step 11d: Week

**Result:** the first screen answers "what do I do before the deadline": the deadline, last week, the call (moves, runs, captain), flags, your lineup and the plan's next weeks.

**Status:** Planned (4 Dec 2026). After step 11c. Dashboard only (`app/`): not on the hourly jobs' path.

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
- [ ] Each chunk shows with hand-made squads and hand-made FPL answers (never a real team ID).
- [ ] The runs: tests at a move, a saved transfer and a hold; the words, the lime runs and the margin give the same N.
- [ ] The captain tiles: N filled tiles equal step 6a's captain "N of 10".
- [ ] "Last week" and "This week so far" give the same numbers as step 4.5.1's line for the same inputs (a test).
- [ ] R18's two lines show in every case with a squad.
- [ ] The lineup: the three views, the formation in the title, the bench; a blank and a double gameweek.
- [ ] A chip from step 6b.1 shows in the call and in "After this week".
- [ ] No team ID: only the deadline and the card. A test searches the page for a fake team ID: none.
- [ ] "Built in N s" under 30 s on the build machine with real data (6b measured 6 to 7 s). No sideways scroll at 390 px. Screenshots in `docs/img/step-11d-*.png`: a move week, a hold, a live gameweek.
- [ ] The appendix's Your team parts (the tab, the pitch view as built in 6a, 6b and 5.2 for your team, 4.5 and 4.5.1's lines) are deleted from `docs/design.md`. `docs/how-it-works.md`, `docs/edge-cases.md` and the status table are updated.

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
