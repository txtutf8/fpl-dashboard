# Step 11.1e: Player lean, with 20 matches, How the points build up and Minutes

**Result:** the Player page answers "is he worth it?": a player card with his next match, his next 6, and his points against the prediction week by week. The detail moves to three Advanced screens.

**Status:** Built (5 Dec 2026). Done after the Player page on Streamlit Cloud (watch list in `docs/steps/README.md`). Dashboard only (`app/`): not on the hourly jobs' path.
What was built, the differences from the pictures and the changes to accept: `docs/how-it-works.md`, "Step 11.1e".

**Depends on:** step 11c (the Player page's views), 11.1a (season points by part), 11a (expected so far, week by week), 3d and 3d.1 (projections, ranges, points per bucket), 3b (minutes), 5 (the build-up panel's parts), 11.1b (look, tab bar, Advanced). Only their Outputs.

**Decisions it builds** (`docs/design.md`): "Screen: Player (lean)", "Advanced: 20 matches like this one", "Advanced: How the points build up", "Advanced: Minutes"; lean decisions 4 and 7 (Player's words).

In this file "decision N" is a lean decision (`docs/design.md`, "Lean electric: decisions on the open points", 5 Dec 2026); "Forecast decision N" is one of "Decisions on the open points (PM, 4 Dec 2026)".

**Pictures:** `04-player`, `15-advanced-20-matches`, `16-advanced-build-up`, `17-advanced-minutes`.

## Why
- Step 11c's page has nine cards. The lean page keeps the answer and moves the detail one tap away.

## What it builds
| Chunk | What it does | Why it is necessary |
|---|---|---|
| 1. Search and chips | "‹ Players"; a search field ("Search any player"); a row of chips: the players opened this session, at most 8, the selected one in `VIOLET_FILL`. A tap swaps the player in place. The row scrolls sideways in its own box | Move between players without going back |
| 2. Player card (`SURFACE_HERO`) | Initials, name, "FWD · Man City · £15.7m · owned by 76%"; expected points next match large, "expected · GW14 at BRE"; the range bar, "floor 1", "ceiling 11" (step 3d.1) | The answer |
| 3. NEXT 6 | Six heat cells with the gameweek over each and the opponent under it; the sum at the right | The next weeks |
| 4. POINTS VS PREDICTION | One column per played gameweek on 0–15: the dot (predicted), the diamond (scored; good at 6+), the line between them (good when he beat it, bad when he fell short); hauls over 15 at the top; the scored number and the gameweek under each column; the totals and the gap; "Beat the prediction in N of M weeks." | Replaces "His season" and "Week by week" |
| 5. Two status rows | Minutes ("88% chance of 60+ minutes in GW14": Nailed, Likely, Rotation risk, Out) and Form ("25 more points than predicted. Regulars average about +6.": Hot, Cold, Normal). Decision 7 | Why, in two lines |
| 6. Advanced metrics row | "Advanced metrics · 20 matches, build-up, minutes" | The way to the detail |
| 7. 20 matches like this one (Advanced) | Picture 15: 20 tiles, the three counts; FLOOR, MIDDLE, CEILING with the sentence rule; THIS SEASON SO FAR, one tile per played gameweek, "Hauled in N of M weeks", "= N in 20", "More often than …" | Step 11c's card, moved |
| 8. How the points build up (Advanced) | Picture 16: the waterfall of next match's parts (step 5's parts), the season figure per part at the right with ▲ or ▼ (step 11.1a's table ÷ weeks), IN ONE LINE (two split bars: playing, attack, defence, bonus), the biggest gap sentence | Step 11c's card, with the season beside it |
| 9. Minutes (Advanced) | Picture 17: the chance of 60+ large; four rows (Full 90, 60 to 89, 1 to 59, Doesn't play) with chance and points if so (step 3d's points per bucket); "Chance × points, added up"; THIS SEASON, one bar per gameweek, the four counts, the sentence | Step 11c's card, moved |
| 10. Old content out | Deletes step 11c's three tiles, His season, Week by week, 20 matches, build-up, minutes and "Top at his position" from the page (decision 4), and the tests that test only them (after the same-numbers tests pass) | The page stays one answer |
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
- **The Advanced player screens** take the same chips and search as the page (`&player=<id>` in the address), so any player opens there too.
- **Predicted** = expected so far, week by week (step 11a): back-test for the weeks before the first live file, saved forecasts after. The line under the chart says which (R4).
- **Season figures on the build-up** come from step 11.1a only: the sum per part ÷ the weeks counted. Points lost are left out of the "gained" bars. A part at 0 both ways is left out; `other` shows as its own row when it is not 0.
- **The waterfall's numbers** are step 5's parts of next match's forecast; their sum equals the expected points (a test, to 2 decimals).
- **The sentence rules** of 20 matches stay step 11c's (`SAME`): above, below or close to the middle outcome.
- **Judgement words only by rule** (step 11c): "Hot", "Cold" and the minutes words come from decision 7.
- **Charts:** straight lines in HTML and CSS; any slanted line or curve is an SVG image.

## Not drawn, keep
- Step 11c's hidden player (status `u`): "Hidden by FPL: <FPL's news>" under the name; no forecast cards; his points vs prediction still shows.
- A double or blank gameweek in the next 6 and on 20 matches (step 11c's rules; watch list).
- The flag chip on the card when FPL flags him ("75%" in look here).
- An unknown player link (F44): step 11c's message and a way back.

## R4 and R18 on this screen
- R4: the line under POINTS VS PREDICTION ("Predicted: back-test for GW1–12 (in-sample), saved forecasts from GW13."). A test checks it.
- R18: not on Player.

## Done when
- [ ] Pictures 04, 15, 16 and 17 next to the screenshots (a forward with a haul over 15, a keeper, a hidden player), with every difference and its reason.
- [ ] Same numbers: expected next match, floor, ceiling, next 6, scored and expected so far, the gap, the 20 tiles' counts, the minutes chances and points per bucket equal step 11c's for the same tables.
- [ ] The build-up's season column equals step 11.1a's sums ÷ weeks for a hand-made player; the waterfall adds up to the expected points.
- [ ] The status words follow decision 7 (a test per word, "Out" included).
- [ ] The chips: at most 8, the newest first, a tap swaps in place; the search finds any position.
- [ ] Step 11c's removed cards and "Top at his position" are gone; the Advanced index shows the PLAYER card with three rows.
- [ ] `docs/how-it-works.md` (flowchart), `docs/edge-cases.md` and the status table are updated. Step 11c's watch-list rows name the new places.

## How to check
- `python -m pytest -q tests/app tests/record`
- Open Haaland's page at 390 px (`?section=players&player=<id>`), then each Advanced screen from its row.

## Edge cases (groups D and F of `docs/edge-cases.md`)
D18 (a double or blank gameweek on the Player page, step 11c's rules); F44 (an unknown link); F47 (an `other` part).

## What can go wrong, and how it shows
- **Step 11a's tables load late after a restart:** POINTS VS PREDICTION and Form say "loading" for up to a minute; the card and NEXT 6 show first (step 11c's rule).
- **A season figure looks too high:** it is per week counted, not per match; the line under the card says "a week this season".

## Out of scope
- New data beyond step 11.1a. "Top at his position" (decision 4: Players gives it).

## Risks
R4 (the prediction's label), R7 (the page's numbers stay those the spot check compares). Closes nothing.

## How to revise
The cards can change order. The numbers come from steps 3d, 11a and 11.1a and do not change here.
