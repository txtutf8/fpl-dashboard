# Step 5: Dashboard v1

**Result:** A web page, also for the phone, with two tabs: Projections and Track record.

**Status:** Done (30 Nov 2026). Live at https://txtutf8-fpl.streamlit.app (Python 3.12, branch `main`, file `app/streamlit_app.py`). All tests pass.
Done after the app runs on Streamlit Community Cloud and opens on a phone (watch list). Ten choices, accepted 30 Nov 2026 (see "Choices").

**Depends on:** steps 2, 3b, 3d and 4.

## Inputs
- Step 3d: `projections` and `value` for main, made with the newest data (see choice 1). The saved files in `data/projections/main/` (the form factor). `config/variants.json` (roles, start gameweeks).
- Step 4: `record.tables("live")` and `record.tables("backtest")`: `summary`, `calibration`, `bias_by_position`, `biggest_misses`, `errors`, `luck`, `pick_quality`, `variant_comparison`.
- Step 3b: `minute_probs` (expected minutes, for the panel). **New input**: the plan did not list it. It is an Output of an earlier step, so the contract allows it.
- Step 2: `players` (names, clubs, prices: the newest list), `teams`, `player_gameweeks` (the newest gameweek with results).

## Outputs
- A Streamlit app in `app/`. Entrypoint: `app/streamlit_app.py`. Packages: `app/requirements.txt`. Look: `.streamlit/config.toml`.
- Hosting: Streamlit Community Cloud, with access by invitation only (see "Hosting").
- No data. The app writes nothing to `data/`.

## Design
Follow `docs/design.md`, section "Version 1", exactly: labels, columns, colours and charts. Every element is on the page:

| Design element | On the page |
|---|---|
| Header: title, "… · Data updated after GWNN", tab bar | Yes. NN = the newest gameweek with saved results (GW11 on 29 Nov 2026). |
| Header: "Data saved N h ago"; the "Check the data" banner (added 30 Nov 2026, plan item 9, risk R12) | Yes. Rules: `docs/how-it-works.md`, "Data age, warnings and spot check". The "older than 6 hours" rule starts 2 hours before the deadline, not 24 (accepted 30 Nov 2026, PR #32): the jobs refresh only in the last 3 hours, so a 24-hour rule warns for about 15 hours before every healthy deadline. |
| Track record: Spot check at the end (added 30 Nov 2026, risk R7) | Yes. 3 random players: price, flag, next match, last gameweek's points. |
| Filters All, GK, DEF, MID, FWD; sort by "To GW38" | Yes. Also a search box and "Show 20 more" (choice 9). |
| Columns Player (position · club), Price, Next 6 gameweeks (points, opponent; lower-case = easier), To GW38, Pts per extra £m | Yes. |
| Cell colours below 3.5 / 3.5–5 / 5–7 / 7+ (white text) | Yes. |
| Legend "Low → High", "Tap a player to see how the number is built" | Yes. A tap selects the player; on a phone the page scrolls to the panel. |
| "Below floor" in orange; "with captain: X" for the 3 likely MID/FWD captains; note with the replacements | Yes. |
| Panel: three tiles, Step 1 minute buckets (chance with a bar, points if so, weighted points) and its note, Step 2 parts (Saves for goalkeepers; deductions in orange), Total, comparison box | Yes. Beside the table on a computer, below it on a phone. |
| Track record: Model comparison card (2+ variants), subtitle, four key numbers, calibration chart, bias by position, why we missed, luck table, biggest misses | Yes. |

## Choices (accepted 30 Nov 2026)
1. **Projections come from step 3d's engine now, not from the newest saved file.** No saved file exists before GW13.
   After a deadline, the newest saved file is for a gameweek that has started. When a file is current, the engine gives the same numbers: same data, same code.
   The saved files feed the form factor. Cost: about 15 seconds per state of the data, made in the background.
2. **Fixture factor** = his points in a full match (`pts_90`) in this match ÷ his average over his remaining matches. His rates are the same in every match, so only the fixture changes it.
3. **Lower-case opponent** = a fixture factor above 1 for this player. One rule for the table and the panel. A club's opponent can be easy for its forwards and hard for its defenders.
4. **Form factor** = his `pts_90` now ÷ his `pts_90` in main's file saved about 4 deadlines ago (the newest at least 4 back, else the oldest), on the same matches.
   The model has no form multiplier: form enters through the rates (recent matches weigh more) and the team ratings. This shows how far recent matches moved him. It shows "–" until GW14.
5. **Points per minute method** = `pts_90` × expected minutes ÷ 90: a straight line in minutes. The difference then shows only the effect of the minute buckets.
   One sentence by the sign: ours is lower (60+ minute points), higher (1 appearance point and more chances per minute in short games), or the same.
6. **The luck table's chance** = the smaller of the goals chance and the assists chance. The cell says which. Step 4 gives no single chance.
   The points luck score shows always (it has its own spread). On 29 Nov many top rows are assists from small xA: FPL counts assists that xA does not (edge case E8).
7. **Biggest misses** "of the last gameweeks" = the 5 largest errors of the last 3 scored gameweeks.
8. **A switch Live | Back-test, and a season choice.** Step 4 says the back-test must carry its label. The live record shows first once it has results. "All seasons" uses the newest season for luck and misses.
9. **20 rows, then "Show 20 more", and a search box.** 674 players are too many for a phone page. The sort stays "To GW38".
10. **Key numbers:** "Our error vs FPL's projection" uses step 4's rows with FPL's number (ours on the same rows). The comparison card shows each challenger's typical error with its difference to main on the shared rows.

## Result (29 Nov 2026)
Local run with the repo's data. Projections for GW13 to GW38, team news from 29 Nov 07:35 UTC.
- Top to GW38: Haaland 111.3 (4.1 per extra £m; with captain 8.9), Gabriel 110.6, Tavernier 102.8 (23.5; with captain 32.9).
- Replacements: GK Walton 46.2 points (£4.4m), DEF Thomas 71.2 (£4.0m), MID Schlager 58.2 (£4.9m), FWD Delap 68.9 (£5.3m). 81% of players are below the floor.
- Panel, Haaland GW13: expected minutes 78, fixture factor ×1.02, 4.98 points; points per minute method 4.92 (+0.06).
- Back-test, all seasons: average error ±1.00, bias +0.01, top-10 hit rate 1.6 of 10, ours ±0.98 against FPL ±1.13 (56,241 player-gameweeks). Why we missed: minutes 37%, injury 9%, finishing 2%, other 52%.
- Live record: no scored gameweek yet. The tab says so and shows the luck table of 2026/27.
- Times: projections 15 seconds (once per state of the data), back-test 79 seconds in the background, peak memory about 470 MB.
- Phone (390 px wide, emulated iPhone 13): no sideways page scroll; tables scroll inside their box; a tap on a row opens the panel below.

## Done when
- [x] Both tabs show real data, with the "Data updated after GWNN" line. Local run, 29 Nov 2026: GW11.
- [x] Every element in `docs/design.md` version 1 is on the page. See "Design". The form factor shows "–" until GW14 (choice 4).
- [x] The luck table sorts by the chance of pure luck, and shows the luck score only with 2+ xG or 2+ expected assists. Tests with step 4's tables and hand rows.
- [x] The model comparison card judges "better" by the typical error. A test recounts the gameweeks from the errors table.
- [x] The back-test record is cached: a page load does not wait for it (it takes about 1 minute; about 3 minutes with step 4.2's ranges). Background work; a test proves `get` returns at once.
- [x] The page works at phone width. Wide tables scroll inside their box.
- [x] The page opens on a phone and works. Live on Streamlit Community Cloud since 30 Nov 2026: https://txtutf8-fpl.streamlit.app
- [x] All tests pass. 494 pass (32 new).

## How to check
1. On a computer: `pip install -r app/requirements.txt`, then `streamlit run app/streamlit_app.py`. Open the address it prints.
2. Compare each element with `docs/design.md` (the table in "Design" above lists them).
3. On the web: open the app link on a phone. Tap a player: the panel opens below the table. Open Track record, then Back-test: it fills within about 3 minutes (step 4.2).

## Hosting (Streamlit Community Cloud)
Done once, by hand, on Streamlit's website (a Code session cannot do it). Facts from Streamlit's docs (checked 29 Nov 2026; they can change):
1. Sign in at share.streamlit.io with GitHub. Create an app from `txtutf8/fpl-dashboard`, branch `main`, file `app/streamlit_app.py`.
   In "Advanced settings" choose Python 3.12 (as the tests). Streamlit reads `app/requirements.txt` first, because it sits next to the entrypoint.
2. Sharing: "Only specific people can view this app". Invite each viewer by email. A workspace can have one private app.
3. Limits: 690 MB memory guaranteed, up to 2.7 GB. The back-test peaks at about 470 MB.
4. The app follows the branch, so it shows new data after each collector run. A sleeping app wakes on the next visit.
5. On a phone, open https://txtutf8-fpl.streamlit.app/~/+/ (5 Dec 2026). It is the app without Community Cloud's frame: no white top, no "Hosted with Streamlit" button and no "Created by" tag over the tab bar (edge case F55).
   The frame is Streamlit's own page, so the app cannot change it. A sleeping app may show a blank page at /~/+/: open the normal address once to wake it.

## Package
- `app/streamlit_app.py`: the page (header, tabs, filters, the tap-able table, the panel, the Track record cards).
- `app/sources.py`: reads the inputs; background work with one result per state of the data.
- `app/projections_view.py`, `app/record_view.py`: the numbers of each tab. No Streamlit inside.
- `app/render.py`, `app/style.py`: HTML and CSS. `.streamlit/config.toml`: theme colours and fonts.
- `app/freshness.py`: the save times of the saved files, the header's data age and the warning rules (30 Nov 2026, risk R12).
- `app/spot_check.py`: the spot check's 3 random players (30 Nov 2026, risk R7).
- `app/requirements.txt`: `requirements.txt` + Streamlit. The tests job installs it; the hourly jobs do not.
- `tests/app/`: 74 tests (fake world; step 4's fake records with two variants; step 2's fake files for the warnings and the spot check; the whole page with Streamlit's test runner).

## Out of scope
The later tabs in `docs/design.md` (My team, Transfer plan, Chips, Other comps, Draft, Emergency fix).

## How to revise
You can change the look. The data steps see no difference.
- The three explanations (fixture factor, form factor, points per minute) live in `projections_view.py`. A change there changes no saved number.
- If a later step saves the back-test tables in a file, `sources.record_data` can read that file instead. The page stays the same.
