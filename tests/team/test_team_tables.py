"""Step 1.8, chunk 1: FPL's answers become clean tables. Rank, points and the team ID go as soon as they arrive.
Hand-made answers only (fake_fpl.py)."""

import pickle

import fake_fpl as fake
from src.fpl.team import tables


def test_history_keeps_bank_and_transfers_and_drops_rank_and_points():
    h = tables.history(fake.history(fake.HISTORY_ROWS, fake.CHIPS_PLAYED))
    assert list(h.columns) == ["gameweek", "bank", "transfers", "transfers_cost"]
    assert h["gameweek"].tolist() == list(range(3, 13))
    assert h.set_index("gameweek").loc[11].tolist() == [15, 5, 4]


def test_history_rows_come_out_oldest_first():
    answer = fake.history([(5, 0, 0, 0), (3, 1, 0, 0), (4, 2, 0, 0)], [])
    assert tables.history(answer)["gameweek"].tolist() == [3, 4, 5]


def test_chips_played():
    c = tables.chips_played(fake.history(fake.HISTORY_ROWS, [("freehit", 12), ("wildcard", 8)]))
    assert c.values.tolist() == [["wildcard", 8], ["freehit", 12]]


def test_picks_give_the_order_captain_and_chip():
    p, chip = tables.picks(fake.picks(fake.SQUAD, fake.CAPTAIN, fake.VICE, 11))
    assert chip is None
    assert p["player_id"].tolist() == fake.SQUAD and p["slot"].tolist() == list(range(1, 16))
    assert p["starting"].sum() == 11 and p.loc[p["slot"] == 12, "starting"].item() is False
    assert p.loc[p["captain"], "player_id"].tolist() == [fake.CAPTAIN]
    assert p.loc[p["vice_captain"], "player_id"].tolist() == [fake.VICE]
    assert tables.picks(fake.picks(fake.SQUAD, 101, 102, 12, chip="freehit"))[1] == "freehit"


def test_transfers_drop_the_team_id():
    t = tables.transfers(fake.TRANSFERS)
    assert list(t.columns) == ["gameweek", "time", "player_in", "cost_in"]
    assert len(t) == len(fake.TRANSFERS)
    assert fake.TEAM_ID not in t.to_csv()


def test_prices_by_gameweek():
    p = tables.prices(fake.summary(103, {2: 55, 4: 56}))
    assert p.values.tolist() == [[2, 55], [4, 56]]


def test_settings_come_from_fpl_and_fall_back_to_fpls_values():
    s = tables.settings(fake.bootstrap(fee=0.5, extra=4))
    assert (s.sell_on_fee, s.max_saved, s.hit) == (0.5, 5, 4)
    assert len(s.chips) == 8 and set(s.chips["stop"]) == {19, 38}
    other = tables.settings(fake.bootstrap(fee=0.4, extra=2))
    assert (other.sell_on_fee, other.max_saved) == (0.4, 3)
    empty = tables.settings({})
    assert (empty.sell_on_fee, empty.max_saved) == (0.5, 5)
    assert empty.chips.values.tolist() == [list(c) for c in tables.DEFAULT_CHIPS]


def test_empty_answers_give_empty_tables():
    assert tables.history({}).empty and tables.chips_played({"chips": []}).empty
    assert tables.picks({})[0].empty and tables.transfers([]).empty and tables.prices({}).empty


def test_cleaned_answers_hold_no_id_rank_or_points():
    """Everything kept in memory (and in Streamlit's cache) is the cleaned tables: their columns are the step's
    columns only, and no value is the team ID (as a number or as text)."""
    from src.fpl import team
    kept = team.fetch(fake.TEAM_ID, get=fake.season())
    frames = [kept.history, kept.chips_played, kept.picks, kept.transfers, kept.settings.chips,
              *kept.price_history.values(), kept.automatic_subs]  # step 4.6: FPL's rows hold the team ID
    allowed = set(tables.HISTORY_COLUMNS + tables.CHIP_COLUMNS + tables.PICK_COLUMNS + tables.TRANSFER_COLUMNS
                  + tables.PRICE_COLUMNS + tables.WINDOW_COLUMNS + tables.SUB_COLUMNS)
    assert len(kept.automatic_subs) == 1
    for f in frames:
        assert set(f.columns) <= allowed, f.columns
        assert not f.isin([int(fake.TEAM_ID), fake.TEAM_ID]).any().any()
    text = pickle.dumps(kept)
    for private in (fake.TEAM_ID.encode(), b"rank", b"total_points", b"entry"):
        assert private not in text, private


def test_automatic_subs_keep_the_two_players_only():
    """Step 4.6: FPL's automatic substitutions keep who went off and who came on. The team ID and the gameweek go."""
    answer = fake.picks(fake.SQUAD, fake.CAPTAIN, fake.VICE, 11, subs=[(101, 112), (104, 113)])
    assert {"entry", "event"} <= set(answer["automatic_subs"][0])  # FPL's rows hold them
    s = tables.automatic_subs(answer)
    assert list(s.columns) == tables.SUB_COLUMNS == ["player_out", "player_in"]
    assert s.values.tolist() == [[101, 112], [104, 113]]  # FPL's order
    assert fake.TEAM_ID not in s.to_csv()
    assert tables.automatic_subs(fake.picks(fake.SQUAD, fake.CAPTAIN, fake.VICE, 11)).empty  # none made
    assert tables.automatic_subs({}).empty and tables.automatic_subs(None).empty
    broken = {"automatic_subs": [{"element_out": 101}, "text", {"element_in": 112, "element_out": 103}]}
    assert tables.automatic_subs(broken).values.tolist() == [[103, 112]]  # a row with a player missing goes
