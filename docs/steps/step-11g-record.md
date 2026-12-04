# Step 11g: Record

**Result:** "Checking our work": is the model any good, and does its advice score? The Track record in the Forecast look, with the model team's points.

**Status:** Planned (4 Dec 2026). After step 11f. Dashboard only (`app/`): not on the hourly jobs' path. The last step of the Forecast build.

**Depends on:** step 4 (the record's tables), 4.1 (why we missed), 4.2 (the scoreboard and the bar), 4.5 (this gameweek so far), 6a.1 (the model team's score), 1.9 (the price forecast's score), 11a (expected so far, the starters' average gap). Only their Outputs.

**Decisions it builds** (`docs/design.md`): "Screen: Record" items 1 to 12, decisions 1 (the model team card), 5 (the luck card), 9 (Slate on the error cards).

## Why
- Today's Track record tab holds every number, in the order they were built. The new order asks: how far off, does the advice score, which players run hot or cold, does the range hold, why did we miss.

## What it builds
| Chunk | What it does | Why it is necessary |
|---|---|---|
| 1. Verdict and the bar | One sentence from the newest live result; the bar's six gameweeks (pass, fail, scoring, not yet) | The test of main first |
| 2. How far off, per player | The newest gameweek's typical error: ours against the season average and FPL's. The back-test's three bars, labelled in-sample. Our top 20 and captain against FPL's, the season average's and the best | Step 4.2's scoreboard in the new marks |
| 3. The model team | Three running-total lines (Model team, No transfers, FPL's numbers) and step 6a.1's table | Decision 1: does the advice score |
| 4. Running hot, running cold | The 5 furthest ahead of the model and the 5 furthest behind (600+ minutes); dot and diamond; the starters' average gap | Which players the model misses, and by how much against the normal gap |
| 5. Luck | Step 4's luck table and its rules, in the new look | Decision 5 |
| 6. Does the range hold? | 100 squares; the share inside the range against the promise; live and back-test labelled | Step 3d.1's promise, checked |
| 7. Too high or too low? | One row per projected band and per position; a Slate dot left or right of the centre line; "too few to read" under 50 rows | Calibration and bias (decision 9) |
| 8. Why we missed | One Slate bar per reason (step 4.1) | Where the error comes from |
| 9. Biggest misses | The 5 largest misses: Slate dot and diamond with the sign and a word | Decision 9 |
| 10. Model comparison, price forecast, spot check | Step 4.2's table (more than one variant only), step 1.9's card, step 5's spot check (R7) | Today's cards, in the new look |
| 11. This gameweek so far | Step 4.5's card, during a live gameweek, at the top | Today's card, in the new look |
| 12. Old content out | Deletes today's Track record content, the model team points card from Plan (11f), and the last part of the appendix | The build is complete |

## Rules
- **Every number keeps its source.** The record's tables do not change. A test gives the old and the new cards the same tables and checks the same numbers.
- **The back-test is labelled** wherever it shows: "Back-test · N past gameweeks · settings tuned on these, so flattering" (R4). This closes plan item 9's open label for the back-test's key numbers.
- **The model team's lines** differ in style as well as colour: Model team solid Text, No transfers dashed Slate, FPL's numbers dotted Faint mark, each named at its end.
- **Running hot, running cold** uses lime and magenta; the error cards use Slate (decision 9).
- **The sentence under "Running hot"** comes from the data by a fixed rule written in the pull request (for example: a club with 3 or more players on one side).
- **Pass or fail** per gameweek is set once FPL locks it; "scoring" while it is provisional.

## Done when
- [ ] Every card's numbers equal today's Track record's for the same tables (tests).
- [ ] The model team card equals step 6a.1's score (tests with hand-made files).
- [ ] Running hot and cold: 11a's tables; 600+ minutes; the average gap shown.
- [ ] The back-test label shows on every back-test number. The pull request gives R4 the evidence for its last label.
- [ ] Too high or too low, Biggest misses and the bias: Slate marks with a sign and a word; no lime or magenta there (a test).
- [ ] The tab "Model team" and the old Track record content are gone. `docs/design.md`'s appendix is deleted, and its status says "built".
- [ ] No sideways scroll at 390 px. Screenshots in `docs/img/step-11g-*.png`.
- [ ] `docs/how-it-works.md`, `docs/edge-cases.md` and the status table are updated.

## How to check
- `python -m pytest -q tests/app tests/record`.
- `python -m src.fpl.record.check`: unchanged.
- Open Record at 390 px after a scored gameweek.

## Edge cases (group F of `docs/edge-cases.md`)
F37 (a late model team file), F40 (a gameweek left out), a gameweek with no saved or rebuilt file (a fail in the bar).

## What can go wrong, and how it shows
- **The back-test loads for about 3 minutes after a restart:** its cards say "loading", as today. The live cards show first.
- **A card shows a different number than before:** the equality tests catch it.

## Out of scope
- The decision journal (6c) and new statistics (4.4, 4.3).

## Risks
R4 (closes the last in-sample label, for the risk review to judge), R5 (the top end stays on the first card), R7 (the spot check), R12 (data age stays in the header).

## How to revise
The order of the cards can change; the record's tables are step 4's Outputs and do not change here.
