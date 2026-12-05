# Step 3e: The spheres in code

**Result:** the model stops depending on the save job's clock. Every saved file records the code that made it, and every missing live save is made again, by rule, from the code and data of that time.

**Status:** Built (30 Nov 2026). Planned the same day, and changed after the risk review (`docs/risks.md`, "Review: rule 5 and step 3e"): all four points accepted.
Done after compare mode passes on the first real saved file (watch list). Three changes to accept: see "Changes to accept" at the end.
Build any time. It touches the hourly jobs, so the merge check applies: merge after the GW13 deadline (Tue 1 Dec 2026, 18:30 UTC), or before it only after a dry run of the save job passes.
Build it before the save-job safety (plan item 5b).

**Depends on:** step 1 (deadline copies), step 2 (`as_of`), step 3d (`save.py`, `engine.projections`), step 4 and step 4.2 (the live record and the bar). Only their Outputs, as their files describe them.

## Why
- CLAUDE.md, "Three spheres": data, model and tracking do different jobs. Each must change without stopping the others.
- One tie is left. The live record holds only the files the save job wrote before each deadline. If that job fails in the 24 hours before a deadline, the gameweek is lost for the live test (risks R1, R2, R12).
- The likeliest failure is that GitHub skips every timed run in the window (R12). Then no deadline copy and no projection file exist.
- The model is deterministic. Two runs with the same data and code differed by at most 0.00000035 points, and the ranges were the same (30 Nov 2026).
  So the code and data of a commit are enough to make the file again.
- Build now or later: rule 2 (cheap, one rule for every saved file and every missing one).

## Rule 5 (CLAUDE.md), as changed 30 Nov 2026
1. **Every passed deadline with no saved file is rebuilt, by rule.** No choice after the results. A gameweek that cannot be rebuilt counts as a fail in the bar, once its results are saved.
2. **Live code = the newest commit on `main` before the deadline** (first parent, committer time, from git).
3. **A rebuild needs no deadline copy.** It uses whatever that commit holds: daily files, results, a deadline copy if one exists. The meta records how old the newest input was.
4. **The rebuild runs that commit's code on that commit's data** (a separate checkout), with `as_of` = the deadline. Old code never reads newer files, and nothing from after the deadline exists in the checkout.

## Five chunks

### 1. Boundary test (no change to the jobs)
A new test, `tests/test_spheres.py`. It reads the imports of each file with `ast` (it runs no code). It fails when:
- `src/fpl/collect/`, `src/fpl/load/` or `src/fpl/past/` imports `src.fpl.model`, `src.fpl.record`, `src.fpl.stats` or `app`.
- `src/fpl/model/` imports `src.fpl.record`, `src.fpl.stats` or `app`.
- Any file under `src/` imports `app`.
`src.fpl.accepted` is allowed everywhere. A scan on 30 Nov 2026 found no break. A second test proves that the check fails on a bad import (a hand-made file in a temporary folder).

### 2. Code version in every saved meta file
- The deadline copy's `meta.json` (collector) and each projection's `gwNN.meta.json` (save job) get a new field, `code_version`.
- Value: the commit of the job's checkout (`git rev-parse HEAD`), else `"unknown"`. Not `GITHUB_SHA`: the projection job checks out the newest `main`, and `GITHUB_SHA` is the commit when the event started.
- The collector stays standard library + requests (`subprocess` is standard library).
- Files saved before this step are frozen: do not edit them. Their code version comes from git when it is needed (chunk 3).

### 3. Rebuild: a command and a job
`python -m src.fpl.model.points.rebuild --mode fill|compare [--gameweek N] [--variant main]`
- **Live commit** of gameweek N: the newest commit on `main` (first parent) with a committer time before N's deadline.
- **How it runs:** check the live commit out in a separate folder (`git worktree`). Run that checkout's own code on that checkout's own `data/`,
  in a separate Python process, with `as_of` = the deadline. Use the checkout's `config/variants.json` for the variants and their settings.
- **fill mode:** for every passed deadline from each variant's start gameweek with no file in `data/projections/<variant>/` and none in `data/rebuilt/<variant>/`.
  With `--gameweek`, only that one. Write `data/rebuilt/<variant>/gwNN.csv.gz` and `gwNN.meta.json`.
  The meta holds the saved file's fields (variant, role, gameweek, deadline time, settings, ranges, confidence), plus `rebuilt: true`, `as_of`, `code_version` (the live commit),
  `has_deadline_copy`, `data_age_hours` (the deadline minus the newest input's save time) and `rebuilt_at`.
  Never write to `data/projections/`. Never overwrite a rebuilt file. If the old code fails: write nothing, print PROBLEM with the reason.
- **compare mode** (a saved file exists): rebuild it from the commit in its meta (older files: the newest `main` commit before its `saved_at`), with `as_of` = its `saved_at`.
  Compare with the saved file. Print the largest gap per column. Write nothing.
- **The job:** `.github/workflows/rebuild.yml`, started by hand (`workflow_dispatch`, inputs: mode, gameweek (empty = all gaps), variant). It needs the full git history (`fetch-depth: 0`).
  Same concurrency group as the collector (`collect-data`). A new timed run can cancel it while it waits: start it again (plan item 5b adds `queue: max`). It is the only writer to `data/rebuilt/`.

### 4. The Track record reads rebuilt files
- For a gameweek with no saved file, the live record scores the rebuilt file when its meta shows rule 5: `rebuilt: true`, `as_of` = the deadline, and `code_version` = that gameweek's live commit.
- Each live row gets `source` (`saved` or `rebuilt`) and `data_age_hours` (empty for saved files). The scoreboard and the dashboard show "rebuilt, data N h old".
- A rebuilt file that does not meet the rule is not scored. The check prints INFO with the reason.
- **The bar (step 4.2):** a gameweek whose deadline passed and whose results are saved, with neither a saved nor a scored rebuilt file, counts as a fail. Today `scoreboard.bar_total` counts it as "left".
- **The dashboard banner** (`app/freshness.py`, rule 2, #32): a passed deadline with a scored rebuilt file is not a warning.
  A passed deadline with neither file stays a warning, with the fix: "run Actions › Rebuild projections".

### 5. A dry-run command
Add `--now` (a UTC time) and `--data-dir` to `python -m src.fpl.model.points.save` and `python -m src.fpl.collect` (risk review, 30 Nov 2026).
Then the merge check's dry run is one command on a copy of `data/`, with the clock inside a deadline window. Describe it in `docs/how-it-works.md`.

## Outputs (contract)
- `code_version` in both meta files (new files only).
- `src.fpl.model.points.rebuild`: `rebuild(mode, gameweek=None, variant=None, repo_dir=...)`; returns the report lines. `live_commit(deadline, repo_dir)`.
- `data/rebuilt/<variant>/gwNN.csv.gz` + `gwNN.meta.json`: the same columns as `data/projections/`.
- Step 4's live tables: new columns `source` and `data_age_hours`. Step 4.2's bar: a missing gameweek with results counts as a fail.
- `--now` and `--data-dir` on the save job and the collector.

## Package
- `src/fpl/model/points/rebuild.py`, `.github/workflows/rebuild.yml`; small changes in `src/fpl/collect/collector.py`, `src/fpl/model/points/save.py`, `src/fpl/record/` and `app/freshness.py`.
- `tests/test_spheres.py`; rebuild tests in `tests/model/points/` (a small git repo in a temporary folder); record tests in `tests/record/`.

## Done when
- [x] The boundary test passes, and a test proves that it fails on a bad import. (`tests/test_spheres.py`: 5 kinds of break in hand-made files.)
- [x] New meta files hold `code_version`, the checkout's commit. A test proves it. (One test for each meta file; the dry run shows it on real data.)
- [x] `live_commit` picks the newest first-parent commit before a deadline. A test with a hand-made git history proves it, also with a commit one second after the deadline. (Also: a commit exactly at the deadline, and a newer commit on a merged branch.)
- [x] Fill mode in a hand-made git repo: it fills every gap and only gaps, without and with a deadline copy, and records `data_age_hours`. It never touches `data/projections/`. (Real history too, scratch clone: GW13 from `776369f`, no deadline copy, data 38 h old.)
- [x] Compare mode on the newest real saved file (a scratch copy of the repo): the largest gap in `xpts` is at most 0.000001 points, and the range columns are equal. The pull request prints both.
  No real saved file existed when this was built (the GW13 window opened at 18:30 UTC). Done on a save made at real time in a scratch clone: largest `xpts` gap 0.00000028, ranges and labels equal. Run it again on the first real file (watch list).
  First real file, GW13 (1 Dec 2026, Actions run 46719422436): `xpts` gap 0.00000033 (OK), but the ranges differ (`xpts_sd` up to 0.44, p10 to p90 by 1 to 2 points).
  Cause: the save did not record the model's clock, and compare used `saved_at`. Step 3e.1 (built 1 Dec 2026) records it (`model_clock`); compare now gives GW13's ranges INFO, not PROBLEM.
  This line is ticked when compare passes on GW14's file, the first with a model clock (watch list).
  Done 5 Dec 2026: GW14's file (commit `db1d873`, model clock 2026-12-05T10:38:04Z, both from its meta). Actions run 47513989449: "OK … every column matches". Step 3e is done.
- [x] The Track record scores a valid rebuilt file as `rebuilt`, leaves out one with another commit (INFO), and the bar counts a gameweek with results and no file as a fail. Tests prove each.
- [x] The dry run in the pull request uses the new `--now` and `--data-dir`.
- [x] All tests pass. The step 3d, step 4 and step 1 checks still report "all checks OK". (711 tests with the job's packages; the three checks on 30 Nov 2026.)
- [x] `docs/how-it-works.md`, the status table, CLAUDE.md's data section and the step 4.2 file are updated.

## How to check
`python -m src.fpl.model.points.rebuild --mode compare --gameweek <newest saved>`. It reports OK when the gaps are within the limit.
After a deadline with no saved file: run the job in fill mode, then the step 4 check shows the gameweek as "rebuilt".

## Edge cases
- The deadline copy was refreshed after the last projection save. Compare mode uses the projection's `saved_at` and commit.
- No run at all in the window: no deadline copy. Fill mode uses the daily files at the live commit; `data_age_hours` can be 15 or more.
- The old code fails on its own data (a bug at that time): no file, PROBLEM, and the gameweek counts as a fail. Do not patch old code.
- A merge just before a deadline: the live commit is the merge if it is first on `main` before the deadline. That is the code a save at the deadline would have run.
- A double gameweek: the rebuilt file has the same rows per player as a saved one.
- Two variants: each uses its settings from the live commit's `config/variants.json`, from its own start gameweek.
- The rebuild job and the collector at the same time: the shared concurrency group stops it; a cancelled run is started again.

## Changes to accept (built 30 Nov 2026)
1. **Compare mode replays the save with no `as_of`.** The plan said `as_of` = the file's `saved_at`. But step 2 counts a gameweek's results only from the next deadline.
   So `as_of` = a time before the deadline hides the last gameweek's results. Seen on the dry run's data: with `as_of` = 1 Dec 17:00, the newest results are GW11; with no `as_of` and with `as_of` = the deadline, GW12.
   The save job reads with no `as_of` (every file in its checkout). So compare mode runs the commit's code with no `as_of`, on that commit's data, and sets the model's clock (`pd.Timestamp.now`) to `saved_at`.
   The clock matters: team ratings decay with time. A gap of 60 seconds moved `xpts` by up to 0.0000015 points; 1 hour by 0.000088.
   Fill mode keeps `as_of` = the deadline, as rule 5 says.
   Changed by step 3e.1 (1 Dec 2026): `saved_at` is the write time, later than the model's run, and the model read the clock four times. So the ranges did not replay (GW13).
   Now the save fixes one model clock and records it (`model_clock`); compare sets the model's clock to it. Files saved before step 3e.1 still use `saved_at`, and their ranges give INFO.
2. **Where git has no full history (a shallow clone), the Track record cannot check a rebuilt file's commit.** Then the meta's `code_version` counts, and the check says "not checked here".
   Else a valid rebuilt gameweek would count as a fail on such a host. The record check in a full checkout (Actions, Code sessions) checks it. The dashboard banner checks only `rebuilt` and `as_of`.
3. **A shared module, `src/fpl/version.py`** (standard library only), gives the code version to the collector and the save job. It is on the job path; CLAUDE.md's merge-check list names it.
