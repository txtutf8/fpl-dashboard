# Roadmap steps

Each step is a standalone package. You can build it, check it and revise it alone.

## Rules for every step
- **One step = one package.** Each step has its own code folder, its own test folder and its own check.
- **One step = one pull request.** A revision gets a version number, for example step 1.1.
- **Contracts.** A step uses only the **Outputs** of earlier steps, as its file describes them.
  It never uses their inner files or code. So you can rebuild a step and the other steps keep working.
- **Change of outputs.** If a step must change its Outputs, update its file first. Then check each later step that uses them.
- **Done means checked.** A step is done when every line in its "Done when" list is true and its check reports OK.
- **Automated writers only.** Only automated jobs write to `data/`. People and Code sessions never edit it.

## Status
| Step | Name | Status | Package | Check |
|---|---|---|---|---|
| 1 | [Data collector](step-1-collector.md) | Done (v1.3) | `src/fpl/collect/` | `python -m src.fpl.collect.check` |
| 1.4 | [Season folders](step-1.4-seasons.md) | Planned, before 1 Jul 2027 | `src/fpl/collect/`, `src/fpl/load/` | Step 1 and step 2 checks |
| 2 | [Data loader](step-2-loader.md) | Done | `src/fpl/load/` | `python -m src.fpl.load.check` |
| 2.1 | [Player codes](step-2.1-player-codes.md) | Done (30 Nov 2026). First daily file with codes: all 675 players | `src/fpl/collect/`, `src/fpl/load/` | Step 1 and step 2 checks |
| 2b | [Past seasons](step-2b-past-seasons.md) | Done (job ran 29 Nov 2026, all checks OK) | `src/fpl/past/` | `python -m src.fpl.past.check` |
| 3a | [Team strength](step-3a-teams.md) | Done | `src/fpl/model/teams/` | `python -m src.fpl.model.teams.check` |
| 3a.1 | [Clean sheets and season start](step-3a.1-teams.md) | Done (29 Nov 2026) | `src/fpl/model/teams/` | `python -m src.fpl.model.teams.check` |
| 3b | [Minutes](step-3b-minutes.md) | Done (30 Nov 2026). With codes: one accepted PROBLEM line (80–90% group), see the watch list | `src/fpl/model/minutes/` | `python -m src.fpl.model.minutes.check` |
| 3b.1 | [Players back from absence, and new signings](step-3b.1-returns.md) | Done (30 Nov 2026). With codes: the accepted 80–90% group (91%, limit 90%); test again after GW15 | `src/fpl/model/minutes/`, `src/fpl/model/rates/` | Step 3b and step 3c checks |
| 3b.2 | [Role at his own club, and one keeper per match](step-3b.2-club-and-keepers.md) | Done (30 Nov 2026). Arrizabalaga 75% → 11% (accepted). All clubs' keepers add up to 101% | `src/fpl/model/minutes/` | `python -m src.fpl.model.minutes.check` |
| 3c | [Player rates](step-3c-rates.md) | Done (29 Nov 2026) | `src/fpl/model/rates/` | `python -m src.fpl.model.rates.check` |
| 3d | [Points engine](step-3d-points.md) | Built (29 Nov 2026). The check reports "all checks OK". Done after the first saved projections (GW13) | `src/fpl/model/points/`, `config/variants.json` | `python -m src.fpl.model.points.check` |
| 4 | [Track record](step-4-record.md) | Built (29 Nov 2026). The check reports "all checks OK" on the back-test. Done after the first live gameweek (GW13 results) | `src/fpl/record/` | `python -m src.fpl.record.check` |
| 4.1 | [Why we missed by part, and accepted check lines](step-4-record.md) | Done (30 Nov 2026). "Other" 0% (was 52%). Three changes to the plan accepted 30 Nov 2026. Accepted lines: `config/accepted.json` | `src/fpl/record/`, `src/fpl/accepted.py`, `config/accepted.json`, the checks | Step 4 and step 3b checks |
| 3d.1 | [A range and a confidence label for every projection](step-3d.1-ranges.md) | Built (30 Nov 2026). Rotation forwards' range line accepted until GW20 (87.6%, floor 88.1%; the engine projects them 9% too low). Done after the first saved file with ranges | `src/fpl/model/points/`, `src/fpl/model/minutes/` (3 label columns) | `python -m src.fpl.model.points.check` |
| 3e | [The spheres in code](step-3e-spheres.md): a boundary test, the code version in every saved meta, and a rebuild for a missing live save | Built (30 Nov 2026). Dry run passed (scratch copy, clock 1 Dec 17:00 and 18:00 UTC). Compare on a scratch save: largest xpts gap 0.00000028, ranges equal. First real file (GW13, 1 Dec 2026): xpts OK, ranges differ; cause fixed by 3e.1. Done after compare passes on GW14's file, the first with a model clock (watch list). One change to accept: compare mode replays with no `as_of` | `src/fpl/model/points/`, `src/fpl/collect/`, `src/fpl/record/`, `.github/workflows/rebuild.yml` | `python -m src.fpl.model.points.rebuild --mode compare` |
| 3e.1 | [One model clock per save](step-3e.1-model-clock.md): recorded in the meta file; compare mode uses it, so the ranges replay too | Built (1 Dec 2026). Found by the first real compare (GW13: xpts gap 0.00000033, ranges differ). Scratch save (GW14, written 45 s after its model clock): compare OK, every gap 0. GW13's file: xpts OK, ranges INFO, exit 0. Job path: the dry run passes. Done after compare passes on GW14's file (watch list). Five changes to accept | `src/fpl/model/`, `src/fpl/model/points/save.py`, `src/fpl/model/points/rebuild.py` | `python -m src.fpl.model.points.rebuild --mode compare` |
| 5b | [Safety for the save job](step-5b-save-safety.md): no save after a failed "Collect data", a sanity rule before a refresh, `queue: max`, a field check in step 1 (risks R2, R14) | Built (30 Nov 2026). Dry run passed (copy of `data/`, clock 1 Dec 16:00 and 17:00 UTC; a refresh from 21.5-hour-old data kept the file). Gate proved on GitHub (run 46485631833). Done after the first save run on `main` reads the gate (watch list). Three changes to accept | `src/fpl/sanity.py`, `src/fpl/model/points/`, `src/fpl/collect/check.py`, `.github/workflows/` | Step 1 check; `python -m pytest -q tests/test_sanity.py tests/model/points/test_points_gate.py` |
| 5c | [The dry run in the tests](step-5c-dry-run-tests.md): the collector and the save job on a copy of the real data, inside the next deadline's window, in every test run | Built (30 Nov 2026). Real data, GW13: pass in 23 s on GitHub (#39, run 46500839134; first save, refresh, guard; no network). Two break tests pass. Every "Done when" line is met. Merge check: the tests pass. Three changes to accept | `tests/test_dry_run.py`; `CLAUDE.md` and the pull request template (the rule) | `python -m pytest -q -s tests/test_dry_run.py` |
| 1.7 | [Keep every deadline capture](step-1.7-capture-archive.md): every capture in its own folder, only a capture that passes the data check replaces the deadline copy, the collector's own run queue, push retries | Built (30 Nov 2026, #41). Dry run: two captures before GW13, both checked and kept. Scratch run with FPL's real answer: a bad capture kept out (PROBLEM), the next good one replaced the copy. Done after the first real run by hand on `main` (watch list). Five changes to accept | `src/fpl/collect/`, `.github/workflows/`, `.github/scripts/push.sh` | Step 1 check; the tests (dry run) |
| 5.1 | [Hide players FPL hides, and show ownership](step-5.1-players-tab.md) | Built (30 Nov 2026, #43). First build of "finished version first". Real data: the table holds 569 players, the switch shows the other 106. The spot check picks from 518. Every "Done when" line is met. Eight choices to accept | `app/` | The tests (`tests/app/test_app_players.py`) |
| 1.9 | [Price changes: save and score FPL's price forecast](step-1.9-price-changes.md) | Built (1 Dec 2026). Real answer of 30 Nov: 675 rows, 16 KB per hour; a full season at 24 files a day is about 114 MB (over the 100 MB limit: the chat decides). Dry run: an hour file at every collector clock. Collector change: one real run by hand after the merge. Done after the first night is scored (watch list). Nine changes to accept | `src/fpl/collect/`, `src/fpl/load/`, `src/fpl/record/`, `app/` | The tests (dry run); step 1 and step 4 checks |
| 1.8 | [Your team, read live from FPL](step-1.8-your-team.md) | Built (2 Dec 2026). A new tab "Your team": squad, selling prices, bank, free transfers, chips. The team ID is an app secret (`FPL_TEAM_ID`); nothing about your team goes in the repo or on the page. 71 tests with hand-made FPL answers. Dashboard only. Done after the check by hand against the FPL app (watch list). Twelve changes to accept | `src/fpl/team/`, `app/` | The tests (`tests/team/`, `tests/app/test_app_team.py`); by hand against the FPL app |
| 4.5 | [This gameweek so far](step-4.5-live-gameweek.md): a provisional score, read live from FPL, nothing saved | Planned (2 Dec 2026). Before 6a, live for GW14. Dashboard only; the bar uses only the locked gameweek file | `src/fpl/live/`, `src/fpl/record/live.py`, `app/` | The tests; by hand during GW14 |
| 6a | [This week: best 11, captain and one move, with a margin](step-6a-this-week.md) | Planned (2 Dec 2026). The first part of the optimizer. Start settings in `config/optimizer.json` (horizon 6, 7 of 10, 1.0 point), tuned later | `src/fpl/optimizer/`, `app/`, maybe `src/fpl/model/points/ranges.py` | The tests; by hand on your real team |
| 1.5 | [What top managers do](step-1.5-top-managers.md) | On hold (30 Nov 2026): find a cheaper way first, for example sites that already publish top-10k ownership or career ranks. Cost of waiting: each deadline's top-10k list is lost | `src/fpl/collect/`, `data/elite/` | Step 1 check |
| 1.6 | [Set-piece takers in the daily file](step-1.6-set-pieces.md) | Built (30 Nov 2026). Scratch run: 675 of 675 players match FPL. Done after the first real daily file with orders (watch list) | `src/fpl/collect/`, `src/fpl/load/` | Step 1 and step 2 checks |
| 4.4 | [Our own stats](step-4.4-own-stats.md) | Planned (30 Nov 2026). After 1.6: deserved points, defence factor per club, threat trend, with or without a teammate, early substitutions | `src/fpl/stats/` | `python -m src.fpl.stats.check` |
| 4.3 | [Residual check: which drivers explain the misses](../drivers.md) | Planned (30 Nov 2026). After 4.4: it tests 4.4's stats too. No new data source. Step file to write before the build | `src/fpl/record/` | `python -m src.fpl.record.check` |
| 4.2 | [The live scoreboard](step-4.2-scoreboard.md): ranges and confidence in the Track record, the error by outcome band (OpenFPL's groups; `docs/literature.md`, finding 12), and top-end pick quality (our top 20 and captain against FPL's and the real best; risk R5), with pass or fail against `config/bar.json` | Built (30 Nov 2026). The check reports "all checks OK". Merge after the GW13 deadline. Back-test (in-sample): our top 20 4.73 points per player (FPL 3.95, best 10.77); 5+ band: our error equals FPL's. Done after the GW13 results | `src/fpl/record/`, `app/` | `python -m src.fpl.record.check` |
| 5 | [Dashboard v1](step-5-dashboard.md) | Done (30 Nov 2026). Live at https://txtutf8-fpl.streamlit.app. Plan item 9 built 30 Nov 2026: data age in the header, the "Check the data" banner (R12), the spot check (R7) | `app/` | Open the app; see the step file. Warnings: `python -m pytest -q tests/app` |

## Real-world checks (watch list)
Some parts can only be tested when a real event happens. We do not wait for them. We build on, and check each event when it comes.
When an event has happened, run the check, tick the line, and write the result here.

| Event | When | What to check | Check |
|---|---|---|---|
| ✅ Past seasons saved | After step 2b is merged. Start the job by hand: Actions > Save past seasons > Run workflow. | `data/past/` has four seasons and two club lists. The run is green. | Step 2b check: "all checks OK". Then tick step 2b's "Done when" list. **Result 29 Nov: job green, 4 seasons + 2 club lists saved, all checks OK (27 OK, 9 INFO, 0 PROBLEM).** |
| First daily file with player codes | The first collector run after 03:00 UTC after step 2.1 is merged | The daily players file has a `code` column. The rows from before step 2.1 get codes from the player ID. Step 3b joins past seasons to this season. | Step 1 check: "Player codes" OK. Step 2 check: both "Player codes" lines OK. Then tick step 2.1's "Done when" list. Step 3b check: "all checks OK" (before the codes and step 3b.1: 2 calibration PROBLEM lines and the INFO line "Player codes"). Then tick step 3b's last "Done when" line. Step 3b.1 (scratch run with codes): one group may be just outside, "players given 80–90% for 0 minutes" at 90.5% (range to 90%); see step 3b.1's "Open point". Step 3c check: still "all checks OK"; the INFO line "Player codes" is gone, "New players" drops from 213 to about 83, and the xG error this season drops from 0.252 to about 0.243 (scratch run, 29 Nov). ✅ 30 Nov 2026: 675 players, all with a code; steps 1 and 2 checks OK. |
| First deadline snapshot | Before the GW13 deadline, Tue 1 Dec 2026 18:30 UTC | A copy exists, saved before the deadline. The last copy is from the last 3 hours, if GitHub ran then. All three files exist. | Step 1 check: "Deadline snapshots" lines are OK |
| Deadline rows in the players table | After the first snapshot | The players table has rows with source "deadline", with the snapshot's save time. | Step 2 check, and `load.players()` |
| GW12 results saved | When FPL marks GW12 as checked | `data/gameweeks/gw12.json.gz` exists. No gaps. | Step 1 check: "GW1 to GW12 saved, no gaps" |
| GW12 goals match | After GW12 is saved | Player goals + own goals = match goals for GW12. | Step 2 check: "Goals" line |
| ✅ Daily files on day 2 | 29 Nov 2026, after 03:00 UTC | Three daily files, each with a save time on its own day. No gap between days. | Step 1 check. **Result 29 Nov: all checks OK. 6 daily files, all save times on their own day.** |
| A double gameweek | The first gameweek where a club plays twice | `n_fixtures` = 2 for its players. Stats are summed. Step 3b gives one row per player for that gameweek, with chances for each match. | Step 2 check, and the rows for one player. Step 3b check: "Current table" OK |
| Team strength in a double gameweek | After the first double gameweek is saved | The club's two matches give one summed observation. No club-gameweek is left out. | Step 3a check: no INFO line "club-gameweeks are left out" |
| Clean sheets this season | After GW20, and after GW38 | Step 3a.1: past seasons fit plain Poisson. This season had 4.1 points more clean sheets than predicted (GW1 to GW11, within chance). | Step 3a check: the line "Clean sheets (2026-27)". INFO is normal. At both times, back-test k again with this season included, whatever the line shows: at GW38 the chance limit is about 4.7 points, so a steady 4.1-point gap never shows PROBLEM. |
| Start ratings for 2027/28 | After step 1.4, before the GW1 deadline of 2027/28 | The start ratings come from 2026/27. Step 1.4 must let step 3a.1 read 2026/27 from step 2. | Step 3a check: "Start ratings (2027-28): from 2026-27" is OK, not INFO |
| Team strength lead is clear | After GW20 | The model still beats the baseline. The INFO line "the lead is small" is gone for goals or clean sheets. If not: review the method. | Step 3a check |
| Season change | Before 1 Jul 2027 | Step 1.4 is merged. A test season change keeps 2026/27 files and saves 2027/28 GW1. | Step 1 and step 2 checks |
| Timed runs | Each week | GitHub starts the collector most hours. Count the runs on the Actions page. | Actions page |
| FPL's flags in step 3b | After GW13 is saved | Players flagged in the newest list before the GW13 deadline: those capped at 0% played 0 minutes. 75% players played in about 3 of 4 cases (few players: judge by eye). | `minutes.minute_probs(as_of=load.deadline(13))` against GW13 minutes. Later: step 4 shows it each gameweek. |
| New players in step 3b.1 | The January window, and GW1 of 2027/28 | A player with no match in the history starts from new players at his price band and position (past seasons). Example: a cheap new goalkeeper gets 4% to play, a new midfielder at £7m+ 64%. | Step 3b check: INFO line "New players". Compare new signings' minutes with the model in their first 3 matches. |
| New signings in step 3b.1 (rates) | The January window, and GW1 of 2027/28 | A player with no match starts from his position's average × his price band's factor. Example: a midfielder at £5.5–6.9m starts 13% above the midfield average. Forwards differ little by price. | Step 3c check: line "New signings (this season)". Compare new signings' xG with `xg_share` in their first 5 matches. |
| News return dates (step 3b.1) | After GW20, with the flag history | After the return date in FPL's news, a player counts as "back": the first match after the date counts as his 2nd match back. Saka (back 20 Dec): 83% to play in GW16. This may be too high if return dates slip. | Count flagged players with a date: how often did they play in the first match after it? Compare with `minute_probs`. If much lower, test a lower chance as a variant. |
| Finishing factor (step 3c) | After GW38 of 2026/27, and after each later season | Step 3c set the factor to 1.0: its gain was 1.1 to 1.3 standard errors, and it needs 2. | Step 3c check: the line "Finishing factor". OK = still within chance. INFO "more than chance" = test the factor as a variant. |
| Minutes calibration with player codes (step 3b.1) | The first daily file with codes (30 Nov 2026), and after GW15 | With codes, one group may be just outside its range: players given 80–90% for 0 minutes sat out 90.5% (limit 90%). This line was accepted on 29 Nov 2026, and only this line: these players earn almost no points. | `python -m src.fpl.model.minutes.check`. After GW15: if the group is still outside, test a fix. Any other PROBLEM line needs a fix. 30 Nov 2026: as expected, only this group: 91% (601 player-matches, limit 90%). Accepted. Test again after GW15. Step 4.1: the line is in `config/accepted.json` and shows as INFO until GW15's results are saved. Then it turns PROBLEM again by itself: re-test, then fix it or renew the entry. |
| Saka's return (step 3b and 3b.1) | His first 3 matches after 20 Dec 2026 | Step 3b gave him 31% to 34% to play in GW16 to GW20 (29 Nov, without codes). Step 3b.1: 83% (GW16) to 79% (GW20), 71% to 66% for 60+. Past seasons: after 8+ missed matches, 47% of regular starters play 60+ in the first match back. | His minutes against `minute_probs` at each deadline. Write the result here. |
| Minutes formula with 2026/27 | After GW38 of 2026/27, and after step 1.4 | Fit the formula again with 2026/27 included. New weights are a new variant. | Step 3b check: INFO line "Formula: fitted on ..., but the saved past seasons are now ...". Then run the tune script. |
| The save gate on `main` (step 5b) | The first save run after step 5b is merged | The run's summary starts with "Gate: The collector's \"Collect data\" step passed". No red gate step (the permission `actions: read` works). | Actions › Save projections: open the run. Then tick the last line of step 5b's "Done when". |
| Real run after a collector or workflow merge (step 5c) | After each merge that touches `src/fpl/collect/` or `.github/workflows/` | The chat starts Actions › Collect FPL data, then Save projections, and watches both. The dry run cannot test FPL's live answer, the triggers or the push. | Both runs green. A red run: revert the merge or push a fix. Write the date here. |
| Dry run in a double gameweek (step 5c) | The first pull request when the next deadline's gameweek is a double | The report's part 4 line says "contract OK". The double's players have two rows for that gameweek. | `python -m pytest -q -s tests/test_dry_run.py` |
| A failed "Collect data" (step 5b) | The first collector run whose "Collect data" step fails (FPL down, a bug) | The save run after it saves nothing: "did not pass (failure). Nothing is saved". | Actions › Save projections. Write the date here (risk R2). |
| First saved projections | Before the first deadline after step 3d is merged (GW13: Tue 1 Dec 2026, 18:30 UTC, if merged by then) | The "Save projections" Action runs after each collector run. In the last 24 hours before the deadline it saves `data/projections/main/gwNN.csv.gz` and `gwNN.meta.json`, and refreshes them in the last 3 hours. Nothing changes after the deadline. | Step 3d check: "Saved projections" OK (not INFO). Then tick the 4th line of step 3d's "Done when". If the Action did not run: Actions > Save projections > Run workflow, before the deadline. |
| Our projections against FPL's `ep_next` | After GW13 is saved (about 5 Dec 2026), then each gameweek | The first true test against FPL: its `ep_next` saved before the deadline. Past seasons (FPL's number saved for the previous gameweek): ours 0.985 average error, FPL 1.133. | Step 3d check: the line "Back-test against FPL's projection (this season ...)" replaces the INFO line. Write the result here. Step 4 check: the live record's "Average error: ... FPL's error: ..." line, and pick quality against FPL's top 5. |
| FPL's scoring rules in the deadline copy | After the first deadline copy (GW13) | The full FPL data holds FPL's own scoring settings. Step 3d compares them with its rules. | Step 3d check: "Scoring rules: the same as FPL's own settings" OK (not INFO). Each summer before GW1: the same line (edge case E1). |
| Double gameweek in step 3d | The first double gameweek | Two rows per player, one per match, each with step 3b's chances. | Step 3d check: "Current table" counts the second matches. Check one player's rows. |
| First live record (step 4) | After GW13 is saved (about 5 Dec 2026) | The live tables fill for GW13: errors, summary, pick quality (with FPL's `ep_next`), misses, calibration, luck. The file was saved before the deadline. | Step 4 check: "Live record: 1 saved files with results" OK, and "Live record: every table fills" OK. Write the average error and FPL's error here. Then tick the open line of step 4's "Done when" (every table fills for each gameweek with saved projections and results). |
| Live against back-test (step 4) | After GW14 is saved (about 2,000 shared rows), then each gameweek | The saved projections and step 3d's back-test give about the same error for the same gameweeks. | Step 4 check: "Live against back-test" turns from INFO to OK. PROBLEM = the live path and the back-test path differ by more than 0.10 points: compare their inputs. |
| Double gameweek in step 4 | The first double gameweek | One row per player with the summed points; no minute buckets; the chance to play of the first match. | Step 4 check: no PROBLEM. Check one player's row in `errors`. |
| Dashboard on the web (step 5) | After step 5 is merged: the app is created by hand on Streamlit Community Cloud (step 5 file, "Hosting") | The app opens on a phone. Both tabs show real data. A tap on a player opens the panel. The back-test fills within about 1 minute. | Open the app link on a phone. Then tick the last open line of step 5's "Done when". ✅ 30 Nov 2026: deployed and opened on a phone. |
| Form factor (step 5) | After the GW13 deadline (the first saved file is older than the next gameweek) | The panel's form factor shows a number "since GW13", not "–". From GW17 it compares with the file 4 deadlines back. | Open the panel for a regular starter. A value far from 1 needs a reason (a big change in his xG share or his team's rating). |
| Model comparison card (step 5) | When `config/variants.json` gets a second active variant | The card shows at the top of Track record, one row per variant. "Better than main" counts gameweeks by the typical error. | Compare the card with step 4's check output for the same season. |
| Keepers after GW13 (step 3b.2) | After GW13 is saved, then each gameweek | Each team's keepers add up to 101.5%. Arsenal on 30 Nov 2026: Raya 86%, Arrizabalaga 11%, Meslier 4%. | Who played in goal for each team, against `minute_probs` before the deadline. Also: do fit first-choice keepers play more often than their chance (Raya 86%)? If yes, test a higher chance for fit keepers as a variant. |
| A keeper change (step 3b.2) | The first time a first-choice keeper is flagged out | The flagged keeper stays first (his own chance before the flag) and keeps his capped chance. The backups share the rest, in proportion to their own chances (edge case A15). | `minute_probs` for that team: the backups add up to about 101.5% minus the flagged keeper's cap. Then: who played? |
| A new keeper signing (step 3b.2) | The January window, and GW1 of 2027/28 | The old No. 1 keeps his own chance first. A new No. 1 gets only the rest. Past seasons: new keepers' error is 11% higher with the rule (next gameweek). | The new keeper's first 3 matches against `minute_probs`. If he starts, test "all keepers scaled together" as a variant (better on average in past seasons). |
| First saved file with ranges (step 3d.1) | The first job run in a deadline window after step 3d.1 is merged (GW13's last 3 hours, or GW14) | The file has the 7 new columns. Its meta file has "ranges" and "confidence". GW13 files saved before the merge have no ranges: they stay as they are. | Step 3d check: "Saved projections" OK, and the INFO line "without ranges" names only the older files. Then tick the 5th line of step 3d.1's "Done when". |
| Ranges on live data (step 3d.1, then 4.2) | After the first gameweek with a saved file with ranges, then each gameweek | The share of real points inside p10–p90 is near the file's own share (about 93%). Low has more error than high at the same projections. | Step 4 check: the line "Ranges (live)" (step 4.2). OK or INFO; PROBLEM names the group outside its range. The Scoreboard card shows the share per gameweek. |
| First live scoreboard (step 4.2) | After GW13's results are saved (about 3–5 Dec 2026) | The Scoreboard card shows GW13: our top 20 and captain against FPL's and the real best, the typical error by real points, the range share. | Step 4 check: "Scoreboard (live)" and "Top end (live)" OK. Write our top 20, FPL's and the best here. Then tick the last line of step 4.2's "Done when". |
| The bar (step 4.2) | When the chat writes `config/bar.json` (before the GW13 results), then each gameweek to GW18 | The check prints PASS or FAIL per gameweek, and the total (pass, fail or open). | Step 4 check: the INFO lines "Bar, GW13 ...". A PROBLEM "Bar (config/bar.json)" means the file is broken: see the format in step 4.2's file. |
| Rotation forwards' range (step 3d.1) | After GW20's results are saved | The accepted line turns PROBLEM again by itself. Real points of rotation forwards (FWD, medium) fall inside the range in 87.6% of back-test rows (floor 88.1%), because the engine projects them 9% too low. | `python -m src.fpl.model.points.check`. Re-test with GW13–GW20 included. If still outside: fix the mean as a challenger variant (with the top-end challenger), or renew the entry. |
| First daily file with set-piece orders (step 1.6) | The first collector run after 03:00 UTC after step 1.6 is merged | The daily players file has the three order columns after `code`. Each club has one first-choice taker for each kind (scratch run, 30 Nov 2026: all 20 clubs). The older daily files stay without orders. | Step 1 check: "Set-piece orders" OK, and INFO for the older files. Step 2 check: "Set-piece orders" OK. Then tick the last line of step 1.6's "Done when". |
| A set-piece taker changes (step 1.6) | The first time FPL changes a club's first-choice taker | The daily file of that day shows the new order 1. The rows of the day before keep the old one. | `load.players()`: the player's `penalties_order` (or another order) by `date`. Write the date and the player here: step 4.3 needs real changes. |
| A match moves after a deadline (step 4) | The first postponed match after a saved file | The record leaves out those players for that gameweek (edge case D2). | Step 4 check: INFO "player-gameweeks are left out", with the count. |
| Stale-data warning (plan item 9, R12) | The GW13 window (30 Nov 18:30 to 1 Dec 18:30 UTC), then each deadline | Until the first save in the window, the banner names the missing deadline copy and projection file. After the save it goes. From 2 hours before the deadline it warns only if a file was not refreshed. After the deadline: no line for GW13 if its file exists. | Open the app at each manual run (plan item 2). Write here whether the banner matched the files in `data/`. Then R12's evidence is complete. |
| First saved files with a code version (step 3e) | The first collector and save runs after step 3e is merged | `data/deadlines/gwNN/meta.json` and `data/projections/main/gwNN.meta.json` hold `code_version`, a 40-character commit on `main`. | Open both meta files. Then run Actions › Rebuild projections with mode compare: OK, largest xpts gap at most 0.000001, ranges equal. Tick step 3e's compare line. **GW13 (1 Dec 2026, run 46719422436):** `code_version` in both metas. Compare: xpts gap 0.00000033 (OK), ranges differ (`xpts_sd` up to 0.44). Cause: no model clock in the meta. Fixed by step 3e.1; the next line takes over. |
| First saved file with a model clock (step 3e.1) | The first save after step 3e.1 is merged (GW14's window opens Fri 4 Dec 2026, 11:00 UTC), then the GW14 deadline (Sat 5 Dec, 11:00 UTC) | `data/projections/main/gw14.meta.json` holds `model_clock`, a whole second at or before `saved_at`. After the deadline: compare passes on every column, with no INFO line. | Open the meta. After the deadline: Actions › Rebuild projections, mode compare, gameweek 14: "OK: … model clock … every column matches". Then tick the last line of step 3e.1's "Done when" and step 3e's compare line: step 3e is done. A PROBLEM: look for a clock read outside `src/fpl/model/clock.py`, or a new random part. |
| A deadline with no saved file (step 3e) | The first passed deadline without `data/projections/main/gwNN.csv.gz` | The dashboard banner names the gameweek and says "run Actions › Rebuild projections". | Run Actions › Rebuild projections (mode fill). The step 4 check shows INFO "rebuilt files stand in for a missing save"; the Scoreboard shows "rebuilt, data N h old". If the rebuild fails: PROBLEM, and the gameweek counts as a fail once its results are saved. |
| Players FPL hides (step 5.1) | The January 2027 transfer window, and the first loan that ends early | The table hides every player FPL's app does not list, and a player back from a loan shows again. | Count the players with `can_select` false in the newest deadline copy: the switch's number must equal it. A difference means FPL hides players for another reason than status `u`. |
| First price files (step 1.9) | The real run by hand after step 1.9 is merged, then each hour | `data/prices/YYYY-MM-DD/HH.csv.gz` exists for the hour, with one row per player (675 on 30 Nov 2026). A second run in the same hour adds no file. | Step 1 check: "Price forecast: ... every field has values" OK. Then tick step 1.9's "Done when" line 7. |
| First night scored (step 1.9) | The first morning after the merge, after 03:00 UK time | The step 4 check: INFO "1 night scored". The Track record card shows the night. | Write here: the hour in which the new prices first showed ("first showed in the HH:00 UTC file"). If it is 00:00 UTC, the 3-hour rule can be shorter. Then tick step 1.9's last "Done when" line. |
| Four weeks of nights (step 1.9) | About 29 Dec 2026 | The share of FPL's forecast changes that happened, and the share of real changes it forecast, in total and per likelihood. | Step 4 check (INFO lines and the likelihood table). The chat decides: FPL's forecast, or our own rule. Also `du -sh data/prices`: about 12 MB a month at 24 files a day. |
| Price changes in summer time (step 1.9) | The first night after 28 Mar 2027 | FPL's `price_change_deadlines` in the deadline copy are 23:00 UTC (00:00 UK time). The score's midnight is 23:00 UTC. | Open the newest deadline copy's `game_config.settings`. If FPL keeps 00:00 UTC, change `load.next_price_change` (edge case E9). |
| Your team against the FPL app (step 1.8) | After the merge, once the ID is in the app's secrets (step file, "How you add your team ID"). Again after your next Wildcard or Free Hit | The tab "Your team" matches the FPL app: the 15 players and the bench order, captain, bank, free transfers, every selling price (FPL's Transfers page), chips used and left. Then: make a transfer in the FPL app; does the tab show it before the next deadline? | Write here: what matched, and each difference with its player or gameweek. Free transfers after a Wildcard or Free Hit: kept with no new one (change 2)? Then tick the last line of step 1.8's "Done when". |
| Spot check (R7) | Each gameweek, after the results are saved (first: GW13, about 3 Dec 2026) | The 3 players in the Track record's "Spot check" match the FPL site: price, flag, next opponent, last gameweek's points. A difference that the note's save time does not explain is a data fault. | About 2 minutes. Write the date, the 3 players and the result here. |

## How the steps connect
```mermaid
flowchart TD
    S1[1 Data collector] --> S2[2 Data loader]
    P[2b Past seasons] --> S3a
    P --> S3b
    P --> S3c
    S2 --> S3a[3a Team strength]
    S2 --> S3b[3b Minutes]
    S3b --> S3b1[3b.1 Returns and new signings]
    S2 --> S3c[3c Player rates]
    S3a --> S3d[3d Points engine]
    S3b1 --> S3d
    S3c --> S3d
    S3d --> S4[4 Track record]
    S2 --> S4
    S4 --> S42[4.2 Live scoreboard]
    S42 --> S5
    S3d --> S5[5 Dashboard v1]
    S4 --> S5
```

Steps 3a, 3b and 3c do not depend on each other. You can build them in any order.

## Rules for the live test (decided 30 Nov 2026, before the GW13 results)
Risks R4, R5, R6 and R8 (`docs/risks.md`). The bar is in `config/bar.json`; step 4.2 tests it.
- **The bar (R4, R5), main, GW13 to GW18.** A gameweek passes when main's typical error is lower than FPL's projection's and lower than the season-average rule's,
  and main's top 20 scores at least as many real points as FPL's top 20. Main passes the bar with 4 of the 6 gameweeks, and with a captain total over the 6
  gameweeks at least equal to FPL's (checked by hand from the scoreboard; step 4.2 tests only per-gameweek rules).
  On a fail: no new model features, main stays, and step 4.3 finds the cause first.
- **Accepted check lines (R6).** At most 3 open at a time. A line is renewed once at most. Never accept a failure that changes the top 20 or the captain,
  unless a challenger that fixes it runs live. The rotation forwards line (until GW20) affects picks: its challenger starts before GW20.
- **Scope (R8).** No change to main before GW18. Every model idea runs as a challenger: max 3, back-test first, then 6 live gameweeks.
  Analysis steps (4.3, 4.4) do not change main. Steps that save data that would be lost can be built any time (merge check: `CLAUDE.md`).

**Build order:** see `docs/plan.md` (30 Nov 2026). It puts the build steps and the risk items (`docs/risks.md`) in one order. Next: the save-job safety (R2), then 4.4 and 4.3. Step 4.2 is built (30 Nov 2026).
The rule behind this order: design for being wrong (`docs/design.md`). Ranges come first, because every later part needs them and the saved deadline files are frozen.
Earlier order: 3b.2 (built; merge before the GW13 deadline, 1 Dec 2026 18:30 UTC) → 1.4 season folders (before 1 Jul 2027) → 6 optimizer.
Earlier order (done): ✅ 2b → ✅ 2.1 player codes → ✅ 3a.1 → ✅ 3b → ✅ 3c → ✅ 3b.1 → 3d (built) → 4 (built) → 5 (built) → 4.1 (built) "Why we missed" by part, accepted check lines.
Step 3b.1 comes before 3d: after 3d saves projections, a change to the minutes model must run as a variant for 6 gameweeks.
Step 2.1: the daily players file and step 2's `players` table get FPL's stable `player_code`, so this season joins to past seasons.
Days saved before 2.1 get the code from the player ID, because a player's ID does not change within a season.
Past seasons come first, because they give 3a.1, 3b and 3c data to learn from and whole seasons to test on.

## Testing a change: variants (decided 29 Nov 2026)
When the data shows a change we want to test, we test it as a **variant**: the same engine with one change.
1. **Write the idea as a variant.** One change only. Give it a name, for example `finishing-factor`.
2. **Back-test it** on past seasons and this season, with data from before each deadline only. If it is not better, drop it.
3. **Run it live** next to `main`. At each deadline, each variant saves its own frozen projections.
4. **Compare after 6 gameweeks live.** The Track record shows error, bias and calibration per variant, on the same players and gameweeks.
5. **Promote or drop.** A challenger replaces `main` only if it is clearly better live, not only in the back-test.
   "Better" means a lower typical error and at least equal pick quality, not a lower average error (30 Nov 2026).

Rules:
- Max 4 active variants: 1 `main` and 3 challengers. With many variants, one wins by luck.
- Never change a running variant. A change gets a new name, so each record stays clean.
- One change per variant, so we know what made the difference.
- All variants use the same frozen data at the same deadline.
- The active variants are listed in `config/variants.json` (built in step 3d). Each variant writes out all its settings.
- Version 1: a variant changes the engine's settings (step 3d). A variant that changes an input step (for example new minutes weights) needs a small change to the job first.
- Back-test a variant: `python -m src.fpl.model.points.tune` shows how to compare settings on past seasons and this season.

## Later steps (after version 1)
Build these only when the Track record shows that version 1 works.
Each one gets its own step file before work starts.

| Step | Name | What it adds | Uses |
|---|---|---|---|
| 6 | [Optimizer](step-6-optimizer.md) | Best 11, captain, transfers and chips within FPL rules. Design rules (30 Nov 2026): simulations, a margin on every move ("hold" below it), decide late, overrides, risk mode, decision journal, season replay as the back-test | 3d, 3d.1, 4 |
| 7 | Machine-learning minutes | A better method for step 3b. Same Outputs as 3b. | 2 |
| 8 | Market blend | Polymarket team markets for the next 1–2 gameweeks, blended into step 3a. Weights come from step 4. | 3a, 4 |
| 9 | Other competitions | All club matches, not only the league (29 Nov 2026: "the EPL is not in a vacuum"). Teams: European and cup xG in EPL terms (ClubElo). Players: cup and European minutes and xG give more data for fringe players' rates (3c); a cup start is a signal for the next league match (3b); midweek matches add rotation risk. Adjust for the opponent's strength and for weaker teammates. Source: FotMob (to check), with past seasons for the back-test. Test as a variant; keep only what lowers the error. See edge cases A16, A17, B7, C6. | 2 |
| 10 | Double and blank gameweeks | Predicts double and blank gameweeks from cup schedules | 2 |
| 11 | Dashboard v2 | The later tabs in `docs/design.md`: My team, Transfer plan, Chips & doubles, Other comps, Draft a team, Emergency fix. Follows "Design for being wrong" in `docs/design.md`: ranges, confidence labels, "better in N of 10", overrides, risk mode, decision journal, data age | 6, 9, 10 |
| 12 | Team news and predicted line-ups | Minutes and injuries cause about 30% of the error (step 4.1). Find a source of team news and predicted line-ups, check its terms of use, and test it as a minutes variant | 3b, 4 |

A later step stays only if step 4 shows that it reduces the error. If it does not help within 6 gameweeks, remove it.

## Template for a step file
- **Result:** one sentence.
- **Depends on:** earlier steps.
- **Inputs:** which Outputs of earlier steps it uses.
- **Outputs:** the contract. Tables, columns, files.
- **Package:** folders and files.
- **Done when:** a checklist. Each line is true or false.
- **How to check:** the check command, and what you see.
- **Out of scope:** what this step does not do.
- **How to revise:** what can change without an effect on other steps.
