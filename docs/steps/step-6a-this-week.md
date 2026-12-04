# Step 6a: This week: best 11, captain and one move, with a margin

**Result:** for your team, the page shows this gameweek's best 11, bench order, captain and vice, and the best single transfer, or "hold".
Each choice shows its gain and "better in N of 10 simulations". Flagged players in your squad get an alert.

**Status:** Built (2 Dec 2026). The first part of the optimizer (step 6, "a finished version first"). Simple form now; tuned later on the season replay and the decision journal.
Not on the hourly jobs' path: `ranges.py` did not change. 81 new tests, hand-made squads only. Real data (scratch run): 2,200 candidate moves in 1.9 s; 390 px with no sideways scroll.
Done after the card on your real team and the time on Streamlit Cloud (watch list). Eleven changes to accept and one open point (below).

**Depends on:** step 1.8 (your team: squad, bank, selling prices, free transfers), step 3d (projections), step 3d.1 (the team-first draws),
step 1.9 (price marks), step 5 (the dashboard). Only their Outputs. Design rules: `docs/steps/step-6-optimizer.md` (rules 1, 2, 3 and 8 apply here).
Not in this step: the plan to GW38 and chips (6b); overrides, risk mode and the decision journal (6c); the season replay (tuning).

## Words
- **Optimizing** (this step): picking the best team inside FPL's rules on the model's numbers. The optimizer predicts nothing and changes no projection.
- **Settings** (horizon, margin, minimum gain): tuned later, like the model. Start values below.

## Inputs
- Your team from step 1.8: the 15 players, bank, selling prices, free transfers, the next gameweek. As far as we know, moves made since the last deadline are not in public data: the advice is for the squad at the last deadline, and the page says so.
- The projections the dashboard already makes (step 5: made now, not the newest saved file), for every player you can pick (step 5.1), for the next `horizon` gameweeks.
- Step 3d.1's team-first draws for those rows: one shared set of draws, so teammates move together.

## Settings (`config/optimizer.json`, new; not read by the hourly jobs)
| Setting | Start value | Meaning |
|---|---|---|
| `horizon` | 6 | Gameweeks counted for a transfer's gain (this one and the next 5) |
| `draws` | 2000 | Simulated runs per row (step 3d.1's number) |
| `seed` | step 3d.1's seed | The same advice for the same data |
| `min_share` | 0.7 | Suggest a move only if it is better in at least 7 of 10 simulations |
| `min_gain` | 1.0 | ... and its expected gain over the horizon is at least 1.0 point |
Reason for the start values: a guess, written down. The season replay (rule 7) tunes them later. Record the values the page used, so the journal (6c) can score them.

## Four chunks

### 1. Draws for the rows (sphere 2)
- Draw step 3d.1's team-first simulation for the rows the optimizer needs (your 15 and the candidates, `horizon` gameweeks).
- Reuse step 3d.1's code. If it needs a function that returns the raw draws, add it to `ranges.py` without changing what `simulate` returns:
  a test proves a save gives the same file before and after (ranges included, same seed).

### 2. Best 11, bench, captain (sphere 2: `src/fpl/optimizer/`, new)
- **Best 11:** the most expected points next gameweek (`xpts`, captain counted twice) inside FPL's rules: 1 GK; 3–5 DEF; 2–5 MID; 1–3 FWD.
- **Bench:** the other GK first in FPL's bench slot; the three outfield players ordered by next gameweek's `xpts`, highest first.
- **Captain and vice:** the two players of the 11 with the highest `xpts`. Show the captain's "better in N of 10" against the vice (the share of draws where the captain's points ≥ the vice's).
- A player with no match next gameweek (blank) has `xpts` 0 and does not start if a playing player can.

### 3. One move or hold (sphere 2)
- **Candidates:** every out player of your 15 and every in player you can pick at the same position, where bank + selling price ≥ his price now,
  and the new squad keeps max 3 players per club. No player already in the squad.
- **Gain of a move:** for each gameweek of the horizon, pick the best 11 and captain of the squad (with and without the move) on `xpts`, then score both on the same draws.
  Gain per draw = the squad's points with the move − without it, summed over the horizon. Expected gain = the mean; "better in N of 10" = the share of draws with a gain above 0.
- **Suggest** the best move among the moves that pass both `min_share` and `min_gain`: the highest expected gain, with the price tie-break below.
  If no move passes, **hold**: "Save the transfer. The best move gains X points, better in N of 10." It names the move with the highest expected gain.
  Show three moves either way, with their numbers. With a suggestion: the suggestion first, then the other moves with the highest expected gain.
  Decided 2 Dec 2026 (review of the pull request). Before: only the move with the highest expected gain was judged, so a higher gain that failed the margin hid a smaller move that passed.
  Reason: a move that passes is a move to make. A higher gain that fails the margin is not a reason to hold.
- One transfer only, so no points hit: free transfers are at least 1. (More moves, hits and saving transfers: step 6b.)
- **Price breaks a tie, never more:** between moves within 0.1 points of expected gain, prefer the one whose out player shows "▼ tonight" or in player "▲ tonight" (step 1.9), then the one that leaves more money in the bank.

### 4. Show (the dashboard)
- **A pitch view** at the top of the "Your team" tab (decided 2 Dec 2026): the best 11 on a pitch in rows (GK, DEF, MID, FWD), the bench in order below it.
  Each player card: short name, next gameweek's points, a **C** or **V** badge, and an orange edge when FPL flags him.
  The suggested move shows on the pitch: the out player's card marked **OUT**, and under the pitch "Suggested: X → Y, +2.4 points over 6 gameweeks, better in 8 of 10". Or "Hold: save the transfer", with the best move's numbers.
  Captain and vice show "better in N of 10" under the pitch.
- **One component** (`app/pitch.py`): step 6a.1's "Model team" tab uses the same pitch view for the model's own team. Reason: the two tabs look the same, so you see the model play and then see what it suggests for you.
- **Phone first:** at 390 px wide, a row of 5 cards fits without a sideways scroll (about 70 px a card). Names are FPL's short names.
- **Alerts** above the pitch, one line per flagged player in your 15 (FPL's status not "available" or a chance below 100%): name, FPL's flag in words and news,
  and whether he starts in the best 11. The projections already use FPL's chance (step 3b); the alert says so.
- A line under the pitch: "For your squad at the GW12 deadline. Settings: horizon 6, 7 of 10, 1.0 point." With the time of the projections.
- Rule 8: when the data is stale (the header's banner) or a starter's confidence is low, the advice says so next to it. No confident number without a note.
- No team ID: the pitch is not shown (the tab already says how to add the ID).

## Changes to accept (2 Dec 2026)
1. **`ranges.py` does not change.** Chunk 1 calls step 3d.1's own functions (team goals, then the points per player, in the same blocks and with the same seed).
   A test proves the draws give exactly `ranges.simulate`'s numbers on 1,200 rows. Why: the hourly jobs do not change, so no saved-ranges test and no dry run are needed.
2. **The page keeps the engine's rows.** The page's projections data gets two fields: the engine's rows and the variant's settings.
   Why: the advice needs the rows behind the projections. A second model run costs 6 to 8 seconds.
3. **"Better in N of 10" rounds down:** a share of 0.69 shows "6 of 10". Why: the page never claims more than the draws show. "7 of 10" on the page always passes the margin.
4. **The tie-break works place by place.** Each place goes to the best move left. A move within 0.1 points of it takes the place if its price signal is stronger, then if it leaves more money.
   Why: the step gives the rule for two moves. Three or more moves can be within 0.1 points of each other.
5. **The bench scores 0 in a move's gain.** No automatic substitutions. Why: the step's gain uses the best 11 and the captain only. Bench cover belongs to step 6b.
6. **Low confidence also names the best move's in player.** The step names the starters. Why: the move stands on his numbers too (rule 8).
7. **The settings line ends with "Built in N s".** Why: the step asks for the time on Streamlit Cloud. The page shows it, so anyone can read it.
8. **The alerts are one orange box, "Flagged by FPL"**, like the "Check the data" banner. A hidden player gets "Unavailable" with FPL's news. No box when no one is flagged. (Fixed 4 Dec 2026: the empty box stopped the page; every part now goes through `show_in`, which skips empty text. Edge case E36.)
9. **The advice is built once per state, and the page waits for this state's result.** The state is the projections, FPL's answer time, the squad, the bank, the free transfers and the settings.
   Why: advice for another squad never shows. A new state costs about 2 seconds.
10. **Fixed messages in place of a move:** an unknown bank ("The bank is not known, so no move is worked out."), no free transfer ("You have no free transfer, …"),
    and a squad with players the list does not know (no pitch; "The best 11 needs 1 goalkeeper, …"). A player with no known selling price is not sold.
    Why: the step says "one transfer, free transfers at least 1". The optimizer never guesses money.
11. **The suggestion is the best move that passes the margin** (decided 2 Dec 2026; chunk 3). The table then shows the suggestion first, then the other moves with the highest expected gain.
    Why the order: the first row always matches the line above the table. The next rows show what failed the margin, and why ("better in 6 of 10").
    On "hold", the table is as before: the moves with the highest expected gain. The tie-break (change 4) works the same inside the moves that pass.

## Open point for the chat (2 Dec 2026, scratch runs on 20 random squads of real players)
1. **The margin holds often.** First build: 8 moves, 12 holds. With change 11 (2 Dec 2026, 23:49 UTC, the same 20 squads, newer data): 10 moves, 10 holds.
   The rule changed the advice for 1 squad: it suggests +9.6 points, better in 7 of 10, where the old rule held on +11.0 points, better in 6 of 10.
   The 10 holds: no move passes. Their best moves gained 6.4 to 12.5 points over 6 gameweeks, better in 6 of 10 (shares 0.61 to 0.70).
   A 6-gameweek sum of FPL points is noisy, so a share above 0.8 is rare. Random squads are weaker than real ones, so real gains are smaller. The start values stay; the season replay tunes them.

Decided 2 Dec 2026 (the second open point of the first build): the suggestion is the best move that passes the margin (chunk 3, change 11).
Before, a tied move that failed the margin could hide a move that passed (one squad: +7.3 at 6.5 of 10 held; a tied +7.3 at 7.2 of 10 passed).

## Done when
- [x] Tests with hand-made squads and projections: formation rules, blanks, bench order, captain, the club limit, the budget, hold below the margin, a clear move above it, the price tie-break, the same advice for the same seed.
- [x] A test: the draws are shared, so two teammates' points move together (team-first).
- [x] Not needed: `ranges.py` did not change (change 1). If `ranges.py` changed: a test proves the saved ranges are the same; the dry run passes.
- [x] The boundary test puts `src/fpl/optimizer/` in sphere 2. It imports nothing from sphere 3, and it takes your team as an argument (it does not read FPL itself).
- [ ] The pitch view shows on a phone (390 px) without a sideways scroll: a screenshot in the pull request. The advice takes under 30 seconds to build, also on Streamlit Cloud (report the time).
  Scratch run (2 Dec 2026): page 390 px wide, no sideways scroll; a row of 5 cards fits (64 px a card); "Built in 2 s". Streamlit Cloud: after the merge (watch list).
- [x] `app/pitch.py` takes a squad, a captain, a vice and a move as plain inputs, so step 6a.1 can reuse it for the model team.
- [x] All tests pass. `docs/how-it-works.md`, `docs/design.md`, `CLAUDE.md` and the status table are updated.
- [ ] After the merge, by hand (watch list): the card on your real team. The captain is one of your top two by `xpts`; the 11 follows the formation rules; a suggested move fits the bank.

## Edge cases (read groups D and E of `docs/edge-cases.md`; add these)
Added 2 Dec 2026 as D8 to D11 and E22 to E25 (E25: money in whole £0.1m). E4 updated.
- A double gameweek: a player's two matches add up in `xpts` and in the draws.
- A blank gameweek for several of your players: the best 11 may need a bench player, inside the formation rules.
- Fewer than 11 players with a match: the best 11 has players with 0.
- Two goalkeepers both without a match: the GK slot still holds one.
- A player FPL hides (status `u`) in your squad: he can be sold, never bought.
- The bank cannot afford any same-position player: "No move fits the bank."
- The squad already has 3 players from the in player's club: that move is not a candidate.
