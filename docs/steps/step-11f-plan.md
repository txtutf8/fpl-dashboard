# Step 11f: Plan

**Result:** what happens to the squad over the next 6 gameweeks, as lanes: one row per squad place, for your team or the model team.

**Status:** Done (6 Dec 2026: Plan checked on a phone; step 11.1g replaced its screens). Built 4 Dec 2026. After step 11e. Dashboard only (`app/`): not on the hourly jobs' path. Done after Plan loads on Streamlit Cloud with the model team's real GW14 file (watch list).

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
- [x] The lanes for hand-made plans: a move this week, moves later, a hit, a chip (6b.1), a Free Hit that returns. Each place shows the right holder each week.
  Tests: `test_a_move_this_week_and_later_moves_with_a_hit`, `test_a_free_hit_squad_returns_the_week_after`, `test_a_wildcard_squad_stays`, `test_a_chip_planned_later_shows_in_the_chip_row_only`.
- [x] The rows under the lanes equal the plan's own numbers (moves, free transfers, hits, captain, chip): `test_your_team_reads_weeks_plan` (step 6b's real plan on the made-up world) and the file tests above.
- [x] The switch: both squads; with no team ID it opens on Model team (`test_plan_opens_on_the_model_team_without_a_team_id`, `test_plan_with_the_fake_team_opens_on_your_team`).
- [x] A model team file of step 6a.1, 6b and 11a each draws (with and without `plan`, with and without `runs`): `test_a_file_of_step_6a1_draws_this_week_only`, `test_a_file_without_runs_shows_the_count_only`, `test_the_summary_with_the_runs_of_step_11a`.
- [x] The model team's points card shows at the bottom of Plan, with today's numbers (`test_the_model_team_view_has_the_points_card_at_the_bottom`, `test_the_tab_shows_the_plan_and_the_points`).
- [x] `app/pitch.py` is gone, and no test or page code uses it (`test_the_pitch_is_gone`).
- [x] No sideways scroll at 390 px; each column 37 px or more (`test_each_column_is_37_px_or_more_at_390_px`; Chromium: 37.4 px, page 390 px). Screenshots: `docs/img/step-11f-your-team-390.png`, `-model-team-390.png`, `-chip-390.png`.
- [x] The appendix's Model team parts (6a.1's tab, the pitch view's model team parts) are deleted from `docs/design.md`. `docs/how-it-works.md` and the status table are updated.

## How to check
- `python -m pytest -q tests/app`.
- Open Plan at 390 px with the model team's first real files (GW14 onwards).

## Edge cases (group E of `docs/edge-cases.md`)
E31 (5 free transfers), E32 (hits), E34 (bought and sold), Free Hit and Wildcard weeks (step 6b.1), a missed deadline of the model team (F37).

## What can go wrong, and how it shows
- **A lane shows the wrong player after a Free Hit:** the test with a Free Hit catches it (the squad returns the next week).
- **Too many columns for a phone:** the 37 px test fails.

## Changes to accept (built 4 Dec 2026)
| # | Change | Why |
|---|---|---|
| 1 | The 10 runs are vertical bars side by side (Week's are horizontal rows). The dashed average line is the plan's gain, Week's rule. | The design says "a strip of 10 bars". A strip is 64 px high; 10 rows would push the lanes down. One rule for the average on both screens. |
| 2 | A Free Hit or Wildcard this week adds a summary line: "GW14 plays the Free Hit: the chip line under the lanes gives its own gain. The number above is the rest of the plan, from the squad that returns." | With a squad chip, step 6b.1 keeps the later weeks' plan as `followed` (`chips.apply`). Without the line the big number reads as the chip's gain (R19). |
| 3 | A Free Hit planned for a later week changes no lane. Only the Chip row shows it. | The plan holds a Free Hit squad only for this week. Drawing a guess would show players the plan never picked. |
| 4 | The played column shows FPL's points per player with no automatic substitutions. A bench player is dashed, also when FPL brought him on. | Step 4.5's rule (`team_so_far`). The team's real total, with the substitutions, is on the points card. |
| 5 | The model team's first squad has no played column, with a line: "No GW13 column: the model team's first squad is for GW14." | The team had no squad in that gameweek. |
| 6 | The model team's played column uses step 6a.1's rule for the squad that played (a missed deadline: the newest earlier file; after a Free Hit: the squad that returns). | One rule with the points card. |
| 7 | The lanes card's side padding is 10 px (16 px on other cards). | 7 columns of 37 px, the names and the gaps fit 390 px only with it (329 px needed, 336 px inside). |
| 8 | The name column is 56 px or more: a long name ends with "…" (real data: "B.Fernan…"). The moves are also listed in full names under the lanes. | 37 px a column leaves this much. Phones show no tooltips, so the full names must be in words; screen readers hear them in each cell. |
| 9 | The code rule: the first three letters after the initial, accents dropped (Ø, Ł, ß written out); on a clash the first, second and last letters, then other fallbacks. | Unique on one screen. Real GW14: no clash. The made-up world: "BAC", "BKC". |
| 10 | Your team's small print: the chip line and the settings line. The model team's: its move line, chip line, detail line and the rule line. | Decision 1 (the move line and the rule line in small print). The chip line explains a chip this week or why none plays (R19). |
| 11 | A hold names the margin: "No plan passes the margin (better in 7 of 10 and 1.0 points or more; with a hit 8 of 10 and 2.0 points), so this week holds." Later moves: "below the margin: they can change". | R18: show how sure. The real GW14 file holds a plan (+4.1, 5 of 10) that did not pass. |
| 12 | A team ID that is set but cannot be read opens on Your team, with its message. | The message says how to fix it. With no ID: Model team (the design). |
| 13 | A plan longer than 6 weeks shows its first 6, with a line. A move that names a player with no place is named under the lanes, not drawn. | The width rule; the plan's own moves never do the second. |
| 14 | The card kinds "move" and "hold" (`style.CARDS`) are deleted with the move card. | Nothing uses them; Week's call has its own kind. |

## Out of scope
- The model team's points in the new look (11g, on Record).
- Changing the plan by hand (6c's overrides).

## Risks
R18 (the plan shows how sure it is), R19 (chips in the lanes match 6b.1's rules).

## How to revise
The look of the lanes can change; the holders come from the plan's own Outputs.
