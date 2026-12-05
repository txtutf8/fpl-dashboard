# Step 11.1c: Record lean, with Spot check and Back-test by season

**Result:** Record answers one question, "is the model any good?": the test as a ring, then one row per part of the answer, one open at a time. It replaces step 11g, which is never built.

**Status:** Built (5 Dec 2026). Done after Record on a phone (watch list). Dashboard only (`app/`): not on the hourly jobs' path. What was built, the differences from the pictures and the changes to accept: `docs/how-it-works.md`, "Step 11.1c".

**Depends on:** step 4 (the record's tables), 4.1 (why we missed), 4.2 (the scoreboard, the bar), 4.5 (this gameweek so far), 6a.1 (the model team's score), 1.9 (the price forecast's score), 11a (expected so far, the starters' average gap), 5 (the spot check), 11.1b (look, tab bar, Advanced). Only their Outputs.

**Decisions it builds** (`docs/design.md`): "Screen: Record (lean)", "Advanced: Spot check", "Advanced: Back-test by season"; lean decisions 6, 7 (Record's words), 8 and 10; Forecast decisions 1 (the model team on Record), 5 (luck) and 9 (Slate on the error rows).

In this file "decision N" is a lean decision (`docs/design.md`, "Lean electric: decisions on the open points", 5 Dec 2026); "Forecast decision N" is one of "Decisions on the open points (PM, 4 Dec 2026)".

**Pictures:** `07-record` (How far off open), `08` to `12` (each other row open), `23-advanced-spot-check`.

## Why
- Today's Track record tab holds every number in the order it was built: about four phone screens. Lean Record opens with one answer and shows the rest one row at a time.
- Step 11g planned the Forecast Record. Lean electric replaces it (decision 8); its rules that still hold are here.

## What it builds
| Chunk | What it does | Why it is necessary |
|---|---|---|
| 1. The test (`SURFACE_HERO`) | A ring in six parts, GW13 to GW18 (SVG image): good for a pass, at 55% while provisional; bad for a fail; `TRACK` for not yet. Centre: our typical error in the newest scored gameweek. Words: decision 7 ("Needs 4 of 6 weeks. 1 passed so far."), the newest gameweek against FPL's, "provisional until FPL locks it" | The bar of `config/bar.json`, first |
| 2. Rows, one open at a time | "What's behind it", "Tap a row. One opens at a time." Each row: title, value line, status word (decision 7), chevron. A tap opens its chart under it and closes the open one. How far off opens first | One answer at a time |
| 3. The six drawn rows | How far off · Floor to ceiling · Too high or too low · Why we missed · Biggest misses · Running hot, running cold (pictures 07 to 12, rules in `docs/design.md` and decision 7) | The parts of the answer |
| 4. Rows not drawn (keep) | See "Not drawn, keep" | No feature disappears |
| 5. Spot check (Advanced) | Picture 23: the count, three player cards with five lines and a 44 px circle each, "All match", "Something's different", step 5's button "Pick 3 other players". Decision 6: nothing stored | R7, moved from the Track record tab |
| 6. Back-test by season (Advanced, no picture) | The R4 line on top, the season choice, today's back-test cards for that season in the lean row shape (`docs/design.md`) | The past seasons stay one tap away |
| 7. Advanced metrics row and the R4 line | "Advanced metrics · spot check, back-test by season", then "Too high or too low and the back-test lines: tuned on the back-test, so flattering." | R4 |
| 8. Old content out | Deletes the Track record tab's content, the card "Model team: points" from Plan (11f), the appendix parts of `docs/design.md` for both, and the tests that test only them (after the same-numbers tests pass) | The build is complete for Record |

## Rules
- **Every number keeps its source.** The record's tables (step 4's Outputs) do not change. The same-numbers tests cover every card that leaves.
- **Live first.** The ring, How far off's line and Floor to ceiling's line use the live record (decision 7). The back-test shows only in the open rows and on Back-test by season, each time with its label (R4).
- **Error rows in `SLATE`** with a sign and a word (Forecast decision 9): How far off's other bars, Too high or too low, Why we missed. Biggest misses and Running hot use good and bad for scored against expected, with a sign.
- **The model team's row** (Forecast decision 1): "Model team 49 · FPL's numbers 50 · No transfers 47"; "Ahead" (good) or "Behind" (bad) against FPL's numbers, "Level" (`MUTED`) when equal. Open: three running-total lines (Model team solid `TEXT`, No transfers dashed `SLATE`, FPL's numbers dotted `FAINT`, each named at its end) and step 6a.1's table. A test checks it equals step 6a.1's score on hand-made files.
- **The ring's parts** follow the bar's own result per gameweek: pass, fail, provisional (FPL has not locked it), not yet. A gameweek with no saved or rebuilt file is a fail (rule 5).
- **Back-test loading:** after a restart the back-test takes about 3 minutes. The rows that need it say "loading" (as today); the ring and the live lines show first.
## Every lean step (decision 10 of "Lean electric: decisions on the open points", 5 Dec 2026)
- **Pictures, 1:1:** build each screen to its picture in `docs/design/lean-electric/`. Read the matching `.html` file for sizes, spacing and radii; never copy its colour values or its inline `<svg>` into `app/`.
- **Screenshots:** each picture this step builds, at 390 px, 2×, with the app's fonts (Barlow Condensed, Inter; if Google Fonts is blocked, the same families from npm's `@fontsource` packages, as #75 did).
  Save them as `docs/img/step-11.1x-NN-name-390.png`. Show each next to its design picture in the pull request and in `docs/how-it-works.md`: a two-column table, design | built.
- **Differences:** list every difference from the picture, with its reason. The rule wins for data and words, the picture for look and spacing (`docs/design.md`, "Pictures, 1:1").
- **Not drawn, keep:** build the items this file lists under that name. They are features the pictures do not show.
- **Same numbers:** before you delete an old card, write a test that gives it hand-made tables and records its numbers. The same test gives the new screen the same tables and checks the same numbers.
- **Labels:** R4's back-test label and R18's two lines where this file puts them. A test checks each one.
- **Data:** hand-made data and the fake team ID only (`tests/team/fake_fpl.py`). No real team ID anywhere: not in tests, screenshots or the pull request. Public data (deadline copies, FPL's numbers team) is fine for screenshots.
- **Colours:** names from `app/style.py` only. Rings, icons and slanted lines are SVG images (`<img>` with an SVG data address), because `st.html` removes inline `<svg>`.
- **No sideways scroll at 390 px**, except the two boxes the design allows (the player chips, the weeks in Squad lanes). Each tap target is 44 px or more.
- **Not on the hourly jobs' path:** `app/`, tests and docs only. One Code session; it opens the pull request and stops.

## Not drawn, keep
- **Rows:** This gameweek so far (step 4.5; live gameweek only, first row); Model team (above); Luck (step 4's luck table and its rules, "Info"); Model comparison (only with more than one variant); Price forecast (step 1.9's score, "Info", until step 11.1f moves it into Price tonight). Same row shape.
- **In How far off, open:** the average error as a line (the easy number to read, 30 Nov 2026); our top 20 and our captain against FPL's and the best (R5: the top end stays in the first row); the error by real points (step 4.2's four bands); one line per scored live gameweek.
- **Data age and the banner** in the header (step 11.1b).

## R4 and R18 on this screen
- R4: How far off's back-test line ("Back-test, 126 gameweeks: … Tuned on these, so flattering."), Floor to ceiling's back-test line, Too high or too low (back-test), the line under the Advanced metrics row, and the top line of Back-test by season. A test checks each one.
- R18: not on Record.

## Done when
- [x] Pictures 07 to 12 and 23 next to the screenshots, with every difference and its reason. Hand-made record tables with one scored, one provisional and four future gameweeks.
- [x] The status words follow decision 7 (a test per row and per word).
- [x] Same numbers: every number of the old Track record (scoreboard, key numbers, calibration, bias, reasons, luck, misses, comparison, price card, spot check) shows on the new screen or on an Advanced screen, equal for the same tables.
- [x] One row opens at a time; How far off opens first; the open row survives a rerun (session state).
- [x] The model team's row equals step 6a.1's score; the points card is gone from Plan.
- [x] Spot check: ticks, "All match", "Something's different", "Pick 3 other players"; nothing written anywhere (a test checks no file changes).
- [x] Back-test by season: every past season opens; the R4 line on top.
- [x] The Track record tab's old content and the appendix parts are gone; the Advanced index shows the RECORD card with two rows.
- [x] `docs/how-it-works.md` (flowchart), `docs/edge-cases.md` and the status table are updated. A watch-list row: Record on a phone after the merge, and after GW14 is scored (two parts of the ring).

## How to check
- `python -m pytest -q tests/app tests/record`
- `python -m src.fpl.record.check`: unchanged.
- Open Record at 390 px after a scored gameweek; tap each row.

## Edge cases (group F of `docs/edge-cases.md`)
F37 (a late model team file), F40 (a gameweek left out), F45 (FPL's average before FPL checks the gameweek), a gameweek with no saved or rebuilt file (a fail in the bar).

## What can go wrong, and how it shows
- **The back-test loads for about 3 minutes after a restart:** its lines say "loading"; the ring and the live lines show first.
- **A number differs from the old tab:** the same-numbers tests catch it before the merge.
- **The ring's provisional part:** while FPL has not locked a gameweek, its part is at 55% and the words say "provisional". If FPL changes points after locking, the next run of the record shows the new number.

## Out of scope
- The decision journal (6c), new statistics (4.4, 4.3). Price tonight itself (step 11.1f).

## Risks
R4 (the back-test labels: the evidence for its last open label, for the risk review to judge), R5 (the top end stays in How far off), R7 (the spot check moves to Advanced, same players and lines), R12 (data age stays in the header). Closes nothing by itself.

## How to revise
The order of the rows can change. The record's tables are step 4's Outputs and do not change here.
