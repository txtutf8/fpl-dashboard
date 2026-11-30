"""Step 3d: five hand-calculated examples (one per position, and one double gameweek).

The numbers in HAND were calculated by hand (closed forms and Poisson sums, not this engine) on 29 Nov 2026,
with main's settings. The step file shows the full calculation of the MID example. The check and the tests run
the engine on the same inputs, and every part must match to 0.01 points.

Each example is a player with one or two matches, given as rows of the step 3a, 3b and 3c tables.
"""

from __future__ import annotations

import pandas as pd

from . import engine

# name -> position, matches [(team goals, opponent goals)], chances (0, 1-59, 60-89, 90), minutes_1_59,
# minutes_60_89, and the step 3c rates.
EXAMPLES = {
    "GK": dict(position="GK", matches=[(1.5, 1.2)], p=(0.10, 0.05, 0.05, 0.80), minutes=(30, 75),
               rates=dict(xg_share=0.0, xa_share=0.01, dc_prob_90=0.0, dc_prob_60_89=0.0, bonus_90=0.20,
                          saves_90=3.0, cards_90=0.05)),
    "DEF": dict(position="DEF", matches=[(1.4, 0.9)], p=(0.05, 0.05, 0.20, 0.70), minutes=(25, 78),
                rates=dict(xg_share=0.05, xa_share=0.06, dc_prob_90=0.30, dc_prob_60_89=0.18, bonus_90=0.25,
                           saves_90=0.0, cards_90=0.15)),
    "MID": dict(position="MID", matches=[(1.8, 1.0)], p=(0.10, 0.20, 0.30, 0.40), minutes=(30, 72),
                rates=dict(xg_share=0.20, xa_share=0.25, dc_prob_90=0.12, dc_prob_60_89=0.07, bonus_90=0.35,
                           saves_90=0.0, cards_90=0.12)),
    "FWD": dict(position="FWD", matches=[(2.0, 1.1)], p=(0.02, 0.08, 0.60, 0.30), minutes=(20, 80),
                rates=dict(xg_share=0.35, xa_share=0.15, dc_prob_90=0.03, dc_prob_60_89=0.02, bonus_90=0.45,
                           saves_90=0.0, cards_90=0.10)),
    "Double gameweek (MID)": dict(position="MID", matches=[(1.6, 1.3), (1.2, 1.5)], p=(0.15, 0.15, 0.30, 0.40),
                                  minutes=(25, 70),
                                  rates=dict(xg_share=0.15, xa_share=0.20, dc_prob_90=0.10, dc_prob_60_89=0.06,
                                             bonus_90=0.30, saves_90=0.0, cards_90=0.10)),
}

# The hand calculation: the parts and xpts (for a double gameweek: the sum of both matches).
HAND = {
    "GK": dict(pts_appearance=1.75, pts_goals=0.0, pts_assists=0.0348, pts_clean_sheet=1.0374, pts_saves=0.5433,
               pts_defensive=0.0, pts_bonus=0.1777, pts_deductions=-0.3540, xpts=3.1891),
    "DEF": dict(pts_appearance=1.85, pts_goals=0.3469, pts_assists=0.1991, pts_clean_sheet=1.5051, pts_saves=0.0,
                pts_defensive=0.492, pts_bonus=0.2278, pts_deductions=-0.3300, xpts=4.2909),
    "MID": dict(pts_appearance=1.60, pts_goals=1.2038, pts_assists=0.8544, pts_clean_sheet=0.2820, pts_saves=0.0,
                pts_defensive=0.138, pts_bonus=0.2401, pts_deductions=-0.0864, xpts=4.2319),
    "FWD": dict(pts_appearance=1.88, pts_goals=2.2019, pts_assists=0.6620, pts_clean_sheet=0.0, pts_saves=0.0,
                pts_defensive=0.042, pts_bonus=0.3806, pts_deductions=-0.0825, xpts=5.0841),
    "Double gameweek (MID)": dict(pts_appearance=3.10, pts_goals=1.3307, pts_assists=1.0085, pts_clean_sheet=0.4009,
                                  pts_saves=0.0, pts_defensive=0.232, pts_bonus=0.4008, pts_deductions=-0.1326,
                                  xpts=6.3402),
}
TOLERANCE = 0.01  # points


def inputs(name: str, player_id: int = 1, team_id: int = 1, gameweek: int = 20) -> tuple[pd.DataFrame, ...]:
    """The example as step 3a, 3b and 3c tables: match_predictions, minute_probs, player_rates, and the clubs."""
    ex = EXAMPLES[name]
    matches = []
    for i, (team_goals, opp_goals) in enumerate(ex["matches"]):
        home = i % 2 == 0  # the first match at home, the second away
        matches.append({"fixture_id": 100 + i, "gameweek": gameweek,
                        "home_team_id": team_id if home else 50 + i, "away_team_id": 50 + i if home else team_id,
                        "home_goals_pred": team_goals if home else opp_goals,
                        "away_goals_pred": opp_goals if home else team_goals,
                        "home_cs_prob": float("nan"), "away_cs_prob": float("nan")})
    p0, p1, p2, p3 = ex["p"]
    m1, m2 = ex["minutes"]
    mins = pd.DataFrame([{"player_id": player_id, "gameweek": gameweek, "p_0": p0, "p_1_59": p1, "p_60_89": p2,
                          "p_90": p3, "expected_minutes": p1 * m1 + p2 * m2 + p3 * 90, "minutes_1_59": m1,
                          "minutes_60_89": m2, "history_matches": 40, "absence_len": 0, "match_back": 0}])
    rates = pd.DataFrame([{"player_id": player_id, "position": ex["position"], "finishing_factor": 1.0,
                           "minutes_sample": 3000.0, **ex["rates"]}])
    clubs = pd.Series({player_id: team_id})
    return pd.DataFrame(matches), mins, rates, clubs


def engine_result(name: str, settings: engine.Settings = engine.SETTINGS) -> dict:
    """The engine's parts and xpts for one example (summed over its matches), and its row count."""
    matches, mins, rates, clubs = inputs(name)
    rows = engine.points(engine.combine(engine.match_sides(matches), mins, rates, clubs), settings)
    out = {c: float(rows[c].sum()) for c in engine.PART_COLUMNS + ["xpts"]}
    out["rows"] = len(rows)
    return out


def results(settings: engine.Settings = engine.SETTINGS) -> pd.DataFrame:
    """One row per example: engine xpts, hand xpts, the largest difference over the parts and xpts, rows, ok."""
    out = []
    for name in EXAMPLES:
        got, want = engine_result(name, settings), HAND[name]
        diff = max(abs(got[c] - want[c]) for c in want)
        out.append({"example": name, "engine": got["xpts"], "hand": want["xpts"], "max_difference": diff,
                    "rows": got["rows"], "ok": diff <= TOLERANCE and got["rows"] == len(EXAMPLES[name]["matches"])})
    return pd.DataFrame(out)
