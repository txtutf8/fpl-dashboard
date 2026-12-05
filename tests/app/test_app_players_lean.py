"""Step 11.1f: Players (lean) and its three Advanced screens: Points per extra £m, Hot and cold, Price tonight
(app/players_lean.py, app/players_lean_render.py; docs/steps/step-11.1f-players-lean.md).

Hand-made data only:
- step 5's fake world (fake_app.py: 7 players at 4 clubs, made for GW13) with FPL's fake price file (10:07 UTC on
  12 Aug) and step 11c's hand-made expected so far (test_app_player.season_tables);
- step 11e's midfield world (test_app_players_screen.mid_world), and a gap world by hand (decision 5).
No real team ID, no real manager, no FPL answer anywhere: "yours" comes from a hand-made list of player IDs.
"""

import re
from html import escape

import pandas as pd
import pytest

import fake_app as fake
import fake_prices as fp
from app import player_lean as PL
from app import players_lean as PLE
from app import players_lean_render as PLER
from app import players_view as PSV
from app import projections_view as PV
from app import record_lean as RL
from app import sources
from app import times
from src.fpl import load
from src.fpl.record import prices
from src.fpl.record import so_far as SF
from test_app_player import season_tables
from test_app_players_screen import mid_world

NOW = pd.Timestamp("2026-08-12T12:00Z")  # fake.FRESH: the price file (10:07 UTC) forecasts the night to 13 Aug


@pytest.fixture
def data(tmp_path):
    return fake.with_prices(fake.projection_data(), tmp_path)


@pytest.fixture
def so():
    return season_tables()


class Plan:  # this week's moves of Week's advice: (out, in)
    def __init__(self, moves):
        self.moves = moves


def looking(mine=(), moves=(), state="ready", has_id=True):
    return PLE.looking_at(has_id, mine, Plan(list(moves)), state)


def hand_so(rows: dict, first: int = 1, last: int = 13, live_from: int = 13, avg: float = 6.0, left=()) -> dict:
    """Step 11a's tables by hand: {player_id: (scored, expected, minutes)}."""
    players = pd.DataFrame([{"player_id": pid, "code": 1000 + pid, "gameweeks": last - first + 1, "expected": e,
                             "scored": s, "vs_model": s - e, "minutes": m} for pid, (s, e, m) in rows.items()])
    summary = pd.DataFrame([{"first_gameweek": first, "last_gameweek": last, "live_from": live_from,
                             "left_out": list(left), "starters_gap": avg, "starters": len(rows)}])
    weeks = pd.DataFrame({"gameweek": [first, live_from], "source": [SF.BACKTEST, SF.SAVED]})
    return {"weeks": weeks, "players": players, "summary": summary}


# ---------- 1. same numbers: step 11e's list and the lean screens, on the same tables ----------
# Commit 1 of step 11.1f ran step 11e's list (players_view.rows) and Record's row (record_lean.price_forecast,
# record_render.body_price) next to the new screens on these tables, and the numbers were equal. Commit 2 deleted the
# old code; its numbers stay here, as step 11e's list and Record's row showed them, so the test still holds.

# Step 11e's list (players_view.rows, "All", at NOW, with season_tables()): per player, the columns the lean screens
# show, the sum of the 6 heat cells (blank 0), and "so far · vs model".
OLD = {
    11: dict(position="GK", price=5.0, to_gw38=34.2976, value_text="–", value_kind="none", owned_text="12%",
             price_change=50.0, price_mark="", captain_text="", flag="", next6=26.7576, so_far=33.0, vs_model=-5.5),
    12: dict(position="DEF", price=4.0, to_gw38=25.6322, value_text="–", value_kind="none", owned_text="0.3%",
             price_change=0.0, price_mark="", captain_text="", flag="", next6=19.9972, so_far=36.0, vs_model=3.0),
    21: dict(position="MID", price=8.0, to_gw38=31.7781, value_text="5.7", value_kind="value", owned_text="61%",
             price_change=-120.0, price_mark="fall", captain_text="with captain: 7.4", flag="", next6=21.0106,
             so_far=44.0, vs_model=-11.0),
    22: dict(position="MID", price=4.5, to_gw38=11.7602, value_text="–", value_kind="none", owned_text="4.5%",
             price_change=-30.0, price_mark="", captain_text="", flag="", next6=7.7754, so_far=22.0, vs_model=0.0),
    31: dict(position="FWD", price=9.0, to_gw38=34.3154, value_text="6.8", value_kind="value", owned_text="30%",
             price_change=130.0, price_mark="rise", captain_text="with captain: 9.8", flag="", next6=24.8662,
             so_far=64.0, vs_model=9.0),
    32: dict(position="FWD", price=5.0, to_gw38=7.0794, value_text="–", value_kind="none", owned_text="0.0%",
             price_change=150.0, price_mark="", captain_text="", flag="", next6=5.13, so_far=11.0, vs_model=-5.5),
    41: dict(position="DEF", price=6.0, to_gw38=74.444, value_text="24.4", value_kind="value", owned_text="20%",
             price_change=110.0, price_mark="locked", captain_text="", flag="", next6=59.6336, so_far=66.0,
             vs_model=0.0),
}
OLD_VALUE = {21: 5.7194, 31: 6.809, 41: 24.4059}  # step 3d's points per extra £m (4 decimals); the rest: none


@pytest.mark.parametrize("position", ["GK", "DEF", "MID", "FWD"])
def test_same_numbers_as_step_11e_list(data, position):
    """The value, points to GW38, owned, the price marks and FPL's figure, the flag: step 11e's list (OLD) and the
    lean list (PLE.table) give the same numbers. Next 6 is the sum of step 11e's 6 heat cells."""
    new = PLE.table(data, position, now=NOW).set_index("player_id")
    assert sorted(new.index) == sorted(pid for pid, r in OLD.items() if r["position"] == position)
    assert len(PV.shown_gameweeks(data)) == 6
    for pid, r in new.iterrows():
        old = OLD[pid]
        for col in ("price", "to_gw38", "price_change", "next6"):
            assert r[col] == pytest.approx(old[col], abs=1e-4), (pid, col)  # OLD: 4 decimals
        for col in ("value_text", "value_kind", "owned_text", "price_mark", "captain_text", "flag"):
            assert r[col] == old[col], (pid, col)
        assert (r["value"] == pytest.approx(OLD_VALUE[pid], abs=1e-4)) if pid in OLD_VALUE else pd.isna(r["value"])


def test_next_6_counts_a_blank_as_0_and_a_double_twice(data):
    """Clubs 1 and 4 play twice in GW14; clubs 2 and 3 have no match in GW15 (fake_app.SCHEDULE)."""
    t = PLE.table(data, "DEF", now=NOW).set_index("player_id")
    p = data.projections
    for pid in (12, 41):  # Back (club 1), Wall (club 4)
        rows = p[(p["player_id"] == pid) & p["target_gameweek"].between(13, 18)]
        assert rows["target_gameweek"].eq(14).sum() == 2
        assert t.loc[pid, "next6"] == pytest.approx(rows["xpts"].sum())
    mid = PLE.table(data, "MID", now=NOW).set_index("player_id")
    rows = p[(p["player_id"] == 21) & p["target_gameweek"].between(13, 18)]
    assert 15 not in set(rows["target_gameweek"]) and mid.loc[21, "next6"] == pytest.approx(rows["xpts"].sum())


def test_same_numbers_on_the_screens_html(data):
    """What step 11e's list showed for each player, the lean list shows: the value text under the value sort, points to
    GW38, owned, the price marks (amber "▲ tonight", "▼ tonight", grey "locked")."""
    for pos in PLE.POSITIONS:
        for sort, col in (("Pts per extra £m", "value_text"), ("Owned", "owned_text")):
            t = PLE.table(data, pos, sort=sort, now=NOW)
            html = PLER.players_list(PLE.rows(t, sort))
            for pid in t["player_id"]:
                assert escape(OLD[pid][col]) in html
        t = PLE.table(data, pos, sort="To GW38", now=NOW)
        html = PLER.players_list(PLE.rows(t, "To GW38"))
        for pid in t["player_id"]:
            assert f">{OLD[pid]['to_gw38']:.1f}<" in html
    marks = {}
    for pos in PLE.POSITIONS:
        for r in PLE.rows(PLE.table(data, pos, now=NOW), "Next 6"):
            marks[r["player_id"]] = [w for k, w in r["tags"] if k in ("price", "locked")]
    assert marks == {11: [], 12: [], 21: ["▼ tonight"], 22: [], 31: ["▲ tonight"], 32: [], 41: ["locked"]}
    html = PLER.players_list(PLE.rows(PLE.table(data, "DEF", now=NOW), "Next 6"))
    assert "<span class='pv-tg locked'>locked</span>" in html


def test_same_so_far_and_vs_model_as_step_11e_list(data, so):
    """Step 11e's "46 so far · −5 vs model" moved: the Player page shows it (step 11.1e), and Hot and cold shows the
    scored, the expected and the gap from the same step 11a rows, in the same words (whole points, half rounds up)."""
    h = PLE.hot_screen(data, so, "MID", looking(mine=list(fake.PLAYERS)))
    rows = {r["player_id"]: r for r in h["looking"]}
    assert set(rows) == set(fake.PLAYERS)
    for pid, r in rows.items():
        assert r["scored"] == OLD[pid]["so_far"]
        assert r["gap"] == pytest.approx(OLD[pid]["vs_model"])
        assert r["gap_text"] == PSV.gap_text(OLD[pid]["vs_model"])
        assert f"{PL.whole(r['scored'])} v " in r["sub"]


def nights(tmp_path):
    """Night of 12 Aug (summer: UK midnight = 23:00 UTC): Striker rose as forecast, Mid One did not fall."""
    E = fp.element
    fp.write(tmp_path, fp.at(2026, 8, 12, 22), [E(31, 90, 130, 5), E(21, 80, -120, -5), E(11, 50, 10, 1)])
    fp.write(tmp_path, fp.at(2026, 8, 13, 3), [E(31, 91, 0), E(21, 80, 0), E(11, 51, 0)])
    return prices.score(tmp_path)


# Record's row "Price forecast" (step 11.1c) on nights(): its value, its night line and its likelihood table.
OLD_ROW = "1 night scored · 50% of forecast changes happened"
OLD_NIGHTS = ["forecast 2 (▲1 ▼1) · happened 1 of 2 (50%) · real 2 (▲2 ▼0) · foreseen 1 of 2 (50%)"]
OLD_LIKELIHOOD = [("-5", "1", "0 of 1 (0%)", "0 of 0"), ("+1", "1", "0 of 0", "0 of 1 (0%)"),
                  ("+5", "1", "1 of 1 (100%)", "1 of 1 (100%)")]
OLD_NOTE = ("Each night: FPL's last hour file before 00:00 UK time forecast a rise (100% or more) or a fall (−100% or "
            "less). The real change: the price 3 hours or more after midnight. Happened: forecast changes that came "
            "true. Foreseen: real changes that FPL forecast. Locked players have no forecast change.")


def test_same_price_score_as_records_row(tmp_path):
    """Lean decision 10: step 1.9's score leaves Record's row "Price forecast" for Price tonight, with the same numbers.
    Every night line and likelihood cell of the row is on the new screen, and the tiles hold the row's totals."""
    score = nights(tmp_path)
    assert prices.summary(score) == ("1 night scored (2026-08-12). 1 of FPL's 2 forecast changes happened (50%). "
                                     "FPL forecast 1 of the 2 real changes (50%).")
    v = PLE.score_view(score)
    new = PLER.score(v)
    assert (v["tipped"], v["tipped_text"]) == ("1 of 2", "changes it tipped that happened (50%)")  # happened
    assert (v["seen"], v["seen_text"]) == ("1 of 2", "real changes it saw coming (50%)")  # foreseen
    assert OLD_ROW == f"1 night scored · {v['tipped_text'][-4:-1]} of forecast changes happened"
    assert [n["line"] for n in v["nights"]] == OLD_NIGHTS and "Wed 12 Aug" in new
    assert [(x["likelihood"], x["players"], x["happened"], x["foreseen"]) for x in v["likelihood"]] == OLD_LIKELIHOOD
    for row in OLD_LIKELIHOOD:
        for cell in row:
            assert f"<span>{escape(cell)}</span>" in new
    assert PLE.PRICE_NOTE == OLD_NOTE and escape(OLD_NOTE) in new
    assert "1 night scored, Wed 12 Aug. FPL tipped 2 changes; 2 changes happened." in new


def test_the_price_score_before_any_night_and_while_loading(tmp_path):
    assert PLE.score_view(None)["state"] == "loading" and "Loading" in PLER.score(PLE.score_view(None))
    v = PLE.score_view(prices.score(tmp_path))
    assert v["state"] == "none" and "No night scored yet" in PLER.score(v)


def test_a_night_that_is_not_scored_says_why(tmp_path):
    fp.write(tmp_path, fp.at(2026, 8, 12, 22), [fp.element(31, 90, 130, 5)])
    fp.write(tmp_path, fp.at(2026, 8, 13, 1), [fp.element(31, 91, 0)])  # before 03:00 UK: waiting
    html = PLER.score(PLE.score_view(prices.score(tmp_path)))
    assert "waiting for a file 3 hours or more after midnight" in html


# ---------- 2. lean decision 5: £0.5m or more above the replacement ----------

# player_id: (name, price, points to GW38, chance of 60+ minutes). Starter (301) is the replacement: the best regular
# starter in the cheapest band (£4.5m to £4.9m). Value = (points − 30) ÷ (price − 4.5).
GAPS = {
    301: ("Starter", 4.5, 30.0, 0.8),  # the replacement
    302: ("Tenth", 4.6, 33.0, 0.3),  # £0.1m above: 3 ÷ 0.1 = 30.0, not counted
    303: ("Four", 4.9, 40.0, 0.3),  # £0.4m above: 10 ÷ 0.4 = 25.0, not counted
    304: ("Half", 5.0, 40.0, 0.8),  # £0.5m above: 10 ÷ 0.5 = 20.0, counted
    305: ("Eight", 5.3, 42.0, 0.8),  # £0.8m above: 12 ÷ 0.8 = 15.0, counted
}


def gap_world() -> sources.ProjectionData:
    rows, plist = [], []
    for pid, (name, price, pts, start) in GAPS.items():
        p = {"p_0": 0.9 - start, "p_1_59": 0.1, "p_60_89": 0.0, "p_90": start}
        rows.append({"variant": "main", "player_id": pid, "made_for_gameweek": 14, "target_gameweek": 14,
                     "fixture_id": 1401, "opponent_team_id": 2, "home": 1, **p,
                     **{k: v * pts for k, v in fake.SHARES.items()},
                     "pts_1_59": 0.35 * pts, "pts_60_89": 0.85 * pts, "pts_90": pts, "xpts": pts})
        plist.append({"player_id": pid, "name": name, "team_id": 1, "position": "MID", "price": price, "status": "a",
                      "news": "", "selected_pct": 1.0, "saved_at": pd.Timestamp("2026-12-04 03:10", tz="UTC")})
    proj, plist = pd.DataFrame(rows), pd.DataFrame(plist)
    return sources.ProjectionData(
        projections=proj, value=sources.selectable_value(proj, plist), minutes=pd.DataFrame(), players=plist,
        teams=fake.teams(), made_for=14, updated_after=13, list_saved_at=plist["saved_at"].max())


@pytest.mark.parametrize("price,counts", [(4.6, False), (4.9, False), (5.0, True), (5.3, True), (5.4, True)])
def test_decision_5_counts_a_gap_of_half_a_million_or_more(price, counts):
    """£0.1m, £0.4m: no. £0.5m, £0.8m: yes. In tenths, so £5.4m against £4.9m counts (no float error)."""
    assert PSV.counted(price, 4.5) is counts
    assert PSV.counted(5.4, 4.9) and not PSV.counted(5.3, 4.9) and not PSV.counted(None, 4.5)


def test_decision_5_the_map_the_cards_the_sort_and_the_advanced_list_agree():
    """Half (£0.5m above) and Eight (£0.8m) count; Tenth (£0.1m, 30.0) and Four (£0.4m, 25.0) do not, though their
    numbers are higher. Step 3d's number does not change; under the gap it is muted with the reason."""
    w = gap_world()
    assert PSV.replacement(w, "MID")["player_id"] == 301
    m = PSV.value_map(w, "MID")
    assert m["best"] == [304, 305]
    c = PLE.cards(w, "MID", "Pts per extra £m")
    assert [x["player_id"] for x in c["cards"]] == [304, 305]
    assert c["line"] == "Only 2 midfielders cost £0.5m or more above Starter and score more than him."
    t = PLE.table(w, "MID", sort="Pts per extra £m")
    assert t["player_id"].tolist() == [304, 305, 302, 303, 301]
    v = PLE.value_screen(w, "MID")
    assert [r["player_id"] for r in v["best"]] == [304, 305]
    assert "Not ranked: 2 midfielders less than £0.5m above Starter" in v["small"]
    step_3d = w.value.set_index("player_id")["pts_per_extra_m"]
    assert t.set_index("player_id").loc[[302, 303, 304, 305], "value"].tolist() == pytest.approx(
        step_3d.loc[[302, 303, 304, 305]].tolist())
    assert step_3d.loc[302] == pytest.approx(30.0) and step_3d.loc[303] == pytest.approx(25.0)
    rows = {r["player_id"]: r["number"] for r in PLE.rows(t, "Pts per extra £m")}
    assert rows[302] == {"text": "30.0", "unit": "pts per £m", "tone": PLE.MUTED, "why": "less than £0.5m above Starter"}
    assert rows[304]["tone"] == PLE.PLAIN and rows[304]["why"] == ""
    html = PLER.players_list(PLE.rows(t, "Pts per extra £m"))
    assert "less than £0.5m above Starter" in html and "<b class='muted'>30.0</b>" in html


def test_the_mid_world_by_decision_5():
    """Step 11e's midfield world: Spark (£0.1m above Starter, 50 per £m) was the best value; now the best four are
    Engine 30, Runner 26.7, Passer 20 and Fifth 18.6, and the map's lime lines go to them."""
    w = mid_world()
    assert PSV.value_map(w, "MID")["best"] == [103, 104, 105, 106]
    assert [x["player_id"] for x in PLE.cards(w, "MID", "Pts per extra £m")["cards"]] == [103, 104, 105, 106]
    assert PLE.table(w, "MID", sort="Pts per extra £m")["player_id"].tolist()[:4] == [103, 104, 105, 106]


def test_a_best_value_under_20_points_is_still_a_dot():
    """The map's dots are the players with 20+ points, and every best value (one rule for the map and the cards)."""
    w = gap_world()
    w.projections.loc[w.projections["player_id"] == 301, ["xpts", "pts_90"]] = 10.0  # Starter: 10 points
    w.projections.loc[w.projections["player_id"] == 304, ["xpts", "pts_90"]] = 15.0  # Half: 15 points
    w.value = sources.selectable_value(w.projections, w.players)
    m = PSV.value_map(w, "MID")
    assert 304 in m["best"] and 304 in {d["player_id"] for d in m["dots"]}


# ---------- 3. Players: the filter, the sort, the cards, the list ----------

def test_the_filter_has_no_all_and_opens_on_mid():
    assert PLE.POSITIONS == ("GK", "DEF", "MID", "FWD") and PLE.DEFAULT_POSITION == "MID"
    assert "All" not in PLE.POSITIONS
    assert PLE.SORTS == ("Next 6", "Pts per extra £m", "To GW38", "Owned", "Price change")
    assert PLE.DEFAULT_SORT == "Next 6"


@pytest.mark.parametrize("text,pid", [("keep", 11), ("BACK", 12), ("cheap", 22), ("strik", 31)])
def test_the_search_finds_a_player_in_each_position(data, text, pid):
    assert [r["player_id"] for r in PL.search(data, text)["rows"]] == [pid]


def test_the_sorts_order_the_cards_and_the_list(data):
    for sort in PLE.SORTS:
        t = PLE.table(data, "FWD", sort=sort, now=NOW)
        key = {"Next 6": "next6", "Pts per extra £m": "value", "To GW38": "to_gw38", "Owned": "owned",
               "Price change": "price_change"}[sort]
        vals = t[key].dropna().tolist()
        if sort != "Pts per extra £m":
            assert vals == sorted(vals, reverse=True)
    t = PLE.table(data, "FWD", sort="Price change", now=NOW)
    assert t["player_id"].tolist() == [32, 31]  # Sub 150 (calibrating, FPL's number still sorts), Striker 130
    assert [r["number"]["text"] for r in PLE.rows(t, "Price change")] == ["+150%", "+130%"]


def test_the_cards_follow_the_sort_and_name_its_number():
    w = mid_world()
    by_value = PLE.cards(w, "MID", "Pts per extra £m")
    by_next6 = PLE.cards(w, "MID", "Next 6")
    assert [x["player_id"] for x in by_next6["cards"]] == [106, 105, 104, 103]  # the same four, by points
    assert by_next6["cards"][0]["number"] == {"text": "95.0", "unit": "pts next 6", "tone": PLE.PLAIN, "why": ""}
    assert by_value["cards"][0]["number"]["text"] == "30.0" and by_value["cards"][0]["initials"] == "E&"
    assert by_value["cards"][0]["line"] == "ARS · £5.5m"
    html = PLER.cards(by_value)
    assert html.count("class='pv-card'") == 4
    assert "href='?section=players&amp;player=103'" in html  # a tap opens his Player page
    assert "Engine &amp; &lt;b&gt;Co&lt;/b&gt;" in html and "<b>Co</b>" not in html


def test_a_card_has_a_flag_chip_or_a_yours_chip(data):
    data.players.loc[data.players["player_id"] == 21, ["status", "chance_next"]] = ["d", 75]
    c = PLE.cards(data, "MID", mine=[22])
    chips = {x["player_id"]: x["chip"] for x in c["cards"]}
    assert chips.get(21) == ("flag", "75%")
    html = PLER.cards(c)
    assert "<span class='pv-chip flag'>75%</span>" in html


def test_yours_chip_with_the_fake_team_ids():
    w = mid_world()
    c = PLE.cards(w, "MID", mine=[104])
    assert {x["player_id"]: x["chip"] for x in c["cards"]}[104] == ("yours", "yours")
    t = PLE.table(w, "MID", mine=[104])
    row = next(r for r in PLE.rows(t, "Next 6") if r["player_id"] == 104)
    assert ("yours", "yours") in row["tags"]


def test_the_list_shows_20_rows_then_more_and_the_hidden_switch():
    w = mid_world(extra=30)
    t = PLE.table(w, "MID")
    assert len(PLE.rows(t, "Next 6")) == 20 and len(PLE.rows(t, "Next 6", 40)) == 40 and len(t) > 40
    hidden = PLE.table(w, "MID", show_hidden=True)
    gone = next(r for r in PLE.rows(hidden, "Next 6", 99) if r["player_id"] == 110)
    assert gone["hidden"] and gone["line"] == "Hidden by FPL: Left on loan"
    assert not hidden.set_index("player_id").loc[110, "counted"]
    assert 110 not in set(t["player_id"])
    html = PLER.players_list(PLE.rows(hidden, "Next 6", 99))
    assert "class='pv-row off'" in html and "href='?section=players&amp;player=110'" in html


def test_the_map_label_and_its_line(data):
    w = mid_world()
    assert PLE.map_label(w) == "points GW14–38"
    html = PLER.value_map(PSV.value_map(w, "MID"), PLE.map_label(w))
    assert "VALUE MAP" in html and "points GW14–38" in html
    assert "The steeper the line, the more points each extra £m buys." in html
    assert "<svg" not in html and "data:image/svg+xml;base64," in html
    assert "aria-hidden='true' tabindex='-1'" in html  # background dots: decoration
    assert "href='?section=players&amp;player=103'" in html
    assert "<small>£4.5m bench option</small>" in html


# ---------- 4. Advanced: Points per extra £m ----------

def test_points_per_extra_m_by_hand():
    v = PLE.value_screen(mid_world(), "MID")
    assert v["line"] == ("Each midfielder against the cheapest good one, Starter: £4.5m, 30.0 points to GW38. How many "
                         "extra points does each extra £m buy?")
    assert [r["player_id"] for r in v["best"]] == [103, 104, 105, 106, 108, 107]  # the top 6 counted values
    assert [r["player_id"] for r in v["premiums"]] == [107, 108, 106]  # the 3 highest-priced you can pick
    assert v["best"][0]["gain"] == "+30.0 points for +£1.0m" and v["best"][0]["share"] == 1.0
    assert v["scale"] == 30.0
    assert v["sentence"] == ("Star adds the most points of all (+110.0), but each extra £m buys only 14.7. "
                             "Engine & <b>Co</b>'s extra £m buys 30.0.")
    w = v["worked"]
    assert (w["points"], w["replacement_points"], w["extra_points"], w["extra_price"], w["value"]) == (
        60.0, 30.0, 30.0, 1.0, "30.0")
    html = PLER.value_screen(v)
    assert "BEST VALUE" in html and "PREMIUMS, FOR COMPARISON" in html and "HOW IT IS WORKED OUT" in html
    assert "extra price, £5.5m − £4.5m" in html and "÷ 1.0" in html
    assert "class='faint'" in html  # the premiums' bars in Faint
    assert "Not ranked: 1 midfielder less than £0.5m above Starter" in html


def test_a_replacement_that_names_no_player():
    """F54: step 3d's value table names a replacement that no player you can pick matches (the pitch world's value table
    counts Hidden Mid, whom FPL hides). His points and price still count; the sentences say "the replacement", never
    "–"."""
    import fake_pitch
    d = fake_pitch.projection_data()
    repl = PSV.replacement(d, "MID")
    assert repl["player_id"] is None and repl["name"] == PSV.NO_NAME == "the replacement" and repl["price"] == 4.5
    assert PLE.cards(d, "MID", "Next 6")["line"] == ("No midfielder costs £0.5m or more above the replacement and "
                                                      "scores more than him.")
    v = PLE.value_screen(d, "MID", ())
    assert v["line"].startswith("Each midfielder against the cheapest good one, the replacement: £4.5m, 40.4 points")
    assert "The replacement is the best regular starter in the cheapest price band." in v["small"]
    m = PSV.value_map(d, "MID")
    assert m["ring"]["label"] == "the replacement · £4.5m bench option"
    assert "Lines start at the replacement: £4.5m, 40.4 points." in m["alt"]
    html = PLER.value_map(m, PLE.map_label(d))
    ring = re.search(r"<span class='pv-d ring[^']*' style='[^']*'>(.*?)</span></span>", html)  # no link: no player
    assert ring and "the replacement<small>£4.5m bench option</small>" in ring.group(1) and "–" not in ring.group(1)
    for x in (v["line"], v["small"], m["alt"], PLE.cards(d, "MID", "Next 6")["line"]):
        assert "–" not in x, x


def test_points_per_extra_m_with_no_replacement():
    w = mid_world()
    w.players["status"] = "u"  # FPL hides everyone: no player you can pick, so no replacement
    w.value = sources.selectable_value(w.projections, w.players)
    v = PLE.value_screen(w, "MID")
    assert v["best"] == [] and "no value is worked out" in v["empty"]
    assert "no value is worked out" in PLER.value_screen(v)


# ---------- 5. Advanced: Hot and cold ----------

def test_hot_and_cold_tags_with_the_fake_team_id(data):
    """This week's call sells Mid One (21) and buys Striker (31); your 15 hold Keeper (11) and Back (12)."""
    so = hand_so({11: (60.0, 40.0, 900), 12: (55.0, 40.0, 900), 21: (30.0, 50.0, 900), 31: (80.0, 60.0, 900),
                  41: (40.0, 41.0, 900), 22: (10.0, 12.0, 300), 32: (5.0, 8.0, 100)})
    h = PLE.hot_screen(data, so, "MID", looking(mine=[11, 12, 21], moves=[(21, 31)]))
    tags = {r["player_id"]: r["tag"] for r in h["looking"]}
    assert tags[21] == "SELL" and tags[31] == "BUY" and tags[11] == "YOURS" and tags[12] == "YOURS"
    assert [r["gap"] for r in h["looking"]] == sorted([r["gap"] for r in h["looking"]], reverse=True)
    assert h["call"] == ("This week's call sells Mid <b>One</b> (−20, running cold), and buys Striker (+20, running "
                         "hot).")  # +20 is 14 above the regulars' +6: running hot
    assert h["note"] == ""
    html = PLER.hot_screen(h)
    assert "<span class='pv-tag sell'>sell</span>" in html and "<span class='pv-tag buy'>buy</span>" in html
    assert "<span class='pv-tag yours'>yours</span>" in html


def test_hot_and_cold_a_player_with_no_row_says_no_matches_yet(data):
    """F53: a player with no row in step 11a's table (no match in the window yet) has no gap: "no matches yet", "–",
    no bar, and he comes last. Never "0 v 0"."""
    so = hand_so({21: (30.0, 50.0, 900), 31: (80.0, 60.0, 900)})
    h = PLE.hot_screen(data, so, "MID", looking(mine=[11, 21, 31]))
    rows = {r["player_id"]: r for r in h["looking"]}
    assert rows[11]["sub"] == "GK · ARS · no matches yet" and rows[11]["gap_text"] == "–" and rows[11]["gap"] is None
    assert rows[11]["tone"] == PLE.MUTED and [r["player_id"] for r in h["looking"]][-1] == 11
    html = PLER.hot_screen(h)
    row = html[html.index(">Keeper<"):].split("class='pv-grow'")[0]
    assert "aria-label='no matches yet'" in row and "class='b " not in row and "0 v 0" not in html


def test_hot_and_cold_without_a_team_id(data):
    so = hand_so({11: (60.0, 40.0, 900), 21: (30.0, 50.0, 900), 22: (10.0, 12.0, 300)})
    h = PLE.hot_screen(data, so, "MID", looking(has_id=False))
    assert h["note"] == "Add your team ID to see your players and this week's call." and h["call"] == ""
    assert all(r["tag"] == "" for r in h["looking"])
    assert {r["player_id"] for r in h["looking"]} == set(PLE.best(data, "MID")["player_id"])
    assert "Add your team ID to see your players and this week" in PLER.hot_screen(h)


def test_hot_and_cold_the_average_line_the_club_sentence_and_r4(data):
    """Regular starters sit about +6 (step 11a's summary); the dashed line is at +6 on the scale; Arsenal's keeper and
    defender are the two furthest ahead: decision 7's club rule (Record's) names Arsenal's defence."""
    so = hand_so({11: (70.0, 40.0, 900), 12: (65.0, 40.0, 900), 21: (30.0, 50.0, 900), 31: (52.0, 50.0, 900),
                  41: (40.0, 39.0, 900), 22: (10.0, 12.0, 300)}, avg=6.0)
    h = PLE.hot_screen(data, so, "MID", looking(has_id=False))
    assert h["line"] == ("Points scored so far against what the model expected, GW1 to GW13. Regular starters sit about "
                         "+6, because the model allows for being dropped.")
    assert h["average"] == 6.0 and h["average_text"] == "+6"
    assert [r["player_id"] for r in h["ahead"]] == [11, 12, 31, 41, 21]  # 600+ minutes only: not 22
    assert [r["player_id"] for r in h["behind"]][0] == 21
    assert RL.running_hot(so, data.players, data.teams).value == "Arsenal's defence hot"
    assert h["clubs"] == "Clubs that move together: Arsenal's defence hot."
    assert h["small"].startswith("Expected so far: the model's back-test for GW1 to GW12, plus the forecasts saved "
                                 "from GW13.")
    assert h["means"].startswith("A gap far past +6 is either something the model misses, or luck.")
    html = PLER.hot_screen(h)
    assert "+6, the regulars' average" in html
    low, high = h["low"], h["high"]
    assert f"left:{100 * (6 - low) / (high - low):.1f}%" in html  # the dashed line at +6
    assert "WHOLE LEAGUE" in html and "600+ minutes" in html and "WHAT IT MEANS" in html


def test_hot_and_cold_words_follow_decision_7(data):
    """Running hot: 10 or more points above the regulars' average (+6), so +16; running cold: −4 or less."""
    so = hand_so({21: (56.0, 40.0, 900), 31: (40.0, 45.0, 900)}, avg=6.0)  # 21: +16, 31: −5
    h = PLE.hot_screen(data, so, "MID", looking(mine=[], moves=[(21, 31)]))
    assert h["call"] == "This week's call sells Mid <b>One</b> (+16, running hot), and buys Striker (−5, running cold)."
    so = hand_so({21: (55.0, 40.0, 900), 31: (40.0, 43.0, 900)}, avg=6.0)  # +15 and −3: neither
    h = PLE.hot_screen(data, so, "MID", looking(mine=[], moves=[(21, 31)]))
    assert h["call"] == "This week's call sells Mid <b>One</b> (+15), and buys Striker (−3)."


def test_hot_and_cold_while_the_call_and_the_tables_load(data):
    assert PLE.hot_screen(data, None, "MID", looking())["loading"]
    assert "loading" in PLER.hot_screen(PLE.hot_screen(data, None, "MID", looking()))
    so = hand_so({11: (60.0, 40.0, 900)})
    h = PLE.hot_screen(data, so, "MID", looking(mine=[11], state="loading"))
    assert h["call"] == "This week's call is being worked out: its buys and sells come next."
    assert h["looking"][0]["player_id"] == 11  # your players and the best values first


def test_hot_and_cold_names_rebuilt_and_left_out_gameweeks(data):
    so = hand_so({11: (60.0, 40.0, 900)}, live_from=13, left=[5])
    so["weeks"] = pd.DataFrame({"gameweek": [1, 13, 14], "source": [SF.BACKTEST, SF.SAVED, SF.REBUILT]})
    h = PLE.hot_screen(data, so, "MID", looking(has_id=False))
    assert "GW14: made again after the deadline (rebuilt)." in h["small"]
    assert "Left out on both sides: GW5, with no saved or rebuilt file." in h["small"]


# ---------- 6. Advanced: Price tonight ----------

TONIGHT = pd.Timestamp("2026-12-06T00:00Z")  # winter: UK midnight = 00:00 UTC; tonight is Sat 5 Dec


@pytest.mark.parametrize("figures,forecast,text,tone", [
    ((130, 150, 160), "rise", "▲ tonight", PLE.GOOD),
    ((70, 110, 150), "none", "▲ Sun night", PLE.GOOD),
    ((40, 80, 120), "none", "▲ Mon night", PLE.GOOD),
    ((-60, -101, -140), "none", "▼ Sun night", PLE.BAD),
    ((10, 20, 30), "none", "no change in 3 nights", PLE.MUTED),
    ((130, 150, 160), "locked", "locked", PLE.MUTED),
    ((130, 150, 160), "calibrating", "no forecast yet", PLE.MUTED),
])
def test_price_tonight_second_line(figures, forecast, text, tone):
    r = {f"projected_percent_{k}": float(x) for k, x in enumerate(figures)} | {"forecast": forecast}
    w = PLE.when(r, TONIGHT)
    assert (w["text"], w["tone"]) == (text, tone)
    assert PLE.when(None, TONIGHT)["text"] == "no forecast yet"


def test_price_tonight_rows_and_sentences(data):
    """FPL's fake file: Striker +130 (rise), Mid One −120 (fall), Wall locked, Sub calibrating, Keeper +50."""
    p = PLE.price_screen(data, NOW, looking(mine=[11, 12, 21, 22, 32, 41], moves=[(21, 31)]))
    assert p["note"] == "" and not p["rows_hidden"]
    moves = {r["player_id"]: r for r in p["moves"]}
    assert moves[31]["tag"] == "BUY" and moves[31]["when"]["text"] == "▲ tonight" and moves[31]["figure"] == "+130%"
    assert moves[21]["tag"] == "SELL" and moves[21]["when"]["text"] == "▼ tonight" and moves[21]["figure"] == "−120%"
    assert p["buys_text"] == ["Striker is at +130%. At this pace he rises tonight."]
    assert [r["player_id"] for r in p["squad"]] == [21]  # only a change due in 3 nights
    assert p["squad_line"] == ("No change due in 3 nights: Keeper, Back, Cheap Mid. No forecast yet: Sub. Locked: "
                               "Wall.")
    assert [r["player_id"] for r in p["league_rise"]] == [31] and [r["player_id"] for r in p["league_fall"]] == [21]
    assert p["league_count"] == "1 rise · 1 fall"
    assert p["line"] == ("FPL's own forecast. A player's price changes when he reaches 100%. Prices change once a "
                         "night, at 23:00 UTC.")
    with times.reading("Europe/Oslo"):  # the night's time in the reader's zone
        assert PLE.price_screen(data, NOW, looking())["line"].endswith("at 01:00 CEST.")
    assert p["small"] == ("Forecast saved Wed 12 Aug, 10:07 UTC. 1 player is locked and 1 is waiting for a new "
                          "forecast: no number for them.")
    html = PLER.price_screen(p)
    for words in ("THIS WEEK’S MOVES", "YOUR SQUAD", "change due in 3 nights", "WHOLE LEAGUE TONIGHT", "Rise",
                  "Fall, the 5 surest", "HOW GOOD IS FPL'S FORECAST", "±100%: the price changes"):
        assert escape(words) in html


def test_price_tonight_a_buy_before_or_after_the_deadline(data):
    nc = pd.Timestamp("2026-08-12T23:00Z")
    r = {"player_id": 31, "name": "Striker", "tag": "BUY", "x0": 79.0,
         "when": {"text": "▲ Sat night", "tone": PLE.GOOD, "night": 2, "dir": "rise"}}
    assert PLE.buy_sentence(r, nc, pd.Timestamp("2026-08-14T10:00Z"), 14) == (
        "Striker is 79% of the way. At this pace he rises in 3 nights, after the GW14 deadline.")
    assert PLE.buy_sentence(r, nc, pd.Timestamp("2026-08-16T10:00Z"), 14).endswith("before the GW14 deadline.")


def test_price_tonight_amber_note_for_an_old_file(data):
    """Risk R16: the hour files have holes. The newest file (10:07 UTC) at 14:30 UTC is 4 hours old."""
    p = PLE.price_screen(data, pd.Timestamp("2026-08-12T14:30Z"), looking())
    assert p["note"] == ("FPL's newest price file was saved Wed 12 Aug, 10:07 UTC, 4 hours ago. The figures are its "
                         "last ones: some hour files are missing.")
    assert "class='pv-amber'" in PLER.price_screen(p)
    assert PLE.price_screen(data, pd.Timestamp("2026-08-12T13:00Z"), looking())["note"] == ""


def test_price_tonight_a_file_from_before_the_last_change(data):
    p = PLE.price_screen(data, pd.Timestamp("2026-08-13T01:00Z"), looking(mine=[21]))
    assert p["rows_hidden"] and "is from before the last price change" in p["note"]
    html = PLER.price_screen(p)
    assert "YOUR SQUAD" not in html and "WHOLE LEAGUE TONIGHT" not in html


def test_price_tonight_without_a_file_and_without_a_team_id(data):
    p = PLE.price_screen(fake.projection_data(), NOW, looking())
    assert p["empty"] == "No price file yet: FPL's forecast comes with the collector's next hour file."
    assert "No price file yet" in PLER.price_screen(p)
    p = PLE.price_screen(data, NOW, looking(has_id=False))
    assert p["no_id"] == "Add your team ID to see your players and this week's call." and p["moves"] == []
    html = PLER.price_screen(p)
    assert "Add your team ID" in html and "WHOLE LEAGUE TONIGHT" in html and "THIS WEEK" not in html


def test_price_tonight_league_counts_only_players_you_can_pick(data):
    data.players.loc[data.players["player_id"] == 31, "status"] = "u"
    p = PLE.price_screen(data, NOW, looking(has_id=False))
    assert p["league_rise"] == [] and p["league_count"] == "0 rise · 1 fall"


def test_price_gauge_places():
    assert PLE.gauge(-160) == 0.0 and PLE.gauge(0) == 50.0 and PLE.gauge(160) == 100.0 and PLE.gauge(400) == 100.0
    assert PLE.gauge(100) == pytest.approx(81.25) and PLE.gauge(-100) == pytest.approx(18.75)
    assert PLE.gauge(None) is None


def test_the_weekday_of_a_price_night():
    assert times.weekday("2026-12-06") == "Sun" and times.weekday(None) == "–"
    assert PLE.night_day(TONIGHT, 0) == "2026-12-05" and PLE.night_day(TONIGHT, 1) == "2026-12-06"
    assert load.next_price_change(pd.Timestamp("2026-12-05T18:00Z")) == TONIGHT


# ---------- 6. the page: the three Advanced screens, without and with the fake team ID ----------

import time  # noqa: E402

import fake_pitch  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

from test_app_advice import pitch_page  # noqa: E402,F401  (the pitch world and its fake FPL answers)
from test_app_page import APP, nav_html, page, run, texts  # noqa: E402,F401

SCREENS = ("value", "hot-cold", "price-tonight")


def open_screen(name: str, at: AppTest | None = None) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30) if at is None else at  # an AppTest before its first run is falsy
    at.query_params["section"] = "advanced"
    at.query_params["screen"] = name
    return run(at)


def until(at: AppTest, text: str, tries: int = 100) -> AppTest:
    """Runs the page again until the text shows (the background tables and this week's call: a thread)."""
    for _ in range(tries):
        if text in texts(at):
            return at
        time.sleep(0.3)
        run(at)
    raise AssertionError(f"not shown: {text}")


@pytest.fixture
def screens_page(page, monkeypatch, tmp_path):
    """The step 5 page with FPL's fake price file and hand-made expected so far (step 11a's tables)."""
    monkeypatch.setattr(sources, "projection_data",
                        lambda *a, **k: fake.with_prices(fake.projection_data(), tmp_path / "prices-src"))
    monkeypatch.setattr(sources, "season_so_far", lambda *a, **k: season_tables())
    monkeypatch.setattr(sources, "season_so_far_key", lambda *a, **k: "so-test")


def test_the_advanced_index_has_the_players_card_with_three_rows(screens_page):
    at = AppTest.from_file(APP, default_timeout=30)
    at.query_params["section"] = "advanced"
    html = nav_html(run(at), "advanced")
    for name in SCREENS:
        assert f"href='?section=advanced&screen={name}'" in html, name
    for title in ("Points per extra £m", "Hot and cold", "Price tonight"):
        assert escape(title) in html


def test_the_three_screens_without_a_team_id(screens_page):
    at = open_screen("value")
    w = texts(at)
    for text in ("Points per extra £m", "BEST VALUE", "PREMIUMS, FOR COMPARISON", "HOW IT IS WORKED OUT",
                 "Mid &lt;b&gt;One&lt;/b&gt;", "Each midfielder against the cheapest good one, Cheap Mid"):
        assert text in w, text
    assert not at.exception and not at.error
    at = until(open_screen("hot-cold"), "WHOLE LEAGUE")
    w = texts(at)
    assert escape(PLE.NO_ID) in w and "PLAYERS YOU’RE LOOKING AT" in w and "WHAT IT MEANS" in w
    assert not at.exception and not at.error
    at = open_screen("price-tonight")
    w = texts(at)
    assert escape(PLE.NO_ID) in w and "WHOLE LEAGUE TONIGHT" in w and "THIS WEEK’S MOVES" not in w
    assert escape("HOW GOOD IS FPL'S FORECAST") in w and "No night scored yet" in w
    assert not at.exception and not at.error


def pitch_prices(tmp_path):
    """FPL's fake price file for the pitch world at 10:07 UTC on 12 Aug: Star Mid (201, the clear buy) 130%, Striker A
    (113, yours) −120%, the rest 10%."""
    E = fp.element
    pct = {201: 130.0, 113: -120.0}
    ids = list(fake_pitch.world.WORLD)
    fp.write(tmp_path, fp.at(2026, 8, 12, 10), [E(p, int(fake_pitch.world.WORLD[p][3] * 10), pct.get(p, 10.0),
                                                   5 if pct.get(p, 0) > 0 else -5 if pct.get(p, 0) < 0 else 0)
                                                 for p in ids])
    return sources.newest_prices(tmp_path)


def test_the_three_screens_with_the_fake_team_id(pitch_page, monkeypatch, tmp_path):
    from test_app_advice import with_secret
    data = fake_pitch.projection_data()
    data.prices = pitch_prices(tmp_path / "prices-src")
    pitch_page["data"] = data
    so = hand_so({113: (60.0, 45.0, 1000), 108: (30.0, 42.0, 1000), 201: (55.0, 40.0, 1000)})
    monkeypatch.setattr(sources, "season_so_far", lambda *a, **k: so)
    monkeypatch.setattr(sources, "season_so_far_key", lambda *a, **k: "so-pitch")
    at = until(open_screen("hot-cold", with_secret()), "<span class='pv-tag sell'>sell</span>")
    w = texts(at)
    assert escape(PLE.NO_ID) not in w and "<span class='pv-tag buy'>buy</span>" in w and "Star Mid" in w
    assert "Keeper A</span><span class='pv-tag yours'>yours</span></div><div class='pv-gs'>GK · ARS · no matches yet" in w
    assert not at.exception and not at.error
    at = until(open_screen("price-tonight", with_secret()), "THIS WEEK’S MOVES")
    w = texts(at)
    assert escape(PLE.NO_ID) not in w and "YOUR SQUAD" in w and "Star Mid" in w and "Striker A" in w
    assert not at.exception and not at.error
    at = open_screen("value", with_secret())
    assert "BEST VALUE" in texts(at) and not at.exception and not at.error


def test_the_sort_and_the_search_are_44_px_tap_targets():
    """Streamlit 1.67 draws the select box as a react-aria combo box (40 px): the sort is plain words, 44 px tall
    (picture 05). The search field gets the Player page's look, 44 px (step 11.1e)."""
    from app import style as S
    assert f".st-key-{S.SORT_KEY} .react-aria-ComboBox > div {{ min-height: {S.TAP}; background: transparent;" in S.SORT_CSS
    assert f".st-key-{S.SORT_KEY} .react-aria-ComboBox input {{ min-height: {S.TAP};" in S.SORT_CSS
    assert S.SORT_CSS in S.STREAMLIT_CSS and S.PLAYER_SEARCH_CSS in S.STREAMLIT_CSS + S.PAGE_CSS
    assert f".st-key-{S.PLAYERS_SEARCH_KEY} input {{ min-height: {S.TAP};" in S.PLAYER_SEARCH_CSS
    assert S.PLAYERS_SEARCH_KEY == "search"  # the tests' at.text_input(key="search")


def test_a_price_row_is_one_line_name_gauge_figure():
    """Picture 20: the name and its line, the gauge, the figure, side by side (a grid of three columns)."""
    from app import style as S
    assert ".pv-scale, .pv-grow, .pv-prow { display: grid;" in S.PAGE_CSS
    assert ".pv-scale.p, .pv-prow { grid-template-columns: 120px minmax(0, 1fr) 46px; }" in S.PAGE_CSS
