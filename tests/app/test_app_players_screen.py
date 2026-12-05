"""Step 11e: the Players screen (players_view.py, players_render.py, and the screen in streamlit_app.py).

Hand-made data only. Two worlds:
- Step 5's fake world (fake_app.py: 7 players at 4 clubs, made for GW13) with step 11c's hand-made expected so far
  (test_app_player.season_tables), for the list.
- A midfield world by hand (MIDS below), for the value map: 13 midfielders, one match each in GW14, so his points to
  GW38 are his points in that one match. Every value below is worked out by hand from step 3d's rule.
No real team ID, no real manager, no FPL answer anywhere.
Before step 11e this file was test_app_projections.py (the Projections tab); its tests that still hold are here.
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
from app import players_render as PLR
from app import players_view as PSV
from app import projections_view as PV
from app import sources
from app import style as S
from src.fpl.record import so_far as SF
from test_app_page import APP, at_section, component_html, page, run, table_rows, texts  # noqa: F401
from test_app_player import season_tables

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


def hand_season(gaps: dict, gameweeks: int = 13, of: int = 13) -> dict:
    """Step 11a's tables, the columns the list reads: each player 20 points so far over `gameweeks`; GW1 to `of`."""
    players = pd.DataFrame({"player_id": list(gaps), "scored": 20.0, "vs_model": [float(g) for g in gaps.values()],
                            "gameweeks": gameweeks})
    summary = pd.DataFrame([{"first_gameweek": 1, "last_gameweek": of, "live_from": 12, "left_out": [],
                             "starters_gap": 0.0, "starters": 0}])
    weeks = pd.DataFrame({"gameweek": [1, 12], "source": [SF.BACKTEST, SF.SAVED]})
    return {"weeks": weeks, "players": players, "summary": summary}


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


# ---------- 1. filter and search ----------

def test_the_filter_opens_on_all_with_the_list_and_a_note_not_a_map(data):
    assert PSV.FILTERS[0] == "All"
    assert PSV.value_map(data, "All") is None
    assert PLR.value_map(None) == "<p class='vnote'>The value map needs one position. Pick one above.</p>"
    assert len(PSV.rows(data)) == len(fake.PLAYERS)  # every position in the list


def test_the_search_looks_in_every_position_and_the_map_keeps_its_position(data):
    """Decision 4: a name must find him in any position. The value map keeps the filter's position."""
    assert list(PSV.rows(data, "GK", "strik")["player_id"]) == [31]
    assert list(PSV.rows(data, "MID", "STRIKER")["player_id"]) == [31]  # case does not matter
    assert list(PSV.rows(data, "MID")["player_id"]) == [21, 22]  # no search: the position only
    assert PSV.rows(data, "MID", "nobody").empty
    assert PSV.list_position("MID", "  ") == "MID" and PSV.list_position("MID", "x") == "All"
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
    html = PLR.value_map(PSV.value_map(mids, "MID"))
    assert "<h3>Value map · Midfielders</h3>" in html and "points GW14–38 against price" in html
    assert "<svg" not in html  # st.html removes inline SVG (step 11c): the map is an SVG image under HTML dots
    svg = svg_of(html)
    assert svg.count(f"stroke='{S.LIME}'") == 4 and svg.count("stroke-dasharray") == 2
    assert svg.count(f"stroke='{S.TRACK}'") == 7 + 5  # the grid: one line per tick
    # The marked players: plain links with their names (decision 8)
    assert "<a class='vd best' data-pid='103' href='?section=players&amp;player=103'" in html
    assert "<a class='vd top' data-pid='107' href='?section=players&amp;player=107'" in html
    assert "<a class='vd ring' data-pid='101' href='?section=players&amp;player=101'" in html
    assert "Engine &amp; &lt;b&gt;Co&lt;/b&gt;</span></a>" in html and "<b>Co</b>" not in html
    # Background dots: Deep slate, decoration, hidden from screen readers (decision 11); every player is in the list
    assert re.search(r"<span class='vd back' data-pid='102' aria-hidden='true' style='[^']*'></span>", html)
    assert re.search(r"<span class='vd back' data-pid='111' aria-hidden='true'", html)
    assert "data-pid='109'" not in html and "data-pid='110'" not in html  # under 20 points; hidden by FPL
    assert "Tap a dot to open his page." in html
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
    html = PLR.value_map(m)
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


# ---------- 3. the list: today's table's numbers ----------

@pytest.mark.parametrize("sort", list(PSV.SORTS))
def test_the_list_s_numbers_equal_today_s_table(data, tmp_path, sort):
    """The list is projections_view.table's rows, numbers and order, for every sort (step 3d's value rule, step 5.1's
    owned, step 1.9's marks)."""
    data = fake.with_prices(data, tmp_path)
    now = pd.Timestamp("2026-08-12T12:00Z")
    cols = ["player_id", "value", "value_text", "value_kind", "to_gw38", "owned", "owned_text", "price_mark",
            "price", "captain_text"]
    pd.testing.assert_frame_equal(PSV.rows(data, sort=sort, now=now)[cols].reset_index(drop=True),
                                  PV.table(data, sort=sort, now=now)[cols].reset_index(drop=True))


def test_the_list_s_numbers_by_hand(mids):
    """Independent of the code: the value from the hand table above, To GW38 = his points, owned from the list."""
    t = PSV.rows(mids).set_index("player_id")
    assert 110 not in t.index and len(t) == len(MIDS) - 1  # FPL hides Gone
    for pid, v in VALUES.items():
        assert t.loc[pid, "value"] == pytest.approx(v), pid
        assert t.loc[pid, "to_gw38"] == pytest.approx(MIDS[pid][2])
    assert np.isnan(t.loc[101, "value"]) and t.loc[101, "value_text"] == "–"
    assert t.loc[111, "value_text"] == "Below floor" and t.loc[111, "value_kind"] == "floor"
    assert t.loc[104, "value_text"] == "26.7" and t.loc[107, "owned_text"] == "50%"
    # The default sort: most points per extra £m first; no value (the replacement) last
    assert list(t.index) == [102, 103, 104, 105, 106, 108, 107, 111, 113, 112, 109, 101]


def test_the_rows_show_the_table_s_numbers(data):
    t = PSV.rows(data)
    html = PLR.players_list(t, PV.shown_gameweeks(data), data.updated_after, PSV.header(data), PSV.DEFAULT_SORT,
                            PSV.sentence(t), "")
    for r in t.itertuples():
        row = html[html.index(f"data-pid='{r.player_id}'"):].split("role='listitem'")[0]
        assert f"£{r.price:.1f}m · {r.to_gw38:.1f} to GW38" in row
        assert f">{r.value_text}</b>" in row
        assert f"{r.owned_text} owned" in row
    assert "<h3>Most points per extra £m</h3>" in html and "GW11 scored · GW13 → GW18" in html


def test_double_gameweek_sums_both_matches_and_blank_has_no_cell(data):
    t = PSV.rows(data).set_index("player_id")
    proj = data.projections
    two = proj[(proj["player_id"] == 12) & (proj["target_gameweek"] == 14)]
    assert len(two) == 2
    assert t.loc[12, "gw_14_pts"] == pytest.approx(two["xpts"].sum())
    assert t.loc[12, "gw_14_fix"].count(",") == 1  # both opponents
    assert pd.isna(t.loc[31, "gw_15_pts"]) and t.loc[31, "gw_15_fix"] == ""  # club 3: blank
    cells = PLR.cells(t.reset_index().set_index("player_id", drop=False).loc[31].to_dict(), [15], None)
    assert "<i class='c bl' title='GW15: no match'>–</i>" in cells and "GW15 no match" in cells


def test_lower_case_opponent_means_a_match_above_his_average(data):
    """Step 5's rule in projections_view (kept). The Players screen writes the opponents in capitals (no key for it)."""
    proj = PV.fixture_strength(data.projections)
    cells = PV.gameweek_cells(data.projections, data.teams, [13])
    for r in proj[proj["target_gameweek"] == 13].itertuples():
        text = cells[cells["player_id"] == r.player_id]["fixtures"].iloc[0]
        name = text.split()[0]
        assert (name == name.lower()) == (r.fixture_factor > 1), (r.player_id, text, r.fixture_factor)
        assert text.endswith(" H" if r.home else " A")
    row = PSV.rows(data).set_index("player_id", drop=False).loc[31].to_dict()
    html = PLR.cells(row, [13], None)
    assert re.search(r"title='GW13: [0-9.]+ expected · [A-Z]{3} [HA]'", html)


def test_cells_last_gameweek_outlined_and_heat(data):
    data.last_points = {41: 7.0, 31: 2.0, 21: None}  # 21: his club had no match; 11: no row (no result)
    t = PSV.rows(data).set_index("player_id", drop=False)
    gws = PV.shown_gameweeks(data)
    assert "<i class='c ls h' title='GW11: scored 7'>7</i>" in PLR.cells(t.loc[41].to_dict(), gws, 11)  # 6+: lime edge
    assert "<i class='c ls' title='GW11: scored 2'>2</i>" in PLR.cells(t.loc[31].to_dict(), gws, 11)
    assert "<i class='c ls' title='GW11: no match'>–</i>" in PLR.cells(t.loc[21].to_dict(), gws, 11)
    assert "<i class='c ls' title='GW11: no result'>–</i>" in PLR.cells(t.loc[11].to_dict(), gws, 11)
    cells = PLR.cells(t.loc[41].to_dict(), gws, 11)
    x = float(t.loc[41, "gw_13_pts"])
    bg, fg = S.cell_colours(x)
    assert f"style='background:{bg};color:{fg}'" in cells
    assert cells.count("<i class='c") == 1 + len(gws)  # 7 cells: last week and 6 forecast weeks
    assert "role='img' aria-label='GW11 scored 7; GW13 " in cells


def test_last_points_come_from_step_2s_saved_results():
    pg = pd.DataFrame({"player_id": [1, 2, 3, 1], "gameweek": [13, 13, 13, 12], "total_points": [7, 0, 0, 2],
                       "n_fixtures": [2, 1, 0, 1]})
    assert sources.last_points(pg, 13) == {1: 7.0, 2: 0.0, 3: None}  # 3: no match
    assert sources.last_points(pg, None) == {}


def test_cell_colours_follow_the_design():
    """Step 11b: five heat steps: under 2, 2-3, 3-4, 4-5, 5 and more; Ink text from step 4.
    Step 11.1b (the electric table): Muted text on step 1, white on 2 and 3."""
    assert S.cell_colours(1.99) == (S.HEAT[0], S.MUTED)
    assert S.cell_colours(2.0) == (S.HEAT[1], S.TEXT)
    assert S.cell_colours(3.0) == (S.HEAT[2], S.TEXT)
    assert S.cell_colours(4.0) == (S.HEAT[3], S.DARK_TEXT)
    assert S.cell_colours(4.99) == (S.HEAT[3], S.DARK_TEXT)
    assert S.cell_colours(5.0) == (S.HEAT[4], S.DARK_TEXT)
    for (bg, fg), sample in zip(zip(S.HEAT, S.HEAT_TEXT), PLR.KEY_SAMPLES):  # the key shows each step as drawn
        assert S.cell_colours(float(sample)) == (bg, fg)


def test_captain_line_only_for_midfielders_and_forwards(data):
    caps = PV.captains(data.value, data.players)
    assert caps == [31, 21]  # Wall (DEF) has the largest share but is not a MID or FWD; Sub's share is 0
    t = PSV.rows(data).set_index("player_id", drop=False)
    assert t.loc[31, "captain_text"].startswith("with captain: ")
    assert t.loc[41, "captain_text"] == "" and t.loc[32, "captain_text"] == ""
    assert f"<span class='cap'>{t.loc[31, 'captain_text']}</span>" in PLR.value_cell(t.loc[31].to_dict())
    assert "class='cap'" not in PLR.value_cell(t.loc[41].to_dict())


def test_below_floor_is_magenta_and_the_replacement_has_a_dash(mids):
    t = PSV.rows(mids).set_index("player_id", drop=False)
    assert "<b class='v floor'>Below floor</b>" in PLR.value_cell(t.loc[111].to_dict())
    assert "<b class='v none'>–</b>" in PLR.value_cell(t.loc[101].to_dict())
    assert "<b class='v'>50.0</b>" in PLR.value_cell(t.loc[102].to_dict())


def test_flag_tags_follow_week_s_rule(data):
    data.players["chance_next"] = np.nan
    data.players.loc[data.players["player_id"] == 31, ["status", "chance_next", "news"]] = ["d", 75.0, "Knock"]
    data.players.loc[data.players["player_id"] == 21, ["status", "news"]] = ["i", "Hamstring"]
    t = PSV.rows(data).set_index("player_id", drop=False)
    assert t.loc[31, "flag"] == "75%" and t.loc[21, "flag"] == "Injured" and t.loc[41, "flag"] == ""
    row = PLR.row(t.loc[31].to_dict(), [], None)
    assert "<span class='tg fl'>75%</span>" in row
    hidden = fake.projection_data(hidden={12: "Left"})
    t = PSV.rows(hidden, show_hidden=True).set_index("player_id")
    assert t.loc[12, "flag"] == ""  # a hidden player has his own line, no flag tag


def test_names_link_to_the_player_page_and_are_escaped(data):
    """Decision 8: a tap on a row opens his page (the script sends data-pid); the name is also a plain link."""
    t = PSV.rows(data)
    html = PLR.players_list(t, PV.shown_gameweeks(data), data.updated_after, PSV.header(data), PSV.DEFAULT_SORT,
                            PSV.sentence(t), "")
    assert "<div class='pr' role='listitem' data-pid='21'>" in html
    assert "<a class='name' href='?section=players&amp;player=21'>Mid &lt;b&gt;One&lt;/b&gt;</a>" in html
    assert "<b>One</b>" not in html
    assert len(re.findall(r"role='listitem' data-pid='\d+'", html)) == len(fake.PLAYERS)
    assert len(re.findall(r"href='\?section=players&amp;player=\d+'", html)) == len(fake.PLAYERS)
    assert not re.search(r"#[0-9A-Fa-f]{6}\b", re.sub(r"style='[^']*'", "", html))  # colours only from style.py


# ---------- "so far" (step 11a) ----------

def test_so_far_and_vs_model_equal_step_11a_s_players_row(data):
    so = season_tables()
    t = PSV.rows(data, so=so).set_index("player_id")
    row = so["players"].set_index("player_id")
    for pid in fake.PLAYERS:
        assert t.loc[pid, "so_far"] == row.loc[pid, "scored"]
        assert t.loc[pid, "vs_model"] == row.loc[pid, "vs_model"]
        mine = PLV.season_part(so, pid)  # the Player page (steps 11c and 11.1e) reads the same row
        assert (t.loc[pid, "so_far"], t.loc[pid, "vs_model"]) == (mine["scored"], mine["vs_model"])
        assert (t.loc[pid, "so_gameweeks"], t.loc[pid, "so_of"]) == (mine["gameweeks"], mine["season_gameweeks"])


def test_so_far_words_with_lime_and_magenta(data):
    so = season_tables()
    t = PSV.rows(data, so=so).set_index("player_id", drop=False)
    striker = PLR.so_far(t.loc[31].to_dict())  # 64 scored, 55 expected (+9); GW5 left out: 11 of 11
    assert striker == ("<span class='sf'>64 so far · <span class='good'>+9</span> vs model</span>")
    mid = PLR.so_far(t.loc[21].to_dict())  # 44 against 55
    assert "<span class='bad'>−11</span> vs model" in mid
    assert "· 0 vs model" in PLR.so_far(t.loc[41].to_dict())  # Wall: 66 against 66, no colour


def test_a_new_player_shows_so_far_over_his_own_gameweeks(data):
    """Edge cases F42 and F29: Sub (32) joined in GW8: "in 5 of 11 GWs". A player with no row yet: 0 in 0 of 11."""
    t = season_tables()
    t["weeks"] = t["weeks"][~((t["weeks"]["player_id"] == 32) & (t["weeks"]["gameweek"] < 8))].reset_index(drop=True)
    t["players"] = SF._players(t["weeks"], pd.DataFrame(columns=["player_id", "gameweek", "scored"]),
                               pd.Series({pid: 1000 + pid for pid in fake.PLAYERS}))
    rows = PSV.rows(data, so=t).set_index("player_id", drop=False)
    assert "5 so far in 5 of 11 GWs · <span class='bad'>−2</span> vs model" in PLR.so_far(rows.loc[32].to_dict())
    t["players"] = t["players"][t["players"]["player_id"] != 32]
    rows = PSV.rows(data, so=t).set_index("player_id", drop=False)
    assert PLR.so_far(rows.loc[32].to_dict()) == "<span class='sf'>0 so far in 0 of 11 GWs · 0 vs model</span>"


def test_while_expected_so_far_loads_the_rest_shows(data):
    t = PSV.rows(data)
    assert t["loading"].all() and t["so_far"].isna().all()
    assert PLR.so_far(t.iloc[0].to_dict()) == "<span class='sf muted'>so far loading</span>"
    assert PSV.sentence(t) == PSV.RANKING
    assert PSV.source_line(None) == ""


def test_the_back_test_label_under_the_list(data):
    """Risk R4: "so far" before the live start is a back-test, and the list says so (step 11c's words)."""
    so = season_tables()
    line = PSV.source_line(so)
    assert "back-test" in line.lower() and line == PLV.source_label(
        {"weeks": so["weeks"].drop_duplicates(["gameweek", "source"]), "left_out_gameweeks": [5], "left_out": 0})
    t = PSV.rows(data, so=so)
    html = PLR.players_list(t, PV.shown_gameweeks(data), data.updated_after, PSV.header(data), PSV.DEFAULT_SORT,
                            PSV.sentence(t), line)
    assert "So far: points this season. vs model: so far − expected so far." in html


# ---------- the sentence under the list ----------

def test_the_sentence_names_the_furthest_ahead_and_behind(data):
    t = PSV.rows(data, so=season_tables())  # values: Wall 24.4 (0), Striker 6.8 (+9), Mid One 5.7 (−11)
    assert PSV.sentence(t) == ("Among the 3 best values in this list, Striker is furthest ahead of the model (+9 so "
                               "far) and Mid <b>One</b> furthest behind (−11). " + PSV.RANKING)
    t = PSV.rows(data, "All", "wall", so=season_tables())
    assert PSV.sentence(t) == f"The one player with a value in this list, Wall, is 0 vs model so far. {PSV.RANKING}"
    t = PSV.rows(data)
    html = PLR.players_list(t, [], None, "", PSV.DEFAULT_SORT, PSV.sentence(PSV.rows(data, so=season_tables())), "")
    assert "Mid &lt;b&gt;One&lt;/b&gt; furthest behind" in html


def test_the_sentence_looks_only_at_the_10_best_values(mids):
    """11 players with a value. Low (109, the 11th) is furthest ahead, but outside the 10 best: Squad (113) is named."""
    gaps = {pid: 0.0 for pid in MIDS}
    gaps.update({109: 50.0, 113: 12.0, 105: -8.4, 102: 3.0})
    t = PSV.rows(mids, so=hand_season(gaps))
    assert PSV.sentence(t) == ("Among the 10 best values in this list, Squad is furthest ahead of the model (+12 so "
                               "far) and Passer furthest behind (−8). " + PSV.RANKING)


@pytest.mark.parametrize("gaps,first", [
    ({102: 2.0}, "Among the 10 best values in this list, Spark is furthest ahead of the model (+2 so far); none is "
                 "behind it."),
    ({103: -0.6}, "Among the 10 best values in this list, none is ahead of the model; Engine & <b>Co</b> is furthest "
                  "behind (−1 so far)."),
    ({104: 0.49, 105: -0.5}, "Among the 10 best values in this list, every player is within half a point of the model "
                             "so far."),
])
def test_the_sentence_s_other_cases(mids, gaps, first):
    """Whole points, half rounds up (the Player page's rule): −0.5 is 0, −0.6 is −1."""
    t = PSV.rows(mids, so=hand_season({pid: gaps.get(pid, 0.0) for pid in MIDS}))
    assert PSV.sentence(t) == f"{first} {PSV.RANKING}"


def test_the_sentence_with_no_value_in_the_list(data):
    t = PSV.rows(data, "GK", so=season_tables())  # Keeper: the replacement, no value
    assert PSV.sentence(t) == PSV.RANKING


# ---------- sorts, header, notes ----------

def test_the_sorts_and_their_titles(data):
    assert list(PSV.SORTS) == ["Pts per extra £m", "To GW38", "Owned", "Price change"]
    assert PSV.DEFAULT_SORT == "Pts per extra £m"
    t = PSV.rows(data, sort="To GW38")
    assert list(t["to_gw38"]) == sorted(t["to_gw38"], reverse=True)
    t = PSV.rows(data, sort="no such sort")  # an unknown sort: the default
    assert list(t["player_id"][:3]) == [41, 31, 21]
    for sort, title in PLR.SORT_TITLES.items():
        assert f"<h3>{title}</h3>" in PLR.players_list(PSV.rows(data, sort=sort), [], None, "", sort, "", "")


def test_header_key_and_value_note(data):
    assert PSV.header(data) == "GW11 scored · GW13 → GW18"
    key = PLR.key(11, PV.shown_gameweeks(data))
    assert "scored in GW11 (lime edge: 6 or more)" in key and "expected in GW13–18: under 2, 2–3, 3–4, 4–5" in key
    assert "FPL<span class='dot'>·</span>ORBIT" in nav.header()
    note = PLR.value_note(PV.replacements(data))
    assert "DEF: Back" in note and "MID: Cheap Mid" in note and "Below floor" in note
    assert "lower-case" not in note.lower()


# ---------- the screen in the app ----------

def test_a_position_shows_its_map_and_the_search_still_looks_everywhere(page):
    at = run(at_section("players"))
    at.button_group(key="position").set_value("MID")
    run(at)
    assert "<h3>Value map · Midfielders</h3>" in component_html(at, "players_map")
    assert "The value map needs one position" not in texts(at)
    assert table_rows(at) == [21, 22]  # Mid One (5.7), Cheap Mid (the replacement: no value)
    at.text_input(key="search").input("Striker")
    run(at)
    assert table_rows(at) == [31]  # decision 4: the search looks in every position
    assert "<h3>Value map · Midfielders</h3>" in component_html(at, "players_map")  # the map keeps MID
    at.button_group(key="position").set_value("All")
    at.text_input(key="search").input("")
    run(at)
    assert not component_html(at, "players_map") and "The value map needs one position" in texts(at)


def test_show_more_adds_rows(page, monkeypatch):
    """The list shows 20 rows, then 20 more per tap. The midfield world with 12 more: 24 players you can pick."""
    at = run(at_section("players"))
    assert len(table_rows(at)) == len(fake.PLAYERS) and not [b for b in at.button if b.label.startswith("Show ")]
    monkeypatch.setattr(sources, "projection_data", lambda *a, **k: mid_world(extra=12))
    st.cache_resource.clear()  # the page keeps its tables (one key in the tests)
    at = run(at_section("players"))
    assert len(table_rows(at)) == 20
    more = [b for b in at.button if b.label.startswith("Show ")]
    assert [b.label for b in more] == ["Show 4 more (4 left)"]
    more[0].click()
    run(at)
    assert len(table_rows(at)) == 24 and not [b for b in at.button if b.label.startswith("Show ")]


def test_all_opens_on_to_gw38_and_a_position_on_value():
    """4 Dec 2026 (review of #72): by value, All opened on £4.5m keepers; All now opens on To GW38."""
    assert PSV.default_sort("All") == "To GW38"
    for position in ("GK", "DEF", "MID", "FWD"):
        assert PSV.default_sort(position) == PSV.DEFAULT_SORT == "Pts per extra £m"
