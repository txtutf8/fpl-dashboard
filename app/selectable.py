"""Step 5.1: the players FPL hides, and ownership. One rule for the whole dashboard.

FPL hides players with status "u" (unavailable): they left the club, on loan or for good. The FPL app does not
list them, and you cannot pick them. In FPL's saved answer, can_select is false for exactly these players
(106 of 675 on 30 Nov 2026), so the player list's status is enough.
The model and the Track record keep every player: a player can come back (a loan ends early).
Pure functions: tables in, sets and text out.
"""

from __future__ import annotations

import pandas as pd

HIDDEN_STATUS = "u"  # FPL's status "unavailable": the player left the club
MIN_OWNED = 0.1  # % of managers: the spot check's floor for a player with no minutes this season


def hidden(players: pd.DataFrame) -> pd.Series:
    """True for each player FPL hides. A list with no status column hides no one."""
    if "status" not in players.columns:
        return pd.Series(False, index=players.index)
    return players["status"].astype("string").eq(HIDDEN_STATUS).fillna(False).astype(bool)


def hidden_ids(players: pd.DataFrame) -> set[int]:
    """The IDs of the players FPL hides."""
    rows = players[hidden(players)].dropna(subset=["player_id"])
    return {int(p) for p in rows["player_id"]}


def owned_text(pct) -> str:
    """The share of managers who own him, as FPL gives it: "61%" from 10%, "4.5%" below, "–" when unknown."""
    if pct is None or pd.isna(pct):
        return "–"
    pct = float(pct)
    return f"{pct:.0f}%" if pct >= 10 else f"{pct:.1f}%"
