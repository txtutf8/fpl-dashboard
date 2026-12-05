"""A tiny hand-made season for step 11.1a (season points by part), in step 1's file format. No real data, no team ID.

Clubs 1 to 4. Gameweek deadlines on Fridays, matches the next day.
- GW1: f1 club 1 v 2 (2-0), f2 club 3 v 4.
- GW2: f3 club 1 v 3 (0-4), f4 club 2 v 4, f5 club 1 v 2 (on Tuesday). Clubs 1 and 2 play twice: a double gameweek.
- GW3: f6 club 1 v 2 (0-0). Clubs 3 and 4 do not play: a blank gameweek.
- GW4: not played yet. Its deadline copy (saved 2 hours before the deadline) holds FPL's season totals.
Players: 11 club 1 forward, 12 club 1 keeper, 21 club 2 defender, 31 club 3 midfielder, 41 club 4 midfielder (never
plays), 51 a new signing at club 4 (in the deadline copy only: no results row).
Every one of FPL's 13 items shows at least once. With unknown=True, player 31 gets 2 points in GW2 from an item the
map does not know ("new_rule").
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import pandas as pd

DEADLINES = {1: "2026-08-14T17:30:00Z", 2: "2026-08-21T17:30:00Z", 3: "2026-08-28T17:30:00Z",
             4: "2026-09-04T17:30:00Z"}
FIXTURES = [  # id, gameweek, kickoff, home, away, home goals, away goals, finished
    (1, 1, "2026-08-15T14:00:00Z", 1, 2, 2, 0, True),
    (2, 1, "2026-08-15T16:30:00Z", 3, 4, 0, 0, True),
    (3, 2, "2026-08-22T14:00:00Z", 1, 3, 0, 4, True),
    (4, 2, "2026-08-22T16:30:00Z", 2, 4, 1, 1, True),
    (5, 2, "2026-08-25T19:00:00Z", 1, 2, 2, 0, True),
    (6, 3, "2026-08-29T14:00:00Z", 1, 2, 0, 0, True),
    (7, 4, "2026-09-05T14:00:00Z", 3, 4, None, None, False),
]
CLUBS = {11: 1, 12: 1, 21: 2, 31: 3, 41: 4, 51: 4}
TYPES = {11: 4, 12: 1, 21: 2, 31: 3, 41: 3, 51: 3}

# gameweek -> player -> [(fixture, [(identifier, points, value), ...]), ...]; [] = no match (a blank)
ITEMS = {
    1: {
        11: [(1, [("minutes", 2, 90), ("goals_scored", 4, 1), ("assists", 3, 1), ("bonus", 3, 3),
                  ("yellow_cards", -1, 1)])],
        12: [(1, [("minutes", 2, 90), ("clean_sheets", 4, 1), ("saves", 2, 6), ("penalties_saved", 5, 1),
                  ("bonus", 1, 1)])],
        21: [(1, [("minutes", 2, 90), ("goals_conceded", -1, 2), ("defensive_contribution", 2, 10),
                  ("own_goals", -2, 1)])],
        31: [(2, [("minutes", 1, 30), ("penalties_missed", -2, 1), ("red_cards", -3, 1)])],
        41: [(2, [("minutes", 0, 0)])],
    },
    2: {
        11: [(3, [("minutes", 2, 90)]), (5, [("minutes", 2, 60), ("goals_scored", 8, 2)])],
        12: [(3, [("minutes", 2, 90), ("goals_conceded", -2, 4), ("saves", 1, 3)]), (5, [("minutes", 0, 0)])],
        21: [(4, [("minutes", 0, 0)]), (5, [("minutes", 0, 0)])],
        31: [(3, [("minutes", 2, 90), ("clean_sheets", 1, 1)])],
        41: [(4, [("minutes", 0, 0)])],
    },
    3: {
        11: [(6, [("minutes", 2, 90)])],
        12: [(6, [("minutes", 2, 90), ("clean_sheets", 4, 1)])],
        21: [(6, [("minutes", 2, 90), ("clean_sheets", 4, 1)])],
        31: [],
        41: [],
    },
}
UNKNOWN = (2, 31, "new_rule", 2)  # gameweek, player, identifier, points


def deadline(gw: int) -> pd.Timestamp:
    return pd.Timestamp(DEADLINES[gw])


def gz(path: Path, payload, saved_at: str | None = None) -> None:
    """A gzip JSON file. saved_at goes into the gzip header (the loader reads a daily file's save time there)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    mtime = None if saved_at is None else pd.Timestamp(saved_at).timestamp()
    with gzip.GzipFile(filename=str(path), mode="wb", mtime=mtime) as raw:
        raw.write(json.dumps(payload).encode("utf-8"))


def items(unknown: bool) -> dict:
    out = {gw: {pid: [(f, list(s)) for f, s in matches] for pid, matches in players.items()}
           for gw, players in ITEMS.items()}
    if unknown:
        gw, pid, name, points = UNKNOWN
        out[gw][pid][0][1].append((name, points, 1))
    return out


def minutes(matches) -> int:
    return sum(v for _, stats in matches for name, _, v in stats if name == "minutes")


def points(matches) -> int:
    return sum(p for _, stats in matches for _, p, _ in stats)


def element(pid: int, matches, total: int | None = "sum") -> dict:
    """One player in a results file. total: FPL's total_points ("sum": the items' sum; None: FPL gives none)."""
    stats = {"minutes": minutes(matches), "starts": int(minutes(matches) > 0)}
    if total is not None:
        stats["total_points"] = points(matches) if total == "sum" else total
    return {"id": pid, "stats": stats,
            "explain": [{"fixture": f, "stats": [{"identifier": n, "points": p, "value": v, "points_modification": 0}
                                                 for n, p, v in s]} for f, s in matches],
            "modified": False}


def season_totals(unknown: bool) -> dict[int, int]:
    t = items(unknown)
    return {pid: sum(points(t[gw].get(pid, [])) for gw in t) for pid in CLUBS}


def season_file() -> dict:
    return {"teams": [{"id": c, "name": f"Club {c}", "short_name": f"C{c}"} for c in (1, 2, 3, 4)],
            "events": [{"id": gw, "deadline_time": d, "finished": gw < 4} for gw, d in DEADLINES.items()],
            "element_types": [], "game_settings": {}}


def fixtures_file() -> list[dict]:
    return [{"id": fid, "event": gw, "kickoff_time": ko, "team_h": h, "team_a": a, "team_h_score": hg,
             "team_a_score": ag, "finished": done, "stats": []} for fid, gw, ko, h, a, hg, ag, done in FIXTURES]


def build(data_dir: Path, unknown: bool = False, gameweeks=(1, 2, 3), copy: bool = True,
          totals: dict | None = None, overrides: dict | None = None) -> Path:
    """Write the hand-made season to data_dir. Returns data_dir.
    gameweeks: the results files to write. copy: write GW4's deadline copy. totals: player -> FPL's season total in
    that copy (default: the items' sums). overrides: (gameweek, player) -> element (a hand-made player row)."""
    gz(data_dir / "daily" / "2026-08-30-season.json.gz", season_file(), "2026-08-30T05:00:00Z")
    gz(data_dir / "daily" / "2026-08-30-fixtures.json.gz", fixtures_file(), "2026-08-30T05:00:00Z")
    t = items(unknown)
    for gw in gameweeks:
        els = [element(pid, matches) for pid, matches in t[gw].items()]
        for (g, pid), el in (overrides or {}).items():
            if g == gw:
                els = [e for e in els if e["id"] != pid] + [el]
        gz(data_dir / "gameweeks" / f"gw{gw:02d}.json.gz", {"elements": els})
    if copy:
        sums = {**season_totals(unknown), **(totals or {})}
        snap = data_dir / "deadlines" / "gw04"
        boot = season_file()
        boot["elements"] = [{"id": pid, "code": 9000 + pid, "team": CLUBS[pid], "element_type": TYPES[pid],
                             "now_cost": 50, "status": "a", "total_points": sums[pid]} for pid in CLUBS]
        gz(snap / "bootstrap.json.gz", boot)
        gz(snap / "fixtures.json.gz", fixtures_file())
        (snap / "meta.json").write_text(json.dumps({
            "gameweek": 4, "deadline_time": DEADLINES[4],
            "saved_at": (deadline(4) - pd.Timedelta(hours=2)).isoformat()}))
    return data_dir
