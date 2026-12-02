"""Step 4.5, chunk 1: read the gameweek live from FPL. Nothing is written to a file.

The same way as step 1.8 (src.fpl.team.read): requests with a time limit, and every failure is one fixed message
(LiveError), with no address in it. The page keeps the answers 10 minutes.
- fetch(gameweek): event/{gw}/live/ and fixtures/?event={gw}. Neither holds a team ID.
- picks(team_id, gameweek): your 15 players at one deadline (step 1.8's own reader and cleaner). Only after a Free Hit
  at the live deadline: step 1.8 then gives the squad from before it, and the Free Hit squad is the one that scores.
"""

from __future__ import annotations

import pandas as pd

from src.fpl.team import read as team_read
from src.fpl.team import tables as team_tables

from . import tables
from .status import Live

NO_ANSWER = team_read.NO_ANSWER  # "FPL did not answer. Try again later."
UNEXPECTED = "FPL's answer was not as expected. Try again later."


class LiveError(Exception):
    """A failed live read, with a message that is safe to show: no address and no ID."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def _get(get, path: str):
    """One answer. get(path, missing): default step 1.8's reader, looked up at each call (tests give hand-made
    answers, and the page tests stop any real request). Any failure: LiveError."""
    get = team_read.get_json if get is None else get
    try:
        return get(path, NO_ANSWER)
    except team_read.TeamError as exc:
        raise LiveError(exc.message) from None


def fetch(gameweek: int, get=None, now: pd.Timestamp | None = None) -> Live:
    """FPL's live answers about one gameweek, cleaned. LiveError(NO_ANSWER) when FPL does not answer,
    LiveError(UNEXPECTED) when an answer is not in FPL's form."""
    gameweek = int(gameweek)
    live = _get(get, f"event/{gameweek}/live/")
    fixtures = _get(get, f"fixtures/?event={gameweek}")
    try:
        out = Live(gameweek, tables.players(live, gameweek), tables.matches(live), tables.fixtures(fixtures),
                   pd.Timestamp.now(tz="UTC") if now is None else now)
    except (ValueError, TypeError, KeyError):
        raise LiveError(UNEXPECTED) from None
    return out


def picks(team_id: str, gameweek: int, get=None) -> tuple[pd.DataFrame, str | None]:
    """Your 15 players at one deadline and the chip played then (step 1.8's cleaner: no ID, rank or points)."""
    try:
        team_id = team_read.read_id(team_id, environ={})
    except team_read.TeamError as exc:
        raise LiveError(exc.message) from None
    if team_id is None:
        raise LiveError(team_read.BAD_ID)
    answer = _get(get, f"entry/{team_id}/event/{int(gameweek)}/picks/")
    try:
        return team_tables.picks(answer)
    except (ValueError, TypeError, KeyError, AttributeError):
        raise LiveError(UNEXPECTED) from None
