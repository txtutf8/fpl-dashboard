# Step 11e: Players

**Result:** who is worth the money: a value map per position and a list with "so far", the next 6 gameweeks and points per extra £m.

**Status:** Built (4 Dec 2026). After step 11d. Dashboard only (`app/`): not on the hourly jobs' path. Done after Players loads on Streamlit Cloud and a tap on a phone opens a Player page (watch list).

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
- [x] The filter opens on All; with All, the list and the note show, no map. Search finds a player in any position.
  (`test_the_filter_opens_on_all_with_the_list_and_a_note_not_a_map`, `test_the_search_looks_in_every_position_and_the_map_keeps_its_position`, `test_a_position_shows_its_map_and_the_search_still_looks_everywhere`.)
- [x] The value map for each position: the ring is step 3d's replacement; the 4 lime lines go to the 4 best values; the 2 dashed lines to the 2 highest totals. Tests with hand-made rows.
  (`test_the_value_map_by_hand`: 13 hand-made midfielders, values worked out by hand; `test_the_map_of_every_position_in_the_fake_world`.)
- [x] The list's numbers equal today's table's (value, to GW38, owned, price marks) for the same rows: a test.
  (`test_the_list_s_numbers_equal_today_s_table`, for every sort; `test_the_list_s_numbers_by_hand`.)
- [x] "so far" and "vs model" equal 11a's `players` row. (`test_so_far_and_vs_model_equal_step_11a_s_players_row`: also equal to the Player page's tile.)
- [x] A tap on a dot and a tap on a row open the Player page; every name has a plain link.
  (Chromium at 390 px, real data, 4 Dec 2026: a lime dot, a white dot, a name, a background dot and a row. `test_the_list_and_the_map_open_the_page_with_a_tap` reads the script; `test_names_link_to_the_player_page_and_are_escaped`.)
- [x] Sorts, the switch for hidden players and the search messages work as today (step 5.1's tests pass in the new screen).
- [x] No sideways scroll at 390 px. Screenshots in `docs/img/step-11e-*.png`: All, MID with the map. (All, GK, DEF, MID and FWD checked: page width 390 px, no card wider than its box.)
- [x] The appendix's "Tab 1: Projections" is deleted from `docs/design.md`. `docs/how-it-works.md` and the status table are updated.
- [ ] Players loads on Streamlit Cloud after the merge, and a tap on a phone opens a Player page (watch list).

## Changes to accept (built 4 Dec 2026)
| # | Change | Why |
|---|---|---|
| 1 | The search field is always open. The design has a search button that opens it. | One tap fewer. Streamlit has no small button that opens a field without a rerun. |
| 2 | With a search, the list looks in every position, also when a position is picked. The value map keeps the picked position. | Decision 4: a name must find him in any position. The map needs one position. |
| 3 | The default sort changes from To GW38 (today's table) to points per extra £m. On All, cheap keepers come first (Leno 281.2 per £m on real data). | The design's default. Step 3d's rule is unchanged: a keeper's gap to his replacement is small. **Changed after the review (4 Dec 2026):** All opens on To GW38, one position on points per extra £m. A sort the reader picks stays when the filter changes. |
| 4 | "N% owned" sits under the value, with "with captain: X" above it. | The Owned sort needs its number on the row. Today's table has both; the design's row has no place for them. |
| 5 | The flag tag follows Week's rule: "75%", or the flag's word ("Injured") when FPL gives no chance. Not "back 13 Dec". | One rule for Week and Players. The return date is in FPL's news on the Player page. |
| 6 | The price marks are tags next to the name: "▲ tonight" and "▼ tonight" amber, "locked" grey. | Step 11b's amber means "look here". Step 1.9's rules are unchanged. |
| 7 | The cells show no opponent. Each cell's title has it, in capitals ("GW14: 3.7 expected · CHE H"). | A 20 px cell has no room. Step 5's lower case ("easier for him") needs a key the screen does not have. |
| 8 | Last gameweek's cell is FPL's points from step 2's saved results (a new reader, `sources.last_points`). "–" with "no match" or "no result" in its title. | The outlined cell is a result, not a forecast. Saved results need no FPL call. |
| 9 | A hidden player shows "Hidden by FPL: <news>" in place of "so far", grey cells and no flag tag. | Step 5.1's line, in the row's own place. |
| 10 | The card's title follows the sort: "Most points per extra £m", "Most points to GW38", "Most owned", "Price change tonight". | The design's title is for the default sort. |
| 11 | The map's dots are 14 px (16 px for the marked ones), under the 44 px tap size. | 179 midfielders on a 290 px plot: 44 px dots would cover each other. The names and the list's rows are the larger targets. |
| 12 | The map's names move down when they would touch another name. No leader line. | Only 7 names; the list holds every player. |
| 13 | The scales fit the dots and the ring: prices in steps of £0.5m to £5m, points in steps of 10 to 100, at most 6 steps. | One rule for every position and every week. |
| 14 | The sentence counts whole points, half rounds up; it names the number of values ("Among the 3 best values…") when fewer than 10. Other words when no one is ahead or behind. | The Player page's rule. Every case has a sentence and a test. |
| 15 | The list shows 20 rows at first; "Show 20 more (N left)" adds the next 20. | 571 players make a long page and a large component on a phone. |
| 16 | The value note under the list drops step 5's sentence on lower-case opponents. | The cells show no opponent (change 7). |
| 17 | A top line: "Forecast for GW14 to GW38 · team news saved … · Tap a player to open his page." | It says what the numbers are and how to open a player. Today's table had the tap line in its legend. |
| 18 | Today's table is deleted: its HTML in `app/render.py` (table, legend, cells, note) and `tests/app/test_app_projections.py`. Its checks that still hold moved to `tests/app/test_app_players_screen.py`. | Chunk 6: one list. |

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
