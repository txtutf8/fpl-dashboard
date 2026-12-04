"""Step 6b: a transfer plan over the horizon: saving transfers, several moves, hits. The step file is
docs/steps/step-6b-transfer-plan.md. Design rules: docs/steps/step-6-optimizer.md, rules 1, 2 and 3.

A plan = for each gameweek of the horizon, a set of moves (0 to max_moves). FPL's rules: one more free transfer each
week, at most 5 saved; each move beyond the free ones costs 4 points (a hit).

The search (a beam):
1. Start from "hold every week".
2. Week by week, extend each kept plan with: hold, the best `singles` single moves, and every set of 2 to max_moves
   moves among the best `pair_pool` singles (pairs). A set must fit the bank and keep 3 players per club at most.
   The best singles: the most expected points over the weeks left (step 6a's best 11, the captain twice), the new
   squad held. They are ranked fast, on xpts, all candidates at once; then each kept move is valued exactly (step 3).
3. A plan's value: its expected points over the horizon (each week the best 11 and the captain, picked on xpts and
   scored on the mean of the same draws), minus hits, with the squad held for the weeks not yet planned.
4. Keep the `beam` best plans after each week. Also kept: the best plan for each count of free transfers, and "hold
   so far". Why: in a week with many small gains, no plan that saves a transfer would survive otherwise.
5. Plans that reach the same squad, selling prices, bank and free transfers: only the best stays.

The score: each plan's points per draw, summed over the horizon, minus hits, against "hold every week" on the same
draws: the expected gain (the mean) and "better in N of 10" (the share of draws with a gain above 0).
Step 11a: each plan with draws also keeps its 10 runs (runs.py, decision 10 of docs/design.md): N of them above 0,
N = better_in. The runs only describe the draws; no decision reads them.
Every single move of step 6a is a plan too (the move this week, then hold), with 6a's own numbers. So 6b never gives
worse advice than 6a on the same data: if 6a's move passes, a plan with at least its gain passes.

This week's decision: the first week of the best plan that passes the margin. A plan passes when:
(a) the whole plan beats "hold every week" by the margin: step 6a's margin (min_share, min_gain) with no hit; with a
    hit in any week, a clear win (hit_min_share, hit_min_gain; the gain counts the hit); and
(b) a plan that moves this week: "this week's moves, then hold" (its `alone`) beats "hold every week" on the same draws
    by the margin too: step 6a's margin, or the hit margin if this week's moves take a hit. (Review of 3 Dec 2026: a
    pair with a −4, better in 7 of 10 alone, rode on later moves that lifted the whole plan to 8 of 10.)
A plan that holds this week needs (a) only. "Move now" is not compared with "wait a week": waiting nearly always looks
as good, so the plan would never move.
- No plan passes: hold this week (save the transfer). The plan shown is then the best plan that holds this week; the
  line names the best plan's numbers.
"Best": the highest expected gain. Price breaks a tie only, as in step 6a (moves.rank's rule, on this week's moves).
Only this gameweek's moves are fixed. The later weeks are a plan that changes with new data (rule 3).
A step 6a single move is its own `alone`, so its test is the same as in 6a: 6b is never worse than 6a. With a horizon
of 1, (b) equals (a).

FPL's numbers (the model team's third team, step 6a.1): the same search on one number per player (FPL's ep_next, one
gameweek), with no draws. A plan passes when it gains more than 0 and at least fpl_min_gain (hit_min_gain with a hit).

Limits (written down; the season replay tunes the search later):
- In players come from step 6a's candidates: players one move can pay for this week. A dearer player that a later
  bank could pay for is not looked at.
- Pairs come from the best singles. A pair that sells two players to pay for a dearer one is not searched: its cheap
  half loses points, so it is not among the best singles.
- Prices stay as now over the horizon. A player bought in the plan sells at that price.
- A move that pays only together with a later move (a stepping stone) fails (b): it is not made this week.

Sphere 2 (model and optimizer): it reads the model's numbers and changes none of them. It never reads FPL.
Money counts in FPL's unit, £0.1m, as whole numbers.
"""

from __future__ import annotations

import itertools
from collections import Counter
from dataclasses import dataclass, field, replace

import numpy as np

from . import advice as A
from . import moves as M
from . import runs as R
from .draws import Points
from .lineup import FORMATIONS, POSITIONS, Entry, Lineup, best_eleven
from .settings import Settings

HIT = 4  # points per move beyond the free ones (FPL's rules page; FPL's game settings do not hold it)
MAX_FREE = 5  # free transfers saved at most: 1 + FPL's max_extra_free_transfers (4)
EPS = 1e-9

MOVE, SAVE, HOLD, NO_MOVE, NO_LINEUP = "move", "save", "hold", "no move", "no lineup"
PLAN_SETTINGS = ("horizon", "draws", "seed", "min_share", "min_gain", "beam", "singles", "pair_pool", "max_moves",
                 "hit_min_share", "hit_min_gain")


def next_free(free: int, used: int) -> int:
    """Free transfers at the next deadline: the free ones left (a hit leaves none), plus one, at most MAX_FREE."""
    return min(MAX_FREE, max(0, free - used) + 1)


def hit_points(free: int, used: int) -> int:
    """The points a week's moves cost: HIT for each move beyond the free ones."""
    return HIT * max(0, used - free)


# ---------- the numbers a plan reads ----------

@dataclass
class Board:
    """Each player's numbers per gameweek of the horizon. The first axis follows players, the second gameweeks."""
    players: list[int]
    gameweeks: list[int]
    xpts: np.ndarray  # picks the 11 and the captain (step 6a's rule)
    playing: np.ndarray  # True when he has a match
    mean: np.ndarray  # what a week is worth: the mean of his draws (our numbers) or the number itself (FPL's)
    draws: np.ndarray | None  # players x gameweeks x draws; None: one number per player, no draws (FPL's ep_next)

    def __post_init__(self):
        self.index = {p: i for i, p in enumerate(self.players)}

    @classmethod
    def of_points(cls, pts: Points) -> "Board":
        return cls(pts.players, pts.gameweeks, pts.xpts, pts.playing, pts.draws.mean(axis=2), pts.draws)

    @classmethod
    def of_numbers(cls, values: dict, playing: set, gameweek: int, players) -> "Board":
        ids = sorted({int(p) for p in players})
        x = np.array([float(values.get(p, 0.0)) for p in ids], dtype=float).reshape(len(ids), 1)
        on = np.array([p in playing for p in ids], dtype=bool).reshape(len(ids), 1)
        return cls(ids, [int(gameweek)], x, on, x.copy(), None)


# ---------- what the page and the file show ----------

@dataclass(frozen=True)
class Candidate:
    """A plan, judged against "hold every week"."""
    weeks: tuple  # per gameweek: ((out, in), ...), this week first
    gain: float  # the expected gain over the horizon, after hits
    share: float | None  # the share of draws with a gain above 0; None: FPL's numbers (no draws)
    hits: int  # hit points over the plan
    signal: int = 0  # this week's price signal: out players that fall tonight, in players that rise (step 1.9)
    bank_after: int = 0  # £0.1m after this week's moves
    alone: "Candidate | None" = None  # rule (b): this week's moves, then hold. None: the plan has no later move, so
    #                                   it is its own `alone` (or it holds this week)
    runs: tuple | None = None  # step 11a: the 10 runs of the gain, low to high (runs.py, decision 10 of
    #                            docs/design.md); better_in of them are above 0. None: no draws (FPL's numbers)

    @property
    def this_week(self) -> "Candidate | None":
        """Rule (b)'s numbers: this week's moves, then hold. None for a plan that holds this week."""
        if not self.now:
            return None
        return self.alone if self.alone is not None else self

    @property
    def better_in(self) -> int | None:
        """"Better in N of 10", rounded down (step 6a's rule)."""
        return None if self.share is None else int(np.floor(10 * self.share + 1e-9))

    @property
    def now(self) -> tuple:
        return self.weeks[0] if self.weeks else ()


@dataclass
class Week:
    """One gameweek of the plan that is followed."""
    gameweek: int
    moves: tuple  # ((out, in), ...)
    free: int | None  # free transfers at this deadline (None: a first squad, no move)
    hit: int  # points
    bank: int  # £0.1m after the moves
    lineup: Lineup | None
    expected: float  # the 11's points on the mean of the draws, the captain twice (the hit not taken off)
    fixed: bool  # this week is fixed at the deadline; the later weeks are a plan that can change
    chip: str | None = None  # step 6b.1: the chip planned for this week (FPL's name: wildcard, freehit, bboost, 3xc)


@dataclass
class Plan:
    status: str  # MOVE, SAVE (a plan that passes holds this week), HOLD (no plan passes), NO_MOVE, NO_LINEUP
    weeks: list = field(default_factory=list)  # Week: the plan followed, this week first
    chosen: Candidate | None = None  # the best plan that passes the margin
    best: Candidate | None = None  # the plan with the highest expected gain (shown when no plan passes)
    followed: Candidate | None = None  # the plan in `weeks`: the chosen plan, else the best plan that holds now
    advice: A.Advice | None = None  # step 6a's advice on the same draws (your team: the 11, the captain, the moves)
    settings: dict = field(default_factory=dict)
    problem: str = ""
    plans: int = 0  # plans judged (the beam's last plans and step 6a's single moves)
    xpts: dict = field(default_factory=dict)  # player_id -> this gameweek's expected points (the 15 and the in players)
    captain_share: float | None = None  # this week's 11 (after the moves): the share of draws with captain >= vice
    chips: object = None  # step 6b.1: the chips' decision (chips.Chips); None: no chip was looked at

    @property
    def moves(self) -> tuple:
        return self.weeks[0].moves if self.weeks else ()

    @property
    def lineup(self) -> Lineup | None:
        """This gameweek's 11, bench, captain and vice, after this week's moves. The page shows only this one, so the
        pitch, the captain line and the strip's first row agree (review of 3 Dec 2026)."""
        return self.weeks[0].lineup if self.weeks else None

    @property
    def captain_better_in(self) -> int | None:
        return None if self.captain_share is None else int(np.floor(10 * self.captain_share + 1e-9))

    @property
    def hit(self) -> int:
        return self.weeks[0].hit if self.weeks else 0


# ---------- the search ----------

@dataclass
class Node:
    weeks: tuple  # per gameweek planned so far: ((out, in), ...)
    squad: tuple  # sorted
    sell: dict  # player_id -> selling price, £0.1m
    bank: int
    free: int  # free transfers at the next deadline
    hits: int
    banked: float  # expected points of the weeks planned, minus hits
    value: float  # banked + the squad held for the weeks left

    def key(self) -> tuple:
        return self.squad, tuple(sorted(self.sell.items())), self.bank, self.free

    def order(self) -> tuple:
        """The best value first; a tie goes to fewer moves, then fewer hits, then the lower IDs (fixed)."""
        return -round(self.value, 9), sum(len(w) for w in self.weeks), self.hits, self.weeks


class Search:
    def __init__(self, board: Board, positions: dict, info: dict, in_pool, settings: Settings,
                 kept_free: int | None = None):
        """kept_free (step 6b.1): week 0 is a Wildcard or Free Hit week. The free transfers at the next deadline are
        then kept_free (the saved ones, with no new one: step 1.8's rule), and week 0 costs no hit."""
        self.board, self.pos, self.info, self.s = board, positions, info, settings
        self.kept_free = kept_free
        self.n_weeks = len(board.gameweeks)
        self.cache: dict = {}
        self.pool = {}
        for q in POSITIONS:
            ids = sorted(int(i) for i in in_pool if positions.get(i) == q and i in board.index and i in info
                         and info[i].price is not None and info[i].club is not None)
            self.pool[q] = (np.array(ids, dtype=np.int64), np.array([board.index[i] for i in ids], dtype=np.int64),
                            np.array([info[i].price for i in ids], dtype=np.int64),
                            np.array([info[i].club for i in ids], dtype=np.int64))

    # ----- one week of one squad: exact (step 6a's best 11 on xpts, scored on the mean) -----

    def week(self, squad: tuple, w: int) -> tuple[float, Lineup | None]:
        key = (squad, w)
        got = self.cache.get(key)
        if got is None:
            b = self.board
            entries = []
            for p in squad:
                r = b.index.get(p)
                entries.append(Entry(p, self.pos.get(p, ""), float(b.xpts[r, w]) if r is not None else 0.0,
                                     bool(b.playing[r, w]) if r is not None else False))
            lineup = best_eleven(entries)
            if lineup is None:
                value = float("-inf")
            else:
                value = float(sum(k * b.mean[b.index[p], w] for p, k in lineup.weights().items() if p in b.index))
            got = self.cache[key] = (value, lineup)
        return got

    def rest(self, squad: tuple, w: int) -> float:
        """The squad held for the weeks after w."""
        return float(sum(self.week(squad, x)[0] for x in range(w + 1, self.n_weeks)))

    # ----- every single move at once: fast, on xpts -----

    def _value(self, rest: list[int], q: str, x: np.ndarray, weeks: slice) -> np.ndarray:
        """The value of rest + one player at position q, for each row of x (players x weeks): over the weeks, the
        best 11 on xpts with the captain counted twice. The top k of q with him = max(top k of rest, top k-1 + x)."""
        b = self.board
        n, k = x.shape
        vals = {p: (b.xpts[b.index[p], weeks] if p in b.index else np.zeros(k)) for p in rest}
        pref = {}
        for pos in POSITIONS:
            v = [vals[p] for p in rest if self.pos.get(p) == pos]
            m = -np.sort(-np.array(v).reshape(len(v), k), axis=0)
            pref[pos] = np.vstack([np.zeros((1, k)), np.cumsum(m, axis=0)])

        def top(pos: str, count: int) -> np.ndarray:
            pq = pref[pos]
            keep = pq[count] if count < len(pq) else np.full(k, -np.inf)
            if pos != q:
                return keep[None, :]
            return np.maximum(keep[None, :], pq[count - 1][None, :] + x)

        best = np.full((n, k), -np.inf)
        for d, m_, f in FORMATIONS:
            best = np.maximum(best, top("GK", 1) + top("DEF", d) + top("MID", m_) + top("FWD", f))
        known = [vals[p] for p in rest if self.pos.get(p) in POSITIONS]
        every = np.max(np.array(known), axis=0) if known else np.full(k, -np.inf)
        return (best + np.maximum(every[None, :], x)).sum(axis=1)  # the captain: the 11's best is the squad's best

    def singles(self, squad: tuple, sell: dict, bank: int, w: int) -> list[tuple[float, int, int, int]]:
        """(gain, out, in, bank after) for every single move that fits FPL's rules at week w, the best first: the gain
        over the weeks from w on, on xpts, the new squad held. Same position, the bank, 3 per club, not in the squad."""
        weeks = slice(w, self.n_weeks)
        clubs = Counter(self.info[p].club for p in squad if p in self.info)
        out, base = [], None
        for o in squad:
            s, q = sell.get(o), self.pos.get(o)
            if s is None or q not in self.pool or o not in self.info:
                continue
            ids, rows, price, club = self.pool[q]
            if not len(ids):
                continue
            budget = bank + s
            counts = clubs.copy()
            counts[self.info[o].club] -= 1
            full = [c for c, n in counts.items() if n >= M.MAX_PER_CLUB]
            ok = (price <= budget) & ~np.isin(ids, np.array(squad)) & ~np.isin(club, np.array(full, dtype=np.int64))
            if not ok.any():
                continue
            rest = [p for p in squad if p != o]
            if base is None:
                own = self.board.xpts[self.board.index[o], weeks] if o in self.board.index else np.zeros(
                    self.n_weeks - w)
                base = float(self._value(rest, q, own[None, :], weeks)[0])
            gains = self._value(rest, q, self.board.xpts[rows[ok]][:, weeks], weeks) - base
            out.extend((float(g), o, int(i), int(budget - p)) for g, i, p in zip(gains, ids[ok], price[ok]))
        out.sort(key=lambda t: (-t[0], -t[3], t[1], t[2]))
        return out

    # ----- the beam -----

    def sets(self, node: Node, w: int) -> list[tuple]:
        """This week's options for one plan: hold, the best singles, and sets of 2 to max_moves of the best singles."""
        found = self.singles(node.squad, node.sell, node.bank, w)
        options = [()] + [((o, i),) for _, o, i, _ in found[:self.s.singles]]
        pool = found[:self.s.pair_pool]
        clubs = Counter(self.info[p].club for p in node.squad if p in self.info)
        for size in range(2, self.s.max_moves + 1):
            for combo in itertools.combinations(pool, size):
                outs, ins = {c[1] for c in combo}, {c[2] for c in combo}
                if len(outs) < size or len(ins) < size:
                    continue
                if node.bank + sum(node.sell[o] for o in outs) - sum(self.info[i].price for i in ins) < 0:
                    continue
                counts = clubs.copy()
                for o in outs:
                    counts[self.info[o].club] -= 1
                for i in ins:
                    counts[self.info[i].club] += 1
                if max(counts.values()) > M.MAX_PER_CLUB:
                    continue
                options.append(tuple(sorted((c[1], c[2]) for c in combo)))
        return options

    def extend(self, node: Node, moves: tuple, w: int) -> Node:
        squad, sell, bank = list(node.squad), dict(node.sell), node.bank
        for o, i in moves:
            bank += sell.pop(o) - self.info[i].price
            squad[squad.index(o)] = i
            sell[i] = self.info[i].price  # bought at today's price; prices stay as now over the horizon
        hit, free = self.after(node.free, len(moves), w)
        key = tuple(sorted(squad))
        banked = node.banked + self.week(key, w)[0] - hit
        return Node(node.weeks + (moves,), key, sell, bank, free, node.hits + hit, banked, banked + self.rest(key, w))

    def after(self, free: int, used: int, w: int) -> tuple[int, int]:
        """(the hit of week w's moves, the free transfers at the next deadline). Step 6b.1: a Wildcard or Free Hit in
        week 0 costs no hit and keeps the saved free transfers, with no new one."""
        if w == 0 and self.kept_free is not None:
            return 0, self.kept_free
        return hit_points(free, used), next_free(free, used)

    def prune(self, children: list[Node]) -> list[Node]:
        """The beam best plans, plus the best plan for each count of free transfers and "hold so far"."""
        ranked = sorted(children, key=Node.order)
        keep = ranked[:self.s.beam]
        seen = {id(n) for n in keep}
        by_free = {}
        for n in ranked:
            by_free.setdefault(n.free, n)
        held = [n for n in ranked if not any(n.weeks)][:1]
        for n in list(by_free.values()) + held:
            if id(n) not in seen:
                keep.append(n)
                seen.add(id(n))
        return sorted(keep, key=Node.order)

    def run(self, root: Node, first_fixed: bool) -> list[Node]:
        nodes = [root]
        for w in range(self.n_weeks):
            best: dict = {}
            for node in nodes:
                options = [()] if first_fixed and w == 0 else self.sets(node, w)
                for moves in options:
                    child = self.extend(node, moves, w)
                    k = child.key()
                    if k not in best or child.order() < best[k].order():
                        best[k] = child
            nodes = self.prune(list(best.values()))
        return nodes

    # ----- a plan, week by week, and its points per draw -----

    def replay(self, squad: list[int], sell: dict, bank: int, free: int | None, weeks: tuple) -> list[Week]:
        squad, sell, out = list(squad), dict(sell), []
        f = 0 if free is None else free
        for w, moves in enumerate(weeks):
            for o, i in moves:
                bank += sell.pop(o) - self.info[i].price
                squad[squad.index(o)] = i
                sell[i] = self.info[i].price
            hit, after = self.after(f, len(moves), w)
            value, lineup = self.week(tuple(sorted(squad)), w)
            out.append(Week(self.board.gameweeks[w], tuple(moves), None if free is None and w == 0 else f, hit, bank,
                            lineup, value, w == 0))
            f = after
        return out

    def per_draw(self, weeks: list[Week]):
        """The plan's points in each draw (or its expected points, with no draws), minus hits."""
        b = self.board
        if b.draws is None:
            return sum(x.expected for x in weeks) - sum(x.hit for x in weeks)
        total = np.zeros(b.draws.shape[2], dtype=np.int64)
        for w, x in enumerate(weeks):
            for p, k in x.lineup.weights().items():
                if p in b.index:
                    total += k * b.draws[b.index[p], w]
            total -= x.hit
        return total


# ---------- the decision ----------

def rank(cands: list[Candidate], n: int, tie: float = M.TIE) -> list[Candidate]:
    """Step 6a's rule (moves.rank) for plans: each place goes to the plan with the highest expected gain; a plan
    within `tie` points of it takes the place if this week's price signal is stronger, then if it leaves more money."""
    left = sorted(cands, key=lambda c: (-c.gain, c.weeks))
    out = []
    while left and len(out) < n:
        group = [c for c in left if c.gain >= left[0].gain - tie - 1e-9]
        pick = min(group, key=lambda c: (-c.signal, -c.bank_after, -c.gain, c.weeks))
        out.append(pick)
        left.remove(pick)
    return out


@dataclass(frozen=True)
class Margin:
    min_share: float | None  # None: FPL's numbers (no draws): the gain must be above 0
    min_gain: float
    hit_min_share: float | None
    hit_min_gain: float

    def beats_hold(self, c: Candidate) -> bool:
        """c against "hold every week": the hit margin if c takes a hit in any week, else step 6a's margin."""
        share, gain = (self.hit_min_share, self.hit_min_gain) if c.hits > 0 else (self.min_share, self.min_gain)
        if c.share is None or share is None:
            return c.gain > EPS and c.gain + 1e-12 >= gain
        return c.share + 1e-12 >= share and c.gain + 1e-12 >= gain

    def passes(self, c: Candidate) -> bool:
        """(a) the whole plan beats hold every week; (b) a plan that moves this week: this week's moves alone, then
        hold, beat it too (the hit margin if this week's moves take a hit)."""
        if not self.beats_hold(c):
            return False
        now = c.this_week
        return now is None or self.beats_hold(now)


def margin(settings: Settings) -> Margin:
    return Margin(settings.min_share, settings.min_gain, settings.hit_min_share, settings.hit_min_gain)


def fpl_margin(settings: Settings) -> Margin:
    """FPL's numbers: the gain only (step 6a.1's fpl_min_gain; with a hit, hit_min_gain)."""
    return Margin(None, settings.fpl_min_gain, None, settings.hit_min_gain)


def search(board: Board, squad: list[int], positions: dict, selling: dict, bank: int | None, free: int | None,
           info: dict, in_pool, settings: Settings, rule: Margin, singles: list[Candidate] | None = None,
           marks: dict | None = None, first_fixed: bool = False, kept_free: int | None = None) -> Plan:
    """The plan for a squad on a board. free: free transfers at this deadline (None with first_fixed: a first squad,
    with 1 at the next deadline). singles: step 6a's single moves as plans (None: worked out here, exactly).
    bank None or no in player: hold every week. kept_free (step 6b.1, with first_fixed): this week is a Wildcard or a
    Free Hit: the squad given is this week's squad, and the next deadline has kept_free free transfers."""
    marks = marks or {}
    s = Search(board, positions, info, in_pool if bank is not None else (), settings, kept_free)
    sell = {p: selling.get(p) for p in squad}  # None: unknown, he cannot be sold (step 6a's rule)
    start_free = 0 if free is None else free
    root_squad = tuple(sorted(squad))
    first_value, first_lineup = s.week(root_squad, 0)
    if first_lineup is None:
        return Plan(NO_LINEUP, settings=_used(settings))
    n = s.n_weeks
    hold_weeks = ((),) * n
    hold = s.replay(squad, sell, bank or 0, free, hold_weeks)
    hold_total = s.per_draw(hold)
    cands: dict = {}
    if bank is not None and any(len(ids) for ids, *_ in s.pool.values()):
        root = Node((), root_squad, dict(sell), bank, start_free, 0, 0.0, s.rest(root_squad, -1))
        nodes = s.run(root, first_fixed)
        for node in nodes:
            if not any(node.weeks):
                continue
            weeks = s.replay(squad, sell, bank, free, node.weeks)
            total = s.per_draw(weeks)
            gain = total - hold_total
            share = None if board.draws is None else float((gain > 0).mean())
            signal = sum(int(marks.get(o) == M.FALL) + int(marks.get(i) == M.RISE) for o, i in node.weeks[0])
            cands[node.weeks] = Candidate(node.weeks, float(np.mean(gain)), share, sum(x.hit for x in weeks), signal,
                                          weeks[0].bank, runs=_runs(board, gain))
        if singles is None and not first_fixed:
            for _, o, i, after in s.singles(root_squad, root.sell, bank, 0):
                weeks = (((o, i),),) + ((),) * (n - 1)
                if weeks in cands:
                    continue
                plan = s.replay(squad, sell, bank, free, weeks)
                gain = s.per_draw(plan) - hold_total
                share = None if board.draws is None else float((gain > 0).mean())
                signal = int(marks.get(o) == M.FALL) + int(marks.get(i) == M.RISE)
                cands[weeks] = Candidate(weeks, float(np.mean(gain)), share, sum(x.hit for x in plan), signal, after,
                                         runs=_runs(board, gain))
    for c in singles or []:
        cands[c.weeks] = c  # step 6a's own numbers (the same draws): its move is judged exactly as 6a judged it
    alone: dict = {}  # this week's moves -> "these moves, then hold" (rule b)
    for key, c in list(cands.items()):
        if not c.now or not any(c.weeks[1:]):
            continue  # holds this week, or has no later move: it is its own `alone`
        got = alone.get(c.now)
        if got is None:
            weeks = (c.now,) + ((),) * (n - 1)
            got = cands.get(weeks)  # step 6a's single move, or a plan the beam kept
            if got is None:
                plan = s.replay(squad, sell, bank, free, weeks)
                gain = s.per_draw(plan) - hold_total
                share = None if board.draws is None else float((gain > 0).mean())
                got = Candidate(weeks, float(np.mean(gain)), share, sum(x.hit for x in plan), c.signal, plan[0].bank,
                                runs=_runs(board, gain))
            alone[c.now] = got
        cands[key] = replace(c, alone=got)
    allc = list(cands.values())
    out = Plan(HOLD, settings=_used(settings), plans=len(allc))
    if not allc:
        out.status = NO_MOVE
        out.followed = _hold_every_week(board, hold_weeks, bank)
        out.weeks = hold
        return out
    passing = [c for c in allc if rule.passes(c)]
    out.best = rank(allc, 1)[0]
    if passing:
        out.chosen = rank(passing, 1)[0]
        out.followed = out.chosen
        out.status = MOVE if out.chosen.now else SAVE
    else:
        held = [c for c in allc if not c.now]
        zero = _hold_every_week(board, hold_weeks, bank)
        out.followed = rank(held, 1)[0] if held and rank(held, 1)[0].gain > 0 else zero
    out.weeks = s.replay(squad, sell, bank, free, out.followed.weeks)
    return out


def _runs(board: Board, gain) -> tuple | None:
    """Step 11a: the 10 runs of a plan's gain per draw (runs.py). None: no draws (FPL's numbers)."""
    return None if board.draws is None else R.runs(gain)


def _hold_every_week(board: Board, hold_weeks: tuple, bank: int | None) -> Candidate:
    """"Hold every week" against itself: a gain of 0 in every draw, so better in 0 of 10 and 10 runs at 0."""
    zero = None if board.draws is None else np.zeros(board.draws.shape[2])
    return Candidate(hold_weeks, 0.0, None if board.draws is None else 0.0, 0, 0, bank or 0, runs=_runs(board, zero))


def _used(settings: Settings) -> dict:
    d = settings.to_dict()
    return {k: d[k] for k in PLAN_SETTINGS}


# ---------- the two front doors: our numbers (with draws) and FPL's numbers ----------

def make(squad: A.Squad, players, rows, made_for: int | None, engine_settings, settings: Settings,
         price_marks: dict | None = None, not_buyable=frozenset(), first_squad: bool = False) -> Plan:
    """The plan for your squad (or the model team's) on our numbers. Step 6a's advice comes with it, on the same draws.
    first_squad: a squad picked at this deadline (the model team's first): no move this week, 1 free transfer next."""
    if made_for is None:
        return Plan(NO_LINEUP, advice=A.no_gameweek(squad, settings), settings=_used(settings), problem=A.NO_GAMEWEEK)
    sq = replace(squad, free_transfers=1) if first_squad else squad
    prep = A.prepare(sq, players, rows, made_for, engine_settings, settings, not_buyable)
    return make_prepared(prep, squad, settings, price_marks, first_squad)


def make_prepared(prep: A.Prepared, squad: A.Squad, settings: Settings, price_marks: dict | None = None,
                  first_squad: bool = False) -> Plan:
    """make() on prepared draws (step 6b.1: the chips prepare every player's draws, then plan on them)."""
    sq = replace(squad, free_transfers=1) if first_squad else squad
    if first_squad:
        advice, singles = None, []
    else:
        advice, found = A.advise_prepared(prep, sq, settings, price_marks)
        if advice.lineup is None:
            return Plan(NO_LINEUP, advice=advice, settings=_used(settings), problem=advice.problem)
        n = len(prep.gameweeks)
        singles = [Candidate((((m.out_id, m.in_id),),) + ((),) * (n - 1), m.gain, m.share, 0, m.signal,
                             M.tenths(m.bank_after), runs=m.runs) for m in found]
    board = Board.of_points(prep.points)
    pool = {i for _, i, _ in prep.candidates}
    free = None if first_squad else squad.free_transfers
    if not first_squad and advice.status == A.NO_MOVE:
        pool = set()  # step 6a's reason (no bank, no free transfer, no move fits) holds for the plan too
    plan = search(board, prep.ids, prep.positions, prep.selling, prep.bank, free, prep.info, pool, settings,
                  margin(settings), singles, price_marks, first_squad)
    plan.advice = advice
    this_week(plan, prep.points)
    if advice is not None and advice.status == A.NO_MOVE:
        plan.status, plan.problem = NO_MOVE, advice.problem
    elif plan.status == NO_LINEUP:
        plan.problem = A.NO_ELEVEN.format(n=sum(p not in prep.info for p in prep.ids))
    return plan


def this_week(plan: Plan, pts: Points) -> None:
    """The page's numbers for this gameweek on the same draws: each player's expected points, and "better in N of 10"
    for the captain of the 11 after the moves against its vice (step 6a's rule)."""
    plan.xpts = {p: float(pts.xpts[pts.row(p), 0]) for p in pts.players} if pts.gameweeks else {}
    lu = plan.lineup
    if lu is not None and pts.gameweeks and lu.captain in pts.index and lu.vice in pts.index:
        c, v = pts.draws[pts.row(lu.captain), 0], pts.draws[pts.row(lu.vice), 0]
        plan.captain_share = float((c >= v).mean())


def on_numbers(squad: list[int], selling: dict, bank: int | None, free: int | None, info: dict, buyable: set,
               values: dict, playing: set, gameweek: int, settings: Settings, first_squad: bool = False) -> Plan:
    """The plan on one number per player for one gameweek (FPL's ep_next): no draws, horizon 1, so it never saves a
    transfer on purpose. selling and bank in £0.1m. Price breaks no tie: money only (step 6a.1's choice 3)."""
    cands = [] if bank is None or first_squad or free is None else M.candidates(squad, selling, bank, info, buyable)
    pool = {i for _, i, _ in cands}
    positions = {p: info[p].position for p in set(squad) | pool if p in info}
    board = Board.of_numbers(values, playing, gameweek, set(squad) | pool)
    plan = search(board, list(squad), positions, selling, bank, free, info, pool,
                  replace(settings, horizon=1), fpl_margin(settings), None, None, first_squad)
    if plan.status == NO_MOVE and not first_squad:
        plan.problem = A.NO_FIT
    return plan
