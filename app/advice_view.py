"""Step 6a, chunk 4: the numbers and words of the advice in "Your team". Plain tables in, plain rows and text out
(no Streamlit here). The step file is docs/steps/step-6a-this-week.md.

- build(): your team (step 1.8) as plain inputs for the optimizer (src.fpl.optimizer), with the page's data: step 2's
  newest player list, the engine's rows behind the projections, step 1.9's price marks and step 5.1's hidden players.
- cards(): the pitch's cards (app/pitch.py) for the best 11 and the bench.
- alerts(): one line per flagged player in your 15.
- Lines: the move or "hold", the captain, the notes (rule 8: stale data, low confidence) and the settings used.
Never your name, team name, rank or ID: the optimizer gets only the 15 player IDs, their selling prices, the bank and the
free transfers.
"""

from __future__ import annotations

import pandas as pd

from src.fpl import optimizer as O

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


def build(team, data, settings: O.Settings, now=None) -> O.Advice:
    """The advice for your squad from the page's data (sources.ProjectionData)."""
    if getattr(data, "engine_rows", None) is None:
        raise AdviceError(NO_INPUTS)
    return O.advise(squad(team), data.players, data.engine_rows, data.made_for, data.engine_settings, settings,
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


def move_line(advice: O.Advice, data) -> str:
    """"Suggested: X → Y, +2.4 points over 6 gameweeks, better in 8 of 10." or "Hold: save the transfer. …"."""
    n = names(data)
    over = _gws(len(advice.horizon))
    if advice.status == O.MOVE:
        m = advice.suggested
        return (f"Suggested: {n.get(m.out_id, m.out_id)} → {n.get(m.in_id, m.in_id)}, "
                f"{'+' if m.gain >= 0 else ''}{_pts(m.gain)} points over {over}, better in {m.better_in} of 10.")
    if advice.status == O.HOLD:
        m = advice.moves[0]
        return (f"Hold: save the transfer. The best move ({n.get(m.out_id, m.out_id)} → {n.get(m.in_id, m.in_id)}) "
                f"gains {_pts(m.gain)} points over {over}, better in {m.better_in} of 10.")
    if advice.status == O.NO_MOVE:
        return f"Hold: {advice.problem[0].lower()}{advice.problem[1:]}"
    return advice.problem


def captain_line(advice: O.Advice, data) -> str:
    n = names(data)
    lineup = advice.lineup
    return (f"Captain {n.get(lineup.captain, lineup.captain)}, vice {n.get(lineup.vice, lineup.vice)}. The captain "
            f"scores at least as much as the vice in {advice.captain_better_in} of 10 simulations.")


def move_rows(advice: O.Advice, data) -> list[dict]:
    """The moves shown (the suggestion first, else by gain): out, in, gain, better in N of 10, bank after, and whether it
    is the suggestion."""
    n = names(data)
    return [{"out": n.get(m.out_id, str(m.out_id)), "in": n.get(m.in_id, str(m.in_id)), "gain": m.gain,
             "better_in": m.better_in, "bank_after": m.bank_after, "signal": m.signal,
             "suggested": advice.suggested is not None and m == advice.suggested} for m in advice.moves]


def low_confidence(advice: O.Advice, data) -> list[str]:
    """Rule 8: the starters (and the in player of the first move shown) whose next projection is low confidence,
    as "Name (reason)". A double gameweek takes its lowest label."""
    proj = data.projections
    if "confidence" not in proj.columns or advice.lineup is None:
        return []
    nxt = proj[proj["target_gameweek"] == advice.gameweek].dropna(subset=["confidence"])
    who = list(advice.lineup.starters) + ([advice.moves[0].in_id] if advice.moves else [])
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


def notes(advice: O.Advice, data, warnings: list[str] | None) -> list[str]:
    """Rule 8: say when the advice stands on stale data or low-confidence numbers."""
    out = []
    if warnings:
        out.append(STALE_NOTE)
    low = low_confidence(advice, data)
    if low:
        out.append(f"Low confidence: {', '.join(low)}. These numbers stand on little data.")
    return out


def settings_line(advice: O.Advice, data, seconds: float | None = None) -> str:
    """"For your squad at the GW12 deadline. Settings: horizon 6, 7 of 10, 1.0 point. Projections made 14:05 UTC." """
    s = advice.settings
    where = f"the GW{advice.squad_gameweek} deadline" if advice.squad_gameweek else "the last deadline"
    text = (f"For your squad at {where}. Settings: horizon {s['horizon']}, {s['min_share'] * 10:g} of 10, "
            f"{s['min_gain']:.1f} point{'' if s['min_gain'] == 1 else 's'}.")
    made = getattr(data, "made_at", None)
    if made is not None:
        text += f" Projections made {made:%H:%M} UTC."
    if seconds is not None:
        text += f" Built in {seconds:.0f} s."
    return text
