"""Hand-made squads for step 6a's tests. No real team ID and no real manager's data: every player, club and number is
made up.

Two kinds of world:
- hand_points(): the optimizer's per-player points (xpts and draws) written by hand, so a gain or a share is exact.
- engine_world(): the engine's rows for 8 clubs and 23 players, so advise() runs from rows to advice, with step 3d.1's
  real draws.

The hand-made squad (SQUAD_XPTS): 15 players, 3 at each of clubs 1 to 5, so a club is full.
| Position | Players (expected points next gameweek) |
| GK | 1 (5), 2 (3) |
| DEF | 3 (5), 4 (4), 5 (4), 6 (3), 7 (1) |
| MID | 8 (6), 9 (5), 10 (4), 11 (4), 12 (2) |
| FWD | 13 (8), 14 (5), 15 (2) |
Best 11 by hand: 4-4-2: GK 1; DEF 3, 4, 5, 6; MID 8, 9, 10, 11; FWD 13, 14. Captain 13, vice 8.
Expected points: 53, plus the captain's 8 = 61. Bench: 2 (the keeper), then 12 and 15 (2 each; the lower ID first), then 7.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.fpl.optimizer import draws as D
from src.fpl.optimizer import moves as M

POSITION = {1: "GK", 2: "GK", **{p: "DEF" for p in range(3, 8)}, **{p: "MID" for p in range(8, 13)},
            **{p: "FWD" for p in range(13, 16)}}
SQUAD = list(range(1, 16))
SQUAD_XPTS = {1: 5, 2: 3, 3: 5, 4: 4, 5: 4, 6: 3, 7: 1, 8: 6, 9: 5, 10: 4, 11: 4, 12: 2, 13: 8, 14: 5, 15: 2}
CLUB = {1: 1, 3: 1, 8: 1, 2: 2, 4: 2, 9: 2, 5: 3, 10: 3, 13: 3, 6: 4, 11: 4, 14: 4, 7: 5, 12: 5, 15: 5}
BEST_11 = (1, 3, 4, 5, 6, 8, 9, 10, 11, 13, 14)
BENCH = (2, 12, 15, 7)
# Candidates (price in £0.1m). Every squad player costs 50 and sells for 50. The bank holds 5.
CANDIDATES = {
    21: ("MID", 6, 55),  # affordable for a midfielder (50 + 5)
    22: ("MID", 6, 56),  # £0.1m too dear
    23: ("MID", 1, 50),  # club 1 is full: only for 8, the club-1 midfielder
    24: ("MID", 7, 45),  # FPL hides him: never bought
    25: ("DEF", 7, 40),  # affordable for a defender, leaves 15 in the bank
}
BANK = 5
N = 10  # draws in the hand-made worlds: a share of 0.8 is exactly 8 of 10


def info() -> dict[int, M.Player]:
    out = {p: M.Player(POSITION[p], CLUB[p], 50) for p in SQUAD}
    out.update({p: M.Player(pos, club, price) for p, (pos, club, price) in CANDIDATES.items()})
    return out


def positions() -> dict[int, str]:
    return {p: x.position for p, x in info().items()}


def hand_points(spec: dict[int, list], gameweeks=(13,), n: int = N) -> D.Points:
    """spec: player_id -> one item per gameweek: None (no match) or (xpts, draws), where draws is one number for every
    draw or a list of n numbers. A player not in spec has no match in any gameweek."""
    ids = sorted(spec)
    xpts = np.zeros((len(ids), len(gameweeks)))
    playing = np.zeros((len(ids), len(gameweeks)), dtype=bool)
    out = np.zeros((len(ids), len(gameweeks), n), dtype=np.int32)
    for i, p in enumerate(ids):
        for g, item in enumerate(spec[p]):
            if item is None:
                continue
            x, d = item
            xpts[i, g], playing[i, g] = x, True
            out[i, g] = np.full(n, d) if np.isscalar(d) else np.asarray(d)
    return D.Points(ids, list(gameweeks), xpts, playing, out)


def squad_spec(gameweeks: int = 1, **changes) -> dict[int, list]:
    """The hand-made squad: each player's draws are all equal to his expected points, in every gameweek.
    changes: p<ID>=item replaces his item in every gameweek (None: no match)."""
    spec = {p: [(x, x)] * gameweeks for p, x in SQUAD_XPTS.items()}
    for key, item in changes.items():
        spec[int(key[1:])] = [item] * gameweeks
    return spec


# ---------- the engine world: rows -> advice ----------

def engine_row(pid, gw, fid, team, opp, pos, goals=1.4, conceded=1.2, p=(0.05, 0.05, 0.2, 0.7), xg=0.1, xa=0.1,
               bonus=0.3, dc=0.1) -> dict:
    """One row of the engine's input (engine.combine's columns), made up."""
    return {"player_id": pid, "gameweek": gw, "fixture_id": fid, "team_id": team, "opponent_team_id": opp, "home": 1,
            "p_0": p[0], "p_1_59": p[1], "p_60_89": p[2], "p_90": p[3], "minutes_1_59": 30.0, "minutes_60_89": 75.0,
            "position": pos, "goals_pred": goals, "conceded_pred": conceded, "cs_prob": float(np.exp(-conceded)),
            "xg_share": xg, "xa_share": xa, "finishing_factor": 1.0, "dc_prob_90": dc, "dc_prob_60_89": 0.6 * dc,
            "bonus_90": bonus, "saves_90": 3.0 if pos == "GK" else 0.0, "cards_90": 0.1,
            # step 3d.1's label inputs: a regular with a long history (high or medium confidence)
            "history_matches": 30, "absence_len": 0, "match_back": 0, "minutes_sample": 2000.0}


# 8 clubs. Club 1 plays twice in GW14 (a double); clubs 7 and 8 have no match in GW15 (a blank).
SCHEDULE = {
    13: [(1301, 1, 2), (1302, 3, 4), (1303, 5, 6), (1304, 7, 8)],
    14: [(1401, 1, 3), (1402, 2, 4), (1403, 5, 7), (1404, 6, 8), (1405, 4, 1)],
    15: [(1501, 1, 5), (1502, 2, 6), (1503, 3, 4)],
    16: [(1601, 1, 4), (1602, 2, 3), (1603, 5, 8), (1604, 6, 7)],
    17: [(1701, 1, 6), (1702, 2, 5), (1703, 3, 8), (1704, 4, 7)],
    18: [(1801, 1, 7), (1802, 2, 8), (1803, 3, 5), (1804, 4, 6)],
    19: [(1901, 1, 8), (1902, 2, 7), (1903, 3, 6), (1904, 4, 5)],
}
# player_id: (name, club, position, price £m, xG share, chance of 0 minutes)
WORLD = {
    101: ("Keeper A", 1, "GK", 5.0, 0.0, 0.02), 102: ("Keeper B", 2, "GK", 4.0, 0.0, 0.9),
    103: ("Back A", 1, "DEF", 5.5, 0.03, 0.05), 104: ("Back B", 3, "DEF", 5.0, 0.03, 0.05),
    105: ("Back C", 4, "DEF", 4.5, 0.02, 0.1), 106: ("Back D", 5, "DEF", 4.5, 0.02, 0.1),
    107: ("Back E", 6, "DEF", 4.0, 0.01, 0.6),
    108: ("Mid A", 2, "MID", 8.0, 0.2, 0.05), 109: ("Mid B", 3, "MID", 7.0, 0.15, 0.05),
    110: ("Mid C", 4, "MID", 6.0, 0.1, 0.1), 111: ("Mid D", 5, "MID", 5.5, 0.08, 0.1),
    112: ("Mid E", 7, "MID", 4.5, 0.02, 0.7),
    113: ("Striker A", 6, "FWD", 9.0, 0.35, 0.05), 114: ("Striker B", 8, "FWD", 7.0, 0.25, 0.1),
    115: ("Striker C", 2, "FWD", 4.5, 0.05, 0.8),
    # not in the squad
    201: ("Star Mid", 8, "MID", 5.0, 0.35, 0.02),  # strong and cheap: the clear move
    202: ("Dear Mid", 7, "MID", 12.0, 0.4, 0.02),  # too dear for every out player
    203: ("Hidden Mid", 6, "MID", 4.5, 0.4, 0.02),  # FPL hides him: never bought
    204: ("Club 1 Def", 1, "DEF", 4.0, 0.05, 0.02),
    205: ("Back F", 7, "DEF", 4.0, 0.02, 0.1),
    206: ("Striker D", 3, "FWD", 6.0, 0.2, 0.1),
    207: ("Keeper C", 8, "GK", 4.5, 0.0, 0.05),
    208: ("Mid F", 6, "MID", 5.0, 0.1, 0.2),
}
WORLD_SQUAD = tuple(range(101, 116))
HIDDEN = {203}


def engine_rows(world: dict | None = None, schedule: dict | None = None) -> pd.DataFrame:
    world, schedule = world or WORLD, schedule or SCHEDULE
    rows = []
    for gw, matches in schedule.items():
        for fid, home, away in matches:
            for pid, (_, club, pos, _, xg, p0) in world.items():
                if club not in (home, away):
                    continue
                opp = away if club == home else home
                rest = 1.0 - p0
                p = (p0, 0.1 * rest, 0.2 * rest, 0.7 * rest)
                rows.append(engine_row(pid, gw, fid, club, opp, pos, goals=1.2 + 0.05 * club,
                                       conceded=1.2 + 0.05 * opp, p=p, xg=xg, xa=0.6 * xg))
    return pd.DataFrame(rows).sort_values(["player_id", "gameweek", "fixture_id"]).reset_index(drop=True)


def players(world: dict | None = None, hidden=HIDDEN) -> pd.DataFrame:
    """Step 2's newest player list for the world."""
    world = world or WORLD
    return pd.DataFrame([{"player_id": pid, "name": n, "team_id": club, "position": pos, "price": price,
                          "status": "u" if pid in hidden else "a"}
                         for pid, (n, club, pos, price, _, _) in world.items()])


def world_squad(bank: float | None = 0.5, selling: dict | None = None, free: int | None = 1, ids=WORLD_SQUAD):
    from src.fpl.optimizer import Squad
    sell = {p: WORLD[p][3] for p in ids if p in WORLD}
    sell.update(selling or {})
    return Squad(tuple(ids), sell, bank, free, 12)
