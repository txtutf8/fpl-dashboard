# Step 11c: The Player page

**Result:** one page per player: his past and his future on the Forecast marks. It opens from any player name.

**Status:** Planned (4 Dec 2026). After step 11b. Dashboard only (`app/`): not on the hourly jobs' path.

**Depends on:** step 11a ("expected so far"), 3d and 3d.1 (projections: parts, minutes buckets, ranges, `p_0`, `p_6plus`, confidence), 5 (the fixture and form factors, the two-method sentence), 1.9 (price marks), 5.1 (hidden players). Only their Outputs.

**Decisions it builds** (`docs/design.md`): "Screen: Player" items 1 to 9, the visual grammar, decisions 8 (taps and links), 9 (lime and magenta), 11 (the grey dot's words).

## Why
- It uses every mark of the grammar (dot, diamond, line, range bar, outcome dots, the "now" line). Built first, it proves the drawings for the other screens.
- Today's panel "How the number is built" shows only the next gameweek. The page adds the season and the spread.

## What it builds
| Chunk | What it does | Why it is necessary |
|---|---|---|
| 1. The page and its address | The page address holds the player. Back link to where he came from ("Players" or "Week"). No section bar on the page | A link to a player works; the back link returns |
| 2. Name and tags | Name; tags "IN THIS WEEK", FPL flag, price mark; position · club · price · "owned by 76%"; FPL's news when flagged | Who he is, and what FPL says |
| 3. Three tiles | "So far" with "vs model"; next gameweek expected; to GW38 with his rank among players you can pick. The confidence line when not high | The three numbers people ask first |
| 4. His season | Running totals GW1 to GW38: scored and expected so far, the gap shaded, "now", the forecast to GW38 | Past and future on one drawing |
| 5. Week by week | Played weeks: dot, diamond, line. Forecast weeks (the next 6): range bar and dot. One 0–15 scale | The grammar, week by week |
| 6. 20 matches like this one | Outcome dots; the counts in words; floor, middle outcome, ceiling; his haul count so far | The spread of the next match |
| 7. How the number builds up | A waterfall of the parts, then the fixture and form factors and the two-method sentence | Replaces today's panel |
| 8. Minutes | 20 squares from the four bucket chances; expected minutes; the counts in words | Minutes cause the most error (step 4.1) |
| 9. Top at his position | The 5 players with the most points to GW38 at his position, with "so far" | Where he stands |
| 10. Today's panel out | Deletes the panel "How the number is built" and its tests that the page replaces. A tap on a row in today's table opens the page | One place for one player |

## Rules
- **Sentences come from the data, with fixed rules.** Each sentence states numbers. It uses a judgement word ("far beyond", "running hot") only by a rule written in the pull request.
  Example: "He is 25 points ahead of what the model expected week by week. Regular starters sit about 6 ahead on average." The average is 11a's `starters_gap`.
- **Outcome dots:** hollow = round(20 × `p_0`); lime = round(20 × `p_6plus`), cut so that hollow + lime is 20 at most; grey = the rest (decision 11).
- **Minutes squares:** round(20 × each bucket chance); the largest bucket takes the rounding difference, so the total is 20.
- **The waterfall** adds up to `xpts` (rounding aside). Parts at 0 are left out. Negative parts (cards, goals conceded) are magenta.
- **No range** (a file before step 3d.1, or a double gameweek): the dot only.
- **A blank gameweek:** no marks, the number only. **A double gameweek:** the sum, "×2" over the column.
- **A hidden player** (FPL status `u`): "Hidden by FPL: <FPL's news>" under the name; no forecast cards.
- **An unknown player in the address:** "No player with this link." and a link to Players.
- **The back-test part is labelled** (R4): "Expected so far: the back-test for GW1–12 plus the forecast saved for GW13."
- Every mark that opens another player also has a plain link (decision 8).

## Done when
- [ ] The page opens from today's projections table and from its address; the back link returns to where it came from.
- [ ] Each card's numbers come from the data. Tests with hand-made rows: the outcome dots add up to 20; the minutes squares add up to 20; the waterfall adds up to `xpts`; the tiles equal 11a's `players` row.
- [ ] Tests for: no range, a blank gameweek, a double gameweek, a hidden player, low confidence, an unknown player, a player with gameweeks left out (11a).
- [ ] Today's panel is gone; its numbers (factors, the two-method sentence) show on the page. The tests of the panel move to the page, or the pull request says why one is dropped.
- [ ] No sideways scroll at 390 px. Screenshots in `docs/img/step-11c-*.png`: a forward with a haul chance, a keeper, a hidden player.
- [ ] The appendix's "Panel: How the number is built" is deleted from `docs/design.md`. `docs/how-it-works.md`, `docs/edge-cases.md` and the status table are updated.

## How to check
- `python -m pytest -q tests/app`.
- Open three players in the app at 390 px. Compare one player's "so far" with the FPL site (the R7 spot check).

## Edge cases (groups D and F of `docs/edge-cases.md`)
F40 (a gameweek left out), F42 (a new player), F44 (an unknown player in a link), double and blank gameweeks (group D).

## What can go wrong, and how it shows
- **"Expected so far" is still loading** (11a, after a restart): the so-far parts say "loading"; the forecast parts show at once.
- **A wrong sum in a drawing:** the tests on the sums catch it.
- **A tap opens nothing:** the plain link under each name still works.

## Out of scope
- Overrides (lock, ban, mark out): step 6c puts them on this page.
- Week, Players, Plan, Record.

## Risks
R4 (the back-test label), R7 (the spot check compares one player's season), R13 (no manager details).

## How to revise
The cards and their order can change if the numbers keep their sources.
