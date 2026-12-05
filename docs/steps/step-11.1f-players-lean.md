# Step 11.1f: Players lean, with Points per extra £m, Hot and cold and Price tonight

**Result:** Players answers "who is worth the money?": the value map, the position's 4 best values as cards, and a lighter list. Three Advanced screens give the value sum, form and tonight's prices.

**Status:** Built (5 Dec 2026). Done after Players on Streamlit Cloud (watch list in `docs/steps/README.md`). Dashboard only (`app/`): not on the hourly jobs' path.
What was built, the eight changes to accept and every difference from the pictures: `docs/how-it-works.md`, "Step 11.1f".

**Depends on:** step 11e (the value map, the list, the search), 3d (the value table, the replacement), 11a (expected so far, the starters' average gap), 1.9 (the price forecast, its score, `load.next_price_change`), 5.1 (players FPL hides, owned), 6a and 6b (this week's buys and sells), 1.8 (your team), 11.1b (look, tab bar, Advanced), 11.1e (the lean Player page). Only their Outputs.

**Decisions it builds** (`docs/design.md`): "Screen: Players (lean)", "Advanced: Points per extra £m", "Advanced: Hot and cold", "Advanced: Price tonight"; lean decisions 3 and 5; decision 10 (the price forecast's score leaves Record).

In this file "decision N" is a lean decision (`docs/design.md`, "Lean electric: decisions on the open points", 5 Dec 2026); "Forecast decision N" is one of "Decisions on the open points (PM, 4 Dec 2026)".

**Pictures:** `05-players`, `18-advanced-points-per-extra-m`, `19-advanced-hot-and-cold`, `20-advanced-price-tonight`.

## Why
- Step 11e's list shows 7 numbers per player. The lean screen shows four players as cards and one number per row; the reasons are one tap away.
- The value rule ranked tiny price gaps first (Leno 281 per £m, 4 Dec). Decision 5 fixes the ranking without a change to step 3d's number.

## What it builds
| Chunk | What it does | Why it is necessary |
|---|---|---|
| 1. Filter | GK · DEF · MID · FWD (`VIOLET_FILL`); opens on MID; no "All" (decision 3). The search above the cards finds every position (step 11e) | One position's scale at a time |
| 2. Value map | Step 11e's map in the new look, with "points GW14–38" and the line under it. The lime lines go to the 4 best values by decision 5's rule | The picture of value |
| 3. BEST VALUE cards | The 4 best values (decision 5), 2 by 2, in the sort's order: initials, a flag chip or a "yours" chip, name, "BOU · £6.9m", the sort's number and unit. A tap opens the Player page | The answer |
| 4. Sort | "Sort: next 6 ▾": Next 6 (new, the default), Pts per extra £m, To GW38, Owned, Price change. It orders the cards and the list and names their number | One control for both |
| 5. The lighter list | One line per player: name and tags (flag, yours, step 1.9's "▲ tonight"), club · price, the sort's number. 20 rows, then "Show 20 more". Step 5.1's switch for hidden players. A tap opens the Player page | Every player stays on the screen (decision 3) |
| 6. Advanced metrics row | "Advanced metrics · value per £m, hot and cold, price tonight" | The way to the detail |
| 7. Points per extra £m (Advanced) | Picture 18: the filter; BEST VALUE, the top 6 by decision 5 with a bar on one scale and "+24.6 points for +£0.8m"; PREMIUMS, the 3 highest-priced, `FAINT` bars, the sentence; HOW IT IS WORKED OUT for one row; the small line | The value sum, shown |
| 8. Hot and cold (Advanced) | Picture 19: the key; PLAYERS YOU'RE LOOKING AT (this week's buys and sells, your players, and the best values of the position chosen on Points per extra £m; tags SELL, BUY, YOURS), the sentence about this week's call; WHOLE LEAGUE, 600+ minutes, the 5 furthest ahead and behind, the club sentence (decision 7's rule); WHAT IT MEANS | Form, against the normal gap |
| 9. Price tonight (Advanced) | Picture 20: the key; THIS WEEK'S MOVES; YOUR SQUAD (only a change due in 3 nights) and the line; WHOLE LEAGUE TONIGHT (every rise, the 5 surest falls); HOW GOOD IS FPL'S FORECAST (step 1.9's score, moved from Record's row) | Tonight's prices, and how far to trust them |
| 10. Old content out | Deletes the list's "so far" line, the 6 cells and the 11e sentence, the "All" filter, and Record's "Price forecast" row (step 11.1c), with the tests that test only them (after the same-numbers tests pass) | The screen stays one answer; no feature twice |
## Every lean step (decision 10 of "Lean electric: decisions on the open points", 5 Dec 2026)
- **Pictures, 1:1:** build each screen to its picture in `docs/design/lean-electric/`. Read the matching `.html` file for sizes, spacing and radii; never copy its colour values or its inline `<svg>` into `app/`.
- **Screenshots:** each picture this step builds, at 390 px, 2×, with the app's fonts (Barlow Condensed, Inter; if Google Fonts is blocked, the same families from npm's `@fontsource` packages, as #75 did).
  Save them as `docs/img/step-11.1x-NN-name-390.png`. Show each next to its design picture in the pull request and in `docs/how-it-works.md`: a two-column table, design | built.
- **Differences:** list every difference from the picture, with its reason. The rule wins for data and words, the picture for look and spacing (`docs/design.md`, "Pictures, 1:1").
- **Not drawn, keep:** build the items this file lists under that name. They are features the pictures do not show.
- **Same numbers:** before you delete an old card, write a test that gives it hand-made tables and records its numbers. The same test gives the new screen the same tables and checks the same numbers.
- **Labels:** R4's back-test label and R18's two lines where this file puts them. A test checks each one.
- **Data:** hand-made data and the fake team ID only (`tests/team/fake_fpl.py`). No real team ID anywhere: not in tests, screenshots or the pull request. Public data (deadline copies, FPL's numbers team) is fine for screenshots.
- **Colours:** names from `app/style.py` only. Rings, icons and slanted lines are SVG images (`<img>` with an SVG data address), because `st.html` removes inline `<svg>`.
- **No sideways scroll at 390 px**, except the two boxes the design allows (the player chips, the weeks in Squad lanes). Each tap target is 44 px or more.
- **Not on the hourly jobs' path:** `app/`, tests and docs only. One Code session; it opens the pull request and stops.

## Rules
- **Decision 5:** a player counts in the value ranking only when his price is £0.5m or more above the replacement's (compare in tenths of £m, so £5.4m against £4.9m counts). Under it his number shows in `MUTED`, ranks after every counted player, and the row says "less than £0.5m above Schlager". Step 3d's number does not change (a test compares it with the value table).
- **Next 6** = the sum of his 6 heat cells (step 11e's numbers). A blank gameweek counts 0; a double counts both matches.
- **Hot and cold** uses step 11a's tables; "hot" and "cold" follow decision 7 (10 points from the regular starters' average gap). The whole league counts players with 600+ minutes. The back-test label is in the small line (R4).
- **"Players you're looking at"** needs this week's call (Week's advice, cached) and your team (team ID). With no team ID: the best values of the position only, and one line: "Add your team ID to see your players and this week's call."
- **Price tonight:** the figures are FPL's (`projected_percent_0/1/2`, locked, calibrating); the night's time from `load.next_price_change`, in the reader's zone. "▲ tonight" when tonight's figure is +100% or more; "▲ Sun night", "▲ Mon night" for the first later night at +100% or more; "no change in 3 nights"; "locked"; "no forecast yet" (FPL is calibrating; "–" at the right).
- **The forecast file's age:** a file older than 3 hours gets an amber note with its time (R16: the hour files have holes).

## Not drawn, keep
- The search (step 11e), step 5.1's switch for hidden players, the sorts To GW38, Owned and Price change.
- "Show 20 more" under the list.
- R16's amber note on Price tonight.
- An empty case per screen: no projections yet, no price file yet, no team ID (each one line).

## R4 and R18 on this screen
- R4: Hot and cold's small line ("Expected so far: the model's back-test for GW1 to GW12, plus the forecasts saved from GW13."). A test checks it.
- R18: not on Players.

## Done when
- [x] Pictures 05, 18, 19 and 20 next to the screenshots, with every difference and its reason (the real ranking differs from the picture's: decision 5).
- [x] Decision 5: tests with a player £0.1m, £0.4m, £0.5m and £0.8m above the replacement; the map's lime lines, the cards, the sort and the Advanced list agree.
- [x] Same numbers: the value, points to GW38, the heat cells, owned, the price change markers, so far and vs model, and the price score equal steps 11e, 11.1c and 1.9 for the same tables.
- [x] The filter opens on MID with no "All"; the search finds a player in each position; a card and a row open his Player page.
- [x] Hot and cold: the gap, the +6 line from step 11a's average, the club sentence by decision 7's rule, the tags with and without the fake team ID.
- [x] Price tonight: every second-line case (tonight, a later night, no change, locked, no forecast yet), the amber note for an old file, the score moved from Record (Record's row is gone).
- [x] The Advanced index shows the PLAYERS card with three rows.
- [x] `docs/how-it-works.md` (flowchart), `docs/edge-cases.md` (F49) and the status table are updated. Step 11e's and 1.9's watch-list rows name the new places.

## How to check
- `python -m pytest -q tests/app tests/record`
- Open Players at 390 px: each position, a sort, the list; then each Advanced screen.

## Edge cases (group F of `docs/edge-cases.md`)
F49 (a player less than £0.5m above the replacement), F44 (an unknown link), step 1.9's cases (a locked player, FPL calibrating, a missing hour file).

## What can go wrong, and how it shows
- **A position has fewer than 4 counted players:** the cards show the ones that count; the line under them says how many.
- **The price forecast file is old:** the amber note shows its time; the figures stay FPL's last ones.
- **The advice is not ready:** "Players you're looking at" shows the best values and your players first, and adds the buys and sells when the call is ready.

## Out of scope
- A change to step 3d's value rule or its saved numbers (decision 5 is a dashboard rule). Our own price rule (the 29 Dec decision, step 1.9).

## Risks
R16 (the old-file note on Price tonight), R4 (Hot and cold's label), R13 (the screens show FPL's public data only). Closes nothing.

## How to revise
The sorts and the cards' count can change. The £0.5m gap is a dashboard setting: change it here and in decision 5 together.
