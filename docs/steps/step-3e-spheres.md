# Step 3e: The spheres in code

**Result:** the model stops depending on the save job's clock. Every saved file records the code that made it, and a missing live save can be made again from the frozen data.

**Status:** Planned (30 Nov 2026). Build any time. It touches the hourly jobs, so the merge check applies: merge after the GW13 deadline (Tue 1 Dec 2026, 18:30 UTC), or before it only after a dry run of the save job passes.
Build it before the save-job safety (plan item 5b).

**Depends on:** step 1 (deadline copies), step 2 (`as_of`), step 3d (`save.py`, `engine.live_inputs`, `engine.project`), step 4 (the live record). Only their Outputs, as their files describe them.

## Why
- CLAUDE.md, "Three spheres": data, model and tracking do different jobs. Each must change without stopping the others.
- One tie is left. The live record holds only the files the save job wrote before each deadline. If that job fails in the 24 hours before a deadline, the gameweek is lost for the live test (risks R1, R2).
- The model is deterministic. Two runs with the same data and code differed by at most 0.00000035 points, and the ranges were the same (30 Nov 2026). So the frozen data plus the code version is enough to make the file again.
- Build now or later: rule 2 (cheap, one rule for every saved file). The code version of older files can be found in git history, but only by hand.

## Four chunks

### 1. Boundary test (no change to the jobs)
A new test, `tests/test_spheres.py`. It reads the imports of each file with `ast` (it runs no code). It fails when:
- `src/fpl/collect/`, `src/fpl/load/` or `src/fpl/past/` imports `src.fpl.model`, `src.fpl.record`, `src.fpl.stats` or `app`.
- `src/fpl/model/` imports `src.fpl.record`, `src.fpl.stats` or `app`.
- Any file under `src/` imports `app`.
`src.fpl.accepted` is allowed everywhere. A scan on 30 Nov 2026 found no break. A second test proves that the check fails on a bad import (a hand-made file in a temporary folder).

### 2. Code version in every saved meta file
- The deadline copy's `meta.json` (collector) and each projection's `gwNN.meta.json` (save job) get a new field, `code_version`.
- Value: `GITHUB_SHA` when it is set (GitHub Actions), else `git rev-parse HEAD`, else `"unknown"`. The collector stays standard library + requests.
- Files saved before this step are frozen: do not edit them. For each of them, find the code version in git history (the commit that the job checked out: the data commit's parent, or the Actions run's head commit).
  Write the list in this file, under "Code versions of older files". Never write it into `data/`.

### 3. Rebuild: a command and a job run by hand
`python -m src.fpl.model.points.rebuild --gameweek N --variant main --mode compare|fill`
- **as_of:** the deadline copy's `saved_at` for that gameweek (the newest data saved before the deadline). In compare mode: the saved file's own `saved_at`.
- **Code version:** the one in the deadline copy's meta (the code that was live). For older files: the list in chunk 2.
  If it is not the current code, the job checks that commit out in a separate folder and runs it there on today's `data/`.
  If the old code cannot read today's data, stop and print PROBLEM. Do not patch old code (step 1.4 has the same risk).
- **compare mode** (a saved file exists): build the table again and compare it with the saved file. Print the largest gap per column. Write nothing.
- **fill mode** (the deadline passed and no saved file exists): write `data/rebuilt/<variant>/gwNN.csv.gz` and its meta.
  The meta holds `rebuilt: true`, `as_of`, `code_version`, `rebuilt_at`, and the same fields as a saved file's meta.
  Never write to `data/projections/`. Never overwrite a rebuilt file. Without a deadline copy: no rebuild; print PROBLEM (the live record cannot use it).
- **The job:** `.github/workflows/rebuild.yml`, started by hand only (`workflow_dispatch`, inputs: gameweek, variant, mode). Same concurrency group as the collector (`collect-data`). It is the only writer to `data/rebuilt/`.

### 4. The Track record reads rebuilt files
- For a gameweek with no saved file, the live record scores the rebuilt file, when it meets rule 5 of "Three spheres" (CLAUDE.md): the code version that was live at the deadline, and `as_of` before the deadline.
- Each live row gets a `source` column: `saved` or `rebuilt`. The scoreboard and the dashboard show the mark.
- The dashboard's banner (`app/freshness.py`, rule 2, 30 Nov 2026) warns for each passed deadline with no file in `data/projections/main/`.
  Change the line for a gameweek with a rebuilt file that meets the rule: "rebuilt", not "no saved projection file".
- A rebuilt file that does not meet the rule is not scored in the live record. The check prints INFO with the reason.

## Outputs (contract)
- `code_version` in both meta files (new files only).
- `src.fpl.model.points.rebuild`: `rebuild(gameweek, variant, mode, data_dir)`; returns the report lines.
- `data/rebuilt/<variant>/gwNN.csv.gz` + `gwNN.meta.json`: the same columns as `data/projections/`.
- Step 4's live tables: a new column `source` (`saved` or `rebuilt`).

## Package
- `src/fpl/model/points/rebuild.py`, `.github/workflows/rebuild.yml`, small changes in `src/fpl/collect/collector.py`, `src/fpl/model/points/save.py` and `src/fpl/record/`.
- `tests/test_spheres.py`; rebuild tests in `tests/model/points/`; record tests in `tests/record/`.

## Done when
- [ ] The boundary test passes, and a test proves that it fails on a bad import.
- [ ] New meta files hold `code_version`. A test with a fake `GITHUB_SHA` proves it.
- [ ] Compare mode on the newest saved file in a copy of `data/`: the largest gap in `xpts` is at most 0.000001 points, and the range columns are equal. The pull request prints both.
- [ ] Fill mode in a copy of `data/` with that saved file removed: the rebuilt file equals the saved file (same rule).
- [ ] A test proves that the Track record scores a rebuilt file with the right code version as `rebuilt`, and leaves out one with another code version.
- [ ] Code versions of older files: the list below is filled in.
- [ ] All tests pass. `python -m src.fpl.model.points.check` still reports "all checks OK".
- [ ] `docs/how-it-works.md`, the status table and CLAUDE.md's data section are updated.

## How to check
`python -m src.fpl.model.points.rebuild --gameweek <newest saved> --variant main --mode compare`. It reports OK when the gaps are within the limit.

## Edge cases
- The deadline copy was refreshed after the last projection save. Compare mode uses the projection's `saved_at`, fill mode the deadline copy's.
- A double gameweek: the rebuilt file has the same rows per player as a saved one.
- Two variants: fill and compare work per variant; each uses its own settings from the code version's `config/variants.json`.
- The rebuild job and the collector at the same time: the shared concurrency group stops it.

## Code versions of older files
To fill in by the build.
| File | Saved at | Code version | How found |
|---|---|---|---|
