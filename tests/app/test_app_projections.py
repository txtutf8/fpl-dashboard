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


def test_panel_buckets_and_parts_add_up_to_the_total(data):
    for pid in fake.PLAYERS:
        p = PV.panel(data, pid)
        rows = data.projections[(data.projections["player_id"] == pid) & (data.projections["target_gameweek"] == 13)]
        assert p["total"] == pytest.approx(rows["xpts"].sum())
        assert sum(b["weighted"] for b in p["buckets"]) == pytest.approx(p["total"])
        assert sum(x["points"] for x in p["parts"]) == pytest.approx(p["total"])
        assert [b["bucket"] for b in p["buckets"]] == ["0 min", "1–59 min", "60–89 min", "90 min"]
        assert p["buckets"][0]["points"] == 0
        labels = [x["part"] for x in p["parts"]]
        assert ("Saves" in labels) == (fake.PLAYERS[pid][2] == "GK")
        assert labels[-1] == "Cards and goals conceded"


def test_panel_tiles_and_points_per_minute_method(data):
    p = PV.panel(data, 31)
    proj = data.projections[data.projections["player_id"] == 31]
    nxt = proj[proj["target_gameweek"] == 13]
    assert p["expected_minutes"] == fake.EXPECTED_MINUTES
    assert p["fixture_factor"] == pytest.approx(nxt["pts_90"].mean() / proj["pts_90"].mean())
    assert p["per_minute"] == pytest.approx(nxt["pts_90"].sum() * fake.EXPECTED_MINUTES / 90)
    assert p["difference"] == pytest.approx(p["total"] - p["per_minute"])
    assert p["form_factor"] is None  # no saved file from an earlier deadline
    html = R.panel(p)
    for text in ("Expected minutes", "Fixture factor", "Form factor", "Step 1 · Minute buckets",
                 "Step 2 · Where the points come from", "Projected points", "Points per minute method"):
        assert text in html


def test_panel_in_a_double_and_a_blank_gameweek():
    d = fake.projection_data()
    d.made_for = 14
    p = PV.panel(d, 12)
    assert p["matches"] == 2
    assert sum(b["weighted"] for b in p["buckets"]) == pytest.approx(p["total"])
    assert "Double gameweek" in R.panel(p)
    d.made_for = 15
    assert PV.panel(d, 31)["blank"] is True
    assert "no match" in R.panel(PV.panel(d, 31))
    assert PV.panel(d, 999) is None


def test_form_factor_compares_the_same_matches_with_an_earlier_saved_file(data):
    ref = data.projections.copy()
    ref.loc[ref["player_id"] == 31, "pts_90"] /= 1.10  # he was 10% lower then
    ref = ref[ref["target_gameweek"] >= 15]  # the earlier file shares only some matches
    d = fake.projection_data(reference=ref, reference_gameweek=12)
    p = PV.panel(d, 31)
    assert p["form_factor"] == pytest.approx(1.10)
    assert p["form_since"] == 12
    assert "since GW12" in R.panel(p)


def test_compare_sentence_by_sign():
    assert "agree" in PV.compare_sentence(0.01)
    assert "60+ minutes" in PV.compare_sentence(-0.4)
    assert "appearance point" in PV.compare_sentence(0.4)


def test_html_escapes_names_and_carries_player_ids(data):
    html = R.projections_table(PV.table(data), PV.shown_gameweeks(data), selected=21)
    assert "Mid &lt;b&gt;One&lt;/b&gt;" in html and "<b>One</b>" not in html
    assert "data-pid='21'" in html and "class='pick selected' data-pid='21'" in html
    assert "£8.0m" in html and "MID · CHE" in html


def test_header_and_value_note(data):
    assert "FPL<span class='dot'>·</span>ORBIT" in R.header()  # step 11b: the tagline is gone (docs/design.md)
    assert "Projected points for every player" not in R.header() and "Data updated after" not in R.header()
    note = R.value_note(PV.replacements(data))
    assert "DEF: Back" in note and "MID: Cheap Mid" in note and "Below floor" in note
