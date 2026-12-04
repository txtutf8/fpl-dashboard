# Step 4.5.1: The projection under the points

**Result:** during a live gameweek, "Your team" shows each player's projection for that gameweek under his points so far, and the line above the squad compares the two totals.

**Status:** Built (4 Dec 2026). Dashboard only (`app/`): not on the hourly jobs' path. 20 new tests with hand-made live answers and hand-made files.
Scratch run on FPL's real GW13 answer (4 Dec 2026, 08:06 UTC), a hand-made team and the saved GW13 file: 11 of 11 finished, 51 points, projection 54.9.
Done after the check by hand during GW14 (watch list). Seven changes to accept (below).

**Depends on:** step 4.5 (your points so far, `src.fpl.live.team_so_far`), step 3d (the saved projections), step 3e (rebuilt files). Only their Outputs.

## Why
- Asked 3 Dec 2026: see at a glance which players beat their projection this week, and which did not.
- It shows the model's numbers next to real points every gameweek, not only in the Track record.

## What it shows
- **Under each player's points so far:** "proj 5.2", in the muted colour. The note of step 4.5 ("×2 · finished") stays.
- **The projection is the saved one:** `data/projections/main/gwNN.csv.gz`, saved before that gameweek's deadline. Reason: it is the number the Track record judges, and nothing after the deadline changes it.
  No saved file: the rebuilt file (rule 5), marked "rebuilt". Neither: "–".
- **The same multiplier as the points:** the captain's projection ×2 (×3 with Triple Captain: step 4.5 already reads the multiplier from FPL's picks); a bench player's own projection. A double gameweek: the sum of his matches' rows.
- **A player with no match:** "no match", as now; no projection.
- **The line above the squad** adds the projection of the same players: "GW13 so far: 38 points (provisional), 7 of 11 players' matches finished. Their projection: 33.5."
  Only players whose every match has finished count on both sides, so the two numbers compare like with like.
- **No good or bad colour.** Above or below the projection is a miss, not a win. Reason: step 5.2's rule (direction colours only, never lime or pink).
- **A Free Hit week:** the table shows another squad (step 4.5's rule): no projections then, as now for the points.

## Not in this step
- The model team tab. Its file already holds each player's projection; the same column can follow later if wanted.
- A new score or a new check. The Track record (step 4) stays the judge.

## Done when
- [x] Tests with hand-made live answers and a hand-made saved projection file: the projection under the points, ×2 for the captain, a bench player's own, a double gameweek's sum, "no match", "–" with no file, "rebuilt" with a rebuilt file.
      (`tests/app/test_app_projected.py`: the GW14 world of `tests/live/fake_live.py`, and hand-made files in step 2's fake season.)
- [x] The line's two totals use the same finished players. (`test_the_lines_two_totals_use_the_same_finished_players`: the set is worked out again in the test, from step 4.5's rows.)
- [x] A phone screenshot (390 px) during a live gameweek: hand-made team, no real team ID. (`docs/img/step-4.5.1-your-team-390.png`: FPL's real GW13 answer, the saved GW13 file, a made-up squad, team ID 999999999.)
- [x] `docs/how-it-works.md`, `docs/design.md` and the status table updated.
- [ ] After the merge (watch list): during GW14, the "proj" numbers match `data/projections/main/gw14.csv.gz` for 3 players, the captain ×2.

## Changes to accept (4 Dec 2026)
1. **The line keeps step 4.5's points and adds the finished players' own totals.** While matches are left: "GW14 so far: 30 points (provisional), 5 of 11 players' matches finished. The 5 finished players: 3 points, projection 7.0."
   When every match has finished, the two sets are the same, so the line reads as the plan: "… 11 of 11 players' matches finished. Their projection: 54.9."
   Why: step 4.5's 30 points include FPL's live points of matches that are still on (edge case D7). The plan's example would compare them with the finished players' projection only. Changing the 30 would change step 4.5's line.
2. **"His matches" are the matches FPL lists for him now.** The projection sums the file's rows of those matches only. A match postponed after the deadline drops out with its row; a player left with no match shows "no match" and no projection.
   Why: the points come from the same live list, so both sides cover the same matches. Step 4 leaves such a player out of the record (D2); a cell cannot leave him out, so it drops the row.
3. **The file is the one the Track record scores, by step 4's own functions** (`src.fpl.record.rows.saved_files` and `rebuilt_files`): a saved file only if its meta proves a save before the deadline. A saved file that is not proven gives "–", and it also blocks a rebuilt file (step 4: a rebuilt file never replaces a saved file).
4. **The line says what is missing:** "No projection was saved before the GW14 deadline." with no file, "The saved projection did not load." when the file cannot be read (no details on the team card, as step 4.5's team line). Each player then shows "proj –". A rebuilt file: "projection 7.0 (rebuilt file)" in the line, "proj 2.4 · rebuilt" in the cell.
5. **Before the first of your players' matches has finished, the line adds nothing.** A player with no match counts as finished in step 4.5 ("1 of 11"), but he adds 0 on both sides, so there is nothing to compare.
6. **A player missing from the file adds 0 to the projection total**, and his cell shows "proj –". It is rare: the file holds every player FPL listed before the deadline.
7. **The Free Hit line adds the projection of the Free Hit squad**, by the same rule (the line counts that squad). The table shows the squad that comes back, so it has no "proj", as the plan says.

## Found while building (not changed here)
- **Fixed 4 Dec 2026 in the next pull request** (on top of this one): every part of the page goes through `show_in`, which skips empty text. Edge case E36.
- **"Your team" stops with an error when none of your 15 players is flagged** (since step 6a, 2 Dec 2026). `app/streamlit_app.py` calls `st.html(R.flag_alerts(...))`; with no flagged player the text is empty, and Streamlit 1.67 refuses an empty `st.html` ("The `body` parameter is required").
  The page stops there: the Model team and Track record tabs come after it, so they do not show either.
  The scratch run showed it with a squad of available players. The tests do not show it: the pitch test's squad holds a flagged player, and the other page tests' squads hold players step 2 does not know, so the advice stops before the alerts. Fix (one line and a test, in its own pull request): call `st.html` only when the text is not empty.

## What can go wrong, and how it shows
- **The saved file is missing** (a missed save): "–" or "rebuilt" shows. The Track record already counts that gameweek as a fail.
- **Points and projection use different players:** the totals would not compare. The test checks the same finished players on both sides.

## Edge cases (groups D and E of `docs/edge-cases.md`)
- D15 (new): a match postponed after the deadline, under your points: the row drops out. Test: `test_no_match_shows_no_projection_also_when_the_file_had_his_postponed_match`.
- E21 (step 4.5's chips and captain): the projection takes the same multiplier as the points. Tests: captain ×2, Triple Captain ×3, Bench Boost adds the bench on both sides of the line.

## Risks
- None touched. Dashboard only; it reads saved files and changes none.
