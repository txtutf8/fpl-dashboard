"""past_players: the source's name, club, position, price and ownership for each player in each gameweek."""
import pandas as pd
import pytest

from fake_past import build
from src.fpl import past


@pytest.fixture
def data_dir(tmp_path):
    return build(tmp_path)


def one(df, **match):
    sel = df
    for k, v in match.items():
        sel = sel[sel[k] == v]
    assert len(sel) == 1, match
    return sel.iloc[0]


def test_columns_and_types():
    expected = {"season": "string", "gameweek": "Int64", "player_id": "Int64", "player_code": "Int64",
                "name": "string", "club": "string", "position": "string", "price": "float64", "selected_pct": "float64"}
    assert past.COLUMNS["players"] == expected


def test_table_has_the_contract_columns(tmp_path):
    pl = past.players(data_dir=build(tmp_path))
    assert list(pl.columns) == list(past.COLUMNS["players"])
    assert {c: str(t) for c, t in pl.dtypes.items()} == past.COLUMNS["players"]


def test_one_row_for_each_player_gameweek_row(data_dir):
    keys = ["season", "gameweek", "player_id"]
    pl, pg = past.players(data_dir=data_dir), past.player_gameweeks(data_dir=data_dir)
    assert pl[keys].equals(pg[keys])
    assert 99 not in set(pl["player_id"])  # the assistant manager is not a player
    assert 2 not in set(pl.loc[pl.season == "2022-23", "gameweek"])  # no matches in 2022-23 GW2


def test_values_come_from_the_source_for_that_gameweek(data_dir):
    pl = past.players("2022-23", data_dir=data_dir)
    gw1, gw3 = one(pl, player_id=10, gameweek=1), one(pl, player_id=10, gameweek=3)
    assert (gw1["name"], gw1["position"], gw1["club"], gw1["player_code"]) == ("Striker", "FWD", "Alpha", 5010)
    assert (gw1["price"], gw3["price"]) == (10.0, 10.2)  # price in £m, at that gameweek
    assert one(pl, player_id=11, gameweek=1)["position"] == "GK"


def test_club_is_the_stable_club_name(data_dir):
    pl = past.players(data_dir=data_dir)
    assert one(pl, season="2022-23", player_id=20, gameweek=1)["club"] == "Bravo Town"  # "Bravo" then
    assert one(pl, season="2022-23", player_id=40, gameweek=1)["club"] == "Delta"
    assert one(pl, season="2023-24", player_id=41, gameweek=1)["club"] == "Delta"  # another team_id, the same club


def test_ownership_is_selected_divided_by_managers(data_dir):
    pl = past.players("2022-23", data_dir=data_dir)
    # 1000 managers. The assistant manager's 150 selections do not count, else this would be 800 / 1010.
    assert one(pl, player_id=10, gameweek=1)["selected_pct"] == pytest.approx(80.0)
    assert one(pl, player_id=11, gameweek=3)["selected_pct"] == pytest.approx(30.0)
    # Each manager has 15 players, so the ownership of all players adds up to 1500%.
    assert pl.groupby("gameweek")["selected_pct"].sum().to_dict() == pytest.approx({1: 1500.0, 3: 1500.0})
    assert past.tables._notes(data_dir)["2022-23"]["managers"] == pytest.approx({1: 1000.0, 3: 1000.0})


def test_ownership_is_empty_when_a_club_has_no_match(data_dir):
    pl = past.players("2023-24", data_dir=data_dir)
    gw3 = pl[pl.gameweek == 3]
    assert len(gw3) > 0 and gw3["selected_pct"].isna().all()  # clubs 2 and 4 do not play in GW3
    assert gw3["price"].notna().all() and gw3["position"].notna().all()  # the other values stay
    assert pl.loc[pl.gameweek < 3, "selected_pct"].notna().all()
    assert past.tables._notes(data_dir)["2023-24"]["ownership_empty_gameweeks"] == [3]


def test_ownership_proof_against_fpl_season_end_values(data_dir):
    notes = past.tables._notes(data_dir)
    proof = notes["2022-23"]["ownership_vs_fpl"]
    assert proof["gameweek"] == 3 and proof["mean"] == pytest.approx(0.0, abs=0.06)
    assert notes["2022-23"]["price_vs_fpl"]["share"] == 1.0
    assert "ownership_vs_fpl" not in notes["2023-24"]  # its last gameweek has no ownership


def test_player_code_is_stable_across_seasons(data_dir):
    pl = past.players(data_dir=data_dir)
    ids = pl[pl.player_code == 5010].groupby("season")["player_id"].unique()
    assert {s: list(v) for s, v in ids.items()} == {"2022-23": [10], "2023-24": [15]}


def test_as_of_shows_a_gameweek_from_its_deadline(data_dir):
    deadline = past.deadline("2023-24", 2, data_dir=data_dir)
    before = past.players("2023-24", deadline - pd.Timedelta(minutes=1), data_dir)
    at = past.players("2023-24", deadline, data_dir)
    assert set(before["gameweek"]) == {1} and set(at["gameweek"]) == {1, 2}
    assert past.load_all("2023-24", deadline, data_dir)["players"].equals(at)
