"""Step 6a: the pitch view. One component for two tabs: "Your team" (step 6a) and "Model team" (step 6a.1).

Plain inputs in, HTML text out: a list of starters, a bench in order, a captain, a vice and the out player of a move.
It knows nothing about FPL, the model or the optimizer, so step 6a.1 can give it the model's own team.
Step 6a.1: the model team's pitch shows the squad that plays, after its move: the new player is marked IN (incoming).
- The 11 in rows: GK, DEF, MID, FWD. The bench in order below the pitch.
- Each card: FPL's short name, next gameweek's points, a C or V badge, an orange edge when FPL flags him, and OUT when a
  move sells him.
- Phone first (docs/design.md, "Pitch view"): a row of 5 cards fits 390 px without a sideways scroll. The cards shrink
  (about 64 px each at 390 px) and a long name ends in "…".
Every text from the data is escaped.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from html import escape

ROWS = ("GK", "DEF", "MID", "FWD")


@dataclass(frozen=True)
class Card:
    player_id: int
    name: str  # FPL's short name
    position: str  # GK, DEF, MID or FWD
    points: float | None  # next gameweek's projected points; None: unknown
    flagged: bool = False  # FPL flags him (injured, doubtful, suspended, unavailable)


def _points(x) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    return f"{x:.1f}"


def card(c: Card, captain: int | None = None, vice: int | None = None, out: int | None = None,
         order: int | None = None, incoming: int | None = None) -> str:
    """One player card. order: his place on the bench (1 to 4). incoming: the player a move bought (step 6a.1)."""
    classes = ["pc"] + (["flag"] if c.flagged else []) + (["out"] if c.player_id == out else [])
    badge = ""
    if c.player_id == captain:
        badge = "<span class='badge c' title='Captain'>C</span>"
    elif c.player_id == vice:
        badge = "<span class='badge v' title='Vice-captain'>V</span>"
    tag = "<span class='tag'>OUT</span>" if c.player_id == out else ""
    if c.player_id == incoming and c.player_id != out:
        tag = "<span class='tag in'>IN</span>"
    place = f"<span class='ord'>{order}</span>" if order is not None else ""
    label = (f"{c.name}, {c.position}, {_points(c.points)} points" + (", flagged by FPL" if c.flagged else "")
             + (", bought this gameweek" if tag.endswith("IN</span>") else ""))
    return (f"<div class='{' '.join(classes)}' data-pid='{c.player_id}' aria-label='{escape(label)}'>{badge}{tag}{place}"
            f"<div class='nm'>{escape(c.name)}</div><div class='pt'>{_points(c.points)}</div></div>")


def pitch(starters: list[Card], bench: list[Card], captain: int | None = None, vice: int | None = None,
          out: int | None = None, incoming: int | None = None) -> str:
    """The 11 on a pitch in rows (GK, DEF, MID, FWD, in the order given), and the bench in order below it."""
    rows = []
    for pos in ROWS:
        cards = [card(c, captain, vice, out, incoming=incoming) for c in starters if c.position == pos]
        if cards:
            rows.append(f"<div class='prow'>{''.join(cards)}</div>")
    other = [card(c, captain, vice, out, incoming=incoming) for c in starters if c.position not in ROWS]
    if other:
        rows.append(f"<div class='prow'>{''.join(other)}</div>")
    subs = "".join(card(c, captain, vice, out, order=i + 1, incoming=incoming) for i, c in enumerate(bench))
    return (f"<div class='pitch' role='list' aria-label='Best 11'>{''.join(rows)}</div>"
            f"<div class='bench'><div class='blbl'>Bench, in order</div><div class='prow'>{subs}</div></div>")
