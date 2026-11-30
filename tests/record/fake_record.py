"""A small fake world for the step 4 tests: step 2's tables, step 3d's saved projection files and a step 3d
back-test frame. No test reads the real data/ folder.

4 clubs with 6 players each: player_id = club x 10 + role (1 GK, 2 DEF, 3 DEF, 4 MID, 5 MID, 6 FWD).
Gameweeks 1 to 4, one week apart; the GW1 deadline is START (season 2026-27). Each match kicks off a day after
its deadline. GW4: club 1 plays twice (a double gameweek), club 2 does not play (a blank).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl.load.loader import COLUMNS as LOAD_COLUMNS
from src.fpl.model.points import engine, scoring

START = pd.Timestamp("2026-08-14 17:30", tz="UTC")
CLUBS = [1, 2, 3, 4]
ROLES = {1: "GK", 2: "DEF", 3: "DEF", 4: "MID", 5: "MID", 6: "FWD"}
FIXTURES = {  # fixture_id: (gameweek, home, away)
    101: (1, 1, 2), 102: (1, 3, 4), 201: (2, 2, 3), 202: (2, 4, 1),
    301: (3, 1, 3), 302: (3, 2, 4), 401: (4, 1, 4), 402: (4, 3, 1),
}
PLAYERS = [c * 10 + r for c in CLUBS for r in ROLES]


def deadline(gw: int) -> pd.Timestamp:
    return START + pd.Timedelta(days=7 * (gw - 1))


def club(pid: int) -> int:
    return pid // 10


def position(pid: int) -> str:
    return ROLES[pid % 10]


def _typed(table: str, rows) -> pd.DataFrame:
    cols = LOAD_COLUMNS[table]
    df = pd.DataFrame(rows).reindex(columns=list(cols))
    for c, t in cols.items():
        if t == "Int64":
            df[c] = pd.to_numeric(df[c].astype("object"), errors="coerce").astype("Int64")
        elif t == "float64":
            df[c] = pd.to_numeric(df[c].astype("object"), errors="coerce").astype("float64")
        elif t.startswith("datetime64[ns, UTC]"):
            df[c] = pd.to_datetime(df[c], utc=True).astype(t)
        elif t == "datetime64[ns]":
            df[c] = pd.to_datetime(df[c]).astype(t)
        elif t == "boolean":
            df[c] = df[c].astype("boolean")
        else:
            df[c] = df[c].astype("object").where(df[c].notna(), None).astype(t)
    return df


def gameweeks() -> pd.DataFrame:
    return _typed("gameweeks", [{"gameweek": g, "deadline_time": deadline(g), "finished": True} for g in range(1, 5)])


def fixtures(moved: dict | None = None) -> pd.DataFrame:
    """Step 2's fixtures now. moved: fixture_id -> its new gameweek (None = postponed, no new date)."""
    rows = []
    for fid, (gw, h, a) in FIXTURES.items():
        new = (moved or {}).get(fid, gw)
        rows.append({"fixture_id": fid, "gameweek": new, "home_team_id": h, "away_team_id": a,
                     "kickoff_time": deadline(new or gw) + pd.Timedelta(days=1), "home_goals": 1, "away_goals": 0,
                     "finished": True})
    return _typed("fixtures", rows)


def teams() -> pd.DataFrame:
    return _typed("teams", [{"team_id": c, "name": f"Club {c}", "short_name": f"C{c}"} for c in CLUBS])


def player_list(saved_at: pd.Timestamp, ep_next=2.0, players=PLAYERS) -> pd.DataFrame:
    rows = [{"date": saved_at.tz_convert(None).normalize(), "player_id": p, "player_code": 1000 + p,
             "name": f"P{p}", "team_id": club(p), "position": position(p), "price": 5.0, "status": "a",
             "chance_next": None, "news": "", "selected_pct": 1.0,
             "ep_next": ep_next(p) if callable(ep_next) else ep_next, "saved_at": saved_at, "source": "daily"}
            for p in players]
    return _typed("players", rows)


def club_matches(gw: int, c: int) -> list[int]:
    return [fid for fid, (g, h, a) in FIXTURES.items() if g == gw and c in (h, a)]


def chances(pid: int) -> tuple[float, float, float, float]:
    """(0, 1-59, 60-89, 90) by role; player 15 is a rotation player (most likely 0 minutes)."""
    if pid % 10 == 5:
        return (0.50, 0.25, 0.15, 0.10)
    return {1: (0.05, 0.01, 0.04, 0.90), 2: (0.10, 0.05, 0.20, 0.65), 3: (0.15, 0.10, 0.25, 0.50),
            4: (0.05, 0.10, 0.45, 0.40), 6: (0.05, 0.15, 0.55, 0.25)}[pid % 10]


def xpts(pid: int, gw: int) -> float:
    """A projection that differs per player and gameweek: 0.5 to about 7 points."""
    return round(0.5 + (pid % 10) * 0.8 + club(pid) * 0.1 + gw * 0.05, 4)


SHARES = {"pts_appearance": 0.4, "pts_goals": 0.2, "pts_assists": 0.1, "pts_clean_sheet": 0.15, "pts_saves": 0.0,
          "pts_defensive": 0.05, "pts_bonus": 0.1, "pts_deductions": 0.0}


def label(pid: int) -> tuple[str, str]:
    """Step 3d.1's confidence label: club 4's forward is a new player (low), every rotation player (role 5) is medium."""
    if pid == 46:
        return "low", "new player"
    if pid % 10 == 5:
        return "medium", "rotation"
    return "high", ""


def projections(variant: str, gw: int, players=PLAYERS, scale: float = 1.0, schedule: dict | None = None,
                ranges: bool = True) -> pd.DataFrame:
    """Step 3d's projections table for one deadline (made_for_gameweek = gw): rows for GW gw and GW gw + 1.
    scale: multiplies every projection (a second variant). schedule: fixture_id -> gameweek at the deadline.
    ranges: step 3d.1's range and label columns (False: a file saved before step 3d.1)."""
    rows = []
    for g in (gw, gw + 1):
        for pid in players:
            for fid, (fgw, h, a) in FIXTURES.items():
                fgw = (schedule or {}).get(fid, fgw)
                if fgw != g or club(pid) not in (h, a):
                    continue
                p = chances(pid)
                x = xpts(pid, g) * scale
                row = {"variant": variant, "player_id": pid, "made_for_gameweek": gw, "target_gameweek": g,
                       "fixture_id": fid, "opponent_team_id": a if club(pid) == h else h, "home": int(club(pid) == h),
                       "p_0": p[0], "p_1_59": p[1], "p_60_89": p[2], "p_90": p[3],
                       **{c: x * s for c, s in SHARES.items()}}
                row["xpts"] = sum(row[c] for c in engine.PART_COLUMNS)
                for b in engine.BUCKET_POINT_COLUMNS:
                    row[b] = row["xpts"] / (1 - p[0])
                row.update({"xpts_sd": 0.8 * x, "xpts_p10": 0.0 if p[0] > 0.04 else 1.0, "xpts_p50": float(round(x)),
                            "xpts_p90": float(np.ceil(2.5 * x)), "p_6plus": min(0.5, x / 14)})
                row["confidence"], row["confidence_reason"] = label(pid)
                rows.append(row)
    cols = list(engine.COLUMNS["projections"])
    if not ranges:
        cols = [c for c in cols if c not in engine.RANGE_COLUMNS + engine.LABEL_COLUMNS]
    return pd.DataFrame(rows).reindex(columns=cols)


def write_file(data_dir: Path, table: pd.DataFrame, variant: str, gw: int, saved_at: pd.Timestamp | None = None,
               meta: bool = True) -> Path:
    """Save one projections file as step 3d's job does (csv.gz and meta.json)."""
    folder = Path(data_dir) / "projections" / variant
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"gw{gw:02d}.csv.gz"
    table.to_csv(path, index=False, compression="gzip")
    if meta:
        saved_at = saved_at if saved_at is not None else deadline(gw) - pd.Timedelta(hours=2)
        (folder / f"gw{gw:02d}.meta.json").write_text(json.dumps({
            "variant": variant, "gameweek": gw, "saved_at": saved_at.isoformat().replace("+00:00", "Z"),
            "deadline_time": deadline(gw).isoformat().replace("+00:00", "Z"), "rows": len(table)}))
    return path


def match_stats(pid: int, gw: int, fid: int, rng: np.random.Generator) -> dict:
    """One player's stats in one match: minutes by his chances, and goals, assists, xG, xA, clean sheet."""
    p = np.array(chances(pid))
    bucket = rng.choice(4, p=p / p.sum())
    minutes = [0, 30, 75, 90][bucket]
    xg = round(float(rng.uniform(0, 0.6)) if minutes and pid % 10 in (4, 6) else 0.0, 2)
    xa = round(float(rng.uniform(0, 0.4)) if minutes else 0.0, 2)
    goals = int(rng.poisson(xg)) if minutes else 0
    assists = int(rng.poisson(xa)) if minutes else 0
    conceded = int(rng.integers(0, 3)) if minutes else 0
    return {"minutes": minutes, "starts": int(minutes >= 60), "goals": goals, "assists": assists, "own_goals": 0,
            "xg": xg, "xa": xa, "xgc": 1.0, "clean_sheets": int(minutes >= 60 and conceded == 0),
            "goals_conceded": conceded, "cbit": 0, "recoveries": 0, "tackles": 0, "defensive_contribution": 0,
            "saves": int(rng.integers(0, 5)) if minutes and pid % 10 == 1 else 0, "penalties_saved": 0,
            "penalties_missed": 0, "yellow_cards": int(rng.random() < 0.1) if minutes else 0, "red_cards": 0,
            "bonus": int(rng.integers(0, 4)) if minutes and rng.random() < 0.2 else 0, "bps": 0}


def player_gameweeks(gws=(1, 2, 3, 4), seed: int = 4, overrides: dict | None = None, players=PLAYERS,
                     moved: dict | None = None) -> pd.DataFrame:
    """Step 2's player_gameweeks: one row per player per gameweek (summed stats in a double gameweek).
    total_points: FPL's rules on each match (scoring.actual_parts), summed. overrides: (pid, gw) -> stats.
    moved: fixture_id -> its real gameweek (the real schedule)."""
    rng = np.random.default_rng(seed)
    rows = []
    for gw in gws:
        for pid in players:
            fids = [f for f, (g, h, a) in FIXTURES.items()
                    if (moved or {}).get(f, g) == gw and club(pid) in (h, a)]
            matches = [match_stats(pid, gw, f, rng) for f in fids]
            if (pid, gw) in (overrides or {}):
                matches = [{**(matches[0] if matches else match_stats(pid, gw, 0, rng)), **overrides[(pid, gw)]}]
            if matches:
                df = pd.DataFrame(matches).assign(position=position(pid))
                pts = scoring.actual_parts(df)["points"].sum()
                stats = df.drop(columns="position").sum().to_dict()
            else:
                stats, pts = {k: 0 for k in match_stats(pid, gw, 0, rng)}, 0
            rows.append({"player_id": pid, "gameweek": gw, "team_id": club(pid), "n_fixtures": len(fids),
                         **stats, "total_points": int(pts)})
    return _typed("player_gameweeks", rows)


def install(monkeypatch, pg: pd.DataFrame | None = None, lists: pd.DataFrame | None = None, moved: dict | None = None):
    """Put the fake tables in place of step 2's functions (whatever as_of and data_dir they get)."""
    from src.fpl import load
    pg = player_gameweeks(moved=moved) if pg is None else pg
    if lists is None:
        lists = pd.concat([player_list(deadline(g) - pd.Timedelta(hours=5), ep_next=lambda p, g=g: xpts(p, g) * 1.2)
                           for g in range(1, 5)], ignore_index=True)
    monkeypatch.setattr(load, "gameweeks", lambda as_of=None, data_dir=None: gameweeks())
    monkeypatch.setattr(load, "fixtures", lambda as_of=None, data_dir=None: fixtures(moved))
    monkeypatch.setattr(load, "teams", lambda as_of=None, data_dir=None: teams())
    monkeypatch.setattr(load, "players", lambda as_of=None, data_dir=None: lists.copy())
    monkeypatch.setattr(load, "player_gameweeks", lambda as_of=None, data_dir=None: pg.copy())
    return pg


def variants_file(tmp_path, names=("main",)) -> Path:
    """A variants file with these active variants (the first is main); the others change one setting."""
    items = []
    for i, name in enumerate(names):
        settings = engine.Settings().to_dict()
        if i:
            settings["assists_per_goal"] = 0.80
        items.append({"name": name, "role": "main" if i == 0 else "challenger", "start_gameweek": 1,
                      "description": f"variant {name}", "active": True, "settings": settings})
    path = Path(tmp_path) / "variants.json"
    path.write_text(json.dumps({"variants": items}))
    return path


def backtest_frame(season: str = "2026-27", pg: pd.DataFrame | None = None) -> pd.DataFrame:
    """A step 3d back-test frame (backtest.backtest()'s columns that the engine and step 4 use), single-match
    gameweeks: the inputs of the engine, the real stats and points, fpl and baseline."""
    from src.fpl.model.points import backtest
    pg = player_gameweeks() if pg is None else pg
    pg = pg[pg["n_fixtures"] == 1].astype({"player_id": "int64", "gameweek": "int64"})
    rows = []
    for r in pg.itertuples():
        p = chances(r.player_id)
        fid = club_matches(r.gameweek, club(r.player_id))[0]
        _, h, a = FIXTURES[fid]
        rows.append({"season": season, "gameweek": r.gameweek, "player_id": r.player_id, "position": position(r.player_id),
                     "fixture_id": fid, "team_id": club(r.player_id), "opponent_team_id": a if club(r.player_id) == h else h,
                     "history_matches": 0 if r.player_id == 46 else 20, "absence_len": 0, "match_back": np.nan,
                     "minutes_sample": 300.0 if r.player_id % 10 == 5 else 1500.0,
                     "p_0": p[0], "p_1_59": p[1], "p_60_89": p[2], "p_90": p[3], "minutes_1_59": 30.0,
                     "minutes_60_89": 75.0, "goals_pred": 1.4, "conceded_pred": 1.2, "xg_share": 0.04 * (r.player_id % 10),
                     "xa_share": 0.03 * (r.player_id % 10), "finishing_factor": 1.0, "dc_prob_90": 0.1,
                     "dc_prob_60_89": 0.05, "bonus_90": 0.3, "saves_90": 3.0 if r.player_id % 10 == 1 else 0.0,
                     "cards_90": 0.1})
    bt = pd.DataFrame(rows)
    stats = pg.drop(columns=["team_id"]).reset_index(drop=True)
    bt = bt.merge(stats, on=["player_id", "gameweek"])
    real = scoring.actual_parts(bt)
    bt["real_points"] = bt["total_points"].astype(float)
    for c in engine.PART_COLUMNS:
        bt[f"real_{c}"] = real[c].to_numpy()
    bt["fpl"] = [xpts(p, g) * 1.2 for p, g in zip(bt["player_id"], bt["gameweek"])]
    bt["fpl_same_gw"] = np.nan
    bt["baseline"] = backtest.season_average(bt, pg)
    return bt
