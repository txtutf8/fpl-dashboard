"""Step 4: luck. One row per player per season: what happened against what was expected.

The rules (decided 29 Nov 2026, see docs/steps/step-4-record.md):
1. The gap: what happened - what was expected. For example goals - xG.
2. The luck score: the gap / the normal spread by chance. For goals the spread is the square root of xG
   (goals by chance follow a Poisson curve). A score above +2 or below -2 is rare for one player, but with
   600 players some always look lucky by chance: expected_beyond_two() gives how many.
3. The chance that luck alone explains it: replay each of his matches many times with its xG and count the replays
   with this many goals or more (this many or fewer for a negative gap). With xG per match, the replays follow
   a Poisson curve with his total xG, so the share is calculated exactly (the same as an endless simulation).
4. The repeat test: compare the first half of a season with the second half. Skill repeats, luck does not.

Assists: FPL gives 1.36 to 1.42 assists per xA (2023/24 to 2026/27): FPL also counts a rebound, a deflection and a
foul for a penalty as an assist. Raw xA would make almost every creative player look lucky. So the expected assists
are xA x the season's FPL assists per xA (all players), and the gap and the score use them.

Points: the gap is actual - projected points in the record's scored gameweeks. Its spread comes from the
back-test of past seasons: the variance of one player-gameweek is POINTS_VAR_A x projected + POINTS_VAR_B x
projected^2. The gap is split by part (minutes, finishing, assists, clean sheets, bonus, other) as in errors.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .metrics import GAP_COLUMNS, frame

# The spread of points around a projection x, per player-gameweek: variance = A x + B x^2.
# Fitted on the step 3d back-test of 2023/24 to 2025-26 (83,243 rows, 29 Nov 2026). Real / modelled variance:
# 0.98 to 1.07 per season; the luck scores of players over a season have a spread of 1.00 to 1.08.
POINTS_VAR_A = 2.59
POINTS_VAR_B = 0.22
REPEAT_SPLIT = 19  # the first half: GW1 to GW19
REPEAT_MIN = {"goals": 2.0, "assists": 2.0, "points": 20.0}  # in each half: 2 xG, 2 expected assists, 20 points
SCORE_LIMIT = 2.0

S, I, F = "string", "Int64", "float64"
COLUMNS = {
    "record": S, "variant": S, "season": S, "player_id": I, "name": S, "position": S, "minutes": F,
    "goals": F, "xg": F, "goals_gap": F, "goals_luck": F, "goals_chance": F,
    "assists": F, "xa": F, "expected_assists": F, "assists_gap": F, "assists_luck": F, "assists_chance": F,
    "gameweeks": I, "points": F, "projected": F, "points_gap": F, "points_luck": F, **{c: F for c in GAP_COLUMNS},
}


# ---------- the Poisson curve ----------

def poisson_cdf(k, lam) -> np.ndarray:
    """P(N <= k) for a Poisson count N with mean lam (arrays). k < 0 gives 0."""
    k = np.floor(np.asarray(k, dtype=float))
    lam = np.clip(np.asarray(lam, dtype=float), 0.0, None)
    k, lam = np.broadcast_arrays(k, lam)
    out = np.zeros(k.shape)
    top = int(np.nanmax(k)) if k.size and np.isfinite(np.nanmax(k)) and np.nanmax(k) >= 0 else -1
    p = np.exp(-lam)
    for n in range(0, top + 1):
        if n:
            p = p * lam / n
        out += np.where(k >= n, p, 0.0)
    return np.clip(out, 0.0, 1.0)


def luck_chance(count, expected) -> np.ndarray:
    """The chance that luck alone gives a count this far from the expected count or farther, on the same side:
    P(N >= count) if count >= expected, else P(N <= count). Empty where expected is 0 or missing."""
    c = np.asarray(count, dtype=float)
    lam = np.asarray(expected, dtype=float)
    ok = np.isfinite(c) & np.isfinite(lam) & (lam > 0)
    c0, lam0 = np.where(ok, c, 0.0), np.where(ok, lam, 1.0)
    up = 1.0 - poisson_cdf(c0 - 1, lam0)  # P(N >= c)
    down = poisson_cdf(c0, lam0)  # P(N <= c)
    return np.where(ok, np.where(c0 >= lam0, up, down), np.nan)


def luck_score(gap, spread) -> np.ndarray:
    gap, spread = np.asarray(gap, dtype=float), np.asarray(spread, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(spread > 0, gap / spread, np.nan)


def expected_beyond_two(expected) -> float:
    """How many players luck alone puts beyond a score of +2 or -2, for these expected counts (Poisson):
    the sum over players of P(N > lam + 2 sqrt(lam)) + P(N < lam - 2 sqrt(lam))."""
    lam = np.asarray(expected, dtype=float)
    lam = lam[np.isfinite(lam) & (lam > 0)]
    if not len(lam):
        return 0.0
    hi = lam + SCORE_LIMIT * np.sqrt(lam)
    lo = lam - SCORE_LIMIT * np.sqrt(lam)
    above = 1.0 - poisson_cdf(np.floor(hi), lam)  # N > hi
    below = np.where(lo > 0, poisson_cdf(np.ceil(lo) - 1, lam), 0.0)  # N < lo
    return float((above + below).sum())


def points_variance(projected) -> np.ndarray:
    x = np.clip(np.asarray(projected, dtype=float), 0.0, None)
    return POINTS_VAR_A * x + POINTS_VAR_B * x ** 2


# ---------- the luck table ----------

def assists_per_xa(stats: pd.DataFrame) -> float:
    """FPL assists per xA in a season's player stats (rows with xA)."""
    s = stats.dropna(subset=["xa"])
    total = float(s["xa"].sum())
    return float(s["assists"].fillna(0).sum()) / total if total > 0 else np.nan


def season_stats(stats: pd.DataFrame) -> pd.DataFrame:
    """Per player with minutes in the season: minutes, goals and xG (matches with xG), assists and xA (matches
    with xA), and the expected assists (xA x the season's FPL assists per xA)."""
    s = stats.dropna(subset=["player_id"]).astype({"player_id": "int64"})
    s = s.assign(minutes=pd.to_numeric(s["minutes"], errors="coerce").fillna(0))
    with_xg, with_xa = s["xg"].notna(), s["xa"].notna()
    out = pd.DataFrame({
        "minutes": s.groupby("player_id")["minutes"].sum(),
        "goals": s[with_xg].groupby("player_id")["goals"].sum(),
        "xg": s[with_xg].groupby("player_id")["xg"].sum(),
        "assists": s[with_xa].groupby("player_id")["assists"].sum(),
        "xa": s[with_xa].groupby("player_id")["xa"].sum(),
    }).astype("float64")
    out = out[out["minutes"] > 0]
    out["expected_assists"] = out["xa"] * assists_per_xa(s)
    return out


def table(err: pd.DataFrame, stats_by_season: dict[str, pd.DataFrame], record: str, variant_names: list[str],
          info: dict[str, pd.DataFrame] | None = None) -> pd.DataFrame:
    """The luck table of one record: one row per variant, season and player with minutes in the season.
    err: the record's errors table (points). stats_by_season: season -> player stats (goals, xG, assists, xA).
    info: season -> name and position per player_id. The points columns are empty for a player with no scored
    gameweek in the record."""
    out = []
    for season, stats in stats_by_season.items():
        base = season_stats(stats)
        if base.empty:
            continue
        base["goals_gap"] = base["goals"] - base["xg"]
        base["goals_luck"] = luck_score(base["goals_gap"], np.sqrt(base["xg"]))
        base["goals_chance"] = luck_chance(base["goals"], base["xg"])
        base["assists_gap"] = base["assists"] - base["expected_assists"]
        base["assists_luck"] = luck_score(base["assists_gap"], np.sqrt(base["expected_assists"]))
        base["assists_chance"] = luck_chance(base["assists"], base["expected_assists"])
        names = (info or {}).get(season)
        if names is not None:
            base = base.join(names[["name", "position"]])
        for c in ("name", "position"):
            if c not in base:
                base[c] = pd.NA
        for variant in variant_names:
            e = err[(err["variant"] == variant) & (err["season"] == season)]
            rows = base.copy()
            if len(e):
                e = e.assign(var=points_variance(e["projected"]))
                pts = e.groupby("player_id").agg(gameweeks=("gameweek", "size"), points=("actual", "sum"),
                                                 projected=("projected", "sum"), var=("var", "sum"),
                                                 **{c: (c, "sum") for c in GAP_COLUMNS})
                pts.index = pts.index.astype("int64")
                rows = rows.join(pts)
                rows["points_gap"] = rows["points"] - rows["projected"]
                rows["points_luck"] = luck_score(rows["points_gap"], np.sqrt(rows["var"]))
                by_err = e.drop_duplicates("player_id", keep="last").set_index("player_id")
                by_err.index = by_err.index.astype("int64")
                for c in ("name", "position"):
                    rows[c] = rows[c].astype("object").fillna(by_err[c].astype("object").reindex(rows.index))
            rows = rows.assign(record=record, variant=variant, season=season)
            out.append(rows.rename_axis("player_id").reset_index())
    if not out:
        return frame("luck", [], COLUMNS)
    df = pd.concat(out, ignore_index=True)
    df = df.sort_values(["variant", "season", "player_id"])
    return frame("luck", df, COLUMNS)


# ---------- the repeat test ----------

def _share(y: np.ndarray, z: np.ndarray) -> float:
    return float((y * z).sum() / (z ** 2).sum()) if len(z) and (z ** 2).sum() > 0 else np.nan


def halves(values: pd.DataFrame, happened: str, expected: str, minimum: float, split: int = REPEAT_SPLIT):
    """values: player_id, gameweek and two columns. Per player with at least `minimum` expected in each half:
    y = second-half gap, z = (first-half happened / expected - 1) x second-half expected (the first half's
    gap rate carried to the second half). Returns (y, z)."""
    h1 = values[values["gameweek"] <= split].groupby("player_id")[[happened, expected]].sum()
    h2 = values[values["gameweek"] > split].groupby("player_id")[[happened, expected]].sum()
    j = h1.join(h2, lsuffix="_1", rsuffix="_2", how="inner")
    j = j[(j[f"{expected}_1"] >= minimum) & (j[f"{expected}_2"] >= minimum)]
    y = (j[f"{happened}_2"] - j[f"{expected}_2"]).to_numpy(float)
    z = ((j[f"{happened}_1"] / j[f"{expected}_1"] - 1) * j[f"{expected}_2"]).to_numpy(float)
    return y, z


def repeat_test(err: pd.DataFrame, stats_by_season: dict[str, pd.DataFrame], variant: str,
                split: int = REPEAT_SPLIT) -> pd.DataFrame:
    """How much of a first-half gap repeats in the second half, per gap (goals, assists, points), pooled over the
    seasons that have both halves. share = the slope b in: second-half gap = b x the first-half gap rate x the
    second-half expected value. b = 1: the whole gap repeats (skill, or something the model misses).
    b = 0: none of it repeats (luck). Same form as step 3c's repeat test."""
    ys = {k: [] for k in REPEAT_MIN}
    zs = {k: [] for k in REPEAT_MIN}
    seasons = []
    for season, stats in stats_by_season.items():
        if stats.empty or stats["gameweek"].max() <= split:
            continue
        seasons.append(season)
        s = stats.dropna(subset=["player_id"]).astype({"player_id": "int64"})
        g = s.dropna(subset=["xg"])[["player_id", "gameweek", "goals", "xg"]].astype({"goals": "float64"})
        a = s.dropna(subset=["xa"])[["player_id", "gameweek", "assists", "xa"]].astype({"assists": "float64"})
        a = a.assign(expected=a["xa"] * assists_per_xa(s))
        e = err[(err["variant"] == variant) & (err["season"] == season)]
        for key, values, happened, expected in (("goals", g, "goals", "xg"), ("assists", a, "assists", "expected"),
                                                ("points", e, "actual", "projected")):
            if values.empty:
                continue
            y, z = halves(values, happened, expected, REPEAT_MIN[key], split)
            ys[key].append(y)
            zs[key].append(z)
    out = []
    for key in REPEAT_MIN:
        y = np.concatenate(ys[key]) if ys[key] else np.array([])
        z = np.concatenate(zs[key]) if zs[key] else np.array([])
        out.append({"gap": key, "seasons": ", ".join(seasons), "players": len(y), "share": _share(y, z)})
    return pd.DataFrame(out, columns=["gap", "seasons", "players", "share"])
