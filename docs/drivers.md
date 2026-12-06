# What drives FPL points: the driver map

**Result:** a list of every known reason a player scores, what the model does with each, and how we test the rest. Started 30 Nov 2026.

## Why
- "Intangibles" are mostly drivers the model does not use yet. The list of drivers is short: points come through a few channels, and each channel has a few causes.
- Method: list each driver, mark what the model covers, then test the rest against the model's misses (step 4.3). A driver that explains the misses is a missing input. Then build it as a variant.
- What remains after that is luck. The back-test (30 Nov 2026) shows how much: one gameweek correlates 0.56 to 0.58 with real points; a whole season 0.96 to 0.97.

**Research:** `docs/literature.md` (30 Nov 2026) gives what studies say about each driver, with sources.

**Status:** ✅ in the model · 🟡 partly · 🔴 missing · ⏳ a later step

## A. Does he play, and how long (minutes): about 30% of the error
| # | Driver | Status | Data | Test |
|---|---|---|---|---|
| A1 | Fit, injured or suspended | ✅ FPL flags (step 3b) | daily files | Track record |
| A2 | Role and the manager's trust | ✅ history (steps 3b, 3b.1, 3b.2) | gameweek files | — |
| A3 | Rotation from cup and European matches | ⏳ step 9 | a new source | step 9 |
| A4 | Team news, press conferences, predicted line-ups | 🔴 step 12. Largest gap we can close (30 Nov 2026): a regular who drops out after the deadline explains 46% of the minutes surprises in big misses | a new source | step 12 |
| A5 | A new manager | 🔴 | dates of changes (public: they can be collected later) | step 4.3: misses in the first 6 matches after a change. First live case 5 Dec 2026: Man Utd (edge case A9) |
| A6 | Game state: big favourites take stars off early | 🔴 | step 3a odds | step 4.3: 60–89 minutes against the team's win chance |
| A7 | One yellow card from a ban | 🔴 small | cards per player | step 4.3 |

## B. Goals and assists
| # | Driver | Status | Data | Test |
|---|---|---|---|---|
| B1 | Team attack strength | ✅ step 3a | — | — |
| B9 | A team's level falls or rises fast within a season (form declining fast) | 🟡 slow: 120-day half-life, season start at last season's final ratings | gameweek files (xG), past seasons | step 4.3: each club's gap per match against its xG gap. Evidence and guess: edge case C7. A fix (faster ratings, or a season start moved toward average) is a challenger |
| B2 | Opponent defence, home or away | ✅ step 3a | — | — |
| B3 | His share of the team's xG and xA | ✅ step 3c | — | — |
| B4 | Penalty taker | 🔴 | FPL's `penalties_order`: in past seasons (one value per season), in this season's deadline copies, and in the daily file from step 1.6 (built 30 Nov 2026; step 2's `players` table) | step 4.3, then a variant |
| B5 | Corners and free kicks | 🟡 inside his xA share | FPL's `corners_and_indirect_freekicks_order`, `direct_freekicks_order`: as above | step 4.3 |
| B6 | A new role at the same club (a full-back moved to the wing) | 🔴 slow: a match counts half after 20 newer ones | gameweek files | step 4.3: misses after a big change in his xG share |
| B7 | Finishing skill | ✅ tested: mostly luck (step 3c) | — | each summer |
| B8 | "Hot form" | ✅ tested 30 Nov 2026: the last 3 matches' xG and xA add nothing to the model's rate (slope 0.007 ± 0.013 per 90) | gameweek files | — |

## C. Clean sheets and defence
| # | Driver | Status | Data | Test |
|---|---|---|---|---|
| C1 | Team defence and opponent attack | ✅ step 3a | — | — |
| C2 | Defensive points against the opponent's style (a dominant opponent forces more blocks and clearances) | 🔴 | step 3a's ratings as a stand-in | step 4.3 |

## D. Bonus and the rest
| # | Driver | Status | Data | Test |
|---|---|---|---|---|
| D1 | Bonus | 🟡 per 90 minutes, not tied to his goals in the match | gameweek files | step 4.3: bonus misses in matches with a goal or a clean sheet |
| D2 | Double and blank gameweeks | ✅ fixtures (step 3d); ⏳ predicting them (step 10) | — | — |
| D3 | Noise off the pitch: protests, owners, staff changes (a director of football), contract talk | 🔴 by decision (5 Dec 2026): not an input | dates from the news; not saved | step 4.3, only if club misses line up with such dates. If it hurts a team, it shows in its xG (B9) |

## Step 4.3: the residual check (planned 30 Nov 2026)
- Step file (6 Dec 2026): `docs/steps/step-4.3-what-explains-the-misses.md`. It names one group per driver, and fixes the test rules before the first run.
- Input: step 3d's back-test (past seasons) and later the live record: each player-match with its real minus projected points, split by part (step 4.1).
- For each driver marked 🔴 or 🟡: does it explain the misses? Measure the average miss in the driver's group (for example penalty takers) and its chance under pure luck.
- Output: a ranked list, "driver, extra points per match, chance of pure luck, data we have". Build the top ones as challenger variants.
- Watch for look-ahead: past seasons' set-piece orders are one value from the end of the season. Mark those results as "with hindsight".
- Cheap: no new data source for the first pass.
- Live cases to include (5 Dec 2026): Man Utd's gap (edge cases A9, C2, C7) and the other clubs in C7. Use xG, not points, to tell a real fall from bad luck.
- Also tests step 4.4's stats (`docs/steps/step-4.4-own-stats.md`): the club defence factor (C2), the threat trend (B6), with or without a teammate (A4, B3), early substitutions (A6).
  Built 6 Dec 2026 (`src/fpl/stats/`; read them with `as_of` = the deadline). Deserved points (B7, B8) predict the next match better than real points in all 5 seasons.
  Two weaknesses to handle first (edge cases B8 and B9): with or without has extreme shares at low minutes; early substitutions use the final margin.

## Step 1.6: set-piece takers in the daily file (built 30 Nov 2026; step file: `docs/steps/step-1.6-set-pieces.md`)
- The daily players file and step 2's `players` table have `penalties_order`, `corners_and_indirect_freekicks_order` and `direct_freekicks_order`.
- Days before the merge have no orders. Step 4.3 uses this season's orders from the first daily file with them, and the deadline copies.
- Why now: a taker change during the season is lost if we do not save it each day (the build-now rule). The deadline copies have the fields only on deadline days.
