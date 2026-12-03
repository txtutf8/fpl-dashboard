"""Step 6a, chunk 4: the numbers and words of the advice in "Your team". Plain tables in, plain rows and text out
(no Streamlit here). The step files are docs/steps/step-6a-this-week.md and docs/steps/step-6b-transfer-plan.md.

- build(): your team (step 1.8) as plain inputs for the optimizer (src.fpl.optimizer), with the page's data: step 2's
  newest player list, the engine's rows behind the projections, step 1.9's price marks and step 5.1's hidden players.
  Step 6b: it gives the transfer plan (src.fpl.optimizer.plan); step 6a's advice comes with it, on the same draws.
- cards(): the pitch's cards (app/pitch.py) for the best 11 and the bench.
- alerts(): one line per flagged player in your 15.
- Lines: this week's moves or "save", the captain, the notes (rule 8: stale data, low confidence) and the settings used.
- plan_rows(): step 6b's strip "Plan", one row per gameweek: the moves or "Save", the hit, the free transfers and the
  captain. This week is fixed; the later weeks are planned and can change.
Never your name, team name, rank or ID: the optimizer gets only the 15 player IDs, their selling prices, the bank and the
free transfers.
"""

from __future__ import annotations

import pandas as pd

from src.fpl import optimizer as O
from src.fpl.optimizer import plan as PL

from . import projections_view as PV
from . import selectable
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


def build(team, data, settings: O.Settings, now=None) -> PL.Plan:
    """The plan for your squad from the page's data (sources.ProjectionData). Step 6a's advice is in its `advice`."""
    if getattr(data, "engine_rows", None) is None:
        raise AdviceError(NO_INPUTS)
    return PL.make(squad(team), data.players, data.engine_rows, data.made_for, data.engine_settings, settings,
                   marks(data, now), selectable.hidden_ids(data.players))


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


def cards(advice: O.Advice, data) -> tuple[list[Card], list[Card]]:
    """(the 11's cards, the bench's cards in order)."""
    info = _info(data)

    def one(pid: int) -> Card:
        p = info.loc[pid] if pid in info.index else None
        return Card(pid, str(p["name"]) if p is not None else f"Player {pid}",
                    str(p["position"]) if p is not None else "", advice.xpts.get(pid), flagged(p))

    lineup = advice.lineup
    return [one(p) for p in lineup.starters], [one(p) for p in lineup.bench]


def alerts(team, advice: O.Advice | None, data) -> list[str]:
    """One line per flagged player in your 15: "Saka: Doubtful, 75%. Knee injury. Starts in the best 11." """
    info = _info(data)
    starters = set(advice.lineup.starters) if advice is not None and advice.lineup is not None else None
    out = []
    for pid in team.squad["player_id"].astype("int64"):
        p = info.loc[pid] if pid in info.index else None
        if not flagged(p):
            continue
        word, news = flag(p.get("status"), p.get("chance_next"), p.get("news"))
        text = f"{p['name']}: {word}."
        if news:
            text += f" {news.rstrip('.')}."
        if starters is not None:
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


def move_line(plan: PL.Plan, data) -> str:
    """This week's decision in words (step 6b):
    "This week: X → Y, A → B (−4). The plan gains +3.1 points over 6 gameweeks …, better in 8 of 10. It makes 2 more
    moves later.", "This week: save the transfer. The plan gains …", or "Hold: save the transfer. No plan passes …"."""
    n = names(data)
    over = _gws(int(plan.settings.get("horizon", len(plan.weeks) or 1)))
    if plan.status == PL.MOVE:
        c = plan.chosen
        hit = f" (−{plan.hit})" if plan.hit else ""
        later = _later(c)
        more = f" It makes {later} more move{'' if later == 1 else 's'} later." if later else ""
        return f"This week: {pairs(plan.moves, n)}{hit}. The plan gains {_numbers(c, over)}.{more}"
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
        return (f"Hold: save the transfer. No plan passes the margin. The best plan ({what}) gains "
                f"{_numbers(b, over)}.")
    if plan.status == PL.NO_MOVE:
        return f"Hold: {plan.problem[0].lower()}{plan.problem[1:]}" if plan.problem else "Hold: no move is worked out."
    return plan.problem


def captain_line(advice: O.Advice, data) -> str:
    n = names(data)
    lineup = advice.lineup
    return (f"Captain {n.get(lineup.captain, lineup.captain)}, vice {n.get(lineup.vice, lineup.vice)}. The captain "
            f"scores at least as much as the vice in {advice.captain_better_in} of 10 simulations.")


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
    return [{"gameweek": w.gameweek, "moves": pairs(w.moves, n) if w.moves else "Save", "hit": w.hit, "free": w.free,
             "captain": n.get(w.lineup.captain, str(w.lineup.captain)) if w.lineup is not None else "–",
             "fixed": w.fixed} for w in plan.weeks]


def low_confidence(advice: O.Advice, data, incoming=None) -> list[str]:
    """Rule 8: the starters (and the in players of this week's moves; without them, of the first move shown) whose
    next projection is low confidence, as "Name (reason)". A double gameweek takes its lowest label."""
    proj = data.projections
    if "confidence" not in proj.columns or advice.lineup is None:
        return []
    nxt = proj[proj["target_gameweek"] == advice.gameweek].dropna(subset=["confidence"])
    if incoming is None:
        incoming = [advice.moves[0].in_id] if advice.moves else []
    who = list(advice.lineup.starters) + [p for p in incoming if p not in advice.lineup.starters]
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


def notes(advice: O.Advice, data, warnings: list[str] | None, incoming=None) -> list[str]:
    """Rule 8: say when the advice stands on stale data or low-confidence numbers."""
    out = []
    if warnings:
        out.append(STALE_NOTE)
    low = low_confidence(advice, data, incoming)
    if low:
        out.append(f"Low confidence: {', '.join(low)}. These numbers stand on little data.")
    return out


def settings_line(advice: O.Advice, data, seconds: float | None = None, plan: PL.Plan | None = None) -> str:
    """"For your squad at the GW12 deadline. Settings: horizon 6, 7 of 10, 1.0 point; with a hit 8 of 10, 2.0 points;
    up to 2 moves a week, 20 plans kept. Projections made 14:05 UTC." """
    s = advice.settings
    where = f"the GW{advice.squad_gameweek} deadline" if advice.squad_gameweek else "the last deadline"
    text = (f"For your squad at {where}. Settings: horizon {s['horizon']}, {s['min_share'] * 10:g} of 10, "
            f"{s['min_gain']:.1f} point{'' if s['min_gain'] == 1 else 's'}")
    p = plan.settings if plan is not None else {}
    if "hit_min_share" in p:
        text += (f"; with a hit {p['hit_min_share'] * 10:g} of 10, {p['hit_min_gain']:.1f} point"
                 f"{'' if p['hit_min_gain'] == 1 else 's'}; up to {p['max_moves']} move"
                 f"{'' if p['max_moves'] == 1 else 's'} a week, {p['beam']} plans kept")
    text += "."
    made = getattr(data, "made_at", None)
    if made is not None:
        text += f" Projections made {made:%H:%M} UTC."
    if seconds is not None:
        text += f" Built in {seconds:.0f} s."
    return text
