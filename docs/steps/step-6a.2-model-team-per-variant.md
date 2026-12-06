# Step 6a.2: A model team for each challenger

**Result:** each active challenger variant gets its own model team. The same optimizer trades it on the challenger's own projections, saves it before each deadline, and scores it like main's. Record compares the teams on points won.

**Status:** Built (6 Dec 2026). On the hourly jobs' path (the save job and `src/fpl/optimizer/`): the dry run is its main test. No workflow file changed, so no real run by hand is due.
Done after the first real challenger's first file (watch list). How it works, the changes to accept and the tests: `docs/how-it-works.md`, "Step 6a.2".

**Depends on:** step 3d (the variants in `config/variants.json` and their projection files), step 3e.1 (one model clock), step 6a.1 (`src/fpl/optimizer/team.py`, the model team), steps 6b and 6b.1 (the plan and the chips), step 11a (the 10 runs), step 4 (results), step 4.6 (each team's bank on Record), step 11.1c (Record's Model team row). Only their Outputs.

**Decided 6 Dec 2026** (`docs/design.md`, "The finished version"): every model gets a trader. Next season the owner plays the model team, so the choice of model must rest on the points its team wins, not only on its projection error. A challenger with a lower error can still pick worse teams, and the reverse.

## Today
- `config/variants.json` has one active variant, `main`. The save job saves projections for every active variant, but it decides the model teams (`model`, `hold`, `fpl`) on main's inputs only.
- So this step is tested with hand-made worlds. Its first real file comes when the first challenger goes live (watch list).

## Rules
1. **Which variants.** Every active variant with `"role": "challenger"`. Main keeps its three teams and their folders, unchanged.
2. **Folder.** `data/model_team/model-<variant>/gwNN.json`, the variant's name as in `config/variants.json`. The same file format as main's model team, plus `"variant": "<name>"`.
3. **Start.** At the challenger's `start_gameweek` deadline. The team starts from main's model team's state at that deadline (squad, buy prices, bank, free transfers, chips left; after a Free Hit, the squad that returns), then decides on its own projections.
   Reason: one start for both, so the gap comes from the models' decisions, not from a different first squad. If main's model team has no state there: a fresh £100m squad on the challenger's numbers, as main's first squad.
4. **Each deadline.** The same optimizer and settings (`config/optimizer.json`), the same model clock as the save run, the same 24-hour window and 3-hour refreshes, frozen after the deadline. The draws use the variant's own engine settings.
   When the variant's projection refresh fails the sanity rule, its team keeps its file, as main's does (step 5b).
5. **A missed deadline.** As main's: the squad stays, one free transfer is added (5 at most). No decision after the deadline.
6. **The end.** When a variant stops being active (dropped or promoted), its team stops. Its files stay, frozen. When a challenger is promoted to main, main's three teams continue with their own state.
7. **No extra benchmark teams.** The no-transfers team and the FPL-numbers team stay main's. A challenger is compared with main's model team over the same gameweeks.

## Score and show
- `src.fpl.record.model_team` scores each challenger team as main's (FPL's automatic substitutions, captain or vice, chips, hits), from its start gameweek. Written nowhere.
- Record's Model team row: under main's teams, one line per challenger team: its points since its start, main's model team's points over the same gameweeks, the gap, and its bank (step 4.6). The open row shows them per gameweek.
- No new screen. Only Record's Model team row changes.
- The step 3d check: each challenger team has a file for each passed deadline since its start, or a "missed" line (INFO).

## Time
- Each challenger team adds about the time of main's model team to the save run. Measure it with one hand-made challenger in the dry run's world and write the numbers in the pull request.
- Limits: the save job's 15 minutes; the dry run's 120 seconds with the real config (one variant today). Estimate the time with 3 challengers, the most allowed. If 3 would pass 120 seconds in the dry run, say so in the pull request; do not cut the draws.

## Done when
- [x] Tests with a hand-made second variant: the challenger's team starts from main's model team's state at its start deadline; it decides on its own projections; it is refreshed in the window and frozen after the deadline; a missed deadline adds a free transfer; an inactive variant's team stops and keeps its files.
- [x] A test: a challenger that starts at a deadline after main's Free Hit starts from the squad that returns.
- [x] A test: with only `main` active (today's config), the save job writes the same files as before, byte for byte (`model`, `hold`, `fpl`). The report lines too (`tests/model/points/golden_main_teams/`, written by the code before this step).
- [x] The dry run passes with the real config. The pull request gives the save time with one hand-made challenger and the estimate for three.
  Measured (4 cores): the real config 35 s; 1 hand-made challenger 55 s; 3 hand-made challengers 99 s (measured, not estimated; limit 120 s). Each challenger's team: about 4 s per save run.
- [x] Record's Model team row shows a challenger team's line from a hand-made file. A test checks the numbers (98 against 97, gap +1).
- [x] `docs/how-it-works.md` has a "Step 6a.2" section; `CLAUDE.md` (the model team paragraph, the job path if it changes) and the status table are updated. All tests pass (`-n auto --dist loadfile`).

## How to check
- `python -m src.fpl.model.points.check`: the model team lines include each active challenger's team.
- `python -m pytest -q -s tests/test_dry_run.py`: the report lists the model team files.

## What can go wrong, and how it shows
- The save run becomes slow with several challengers: the dry run's time grows, and the job's log shows "decided in N s" per team.
- A challenger starts in a deadline window when main's model team has not decided yet: the start rule reads main's state at that deadline; a test covers it.
- A variant's name changes: never change a running variant (`CLAUDE.md`); a new name is a new team.

## Risks
- R2: the sanity hold applies per variant. A test covers it.
- R9: the save job runs longer, but only in deadline windows.
- R21: a challenger is compared with main's model team, not with the FPL-numbers team.
- Job path: say in the pull request that the change touches the save; the dry run is its main test.

## Edge cases (read group E of `docs/edge-cases.md`; add new ones)
- A challenger starts after main has played a chip in that set: it starts with the chips main has left.
- A challenger's projections must hold every player of main's team at the start. Today a variant changes only the engine's settings, so every variant uses the same player list (`docs/steps/README.md`, "Testing a change"). A test keeps this true.
- Two challengers start at the same deadline: both start from the same main state.
- Built 6 Dec 2026: E55 to E62 in group E (a chip main used, after main's Free Hit, main's decision at the same deadline, two challengers, the same player list, a fresh squad, a stopped variant, a missed start deadline).
