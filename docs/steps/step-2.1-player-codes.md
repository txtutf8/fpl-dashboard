# Step 2.1: Player codes

**Result:** Each row in step 2's `players` table has FPL's stable player code, so this season joins to past seasons.

**Status:** Done (30 Nov 2026). The first daily file with codes gave all 675 players a code. Steps 1 and 2 checks report OK.

**Depends on:** steps 1 and 2. Step 2b uses the same code.

## Why
- FPL gives each player a new `player_id` each season. The player code stays the same in every season.
- Step 2b has `player_code`. Step 2 did not have it, so this season could not join to past seasons.
- Names are not a safe key. On 29 Nov 2026, 8 of 483 returning players had another short name in 2025/26. Example: "Savinho" is now "Sávio".
- Steps 3a.1, 3b and 3c need each player's past seasons: data to learn from, whole-season back-tests and start values.
- It is cheap, and it gives one join rule for all seasons (build-now rule 2).

## Inputs
- FPL's `code` field for each player in `bootstrap-static`. Each deadline snapshot already holds it.
- The saved player lists in `data/`: the daily players files and the deadline snapshots.

## Outputs (contract)
- **Step 1:** `data/daily/YYYY-MM-DD.csv.gz` gets one new column, `code`. It is the last column, so the older columns keep their place.
- **Step 2:** the `players` table gets one new column, `player_code`, after `player_id`. It has the same meaning as `player_code` in step 2b.

Rules:
- A row from a list with a code uses that code.
- The daily files from before step 2.1 have no code: 28 and 29 Nov 2026, and 30 Nov if the merge is after 03:00 UTC that day.
  Their rows get the code of the same `player_id` from another saved list of this season. A player's ID does not change within a season.
- The time limit (`as_of`) does not apply to this fill. The code is a fixed label, not news. FPL had it from the start.
  Step 2 already uses all saved lists in the same way to find a player's club.
- If no saved list gives a code for a player ID, `player_code` stays empty. The loader never guesses.
- The fill works within one season only. Player IDs restart each season. Step 1.4 keeps each season's files apart.

## Package
No new package. The step changes step 1 and step 2:
- `src/fpl/collect/collector.py`: saves `code` in the daily players file.
- `src/fpl/collect/check.py`: a new rule, "Player codes".
- `src/fpl/load/loader.py`: `player_code` in `players`, with the fill from the player ID.
- `src/fpl/load/check.py`: two new rules, "Player codes".
- `tests/collect/`, `tests/load/`: new tests.

## Done when
- [x] The collector saves `code` as the last column of the daily players file. A test proves it.
- [x] The `players` table has `player_code`. Rows from a file with no code get the code from the player ID. Tests prove it.
- [x] Scratch run with live data (29 Nov 2026): all 2022 rows have a code, also the 1348 rows from 28 and 29 Nov.
- [x] Scratch run: each player ID has one code, and each code belongs to one player ID (674 players).
- [x] Scratch run: 526 of 674 players join to at least one past season in step 2b, 483 to 2025/26.
- [x] All tests pass.
- [ ] The first real daily file with codes is saved. The step 1 check reports "Player codes" OK.
- [ ] The step 2 check reports both "Player codes" lines OK, and "all checks OK".

## How to check
- `python -m src.fpl.collect.check`. Line "Player codes": OK when each daily file from the first one with codes gives each player one code.
  An INFO line lists the older files with no codes.
- `python -m src.fpl.load.check`. Two lines "Player codes": every row has a code, and IDs and codes match one to one.
- Before the first daily file with codes, both checks report INFO "no ... codes yet". This is not a problem.

## Out of scope
- No join table and no model. Steps 3a.1, 3b and 3c join by `player_code` themselves.
- No code in `player_gameweeks`. Join it to `players` by `player_id`: within a season, one ID has one code.

## How to revise
- You can change how the loader finds the code. Later steps see no difference if `player_code` stays the same.
