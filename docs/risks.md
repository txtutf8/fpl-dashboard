# Risk register

The risks of the project, with an owner, an action and a "Done when" line for each.
Every session reads this file before work on the pipeline, the model or anything that costs money (see `CLAUDE.md`).

- **Roles:** PM (plans, decides scope and pass/fail bars), Coder (builds in Code sessions, opens pull requests), Risk (reviews, says no).
  If a "no" blocks real progress, the PM decides, and the decision goes here with its date.
- **Severity:** 🔴 high, 🟠 medium, 🟡 low. Severity = impact × likelihood.
- **Close an item:** give the evidence in the pull request's "Risks" section. The risk review changes the status here. Do not close an item yourself.
- Version 1.2, 30 Nov 2026. Reviewed: `main` at `e235b43` (pull requests #23 to #32). Version 1.1 reviewed `d4601d1`. What changed: "Review log" at the end.

## Standing rule: merge check
PM decision, 30 Nov 2026. It replaces the time-based deadline freeze of version 1.1. The full rule is in `CLAUDE.md` ("Merge check").
- **The job path:** what the hourly jobs run. `src/fpl/collect/`, `src/fpl/load/`, `src/fpl/model/`, `src/fpl/past/`, `src/fpl/accepted.py`,
  `config/variants.json`, `config/accepted.json`, `requirements*.txt`, `.github/workflows/`.
- **On the job path, less than 24 hours before a deadline:** merge only after a dry run of the save job passes (a copy of `data/`, the clock inside the window). Else merge after the deadline.
- **Off the job path** (docs, `app/`, `src/fpl/record/`, `config/bar.json`, tests): merge any time.

Why: the deadline files are frozen. A broken job in the 24 hours loses that gameweek's live test for good.
Why the change: the clock rule also blocked changes that cannot touch the save, for example the Track record and the dashboard.

Risk review of the rule (30 Nov 2026):
- **The path list is right.** An import scan of the collector, its check and the save job found 28 files. All are on the list except `src/__init__.py` and `src/fpl/__init__.py` (both empty). Proposal: name them too.
- **No command makes the dry run.** `save.py` and the collector take no clock and no data folder from the command line. So each session builds its own dry run.
  Proposal: add `--now` and `--data-dir` to both. It is cheap, and it is on the job path: build it with step 3e or plan item 5b.

| GW | 24-hour window starts (UTC) | Deadline (UTC) |
|---|---|---|
| 13 | Mon 30 Nov 2026 18:30 | Tue 1 Dec 2026 18:30 |
| 14 | Fri 4 Dec 11:00 | Sat 5 Dec 11:00 |
| 15 | Fri 11 Dec 13:30 | Sat 12 Dec 13:30 |
| 16 | Fri 18 Dec 11:00 | Sat 19 Dec 11:00 |
| 17 | Fri 25 Dec 11:00 | Sat 26 Dec 11:00 |
| 18 | Mon 28 Dec 18:00 | Tue 29 Dec 18:00 |

Source: FPL's season file saved 30 Nov 2026. FPL can move a deadline: check it before each window.

## Summary
| ID | Risk | Sev | Owner | Due | Status |
|---|---|---|---|---|---|
| R1 | First live deadline run never tested | 🔴 | Coder, project owner | 30 Nov and 1 Dec 2026 | Open |
| R2 | The projection job can freeze bad data | 🟠 | Coder | Before the GW14 deadline | Open |
| R3 | Package versions not pinned | 🟠 | Coder | — | ✅ Closed 30 Nov 2026 (#26) |
| R4 | The back-test is partly in-sample | 🔴 | PM, Coder | Label: any time (`app/` only) | Open. "Done when" met (#29); one label open |
| R5 | The top end is not the deciding metric | 🔴 | PM, Coder | — | Open. "Done when" met (#28, #29); close proposed |
| R6 | Accepted check lines pile up | 🟠 | PM | Challenger before GW20 | Open. Rule set (#29) |
| R7 | All checks are self-graded | 🟠 | Project owner | Each gameweek | Open. Tool built (#32) |
| R8 | Scope grows before evidence | 🟠 | PM | — | Open. "Done when" met (#29); close proposed |
| R9 | Free only while the repo is public | 🟠 | PM | Before a visibility change | Open. Load up to 4× (#25) |
| R10 | Paid data | 🟡 | PM | Before any spend | Open |
| R11 | In-game money rules (step 6) | 🟡 | PM, Coder | Step 6 design | Open |
| R12 | Timed runs are skipped | 🔴 (was 🟡) | PM, Coder | Before the GW14 deadline | Open. Re-rated 30 Nov 2026 |
| R13 | Data terms of use | 🟡 | PM | Before a new source | Open |
| R14 | FPL blocks or changes its API | 🟠 | Coder, PM | With plan item 5b | Open. New 30 Nov 2026 |

## Pipeline

### R1 🔴 First live deadline run never tested
- **What:** no deadline copy (`data/deadlines/`) and no projection file (`data/projections/`) exists yet. The first save is in the GW13 window.
- **Why:** GW13 is the first test on data the model has not seen. If the save fails, the test is lost for good.
- **Action:** follow the merge check. Run the jobs by hand in the window (plan item 2). After the first run in the window (about 30 Nov 19:00 UTC), confirm `data/projections/main/gw13.csv.gz`, `gw13.meta.json` and 3 files in `data/deadlines/gw13/`.
  After 1 Dec 16:30 UTC, confirm a save time in the last 3 hours. If a file is missing: run Actions › Collect FPL data, then Actions › Save projections.
- **Helps (30 Nov 2026):** four timer tries per hour (#25). The dashboard banner shows a missing copy or file in the window (#32).
- **Done when:** both checks pass, and the step 3d check says "Saved projections" OK.

### R2 🟠 The projection job can freeze bad data
- **What:** the collector pushes its data, then checks it. The projection job starts after every collector run, also after a failed run.
  In the last 3 hours it overwrites the safety copy, and after the deadline the copy is frozen.
- **Likelihood:** low. The collector stops on network and server errors. The risk is a reply that looks valid but has bad data, or a collector bug.
- **Action:** start the projection job only after a successful "Collect data" step. A red data check alone must not stop the save: the check runs after the save.
  Before a refresh overwrites a saved file, check the data (player count, data age). Use the same check for R14.
- **Step 3e does not reduce R2 on its own.** Rule 5 keeps a saved file, also a bad one. With plan item 5b it does: 5b refuses a bad save, and 3e fills the gap.
- **Found 30 Nov 2026:** GitHub keeps one pending run per concurrency group. A newer run cancels a pending one ([GitHub docs](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)).
  The collector and the projection job share the group `collect-data`. So a new timed run can cancel a pending projection run: that refresh is lost.
  Four tries per hour (#25) make it more likely. Fix: `queue: max` on the group (the same docs page). It is on the job path: build it with plan item 5b.
- **When:** after the GW13 deadline, before the GW14 deadline.
- **Done when:** merged, and a failed test run of the collector does not start a save.

### R3 🟠 Package versions not pinned — ✅ closed 30 Nov 2026
- **What it was:** requests, pandas and numpy accepted newer versions. A new release on a deadline day could break the save job.
- **Evidence (#26):** both job files pin exact versions. The test `test_job_requirements_use_exact_versions` keeps the rule.
  pip resolves `requirements.txt` to exactly the 9 pinned packages: no helper package floats. The projection run at 16:12 UTC installed exactly those 9 versions and passed.
  All 673 tests pass with them on Python 3.12.
- **Left, accepted as low:** the Actions use major tags (`@v6`), not commits. Python is `3.12`, so patch releases change. pip itself is not pinned. Look again only if one of them breaks a run.

### R12 🔴 Timed runs are skipped (re-rated 30 Nov 2026, was 🟡 "Skipped runs are silent")
- **What:** GitHub drops timed runs under high load, with no alert ([GitHub docs](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)). It is not "some" runs: it is most of them.
- **Seen:** one line per hour from 28 Nov 18:16 to 30 Nov 14:16 UTC: 6 timed runs in 44 hours (14% of tries), 5 to 10 hours apart.
  Four lines per hour from 14:16 UTC (#25): 1 timed run (16:12 UTC) in the next 3 hours, from about 12 tries. Too early to judge.
- **Why high:** the refresh window is the last 3 hours. At the rate seen, a timed run lands in it about 1 time in 3.
  Without a hand run, most frozen files miss deadline-day team news, for good. A window with no run at all loses the gameweek (R1).
  Step 3e's rebuild does not cover a window with no run: its plan needs a deadline copy (see "Review: rule 5 and step 3e").
- **The "silent" part is done (#32):** a banner shows old data and a missing save. Tests: `test_daily_file_older_than_30_hours_warns`, `test_deadline_passed_without_projection_file_warns`, `test_old_data_shows_the_warning_banner`.
  But the banner shows only when someone opens the page.
- **Action:**
  1. Each deadline: three hand runs, about 23 hours, 2.5 hours and 45 minutes before it (plan item 2 for GW13). Owner: PM.
  2. Count the timed runs per day for 7 days with four lines (to 7 Dec). Owner: Coder or chat.
  3. If the timer stays this weak: make the hand runs a standing routine to GW38. Do not use an outside timer with a GitHub token: a token outside GitHub is a new secret to guard.
- **Done when:** two deadlines in a row get a refresh in the last 3 hours from timed runs alone, or the PM makes the hand runs a standing routine.

### R14 🟠 FPL blocks or changes its API (new 30 Nov 2026)
- **What:** every input comes from FPL's API: players, prices, flags, fixtures, results and FPL's own projection (our benchmark). The API has no key, no public documentation and no promise to stay the same.
  FPL can change a field, an endpoint or the access rules at any time, or block requests from cloud servers. The jobs run on GitHub's servers.
- **Impact: high.** Everything stops. The state at a deadline (prices, flags, news) cannot be fetched later: the API gives only the current state.
  Results can be fetched later while the season runs (the collector fills in finished gameweeks). The past-season source also copies FPL, so it is no independent fallback.
- **How it shows now:**
  - A block or a server error: the collector tries 3 times, then stops, and the run is red. After 30 hours the dashboard banner shows (R12).
  - A renamed or dropped field: silent. The daily file saves the field empty (`collector.py` uses `el.get`). Only `code` has a PROBLEM rule; the set-piece orders give INFO. The deadline copy keeps FPL's full raw answer.
- **Likelihood:** low in a given week. Higher at the season start, when FPL rebuilds the game (step 1.4).
- **Action:**
  1. A field check in step 1's check: PROBLEM when a field the model uses is empty in every row, or the player count falls by more than 10% from the day before. Build it with plan item 5b: one sanity rule for both. Owner: Coder.
  2. If GitHub's servers are blocked: run the collector from another network (a Claude cloud session or a home computer) and push the files. The collector needs only Python and requests. Owner: PM.
  3. Accept: no independent source for the state at a deadline.
- **Done when:** the field check is merged, and a test with a renamed field gives PROBLEM.

## Model

### R4 🔴 The back-test is partly in-sample
- **What:** main's settings were chosen on the back-test rows of past seasons and this season (`points/tune.py`).
  The 15 bucket factors were fitted on past seasons and scored on the same seasons. The luck variance was fitted on the back-test.
  About 20 design choices were made by looking at back-test results. Only the minutes formula uses leave-one-season-out.
- **Why:** the headline (average error 0.99 against FPL's 1.13) is too good. Expect a higher live error and a smaller lead.
  The live record from GW13 is the only clean test. GW1–GW12 of 2026/27 count as seen data.
- **Action (PM):** done (#29). The bar for GW13–GW18 is in `config/bar.json` and `docs/steps/README.md`, dated 30 Nov 2026, before the GW13 results.
- **Action (Coder):** label back-test numbers that chose a setting as "in-sample". Done in the check and the Scoreboard card (#28).
  Open: the back-test view's key numbers have no label (plan item 9; #32 says so).
- **Done when:** the bar is in `docs/steps/README.md`, dated before the GW13 results. Met (#29). Keep the item open until the last label is in.

### R5 🔴 The top end is not the deciding metric
- **What:** variants are judged on the typical error and pick quality (decided 30 Nov 2026). Good. But the typical error is still mostly the many players who score 0–2,
  and pick quality is measured against FPL's top 5 only. FPL is decided by about 30 players and the captain.
- **Evidence:** rotation forwards are projected 9% too low. A top-end challenger is on the roadmap.
  Back-test (#28, in-sample): for 5+ points our average error equals FPL's (4.91). Our lead is in the low bands.
- **Action:** done. Step 4.2 shows our top 20 and captain against FPL's and the best, per gameweek and in total (#28). The bar uses the top 20; the captain total is checked by hand (#29).
- **Done when:** step 4 shows it per gameweek and in total, and R4's bar uses it. Met. Close proposed.

### R6 🟠 Accepted check lines pile up
- **What:** `config/accepted.json` took 2 failing lines in 2 days: minutes 80–90% (until GW15) and rotation forwards' range (until GW20). Both expire: good. The forwards line affects picks.
- **Rule (decided 30 Nov 2026, #29):** max 3 open lines. Renew a line once at most. Never accept a fail that changes the top-20 ranking or the captain, unless a challenger that fixes it runs live.
- **Action:** start the forwards challenger before GW20, so the renewal has live data.

### R7 🟠 All checks are self-graded
- **What:** Claude sessions write the code, the tests and the checks, and review the merges. The risk review is the same model and has the same blind spots.
  "All checks OK" means the system agrees with itself, not that it is right.
- **Keep:** the external yardsticks (FPL's real points, FPL's projection, the season-average baseline).
- **Action:** each gameweek, compare 3 players on the live dashboard with the FPL site: price, flag, next opponent, last gameweek's points (about 2 minutes). Write the result in the watch list.
  The tool is built (#32): the spot check at the end of the Track record tab. The weekly check is a human action, so the item stays open.

### R8 🟠 Scope grows before evidence
- **What:** 79 commits and about 20 step files from 28 to 30 Nov 2026. The roadmap grew on 30 Nov (1.5, 1.6, 4.2–4.4, 7–12). Each setting chosen on the back-test makes R4 worse.
- **Rules:** data that is lost if not saved (for example step 1.6): build any time; merge after the merge check. Analysis steps (4.3, 4.4): allowed, but they do not change main.
  Main runs live from GW13 and cannot change (a project rule). Every model idea is a challenger (max 3). No change to main before GW18.
- **Done when:** the PM confirms the rules in `docs/steps/README.md`. Met (#29). Close proposed.

## Money

### R9 🟠 Free only while the repo is public
- **What:** GitHub Actions on standard runners is free for public repos. A private repo on GitHub Free gets 2,000 minutes a month, and each job is rounded up to a whole minute.
- **Load (updated 30 Nov 2026, #25):** the collector now has 4 tries per hour. If GitHub ran every try: 2,880 collector runs and 2,880 projection runs a month, so 5,760 minutes plus the tests.
  That is nearly 3 times the free minutes. Each run takes 11 to 29 seconds and counts as 1 minute. Today GitHub drops most tries (R12), but the bill follows the runs.
- **Waste:** most projection runs are outside the 24-hour windows and save nothing.
- **Action:** do not make the repo private before the projection job runs only in deadline windows and the timer has fewer lines. Check Streamlit Community Cloud's rules for private repos first.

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

## Review: rule 5 and step 3e (30 Nov 2026)
**Result:** the rule is right in its core, but the plan leaves a choice open after the results and misses the likeliest failure. Four changes for the PM to decide.

**Agreed:** a rebuilt file fills a gap only. It never replaces a saved file, and it uses no data or code from after the deadline.
Same data and same code give the same file (largest gap 0.00000035 points). Every other run on an old deadline stays a back-test, marked in-sample.

**Disagreed (the PM decides; step 3e is the place to build them):**
1. **The choice to rebuild must not come after the results.** Rule 5 fixes the numbers, not the choice.
   Today a gameweek with no file stays "open" in the bar for ever (`scoreboard.bar_total` counts it as "left"). It also drops out of the season totals and the captain total.
   So a skipped rebuild of a bad gameweek keeps the bar open and lifts the totals. Proposal: rebuild every passed deadline with no saved file, by rule.
   A gameweek that cannot be rebuilt counts as a fail in the bar, once its results are saved.
2. **"The code that was live at the deadline" needs one meaning.** Step 3e takes it from the deadline copy's meta: the collector's commit at its last run.
   That can be hours before the deadline, and the merge check allows a merge after it. Proposal: live code = the newest commit on `main` before the deadline, from git.
   It also gives the code of older files, with no list by hand. In the meta, write the commit of the checkout (`git rev-parse HEAD`), not `GITHUB_SHA`:
   the projection job checks out the newest `main`, and `GITHUB_SHA` is the newest commit when the event started.
3. **A rebuild without a deadline copy also meets rule 5.** Step 3e stops when the deadline copy is missing. But that is the likeliest failure: the timer skips the whole window (R12), so neither file exists.
   The daily files saved before the deadline meet the rule. FPL's number in the live record already comes from the newest list before the deadline, so the comparison stays fair.
   Proposal: fill mode uses `as_of` = the deadline. The meta records the data age (deadline minus the newest input's save time). The Track record shows "rebuilt, data N h old". Old data can only make main look worse.
4. **Run the old code on the repo as it was at that commit** (code and data together), with `as_of` = the deadline. Then old code never reads newer files, and the stop "old code cannot read today's data" goes away.

**Smaller:** the rebuild job shares the group `collect-data`. A new timed run can cancel a pending rebuild (R2). It shows as "cancelled": start it again, or use `queue: max`.

## Review log
| PR | Change | Effect on the register |
|---|---|---|
| #23 | Step 1.6: set-piece takers in the daily file | Saves data that is lost if not saved. A dropped order field gives INFO only (R14). |
| #24 | The register, the deadline freeze, the PR template's Risks section | Version 1.1. The freeze is replaced in this version. |
| #25 | Collector timer: four lines per hour | R12: no clear gain yet. R9: load up to 4×. R2: more pending runs can be cancelled. |
| #26 | Exact package versions | Closes R3. |
| #27 | One plan for steps and risks; step file 4.2 | Plan line 5a lists R2: step 3e alone does not reduce it (see R2). |
| #28 | Step 4.2: the live scoreboard | R5's measure built. R4's label on the scoreboard. Found: a missing gameweek stays "open" in the bar (review point 1). |
| #29 | The bar for GW13–GW18, accepted-line and scope rules | R4, R5 and R8: "Done when" met. R6: rule set. |
| #30 | Merge check replaces the deadline freeze | Standing rule replaced here. Two proposals: name the empty package files, add a dry-run command. |
| #31 | Three spheres; step 3e planned | See "Review: rule 5 and step 3e". |
| #32 | Data age, warning banner, spot check (merged after the request; reviewed too) | R12: the "silent" part done. R7: tool built. R4: one label open. |

## Sources
- GitHub Actions billing: https://docs.github.com/en/billing/concepts/product-billing/github-actions
- GitHub concurrency groups (one pending run, `queue`): https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency (read 30 Nov 2026)
- GitHub timed runs can be dropped under high load, and `GITHUB_SHA` per event: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows (read 30 Nov 2026)
- Run counts: the Actions run list of `collect.yml` and `projections.yml` (GitHub API, 30 Nov 2026, 17:15 UTC).
- Deadlines: `data/daily/2026-11-30-season.json.gz`
- The rest: this repo at `e235b43` (`docs/steps/README.md`, `config/`, `.github/workflows/`, `src/fpl/collect/`, `src/fpl/model/points/save.py`, `src/fpl/record/scoreboard.py`).
