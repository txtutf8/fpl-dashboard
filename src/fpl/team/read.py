"""Step 1.8, chunk 1: read your team live from FPL. Nothing is written to a file.

The endpoints (public, no login):
- bootstrap-static/: game_settings (transfers_sell_on_fee, max_extra_free_transfers) and chips (the two sets).
- entry/{id}/history/: per gameweek bank, transfers and their cost; the chips you played.
- entry/{id}/event/{gw}/picks/: the 15 players at a deadline, captain, bench order, the chip played, and (step 4.6)
  FPL's automatic substitutions in that gameweek.
- entry/{id}/transfers/: each player bought, his cost and the gameweek (the buy prices).
- element-summary/{player}/: a player's price per gameweek (the buy price of a player in your first squad).
Never entry/{id}/ (your name, team name, region and rank) and never my-team/{id}/ (it needs your password).

The team ID goes only into the address of a request. It never goes into a file, a log, an error message, the
answers kept in memory or the page. Errors are this module's TeamError, with a fixed message: the error of the
web library would hold the address, and so the ID.
"""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests

from . import compute, tables

BASE = "https://fantasy.premierleague.com/api/"
TIMEOUT = 20  # seconds per request
WORKERS = 5  # element-summary requests at the same time (your first squad: up to 15)
ENV = "FPL_TEAM_ID"  # the app's secret, or an environment variable for a local run
HEADERS = {"User-Agent": "fpl-dashboard (personal project)"}

NO_ANSWER = "FPL did not answer. Try again later."
NO_TEAM = "FPL has no team with the ID in the app's secrets. Check the ID."
BAD_ID = "The team ID in the app's secrets is not a whole number. Check the ID."


class TeamError(Exception):
    """A failed read, with a message that is safe to show: no address and no ID."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def read_id(secret=None, environ=None) -> str | None:
    """The team ID: the app's secret, else the FPL_TEAM_ID environment variable. None when neither is set.
    TeamError(BAD_ID) when it is not a whole number above 0. The message never holds the value."""
    environ = os.environ if environ is None else environ
    raw = secret if secret is not None and str(secret).strip() != "" else environ.get(ENV)
    if raw is None:
        return None
    text = str(raw).strip().strip("\"'").strip()
    if text == "":
        return None
    if not (text.isascii() and text.isdigit()) or len(text) > 12 or int(text) == 0:
        raise TeamError(BAD_ID)
    return str(int(text))


def get_json(path: str, missing: str = NO_ANSWER):
    """FPL's answer to one request (BASE + path). Any failure raises TeamError: missing for 404 ("not found"),
    else NO_ANSWER (no connection, a timeout, "The game is being updated", an answer that is not JSON)."""
    try:
        response = requests.get(BASE + path, timeout=TIMEOUT, headers=HEADERS)
    except requests.RequestException:
        raise TeamError(NO_ANSWER) from None
    if response.status_code == 404:
        raise TeamError(missing) from None
    if response.status_code != 200:
        raise TeamError(NO_ANSWER) from None
    try:
        return response.json()
    except ValueError:
        raise TeamError(NO_ANSWER) from None


def fetch(team_id: str, get=get_json, now: pd.Timestamp | None = None) -> tables.Answers:
    """Read your team from FPL. get(path, missing) answers one request (tests give hand-made answers).
    The squad is the one at the last passed deadline. After a Free Hit it is the squad before it: that one comes back."""
    team_id = read_id(team_id, environ={})
    if team_id is None:
        raise TeamError(BAD_ID)
    entry = f"entry/{team_id}/"
    settings = tables.settings(get("bootstrap-static/", NO_ANSWER))
    answer = get(entry + "history/", NO_TEAM)
    history, played = tables.history(answer), tables.chips_played(answer)
    fetched_at = pd.Timestamp.now(tz="UTC") if now is None else now
    if history.empty:  # the start of a season: no gameweek yet
        return tables.Answers(settings, history, played, None, None, None, pd.DataFrame(columns=tables.PICK_COLUMNS),
                              pd.DataFrame(columns=tables.TRANSFER_COLUMNS), {}, fetched_at)
    last = int(history["gameweek"].max())
    answer = get(f"{entry}event/{last}/picks/", NO_ANSWER)
    picks, chip = tables.picks(answer)
    subs = tables.automatic_subs(answer)  # step 4.6: the last gameweek's, also after a Free Hit (that squad played)
    squad_gameweek = last
    if chip == compute.FREE_HIT and last > int(history["gameweek"].min()):
        squad_gameweek = last - 1
        picks, _ = tables.picks(get(f"{entry}event/{squad_gameweek}/picks/", NO_ANSWER))
    transfers = tables.transfers(get(entry + "transfers/", NO_ANSWER))
    free_hits = compute.free_hit_gameweeks(played) | ({last} if chip == compute.FREE_HIT else set())
    first_squad = compute.needs_price_history(picks["player_id"], transfers, free_hits)
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        answers = list(pool.map(lambda pid: get(f"element-summary/{pid}/", NO_ANSWER), first_squad))
    price_history = {pid: tables.prices(a) for pid, a in zip(first_squad, answers)}
    return tables.Answers(settings, history, played, last, chip, squad_gameweek, picks, transfers, price_history,
                          fetched_at, subs)
