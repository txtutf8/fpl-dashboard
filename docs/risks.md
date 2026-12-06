Live risk register, updated daily by the Risk review. The repo copy (docs/risks.md) follows by pull request. If the two differ, the newer version wins.

# Risk register

- **Roles:** PM plans and sets scope and pass/fail bars. Coder builds in Code sessions and opens pull requests. Risk reviews and says no. If Risk blocks something, the PM decides. The decision goes here with its date.
- **Severity:** 🔴 high, 🟠 medium, 🟡 low. Severity = impact × likelihood.
- **Close an item:** put the evidence in the pull request's "Risks" section. Only the risk review closes an item. A closed item stays here, marked closed.
- Version 1.8, 6 Dec 2026. Last assessed: 6 Dec 2026, main at 073114a (pull requests #78 to #87). Version 1.7 reviewed 8cc4a7d.

## Deadline windows and the merge check
- **The data freeze:** each deadline's files are frozen at the deadline. The 24 hours before it are the window. The first safety copy is saved in the window. Runs in the last 3 hours refresh it.
- **The merge check (PM decision, 30 Nov 2026):** building never stops for a deadline. A change merges when its tests pass, at any time. The tests include a dry run of the collector and the save job on a copy of the real data, inside a deadline window.
- **One extra rule:** a change to the collector, the workflows or the push script gets one real run by hand right after the merge. Reason: the dry run starts no workflow, so it cannot test GitHub's triggers, the push or FPL's live answer.
- **The job path (from the repo's CLAUDE.md, 6 Dec 2026):** the collector, the loader, the model, the past-season loader, the accepted-lines helper, the code-version helper, the sanity rule, the optimizer, the variants, accepted and optimizer settings files, the requirements files, the workflows and the push script. A change to any of these touches the save.
- **Window merges since the last review (GW14 window, to Sat 5 Dec 11:00 UTC):** one. #78 (season points by part) merged at 09:51 UTC. It changed the step 4 tracking code only. That code is not on the job path. The rule allows it. The other nine merges (#79 to #87) came after the deadline. Only #84 touched a workflow: the test workflow now runs on every core. That workflow saves nothing, and every pull request runs it, so no extra real run was due.

| GW | Window starts (UTC) | Deadline (UTC) |
|---|---|---|
| 15 | Fri 11 Dec 13:30 | Sat 12 Dec 13:30 |
| 16 | Fri 18 Dec 11:00 | Sat 19 Dec 11:00 |
| 17 | Fri 25 Dec 11:00 | Sat 26 Dec 11:00 |

Source: FPL's season file saved 5 Dec 2026, 03:07 UTC. FPL can move a deadline. Check it before each window. The captures for GW15 and GW16 are scheduled (listed 6 Dec).

## Summary
| ID | Risk | Sev | Owner | Due | Status |
|---|---|---|---|---|---|
| R1 | First live deadline run | 🟠 | PM, Coder | — | ✅ Closed 2 Dec 2026. GW13 saved 13 min before the deadline |
| R2 | The save job can freeze bad data | 🟠 | Coder | First failed collector run | Open. Half done |
| R3 | Package versions not pinned | 🟠 | Coder | — | ✅ Closed 30 Nov 2026 (#26) |
| R4 | The back-test is partly in-sample | 🔴 | PM, Coder | — | ✅ Closed 6 Dec 2026 (#81). Last label in |
| R5 | The top end is not the deciding metric | 🔴 | PM, Coder | — | ✅ Closed 1 Dec 2026 |
| R6 | Accepted check lines pile up | 🟠 | PM | GW15 results | Open. 2 of 3 lines used, 2 PROBLEM lines wait |
| R7 | All checks are self-graded | 🟠 | Project owner | Now: GW13 is scored | Open. No spot check recorded |
| R8 | Optimizer settings not dated before use | 🟠 | PM | — | ✅ Closed 3 Dec 2026 |
| R9 | Free only while the repo is public | 🟠 | PM | Before a visibility change | Open. Repo still public (6 Dec) |
| R10 | Paid data | 🟡 | PM | Before any spend | Open |
| R11 | In-game money rules (transfers and hits) | 🟡 | PM, Coder | — | ✅ Closed 4 Dec 2026 (#56). Chips move to R19 |
| R12 | Timed runs are skipped | 🟡 | PM, Owner | — | Open. Lowered from 🟠 on 6 Dec: 2 deadlines in a row refreshed. Now rests on R23 |
| R13 | Data terms of use | 🟡 | PM | Before a new source | Open |
| R14 | FPL blocks or changes its API | 🟠 | Coder, PM | — | ✅ Closed 1 Dec 2026 (#37). Block risk accepted |
| R15 | Job changes merged in the GW13 window, no real run since | 🟠 | PM, Coder | — | ✅ Closed 2 Dec 2026 |
| R16 | Price forecast data has holes and grows | 🟡 | PM, Coder | 29 Dec decision | Open. No holes since 4 Dec |
| R17 | Changed save job has not saved for real yet | 🟡 | PM, Coder | — | ✅ Closed 5 Dec 2026 |
| R18 | Move advice is live before any test | 🟠 | PM | — | ✅ Closed 5 Dec 2026 |
| R19 | Chip rules (step 6b.1) | 🟡 | PM, Coder | GW15 deadline (a chip is planned) | Open. Model team plans Triple Captain in GW15 |
| R20 | Chip and 10-run code merged in the GW14 window | 🟡 | PM | — | ✅ Closed 6 Dec 2026. GW14 refresh saved all three teams with the new fields |
| R21 | The FPL-numbers team may be a weak baseline | 🟡 | PM, Coder | Before the model team is judged | Open. Still £12.6m in the bank |
| R22 | Build pace outruns measurement | 🟠 | PM | Before step 6c | Open. 10 more screen PRs; step 4.4 not started |
| R23 | The hourly runs depend on an outside scheduler and a GitHub token | 🟠 | Owner, PM | Before GW16 | Open. New 6 Dec 2026 |

## Pipeline

### R1 🟠 First live deadline run — ✅ closed 2 Dec 2026
- **Evidence:** the GW13 deadline copy names the capture of 18:15 UTC. The main projection file for GW13 was saved 18:16:37 UTC, 13 minutes before the deadline. Three captures are kept.

### R2 🟠 The save job can freeze bad data
- **Built (#37, #54):** a gate that saves only when "Collect data" passed. A data check before a refresh. A queue for waiting runs. The model team waits when main's refresh fails the sanity rule.
- **Seen (5 Dec):** a dry run on a copy of real data refused a refresh from 21.9-hour-old data. The saved file stayed. So the age rule works on real data.
- **Still open:** no failed collector run has been seen on main. The GitHub API is blocked from this review, so I cannot see failed runs.
- **Also left (from R20):** the save job's own code is still not on the one-real-run rule. The dry run is its only test before a real deadline. Asked in versions 1.6 and 1.7. Not done.
- **Action:** PM: add the save job to the one-real-run rule, or record why not, with the date.
- **Done when:** one failed collector run on main starts no save.

### R3 🟠 Package versions not pinned — ✅ closed 30 Nov 2026
- **Evidence (#26):** the job files pin exact versions. A test keeps the rule.
- **Checked 6 Dec:** #84 added a test-only package with an exact version. The job files did not change. The test file still allows any pytest from version 8. That file only feeds the test job, so this is minor.

### R12 🟡 Timed runs are skipped (lowered from 🟠 on 6 Dec 2026)
- **What:** GitHub drops timed runs under load, with no alert.
- **Evidence (6 Dec):** GW14's main file was saved 5 Dec 10:38:15 UTC, 22 minutes before the deadline. Six captures came in the last 3 hours, every 30 minutes from 08:07 UTC. GW13 was refreshed 13 minutes before its deadline. That is two deadlines in a row, so the done-when rule says lower to 🟡.
- **Hourly record:** a collector commit exists for every hour from 4 Dec 11:00 to 6 Dec 02:00 UTC. That is 40 hours with no gap.
- **Correction:** version 1.7 said GitHub's timer "simply ran better" from 4 Dec. That was wrong. Since 4 Dec an outside scheduler starts the collector at 7 and 37 past each hour (the repo's how-it-works notes and the capture tasks say so). GitHub's timer did not get better. The fix is the outside scheduler. Its own risk is R23.
- **Still true:** the project's capture tasks for GW15 and GW16 are scheduled. They need the owner's computer awake.
- **Done when:** R23 is closed, or three more deadlines are refreshed in the last 3 hours.

### R14 🟠 FPL blocks or changes its API — ✅ closed 1 Dec 2026
- **Evidence (#37):** the step 1 check gives PROBLEM when a field the model uses is empty in every row, or the player count falls by more than 10%.
- **Left, accepted:** a block from GitHub's servers stops all data. The fallback is a run from another network.

### R15 🟠 Job changes merged in the GW13 window — ✅ closed 2 Dec 2026
- **Evidence:** real runs on main on 1 Dec pushed captures, and the save job followed each one.

### R16 🟡 Price forecast data has holes and grows
- **What:** step 1.9 saves FPL's price forecast once per hour.
- **6 Dec:** no hole since 4 Dec 11:00 UTC. This also rests on the outside scheduler (R23).
- **Size:** the repo notes say 100 MB. The scheduled 29 Dec check says 150 MB. The two limits still differ.
- **Action:** PM: on 29 Dec, report how many nights were scored before deciding. Fix one size limit in writing.
- **Done when:** at least 20 nights are scored, or the PM decides with the count stated.

### R17 🟡 Changed save job has not saved for real yet — ✅ closed 5 Dec 2026
- **Evidence:** the GW14 main file had a model clock. Compare mode rebuilt it exactly.

### R20 🟡 Chip and 10-run code merged in the GW14 window — ✅ closed 6 Dec 2026
- **Evidence:** the three GW14 model team files were refreshed 5 Dec 10:38:17 UTC, 22 minutes before the deadline. Each has the model clock of the main file. Each holds the chip fields. The model team's chip decision holds its 10 runs. No team file has a problem line.
- **Left:** the one-real-run rule for the save job moves to R2.

### R23 🟠 The hourly runs depend on an outside scheduler and a GitHub token (new 6 Dec 2026)
- **What:** since 4 Dec an outside web scheduler starts the collector twice an hour through GitHub's API. To do that, it must hold a GitHub token for this repo.
- **Why it matters:**
  1. Expiry. GitHub's fine-grained tokens expire. The default is 30 days. If the token was made around 4 Dec with the default, it stops near 3 Jan 2027. That is between GW19 (1 Jan) and GW20. The runs would stop with no alert. We would fall back to GitHub's timer, which skipped 51 of 66 hours on 1 to 3 Dec.
  2. Scope. If the token can write code, a leak at the scheduler lets anyone push to main and to data. The repo is public, so its name is known.
  3. It is not in the register or the plan. The repo has one line about it, in the how-it-works notes. No step file, no decision date, no owner.
- **Unsure:** I cannot see the token's type, scope or expiry. They may already be safe.
- **What still protects us:** GitHub's own timer lines still run. The capture tasks start the collector by hand near each deadline. The dashboard warns when the daily data is over 30 hours old.
- **Action:**
  1. Owner: write down, outside the repo, the token's type, its scope and its expiry date. The scope should be this repo only, with Actions write and nothing else. Set a reminder a week before it expires.
  2. PM: record the scheduler as a decision with its date. Add it to the repo notes without the token.
  3. Coder: make the step 1 check or the dashboard name the gap when more than 3 hours pass with no collector commit.
- **Done when:** the token's scope and expiry are recorded, and an alert exists for a stopped scheduler.

## Model

### R4 🔴 The back-test is partly in-sample — ✅ closed 6 Dec 2026
- **Evidence (#81, step 11.1c):** the new Record screen labels every back-test number. The lines read "Tuned on these, so flattering." They sit on the error line, the range line, too high or too low, the advanced row and the top of Back-test by season. Tests check each one. The step 4 check also prints the in-sample line.
- **Checked 6 Dec:** main's settings, the variants file and the accepted file did not change.
- **Left:** the label does not remove the bias. Main was still tuned on the back-test. The live record is the clean test. It has one gameweek (GW13: our error 0.97 against a back-test 1.01).
- **Checked only the Record screens.** I did not check every other screen for a back-test number without its label.

### R5 🔴 The top end is not the deciding metric — ✅ closed 1 Dec 2026
- **Evidence:** the bar file has a top-20 rule against FPL. The Scoreboard shows our top 20 and captain against FPL's and the best.
- **Left:** the captain total is checked by hand after GW18.

### R6 🟠 Accepted check lines pile up
- **What:** 2 of the 3 allowed lines are used. The minutes line comes back after GW15's results. The rotation forwards' line runs to GW20.
- **6 Dec:** the same two PROBLEM lines as on 5 Dec. The minutes check: the 40 to 50% group played 60 to 89 minutes 57% of the time (range 32 to 56%, 157 player-matches). The record check: live ranges for low-confidence defenders hold 81.7% of real points (range 84.3 to 103.1%, 60 rows). No new results, so no new evidence.
- **Action:** PM: do not accept either line yet. Decide all three together after GW15's results.

### R7 🟠 All checks are self-graded
- **What:** the same model writes the code, the tests, the checks and this review. "All checks OK" means the code agrees with itself.
- **6 Dec:** the tests went from 1,639 to 2,015 in one day. They all pass. That says the code agrees with itself. It says nothing new about the real world.
- **One outside check passed:** season points by part equal FPL's own total for all 677 players. That compares our code with FPL's numbers, so it counts.
- **Action:** owner: compare 3 players' GW13 points on the live dashboard with the FPL site (about 2 minutes). Use the spot check. After GW14, check one model team's points by hand.

### R8 🟠 Optimizer settings not dated before use — ✅ closed 3 Dec 2026
- **Evidence:** the optimizer's settings file holds its start values, dated 2 Dec 2026, and says they are a guess. Not changed since 5 Dec.

### R18 🟠 Move advice is live before any test — ✅ closed 5 Dec 2026
- **Evidence:** the plan records two PM decisions of 4 Dec 2026. Step 11d shows "Settings not yet tested." and "Moves made since the GWnn deadline are not counted." Tests hold both lines. Steps 11.1d and 11.1g kept them.

### R19 🟡 Chip rules (step 6b.1)
- **What:** chips are in the plan and the model team (#65). The first chip set ends at the GW19 deadline (Fri 1 Jan 2027, 18:30 UTC).
- **New (6 Dec):** the model team's GW14 file plans Triple Captain in GW15, Free Hit in GW16 and Bench Boost in GW18. It played no chip in GW14. Triple Captain did not pass there (better in 4 of 10 runs, the bar is 7). So a first chip may come at the GW15 deadline, much sooner than GW19.
- **Note:** a Wildcard is valued on this week only. It is "not planned" in set 1. That is a weak model of a Wildcard. It matters for the model team's record, not for money.
- **Action:**
  1. PM: after the GW15 deadline, open the model team file. If a chip was played, check it by hand against FPL's rules.
  2. PM: check the GW19 deadline again in the GW18 window.
- **Done when:** the first chip the model team plays is checked by hand.

### R21 🟡 The FPL-numbers team may be a weak baseline
- **What:** the model team is judged against a team built on FPL's own numbers. At the GW14 refresh it still held £12.6m in the bank. Our model's team held £0.0m.
- **Why:** a baseline that leaves money unused may score less for reasons that have nothing to do with FPL's projections.
- **6 Dec:** no step file explains it yet.
- **Action:** Coder: say in the step file whether leaving the money is intended. Show the bank of each team next to its points.
- **Done when:** the step file explains it, or the FPL-numbers team spends within £2m of the budget.

### R22 🟠 Build pace outruns measurement
- **What:** 10 more pull requests merged between 5 Dec 09:51 and 22:32 UTC (#78 to #87). Nine are screens (steps 11.1a to 11.1g). One makes the tests faster. The whole lean electric series was built in about 13 hours. It replaced screens built the day before (steps 11c to 11f). About 2,900 lines of app code were deleted.
- **Why:** the plan put step 4.4 (our own stats) "after the GW14 deadline". That deadline has passed. Step 4.4 is still "Planned (30 Nov 2026)". Each step file lists "changes to accept" (for example eight for 11.1a). I found no record of who accepts them. The test run on one core reached 16 to 17 minutes against a 25-minute limit. #84 spread it over the cores; my run took 12 minutes on 2 cores.
- **Done since 5 Dec:** R4's last label went in with 11.1c. That was one of the three asks.
- **How bad:** no money and no data loss. The cost is review quality, and work that is thrown away.
- **Action:** PM: before step 6c, record who accepts the "changes to accept" and where. Start step 4.4 next, or record why not, with the date.
- **Done when:** the PM has recorded both decisions.

## Money

### R9 🟠 Free only while the repo is public
- **What:** GitHub Actions on standard runners is free for public repos. A private repo on the free plan gets 2,000 minutes a month.
- **Load:** the jobs now run about twice an hour (the outside scheduler plus GitHub's timer). That is close to the 5,800 minutes a month estimate, or more.
- **Checked 6 Dec:** the repo is public. The clone worked with no credentials. No paid runner. No new paid source. The tests now use every core of the standard runner. That is free on a public repo. The next price check by web search is Monday 7 Dec.
- **Action:** do not make the repo private before the save job runs only in deadline windows. Check Streamlit Community Cloud's rules for private repos first.

### R10 🟡 Paid data
- **Rule:** no spend until the live record (6+ gameweeks) passes the bar. Then test a paid source as a challenger.
- **Checked 6 Dec:** no new data source with a cost. 1 of 6 gameweeks is scored. The outside scheduler is free as far as I know; I did not check its terms.

### R11 🟡 In-game money rules (transfers and hits) — ✅ closed 4 Dec 2026
- **Evidence (#56, 3 Dec):** the plan uses FPL's free transfers (5 at most) and −4 hits. A plan with a hit must be better in 8 of 10 draws and gain 2.0 points after the hit.

## Legal

### R13 🟡 Data terms of use
- **What:** FPL data is saved and shown in a public repo and a public app. No new outside data source came in #78 to #87. Season points by part uses FPL's own data.
- **Note:** once the team ID is set, the public app shows the owner's squad and plan to anyone with the link. A mini-league rival could see the planned moves.
- **Action:** check the terms before you add a scraped source. Keep the project non-commercial.

## Live record
- **6 Dec (GW13 only, 675 players; GW14 is not played yet):** our average error 0.97. FPL's 1.14. The season-average rule 1.17. Bias −0.10. The bar says GW13 passes.
- **Top end:** our top 20 averaged 4.45 real points, FPL's 3.30, the real best 9.80. Our top 5 did worse: 3.00 against FPL's 4.20. Only 1 of our top 10 was in the real top 10. Our captain scored 16 (doubled), FPL's 20, the best 30.
- **Read with care:** one gameweek is mostly noise.

## Sources
- GitHub Actions billing: https://docs.github.com/en/billing/concepts/product-billing/github-actions
- GitHub fine-grained token expiry: https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens (from my own knowledge, not read today; check it)
- GitHub concurrency groups and queues: https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency (read 30 Nov 2026)
- GitHub timed runs can be dropped under load: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows (read 30 Nov 2026)
- Deadlines: FPL's season file in the repo, saved 5 Dec 2026.
- The outside scheduler and the capture schedule: the repo's how-it-works notes and the project's scheduled tasks, listed 6 Dec 2026.
- The rest: the repo at 073114a (git log, CLAUDE.md, the plan, the step files, the config files, the data folders), the tests (2,015 pass) and the step checks, all on 6 Dec 2026.

## Log
- 28–30 Nov 2026 (versions 1.0 to 1.2): register created. Deadline freeze, later replaced by the merge check. R3 closed (#26). R12 raised to 🔴. R14 added. Rule 5 review: the PM accepted all four points (#35), built in #36.
- 1 Dec 2026 (version 1.3): reviewed #33 to #43. Tests: 825 pass. Closed R5 and R14. R1 lowered to 🟠. New R15. R8 kept open.
- 2 Dec 2026 (version 1.4): reviewed #44 and #45 and the GW13 deadline. Tests: 883 pass. Closed R1 and R15. R2 half done. R12: 1 of 2 deadlines proven. New R16.
- 3 Dec 2026 (version 1.5): reviewed #47 to #52. Tests: 1,104 pass. No PROBLEM lines. No window merges. Closed R8. New R17 and R18. Correction to 1.4 on the owner's computer.
- 4 Dec 2026 (version 1.6): reviewed #53 to #58. Tests: 1,521 pass. No PROBLEM lines. Closed R11. New R19. R12: the timer got worse (51 of 66 hours missing). Added the job path.
- 5 Dec 2026 (version 1.7): reviewed #59 to #77. Tests: 1,639 pass. 2 new PROBLEM lines. Window merges #65, #66, #68, all allowed. Closed R17 and R18. R12 lowered to 🟠. New R20, R21, R22. First live line: GW13 passes the bar.
- 6 Dec 2026 (version 1.8): reviewed #78 to #87 (steps 11.1a to 11.1g, tests on every core). Tests: 2,015 pass. Step checks: the same 2 PROBLEM lines, no new ones. One window merge (#78, tracking code, not job path), allowed. GW14 deadline: all files saved, main 22 minutes before. Closed R4 (last label in, #81) and R20 (GW14 refresh saved all three teams with chip fields and runs). R12 lowered to 🟡. New R23 (outside scheduler and its token). R19: a chip is planned for GW15. Correction: version 1.7 credited GitHub's timer for the hourly runs; the outside scheduler did it. The repo copy was at version 1.6.
