# Step 6a.1: The model team (the model plays FPL)

**Result:** a virtual FPL team, run by the model and step 6a's optimizer, plays the season under FPL's rules. Its squad, move and captain are saved before each deadline and never changed.
It is scored on the real results, next to two teams to beat. Its own tab shows it on the same pitch as "Your team".

**Status:** Built (3 Dec 2026). On the hourly jobs' path (the save job and its workflow): the dry run is its main test, and one real run by hand follows the merge.
82 new tests, hand-made worlds only. Dry run: the three files saved, refreshed and frozen (the whole dry run 25 s). Scratch run on a copy of the real data: GW14's projections and three files in 12 s.
Done after the first deadline's files and the first scored gameweek (watch list). Eleven changes to accept (below).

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

## Changes to accept (3 Dec 2026)
1. **`start_gameweek` stays `null` in `config/optimizer.json`.** The step said the first save writes it. Each team's first file records it (`start_gameweek`) instead.
   Why: the save job pushes only `data/`. A job that writes `config/` would race with pull requests, and a config change would skip the review.
2. **The pitch shows the squad that plays, after the move.** The new player is marked IN (a blue tag). The sold player is gone, so no card is marked OUT.
   Why: the model team's move is made, not suggested. "Your team" keeps OUT, because there the move is only a suggestion.
3. **No price marks in the model team's tie-break: money only.** Why: the decision reads only the run's inputs, so the same data, commit and clock give the same file. A mark needs the hour's price file.
4. **A refresh waits when main's refresh fails step 5b's sanity rule.** The saved decisions stay. Why: the decision must stand on the same data as the saved projections.
5. **The no-transfers team with no file of its own takes the model team's first squad** (its first file, or its file of the same deadline). Deadlines since then count as missed.
6. **FPL's numbers: the gain is exact on `ep_next`, with no draws.** "Better in" stays empty. A move passes when it gains more than 0 and at least `fpl_min_gain`. Its tie-break is step 6a's money rule.
7. **The files store each squad player's name, position, club, prices, points, flag (status, chance) and whether he has a match.** Why: the tab and the score need no other file, also after FPL drops a player from its list.
8. **The model team runs after the projections, in the same run.** A failure is a PROBLEM line, so the run is red. The projections and the other teams are still saved and pushed.
9. **The hidden rule (status `u`) is repeated in `team.py`.** A test keeps it equal to `app/selectable.py`. Why: sphere 2 must not import the dashboard.
10. **A file counts only when it proves a save before its deadline** (`saved_at` before `deadline_time`, both in the file). Else the deadline counts as missed, and the step 3d check gives PROBLEM.
11. **Prices now come from the run's player list:** step 2's newest list, the deadline copy in the window (else the daily file). The file records which (`players_source`) and its time.
    The step said "from the deadline copy". Why: the projections of the same run use the same list.
- **A hidden player is sold first by the gain, with no extra rule.** He scores 0, so selling him gains at least as much as selling another bench player of his position.
  In a tie within 0.1 points, step 6a's rule gives the move that leaves more money. In the test world he goes first. (Not a change: how the edge case is met.)

## Done when
- [x] Tests with a hand-made world: the first squad is valid (budget, positions, clubs); a move updates bank, buy prices and free transfers; selling prices use the fee; a missed deadline carries the team over with one more free transfer.
- [x] Tests for the score: captain twice; the vice when the captain played 0 minutes; automatic substitutions in bench order with a valid formation, keeper for keeper.
- [x] A test: the same data, commit and model clock give the same decision file (seeded).
- [x] The dry run passes with `data/model_team/` named; a frozen file does not change after the deadline.
- [x] The tab shows on a phone (390 px) without a sideways scroll: a screenshot in the pull request (`docs/img/step-6a.1-model-team-390.png`).
- [x] The boundary test: `team.py` in sphere 2, `record/model_team.py` in sphere 3.
- [x] All tests pass. `CLAUDE.md`, `docs/how-it-works.md`, `docs/design.md` and the status table are updated.
- [ ] After the merge (watch list): one real run by hand; the first deadline after it has a file for each team, saved before the deadline. After its gameweek is locked, the tab shows the three teams' points.

## Edge cases (read groups D, E and F of `docs/edge-cases.md`; add these)
- A player in a team leaves the league (FPL status `u`): he stays until sold, scores 0; the optimizer sells him first if a move passes. E27: `test_a_player_fpl_hides_stays_scores_0_and_is_sold_first`.
- A blank or double gameweek: the best 11 counts matches as the projections do. D12: `test_a_blank_and_a_double_gameweek`.
- The bank cannot afford any move: hold. E28: `test_hold_when_the_bank_cannot_afford_any_move`.
- The captain and the vice both play 0 minutes: no captain points that gameweek (FPL's rule). E26: `test_no_one_counts_twice_when_the_captain_and_the_vice_played_0_minutes`.
- Two deadlines with no save in between: each missed deadline adds one free transfer, at most 5 saved. E29: `test_each_deadline_adds_one_free_transfer_up_to_5`.
- Found in the build: a file saved after its deadline (F37), a failed decision (F38), a refused refresh of main (F39), selling prices (E30).
