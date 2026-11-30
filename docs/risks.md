# Risk register

The risks of the project, with an owner, an action and a "Done when" line for each.
Every session reads this file before work on the pipeline, the model or anything that costs money (see `CLAUDE.md`).

- **Roles:** PM (plans, decides scope and pass/fail bars), Coder (builds in Code sessions, opens pull requests), Risk (reviews, says no).
  If a "no" blocks real progress, the PM decides, and the decision goes here with its date.
- **Severity:** 🔴 high, 🟠 medium, 🟡 low. Severity = impact × likelihood.
- **Close an item:** give the evidence in the pull request's "Risks" section. The risk review changes the status here. Do not close an item yourself.
- Version 1.1, 30 Nov 2026. Reviewed: `main` at `d4601d1`.

## Standing rule: deadline freeze
From 24 hours before each FPL deadline until the deadline, merge no change to `src/`, `config/`, `requirements*.txt` or `.github/workflows/`.
Docs and `app/` are allowed. A Code session can build and open a pull request in the window. The merge waits until after the deadline.

Why: the projection files are saved in this window and frozen at the deadline. A broken job in the window loses that gameweek's live test for good.

| GW | Freeze starts (UTC) | Deadline (UTC) |
|---|---|---|
| 13 | Mon 30 Nov 2026 18:30 | Tue 1 Dec 2026 18:30 |
| 14 | Fri 4 Dec 2026 11:00 | Sat 5 Dec 2026 11:00 |
| 15 | Fri 11 Dec 2026 13:30 | Sat 12 Dec 2026 13:30 |

Source: FPL's season file saved 30 Nov 2026. FPL can move a deadline: check it before each window.

## Summary
| ID | Risk | Sev | Owner | Due | Status |
|---|---|---|---|---|---|
| R1 | First live deadline run never tested | 🔴 | Coder, project owner | 30 Nov and 1 Dec 2026 | Open |
| R2 | The projection job can freeze bad data | 🟠 | Coder | Before the GW14 freeze | Open |
| R3 | Package versions not pinned | 🟠 | Coder | Before the GW14 freeze | Open |
| R4 | The back-test is partly in-sample | 🔴 | PM | Before GW13 results (about 3 Dec) | Open |
| R5 | The top end is not the deciding metric | 🔴 | PM, Coder | Before GW13 results | Open |
| R6 | Accepted check lines pile up | 🟠 | PM | Now | Open |
| R7 | All checks are self-graded | 🟠 | Project owner | Each gameweek | Open |
| R8 | Scope grows before evidence | 🟠 | PM | Now | Open |
| R9 | Free only while the repo is public | 🟠 | PM | Before a visibility change | Open |
| R10 | Paid data | 🟡 | PM | Before any spend | Open |
| R11 | In-game money rules (step 6) | 🟡 | PM, Coder | Step 6 design | Open |
| R12 | Skipped runs are silent | 🟡 | Coder | After the GW14 deadline | Open |
| R13 | Data terms of use | 🟡 | PM | Before a new source | Open |

## Pipeline

### R1 🔴 First live deadline run never tested
- **What:** no deadline copy (`data/deadlines/`) and no projection file (`data/projections/`) exists yet. The first save is in the GW13 window.
- **Why:** GW13 is the first test on data the model has not seen. If the save fails, the test is lost for good.
- **Action:** keep the freeze. After the first run in the window (about 30 Nov 19:00 UTC), confirm `data/projections/main/gw13.csv.gz`, `gw13.meta.json` and 3 files in `data/deadlines/gw13/`.
  After 1 Dec 16:30 UTC, confirm a save time in the last 3 hours. If a file is missing: run Actions › Collect FPL data, then Actions › Save projections.
- **Done when:** both checks pass, and the step 3d check says "Saved projections" OK.

### R2 🟠 The projection job can freeze bad data
- **What:** the collector pushes its data, then checks it. The projection job starts after every collector run, also after a failed run.
  In the last 3 hours it overwrites the safety copy, and after the deadline the copy is frozen.
- **Likelihood:** low. The collector stops on network and server errors. The risk is a reply that looks valid but has bad data, or a collector bug.
- **Action:** start the projection job only after a successful collector run (a condition on the job). Optional: a sanity check (player count, data age) before a refresh overwrites a saved file.
- **When:** after the GW13 deadline. A workflow change just before the first live run adds more risk than it removes. For GW13, R1's checks cover it.
- **Done when:** merged, and a failed test run of the collector does not start a save.

### R3 🟠 Package versions not pinned
- **What:** requests, pandas and numpy accept newer versions. Only Streamlit is pinned. The Actions are pinned by tag, not by commit.
- **Why:** a new release on a deadline day can break the save job, with no warning.
- **Action:** pin exact versions for the jobs. Update them on purpose, outside the freeze, with the tests.
- **Done when:** the job requirements use exact versions.

### R12 🟡 Skipped runs are silent
- **What:** GitHub skips some timed runs at busy times, and gives no alert.
- **Action:** a warning on the dashboard when the newest daily file is older than 30 hours, or when a deadline passed with no saved projection file.
- **Done when:** both warnings show in a test with old data.

## Model

### R4 🔴 The back-test is partly in-sample
- **What:** main's settings were chosen on the back-test rows of past seasons and this season (`points/tune.py`).
  The 15 bucket factors were fitted on past seasons and scored on the same seasons. The luck variance was fitted on the back-test.
  About 20 design choices were made by looking at back-test results. Only the minutes formula uses leave-one-season-out.
- **Why:** the headline (average error 0.99 against FPL's 1.13) is too good. Expect a higher live error and a smaller lead.
  The live record from GW13 is the only clean test. GW1–GW12 of 2026/27 count as seen data.
- **Action (PM):** before the GW13 results are saved, write the pass/fail bar for GW13–GW18 and what happens on a fail.
  Proposed: pass = main beats FPL's projection and the season-average baseline on typical error, and matches or beats FPL on top-end pick quality (R5), in 4 of 6 gameweeks.
  Fail = no new features; find the cause with step 4.3.
- **Action (Coder):** label back-test numbers that chose a setting as "in-sample" in the docs and on the dashboard.
- **Done when:** the bar is in `docs/steps/README.md`, dated before the GW13 results.

### R5 🔴 The top end is not the deciding metric
- **What:** variants are judged on the typical error and pick quality (decided 30 Nov 2026). Good. But the typical error is still mostly the many players who score 0–2,
  and pick quality is measured against FPL's top 5 only. FPL is decided by about 30 players and the captain.
- **Evidence:** rotation forwards are projected 9% too low. A top-end challenger is on the roadmap.
- **Action:** make top-end pick quality the deciding metric of R4's bar: real points of our top 20 against FPL's top 20 and the real top 20, and our captain against FPL's and the best.
- **Done when:** step 4 shows it per gameweek and in total, and R4's bar uses it.

### R6 🟠 Accepted check lines pile up
- **What:** `config/accepted.json` took 2 failing lines in 2 days: minutes 80–90% (until GW15) and rotation forwards' range (until GW20). Both expire: good. The forwards line affects picks.
- **Rule (PM to decide):** max 3 open lines. Renew a line once at most. Never accept a fail that changes the top-20 ranking or the captain, unless a challenger that fixes it runs live.
- **Action:** start the forwards challenger before GW20, so the renewal has live data.

### R7 🟠 All checks are self-graded
- **What:** Claude sessions write the code, the tests and the checks, and review the merges. The risk review is the same model and has the same blind spots.
  "All checks OK" means the system agrees with itself, not that it is right.
- **Keep:** the external yardsticks (FPL's real points, FPL's projection, the season-average baseline).
- **Action:** each gameweek, compare 3 players on the live dashboard with the FPL site: price, flag, next opponent, last gameweek's points (about 2 minutes). Write the result in the watch list.

### R8 🟠 Scope grows before evidence
- **What:** 79 commits and about 20 step files from 28 to 30 Nov 2026. The roadmap grew on 30 Nov (1.5, 1.6, 4.2–4.4, 7–12). Each setting chosen on the back-test makes R4 worse.
- **Rules:** data that is lost if not saved (for example step 1.6): build any time outside the freeze. Analysis steps (4.3, 4.4): allowed, but they do not change main.
  Main runs live from GW13 and cannot change (a project rule). Every model idea is a challenger (max 3). No change to main before GW18.
- **Done when:** the PM confirms the rules in `docs/steps/README.md`.

## Money

### R9 🟠 Free only while the repo is public
- **What:** GitHub Actions on standard runners is free for public repos. A private repo on GitHub Free gets 2,000 minutes a month, and each job is rounded up to a whole minute.
  Load: the collector (about 720 runs a month), the projection job after each run (about 720), and tests on each push: at least 1,440 minutes.
  Over 2,000 if the average job takes more than about 1.4 minutes. Not measured: check the run times on the Actions page.
- **Waste:** about 85% of the projection job's runs are outside the 24-hour windows and save nothing.
- **Action:** do not make the repo private before the projection job runs only in deadline windows. Check Streamlit Community Cloud's rules for private repos first.

### R10 🟡 Paid data
- **What:** predicted line-ups (step 12) and top-manager data (step 1.5) often need a paid subscription.
- **Rule:** no spend until the live record (6+ gameweeks) passes R4's bar. Then test a paid source as a challenger (on a trial if possible). Keep it only if step 4 shows that it helps.

### R11 🟡 In-game money rules (step 6)
- **What:** "Pts per extra £m" uses the current price. FPL sells an owned player at the purchase price plus half of any rise, rounded down to £0.1m. A fall counts in full. Each extra transfer costs 4 points.
- **Action:** step 6 uses the selling price for owned players, and takes a −4 only when the gain over the horizon is more than 4 points plus the margin.

## Legal

### R13 🟡 Data terms of use
- **What:** FPL data is saved and shown in a public repo and a public app. Understat, FotMob and Polymarket are listed for later steps.
- **Why low:** a non-commercial project. The past-season source has published the same data for years.
- **Action:** check the terms before you add a scraped source (step 12 says so too). Keep the project non-commercial.

## Sources
- GitHub Actions billing: https://docs.github.com/en/billing/concepts/product-billing/github-actions
- Deadlines: `data/daily/2026-11-30-season.json.gz`
- The rest: this repo at `d4601d1` (`docs/steps/README.md`, `config/`, `.github/workflows/`, `src/fpl/model/points/tune.py`).
