"""Two tiny fake past seasons in the source's file format, served by a fake web server.

build(tmp_path) runs the real save job (fetch.run) against the fake server, so the tests read
exactly what the job writes.

Club lists (FPL club code: name):
- 2021-22: 101 Alpha, 102 Bravo, 103 Charlie, 105 Echo             (club list only)
- 2022-23: 1=101 Alpha, 2=102 Bravo, 3=103 Charlie, 4=104 Delta     Delta promoted, Charlie relegated
- 2023-24: 1=101 Alpha, 2=102 Bravo Town, 3=104 Delta, 4=106 Foxtrot  Foxtrot promoted and relegated
- 2024-25: 101 Alpha, 102 Bravo Town, 104 Delta, 107 Golf            (club list only)
Bravo is renamed "Bravo Town" in 2023-24. Its club name is "Bravo Town" in both seasons.

2022-23 (like the real 2022-23):
- GW1: f1 club 1 v 2 (2-1), f2 club 3 v 4 (0-0). xG, xA, xGC and starts are 0 for everyone (not saved yet).
- GW2: no matches (like GW7 in 2022-23).
- GW3: f3 2 v 1 (1-1), f4 4 v 3 (1-0), f5 1 v 3 (2-0). Clubs 1 and 3 play twice.
- Player 20's f3 row appears twice (an exact copy, like 2025-26). Player 99 is an assistant manager ("AM").
- No defensive stats (cbit, recoveries, tackles, defensive_contribution).
2023-24: GW1 f1 1 v 2 (1-0), f2 3 v 4 (2-2); GW2 f3 2 v 3 (1-0), f4 4 v 1 (0-1); GW3 f5 1 v 3 (0-0).
Player codes stay the same across seasons. Player IDs change: code 5010 is player 10, then player 15.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path

from src.fpl.past import fetch

COMMIT = "0123456789abcdef0123456789abcdef01234567"
SEASONS = ("2022-23", "2023-24")
CLUB_LISTS = ("2021-22", "2024-25")
SAVED_AT = "2026-11-29T09:00:00+00:00"

CLUBS = {  # season -> [(team_id, code, name)]
    "2021-22": [(1, 101, "Alpha"), (2, 102, "Bravo"), (3, 103, "Charlie"), (4, 105, "Echo")],
    "2022-23": [(1, 101, "Alpha"), (2, 102, "Bravo"), (3, 103, "Charlie"), (4, 104, "Delta")],
    "2023-24": [(1, 101, "Alpha"), (2, 102, "Bravo Town"), (3, 104, "Delta"), (4, 106, "Foxtrot")],
    "2024-25": [(1, 101, "Alpha"), (2, 102, "Bravo Town"), (3, 104, "Delta"), (4, 107, "Golf")],
}

FIXTURES = {  # season -> [(id, gw, kickoff, home, away, home goals, away goals)]
    "2022-23": [
        (1, 1, "2022-08-05T19:00:00Z", 1, 2, 2, 1),
        (2, 1, "2022-08-06T14:00:00Z", 3, 4, 0, 0),
        (3, 3, "2022-08-20T14:00:00Z", 2, 1, 1, 1),
        (4, 3, "2022-08-20T16:30:00Z", 4, 3, 1, 0),
        (5, 3, "2022-08-23T19:00:00Z", 1, 3, 2, 0),
    ],
    "2023-24": [
        (1, 1, "2023-08-11T19:00:00Z", 1, 2, 1, 0),
        (2, 1, "2023-08-12T14:00:00Z", 3, 4, 2, 2),
        (3, 2, "2023-08-19T14:00:00Z", 2, 3, 1, 0),
        (4, 2, "2023-08-19T16:30:00Z", 4, 1, 0, 1),
        (5, 3, "2023-08-26T14:00:00Z", 1, 3, 0, 0),
    ],
}

PLAYERS = {  # season -> [(id, code, name, position, team_id)]
    "2022-23": [(10, 5010, "Striker", "FWD", 1), (11, 5011, "Keeper", "GK", 1), (20, 5020, "Mid", "MID", 2),
                (30, 5030, "Back", "DEF", 3), (40, 5040, "Nine", "FWD", 4), (99, 5099, "Boss", "AM", 4)],
    "2023-24": [(15, 5010, "Striker", "FWD", 1), (21, 5020, "Mid", "MID", 2), (41, 5040, "Nine", "FWD", 3),
                (60, 5060, "New", "FWD", 4)],
}

# season -> [(player id, fixture id, stats)]. Every player has a row for each match of his club.
ROWS = {
    "2022-23": [
        (10, 1, {"minutes": 90, "goals_scored": 2, "total_points": 10}),
        (11, 1, {}),
        (20, 1, {"minutes": 90, "goals_scored": 1, "total_points": 7}),
        (30, 2, {"minutes": 90, "clean_sheets": 1, "total_points": 6}),
        (40, 2, {"minutes": 60, "total_points": 2}),
        (99, 2, {"total_points": 3}),
        (10, 3, {"minutes": 90, "starts": 1, "goals_scored": 1, "expected_goals": 0.5, "expected_assists": 0.1}),
        (11, 3, {}),
        (20, 3, {"minutes": 90, "starts": 1, "goals_scored": 1, "expected_goals": 0.4}),
        (20, 3, {"minutes": 90, "starts": 1, "goals_scored": 1, "expected_goals": 0.4}),  # an exact copy
        (30, 4, {"minutes": 90, "starts": 1, "expected_goals_conceded": 1.1}),
        (40, 4, {"minutes": 90, "starts": 1, "goals_scored": 1, "expected_goals": 0.7}),
        (10, 5, {"minutes": 90, "starts": 1, "goals_scored": 1, "expected_goals": 0.3}),
        (11, 5, {}),
        (30, 5, {"minutes": 60, "starts": 1, "own_goals": 1}),
    ],
    "2023-24": [
        (15, 1, {"minutes": 90, "starts": 1, "goals_scored": 1, "expected_goals": 0.6}),
        (21, 1, {"minutes": 90, "starts": 1, "tackles": 3, "recoveries": 5}),
        (41, 2, {"minutes": 90, "starts": 1, "goals_scored": 2, "expected_goals": 1.4,
                 "clearances_blocks_interceptions": 2, "defensive_contribution": 2}),
        (60, 2, {"minutes": 90, "starts": 1, "goals_scored": 2, "expected_goals": 0.9}),
        (21, 3, {"minutes": 90, "starts": 1, "goals_scored": 1, "expected_goals": 0.3}),
        (41, 3, {"minutes": 90, "starts": 1}),
        (15, 4, {"minutes": 90, "starts": 1, "goals_scored": 1, "expected_goals": 0.2}),
        (60, 4, {"minutes": 90, "starts": 1}),
        (15, 5, {"minutes": 90, "starts": 1}),
        (41, 5, {"minutes": 90, "starts": 1}),
    ],
}

MERGED_COLUMNS = [
    "name", "position", "team", "xP", "assists", "bonus", "bps", "clean_sheets", "creativity", "element",
    "expected_assists", "expected_goal_involvements", "expected_goals", "expected_goals_conceded", "fixture",
    "goals_conceded", "goals_scored", "ict_index", "influence", "kickoff_time", "minutes", "opponent_team",
    "own_goals", "penalties_missed", "penalties_saved", "red_cards", "round", "saves", "selected", "starts",
    "team_a_score", "team_h_score", "threat", "total_points", "transfers_balance", "transfers_in",
    "transfers_out", "value", "was_home", "yellow_cards",
]
DEFENSIVE = ["clearances_blocks_interceptions", "defensive_contribution", "recoveries", "tackles"]


def _csv(fieldnames: list[str], rows: list[dict]) -> bytes:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def teams_csv(season: str) -> bytes:
    return _csv(["code", "draw", "form", "id", "name", "short_name", "strength"],
                [{"code": c, "draw": 0, "form": "", "id": i, "name": n, "short_name": n[:3].upper(), "strength": 3}
                 for i, c, n in CLUBS[season]])


def fixtures_csv(season: str) -> bytes:
    rows = [{"code": 9000 + f, "event": gw, "finished": "True", "id": f, "kickoff_time": ko, "minutes": 90,
             "team_a": a, "team_a_score": ag, "team_h": h, "team_h_score": hg,
             "stats": "[{'identifier': 'goals_scored', 'a': [], 'h': []}]"}  # a field with commas, as in the source
            for f, gw, ko, h, a, hg, ag in FIXTURES[season]]
    return _csv(list(rows[0]), rows)


def players_raw_csv(season: str) -> bytes:
    etype = {"GK": 1, "DEF": 2, "MID": 3, "FWD": 4, "AM": 5}
    return _csv(["code", "id", "web_name", "element_type", "team", "news"],
                [{"code": c, "id": i, "web_name": n, "element_type": etype[pos], "team": t, "news": "Knock, 75%"}
                 for i, c, n, pos, t in PLAYERS[season]])


def merged_csv(season: str, rows=None) -> bytes:
    fixtures = {f[0]: f for f in FIXTURES[season]}
    names = {i: n for i, _, n in CLUBS[season]}
    players = {p[0]: p for p in PLAYERS[season]}
    out = []
    for pid, fid, stats in rows if rows is not None else ROWS[season]:
        _, gw, ko, h, a, hg, ag = fixtures[fid]
        _, _, name, pos, team = players[pid]
        home = team == h
        row = {c: 0 for c in MERGED_COLUMNS}
        row.update({"name": name, "position": pos, "team": names[team], "element": pid, "fixture": fid,
                    "kickoff_time": ko, "opponent_team": a if home else h, "round": gw, "GW": gw,
                    "team_h_score": hg, "team_a_score": ag, "was_home": str(home), "value": 50})
        if season != "2022-23":
            row.update({c: 0 for c in DEFENSIVE})
        row.update(stats)
        out.append(row)
    columns = MERGED_COLUMNS + (DEFENSIVE if season != "2022-23" else []) + ["GW"]
    return _csv(columns, out)


def files(rows: dict | None = None) -> dict[str, bytes]:
    """Every file the fake server serves: URL -> bytes. rows replaces the player rows of a season."""
    rows = rows or {}
    out = {}

    def url(season, path):
        return fetch.RAW_URL.format(commit=COMMIT, season=season, path=path)

    for season in CLUB_LISTS:
        out[url(season, "teams.csv")] = teams_csv(season)
    for season in SEASONS:
        out[url(season, "gws/merged_gw.csv")] = merged_csv(season, rows.get(season))
        out[url(season, "fixtures.csv")] = fixtures_csv(season)
        out[url(season, "teams.csv")] = teams_csv(season)
        out[url(season, "players_raw.csv")] = players_raw_csv(season)
    return out


class Response:
    def __init__(self, status_code: int, content: bytes = b""):
        self.status_code, self.content = status_code, content

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests
            raise requests.HTTPError(f"{self.status_code}")


class FakeServer:
    """A fake requests.get. It counts the calls."""

    def __init__(self, served: dict[str, bytes]):
        self.served, self.calls = served, []

    def __call__(self, url, headers=None, timeout=None):
        self.calls.append(url)
        return Response(200, self.served[url]) if url in self.served else Response(404)


def save(data_dir: Path, server: FakeServer, **kwargs) -> list[str]:
    from datetime import datetime
    return fetch.run(past_dir=data_dir / "past", commit=COMMIT, get=server, seasons=SEASONS, club_lists=CLUB_LISTS,
                     saved_at=datetime.fromisoformat(SAVED_AT), **kwargs)


def build(data_dir: Path, rows: dict | None = None) -> Path:
    """Save the fake seasons with the real job. Returns data_dir."""
    save(data_dir, FakeServer(files(rows)))
    return data_dir
