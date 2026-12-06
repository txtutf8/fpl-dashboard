# Step 11.1g: Plan lean, with Squad lanes

**Result:** Plan answers "where is this going?": a ring with the plan's gain and one row per gameweek. The squad lanes move to an Advanced screen and become bars: one bar per player, his name written once.

**Status:** Done (6 Dec 2026: Plan opens on Your team, and Advanced › Squad lanes works on a phone). Built 5 Dec 2026. The last lean electric step. Dashboard only (`app/`): not on the hourly jobs' path.

**Depends on:** step 11f (Plan's views: the switch, the plan in one squad shape, the holders, the played column), 6b and 6b.1 (the plan, chips), 6a.1 (the model team's saved files), 11a (the runs), 1.8 (your team), 11.1b (look, tab bar, Advanced), 11.1d (Week's advice in its lean form). Only their Outputs.

**Decisions it builds** (`docs/design.md`): "Screen: Plan (lean)", "Advanced: Squad lanes"; lean decision 10; Forecast decisions 1 (the switch), 2 (no pitch) and 10 (the runs).

In this file "decision N" is a lean decision (`docs/design.md`, "Lean electric: decisions on the open points", 5 Dec 2026); "Forecast decision N" is one of "Decisions on the open points (PM, 4 Dec 2026)".

**Pictures:** `06-plan`, `21-advanced-squad-lanes`, `22-advanced-squad-lanes-swiped`.

## Why
- Step 11f's lanes are 7 columns of three-letter codes. The lean Plan shows the plan in six rows; the lanes become bars that show each player's time in the squad.

## What it builds
| Chunk | What it does | Why it is necessary |
|---|---|---|
| 1. Switch | Your team · Model team (step 11f; with no team ID it opens on Model team) | Forecast decision 1 |
| 2. THE NEXT 6 WEEKS (`SURFACE_HERO`) | A ring (SVG image) that fills to N of 10 for the whole plan, the gain in its centre ("+32.9", "pts vs holding"); "10 moves. No hits." (or "1 hit, −4"); "8 of 10 runs come out ahead" | The answer |
| 3. One row per gameweek | GW14 to GW19: the gameweek large and "5 free" under it; the moves as chips ("EVA → HAA", step 11f's three-letter codes; in the fixed week the player who comes in is in `VIOLET`); the captain at the right (a C badge over his code). The fixed week is a box with a `VIOLET` edge. A hit: "−4" in bad on its row. A chip: its pill on its row (6b.1) | The plan, week by week |
| 4. The line, the Advanced metrics row, R18 | "Only GW14 is fixed. The rest is redrawn after every update."; "Advanced metrics · squad lanes"; R18's two lines on your team | The way to the detail; R18 |
| 5. Squad lanes (Advanced) | Pictures 21 and 22: the switch; four tiles ("+32.9 vs holding", moves, hits, "8/10 runs ahead"); the whole plan's 10 runs as a fold-out under the tiles (step 11f's bars, closed); the lanes card (below) | Step 11f's lanes, as bars |
| 6. The lanes card | One lane per squad place, grouped GK, DEF, MID, FWD. One bar per player's time in the squad, his name once: bright good bar with `INK` text for this week's arrival ("Gabriel for Ajer"); `LIME_DIM` bar with a good left edge for a planned arrival; `SURFACE_2` bar for today's player; a bar that ends fades out. Captain: a `VIOLET` line along the bottom of the bar in each week he is captain. Headers: "GW14 · fixed" in `VIOLET_FILL` with its column tinted, later weeks dashed | Who holds each place, and for how long |
| 7. Left column, fixed | "GW13 proj · pts": the place's projection for the last played gameweek, ▲ or ▼, and the points he scored in a box (good edge at 6+, dashed on the bench) | Last week, per place |
| 8. The swipe | The weeks scroll sideways inside the card: about 3½ weeks show, the columns snap, the right edge fades, "Swipe for GW17–19 ›". The left column and the group labels stay. The names stick to the left edge (`position: sticky` on the name, `overflow: clip` on the bar) | Six weeks on a phone |
| 9. free moves and the key | One dot per free transfer each week (good filled = used, hollow = saved) and "2 of 5"; a hit "−4" in bad; the key; the line under it | Step 11f's rows under the lanes, in one row |
| 10. Old content out | Deletes step 11f's summary card, lanes and rows under them from Plan, and the tests that test only them (after the same-numbers tests pass) | Plan stays one answer |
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
- **The holders** come from step 11f's code (`plan_view.holders`): a move fills the place of the player who leaves; a Free Hit squad holds its places for its week only, then the old squad returns (E47); a Wildcard's arrivals stay.
- **The rows equal the plan's own numbers** (moves, free transfers, hit, captain, chip): step 11f's test, kept for the new rows and for the dots.
- **The runs** follow Forecast decision 10 for the whole plan (Plan's summary rule). Files saved before step 11a: the count only, as step 11f does (ten tiles), and the ring fills to N.
- **The swipe** is the only sideways scroll on Plan, inside its card. The page itself stays 390 px wide. Each week column is 64 px or more (the picture: about 3½ weeks beside the left column).
- **The model team's lanes** come from its newest saved file (step 6a.1's state rule); its move line and the rule line stay in the small print (step 11f).
- **Codes** stay unique on one screen (E48).

## Not drawn, keep
- The switch on Plan (the picture of Squad lanes shows it; Forecast decision 1) and R18's two lines on your team.
- The whole plan's 10 runs (step 11f's bars) as a fold-out under Squad lanes' tiles.
- The model team's move line and rule line (step 11f) in the small print.
- A first squad: "No GW13 column: the model team's first squad is for GW14." (step 11f).
- No team ID and no model team file: step 6a.1's message.

## R4 and R18 on this screen
- R18: the two lines on Plan (your team) and on Squad lanes (your team). A test checks both.
- R4: not on Plan.

## Done when
- [x] Pictures 06, 21 and 22 next to the screenshots (your team with the fake team ID, the model team's real file, a week with a chip, a Free Hit that returns), with every difference and its reason.
- [x] Same numbers: the gain, N of 10, moves, free transfers, hits, captain and chip per week equal step 11f's for the same plans.
- [x] The bars: one bar per player per stay; a player who leaves and returns (Free Hit) gets two bars; the name once per bar; the captain line in each week he is captain.
- [x] The swipe in Chromium at 390 px: the page does not scroll sideways; the left column and the names stay; the columns snap.
- [x] Step 11f's summary card, lanes and rows are gone from Plan; the Advanced index shows the PLAN card. All ten Advanced screens are built.
- [x] `docs/design.md`'s status says the lean build is done; the last appendix parts are gone.
- [x] `docs/how-it-works.md` (flowchart), `docs/edge-cases.md` and the status table are updated. Step 11f's watch-list row names the new places.

## How to check
- `python -m pytest -q tests/app`
- Open Plan at 390 px with the model team; open Squad lanes; swipe to GW19.

## Edge cases (group E of `docs/edge-cases.md`)
E47 (a Free Hit or Wildcard in the lanes), E48 (two codes that start alike).

## What can go wrong, and how it shows
- **Sticky names break in a browser:** the names scroll with the bars, but each bar still carries its name. The screenshot from Chromium is the check.
- **A long name in a one-week bar:** cut with "…"; the full name is in the bar's label and in the moves line.

## Out of scope
- New plan rules (6b, 6b.1). Overrides (6c).

## Risks
R18 (both lines, two places), R19 (the chip pills follow 6b.1's rules). Closes nothing.

## How to revise
The bar colours and the column width can change with the picture. The plan's numbers come from steps 6b and 6b.1 and do not change here.
