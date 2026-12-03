# Step 6b: A transfer plan over the horizon (saving transfers, several moves, hits)

**Result:** for your team and the model team, the optimizer plans the next `horizon` gameweeks: how many transfers each week (0, 1, 2 or more), when to save a free transfer, and when a −4 hit pays.
Only this gameweek's moves are fixed; the later weeks are a plan that changes with new data. Each choice shows its gain and "better in N of 10".

**Status:** Planned (3 Dec 2026). After 6a.1. On the hourly jobs' path (the model team uses it): the dry run is its main test.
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
  The pitch shows this week's decision: OUT marks on the pitch as in 6a (one or two).
- **Model team:** the same strip for its plan. Its file saves the whole plan; only this week's moves are made.

## Model team
- The model team uses the plan for its own moves, with hits. Its file adds the plan and the hit points. The score (step 6a.1) subtracts hits.
- The no-transfers team does not change. FPL's numbers team: the same plan with a horizon of 1 gameweek (FPL publishes one week), so it never saves a transfer on purpose. Written as a limit.

## Done when
- [ ] Tests with hand-made worlds: saving a transfer pays when next week has a clear double move; a hit is taken only when it passes the hit margin; never more than 5 free transfers saved; hits counted 4 points per extra move.
- [ ] A test: with a horizon of 1 and `max_moves` 1, 6b gives the same decision as 6a on the same data.
- [ ] A test: the plan search gives the same plan for the same seed.
- [ ] On real data: the search time for one squad is under 30 seconds on Streamlit Cloud (report it), and under 60 seconds per team in the save job.
- [ ] The dry run passes; the model team's files hold the plan; a file of 6a.1 (no plan) still reads.
- [ ] The strip shows on a phone (390 px) without a sideways scroll: a screenshot in the pull request.
- [ ] All tests pass. `CLAUDE.md`, `docs/how-it-works.md`, `docs/design.md` and the status table are updated.
- [ ] After the merge (watch list): the first model-team file with a plan, saved before its deadline; the next week's file follows the fixed week.

## Edge cases (read groups D and E of `docs/edge-cases.md`; add these)
- A blank gameweek in the horizon: the plan may save transfers for it.
- A double gameweek in the horizon: a pair before it can pass the hit margin.
- 5 free transfers saved: holding wastes one; the plan counts it.
- The bank allows no pair: singles only.
- A player bought this week and sold next week: allowed, at his selling price.
