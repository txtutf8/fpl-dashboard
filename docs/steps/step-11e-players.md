# Step 11e: Players

**Result:** who is worth the money: a value map per position and a list with "so far", the next 6 gameweeks and points per extra £m.

**Status:** Planned (4 Dec 2026). After step 11d. Dashboard only (`app/`): not on the hourly jobs' path.

**Depends on:** step 11a (expected so far), 11b (look, sections), 11c (the Player page), 3d (projections, the value rule, the replacement player), 5.1 (hidden players, ownership), 1.9 (price marks). Only their Outputs.

**Decisions it builds** (`docs/design.md`): "Screen: Players" items 1 to 3, decisions 4 ("All"), 8 (taps), 9 (lime and magenta), 11 (Deep slate for background dots only).

## Why
- Today's table shows the next 6 gameweeks and the value. It does not show what a player has scored against the model, or how prices and points sit together.

## What it builds
| Chunk | What it does | Why it is necessary |
|---|---|---|
| 1. Filter and search | All · GK · DEF · MID · FWD (opens on All); a search that looks in every position | Decision 4 |
| 2. Value map | One position: each player you can pick with 20+ points to GW38 (price against points to GW38); the replacement as a ring; lines to the 4 best values (lime) and the 2 highest totals (dashed Slate); names next to the dots. With All: "The value map needs one position. Pick one above." | Price and points in one picture |
| 3. The list | One 64 px row per player: name and tags (flag, price mark); club · price · to GW38; "so far · vs model"; last gameweek (outlined cell) and 6 heat cells; points per extra £m at the right. "Below floor" in magenta | Today's table, with the season |
| 4. Sort, switch, notes | Sort: points per extra £m (default), To GW38, Owned, Price change. "Show players FPL hides (N)". The price forecast's source line. The replacement per position. The key | Today's choices carry over |
| 5. Taps | A tap on a dot or a row opens the Player page (11c) | One way into a player |
| 6. Today's table out | Deletes the projections table, its component and the tests it replaces | One list |

## Rules
- **The value rule does not change** (step 3d): (player points − replacement points) ÷ (player price − replacement price), the replacement from the players you can pick.
- **The ranking uses only the forecast from now**, not the points already scored. A sentence under the list says so.
- **The sentence under the list** comes from the data with a fixed rule: the player furthest ahead of the model and the one furthest behind, among the 10 best values shown.
- **Background dots** (Deep slate) are decoration, hidden from screen readers. Every player is in the list (decision 11).
- **Taps** use a small component (`st.components.v2.component`, no package), as today's table does. Each name is also a plain link (decision 8).
- **The map's slanted lines** (to the 4 best values and the 2 highest totals) need SVG, and `st.html` removes inline SVG (step 11c). Draw the map inside the tap component, or as an SVG image under tappable HTML dots. Check in a browser that the dots stay tappable.
- **Hidden players:** step 5.1's switch and messages, as today.
- **Price marks:** step 1.9's rules, as today (no marks from a file before the last price change).

## Done when
- [ ] The filter opens on All; with All, the list and the note show, no map. Search finds a player in any position.
- [ ] The value map for each position: the ring is step 3d's replacement; the 4 lime lines go to the 4 best values; the 2 dashed lines to the 2 highest totals. Tests with hand-made rows.
- [ ] The list's numbers equal today's table's (value, to GW38, owned, price marks) for the same rows: a test.
- [ ] "so far" and "vs model" equal 11a's `players` row.
- [ ] A tap on a dot and a tap on a row open the Player page; every name has a plain link.
- [ ] Sorts, the switch for hidden players and the search messages work as today (step 5.1's tests pass in the new screen).
- [ ] No sideways scroll at 390 px. Screenshots in `docs/img/step-11e-*.png`: All, MID with the map.
- [ ] The appendix's "Tab 1: Projections" is deleted from `docs/design.md`. `docs/how-it-works.md` and the status table are updated.

## How to check
- `python -m pytest -q tests/app`.
- Open Players at 390 px: the map for each position; tap a dot.

## Edge cases (group F of `docs/edge-cases.md`)
F29 (a new player mid-season), F42 (a new player in "so far"), hidden players (step 5.1).

## What can go wrong, and how it shows
- **Names overlap on the map:** only the 6 marked players have names; the list holds the rest.
- **A tap opens nothing:** the plain link works.
- **"Expected so far" is still loading:** the "so far" line says "loading"; the rest shows.

## Out of scope
- Overrides (6c). Other competitions (step 9).

## Risks
R7 (the spot check uses players you can pick, as today), R4 (the back-test label on "so far").

## How to revise
The map's look can change; the value rule and the replacement stay step 3d's.
