# Step 11b: The Forecast look, the header and the four sections

**Result:** the app gets the Forecast look, the new header and the section bar Week · Players · Plan · Record. Today's content moves into the sections, with no other change.

**Status:** Built (4 Dec 2026). After step 11a. Dashboard only (`app/`, `.streamlit/config.toml`): not on the hourly jobs' path. Done after the look on Streamlit Cloud (watch list).

**Depends on:** step 5 (the page), 5.2 (`app/style.py` and its look test), plan item 9 (data age and the "Check the data" banner). Only their Outputs.

**Decisions it builds** (`docs/design.md`): the look table, "Navigation and header", decisions 3 (time zone), 7 (the old tabs in the new sections), 8 (sections, the bar at the top), 9 (Slate on Record's error cards), 11 (colour fixes).

## Why
- Every later step draws on the new look and lives in one of the four sections. This step makes both once.
- The app must work after every step. So today's tabs move into the sections unchanged, and each later step replaces one section.

## What it builds
| Chunk | What it does | Why it is necessary |
|---|---|---|
| 1. The look | New values in `app/style.py` and `.streamlit/config.toml`: the Forecast colours (with decision 11's fixes), Barlow Condensed and Inter, the shapes, the one glow | One place for every colour, font and radius |
| 2. Neon parts out | Deletes the star field, the planet, Bungee, the glows by card kind, cyan and purple | The design drops them |
| 3. The look test | `tests/app/test_app_look.py` with the new pairs: text 4.5:1 on its background; a mark 3:1 on Ink, Surface, Surface 2 and Track; the white dot on Faint mark; the heat steps rise; no colour value outside `style.py` | The rules stay checked |
| 4. Header | FPL·ORBIT, and at its right a dot and "Data 16 h old" (green, or amber when the data check warns). The amber "Check the data" banner under it. Tagline and planet dropped | The design's header, on every screen |
| 5. Section bar | Week · Players · Plan · Record, four equal segments, 44 px, at the top. Only the open section's code runs. The page address holds the section | One screen at a time, fast; a link opens the right section |
| 6. Today's tabs in the sections | Week: Your team. Players: Projections. Plan: Model team. Record: Track record. Their content does not change | The app works until each section is rebuilt |
| 7. Time helper | One helper for every time on the page: the reader's time zone (`st.context.timezone`) with its name ("12:00 CET"); UTC when there is none | Decision 3; one rule for every time |
| 8. Record's error cards in Slate | The bias chart and Biggest misses: Slate marks, with the sign, the side and a word | Decision 9; cyan and purple are gone |

## Rules
- Every value is a name in `app/style.py`. No colour value anywhere else in `app/` (the test stays).
- Google Fonts, SIL Open Font License; no font files in the repo.
- Colour never carries meaning alone: a sign, a word or a shape goes with it.
- The section bar stays at the top with one CSS rule. If a Streamlit update breaks the rule, the bar scrolls with the page.
- The way to switch sections (`st.navigation` with `position="top"`, or a segmented control with `st.query_params`): the pull request says which, and why.
- An unknown section in the address opens Week.
- The privacy rule stays: no manager name, team name, rank or ID on any screen (R13).

## Done when
- [x] `app/style.py` holds the Forecast values of `docs/design.md`, with decision 11's fixes. The look test checks the new pairs and passes.
- [x] No star, planet, Bungee, cyan or purple is left in `app/`.
- [x] The header shows the dot and the data age; the banner shows only when a save is missing or late (today's tests, in the new look).
- [x] The section bar has four sections. A test proves that the code of a closed section does not run.
- [x] The page address holds the section. A test opens each section from the address. An unknown section opens Week.
- [x] Every time on the page goes through the time helper. Tests: a reader in Europe/Oslo sees "CET"; no time zone gives "UTC".
- [x] Today's content tests pass in their new sections. The pull request lists every test it changed, and why.
- [x] No section scrolls sideways at 390 px. Screenshots of the four sections at 390 px in `docs/img/step-11b-*.png`.
- [x] The appendix's "Look (step 5.2)" part and the header and tab bar lines are deleted from `docs/design.md`. `docs/how-it-works.md` and the status table are updated.
- [ ] On Streamlit Cloud after the merge: the four sections, the header, the time with its zone, on a phone and a laptop (watch list).

## Changes to accept (built 4 Dec 2026)
| # | Change | Why |
|---|---|---|
| 1 | The way to switch: a segmented control kept in step with `?section=` (`st.query_params`), not `st.navigation`. | `st.navigation(position="top")` puts the links in Streamlit's own top bar, and an unknown address shows "Page not found", not Week. `bind="query-params"` writes "Plan" and leaves Week out of the address. Details: `docs/how-it-works.md`, "Step 11b". |
| 2 | Back and Forward in the browser switch sections: when the address changed outside the bar, the address wins. | Not in the plan. Without it, Back changed the address and the page wrote the old section back. One session value (`section_address`). |
| 3 | The page opens on Week (Your team), not on Projections. | The design: Week is the default section. |
| 4 | Plan and Record do not make the projections. Before, every page load waited about 15 s for them. | Only the open section runs. Plan reads saved files only; Record has its own tables. |
| 5 | The spot check's data starts when Record opens, not at every page load. Its live gameweek in Plan and Record comes from the saved results (`sources.newest_gameweek`), not from the projections. | A closed section starts nothing. The two give the same gameweek: the newest finished one. |
| 6 | The calibration chart and "Why we missed" use Slate too, not only the bias chart and Biggest misses. | Neither is a gain or a loss (decision 9's reason). |
| 7 | Streamlit's own controls take Text as their main colour (`primaryColor`): the selected Position and Sort get a Text edge, the switch a Text fill. Info boxes: Slate on Surface 2. Warning and error boxes: amber. | Text means "selected", as in the section bar. Lime stays for "better"; amber means "look here". |
| 8 | FPL's price night stays a calendar day with no zone ("Mon 30 Nov"). | It is FPL's UK night, not a moment: every reader must see the same day. |
| 9 | The filters on Players (position, search, sort) go back to their defaults after a section switch. | Only the open section runs, so Streamlit forgets the closed section's controls. Step 11e decides if they stay. |

## How to check
- `python -m pytest -q tests/app`.
- Open the app at 390 px and on a laptop: the four sections, the header, the time with its zone.

## Edge cases (group F of `docs/edge-cases.md`)
F43 (the browser gives no time zone, or one Python does not know: UTC). Add a test; set the status.

## What can go wrong, and how it shows
- **Streamlit Cloud keeps the old look after the merge:** reboot the app at share.streamlit.io (the old rule in CLAUDE.md).
- **A section's code runs when it is closed:** the page gets slow. The test catches it.
- **The bar does not stay at the top after a Streamlit update:** the bar scrolls with the page. Fix the one CSS rule.
- **A time without its zone:** the test of the helper catches it, if every time goes through the helper.

## Out of scope
- New screens: Player (11c), Week (11d), Players (11e), Plan (11f), Record (11g).
- The Player page and its links (11c).

## Risks
R12 (the data dot and the banner stay), R13 (no manager details), R4 (the back-test labels stay).

## How to revise
Values in `app/style.py` can change without an effect on other steps, if the look test passes.
