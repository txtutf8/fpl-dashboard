# Step 3d: Points engine

**Result:** Projected FPL points for every player in every remaining gameweek, saved before each deadline.

**Status:** Planned.

**Depends on:** steps 2, 3a, 3b, 3c.

## Inputs
- Step 3a: `match_predictions`.
- Step 3b: `minute_probs`. The chances are for one match; in a double gameweek they apply to each match.
  `minutes_1_59` and `minutes_60_89` (added 29 Nov 2026) give each bucket's minutes for goals, assists and other per-90 rates.
- Step 3c: `player_rates`. `dc_prob_60_89` (added 29 Nov 2026) gives the defensive-contribution chance in a 60–89-minute match; in 1–59 minutes use 0.
  Read "Notes for step 3d" in `step-3c-rates.md`: how to turn shares into goals and assists, and how the rates differ by minute bucket.
- Step 2: `players`, `fixtures` (price, position, opponent).

## Outputs (contract)
| Output | Content |
|---|---|
| `projections` table | variant, player_id, made_for_gameweek, target_gameweek, fixture_id, opponent_team_id, home, p_0, p_1_59, p_60_89, p_90, pts_appearance, pts_goals, pts_assists, pts_clean_sheet, pts_defensive, pts_bonus, pts_deductions, xpts |
| `data/projections/<variant>/gwNN.csv.gz` | The `projections` table for one variant, saved before the GW**NN** deadline. Frozen after the deadline. |
| `config/variants.json` | The active variants: name, role (main or challenger), start gameweek, one-line description, settings. Max 4 active: 1 main, 3 challengers. |
| `value` table | player_id, made_for_gameweek, xpts_to_gw38, replacement_xpts, replacement_price, pts_per_extra_m, captain_share, pts_per_extra_m_with_captain |

`value` uses the "points per extra £m" rule in CLAUDE.md. Replacement = the best cheap player at the same position who starts most games.

## Method
- For each minute bucket, compute the points with the FPL scoring rules for the position.
- Weight each bucket's points by its chance. Add the parts to get `xpts`.
- Clean sheets, 2 appearance points and goals-conceded deductions count only at 60+ minutes.
- A double gameweek gives one row per fixture.

## Variants
- Each variant is the same engine with different settings or one changed part. See "Testing a change" in `docs/steps/README.md`.
- At each deadline, the job runs every active variant with the same frozen data.
- Version 1 has one variant: `main`. The support for more variants is built in from the start (build-now rule 2).

## Done when
- [ ] Five hand-calculated examples match the engine to 0.01 points (one per position, one double gameweek).
- [ ] The parts add up to `xpts` for every row.
- [ ] Two variants (for example `main` and a test variant with one different setting) run in the same job and save separate files.
- [ ] The Action saves `data/projections/<variant>/gwNN.csv.gz` in the deadline window, and this step's check confirms it was saved before the deadline.
- [ ] Back-test on past gameweeks: our average error is shown next to FPL's `ep_next` error.
- [ ] All tests pass. The check reports "all checks OK".

## How to check
`python -m src.fpl.model.points.check`. It prints the hand examples, the back-test error and FPL's error.

## Out of scope
The optimizer (best team, transfers, chips). Market prices.

## How to revise
You can change the scoring of a part. Steps 4 and 5 see no difference if `projections` keeps its columns.
If FPL changes its scoring rules, update this step only.
