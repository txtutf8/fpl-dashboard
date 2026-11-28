# Step 3b: Minutes

**Result:** For each player and future gameweek, the model gives the chance of each minute bucket.

**Status:** Planned.

**Depends on:** step 2.

## Inputs
From step 2: `player_gameweeks` (minutes and starts history), `players` (status, chance of playing, news, price), `fixtures`.

## Outputs (contract)
| Table | One row per | Columns |
|---|---|---|
| `minute_probs` | player, future gameweek | player_id, gameweek, p_0, p_1_59, p_60_89, p_90 (sum = 1), expected_minutes |

## Method (version 1)
- Rules from recent starts and minutes, with more weight on recent matches.
- FPL's "chance of playing" caps the chance to play.
- A later version can use machine learning (see CLAUDE.md). It must keep the same Outputs.

## Done when
- [ ] Back-test on GW5 to the latest gameweek, with data from before each gameweek only.
- [ ] Calibration: players given 70–80% to play 60+ minutes do so 70–80% of the time, approximately. The same for each bucket.
- [ ] The model beats a simple baseline: "the same minutes as last match".
- [ ] All tests pass. The check reports "all checks OK".

## How to check
`python -m src.fpl.model.minutes.check`. It prints a calibration table per bucket and the score against the baseline.

## Out of scope
Goals, assists and points. Other competitions and midweek fatigue come later.

## How to revise
You can replace the method. Step 3d sees no difference if `minute_probs` keeps its columns.
