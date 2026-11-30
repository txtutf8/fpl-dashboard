"""A tiny fake season in step 1's file format, for the loader tests.

Clubs 1-4. Three gameweeks. GW2 is a double gameweek for clubs 1 and 3.
- GW1 (deadline 1 Aug): f1 club 1 v 2 (2-1), f2 club 3 v 4 (0-0).
- GW2 (deadline 8 Aug): f3 club 2 v 1 (1-1), f4 club 4 v 3 (1-0), f5 club 1 v 3 (0-2, on 10 Aug).
- GW3 (deadline 15 Aug): not played.
Daily files (players, season, fixtures): saved 5 Aug 05:00 and 12 Aug 05:00 UTC.
The 5 Aug files say "Old Name" for club 1 and give fixture 7 an older kickoff time.
The 5 Aug players file has no player codes (as before step 2.1). The 12 Aug file and the snapshot have them.
The 5 Aug players file has no set-piece orders (as before step 1.6). The 12 Aug file and the snapshot have them.
Club 4 changes its penalty taker between them: Nine (40) on 12 Aug, Mover (12) in the snapshot.
A GW3 deadline snapshot: saved 15 Aug 08:00 UTC.
Players:
- 10: club 1 forward. GW1 2 goals. GW2 1 goal and 1 own goal, plays both matches.
- 11: club 1 goalkeeper. Never plays.
- 12: did not play GW1. The player lists show him only at club 4 (a "summer transfer").
- 20: club 2 midfielder. GW1 1 goal, GW2 1 goal.
- 30: club 3 defender. GW2 1 goal.
- 40: club 4 forward. GW2 1 goal.
"""

from __future__ import annotations

import csv
import gzip
import io
import json
from datetime import datetime
from pathlib import Path

DAILY_FIELDS = [
    "id", "web_name", "team", "element_type", "now_cost", "status",
    "chance_of_playing_this_round", "chance_of_playing_next_round",
    "news", "news_added", "selected_by_percent", "form", "ep_this", "ep_next",
]

PLAYERS = [  # id, name, team, element_type, now_cost
    (10, "Striker", 1, 4, 105),
    (11, "Keeper", 1, 1, 45),
    (12, "Mover", 4, 3, 55),
    (20, "Mid", 2, 3, 80),
    (30, "Back", 3, 2, 50),
    (40, "Nine", 4, 4, 70),
]

FIXTURES = [  # id, gw, kickoff, home, away, home goals, away goals, finished, players (home, away)
    (1, 1, "2026-08-01T12:00:00Z", 1, 2, 2, 1, True, ([10], [20])),
    (2, 1, "2026-08-01T15:00:00Z", 3, 4, 0, 0, True, ([30], [40])),
    (3, 2, "2026-08-08T12:00:00Z", 2, 1, 1, 1, True, ([20], [10])),
    (4, 2, "2026-08-08T15:00:00Z", 4, 3, 1, 0, True, ([40], [30])),
    (5, 2, "2026-08-10T19:00:00Z", 1, 3, 0, 2, True, ([10], [30])),
    (6, 3, "2026-08-15T12:00:00Z", 1, 4, None, None, False, ([], [])),
    (7, 3, "2026-08-15T15:00:00Z", 2, 3, None, None, False, ([], [])),
]

def code(pid: int) -> int:
    """FPL's stable player code of a fake player. Not equal to the ID, so a mix-up shows."""
    return 5000 + pid


SET_PIECES = ["penalties_order", "corners_and_indirect_freekicks_order", "direct_freekicks_order"]


def orders(pid: int, snapshot: bool = False) -> dict:
    """FPL's set-piece orders of a fake player (None = no order). Club 4's penalty taker changes in the snapshot."""
    pens = {10: 1, 20: 1, 30: 1, 40: 1, 12: 2}
    if snapshot:
        pens.update({12: 1, 40: 2})
    corners = {20: 1, 12: 1, 30: 2}
    direct = {20: 1, 12: 1}
    return dict(zip(SET_PIECES, (pens.get(pid), corners.get(pid), direct.get(pid))))


DEADLINES = {1: "2026-08-01T10:00:00Z", 2: "2026-08-08T10:00:00Z", 3: "2026-08-15T10:00:00Z"}


def _epoch(saved_at: str | None) -> float | None:
    return None if saved_at is None else datetime.fromisoformat(saved_at.replace("Z", "+00:00")).timestamp()


def write_gz(path: Path, text: str, saved_at: str | None = None) -> None:
    """Write a gzip file. saved_at sets the save time in the gzip header (None: now; "0": no time)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    mtime = 0 if saved_at == "0" else _epoch(saved_at)
    with gzip.GzipFile(filename=str(path), mode="wb", mtime=mtime) as raw:
        raw.write(text.encode("utf-8"))


def gz(path: Path, payload, saved_at: str | None = None) -> None:
    write_gz(path, json.dumps(payload), saved_at)


def season(club_1_name: str = "Club One") -> dict:
    names = {1: club_1_name, 2: "Club Two", 3: "Club Three", 4: "Club Four"}
    return {
        "teams": [{"id": i, "name": n, "short_name": n[:3].upper() + str(i)} for i, n in names.items()],
        "events": [{"id": gw, "deadline_time": d, "finished": gw < 3} for gw, d in DEADLINES.items()],
        "element_types": [], "game_settings": {},
    }


OLD_F7_KICKOFF = "2026-08-16T14:00:00Z"  # in the 5 Aug fixtures file only; moved to 15 Aug later


def fixtures_json(old: bool = False) -> list[dict]:
    """All fixtures. old=True gives the 5 Aug version, where fixture 7 still has its first kickoff time."""
    out = []
    for fid, gw, ko, h, a, hg, ag, done, (hp, ap) in FIXTURES:
        if old and fid == 7:
            ko = OLD_F7_KICKOFF
        out.append({
            "id": fid, "event": gw, "kickoff_time": ko, "team_h": h, "team_a": a,
            "team_h_score": hg, "team_a_score": ag, "finished": done,
            "stats": [{"identifier": "bps", "h": [{"element": p, "value": 10} for p in hp],
                       "a": [{"element": p, "value": 10} for p in ap]}],
        })
    return out


def daily_csv(path: Path, chance_for_11: str = "", saved_at: str | None = None, codes: bool = True,
              set_pieces: bool = True) -> None:
    """A daily players file. codes=False gives a file from before step 2.1: no code column.
    set_pieces=False gives a file from before step 1.6: no set-piece order columns."""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=DAILY_FIELDS + (["code"] if codes else []) + (SET_PIECES if set_pieces else []))
    writer.writeheader()
    for pid, name, team, etype, cost in PLAYERS:
        writer.writerow({
            **({"code": code(pid)} if codes else {}),
            **(orders(pid) if set_pieces else {}),  # csv writes None as an empty cell, as the collector does
            "id": pid, "web_name": name, "team": team, "element_type": etype, "now_cost": cost,
            "status": "a", "chance_of_playing_this_round": "",
            "chance_of_playing_next_round": chance_for_11 if pid == 11 else "",
            "news": "", "news_added": "", "selected_by_percent": "12.5", "form": "1.0",
            "ep_this": "2.0", "ep_next": "3.5",
        })
    write_gz(path, buf.getvalue(), saved_at)


def snapshot_elements() -> list[dict]:
    """Players as in a deadline snapshot. Keeper 11 has a knock. Empty news is "" (as FPL sends it)."""
    out = []
    for pid, name, team, etype, cost in PLAYERS:
        knock = pid == 11
        out.append({
            "id": pid, "code": code(pid), **orders(pid, snapshot=True),
            "web_name": name, "team": team, "element_type": etype, "now_cost": cost + 1,
            "status": "d" if knock else "a", "chance_of_playing_next_round": 50 if knock else None,
            "news": "Knock - 50% chance of playing" if knock else "",
            "selected_by_percent": "13.0", "ep_next": "3.0", "other_field": 1,
        })
    return out


def element(pid: int, fixtures: list[int], **stats) -> dict:
    base = {"minutes": 0, "goals_scored": 0, "assists": 0, "own_goals": 0, "starts": 0,
            "expected_goals": "0.00", "expected_assists": "0.00", "expected_goals_conceded": "0.00",
            "clean_sheets": 0, "goals_conceded": 0, "clearances_blocks_interceptions": 0,
            "recoveries": 0, "tackles": 0, "defensive_contribution": 0, "saves": 0,
            "penalties_saved": 0, "penalties_missed": 0, "yellow_cards": 0, "red_cards": 0,
            "bonus": 0, "bps": 0, "total_points": 0}
    base.update(stats)
    return {"id": pid, "stats": base, "explain": [{"fixture": f, "stats": []} for f in fixtures]}


def gameweek_files(data_dir: Path) -> None:
    gz(data_dir / "gameweeks" / "gw01.json.gz", {"elements": [
        element(10, [1], minutes=90, starts=1, goals_scored=2, expected_goals="1.25", total_points=10),
        element(11, [1]),
        element(12, [1]),
        element(20, [1], minutes=90, starts=1, goals_scored=1, total_points=7),
        element(30, [2], minutes=90, starts=1, clean_sheets=1),
        element(40, [2], minutes=60, starts=1),
    ]})
    gz(data_dir / "gameweeks" / "gw02.json.gz", {"elements": [
        element(10, [3, 5], minutes=180, starts=2, goals_scored=1, own_goals=1, expected_goals="0.80"),
        element(11, [3, 5]),
        element(20, [3], minutes=90, starts=1, goals_scored=1),
        element(30, [4, 5], minutes=150, starts=2, goals_scored=1),
        element(40, [4], minutes=90, starts=1, goals_scored=1),
    ]})


def daily_files(data_dir: Path, day: str, saved_at: str, kinds=("players", "season", "fixtures")) -> None:
    """Write the daily files of one day. The 5 Aug files are the old versions (no player codes, no set-piece orders).
    saved_at goes into each gzip header ("0": no time)."""
    daily, old = data_dir / "daily", day == "2026-08-05"
    if "players" in kinds:
        daily_csv(daily / f"{day}.csv.gz", chance_for_11="75" if old else "", saved_at=saved_at,
                  codes=not old, set_pieces=not old)
    if "season" in kinds:
        gz(daily / f"{day}-season.json.gz", season("Old Name" if old else "New Name"), saved_at)
    if "fixtures" in kinds:
        gz(daily / f"{day}-fixtures.json.gz", fixtures_json(old=old), saved_at)


def build(data_dir: Path) -> Path:
    """Write the fake season to data_dir. Returns data_dir."""
    # An early set of daily files (saved 5 Aug 05:00 UTC) and a later one (saved 12 Aug 05:00 UTC).
    daily_files(data_dir, "2026-08-05", "2026-08-05T05:00:00Z")
    daily_files(data_dir, "2026-08-12", "2026-08-12T05:00:00Z")
    gameweek_files(data_dir)
    # A deadline snapshot for GW3, saved 2 hours before the deadline.
    snap = data_dir / "deadlines" / "gw03"
    boot = season("New Name")
    boot["elements"] = snapshot_elements()
    gz(snap / "bootstrap.json.gz", boot)
    gz(snap / "fixtures.json.gz", fixtures_json())
    (snap / "meta.json").write_text(json.dumps({
        "gameweek": 3, "deadline_time": DEADLINES[3], "saved_at": "2026-08-15T08:00:00+00:00"}))
    return data_dir
