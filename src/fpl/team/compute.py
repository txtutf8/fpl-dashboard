"""Step 1.8, chunk 2: compute your bank, selling prices, free transfers and chips from FPL's answers (tables.py).
Pure functions: tables in, numbers and tables out. Nothing here knows your team ID.

FPL's rules (FPL's rules page, Premier League articles of 14 Aug 2024 and later; settings from bootstrap-static):
- Selling price: if the price now is at or below the buy price, he sells at the price now. Else he sells at the buy
  price plus half the rise, rounded down to £0.1m (FPL: a 50% sell-on fee on the rise, rounded up to £0.1m).
- Buy price: his newest transfer in. For a player from your first squad: his price in your first gameweek.
  Transfers in a Free Hit gameweek do not count: the squad goes back after it.
- Free transfers: one more per gameweek, at most 5 saved (1 + max_extra_free_transfers). Each extra transfer costs
  4 points. After your first gameweek you have 1. A Wildcard or Free Hit gameweek keeps the saved ones, with no new one:
  "four free transfers saved ahead of Gameweek 29 ... activate the Free Hit ... still have four free transfers for
  Gameweek 30" (Premier League, "How to capitalise on having FIVE free transfers", 14 Aug 2024).
  FPL's own cost of each gameweek's transfers (event_transfers_cost) is in the history. When it is above 0, all
  free transfers were used: the next gameweek starts from 1. A gameweek where the rule's cost differs from FPL's
  cost is listed, so the page can say that the number may be wrong (for example a one-off top-up by FPL).
- Chips: FPL's chip sets (bootstrap-static, chips): two sets, GW1–GW19 and GW20–GW38. A chip is used when you played
  a chip of that name inside its set's gameweeks. An unused chip of the first set ends at the GW19 deadline.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import pandas as pd

from .tables import Answers, Settings

FREE_CHIPS = ("wildcard", "freehit")  # these gameweeks keep the saved free transfers and cost no points
FREE_HIT = "freehit"
CHIP_NAMES = {"wildcard": "Wildcard", "freehit": "Free Hit", "bboost": "Bench Boost", "3xc": "Triple Captain"}
SQUAD_COLUMNS = ["player_id", "slot", "starting", "captain", "vice_captain", "buy_price", "bought", "price_now",
                 "selling_price"]


def chip_name(name: str) -> str:
    """FPL's chip code in words. An unknown code (a new chip) shows as FPL writes it."""
    return CHIP_NAMES.get(str(name), str(name))


def pounds(tenths) -> float:
    """£0.1m (FPL's unit) -> £m. NaN stays NaN."""
    return float("nan") if tenths is None or pd.isna(tenths) else round(int(tenths) / 10, 1)


# ---------- selling prices ----------

def selling_price(buy: int, now: int, fee: float = 0.5) -> int:
    """His selling price in £0.1m. At or below the buy price: the price now. Above: the buy price plus (1 - fee) of
    the rise, rounded down to £0.1m. FPL's fee is 0.5."""
    if now <= buy:
        return int(now)
    return int(buy + math.floor((now - buy) * (1 - fee) + 1e-9))


def first_squad_price(prices: pd.DataFrame, first_gameweek: int) -> int | None:
    """His price in your first gameweek (element-summary). With no match that gameweek: the newest earlier match,
    else the first later one. None with no match at all."""
    if prices is None or prices.empty:
        return None
    p = prices.sort_values("gameweek", kind="stable")
    for rows in (p[p["gameweek"] == first_gameweek], p[p["gameweek"] < first_gameweek].iloc[::-1],
                 p[p["gameweek"] > first_gameweek]):
        if len(rows):
            return int(rows["price"].iloc[0])
    return None


def free_hit_gameweeks(chips_played: pd.DataFrame) -> set[int]:
    return {int(g) for g in chips_played.loc[chips_played["name"] == FREE_HIT, "gameweek"]}


def buy_prices(player_ids, transfers: pd.DataFrame, free_hits: set[int], first_gameweek: int,
               price_history: dict) -> dict[int, tuple[int | None, int | None]]:
    """player_id -> (buy price in £0.1m or None, the gameweek he was bought or None for your first squad).
    The newest transfer in counts. Transfers in a Free Hit gameweek do not."""
    t = transfers[~transfers["gameweek"].isin(list(free_hits))]
    t = t.sort_values(["gameweek", "time"], kind="stable")
    newest = {int(r.player_in): (int(r.cost_in), int(r.gameweek)) for r in t.itertuples(index=False)}
    out = {}
    for pid in player_ids:
        pid = int(pid)
        out[pid] = newest[pid] if pid in newest else (first_squad_price(price_history.get(pid), first_gameweek), None)
    return out


def needs_price_history(player_ids, transfers: pd.DataFrame, free_hits: set[int]) -> list[int]:
    """The players with no transfer in (outside Free Hit gameweeks): your first squad. Only they need
    element-summary."""
    bought = set(transfers.loc[~transfers["gameweek"].isin(list(free_hits)), "player_in"].astype(int))
    return sorted(int(p) for p in player_ids if int(p) not in bought)


# ---------- free transfers ----------

@dataclass
class FreeTransfers:
    count: int | None  # for the gameweek after the last row; None: no gameweek yet
    for_gameweek: int | None
    differs: list[int] = field(default_factory=list)  # gameweeks where the rule's cost is not FPL's cost


def free_transfers(history: pd.DataFrame, chips_played: pd.DataFrame, settings: Settings) -> FreeTransfers:
    """The free transfers for the next gameweek, from the history (see the rules at the top of this file)."""
    if history.empty:
        return FreeTransfers(None, None)
    first, last = int(history["gameweek"].min()), int(history["gameweek"].max())
    rows = history.set_index("gameweek")
    chips = dict(zip(chips_played["gameweek"].astype(int), chips_played["name"]))
    free, differs = 1, []  # after your first gameweek you have 1
    for gw in range(first + 1, last + 1):
        made = int(rows.at[gw, "transfers"]) if gw in rows.index else 0
        cost = int(rows.at[gw, "transfers_cost"]) if gw in rows.index else 0
        if chips.get(gw) in FREE_CHIPS:  # kept, no new one; no cost
            if cost != 0:
                differs.append(gw)
            continue
        if settings.hit * max(made - free, 0) != cost:
            differs.append(gw)
        free = 1 if cost > 0 else min(settings.max_saved, max(free - made, 0) + 1)
    return FreeTransfers(free, last + 1, differs)


# ---------- chips ----------

def chips(windows: pd.DataFrame, played: pd.DataFrame, next_gameweek: int | None) -> pd.DataFrame:
    """One row per chip per set: set (1 or 2, by its last gameweek), name, start, stop, status and used_in.
    status: "used" (in used_in), "left" (you can still play it; from start if start is later), "ended" (not used,
    its set ended). Each played chip counts once, in the first set that contains its gameweek."""
    w = windows.sort_values(["stop", "start"], kind="stable").reset_index(drop=True)
    stops = sorted(w["stop"].unique())
    taken: set[int] = set()
    rows = []
    for i, c in w.iterrows():
        used = None
        for j, p in played.iterrows():
            if j not in taken and p["name"] == c["name"] and c["start"] <= p["gameweek"] <= c["stop"]:
                used = int(p["gameweek"])
                taken.add(j)
                break
        if used is not None:
            status = "used"
        elif next_gameweek is not None and next_gameweek > c["stop"]:
            status = "ended"
        else:
            status = "left"
        rows.append({"set": stops.index(c["stop"]) + 1, "name": c["name"], "start": int(c["start"]),
                     "stop": int(c["stop"]), "status": status, "used_in": used})
    return pd.DataFrame(rows, columns=["set", "name", "start", "stop", "status", "used_in"])


# ---------- the whole team ----------

@dataclass
class Team:
    last_gameweek: int | None  # the last passed deadline
    squad_gameweek: int | None  # the deadline of the squad shown (the gameweek before a Free Hit)
    free_hit: int | None  # the last deadline's Free Hit: its squad is not shown
    squad: pd.DataFrame  # SQUAD_COLUMNS; prices in £m
    bank: float | None  # £m
    squad_value: float | None  # £m: the 15 selling prices (None if one is unknown)
    free_transfers: FreeTransfers
    chips: pd.DataFrame
    fetched_at: pd.Timestamp | None = None

    @property
    def chips_left(self) -> int:
        return int((self.chips["status"] == "left").sum()) if len(self.chips) else 0


def build(answers: Answers, prices_now: dict) -> Team:
    """Your team from FPL's answers. prices_now: player_id -> price now in £m (step 2's newest player list)."""
    h = answers.history
    ft = free_transfers(h, answers.chips_played, answers.settings)
    nxt = ft.for_gameweek
    chips_table = chips(answers.settings.chips, answers.chips_played, nxt)
    if h.empty or answers.picks.empty:
        return Team(answers.last_gameweek, answers.squad_gameweek, None, pd.DataFrame(columns=SQUAD_COLUMNS), None, None,
                    ft, chips_table, answers.fetched_at)
    first = int(h["gameweek"].min())
    free_hits = free_hit_gameweeks(answers.chips_played)
    if answers.active_chip == FREE_HIT and answers.last_gameweek is not None:
        free_hits.add(int(answers.last_gameweek))
    squad = answers.picks.copy()
    buys = buy_prices(squad["player_id"], answers.transfers, free_hits, first, answers.price_history)
    rows = []
    for r in squad.itertuples(index=False):
        buy, when = buys[int(r.player_id)]
        now = prices_now.get(int(r.player_id))
        now_tenths = None if now is None or pd.isna(now) else int(round(float(now) * 10))
        sell = (selling_price(buy, now_tenths, answers.settings.sell_on_fee)
                if buy is not None and now_tenths is not None else None)
        rows.append({**r._asdict(), "buy_price": pounds(buy), "bought": when, "price_now": pounds(now_tenths),
                     "selling_price": pounds(sell)})
    squad = pd.DataFrame(rows, columns=SQUAD_COLUMNS)
    bank_row = h[h["gameweek"] == answers.squad_gameweek]
    bank = pounds(bank_row["bank"].iloc[-1]) if len(bank_row) else pounds(h["bank"].iloc[-1])
    sells = squad["selling_price"]
    value = round(float(sells.sum()), 1) if len(sells) and sells.notna().all() else None
    free_hit = int(answers.last_gameweek) if answers.active_chip == FREE_HIT and answers.squad_gameweek != answers.last_gameweek else None
    return Team(answers.last_gameweek, answers.squad_gameweek, free_hit, squad, bank, value, ft, chips_table,
                answers.fetched_at)
