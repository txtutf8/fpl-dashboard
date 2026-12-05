"""The Players screen: step 11e's value map (players_view.py), drawn in the lean look since step 11.1f
(players_lean_render.py), and the lighter list (players_lean.py) on step 5's numbers.

Hand-made data only. Two worlds:
- Step 5's fake world (fake_app.py: 7 players at 4 clubs, made for GW13), for the list.
- A midfield world by hand (MIDS below), for the value map: 13 midfielders, one match each in GW14, so his points to
  GW38 are his points in that one match. Every value below is worked out by hand from step 3d's rule.
No real team ID, no real manager, no FPL answer anywhere.
Before step 11e this file was test_app_projections.py (the Projections tab); its tests that still hold are here.
Step 11.1f deleted step 11e's list (players_render.py): its tests of the heat cells, "so far", the sentence and the
header went with it (the Player page keeps "so far": test_app_player_lean.py). Same-numbers tests of the old list
against the new one: test_app_players_lean.py.
"""

import base64
import re

import numpy as np
import pandas as pd
import pytest
import streamlit as st

import fake_app as fake
from app import nav
from app import player_view as PLV
from app import players_lean as PYL
from app import players_lean_render as PYLR
from app import players_view as PSV
from app import projections_view as PV
from app import sources
from app import style as S
from test_app_page import APP, at_section, component_html, page, run, table_rows, texts  # noqa: F401

# ---------- the midfield world ----------

# player_id: (name, price £m, points to GW38, chance of 60+ minutes, FPL's status, % owned). Step 3d's rule by hand:
# the replacement is the best regular starter (60+ minutes: 50% or more) less than £0.5m above £4.5m: Starter (101).
# Value = (points − 30) ÷ (price − 4.5).
MIDS = {
    101: ("Starter", 4.5, 30.0, 0.8, "a", 5.0),  # the replacement: the ring, no value
    102: ("Spark", 4.6, 35.0, 0.2, "a", 1.0),  # the same band, not a regular starter: 5 ÷ 0.1 = 50
    103: ("Engine & <b>Co</b>", 5.5, 60.0, 0.8, "a", 2.0),  # 30 ÷ 1.0 = 30
    104: ("Runner", 6.0, 70.0, 0.8, "a", 3.0),  # 40 ÷ 1.5 = 26.7
    105: ("Passer", 7.0, 80.0, 0.8, "a", 4.0),  # 50 ÷ 2.5 = 20
    106: ("Fifth", 8.0, 95.0, 0.8, "a", 6.0),  # 65 ÷ 3.5 = 18.6: the fifth best value, a background dot
    107: ("Star", 12.0, 140.0, 0.9, "a", 50.0),  # the most points: 110 ÷ 7.5 = 14.7
    108: ("Second", 10.5, 120.0, 0.9, "a", 20.0),  # the second most points of the players you can pick: 90 ÷ 6 = 15
    109: ("Low", 5.0, 15.0, 0.6, "a", 0.5),  # under 20 points: no dot; −15 ÷ 0.5 = −30
    110: ("Gone", 9.0, 130.0, 0.9, "u", 9.0),  # FPL hides him: no dot, though second in points
    111: ("Floor", 6.5, 25.0, 0.7, "a", 0.2),  # 25 points: a dot; −5 ÷ 2 = −2.5, below floor
    112: ("Bench", 5.0, 18.0, 0.3, "a", 0.1),  # under 20 points: no dot; −12 ÷ 0.5 = −24
    113: ("Squad", 5.5, 10.0, 0.1, "a", 0.0),  # under 20 points: no dot; −20 ÷ 1 = −20
}
VALUES = {102: 50.0, 103: 30.0, 104: 40 / 1.5, 105: 20.0, 106: 65 / 3.5, 107: 110 / 7.5, 108: 15.0, 109: -30.0,
          111: -2.5, 112: -24.0, 113: -20.0}


def mid_world(extra: int = 0) -> sources.ProjectionData:
    """The midfield world; extra: that many more midfielders (£5.0m, 20 points, 80% to start), for "Show more"."""
    rows, plist = [], []
    more = {200 + i: (f"Extra {i}", 5.0, 20.0, 0.8, "a", 0.0) for i in range(extra)}
    for pid, (name, price, pts, start, status, owned) in (MIDS | more).items():
        p = {"p_0": 0.9 - start, "p_1_59": 0.1, "p_60_89": 0.0, "p_90": start}
        rows.append({"variant": "main", "player_id": pid, "made_for_gameweek": 14, "target_gameweek": 14,
                     "fixture_id": 1401, "opponent_team_id": 2, "home": 1, **p,
                     **{k: v * pts for k, v in fake.SHARES.items()},
                     "pts_1_59": 0.35 * pts, "pts_60_89": 0.85 * pts, "pts_90": pts, "xpts": pts})
        plist.append({"player_id": pid, "name": name, "team_id": 1, "position": "MID", "price": price,
                      "status": status, "news": "Left on loan" if status == "u" else "", "selected_pct": owned,
                      "saved_at": pd.Timestamp("2026-12-04 03:10", tz="UTC")})
    proj, plist = pd.DataFrame(rows), pd.DataFrame(plist)
    return sources.ProjectionData(
        projections=proj, value=sources.selectable_value(proj, plist), minutes=pd.DataFrame(), players=plist,
        teams=fake.teams(), made_for=14, updated_after=13, list_saved_at=plist["saved_at"].max())


@pytest.fixture
def data():
    return fake.projection_data()


@pytest.fixture
def mids():
    return mid_world()


def svg_of(html: str) -> str:
    return base64.b64decode(re.search(r"base64,([^']*)'", html).group(1)).decode()


def boxes(marks: list[dict]) -> list[tuple[float, float, float, float]]:
    """The names' boxes (px) as players_view.label_boxes places them."""
    out = []
    for m in marks:
        x, y = m["x"] * PSV.PLOT_W / 100, m["y"] * PSV.PLOT_H / 100 + m["dy"]
        w = PSV.CHAR_W * len(m["label"]) + 6
        x0, x1 = (x - 9 - w, x - 9) if m["side"] == "left" else (x + 9, x + 9 + w)
        out.append((x0, x1, y - PSV.LABEL_H / 2, y + PSV.LABEL_H / 2))
    return out


# ---------- 1. the position: no All (lean decision 3) ----------

def test_the_value_map_needs_a_position_and_the_list_has_one(data):
    assert PSV.value_map(data, "All") is None
    assert "All" not in PYL.POSITIONS
    assert set(PYL.table(data, "All")["position"]) == {"MID"}  # a word that is not a position: MID
    assert PSV.value_map(data, "MID")["position"] == "MID"


# ---------- 2. the value map ----------

def test_the_value_map_by_hand(mids):
    m = PSV.value_map(mids, "MID")
    assert m["count"] == 9  # 101-108 and 111: 20 points or more, not hidden (the ring is a dot too)
    assert m["ring"]["player_id"] == 101 and m["ring"]["label"] == "Starter · £4.5m bench option"
    # Step 11.1f, lean decision 5: Spark (50 per £m) is £0.1m above Starter, so he is not ranked. The 4 best values:
    # Engine 30, Runner 26.7, Passer 20, Fifth 18.6.
    assert m["best"] == [103, 104, 105, 106]
    assert m["top"] == [107, 108]  # the 2 most points of the players you can pick (Gone, 130, is hidden)
    kinds = {d["player_id"]: d["kind"] for d in m["dots"]}
    assert kinds == {102: "back", 103: "best", 104: "best", 105: "best", 106: "best", 107: "top", 108: "top",
                     111: "back"}
    assert [d["kind"] for d in m["dots"]] == ["back", "back", "top", "top", "best", "best", "best", "best"]
    # Lines start at the ring: dashed first (drawn under), then lime
    assert [(ln["kind"], ln["player_id"]) for ln in m["lines"]] == [
        ("top", 107), ("top", 108), ("best", 103), ("best", 104), ("best", 105), ("best", 106)]
    # The scales: prices £4.5m-£12.0m in steps of £2m (4 to 12); points 25-140 in steps of 20 (20 to 140)
    assert [t for t, _ in m["x_ticks"]] == ["4", "6", "8", "10", "12"]
    assert [t for t, _ in m["y_ticks"]] == ["20", "40", "60", "80", "100", "120", "140"]
    # A place is 5% + 90% of the way along the scale: the ring at £4.5m (1/16) and 30 points (1/12)
    assert m["ring"]["x"] == pytest.approx(5 + 90 / 16) and m["ring"]["y"] == pytest.approx(100 - (5 + 90 / 12))
    star = next(d for d in m["dots"] if d["player_id"] == 107)
    assert (star["x"], star["y"]) == (pytest.approx(95.0), pytest.approx(5.0))
    for ln in m["lines"]:
        assert (ln["x1"], ln["y1"]) == (m["ring"]["x"], m["ring"]["y"])
    # Names only on the marked players and the ring
    assert all(bool(d["label"]) == (d["kind"] != "back") for d in m["dots"])
    assert m["caption"].startswith("Each dot is a midfielder you can pick with 20 or more points to GW38.")


def test_the_map_s_words_for_a_screen_reader(mids):
    m = PSV.value_map(mids, "MID")
    assert m["alt"] == ("Value map of midfielders: 9 players, price against points to GW38. Lines start at the "
                        "replacement, Starter: £4.5m, 30.0 points. Most points per extra £m: "
                        "Engine & <b>Co</b> 30.0, Runner 26.7, Passer 20.0, Fifth 18.6. Most points: Star 140.0, "
                        "Second 120.0.")  # step 11.1f: lean decision 5


def test_the_map_s_html_dots_links_and_image(mids):
    """Step 11.1f (picture 05): VALUE MAP with "points GW14–38" at the right, the image under link dots, the line
    under it. Step 11e's title, key and "Tap a dot" line are gone."""
    html = PYLR.value_map(PSV.value_map(mids, "MID"), PYL.map_label(mids))
    assert "VALUE MAP" in html and "points GW14–38" in html
    assert "The steeper the line, the more points each extra £m buys." in html
    assert "<svg" not in html  # st.html removes inline SVG (step 11c): the map is an SVG image under HTML dots
    svg = svg_of(html)
    assert svg.count(f"stroke='{S.LIME}'") == 4 and svg.count("stroke-dasharray") == 2
    assert svg.count(f"stroke='{S.TRACK}'") == 7  # step 11.1f: the grid's level lines only (picture 05)
    # The marked players and the ring: plain links with their names (decision 8)
    assert "<a class='pv-d best' href='?section=players&amp;player=103'" in html
    assert "<a class='pv-d top' href='?section=players&amp;player=107'" in html
    # The ring sits at 87.5% from the top (30 points on 20 to 140): its name goes right of it, clear of the price axis
    assert "<a class='pv-d ring low' href='?section=players&amp;player=101'" in html
    assert ".pv-d.ring.low .pv-vl { left: 15px; top: 50%;" in S.PAGE_CSS
    assert "Starter<small>£4.5m bench option</small>" in html
    assert "Engine &amp; &lt;b&gt;Co&lt;/b&gt;</span></a>" in html and "<b>Co</b>" not in html
    # Background dots: links with no words, hidden from screen readers and from the tab key (decision 11)
    assert re.search(r"<a class='pv-d back' href='\?section=players&amp;player=102' aria-hidden='true' "
                     r"tabindex='-1' style='[^']*'></a>", html)
    assert "player=111' aria-hidden='true'" in html
    assert "player=109'" not in html and "player=110'" not in html  # under 20 points; hidden by FPL
    alt = re.search(r"alt='([^']*)'", html).group(1)
    assert alt.startswith("Value map of midfielders") and "&lt;b&gt;" in alt


def test_the_map_of_every_position_in_the_fake_world(data):
    """The ring is step 3d's replacement (step 5.1: one you can pick) in every position."""
    repl = {r["position"]: r["player_id"] for r in PV.replacements(data)}
    for pos in ("GK", "DEF", "MID", "FWD"):
        m = PSV.value_map(data, pos)
        assert m["ring"]["player_id"] == repl[pos]
        assert repl[pos] not in m["best"] + m["top"] + [d["player_id"] for d in m["dots"]]
    assert PSV.value_map(data, "DEF")["best"] == [41] and PSV.value_map(data, "DEF")["top"] == [41]
    assert PSV.value_map(data, "GK")["best"] == [] and PSV.value_map(data, "GK")["lines"] == []


def test_a_position_with_no_dot_says_so(mids):
    # Every player under 20 points, and none above the replacement: no best value either (step 11.1f: a best value
    # is always a dot).
    mids.projections = mids.projections.assign(xpts=1.0)
    mids.value = sources.selectable_value(mids.projections, mids.players)
    m = PSV.value_map(mids, "MID")
    assert m["count"] == 0 and m["dots"] == [] and m["lines"] == []
    html = PYLR.value_map(m, PYL.map_label(mids))
    assert "No midfielder you can pick has 20 or more points to GW38." in html and "<img" not in html


def test_names_do_not_overlap():
    marks = [{"x": 40.0, "y": 50.0, "label": "Aaaaaaaa"}, {"x": 41.0, "y": 50.5, "label": "Bbbbbbbb"},
             {"x": 42.0, "y": 51.0, "label": "Cccccccc"}, {"x": 96.0, "y": 10.0, "label": "Near the edge"},
             {"x": 30.0, "y": 90.0, "label": "Alone"}]
    PSV.label_boxes(marks)
    b = boxes(marks)
    for i in range(len(b)):
        for j in range(i + 1, len(b)):
            x0, x1, t0, t1 = b[i]
            y0, y1, u0, u1 = b[j]
            assert not (x0 < y1 and y0 < x1 and t0 < u1 and u0 < t1), (marks[i]["label"], marks[j]["label"])
    assert marks[3]["side"] == "left"  # from 60% on, the name goes left of its dot
    assert marks[4]["side"] == "right" and marks[4]["dy"] == 0.0


def test_the_real_layout_of_the_hand_map_has_no_overlap(mids):
    m = PSV.value_map(mids, "MID")
    named = [d for d in m["dots"] if d["label"]] + [m["ring"]]
    b = boxes(named)
    for i in range(len(b)):
        for j in range(i + 1, len(b)):
            assert not (b[i][0] < b[j][1] and b[j][0] < b[i][1] and b[i][2] < b[j][3] and b[j][2] < b[i][3])


# ---------- 3. the lighter list: step 5's numbers ----------

@pytest.mark.parametrize("sort", list(PYL.SORTS))
@pytest.mark.parametrize("position", PYL.POSITIONS)
def test_the_list_s_numbers_equal_step_5s_table(data, tmp_path, sort, position):
    """The list is projections_view.table's rows and numbers, for every sort (step 3d's value rule, step 5.1's owned,
    step 1.9's marks); only the order is the lean sort's."""
    data = fake.with_prices(data, tmp_path)
    now = pd.Timestamp("2026-08-12T12:00Z")
    cols = ["player_id", "value", "value_text", "value_kind", "to_gw38", "owned", "owned_text", "price_mark",
            "price", "captain_text"]
    new = PYL.table(data, position, sort=sort, now=now)[cols].sort_values("player_id").reset_index(drop=True)
    old = PV.table(data, position, "", False, "To GW38", now)[cols].sort_values("player_id").reset_index(drop=True)
    pd.testing.assert_frame_equal(new, old)


def test_the_list_s_numbers_by_hand(mids):
    """Independent of the code: the value from the hand table above, To GW38 = his points, owned from the list."""
    t = PYL.table(mids, "MID", sort="Pts per extra £m").set_index("player_id")
    assert 110 not in t.index and len(t) == len(MIDS) - 1  # FPL hides Gone
    for pid, v in VALUES.items():
        assert t.loc[pid, "value"] == pytest.approx(v), pid
        assert t.loc[pid, "to_gw38"] == pytest.approx(MIDS[pid][2])
        assert t.loc[pid, "next6"] == pytest.approx(MIDS[pid][2])  # one match each, in GW14
    assert np.isnan(t.loc[101, "value"]) and t.loc[101, "value_text"] == "–"
    assert t.loc[111, "value_text"] == "Below floor" and t.loc[111, "value_kind"] == "floor"
    assert t.loc[104, "value_text"] == "26.7" and t.loc[107, "owned_text"] == "50%"
    # Lean decision 5: the players £0.5m or more above Starter first, by value; then Spark (£0.1m above); then the
    # replacement (no value). Step 3d's numbers do not change.
    assert list(t.index) == [103, 104, 105, 106, 108, 107, 111, 113, 112, 109, 102, 101]
    assert not t.loc[102, "counted"] and t.loc[109, "counted"] and not t.loc[101, "counted"]


def test_the_rows_show_the_table_s_numbers(data):
    t = PYL.table(data, "FWD", sort="Pts per extra £m")
    html = PYLR.players_list(PYL.rows(t, "Pts per extra £m"))
    for r in t.itertuples():
        row = html[html.index(f"player={r.player_id}'"):].split("</a>")[0]
        assert f"{r.club} · £{r.price:.1f}m" in row
        assert f">{r.value_text if r.value_kind != 'none' else '–'}</b>" in row


def test_double_gameweek_sums_both_matches_and_blank_counts_0(data):
    t = PYL.table(data, "DEF").set_index("player_id")
    proj = data.projections
    two = proj[(proj["player_id"] == 12) & (proj["target_gameweek"] == 14)]
    assert len(two) == 2
    assert t.loc[12, "gw_14_pts"] == pytest.approx(two["xpts"].sum())
    assert t.loc[12, "gw_14_fix"].count(",") == 1  # both opponents
    f = PYL.table(data, "FWD").set_index("player_id")
    assert pd.isna(f.loc[31, "gw_15_pts"]) and f.loc[31, "gw_15_fix"] == ""  # club 3: blank
    cells = [f"gw_{g}_pts" for g in PV.shown_gameweeks(data)]
    assert f.loc[31, "next6"] == pytest.approx(f.loc[31, cells].astype(float).fillna(0.0).sum())


def test_lower_case_opponent_means_a_match_above_his_average(data):
    """Step 5's rule in projections_view (kept; the Player page's NEXT 6 reads it)."""
    proj = PV.fixture_strength(data.projections)
    cells = PV.gameweek_cells(data.projections, data.teams, [13])
    for r in proj[proj["target_gameweek"] == 13].itertuples():
        text = cells[cells["player_id"] == r.player_id]["fixtures"].iloc[0]
        name = text.split()[0]
        assert (name == name.lower()) == (r.fixture_factor > 1), (r.player_id, text, r.fixture_factor)
        assert text.endswith(" H" if r.home else " A")


def test_last_points_come_from_step_2s_saved_results():
    pg = pd.DataFrame({"player_id": [1, 2, 3, 1], "gameweek": [13, 13, 13, 12], "total_points": [7, 0, 0, 2],
                       "n_fixtures": [2, 1, 0, 1]})
    assert sources.last_points(pg, 13) == {1: 7.0, 2: 0.0, 3: None}  # 3: no match
    assert sources.last_points(pg, None) == {}


def test_cell_colours_follow_the_design():
    """Step 11b: five heat steps: under 2, 2-3, 3-4, 4-5, 5 and more. Step 11.1b (the electric table): Muted text on
    step 1, white on 2 and 3. The Player page's NEXT 6 draws them (step 11.1e)."""
    assert S.cell_colours(1.99) == (S.HEAT[0], S.MUTED)
    assert S.cell_colours(2.0) == (S.HEAT[1], S.TEXT)
    assert S.cell_colours(3.0) == (S.HEAT[2], S.TEXT)
    assert S.cell_colours(4.0) == (S.HEAT[3], S.DARK_TEXT)
    assert S.cell_colours(4.99) == (S.HEAT[3], S.DARK_TEXT)
    assert S.cell_colours(5.0) == (S.HEAT[4], S.DARK_TEXT)


def test_captains_are_only_midfielders_and_forwards(data):
    caps = PV.captains(data.value, data.players)
    assert caps == [31, 21]  # Wall (DEF) has the largest share but is not a MID or FWD; Sub's share is 0
    t = PYL.table(data, "FWD").set_index("player_id")
    assert t.loc[31, "captain_text"].startswith("with captain: ") and t.loc[32, "captain_text"] == ""


def test_below_floor_is_bad_the_replacement_has_a_dash_and_a_small_gap_is_muted(mids):
    t = PYL.table(mids, "MID", sort="Pts per extra £m").set_index("player_id", drop=False)
    sort = "Pts per extra £m"
    assert PYL.number(t.loc[111], sort) == {"text": "Below floor", "unit": "", "tone": PYL.BAD, "why": ""}
    assert PYL.number(t.loc[101], sort)["text"] == "–" and PYL.number(t.loc[101], sort)["tone"] == PYL.MUTED
    assert PYL.number(t.loc[102], sort) == {"text": "50.0", "unit": "pts per £m", "tone": PYL.MUTED,
                                            "why": "less than £0.5m above Starter"}
    assert PYL.number(t.loc[103], sort) == {"text": "30.0", "unit": "pts per £m", "tone": PYL.PLAIN, "why": ""}


def test_flag_tags_follow_week_s_rule(data):
    data.players["chance_next"] = np.nan
    data.players.loc[data.players["player_id"] == 31, ["status", "chance_next", "news"]] = ["d", 75.0, "Knock"]
    data.players.loc[data.players["player_id"] == 21, ["status", "news"]] = ["i", "Hamstring"]
    assert PYL.table(data, "FWD").set_index("player_id").loc[31, "flag"] == "75%"
    t = PYL.table(data, "MID").set_index("player_id", drop=False)
    assert t.loc[21, "flag"] == "Injured" and ("flag", "Injured") in PYL.tags(t.loc[21])
    assert PYL.table(data, "DEF").set_index("player_id").loc[41, "flag"] == ""
    hidden = fake.projection_data(hidden={12: "Left"})
    t = PYL.table(hidden, "DEF", show_hidden=True).set_index("player_id")
    assert t.loc[12, "flag"] == ""  # a hidden player has his own line, no flag tag


def test_names_link_to_the_player_page_and_are_escaped(data):
    """Decision 8: a tap on a row opens his page (a plain link, no script since step 11.1f); names are escaped."""
    t = PYL.table(data, "MID")
    html = PYLR.players_list(PYL.rows(t, PYL.DEFAULT_SORT))
    assert "href='?section=players&amp;player=21'" in html and "Mid &lt;b&gt;One&lt;/b&gt;" in html
    assert "<b>One</b>" not in html
    assert len(re.findall(r"href='\?section=players&amp;player=\d+'", html)) == len(t)
    assert not re.search(r"#[0-9A-Fa-f]{6}\b", re.sub(r"style='[^']*'", "", html))  # colours only from style.py


# ---------- the screen in the app ----------

def test_a_position_shows_its_map_and_the_search_still_looks_everywhere(page):
    at = run(at_section("players"))
    assert "VALUE MAP" in component_html(at, "players_map")  # MID: the map from the first visit
    assert table_rows(at) == [21, 22]  # Mid One, Cheap Mid (the replacement)
    at.text_input(key="search").input("Striker")
    run(at)
    assert "player=31'" in component_html(at, "players_found")  # decision 4: the search looks in every position
    assert "VALUE MAP" in component_html(at, "players_map") and table_rows(at) == [21, 22]  # MID stays
    at.button_group(key="position").set_value("GK")
    at.text_input(key="search").input("")
    run(at)
    assert "VALUE MAP" in component_html(at, "players_map") and not component_html(at, "players_found")


def test_show_more_adds_rows(page, monkeypatch):
    """The list shows 20 rows, then 20 more per tap. The midfield world with 12 more: 24 players you can pick."""
    at = run(at_section("players"))
    assert len(table_rows(at)) == 2 and not [b for b in at.button if b.label.startswith("Show ")]
    monkeypatch.setattr(sources, "projection_data", lambda *a, **k: mid_world(extra=12))
    st.cache_resource.clear()  # the page keeps its tables (one key in the tests)
    at = run(at_section("players"))
    assert len(table_rows(at)) == 20
    more = [b for b in at.button if b.label.startswith("Show ")]
    assert [b.label for b in more] == ["Show 4 more (4 left)"]
    more[0].click()
    run(at)
    assert len(table_rows(at)) == 24 and not [b for b in at.button if b.label.startswith("Show ")]
