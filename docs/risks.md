Live risk register, updated daily by the Risk review. The repo copy (docs/risks.md) follows by pull request. If the two differ, the newer version wins.

# Risk register

- **Roles:** PM plans and sets scope and pass/fail bars. Coder builds in Code sessions and opens pull requests. Risk reviews and says no. If Risk blocks something, the PM decides. The decision goes here with its date.
- **Severity:** 🔴 high, 🟠 medium, 🟡 low. Severity = impact × likelihood.
- **Close an item:** put the evidence in the pull request's "Risks" section. Only the risk review closes an item. A closed item stays here, marked closed.
- Version 1.7, 5 Dec 2026. Last assessed: 5 Dec 2026, main at 8cc4a7d (pull requests #59 to #77). Version 1.6 reviewed 6e32b65.

## Deadline windows and the merge check
- **The data freeze:** each deadline's files are frozen at the deadline. The 24 hours before it are the window. The first safety copy is saved in the window. Runs in the last 3 hours refresh it.
- **The merge check (PM decision, 30 Nov 2026):** building never stops for a deadline. A change merges when its tests pass, at any time. The tests include a dry run of the collector and the save job on a copy of the real data, inside a deadline window.
- **One extra rule:** a change to the collector, the workflows or the push script gets one real run by hand right after the merge. Reason: the dry run starts no workflow, so it cannot test GitHub's triggers, the push or FPL's live answer.
- **The job path (from the repo's CLAUDE.md, 5 Dec 2026):** the collector, the loader, the model, the past-season loader, the accepted-lines helper, the code-version helper, the sanity rule, the optimizer (now with the chips, the fresh-squad search and the 10 runs), the variants, accepted and optimizer settings files, the requirements files, the workflows and the push script. A change to any of these touches the save.
- **Window merges this run (GW14 window, from Fri 4 Dec 11:00 UTC):** three merges touched the job path or a workflow. #65 (chips, 11:33 UTC) changed the save job, the loader, the optimizer and its settings file. #66 (the 10 runs, 13:09 UTC) changed the optimizer and the back-tests. #68 (15:01 UTC) changed only the test workflow's time limit. All three came after the first GW14 safety copy (11:07 UTC). No requirements or variant file changed. The rule allows these merges. The collector and the job workflows did not change, so no real run by hand was due. See R20.

| GW | Window starts (UTC) | Deadline (UTC) |
|---|---|---|
| 14 | Fri 4 Dec 11:00 (open) | Sat 5 Dec 11:00 |
| 15 | Fri 11 Dec 13:30 | Sat 12 Dec 13:30 |
| 16 | Fri 18 Dec 11:00 | Sat 19 Dec 11:00 |

Source: FPL's season file saved 4 Dec 2026, 06:21 UTC. FPL can move a deadline. Check it before each window.

## Summary
| ID | Risk | Sev | Owner | Due | Status |
|---|---|---|---|---|---|
| R1 | First live deadline run | 🟠 | PM, Coder | — | ✅ Closed 2 Dec 2026. GW13 saved 13 min before the deadline |
| R2 | The save job can freeze bad data | 🟠 | Coder | First failed collector run | Open. Half done |
| R3 | Package versions not pinned | 🟠 | Coder | — | ✅ Closed 30 Nov 2026 (#26) |
| R4 | The back-test is partly in-sample | 🔴 | PM, Coder | Label: any time | Open. One label open |
| R5 | The top end is not the deciding metric | 🔴 | PM, Coder | — | ✅ Closed 1 Dec 2026 |
| R6 | Accepted check lines pile up | 🟠 | PM | Now: 2 new PROBLEM lines | Open. 2 of 3 lines used, 2 new PROBLEM lines |
| R7 | All checks are self-graded | 🟠 | Project owner | Now: GW13 is scored | Open |
| R8 | Optimizer settings not dated before use | 🟠 | PM | — | ✅ Closed 3 Dec 2026 |
| R9 | Free only while the repo is public | 🟠 | PM | Before a visibility change | Open. Repo still public (5 Dec) |
| R10 | Paid data | 🟡 | PM | Before any spend | Open |
| R11 | In-game money rules (transfers and hits) | 🟡 | PM, Coder | — | ✅ Closed 4 Dec 2026 (#56). Chips move to R19 |
| R12 | Timed runs are skipped | 🟠 | PM, Owner | GW14 deadline | Open. Lowered from 🔴: 16 hourly runs in a row |
| R13 | Data terms of use | 🟡 | PM | Before a new source | Open |
| R14 | FPL blocks or changes its API | 🟠 | Coder, PM | — | ✅ Closed 1 Dec 2026 (#37). Block risk accepted |
| R15 | Job changes merged in the GW13 window, no real run since | 🟠 | PM, Coder | — | ✅ Closed 2 Dec 2026 |
| R16 | Price forecast data has holes and grows | 🟡 | PM, Coder | 29 Dec decision | Open. Holes stopped on 4 Dec |
| R17 | Changed save job has not saved for real yet | 🟡 | PM, Coder | — | ✅ Closed 5 Dec 2026. GW14 saved with a model clock, compare OK |
| R18 | Move advice is live before any test | 🟠 | PM | — | ✅ Closed 5 Dec 2026. Both lines shown, decisions recorded |
| R19 | Chip rules (step 6b.1) | 🟡 | PM, Coder | First chip, before GW19 | Open. Built and merged 4 Dec |
| R20 | Chip and 10-run code merged in the GW14 window | 🟡 | PM | GW14 deadline, today | Open. New 5 Dec 2026 |
| R21 | The FPL-numbers team may be a weak baseline | 🟡 | PM, Coder | Before the model team is judged | Open. New 5 Dec 2026 |
| R22 | Build pace outruns measurement | 🟠 | PM | Before step 11.1b | Open. New 5 Dec 2026 |

## Pipeline

### R1 🟠 First live deadline run — ✅ closed 2 Dec 2026
- **Evidence:** the GW13 deadline copy names the capture of 18:15 UTC. The main projection file for GW13 was saved 18:16:37 UTC, 13 minutes before the deadline. Three captures are kept.

### R2 🟠 The save job can freeze bad data
- **Built (#37, #54):** a gate that saves only when "Collect data" passed. A data check before a refresh. A queue for waiting runs. The model team waits when main's refresh fails the sanity rule.
- **Seen today (5 Dec):** a dry run at 09:00 UTC on a copy of today's data, with no new capture, refused the refresh. The data was 21.9 hours old, over the 6-hour limit. The saved file stayed, and all three model teams kept their decisions. So the age rule works on real data.
- **Still open:** no failed collector run has been seen on main. The GitHub API is blocked from this review, so I cannot see failed runs.
- **Done when:** one failed collector run on main starts no save.

### R3 🟠 Package versions not pinned — ✅ closed 30 Nov 2026
- **Evidence (#26):** the job files pin exact versions. A test keeps the rule.
- **Checked 5 Dec:** no requirements file changed.

### R12 🟠 Timed runs are skipped (lowered from 🔴 on 5 Dec 2026)
- **What:** GitHub drops timed runs under load, with no alert.
- **New evidence (5 Dec):** a price file exists for every hour from 4 Dec 11:00 to 5 Dec 02:00 UTC. That is 16 hours in a row. Before that, 4 Dec had files only at 01:00, 06:00 and 09:00 UTC. The collector workflow did not change, so GitHub's timer simply ran better.
- **Why lower:** with the timer running every hour, three runs fall in GW14's last 3 hours even without the owner's computer. The impact is the same (a missing file cannot be recovered). The likelihood is lower.
- **Unsure:** 16 quiet night hours prove little about a busy Saturday morning. The timer was much worse on 1 to 3 Dec.
- **Still true:** GW14's captures by the owner's computer run at 08:05, 10:00 and 10:45 UTC today.
- **Action:**
  1. Owner: keep the computer awake and online today until 11:00 UTC. Fallback: start the collector by hand on GitHub's Actions page before 10:45 UTC.
  2. PM: after the GW14 deadline, check that a capture in the last 3 hours saved both files.
  3. Coder: decide before GW16 on a trigger that needs neither the owner's computer nor GitHub's timer.
- **Done when:** the files are refreshed in the last 3 hours at two deadlines in a row (GW13 done, GW14 today). Then lower to 🟡.

### R14 🟠 FPL blocks or changes its API — ✅ closed 1 Dec 2026
- **Evidence (#37):** the step 1 check gives PROBLEM when a field the model uses is empty in every row, or the player count falls by more than 10%.
- **Left, accepted:** a block from GitHub's servers stops all data. The fallback is a run from another network.

### R15 🟠 Job changes merged in the GW13 window — ✅ closed 2 Dec 2026
- **Evidence:** real runs on main on 1 Dec pushed captures, and the save job followed each one.

### R16 🟡 Price forecast data has holes and grows
- **What:** step 1.9 saves FPL's price forecast once per hour, from GitHub's timer.
- **New (5 Dec):** no hole since 4 Dec 11:00 UTC. The step 4 check scores 3 nights (1 to 3 Dec). FPL's forecast named 39 of the 42 real changes. 39 of its 62 forecast changes happened.
- **Size:** the repo notes say 100 MB. The scheduled 29 Dec check says 150 MB. The two limits still differ.
- **Action:** PM: on 29 Dec, report how many nights were scored before deciding. Fix one size limit in writing.
- **Done when:** at least 20 nights are scored, or the PM decides with the count stated.

### R17 🟡 Changed save job has not saved for real yet — ✅ closed 5 Dec 2026
- **Evidence:** the GW14 main file was saved 4 Dec 11:07:13 UTC, before the deadline. Its meta has a model clock (11:07:02 UTC). Compare mode on 5 Dec rebuilt it exactly: every column matches. The three model team files for GW14 were saved 11:07:15 UTC.
- **Left:** the save job is still not on the one-real-run rule. The chip and 10-run code merged after this save. That moves to R20.

### R20 🟡 Chip and 10-run code merged in the GW14 window (new 5 Dec 2026)
- **What:** #65 (chips) and #66 (the 10 runs) changed the save job's model team part. They merged 26 minutes and 2 hours after the first GW14 save. So their first real run is the last-3-hours refresh today, 08:00 to 11:00 UTC. It is also the last save before the deadline.
- **What protects the save:** the projections are written first. A model team failure gives a PROBLEM line, not a crash. If the refresh fails, the 4 Dec files stay. All 1,639 tests pass.
- **My own dry run (5 Dec):** a copy of today's data, clock at 09:00 UTC, with a fresh capture. Main refreshed. All three model teams refreshed. It took 25 seconds. The job's limit is 15 minutes.
- **How likely:** low. The impact is low too: the model team files only.
- **Action:**
  1. PM: after the deadline, check that the GW14 model team files were refreshed in the last 3 hours and hold the chip and runs fields.
  2. PM: add the save job to the one-real-run rule. This was asked in version 1.6 (R17) and is not done.
- **Done when:** the GW14 refresh saved all three model team files with the new fields before the deadline.

## Model

### R4 🔴 The back-test is partly in-sample
- **What:** main's settings were chosen on the same back-test rows that score it.
- **Live check (5 Dec):** GW13 is the first clean test. Live error 0.97 against a back-test error of 1.06. One gameweek is not enough to say the in-sample worry was wrong.
- **Checked 5 Dec:** main's settings are unchanged. The variants and accepted files did not change. The new screens (Player, Week) label back-test numbers "in-sample".
- **Open:** the back-test view's key numbers still need the label (plan item 9). Step 11.1c replaces that view. Make sure the label goes with it.
- **Done when:** the last label is in.

### R5 🔴 The top end is not the deciding metric — ✅ closed 1 Dec 2026
- **Evidence:** the bar file has a top-20 rule against FPL. The Scoreboard shows our top 20 and captain against FPL's and the best.
- **Left:** the captain total is checked by hand after GW18.

### R6 🟠 Accepted check lines pile up
- **What:** 2 of the 3 allowed lines are used. The minutes line comes back after GW15's results. The rotation forwards' line runs to GW20.
- **New (5 Dec):** two new PROBLEM lines after GW13's results. The minutes check: players given 40 to 50% for 60 to 89 minutes got it 57% of the time (range 32 to 56%, 157 player-matches). The record check: live ranges for low-confidence defenders hold 81.7% of real points (expected 84 to 103%, 60 rows).
- **Why it matters:** both samples are small. But accepting both would make 4 lines, over the limit of 3.
- **Action:** PM: do not accept either line yet. Let both run to GW15's results, with the minutes line. Then decide all three together.

### R7 🟠 All checks are self-graded
- **What:** the same model writes the code, the tests, the checks and this review. "All checks OK" means the code agrees with itself.
- **Note (5 Dec):** 4 Dec added about 1,600 lines of job-path code and 118 tests. More tests by the same model do not lower this risk.
- **Now due:** GW13 is scored in the repo.
- **Action:** owner: compare 3 players' GW13 points on the live dashboard with the FPL site (about 2 minutes). Use the spot check. After GW14, check one model team's points by hand.

### R8 🟠 Optimizer settings not dated before use — ✅ closed 3 Dec 2026
- **Evidence:** the optimizer's settings file holds its start values, dated 2 Dec 2026, and says they are a guess.
- **Checked 5 Dec:** 6b.1 added the chip margins on 4 Dec, written down as a guess. They are first used at GW14's refresh, after that date. That keeps the rule.

### R18 🟠 Move advice is live before any test — ✅ closed 5 Dec 2026
- **Evidence:** the plan file records two PM decisions of 4 Dec 2026. 6b.1 does not wait for 2 scored gameweeks. The team ID waits for step 11d. Step 11d (#71) shows "Settings not yet tested." and "Moves made since the GWnn deadline are not counted." in every case with a squad. Tests hold both lines.
- **Note:** 6b itself never got its own dated decision. The 4 Dec decision covers its effect: no advice reached the real team without the two lines.
- **Left:** the settings are still untested. The model team is the test (R21).

### R19 🟡 Chip rules (step 6b.1)
- **What:** chips are now in the plan and the model team (#65). The first chip set ends at the GW19 deadline (FPL's data: Fri 1 Jan 2027, 18:30 UTC).
- **Done so far:** FPL's help text is quoted for each chip in the step file. The chip windows come from FPL's data. The save job stays well under its time limit (25 seconds in my dry run).
- **Note:** the step file says a Wildcard is valued on this week only. So it will usually wait until its set's last deadline. That is a weak model of a Wildcard. It matters for the model team's record, not for money.
- **Action:**
  1. PM: check the model team's first chip by hand against FPL's rules.
  2. PM: check the GW19 deadline again in the GW18 window.
- **Done when:** the first chip the model team plays is checked by hand.

### R21 🟡 The FPL-numbers team may be a weak baseline (new 5 Dec 2026)
- **What:** the model team is judged against a team built on FPL's own numbers. FPL's number covers one gameweek only. The FPL-numbers team's first squad (GW14) left £12.9m in the bank. Our model's team spent all but £0.0m.
- **Why:** a baseline that leaves money unused may score less for reasons that have nothing to do with FPL's projections. Then the model team's lead would flatter our model.
- **Unsure:** spare money can buy better players later, so this may even out. I have not tested it.
- **Action:** Coder: say in the step file whether leaving the money is intended. Show the bank of each team next to its points.
- **Done when:** the step file explains it, or the FPL-numbers team spends within £2m of the budget.

### R22 🟠 Build pace outruns measurement (new 5 Dec 2026)
- **What:** 18 pull requests merged between 4 Dec 07:47 and 5 Dec 01:48 UTC. The dashboard got a new look three days in a row: neon (3 Dec), Forecast (4 Dec, 6 steps built) and lean electric (5 Dec, 7 more steps planned). Step 11g will never be built.
- **Why:** the plan says "measure before you add". Step 4.4 (the statistics) is not started. R4's last label has waited since 30 Nov. Each step file lists "changes to accept" (for example 18 for 11c and 13 for 6b.1). I found no record of who accepted them. Fast building also puts job-path code into deadline windows (R20).
- **How bad:** no money and no data loss. The cost is review quality and work that is thrown away.
- **Action:** PM: before step 11.1b, record who accepts the "changes to accept" and where. Finish R4's label in 11.1c. Put step 4.4 before more screen work, or record why not, with the date.
- **Done when:** the PM has recorded both decisions.

## Money

### R9 🟠 Free only while the repo is public
- **What:** GitHub Actions on standard runners is free for public repos. A private repo on the free plan gets 2,000 minutes a month.
- **Load:** if GitHub ran every try, the jobs would use about 5,800 minutes a month. With the timer now running every hour, real use is closer to that figure.
- **Checked 5 Dec:** the repo is public. The clone worked with no credentials. No paid runner. No new paid source. The test workflow's limit went from 10 to 25 minutes (#68). That is free on a public repo. The next price check by web search is Monday 7 Dec.
- **Action:** do not make the repo private before the save job runs only in deadline windows. Check Streamlit Community Cloud's rules for private repos first.

### R10 🟡 Paid data
- **Rule:** no spend until the live record (6+ gameweeks) passes the bar. Then test a paid source as a challenger.
- **Checked 5 Dec:** no new data source with a cost. 1 of 6 gameweeks is scored.

### R11 🟡 In-game money rules (transfers and hits) — ✅ closed 4 Dec 2026
- **Evidence (#56, 3 Dec):** the plan uses FPL's free transfers (5 at most) and −4 hits. A plan with a hit must be better in 8 of 10 draws and gain 2.0 points after the hit.
- **Left:** chips are in R19.

## Legal

### R13 🟡 Data terms of use
- **What:** FPL data is saved and shown in a public repo and a public app. No new outside source was added on 4 or 5 Dec.
- **Checked 5 Dec:** the team ID is not in the repo. It now waits for step 11d, which is merged. So it may go into the app's secrets soon.
- **Note:** once the team ID is set, the public app shows the owner's squad and plan to anyone with the link. A mini-league rival could see the planned moves.
- **Action:** check the terms before you add a scraped source. Keep the project non-commercial.

## Live record
- **5 Dec (GW13, the first scored gameweek, 675 players):** our average error 0.97. FPL's 1.14. The season-average rule 1.17. The bar says GW13 passes.
- **Top end:** our top 20 averaged 4.45 real points, FPL's 3.30, the real best 9.80. Our top 5 did worse: 3.00 against FPL's 4.20. Our captain scored 16 (doubled), FPL's 20, the best 30.
- **Read with care:** one gameweek is mostly noise. Defenders are too low by 0.2 points on average.

## Sources
- GitHub Actions billing: https://docs.github.com/en/billing/concepts/product-billing/github-actions
- GitHub concurrency groups and queues: https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency (read 30 Nov 2026)
- GitHub timed runs can be dropped under load: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows (read 30 Nov 2026)
- Deadlines: FPL's season file in the repo, saved 4 Dec 2026.
- The capture schedule: the project's scheduled tasks, listed 4 Dec 2026.
- The rest: the repo at 8cc4a7d (git log, the step files, the plan, the config files, the data folders), the test run, the step checks, compare mode on GW14 and a dry run of the save job on a copy of the data, all on 5 Dec 2026.

## Log
- 28–30 Nov 2026 (versions 1.0 to 1.2): register created. Deadline freeze, later replaced by the merge check. R3 closed (#26). R12 raised to 🔴. R14 added. Rule 5 review: the PM accepted all four points (#35), built in #36.
- 1 Dec 2026 (version 1.3): reviewed #33 to #43. Tests: 825 pass. Closed R5 and R14. R1 lowered to 🟠. New R15. R8 kept open.
- 2 Dec 2026 (version 1.4): reviewed #44 and #45 and the GW13 deadline. Tests: 883 pass. Closed R1 and R15. R2 half done. R12: 1 of 2 deadlines proven. New R16.
- 3 Dec 2026 (version 1.5): reviewed #47 to #52 (steps 3e.1, 1.8, 4.5, 6a). Tests: 1,104 pass. Step checks: no PROBLEM lines. No window merges. Closed R8. New R17 and R18. R12: the GW14 and GW15 captures need the owner's computer on. Correction: version 1.4 said "unsure" about this; it is so. The repo copy is still at version 1.2.
- 4 Dec 2026 (version 1.6): reviewed #53 to #58 (steps 6a.1, 6b, 5.2). Tests: 1,521 pass. Step checks: no PROBLEM lines (the step 4.4 check does not exist yet; it is planned). No window merges. The workflow change in #54 had its real run. Closed R11 (hits need a clear win, #56). New R19 (chip rules). R18: 6b built with no recorded PM decision. R17: now also runs the optimizer; new timeout path. R12: the timer got worse (51 of 66 hours missing). Added the current job path to the register. The repo copy is still at version 1.2.
- 5 Dec 2026 (version 1.7): reviewed #59 to #77 (steps 6b.1, 4.5.1, 11a to 11f, the lean electric plan). Tests: 1,639 pass. Step checks: 2 new PROBLEM lines (minutes 40 to 50% group; live ranges, low-confidence defenders). Window merges: #65, #66 (job path) and #68 (test workflow), all allowed. Closed R17 (GW14 saved with a model clock; compare OK) and R18 (both lines shown; decisions recorded). R12 lowered to 🟠 (16 hourly runs in a row). New R20 (chip code's first real run is GW14's last save), R21 (FPL-numbers team leaves £12.9m) and R22 (build pace). First live line: GW13 passes the bar. The repo copy was at version 1.6 (#63, 4 Dec).
