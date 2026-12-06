"""Step 4: the scored rows. One row per variant per player per gameweek: what was projected and what happened.

Two kinds of record. They never mix: each row has record = "live" or "backtest", and each is built alone.
- live: the frozen projections that step 3d's job saved before a real deadline (data/projections/<variant>/).
  Only the rows for the file's own gameweek count (target_gameweek = made_for_gameweek): the projection made at
  that gameweek's deadline. A file counts only if its meta file proves it was saved before the deadline.
- backtest: step 3d's back-test (src.fpl.model.points.backtest): projections made afterwards for past gameweeks,
  with only the data from before each deadline. One set of rows per active variant in config/variants.json.

The real schedule decides (edge case D2). A live player-gameweek counts only if the matches it projected are the
matches he really had in that gameweek. If a match moved after the deadline, the player-gameweek is left out
and counted in the notes.

Columns of a scored row (ROW_COLUMNS): record, variant, season, gameweek, player_id, name, position, n_fixtures,
the chances of his first match (p_0 to p_90), projected (xpts, summed over his matches) and its parts (pts_*),
the real stats (minutes, goals, xg, assists, xa), actual (FPL's real points) and its parts (real_pts_*),
fpl (FPL's own projection before the deadline, empty where none is saved) and season_average (his average points
per match this season before the gameweek: the simple rule that every model must beat).
Step 4.2: the range (xpts_p10, xpts_p90), the confidence label and expected_share (the share of the simulation's draws
inside the range: exact in the back-test, from shares.py in the live record). Empty for a file saved before step 3d.1
and in a double gameweek (each match has its own range; the gameweek's sum has none).
Step 3e: source ("saved" or "rebuilt"; empty in the back-test) and data_age_hours (a rebuilt file's data age: the
deadline minus the save time of the newest player list it used; empty for a saved file).

Rebuilt files (step 3e, rule 5 in CLAUDE.md "Three spheres"): for a gameweek with no saved file, the live record scores
data/rebuilt/<variant>/gwNN.csv.gz when its meta meets the rule: rebuilt is true, as_of is the deadline, and
code_version is that gameweek's live commit (the newest main commit before the deadline, from git). Where git has no
full history (a shallow clone), the code version cannot be checked: the meta counts, and the notes say so.
A rebuilt file never replaces a saved file. A gameweek with results, from a variant's start, with neither a saved file
nor a scored rebuilt file is "missing": the bar counts it as a fail (step 4.2).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load, past
from src.fpl.model.points import backtest, engine, rebuild, scoring, variants

from . import shares

RECORDS = ("live", "backtest")
PROB_COLUMNS = engine.PROB_COLUMNS
PART_COLUMNS = engine.PART_COLUMNS
REAL_PART_COLUMNS = [f"real_{c}" for c in PART_COLUMNS]
STAT_COLUMNS = ["minutes", "goals", "xg", "assists", "xa"]
RANGE_COLUMNS = ["xpts_p10", "xpts_p90", "confidence", "expected_share"]  # step 4.2 (measure 1)
SOURCE_COLUMNS = ["source", "data_age_hours"]  # step 3e: "saved" or "rebuilt", and a rebuilt file's data age
SAVED, REBUILT = "saved", "rebuilt"
ROW_COLUMNS = (["record", "variant", "season", "gameweek", "player_id", "name", "position", "n_fixtures"]
               + PROB_COLUMNS + ["projected"] + PART_COLUMNS + STAT_COLUMNS + ["actual"] + REAL_PART_COLUMNS
               + ["fpl", "season_average"] + RANGE_COLUMNS + SOURCE_COLUMNS)
# The stats that scoring.actual_parts() needs.
SCORING_STATS = ["minutes", "goals", "assists", "clean_sheets", "goals_conceded", "saves", "penalties_saved",
                 "penalties_missed", "yellow_cards", "red_cards", "own_goals", "bonus", "defensive_contribution"]


@dataclass
class Notes:
    """What the live record left out, and why. The check prints these numbers."""
    files: int = 0  # saved projection files found
    not_proven: list = field(default_factory=list)  # files with no proof of a save before the deadline: not used
    waiting: list = field(default_factory=list)  # (variant, gameweek) with a file but no results yet
    scored: list = field(default_factory=list)  # (variant, gameweek) with a file and results
    schedule_changed: int = 0  # player-gameweeks left out: a projected match moved, or a match was added
    no_result: int = 0  # projected player-gameweeks with no result row (for example he left the game)
    not_projected: int = 0  # player-gameweeks with minutes in a scored gameweek, but no projection
    # Step 3e: rebuilt files (data/rebuilt/), and the gameweeks with no file at all.
    rebuilt_files: int = 0  # rebuilt files found
    rebuilt_used: list = field(default_factory=list)  # (variant, gameweek) of rebuilt files that meet rule 5
    rebuilt_not_used: list = field(default_factory=list)  # (variant, gameweek, reason): not scored
    missing: list = field(default_factory=list)  # (variant, gameweek): results, but no saved or scored rebuilt file
    code_checked: bool = True  # False: no full git history here, so a rebuilt file's code version was not checked


def season_name(gameweeks: pd.DataFrame) -> str:
    """This season's name, for example "2026-27": it starts in the year of the GW1 deadline (August)."""
    first = gameweeks["deadline_time"].dropna().min() if len(gameweeks) else pd.NaT
    if pd.isna(first):
        return "this season"
    year = first.year if first.month >= 7 else first.year - 1
    return f"{year}-{str(year + 1)[2:]}"


def _empty() -> pd.DataFrame:
    return pd.DataFrame(columns=ROW_COLUMNS)


def _finish(rows: pd.DataFrame) -> pd.DataFrame:
    """The scored rows with ROW_COLUMNS in order and fixed types."""
    out = rows.reindex(columns=ROW_COLUMNS)
    out["confidence"] = out["confidence"].astype("object").where(out["confidence"].notna(), None)
    out["source"] = out["source"].astype("object").where(out["source"].notna(), None)
    out = out.astype({"record": "string", "variant": "string", "season": "string", "gameweek": "int64",
                      "player_id": "int64", "name": "string", "position": "string", "n_fixtures": "int64",
                      "confidence": "string", "source": "string"})
    num = (PROB_COLUMNS + ["projected"] + PART_COLUMNS + STAT_COLUMNS + ["actual"] + REAL_PART_COLUMNS
           + ["fpl", "season_average", "xpts_p10", "xpts_p90", "expected_share", "data_age_hours"])
    out[num] = out[num].apply(pd.to_numeric, errors="coerce").astype("float64")
    return out.sort_values(["variant", "season", "gameweek", "player_id"]).reset_index(drop=True)


# ---------- live: the saved projections ----------

def saved_files(data_dir: Path = load.DATA_DIR) -> pd.DataFrame:
    """One row per saved projections file (step 3d's Output): variant, gameweek, path, saved_at (from the meta
    file), deadline (step 2) and proven (saved_at is before the deadline)."""
    folder = Path(data_dir) / "projections"
    paths = sorted(folder.glob("*/gw*.csv.gz")) if folder.exists() else []
    cols = ["variant", "gameweek", "path", "saved_at", "deadline", "proven"]
    if not paths:
        return pd.DataFrame(columns=cols)
    deadlines = load.gameweeks(data_dir=data_dir).set_index("gameweek")["deadline_time"]
    out = []
    for path in paths:
        gw = int(path.name[2:4])
        meta_path = path.with_name(f"gw{gw:02d}.meta.json")
        meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
        saved_at = pd.Timestamp(meta["saved_at"]) if meta.get("saved_at") else pd.NaT
        deadline = deadlines.get(gw, pd.NaT)
        proven = bool(pd.notna(saved_at) and pd.notna(deadline) and saved_at < deadline)
        out.append({"variant": path.parent.name, "gameweek": gw, "path": str(path), "saved_at": saved_at,
                    "deadline": deadline, "proven": proven})
    return pd.DataFrame(out, columns=cols)


def read_projections(path) -> pd.DataFrame:
    """One saved file as step 3d's projections table (its contract columns and types)."""
    table = pd.read_csv(path)
    types = {c: t for c, t in engine.COLUMNS["projections"].items() if c in table}
    return table.astype(types)


def git_checker(repo_dir: Path = rebuild.ROOT):
    """deadline -> the live commit (step 3e), from git. None if git has no full history here (cannot check)."""
    if not rebuild.history_checked(repo_dir):
        return None
    return lambda deadline: rebuild.live_commit(deadline, repo_dir)


def rebuilt_files(data_dir: Path = load.DATA_DIR, checker="git") -> pd.DataFrame:
    """One row per rebuilt file (step 3e's Output): variant, gameweek, path, deadline, data_age_hours, and reason
    ("": it meets rule 5; else why it is not scored). checker: deadline -> the live commit; "git" = from this
    checkout's history; None = cannot check (the meta's code version counts)."""
    folder = rebuild.rebuilt_dir(data_dir)
    paths = sorted(folder.glob("*/gw*.csv.gz")) if folder.exists() else []
    cols = ["variant", "gameweek", "path", "deadline", "data_age_hours", "reason"]
    if not paths:
        return pd.DataFrame(columns=cols)
    if checker == "git":
        checker = git_checker()
    deadlines = load.gameweeks(data_dir=data_dir).set_index("gameweek")["deadline_time"]
    out = []
    for path in paths:
        gw = int(path.name[2:4])
        meta_path = path.with_name(f"gw{gw:02d}.meta.json")
        try:
            meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
        except ValueError:
            meta = {}
        deadline = deadlines.get(gw, pd.NaT)
        reason = None if meta else "it has no meta file"
        live = None
        if reason is None and checker is not None and pd.notna(deadline):
            live = checker(deadline)
            reason = None if live else "no commit on main before the deadline"
        reason = reason or rebuild.meets_rule(meta, deadline, live)
        age = meta.get("data_age_hours")
        out.append({"variant": path.parent.name, "gameweek": gw, "path": str(path), "deadline": deadline,
                    "data_age_hours": float(age) if isinstance(age, (int, float)) else np.nan, "reason": reason or ""})
    return pd.DataFrame(out, columns=cols)


def _lists_at(lists: pd.DataFrame, deadline) -> pd.DataFrame:
    """The newest player row per player saved before the deadline; players with no such row take their newest row."""
    lists = lists.dropna(subset=["player_id"]).sort_values("saved_at", kind="stable")
    before = lists[lists["saved_at"] < deadline] if pd.notna(deadline) else lists.iloc[0:0]
    newest = lists.drop_duplicates("player_id", keep="last")
    found = before.drop_duplicates("player_id", keep="last")
    rest = newest[~newest["player_id"].isin(found["player_id"])]
    return pd.concat([found, rest], ignore_index=True).astype({"player_id": "int64"}).set_index("player_id")


def live_rows(data_dir: Path = load.DATA_DIR, variant_list: list | None = None, checker="git",
              pg: pd.DataFrame | None = None) -> tuple[pd.DataFrame, Notes]:
    """The live record's scored rows, and the notes on what was left out.
    variant_list: the active variants (default: config/variants.json), for the missing gameweeks from each start.
    checker: how to find a gameweek's live commit, for rebuilt files (see rebuilt_files).
    pg: the results (step 2's player_gameweeks form); default: step 2's saved results. Step 4.5 passes the saved
    results plus the players of the live gameweek whose every match has finished (src.fpl.record.live)."""
    notes = Notes()
    files = saved_files(data_dir)
    folder = rebuild.rebuilt_dir(data_dir)
    if checker == "git" and folder.exists() and any(folder.glob("*/gw*.csv.gz")):
        checker = git_checker()  # git runs only when a rebuilt file exists
    rebuilt = rebuilt_files(data_dir, checker)
    notes.files, notes.rebuilt_files = len(files), len(rebuilt)
    notes.code_checked = rebuilt.empty or checker is not None
    notes.not_proven = [(r.variant, int(r.gameweek)) for r in files.itertuples() if not r.proven]
    use = [{"variant": r.variant, "gameweek": int(r.gameweek), "path": r.path, "source": SAVED,
            "data_age_hours": np.nan} for r in files.itertuples() if r.proven]
    have_saved = {(r.variant, int(r.gameweek)) for r in files.itertuples()}
    for r in rebuilt.itertuples():
        key = (r.variant, int(r.gameweek))
        if key in have_saved:
            notes.rebuilt_not_used.append((*key, "a saved file exists (a rebuilt file never replaces it)"))
        elif isinstance(r.reason, str) and r.reason:
            notes.rebuilt_not_used.append((*key, r.reason))
        else:
            notes.rebuilt_used.append(key)
            use.append({"variant": r.variant, "gameweek": key[1], "path": r.path, "source": REBUILT,
                        "data_age_hours": r.data_age_hours})
    use = pd.DataFrame(use, columns=["variant", "gameweek", "path", "source", "data_age_hours"])
    pg = load.player_gameweeks(data_dir=data_dir) if pg is None else pg
    done = set(pg["gameweek"].dropna().astype(int))
    have = set(zip(use["variant"], use["gameweek"]))
    for v in active_variants() if variant_list is None else variant_list:
        notes.missing += [(v.name, g) for g in sorted(done) if g >= v.start_gameweek and (v.name, g) not in have]
    notes.waiting = [(r.variant, int(r.gameweek)) for r in use.itertuples() if r.gameweek not in done]
    use = use[use["gameweek"].isin(done)]
    notes.scored = [(r.variant, int(r.gameweek)) for r in use.itertuples()]
    if use.empty:
        return _empty(), notes

    parts = []
    for r in use.itertuples():
        t = read_projections(r.path)
        t = t[(t["target_gameweek"] == r.gameweek) & (t["made_for_gameweek"] == r.gameweek)]
        parts.append(t.assign(source=r.source, data_age_hours=r.data_age_hours))
    proj = pd.concat(parts, ignore_index=True)

    # The real schedule (edge case D2): the gameweek of each match now, and its kickoff.
    fx = load.fixtures(data_dir=data_dir).dropna(subset=["fixture_id"]).astype({"fixture_id": "int64"})
    fx = fx.set_index("fixture_id")
    proj = proj.assign(real_gameweek=proj["fixture_id"].map(fx["gameweek"]),
                       kickoff=proj["fixture_id"].map(fx["kickoff_time"]))
    proj["moved"] = proj["real_gameweek"].isna() | (proj["real_gameweek"] != proj["target_gameweek"])
    proj = proj.sort_values(["variant", "player_id", "target_gameweek", "kickoff", "fixture_id"], kind="stable")
    keys = ["variant", "player_id", "target_gameweek"]
    ranged = [c for c in ("xpts_p10", "xpts_p90", "confidence") if c in proj]  # step 3d.1's files only
    first = proj.drop_duplicates(keys)[keys + PROB_COLUMNS + ranged + SOURCE_COLUMNS]
    sums = proj.groupby(keys, as_index=False).agg(
        projected=("xpts", "sum"), n_projected=("fixture_id", "size"), moved=("moved", "any"),
        **{c: (c, "sum") for c in PART_COLUMNS})
    per = sums.merge(first, on=keys).rename(columns={"target_gameweek": "gameweek"})
    per = per.astype({"player_id": "int64", "gameweek": "int64"})

    stats = pg.dropna(subset=["player_id", "gameweek"]).astype({"player_id": "int64", "gameweek": "int64"})
    stats = stats.drop(columns=[c for c in ("team_id",) if c in stats])
    rows = per.merge(stats, on=["player_id", "gameweek"], how="left", indicator=True)
    notes.no_result = int((rows["_merge"] == "left_only").sum())
    rows = rows[rows["_merge"] == "both"].drop(columns="_merge")
    changed = rows["moved"] | (rows["n_projected"] != rows["n_fixtures"].astype("int64"))
    notes.schedule_changed = int(changed.sum())
    rows = rows[~changed].reset_index(drop=True)

    played = stats[stats["minutes"].fillna(0) > 0]
    for variant, gws in pd.DataFrame(notes.scored, columns=["variant", "gameweek"]).groupby("variant"):
        p = played[played["gameweek"].isin(gws["gameweek"])]
        have = per[per["variant"] == variant]
        hit = p.merge(have[["player_id", "gameweek"]], on=["player_id", "gameweek"], how="left", indicator=True)
        notes.not_projected += int((hit["_merge"] == "left_only").sum())
    if rows.empty:
        return _empty(), notes

    # Name and position: the newest player list before the deadline (the list that the projection used).
    lists = load.players(data_dir=data_dir)
    deadlines = load.gameweeks(data_dir=data_dir).set_index("gameweek")["deadline_time"]
    info = []
    for gw, g in rows.groupby("gameweek"):
        at = _lists_at(lists, deadlines.get(gw, pd.NaT))
        info.append(pd.DataFrame({"name": g["player_id"].map(at["name"]),
                                  "position": g["player_id"].map(at["position"])}, index=g.index))
    rows = rows.join(pd.concat(info))
    rows = rows.dropna(subset=["position"]).reset_index(drop=True)

    # Step 4.2: the range of a single match. A double gameweek's sum has no range (each match has its own).
    for c in ("xpts_p10", "xpts_p90", "confidence"):
        rows[c] = rows[c].where(rows["n_projected"] == 1) if c in rows else np.nan
    rows["expected_share"] = shares.expected(rows)

    real = scoring.actual_parts(rows[SCORING_STATS + ["position"]])
    for c in PART_COLUMNS:
        rows[f"real_{c}"] = real[c].to_numpy()
    rows["actual"] = rows["total_points"].astype(float)
    rows["fpl"] = backtest.fpl_projection(None, rows[["player_id", "gameweek"]], data_dir)["fpl"].to_numpy()
    rows["season_average"] = backtest.season_average(rows, pg).to_numpy()
    rows["record"] = "live"
    rows["season"] = season_name(load.gameweeks(data_dir=data_dir))
    return _finish(rows), notes


def fpl_captains(gameweeks, data_dir: Path = load.DATA_DIR, pg: pd.DataFrame | None = None) -> dict[int, dict]:
    """Step 4.6: FPL's captain in gameweeks with results but no file of ours (the bar's captain total rule).
    gameweek -> {"fpl": real points x 2 of the number 1 of FPL's projection before the deadline}. The pool: every
    player with a result that gameweek (no projection of ours to join), with FPL's number where at least half have
    one (step 4's rule); ties: the lower player ID (step 4's sort). No FPL number saved: NaN (the rule has no data)."""
    from .metrics import MIN_FPL_SHARE  # metrics imports this module
    pg = load.player_gameweeks(data_dir=data_dir) if pg is None else pg
    pg = pg.dropna(subset=["player_id", "gameweek"]).astype({"player_id": "int64", "gameweek": "int64"})
    out = {}
    for g in sorted({int(x) for x in gameweeks}):
        r = pg[pg["gameweek"] == g][["player_id", "gameweek", "total_points"]].reset_index(drop=True)
        if r.empty:
            out[g] = {"fpl": np.nan}
            continue
        r["fpl"] = backtest.fpl_projection(None, r[["player_id", "gameweek"]], data_dir)["fpl"].to_numpy(float)
        has = r["fpl"].notna()
        if has.mean() < MIN_FPL_SHARE:
            out[g] = {"fpl": np.nan}
            continue
        top = r[has].sort_values(["fpl", "player_id"], ascending=[False, True]).iloc[0]
        out[g] = {"fpl": float(top["total_points"]) * 2}
    return out


# ---------- back-test: step 3d's back-test, one set of rows per active variant ----------

def player_info(data_dir: Path = load.DATA_DIR, past_seasons: bool = True) -> dict[str, pd.DataFrame]:
    """season -> name and position per player_id (index). Past seasons from step 2b; this season from step 2."""
    out = {}
    for s in past.saved_seasons(data_dir) if past_seasons else []:
        p = past.players(s, data_dir=data_dir).dropna(subset=["player_id"]).sort_values("gameweek", kind="stable")
        p = p.drop_duplicates("player_id", keep="last").astype({"player_id": "int64"})
        out[s] = p.set_index("player_id")[["name", "position"]]
    now = load.players(data_dir=data_dir).dropna(subset=["player_id"]).sort_values("saved_at", kind="stable")
    if len(now):
        now = now.drop_duplicates("player_id", keep="last").astype({"player_id": "int64"})
        out[season_name(load.gameweeks(data_dir=data_dir))] = now.set_index("player_id")[["name", "position"]]
    return out


def backtest_rows(bt: pd.DataFrame, variant_list, info: dict[str, pd.DataFrame] | None = None,
                  ranges: bool = True) -> pd.DataFrame:
    """The back-test record's scored rows. bt: step 3d's back-test rows (backtest.backtest()), made once.
    variant_list: the variants to project (step 3d's Variant objects). info: player_info() for the names.
    ranges: step 3d.1's range and label for each row (about 40 seconds per variant), with the exact expected share."""
    if bt is None or bt.empty or not variant_list:
        return _empty()
    parts = []
    for v in variant_list:
        r = backtest.add_projection(bt, v.settings)
        if ranges:
            r = backtest.add_ranges(r, v.settings)
            r["expected_share"] = r["inside_share"]
        r = r.assign(record="backtest", variant=v.name, projected=r["xpts"], actual=r["real_points"],
                     season_average=r["baseline"])
        parts.append(r)
    rows = pd.concat(parts, ignore_index=True)
    rows["name"] = pd.NA
    for season, g in rows.groupby("season"):
        names = (info or {}).get(str(season))
        if names is not None:
            rows.loc[g.index, "name"] = g["player_id"].astype("int64").map(names["name"]).to_numpy()
    return _finish(rows)


def active_variants(variants_file: Path | None = None) -> list:
    """The active variants in config/variants.json, main first."""
    return variants.active(variants_file)


def main_variant(variants_file: Path | None = None) -> str:
    """The name of the active main variant."""
    return [v for v in variants.active(variants_file) if v.role == "main"][0].name


def stats_by_season(data_dir: Path = load.DATA_DIR) -> dict[str, pd.DataFrame]:
    """season -> every player-gameweek of the season so far (step 2b, and step 2 for this season)."""
    out = {s: past.player_gameweeks(s, data_dir=data_dir) for s in past.saved_seasons(data_dir)}
    pg = load.player_gameweeks(data_dir=data_dir)
    if len(pg):
        out[season_name(load.gameweeks(data_dir=data_dir))] = pg
    return out
