# Step 3b.2: Role at his own club, and one keeper per match

**Result:** A long run on the bench at a player's current club counts as his role, not as an injury. A team's keepers share one place: their chances to play add up to about 1.

**Status:** Planned (30 Nov 2026). **Build now, and merge before the GW13 deadline (Tue 1 Dec 2026, 18:30 UTC).**
The save job refreshes the GW13 file until the deadline, so the frozen file then includes this fix, and no variant is needed.
After the deadline, a change to the minutes model must run as a variant for 6 gameweeks.

**Depends on:** steps 3b and 3b.1.

## Why
1. **The dashboard showed Arsenal's backup keeper almost level with the starter (30 Nov 2026).**
   - Raya: 90 minutes in GW1 to GW10, 69 in GW11. Fit (status "a", 100%). Chance to play in GW13: 86%.
   - Arrizabalaga: 0 minutes in GW1 to GW10, 20 as a substitute in GW11. Chance to play in GW13: 75%. Projected 2.8 points, Raya 3.3.
   - The two keepers add up to 161% (GW13), 157%, 154%, 152% (GW14 to GW16). One keeper plays in a match.
2. **Cause: the step 3b.1 absence rule.**
   - Arrizabalaga started 31 of 38 matches for Bournemouth in 2024/25. At Arsenal he then had 0 minutes in 36 matches of 2025/26 (1 start, the last one), and in GW1 to GW10 of 2026/27.
   - The rule asks: "was he a regular starter before the 0-minute run?" It counts his Bournemouth matches, so the answer is yes.
   - So the bench runs at Arsenal count as injuries. His start at the end of 2025/26 and his 20 minutes in GW11 count as returns.
     After a return, an absence of 2+ matches leaves the role. His role is then his Bournemouth role: a starter.
   - Past seasons have no FPL flags, so the rule cannot tell an injury from a place on the bench. That is why it needs the "regular starter" test. The test must use his current club only.
3. **The model has no team limit.** Each player's chances are made alone. Two keepers of one team can both get a high chance.
4. **Scan of 30 Nov 2026:** only Arsenal's keepers add up to more than 110% (1 of 20 teams).
   42 fit players have at most 25% of this season's possible minutes but a 50%+ chance to play. Many are correct: players back from injury, or substitutes (low chance of 60+ minutes).
   The check must list them, so a person can look.

## Inputs
- Step 3b and 3b.1: the history, the absence rule, the formula, the flags.
- Step 2 and 2b: the club of each player in each match (this season and past seasons).

## Outputs (contract)
No change. `minute_probs` keeps its columns. Step 3d sees no difference.

## Method (keep each part only if the back-test is not worse)
1. **Same club only.** The "regular starter" test before a 0-minute run counts only matches at the club of that run.
   A 0-minute run at a new club is not an absence, unless FPL flags him. Edge case A8 (a move between clubs), the absence part.
2. **One keeper per match.** For each team and match, the keepers' chances to play add up to 1 plus the small chance of a keeper substitution (measure it in past seasons).
   - Order the team's keepers by their own chance to play (from the formula and the flags).
   - The first keeps his chance. The others share the rest, in proportion to their own chances.
   - If the first keeper is flagged out, the rest goes to the backups. Edge case A15 (a keeper change after an injury).
   - Keep each keeper's bucket split (1–59, 60–89, 90) in proportion.
3. **Check lines.**
   - New rule: no team's keepers add up to more than the limit from method 2.
   - New INFO line: fit players with at most 25% of this season's possible minutes and a 50%+ chance to play, with the reason the model uses (back from an absence, a substitute role, a new player).
4. **Back-test** on past seasons, each season by a formula fitted on the others: typical error, calibration of keepers, and calibration of players after a club move.

## Not in this step
- A team limit for outfield players (about 990 minutes per match for a team). Later: test it as a variant.

## Done when
- [ ] Arrizabalaga is below 10% to play while Raya is fit. The check prints both keepers' chances.
- [ ] No team's keepers add up to more than the limit (check rule).
- [ ] Back-test (past seasons): the typical error is not higher. Keepers' calibration groups are inside their ranges.
- [ ] Players after a club move: the error in their first 10 matches at the new club is not higher.
- [ ] `minute_probs` keeps its columns. All tests pass. The minutes check reports "all checks OK".
- [ ] Merged before the GW13 deadline, so the frozen GW13 file has the fix. If not, test it as a variant (see "Testing a change").

## How to check
`python -m src.fpl.model.minutes.check`
