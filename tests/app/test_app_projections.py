"""Step 5: the Projections tab (projections_view.py and its HTML), with the fake world in fake_app.py."""

import pandas as pd
import pytest

import fake_app as fake
from app import projections_view as PV
from app import render as R
from app import style as S


@pytest.fixture
def data():
    return fake.projection_data()


def test_table_sorts_by_points_to_gw38_and_filters(data):
    t = PV.table(data)
    assert list(t["to_gw38"]) == sorted(t["to_gw38"], reverse=True)
    assert len(t) == len(fake.PLAYERS)
    assert set(PV.table(data, "MID")["position"]) == {"MID"}
    assert list(PV.table(data, "All", "strik")["name"]) == ["Striker"]
    assert PV.table(data, "GK", "striker").empty
    assert PV.shown_gameweeks(data) == [13, 14, 15, 16, 17, 18]


def test_double_gameweek_sums_both_matches_and_blank_has_no_cell(data):
    t = PV.table(data).set_index("player_id")
    proj = data.projections
    two = proj[(proj["player_id"] == 12) & (proj["target_gameweek"] == 14)]
    assert len(two) == 2
    assert t.loc[12, "gw_14_pts"] == pytest.approx(two["xpts"].sum())
    assert t.loc[12, "gw_14_fix"].count(",") == 1  # both opponents
    assert pd.isna(t.loc[31, "gw_15_pts"]) and t.loc[31, "gw_15_fix"] == ""  # club 3: blank
    html = R.projections_table(PV.table(data), PV.shown_gameweeks(data))
    assert "no match" in html


def test_lower_case_opponent_means_a_match_above_his_average(data):
    proj = PV.fixture_strength(data.projections)
    cells = PV.gameweek_cells(data.projections, data.teams, [13])
    for r in proj[proj["target_gameweek"] == 13].itertuples():
        text = cells[cells["player_id"] == r.player_id]["fixtures"].iloc[0]
        name = text.split()[0]
        assert (name == name.lower()) == (r.fixture_factor > 1), (r.player_id, text, r.fixture_factor)
        assert text.endswith(" H" if r.home else " A")


def test_value_labels_below_floor_none_and_number(data):
    t = PV.table(data).set_index("player_id")
    v = data.value.set_index("player_id")
    # The replacement himself: no extra price -> "–".
    assert t.loc[12, "value_text"] == "–" and t.loc[12, "value_kind"] == "none"
    # Below floor: fewer points than the replacement.
    below = v[v["xpts_to_gw38"] < v["replacement_xpts"]].index
    for pid in below:
        assert t.loc[pid, "value_text"] == "Below floor" and t.loc[pid, "value_kind"] == "floor"
    # A number otherwise.
    assert t.loc[31, "value_text"] == f"{v.loc[31, 'pts_per_extra_m']:.1f}"
    html = R.projections_table(PV.table(data), PV.shown_gameweeks(data))
    if len(below):
        assert "class='floor'>Below floor" in html


def test_captain_line_only_for_midfielders_and_forwards(data):
    caps = PV.captains(data.value, data.players)
    assert caps == [31, 21]  # Wall (DEF) has the largest share but is not a MID or FWD; Sub's share is 0
    t = PV.table(data).set_index("player_id")
    assert t.loc[31, "captain_text"].startswith("with captain: ")
    assert t.loc[41, "captain_text"] == "" and t.loc[32, "captain_text"] == ""


def test_cell_colours_follow_the_design():
    """Step 11b: the Forecast's five heat steps: under 2, 2-3, 3-4, 4-5, 5 and more; Ink text from step 4."""
    assert S.cell_colours(1.99) == (S.HEAT[0], S.TEXT)
    assert S.cell_colours(2.0) == (S.HEAT[1], S.TEXT)
    assert S.cell_colours(3.0) == (S.HEAT[2], S.TEXT)
    assert S.cell_colours(4.0) == (S.HEAT[3], S.DARK_TEXT)
    assert S.cell_colours(4.99) == (S.HEAT[3], S.DARK_TEXT)
    assert S.cell_colours(5.0) == (S.HEAT[4], S.DARK_TEXT)


def test_html_escapes_names_and_carries_player_ids(data):
    """Step 11c: each row carries its player id (a tap opens his page) and each name links to his page."""
    html = R.projections_table(PV.table(data), PV.shown_gameweeks(data))
    assert "Mid &lt;b&gt;One&lt;/b&gt;" in html and "<b>One</b>" not in html
    assert "class='pick' data-pid='21'" in html and "selected" not in html
    assert "<a class='name' href='?section=players&amp;player=21'>Mid &lt;b&gt;One&lt;/b&gt;</a>" in html
    assert "£8.0m" in html and "MID · CHE" in html


def test_header_and_value_note(data):
    assert "FPL<span class='dot'>·</span>ORBIT" in R.header()  # step 11b: the tagline is gone (docs/design.md)
    assert "Projected points for every player" not in R.header() and "Data updated after" not in R.header()
    note = R.value_note(PV.replacements(data))
    assert "DEF: Back" in note and "MID: Cheap Mid" in note and "Below floor" in note
