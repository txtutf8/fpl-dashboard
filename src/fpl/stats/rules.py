"""Step 4.4: FPL's scoring rules, read from FPL's own game settings, and deserved points (stat 1).

The step file's rule: use FPL's own scoring rules (FPL's game settings, as step 3d does), and do not import step 3d's
code. So the values come from `game_config.scoring` in a saved deadline copy (step 1), found through step 2's
deadline_snapshots table with as_of: the newest copy saved at as_of; with none (a past season, or this season before
the first copy, GW13): the oldest copy. FPL kept the 2025/26 rules for 2026/27. Earlier seasons had other rules
(a keeper's goal was 6 points; no defensive points). The check counts, per season, the single-match rows where these
values do not give FPL's own points.

Four rules are not in FPL's settings. They are in FPL's rules text, so they are named here:
- the goals-conceded deduction is per 2 goals (GOALS_CONCEDED_PER);
- a clean sheet and the second appearance point need 60 minutes (LONG_PLAY_MINUTES);
- 1 save point per 3 saves (SAVES_PER), and defensive points at 10 CBIT (DEF) or 12 CBIRT (MID, FWD) (DC_THRESHOLD).
  These two serve only the check's full-points test: deserved points take saves and defensive points from FPL.

Deserved points (rule 1 of the step file): the points his chances were worth. In a single-match row:
    deserved_points = real_points_no_bonus - real luck parts + expected luck parts
- real_points_no_bonus = FPL's total_points - bonus. So appearance, saves, defensive points, cards, own goals and
  penalties are FPL's real values, by that season's rules: they are not luck in the same way.
- luck parts, real: goals x goal points + assists x 3 + clean sheets x clean-sheet points
  + floor(goals conceded / 2) x goals-conceded points.
- luck parts, expected: xG x goal points + xA x the season's FPL assists per xA x 3 (step 4's rule, about 1.4)
  + (60+ minutes) x the Poisson chance of 0 goals with his xG conceded x clean-sheet points
  + E[floor(N / 2)] with N Poisson(his xG conceded) x goals-conceded points (at any minutes, as FPL counts it).
- Bonus is left out. It has its own column: bonus follows goals, so the real bonus carries luck.
The season's FPL assists per xA uses the season's rows known at as_of (all players, rows with xA). No look-ahead.
A double gameweek and a row with no xG, xA or xG conceded get no deserved points: one match is needed for the clean
sheet and the per-2 deduction, and the loader never guesses a value.
"""

from __future__ import annotations

import gzip
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load

POSITIONS = ("GK", "DEF", "MID", "FWD")
FPL_POSITION = {"GK": "GKP", "DEF": "DEF", "MID": "MID", "FWD": "FWD"}
GOALS_CONCEDED_PER = 2  # FPL's rules: -1 point per 2 goals conceded (GK, DEF)
LONG_PLAY_MINUTES = 60  # FPL's rules: 2 appearance points and a clean sheet need 60 minutes
SAVES_PER = 3  # FPL's rules: 1 point per 3 saves
DC_THRESHOLD = {"GK": None, "DEF": 10, "MID": 12, "FWD": 12}  # FPL's rules (2025/26): CBIT for DEF, CBIRT for MID, FWD
NEEDED = ("short_play", "long_play", "goals_scored", "assists", "clean_sheets", "goals_conceded", "saves",
          "penalties_saved", "penalties_missed", "yellow_cards", "red_cards", "own_goals", "bonus",
          "defensive_contribution")


@dataclass(frozen=True)
class Scoring:
    """FPL's scoring values (positions as GK, DEF, MID, FWD) and where they came from."""
    values: dict
    source: str

    def per_position(self, key: str, position: pd.Series) -> np.ndarray:
        """One value per row: the rule's value at the row's position (0 for an unknown position)."""
        rule = self.values.get(key, 0)
        if not isinstance(rule, dict):
            return np.full(len(position), float(rule))
        return np.array([float(rule.get(p, 0)) if isinstance(p, str) else 0.0
                         for p in position.astype("object")], dtype=float)


def _ours(values: dict) -> dict:
    """FPL's settings with our position names (GKP -> GK)."""
    back = {v: k for k, v in FPL_POSITION.items()}
    return {key: ({back.get(p, p): v for p, v in val.items()} if isinstance(val, dict) else val)
            for key, val in values.items()}


def scoring(as_of=None, data_dir: Path = load.DATA_DIR) -> Scoring | None:
    """FPL's scoring values from a saved deadline copy: the newest saved at as_of, else the oldest. None if no copy
    has them, or a rule that deserved points need is missing."""
    snaps = load.deadline_snapshots(as_of, data_dir)
    which = "the newest copy at as_of"
    if snaps.empty:
        snaps, which = load.deadline_snapshots(data_dir=data_dir), "the oldest copy: none was saved at as_of"
        snaps = snaps.sort_values("saved_at", kind="stable").head(1)
    else:
        snaps = snaps.sort_values("saved_at", kind="stable").tail(1)
    if snaps.empty:
        return None
    snap = snaps.iloc[0]
    path = Path(str(snap["path"])) / "bootstrap.json.gz"
    if not path.exists():
        return None
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        values = (json.load(fh).get("game_config") or {}).get("scoring") or {}
    if any(k not in values for k in NEEDED):
        return None
    saved = pd.Timestamp(snap["saved_at"]).strftime("%d %b %Y %H:%M UTC")
    return Scoring(values=_ours(values), source=f"the GW{int(snap['gameweek'])} deadline copy saved {saved}, {which}")


def poisson_floor_mean(mean, per: int, n_max: int = 60) -> np.ndarray:
    """E[floor(N / per)] for a Poisson count N with this mean (summed up to n_max)."""
    lam = np.clip(np.nan_to_num(np.asarray(mean, dtype=float), nan=0.0), 0.0, None)
    out = np.zeros_like(lam)
    p = np.exp(-lam)
    for n in range(1, n_max + 1):
        p = p * lam / n
        out += (n // per) * p
    return out


def _num(rows: pd.DataFrame, col: str) -> np.ndarray:
    return pd.to_numeric(rows[col], errors="coerce").to_numpy(dtype=float)


def assists_per_xa(rows: pd.DataFrame) -> float:
    """FPL assists per xA in a season's rows (step 4's rule: rows with xA, all players). Empty with no xA."""
    s = rows[rows["xa"].notna()]
    total = float(s["xa"].sum())
    return float(s["assists"].fillna(0).sum()) / total if total > 0 else np.nan


def deserved(rows: pd.DataFrame, rules: Scoring | None, per_xa: float) -> pd.DataFrame:
    """Per row: real_points_no_bonus, deserved_base (deserved points without the assists part), assist_points (the
    points of one expected assist: FPL assists per xA x 3) and deserved_points. Empty where the rule cannot apply."""
    out = pd.DataFrame(index=rows.index)
    if rules is None:
        for c in ("real_points_no_bonus", "deserved_base", "assist_points", "deserved_points"):
            out[c] = np.nan
        return out
    pos = rows["position"]
    goal, cs, gc = (rules.per_position(k, pos) for k in ("goals_scored", "clean_sheets", "goals_conceded"))
    assist, bonus_value = float(rules.values["assists"]), float(rules.values["bonus"])
    total, bonus = _num(rows, "total_points"), _num(rows, "bonus")
    real_no_bonus = total - bonus * bonus_value
    real_luck = (_num(rows, "goals") * goal + _num(rows, "assists") * assist + _num(rows, "clean_sheets") * cs
                 + np.floor(_num(rows, "goals_conceded") / GOALS_CONCEDED_PER) * gc)
    xg, xa, xgc, minutes = _num(rows, "xg"), _num(rows, "xa"), _num(rows, "xgc"), _num(rows, "minutes")
    expected = (xg * goal + (minutes >= LONG_PLAY_MINUTES) * np.exp(-np.nan_to_num(xgc)) * cs
                + poisson_floor_mean(xgc, GOALS_CONCEDED_PER) * gc)
    ok = ((rows["n_fixtures"].to_numpy() == 1) & ~np.isnan(xg) & ~np.isnan(xa) & ~np.isnan(xgc)
          & pos.isin(POSITIONS).fillna(False).to_numpy() & ~np.isnan(real_luck) & ~np.isnan(real_no_bonus))
    out["real_points_no_bonus"] = real_no_bonus
    out["deserved_base"] = np.where(ok, real_no_bonus - real_luck + expected, np.nan)
    out["assist_points"] = per_xa * assist
    out["deserved_points"] = out["deserved_base"] + xa * out["assist_points"]
    return out


def fpl_points(rows: pd.DataFrame, rules: Scoring) -> np.ndarray:
    """FPL's points for real match stats with these values and FPL's rules text. Single-match rows only (the floors
    and thresholds need one match). The check compares them with FPL's own total_points (an outside test, R7)."""
    pos = rows["position"]
    m = np.nan_to_num(_num(rows, "minutes"))

    def n(col):
        return np.nan_to_num(_num(rows, col))
    threshold = np.array([DC_THRESHOLD.get(p) or np.inf if isinstance(p, str) else np.inf
                          for p in pos.astype("object")], dtype=float)
    v = rules.values
    return (np.where(m >= LONG_PLAY_MINUTES, v["long_play"], np.where(m > 0, v["short_play"], 0))
            + n("goals") * rules.per_position("goals_scored", pos) + n("assists") * v["assists"]
            + n("clean_sheets") * rules.per_position("clean_sheets", pos)
            + np.floor(n("goals_conceded") / GOALS_CONCEDED_PER) * rules.per_position("goals_conceded", pos)
            + np.floor(n("saves") / SAVES_PER) * v["saves"] + n("penalties_saved") * v["penalties_saved"]
            + n("penalties_missed") * v["penalties_missed"] + n("yellow_cards") * v["yellow_cards"]
            + n("red_cards") * v["red_cards"] + n("own_goals") * v["own_goals"] + n("bonus") * v["bonus"]
            + np.where(n("defensive_contribution") >= threshold, rules.per_position("defensive_contribution", pos), 0))
