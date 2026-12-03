# Step 4.5.1: The projection under the points

**Result:** during a live gameweek, "Your team" shows each player's projection for that gameweek under his points so far, and the line above the squad compares the two totals.

**Status:** Planned (3 Dec 2026). Dashboard only (`app/`): not on the hourly jobs' path. Small: it can be built next to step 6b.1.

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
- [ ] Tests with hand-made live answers and a hand-made saved projection file: the projection under the points, ×2 for the captain, a bench player's own, a double gameweek's sum, "no match", "–" with no file, "rebuilt" with a rebuilt file.
- [ ] The line's two totals use the same finished players.
- [ ] A phone screenshot (390 px) during a live gameweek: hand-made team, no real team ID.
- [ ] `docs/how-it-works.md`, `docs/design.md` and the status table updated.

## What can go wrong, and how it shows
- **The saved file is missing** (a missed save): "–" or "rebuilt" shows. The Track record already counts that gameweek as a fail.
- **Points and projection use different players:** the totals would not compare. The test checks the same finished players on both sides.

## Risks
- None touched. Dashboard only; it reads saved files and changes none.
