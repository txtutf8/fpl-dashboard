# Step 3b.1: Players back from absence, and new signings

**Result:** The minutes model knows about absences. Matches a player missed do not count as his role. A return effect depends on how long he was out. New signings start from their price and position, for minutes and for rates.

**Status:** Planned (29 Nov 2026). Build next, before step 3d.

**Depends on:** steps 2, 2b, 2.1, 3b and 3c.

## Why build it before step 3d
- Step 3d saves the first projections. From then on, a change to the minutes model is a new variant. It must run live for 6 gameweeks before it can replace `main`.
- Built before step 3d, the change goes into `main` from the first saved projection.

## Why
1. **The review of step 3b (29 Nov 2026) found a weak point.**
   - Saka started GW1 to GW7 (67 to 90 minutes), then missed GW8 to GW11 with a thigh injury. FPL's news: "Expected back 20 Dec".
   - Step 3b gives him 31% to 34% to play in GW16 to GW20 (data without player codes).
   - Cause: the 4 missed matches count as his normal role, the same as matches on the bench.
2. **The owner's idea (29 Nov 2026):** the length of an absence shows how bad it was.
   A 75% knock for one round has a small effect. Six months out has a large effect. Test how often players "hit the ground running".
3. **First look at past seasons (29 Nov 2026).**
   - Players: regular starters (60+ minutes in 4 of their last 5 matches) who missed matches, then came back at the same club.
   - Seasons 2023/24 to 2025/26. Matches in double gameweeks are left out.
   - 1st, 2nd and 3rd match after the return: the share with 60+ minutes. "Sub" means 1–59 minutes in the first match back.

| Matches missed | Cases | 1st back: 60+ | 2nd: 60+ | 3rd: 60+ | 1st back: sub |
|---|---|---|---|---|---|
| 1 | 588 | 70% | 72% | 66% | 30% |
| 2–3 | 232 | 56% | 61% | 63% | 44% |
| 4–7 | 159 | 50% | 69% | 62% | 50% |
| 8+ | 60 | 47% | 56% | 59% | 53% |

   - A longer absence gives a slower return. After 4+ missed matches, half the players come back from the bench.
   - Before the gap, these players played 60+ in at least 4 of 5 matches. After the return, they play 60+ in about 3 of 5 matches.
   - A gap of 1 match is not always an injury. It can be rest, rotation or a suspension.
4. **New signings.** A player with no history gets the shares of an average new player: 28% to play. An expensive new signing is too low.
   Step 3c gives him his position's average rates: a £10m forward gets the same share of team xG as a £5m forward (0.29).
   This matters most at GW1 of 2027/28. The owner agreed (29 Nov 2026) to keep all new-signing rules in this step.

## Inputs
- Step 3b: the history, the three rules, the formula and the flags.
- Step 3c: the rates, the position averages and the shrinkage.
- Step 2: `players` (status, chance of playing, news, price) from each saved list since 28 Nov 2026.
- Step 2b: `past.player_gameweeks` and `past_players` (price and position per gameweek).

## Outputs (contract)
No change. `minute_probs` and `player_rates` keep their columns. Step 3d sees no difference.

## Method (test each part; keep a part only if it lowers the error on a season left out)
1. **Find absences.**
   - Past seasons (no flags): a run of 0-minute matches for a regular starter. The same rule as the first look above.
   - This season: the same rule, and FPL's flags from the saved lists. A run of 0-minute matches just before a flag belongs to the same absence.
2. **Role:** matches inside an absence do not count in recent form or in the long-run role.
3. **Return inputs for the formula:** the number of matches missed, and the number of matches since the return.
   For a player who is still out, use the return date in the news to count the matches he will miss.
   The formula learns from past seasons how much these inputs count.
4. **New signings:** with no history, start from price and position. Past seasons give the values for each price band and position.
   - Minutes (step 3b): the bucket shares.
   - Rates (step 3c): the starting point of the shrinkage (xG share, xA share, defensive actions, bonus). Today it is the position average.
   - A new signing's own matches then take over, as for every player.
5. **Flagged players who play (test later):** do 75% and 50% players move toward 1–59 minutes when they play?
   This needs the flag history. Test it after GW20, as a variant if step 3d is merged by then.

## Not in this step: no extra deduction from expected points for flagged players
- The cap already lowers expected points. A player at 75% gets 75% of his points when he plays. A second deduction counts the same risk twice.
- The risk of a 0 in the starting 11, or of a captain who does not play, belongs to the optimizer (step 6): bench cover and vice-captain.

## Done when
- [ ] Back-test on past seasons (each season predicted by a formula fitted on the others): the error is lower for player-matches in the 5 matches after an absence. The total error is not higher.
- [ ] Calibration of returning players, for each absence length (1, 2–3, 4–7, 8+ matches): inside the range, as in step 3b.
- [ ] New signings, minutes: the error in their first 3 matches is lower than with the average new player's shares.
- [ ] New signings, rates: the error of xG and xA in their first 4 gameweeks is lower than with the position average.
- [ ] The check prints the table above with the model's predictions beside the real shares.
- [ ] `minute_probs` and `player_rates` keep their columns. All tests pass. Both checks report "all checks OK".

## How to check
`python -m src.fpl.model.minutes.check`: new rules for absences and new signings.
`python -m src.fpl.model.rates.check`: a new rule for new signings.

## Out of scope
- Rates after an absence (goals and assists per 90): step 3c tested that (29 Nov 2026). Against each player's own rate, returners' xG + xA are not lower. Not used.
- Other competitions and midweek fatigue (step 9).

## How to revise
New weights or new inputs change the minutes model. Before step 3d, change `main`. After step 3d, test the change as a new variant.
