"""Step 6a, chunk 2: the best 11, the bench order, the captain and the vice for one gameweek.

FPL's rules for the 11 (FPL's settings, element_types squad_min_play and squad_max_play, in the GW13 deadline copy):
1 goalkeeper, 3 to 5 defenders, 2 to 5 midfielders, 1 to 3 forwards.

- Best 11: the most expected points (xpts, the captain counted twice) inside those rules. Every formation is tried with
  the best players of each position. A tie goes to the formation that starts more players with a match, so a player
  with no match (blank, 0 points) does not start if a playing player can.
- Captain and vice: the two players of the 11 with the most expected points.
- Bench (FPL's bench order): the other goalkeeper first, then the outfield players by expected points, highest first.
Pure functions: no draws, no tables. The optimizer predicts nothing: it follows FPL's rules on the model's numbers.
"""

from __future__ import annotations

from dataclasses import dataclass

POSITIONS = ("GK", "DEF", "MID", "FWD")
PLAY_LIMITS = {"GK": (1, 1), "DEF": (3, 5), "MID": (2, 5), "FWD": (1, 3)}  # FPL's settings, GW13 deadline copy
STARTERS = 11
FORMATIONS = tuple((d, m, f) for d in range(3, 6) for m in range(2, 6) for f in range(1, 4) if 1 + d + m + f == STARTERS)


@dataclass(frozen=True)
class Entry:
    """One squad player in one gameweek."""
    player_id: int
    position: str  # GK, DEF, MID, FWD; anything else cannot start
    xpts: float  # expected points in the gameweek (a double: both matches; a blank: 0)
    playing: bool  # he has a match in the gameweek


def order(e: Entry) -> tuple:
    """Most expected points first; a tie goes to a player with a match, then to the lower ID (fixed)."""
    return (-e.xpts, not e.playing, e.player_id)


@dataclass(frozen=True)
class Lineup:
    starters: tuple[int, ...]  # 11: GK, then DEF, MID, FWD, each by expected points
    bench: tuple[int, ...]  # FPL's bench order: the other keeper first, then the outfield players by points
    captain: int
    vice: int
    formation: tuple[int, int, int]  # defenders, midfielders, forwards
    expected: float  # the 11's expected points, the captain counted twice

    def weights(self) -> dict[int, int]:
        """How often each starter's points count: 2 for the captain, 1 for the others. The bench counts 0."""
        return {p: (2 if p == self.captain else 1) for p in self.starters}


def best_eleven(entries: list[Entry]) -> Lineup | None:
    """The best 11 of a squad. None when the squad cannot fill FPL's smallest formation (1 GK, 3 DEF, 2 MID, 1 FWD)
    with players of a known position."""
    by_pos = {pos: sorted((e for e in entries if e.position == pos), key=order) for pos in POSITIONS}
    best = None
    for d, m, f in FORMATIONS:
        need = {"GK": 1, "DEF": d, "MID": m, "FWD": f}
        if any(len(by_pos[p]) < n for p, n in need.items()):
            continue
        chosen = [e for p in POSITIONS for e in by_pos[p][:need[p]]]
        top = min(chosen, key=order)
        score = (round(sum(e.xpts for e in chosen) + top.xpts, 9), sum(e.playing for e in chosen))
        if best is None or score > best[0]:
            best = (score, (d, m, f), chosen)
    if best is None:
        return None
    (expected, _), formation, chosen = best
    ranked = sorted(chosen, key=order)
    picked = {e.player_id for e in chosen}
    rest = [e for e in entries if e.player_id not in picked]
    bench = sorted(rest, key=lambda e: (e.position != "GK",) + order(e))
    return Lineup(starters=tuple(e.player_id for e in chosen), bench=tuple(e.player_id for e in bench),
                  captain=ranked[0].player_id, vice=ranked[1].player_id, formation=formation, expected=expected)
