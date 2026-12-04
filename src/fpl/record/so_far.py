"""Step 11a: expected so far. The step file is docs/steps/step-11a-forecast-data.md; the design is docs/design.md
("Data the screens need" and decision 10).

For every player this season: the points the model expected and the points he scored, gameweek by gameweek, and
their sums. The screens (steps 11c to 11g) show "vs model" = scored so far - expected so far.

Sources by gameweek (main only, config/variants.json):
- Before main's first live gameweek (its start_gameweek, `live_from`): step 3d's back-test of this season, with
  step 3d.1's ranges (step 4's back-test rows). source = "back-test". The back-test is partly in-sample (risk R4):
  every screen labels it.
- From live_from: step 4's live rows: the file saved before the deadline, else a rebuilt file by rule 5 (step 3e).
  source = "saved" or "rebuilt".
Same gameweeks on both sides: a player-gameweek counts only when it has a projection and a result (step 4's rows hold
both). A gameweek with results and no counted row at all (no saved or rebuilt file) is left out on both sides and
listed in summary.left_out (edge case F40).
A player's left_out: his gameweeks with a result that counts for points (he played, or FPL gave him points other than
0) and no counted row. Only those change "scored so far", so with left_out = 0 his scored sum is FPL's total_points
(the step 4 check compares the two: a second source, risk R7). A 0-minute, 0-point gameweek with no projection
changes neither side.
A double gameweek: the sum of his matches; no range (step 3d.1 has none for a sum). The back-test has single-match
gameweeks only (step 3d), so a double before live_from has no back-test row: it is left out for the players who
played in it.
A player who moved clubs in the league: one player, one row per gameweek; FPL's player ID does not change within a
season (F41). A new player: only his gameweeks with rows; `gameweeks` says how many (F42).

The back-test's ranges are step 3d.1's simulation of the rows of one run, so another run (the check reuses the full
back-test record) can give a p10 or p90 1 point apart. The means, the sums and the counts do not change.
Time: the back-test of this season only, up to the gameweek before live_from (about 30 seconds on the build machine).
Nothing is saved: tracking scores, it does not save (spheres rule 4). The app makes it in the background (app/sources.py).
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load

from . import rows as _rows

BACKTEST, SAVED, REBUILT = "back-test", _rows.SAVED, _rows.REBUILT
SOURCES = (BACKTEST, SAVED, REBUILT)
STARTER_MINUTES = 600  # "regular starters": 600 or more minutes this season (in the counted gameweeks)

WEEK_COLUMNS = {"player_id": "int64", "code": "Int64", "gameweek": "int64", "expected": "float64",
                "scored": "float64", "xpts_p10": "float64", "xpts_p90": "float64", "minutes": "float64",
                "source": "string", "matches": "int64"}
PLAYER_COLUMNS = {"player_id": "int64", "code": "Int64", "gameweeks": "int64", "expected": "float64",
                  "scored": "float64", "vs_model": "float64", "minutes": "float64", "backtest_gameweeks": "int64",
                  "left_out": "int64"}
SUMMARY_COLUMNS = ["first_gameweek", "last_gameweek", "live_from", "left_out", "starters_gap", "starters"]
TABLES = ("weeks", "players", "summary")


def _main(variants_file: Path | None):
    return [v for v in _rows.active_variants(variants_file) if v.role == "main"][0]


def _codes(data_dir: Path) -> pd.Series:
    """player_id -> FPL's player code (step 2's players table: the newest list that has one)."""
    p = load.players(data_dir=data_dir).dropna(subset=["player_id", "player_code"])
    if p.empty:
        return pd.Series(dtype="Int64")
    p = p.sort_values("saved_at", kind="stable").drop_duplicates("player_id", keep="last")
    return pd.Series(p["player_code"].astype("Int64").to_numpy(), index=p["player_id"].astype("int64").to_numpy())


def backtest_part(data_dir: Path, main, live_from: int, season: str, bt: pd.DataFrame | None = None,
                  scored: pd.DataFrame | None = None) -> pd.DataFrame:
    """Step 4's back-test rows of main for this season's gameweeks before live_from.
    scored: step 4's back-test rows if already made (record.backtest_record().rows); else made here from bt (step 3d's
    back-test rows of this season, backtest.backtest_season), else from this season's back-test up to live_from - 1."""
    if scored is None:
        if bt is None:
            from src.fpl.model.points import backtest
            bt = backtest.backtest_season(None, data_dir, last_gameweek=live_from - 1)
        if len(bt):
            bt = bt[(bt["season"].astype(str) == season) & (bt["gameweek"].astype(int) < live_from)]
        scored = _rows.backtest_rows(bt.reset_index(drop=True) if len(bt) else bt, [main], None, ranges=True)
    if scored.empty:
        return scored
    keep = ((scored["record"] == "backtest") & (scored["variant"] == main.name) & (scored["season"] == season)
            & (scored["gameweek"] < live_from))
    return scored[keep].assign(source=BACKTEST)


def live_part(data_dir: Path, main, live_from: int, checker="git", pg: pd.DataFrame | None = None,
              live: tuple | None = None) -> pd.DataFrame:
    """Step 4's live rows of main from live_from (source "saved" or "rebuilt").
    live: (rows, notes) of rows.live_rows, if already made."""
    rows, _ = _rows.live_rows(data_dir, [main], checker, pg) if live is None else live
    if rows.empty:
        return rows
    return rows[(rows["variant"] == main.name) & (rows["gameweek"] >= live_from)]


def _weeks(both: pd.DataFrame, codes: pd.Series) -> pd.DataFrame:
    if both.empty:
        return pd.DataFrame({c: pd.Series(dtype=t) for c, t in WEEK_COLUMNS.items()})
    single = both["n_fixtures"].astype("int64") == 1
    pid = both["player_id"].astype("int64")
    out = pd.DataFrame({
        "player_id": pid, "code": pid.map(codes), "gameweek": both["gameweek"].astype("int64"),
        "expected": both["projected"].astype(float), "scored": both["actual"].astype(float),
        "xpts_p10": both["xpts_p10"].astype(float).where(single), "xpts_p90": both["xpts_p90"].astype(float).where(single),
        "minutes": both["minutes"].astype(float), "source": both["source"].astype("object"),
        "matches": both["n_fixtures"].astype("int64")})
    out = out.astype(WEEK_COLUMNS).sort_values(["player_id", "gameweek"]).reset_index(drop=True)
    twice = out.duplicated(["player_id", "gameweek"])
    if twice.any():
        raise ValueError(f"Expected so far: {int(twice.sum())} player-gameweeks have two rows.")
    return out


def left_out_rows(pg: pd.DataFrame, weeks: pd.DataFrame) -> pd.DataFrame:
    """The player-gameweeks with a result that counts for points (minutes above 0, or points other than 0) and no
    counted row: player_id, gameweek, scored (his FPL points that gameweek)."""
    res = pg.dropna(subset=["player_id", "gameweek"])
    res = res[(res["minutes"].fillna(0) > 0) | (res["total_points"].fillna(0) != 0)]
    res = pd.DataFrame({"player_id": res["player_id"].astype("int64"), "gameweek": res["gameweek"].astype("int64"),
                        "scored": res["total_points"].astype(float)})
    have = pd.MultiIndex.from_frame(weeks[["player_id", "gameweek"]])
    keys = pd.MultiIndex.from_frame(res[["player_id", "gameweek"]])
    return res[~keys.isin(have)].reset_index(drop=True)


def _players(weeks: pd.DataFrame, lost: pd.DataFrame, codes: pd.Series) -> pd.DataFrame:
    w = weeks.assign(from_backtest=(weeks["source"] == BACKTEST).astype("int64"))
    t = w.groupby("player_id").agg(gameweeks=("gameweek", "size"), expected=("expected", "sum"),
                                   scored=("scored", "sum"), minutes=("minutes", "sum"),
                                   backtest_gameweeks=("from_backtest", "sum"))
    ids = sorted(set(t.index.astype(int)) | set(lost["player_id"].astype(int)))
    t = t.reindex(ids)
    t[["gameweeks", "backtest_gameweeks"]] = t[["gameweeks", "backtest_gameweeks"]].fillna(0)
    t[["expected", "scored", "minutes"]] = t[["expected", "scored", "minutes"]].fillna(0.0)
    t["left_out"] = lost.groupby("player_id").size().reindex(ids).fillna(0).to_numpy()
    t["vs_model"] = t["scored"] - t["expected"]
    t = t.rename_axis("player_id").reset_index()
    t["code"] = t["player_id"].map(codes)
    return t.reindex(columns=list(PLAYER_COLUMNS)).astype(PLAYER_COLUMNS).reset_index(drop=True)


def _summary(done: list[int], counted: set[int], live_from: int, players: pd.DataFrame) -> pd.DataFrame:
    starters = players[players["minutes"] >= STARTER_MINUTES]
    return pd.DataFrame([{
        "first_gameweek": min(done) if done else None, "last_gameweek": max(done) if done else None,
        "live_from": live_from, "left_out": [g for g in done if g not in counted],
        "starters_gap": float(starters["vs_model"].mean()) if len(starters) else np.nan,
        "starters": int(len(starters))}], columns=SUMMARY_COLUMNS)


def tables(data_dir: Path = load.DATA_DIR, variants_file: Path | None = None, bt: pd.DataFrame | None = None,
           backtest_rows: pd.DataFrame | None = None, live: tuple | None = None, checker="git") -> dict:
    """The three tables of expected so far (the step file's contract): weeks, players and summary.
    bt: step 3d's back-test rows of this season (backtest.backtest_season), if already made. backtest_rows: step 4's
    back-test rows (record.backtest_record().rows), if already made. live: (rows, notes) of step 4's live rows, if
    already made. checker: how step 4 finds a rebuilt file's live commit (rows.rebuilt_files)."""
    data_dir = Path(data_dir)
    main = _main(variants_file)
    live_from = int(main.start_gameweek)
    pg = load.player_gameweeks(data_dir=data_dir)
    season = _rows.season_name(load.gameweeks(data_dir=data_dir))
    done = sorted(set(pg["gameweek"].dropna().astype(int)))
    parts = []
    if any(g < live_from for g in done):
        parts.append(backtest_part(data_dir, main, live_from, season, bt, backtest_rows))
    if any(g >= live_from for g in done):
        parts.append(live_part(data_dir, main, live_from, checker, pg, live))
    parts = [p for p in parts if len(p)]
    both = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    codes = _codes(data_dir)
    weeks = _weeks(both, codes)
    lost = left_out_rows(pg, weeks)
    players = _players(weeks, lost, codes)
    return {"weeks": weeks, "players": players,
            "summary": _summary(done, set(weeks["gameweek"].astype(int)), live_from, players)}


# ---------- the check's second source: FPL's total_points (risk R7) ----------

def fpl_totals(data_dir: Path, last_gameweek: int) -> tuple[pd.Series | None, str]:
    """FPL's total_points per player after last_gameweek, and where it comes from: the deadline copy of the next
    gameweek (step 1), saved before any match of that gameweek. None: no such copy (the line says so)."""
    snaps = load.deadline_snapshots(data_dir=data_dir)
    snap = snaps[snaps["gameweek"] == last_gameweek + 1] if len(snaps) else snaps
    if snap.empty:
        return None, f"no deadline copy of GW{last_gameweek + 1}"
    path = Path(snap["path"].iloc[0]) / "bootstrap.json.gz"
    if not path.exists():
        return None, f"the GW{last_gameweek + 1} deadline copy has no player list"
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        els = json.load(fh).get("elements") or []
    pairs = [(int(e["id"]), float(e["total_points"])) for e in els
             if e.get("id") is not None and e.get("total_points") is not None]
    totals = pd.Series(dict(pairs), dtype="float64")
    return totals, f"the GW{last_gameweek + 1} deadline copy, saved {snap['saved_at'].iloc[0]:%d %b %H:%M} UTC"


def differences(players: pd.DataFrame, totals: pd.Series) -> pd.DataFrame:
    """Players with no gameweek left out whose scored sum differs from FPL's total_points; and players FPL gives
    points other than 0 who have no row at all. Columns: player_id, scored, total_points."""
    own = players[players["left_out"] == 0].set_index("player_id")["scored"]
    both = own[own.index.isin(totals.index)]
    diff = both[(both - totals.reindex(both.index)).abs() > 1e-9]
    out = [(int(p), float(s), float(totals[p])) for p, s in diff.items()]
    missing = totals[(totals != 0) & ~totals.index.isin(players["player_id"])]
    out += [(int(p), 0.0, float(t)) for p, t in missing.items()]
    return pd.DataFrame(out, columns=["player_id", "scored", "total_points"]).sort_values("player_id",
                                                                                        ignore_index=True)
