"""Hand-made FPL answers for step 1.8's tests. No real team ID and no real manager's data.

TEAM_ID is above 100 million. FPL has about 12 million teams; FPL answered "No Entry matches the given query" (404)
for this ID on 2 Dec 2026. Each answer has the fields of FPL's real answers (their names checked on 2 Dec 2026),
with made-up values. The private fields (rank, points, the team ID in each transfer) are in the answers on purpose:
the tests prove that they go.

Two worlds:
- season(): a team that started in GW3. Transfers in GW4 to GW6, a Wildcard in GW8, a hit in GW11, a Free Hit in GW12
  (the last deadline). The squad shown is the one from GW11. Expected numbers: EXPECTED_* below, worked out by hand.
- page_world(): a team that started in GW1, for the page tests, with the 7 players of tests/app/fake_app.py and 8
  players that step 2's list does not have.
"""

from __future__ import annotations

import copy

from src.fpl.team import NO_ANSWER, TeamError

TEAM_ID = "999999999"
ENTRY = f"entry/{TEAM_ID}/"

# FPL's chip sets, as in bootstrap-static on 1 Dec 2026.
CHIP_SETS = [("wildcard", 2, 19), ("wildcard", 20, 38), ("freehit", 2, 19), ("bboost", 1, 19), ("3xc", 1, 19),
             ("freehit", 20, 38), ("bboost", 20, 38), ("3xc", 20, 38)]


def bootstrap(fee=0.5, extra=4, chips=CHIP_SETS) -> dict:
    """The parts of bootstrap-static that step 1.8 reads, and a few it does not."""
    return {"game_settings": {"transfers_sell_on_fee": fee, "max_extra_free_transfers": extra, "squad_squadsize": 15,
                              "transfers_cap": 20, "element_sell_at_purchase_price": False},
            "chips": [{"id": i + 1, "name": n, "number": 1, "start_event": a, "stop_event": b,
                       "chip_type": "transfer" if n in ("wildcard", "freehit") else "team", "overrides": {}}
                      for i, (n, a, b) in enumerate(chips)],
            "events": [], "elements": []}


def history(rows: list[tuple[int, int, int, int]], chips: list[tuple[str, int]]) -> dict:
    """entry/{id}/history/. rows: (gameweek, bank, transfers, cost). Rank and points are made up."""
    return {"current": [{"event": gw, "points": 50 + gw, "total_points": 600 + gw, "rank": 123456 + gw,
                         "rank_sort": 123456 + gw, "overall_rank": 765432 - gw, "percentile_rank": 10,
                         "overall_rank_percentage": "10.5", "bank": bank, "value": 1000 + gw,
                         "event_transfers": made, "event_transfers_cost": cost, "points_on_bench": 3}
                        for gw, bank, made, cost in rows],
            "past": [{"season_name": "2025/26", "total_points": 2345, "rank": 98765, "rank_percentage": "1.2"}],
            "chips": [{"name": n, "time": f"2026-10-{gw:02d}T10:00:00Z", "event": gw} for n, gw in chips]}


def picks(slots: list[int], captain: int, vice: int, gameweek: int, chip: str | None = None,
          subs: list[tuple[int, int]] = ()) -> dict:
    """entry/{id}/event/{gw}/picks/. slots: the 15 player IDs in FPL's order (1–11 start, 12–15 the bench).
    subs (step 4.6): FPL's automatic substitutions, (out, in). Each row holds the team ID ("entry"), as FPL's rows do."""
    return {"active_chip": chip,
            "automatic_subs": [{"entry": int(TEAM_ID), "element_in": i, "element_out": o, "event": gameweek}
                               for o, i in subs],
            "entry_history": {"event": gameweek, "points": 61, "total_points": 700, "rank": 222222, "rank_sort": 222222,
                              "overall_rank": 333333, "percentile_rank": 5, "overall_rank_percentage": "3.1",
                              "bank": 5, "value": 1010, "event_transfers": 0, "event_transfers_cost": 0,
                              "points_on_bench": 2},
            "picks": [{"element": pid, "position": i + 1, "multiplier": 2 if pid == captain else (1 if i < 11 else 0),
                       "is_captain": pid == captain, "is_vice_captain": pid == vice, "element_type": 3}
                      for i, pid in enumerate(slots)]}


def transfer(gameweek: int, player_in: int, cost_in: int, player_out: int = 999, cost_out: int = 50) -> dict:
    """One row of entry/{id}/transfers/. It holds the team ID ("entry"), as FPL's rows do."""
    return {"element_in": player_in, "element_in_cost": cost_in, "element_out": player_out,
            "element_out_cost": cost_out, "entry": int(TEAM_ID), "event": gameweek,
            "time": f"2026-10-{gameweek:02d}T09:{player_in % 60:02d}:00.000000Z"}


def summary(player_id: int, prices: dict[int, int]) -> dict:
    """element-summary/{player}/: his price (£0.1m) in each gameweek's match."""
    return {"fixtures": [], "history_past": [],
            "history": [{"element": player_id, "fixture": 100 + gw, "round": gw, "value": v, "total_points": 2,
                         "minutes": 90, "opponent_team": 1, "was_home": True} for gw, v in sorted(prices.items())]}


class FakeFPL:
    """Answers one request from a dict of path -> answer. A path in fail raises NO_ANSWER (FPL down, "The game is
    being updated"); a path with no answer raises the caller's "missing" message (FPL's 404)."""

    def __init__(self, answers: dict, fail=()):
        self.answers, self.fail, self.calls = answers, set(fail), []

    def __call__(self, path: str, missing: str):
        self.calls.append(path)
        if path in self.fail:
            raise TeamError(NO_ANSWER)
        if path not in self.answers:
            raise TeamError(missing)
        return copy.deepcopy(self.answers[path])


# ---------- the season world (expected numbers worked out by hand) ----------

SQUAD = list(range(101, 116))  # GW11's squad: 101 GK, 102–111 outfield, bench 112 (GK), 113, 114, 115
CAPTAIN, VICE = 107, 108
FREE_HIT_SQUAD = list(range(120, 135))
FREE_HIT_SUBS = [(123, 131)]  # step 4.6: FPL's automatic substitution in GW12 (the Free Hit squad played)
# (gameweek, bank £0.1m, transfers, FPL's cost). Free transfers by hand: after GW3 (first) 1; GW4 1 made -> 1;
# GW5 1 made -> 1; GW6 1 made -> 1; GW7 0 -> 2; GW8 Wildcard keeps 2 (no new one); GW9 -> 3; GW10 -> 4;
# GW11 5 made with 4 free: cost 4 -> 1; GW12 Free Hit keeps 1. So 1 for GW13.
HISTORY_ROWS = [(3, 5, 0, 0), (4, 5, 1, 0), (5, 0, 1, 0), (6, 10, 1, 0), (7, 10, 0, 0), (8, 12, 6, 0), (9, 12, 0, 0),
                (10, 12, 0, 0), (11, 15, 5, 4), (12, 3, 4, 0)]
CHIPS_PLAYED = [("wildcard", 8), ("freehit", 12)]
TRANSFERS = [
    transfer(4, 106, 45), transfer(5, 104, 80), transfer(6, 116, 50, player_out=106),
    *[transfer(8, p, c) for p, c in ((105, 60), (107, 100), (108, 70), (110, 65), (114, 45), (117, 50))],
    *[transfer(11, p, c) for p, c in ((106, 47), (109, 55), (111, 90), (115, 40), (118, 50))],
    # the Free Hit: 110 sold and bought back at 68 (ignored: the squad goes back), and three others
    transfer(12, 110, 68, player_out=110), transfer(12, 120, 60), transfer(12, 121, 61), transfer(12, 122, 62),
]
# Your first squad: the price in each gameweek's match. 103 had no match in GW3 (the newest earlier one counts);
# 113 has only later matches (the first later one counts).
FIRST_SQUAD = {101: {3: 45, 4: 46}, 102: {3: 50, 4: 49}, 103: {2: 55, 4: 56}, 112: {3: 40}, 113: {5: 60, 6: 61}}
PRICES_NOW = {101: 4.7, 102: 4.8, 103: 5.8, 104: 7.9, 105: 6.3, 106: 5.0, 107: 10.4, 108: 7.0, 109: 5.4, 110: 6.9,
              111: 9.1, 112: 4.0, 113: 6.5, 114: 4.6, 115: 4.0}
EXPECTED_BUY = {101: 4.5, 102: 5.0, 103: 5.5, 104: 8.0, 105: 6.0, 106: 4.7, 107: 10.0, 108: 7.0, 109: 5.5, 110: 6.5,
                111: 9.0, 112: 4.0, 113: 6.0, 114: 4.5, 115: 4.0}
EXPECTED_SELL = {101: 4.6, 102: 4.8, 103: 5.6, 104: 7.9, 105: 6.1, 106: 4.8, 107: 10.2, 108: 7.0, 109: 5.4, 110: 6.7,
                 111: 9.0, 112: 4.0, 113: 6.2, 114: 4.5, 115: 4.0}
EXPECTED_VALUE = 90.8  # the sum of EXPECTED_SELL
EXPECTED_BANK = 1.5  # GW11's bank: the Free Hit's bank (0.3) goes with its squad
EXPECTED_FREE = 1


def season() -> FakeFPL:
    answers = {
        "bootstrap-static/": bootstrap(),
        ENTRY + "history/": history(HISTORY_ROWS, CHIPS_PLAYED),
        ENTRY + "event/12/picks/": picks(FREE_HIT_SQUAD, 125, 126, 12, chip="freehit", subs=FREE_HIT_SUBS),
        ENTRY + "event/11/picks/": picks(SQUAD, CAPTAIN, VICE, 11, subs=[(101, 112)]),
        ENTRY + "transfers/": TRANSFERS,
        **{f"element-summary/{pid}/": summary(pid, prices) for pid, prices in FIRST_SQUAD.items()},
    }
    return FakeFPL(answers)


# ---------- the page world (tests/app/fake_app.py's players) ----------

PAGE_SLOTS = [11, 12, 41, 21, 31, 901, 902, 903, 904, 905, 906, 907, 22, 32, 908]  # 907: the bench keeper
PAGE_CAPTAIN, PAGE_VICE = 31, 21
# First squad in GW1 (£0.1m). 31 was bought in GW2 at 85. 901–908 are not in step 2's list.
PAGE_FIRST = {11: 48, 12: 40, 41: 55, 21: 80, 22: 45, 32: 50, **{p: 50 for p in range(901, 909)}, 31: 70}
# Free transfers by hand: after GW1 1; GW2 1 made -> 1; then 0 a gameweek: GW3 2, GW4 3, GW5 4, GW6 5, then 5 (the cap).
PAGE_HISTORY = [(1, 0, 0, 0), (2, 5, 1, 0), *[(gw, 5, 0, 0) for gw in range(3, 13)]]


def page_world(fail=()) -> FakeFPL:
    answers = {
        "bootstrap-static/": bootstrap(),
        ENTRY + "history/": history(PAGE_HISTORY, [("bboost", 5)]),
        ENTRY + "event/12/picks/": picks(PAGE_SLOTS, PAGE_CAPTAIN, PAGE_VICE, 12),
        ENTRY + "transfers/": [transfer(2, 31, 85)],
        **{f"element-summary/{pid}/": summary(pid, {1: v, 2: v + 1}) for pid, v in PAGE_FIRST.items()},
    }
    return FakeFPL(answers, fail)
