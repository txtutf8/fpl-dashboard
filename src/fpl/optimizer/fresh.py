"""A fresh squad within a budget: step 6a.1's search, moved here in step 6b.1 so the chips can use it too.

Step 6a.1 (src/fpl/optimizer/team.py) picks the model team's first squad with it (£100m, the horizon).
Step 6b.1 (src/fpl/optimizer/chips.py) picks a Free Hit squad (one gameweek) and a Wildcard squad (the horizon) with
it: the budget is then the squad's selling value plus the bank.

The search: start from a valid cheap squad, then make the best single swap again and again until no swap gains.
A squad's value: over the gameweeks, the best 11 with the captain counted twice, and the bench at BENCH_WEIGHT.
FPL's rules (FPL's settings in the GW13 deadline copy): 15 players (2 GK, 5 DEF, 5 MID, 3 FWD), max 3 per club.
Money counts in FPL's unit, £0.1m, as whole numbers. Standard numpy only (no new package on the hourly jobs' path).
"""

from __future__ import annotations

import numpy as np

from . import moves as M
from .lineup import FORMATIONS, POSITIONS

BUDGET = 1000  # £0.1m: FPL's squad_total_spend
QUOTA = {"GK": 2, "DEF": 5, "MID": 5, "FWD": 3}  # FPL's squad_select
SQUAD_SIZE = sum(QUOTA.values())
BENCH_WEIGHT = 0.1  # the fresh squad counts the bench at 0.1 (step 6a.1's step file)
MAX_SWAPS = 500  # the search stops here at the latest
EPS = 1e-9


def _prefix(values) -> np.ndarray:
    return np.concatenate([[0.0], np.cumsum(sorted(values, reverse=True))])


def squad_value(squad: list[int], pos: dict[int, str], values: dict[int, np.ndarray]) -> float:
    """Over the gameweeks: the best 11 (the captain counted twice) plus BENCH_WEIGHT x the bench. Expected points."""
    total = 0.0
    g_count = len(next(iter(values.values()))) if values else 0
    for g in range(g_count):
        pref = {q: _prefix([values[p][g] for p in squad if pos[p] == q]) for q in POSITIONS}
        best = max(pref["GK"][1] + pref["DEF"][d] + pref["MID"][m] + pref["FWD"][f] for d, m, f in FORMATIONS)
        every = [values[p][g] for p in squad]
        total += best + max(every) + BENCH_WEIGHT * (sum(every) - best)
    return float(total)


def _swap_values(rest: list[int], out_pos: str, x: np.ndarray, pos: dict[int, str], values: dict[int, np.ndarray]
                 ) -> np.ndarray:
    """The value of the squad rest + one in player of out_pos, for every in player at once.
    x: in players x gameweeks. The top k of a position after the swap is max(top k of rest, top k-1 of rest + x)."""
    n, g_count = x.shape
    total = np.zeros(n)
    for g in range(g_count):
        xg = x[:, g]
        pref = {q: _prefix([values[p][g] for p in rest if pos[p] == q]) for q in POSITIONS}

        def top(q: str, k: int):
            pq = pref[q]
            keep = pq[k] if k < len(pq) else -np.inf
            if q != out_pos:
                return keep
            return np.maximum(keep, pq[k - 1] + xg)

        best = np.full(n, -np.inf)
        for d, m, f in FORMATIONS:
            best = np.maximum(best, top("GK", 1) + top("DEF", d) + top("MID", m) + top("FWD", f))
        every = [values[p][g] for p in rest]
        total += best + np.maximum(max(every), xg) + BENCH_WEIGHT * (sum(every) + xg - best)
    return total


def cheap_squad(pool: list[int], pos: dict[int, str], club: dict[int, int], price: dict[int, int],
                values: dict[int, np.ndarray], budget: int = BUDGET) -> list[int] | None:
    """A valid cheap squad: per position the cheapest players (more points first at one price), max 3 per club.
    None when the pool cannot fill the squad within the budget."""
    out, clubs = [], {}
    for q in POSITIONS:
        ranked = sorted((p for p in pool if pos[p] == q), key=lambda p: (price[p], -float(values[p].sum()), p))
        need = QUOTA[q]
        for p in ranked:
            if need == 0:
                break
            if clubs.get(club[p], 0) >= M.MAX_PER_CLUB:
                continue
            out.append(p)
            clubs[club[p]] = clubs.get(club[p], 0) + 1
            need -= 1
        if need:
            return None
    return out if sum(price[p] for p in out) <= budget else None


def valid(squad: list[int], pool: set, pos: dict[int, str], club: dict[int, int], price: dict[int, int],
          budget: int) -> bool:
    """FPL's squad rules: 15 players of the pool in 2/5/5/3, 3 per club at most, within the budget."""
    if len(set(squad)) != SQUAD_SIZE or not set(squad) <= pool:
        return False
    counts, clubs = {}, {}
    for p in squad:
        counts[pos[p]] = counts.get(pos[p], 0) + 1
        clubs[club[p]] = clubs.get(club[p], 0) + 1
    return counts == QUOTA and max(clubs.values()) <= M.MAX_PER_CLUB and sum(price[p] for p in squad) <= budget


def _climb(squad: list[int], pool: list[int], pos: dict[int, str], club: dict[int, int], price: dict[int, int],
           values: dict[int, np.ndarray], budget: int) -> tuple[list[int], int]:
    """The best single swap (same position, within the budget and the club limit), again and again until no swap
    gains. A tie goes to the swap that leaves more money, then to the lower IDs."""
    by_pos = {q: np.array(sorted(p for p in pool if pos[p] == q), dtype=np.int64) for q in POSITIONS}
    swaps = 0
    while swaps < MAX_SWAPS:
        now = squad_value(squad, pos, values)
        bank = budget - sum(price[p] for p in squad)
        best = None  # (key, out, in)
        for o in squad:
            q = pos[o]
            rest = [p for p in squad if p != o]
            counts = {}
            for p in rest:
                counts[club[p]] = counts.get(club[p], 0) + 1
            cands = [i for i in by_pos[q].tolist() if i not in squad and price[i] <= bank + price[o]
                     and counts.get(club[i], 0) < M.MAX_PER_CLUB]
            if not cands:
                continue
            gains = _swap_values(rest, q, np.array([values[i] for i in cands]), pos, values) - now
            top = gains.max()
            if top <= EPS:
                continue
            pick = min((price[i] - price[o], i) for i, gn in zip(cands, gains) if gn >= top - EPS)
            key = (float(top), -pick[0], -o, -pick[1])
            if best is None or key > best[0]:
                best = (key, o, pick[1])
        if best is None:
            break
        _, o, i = best
        squad = sorted([i if p == o else p for p in squad])
        swaps += 1
    return squad, swaps


def best_squad(pool: list[int], pos: dict[int, str], club: dict[int, int], price: dict[int, int],
               values: dict[int, np.ndarray], budget: int = BUDGET, start: list[int] | None = None
               ) -> tuple[list[int], int] | None:
    """(the 15 in position order, swaps made): the best squad the swap search finds within the budget.
    price: what each player costs here (£0.1m): his price now, or his selling price if he is in your squad (a Free
    Hit or a Wildcard keeps him for that). The search starts from a valid cheap squad. Step 6b.1: with start (your
    squad), it also starts from it and keeps the better end (more value; a tie keeps the one from your squad), so a Free
    Hit or a Wildcard is never worse than the squad you have on the same numbers. The same squad for the same data.
    None when no valid squad fits the budget."""
    ends = []
    if start is not None and valid(list(start), set(pool), pos, club, price, budget):
        ends.append(_climb(sorted(start), pool, pos, club, price, values, budget))
    cheap = cheap_squad(pool, pos, club, price, values, budget)
    if cheap is not None:
        ends.append(_climb(cheap, pool, pos, club, price, values, budget))
    if not ends:
        return None
    squad, swaps = max(ends, key=lambda e: squad_value(e[0], pos, values) + EPS * (e is ends[0]))
    order = {q: n for n, q in enumerate(POSITIONS)}
    return sorted(squad, key=lambda p: (order[pos[p]], p)), swaps
