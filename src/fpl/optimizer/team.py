"""Step 6a.1, chunk 1: the model team. The step file is docs/steps/step-6a.1-model-team.md.

Three virtual FPL teams play the season under FPL's rules. Each decision is saved before the deadline and never changed:
| Team | Start | Each deadline |
| model | A fresh £100m squad on our projections | Step 6b's plan: this week's moves (0 to 2, a hit if it pays) or hold, |
|       |                                           | then the best 11, captain, vice (step 6a.1 used step 6a's one move) |
| hold | The model team's first squad | Never transfers. The best 11 and captain on our projections |
| fpl | A fresh £100m squad on FPL's ep_next | The same plan on ep_next: horizon 1, margin = the gain only |
Step 6b (docs/steps/step-6b-transfer-plan.md, 3 Dec 2026): the model team and FPL's numbers follow a plan
(src/fpl/optimizer/plan.py). The file saves the whole plan; only this week's moves are made. A hit costs 4 points per
move beyond the free ones: the file holds it (`hit`) and the score takes it off. FPL publishes one gameweek, so FPL's
numbers plan with a horizon of 1: it never saves a transfer on purpose (a limit, written down).
A file of step 6a.1 (`move`, no `plan`) still reads: transfers_of() gives its move.
Step 6b.1 (docs/steps/step-6b.1-chips.md, 4 Dec 2026): the chips (src/fpl/optimizer/chips.py).
- The model team plays chips by chips.py's rules. Its chips left: FPL's windows (the deadline copy's `chips`, step 2's
  load.chips) minus the chips in its own files. It started with every chip of its first set (its first squad is not a
  Wildcard). Its first squad's week can play a Triple Captain or Bench Boost, never a Free Hit or Wildcard.
- FPL's numbers team plays the model team's chip in the same week, with its own picks on FPL's numbers: its captain,
  its bench, its own Free Hit or Wildcard squad for one gameweek (fresh.py on ep_next). Reason: FPL gives one gameweek
  of numbers, so it cannot time a chip; the same weeks keep the comparison about the numbers.
- The no-transfers team plays no chips: it is the plain baseline.
- The file adds `chip` (this week's chip or null), `chips` (per set and chip: left, used in GWnn, ended),
  `chip_decision` (the model team's: the gain against waiting, each chip's planned week), a `chip` in each plan week,
  and with a Free Hit `returns_to` (the squad, buy prices, bank and 11 that come back). The next file starts from it.
- A Wildcard or Free Hit: no hit, and the next deadline keeps the saved free transfers, with no new one (step 1.8's
  rule). Its `transfers` are the squad's changes, paired by position.
Files of step 6b (no `chip`) still read: no chip played.

The save job (src/fpl/model/points/save.py) calls run() after the projections, with the same model inputs and the same
model clock (step 3e.1): no second model run. In each deadline window (24 hours, refreshed in the last 3 hours) each team
writes data/model_team/<team>/gwNN.json. After the deadline the file is frozen.

- State: the team's own file for the deadline before (squad, buy prices, bank, free transfers). Prices now come from the
  newest player list (in the window: the collector's deadline copy).
- A missed deadline (no file saved before it): the team keeps its last squad, best 11 and captain, and gains one free
  transfer, as in FPL when you do nothing (at most 5 saved). No decision is made after a deadline.
- First deadline: a fresh squad. Start from a valid cheap squad, then make the best single swap again and again until
  no swap gains. A squad's value: over the horizon, the best 11 with the captain counted twice, and the bench at 0.1.
  Standard numpy only (no new package on the hourly jobs' path, risk R3).
FPL's rules (FPL's settings in the GW13 deadline copy, game_config.rules and element_types): £100m (squad_total_spend
1000), 15 players (2 GK, 5 DEF, 5 MID, 3 FWD), max 3 per club, one free transfer a gameweek and at most 5 saved
(1 + max_extra_free_transfers 4), a 50% sell-on fee on a price rise (transfers_sell_on_fee 0.5).
Money counts in FPL's unit, £0.1m, as whole numbers.

Step 6a.2 (docs/steps/step-6a.2-model-team-per-variant.md, 6 Dec 2026): a model team for each challenger.
- Each active variant with role "challenger" in config/variants.json gets its own team, model-<variant>
  (data/model_team/model-<variant>/gwNN.json). It plays as the model team (the same optimizer and settings, the same
  window, frozen after the deadline), on the variant's own projections: its World holds the variant's engine settings,
  so its numbers and its draws are the variant's. Its file is the model team's, with "variant": "<name>" (main's model
  team writes "variant": "main") and start_from (below).
- Start: at the first deadline it decides (from its variant's start_gameweek), from main's model team's state there:
  state_at() on main's files (squad, buy prices, bank, free transfers, chips played; after a Free Hit, the squad that
  returns). Main's decision at that same deadline does not count: one start for both. Main has no state there: a fresh
  £100m squad on the variant's numbers, as main's first squad.
- start_from (every file of a challenger's team): {"team": "model", "gameweek": main's file it started from (None for
  a fresh squad), "chips_played": main's chips before the start}. state_at() adds those chips to the team's own, so a
  chip main used before the start stays used.
- Each later deadline: the team's own newest file, as main's (a missed deadline adds a free transfer). No-transfers and
  FPL's-numbers teams stay main's only (rule 7). A variant that stops being an active challenger stops its team; its
  files stay.
- Main's three teams are unchanged: with only main active the save job writes the same files as before (a test).

Sphere 2 (model and optimizer): it reads the model's rows and its own files, and changes none of them. It imports
nothing from the tracking or the dashboard, and it never reads FPL (tests/test_spheres.py).
"""

from __future__ import annotations

import json
import math
import os
import time
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl.model.points import engine

from . import advice as A
from . import chips as C
from . import moves as M
from . import plan as PL
from . import runs as RU
from .fresh import BENCH_WEIGHT, BUDGET, MAX_SWAPS, QUOTA, SQUAD_SIZE, best_squad, cheap_squad, squad_value  # noqa: F401
from .lineup import POSITIONS, Entry, Lineup, best_eleven
from .settings import LAST_GAMEWEEK, Settings

MODEL, HOLD, FPL = "model", "hold", "fpl"
TEAMS = (MODEL, HOLD, FPL)
TEAM_NAMES = {MODEL: "Model team", HOLD: "No transfers", FPL: "FPL's numbers"}
FOLDER = "model_team"  # data/model_team/<team>/gwNN.json
MAX_FREE = 5  # free transfers saved at most: 1 + FPL's max_extra_free_transfers (4)
SELL_ON_FEE = 0.5  # FPL's transfers_sell_on_fee
HIDDEN_STATUS = "u"  # FPL hides these players: they cannot be bought (app/selectable.py has the same rule; a test)
EPS = 1e-9
NUMBERS = {MODEL: "xpts", HOLD: "xpts", FPL: "ep_next"}  # whose numbers each team uses
CHALLENGER = "model-"  # step 6a.2: a challenger's team is model-<variant> (variant names: a-z, 0-9 and hyphens)

FIRST_SQUAD, MOVE, HOLD_STATUS, NO_MOVE, NO_TRANSFERS = "first squad", "move", "hold", "no move", "no transfers"


# ---------- money ----------

def selling_price(buy: int, now: int, fee: float = SELL_ON_FEE) -> int:
    """FPL's selling price in £0.1m. At or below the buy price: the price now. Above: the buy price plus half the
    rise, rounded down to £0.1m (the same rule as step 1.8's src/fpl/team/compute.py; the optimizer does not import
    sphere 1's FPL reader)."""
    if now <= buy:
        return int(now)
    return int(buy + math.floor((now - buy) * (1 - fee) + 1e-9))


def pounds(tenths: int | None) -> float | None:
    return None if tenths is None else round(tenths / 10, 1)


def _iso(when) -> str:
    return pd.Timestamp(when).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------- step 6a.2: the challengers' teams ----------

def challenger_team(variant: str) -> str:
    """The team (and its folder) of a challenger variant: model-<variant>."""
    return f"{CHALLENGER}{variant}"


def is_challenger(team: str) -> bool:
    return str(team).startswith(CHALLENGER)


def variant_of(team: str) -> str | None:
    """The variant of a challenger's team; None for main's three teams."""
    return str(team)[len(CHALLENGER):] if is_challenger(team) else None


def kind(team: str) -> str:
    """How a team plays: a challenger's team plays as the model team."""
    return MODEL if is_challenger(team) else team


def team_name(team: str) -> str:
    """"Model team", "No transfers", "FPL's numbers", or "Challenger <variant>"."""
    return TEAM_NAMES.get(team) or f"Challenger {variant_of(team)}"


def challenger_folders(data_dir: Path) -> list[str]:
    """Every challenger team with a folder in data/model_team/, active or not."""
    folder = Path(data_dir) / FOLDER
    return sorted(p.name for p in folder.iterdir() if p.is_dir() and is_challenger(p.name)) if folder.is_dir() else []


def active_challengers(variants_file: Path | None = None) -> dict[str, object]:
    """team -> its Variant, for each active variant with role "challenger" in config/variants.json."""
    from src.fpl.model.points import variants
    return {challenger_team(v.name): v for v in variants.active(variants_file) if v.role == "challenger"}


# ---------- files ----------

def team_dir(team: str, data_dir: Path) -> Path:
    return Path(data_dir) / FOLDER / team


def file_path(team: str, gameweek: int, data_dir: Path) -> Path:
    return team_dir(team, data_dir) / f"gw{gameweek:02d}.json"


def read_files(team: str, data_dir: Path) -> dict[int, dict]:
    """gameweek -> the saved decision of one team. Raises ValueError for a file that cannot be read."""
    out = {}
    folder = team_dir(team, data_dir)
    for path in sorted(folder.glob("gw*.json")) if folder.is_dir() else []:
        digits = path.stem[2:]
        if not digits.isdigit():
            continue
        try:
            out[int(digits)] = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as err:
            raise ValueError(f"{team}/{path.name} cannot be read ({err})") from err
    return out


def proven(decision: dict) -> bool:
    """The file proves it was saved before its deadline (saved_at < deadline_time, both in the file)."""
    try:
        return pd.Timestamp(decision["saved_at"]) < pd.Timestamp(decision["deadline_time"])
    except (KeyError, TypeError, ValueError):
        return False


def decisions(team: str, data_dir: Path) -> dict[int, dict]:
    """The team's proven decisions: gameweek -> file. A file not saved before its deadline does not count."""
    return {g: d for g, d in read_files(team, data_dir).items() if proven(d)}


def write(payload: dict, path: Path, deadline: pd.Timestamp, clock=lambda: datetime.now(timezone.utc)) -> bool:
    """Write one decision file (a temporary file, renamed at the end). False, and nothing written, once the deadline
    has passed: the file is frozen."""
    saved_at = clock()
    if pd.Timestamp(saved_at) >= deadline:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {**payload, "saved_at": _iso(saved_at)}
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(body, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)
    return True


# ---------- the state at a deadline ----------

@dataclass
class State:
    """A team at a deadline, before its decision."""
    squad: list[int]
    buy: dict[int, int]  # £0.1m
    bank: int  # £0.1m
    free_transfers: int  # at this deadline
    start_gameweek: int
    state_from: int | None  # the gameweek of the file it comes from (None: the model team's first squad)
    missed: list[int] = field(default_factory=list)  # deadlines with no file since state_from
    last: dict | None = None  # the file it comes from
    played: list = field(default_factory=list)  # step 6b.1: (chip, gameweek) for each chip in the team's files


def next_free(free: int | None, used: int, deadlines: int = 1) -> int:
    """Free transfers after `deadlines` more deadlines: +1 each, at most MAX_FREE. A first squad has none to use
    (free None), so it has 1 at the next deadline. Step 6b: moves beyond the free ones (a hit) leave none."""
    out = max(0, (free or 0) - used)
    for _ in range(deadlines):
        out = min(MAX_FREE, out + 1)
    return out


def squad_of(decision: dict) -> tuple[list[int], dict[int, int]]:
    """(the 15, buy prices in £0.1m) of a saved decision."""
    ids = [int(p["player_id"]) for p in decision["squad"]]
    return ids, {int(p["player_id"]): int(round(float(p["buy_price"]) * 10)) for p in decision["squad"]}


def played_chips(files: dict[int, dict], before: int) -> list[tuple[str, int]]:
    """(chip, gameweek) for each chip the team's files played before a gameweek (step 6b.1)."""
    return sorted((str(d["chip"]), int(g)) for g, d in files.items() if g < before and d.get("chip"))


def inherited_chips(decision: dict | None) -> list[tuple[str, int]]:
    """Step 6a.2: the chips main's model team played before a challenger's team started from its state (the file's
    start_from). Main's files have none."""
    start = (decision or {}).get("start_from") or {}
    return [(str(c), int(g)) for c, g in start.get("chips_played") or []]


def state_at(files: dict[int, dict], gameweek: int) -> State | None:
    """The state at a deadline from the team's newest file before it. None: no file (a fresh start).
    Step 6b.1: after a Free Hit the squad, buy prices and bank of `returns_to` come back. After a Wildcard or a Free Hit
    the saved free transfers are kept, with no new one; each missed deadline after it adds one."""
    earlier = [g for g in files if g < gameweek]
    if not earlier:
        return None
    last_gw = max(earlier)
    last = files[last_gw]
    chip = last.get("chip")
    source = last["returns_to"] if chip == C.FREE_HIT and last.get("returns_to") else last
    ids, buy = squad_of(source)
    missed = list(range(last_gw + 1, gameweek))
    if chip in C.SQUAD_CHIPS and last.get("free_transfers") is not None:
        free = next_free(int(last["free_transfers"]), 0, len(missed))
    else:
        free = next_free(last.get("free_transfers"), int(last.get("transfers_made") or 0), 1 + len(missed))
    return State(ids, buy, int(round(float(source["bank"]) * 10)), free, int(last["start_gameweek"]), last_gw, missed,
                 last, sorted(played_chips(files, gameweek) + inherited_chips(last)))


def start_state(main_files: dict[int, dict], gameweek: int) -> tuple[State | None, dict]:
    """Step 6a.2: a challenger's team at its first deadline: main's model team's state there (state_at on main's files:
    squad, buy prices, bank, free transfers, chips played; after a Free Hit, the squad that returns), with this
    deadline as its start. (None, ...): main has no state there, so the team starts with a fresh squad.
    Also the file's start_from: {"team": "model", "gameweek": main's file, "chips_played": [[chip, gameweek], ...]}."""
    state = state_at(main_files, gameweek)
    if state is None:
        return None, {"team": MODEL, "gameweek": None, "chips_played": []}
    return replace(state, start_gameweek=gameweek), {"team": MODEL, "gameweek": state.state_from,
                                                      "chips_played": [[c, g] for c, g in state.played]}


def first_squad_state(model_files: dict[int, dict], gameweek: int) -> State | None:
    """The no-transfers team with no file of its own: the model team's first squad (its first file), and the
    deadlines since then as missed. None when the model team has no first file before this gameweek."""
    firsts = [g for g, d in model_files.items() if d.get("status") == FIRST_SQUAD and g < gameweek]
    if not firsts:
        return None
    g = min(firsts)
    ids, buy = squad_of(model_files[g])
    missed = list(range(g, gameweek))
    return State(ids, buy, int(round(float(model_files[g]["bank"]) * 10)), next_free(None, 0, len(missed)), g, None,
                 missed, model_files[g])


# ---------- the numbers ----------

@dataclass
class World:
    """What every team's decision reads at one deadline: the same inputs as the projections (one model run)."""
    gameweek: int
    deadline: pd.Timestamp
    players: pd.DataFrame  # the newest player list (engine.Inputs.players)
    rows: pd.DataFrame  # the engine's rows (engine.Inputs.rows)
    engine_settings: object  # main's engine.Settings
    settings: Settings
    variant: str = "main"
    chip_windows: pd.DataFrame | None = None  # step 6b.1: FPL's chip windows (load.chips); None or empty: no chips

    def __post_init__(self):
        self.chips = C.windows(self.chip_windows)
        self.info = A.player_info(self.players)
        p = self.players.dropna(subset=["player_id"]).drop_duplicates("player_id", keep="last")
        self.list = p.assign(player_id=p["player_id"].astype("int64")).set_index("player_id")
        status = self.list["status"].astype("string") if "status" in self.list else pd.Series(dtype="string")
        self.hidden = {int(i) for i in status[status == HIDDEN_STATUS].index}
        self.horizon = A.horizon(self.gameweek, self.settings)
        r = self.rows
        r = r[r["gameweek"].astype("int64").isin(self.horizon)].reset_index(drop=True) if len(r) else r
        self.scored = engine.points(r, self.engine_settings) if len(r) else r.assign(xpts=[])
        nxt = self.scored[self.scored["gameweek"] == self.gameweek] if len(self.scored) else self.scored
        self.xpts_next = nxt.groupby(nxt["player_id"].astype("int64"))["xpts"].sum().to_dict() if len(nxt) else {}
        self.playing = set(self.xpts_next)
        ep = pd.to_numeric(self.list["ep_next"], errors="coerce") if "ep_next" in self.list else pd.Series(dtype=float)
        self.ep_next = {int(p): float(x) for p, x in ep.items() if pd.notna(x)}
        saved = self.list["saved_at"].max() if "saved_at" in self.list and len(self.list) else None
        self.list_saved_at = None if saved is None or pd.isna(saved) else _iso(saved)
        source = self.list["source"].dropna() if "source" in self.list else pd.Series(dtype=object)
        self.list_source = str(source.iloc[0]) if len(source) else None  # "deadline" or "daily" (step 2)

    def buyable(self) -> set[int]:
        return set(self.info) - self.hidden

    def price(self, pid: int) -> int | None:
        p = self.info.get(pid)
        return p.price if p is not None else None

    def values(self, numbers: str) -> tuple[list[int], np.ndarray]:
        """(player IDs, players x gameweeks): our expected points over the horizon (a double adds both matches, a
        blank is 0), or FPL's ep_next for this gameweek only."""
        ids = sorted(self.info)
        if numbers == "ep_next":
            return ids, np.array([[self.ep_next.get(p, 0.0)] for p in ids], dtype=float).reshape(len(ids), 1)
        at = {p: i for i, p in enumerate(ids)}
        g_at = {g: j for j, g in enumerate(self.horizon)}
        out = np.zeros((len(ids), len(self.horizon)))
        s = self.scored
        if len(s):
            keep = s["player_id"].astype("int64").isin(at.keys())
            s = s[keep]
            np.add.at(out, (s["player_id"].astype("int64").map(at).to_numpy(), s["gameweek"].astype("int64").map(g_at)
                            .to_numpy()), s["xpts"].to_numpy(float))
        return ids, out

    def next_points(self, numbers: str) -> dict[int, float]:
        """player_id -> this gameweek's number: our xpts, or FPL's ep_next."""
        return dict(self.ep_next) if numbers == "ep_next" else dict(self.xpts_next)


# ---------- the fresh squad ----------

def fresh_squad(world: World, numbers: str) -> tuple[list[int], int] | None:
    """(the 15, swaps made): a fresh £100m squad on the team's numbers over the horizon (fresh.best_squad: a valid
    cheap squad, then the best single swap until no swap gains). None when no valid squad fits the budget."""
    ids, matrix = world.values(numbers)
    buyable = world.buyable()
    pool = [p for p in ids if p in buyable and world.info[p].position in QUOTA and world.info[p].club is not None
            and world.info[p].price is not None]
    in_pool = set(pool)
    values = {p: matrix[i] for i, p in enumerate(ids) if p in in_pool}
    pos = {p: world.info[p].position for p in pool}
    club = {p: world.info[p].club for p in pool}
    price = {p: world.info[p].price for p in pool}
    return best_squad(pool, pos, club, price, values, BUDGET)


# ---------- the best 11 ----------

def lineup_of(squad: list[int], world: World, numbers: str) -> Lineup | None:
    """The best 11, bench, captain and vice for this gameweek (step 6a's rules) on the team's numbers."""
    pts = world.next_points(numbers)
    entries = [Entry(p, world.info[p].position if p in world.info else "", float(pts.get(p, 0.0)), p in world.playing)
               for p in squad]
    return best_eleven(entries)


# ---------- the FPL's-numbers team's move ----------

def fpl_moves(squad: list[int], selling: dict[int, int | None], bank: int, world: World) -> list[M.Move]:
    """Every move that fits FPL's rules, with its gain next gameweek on FPL's ep_next: the best 11 (the captain twice)
    with the move minus without it. No draws: FPL gives one number. share is 1.0 for a gain above 0, else 0.0."""
    base = lineup_of(squad, world, "ep_next")
    if base is None:
        return []
    out = []
    for o, i, bank_after in M.candidates(squad, selling, bank, world.info, world.buyable()):
        new = lineup_of([i if p == o else p for p in squad], world, "ep_next")
        if new is None:
            continue
        gain = new.expected - base.expected
        out.append(M.Move(o, i, float(gain), 1.0 if gain > EPS else 0.0, bank_after / 10, 0))
    return out


# ---------- one decision ----------

def transfers_of(decision: dict) -> list[dict]:
    """This week's moves of a saved decision: step 6b's `transfers`, or step 6a.1's one `move`."""
    if "transfers" in decision:
        return list(decision["transfers"] or [])
    return [decision["move"]] if decision.get("move") else []


def plan_gain(decision: dict) -> float | None:
    """The gain the decision stands on: the followed plan's (step 6b), or step 6a.1's move's."""
    plan = decision.get("plan") or {}
    if plan.get("followed"):
        return float(plan["followed"]["gain"])
    m = decision.get("move")
    return float(m["gain"]) if m else None


def _pair(world: World, o: int, i: int) -> dict:
    return {"out": int(o), "in": int(i), "out_name": _name(world, o), "in_name": _name(world, i)}


def _candidate(c: PL.Candidate | None, world: World) -> dict | None:
    if c is None:
        return None
    return {**_numbers(c), "now": [_pair(world, o, i) for o, i in c.now], "later": sum(len(w) for w in c.weeks[1:]),
            "this_week": None if c.this_week is None else _numbers(c.this_week)}


def _numbers(c: PL.Candidate) -> dict:
    """A plan's numbers against hold every week. `this_week` (rule b): this week's moves, then hold."""
    return {"gain": round(c.gain, 4), "share": None if c.share is None else round(c.share, 4),
            "runs": RU.saved(c.runs), "better_in": c.better_in, "hits": c.hits}


def plan_dict(plan: PL.Plan, world: World) -> dict:
    """The whole plan, as the file saves it: only the first week is made; the later weeks can change."""
    weeks = []
    for w in plan.weeks:
        lu = w.lineup
        weeks.append({"gameweek": w.gameweek, "moves": [_pair(world, o, i) for o, i in w.moves],
                      "free_transfers": w.free, "hit": w.hit, "bank": pounds(w.bank),
                      "captain": lu.captain if lu else None, "captain_name": _name(world, lu.captain) if lu else None,
                      "vice": lu.vice if lu else None,
                      "expected": round(w.expected, 4) if math.isfinite(w.expected) else None, "fixed": w.fixed,
                      "chip": w.chip})
    return {"status": plan.status, "passes": plan.chosen is not None, "followed": _candidate(plan.followed, world),
            "best": _candidate(plan.best, world), "plans": plan.plans, "weeks": weeks, "settings": plan.settings}


def _move_dict(m: M.Move, world: World, numbers: str, suggested: bool = False) -> dict:
    out = {"out": m.out_id, "in": m.in_id, "out_name": _name(world, m.out_id), "in_name": _name(world, m.in_id),
           "gain": round(m.gain, 4), "bank_after": round(m.bank_after, 1)}
    if numbers == "ep_next":
        out.update({"share": None, "runs": None, "better_in": None})
    else:
        out.update({"share": round(m.share, 4), "runs": RU.saved(m.runs), "better_in": m.better_in})
    if suggested:
        out["suggested"] = True
    return out


def _name(world: World, pid: int) -> str:
    return str(world.list.at[pid, "name"]) if pid in world.list.index and "name" in world.list else f"Player {pid}"


def _squad_rows(squad: list[int], buy: dict[int, int], world: World, numbers: str) -> list[dict]:
    pts = world.next_points(numbers)
    out = []
    for p in squad:
        info = world.info.get(p)
        now = info.price if info is not None else None
        row = world.list.loc[p] if p in world.list.index else None
        chance = row.get("chance_next") if row is not None else None
        status = row.get("status") if row is not None else None
        out.append({"player_id": p, "name": _name(world, p), "position": info.position if info else "",
                    "club": info.club if info else None, "buy_price": pounds(buy[p]), "price": pounds(now),
                    "selling_price": pounds(selling_price(buy[p], now)) if now is not None else None,
                    "points": round(float(pts.get(p, 0.0)), 4), "playing": p in world.playing,
                    "status": None if status is None or pd.isna(status) else str(status),
                    "chance": None if chance is None or pd.isna(chance) else int(chance)})
    return out


def chip_of(plan: PL.Plan | None) -> str | None:
    """This week's chip of a plan made with the chips (step 6b.1), or None."""
    ch = plan.chips if plan is not None else None
    return ch.chip.name if ch is not None and ch.plays else None


def can_play(left: C.Left | None, chip: str | None, gameweek: int, first_squad: bool = False) -> bool:
    """The team still has this chip for this gameweek (its window, the Free Hit rule; a first squad: no Free Hit or
    Wildcard)."""
    if chip is None or left is None or (first_squad and chip in C.SQUAD_CHIPS):
        return False
    if chip == C.FREE_HIT and left.free_hit_last == gameweek - 1:
        return False
    return any(c.name == chip and c.start <= gameweek <= c.stop for c in left.chips)


def fpl_squad_chip(squad: list[int], selling: dict, bank: int, world: World) -> list[int] | None:
    """FPL's numbers team's Free Hit or Wildcard squad: fresh.py on ep_next for this gameweek, within its selling value
    plus the bank (a player it owns costs his selling price), starting from its squad too. None: a selling price is
    unknown or no squad fits."""
    if any(selling.get(p) is None for p in squad):
        return None
    ids, matrix = world.values("ep_next")
    cost = {p: int(selling[p]) for p in squad}
    pool = []
    for i, p in enumerate(ids):
        info = world.info.get(p)
        if (p in world.buyable() or p in cost) and info is not None and info.position in QUOTA and info.club is not None \
                and (info.price is not None or p in cost):
            cost.setdefault(p, info.price)
            pool.append(p)
    row = {p: i for i, p in enumerate(ids)}
    values = {p: matrix[row[p]] for p in pool}
    found = best_squad(pool, {p: world.info[p].position for p in pool}, {p: world.info[p].club for p in pool},
                       {p: cost[p] for p in pool}, values, sum(cost[p] for p in squad) + bank, start=list(squad))
    return None if found is None else found[0]


def chip_dict(ch: C.Chips | None) -> dict | None:
    """The chips' decision as the file saves it: this week's chip and its numbers against waiting, the best chip now
    (also when it fails the margin), each chip's planned week, the sets that end inside the horizon, and the values."""
    if ch is None:
        return None

    def option(o: C.Option | None) -> dict | None:
        if o is None or o.chip is None:
            return None
        return {"chip": o.chip.name, "set": o.chip.set, "gain": round(o.gain, 4),
                "share": None if o.share is None else round(o.share, 4), "runs": RU.saved(o.runs),
                "better_in": o.better_in, "last": o.last, "passes": o.passes}

    horizon = set(ch.horizon)
    return {"status": ch.status, "chip": ch.chip.name if ch.chip else None,
            "played": option(ch.chosen) if ch.plays else None, "best": option(ch.best),
            "planned": [{"chip": p.chip.name, "set": p.chip.set, "gameweek": p.gameweek, "kind": p.kind}
                        for p in ch.planned],
            "sets": list(ch.sets), "skipped": list(ch.skipped), "captain": ch.captain, "returns_to": ch.returns_to,
            "values": [{"chip": c, "gameweek": g, "value": v} for (c, g), v in ch.values.items() if g in horizon],
            "settings": dict(ch.settings)}


def decide(team: str, state: State | None, world: World, first: tuple[list[int], int] | None = None,
           model_chip: str | None = None, start_from: dict | None = None) -> dict:
    """One team's decision at the deadline, as the file's content (without saved_at, code_version and model_clock).
    state: from state_at() (None: a fresh start). first: the model team's fresh squad of this run, for the
    no-transfers team's start. model_chip (step 6b.1): the model team's chip this week, for FPL's numbers team.
    Step 6a.2: a challenger's team (model-<variant>) plays as the model team; start_from goes into its file."""
    team_id, team = team, kind(team)  # the file's team, and how it plays
    numbers = NUMBERS[team]
    g = world.gameweek
    moves, problem, plan, selling = [], "", None, {}
    made_moves: list[tuple[int, int]] = []
    played = list(state.played) if state is not None else []
    left = C.left_of(world.chips, played, g) if team != HOLD and world.chips else None
    chip, returns_to, decision = None, None, None
    if state is None:
        if team == HOLD and first is None:
            raise ValueError("the no-transfers team starts from the model team's first squad, and there is none")
        found = first if team == HOLD else fresh_squad(world, numbers)
        if found is None:
            raise ValueError("no valid £100m squad can be made from the player list")
        squad, swaps = found
        buy = {p: world.info[p].price for p in squad}
        bank = BUDGET - sum(buy.values())
        status, free, start, state_from, missed, last = FIRST_SQUAD, None, g, None, [], None
        if team == MODEL:  # step 6b: the plan for the weeks after; no move this week, 1 free transfer next
            plan = C.make(A.Squad(tuple(squad), {p: pounds(v) for p, v in buy.items()}, pounds(bank), None, None),
                          world.players, world.rows, g, world.engine_settings, world.settings, None, world.hidden,
                          left, first_squad=True)
            chip, decision = chip_of(plan), plan.chips
        elif team == FPL:
            plan = PL.on_numbers(squad, dict(buy), bank, None, world.info, world.buyable(), world.ep_next,
                                 world.playing, g, world.settings, first_squad=True)
            chip = model_chip if can_play(left, model_chip, g, first_squad=True) else None
            if chip is not None and plan.weeks:
                plan.weeks = [replace(plan.weeks[0], chip=chip)] + list(plan.weeks[1:])
    else:
        squad, buy, bank = list(state.squad), dict(state.buy), state.bank
        free, start, state_from, missed, last = state.free_transfers, state.start_gameweek, state.state_from, \
            state.missed, state.last
        swaps = None
        selling = {p: (selling_price(buy[p], world.price(p)) if world.price(p) is not None else None) for p in squad}
        if team == HOLD:
            status = NO_TRANSFERS
        elif team == MODEL:
            plan = C.make(A.Squad(tuple(squad), {p: pounds(v) for p, v in selling.items()}, pounds(bank), free,
                                  state_from), world.players, world.rows, g, world.engine_settings, world.settings,
                          None, world.hidden, left)
            chip, decision = chip_of(plan), plan.chips
            made_moves = list(plan.moves)
            status = MOVE if made_moves else (HOLD_STATUS if plan.status in (PL.SAVE, PL.HOLD) else NO_MOVE)
            problem = plan.problem
            shown = plan.advice.moves if plan.advice is not None else []
            moves = [_move_dict(m, world, numbers, ((m.out_id, m.in_id),) == plan.moves) for m in shown]
        else:
            found = fpl_moves(squad, selling, bank, world) if free >= 1 else []
            _, shown = M.choose(found, 1.0, world.settings.fpl_min_gain) if found else (None, [])
            chip = model_chip if can_play(left, model_chip, g) else None
            new = fpl_squad_chip(squad, selling, bank, world) if chip in C.SQUAD_CHIPS else None
            if chip in C.SQUAD_CHIPS and new is None:
                chip = None  # no Free Hit or Wildcard squad can be made: no chip
            if new is not None:  # its own squad for one gameweek on FPL's numbers; no hit, the free transfers kept
                plan = PL.on_numbers(new, {p: selling.get(p, world.price(p)) for p in new},
                                     bank + sum(selling[p] for p in squad if p not in new)
                                     - sum(world.price(p) for p in new if p not in squad), free, world.info,
                                     world.buyable(), world.ep_next, world.playing, g, world.settings, first_squad=True)
                pos = {p: world.info[p].position for p in set(squad) | set(new) if p in world.info}
                plan.weeks = [replace(plan.weeks[0], moves=C.squad_moves(squad, new, pos), hit=0, free=free)] \
                    + list(plan.weeks[1:])
            else:
                plan = PL.on_numbers(squad, selling, bank, free, world.info, world.buyable(), world.ep_next,
                                     world.playing, g, world.settings)
            made_moves = list(plan.moves)
            status = MOVE if made_moves else (HOLD_STATUS if found else NO_MOVE)
            problem = "" if found or new is not None else A.NO_FIT
            moves = [_move_dict(m, world, numbers, ((m.out_id, m.in_id),) == plan.moves) for m in shown]
            if chip is not None and plan.weeks:
                plan.weeks = [replace(plan.weeks[0], chip=chip)] + list(plan.weeks[1:])
        if chip == C.FREE_HIT:  # the squad that comes back at the next deadline, with its 11 for this gameweek
            back = lineup_of(squad, world, numbers)
            returns_to = {"gameweek": g + 1, "squad": _squad_rows(squad, buy, world, numbers), "bank": pounds(bank),
                          "starters": list(back.starters) if back else list(last["starters"]),
                          "bench": list(back.bench) if back else list(last["bench"]),
                          "captain": back.captain if back else last["captain"],
                          "vice": back.vice if back else last["vice"],
                          "formation": list(back.formation) if back else last["formation"]}
        for o, i in made_moves:  # step 6b: one move or more; a player is bought at today's price
            bank = bank + selling[o] - world.price(i)
            squad = [i if p == o else p for p in squad]
            buy = {p: v for p, v in buy.items() if p != o}
            buy[i] = world.price(i)
    lineup = lineup_of(squad, world, numbers)
    if lineup is None:
        if last is None or sorted(squad) != sorted(int(p["player_id"]) for p in last["squad"]):
            raise ValueError("the best 11 cannot be made: players of the squad are not in the player list")
        problem = "The best 11 cannot be made from the player list. The last 11 and captain stay."
        starters, bench = list(last["starters"]), list(last["bench"])
        captain, vice, formation, expected = last["captain"], last["vice"], last["formation"], None
    else:
        starters, bench = list(lineup.starters), list(lineup.bench)
        captain, vice, formation, expected = lineup.captain, lineup.vice, list(lineup.formation), round(
            lineup.expected, 4)
    order = {q: n for n, q in enumerate(POSITIONS)}
    squad = sorted(squad, key=lambda p: (order.get(world.info[p].position if p in world.info else "", 9), p))
    s = world.settings
    search = {"beam": s.beam, "singles": s.singles, "pair_pool": s.pair_pool, "max_moves": s.max_moves}
    chip_settings = {k: getattr(s, k) for k in C.CHIP_SETTINGS} if world.chips else {}
    used = {"horizon": len(world.horizon) if numbers == "xpts" else 1, "draws": s.draws, "seed": s.seed,
            "min_share": s.min_share, "min_gain": s.min_gain, **search, "hit_min_share": s.hit_min_share,
            "hit_min_gain": s.hit_min_gain, **chip_settings} if team == MODEL else (
        {"horizon": 1, "fpl_min_gain": s.fpl_min_gain, **search, "hit_min_gain": s.hit_min_gain} if team == FPL
        else {"horizon": 1})
    hit = plan.hit if plan is not None and made_moves and chip not in C.SQUAD_CHIPS else 0
    out = {
        "team": team_id, "gameweek": g, "deadline_time": _iso(world.deadline), "start_gameweek": start,
        "status": status, "problem": problem, "numbers": numbers,
        "variant": world.variant if numbers == "xpts" else None,
        "horizon": world.horizon if team == MODEL or state is None and numbers == "xpts" else [g],
        "state_from": state_from, "missed": missed, "free_transfers": free, "transfers_made": len(made_moves),
        "transfers": [{**_pair(world, o, i), "selling_price": pounds(selling.get(o)), "price": pounds(world.price(i))}
                      for o, i in made_moves],
        "hit": hit, "plan": plan_dict(plan, world) if plan is not None else None, "moves": moves,
        "bank": pounds(bank), "squad": _squad_rows(squad, buy, world, numbers),
        "starters": starters, "bench": bench, "captain": captain, "vice": vice, "formation": formation,
        "expected": expected, "first_squad_swaps": swaps, "settings": used,
        "players_saved_at": world.list_saved_at, "players_source": world.list_source,
    }
    if world.chips:  # step 6b.1: files of step 6b have none of these fields
        out.update({"chip": chip, "chips": C.status(world.chips, played + ([(chip, g)] if chip else []), g)
                    if team != HOLD else [], "chip_decision": chip_dict(decision) if team == MODEL else (
                        {"follows": MODEL, "model_chip": model_chip} if team == FPL else None),
                    "returns_to": returns_to})
    if start_from is not None:  # step 6a.2: a challenger's team; main's files have no such field
        out["start_from"] = start_from
    return out


# ---------- the save job's part ----------

def plan(team: str, gameweek: int, settings: Settings, data_dir: Path, decide_file) -> str:
    """What the save job does with one team's file: decide_file(exists) gives "save", "refresh", "keep", "wait" or
    "frozen" (the projections' rule, save.decide). "starts" before start_gameweek."""
    if settings.start_gameweek is not None and gameweek < settings.start_gameweek:
        return "starts"
    return decide_file(file_path(team, gameweek, data_dir).exists())


def run(plans: dict[str, str], world: World | None, data_dir: Path, meta: dict, clock) -> list[str]:
    """Decide and write each team with plan "save" or "refresh". Returns the report lines.
    world: None when no team has a plan "save" or "refresh" (the report lines only).
    meta: code_version and model_clock (the save job's). A team that cannot decide gives a PROBLEM line; the others
    go on. The model team goes first: the no-transfers team starts from its first squad."""
    lines = []
    g = world.gameweek if world is not None else None
    first = None  # the model team's first squad, when it starts at this deadline
    model_files = None
    model_chip, model_done = None, False  # step 6b.1: the model team's chip this week, for FPL's numbers team
    for team in TEAMS:
        what = plans.get(team)
        if what == "starts":
            lines.append(f"Model team ({team}): starts later (start_gameweek in config/optimizer.json). "
                         "Nothing to save.")
            continue
        if what == "wait":
            lines.append(f"Model team ({team}): more than 24 hours to go. Nothing to save.")
            continue
        if what == "keep":
            lines.append(f"Model team ({team}): a decision exists. It is refreshed in the last 3 hours.")
            continue
        if what not in ("save", "refresh") or world is None:
            continue
        started = time.monotonic()
        try:
            files = decisions(team, data_dir)
            state = state_at(files, g)
            if team == HOLD and state is None and first is None:
                model_files = decisions(MODEL, data_dir) if model_files is None else model_files
                same = model_files.get(g)
                if same is not None and same.get("status") == FIRST_SQUAD:  # the model team started at this deadline
                    first = (squad_of(same)[0], same.get("first_squad_swaps"))
                else:
                    state = first_squad_state(model_files, g)
            if team == FPL and not model_done:  # the model team did not decide in this run: its saved file says
                model_files = decisions(MODEL, data_dir) if model_files is None else model_files
                model_chip = (model_files.get(g) or {}).get("chip")
            payload = decide(team, state, world, first, model_chip if team == FPL else None)
            if team == MODEL:
                model_chip, model_done = payload.get("chip"), True
            if team == MODEL and payload["status"] == FIRST_SQUAD:
                first = ([int(p["player_id"]) for p in payload["squad"]], payload["first_squad_swaps"])
        except Exception as err:  # noqa: BLE001 - one team's failure is a PROBLEM line, the rest goes on
            lines.append(f"PROBLEM: model team ({team}): no decision for GW{g}: {type(err).__name__}: {err}.")
            continue
        path = file_path(team, g, data_dir)
        if not write({**payload, **meta}, path, world.deadline, clock):
            lines.append(f"Model team ({team}): the deadline passed during the run. Nothing written (frozen).")
            continue
        lines.append(f"Model team ({team}): {'saved' if what == 'save' else 'refreshed'} {FOLDER}/{team}/{path.name} "
                     f"({summary(payload)}; decided in {time.monotonic() - started:.0f} s).")
    return lines


def run_challengers(plans: dict[str, str], worlds: dict[str, World], data_dir: Path, meta: dict, clock) -> list[str]:
    """Step 6a.2: decide and write each challenger's team with plan "save" or "refresh", on its own World (its
    variant's engine settings). Other plans give one line each: "starts" (before its variant's start_gameweek), "wait",
    "keep", "held" (its variant's refresh failed the sanity rule: the saved decision stays) and "stopped" (its variant
    is no longer an active challenger: its files stay). A team that cannot decide gives a PROBLEM line; the others go
    on. Main's model team's files give a new team its start (start_state); they are read once."""
    lines, main_files = [], None
    for team, what in plans.items():
        label, variant = f"Model team ({team})", variant_of(team)
        if what == "starts":
            lines.append(f"{label}: starts later (the start_gameweek of {variant} in config/variants.json). "
                         "Nothing to save.")
        elif what == "wait":
            lines.append(f"{label}: more than 24 hours to go. Nothing to save.")
        elif what == "keep":
            lines.append(f"{label}: a decision exists. It is refreshed in the last 3 hours.")
        elif what == "held":
            lines.append(f"{label}: {variant}'s refresh failed the sanity check, so the saved decision stays.")
        elif what == "stopped":
            lines.append(f"{label}: {variant} is not an active challenger. The team stopped; its files stay.")
        if what not in ("save", "refresh") or team not in worlds:
            continue
        world, started = worlds[team], time.monotonic()
        try:
            state = state_at(decisions(team, data_dir), world.gameweek)
            if state is None:  # its first deadline (or a refresh of it): main's model team's state at this deadline
                main_files = decisions(MODEL, data_dir) if main_files is None else main_files
                state, start_from = start_state(main_files, world.gameweek)
            else:
                start_from = (state.last or {}).get("start_from")
            payload = decide(team, state, world, start_from=start_from)
        except Exception as err:  # noqa: BLE001 - one team's failure is a PROBLEM line, the rest goes on
            lines.append(f"PROBLEM: model team ({team}): no decision for GW{world.gameweek}: "
                         f"{type(err).__name__}: {err}.")
            continue
        path = file_path(team, world.gameweek, data_dir)
        if not write({**payload, **meta}, path, world.deadline, clock):
            lines.append(f"{label}: the deadline passed during the run. Nothing written (frozen).")
            continue
        start = start_from or {}
        came = (f"from main's GW{start['gameweek']} state" if start.get("gameweek") is not None else "fresh") \
            if payload["start_gameweek"] == world.gameweek else ""
        lines.append(f"{label}: {'saved' if what == 'save' else 'refreshed'} {FOLDER}/{team}/{path.name} "
                     f"({summary(payload)}{', started ' + came if came else ''}; on {variant}'s projections; "
                     f"decided in {time.monotonic() - started:.0f} s).")
    return lines


def summary(d: dict) -> str:
    """One line about a decision, for the job's report."""
    cap = next((p["name"] for p in d["squad"] if p["player_id"] == d["captain"]), d["captain"])
    made = transfers_of(d)
    chip = d.get("chip")
    if chip in C.SQUAD_CHIPS:
        what = f"{C.name(chip)}: {len(made)} new player{'' if len(made) == 1 else 's'}"
    elif d["status"] == FIRST_SQUAD:
        what = f"first squad, bank £{d['bank']:.1f}m"
    elif made:
        what = (f"move{'s' if len(made) > 1 else ''} " + ", ".join(f"{m['out_name']} → {m['in_name']}" for m in made)
                + (f" (−{d['hit']})" if d.get("hit") else "") + f", +{plan_gain(d) or 0:.1f}")
    else:
        what = d["status"]
    if chip and chip not in C.SQUAD_CHIPS:
        what += f", {C.name(chip)}"
    extra = f", {len(d['missed'])} missed" if d["missed"] else ""
    plan = d.get("plan")
    if plan and plan.get("weeks"):
        later = sum(len(w["moves"]) for w in plan["weeks"][1:])
        extra += f", plan to GW{plan['weeks'][-1]['gameweek']}: {later} later move{'' if later == 1 else 's'}"
    return f"{what}, captain {cap}, free transfers {d['free_transfers'] if d['free_transfers'] is not None else '–'}" \
           f"{extra}"


# ---------- the check: a file for each passed deadline ----------

def coverage(data_dir: Path, gameweeks: pd.DataFrame, now: pd.Timestamp, challengers: dict[str, int] | None = None
             ) -> dict[str, dict]:
    """Per team: start (its first file's start_gameweek), files, missed (passed deadlines since the start with no
    proven file), not_proven (files saved at or after their deadline) and error (a file that cannot be read).
    Step 6a.2: challengers: team -> its variant's start_gameweek, for each active challenger; each gets the same entry,
    with its start from that gameweek (also before its first file). A challenger's folder that is not in it: its team
    stopped, so only the deadlines up to its newest file count ("stopped": that gameweek)."""
    out = {}
    passed = gameweeks.dropna(subset=["deadline_time"])
    passed = sorted(int(g) for g in passed.loc[passed["deadline_time"] <= now, "gameweek"])
    active = dict(challengers or {})
    stopped = [t for t in challenger_folders(data_dir) if t not in active]
    for team in [*TEAMS, *sorted(active), *stopped]:
        try:
            files = read_files(team, data_dir)
        except ValueError as err:
            out[team] = {"start": None, "files": [], "missed": [], "not_proven": [], "error": str(err)}
            continue
        good = {g for g, d in files.items() if proven(d)}
        starts = [int(d["start_gameweek"]) for d in files.values() if d.get("start_gameweek") is not None]
        if team in active:
            starts.append(int(active[team]))
        start = min(starts) if starts else None
        end = max(files) if team in stopped and files else LAST_GAMEWEEK
        missed = [g for g in passed if start is not None and start <= g <= end and g not in good]
        out[team] = {"start": start, "files": sorted(files), "missed": missed,
                     "not_proven": sorted(set(files) - good), "error": None}
        if is_challenger(team):
            out[team]["stopped"] = max(files) if team in stopped and files else None
    return out
