# Step 6b.1: Chips

**Result:** for your team and the model team, the optimizer decides each week whether to play a chip (Wildcard, Free Hit, Bench Boost, Triple Captain), and shows the planned week of each chip left.

**Status:** Planned (3 Dec 2026). After 5.2. Must be in before the GW19 deadline (Fri 1 Jan 2027, 18:30 UTC, from FPL's data; the press says Sat 2 Jan), when the first chip set ends.
On the hourly jobs' path (the model team plays chips in the save job): the dry run is its main test. No collector or workflow change.

**Depends on:** step 6b (`plan.py`: the plan, its draws and its weeks), step 6a.1 (the model team, `team.py`, `fresh_squad`), step 1.8 (your chips left, per set). Only their Outputs.

**Decided 4 Dec 2026 (risk R18):** build now; do not wait for 2 scored gameweeks. The model team tests the chips at no risk, and the real team sees the advice only after step 11d (the team ID waits for it).

## Why
- The first set ends at the GW19 deadline. A chip not played by then is lost: four chips each for your team and the model team.
- Split from step 6b on 3 Dec 2026, so each session stays small.

## FPL's rules (2026/27; checked 3 Dec 2026 against FPL's data and the Premier League's chip pages)
- **Two sets.** Set 1: Bench Boost and Triple Captain GW1–GW19, Wildcard and Free Hit GW2–GW19. Set 2: all four GW20–GW38. A chip not played by its set's last gameweek is lost.
  Read the windows from FPL's `chips` list (`name`, `start_event`, `stop_event`) in the deadline copy. Do not write them in the code: 2027/28 can change them.
- **One chip per gameweek.**
- **Free Hit:** unlimited free transfers for one gameweek; the squad returns at the next deadline. A Free Hit in GW19 blocks the second Free Hit in GW20 (never in two gameweeks in a row).
- **Wildcard:** unlimited free, permanent transfers in that gameweek.
- **Bench Boost:** the bench's points count too.
- **Triple Captain:** the captain scores three times. If the captain does not play, the vice-captain gets it (FPL's rule; check FPL's help text in the build and quote it in the pull request).
- **Free transfers after a Wildcard or a Free Hit:** step 1.8's rule (keep the saved ones, no new one). One rule for everything. The watch list checks it against the FPL app.

## The chips (sphere 2: `src/fpl/optimizer/chips.py`, new)
Four stages, on step 6b's draws:
1. Step 6b's plan without chips, as now.
2. Each chip's value in each week of its set, on that plan.
3. The best way to give the chips left to weeks.
4. This week's decision.

### Stage 2: a chip's value in week w (points per draw, against the plan without chips)
| Chip | Value |
|---|---|
| Triple Captain | The captain's points once more (the vice's, if the captain does not play). |
| Bench Boost | The four bench players' points. |
| Free Hit | The best 11 and captain of a fresh squad for week w alone, minus the plan's 11 and captain in week w. Budget: the squad's selling value plus the bank; FPL's squad rules. Later weeks do not change. |
| Wildcard | This week only: the best plan from a fresh squad made now (step 6a.1's fresh squad on the horizon, then step 6b's plan from it), minus the plan without chips, over the horizon. |

- **Weeks beyond the horizon** (inside the set): Triple Captain and Bench Boost from the projections' means, on the plan's last squad. Free Hit and Wildcard count as good as their best week inside the horizon, so they wait.
  Reasons: a fresh squad for every far week is too slow; "decide late" is a design rule (step 6, rule 3). Today set 1 (GW14–GW19) lies inside the horizon.
- **Speed:** skip a week's Free Hit search when a quick upper bound (the best 11 of all players, no budget) cannot reach `chip_min_gain`.

### Stage 3: chips to weeks
- One chip per week. No Free Hit in two weeks in a row (also GW19 and GW20). Each chip only inside its set's window.
- The best assignment by expected points. Few chips and few weeks: try them all.

### Stage 4: this week
- **Chip now:** the best assignment that plays a chip this week. **Wait:** the best assignment with no chip this week.
- Play the chip if "chip now" beats "wait" on the same draws by the margin: better in `chip_min_share` of 10 and `chip_min_gain` points or more.
  A Wildcard needs `wildcard_min_share` and `wildcard_min_gain`. Weeks beyond the horizon add their mean to every draw.
- **A set's last deadline:** the margin does not apply. A chip left is lost after it, so the chip with the most expected points plays if it gains more than 0.
- **Else:** no chip. Show each chip's planned week ("Bench Boost: GW17") or "hold" (Wildcard, Free Hit beyond the horizon).
- **Effects:** a Wildcard or a Free Hit replaces this week's moves with the fresh squad (no hit). Triple Captain and Bench Boost keep the plan's moves.
- **Limit (write it down):** the plan does not change its moves to set up a chip (for example, buy a double-gameweek player before Triple Captain). One search for the plan and the chips is tuning work.

## Settings (`config/optimizer.json`, on the jobs' path)
| Setting | Start value | Meaning |
|---|---|---|
| `chip_min_share` | 0.7 | Chip now must beat waiting in 7 of 10 |
| `chip_min_gain` | 2.0 | ... by 2.0 points or more |
| `wildcard_min_share` | 0.8 | A Wildcard must beat waiting in 8 of 10 |
| `wildcard_min_gain` | 6.0 | ... by 6.0 points or more over the horizon |
Reason: a guess, written down. The season replay and the model team tune them. Record the values used in each decision.

## Show
- **Your team (chips left from step 1.8):**
  - The move card: "Play Triple Captain: Haaland scores three times. +5.2 points against waiting, better in 7 of 10." Or "No chip this week."
  - The plan strip: a chip tag on each planned week (WC, FH, BB, TC). Below it: chips planned beyond the horizon ("Later: Bench Boost GW33") and chips on hold.
  - A Wildcard or Free Hit this week: the pitch shows the new squad with IN marks. The move line says "Free Hit: your squad returns at the GW15 deadline."
  - When a set ends inside the horizon and chips are left: "Set 1 ends at the GW19 deadline (Fri 1 Jan): 3 chips left, 6 deadlines."
  - A note: "If you already played a chip for GWnn, this advice does not know it." Reason: FPL shows a chip only after the deadline.
- **Model team:** the same card and strip; the gameweek table names the chip played; the season tiles include chip points.
- Use the colours of step 5.2 (`app/style.py`); add no colour value elsewhere. `docs/design.md`: the chip card, the tags and the notes.

## Model team (the save job)
- The model team plays chips by the rules above. It started at GW14 with all four set-1 chips (its first squad is not a Wildcard).
- **The file adds** `chip` (this week's chip, or null), `chips` (per set and chip: left, used in GWnn, ended), the planned chip in each plan week, and with a Free Hit the squad that returns (`returns_to`). The next file starts from `returns_to`.
- **FPL's numbers team** plays the same chip in the same week as the model team, with its own picks on FPL's numbers: its captain, its bench, its fresh Free Hit or Wildcard squad for one gameweek.
  Reason: FPL gives one gameweek of numbers, so it cannot time a chip. The same weeks keep the comparison about the numbers.
- **The no-transfers team plays no chips.** Reason: it is the plain baseline.
- **The score** (sphere 3, `src/fpl/record/model_team.py`): Triple Captain three times (the vice's, if the captain does not play); Bench Boost: all 15 count, no automatic substitutions; Free Hit: the Free Hit squad scores; Wildcard: no hit that week. Files without chips still read.

## Done when
- [ ] Hand-made worlds test:
  - one chip per week; windows from FPL's `chips`; no chip after its `stop_event`; no Free Hit in two weeks in a row (GW19 and GW20 too);
  - the set's last deadline plays the best chip left when it gains anything, without the margin;
  - a double gameweek inside the horizon draws Triple Captain or Bench Boost to it; a blank gameweek draws the Free Hit to it;
  - a weak squad (many flagged players) plays the Wildcard; a strong squad holds it;
  - "chip now" that fails the margin against "wait" is not played;
  - free transfers after a Wildcard or Free Hit (step 1.8's rule); the Free Hit squad returns; a planned hit goes with a Wildcard or Free Hit;
  - the score: three times, the vice's three times, the bench, the Free Hit squad, no hit with a Wildcard;
  - FPL's numbers team plays the model team's chip in the same week; the no-transfers team plays none.
- [ ] Real data on a scratch copy: GW13 test squads A and B (`claude/gw13-test-squads.md` names them) and the model's first squad. List each chip's planned week, this week's decision and the time. In the pull request.
- [ ] Time: the "Your team" tab (plan and chips) under 30 s on the build machine, with the time shown ("Built in N s"); the save job under 60 s per team; the dry run under 120 s.
- [ ] Phone screenshots (390 px): Your team with a chip this week, and with chips planned. Hand-made team, no real team ID.
- [ ] `docs/how-it-works.md`, `docs/design.md`, `docs/edge-cases.md`, the status table and `CLAUDE.md` updated.

## What can go wrong, and how it shows
- **A chip is played too early.** The margin against waiting and "decide late" guard it. It shows in the model team's points against FPL's numbers team; the season replay tunes the settings.
- **FPL changes the chip windows** (2027/28): read from FPL's data, so the code follows. A test uses windows from a hand-made `chips` list.
- **The search is too slow:** the upper bound skips most Free Hit weeks. The pull request gives the times; over a limit, say how much and why.
- **The chip rules differ from what we read** (Triple Captain and the vice, free transfers after a chip): the watch list checks the first chip against the FPL app.

## Risks
- R11 (FPL's rules in the optimizer): chips change the cost of transfers and the free transfers. The tests are the evidence.
- R8 (scope before evidence): chips come before the bar, as decided for step 6 on 30 Nov 2026.
- No item closes with this step.

## Edge cases (read groups D and E of `docs/edge-cases.md`; add these)
- A chip already played for the coming deadline: not in public data before the deadline. The note says so.
- More chips left than weeks left in a set: the assignment plays them earlier; at the last deadline only one plays, and the page warns before.
- Triple Captain on a captain with no match or 0 minutes: the vice's points three times (score).
- Bench Boost with a bench player who has no match: 0 points for him.
- A Free Hit in GW19: no Free Hit in GW20.
- Set 2 and the horizon: Triple Captain and Bench Boost use means beyond the horizon; Free Hit and Wildcard wait.
