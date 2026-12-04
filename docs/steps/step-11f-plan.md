# Step 11f: Plan

**Result:** what happens to the squad over the next 6 gameweeks, as lanes: one row per squad place, for your team or the model team.

**Status:** Planned (4 Dec 2026). After step 11e. Dashboard only (`app/`): not on the hourly jobs' path.

**Depends on:** step 11a (the runs), 11b (look, sections), 6b (the plan), 6b.1 (chips), 6a.1 (the model team's saved files), 1.8 (your team). Only their Outputs.

**Decisions it builds** (`docs/design.md`): "Screen: Plan" items 0 to 3, decisions 1 (the switch, the model team's lanes), 2 (no pitch), 10 (the runs).

## Why
- Today's strip lists moves per gameweek. It does not show which squad place changes, or who holds it after.
- The model team's tab goes (decision 1). Its squad and plan move here.

## What it builds
| Chunk | What it does | Why it is necessary |
|---|---|---|
| 1. Switch | "Your team · Model team". With no team ID it opens on Model team | One screen for both squads |
| 2. Summary | The plan's gain, "ahead in N of 10 runs", the 10 runs as bars, "Only GWnn is fixed" | How good the plan is, and how sure |
| 3. Squad lanes | 15 rows (GK, DEF, MID, FWD). Columns: last gameweek's points, then this gameweek (solid header: fixed) and the next 5 (dashed headers: can change). Arrivals in lime, then Lime dim | Who holds each place, week by week |
| 4. Rows under the lanes | Captain, Moves, Free, Hit (magenta, only with a hit), Chip (step 6b.1) | The plan's rules in one place |
| 5. The model team's lanes | From its saved files: the squad, the plan, the captain. Its move line and the rule line in small print. Old files: no runs, the count only | Decision 1 |
| 6. The model team's points | The card "Model team: points" as built in step 6a.1 stays at the bottom of Plan, in the new look, until step 11g moves it to Record | Nothing is lost between the steps |
| 7. Tab and pitch out | Deletes today's Model team content from Plan, `app/pitch.py` and the tests that only test the pitch | Decision 2: no second drawing of the 11 |

## Rules
- **Each column is 37 px or more at 390 px.** No sideways scroll.
- **A cell shows a three-letter code** for the player who holds the place. A player FPL hides keeps his code, greyed.
- **The played column:** that player's points, outlined; lime edge at 6 or more; dashed and Muted when he was on the bench.
- **The runs:** decision 10, the whole plan. The model team's files from step 11a hold them; older files show "ahead in N of 10" as the ten tiles of step 5.2, with no values.
- **FPL's numbers team** is not on Plan: it has no plan of its own (one gameweek). Its points stay on the model team's points card.
- **The sentence under the lanes** comes from the data: "No hits: every move fits inside the free transfers." only when no week has a hit.
- **No team ID and no model team file yet:** "The model team has no saved decision yet …" (step 6a.1's message).

## Done when
- [ ] The lanes for hand-made plans: a move this week, moves later, a hit, a chip (6b.1), a Free Hit that returns. Each place shows the right holder each week.
- [ ] The rows under the lanes equal the plan's own numbers (moves, free transfers, hits, captain, chip): a test.
- [ ] The switch: both squads; with no team ID it opens on Model team.
- [ ] A model team file of step 6a.1, 6b and 11a each draws (with and without `plan`, with and without `runs`).
- [ ] The model team's points card shows at the bottom of Plan, with today's numbers.
- [ ] `app/pitch.py` is gone, and no test or page code uses it.
- [ ] No sideways scroll at 390 px; each column 37 px or more. Screenshots in `docs/img/step-11f-*.png`: your team, the model team.
- [ ] The appendix's Model team parts (6a.1's tab, the pitch view's model team parts) are deleted from `docs/design.md`. `docs/how-it-works.md` and the status table are updated.

## How to check
- `python -m pytest -q tests/app`.
- Open Plan at 390 px with the model team's first real files (GW14 onwards).

## Edge cases (group E of `docs/edge-cases.md`)
E31 (5 free transfers), E32 (hits), E34 (bought and sold), Free Hit and Wildcard weeks (step 6b.1), a missed deadline of the model team (F37).

## What can go wrong, and how it shows
- **A lane shows the wrong player after a Free Hit:** the test with a Free Hit catches it (the squad returns the next week).
- **Too many columns for a phone:** the 37 px test fails.

## Out of scope
- The model team's points in the new look (11g, on Record).
- Changing the plan by hand (6c's overrides).

## Risks
R18 (the plan shows how sure it is), R19 (chips in the lanes match 6b.1's rules).

## How to revise
The look of the lanes can change; the holders come from the plan's own Outputs.
