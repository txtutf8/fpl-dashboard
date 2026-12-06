"""Step 1.8, chunk 1: turn FPL's answers about your team into clean tables. Pure functions: answers in, tables out.

Each answer is cut to the fields the step needs as soon as it arrives. Rank, points, the team ID (each transfer row
holds it) and every other field go. So nothing kept in memory names you or ranks you.
Step 4.6: from the picks answer also FPL's automatic substitutions (automatic_subs: element_out and element_in only;
each row there holds the team ID, "entry", and the gameweek: both go).
Prices stay in FPL's unit, £0.1m (whole numbers), so the selling price rounds exactly. compute.py turns them into £m.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

# FPL's own defaults (bootstrap-static, game_settings, saved in the GW13 deadline copy on 1 Dec 2026).
SELL_ON_FEE = 0.5  # transfers_sell_on_fee: you keep half of a rise
MAX_EXTRA_FREE_TRANSFERS = 4  # max_extra_free_transfers: 1 + 4 = at most 5 saved
HIT = 4  # points for each transfer above the free ones (FPL's rules page; not in FPL's settings)
# FPL's chip sets (bootstrap-static, chips, the same copy): name, first and last gameweek. Used only when FPL's
# answer has no chip list.
DEFAULT_CHIPS = (("wildcard", 2, 19), ("freehit", 2, 19), ("bboost", 1, 19), ("3xc", 1, 19),
                 ("wildcard", 20, 38), ("freehit", 20, 38), ("bboost", 20, 38), ("3xc", 20, 38))

HISTORY_COLUMNS = ["gameweek", "bank", "transfers", "transfers_cost"]
CHIP_COLUMNS = ["name", "gameweek"]
PICK_COLUMNS = ["player_id", "slot", "starting", "captain", "vice_captain"]
SUB_COLUMNS = ["player_out", "player_in"]  # step 4.6: FPL's automatic substitutions, in FPL's order
TRANSFER_COLUMNS = ["gameweek", "time", "player_in", "cost_in"]
PRICE_COLUMNS = ["gameweek", "price"]
WINDOW_COLUMNS = ["name", "start", "stop"]


@dataclass
class Settings:
    """FPL's rules for your money and transfers (bootstrap-static)."""
    sell_on_fee: float = SELL_ON_FEE
    max_saved: int = 1 + MAX_EXTRA_FREE_TRANSFERS
    hit: int = HIT
    chips: pd.DataFrame = field(default_factory=lambda: pd.DataFrame(DEFAULT_CHIPS, columns=WINDOW_COLUMNS))


@dataclass
class Answers:
    """Everything step 1.8 reads from FPL, cleaned. No ID, no name, no rank."""
    settings: Settings
    history: pd.DataFrame  # one row per gameweek since the team started: HISTORY_COLUMNS
    chips_played: pd.DataFrame  # CHIP_COLUMNS
    last_gameweek: int | None  # the last passed deadline (the newest history row); None: no gameweek yet
    active_chip: str | None  # the chip played at the last deadline
    squad_gameweek: int | None  # the deadline of the squad in picks (the gameweek before a Free Hit)
    picks: pd.DataFrame  # the 15 players: PICK_COLUMNS
    transfers: pd.DataFrame  # TRANSFER_COLUMNS
    price_history: dict = field(default_factory=dict)  # player_id -> PRICE_COLUMNS (first-squad players only)
    fetched_at: pd.Timestamp | None = None
    # Step 4.6: FPL's automatic substitutions in the last gameweek (SUB_COLUMNS). Empty until FPL makes them, at the end
    # of the gameweek. After a Free Hit at the last deadline: the Free Hit squad's (the squad that played).
    automatic_subs: pd.DataFrame = field(default_factory=lambda: pd.DataFrame(columns=SUB_COLUMNS))


def _frame(rows: list[dict], columns: list[str]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=columns)


def _int(value, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def settings(bootstrap: dict) -> Settings:
    """The sell-on fee, the most free transfers you can save, and the chip sets, from bootstrap-static.
    A missing field keeps FPL's value from 1 Dec 2026 (the defaults above)."""
    gs = (bootstrap or {}).get("game_settings") or {}
    fee = gs.get("transfers_sell_on_fee")
    extra = gs.get("max_extra_free_transfers")
    windows = [{"name": str(c.get("name")), "start": _int(c.get("start_event"), 1), "stop": _int(c.get("stop_event"), 38)}
               for c in (bootstrap or {}).get("chips") or [] if c.get("name")]
    return Settings(sell_on_fee=float(fee) if isinstance(fee, (int, float)) else SELL_ON_FEE,
                    max_saved=1 + (int(extra) if isinstance(extra, int) else MAX_EXTRA_FREE_TRANSFERS),
                    chips=_frame(windows, WINDOW_COLUMNS) if windows else Settings().chips)


def history(answer: dict) -> pd.DataFrame:
    """entry/{id}/history/, "current": one row per gameweek, oldest first. bank in £0.1m. Rank and points go."""
    rows = [{"gameweek": _int(r.get("event")), "bank": _int(r.get("bank")), "transfers": _int(r.get("event_transfers")),
             "transfers_cost": _int(r.get("event_transfers_cost"))}
            for r in (answer or {}).get("current") or [] if r.get("event") is not None]
    return _frame(rows, HISTORY_COLUMNS).sort_values("gameweek", kind="stable").reset_index(drop=True)


def chips_played(answer: dict) -> pd.DataFrame:
    """entry/{id}/history/, "chips": each chip you played and its gameweek."""
    rows = [{"name": str(c.get("name")), "gameweek": _int(c.get("event"))}
            for c in (answer or {}).get("chips") or [] if c.get("name") and c.get("event") is not None]
    return _frame(rows, CHIP_COLUMNS).sort_values("gameweek", kind="stable").reset_index(drop=True)


def picks(answer: dict) -> tuple[pd.DataFrame, str | None]:
    """entry/{id}/event/{gw}/picks/: the 15 players in FPL's order (slot 1–11 start, 12–15 the bench in order),
    and the chip played in that gameweek. Points and rank (entry_history) go."""
    rows = [{"player_id": _int(p.get("element")), "slot": _int(p.get("position")),
             "starting": _int(p.get("position")) <= 11, "captain": bool(p.get("is_captain")),
             "vice_captain": bool(p.get("is_vice_captain"))}
            for p in (answer or {}).get("picks") or [] if p.get("element") is not None]
    chip = (answer or {}).get("active_chip")
    return _frame(rows, PICK_COLUMNS).sort_values("slot").reset_index(drop=True), (str(chip) if chip else None)


def automatic_subs(answer: dict) -> pd.DataFrame:
    """entry/{id}/event/{gw}/picks/, "automatic_subs" (step 4.6): each substitution FPL made at the end of the
    gameweek, in FPL's order: the starter who went off (element_out) and the bench player who came on (element_in).
    The row's team ID ("entry") and gameweek go."""
    rows = [{"player_out": _int(a.get("element_out")), "player_in": _int(a.get("element_in"))}
            for a in (answer or {}).get("automatic_subs") or []
            if isinstance(a, dict) and a.get("element_out") is not None and a.get("element_in") is not None]
    return _frame(rows, SUB_COLUMNS)


def transfers(answer: list) -> pd.DataFrame:
    """entry/{id}/transfers/: each player bought, his cost in £0.1m and the gameweek. The row's team ID goes."""
    rows = [{"gameweek": _int(t.get("event")), "time": str(t.get("time") or ""), "player_in": _int(t.get("element_in")),
             "cost_in": _int(t.get("element_in_cost"))}
            for t in answer or [] if isinstance(t, dict) and t.get("element_in") is not None]
    return _frame(rows, TRANSFER_COLUMNS)


def prices(answer: dict) -> pd.DataFrame:
    """element-summary/{player}/, "history": his price (£0.1m) in each match this season, by gameweek."""
    rows = [{"gameweek": _int(r.get("round")), "price": _int(r.get("value"))}
            for r in (answer or {}).get("history") or [] if r.get("round") is not None and r.get("value") is not None]
    return _frame(rows, PRICE_COLUMNS)
