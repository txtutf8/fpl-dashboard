# Step 11.1b: The electric look, the tab bar and the Advanced tab

**Result:** the app gets the electric colours, a header with the time to the deadline, a tab bar at the bottom with five tabs, and an Advanced tab that later steps fill.

**Status:** Built (5 Dec 2026). Dashboard only (`app/`, `.streamlit/config.toml`): not on the hourly jobs' path. Done after the tab bar on a phone (watch list).
What was built, the screenshots, every difference from the pictures and the changes to accept: `docs/how-it-works.md`, "Step 11.1b".

**Depends on:** step 11b (the look's names in `app/style.py`, the sections and `?section=`, the header, `app/times.py`), step 5 (data age, the banner). Only their Outputs.

**Decisions it builds** (`docs/design.md`, "Lean electric"): "The look: electric", "Navigation", "The Advanced tab"; decisions 1 (tab bar) and 9 (colour test).

In this file "decision N" is a lean decision (`docs/design.md`, "Lean electric: decisions on the open points", 5 Dec 2026); "Forecast decision N" is one of "Decisions on the open points (PM, 4 Dec 2026)".

**Pictures:** `13-advanced` (the Advanced index), and the header and tab bar at the top and bottom of every picture (compare with `01-week`, `07-record`).

## Why
- Every later lean step needs the new look, the tab bar and the Advanced row. Built once here, the screens of steps 11b to 11f change colour with no other change.

## What it builds
| Chunk | What it does | Why it is necessary |
|---|---|---|
| 1. Electric values | New values for every name in `app/style.py` (the table "The look: electric"), three new names (`SURFACE_HERO`, `VIOLET`, `VIOLET_FILL`), the five heat steps, Barlow Condensed 500 | One place for the look; the names stay |
| 2. The main card and the page glow | A class for `SURFACE_HERO` (2 px `VIOLET` top line, the glow `0 0 28px` of `#7B2FF7` at 22%); the radial glow at the top of each screen, 340 px | Each screen's one main card (the later steps use it) |
| 3. The look test | `tests/app/test_app_look.py` reads the table "The look: electric" (not "The look: Forecast"). New: the bad-text rule (decision 9), white on `VIOLET_FILL`, `VIOLET` text on the three card backgrounds | The test follows the design that is built |
| 4. Header | FPL·ORBIT (its dot in good). Right: the data dot and "Data 16 h", then a pill "GW14 · 1d 3h" (the time left in `VIOLET`; "No deadline left" when none). The pill's label holds the deadline's day and time in the reader's zone. On Player and Advanced screens a back link ("‹ Players", "‹ Advanced") takes the name's place | The time left on every screen; a way back |
| 5. Tab bar | Five tabs at the bottom: Week · Players · Plan · Record · Advanced. An icon (SVG image) over a word, 68 px high. Selected: `VIOLET` icon, white word; others `MUTED`. Five links that set `?section=`. One CSS rule fixes it to the bottom; room under the last row | Decision 1 |
| 6. Advanced tab | `?section=advanced`: the title "Advanced metrics", its line, and one card per screen group with its rows (picture 13). A registry in `app/advanced.py` lists the 10 screens; a row shows only when its screen is built. With none built: "The Advanced screens come with steps 11.1c to 11.1g." | One place that later steps fill |
| 7. Two shared parts | The "Advanced metrics" row (44 px or more, it names the screen's own Advanced screens, a link to each) and the Advanced screen frame ("‹ Advanced", the label "ADVANCED · PLAYER", the title, one or two lines) | Every later step uses them |
| 8. Section bar out | Deletes step 11b's section bar at the top and its tests (their links move to the tab bar's tests) | One way to move between screens |

The Advanced screens' names in the address (`?section=advanced&screen=<name>`; a player screen adds `&player=<id>`):

| Name | Screen | Card | Built in |
|---|---|---|---|
| `call-runs` | The call: 10 runs | WEEK | 11.1d |
| `twenty-matches` | 20 matches like this one | PLAYER | 11.1e |
| `build-up` | How the points build up | PLAYER | 11.1e |
| `minutes` | Minutes | PLAYER | 11.1e |
| `value` | Points per extra £m | PLAYERS | 11.1f |
| `hot-cold` | Hot and cold | PLAYERS | 11.1f |
| `price-tonight` | Price tonight | PLAYERS | 11.1f |
| `squad-lanes` | Squad lanes | PLAN | 11.1g |
| `spot-check` | Spot check | RECORD | 11.1c |
| `back-test` | Back-test by season (no picture) | RECORD | 11.1c |

An unknown screen name opens the Advanced index with one line: "No Advanced screen with this name." (as step 11c's unknown player).

## Rules
- **Only the values change** for the screens of steps 11b to 11f. Their layout stays until their lean step. A test checks that no colour value is written outside `app/style.py` (as today).
- **The colour test** (decision 9): bad text only on `INK`, `SURFACE`, `SURFACE_HERO`; a mark only on `SURFACE_2` and `TRACK`. `FAINT` is a mark only, never text.
- **The tab bar never hides text:** the page leaves room (68 px and Streamlit's own margin) under the last row. If a Streamlit update breaks the fixed position, the bar sits at the end of the page and still works.
- **Back and Forward** work between tabs and into Advanced screens (step 11b's rule). An unknown section opens Week.
- **Only the open screen runs** (step 11b): the Advanced index reads no data.
- **The time left** comes from step 11d's deadline helper (`week_view.deadline`), in whole days and hours ("1d 3h", "5h", "under 1h").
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

## Not drawn, keep
- The amber "Check the data" banner under the header (R12) and step 5's data age rules (the dot turns amber; the 6-hour rule near a deadline).
- Every time in the reader's zone with its name (step 11b, `app/times.py`).

## Done when
- [x] `app/style.py` holds every value of "The look: electric"; the look test reads that table and passes, with the bad-text rule (`test_style_py_holds_the_electric_tables_values`, `test_no_bad_text_on_surface_2_track_or_the_boxes`).
- [x] The header and the tab bar match pictures 01 and 07 (top and bottom), on Week, Players, Plan and Record (old content, new colours). Screenshots next to the pictures (`docs/how-it-works.md`, "Step 11.1b", with every difference and its reason).
- [x] The Advanced index matches picture 13 with a hand-made registry where all 10 screens are built (a screenshot), and shows the empty line with the real registry (`test_the_advanced_tab_shows_the_index`).
- [x] Tests: the five tab links and the selected tab; `?section=advanced`; `&screen=<name>` for a built and an unbuilt screen; an unknown screen; Back to the last tab; the pill for a hand-made deadline (1d 3h, 5h, under 1h, none left); the back link on the Player page (`tests/app/test_app_sections.py`, `tests/app/test_app_nav.py`, `tests/app/test_app_player.py`).
- [x] The section bar of step 11b and its tests are gone; no feature is lost (its links are the tab bar's).
- [x] No text under the tab bar at 390 px (a script checks the last row's bottom against the bar's top, as #76 did): Week, Players, Plan, Record, Advanced and a Player page, 67 to 86 px of room.
- [x] `docs/how-it-works.md` (with a Mermaid flowchart of the navigation), `docs/edge-cases.md` (F50) and the status table are updated. A watch-list row: the tab bar on a phone after the merge.

## How to check
- `python -m pytest -q tests/app`
- Open the app at 390 px: the four tabs and Advanced; Back in the browser.

## Edge cases (group F of `docs/edge-cases.md`)
F44 (an unknown link), F50 (the tab bar's fixed position breaks after a Streamlit update), F43 (no time zone: UTC).

## What can go wrong, and how it shows
- **Streamlit changes its page frame:** the tab bar sits at the end of the page. The links still work (a test checks the links).
- **A colour fails contrast:** the look test fails before the merge.
- **The old screens look wrong in the new colours:** the screenshots show it; fix the names they use, not the values.

## Out of scope
- The lean screens and the Advanced screens themselves (steps 11.1c to 11.1g). A screen's row in the index turns on in its own step.

## Risks
R12 (the data age and the banner stay in the header). Closes nothing.

## How to revise
A value in `app/style.py` can change with the look table and the look test. A new Advanced screen adds one registry row and one row in this file's table.
