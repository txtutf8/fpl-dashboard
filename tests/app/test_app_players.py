"""Step 5.1: hide the players FPL hides (status "u"), and show ownership. Fake world: fake_app.py."""

import pandas as pd
import pytest

import fake_app as fake
from app import player_lean as PL
from app import projections_view as PV
from app import players_render as PLR
from app import players_view as PSV
from app import render as R
from app import selectable, sources
from app import spot_check as SC

NEWS = "Has joined <b>Getafe</b> on loan"


@pytest.fixture
def data():
    """Back (12, DEF, the DEF replacement in the hand value table) has left: FPL hides him."""
    return fake.projection_data(hidden={12: NEWS})


# ---------- one rule ----------

def test_the_rule_is_status_u_only():
    players = pd.DataFrame({"player_id": [1, 2, 3, 4, 5, 6, 7],
                            "status": pd.array(["a", "u", "i", "d", "s", "n", None], dtype="string")})
    assert list(selectable.hidden(players)) == [False, True, False, False, False, False, False]
    assert selectable.hidden_ids(players) == {2}
    assert not selectable.hidden(players.drop(columns="status")).any()  # no status column: hide no one


def test_owned_text():
    assert selectable.owned_text(61.3) == "61%"
    assert selectable.owned_text(10.0) == "10%"
    assert selectable.owned_text(4.53) == "4.5%"
    assert selectable.owned_text(0.0) == "0.0%"
    assert selectable.owned_text(None) == "–" and selectable.owned_text(float("nan")) == "–"
    assert selectable.owned_text(pd.NA) == "–"


def players_list(data, sort: str = PV.DEFAULT_SORT, show_hidden: bool = False) -> str:
    """Step 11e: the Players list's HTML (expected so far still loading)."""
    t = PSV.rows(data, show_hidden=show_hidden, sort=sort)
    return PLR.players_list(t, PV.shown_gameweeks(data), data.updated_after, PSV.header(data), sort,
                            PSV.sentence(t), "")


# ---------- 1. hide players FPL hides ----------

def test_table_leaves_out_players_fpl_hides(data):
    t = PV.table(data)
    assert 12 not in set(t["player_id"]) and len(t) == len(fake.PLAYERS) - 1
    assert not t["hidden"].any()
    assert PV.table(data, "DEF", "back").empty
    assert PV.hidden_count(data) == 1
    assert PV.hidden_count(data, "DEF", "back") == 1 and PV.hidden_count(data, "MID") == 0


def test_the_switch_shows_them_greyed_with_fpls_news(data):
    t = PV.table(data, show_hidden=True)
    assert len(t) == len(fake.PLAYERS)
    back = t.set_index("player_id").loc[12]
    assert bool(back["hidden"]) and back["news"] == NEWS
    assert back["to_gw38"] == pytest.approx(data.projections.query("player_id == 12")["xpts"].sum())
    assert back["value_text"] == "–" and back["value_kind"] == "none" and back["captain_text"] == ""
    assert list(PV.table(data, "DEF", "back", show_hidden=True)["player_id"]) == [12]
    html = players_list(data, show_hidden=True)  # step 11e: the Players list
    row = html[html.index("data-pid='12'"):]
    row = row.split("role='listitem'")[0].split("<p class='note'>")[0]  # up to the next row, or the list's end
    assert "class='pr off' role='listitem' data-pid='12'" in html
    assert "Hidden by FPL: Has joined &lt;b&gt;Getafe&lt;/b&gt; on loan" in row
    assert "background:" not in row and "class='c bl'" in row  # grey cells, no heat colours
    assert "so far" not in row and "tg fl" not in row  # his own line in place of "so far" and of a flag
    assert "<b>Getafe</b>" not in html  # FPL's news is escaped
    assert html.count("class='pr off'") == 1  # the others are not greyed


def test_a_player_back_from_u_shows_again():
    """Edge case: a loan ends early. His status in the newest player list is no longer "u": he shows again."""
    gone = fake.projection_data(hidden={12: NEWS})
    back = fake.projection_data()
    assert 12 not in set(PV.table(gone)["player_id"])
    assert 12 in set(PV.table(back)["player_id"])


def test_the_line_under_an_empty_table_points_to_the_switch():
    assert R.no_match(0) == "No player matches."
    assert R.no_match(1) == "No player matches. 1 player FPL hides matches: use the switch below to show them."
    assert "2 players FPL hides match:" in R.no_match(2)


def test_the_replacement_is_a_player_you_can_pick():
    """Edge case: the replacement in "Pts per extra £m" must be selectable. Step 3d's own value rule
    (value_table) picks Back (12) as the DEF replacement. With Back hidden, it is Wall (41)."""
    proj, plist = fake.projections(), fake.players()
    full = sources.selectable_value(proj, plist).set_index("player_id")
    totals = proj.groupby("player_id")["xpts"].sum()
    assert full.loc[41, "replacement_xpts"] == pytest.approx(totals[12])  # Back: the cheapest regular DEF
    plist.loc[plist["player_id"] == 12, "status"] = "u"
    val = sources.selectable_value(proj, plist).set_index("player_id")
    assert 12 not in val.index and len(val) == len(fake.PLAYERS) - 1
    assert val.loc[41, "replacement_xpts"] == pytest.approx(totals[41])
    assert val.loc[41, "replacement_price"] == 6.0
    # The other positions do not change.
    for pid in (11, 21, 22, 31, 32):
        assert val.loc[pid, "replacement_xpts"] == pytest.approx(full.loc[pid, "replacement_xpts"])
    data = fake.projection_data(hidden={12: NEWS})
    data.value = val.reset_index()
    names = {r["position"]: r["name"] for r in PV.replacements(data)}
    assert names["DEF"] == "Wall"


def test_the_model_keeps_every_player(data):
    """The projections (step 3d) keep the hidden player: his Player page (step 11c) can still show him."""
    assert 12 in set(data.projections["player_id"])
    page = PL.page(data, 12)  # Player lean (step 11.1e)
    assert page["card"]["name"] == "Back" and page["hidden"] is True


# ---------- 2. ownership ----------

def test_owned_column_shows_and_sorts(data):
    t = PV.table(data, sort="Owned")
    assert list(t["owned"]) == sorted(t["owned"], reverse=True)
    assert list(t["player_id"]) == [21, 31, 41, 11, 22, 32]  # 61.3, 30, 20, 12, 4.5, 0
    assert list(t["owned_text"]) == ["61%", "30%", "20%", "12%", "4.5%", "0.0%"]
    by_points = PV.table(data, sort="To GW38")
    assert list(by_points["to_gw38"]) == sorted(by_points["to_gw38"], reverse=True)
    by_value = PV.table(data)  # step 11e: the default sort is points per extra £m (docs/design.md, "Screen: Players")
    assert list(by_value["player_id"][:3]) == [41, 31, 21] and by_value["value"].iloc[3:].isna().all()
    assert list(PV.table(data, "FWD", sort="Owned")["player_id"]) == [31, 32]
    with_hidden = PV.table(data, show_hidden=True, sort="Owned")
    assert list(with_hidden["player_id"]) == [21, 31, 41, 11, 22, 12, 32]  # Back: 0.3%
    html = players_list(data, sort="Owned")
    assert "<h3>Most owned</h3>" in html and "pts per extra £m · owned" in html
    assert "<span class='own'>61% owned</span>" in html
    assert html.index("61% owned") < html.index("4.5% owned")  # the rows follow the sort


def test_owned_ties_sort_by_points_and_unknown_goes_last(data):
    data.players.loc[data.players["player_id"].isin([11, 31]), "selected_pct"] = 5.0
    data.players.loc[data.players["player_id"] == 41, "selected_pct"] = float("nan")
    t = PV.table(data, sort="Owned").set_index("player_id")
    order = list(t.index)
    assert order[-1] == 41 and t.loc[41, "owned_text"] == "–"
    first, second = (11, 31) if t.loc[11, "to_gw38"] > t.loc[31, "to_gw38"] else (31, 11)
    assert order.index(first) < order.index(second)


# ---------- the spot check ----------

def players_for_the_spot_check() -> tuple[pd.DataFrame, set]:
    rows = [  # player_id, status, % owned, played this season
        (1, "a", 0.0, True),    # played: yes
        (2, "a", 0.1, False),   # owned by 0.1%: yes
        (3, "a", 0.05, False),  # no minutes, under 0.1%: no
        (4, "u", 12.0, True),   # FPL hides him: no
        (5, "d", None, True),   # ownership unknown, played: yes
        (6, "a", None, False),  # ownership unknown, no minutes: no
        (7, "i", 3.0, False),   # injured, owned: yes
    ]
    players = pd.DataFrame({"player_id": pd.array([r[0] for r in rows], dtype="Int64"),
                            "status": pd.array([r[1] for r in rows], dtype="string"),
                            "selected_pct": [r[2] for r in rows]})
    return players, {r[0] for r in rows if r[3]}


def test_spot_check_picks_only_players_the_fpl_site_lists():
    players, played = players_for_the_spot_check()
    assert SC.candidates(players, played) == [1, 2, 5, 7]
    picked = {pid for seed in range(200) for pid in SC.pick(SC.candidates(players, played), seed)}
    assert picked == {1, 2, 5, 7}  # never 3 (0 minutes, under 0.1%), 4 (hidden) or 6
    assert SC.candidates(players.drop(columns="selected_pct"), played) == [1, 5]  # no ownership: minutes only


def test_who_played_comes_from_step_2s_gameweeks(tmp_path):
    """The loader's fake season: 10, 20, 30 and 40 played in GW1 or GW2. Keeper 11 and Mover 12 did not."""
    d = sources.spot_data(fake.fake_data.build(tmp_path))
    assert d.played == {10, 20, 30, 40}
    pg = pd.DataFrame({"player_id": pd.array([1, 1, 2, 3, None], dtype="Int64"), "minutes": [0, 5, 0, 0, 90]})
    assert sources.played_ids(pg) == {1}
