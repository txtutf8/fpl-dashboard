# Step 6a.1: The model team (the model plays FPL)

**Result:** a virtual FPL team, run by the model and step 6a's optimizer, plays the season under FPL's rules. Its squad, move and captain are saved before each deadline and never changed.
It is scored on the real results, next to two teams to beat. Its own tab shows it on the same pitch as "Your team".

**Status:** Planned (3 Dec 2026). After 6a. On the hourly jobs' path (the save job and its workflow): the dry run is its main test, and one real run by hand follows the merge.

**Decision (2 Dec 2026):** the most honest test of the model and the optimizer together. A team picked after the results proves nothing, so every decision is saved before the deadline.
Two tabs look the same (`docs/design.md`, "Pitch view"): you watch the model play its own team, then see what it suggests for yours.

**Depends on:** step 3d and 3d.1 (projections and draws), step 3e.1 (one model clock), step 6a (`src/fpl/optimizer/`, `app/pitch.py`), step 4 (results), step 4.5 (live points). Only their Outputs.
Not in this step: chips, several transfers and points hits (step 6b adds them to the model team too), overrides and the journal (6c).

## The three teams
| Team | Start | Each deadline |
|---|---|---|
| **Model team** (`model`) | A fresh £100m squad at its first deadline, picked on our projections | 6a's advice on our projections: best 11, bench order, captain, vice, and one move or hold |
| **No transfers** (`hold`) | The model team's first squad | Never transfers. Best 11 and captain each week on our projections. Shows what the moves earn |
| **FPL's numbers** (`fpl`) | A fresh £100m squad picked on FPL's `ep_next` | The same rules on FPL's `ep_next`. FPL publishes only next gameweek's number, so its horizon is 1 gameweek and its margin is the gain only (`fpl_min_gain`, start 1.0) |

All three follow FPL's rules: £100m, 15 players (2 GK, 5 DEF, 5 MID, 3 FWD), max 3 per club, one free transfer a gameweek (at most 5 saved), selling prices with the 50% sell-on fee,
the captain twice, the vice when the captain plays 0 minutes, and FPL's automatic substitutions.

## Four chunks

### 1. Decide and save (sphere 2: `src/fpl/optimizer/team.py`, new; called by the save job)
- Inside the save job, after the projections: the same model inputs and the same model clock (step 3e.1). No second model run.
- In each deadline window (the same 24-hour window and 3-hour refreshes as the projections), for each team: read its state, decide, write `data/model_team/<team>/gwNN.json`.
  A refresh overwrites it until the deadline. **Frozen after the deadline: never edit or regenerate.**
- The file: the 15 players with their buy prices, the best 11 and bench order, captain, vice, the move or "hold" (with gain and "better in N of 10"), bank, free transfers, the settings, `code_version`, `model_clock`, `saved_at`.
- **State** comes from the team's own file for the deadline before: squad, buy prices, bank, free transfers. Prices now come from the deadline copy.
- **First deadline:** a fresh squad. Pick it on the projections over the horizon (best 11 with the captain, bench at 0.1): start from a valid cheap squad, then repeat the best single swap until no swap gains.
  Reason: no new package on the jobs' path (R3). An exact solver is a later choice (tuning).
- **A missed deadline** (no file saved before it): the team keeps the last squad, best 11 and captain, and gains one free transfer, as in FPL when you do nothing. No decision is made after the deadline.

### 2. Score (sphere 3: `src/fpl/record/model_team.py`, new)
- For each team and each gameweek with a locked results file: points of the 11 (captain twice, vice if the captain played 0 minutes), FPL's automatic substitutions (bench order, keeper for keeper, a valid formation).
- Per gameweek and in total. The model team against the other two: "+12 points against no transfers since GW15".
- Written nowhere: computed from the saved decisions and the results, like the Track record.
- During a live gameweek: step 4.5's provisional points for each team (no automatic substitutions until the end).

### 3. Show (the dashboard: a tab "Model team")
- The same pitch (`app/pitch.py`): the model team's best 11 and bench for the next deadline, captain and vice, the move marked OUT, and under it "Move: X → Y, +2.4 points over 6 gameweeks, better in 8 of 10" or "Hold".
  Before the deadline it says "Plan for GW15, fixed at the deadline". After: "Played in GW15".
- Under the pitch: a table with one row per gameweek: points of the three teams, the model team's move, its captain. Totals on top.
- During a live gameweek: the three teams' points so far (step 4.5), marked provisional.
- Tab order: Projections | Your team | Model team | Track record.

### 4. Job and workflow
- `.github/workflows/projections.yml` pushes `data/model_team` too (through `push.sh`).
- The save job now reads `src/fpl/optimizer/` and `config/optimizer.json`: add both to the job-path list in `CLAUDE.md` ("Merge check") and tell the risk review (the register's job-path list).
- The dry run (`tests/test_dry_run.py`) names `data/model_team/`, and checks: a file per team in the window, refreshed in the last 3 hours, not changed after the deadline.
- The step 1 or step 3d check: each team has a file for each passed deadline since its start, or a "missed" line (INFO).

## Settings (`config/optimizer.json`)
- New: `fpl_min_gain` (1.0), `start_gameweek` (written by the first save: the first deadline after the merge).

## Done when
- [ ] Tests with a hand-made world: the first squad is valid (budget, positions, clubs); a move updates bank, buy prices and free transfers; selling prices use the fee; a missed deadline carries the team over with one more free transfer.
- [ ] Tests for the score: captain twice; the vice when the captain played 0 minutes; automatic substitutions in bench order with a valid formation, keeper for keeper.
- [ ] A test: the same data, commit and model clock give the same decision file (seeded).
- [ ] The dry run passes with `data/model_team/` named; a frozen file does not change after the deadline.
- [ ] The tab shows on a phone (390 px) without a sideways scroll: a screenshot in the pull request.
- [ ] The boundary test: `team.py` in sphere 2, `record/model_team.py` in sphere 3.
- [ ] All tests pass. `CLAUDE.md`, `docs/how-it-works.md`, `docs/design.md` and the status table are updated.
- [ ] After the merge (watch list): one real run by hand; the first deadline after it has a file for each team, saved before the deadline. After its gameweek is locked, the tab shows the three teams' points.

## Edge cases (read groups D, E and F of `docs/edge-cases.md`; add these)
- A player in a team leaves the league (FPL status `u`): he stays until sold, scores 0; the optimizer sells him first if a move passes.
- A blank or double gameweek: the best 11 counts matches as the projections do.
- The bank cannot afford any move: hold.
- The captain and the vice both play 0 minutes: no captain points that gameweek (FPL's rule).
- Two deadlines with no save in between: each missed deadline adds one free transfer, at most 5 saved.
