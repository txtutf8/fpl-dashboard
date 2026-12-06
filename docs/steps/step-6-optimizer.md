# Step 6: The optimizer (design rules, 30 Nov 2026)

**Result:** Each gameweek, the best moves to GW38 within FPL's rules: transfers, captain and vice, the starting 11 and bench order, and chips. Each move shows its gain and how sure it is.

**Status:** Design rules only (30 Nov 2026). The full step file (contract, method, "Done when") is written in the chat before the build.

**Depends on:** step 3d and step 3d.1 (ranges), step 4 (to score the advice).

## Design rules: built for being wrong
1. **Simulations, not single numbers.** The optimizer judges each choice on many simulated gameweeks (step 3d.1's team-first draws), not on `xpts` alone.
2. **A margin on every move.** Each suggestion shows its gain and "better in N of 10 simulations".
   - Suggest a move only if it is better in enough simulations and the gain is above a minimum. A −4 hit needs a clear win.
   - Below the margin the advice is "hold" (save the transfer). The limits come from the season replay (rule 7).
3. **Decide late.** Plan to GW38, but fix only this gameweek's decisions. Plan again after each data update (news, prices, team news).
4. **The person's knowledge counts.** Inputs: lock a player (keep), ban a player (never buy), mark a player out, set a chip or a transfer by hand.
   Each override is saved, and the Track record scores it against the model's own choice.
   Not built (6 Dec 2026, `docs/design.md`, "The finished version"): your team is a view, and news the model cannot see belongs to the model (step 12 or a challenger).
5. **Risk mode.** Default: the most expected points. Later: "chase rank" and "protect rank" use ownership (effective ownership). The same expected points can give a different captain or differential.
   Waits (6 Dec 2026) for ownership by rank band: step 1.5 or another source.
6. **The decision journal.** Save each suggestion (gain, "better in N of 10", confidence) and what was done. The Track record splits "right call, bad luck" from "wrong call".
   Since 6 Dec 2026: the model teams' saved files are the journal (step 6a.1; one team per model from step 6a.2).
7. **Season replay as the back-test.** Run the optimizer on each past gameweek with only the data known then. Compare its points with simple rules: no transfers, and FPL's own numbers.
8. **Say when it does not know.** Stale data, a missing deadline copy or a low-confidence projection shows on the page, never a confident number without a note.

## Privacy (the repo is public)
- The person's FPL team ID is needed to read his real picks (FPL's public entry data). Store it as a GitHub Actions secret or a local setting, never in the repo.

## Open questions for the chat (before the build)
- Free transfers and chips under the current season's FPL rules: check the rules in summer 2027 too.
- How far ahead to plan, and whether far gameweeks count less (they are less sure). The season replay decides.
- Which "N of 10" and minimum gain. The season replay decides.
