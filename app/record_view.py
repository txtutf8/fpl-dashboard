"""Step 5: the numbers of the Track record tab, from step 4's tables. No Streamlit here. Since step 11.1c the Record
screen (app/record_lean.py) reads them; the Track record tab is gone.

Every function takes one record's tables (record.tables("live") or record.tables("backtest")), a variant and a
season ("2026-27", or "all" for all seasons of the record, where step 4 gives it).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.fpl.record import REASONS as _REASONS
from src.fpl.record import luck as _luck
from src.fpl.record.scoreboard import BANDS, MISSING_RULE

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


# ---------- step 4.2: the scoreboard ----------

def _total(df: pd.DataFrame, variant: str, season: str) -> pd.DataFrame:
    d = df[(df["variant"] == variant) & (df["season"].astype(str) == str(season))]
    return d[d["gameweek"].isna()]


def scoreboard_season(tables: dict, kind: str) -> str | None:
    """The season the scoreboard shows: the newest season of the live record; all seasons of the back-test."""
    te = tables["top_end"]
    found = {str(x) for x in te["season"].dropna()}
    if not found:
        return None
    if kind == "backtest" and ALL in found:
        return ALL
    return max(found - {ALL})


def scoreboard_totals(tables: dict, variant: str, season: str) -> dict | None:
    """The four measures over the season: our top 20, captain, typical error and range, each with its benchmarks.
    The totals use the gameweeks with FPL's number, where the season has any (step 4.2's rule)."""
    te = _total(tables["top_end"], variant, season)
    if te.empty:
        return None
    t, c = te.iloc[0], _total(tables["captain"], variant, season)
    ob = _total(tables["outcome_bands"], variant, season)
    ob = ob[ob["band"] == "all"]
    rg = _total(tables["ranges"], variant, season)
    rg = rg[(rg["position"] == ALL) & (rg["label"] == ALL)]
    out = {"season": season, "gameweeks": int(t["gameweeks"]),
           "top20": {k: t[f"{k}_top20"] for k in ("ours", "fpl", "average", "best")},
           "share_of_best": t["ours_share_of_best"],
           "captain": {k: (c.iloc[0][f"{k}_points"] if len(c) else np.nan) for k in ("ours", "fpl", "average", "best")},
           "rmse": {k: (ob.iloc[0][col] if len(ob) else np.nan)
                    for k, col in (("ours", "rmse"), ("fpl", "rmse_fpl"), ("average", "rmse_season_average"))},
           "range": ({"inside": rg.iloc[0]["inside"], "expected": rg.iloc[0]["expected"], "rows": int(rg.iloc[0]["rows"])}
                     if len(rg) else None)}
    return out


def scoreboard_gameweeks(tables: dict, variant: str, season: str) -> pd.DataFrame:
    """One row per scored gameweek of the season, newest first: top 20, captain, typical error, range, bar result.
    Step 3e: source ("saved", "rebuilt", or "missing": results but no file, a fail in the bar) and data_age_hours."""
    keys = ["gameweek"]

    def per(name: str) -> pd.DataFrame:
        d = tables[name]
        d = d[(d["variant"] == variant) & (d["season"].astype(str) == str(season)) & d["gameweek"].notna()]
        return d.drop(columns=["record", "variant", "season"])

    te = per("top_end")[keys + ["ours_top20", "fpl_top20", "best_top20", "source", "data_age_hours"]]
    cp = per("captain")[keys + ["ours_name", "ours_points", "fpl_points", "best_name", "best_points"]]
    ob = per("outcome_bands")
    ob = ob[ob["band"] == "all"][keys + ["rmse", "rmse_fpl"]]
    rg = per("ranges")
    rg = rg[(rg["position"] == ALL) & (rg["label"] == ALL)][keys + ["inside", "expected"]]
    bs = tables["bar_status"]
    bs = per("bar_status") if len(bs) else pd.DataFrame(columns=keys + ["rule", "result"])
    missing = set(bs.loc[bs["rule"] == MISSING_RULE, "gameweek"].dropna().astype(int))
    bs = bs[bs["rule"] == "gameweek"][keys + ["result"]].rename(columns={"result": "bar"})
    out = te.merge(cp, on=keys, how="left").merge(ob, on=keys, how="left").merge(rg, on=keys, how="left")
    out = out.merge(bs, on=keys, how="outer" if missing else "left")
    out["source"] = out["source"].astype("object")
    out.loc[out["gameweek"].astype(int).isin(missing), "source"] = "missing"
    return out.sort_values("gameweek", ascending=False).reset_index(drop=True)


def source_text(source, age) -> str:
    """Step 3e: how a live gameweek's file was made, in words. Empty for a saved file."""
    if source == "missing":
        return "no saved or rebuilt file"
    if source != "rebuilt":
        return ""
    return "rebuilt" if age is None or pd.isna(age) else f"rebuilt, data {age:.0f} h old"


def outcome_bands(tables: dict, variant: str, season: str) -> pd.DataFrame:
    """The typical error by outcome band over the season: ours, FPL's and the season average's."""
    ob = _total(tables["outcome_bands"], variant, season)
    ob = ob.assign(label=ob["band"].map(BANDS))
    return ob[["band", "label", "rows", "rmse", "rmse_fpl", "rmse_season_average"]].reset_index(drop=True)


def bar_gameweeks(tables: dict, variant: str, bar: dict | None) -> dict[int, str]:
    """Step 5.2: the bar's result per gameweek (step 4.2's rule "gameweek"): gameweek -> "pass", "fail" or "no data",
    for the bar's season. Empty without a bar or before its first scored gameweek."""
    bs = tables["bar_status"]
    if not bar or bs.empty:
        return {}
    b = bs[(bs["variant"] == variant) & (bs["rule"] == "gameweek") & bs["gameweek"].notna()
           & (bs["season"].astype(str) == str(bar.get("season", "")))]
    return {int(g): str(r) for g, r in zip(b["gameweek"], b["result"]) if pd.notna(r)}


def bar_totals(tables: dict, variant: str) -> list[dict]:
    """Step 4.6: the bar's total rules (the captain total over its gameweeks), one dict per rule: ours, benchmark,
    against, result, gameweeks_scored, gameweeks_left. Empty without a bar, or before its season."""
    from src.fpl.record.scoreboard import totals_of
    return [r for r in totals_of(tables["bar_status"], variant).to_dict("records")]


def bar_total(tables: dict, variant: str) -> dict | None:
    """The bar's verdict over its gameweeks (rule "bar"), or None without a bar or before its season."""
    bs = tables["bar_status"]
    if bs.empty:
        return None
    b = bs[(bs["variant"] == variant) & (bs["rule"] == "bar")]
    return b.iloc[0].to_dict() if len(b) else None
