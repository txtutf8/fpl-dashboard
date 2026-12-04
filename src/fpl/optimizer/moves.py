"""Step 6a, chunk 3: one move or hold.

- Candidates: every out player of your squad and every in player you can pick at the same position, where
  bank + his selling price >= the in player's price now, and the new squad keeps max 3 players per club (FPL's
  squad_team_limit). No player already in the squad. A player FPL hides can be sold, never bought.
- Gain of a move: for each gameweek of the horizon, pick the best 11 and captain of the squad with and without the move
  on expected points (lineup.py), then score both on the same draws (draws.py). Gain per draw = the squad's points with
  the move - without it, summed over the horizon. Expected gain = the mean; "better in N of 10" = the share of draws
  with a gain above 0.
- Rank: the highest expected gain first. Price breaks a tie, never more: between moves within TIE points of expected
  gain, prefer the one whose out player shows "falls tonight" or whose in player shows "rises tonight" (step 1.9), then
  the one that leaves more money in the bank.
- Suggest the best move among the moves that pass both min_share and min_gain: the highest expected gain, with the
  price tie-break (decided 2 Dec 2026). If no move passes: hold, and show the moves with the highest expected gain.
One transfer only, so no points hit: free transfers are at least 1. (More moves, hits and saving transfers: step 6b.)
Money is counted in FPL's unit, £0.1m, as whole numbers, so a sum never rounds wrong.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import runs as R
from .draws import Points
from .lineup import Entry, Lineup, best_eleven

TIE = 0.1  # points: moves this close in expected gain count as equal; price breaks the tie (the step file)
MAX_PER_CLUB = 3  # FPL's squad_team_limit (GW13 deadline copy)
SHOWN = 3  # the best three moves show on the page, either way
RISE, FALL = "rise", "fall"  # step 1.9's price marks


def tenths(pounds) -> int | None:
    """£m -> £0.1m (FPL's unit) as a whole number. None for an unknown price."""
    if pounds is None or (isinstance(pounds, float) and math.isnan(pounds)):
        return None
    try:
        return int(round(float(pounds) * 10))
    except (TypeError, ValueError):
        return None


@dataclass(frozen=True)
class Move:
    out_id: int
    in_id: int
    gain: float  # expected gain over the horizon: the mean over the draws
    share: float  # the share of draws with a gain above 0
    bank_after: float  # £m left in the bank after the move
    signal: int = 0  # 0 to 2: his out player falls tonight, his in player rises tonight (step 1.9)
    runs: tuple | None = None  # step 11a: the 10 runs of the gain, low to high (runs.py); None: no draws

    @property
    def better_in(self) -> int:
        """"Better in N of 10 simulations": the share, rounded down. So 6.9 of 10 shows as 6, never as 7."""
        return math.floor(10 * self.share + 1e-9)


@dataclass(frozen=True)
class Player:
    """What the optimizer needs to know about a player: from step 2's newest player list."""
    position: str
    club: int | None
    price: int | None  # £0.1m, now


def candidates(squad: list[int], selling: dict[int, int | None], bank: int, info: dict[int, Player],
               buyable: set[int]) -> list[tuple[int, int, int]]:
    """(out, in, bank after in £0.1m) for every move that fits FPL's rules. selling: £0.1m per squad player (None:
    unknown, he cannot be sold here). info: player_id -> Player. buyable: the players you can pick in FPL."""
    in_squad = set(squad)
    clubs = [info[p].club if p in info else None for p in squad]
    pool = sorted(p for p in buyable if p not in in_squad and p in info and info[p].price is not None
                  and info[p].club is not None and info[p].position)
    out = []
    for o in squad:
        sell = selling.get(o)
        if o not in info or sell is None or not info[o].position:
            continue
        budget = bank + sell
        others = [c for p, c in zip(squad, clubs) if p != o]
        for i in pool:
            p = info[i]
            if p.position != info[o].position or p.price > budget:
                continue
            if sum(c == p.club for c in others) + 1 > MAX_PER_CLUB:
                continue
            out.append((o, i, budget - p.price))
    return out


def entries(squad: list[int], positions: dict[int, str], points: Points, g: int) -> list[Entry]:
    """The squad's players in the g-th gameweek of points."""
    out = []
    for p in squad:
        r = points.index.get(p)
        xpts = float(points.xpts[r, g]) if r is not None else 0.0
        playing = bool(points.playing[r, g]) if r is not None else False
        out.append(Entry(p, positions.get(p, ""), xpts, playing))
    return out


def lineups(squad: list[int], positions: dict[int, str], points: Points) -> list[Lineup | None]:
    """The best 11 of the squad in each gameweek of points."""
    return [best_eleven(entries(squad, positions, points, g)) for g in range(len(points.gameweeks))]


def score(lineup: Lineup, points: Points, g: int) -> np.ndarray:
    """The 11's points in each draw of the g-th gameweek: the captain twice, the bench not at all."""
    total = np.zeros(points.draws.shape[2], dtype=np.int64)
    for p, w in lineup.weights().items():
        if p in points.index:
            total += w * points.draws[points.row(p), g]
    return total


def gains(squad: list[int], positions: dict[int, str], points: Points, moves: list[tuple[int, int, int]],
          marks: dict[int, str] | None = None) -> list[Move]:
    """Each move's gain over the gameweeks of points, scored on the same draws as the squad without it.
    positions must hold the in players' positions too."""
    marks = marks or {}
    base = lineups(squad, positions, points)
    if any(b is None for b in base):
        return []
    base_w = [b.weights() for b in base]
    rows = {g: [entries([p], positions, points, g)[0] for p in squad] for g in range(len(points.gameweeks))}
    out = []
    for o, i, bank_after in moves:
        total = np.zeros(points.draws.shape[2], dtype=np.int64)
        ok = True
        for g, w0 in enumerate(base_w):
            new = [e for e in rows[g] if e.player_id != o] + entries([i], positions, points, g)
            lineup = best_eleven(new)
            if lineup is None:
                ok = False
                break
            w1 = lineup.weights()
            for p in set(w0) | set(w1):
                d = w1.get(p, 0) - w0.get(p, 0)
                if d and p in points.index:
                    total += d * points.draws[points.row(p), g]
        if not ok:
            continue
        signal = int(marks.get(o) == FALL) + int(marks.get(i) == RISE)
        out.append(Move(o, i, float(total.mean()), float((total > 0).mean()), bank_after / 10, signal,
                        R.runs(total)))
    return out


def rank(moves: list[Move], n: int = SHOWN, tie: float = TIE) -> list[Move]:
    """The best n moves. Each place goes to the move with the highest expected gain; a move within `tie` points of it
    takes the place if its price signal is stronger, then if it leaves more money in the bank."""
    left = sorted(moves, key=lambda m: (-m.gain, m.out_id, m.in_id))
    out = []
    while left and len(out) < n:
        group = [m for m in left if m.gain >= left[0].gain - tie - 1e-9]
        pick = min(group, key=lambda m: (-m.signal, -round(m.bank_after * 10), -m.gain, m.out_id, m.in_id))
        out.append(pick)
        left.remove(pick)
    return out


def passes(move: Move | None, min_share: float, min_gain: float) -> bool:
    """A move is suggested only if it is better in at least min_share of the draws and gains at least min_gain."""
    return move is not None and move.share + 1e-12 >= min_share and move.gain + 1e-12 >= min_gain


def choose(moves: list[Move], min_share: float, min_gain: float, n: int = SHOWN) -> tuple[Move | None, list[Move]]:
    """(the suggestion or None, the moves to show).
    The suggestion: the best move among the moves that pass the margin, ranked as rank() ranks (the highest expected
    gain, price breaks a tie). A move with a higher gain that fails the margin never hides a move that passes.
    The moves to show: the suggestion first, then the other moves with the highest expected gain. If no move passes:
    no suggestion (hold), and the n moves with the highest expected gain, as rank() gives them."""
    passing = [m for m in moves if passes(m, min_share, min_gain)]
    if not passing:
        return None, rank(moves, n)
    pick = rank(passing, 1)[0]
    others = [m for m in rank(moves, n + 1) if m != pick][:n - 1]
    return pick, [pick] + others
