"""Step 3d: FPL's scoring rules, in one place.

The rules come from FPL's own game settings (bootstrap-static, game_config.scoring), read on 29 Nov 2026.
They are the 2025/26 rules, which FPL kept for 2026/27. If FPL changes its rules, change this file only.
The check compares RULES with the rules in the newest deadline copy (step 1) and with FPL's real points.

What the data shows (29 Nov 2026), and the step file assumed otherwise:
- The goals-conceded deduction counts at ANY minutes, not only at 60+. A defender who comes on and sees
  2 goals loses 1 point. With "60+ only", 95 to 113 player-matches per past season do not match FPL's points.
  With "any minutes", every single-match row of 2022/23 to 2026/27 matches (113,888 rows).
- Clean sheets and the second appearance point need 60+ minutes. Defensive-contribution points need the
  threshold, so they are near 0 in 1-59 minutes (step 3c: 0.2%).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

POSITIONS = ("GK", "DEF", "MID", "FWD")

# FPL's names: "GKP" is our "GK". Values per position where FPL gives them per position.
RULES = {
    "short_play": 1,  # 1-59 minutes
    "long_play": 2,  # 60+ minutes
    "goals_scored": {"GK": 10, "DEF": 6, "MID": 5, "FWD": 4},
    "assists": 3,
    "clean_sheets": {"GK": 4, "DEF": 4, "MID": 1, "FWD": 0},  # 60+ minutes, no goal conceded while on the pitch
    "goals_conceded": {"GK": -1, "DEF": -1, "MID": 0, "FWD": 0},  # per 2 goals conceded while on the pitch
    "saves": 1,  # per 3 saves
    "penalties_saved": 5,
    "penalties_missed": -2,
    "yellow_cards": -1,
    "red_cards": -3,
    "own_goals": -2,
    "bonus": 1,
    "defensive_contribution": {"GK": 0, "DEF": 2, "MID": 2, "FWD": 2},  # at the threshold, once per match
}
GOALS_CONCEDED_PER = 2  # the deduction is per 2 goals conceded
SAVES_PER = 3  # 1 point per 3 saves
DC_THRESHOLD = {"GK": None, "DEF": 10, "MID": 12, "FWD": 12}  # CBIT for defenders, CBIRT for MID and FWD
LONG_PLAY_MINUTES = 60

# The keys of FPL's game_config.scoring that RULES covers, and FPL's position names.
FPL_POSITION = {"GK": "GKP", "DEF": "DEF", "MID": "MID", "FWD": "FWD"}


def compare_with_fpl(fpl_scoring: dict) -> list[str]:
    """The differences between RULES and FPL's game_config.scoring (from a deadline copy). Empty = the same.
    Rules that FPL sets to 0 everywhere and that are not in RULES (for example "bps") are ignored."""
    diffs = []
    for key, ours in RULES.items():
        theirs = fpl_scoring.get(key)
        if theirs is None:
            diffs.append(f"{key}: not in FPL's rules")
            continue
        if isinstance(ours, dict):
            for pos, value in ours.items():
                got = theirs.get(FPL_POSITION[pos]) if isinstance(theirs, dict) else theirs
                if got != value:
                    diffs.append(f"{key} ({pos}): ours {value}, FPL {got}")
        elif theirs != ours:
            diffs.append(f"{key}: ours {ours}, FPL {theirs}")
    for key, theirs in fpl_scoring.items():
        if key in RULES:
            continue
        values = theirs.values() if isinstance(theirs, dict) else [theirs]
        if key != "special_multiplier" and any(v not in (0, None) for v in values):
            diffs.append(f"{key}: FPL gives points ({theirs}), the engine has no rule")
    return diffs


def actual_parts(stats: pd.DataFrame) -> pd.DataFrame:
    """FPL's points for real match stats, per part, with RULES. One row per row of stats.
    stats: step 2 or step 2b player_gameweeks rows of single-match gameweeks, with a position column.
    The parts are the same as in the projections table. A double gameweek sums two matches, so the
    floors (per 2 goals conceded, per 3 saves) and the thresholds cannot be applied: use single matches only."""
    pos = stats["position"].astype("object").to_numpy()
    num = {c: pd.to_numeric(stats[c], errors="coerce").fillna(0).to_numpy(float)
           for c in ("minutes", "goals", "assists", "clean_sheets", "goals_conceded", "saves", "penalties_saved",
                     "penalties_missed", "yellow_cards", "red_cards", "own_goals", "bonus", "defensive_contribution")}
    m = num["minutes"]

    def per_pos(rule):
        return np.array([RULES[rule].get(p, 0) if isinstance(p, str) else 0 for p in pos], dtype=float)

    threshold = np.array([DC_THRESHOLD.get(p) or np.inf if isinstance(p, str) else np.inf for p in pos])
    out = pd.DataFrame(index=stats.index)
    out["pts_appearance"] = np.where(m >= LONG_PLAY_MINUTES, RULES["long_play"], np.where(m > 0, RULES["short_play"], 0))
    out["pts_goals"] = num["goals"] * per_pos("goals_scored")
    out["pts_assists"] = num["assists"] * RULES["assists"]
    out["pts_clean_sheet"] = num["clean_sheets"] * per_pos("clean_sheets")
    out["pts_saves"] = np.floor(num["saves"] / SAVES_PER) * RULES["saves"] + num["penalties_saved"] * RULES["penalties_saved"]
    out["pts_defensive"] = np.where(num["defensive_contribution"] >= threshold, per_pos("defensive_contribution"), 0.0)
    out["pts_bonus"] = num["bonus"] * RULES["bonus"]
    out["pts_deductions"] = (np.floor(num["goals_conceded"] / GOALS_CONCEDED_PER) * per_pos("goals_conceded")
                             + num["yellow_cards"] * RULES["yellow_cards"] + num["red_cards"] * RULES["red_cards"]
                             + num["own_goals"] * RULES["own_goals"] + num["penalties_missed"] * RULES["penalties_missed"])
    out["points"] = out.sum(axis=1)
    return out


def poisson_floor_mean(mean, per: int, n_max: int = 80) -> np.ndarray:
    """E[floor(N / per)] for a Poisson count N with this mean. For example the expected deduction
    per 2 goals conceded, or the expected save points per 3 saves. Sums the Poisson chances up to n_max."""
    lam = np.clip(np.asarray(mean, dtype=float), 0.0, None)
    out = np.zeros_like(lam)
    p = np.exp(-lam)  # P(N = 0)
    for n in range(1, n_max + 1):
        p = p * lam / n
        out += (n // per) * p
    return out
