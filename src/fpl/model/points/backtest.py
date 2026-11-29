"""Step 3d back-test: projections for past gameweeks, made with only the data from before each deadline,
against FPL's real points and against FPL's own projection.

Two tests:
1. The scoring test. FPL's points from the real match stats, with the engine's rules (scoring.py), against FPL's
   real points. Every single-match row of every saved season. This tests the rules, not the model.
2. The back-test. For each gameweek N of a season: the inputs at the GW N deadline, the engine, and the real points
   in GW N (the next gameweek). Single-match gameweeks only (a double gameweek has one points total for two matches).
   - FPL's projection: this season, ep_next in the newest saved player list before the deadline (lists start on
     28 Nov 2026, so GW13 is the first). Past seasons: "xP" in the source's files (step 2b's raw files). The source
     saved FPL's number after each gameweek, so the number for the same gameweek knows the result (look_ahead()
     shows it). The fair number is the one saved for the previous gameweek: FPL's form-based projection with the
     data up to the deadline (its fixture is the previous match, not this one).
   - Baseline: his average FPL points per club match this season so far (0 with no match yet).

Exception to the contract rule (written in the step file): the Outputs of steps 3a, 3b and 3c give tables only for
this season, and only from the first saved player list (28 Nov 2026). So the back-test of past gameweeks takes
the inputs from those steps' own back-test code (season_inputs below), which is the same code their checks use.
Only this module does that. The engine, the job and the live projections use the Outputs only.
If one of those steps changes its back-test code, this back-test can fail: the check then reports PROBLEM.
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load, past

from . import engine, scoring

CAL_EDGES = (0, 2, 4, 6, 8, np.inf)  # calibration groups, as in step 4: 0-2, 2-4, 4-6, 6-8, 8+
CAL_NAMES = ("0–2", "2–4", "4–6", "6–8", "8+")
MARGIN_SE = 3  # a group's real average may be this many standard errors outside its range
MIN_GROUP = 50  # groups with fewer rows are not judged
MIN_XP_SHARE = 0.05  # FPL's projection counts in a gameweek where at least 5% of players have a value other than 0
ACTUAL_PARTS = engine.PART_COLUMNS


# ---------- 1. the scoring test ----------

def _positions_now(data_dir: Path) -> pd.Series:
    p = load.players(data_dir=data_dir).dropna(subset=["player_id", "position"]).sort_values("saved_at", kind="stable")
    return p.drop_duplicates("player_id", keep="last").set_index("player_id")["position"]


def _positions_past(season: str, data_dir: Path) -> pd.Series:
    p = past.players(season, data_dir=data_dir).dropna(subset=["player_id", "position"])
    return p.drop_duplicates("player_id", keep="last").set_index("player_id")["position"]


def scoring_test(data_dir: Path = load.DATA_DIR) -> pd.DataFrame:
    """Per season: single-match rows with minutes, rows where the engine's scoring of the stats = FPL's points,
    and the number of rows that differ. This season is "this season" (step 2)."""
    out = []
    seasons = [(s, past.player_gameweeks(s, data_dir=data_dir), _positions_past(s, data_dir))
               for s in past.saved_seasons(data_dir)]
    pg_now = load.player_gameweeks(data_dir=data_dir)
    if len(pg_now):
        seasons.append(("this season", pg_now, _positions_now(data_dir)))
    for name, pg, positions in seasons:
        rows = pg[(pg["n_fixtures"] == 1) & pg["total_points"].notna()]
        rows = rows.assign(position=rows["player_id"].map(positions)).dropna(subset=["position"])
        got = scoring.actual_parts(rows)["points"].to_numpy()
        same = got == rows["total_points"].astype(float).to_numpy()
        out.append({"season": name, "rows": len(rows), "same": int(same.sum()), "differ": int((~same).sum())})
    return pd.DataFrame(out, columns=["season", "rows", "same", "differ"])


def deadline_rules(data_dir: Path = load.DATA_DIR) -> tuple[int, list[str]] | None:
    """FPL's scoring rules in the newest deadline copy (step 1's bootstrap.json.gz, found with step 2's
    deadline_snapshots) against the engine's rules: (gameweek, differences). None if no copy has them."""
    snaps = load.deadline_snapshots(data_dir=data_dir)
    for _, snap in snaps.sort_values("gameweek", ascending=False).iterrows():
        path = Path(snap["path"]) / "bootstrap.json.gz"
        if not path.exists():
            continue
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            boot = json.load(fh)
        rules = (boot.get("game_config") or {}).get("scoring")
        if rules:
            return int(snap["gameweek"]), scoring.compare_with_fpl(rules)
    return None


# ---------- 2. the inputs at past deadlines (the exception: steps 3a, 3b and 3c's back-test code) ----------

def season_inputs(season: str | None, data_dir: Path = load.DATA_DIR, first_gameweek: int = 1) -> pd.DataFrame:
    """For each gameweek N from first_gameweek: one row per player with one match in GW N, with the engine's inputs
    as made at the GW N deadline (combine()'s columns), and made_for = N. season None = this season (step 2).
    Players: those in the season's player stats for GW N (step 2 or 2b), as in step 3b's back-test.
    Also: the real stats of GW N (step 2 or 2b player_gameweeks)."""
    from src.fpl.model.minutes import backtest as mb
    from src.fpl.model.minutes import model as mm
    from src.fpl.model.rates import backtest as rb
    from src.fpl.model.rates import model as rm
    from src.fpl.model.teams import backtest as tb

    if season is None:
        ts, ms, rs = tb.this_season(data_dir), mb.this_season(data_dir), rb.this_season(data_dir)
        truth = load.player_gameweeks(data_dir=data_dir)
    else:
        ts, ms, rs = tb.past_season(season, data_dir), mb.past_season(season, data_dir), rb.past_season(season, data_dir)
        truth = past.player_gameweeks(season, data_dir=data_dir)
    sides = tb.run(ts, first_gameweek, data_dir)
    if sides.empty:
        return pd.DataFrame()
    sides = sides.rename(columns={"opponent_id": "opponent_team_id"})[
        ["gameweek", "fixture_id", "team_id", "opponent_team_id", "home", "goals_pred", "conceded_pred", "cs_prob"]]
    m = mb.run(ms, mm.load_formula(), first_gameweek, horizons=(0,))
    if m.empty:
        return pd.DataFrame()
    parts = []
    for gw, rows in m.groupby("made_for", sort=True):
        as_of = rs.deadline(int(gw))
        now = rs.stats_at(as_of)
        obs = pd.concat([rs.earlier, now], ignore_index=True) if len(rs.earlier) else now
        history = rm.summarise(obs, rs.name)
        rows = rows.reset_index(drop=True)
        r = rm.rates(history, rows["key"].to_numpy(), rows["position"].astype("object").to_numpy(),
                     prices=rows["price"].to_numpy(float))
        parts.append(pd.concat([rows, r[[c for c in engine.RATE_INPUTS if c != "position"]]], axis=1))
    rows = pd.concat(parts, ignore_index=True)
    stats = truth[truth["n_fixtures"] == 1].drop(columns=[c for c in ("season", "player_code") if c in truth])
    rows = rows.drop(columns=["minutes"]).merge(stats, on=["player_id", "gameweek"], how="inner")
    rows = rows.dropna(subset=["team_id", "position"]).astype({"team_id": "int64"})
    rows = rows.merge(sides, on=["team_id", "gameweek"], how="inner")
    rows["season"] = season or ms.name
    return rows.reset_index(drop=True)


def source_xp(season: str, data_dir: Path = load.DATA_DIR) -> pd.Series:
    """FPL's "xP" in the source's merged_gw file of a past season (step 2b's raw file), per (player_id, gameweek).
    The source saved 0 for every player in gameweeks it missed (2025/26: 27 of 38): a gameweek where fewer than
    MIN_XP_SHARE of the players have a value other than 0 has no saved number."""
    path = Path(data_dir) / "past" / season / "merged_gw.csv.gz"
    if not path.exists():
        return pd.Series(dtype="float64")
    raw = pd.read_csv(path, usecols=["element", "fixture", "xP"])
    gw_of = past.fixtures(season, data_dir=data_dir).set_index("fixture_id")["gameweek"]
    raw = raw.assign(gameweek=raw["fixture"].map(gw_of)).dropna(subset=["gameweek"])
    raw = raw.drop_duplicates(["element", "gameweek"]).astype({"element": "int64", "gameweek": "int64"})
    saved = raw.groupby("gameweek")["xP"].apply(lambda x: bool((x != 0).mean() >= MIN_XP_SHARE))
    raw = raw[raw["gameweek"].map(saved).astype(bool)]
    return raw.set_index(["element", "gameweek"])["xP"].astype("float64")


def fpl_projection(season: str | None, rows: pd.DataFrame, data_dir: Path = load.DATA_DIR) -> pd.DataFrame:
    """FPL's own projection for each back-test row (player_id, gameweek). Columns:
    - fpl: FPL's number as it was before the deadline. Empty where none is saved.
      This season: ep_next in the newest saved player list before the gameweek's deadline (and after the deadline
      before it, so that "next" is this gameweek). Lists start on 28 Nov 2026, so GW13 is the first.
      Past seasons: the source's xP saved for the previous gameweek (see fpl_same_gw: the source saved FPL's number
      after each gameweek). It is FPL's form-based number with the data up to the deadline; its fixture is the
      previous match, not this one.
    - fpl_same_gw (past seasons only): the source's xP for this gameweek. It knows the gameweek's result, so it
      is not a fair test. The check shows why."""
    out = pd.DataFrame({"fpl": np.nan, "fpl_same_gw": np.nan}, index=rows.index)
    if rows.empty:
        return out
    pid, gw = rows["player_id"].astype("int64"), rows["gameweek"].astype("int64")
    if season is not None:
        xp = source_xp(season, data_dir)
        out["fpl_same_gw"] = xp.reindex(pd.MultiIndex.from_arrays([pid, gw])).to_numpy(float)
        out["fpl"] = xp.reindex(pd.MultiIndex.from_arrays([pid, gw - 1])).to_numpy(float)
        return out
    lists = load.players(data_dir=data_dir).dropna(subset=["player_id", "saved_at", "ep_next"])
    deadlines = load.gameweeks(data_dir=data_dir).set_index("gameweek")["deadline_time"]
    for g in gw.unique():
        end, start = deadlines.get(g), deadlines.get(g - 1)
        if end is None or pd.isna(end):
            continue
        sel = lists[lists["saved_at"] < end]
        if start is not None and not pd.isna(start):
            sel = sel[sel["saved_at"] > start]
        if sel.empty:
            continue
        ep = sel.sort_values("saved_at").drop_duplicates("player_id", keep="last")
        ep = ep.astype({"player_id": "int64"}).set_index("player_id")["ep_next"]
        mask = (gw == g).to_numpy()
        out.loc[mask, "fpl"] = pid[mask].map(ep).to_numpy(float)
    return out


def look_ahead(bt: pd.DataFrame) -> dict:
    """How the source's same-gameweek xP relates to the points of this gameweek and of the next gameweek,
    against our projection (a forecast made before the deadline). A forecast relates to both about equally.
    Correlations over past-season rows that have both next-gameweek points and the same-gameweek xP."""
    if "fpl_same_gw" not in bt or bt["fpl_same_gw"].isna().all():
        return {}
    x = bt[["season", "player_id", "gameweek", "fpl_same_gw", "xpts", "real_points"]]
    nxt = x[["season", "player_id", "gameweek", "real_points"]].assign(gameweek=x["gameweek"] - 1)
    y = x.merge(nxt.rename(columns={"real_points": "next_points"}), on=["season", "player_id", "gameweek"])
    y = y.dropna(subset=["fpl_same_gw"])
    if len(y) < 100:
        return {}
    c = y[["fpl_same_gw", "xpts", "real_points", "next_points"]].corr()
    return {"rows": len(y), "source_this": float(c.at["fpl_same_gw", "real_points"]),
            "source_next": float(c.at["fpl_same_gw", "next_points"]), "ours_this": float(c.at["xpts", "real_points"]),
            "ours_next": float(c.at["xpts", "next_points"])}


def season_average(rows: pd.DataFrame, truth: pd.DataFrame) -> pd.Series:
    """The baseline: his average FPL points per club match this season before the gameweek (0 with none)."""
    pg = truth[truth["n_fixtures"].fillna(0) >= 1].dropna(subset=["total_points"])
    pg = pg.groupby(["player_id", "gameweek"], as_index=False).agg(pts=("total_points", "sum"), n=("n_fixtures", "sum"))
    pg = pg.sort_values(["player_id", "gameweek"])
    pg["cum_pts"] = pg.groupby("player_id")["pts"].cumsum() - pg["pts"]
    pg["cum_n"] = pg.groupby("player_id")["n"].cumsum() - pg["n"]
    avg = (pg["cum_pts"] / pg["cum_n"].where(pg["cum_n"] > 0)).fillna(0.0)
    lookup = pd.Series(avg.to_numpy(), index=pd.MultiIndex.from_arrays([pg["player_id"].astype("int64"),
                                                                         pg["gameweek"].astype("int64")]))
    keys = pd.MultiIndex.from_arrays([rows["player_id"].astype("int64"), rows["gameweek"].astype("int64")])
    return pd.Series(lookup.reindex(keys).fillna(0.0).to_numpy(float), index=rows.index)


def backtest_season(season: str | None, data_dir: Path = load.DATA_DIR, first_gameweek: int = 1) -> pd.DataFrame:
    """The back-test rows of one season: season_inputs, the real points (points and the parts, with "real_"),
    fpl (FPL's projection) and baseline. Apply the engine with add_projection()."""
    rows = season_inputs(season, data_dir, first_gameweek)
    if rows.empty:
        return rows
    real = scoring.actual_parts(rows)
    rows["real_points"] = rows["total_points"].astype(float)
    for col in ACTUAL_PARTS:
        rows[f"real_{col}"] = real[col].to_numpy()
    fpl = fpl_projection(season, rows, data_dir)
    rows["fpl"], rows["fpl_same_gw"] = fpl["fpl"].to_numpy(), fpl["fpl_same_gw"].to_numpy()
    truth = load.player_gameweeks(data_dir=data_dir) if season is None else past.player_gameweeks(season, data_dir=data_dir)
    rows["baseline"] = season_average(rows, truth)
    return rows


def training_seasons(data_dir: Path = load.DATA_DIR) -> list[str]:
    """The past seasons that are back-tested: every saved season with a saved season before it
    (the oldest saved season gives history only, as in steps 3b and 3c)."""
    saved = past.saved_seasons(data_dir)
    return [s for s in saved if any(t < s for t in saved)]


def backtest(data_dir: Path = load.DATA_DIR, seasons: list[str] | None = None, this_season: bool = True
             ) -> pd.DataFrame:
    """The back-test rows of the past seasons and this season, in one table."""
    seasons = training_seasons(data_dir) if seasons is None else seasons
    parts = [backtest_season(s, data_dir) for s in seasons]
    if this_season:
        parts.append(backtest_season(None, data_dir))
    parts = [p for p in parts if len(p)]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def add_projection(bt: pd.DataFrame, settings: engine.Settings = engine.SETTINGS) -> pd.DataFrame:
    """The back-test rows with the engine's parts and xpts (projected) for one set of settings."""
    if bt.empty:
        return bt
    return engine.points(bt, settings)


# ---------- 3. errors ----------

def errors(bt: pd.DataFrame, column: str = "xpts", real: str = "real_points") -> dict:
    """Typical errors of one projection column against the real points: rows, mae (average error, points per
    player per gameweek), rmse, bias (projected - real: + = too high)."""
    ok = bt[column].notna() & bt[real].notna()
    d = bt.loc[ok, column].to_numpy(float) - bt.loc[ok, real].to_numpy(float)
    if not len(d):
        return {"rows": 0, "mae": np.nan, "rmse": np.nan, "bias": np.nan}
    return {"rows": int(len(d)), "mae": float(np.abs(d).mean()), "rmse": float(np.sqrt((d ** 2).mean())),
            "bias": float(d.mean())}


def compare(bt: pd.DataFrame, columns=("xpts", "fpl", "baseline")) -> pd.DataFrame:
    """Errors of each column on the same rows: those where every column has a value."""
    ok = bt[list(columns)].notna().all(axis=1)
    return pd.DataFrame([{"method": c, **errors(bt[ok], c)} for c in columns])


def calibration(bt: pd.DataFrame, column: str = "xpts") -> pd.DataFrame:
    """Per projection group (0-2, 2-4, 4-6, 6-8, 8+): rows, average projected, average real, the standard error
    of the real average, and inside (the real average is inside the group's range, widened by MARGIN_SE standard
    errors; empty for groups with fewer than MIN_GROUP rows)."""
    group = pd.cut(bt[column], CAL_EDGES, right=False, labels=CAL_NAMES)
    out = []
    for i, name in enumerate(CAL_NAMES):
        sel = bt[group == name]
        n = len(sel)
        real = sel["real_points"].astype(float)
        se = float(real.std(ddof=1) / np.sqrt(n)) if n > 1 else np.nan
        lo, hi = CAL_EDGES[i], CAL_EDGES[i + 1]
        inside = None if n < MIN_GROUP else bool(lo - MARGIN_SE * se <= real.mean() <= hi + MARGIN_SE * se)
        out.append({"group": name, "rows": n, "projected": float(sel[column].mean()) if n else np.nan,
                    "real": float(real.mean()) if n else np.nan, "se": se, "inside": inside})
    return pd.DataFrame(out)


def parts_table(bt: pd.DataFrame) -> pd.DataFrame:
    """Per part: the projected and the real points per player per gameweek, and projected / real."""
    out = []
    for col in ACTUAL_PARTS:
        proj, real = float(bt[col].mean()), float(bt[f"real_{col}"].mean())
        out.append({"part": col, "projected": proj, "real": real,
                    "ratio": proj / real if abs(real) > 1e-12 else np.nan})
    return pd.DataFrame(out)


def by_position(bt: pd.DataFrame, columns=("xpts", "fpl")) -> pd.DataFrame:
    """Per position: rows, and the average error and bias of each column (on rows where all have a value)."""
    ok = bt[list(columns)].notna().all(axis=1)
    out = []
    for pos in scoring.POSITIONS:
        sel = bt[ok & (bt["position"] == pos)]
        row = {"position": pos, "rows": len(sel)}
        for c in columns:
            e = errors(sel, c)
            row[f"{c}_mae"], row[f"{c}_bias"] = e["mae"], e["bias"]
        out.append(row)
    return pd.DataFrame(out)
