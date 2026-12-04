"""Step 6a, chunk 4: the numbers and words of the advice in "Your team". Plain tables in, plain rows and text out
(no Streamlit here). The step files are docs/steps/step-6a-this-week.md and docs/steps/step-6b-transfer-plan.md.

- build(): your team (step 1.8) as plain inputs for the optimizer (src.fpl.optimizer), with the page's data: step 2's
  newest player list, the engine's rows behind the projections, step 1.9's price marks and step 5.1's hidden players.
  Step 6b: it gives the transfer plan (src.fpl.optimizer.plan); step 6a's advice comes with it, on the same draws.
- cards(): the pitch's cards (app/pitch.py) for the best 11 and the bench, after this week's moves (IN marks).
- alerts(): one line per flagged player in your 15.
- Lines: this week's moves or "save", the captain, the notes (rule 8: stale data, low confidence) and the settings used.
- plan_rows(): step 6b's strip "Plan", one row per gameweek: the moves or "Save", the hit, the free transfers and the
  captain. This week is fixed; the later weeks are planned and can change.
- Step 6b.1, the chips: build() gives the optimizer your chips left (step 1.8's chips table, chips_left()); the plan
  holds the chips' decision (plan.chips). chip_line(), chip_lines() and the strip's tags say it (chips_view.py). A
  Wildcard or Free Hit this week: the pitch shows the new squad with IN marks, and the move line names its moves.
Never your name, team name, rank or ID: the optimizer gets only the 15 player IDs, their selling prices, the bank and the
free transfers.
"""

from __future__ import annotations

import pandas as pd

from src.fpl import optimizer as O
from src.fpl.optimizer import chips as C
from src.fpl.optimizer import plan as PL
from src.fpl.optimizer import team as T

from . import chips_view as CV
from . import projections_view as PV
from . import selectable, times
from .pitch import Card
from .spot_check import flag

NO_INPUTS = "The advice needs the model's rows, and they did not load. The other tabs say why."
CHANCE_NOTE = "The projections already use FPL's chance of playing."
STALE_NOTE = "The data check found a problem (see \"Check the data\" above). Check the advice before you use it."
LEVEL = {"low": 0, "medium": 1, "high": 2}


class AdviceError(Exception):
    """A plain message for the page."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def squad(team) -> O.Squad:
    """Your team (step 1.8's Team) as the optimizer's plain inputs."""
    sq = team.squad
    return O.Squad(player_ids=tuple(int(p) for p in sq["player_id"]),
                   selling={int(p): v for p, v in zip(sq["player_id"], sq["selling_price"])},
                   bank=team.bank, free_transfers=team.free_transfers.count, gameweek=team.squad_gameweek)


def marks(data, now=None) -> dict[int, str]:
    """player_id -> step 1.9's price mark ("rise", "fall", "locked" or "")."""
    m = PV.price_columns(data, now)
    return {int(p): str(x or "") for p, x in zip(m["player_id"], m["price_mark"])}


def chips_left(team) -> C.Left | None:
    """Step 1.8's chips table (set, name, start, stop, status, used_in) as the chips you can still play, and the
    gameweek of your last Free Hit (no Free Hit the week after it). None: no chips table (no chip is looked at)."""
    t = getattr(team, "chips", None)
    if t is None or t.empty:
        return None
    left = tuple(C.Chip(str(n), int(a), int(b), int(st)) for n, a, b, st, status in
                 zip(t["name"], t["start"], t["stop"], t["set"], t["status"]) if status == "left")
    fh = [int(g) for n, g in zip(t["name"], t["used_in"]) if n == C.FREE_HIT and pd.notna(g)]
    return C.Left(left, max(fh) if fh else None)


def build(team, data, settings: O.Settings, now=None) -> PL.Plan:
    """The plan for your squad from the page's data (sources.ProjectionData). Step 6a's advice is in its `advice`.
    Step 6b.1: with your chips left, the plan holds the chips' decision (plan.chips)."""
    if getattr(data, "engine_rows", None) is None:
        raise AdviceError(NO_INPUTS)
    return C.make(squad(team), data.players, data.engine_rows, data.made_for, data.engine_settings, settings,
                  marks(data, now), selectable.hidden_ids(data.players), chips_left(team))


def _info(data) -> pd.DataFrame:
    p = data.players.dropna(subset=["player_id"]).drop_duplicates("player_id", keep="last")
    return p.assign(player_id=p["player_id"].astype("int64")).set_index("player_id")


def names(data) -> dict[int, str]:
    """player_id -> FPL's short name (step 2's newest list)."""
    return {int(p): str(n) for p, n in zip(data.players["player_id"], data.players["name"]) if pd.notna(p)}


def flagged(p) -> bool:
    """FPL flags him: a status other than "available", or a chance of playing below 100%."""
    if p is None:
        return False
    status = p.get("status")
    chance = p.get("chance_next")
    return (pd.notna(status) and str(status) != "a") or (chance is not None and pd.notna(chance) and int(chance) < 100)


def cards(plan: PL.Plan, data) -> tuple[list[Card], list[Card]]:
    """(the 11's cards, the bench's cards in order): this gameweek's 11 after this week's moves (the plan's lineup), so
    the in players are on the pitch and the out players are not."""
    info = _info(data)

    def one(pid: int) -> Card:
        p = info.loc[pid] if pid in info.index else None
        return Card(pid, str(p["name"]) if p is not None else f"Player {pid}",
                    str(p["position"]) if p is not None else "", plan.xpts.get(pid), flagged(p))

    lineup = plan.lineup
    return [one(p) for p in lineup.starters], [one(p) for p in lineup.bench]


def incoming(plan: PL.Plan) -> list[int]:
    """The players this week's moves buy: marked IN on the pitch."""
    return [i for _, i in plan.moves]


def alerts(team, plan: PL.Plan | None, data) -> list[str]:
    """One line per flagged player in your 15: "Saka: Doubtful, 75%. Knee injury. Starts in the best 11." The 11 is
    the one after this week's moves; a player they sell says so."""
    info = _info(data)
    lineup = plan.lineup if plan is not None else None
    starters = set(lineup.starters) if lineup is not None else None
    sold = {o for o, _ in plan.moves} if plan is not None else set()
    free_hit = squad_chip(plan) == C.FREE_HIT
    out = []
    for pid in team.squad["player_id"].astype("int64"):
        p = info.loc[pid] if pid in info.index else None
        if not flagged(p):
            continue
        word, news = flag(p.get("status"), p.get("chance_next"), p.get("news"))
        text = f"{p['name']}: {word}."
        if news:
            text += f" {news.rstrip('.')}."
        if pid in sold:
            text += " Out of the Free Hit squad this week." if free_hit else " Sold in this week's moves."
        elif starters is not None:
            text += " Starts in the best 11." if pid in starters else " On the bench."
        out.append(text)
    return out


def _pts(x: float) -> str:
    return f"{x:.1f}".replace("-", "−")


def _gws(n: int) -> str:
    return f"{n} gameweek" if n == 1 else f"{n} gameweeks"


def pairs(moves, n: dict) -> str:
    """"Saka → Palmer, Isak → Wood"."""
    return ", ".join(f"{n.get(o, o)} → {n.get(i, i)}" for o, i in moves)


def _signed(x: float) -> str:
    return f"{'+' if x >= 0 else ''}{_pts(x)}"


def _numbers(c: PL.Candidate, over: str) -> str:
    """"+2.4 points over 6 gameweeks (hits taken off), better in 8 of 10"."""
    hits = " (hits taken off)" if c.hits else ""
    better = f", better in {c.better_in} of 10" if c.better_in is not None else ""
    return f"{_signed(c.gain)} points over {over}{hits}{better}"


def _later(c: PL.Candidate) -> int:
    return sum(len(w) for w in c.weeks[1:])


def _alone(c: PL.Candidate, over: str) -> str:
    """Rule (b)'s numbers: "These moves, then hold, gain +2.0 points over 6 gameweeks …, better in 7 of 10."."""
    one = len(c.now) == 1
    return f"{'This move' if one else 'These moves'}, then hold, gain{'s' if one else ''} {_numbers(c.this_week, over)}."


def move_line(plan: PL.Plan, data) -> str:
    """This week's decision in words (step 6b). The out players come first in each pair (the pitch shows the 15 after
    the moves): "This week: X → Y, A → B (−4). These moves, then hold, gain +2.0 points over 6 gameweeks …, better in
    8 of 10. The whole plan gains +3.1 points …, better in 9 of 10. It makes 2 more moves later." (rule b's numbers
    first; a plan with no later move has one set of numbers), "This week: save the transfer. The plan gains …", or
    "Hold: save the transfer. No plan passes …"."""
    n = names(data)
    over = _gws(int(plan.settings.get("horizon", len(plan.weeks) or 1)))
    chip = squad_chip(plan)
    if chip is not None:  # step 6b.1: a Wildcard or Free Hit replaces this week's moves (no hit)
        ch = plan.chips
        free_next = plan.weeks[1].free if len(plan.weeks) > 1 else None
        return CV.squad_line(chip, pairs(plan.moves, n), len(plan.moves), ch.returns_to, free_next)
    if plan.status == PL.MOVE:
        c = plan.chosen
        hit = f" (−{plan.hit})" if plan.hit else ""
        later = _later(c)
        if not later:
            return f"This week: {pairs(plan.moves, n)}{hit}. The plan gains {_numbers(c, over)}."
        return (f"This week: {pairs(plan.moves, n)}{hit}. {_alone(c, over)} The whole plan gains {_numbers(c, over)}. "
                f"It makes {later} more move{'' if later == 1 else 's'} later.")
    if plan.status == PL.SAVE:
        c = plan.chosen
        later = _later(c)
        return (f"This week: save the transfer. The plan gains {_numbers(c, over)}. It makes {later} "
                f"move{'' if later == 1 else 's'} later.")
    if plan.status == PL.HOLD:
        b = plan.best
        if b is None:
            return "Hold: save the transfer. No move is worked out."
        what = f"{pairs(b.now, n)} this week" if b.now else "save this week, move later"
        text = f"Hold: save the transfer. No plan passes the margin. The best plan ({what}) gains {_numbers(b, over)}."
        return text + (f" {_alone(b, over)}" if b.now and _later(b) else "")
    if plan.status == PL.NO_MOVE:
        return f"Hold: {plan.problem[0].lower()}{plan.problem[1:]}" if plan.problem else "Hold: no move is worked out."
    return plan.problem


def makes_move(plan: PL.Plan) -> bool:
    """Step 5.2: this week's plan makes a move (the move card's edge is lime), else it saves or holds (a plain edge).
    Step 6b.1: a chip this week is a move too (lime)."""
    return chip_plays(plan) or (plan.status == PL.MOVE and bool(plan.moves))


def chip_plays(plan: PL.Plan) -> bool:
    """Step 6b.1: a chip plays this week."""
    return plan.chips is not None and plan.chips.plays


def squad_chip(plan: PL.Plan | None) -> str | None:
    """Step 6b.1: the Wildcard or Free Hit that plays this week, else None."""
    if plan is None or not chip_plays(plan):
        return None
    name = plan.chips.chip.name
    return name if name in C.SQUAD_CHIPS else None


def chip_decision(plan: PL.Plan) -> dict | None:
    """Step 6b.1: the chips' decision in the model team file's shape (one shape for both tabs)."""
    return T.chip_dict(plan.chips) if plan.chips is not None else None


def chip_line(plan: PL.Plan, data) -> str:
    """Step 6b.1: "Play Triple Captain: Haaland scores three times. +5.2 points against waiting, better in 7 of 10." or
    "No chip this week. …". Empty when no chip was looked at."""
    lineup = plan.lineup
    return CV.chip_line(chip_decision(plan), names(data), plan.chips.gameweek if plan.chips is not None else None,
                        lineup.captain if lineup is not None else None)


def chip_lines(plan: PL.Plan, data) -> list[str]:
    """Step 6b.1: under the plan strip: the chips' planned weeks, the sets that end inside the horizon, and the note
    that a chip you set for the coming gameweek is not known."""
    cd = chip_decision(plan)
    out = CV.lines(cd, data.deadlines)
    if cd and cd.get("status") != C.NONE_LEFT and plan.chips.gameweek is not None:
        out.append(CV.NOTE.format(g=plan.chips.gameweek))
    return out


def captain_line(plan: PL.Plan, data) -> str:
    """The captain and vice of the 11 after this week's moves: the same as the pitch and the strip's first row."""
    n = names(data)
    lineup = plan.lineup
    return (f"Captain {n.get(lineup.captain, lineup.captain)}, vice {n.get(lineup.vice, lineup.vice)}. The captain "
            f"scores at least as much as the vice in {plan.captain_better_in} of 10 simulations.")


def move_rows(advice: O.Advice, data, made: tuple = ()) -> list[dict]:
    """Step 6a's best single moves (by gain): out, in, gain, better in N of 10, bank after, and whether it is this
    week's move. made: the plan's moves this week (step 6b); a single move is marked only when it is the plan's
    one move."""
    n = names(data)
    return [{"out": n.get(m.out_id, str(m.out_id)), "in": n.get(m.in_id, str(m.in_id)), "gain": m.gain,
             "better_in": m.better_in, "bank_after": m.bank_after, "signal": m.signal,
             "suggested": tuple(made) == ((m.out_id, m.in_id),)} for m in advice.moves]


def plan_rows(plan: PL.Plan, data) -> list[dict]:
    """Step 6b's strip: one row per gameweek of the plan followed. moves: "X → Y" or "Save"; hit in points; free: free
    transfers at that deadline; captain: FPL's short name; fixed: this week (the later weeks can change)."""
    n = names(data)
    chip = squad_chip(plan)
    out = []
    for k, w in enumerate(plan.weeks):
        moves = pairs(w.moves, n) if w.moves else "Save"
        if k == 0 and chip is not None:  # the move line lists the pairs; the strip counts them
            moves = f"{C.name(chip)}: {len(w.moves)} move{'' if len(w.moves) == 1 else 's'}, no hit"
        out.append({"gameweek": w.gameweek, "moves": moves, "hit": w.hit, "free": w.free,
                    "captain": n.get(w.lineup.captain, str(w.lineup.captain)) if w.lineup is not None else "–",
                    "fixed": w.fixed, "chip": CV.tag(getattr(w, "chip", None))})
    return out


def low_confidence(plan: PL.Plan, data) -> list[str]:
    """Rule 8: the starters of the 11 after this week's moves, and this week's in players, whose next projection is
    low confidence, as "Name (reason)". A double gameweek takes its lowest label."""
    proj = data.projections
    lineup, advice = plan.lineup, plan.advice
    if "confidence" not in proj.columns or lineup is None or advice is None:
        return []
    nxt = proj[proj["target_gameweek"] == advice.gameweek].dropna(subset=["confidence"])
    who = list(lineup.starters) + [p for p in incoming(plan) if p not in lineup.starters]
    n = names(data)
    out = []
    for pid in who:
        rows = nxt[nxt["player_id"].astype("int64") == pid]
        if rows.empty:
            continue
        worst = rows.iloc[rows["confidence"].map(LEVEL).fillna(2).to_numpy().argmin()]
        if worst["confidence"] == "low":
            reason = worst.get("confidence_reason")
            out.append(f"{n.get(pid, pid)} ({reason})" if isinstance(reason, str) and reason else str(n.get(pid, pid)))
    return out


def notes(plan: PL.Plan, data, warnings: list[str] | None) -> list[str]:
    """Rule 8: say when the advice stands on stale data or low-confidence numbers."""
    out = []
    if warnings:
        out.append(STALE_NOTE)
    low = low_confidence(plan, data)
    if low:
        out.append(f"Low confidence: {', '.join(low)}. These numbers stand on little data.")
    return out


def settings_line(advice: O.Advice, data, seconds: float | None = None, plan: PL.Plan | None = None) -> str:
    """"For your squad at the GW12 deadline. Settings: horizon 6, 7 of 10, 1.0 point; with a hit 8 of 10, 2.0 points;
    up to 2 moves a week, 20 plans kept. Projections made 14:05 UTC." (the time in the reader's zone, step 11b)"""
    s = advice.settings
    where = f"the GW{advice.squad_gameweek} deadline" if advice.squad_gameweek else "the last deadline"
    text = (f"For your squad at {where}. Settings: horizon {s['horizon']}, {s['min_share'] * 10:g} of 10, "
            f"{s['min_gain']:.1f} point{'' if s['min_gain'] == 1 else 's'}")
    p = plan.settings if plan is not None else {}
    if "hit_min_share" in p:
        text += (f"; with a hit {p['hit_min_share'] * 10:g} of 10, {p['hit_min_gain']:.1f} point"
                 f"{'' if p['hit_min_gain'] == 1 else 's'}; up to {p['max_moves']} move"
                 f"{'' if p['max_moves'] == 1 else 's'} a week, {p['beam']} plans kept")
    if "chip_min_share" in p and plan.chips is not None and plan.chips.status != C.NONE_LEFT:  # step 6b.1
        text += (f"; a chip {p['chip_min_share'] * 10:g} of 10 and {p['chip_min_gain']:.1f} points against waiting, "
                 f"a Wildcard {p['wildcard_min_share'] * 10:g} of 10 and {p['wildcard_min_gain']:.1f} points")
    text += "."
    made = getattr(data, "made_at", None)
    if made is not None:
        text += f" Projections made {times.clock(made)}."
    if seconds is not None:
        text += f" Built in {seconds:.0f} s."
    return text
