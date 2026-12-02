# Step 4.5: This gameweek so far (a provisional score, read live)

**Result:** while a gameweek is played, the Track record tab shows how the model's saved projections are doing, match by match, and the "Your team" tab shows your points so far.
Everything is read live from FPL and marked "provisional". Nothing is saved. The official score stays the locked gameweek file.

**Status:** Planned (2 Dec 2026). Before step 6a, so it is live for GW14's matches (Sat 5 – Sun 6 Dec). Dashboard only: not on the hourly jobs' path.

**Decision (2 Dec 2026):** a live, provisional view for the Track record and your team, so feedback comes as each match ends and not a week later.
The model does not use these live numbers. Reasons: no decision waits on them (the next deadline always sees the full gameweek: 39 hours or more after the last match, GW13 to GW23);
FPL keeps the final numbers for the whole season, so nothing is lost; and a half-played gameweek in the model would show 0 minutes for every player whose match has not started.

**Depends on:** step 4 and 4.2 (the scoreboard's rules), step 3d (the saved deadline projections), step 1.8 (your team), step 5 (the dashboard). Only their Outputs.

## Inputs (FPL, public, no login)
- `event/{gw}/live/`: each player's points and stats so far in the current gameweek.
- `fixtures/?event={gw}`: which matches have started, finished (`finished_provisional`) and are locked (`finished`).
- The saved deadline projections for this gameweek (`data/projections/main/gwNN.csv.gz`), as the live record (step 4) uses them.
- Your team's picks at this deadline (step 1.8 already reads them).

## Three chunks

### 1. Read live (sphere 1: `src/fpl/live/`, new)
- Fetch the two endpoints with `requests`, the same way as step 1.8 (fixed error messages; answers kept 10 minutes). No file is written.
- Only during a live gameweek: from the deadline until FPL marks the gameweek finished and checked. Before and after, the cards say nothing and fetch nothing.

### 2. Score so far (sphere 3: `src/fpl/record/live.py`, new)
- Count only players whose every match this gameweek has finished (`finished_provisional`). A player whose match has not started or is still on is left out, never counted as 0.
  A double gameweek counts when both matches have finished.
- With step 4.2's own rules on that set: the typical error and average error (ours, FPL's `ep_next` saved at the deadline, the season-average rule), the top 20 so far, the captain so far.
- Always say how much is in: "6 of 10 matches finished, 312 players counted".
- Not part of the bar and never written to a record. The bar uses only the locked gameweek file.

### 3. Show (the dashboard)
- **Track record tab:** a card "GW14 so far (provisional)" above the Scoreboard. The numbers of chunk 2 and a line: "Provisional. Bonus points can still change. The official score comes when FPL locks the gameweek."
- **Your team tab:** a line above the squad: "GW14 so far: 38 points (provisional), 7 of 11 players' matches finished." Points per player in the table.
  The captain counts twice. The bench is shown apart and not added: FPL makes automatic substitutions only at the end.
- Rule 8: if FPL does not answer, the card says so and the rest of the page works.

## Done when
- [ ] Tests with hand-made FPL answers: a player whose match has not started is left out; a double gameweek counts only after both matches; the captain counts twice; the bench is not added.
- [ ] A test: the score so far uses step 4.2's own functions, so the final provisional score equals the official one on the same data.
- [ ] Outside a live gameweek, nothing is fetched and the cards are not shown.
- [ ] The boundary test puts `src/fpl/live/` in sphere 1 and `src/fpl/record/live.py` in sphere 3.
- [ ] All tests pass. `docs/how-it-works.md`, `docs/design.md`, `CLAUDE.md` and the status table are updated.
- [ ] After the merge (watch list): during GW14 (Sat 5 – Sun 6 Dec) the cards fill as matches finish. After FPL locks GW14, the official scoreboard and the last provisional numbers agree (bonus aside).

## Edge cases (read groups D and E of `docs/edge-cases.md`; add these)
- A postponed match: its players are left out, and the line says "1 match postponed".
- A match finished but not yet locked: counted, marked provisional (bonus can change).
- A player who came on and played 1 minute: counted (his match has finished).
- A blank gameweek for a player: no match, so he is left out of the error and scores 0 in your team.
