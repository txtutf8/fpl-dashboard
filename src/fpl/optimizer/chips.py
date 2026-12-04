"""Step 6b.1: the chips. The step file is docs/steps/step-6b.1-chips.md. Design rules: docs/steps/step-6-optimizer.md.

For your team and the model team, decide each week whether to play a chip (Wildcard, Free Hit, Bench Boost, Triple
Captain), and plan the week of each chip left. Four stages, on step 6b's draws:
1. Step 6b's plan without chips (plan.py), on the draws of every player you can buy, so a Free Hit or Wildcard squad
   is scored on the same draws.
2. Each chip's value in each week of its set, against that plan (points per draw):
   | Triple Captain | the captain's points once more (the vice's, if the captain has no match that week) |
   | Bench Boost | the four bench players' points |
   | Free Hit | the best 11 and captain of a fresh squad for that week alone, minus the plan's 11 and captain. Budget: |
   |          | the squad's selling value plus the bank (a player you own costs his selling price). Later weeks do not change |
   | Wildcard | this week only: the best plan from a fresh squad made now (fresh.py on the horizon, then step 6b's plan |
   |          | from it), minus the plan without chips, over the horizon |
   Weeks beyond the horizon (inside the set): Triple Captain and Bench Boost from the projections' means, on the
   plan's last squad. Free Hit and Wildcard count as good as their best later week inside the horizon (this week left
   out), a hair less (FAR_HAIR), so they wait for a week like it, and a week inside the horizon keeps the chip.
   Why this week is left out: with it, a Free Hit in a blank this week, or a Wildcard (valued this week only), always
   ties with waiting, and plays only at its set's last deadline (step 6b.1's change 1, accepted in the pull request).
   Speed: a week's Free Hit search is skipped when a quick upper bound (the best 11 of all players on the means, no
   budget, minus the plan's 11) cannot reach chip_min_gain. At a Free Hit's last deadline this week is never skipped.
3. The chips left to weeks: one chip per week, no Free Hit in two weeks in a row (also the last of one set and the
   first of the next, and the week after a Free Hit you played), each chip only inside its set's window. The best
   assignment by expected points: a search over the weeks (few chips, few weeks: every assignment is tried).
   A tie goes to the later week (decide late).
4. This week: "chip now" (the best assignment that plays that chip this week) against "wait" (the best assignment with
   no chip this week), on the same draws. Weeks beyond the horizon add their mean to every draw. A chip plays if it
   beats waiting by the margin: better in chip_min_share of the draws and chip_min_gain points or more (a Wildcard:
   wildcard_min_share and wildcard_min_gain). At a chip's last deadline (its set ends there) the margin does not apply:
   it plays if it gains more than 0. Each chip is judged: a chip that passes is not hidden by one with more gain that
   fails (step 6a's rule of 2 Dec 2026). Of the chips that pass, the one with the most expected gain plays.
Effects: a Wildcard or Free Hit replaces this week's moves with the new squad, with no hit; the next deadline keeps the
saved free transfers, with no new one (step 1.8's rule; FPL's help: "any saved free transfers are retained for the
following Gameweek"). After a Free Hit the squad returns. Triple Captain and Bench Boost keep the plan's moves.

Limits (written down):
- The plan does not change its moves to set up a chip (for example, buy a double-gameweek player before a Triple
  Captain). One search for the plan and the chips is tuning work.
- The chip values stand on the plan without chips: after a Wildcard now, the later Triple Captain and Bench Boost keep
  their values on the old plan.
- A Wildcard is valued this week only: a Wildcard later inside the horizon is not looked at.
- Inside a draw, a captain who plays 0 minutes scores 0 there: the draws hold points, not minutes. The vice gets the
  Triple Captain only when the captain has no match that week (as step 6a's x2).

Sphere 2 (model and optimizer): it reads the model's numbers and changes none of them. It never reads FPL: the chips
left come in as an argument (your team: step 1.8; the model team: its own files and FPL's chip windows).
Money counts in FPL's unit, £0.1m, as whole numbers.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from functools import lru_cache

import numpy as np
import pandas as pd

from src.fpl.model.points import engine

from . import advice as A
from . import fresh as F
from . import moves as M
from . import plan as PL
from . import runs as R
from .lineup import Entry, Lineup, best_eleven
from .settings import LAST_GAMEWEEK, Settings

WILDCARD, FREE_HIT, BENCH_BOOST, TRIPLE_CAPTAIN = "wildcard", "freehit", "bboost", "3xc"  # FPL's names
ORDER = (WILDCARD, FREE_HIT, BENCH_BOOST, TRIPLE_CAPTAIN)
NAMES = {WILDCARD: "Wildcard", FREE_HIT: "Free Hit", BENCH_BOOST: "Bench Boost", TRIPLE_CAPTAIN: "Triple Captain"}
TAGS = {WILDCARD: "WC", FREE_HIT: "FH", BENCH_BOOST: "BB", TRIPLE_CAPTAIN: "TC"}
SQUAD_CHIPS = (WILDCARD, FREE_HIT)  # a new squad this week: no hit; the saved free transfers are kept, no new one
CHIP_SETTINGS = ("chip_min_share", "chip_min_gain", "wildcard_min_share", "wildcard_min_gain")
EPS = 1e-9
FAR_HAIR = 1e-6  # a Free Hit or Wildcard beyond the horizon: its best later week inside it, less this

PLAY, NO_CHIP, NONE_LEFT = "play", "no chip", "none left"  # this week's decision
NOW, PLANNED, LATER, HOLD, NOT_PLANNED = "now", "planned", "later", "hold", "not planned"  # a chip's planned week


def name(chip: str) -> str:
    return NAMES.get(chip, chip)


def tag(chip: str) -> str:
    return TAGS.get(chip, chip[:2].upper())


# ---------- the chips left ----------

@dataclass(frozen=True)
class Chip:
    """One chip you can still play: FPL's name, its set's first and last gameweek, and the set's number (1, 2, by the
    last gameweek)."""
    name: str
    start: int
    stop: int
    set: int = 1

    @property
    def label(self) -> str:
        return name(self.name)


@dataclass(frozen=True)
class Left:
    """The chips you can still play, and the gameweek of your last Free Hit (no Free Hit the week after it)."""
    chips: tuple = ()
    free_hit_last: int | None = None


def windows(table: pd.DataFrame) -> list[Chip]:
    """FPL's chip windows (name, start, stop: the deadline copy's `chips` list, step 2's load.chips) as chips, each with
    its set: 1 for the earliest last gameweek, 2 for the next. Not written in the code: 2027/28 can change them."""
    if table is None or table.empty:
        return []
    rows = [(str(n), int(a), int(b)) for n, a, b in zip(table["name"], table["start"], table["stop"])
            if pd.notna(n) and pd.notna(a) and pd.notna(b)]
    stops = sorted({b for _, _, b in rows})
    rank = {c: i for i, c in enumerate(ORDER)}
    rows.sort(key=lambda r: (r[2], rank.get(r[0], len(ORDER)), r[0], r[1]))
    return [Chip(n, a, b, stops.index(b) + 1) for n, a, b in rows]


def _taken(chips: list[Chip], played: list[tuple[str, int]]) -> dict[int, int]:
    """chip index -> the gameweek it was played. A played chip counts once, in the first window of its name that
    holds its gameweek (step 1.8's rule)."""
    taken: dict[int, int] = {}
    for chip, g in sorted(played, key=lambda x: (x[1], x[0])):
        for i, c in enumerate(chips):
            if i not in taken and c.name == chip and c.start <= g <= c.stop:
                taken[i] = int(g)
                break
    return taken


def left_of(chips: list[Chip], played: list[tuple[str, int]], gameweek: int) -> Left:
    """The chips left at a deadline: every window that has not ended before it, minus the chips played."""
    taken = _taken(chips, played)
    fh = [g for c, g in played if c == FREE_HIT]
    return Left(tuple(c for i, c in enumerate(chips) if i not in taken and c.stop >= gameweek),
                max(fh) if fh else None)


def status(chips: list[Chip], played: list[tuple[str, int]], next_gameweek: int) -> list[dict]:
    """One row per set and chip (step 1.8's shape): set, name, start, stop, status ("used", "left", "ended") and
    used_in. A chip not played by its set's last gameweek has ended."""
    taken = _taken(chips, played)
    out = []
    for i, c in enumerate(chips):
        state = "used" if i in taken else ("ended" if next_gameweek > c.stop else "left")
        out.append({"set": c.set, "name": c.name, "start": c.start, "stop": c.stop, "status": state,
                    "used_in": taken.get(i)})
    return out


# ---------- what the decision gives ----------

@dataclass(frozen=True)
class Planned:
    """A chip left and its planned week: NOW (this week), PLANNED (a later week inside the horizon), LATER (a Triple
    Captain or Bench Boost beyond the horizon), HOLD (a Free Hit or Wildcard: it waits) or NOT_PLANNED (no week gains
    anything: lost at its set's end if nothing changes)."""
    chip: Chip
    gameweek: int | None
    kind: str


@dataclass(frozen=True)
class Option:
    """One way to play the chips left, judged against waiting on the same draws."""
    chip: Chip | None  # the chip played this week (None: wait)
    weeks: tuple  # per chip left (Left's order): the gameweek it plays, or None
    expected: float  # the assignment's expected chip points (the means)
    gain: float = 0.0  # against waiting: the mean over the draws
    share: float | None = None  # the share of draws with a gain above 0
    last: bool = False  # this chip's set ends at this deadline: the margin does not apply
    passes: bool = False
    runs: tuple | None = None  # step 11a: the 10 runs of the gain against waiting (runs.py); None: no draws

    @property
    def better_in(self) -> int | None:
        return None if self.share is None else int(np.floor(10 * self.share + 1e-9))


@dataclass
class Chips:
    """The chips' decision at one deadline."""
    status: str  # PLAY, NO_CHIP or NONE_LEFT
    gameweek: int | None
    left: tuple = ()  # Chip: the chips left at this deadline
    chip: Chip | None = None  # this week's chip
    chosen: Option | None = None  # the option played (PLAY), else waiting
    best: Option | None = None  # the chip now with the most expected gain, also when it fails the margin
    options: list = field(default_factory=list)  # Option: each chip that can play this week
    planned: list = field(default_factory=list)  # Planned: each chip left
    values: dict = field(default_factory=dict)  # (chip name, gameweek) -> expected value against the plan
    skipped: list = field(default_factory=list)  # gameweeks whose Free Hit search the upper bound skipped
    horizon: list = field(default_factory=list)
    settings: dict = field(default_factory=dict)
    captain: int | None = None  # this week's Triple Captain: the captain, or the vice when the captain has no match
    returns_to: int | None = None  # a Free Hit now: the squad returns at this gameweek's deadline
    sets: list = field(default_factory=list)  # per set that ends inside the horizon with chips left: {set, stop, left}

    @property
    def plays(self) -> bool:
        return self.status == PLAY and self.chip is not None


# ---------- stage 2 and 3: values and the assignment ----------

def _per_draw(lineup: Lineup, board: PL.Board, w: int, n: int) -> np.ndarray:
    """The 11's points in each draw of week w: the captain twice, the bench not at all."""
    total = np.zeros(n, dtype=np.int64)
    for p, k in lineup.weights().items():
        if p in board.index:
            total += k * board.draws[board.index[p], w]
    return total


def _row(board: PL.Board, p: int, w: int, n: int) -> np.ndarray:
    return board.draws[board.index[p], w].astype(np.int64) if p in board.index else np.zeros(n, dtype=np.int64)


def _entries(players, positions: dict, board: PL.Board, w: int, mean: bool = False) -> list[Entry]:
    out = []
    for p in players:
        r = board.index.get(p)
        x = 0.0 if r is None else float(board.mean[r, w] if mean else board.xpts[r, w])
        out.append(Entry(p, positions.get(p, ""), x, bool(board.playing[r, w]) if r is not None else False))
    return out


def captain_of(lineup: Lineup, playing) -> int:
    """The Triple Captain's player: the captain, or the vice when the captain has no match (FPL: "The triple points
    bonus will be passed to your vice-captain")."""
    return lineup.captain if playing(lineup.captain) else lineup.vice


def squad_moves(before: list[int], after: list[int], positions: dict) -> tuple:
    """A Free Hit or Wildcard as moves: the players out and in, paired by position (lower IDs first)."""
    outs = [p for p in before if p not in set(after)]
    ins = [p for p in after if p not in set(before)]
    pairs = []
    for q in ("GK", "DEF", "MID", "FWD", ""):
        o = sorted(p for p in outs if positions.get(p, "") == q)
        i = sorted(p for p in ins if positions.get(p, "") == q)
        pairs += list(zip(o, i))
    return tuple(pairs)


@dataclass
class SquadChip:
    """A Free Hit or Wildcard squad: the 15, the bank after it (£0.1m), each player's cost (£0.1m: his selling price
    if he was in the squad, else his price) and the week's lineup."""
    squad: list
    bank: int
    cost: dict
    lineup: Lineup | None = None
    plan: PL.Plan | None = None  # a Wildcard: step 6b's plan from the new squad


class Chooser:
    """Stages 2 to 4 on one board. board: step 6b's draws for the horizon (every player you can buy and your 15).
    plan: step 6b's plan without chips on that board. squad, selling, bank, free: your team at this deadline (£0.1m).
    far: gameweek -> the plan's last squad's entries beyond the horizon (expected points; Triple Captain and Bench
    Boost there). first_squad: a squad picked at this deadline (no Free Hit or Wildcard this week)."""

    def __init__(self, board: PL.Board, plan: PL.Plan, squad: list[int], positions: dict, info: dict, buyable: set,
                 selling: dict, bank: int | None, free: int | None, left: Left, settings: Settings,
                 far: dict | None = None, first_squad: bool = False, in_pool=(), marks: dict | None = None):
        self.board, self.plan, self.squad, self.pos, self.info = board, plan, list(squad), positions, info
        self.buyable, self.selling, self.bank, self.free, self.left, self.s = buyable, selling, bank, free, left, settings
        self.far = far or {}
        self.first_squad, self.in_pool, self.marks = first_squad, set(in_pool), marks
        self.gws = list(board.gameweeks)
        self.n = board.draws.shape[2]
        self.search = PL.Search(board, positions, info, (), settings)
        self.free_hit: dict[int, SquadChip] = {}  # week index -> the Free Hit squad
        self.wildcard: SquadChip | None = None
        self.skipped: list[int] = []

    # ----- stage 2: each chip's value in each week -----

    def _in_window(self, chip: str, g: int) -> bool:
        return any(c.name == chip and c.start <= g <= c.stop for c in self.left.chips)

    def _week_squad(self, w: int) -> tuple[list[int], int]:
        """The squad and the bank entering week w (before its moves): the plan's squad after week w-1."""
        if w == 0:
            return list(self.squad), self.bank
        lu, prev = self.plan.weeks[w - 1].lineup, self.plan.weeks[w - 1]
        return list(lu.starters) + list(lu.bench), prev.bank

    def _costs(self, squad: list[int]) -> tuple[dict, list] | None:
        """(cost per player, the pool): a player in the squad costs his selling price (a player the plan bought: his
        price), the others their price now. None when a selling price is unknown (the budget is then unknown)."""
        cost = {}
        for p in squad:
            s = self.selling.get(p) if p in self.squad else (self.info[p].price if p in self.info else None)
            if s is None:
                return None
            cost[p] = int(s)
        pool = []
        for p in sorted(set(self.board.index) & (set(self.buyable) | set(squad))):
            i = self.info.get(p)
            if i is None or i.position not in F.QUOTA or i.club is None or (i.price is None and p not in cost):
                continue
            cost.setdefault(p, i.price)
            pool.append(p)
        return cost, pool

    def _fresh(self, squad: list[int], bank: int, weeks: list[int]) -> SquadChip | None:
        """A fresh squad within the squad's selling value plus the bank, on xpts over the weeks given."""
        if bank is None:
            return None
        got = self._costs(squad)
        if got is None:
            return None
        cost, pool = got
        budget = sum(cost[p] for p in squad) + bank
        b = self.board
        values = {p: np.array([b.xpts[b.index[p], w] for w in weeks], dtype=float) for p in pool}
        found = F.best_squad(pool, {p: self.info[p].position for p in pool}, {p: self.info[p].club for p in pool},
                             {p: cost[p] for p in pool}, values, budget, start=squad)
        if found is None:
            return None
        new = found[0]
        return SquadChip(new, budget - sum(cost[p] for p in new), {p: cost[p] for p in new})

    def bound(self, w: int) -> float:
        """The quick upper bound of a Free Hit in week w: the best 11 (the captain twice) of every player on the means,
        no budget, minus the plan's 11 on the means."""
        pool = [p for p in self.board.index if p in self.buyable or p in self.squad]
        top = best_eleven(_entries(pool, self.pos, self.board, w, mean=True))
        if top is None:
            return float("-inf")
        return top.expected - self.plan.weeks[w].expected

    def values(self) -> tuple[dict, dict]:
        """(arrays, means): arrays[(chip, w)] = points per draw against the plan (inside the horizon); means[(chip, g)]
        = expected points (every week, the weeks beyond the horizon too)."""
        b, n, s = self.board, self.n, self.s
        arrays, means = {}, {}
        for w, g in enumerate(self.gws):
            week = self.plan.weeks[w]
            lu = week.lineup
            if lu is None:
                continue
            playing = lambda p, w=w: p in b.index and bool(b.playing[b.index[p], w])  # noqa: E731
            if self._in_window(TRIPLE_CAPTAIN, g):
                arrays[(TRIPLE_CAPTAIN, w)] = _row(b, captain_of(lu, playing), w, n)
            if self._in_window(BENCH_BOOST, g):
                arrays[(BENCH_BOOST, w)] = sum((_row(b, p, w, n) for p in lu.bench), np.zeros(n, dtype=np.int64))
            if self._in_window(FREE_HIT, g) and not (w == 0 and (self.first_squad or self.left.free_hit_last == g - 1)):
                must = w == 0 and any(c.name == FREE_HIT and c.stop == g for c in self.left.chips)
                if not must and self.bound(w) < s.chip_min_gain:
                    self.skipped.append(g)
                else:
                    squad, bank = self._week_squad(w)
                    fh = self._fresh(squad, bank, [w])
                    if fh is not None:
                        fh.lineup = best_eleven(_entries(fh.squad, self.pos, b, w))
                        if fh.lineup is not None:
                            self.free_hit[w] = fh
                            arrays[(FREE_HIT, w)] = _per_draw(fh.lineup, b, w, n) - _per_draw(lu, b, w, n)
        if self._in_window(WILDCARD, self.gws[0]) and not self.first_squad and self.free is not None:
            wc = self._fresh(self.squad, self.bank, list(range(len(self.gws))))
            if wc is not None:
                wc.plan = self._wildcard_plan(wc)
                if wc.plan.weeks and all(x.lineup is not None for x in wc.plan.weeks):
                    self.wildcard = wc
                    arrays[(WILDCARD, 0)] = (np.asarray(self.search.per_draw(wc.plan.weeks), dtype=np.int64)
                                             - np.asarray(self.search.per_draw(self.plan.weeks), dtype=np.int64))
        for (chip, w), a in arrays.items():
            means[(chip, self.gws[w])] = float(a.mean())
        self._far(means)
        return arrays, means

    def _wildcard_plan(self, wc: SquadChip) -> PL.Plan:
        """Step 6b's plan from the Wildcard squad: this week fixed (the new squad), the saved free transfers kept for
        the next deadline, then the plan's moves."""
        selling = dict(wc.cost)
        pool = {i for _, i, _ in M.candidates(wc.squad, selling, wc.bank, self.info, self.buyable)}
        pool &= set(self.board.index)
        return PL.search(self.board, wc.squad, self.pos, selling, wc.bank, self.free, self.info, pool, self.s,
                         PL.margin(self.s), None, self.marks, first_fixed=True, kept_free=self.free)

    def _far(self, means: dict) -> None:
        """The weeks beyond the horizon: Triple Captain and Bench Boost from the means of the plan's last squad; Free
        Hit and Wildcard as good as their best later week inside the horizon (this week left out; in that chip's
        window), less FAR_HAIR. A Wildcard is valued this week only, so it has no far weeks: it plays on its margin."""
        last, first = self.gws[-1], self.gws[0]
        for g, entries in sorted(self.far.items()):
            if g <= last:
                continue
            lu = best_eleven(entries)
            if lu is None:
                continue
            x = {e.player_id: e for e in entries}
            if self._in_window(TRIPLE_CAPTAIN, g):
                means[(TRIPLE_CAPTAIN, g)] = float(x[captain_of(lu, lambda p: x[p].playing)].xpts)
            if self._in_window(BENCH_BOOST, g):
                means[(BENCH_BOOST, g)] = float(sum(x[p].xpts for p in lu.bench))
        for c in self.left.chips:
            if c.name not in SQUAD_CHIPS:
                continue
            inside = [v for (chip, g), v in means.items()
                      if chip == c.name and c.start <= g <= c.stop and first < g <= last]
            if not inside:
                continue
            for g in range(max(last + 1, c.start), min(c.stop, LAST_GAMEWEEK) + 1):
                means.setdefault((c.name, g), max(inside) - FAR_HAIR)

    # ----- stage 3: the chips left to weeks -----

    def weeks(self) -> list[int]:
        last = max([self.gws[-1]] + [c.stop for c in self.left.chips])
        return list(range(self.gws[0], min(last, LAST_GAMEWEEK) + 1))

    def assign(self, means: dict, force: int | None) -> tuple[float, tuple]:
        """The best assignment by expected points: (its expected chip points, the gameweek of each chip or None).
        force: -1 = no chip this week; c = chip c this week; None = free."""
        chips, weeks = self.left.chips, self.weeks()
        v = [[(means.get((c.name, g)) if c.start <= g <= c.stop else None) for g in weeks] for c in chips]
        fh = [c.name == FREE_HIT for c in chips]
        start_fh = self.left.free_hit_last is not None and self.left.free_hit_last == weeks[0] - 1

        @lru_cache(maxsize=None)
        def best(k: int, mask: int, prev: bool) -> tuple[float, tuple]:
            if k == len(weeks):
                return 0.0, ()
            options = [-1] + list(range(len(chips)))
            if k == 0 and force is not None:
                options = [force]
            top = None
            for c in options:
                if c == -1:
                    rest = best(k + 1, mask, False)
                    got = (rest[0], ((k, -1),) + rest[1])
                else:
                    if mask & (1 << c) or v[c][k] is None or (fh[c] and prev):
                        continue
                    rest = best(k + 1, mask | (1 << c), fh[c])
                    got = (v[c][k] + rest[0], ((k, c),) + rest[1])
                if top is None or got[0] > top[0] + 1e-12:
                    top = got
            return top if top is not None else (float("-inf"), ())

        total, path = best(0, 0, start_fh)
        at = [None] * len(chips)
        for k, c in path:
            if c >= 0:
                at[c] = weeks[k]
        return total, tuple(at)

    def per_draw(self, at: tuple, arrays: dict, means: dict) -> np.ndarray:
        """An assignment's chip points in each draw: the draws inside the horizon, the mean beyond it."""
        total = np.zeros(self.n, dtype=float)
        w_of = {g: w for w, g in enumerate(self.gws)}
        for c, g in zip(self.left.chips, at):
            if g is None:
                continue
            if g in w_of and (c.name, w_of[g]) in arrays:
                total += arrays[(c.name, w_of[g])]
            else:
                total += means[(c.name, g)]
        return total

    # ----- stage 4: this week -----

    def margin(self, chip: Chip) -> tuple[float, float]:
        s = self.s
        return (s.wildcard_min_share, s.wildcard_min_gain) if chip.name == WILDCARD else (s.chip_min_share,
                                                                                         s.chip_min_gain)

    def run(self) -> Chips:
        g0 = self.gws[0]
        out = Chips(NO_CHIP, g0, tuple(self.left.chips), horizon=list(self.gws),
                    settings={k: getattr(self.s, k) for k in CHIP_SETTINGS})
        if not self.left.chips:
            out.status = NONE_LEFT
            return out
        arrays, means = self.values()
        out.values = {k: round(v, 4) for k, v in sorted(means.items(), key=lambda kv: (kv[0][1], kv[0][0]))}
        out.skipped = sorted(self.skipped)
        _, wait_at = self.assign(means, -1)
        wait = self.per_draw(wait_at, arrays, means)
        wait_option = Option(None, wait_at, float(wait.mean()))
        for c, chip in enumerate(self.left.chips):
            if not (chip.start <= g0 <= chip.stop) or means.get((chip.name, g0)) is None:
                continue
            if chip.name == FREE_HIT and self.left.free_hit_last == g0 - 1:
                continue
            total, at = self.assign(means, c)
            if total == float("-inf"):
                continue
            gain = self.per_draw(at, arrays, means) - wait
            mean, share = float(gain.mean()), float((gain > 0).mean())
            last = chip.stop == g0
            min_share, min_gain = self.margin(chip)
            ok = mean > EPS if last else (share + 1e-12 >= min_share and mean + 1e-12 >= min_gain)
            out.options.append(Option(chip, at, float(total), mean, share, last, ok, R.runs(gain)))
        rank = {c: i for i, c in enumerate(ORDER)}
        key = lambda o: (-o.gain, rank.get(o.chip.name, len(ORDER)))  # noqa: E731
        if out.options:
            out.best = min(out.options, key=key)
        passing = [o for o in out.options if o.passes]
        if passing:
            out.chosen = min(passing, key=key)
            out.status, out.chip = PLAY, out.chosen.chip
        else:
            out.chosen = wait_option
        out.planned = self._planned(out.chosen.weeks, out.chip)
        out.sets = self._sets()
        if out.chip is not None and out.chip.name == TRIPLE_CAPTAIN:
            lu = self.plan.weeks[0].lineup
            b = self.board
            out.captain = captain_of(lu, lambda p: p in b.index and bool(b.playing[b.index[p], 0]))
        if out.chip is not None and out.chip.name == FREE_HIT:
            out.returns_to = g0 + 1 if g0 < LAST_GAMEWEEK else None
        return out

    def _planned(self, at: tuple, now: Chip | None) -> list[Planned]:
        last = self.gws[-1]
        out = []
        for c, g in zip(self.left.chips, at):
            if g is not None and g == self.gws[0] and now == c:
                kind = NOW
            elif g is not None and g <= last:
                kind = PLANNED
            elif g is not None:
                kind = HOLD if c.name in SQUAD_CHIPS else LATER
            else:
                kind = HOLD if c.name in SQUAD_CHIPS and c.stop > last else NOT_PLANNED
            out.append(Planned(c, None if kind == HOLD else g, kind))
        return out

    def _sets(self) -> list[dict]:
        """Each set that ends inside the horizon with chips left: its number, its last gameweek, the chips left and
        the deadlines left in it (this one included)."""
        out = []
        for st in sorted({c.set for c in self.left.chips}):
            chips = [c for c in self.left.chips if c.set == st]
            stop = max(c.stop for c in chips)
            if stop <= self.gws[-1]:
                out.append({"set": st, "stop": stop, "left": len(chips), "deadlines_left": stop - self.gws[0] + 1})
        return out


# ---------- the effects on the plan ----------

def apply(plan: PL.Plan, chips: Chips, chooser: Chooser) -> PL.Plan:
    """The plan after the chips' decision: a chip tag on each planned week inside the horizon; a Wildcard now: the
    Wildcard's plan; a Free Hit now: the Free Hit squad this week, then the plan from the squad that returns (this week
    held, the saved free transfers kept). With a Wildcard or Free Hit now, plan.moves are the squad's changes (no hit)
    and plan.status is the later weeks' (save, hold): read plan.chips first."""
    plan.chips = chips
    if chips.plays and chips.chip.name == WILDCARD and chooser.wildcard is not None:
        wc = chooser.wildcard
        weeks = list(wc.plan.weeks)
        weeks[0] = replace(weeks[0], moves=squad_moves(chooser.squad, wc.squad, chooser.pos), hit=0,
                           free=chooser.free)
        plan.weeks = weeks
        plan.chosen, plan.best, plan.followed, plan.status = wc.plan.chosen, wc.plan.best, wc.plan.followed, \
            wc.plan.status
    elif chips.plays and chips.chip.name == FREE_HIT and 0 in chooser.free_hit:
        fh = chooser.free_hit[0]
        back = PL.search(chooser.board, chooser.squad, chooser.pos, chooser.selling, chooser.bank, chooser.free,
                         chooser.info, chooser.in_pool, chooser.s, PL.margin(chooser.s), None, chooser.marks,
                         first_fixed=True, kept_free=chooser.free)
        expected = chooser.search.week(tuple(sorted(fh.squad)), 0)[0]
        first = PL.Week(chooser.gws[0], squad_moves(chooser.squad, fh.squad, chooser.pos), chooser.free, 0, fh.bank,
                        fh.lineup, expected, True)
        plan.weeks = [first] + list(back.weeks[1:])
        plan.chosen, plan.best, plan.followed, plan.status = back.chosen, back.best, back.followed, back.status
    tags = {p.gameweek: p.chip.name for p in chips.planned if p.kind in (NOW, PLANNED)}
    plan.weeks = [replace(w, chip=tags.get(w.gameweek)) for w in plan.weeks]
    plan.settings = {**plan.settings, **chips.settings}
    return plan


# ---------- the front doors ----------

def playable(left: Left | None, made_for: int | None) -> bool:
    return left is not None and made_for is not None and any(c.stop >= made_for for c in left.chips)


def far_entries(rows: pd.DataFrame, squad: list[int], positions: dict, gameweeks: list[int], engine_settings
                ) -> dict[int, list[Entry]]:
    """gameweek -> the squad's entries (the engine's expected points; a double adds both matches, a blank is 0 with
    no match), for the weeks beyond the horizon."""
    if not gameweeks or rows is None or rows.empty:
        return {}
    keep = rows["player_id"].astype("int64").isin(squad) & rows["gameweek"].astype("int64").isin(gameweeks)
    mine = rows[keep].reset_index(drop=True)
    scored = engine.points(mine, engine_settings) if len(mine) else mine.assign(xpts=[])
    x = scored.groupby([scored["player_id"].astype("int64"), scored["gameweek"].astype("int64")])["xpts"].sum() \
        if len(scored) else pd.Series(dtype=float)
    out = {}
    for g in gameweeks:
        out[g] = [Entry(p, positions.get(p, ""), float(x.get((p, g), 0.0)), (p, g) in x.index) for p in squad]
    return out


def make(squad: A.Squad, players, rows, made_for: int | None, engine_settings, settings: Settings,
         price_marks: dict | None = None, not_buyable=frozenset(), left: Left | None = None,
         first_squad: bool = False) -> PL.Plan:
    """Step 6b's plan with the chips: plan.chips holds the decision (None when no chip is left to play). With no
    chip left, the plan is exactly step 6b's (the same draws)."""
    if not playable(left, made_for):
        plan = PL.make(squad, players, rows, made_for, engine_settings, settings, price_marks, not_buyable,
                       first_squad)
        if left is not None and made_for is not None:
            plan.chips = Chips(NONE_LEFT, made_for)
        return plan
    left = Left(tuple(c for c in left.chips if c.stop >= made_for), left.free_hit_last)
    sq = replace(squad, free_transfers=1) if first_squad else squad
    prep = A.prepare(sq, players, rows, made_for, engine_settings, settings, not_buyable, every_player=True)
    plan = PL.make_prepared(prep, squad, settings, price_marks, first_squad)
    if plan.status == PL.NO_LINEUP or not plan.weeks or any(w.lineup is None for w in plan.weeks):
        return plan
    board = PL.Board.of_points(prep.points)
    last = plan.weeks[-1].lineup
    stop = min(max(c.stop for c in left.chips), LAST_GAMEWEEK)
    far_gws = list(range(prep.gameweeks[-1] + 1, stop + 1))
    far_squad = list(last.starters) + list(last.bench)
    far = far_entries(rows, far_squad, prep.positions, far_gws, engine_settings)
    pool = {i for _, i, _ in prep.candidates} if plan.status != PL.NO_MOVE else set()
    free = None if first_squad else squad.free_transfers
    chooser = Chooser(board, plan, prep.ids, prep.positions, prep.info, prep.buyable, prep.selling, prep.bank, free,
                      left, settings, far, first_squad, pool, price_marks)
    apply(plan, chooser.run(), chooser)
    PL.this_week(plan, prep.points)
    return plan
