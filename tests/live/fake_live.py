"""Hand-made FPL live answers for step 4.5's tests. No real team ID and no real manager's data.

The answers have the fields of FPL's real answers (event/13/live/ and fixtures/?event=13, names checked on
2 Dec 2026), with made-up values. FakeFPL (tests/team/fake_fpl.py) answers the requests.

The GW14 world (WORLD_GW), in the middle of the gameweek:
- Matches: 1401 club 1 v 2 (locked by FPL), 1402 club 3 v 4 (finished, bonus can still change), 1403 club 5 v 6 (on now),
  1404 club 7 v 8 (not started), 1405 club 1 v 4 (not started: club 1 plays twice), and 1406 club 9 v 10 was in GW14
  at the deadline but is postponed (FPL's list no longer has it).
- Players: player_id = club x 100 + n.
  101 club 1: 1401 finished, 1405 not started (a double gameweek, half played): left out.
  201 club 2: 1401: counted. 301 club 3: came on for 1 minute in 1402: counted.
  401 club 4: 1402 finished, 1405 not started: left out. 501 club 5: 1403 is on: left out.
  701 club 7: 1404 not started: left out. 901 club 9: his match is postponed, so no match: left out.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "team"))

import fake_fpl  # noqa: E402
from fake_fpl import FakeFPL  # noqa: E402,F401

from src.fpl.load.loader import GW_STATS  # noqa: E402

FLOAT_KEYS = {key for key, kind in GW_STATS.values() if kind == "float"}
EXTRA = {"influence": "0.0", "creativity": "0.0", "threat": "0.0", "ict_index": "0.0",
         "expected_goal_involvements": "0.00", "in_dreamteam": False, "played": False, "can_auto_sub_out": False,
         "can_auto_sub_in": True}
STATES = {"not started": (False, False, False), "playing": (True, False, False), "finished": (True, True, False),
          "locked": (True, True, True)}


def element(pid: int, fixtures: list[int], **stats) -> dict:
    """One player of event/{gw}/live/. stats: step 2's column names (minutes, goals, total_points, ...).
    Floats are text, as FPL sends them ("0.37")."""
    s = {key: ("0.00" if key in FLOAT_KEYS else 0) for key, _ in GW_STATS.values()}
    for col, v in stats.items():
        key, kind = GW_STATS[col]
        s[key] = repr(float(v)) if kind == "float" else int(v)
    s.update(EXTRA)
    explain = [{"fixture": f, "stats": [{"identifier": "minutes", "points": 0, "value": s["minutes"],
                                          "points_modification": 0}]} for f in fixtures]
    return {"id": pid, "stats": s, "explain": explain, "modified": False}


def fixture(fid: int, gameweek: int, home: int, away: int, state: str = "not started",
            kickoff: str = "2026-12-05T15:00:00Z") -> dict:
    """One match of fixtures/?event={gw}. state: not started, playing, finished (finished_provisional) or locked."""
    started, provisional, finished = STATES[state]
    return {"code": 2600000 + fid, "event": gameweek, "finished": finished, "finished_provisional": provisional,
            "id": fid, "kickoff_time": kickoff, "minutes": 90 if provisional else (45 if started else 0),
            "provisional_start_time": False, "started": started, "team_a": away,
            "team_a_score": 1 if started else None, "team_h": home, "team_h_score": 0 if started else None,
            "stats": [], "team_h_difficulty": 3, "team_a_difficulty": 3, "pulse_id": fid}


def answers(gameweek: int, elements: list[dict], fixtures: list[dict]) -> dict:
    """The two requests of src.fpl.live.fetch, for FakeFPL."""
    return {f"event/{gameweek}/live/": {"elements": elements}, f"fixtures/?event={gameweek}": fixtures}


# ---------- the GW14 world ----------

WORLD_GW = 14
AT_DEADLINE = {1401, 1402, 1403, 1404, 1405, 1406}  # 1406 is postponed after the deadline
FIXTURES = [fixture(1401, 14, 1, 2, "locked", "2026-12-05T12:30:00Z"),
            fixture(1402, 14, 3, 4, "finished", "2026-12-05T15:00:00Z"),
            fixture(1403, 14, 5, 6, "playing", "2026-12-05T17:30:00Z"),
            fixture(1404, 14, 7, 8, "not started", "2026-12-06T14:00:00Z"),
            fixture(1405, 14, 1, 4, "not started", "2026-12-06T16:30:00Z")]
PLAYERS = {  # player_id: (his matches, stats so far)
    101: ([1401, 1405], {"minutes": 90, "goals": 1, "total_points": 8}),
    201: ([1401], {"minutes": 90, "total_points": 2}),
    301: ([1402], {"minutes": 1, "total_points": 1}),
    401: ([1402, 1405], {"minutes": 90, "clean_sheets": 1, "total_points": 6}),
    501: ([1403], {"minutes": 45, "assists": 1, "total_points": 5}),
    701: ([1404], {}),
    901: ([], {}),
}


def world(fail=()) -> FakeFPL:
    els = [element(pid, fx, **stats) for pid, (fx, stats) in PLAYERS.items()]
    return FakeFPL(answers(WORLD_GW, els, FIXTURES), fail)


# ---------- your team in the GW14 world (team ID: tests/team/fake_fpl.py, one FPL does not have) ----------

TEAM_ID, ENTRY = fake_fpl.TEAM_ID, fake_fpl.ENTRY
CLUB_MATCHES = {1: [1401, 1405], 2: [1401], 3: [1402], 4: [1402, 1405], 5: [1403], 6: [1403], 7: [1404], 8: [1404],
                9: [], 10: []}
STARTING = [101, 201, 301, 401, 501, 701, 901, 202, 302, 402, 502]  # 202-502 and the bench: 0 points, except 102
BENCH = [102, 203, 303, 403]
# By hand: the 11 score 8 x 2 (captain 101) + 2 + 1 + 6 + 5 = 30. Every match finished (or no match): 201, 301, 901,
# 202 and 302, so 5 of 11. The bench: 102 has 3 points (club 1: one of his two matches finished), not added.
EXPECTED_POINTS, EXPECTED_DONE, EXPECTED_BENCH = 30, 5, 3


def team_world(chip: str | None = None, captain: int = 101, vice: int = 401, bench_points: int = 3) -> FakeFPL:
    """The GW14 world plus your picks at the GW14 deadline (slots 1-11 STARTING, 12-15 BENCH)."""
    els = [element(pid, fx, **stats) for pid, (fx, stats) in PLAYERS.items()]
    els += [element(p, CLUB_MATCHES[p // 100]) for p in STARTING[7:] + BENCH if p != 102]
    els.append(element(102, CLUB_MATCHES[1], minutes=90, total_points=bench_points))
    a = answers(WORLD_GW, els, FIXTURES)
    a[ENTRY + f"event/{WORLD_GW}/picks/"] = fake_fpl.picks(STARTING + BENCH, captain, vice, WORLD_GW, chip=chip)
    return FakeFPL(a)
