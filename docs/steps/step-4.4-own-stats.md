# Step 4.4: Our own stats

**Result:** five new stats per player, made from the match data we already save. Step 4.3 tests each one against the model's misses.

**Status:** Built (6 Dec 2026). Not on the hourly jobs' path: `src/fpl/stats/` and `tests/stats/` only. No model change, no dashboard change.
Real data: the check says "all checks OK" in 15.2 s for 5 seasons. Deserved points predict the next match better than real points in every season (typical error 2.436 against 2.486, 35,688 matches).
The club defence factor's weights: half-life 8 club matches, k 16, chosen on 2025/26 and tested on 2026/27 (`src/fpl/stats/defence_weights.json`).
What was built, the rules chosen and the 12 changes to accept: `docs/how-it-works.md`, "Step 4.4: our own stats".

**Depends on:** step 2 (`player_gameweeks`, `fixtures`, `players`) and step 3a (team ratings). Only their Outputs, as their files describe them.

## Why
- FBref lost its advanced data in January 2026 (`docs/literature.md`). There is no free source of pass, carry or pressure data.
- But FPL gives, for each player in each match: minutes, starts, goals, assists, xG, xA, xG conceded, tackles, clearances, blocks and interceptions,
  recoveries, saves, bonus, the bonus points score (BPS), threat and creativity. We save all of it (step 1).
- From these we can make stats that FPL does not show. Each one measures a driver in `docs/drivers.md` that the model does not use yet.
- The rule stays: a stat goes into the model only if the back-test error goes down (step 4.3, then a challenger variant). Otherwise it is for display only.

## The five stats
| # | Stat | What it measures | Driver | Data |
|---|---|---|---|---|
| 1 | Deserved points | The points his chances were worth: xG, xA and xG conceded in place of goals, assists and goals conceded. No finishing luck. | luck display; B7, B8 | `player_gameweeks` |
| 2 | Defensive actions against each opponent | How many defensive actions each club forces from its opponents, per 90 minutes. Gives a fixture factor for the defensive-contribution chance. | C2 | `player_gameweeks`, `fixtures` |
| 3 | Threat and creativity trend | His threat and creativity per 90 minutes in his last 5 matches against his season rate. May show a new role before xG does. | B6 | `player_gameweeks` |
| 4 | With or without a teammate | His share of the team's xG and xA in matches with and without each key teammate (the club's top 3 by xG share). | A4, B3 | `player_gameweeks` |
| 5 | Early substitutions by score | How often he comes off before 60 minutes when his team wins by 2+ goals, against other matches. | A6 | `player_gameweeks`, `fixtures` |

### Rules per stat
1. **Deserved points.** Use FPL's own scoring rules (FPL's game settings, as step 3d does). Do not import step 3d's code.
   - Goals: xG × goal points. Assists: xA × the season's FPL assists per xA (step 4's rule, about 1.4) × 3.
   - Clean sheet (60+ minutes): the Poisson chance of 0 goals with his xG conceded. Goals-conceded deduction (GK, DEF): its expected value with his xG conceded.
   - Appearance, saves, defensive points and cards: the real values (they are not luck in the same way).
   - Bonus: leave it out, and give the real bonus in its own column. Bonus follows goals, so the real bonus carries luck.
   - Columns: `deserved_points` (no bonus), `real_points_no_bonus`, `bonus`.
2. **Defensive actions against each opponent.** For each match: the defensive actions (CBIT for defenders, CBIRT for midfielders and forwards, as in step 3c) of the players who faced this club.
   Per club: the average per 90 minutes, as a factor against the league average, with time decay and shrinkage toward 1.0 (choose the weights in the back-test, and record them).
3. **Threat and creativity trend.** Per player: threat per 90 and creativity per 90 in his last 5 matches with 30+ minutes, and in the season.
   Columns: the two rates, and the ratio last 5 ÷ season. Empty with fewer than 5 such matches.
4. **With or without.** Per player and key teammate: his on-pitch share of team xG and of team xA in matches where the teammate played 0 minutes, and in the other matches.
   Shrink the difference toward 0 by the number of matches without the teammate. Only matches at his current club.
5. **Early substitutions.** Per player: of the matches he started, the share where he played under 60 minutes, split by the final margin (won by 2+, other). Shrink toward his position's average.
   FPL gives no substitution minute and no score at that minute. The final margin is a stand-in: record this weakness.

All stats use only data from before `as_of` (step 2's rule). A stat for a deadline uses only the matches before that deadline.

## Outputs (contract)
A new package, `src/fpl/stats/`, with one function per table. Each takes `as_of`.
- `match_stats`: one row per player per match. `player_id`, `player_code`, `season`, `gameweek`, `fixture_id`, `club`, `minutes`, `deserved_points`, `real_points_no_bonus`, `bonus`, `defensive_actions`.
- `club_defence_factor`: one row per club: `club`, `defensive_actions_forced_factor`, `matches`.
- `player_trends`: one row per player: `threat_90_last5`, `threat_90_season`, `creativity_90_last5`, `creativity_90_season`, the two ratios, `matches_last5`.
- `with_without`: one row per player and key teammate: `player_id`, `teammate_id`, `xg_share_with`, `xg_share_without`, `xa_share_with`, `xa_share_without`, `matches_without`, `shift_xg`, `shift_xa` (after shrinkage).
- `early_subs`: one row per player: `starts`, `early_off_share_won_by_2`, `early_off_share_other`, `starts_won_by_2`.
Past seasons too (step 2b's tables), so step 4.3 can test on 4 seasons.

## Package
- `src/fpl/stats/`: the tables, a back-test helper and `check.py`.
- `tests/stats/`: tests with hand-made matches.

## Done when
- [x] The five tables exist for this season and the 4 past seasons. Tests prove each rule with hand-made matches (`tests/stats/`, 82 tests).
  The club defence factor is empty for 2022/23 to 2024/25: FPL saved no CBIT, recoveries or tackles before 2025/26. The check says so per season; nothing is filled in.
- [x] Deserved points: per season, the sum of xG against the sum of real goals. The check prints both. "Close" = within 3 standard errors of luck (the square root of the xG; rule set 6 Dec 2026). Real data: −0.2% to −11.8%, all within.
- [x] Deserved points: in the back-test, deserved points of earlier matches predict next-match points better than real points of earlier matches, on the typical error (RMSE), in all 5 seasons. The check prints both errors, the average error and the bias.
- [x] No look-ahead: adding later matches does not change a stat for an earlier deadline. Tests prove it (this season and a past season, hand-made). The check runs the same test on real data: 0 of 505,541 values differ.
- [x] All tests pass (`-n auto --dist loadfile`). `python -m src.fpl.stats.check` reports "all checks OK".

## How to check
`python -m src.fpl.stats.check`. Lines:
- "Deserved points": real goals and deserved goals per season; the next-match error of both.
- "Club defence factor": the range of the factors and the clubs at each end.
- "Trends", "With or without", "Early substitutions": rows, empty values, and the largest shifts.
- "Look-ahead": the same `as_of` gives the same values after later data is added.

## Edge cases
Read groups A (availability) and B (role and club) in `docs/edge-cases.md` first.
- A player who moved club: with-or-without and trends use only matches at his current club.
- Double gameweeks: one row per match, not per gameweek.
- A match with 0 minutes: no rates. It counts as "without" for his teammates.

## Out of scope
- No model change and no dashboard change. Step 4.3 tests the stats. A stat that helps becomes a challenger variant.
- Later, small: show deserved points in the dashboard's luck table.
- **Later (needs Understat shot data):** penalty xG and set-piece xG per player (drivers B4, B5), and shots against xG per shot (B3).
  The literature says shot count repeats better than goals (`docs/literature.md`, finding 5). This needs a new collector, so it is a step of its own.
