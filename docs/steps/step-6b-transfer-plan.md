# Step 6b: A transfer plan over the horizon (saving transfers, several moves, hits)

**Result:** for your team and the model team, the optimizer plans the next `horizon` gameweeks: how many transfers each week (0, 1, 2 or more), when to save a free transfer, and when a −4 hit pays.
Only this gameweek's moves are fixed; the later weeks are a plan that changes with new data. Each choice shows its gain and "better in N of 10".

**Status:** Built (3 Dec 2026). After 6a.1. On the hourly jobs' path (the model team uses it): the dry run is its main test. No collector or workflow change, so the merge check needs no real run by hand; the watch list checks the first real file.
69 new tests, hand-made worlds only. Real data (scratch): about 7 seconds per squad; the dry run took 63 to 68 s (limit 120 s; the code before 6b: 56 s on the same machine). 390 px with no sideways scroll (`docs/img/step-6b-plan-390.png`).
Review fixes (3 Dec 2026): this week's moves must pass the margin alone (rule b); one 11 and one captain per card, after this week's moves; a fixed save time in a flaky step 1.7 test.
Done after the watch list's two lines (the first model-team file with a plan; the next file follows the fixed week). Twenty-three changes to accept (below).
Split from the old "6b plan to GW38 and chips" on 3 Dec 2026: chips are step 6b.1, so each session stays small. Both before the GW19 deadline (Fri 1 Jan 2027, 18:30 UTC), when the first chip set ends.

**Depends on:** step 6a (`src/fpl/optimizer/`: draws, best 11, moves, margin), step 6a.1 (the model team, `team.py`), step 1.8 (your team). Only their Outputs.
Design rules: `docs/steps/step-6-optimizer.md`, rules 1, 2 ("a −4 hit needs a clear win") and 3 ("plan to GW38, fix only this gameweek").

## Why
- 6a looks at one move. It cannot see that saving a transfer now allows two moves next week, or that a −4 hit for a second move pays over six weeks.
- The model team needs the same, or it plays FPL with one hand.

## The plan (sphere 2: `src/fpl/optimizer/plan.py`, new)
- **A plan** = for each gameweek of the horizon, a set of moves (0, 1, 2 or 3). Free transfers follow FPL's rules: one more each week, at most 5 saved; each move beyond them costs 4 points.
- **Search (a beam):** start from "hold every week". Week by week, extend each kept plan with: hold, the best single moves, and the best pairs (pairs only among the best `pair_pool` single moves).
  Keep the `beam` best plans by expected points over the horizon (best 11 and captain each week, scored on the same draws, minus hits). Settings below.
- **Score:** each plan's points per draw, summed over the horizon. Compare with "hold every week" on the same draws: expected gain and "better in N of 10".
- **This week's decision:** the first week of the best plan that passes the margin.
  - With no hit: the 6a margin (`min_share`, `min_gain`).
  - With a hit: a clear win: `hit_min_share` and `hit_min_gain` (start 0.8 and 2.0 points net of the hit).
  - **Rule (b), from the review (3 Dec 2026):** a plan that moves this week passes only if (a) the whole plan passes, and (b) "this week's moves, then hold" beats "hold every week" on the same draws by the margin.
    The margin of (b): 6a's, or the hit margin if this week's moves take a hit. A plan that holds this week needs (a) only. With a horizon of 1, (b) equals (a).
    Why: this week's moves could pass on the strength of later moves. Real GW14 projections, a test squad, 1 free transfer: a pair with a −4 was better in 7 of 10 alone; later moves lifted the whole plan to 8 of 10.
    "Move now" is not compared with "wait a week": waiting nearly always looks as good, so the model would never move.
  - No plan passes: hold this week (save the transfer), and show the best plan's numbers.
- A plan that passes 6a's single move but not more stays a single move: 6b never gives worse advice than 6a on the same data. A test proves it.
- Price breaks a tie only, as in 6a (the model team: money only, step 6a.1's choice 3).

## Settings (`config/optimizer.json`; on the jobs' path since 6a.1)
| Setting | Start value | Meaning |
|---|---|---|
| `beam` | 20 | Plans kept after each week |
| `singles` | 30 | Best single moves tried per week and plan |
| `pair_pool` | 12 | Pairs are made from the best 12 singles |
| `max_moves` | 2 | Moves per week (3 later, if the search time allows) |
| `hit_min_share` | 0.8 | A plan with a hit must be better in 8 of 10 |
| `hit_min_gain` | 2.0 | ... and gain 2.0 points or more after the hit |
Reason: a guess, written down; the season replay and the model team tune them. Record the values used in each decision.

## Show
- **Your team:** under the pitch, a strip "Plan" with one line per gameweek: the moves (or "save"), the hit, and the captain. This week: "fixed"; later weeks: "planned, can change".
  The pitch shows the 11 after this week's moves, with IN marks (one or two), as the Model team tab does. The move line names the players out.
  The pitch, the captain line and the strip's first row show the same 11 and captain (review of 3 Dec 2026; before it, the pitch showed the 11 before the moves).
- **Model team:** the same strip for its plan. Its file saves the whole plan; only this week's moves are made.

## Model team
- The model team uses the plan for its own moves, with hits. Its file adds the plan and the hit points. The score (step 6a.1) subtracts hits.
- The no-transfers team does not change. FPL's numbers team: the same plan with a horizon of 1 gameweek (FPL publishes one week), so it never saves a transfer on purpose. Written as a limit.

## Changes to accept (3 Dec 2026)
1. **Step 6a's single moves are plans too, with 6a's own numbers** (the move this week, then hold).
   Why: the same draws and the same numbers, so a 6a move that passes is always a plan that passes. This is the proof that 6b is never worse than 6a.
2. **The beam keeps more than the 20 best:** also the best plan for each count of free transfers, and "hold so far".
   Why: in a week with many small gains, no plan that saves a transfer survives otherwise. A test fails without it.
3. **Limit: in players come from step 6a's candidates** (players one move can pay for this week). A dearer player that a later bank could pay for is not looked at.
   Why: the same pool keeps the search under 10 seconds. The season replay shows whether it costs points.
4. **Limit: pairs come from the best single moves.** A pair that sells two players to pay for a dearer one is not searched: its cheap half loses points, so it is not among the best singles.
5. **Limit: prices stay as now over the horizon.** A player bought this week and sold next week sells at the same price (edge case E34).
6. **A hit in any week of the plan needs the hit margin**, not only a hit this week. Why: a plan that saves now for a −4 later is still a −4 plan.
7. **The single moves are ranked fast on the projections, then the kept ones are valued exactly.** A plan picks its 11 on the projections and scores them on the mean of the draws.
   Why: the exact value of 30 × 20 × 6 plans per draw is too slow. The final judgement (gain, "better in N of 10") is exact, on every draw.
8. **When no plan passes, the strip shows the best plan that holds this week** (if it gains), else "save" every week. The line names the best plan's numbers.
9. **A new status "save":** a plan that passes holds this week and moves later. The model team's file keeps `status` "hold" and adds `plan.status` "save".
10. **The model team's file:** `transfers` (a list), `hit` and `plan` replace `move`. A file of step 6a.1 still reads (the page, the score, the next decision).
11. **FPL's numbers team:** its `moves` still lists its three best single moves; its decision is the plan's (horizon 1). A hit needs 2.0 points (`hit_min_gain`); there is no share without draws.
12. **First-squad files hold a plan too:** the model team's (horizon 6, no move this week, 1 free transfer next week) and FPL's numbers' (one week).
13. **`max_moves` may be 1, 2 or 3** in the settings file (the step says 3 later). `pair_pool` must be at least `max_moves`.
14. **The hit (4 points) is in the code**, from FPL's rules page: FPL's game settings (`game_config.rules`) do not hold it. 5 free transfers at most comes from FPL's `max_extra_free_transfers` (4) + 1.
15. **The page:** "Best moves" is now "Best single moves", and "(suggested)" is now "(this week)". The advice takes about 7 seconds to build (was 2), so the spinner says "the transfer plan".
16. **The dry run takes about 10 seconds longer:** 63 to 68 s, against 56 s for the code before 6b on the same machine (limit 120). It also checks that the files hold the plan and reports each team's time.

From the review of 3 Dec 2026:

17. **Rule (b): this week's moves must pass the margin alone** ("this week's moves, then hold" against "hold every week", same draws): 6a's margin, or the hit margin with a hit this week. Rule (a) stays.
    Why: a pair with a −4, better in 7 of 10 alone, rode on later moves to 8 of 10. A 6a single move is its own "alone", so its test is the same: 6b is still never worse than 6a.
18. **Limit: a stepping stone fails rule (b).** A move that pays only together with a later move is not made this week. The plan saves instead, or makes another move.
19. **Rule (b)'s numbers are saved and shown.** The file's `plan.followed` and `plan.best` add `this_week` (gain, share, better in, hits). The move line shows them first when the plan makes later moves.
    Example: "This week: A → B (−4). These moves, then hold, gain … The whole plan gains … It makes 1 more move later." Files saved before have no `this_week`; the line leaves the sentence out.
20. **"Your team" shows one 11 and one captain: after this week's moves.** The pitch (with IN marks, no OUT marks), the captain line, "better in N of 10" for the captain, the alerts and rule 8's notes use the plan's 11. The move line names the players out.
    Why: the pitch showed the 11 before the moves and the strip the captain after them (real squads: Tavernier against B.Fernandes). Step 6a's 11 before the moves is no longer shown. A flagged player the moves sell says "Sold in this week's moves".
21. **The Model team strip's first row names the file's captain** (the one on the pitch). The plan's own week can name another player when two players' numbers are nearly equal (it picks on the draws' projections, the file on the saved ones).
22. **The IN mark's spoken label** is now "in this week's moves" (was "bought this gameweek"): on "Your team" the move is advice, not yet made.
23. **A flaky test of step 1.7 is fixed:** `tests/test_capture_readers.py` builds its two fake folders with one fixed save time. Before, a clock tick between the two builds changed the newest save and failed the test.

## Done when
- [x] Tests with hand-made worlds: saving a transfer pays when next week has a clear double move; a hit is taken only when it passes the hit margin; never more than 5 free transfers saved; hits counted 4 points per extra move.
  `tests/optimizer/test_optimizer_plan.py`: `test_saving_a_transfer_pays_when_next_week_has_a_clear_double_move`, `test_a_hit_is_taken_only_when_it_passes_the_hit_margin`, `test_never_more_than_5_free_transfers_are_saved`, `test_a_hit_is_counted_4_points_per_extra_move`.
- [x] A test: with a horizon of 1 and `max_moves` 1, 6b gives the same decision as 6a on the same data (`test_with_a_horizon_of_1_and_1_move_6b_gives_6as_decision`, 15 cases).
- [x] A test: the plan search gives the same plan for the same seed (`test_the_plan_search_gives_the_same_plan_for_the_same_seed`).
- [ ] On real data: the search time for one squad is under 30 seconds on Streamlit Cloud (report it), and under 60 seconds per team in the save job.
  Scratch runs (3 Dec 2026): about 7 seconds per squad, also on the page ("Built in 7 s"). Streamlit Cloud and the real save job: watch list.
- [x] The dry run passes; the model team's files hold the plan; a file of 6a.1 (no plan) still reads (`test_a_file_of_step_6a_1_still_reads`, the tab's test with a 6a.1 file).
- [x] The strip shows on a phone (390 px) without a sideways scroll: a screenshot in the pull request (`docs/img/step-6b-plan-390.png`).
- [x] Review fixes (3 Dec 2026), hand-made worlds: `test_this_weeks_pair_with_a_hit_must_pass_the_hit_margin_alone`, `test_a_single_move_that_passes_alone_is_still_made`, `test_a_stepping_stone_is_not_made_this_week`, `test_with_a_horizon_of_1_rule_b_is_rule_a`;
  one captain: `test_the_pitch_the_captain_line_and_the_strip_show_one_captain` (the in player becomes the captain).
- [x] All tests pass. `CLAUDE.md`, `docs/how-it-works.md`, `docs/design.md` and the status table are updated.
- [ ] After the merge (watch list): the first model-team file with a plan, saved before its deadline; the next week's file follows the fixed week.

## Edge cases (read groups D and E of `docs/edge-cases.md`; add these)
- A blank gameweek in the horizon: the plan may save transfers for it.
- A double gameweek in the horizon: a pair before it can pass the hit margin.
- 5 free transfers saved: holding wastes one; the plan counts it.
- The bank allows no pair: singles only.
- A player bought this week and sold next week: allowed, at his selling price.
- This week's moves that pass only with later moves (review, 3 Dec 2026): rule (b) does not make them. Edge case E35.
