# Step 1.4: Season folders

**Result:** Each season's files have their own folder, so a new season never replaces the old one.

**Status:** Planned. **Must be merged before 1 July 2027.**

**Depends on:** steps 1 and 2.

## Why
The files have no season in their path, for example `data/gameweeks/gw01.json.gz`.
In August 2027, this will go wrong:
- The collector sees that `gw01.json.gz` exists. It does not save GW1 of 2027/28. Those results are lost.
- The collector writes the GW1 deadline snapshot of 2027/28 into `data/deadlines/gw01/`. It replaces the frozen 2026/27 snapshot.

Both are data loss that cannot be fixed later (build-now rule 1).

## Method
1. Each season gets a folder: `data/2026-27/`, `data/2027-28/`.
2. The collector finds the season from the dates of the gameweeks, and writes to that season's folder.
3. A job moves the 2026/27 files into `data/2026-27/` once, in the summer. Only this job moves files.
4. The loader takes a `season` argument. Without it, it uses the current season.
5. Step 2.1's code fill (from the player ID) uses only the lists of the same season. Player IDs restart each season.
6. Step 3a.1's start ratings for 2027/28 come from 2026/27. 2026/27 is in step 2's files, not in `data/past`.
   Change `_season_tables` in `src/fpl/model/teams/start.py`: if a season is not in `data/past`, read it from step 2 with `season`.

## Outputs (contract)
- Step 1: the same files, in a season folder.
- Step 2: the same tables. A new optional argument: `season`.

## Done when
- [ ] A test with a fake season change saves GW1 of the new season, and keeps all files of the old season.
- [ ] The move job moves every 2026/27 file and changes no file content. The check compares file sizes and save times.
- [ ] The step 1 check and the step 2 check work for each season.
- [ ] A test with two seasons: one player ID with a different player in each season gets the correct code in each season.
- [ ] Step 3a check, with a fake 2027/28 GW1: "Start ratings (2027-28): from 2026-27" is OK.
- [ ] All tests pass. Both checks report "all checks OK".

## How to check
Run both checks for each season. Then run the season-change test.

## Out of scope
The start-rating method (step 3a.1). Step 1.4 only lets step 3a.1 read 2026/27 (method point 6).

## How to revise
You can change the folder names. Update step 2 at the same time.
