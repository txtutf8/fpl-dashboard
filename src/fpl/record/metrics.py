"""Step 4: the Track record's tables, from the scored rows (rows.py).

Every table has the columns record ("live" or "backtest"), variant and season. Each table is made from the rows
of one record only, so live and back-test rows never mix.

Signs: error = projected - actual (+ = the projection was too high), as step 3d's bias.
A gap = what happened - what was expected (+ = more than expected), as in the luck rules.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .rows import PROB_COLUMNS

BUCKETS = ("0", "1-59", "60-89", "90")  # the minute buckets, in the order of PROB_COLUMNS
INJURY_CHANCE = 0.75  # "Injury after the deadline": a 75%+ chance to play at the deadline, and 0 minutes
# Step 4.1: the miss reasons. Injury and minutes are facts; the rest is the part of step 3d's table with the largest
# gap in the direction of the miss (see reasons()). In this order: the dashboard shows them so.
REASONS = {"injury": "Injury after the deadline", "minutes": "Minutes and rotation", "goals": "Goals",
           "assists": "Assists", "clean_sheet": "Clean sheets", "deductions": "Goals conceded and cards",
           "defensive": "Defensive contributions", "bonus": "Bonus", "saves": "Saves", "other": "Other"}
REASON_PARTS = {  # reason -> step 3d's part column. The appearance points are the "minutes" part.
    "minutes": "pts_appearance", "goals": "pts_goals", "assists": "pts_assists", "clean_sheet": "pts_clean_sheet",
    "deductions": "pts_deductions", "defensive": "pts_defensive", "bonus": "pts_bonus", "saves": "pts_saves"}
# In a double gameweek the real stats are summed over two matches. These parts still add up exactly; the others
# (appearance, saves per 3, goals conceded per 2, the defensive threshold) do not, so their gap is "other".
EXACT_IN_DOUBLE = ("goals", "assists", "clean_sheet", "bonus")
GAP_PARTS = {  # the luck split of points - projected points: part -> step 3d's part column
    "gap_minutes": "pts_appearance", "gap_finishing": "pts_goals", "gap_assists": "pts_assists",
    "gap_clean_sheet": "pts_clean_sheet", "gap_bonus": "pts_bonus"}
GAP_COLUMNS = list(GAP_PARTS) + ["gap_other"]  # gap_other: saves, defensive points, cards and goals conceded
CAL_GROUPS = {  # calibration: name -> (edges, labels)
    "2-point": ((-np.inf, 2, 4, 6, 8, np.inf), ("0–2", "2–4", "4–6", "6–8", "8+")),
    "1-point above 3": ((3, 4, 5, 6, np.inf), ("3–4", "4–5", "5–6", "6+")),
}
TOPS = (5, 10, 20)  # pick quality: the top 5, 10 and 20
HIT_TOP = 10  # the top-10 hit rate
MISSES_PER_GAMEWEEK = 10  # biggest misses: the 10 largest errors per gameweek
MIN_FPL_SHARE = 0.5  # FPL's number counts in a gameweek where at least half of the rows have it
POSITIONS = ("GK", "DEF", "MID", "FWD")
ALL = "all"  # the season value of rows over all seasons

S, I, F = "string", "Int64", "float64"
KEYS = {"record": S, "variant": S, "season": S}
COLUMNS = {
    "errors": {**KEYS, "gameweek": I, "player_id": I, "name": S, "position": S, "n_fixtures": I,
               "chance_to_play": F, "projected": F, "actual": F, "error": F, "bucket_projected": S,
               "bucket_actual": S, "minutes": F, "goals": F, "xg": F, "assists": F, "xa": F, "reason": S,
               "fpl_projected": F, "season_average": F, **{c: F for c in GAP_COLUMNS},
               "source": S, "data_age_hours": F},  # step 3e: "saved" or "rebuilt" (live), a rebuilt file's data age
    "summary": {**KEYS, "gameweek": I, "gameweeks": I, "rows": I, "mae": F, "rmse": F, "bias": F,
                "top10_hit_rate": F, "fpl_rows": I, "mae_on_fpl_rows": F, "fpl_mae": F, "fpl_bias": F},
    "variant_comparison": {**KEYS, "main": S, "rows": I, "gameweeks": I, "mae": F, "main_mae": F,
                           "mae_difference": F, "rmse": F, "main_rmse": F, "rmse_difference": F, "bias": F,
                           "main_bias": F, "better_gameweeks": I, "share_better": F, "calibration_error": F,
                           "main_calibration_error": F},
    "calibration": {**KEYS, "groups": S, "group": S, "rows": I, "projected": F, "actual": F, "difference": F,
                    "se": F},
    "pick_quality": {**KEYS, "gameweek": I, "ranked_by": S, "players": I, **{f"top_{k}": F for k in TOPS}},
    "bias_by_position": {**KEYS, "position": S, "rows": I, "mae": F, "bias": F},
    "biggest_misses": {**KEYS, "gameweek": I, "rank": I, "player_id": I, "name": S, "position": S,
                       "projected": F, "actual": F, "error": F, "reason": S},
}
TABLES = list(COLUMNS) + ["luck"]  # luck: see luck.py


def frame(table: str, rows, columns: dict | None = None) -> pd.DataFrame:
    """A table with its contract columns, in order, with fixed types."""
    cols = columns or COLUMNS[table]
    df = pd.DataFrame(rows)
    df = df.reindex(columns=list(cols))
    for c, t in cols.items():
        if t == "Int64":
            df[c] = pd.to_numeric(df[c].astype("object"), errors="coerce").round().astype("Int64")
        elif t == "float64":
            df[c] = pd.to_numeric(df[c].astype("object"), errors="coerce").astype("float64")
        else:
            df[c] = df[c].astype("object").where(df[c].notna(), None).astype(t)
    return df.reset_index(drop=True)


# ---------- errors: one row per player per gameweek ----------

def buckets(minutes: pd.Series) -> np.ndarray:
    """The minute bucket of real minutes in one match: 0, 1-59, 60-89, 90."""
    m = minutes.to_numpy(float)
    return np.select([m <= 0, m < 60, m < 90], BUCKETS[:3], BUCKETS[3])


def likely_buckets(rows: pd.DataFrame) -> np.ndarray:
    """The most likely minute bucket (the first of equal chances, from 0 minutes up)."""
    return np.array(BUCKETS)[rows[PROB_COLUMNS].to_numpy(float).argmax(axis=1)]


def part_gaps(rows: pd.DataFrame) -> pd.DataFrame:
    """Real - projected points for each part of step 3d's table (columns: REASON_PARTS, then "other").
    The columns add up to actual - projected. "other" holds what no part explains: in a double gameweek the parts
    that cannot be summed over two matches, and any gap between FPL's points and the scoring rules."""
    out = pd.DataFrame({name: rows[f"real_{part}"].to_numpy(float) - rows[part].to_numpy(float)
                        for name, part in REASON_PARTS.items()}, index=rows.index)
    double = rows["n_fixtures"].to_numpy() > 1
    out.loc[double, [c for c in REASON_PARTS if c not in EXACT_IN_DOUBLE]] = 0.0
    total = rows["actual"].to_numpy(float) - rows["projected"].to_numpy(float)
    other = total - out.sum(axis=1).to_numpy()
    out["other"] = np.where(np.abs(other) < 1e-9, 0.0, other)
    return out


def reasons(rows: pd.DataFrame) -> np.ndarray:
    """The miss reason of each row (step 4.1). The first rule that is true:
    1. injury: he had a 75%+ chance to play at the deadline (1 - p_0 of his first match), and played 0 minutes.
    2. minutes: he played 0 minutes. Then every part is 0 because he did not play: the whole gap is minutes.
    3. Else the part with the largest gap in the direction of the miss (part_gaps(); for a projection that was too
       high, the most negative gap): minutes (appearance points), goals, assists, clean sheets, goals conceded and
       cards, defensive contributions, bonus, saves, or other. Equal gaps: the first in that order.
    The injury rule comes first: it is a fact, not a gap. "other" is left only for a gap that no part explains,
    and for a row with no error."""
    m = rows["minutes"].to_numpy(float)
    injury = (1.0 - rows["p_0"].to_numpy(float) >= INJURY_CHANCE) & (m <= 0)
    g = part_gaps(rows)
    total = rows["actual"].to_numpy(float) - rows["projected"].to_numpy(float)
    same = np.where(np.sign(g.to_numpy()) == np.sign(total)[:, None], np.abs(g.to_numpy()), 0.0)
    largest = np.array(g.columns, dtype=object)[same.argmax(axis=1)]
    largest = np.where(same.max(axis=1) > 0, largest, "other")
    return np.select([injury, m <= 0], ["injury", "minutes"], largest)


def gaps(rows: pd.DataFrame) -> pd.DataFrame:
    """The luck split of actual - projected, by part. The parts add up to actual - projected.
    In a double gameweek the real stats are summed, so the appearance points of each match are not known:
    gap_minutes is 0 there, and that part is in gap_other."""
    out = pd.DataFrame(index=rows.index)
    single = rows["n_fixtures"].to_numpy() == 1
    for name, part in GAP_PARTS.items():
        out[name] = rows[f"real_{part}"].to_numpy(float) - rows[part].to_numpy(float)
    out.loc[~single, "gap_minutes"] = 0.0
    total = rows["actual"].to_numpy(float) - rows["projected"].to_numpy(float)
    out["gap_other"] = total - out[list(GAP_PARTS)].sum(axis=1).to_numpy()
    return out


def errors(rows: pd.DataFrame) -> pd.DataFrame:
    """The errors table from the scored rows: one row per variant per player per gameweek."""
    if rows.empty:
        return frame("errors", [])
    single = rows["n_fixtures"].to_numpy() == 1
    out = rows[["record", "variant", "season", "gameweek", "player_id", "name", "position", "n_fixtures",
                "projected", "actual", "minutes", "goals", "xg", "assists", "xa"]].copy()
    out["chance_to_play"] = 1.0 - rows["p_0"].to_numpy(float)
    out["error"] = rows["projected"].to_numpy(float) - rows["actual"].to_numpy(float)
    out["bucket_projected"] = np.where(single, likely_buckets(rows), None)
    out["bucket_actual"] = np.where(single, buckets(rows["minutes"]), None)
    out["reason"] = reasons(rows)
    out["fpl_projected"] = rows["fpl"].to_numpy(float)
    out["season_average"] = rows["season_average"].to_numpy(float)
    out = pd.concat([out, gaps(rows)], axis=1)
    for c in ("source", "data_age_hours"):  # step 3e (live rows only)
        out[c] = rows[c].to_numpy() if c in rows else None
    return frame("errors", out)


# ---------- measures ----------

def measures(e: pd.DataFrame, column: str = "projected") -> dict:
    """rows, mae (average error: points per player per gameweek), rmse (typical error), bias (+ = too high)."""
    ok = e[column].notna() & e["actual"].notna()
    d = e.loc[ok, column].to_numpy(float) - e.loc[ok, "actual"].to_numpy(float)
    if not len(d):
        return {"rows": 0, "mae": np.nan, "rmse": np.nan, "bias": np.nan}
    return {"rows": len(d), "mae": float(np.abs(d).mean()), "rmse": float(np.sqrt((d ** 2).mean())),
            "bias": float(d.mean())}


def top_hit_rate(g: pd.DataFrame, n: int = HIT_TOP) -> float:
    """One gameweek: the share of our top n (by projection) that were in the real top n. A player is in the real
    top n if he scored at least as much as the n-th best real score (ties count)."""
    if len(g) < n:
        return np.nan
    ours = g.sort_values(["projected", "player_id"], ascending=[False, True]).head(n)
    cut = g["actual"].nlargest(n).iloc[-1]
    return float((ours["actual"] >= cut).sum() / n)


def _groups(e: pd.DataFrame, with_all: bool = True):
    """(season, rows) for each season, and ("all", all rows) when the record has more than one season."""
    out = [(str(s), g) for s, g in e.groupby("season", sort=True)]
    if with_all and len(out) > 1:
        out.append((ALL, e))
    return out


def summary(err: pd.DataFrame) -> pd.DataFrame:
    """Per variant: per gameweek, per season (gameweek empty) and over all seasons (season "all")."""
    out = []
    for (record, variant), ev in err.groupby(["record", "variant"], sort=True):
        hits = {(str(s), int(g)): top_hit_rate(x) for (s, g), x in ev.groupby(["season", "gameweek"])}
        for season, es in _groups(ev):
            parts = [(int(g), x) for g, x in es.groupby("gameweek")] if season != ALL else []
            for gw, x in parts + [(None, es)]:
                m = measures(x)
                f = x[x["fpl_projected"].notna()]
                fm, om = measures(f, "fpl_projected"), measures(f)
                keys = {(str(s), int(g)) for s, g in zip(x["season"], x["gameweek"])}
                hit = [hits[k] for k in keys if not np.isnan(hits[k])]
                out.append({"record": record, "variant": variant, "season": season, "gameweek": gw,
                            "gameweeks": len(keys), **m, "top10_hit_rate": float(np.mean(hit)) if hit else np.nan,
                            "fpl_rows": fm["rows"], "mae_on_fpl_rows": om["mae"], "fpl_mae": fm["mae"],
                            "fpl_bias": fm["bias"]})
    return frame("summary", out)


def calibration_rows(e: pd.DataFrame, groups: str = "2-point") -> list[dict]:
    edges, labels = CAL_GROUPS[groups]
    cut = pd.cut(e["projected"], edges, right=False, labels=labels)
    out = []
    for label in labels:
        x = e[cut == label]
        n = len(x)
        out.append({"groups": groups, "group": label, "rows": n,
                    "projected": float(x["projected"].mean()) if n else np.nan,
                    "actual": float(x["actual"].mean()) if n else np.nan,
                    "difference": float(x["projected"].mean() - x["actual"].mean()) if n else np.nan,
                    "se": float(x["actual"].std(ddof=1) / np.sqrt(n)) if n > 1 else np.nan})
    return out


def calibration(err: pd.DataFrame) -> pd.DataFrame:
    """Per variant and season: the 2-point groups (0-2 to 8+), and the 1-point groups above 3 points."""
    out = []
    for (record, variant), ev in err.groupby(["record", "variant"], sort=True):
        for season, es in _groups(ev):
            for groups in CAL_GROUPS:
                out += [{"record": record, "variant": variant, "season": season, **r}
                        for r in calibration_rows(es, groups)]
    return frame("calibration", out)


def calibration_error(e: pd.DataFrame) -> float:
    """The average gap between projected and actual over the 2-point groups, weighted by rows (0 = perfect)."""
    rows = [r for r in calibration_rows(e) if r["rows"]]
    n = sum(r["rows"] for r in rows)
    return float(sum(r["rows"] * abs(r["difference"]) for r in rows) / n) if n else np.nan


def variant_comparison(err: pd.DataFrame, main: str) -> pd.DataFrame:
    """Each challenger against main, on the same rows (season, gameweek, player). Differences: challenger - main
    (a negative error difference = the challenger is better). better_gameweeks: gameweeks with a lower typical
    error (rmse). Not the average error: it favours lower projections, because most players score 0 or 1
    (step 3d: a challenger with fewer assists has a lower average error in every gameweek, and a higher typical
    error overall)."""
    out = []
    keys = ["season", "gameweek", "player_id"]
    for record, er in err.groupby("record", sort=True):
        m = er[er["variant"] == main]
        for variant, ec in er[er["variant"] != main].groupby("variant", sort=True):
            j = ec.merge(m[keys + ["projected"]], on=keys, suffixes=("", "_main"))
            for season, js in _groups(j):
                if js.empty:
                    continue
                c, mm = measures(js), measures(js.assign(projected=js["projected_main"]))
                sq = js.assign(c=(js["projected"] - js["actual"]) ** 2, m=(js["projected_main"] - js["actual"]) ** 2)
                sq = sq.groupby(["season", "gameweek"])[["c", "m"]].mean()
                per_gw = np.sqrt(sq["c"]) - np.sqrt(sq["m"])
                out.append({"record": record, "variant": variant, "season": season, "main": main, "rows": c["rows"],
                            "gameweeks": len(per_gw), "mae": c["mae"], "main_mae": mm["mae"],
                            "mae_difference": c["mae"] - mm["mae"], "rmse": c["rmse"], "main_rmse": mm["rmse"],
                            "rmse_difference": c["rmse"] - mm["rmse"], "bias": c["bias"], "main_bias": mm["bias"],
                            "better_gameweeks": int((per_gw < 0).sum()),
                            "share_better": float((per_gw < 0).mean()) if len(per_gw) else np.nan,
                            "calibration_error": calibration_error(js),
                            "main_calibration_error": calibration_error(js.assign(projected=js["projected_main"]))})
    return frame("variant_comparison", out)


def pick_quality(err: pd.DataFrame) -> pd.DataFrame:
    """Per gameweek: the average actual points of the top 5, 10 and 20 players, ranked by the variant, by FPL's own
    projection and by the season-average rule. All three rank the same players: in a gameweek where FPL's number
    counts (MIN_FPL_SHARE), the players with FPL's number; otherwise all players, and no FPL row."""
    out = []
    methods = (("variant", "projected"), ("fpl", "fpl_projected"), ("season_average", "season_average"))
    for (record, variant, season, gw), g in err.groupby(["record", "variant", "season", "gameweek"], sort=True):
        has_fpl = g["fpl_projected"].notna()
        with_fpl = has_fpl.mean() >= MIN_FPL_SHARE
        pool = g[has_fpl] if with_fpl else g
        for name, col in methods:
            if name == "fpl" and not with_fpl:
                continue
            ranked = pool.sort_values([col, "player_id"], ascending=[False, True])
            out.append({"record": record, "variant": variant, "season": season, "gameweek": gw, "ranked_by": name,
                        "players": len(pool), **{f"top_{k}": float(ranked["actual"].head(k).mean()) if len(pool) >= k
                                                 else np.nan for k in TOPS}})
    return frame("pick_quality", out)


def bias_by_position(err: pd.DataFrame) -> pd.DataFrame:
    """Per variant, season and position: the average error and the bias (+ = too high)."""
    out = []
    for (record, variant), ev in err.groupby(["record", "variant"], sort=True):
        for season, es in _groups(ev):
            for pos in POSITIONS:
                m = measures(es[es["position"] == pos])
                out.append({"record": record, "variant": variant, "season": season, "position": pos,
                            "rows": m["rows"], "mae": m["mae"], "bias": m["bias"]})
    return frame("bias_by_position", out)


def biggest_misses(err: pd.DataFrame, n: int = MISSES_PER_GAMEWEEK) -> pd.DataFrame:
    """Per variant and gameweek: the n largest errors (by size), with the reason."""
    if err.empty:
        return frame("biggest_misses", [])
    e = err.assign(size=err["error"].abs()).sort_values(
        ["record", "variant", "season", "gameweek", "size", "player_id"], ascending=[True, True, True, True, False, True])
    e = e.groupby(["record", "variant", "season", "gameweek"], sort=False).head(n).copy()
    e["rank"] = e.groupby(["record", "variant", "season", "gameweek"], sort=False).cumcount() + 1
    return frame("biggest_misses", e)


def reason_shares(err: pd.DataFrame) -> pd.DataFrame:
    """Why we missed: per record, variant and season, each reason's rows and its share of the total error size."""
    out = []
    for (record, variant, season), g in err.groupby(["record", "variant", "season"], sort=True):
        total = g["error"].abs().sum()
        for code, label in REASONS.items():
            x = g[g["reason"] == code]
            out.append({"record": record, "variant": variant, "season": season, "reason": code, "label": label,
                        "rows": len(x), "error_share": float(x["error"].abs().sum() / total) if total else np.nan})
    return pd.DataFrame(out, columns=["record", "variant", "season", "reason", "label", "rows", "error_share"])
