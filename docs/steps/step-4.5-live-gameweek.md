# Step 4.5: This gameweek so far (a provisional score, read live)

**Result:** while a gameweek is played, the Track record tab shows how the model's saved projections are doing, match by match, and the "Your team" tab shows your points so far.
Everything is read live from FPL and marked "provisional". Nothing is saved. The official score stays the locked gameweek file.

**Status:** Built (2 Dec 2026). 46 new tests with hand-made FPL answers. Dashboard only: not on the hourly jobs' path.
Scratch run on FPL's real GW13 answer (2 Dec 2026, 22:37 UTC): 9 of 10 matches finished, 605 players counted, about 1 second.
Done after the check by hand during GW14 (watch list). Twelve changes to accept (below).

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

## Outputs (the contract)
`src.fpl.live` (sphere 1; nothing is saved). The dashboard uses it; the model never does.
- `live_gameweek(gameweeks, newest_saved, now)`: the gameweek being played, from saved data only. None outside a live gameweek.
- `fetch(gameweek)` → `Live`: `players` (step 2's `player_gameweeks` form, `team_id` empty), `matches` (player_id, fixture_id, from FPL's `explain`),
  `fixtures` (fixture_id, gameweek, kickoff_time, home and away club and goals, `started`, `finished_provisional`, `finished`), `fetched_at`.
  Every failure raises `LiveError` with a fixed message: `NO_ANSWER` or `UNEXPECTED`.
- `player_states(live)`, `counted(live)`, `progress(live, at_deadline)`: see chunk 2.
- `picks(team_id, gameweek)`: your picks at one deadline (step 1.8's reader and cleaner). Only after a Free Hit at the live deadline.
- `team_so_far(picks, chip, live)` → `TeamSoFar`: `points`, `bench_points`, `players`, `done`, `rows` (per player: multiplier, points, counted points, state).

`src.fpl.record.live` (sphere 3): `so_far(live, data_dir, variants_file)` → `SoFar`: `gameweek`, `variant`, `has_file`, `progress`, `players`,
`errors` (rmse and mae: ours, FPL's, the season average's), `top20`, `captain`, `tables` (step 4.2's `outcome_bands`, `top_end` and `captain` of the gameweek), `fetched_at`.

## Changes to accept (2 Dec 2026)
1. **"Live gameweek" comes from saved data:** from the deadline until the collector saves the gameweek's results file. The collector saves it once FPL marks the gameweek finished and checked.
   Why: "before and after, fetch nothing" needs a rule that needs no fetch. The card can stay until the next collector run after FPL's check.
2. **Step 4's row builder takes the results as an argument** (`rows.live_rows(..., pg=None)`; default unchanged). The provisional score runs through it.
   Why: one rule. The same file, schedule rule (D2), FPL number and season average. Off the hourly jobs' path; the existing record tests pass unchanged.
3. **Chips:** Triple Captain counts the captain three times; Bench Boost adds the bench. These are FPL's own multipliers. The step names only the plain case.
4. **A Free Hit at the live deadline:** the line counts the Free Hit squad, with one more request (its picks). The table shows the squad that comes back (step 1.8), so it has no live column.
5. **"7 of 11 players' matches finished" counts a player with no match as finished:** he has nothing left to play. A double gameweek player counts when both matches finished.
6. **The vice-captain rule is not applied.** FPL moves the captain's points to the vice-captain only at the end, as with automatic substitutions. The note says so.
7. **The card has four tiles:** typical error, average error, our top 20 and our captain, each against FPL's and the season average (and the best).
   With fewer than 20 players counted, the top 20 shows "–" and "needs 20 players counted" (step 4.2's rule).
8. **Postponed** = a match of the gameweek in step 2's fixture list as of the deadline that FPL's live list no longer has. A match that FPL still lists shows as "not started" until FPL moves it.
9. **A rebuilt file counts as in step 4:** main's saved file, else a rebuilt file that meets rule 5. During a live gameweek a rebuilt file is not expected.
10. **The table shows the points that count:** the captain's doubled ("×2 · finished"); a bench player's own points with "not added".
11. **Your team's line shows only when your team's last deadline is the live gameweek** (FPL's history has its row). Just after a deadline FPL can lag.
12. **Error text:** the Track record card adds the details of an unexpected error (FPL's live answers hold no personal data). The team line shows none, as in step 1.8.

## Done when
- [x] Tests with hand-made FPL answers: a player whose match has not started is left out; a double gameweek counts only after both matches; the captain counts twice; the bench is not added.
      (`tests/live/`, `tests/record/test_record_so_far.py`, `tests/app/test_app_live.py`; the answers are in `tests/live/fake_live.py`.)
- [x] A test: the score so far uses step 4.2's own functions, so the final provisional score equals the official one on the same data.
      (`test_the_final_provisional_score_equals_the_official_one`, GW3 with 24 players and GW4 with a double and a blank; `test_the_score_uses_step_4_and_4_2s_own_functions`.)
- [x] Outside a live gameweek, nothing is fetched and the cards are not shown. (`test_outside_a_live_gameweek_nothing_is_fetched_and_no_card_shows`.)
- [x] The boundary test puts `src/fpl/live/` in sphere 1 and `src/fpl/record/live.py` in sphere 3. (`tests/test_spheres.py`.)
- [x] All tests pass. `docs/how-it-works.md`, `docs/design.md`, `CLAUDE.md` and the status table are updated.
- [ ] After the merge (watch list): during GW14 (Sat 5 – Sun 6 Dec) the cards fill as matches finish. After FPL locks GW14, the official scoreboard and the last provisional numbers agree (bonus aside).

## Edge cases (read groups D and E of `docs/edge-cases.md`; add these)
All are in `docs/edge-cases.md` (D6, D7, E19 to E21), each with a test.
- A postponed match: its players are left out, and the line says "1 match postponed".
- A match finished but not yet locked: counted, marked provisional (bonus can change).
- A player who came on and played 1 minute: counted (his match has finished).
- A blank gameweek for a player: no match, so he is left out of the error and scores 0 in your team.
