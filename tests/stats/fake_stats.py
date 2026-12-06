"""A small hand-made world for step 4.4, saved as this season (step 1's files) or as a past season (step 2b's files).
No real data, no team ID.

Clubs 1 to 4 ("Club 1" ...). Gameweek deadlines on Fridays at 17:30 UTC, matches the next day at 14:00 UTC.
- GW1: f1 1 v 2, f2 3 v 4.   GW2: f3 1 v 3, f4 2 v 4.   GW3: f5 1 v 4, f6 2 v 3.
- GW4: f7 2 v 1 (Saturday), f8 3 v 4, f9 1 v 2 (Tuesday): clubs 1 and 2 play twice (a double gameweek).
- GW5: f10 1 v 3, f11 2 v 4.   GW6: f12 1 v 4, f13 2 v 3.   GW7: f14 1 v 2, not played (its deadline copy is saved).
Players: per club c a keeper c1, defenders c2 and c3, midfielders c4 and c5, a forward c6 (ids 11 to 46).
Player 99, a midfielder, plays for club 2 in GW1 and GW2 and for club 3 from GW3 (the lists say so from 27 Aug).
Player 44 gets a red card in GW2 at 55 minutes. Player 15 plays 0 minutes in GW3 and GW5.
The stats come from a fixed random draw per player and match. total_points uses FPL's rules, written here by hand
(not the code under test), so the check's scoring line has a real second source.
"""

from __future__ import annotations

import csv
import gzip
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd

THIS = "2026-27"
PAST = "2025-26"
START = {THIS: "2026-08-14T17:30:00Z", PAST: "2025-08-15T17:30:00Z"}
CLUBS = (1, 2, 3, 4)
FIXTURES = [  # id, gameweek, days after the GW deadline, home, away
    (1, 1, 0, 1, 2), (2, 1, 0, 3, 4), (3, 2, 0, 1, 3), (4, 2, 0, 2, 4), (5, 3, 0, 1, 4), (6, 3, 0, 2, 3),
    (7, 4, 0, 2, 1), (8, 4, 0, 3, 4), (9, 4, 3, 1, 2), (10, 5, 0, 1, 3), (11, 5, 0, 2, 4), (12, 6, 0, 1, 4),
    (13, 6, 0, 2, 3), (14, 7, 0, 1, 2),
]
PLAYED_GWS = (1, 2, 3, 4, 5, 6)
TYPE = {1: "GK", 2: "DEF", 3: "DEF", 4: "MID", 5: "MID", 6: "FWD"}
ELEMENT_TYPE = {"GK": 1, "DEF": 2, "MID": 3, "FWD": 4}
MOVER = 99
SCORING = {  # FPL's game_config.scoring (2025/26 rules), as a deadline copy holds it
    "long_play": 2, "short_play": 1, "goals_conceded": {"DEF": -1, "FWD": 0, "GKP": -1, "MID": 0}, "saves": 1,
    "goals_scored": {"DEF": 6, "FWD": 4, "GKP": 10, "MID": 5}, "assists": 3,
    "clean_sheets": {"DEF": 4, "FWD": 0, "GKP": 4, "MID": 1}, "penalties_saved": 5, "penalties_missed": -2,
    "yellow_cards": -1, "red_cards": -3, "own_goals": -2, "bonus": 1, "bps": 0, "threat": 0, "creativity": 0,
    "special_multiplier": 1, "defensive_contribution": {"DEF": 2, "FWD": 2, "GKP": 0, "MID": 2},
}


def deadline(gw: int, season: str = THIS) -> pd.Timestamp:
    return pd.Timestamp(START[season]) + pd.Timedelta(days=7 * (gw - 1))


def kickoff(fid: int, season: str = THIS) -> pd.Timestamp:
    _, gw, days, _, _ = FIXTURES[fid - 1]
    return deadline(gw, season) + pd.Timedelta(hours=20, minutes=30) + pd.Timedelta(days=days)


def players() -> dict[int, str]:
    out = {c * 10 + i: TYPE[i] for c in CLUBS for i in TYPE}
    out[MOVER] = "MID"
    return out


def club_of(pid: int, gw: int) -> int:
    if pid == MOVER:
        return 2 if gw <= 2 else 3
    return pid // 10


def fpl_points(pos: str, s: dict) -> int:
    """FPL's points for one match, by FPL's rules (written here by hand)."""
    m = s["minutes"]
    pts = 2 if m >= 60 else (1 if m > 0 else 0)
    pts += s["goals_scored"] * {"GK": 10, "DEF": 6, "MID": 5, "FWD": 4}[pos] + 3 * s["assists"]
    pts += s["clean_sheets"] * {"GK": 4, "DEF": 4, "MID": 1, "FWD": 0}[pos]
    pts -= (s["goals_conceded"] // 2) * (1 if pos in ("GK", "DEF") else 0)
    pts += s["saves"] // 3 - s["yellow_cards"] - 3 * s["red_cards"] + s["bonus"]
    threshold = {"GK": None, "DEF": 10, "MID": 12, "FWD": 12}[pos]
    pts += 2 if threshold is not None and s["defensive_contribution"] >= threshold else 0
    return int(pts)


def _match_draws() -> dict[tuple[int, int], dict]:
    """(player, fixture) -> the stats of one match, for every played fixture of his club."""
    draws = {}
    for fid, gw, _, home, away in FIXTURES:
        if gw not in PLAYED_GWS:
            continue
        for pid, pos in players().items():
            if club_of(pid, gw) not in (home, away):
                continue
            rng = np.random.default_rng(pid * 1000 + fid)
            starter = pos in ("GK", "DEF") or rng.random() < 0.75
            minutes = int(rng.choice([90, 90, 75, 55])) if starter else int(rng.choice([0, 20, 30]))
            if pid == 44 and gw == 2:
                minutes, starter = 55, True
            if pid == 15 and gw in (3, 5):
                minutes, starter = 0, False
            share = {"GK": 0.0, "DEF": 0.05, "MID": 0.15, "FWD": 0.3}[pos] * minutes / 90
            xg, xa = round(float(rng.gamma(2, share / 2 + 1e-9)), 2), round(float(rng.gamma(2, share / 3 + 1e-9)), 2)
            goals = int(rng.poisson(xg)) if minutes else 0
            assists = int(rng.poisson(xa * 1.3)) if minutes else 0
            cbi, tck, rec = (int(rng.integers(0, 9)), int(rng.integers(0, 4)), int(rng.integers(0, 8))) if minutes \
                else (0, 0, 0)
            dc = cbi + tck + (rec if pos in ("MID", "FWD") else 0) if pos != "GK" else cbi + tck
            draws[(pid, fid)] = {
                "minutes": minutes, "starts": int(starter and minutes > 0), "goals_scored": goals, "assists": assists,
                "own_goals": 0, "expected_goals": xg, "expected_assists": xa, "clearances_blocks_interceptions": cbi,
                "tackles": tck, "recoveries": rec, "defensive_contribution": dc,
                "saves": int(rng.integers(0, 7)) if pos == "GK" and minutes else 0, "penalties_saved": 0,
                "penalties_missed": 0, "yellow_cards": int(minutes > 0 and rng.random() < 0.1),
                "red_cards": int(pid == 44 and gw == 2), "bonus": int(min(3, goals + assists)),
                "bps": int(minutes / 3 + 10 * goals), "threat": round(float(rng.gamma(2, 8)) * (pos != "GK") * (minutes > 0), 1),
                "creativity": round(float(rng.gamma(2, 6)) * (minutes > 0), 1),
            }
    # Team goals, then goals conceded, clean sheets and xG conceded from the opponents.
    for fid, gw, _, home, away in FIXTURES:
        if gw not in PLAYED_GWS:
            continue
        side = {c: [(p, s) for (p, f), s in draws.items() if f == fid and club_of(p, gw) == c] for c in (home, away)}
        goals = {c: sum(s["goals_scored"] for _, s in side[c]) for c in side}
        xg = {c: sum(s["expected_goals"] for _, s in side[c]) for c in side}
        for c, other in ((home, away), (away, home)):
            for _, s in side[c]:
                on = s["minutes"] / 90
                s["goals_conceded"] = goals[other] if s["minutes"] >= 60 else 0
                s["clean_sheets"] = int(s["minutes"] >= 60 and goals[other] == 0)
                s["expected_goals_conceded"] = round(xg[other] * on, 2)
    return draws


DRAWS = _match_draws()


def team_goals(fid: int) -> tuple[int, int]:
    _, gw, _, home, away = FIXTURES[fid - 1]
    g = {c: sum(s["goals_scored"] for (p, f), s in DRAWS.items() if f == fid and club_of(p, gw) == c)
         for c in (home, away)}
    return g[home], g[away]


def gz(path: Path, payload, saved_at: str | None = None, text: str | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    mtime = None if saved_at is None else pd.Timestamp(saved_at).timestamp()
    with gzip.GzipFile(filename=str(path), mode="wb", mtime=mtime) as raw:
        raw.write((text if text is not None else json.dumps(payload)).encode("utf-8"))


def _csv(rows: list[dict], columns: list[str]) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=columns, extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


# ---------- this season: step 1's files ----------

def _fixtures_file(season: str = THIS) -> list[dict]:
    out = []
    for fid, gw, _, home, away in FIXTURES:
        done = gw in PLAYED_GWS
        hg, ag = team_goals(fid) if done else (None, None)
        bps = {"identifier": "bps", "h": [], "a": []}
        for (p, f), s in DRAWS.items():
            if f == fid and s["minutes"] > 0:
                bps["h" if club_of(p, gw) == home else "a"].append({"element": p, "value": s["bps"]})
        out.append({"id": fid, "event": gw, "kickoff_time": kickoff(fid, season).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "team_h": home, "team_a": away, "team_h_score": hg, "team_a_score": ag, "finished": done,
                    "stats": [bps] if done else []})
    return out


def _season_file() -> dict:
    return {"teams": [{"id": c, "name": f"Club {c}", "short_name": f"C{c}"} for c in CLUBS],
            "events": [{"id": gw, "deadline_time": deadline(gw).strftime("%Y-%m-%dT%H:%M:%SZ"), "finished": gw <= 6}
                       for gw in range(1, 8)],
            "element_types": [], "game_settings": {}}


def _element(pid: int, gw: int) -> dict | None:
    """One player in a results file (stats summed over the gameweek's matches), or None with no match."""
    matches = [(f, DRAWS[(pid, f)]) for f, g, _, _, _ in FIXTURES if g == gw and (pid, f) in DRAWS]
    if not matches:
        return None
    pos = players()[pid]
    keys = matches[0][1].keys()
    total = {k: sum(s[k] for _, s in matches) for k in keys}
    stats = {k: (f"{v:.2f}" if k.startswith("expected") else (f"{v:.1f}" if k in ("threat", "creativity") else v))
             for k, v in total.items()}
    stats["total_points"] = sum(fpl_points(pos, s) for _, s in matches)
    return {"id": pid, "stats": stats,
            "explain": [{"fixture": f, "stats": [{"identifier": "minutes", "points": 0, "value": s["minutes"],
                                                  "points_modification": 0}]} for f, s in matches],
            "modified": False}


def _list_rows(when_gw: int) -> list[dict]:
    """A player list as FPL gives it, with each player's club at that gameweek."""
    return [{"id": pid, "code": 5000 + pid, "web_name": f"P{pid}", "team": club_of(pid, when_gw),
             "element_type": ELEMENT_TYPE[pos], "now_cost": 50, "status": "a", "selected_by_percent": "1.0",
             "ep_next": "1.0"} for pid, pos in players().items()]


LIST_COLUMNS = ["id", "code", "web_name", "team", "element_type", "now_cost", "status", "selected_by_percent",
                "ep_next"]


def build_this(data_dir: Path, gameweeks=PLAYED_GWS, copy: bool = True, scoring: dict | None = None) -> Path:
    """This season in step 1's file format. gameweeks: the results files to write. copy: GW7's deadline copy."""
    saved = "2026-08-14T05:00:00Z"
    gz(data_dir / "daily" / "2026-08-14-season.json.gz", _season_file(), saved)
    gz(data_dir / "daily" / "2026-08-14-fixtures.json.gz", _fixtures_file(), saved)
    gz(data_dir / "daily" / "2026-08-14.csv.gz", None, saved, text=_csv(_list_rows(1), LIST_COLUMNS))
    gz(data_dir / "daily" / "2026-08-27.csv.gz", None, "2026-08-27T05:00:00Z", text=_csv(_list_rows(3), LIST_COLUMNS))
    for gw in gameweeks:
        els = [e for e in (_element(pid, gw) for pid in players()) if e is not None]
        gz(data_dir / "gameweeks" / f"gw{gw:02d}.json.gz", {"elements": els})
    if copy:
        snap = data_dir / "deadlines" / "gw07"
        boot = _season_file()
        boot["elements"] = _list_rows(7)
        boot["game_config"] = {"scoring": scoring if scoring is not None else SCORING}
        gz(snap / "bootstrap.json.gz", boot)
        gz(snap / "fixtures.json.gz", _fixtures_file())
        (snap / "meta.json").write_text(json.dumps({
            "gameweek": 7, "deadline_time": deadline(7).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "saved_at": (deadline(7) - pd.Timedelta(hours=2)).isoformat()}))
    return data_dir


# ---------- a past season: step 2b's files ----------

MERGED_COLUMNS = ["name", "position", "team", "element", "fixture", "round", "was_home", "kickoff_time", "value",
                  "selected", "minutes", "starts", "goals_scored", "assists", "own_goals", "expected_goals",
                  "expected_assists", "expected_goals_conceded", "clean_sheets", "goals_conceded",
                  "clearances_blocks_interceptions", "recoveries", "tackles", "defensive_contribution", "saves",
                  "penalties_saved", "penalties_missed", "yellow_cards", "red_cards", "bonus", "bps", "total_points",
                  "threat", "creativity", "team_h_score", "team_a_score"]
NO_DEFENCE = ("clearances_blocks_interceptions", "recoveries", "tackles", "defensive_contribution")


def build_past(data_dir: Path, season: str = PAST, upto: int | None = None, defence: bool = True) -> Path:
    """A past season in step 2b's saved form (data/past/<season>/ with meta.json). upto: rows of later gameweeks are
    left out, except gameweek upto + 1, which keeps only the player list (its match stats blank), as FPL's list is
    known at the deadline. defence=False: no CBIT, recoveries or tackles (like 2022/23 to 2024/25)."""
    folder = data_dir / "past" / season
    rows = []
    for (pid, fid), s in sorted(DRAWS.items(), key=lambda x: (x[0][1], x[0][0])):
        _, gw, _, home, away = FIXTURES[fid - 1]
        if upto is not None and gw > upto + 1:
            continue
        pos = players()[pid]
        hg, ag = team_goals(fid)
        row = {"name": f"Player {pid}", "position": pos, "team": f"Club {club_of(pid, gw)}", "element": pid,
               "fixture": fid, "round": gw, "was_home": str(club_of(pid, gw) == home),
               "kickoff_time": kickoff(fid, season).strftime("%Y-%m-%dT%H:%M:%SZ"), "value": 50, "selected": 1000,
               **s, "total_points": fpl_points(pos, s), "team_h_score": hg, "team_a_score": ag}
        if upto is not None and gw == upto + 1:
            row = {k: (v if k in ("name", "position", "team", "element", "fixture", "round", "was_home",
                                  "kickoff_time", "value", "selected") else "") for k, v in row.items()}
        rows.append(row)
    columns = [c for c in MERGED_COLUMNS if defence or c not in NO_DEFENCE]
    gz(folder / "merged_gw.csv.gz", None, text=_csv(rows, columns))
    fx = [{"id": fid, "event": gw, "kickoff_time": kickoff(fid, season).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "team_h": home, "team_a": away, "team_h_score": team_goals(fid)[0] if gw in PLAYED_GWS else "",
           "team_a_score": team_goals(fid)[1] if gw in PLAYED_GWS else "", "finished": str(gw in PLAYED_GWS)}
          for fid, gw, _, home, away in FIXTURES]
    gz(folder / "fixtures.csv.gz", None, text=_csv(fx, list(fx[0])))
    gz(folder / "teams.csv.gz", None, text=_csv([{"id": c, "code": 100 + c, "name": f"Club {c}", "short_name": f"C{c}"}
                                                 for c in CLUBS], ["id", "code", "name", "short_name"]))
    gz(folder / "players_raw.csv.gz", None, text=_csv([{"id": p, "code": 5000 + p} for p in players()], ["id", "code"]))
    files = {n: {"url": "hand-made", "bytes": 0, "sha256": "0"} for n in
             ("merged_gw.csv.gz", "fixtures.csv.gz", "teams.csv.gz", "players_raw.csv.gz")}
    (folder / "meta.json").write_text(json.dumps({"season": season, "kind": "season", "source": "hand-made",
                                                  "commit": "0" * 40, "saved_at": "2026-11-29T09:00:00+00:00",
                                                  "files": files}))
    return data_dir


def build(data_dir: Path, **this) -> Path:
    """This season and one past season (2025-26) in one data folder."""
    build_this(data_dir, **this)
    build_past(data_dir)
    return data_dir


# ---------- hand-made rows, for the rule tests ----------

def source_of(rows: list[dict], season: str = THIS, data_dir: Path | None = None):
    """A step 4.4 read (source.Source) of hand-made rows. Each dict gives the fields it needs; the rest are defaults:
    one match, club "A" (his current club too), opponent "B", position MID, every stat 0, kickoff from the gameweek."""
    from src.fpl.stats import source
    full = []
    for r in rows:
        gw = r.get("gameweek", 1)
        base = {"season": season, "player_id": 1, "player_code": None, "gameweek": gw, "n_fixtures": 1,
                "team_id": None, "club": "A", "position": "MID", "fixture_id": gw, "opponent_id": None,
                "opponent": "B", "home": True, "team_goals": 0, "opponent_goals": 0,
                "kickoff_time": deadline(gw) + pd.Timedelta(days=1),
                **{c: 0.0 for c in source.STATS}, **{c: 0.0 for c in source.RAW}, "defensive_actions": None}
        base.update(r)
        if "current_club" not in r:
            base["current_club"] = base["club"]
        full.append(base)
    df = pd.DataFrame(full)
    out = pd.DataFrame(index=df.index)
    for col, dtype in source.ROW_COLUMNS.items():
        values = df[col].astype("object").where(df[col].notna(), None)
        if dtype.startswith("datetime64"):
            out[col] = pd.to_datetime(values, utc=True).astype(dtype)
        elif dtype in ("Int64", "int64", "float64"):
            out[col] = pd.to_numeric(values).astype(dtype)
        else:
            out[col] = values.astype(dtype)
    return source.Source(season=season, as_of=None, rows=out, this_season=True,
                         data_dir=data_dir if data_dir is not None else Path("."), notes={})
