"""Step 5: the numbers of the Track record tab, from step 4's tables. No Streamlit here.

Every function takes one record's tables (record.tables("live") or record.tables("backtest")), a variant and a
season ("2026-27", or "all" for all seasons of the record, where step 4 gives it).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.fpl.record import REASONS as _REASONS
from src.fpl.record import luck as _luck

ALL = "all"
POSITIONS = ("GK", "DEF", "MID", "FWD")
REASONS = list(_REASONS.items())  # step 4's miss reasons (code, label), in step 4's order (step 4.1)
LUCK_MIN_EXPECTED = 2.0  # show a luck score only with 2+ xG (or 2+ expected assists): docs/design.md
LUCK_ROWS = 10
LUCK_RARE = 0.10  # the luck table's note: gaps rarer than 10% (review, 30 Nov 2026)
MISSES = 5
MISS_GAMEWEEKS = 3  # "the 5 largest errors of the last gameweeks": the last 3 scored gameweeks


def season_label(season: str) -> str:
    return "All seasons" if season == ALL else str(season).replace("-", "/")


def seasons(tables: dict) -> list[str]:
    """The seasons of the record, newest first, then "all" if step 4 gives it."""
    s = tables["summary"]
    found = sorted({str(x) for x in s["season"].dropna()} - {ALL}, reverse=True)
    return ([ALL] if ALL in set(s["season"].astype(str)) else []) + found


def has_rows(tables: dict) -> bool:
    return len(tables["errors"]) > 0


def _pick(df: pd.DataFrame, variant: str, season: str | None = None) -> pd.DataFrame:
    out = df[df["variant"] == variant]
    if season is not None:
        out = out[out["season"].astype(str) == season]
    return out


def _errors(tables: dict, variant: str, season: str) -> pd.DataFrame:
    e = tables["errors"]
    e = e[e["variant"] == variant]
    return e if season == ALL else e[e["season"].astype(str) == season]


def newest_season(tables: dict) -> str | None:
    """The newest season of the record. Before the first scored gameweek, the luck table's season (it uses the
    season's goals and assists, which exist before any projection is scored)."""
    s = [x for x in seasons(tables) if x != ALL]
    if not s:
        s = sorted({str(x) for x in tables["luck"]["season"].dropna()} - {ALL}, reverse=True)
    return s[0] if s else None


def key_numbers(tables: dict, variant: str, season: str) -> dict | None:
    """The four key numbers: average error, bias, top-10 hit rate, our error against FPL's on FPL's rows."""
    s = _pick(tables["summary"], variant, season)
    s = s[s["gameweek"].isna()]
    if s.empty:
        return None
    r = s.iloc[0]
    return {"mae": float(r["mae"]), "rmse": float(r["rmse"]), "bias": float(r["bias"]),
            "top10": float(r["top10_hit_rate"]) if pd.notna(r["top10_hit_rate"]) else None,
            "gameweeks": int(r["gameweeks"]), "rows": int(r["rows"]), "fpl_rows": int(r["fpl_rows"]),
            "ours_on_fpl": float(r["mae_on_fpl_rows"]) if r["fpl_rows"] else None,
            "fpl": float(r["fpl_mae"]) if r["fpl_rows"] else None}


def calibration(tables: dict, variant: str, season: str) -> pd.DataFrame:
    """The 2-point groups: group, rows, projected, actual, difference (projected - actual)."""
    c = _pick(tables["calibration"], variant, season)
    c = c[c["groups"] == "2-point"]
    return c[["group", "rows", "projected", "actual", "difference"]].reset_index(drop=True)


def bias(tables: dict, variant: str, season: str) -> pd.DataFrame:
    """GK, DEF, MID, FWD: rows, bias (+ = too high)."""
    b = _pick(tables["bias_by_position"], variant, season).set_index("position")
    return pd.DataFrame([{"position": p, "rows": int(b.loc[p, "rows"]) if p in b.index else 0,
                          "bias": float(b.loc[p, "bias"]) if p in b.index else np.nan} for p in POSITIONS])


def bias_text(value: float) -> str:
    if pd.isna(value):
        return "–"
    if abs(value) < 0.005:
        return "Right on"
    return f"Too {'high' if value > 0 else 'low'} by {abs(value):.2f}"


def reasons(tables: dict, variant: str, season: str) -> pd.DataFrame:
    """Why we missed: each reason's share of the total error size (step 4's reason per row), largest share first.
    Reasons with no rows are left out (for example defensive contributions before 2025/26)."""
    e = _errors(tables, variant, season)
    total = e["error"].abs().sum()
    out = []
    for code, label in REASONS:
        x = e[e["reason"] == code]
        out.append({"reason": code, "label": label, "rows": len(x),
                    "share": float(x["error"].abs().sum() / total) if total else 0.0})
    out = pd.DataFrame(out, columns=["reason", "label", "rows", "share"])
    out["order"] = range(len(out))
    out = out[out["rows"] > 0].sort_values(["share", "order"], ascending=[False, True])
    return out.drop(columns="order").reset_index(drop=True)


def _luck_rows(tables: dict, variant: str, season: str) -> pd.DataFrame:
    """Step 4's luck rows of one variant and one season (the newest season for "all")."""
    lk = tables["luck"]
    s = season if season != ALL else newest_season(tables)
    return lk[(lk["variant"] == variant) & (lk["season"].astype(str) == str(s))].copy()


def luck_rarity(tables: dict, variant: str, season: str, cut: float = LUCK_RARE) -> dict | None:
    """The note under the luck table (review, 30 Nov 2026): a rare gap is not proof of skill.
    With many players, luck alone always makes some gaps rare. The note compares two counts:
    - rare: the gaps in the table with a chance below `cut`;
    - expected: how many luck alone gives. For each gap, the Poisson curve with his expected count gives the share of
      results whose chance is below `cut`. The sum over the gaps is the expected count (exact, no simulation).
    A gap counts only with 2+ expected (goals: 2+ xG; assists: 2+ expected assists), as the scores and the sort."""
    lk = _luck_rows(tables, variant, season)
    if lk.empty:
        return None
    lams, chances = [], []
    for expected, chance in (("xg", "goals_chance"), ("expected_assists", "assists_chance")):
        ok = lk[expected] >= LUCK_MIN_EXPECTED
        lams.append(lk.loc[ok, expected].to_numpy(float))
        chances.append(lk.loc[ok, chance].to_numpy(float))
    lam, chance = np.concatenate(lams), np.concatenate(chances)
    if not len(lam):
        return {"gaps": 0, "expected": 0.0, "rare": 0, "cut": cut}
    k = np.arange(int(np.ceil(lam.max() * 4)) + 30)[None, :]  # every count with a share that matters
    lam2 = np.broadcast_to(lam[:, None], (len(lam), k.shape[1]))
    k2 = np.broadcast_to(k, lam2.shape)
    cdf = _luck.poisson_cdf(k2, lam2)
    share = np.diff(cdf, axis=1, prepend=0.0)  # P(N = k)
    expected = float((share * (_luck.luck_chance(k2, lam2) < cut)).sum())
    return {"gaps": int(len(lam)), "expected": expected, "rare": int((chance < cut).sum()), "cut": cut}


def luck(tables: dict, variant: str, season: str, n: int | None = LUCK_ROWS) -> pd.DataFrame:
    """The luck table: players sorted by how rare the gap is, rarest first. The chance is the smaller of the
    goals chance and the assists chance (step 4: the chance that luck alone gives a gap this large or larger).
    A luck score shows only with 2+ xG (goals) or 2+ expected assists (assists); else it is empty.
    The same 2+ rule applies to the sort (review, 30 Nov 2026): one goal from 0.03 xG has a small chance too,
    so without it the top rows are players with almost no xG. Their chance stays in the table; they sort last."""
    lk = _luck_rows(tables, variant, season)
    if lk.empty:
        return lk
    lk["goals_score"] = lk["goals_luck"].where(lk["xg"] >= LUCK_MIN_EXPECTED)
    lk["assists_score"] = lk["assists_luck"].where(lk["expected_assists"] >= LUCK_MIN_EXPECTED)
    gc = lk["goals_chance"].where(lk["xg"] >= LUCK_MIN_EXPECTED).fillna(1.0)
    ac = lk["assists_chance"].where(lk["expected_assists"] >= LUCK_MIN_EXPECTED).fillna(1.0)
    lk["chance"] = np.minimum(gc, ac)
    lk["chance_of"] = np.where(gc <= ac, "goals", "assists")
    lk = lk.sort_values(["chance", "player_id"]).reset_index(drop=True)
    return lk.head(n) if n else lk


def misses(tables: dict, variant: str, season: str, n: int = MISSES, last: int = MISS_GAMEWEEKS) -> pd.DataFrame:
    """The n largest errors of the last scored gameweeks of the season (the newest season for "all")."""
    m = tables["biggest_misses"]
    s = season if season != ALL else newest_season(tables)
    m = m[(m["variant"] == variant) & (m["season"].astype(str) == str(s))]
    if m.empty:
        return m
    gws = sorted(m["gameweek"].unique())[-last:]
    m = m[m["gameweek"].isin(gws)].assign(size=lambda d: d["error"].abs())
    return m.sort_values(["size", "gameweek", "player_id"], ascending=[False, False, True]).head(n).reset_index(drop=True)


def top5(tables: dict, variant: str, season: str) -> float | None:
    """Pick quality: the average real points of the variant's top 5 per gameweek."""
    q = tables["pick_quality"]
    q = q[(q["variant"] == variant) & (q["ranked_by"] == "variant")]
    if season != ALL:
        q = q[q["season"].astype(str) == season]
    v = q["top_5"].dropna()
    return float(v.mean()) if len(v) else None


def comparison(tables: dict, variants: list[dict], season: str) -> pd.DataFrame | None:
    """The Model comparison card: one row per active variant (main first), or None with one variant.
    "Better than main" counts the gameweeks with a lower typical error (step 4's better_gameweeks), not a lower
    average error: the average error favours low projections (most players score 0 or 1)."""
    if len(variants) < 2:
        return None
    main = next((v["name"] for v in variants if v.get("role") == "main"), variants[0]["name"])
    vc = tables["variant_comparison"]
    vc = vc[vc["season"].astype(str) == season]
    out = []
    for v in variants:
        name = v["name"]
        row = {"variant": name, "role": v.get("role", ""), "start_gameweek": v.get("start_gameweek"),
               "rmse": np.nan, "mae": np.nan, "bias": np.nan, "top5": top5(tables, name, season),
               "better_gameweeks": None, "gameweeks": None, "rmse_difference": np.nan}
        if name == main:
            k = key_numbers(tables, name, season)
            if k:
                row.update(rmse=k["rmse"], mae=k["mae"], bias=k["bias"])
        else:
            c = vc[vc["variant"] == name]
            if len(c):
                c = c.iloc[0]
                row.update(rmse=float(c["rmse"]), mae=float(c["mae"]), bias=float(c["bias"]),
                           better_gameweeks=int(c["better_gameweeks"]), gameweeks=int(c["gameweeks"]),
                           rmse_difference=float(c["rmse_difference"]))
        out.append(row)
    return pd.DataFrame(out)
