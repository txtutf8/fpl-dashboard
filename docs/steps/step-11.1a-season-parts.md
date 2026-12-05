# Step 11.1a: Season points by part

**Result:** every player's FPL points per gameweek, split into eight parts from FPL's own breakdown, so the build-up screen (step 11.1e) can show what he really scored a week.

**Status:** Built (5 Dec 2026). Real data: 8,588 rows, GW1 to GW13; 0 rows whose parts differ from FPL's points; the season equals FPL's total for 677 of 677 players (the GW14 deadline copy); 0.5 s.
Eight changes to accept: `docs/how-it-works.md`, "Step 11.1a", "Changes to accept". Planned 5 Dec 2026 as the first lean electric step (`docs/design.md`, decision 10 of "Lean electric: decisions on the open points"). No screen.
Not on the hourly jobs' path: the code goes in `src/fpl/record/` (tracking), which the hourly jobs do not run.

**Depends on:** step 1 (the results files `data/gameweeks/gwNN.json.gz`, with FPL's `explain` per player), step 2 (its rule for when a results file counts, with `as_of`). Only their Outputs.

**Decisions it builds** (`docs/design.md`): "Data the lean screens need", first row.

In this file "decision N" is a lean decision (`docs/design.md`, "Lean electric: decisions on the open points", 5 Dec 2026); "Forecast decision N" is one of "Decisions on the open points (PM, 4 Dec 2026)".

## Why
- The build-up screen (picture `16-advanced-build-up`) puts what he really scored a week next to each part of next match's forecast. No table holds the season by part today.
- FPL's own breakdown is the source: its parts add up to FPL's points. Checked 5 Dec 2026: 8,588 rows (GW1 to GW13), 0 rows where the parts differ from `total_points`.

## What it builds
| Chunk | What it does | Why it is necessary |
|---|---|---|
| 1. The map of FPL's items to parts | One table in the code: each `identifier` in `explain` → one part (below). | One place to change when FPL adds a rule |
| 2. `parts.table(as_of=None, data_dir=...)` | One row per player per gameweek: `player_id`, `gameweek`, `fixtures` (1, or 2 in a double), the eight parts, `other`, `total` | The week-by-week source |
| 3. `parts.season(as_of=None, data_dir=...)` | One row per player: the sums of the eight parts and `total`, `weeks` (gameweeks with a row), `weeks_played` (minutes above 0) | The season figures and "a week this season" (sum ÷ weeks) |
| 4. A check line | `python -m src.fpl.record.check` prints one line: rows, gameweeks, and the parts against FPL's points | Proof that the table is right, every run |

The eight parts and FPL's items (the 13 items seen in GW1 to GW13 on 5 Dec 2026):

| Part | FPL's `identifier` |
|---|---|
| `playing` | `minutes` |
| `goals` | `goals_scored` |
| `assists` | `assists` |
| `clean_sheets` | `clean_sheets` |
| `saves` | `saves`, `penalties_saved` |
| `defending` | `defensive_contribution` |
| `bonus` | `bonus` |
| `points_lost` (0 or less) | `goals_conceded`, `yellow_cards`, `red_cards`, `own_goals`, `penalties_missed` |
| `other` | any item not in this map (FPL added a rule): kept, never dropped |

## Rules
- **The parts add up.** In every row, the eight parts plus `other` equal FPL's `total_points` for that gameweek. A test checks it on hand-made files; the check line checks it on real data.
- **The season equals FPL's total.** For each player, `parts.season(...).total` equals `total_points` in the newest deadline copy (players FPL lists today). The check prints the count that match.
- **`as_of`:** a gameweek counts only when step 2's results table counts it at that time. No look-ahead.
- **A double gameweek:** both matches' items add into the one row; `fixtures` = 2.
- **An unknown item:** goes to `other`, and the check prints PROBLEM with its name. The dashboard shows `other` as its own row only when it is not 0.
- **No new data file.** The table is made from the saved results each time. Nothing is written to `data/`.
- **Speed:** under 5 seconds for 13 gameweeks on the build machine (the app loads it in the background, step 11a's way).

## Done when
- [x] `parts.table` and `parts.season` return the columns above, for hand-made files with every one of the 13 items, a double gameweek, a blank gameweek, and an unknown item.
- [x] Tests: the parts add up in every row; `points_lost` is 0 or less; a double gameweek sums both matches; an unknown item goes to `other`; `as_of` leaves out a gameweek saved later.
- [x] On real data: every row adds up (8,588 rows for GW1 to GW13 on 5 Dec 2026, more by the build); the season equals FPL's `total_points` for every player FPL lists. Write the counts in the pull request.
- [x] The check line is OK on real data; a test proves it prints PROBLEM for an unknown item.
- [x] `tests/test_spheres.py` still passes: nothing in spheres 1 and 2 imports the new module.
- [x] `docs/how-it-works.md` (a short section with a Mermaid flowchart), `docs/edge-cases.md` (F47, F48) and the status table are updated.

## How to check
- `python -m pytest -q tests/record`
- `python -m src.fpl.record.check`: the new line reads like "Season points by part: 8,588 rows, GW1–GW13, parts equal FPL's points in every row; season equals FPL's total for 675 of 675". No PROBLEM.

## Edge cases (group F of `docs/edge-cases.md`)
F47 (a new item in FPL's breakdown), F48 (a double gameweek in the season parts). Also F40 (a gameweek left out) and step 11a's rule that a gameweek with no results file has no row.

## What can go wrong, and how it shows
- **FPL adds a scoring rule:** its points go to `other`; the check prints PROBLEM with the item's name. The build-up screen shows an "Other" row until the map has the item.
- **A results file is missing:** that gameweek has no row; `weeks` is lower, so "a week this season" stays a true average of the weeks counted.

## Out of scope
- Any screen (step 11.1e draws it). The next match's forecast by part: step 3d and step 5's panel have it.
- Writing a file to `data/`.

## Every lean step (decision 10, 5 Dec 2026)
This step has no screen, so no picture and no screenshot. The other rules hold: hand-made data in the tests (no real team ID anywhere); a filled Risks section; the pull request names each choice and its reason.

## Risks
R7 (self-graded checks: the check compares with FPL's own total, a source the model did not write). Closes nothing.

## How to revise
The map can gain items (a new FPL rule) without a change to the Outputs. A new part is a change of Outputs: update this file first, then step 11.1e.
