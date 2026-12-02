"""Step 1.8, chunk 2: bank, selling prices, free transfers and chips, with FPL's rules (docs/steps/step-1.8-your-team.md).
Hand-made answers only (fake_fpl.py). Every expected number is worked out by hand in fake_fpl.py or below."""

import pandas as pd
import pytest

import fake_fpl as fake
from src.fpl import team
from src.fpl.team import compute, tables

SETTINGS = tables.Settings()


def hist(rows):
    """(gameweek, transfers, FPL's cost) -> the history table (bank 0)."""
    return pd.DataFrame([{"gameweek": g, "bank": 0, "transfers": t, "transfers_cost": c} for g, t, c in rows],
                        columns=tables.HISTORY_COLUMNS)


def played(chips=()):
    return pd.DataFrame(list(chips), columns=tables.CHIP_COLUMNS)


# ---------- selling prices ----------

@pytest.mark.parametrize("buy, now, sell", [
    (50, 50, 50),  # no change
    (50, 47, 47),  # a fall counts in full
    (50, 51, 50),  # +0.1: half is 0.05, rounded down to 0
    (50, 52, 51),  # +0.2: +0.1
    (50, 53, 51),  # +0.3: +0.15 -> +0.1
    (50, 54, 52),
    (100, 107, 103),
])
def test_selling_price_keeps_half_the_rise_rounded_down(buy, now, sell):
    assert team.selling_price(buy, now) == sell


def test_selling_price_uses_fpls_fee():
    assert team.selling_price(50, 60, fee=0.5) == 55
    assert team.selling_price(50, 60, fee=0.0) == 60
    assert team.selling_price(50, 60, fee=1.0) == 50


# ---------- buy prices ----------

def test_first_squad_price_in_the_first_gameweek_else_the_nearest_earlier_else_later():
    p = tables.prices(fake.summary(1, {2: 55, 3: 57, 4: 56}))
    assert compute.first_squad_price(p, 3) == 57
    assert compute.first_squad_price(tables.prices(fake.summary(1, {2: 55, 4: 56})), 3) == 55  # blank in GW3
    assert compute.first_squad_price(tables.prices(fake.summary(1, {5: 60, 6: 61})), 3) == 60  # no earlier match
    assert compute.first_squad_price(tables.prices({}), 3) is None


def test_buy_price_is_the_newest_transfer_in_outside_a_free_hit():
    t = tables.transfers(fake.TRANSFERS)
    buys = compute.buy_prices([106, 110, 104, 101], t, {12}, 3,
                              {101: tables.prices(fake.summary(101, fake.FIRST_SQUAD[101]))})
    assert buys[106] == (47, 11)  # bought in GW4 at 4.5, sold, bought again in GW11 at 4.7
    assert buys[110] == (65, 8)  # bought back in the Free Hit at 6.8: that does not count
    assert buys[104] == (80, 5)
    assert buys[101] == (45, None)  # first squad: his price in GW3


def test_only_the_first_squad_needs_price_history():
    t = tables.transfers(fake.TRANSFERS)
    assert compute.needs_price_history(fake.SQUAD, t, {12}) == sorted(fake.FIRST_SQUAD)


# ---------- free transfers ----------

def test_free_transfers_build_up_to_five():
    """After the first gameweek 1, then one more per gameweek with no transfer, at most 5 (1 + FPL's 4 extra)."""
    ft = team.free_transfers(hist([(1, 0, 0)] + [(g, 0, 0) for g in range(2, 9)]), played(), SETTINGS)
    assert (ft.count, ft.for_gameweek, ft.differs) == (5, 9, [])
    for last, expected in ((1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 5)):
        assert team.free_transfers(hist([(g, 0, 0) for g in range(1, last + 1)]), played(), SETTINGS).count == expected


def test_free_transfers_follow_fpls_maximum():
    s = tables.settings(fake.bootstrap(extra=1))  # at most 2 saved
    assert team.free_transfers(hist([(g, 0, 0) for g in range(1, 9)]), played(), s).count == 2


def test_transfers_use_the_saved_ones_and_extra_ones_cost_4_points():
    # 3 saved for GW4; GW4: 2 made -> 1 left + 1 = 2 for GW5; GW5: 3 made, FPL's cost 4 -> 1 for GW6
    ft = team.free_transfers(hist([(1, 0, 0), (2, 0, 0), (3, 0, 0), (4, 2, 0), (5, 3, 4)]), played(), SETTINGS)
    assert (ft.count, ft.for_gameweek, ft.differs) == (1, 6, [])
    # using exactly all of them: 2 saved, 2 made -> 0 + 1
    assert team.free_transfers(hist([(1, 0, 0), (2, 0, 0), (3, 2, 0)]), played(), SETTINGS).count == 1


def test_a_wildcard_keeps_the_saved_ones_with_no_new_one():
    """Premier League, 14 Aug 2024: four saved, Free Hit in GW29, still four for GW30. The same for a Wildcard."""
    rows = [(1, 0, 0), (2, 0, 0), (3, 0, 0), (4, 0, 0), (5, 11, 0)]  # 4 saved for GW5; Wildcard with 11 transfers
    ft = team.free_transfers(hist(rows), played([("wildcard", 5)]), SETTINGS)
    assert (ft.count, ft.for_gameweek, ft.differs) == (4, 6, [])


def test_a_free_hit_keeps_the_saved_ones_with_no_new_one():
    rows = [(1, 0, 0), (2, 0, 0), (3, 0, 0), (4, 0, 0), (5, 7, 0)]
    assert team.free_transfers(hist(rows), played([("freehit", 5)]), SETTINGS).count == 4
    # Bench Boost and Triple Captain are not transfer chips: the normal rule
    assert team.free_transfers(hist(rows[:4] + [(5, 0, 0)]), played([("bboost", 5)]), SETTINGS).count == 5


def test_a_team_that_started_after_gw1_starts_from_its_first_gameweek():
    ft = team.free_transfers(hist([(7, 0, 0), (8, 0, 0), (9, 1, 0)]), played(), SETTINGS)
    assert (ft.count, ft.for_gameweek) == (2, 10)  # after GW7: 1; GW8 -> 2; GW9 one made -> 1 + 1


def test_the_start_of_a_season_has_no_free_transfers_yet():
    ft = team.free_transfers(hist([]), played(), SETTINGS)
    assert (ft.count, ft.for_gameweek, ft.differs) == (None, None, [])


def test_a_gameweek_where_fpls_cost_differs_from_the_rule_is_listed():
    """Example: FPL tops everyone up to 5 (as in GW16 of 2025/26). The rule says 2, so 4 transfers would cost 8,
    but FPL charged 0. The page then says the number may be wrong."""
    ft = team.free_transfers(hist([(14, 0, 0), (15, 0, 0), (16, 4, 0)]), played(), SETTINGS)
    assert ft.differs == [16]
    # FPL charged points, so every free transfer was used: the next gameweek starts from 1 whatever the rule thought
    ft = team.free_transfers(hist([(1, 0, 0), (2, 0, 0), (3, 0, 0), (4, 3, 4)]), played(), SETTINGS)
    assert (ft.count, ft.differs) == (1, [4])  # the rule had 3 free (no cost), FPL charged 4


def test_the_season_world_by_hand():
    a = team.fetch(fake.TEAM_ID, get=fake.season())
    ft = team.free_transfers(a.history, a.chips_played, a.settings)
    assert (ft.count, ft.for_gameweek, ft.differs) == (fake.EXPECTED_FREE, 13, [])


# ---------- chips ----------

def test_chips_per_set_used_left_and_ended():
    windows = tables.settings(fake.bootstrap()).chips
    c = team.chips(windows, played([("wildcard", 8), ("freehit", 12)]), 13)
    status = {(r.set, r.name): (r.status, r.used_in) for r in c.itertuples()}
    assert status[(1, "wildcard")] == ("used", 8) and status[(1, "freehit")] == ("used", 12)
    assert status[(1, "bboost")][0] == "left" and status[(1, "3xc")][0] == "left"
    assert all(status[(2, n)][0] == "left" for n in ("wildcard", "freehit", "bboost", "3xc"))
    after = team.chips(windows, played([("wildcard", 8), ("freehit", 12)]), 20)  # the first set ended at GW19
    s1 = after[after["set"] == 1].set_index("name")["status"]
    assert s1["bboost"] == "ended" and s1["3xc"] == "ended" and s1["wildcard"] == "used"


def test_a_played_chip_counts_once_and_in_its_own_set():
    windows = tables.settings(fake.bootstrap()).chips
    c = team.chips(windows, played([("wildcard", 3), ("wildcard", 25)]), 26).set_index(["set", "name"])
    assert c.loc[(1, "wildcard"), "used_in"] == 3 and c.loc[(2, "wildcard"), "used_in"] == 25
    one = team.chips(windows, played([("wildcard", 25)]), 26).set_index(["set", "name"])
    assert one.loc[(1, "wildcard"), "status"] == "ended" and one.loc[(2, "wildcard"), "status"] == "used"


def test_chip_names_in_words():
    assert [team.chip_name(n) for n in ("wildcard", "freehit", "bboost", "3xc", "newchip")] == [
        "Wildcard", "Free Hit", "Bench Boost", "Triple Captain", "newchip"]


# ---------- the whole team ----------

def test_build_the_season_world():
    """The Free Hit at the last deadline: the squad, bank and buy prices are those from before it (GW11)."""
    a = team.fetch(fake.TEAM_ID, get=fake.season())
    mine = team.build(a, fake.PRICES_NOW)
    assert (mine.last_gameweek, mine.squad_gameweek, mine.free_hit) == (12, 11, 12)
    s = mine.squad.set_index("player_id")
    assert s.index.tolist() == fake.SQUAD
    assert s["buy_price"].to_dict() == fake.EXPECTED_BUY
    assert s["selling_price"].to_dict() == fake.EXPECTED_SELL
    assert s.loc[fake.CAPTAIN, "captain"] and s.loc[fake.VICE, "vice_captain"]
    assert s.loc[101, "bought"] is None or pd.isna(s.loc[101, "bought"])
    assert s.loc[106, "bought"] == 11
    assert mine.bank == fake.EXPECTED_BANK and mine.squad_value == pytest.approx(fake.EXPECTED_VALUE)
    assert mine.free_transfers.count == fake.EXPECTED_FREE and mine.chips_left == 6


def test_a_player_with_no_price_now_has_no_selling_price_and_no_squad_value():
    a = team.fetch(fake.TEAM_ID, get=fake.season())
    prices = {k: v for k, v in fake.PRICES_NOW.items() if k != 113}
    mine = team.build(a, prices)
    s = mine.squad.set_index("player_id")
    assert pd.isna(s.loc[113, "selling_price"]) and s.loc[113, "buy_price"] == 6.0
    assert mine.squad_value is None


def test_without_a_free_hit_the_bank_is_the_last_row():
    fpl = fake.season()
    fpl.answers[fake.ENTRY + "history/"] = fake.history(fake.HISTORY_ROWS[:-1], fake.CHIPS_PLAYED[:1])
    mine = team.build(team.fetch(fake.TEAM_ID, get=fpl), fake.PRICES_NOW)
    assert (mine.last_gameweek, mine.squad_gameweek, mine.free_hit) == (11, 11, None)
    assert mine.bank == 1.5 and mine.free_transfers.count == 1 and mine.free_transfers.for_gameweek == 12


def test_build_with_no_gameweek_yet():
    fpl = fake.season()
    fpl.answers[fake.ENTRY + "history/"] = fake.history([], [])
    mine = team.build(team.fetch(fake.TEAM_ID, get=fpl), {})
    assert mine.squad.empty and mine.bank is None and mine.squad_value is None
    assert mine.free_transfers.count is None and mine.chips_left == 8
