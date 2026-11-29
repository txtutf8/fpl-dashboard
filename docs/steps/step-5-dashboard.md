# Step 5: Dashboard v1

**Result:** A web page, also for the phone, with two tabs: Projections and Track record.

**Status:** Planned.

**Depends on:** steps 3d and 4.

## Inputs
- Step 3d: `projections` (newest saved file, and the engine for the "How the number is built" panel).
- Step 4: `summary`, `calibration`, `bias_by_position`, `biggest_misses`, `errors`.
- Step 2: `players`, `teams` (names, prices).

## Outputs
- A Streamlit app in `app/`.
- Hosting: Streamlit Community Cloud, with access by invitation only.

## Design
Follow `docs/design.md`, section "Version 1", exactly: labels, columns, colours and charts.

## Done when
- [ ] Both tabs show real data, with the "Data updated after GWNN" line.
- [ ] Every element in `docs/design.md` version 1 is on the page.
- [ ] The luck table sorts by the chance of pure luck, and shows the luck score only with 2+ xG or 2+ expected assists.
- [ ] The model comparison card judges "better" by the typical error.
- [ ] The back-test record is cached: a page load does not wait for it (it takes about 1 minute).
- [ ] The page works at phone width. Wide tables scroll inside their box.
- [ ] The page opens on a phone and works.
- [ ] All tests pass.

## How to check
Open the app link. Compare each element with `docs/design.md`.

## Out of scope
The later tabs in `docs/design.md` (My team, Transfer plan, Chips, Other comps, Draft, Emergency fix).

## How to revise
You can change the look. The data steps see no difference.
