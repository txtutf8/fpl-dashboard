Live risk register, updated daily by the Risk review. The repo copy (docs/risks.md) follows by pull request. If the two differ, the newer version wins.

# Risk register

- **Roles:** PM plans and sets scope and pass/fail bars. Coder builds in Code sessions and opens pull requests. Risk reviews and says no. If Risk blocks something, the PM decides. The decision goes here with its date.
- **Severity:** 🔴 high, 🟠 medium, 🟡 low. Severity = impact × likelihood.
- **Close an item:** put the evidence in the pull request's "Risks" section. Only the risk review closes an item. A closed item stays here, marked closed.
- Version 1.6, 4 Dec 2026. Last assessed: 4 Dec 2026, main at 6e32b65 (pull requests #53 to #58). Version 1.5 reviewed b7ac96f.

## Deadline windows and the merge check
- **The data freeze:** each deadline's files are frozen at the deadline. The 24 hours before it are the window. The first safety copy is saved in the window. Runs in the last 3 hours refresh it.
- **The merge check (PM decision, 30 Nov 2026):** building never stops for a deadline. A change merges when its tests pass, at any time. The tests include a dry run of the collector and the save job on a copy of the real data, inside a deadline window.
- **One extra rule:** a change to the collector, the workflows or the push script gets one real run by hand right after the merge. Reason: the dry run starts no workflow, so it cannot test GitHub's triggers, the push or FPL's live answer.
- **The job path (from the repo's CLAUDE.md, 3 Dec 2026):** the collector, the loader, the model, the past-season loader, the accepted-lines helper, the code-version helper, the sanity rule, the optimizer (new with step 6a.1), the variants, accepted and optimizer settings files, the requirements files, the workflows and the push script. A change to any of these touches the save.
- **Window merges this run:** none. #53 to #58 merged between 3 Dec 14:26 and 21:54 UTC. The GW14 window opens 4 Dec 11:00 UTC. No requirements or variant file changed. One workflow file changed (#54, the save job's push now includes the model team folder). Its real run by hand was done and green (3 Dec, 14:27 UTC collector run).

| GW | Window starts (UTC) | Deadline (UTC) | Window starts (Oslo) | Deadline (Oslo) |
|---|---|---|---|---|
| 14 | Fri 4 Dec 11:00 | Sat 5 Dec 11:00 | Fri 4 Dec 12:00 | Sat 5 Dec 12:00 |
| 15 | Fri 11 Dec 13:30 | Sat 12 Dec 13:30 | Fri 11 Dec 14:30 | Sat 12 Dec 14:30 |
| 16 | Fri 18 Dec 11:00 | Sat 19 Dec 11:00 | Fri 18 Dec 12:00 | Sat 19 Dec 12:00 |

Source: FPL's season file saved 3 Dec 2026, 05:36 UTC. FPL can move a deadline. Check it before each window.

## Summary
| ID | Risk | Sev | Owner | Due | Status |
|---|---|---|---|---|---|
| R1 | First live deadline run | 🟠 | PM, Coder | — | ✅ Closed 2 Dec 2026. GW13 saved 13 min before the deadline |
| R2 | The save job can freeze bad data | 🟠 | Coder | First failed collector run | Open. Half done |
| R3 | Package versions not pinned | 🟠 | Coder | — | ✅ Closed 30 Nov 2026 (#26) |
| R4 | The back-test is partly in-sample | 🔴 | PM, Coder | Label: any time | Open. One label open |
| R5 | The top end is not the deciding metric | 🔴 | PM, Coder | — | ✅ Closed 1 Dec 2026 |
| R6 | Accepted check lines pile up | 🟠 | PM | Minutes line: after GW15 | Open. 2 of 3 lines used |
| R7 | All checks are self-graded | 🟠 | Project owner | After GW13 results (Fri 4 Dec) | Open |
| R8 | Optimizer settings not dated before use | 🟠 | PM | — | ✅ Closed 3 Dec 2026 |
| R9 | Free only while the repo is public | 🟠 | PM | Before a visibility change | Open. Repo still public (4 Dec) |
| R10 | Paid data | 🟡 | PM | Before any spend | Open |
| R11 | In-game money rules (transfers and hits) | 🟡 | PM, Coder | — | ✅ Closed 4 Dec 2026 (#56). Chips move to R19 |
| R12 | Timed runs are skipped | 🔴 | PM, Owner | GW14 deadline | Open. About 1 timed run in 4 or 5 hours |
| R13 | Data terms of use | 🟡 | PM | Before a new source | Open |
| R14 | FPL blocks or changes its API | 🟠 | Coder, PM | — | ✅ Closed 1 Dec 2026 (#37). Block risk accepted |
| R15 | Job changes merged in the GW13 window, no real run since | 🟠 | PM, Coder | — | ✅ Closed 2 Dec 2026 |
| R16 | Price forecast data has holes and grows | 🟡 | PM, Coder | 29 Dec decision | Open. 51 of 66 hours missing |
| R17 | Changed save job has not saved for real yet | 🟡 | PM, Coder | GW14 window, Fri 4 Dec | Open. Now also runs the optimizer |
| R18 | Move advice is live before any test | 🟠 | PM | Now: record the 6b decision | Open. 6b built with no recorded decision |
| R19 | Chip rules (step 6b.1) | 🟡 | PM, Coder | 6b.1 merge, before GW19 | Open. New 4 Dec 2026 |

## Pipeline

### R1 🟠 First live deadline run — ✅ closed 2 Dec 2026
- **Evidence:** the GW13 deadline copy names the capture of 18:15 UTC. The main projection file for GW13 was saved 18:16:37 UTC, 13 minutes before the deadline. Three captures are kept.
- **Checked 4 Dec:** the step 3d check still says the saved file was saved before its deadline.

### R2 🟠 The save job can freeze bad data
- **Built (#37, 30 Nov):** a gate that saves only when the collector's "Collect data" step passed. A data check before a refresh. A queue for waiting runs.
- **New (#54, 3 Dec):** the model team's refresh waits when main's refresh fails the sanity rule. So bad data cannot reach the model team's files either. The tests cover this.
- **Still open:** no failed collector run has been seen on main. The GitHub API is blocked from this review, so I cannot see failed runs. Only the tests show the gate blocks.
- **Done when:** one failed collector run on main starts no save.

### R3 🟠 Package versions not pinned — ✅ closed 30 Nov 2026
- **Evidence (#26):** the job files pin exact versions. A test keeps the rule.
- **Checked 4 Dec:** no requirements file changed.

### R12 🔴 Timed runs are skipped
- **What:** GitHub drops timed runs under load, with no alert.
- **New evidence (4 Dec):** the step 1 check finds 51 of 66 hours with no price file (1 Dec 08:00 to 4 Dec 01:00 UTC). On 3 Dec only 4 of 24 hours have a file, and one of those was a run by hand. So GitHub's timer ran about once every 5 to 6 hours. That is worse than the 1 in 4 of 3 Dec.
- **Still true:** all six GW14 and GW15 captures run only on the owner's computer. So do today's GW13 results check (09:30 UTC) and the first model team check (12:30 UTC). GW14's captures are Sat 5 Dec at 08:05, 10:00 and 10:45 UTC.
- **Why still high:** the last-3-hours refresh depends on the captures. With the timer this sparse, GitHub alone may make no run in the last 3 hours. If the computer sleeps, GW14 keeps only an older safety copy. A missing file cannot be recovered.
- **Action:**
  1. Owner: keep the computer awake, online and with the Claude app open on Sat 5 Dec, 09:00 to 12:00 Oslo. As a fallback, start the collector by hand from GitHub's Actions page between 09:00 and 11:45 Oslo.
  2. PM: after the GW14 deadline, check that a capture in the last 3 hours saved both files.
  3. Coder: consider a trigger that needs neither the owner's computer nor GitHub's timer. Decide before GW16.
- **Done when:** the routine refreshes the files in the last 3 hours at two deadlines in a row (GW13 done, GW14 next). Then lower to 🟡.

### R14 🟠 FPL blocks or changes its API — ✅ closed 1 Dec 2026
- **Evidence (#37):** the step 1 check gives PROBLEM when a field the model uses is empty in every row, or the player count falls by more than 10%.
- **Left, accepted:** a block from GitHub's servers stops all data. The fallback is a run from another network.

### R15 🟠 Job changes merged in the GW13 window — ✅ closed 2 Dec 2026
- **Evidence:** real runs on main on 1 Dec pushed captures, and the save job followed each one.

### R16 🟡 Price forecast data has holes and grows
- **What:** step 1.9 saves FPL's price forecast once per hour, from GitHub's timer. The step 1 check finds 15 hour files in 66 hours.
- **Why:** the 29 Dec decision (FPL's forecast or our own rule) may rest on few scored nights. Nights at midnight UTC are often caught (2, 3 and 4 Dec each have a file at 00:00 or 01:00 UTC), so the score may still be usable.
- **Size:** not urgent. The repo notes say 100 MB. The scheduled 29 Dec check says 150 MB. The two limits still differ.
- **Action:** PM: on 29 Dec, report how many nights were scored before deciding. Fix one size limit in writing.
- **Done when:** at least 20 nights are scored, or the PM decides with the count stated.

### R17 🟡 Changed save job has not saved for real yet
- **What:** #47 (3 Dec) gave the save job one fixed model clock. #54 and #56 (3 Dec) added the model team: in the window, the save job now also runs the optimizer for three virtual teams and saves their decisions. No window has opened since #47. The first real save with all of this is in the GW14 window, from Fri 4 Dec 11:00 UTC.
- **What protects the save:** the projections are written first. The model team runs last, and a failure there gives a PROBLEM line, not a crash. The push step still runs after a red save step. A real run by hand after #54 was green (outside a window). The dry run in the tests saves, refreshes and freezes all files.
- **New failure path (4 Dec):** the push step is skipped if the job is cancelled. A timeout cancels it. The job has 15 minutes. The dry run takes 63 to 68 seconds, so this is unlikely. But if the optimizer ever hangs, the projections written in that run are not pushed. That matters only in the last run before the deadline.
- **How likely:** low. All 1,521 tests pass. Main's settings did not change.
- **Action:**
  1. PM: after the first save in the GW14 window, check that the GW14 meta has a model clock and the three model team files exist. Tasks at 12:30 UTC on 4 Dec and 11:20 UTC on 5 Dec check this.
  2. PM: add the save job to the one-real-run rule. It now carries more code than the collector change rule assumed.
- **Done when:** the GW14 file is saved before the deadline with a model clock, compare mode passes on it, and the three model team files were saved before the deadline.

## Model

### R4 🔴 The back-test is partly in-sample
- **What:** main's settings were chosen on the same back-test rows that score it.
- **Why:** the headline lead over FPL is too good. Back-test error 0.986 against FPL's 1.133. Expect a higher live error. The live record from GW13 is the only clean test.
- **Checked 4 Dec:** main's settings are unchanged. The variants and accepted files did not change. The optimizer's new settings (6a.1, 6b) are dated 3 Dec, before any live result, and are marked as a guess.
- **Open:** the back-test view's key numbers still need the in-sample label (plan item 9). The Scoreboard has it.
- **Done when:** the last label is in.

### R5 🔴 The top end is not the deciding metric — ✅ closed 1 Dec 2026
- **Evidence:** the bar file has a top-20 rule against FPL. The Scoreboard shows our top 20 and captain against FPL's and the best.
- **Left:** the captain total is checked by hand after GW18.

### R6 🟠 Accepted check lines pile up
- **What:** 2 of the 3 allowed lines are used. The minutes line comes back after GW15's results. The rotation forwards' line runs to GW20.
- **Checked 4 Dec:** no new line. No PROBLEM line in any step check.
- **Action:** decide the minutes line after GW15. Start the forwards challenger before GW20.

### R7 🟠 All checks are self-graded
- **What:** the same model writes the code, the tests, the checks and this review. "All checks OK" means the code agrees with itself.
- **Note (4 Dec):** 3 Dec added about 5,600 lines with 1,521 tests now passing. More tests written by the same model do not lower this risk. GW13 results should lock on Fri 4 Dec.
- **Action:** owner: compare 3 players on the live dashboard with the FPL site (about 2 minutes). Use the spot check in the Track record tab. After GW14 is locked, also check one model team's points by hand.

### R8 🟠 Optimizer settings not dated before use — ✅ closed 3 Dec 2026
- **Evidence:** the optimizer's settings file holds its start values, dated 2 Dec 2026, and says they are a guess. GW14 is the first deadline the advice can be used for.
- **Checked 4 Dec:** 6a.1 and 6b added new settings on 3 Dec, also written down as a guess and before GW14. That keeps the rule.

### R18 🟠 Move advice is live before any test
- **What:** the owner's advice card shows a best 11, a captain, this week's moves and now (6b) a plan with saved transfers and −4 hits. The margins are a guess. No season replay has tested them. No gameweek is scored.
- **New (4 Dec):** version 1.5 asked the PM to start 6b only after 2 scored gameweeks, or to record why not, with the date. 6b was built and merged on 3 Dec. I found no recorded decision in the repo or the watch list. The plan file records the order of steps, not a reason to go before the evidence.
- **Still open from 1.5:** the card does not say the settings are untested. It names the squad's deadline, but does not say moves made since are not counted. With 6b, a stale squad can now lead to a suggested hit.
- **What lowers it:** the team ID is not set in the app yet, so the card does not show the owner's real team. The model team (6a.1) is a good step: it tests the advice on real results without risk. The 6b review made this week's moves pass the margin alone.
- **How bad:** game points only, no money. This season is for building and testing.
- **Action:**
  1. PM: record the 6b decision with its date, now. Also decide if 6b.1 (chips) waits for 2 scored gameweeks.
  2. Coder: label the advice card "settings not yet tested". Say that moves made since the deadline are not counted. Do this before the team ID goes into the app.
- **Done when:** the card carries both lines, and the PM has recorded the 6b and 6b.1 decisions.

### R19 🟡 Chip rules (step 6b.1) (new 4 Dec 2026)
- **What:** step 6b.1 adds the four chips to the plan and the model team. Its plan is open (#59). The first chip set ends at the GW19 deadline (FPL's data: Fri 1 Jan 2027, 18:30 UTC; the press says Sat 2 Jan).
- **Why:** chip rules are easy to get wrong. Examples: free transfers after a Wildcard or Free Hit, the Free Hit squad coming back, one chip per gameweek. A wrong rule makes the model team's record wrong. The model team saves in the save job, so 6b.1 is on the job path. It may land in or near a window.
- **Action:**
  1. Coder: quote FPL's own help text for each chip in the step file. Read the chip windows from FPL's data, not the press.
  2. PM: check the model team's first chip by hand against FPL's rules.
  3. PM: check the GW19 deadline again in the GW18 window.
- **Done when:** 6b.1 is merged with the rules quoted, the save job's time stays under the step's limit, and the first chip the model team plays is checked by hand.

## Money

### R9 🟠 Free only while the repo is public
- **What:** GitHub Actions on standard runners is free for public repos. A private repo on the free plan gets 2,000 minutes a month.
- **Load:** if GitHub ran every try, the jobs would use about 5,800 minutes a month. The save job now runs about 10 seconds longer in a window (the optimizer).
- **Checked 4 Dec:** the repo is public. The clone worked with no credentials. No paid runner. No new paid source. The next price check by web search is Monday 7 Dec.
- **Action:** do not make the repo private before the save job runs only in deadline windows. Check Streamlit Community Cloud's rules for private repos first.

### R10 🟡 Paid data
- **Rule:** no spend until the live record (6+ gameweeks) passes the bar. Then test a paid source as a challenger.
- **Checked 4 Dec:** no new data source with a cost.

### R11 🟡 In-game money rules (transfers and hits) — ✅ closed 4 Dec 2026
- **What it was:** FPL sells an owned player at the purchase price plus half of any rise, rounded down. Each extra transfer costs 4 points.
- **Evidence (#56, 3 Dec):** the plan uses FPL's free transfers (5 at most) and −4 hits. A plan with a hit must be better in 8 of 10 draws and gain 2.0 points after the hit. So a hit needs more than 6 points of gain before it. This week's moves must also pass on their own. The settings file and the plan tests hold this. Selling prices come from step 1.8.
- **Left:** a stale squad can still lead to a hit (R18). Chips move to R19.

## Legal

### R13 🟡 Data terms of use
- **What:** FPL data is saved and shown in a public repo and a public app. No new outside source was added on 3 Dec. The model team uses FPL's own data already saved.
- **Checked 4 Dec:** the team ID is not in the repo. Only a fake test ID is there. The app reads it from its secrets.
- **Note:** the public app will show the owner's squad and plan to anyone with the link once the team ID is set. No ID, name or rank is shown. A mini-league rival could see the planned moves.
- **Action:** check the terms before you add a scraped source. Keep the project non-commercial.

## Live record
- **4 Dec:** no live result yet. GW13 is not finished in FPL's newest saved season file. The step 4 check has no scored live gameweek. The first live line is due after the GW13 results are saved.

## Sources
- GitHub Actions billing: https://docs.github.com/en/billing/concepts/product-billing/github-actions
- GitHub concurrency groups and queues: https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency (read 30 Nov 2026)
- GitHub timed runs can be dropped under load: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows (read 30 Nov 2026)
- Deadlines: FPL's season file in the repo, saved 3 Dec 2026.
- The capture schedule: the project's scheduled tasks, listed 4 Dec 2026.
- The real run by hand after #54: the project watch list, 3 Dec 2026.
- The rest: the repo at 6e32b65 (git log, the step files, the config files, the data folders), the test run and the step checks on 4 Dec 2026.

## Log
- 28–30 Nov 2026 (versions 1.0 to 1.2): register created. Deadline freeze, later replaced by the merge check. R3 closed (#26). R12 raised to 🔴. R14 added. Rule 5 review: the PM accepted all four points (#35), built in #36.
- 1 Dec 2026 (version 1.3): reviewed #33 to #43. Tests: 825 pass. Closed R5 and R14. R1 lowered to 🟠. New R15. R8 kept open.
- 2 Dec 2026 (version 1.4): reviewed #44 and #45 and the GW13 deadline. Tests: 883 pass. Closed R1 and R15. R2 half done. R12: 1 of 2 deadlines proven. New R16.
- 3 Dec 2026 (version 1.5): reviewed #47 to #52 (steps 3e.1, 1.8, 4.5, 6a). Tests: 1,104 pass. Step checks: no PROBLEM lines. No window merges. Closed R8. New R17 and R18. R12: the GW14 and GW15 captures need the owner's computer on. Correction: version 1.4 said "unsure" about this; it is so. The repo copy is still at version 1.2.
- 4 Dec 2026 (version 1.6): reviewed #53 to #58 (steps 6a.1, 6b, 5.2). Tests: 1,521 pass. Step checks: no PROBLEM lines (the step 4.4 check does not exist yet; it is planned). No window merges. The workflow change in #54 had its real run. Closed R11 (hits need a clear win, #56). New R19 (chip rules). R18: 6b built with no recorded PM decision. R17: now also runs the optimizer; new timeout path. R12: the timer got worse (51 of 66 hours missing). Added the current job path to the register. The repo copy is still at version 1.2.
