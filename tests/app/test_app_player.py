"""Step 11c: the Player page's rules and numbers (player_view.py) and the page in streamlit_app.py.

Step 11.1e replaced step 11c's cards with Player lean (tests/app/test_app_player_lean.py). The rules and numbers that
Player lean, Players and Week read from player_view.py stay tested here, on the lean screens where they show.

Hand-made data only: step 5's fake world (fake_app.py: 7 players at 4 clubs, made for GW13), with a range and a
confidence label added by hand, and hand-made tables of expected so far (step 11a's columns). No real team ID, no
real manager, no FPL answer anywhere.

Expected so far, by hand: GW1 to GW12 played; GW1-11 from the back-test, GW12 saved (live from GW12); GW5 left out
(no forecast saved or made again: edge case F40). Striker (31) also has GW5 points with no forecast (his left_out).
Five regular starters (990 minutes): Keeper, Back, Mid One, Striker, Wall. Cheap Mid (550) and Sub (220) are not.
"""

import re
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import fake_app as fake
from app import player_lean as PL
from app import player_lean_render as PLR
from app import player_render as PR
from app import player_view as PLV
from app import sources
from src.fpl.model.points import confidence as conf
from src.fpl.record import so_far
from test_app_page import APP, follow, nav_html, page, run, selected_tab, texts  # noqa: F401  (page: the fixture)

PLAYED = [g for g in range(1, 13) if g != 5]  # GW5: left out
# player_id: (expected per gameweek, scored in a gameweek (a function of the gameweek), minutes per gameweek)
SEASON = {11: (3.5, lambda g: 3, 90), 12: (3.0, lambda g: 6 if g == 12 else 3, 90), 21: (5.0, lambda g: 4, 90),
          22: (2.0, lambda g: 2, 50), 31: (5.0, lambda g: 8 if g % 2 else 4, 90), 32: (1.5, lambda g: 1, 20),
          41: (6.0, lambda g: 6, 90)}
STRIKER_SCORED = sum(8 if g % 2 else 4 for g in PLAYED)  # 5 x 8 + 6 x 4 = 64
STRIKER_EXPECTED = 5.0 * len(PLAYED)  # 55


def with_ranges(d: sources.ProjectionData) -> sources.ProjectionData:
    """Step 3d.1's columns, by hand: floor 1, middle outcome = his points rounded down, ceiling = twice his points
    rounded up, the chance of 6+ = his points / 15. Cheap Mid (22): medium (rotation, 50% of 60+). Sub (32): low,
    new player."""
    p = d.projections.copy()
    p["xpts_sd"] = 1.5
    p["xpts_p10"] = 1.0
    p["xpts_p50"] = np.floor(p["xpts"])
    p["xpts_p90"] = np.ceil(2 * p["xpts"])
    p["p_6plus"] = (p["xpts"] / 15).clip(upper=0.9)
    p["confidence"] = conf.HIGH
    p["confidence_reason"] = ""
    p.loc[p["player_id"] == 22, ["confidence", "confidence_reason"]] = [conf.MEDIUM, conf.ROTATION_REASON]
    p.loc[p["player_id"] == 32, ["confidence", "confidence_reason"]] = [conf.LOW, conf.NEW_PLAYER]
    d.projections = p
    return d


def season_tables(lost: list[tuple[int, int, float]] = ((31, 5, 2.0),)) -> dict:
    """Step 11a's three tables, by hand, with step 11a's own functions for players and summary."""
    rows = []
    for pid, (e, s, m) in SEASON.items():
        for g in PLAYED:
            rows.append({"player_id": pid, "code": 1000 + pid, "gameweek": g, "expected": e, "scored": float(s(g)),
                         "xpts_p10": 0.0, "xpts_p90": 2 * e, "minutes": float(m),
                         "source": so_far.BACKTEST if g < 12 else so_far.SAVED, "matches": 1})
    weeks = pd.DataFrame(rows).astype(so_far.WEEK_COLUMNS)
    lost = pd.DataFrame(list(lost), columns=["player_id", "gameweek", "scored"])
    codes = pd.Series({pid: 1000 + pid for pid in SEASON})
    players = so_far._players(weeks, lost, codes)
    return {"weeks": weeks, "players": players,
            "summary": so_far._summary(list(range(1, 13)), set(PLAYED), 12, players)}


@pytest.fixture
def data():
    return with_ranges(fake.projection_data())


@pytest.fixture
def so():
    return season_tables()


def weeks_of(data, pid: int, so: dict | None) -> dict:
    """Step 11c's week columns (player_view.week_columns), as step 11c's page made them."""
    season = PLV.season_part(so, pid)
    last = season["last_gameweek"] if season is not None else data.updated_after
    return PLV.week_columns(season, PLV.forecast_by_gameweek(data, pid), data.made_for, last)


# ---------- the small rules ----------

@pytest.mark.parametrize("value,pid", [("31", 31), (" 31 ", 31), (["12", "31"], 31), ("abc", None), ("", None),
                                       (None, None), ("-3", None), ("3.5", None), ("1234567890", None), ([], None)])
def test_the_address_gives_the_player(value, pid):
    assert PLV.player_id(value) == pid


@pytest.mark.parametrize("value,section", [("players", "players"), ("Week", "week"), ("record", "record"),
                                           ("nope", "players"), (None, "players"), (["plan", "week"], "week")])
def test_the_back_link_returns_to_the_section_he_came_from(value, section):
    assert PLV.back_to(value) == section


@pytest.mark.parametrize("p_0,p_6,dots", [(0.05, 0.35, (1, 12, 7)), (0.0, 0.0, (0, 20, 0)),
                                          (0.6, 0.6, (12, 0, 8)), (1.0, 0.0, (20, 0, 0)), (0.025, 0.025, (1, 18, 1))])
def test_outcome_dots_add_up_to_20(p_0, p_6, dots):
    """Hollow = round(20 x p_0), lime = round(20 x p_6plus) cut so both fit, grey the rest (half rounds up)."""
    d = PLV.dots(p_0, p_6)
    assert (d["hollow"], d["grey"], d["lime"]) == dots
    assert sum(d.values()) == PLV.DOTS
    assert PLV.dots(None, 0.3) is None and PLV.dots(0.1, float("nan")) is None  # no range: no dots


def test_rounding_and_spans():
    assert PLV.whole(2.5) == 3 and PLV.whole(-2.5) == -2 and PLV.whole(24.6) == 25
    assert PLV.signed(25.4) == "+25" and PLV.signed(-7.2) == "−7" and PLV.signed(0.2) == "0"
    assert PLV.outcome(3.0) == "3" and PLV.outcome(2.5) == "2.5" and PLV.outcome(-1.0) == "−1"
    assert PLV.span([1, 2, 3, 4, 6, 7, 12]) == "GW1–4, GW6–7, GW12" and PLV.span([13]) == "GW13"


# ---------- the numbers add up ----------

def test_the_build_up_adds_up_to_his_projection(data):
    for pid in fake.PLAYERS:
        b = PLV.build_up(data, pid)
        rows = data.projections[(data.projections["player_id"] == pid) & (data.projections["target_gameweek"] == 13)]
        assert b["total"] == pytest.approx(rows["xpts"].sum())
        assert sum(s["points"] for s in b["steps"]) == pytest.approx(b["total"])
        assert b["steps"][-1]["end"] == pytest.approx(b["total"])
        for a, z in zip(b["steps"], b["steps"][1:]):
            assert z["start"] == pytest.approx(a["end"])  # each bar starts where the one above it ends
        labels = [s["part"] for s in b["steps"]]
        assert ("Saves" in labels) == (fake.PLAYERS[pid][2] == "GK")  # parts at 0 are left out
        assert labels[-1] == "Cards and goals conceded"


def test_minute_buckets_times_their_points_give_his_projection(data):
    """Step 11.1e's Minutes screen: chance × points, added up, is his projection (step 3d's buckets)."""
    for pid in fake.PLAYERS:
        m = PL.minutes_screen(data, pid, None)
        rows = data.projections[(data.projections["player_id"] == pid) & (data.projections["target_gameweek"] == 13)]
        b = m["matches"][0]["buckets"]
        assert sum(x["chance"] * x["points"] for x in b) == pytest.approx(rows["xpts"].sum())
        assert [x["kind"] for x in b] == ["f90", "f60", "u60", "no"]
        assert m["expected_minutes"] == fake.EXPECTED_MINUTES


def test_the_two_methods_and_the_factors(data):
    """Step 5's panel numbers, on the build-up screen since step 11.1e: the fixture factor, points per minute and
    the difference."""
    b = PLV.build_up(data, 31)
    proj = data.projections[data.projections["player_id"] == 31]
    nxt = proj[proj["target_gameweek"] == 13]
    assert b["fixture_factor"] == pytest.approx(nxt["pts_90"].mean() / proj["pts_90"].mean())
    assert b["per_minute"] == pytest.approx(nxt["pts_90"].sum() * fake.EXPECTED_MINUTES / 90)
    assert b["difference"] == pytest.approx(b["total"] - b["per_minute"])
    assert b["form_factor"] is None  # no saved file from an earlier deadline
    html = PLR.build("Striker", PL.build_up(data, 31, None))
    assert "shows after the first saved deadline" in html
    assert f"gives {b['per_minute']:.2f}, a difference of" in html


def test_form_factor_compares_the_same_matches_with_an_earlier_saved_file():
    ref = fake.projections()
    ref.loc[ref["player_id"] == 31, "pts_90"] /= 1.10  # he was 10% lower then
    ref = ref[ref["target_gameweek"] >= 15]  # the earlier file shares only some matches
    d = with_ranges(fake.projection_data(reference=ref, reference_gameweek=12))
    b = PLV.build_up(d, 31)
    assert b["form_factor"] == pytest.approx(1.10)
    assert "since GW12" in PLR.build("Striker", PL.build_up(d, 31, None))


def test_compare_sentence_by_sign():
    assert "agree" in PLV.compare_sentence(0.01)
    assert "60+ minutes" in PLV.compare_sentence(-0.4)
    assert "appearance point" in PLV.compare_sentence(0.4)


def test_his_season_is_step_11a_s_row(data, so):
    """So far and vs model come from step 11a's players row, unchanged (Players and Player lean show them)."""
    for pid in fake.PLAYERS:
        s = PLV.season_part(so, pid)
        row = so["players"].set_index("player_id").loc[pid]
        assert s["scored"] == row["scored"] and s["vs_model"] == pytest.approx(row["vs_model"])
        assert s["gameweeks"] == row["gameweeks"] == 11 and s["season_gameweeks"] == 11
    s = PLV.season_part(so, 31)
    assert s["scored"] == STRIKER_SCORED and s["vs_model"] == STRIKER_SCORED - STRIKER_EXPECTED


# ---------- the back-test label (risk R4) and the gameweeks left out (edge case F40) ----------

def test_the_label_says_where_expected_so_far_comes_from(so):
    """Players' line (step 11e) reads this label; Player lean has its own short line (R4, step 11.1e)."""
    label = PLV.source_label(PLV.season_part(so, 31))
    assert label.startswith("Expected so far: the back-test (in-sample) for GW1–4, GW6–11 plus the forecast saved "
                            "for GW12.")
    assert "GW5 is not counted, on either side: no forecast was saved or made again." in label
    assert "1 of his gameweeks with points has no forecast, so it is not counted on either side." in label
    assert "his gameweeks with points" not in PLV.source_label(PLV.season_part(so, 41))  # Wall: none left out


def test_a_rebuilt_gameweek_says_so():
    t = season_tables()
    t["weeks"].loc[t["weeks"]["gameweek"] == 12, "source"] = so_far.REBUILT
    label = PLV.source_label(PLV.season_part(t, 31))
    assert "the forecast made again after the deadline for GW12." in label


def test_a_new_player_shows_so_far_over_his_own_gameweeks(data):
    """Edge case F42: Sub (32) joined in GW8: his so far counts GW8-12 only. A player with no row yet (a signing
    before his first match) shows 0 in 0 of 11, and the rest of the page works."""
    t = season_tables()
    t["weeks"] = t["weeks"][~((t["weeks"]["player_id"] == 32) & (t["weeks"]["gameweek"] < 8))].reset_index(drop=True)
    t["players"] = so_far._players(t["weeks"], pd.DataFrame(columns=["player_id", "gameweek", "scored"]),
                                   pd.Series({pid: 1000 + pid for pid in SEASON}))
    s = PLV.season_part(t, 32)
    assert (s["scored"], s["vs_model"], s["gameweeks"], s["season_gameweeks"]) == (5.0, -2.5, 5, 11)
    h = PL.page(data, 32, t)["history"]
    assert [c["gameweek"] for c in h["columns"] if c["kind"] == "played"] == [8, 9, 10, 11, 12]
    t["weeks"] = t["weeks"][t["weeks"]["player_id"] != 32]
    t["players"] = t["players"][t["players"]["player_id"] != 32]
    s = PLV.season_part(t, 32)
    assert (s["scored"], s["vs_model"], s["gameweeks"], s["season_gameweeks"]) == (0.0, 0.0, 0, 11)
    p = PL.page(data, 32, t)
    assert p["card"]["confidence"]["text"].startswith("Low confidence: new player")
    assert "Low confidence: new player" in PLR.page(p)


# ---------- week by week: the columns Player lean draws ----------

def test_week_by_week_columns(data, so):
    w = weeks_of(data, 31, so)
    kinds = {c["gameweek"]: c["kind"] for c in w["columns"]}
    assert [kinds[g] for g in (1, 5, 12, 13, 15, 18)] == ["played", "empty", "played", "forecast", "blank",
                                                           "forecast"]
    assert max(kinds) == 18  # the next 6 forecast weeks: GW13-18
    assert w["top"] == 15 and w["bottom"] == 0  # one scale: 0-15 (his ceilings are 15 at most)


def test_a_score_above_15_raises_the_scale_in_steps_of_5(data):
    t = season_tables()
    t["weeks"].loc[(t["weeks"]["player_id"] == 31) & (t["weeks"]["gameweek"] == 3), "scored"] = 17.0
    t["weeks"].loc[(t["weeks"]["player_id"] == 12) & (t["weeks"]["gameweek"] == 3), "scored"] = -2.0
    assert weeks_of(data, 31, t)["top"] == 20
    assert weeks_of(data, 12, t)["bottom"] == -5  # a negative score: the scale goes below 0


# ---------- double and blank gameweeks (edge case group D) ----------

def test_a_double_gameweek_shows_both_matches(so):
    d = with_ranges(fake.projection_data())
    d.made_for = 14  # clubs 1 and 4 play twice in GW14
    assert len(PLV.gameweek_rows(d, 12, 14)) == 2
    assert len(PLV.matches_like_this(d, 12)["matches"]) == 2  # one set of dots per match
    b = PLV.build_up(d, 12)
    rows = d.projections[(d.projections["player_id"] == 12) & (d.projections["target_gameweek"] == 14)]
    assert b["matches"] == 2 and b["total"] == pytest.approx(rows["xpts"].sum())
    gw14 = [c for c in weeks_of(d, 12, so)["columns"] if c["gameweek"] == 14][0]
    assert gw14["matches"] == 2 and gw14["low"] is None  # a double: the sum, no range
    html = PLR.build("Back", PL.build_up(d, 12, None))
    assert "Double gameweek: 2 matches. The parts add up both." in html


def test_a_blank_gameweek_says_no_match(so):
    d = with_ranges(fake.projection_data())
    d.made_for = 15  # clubs 2 and 3: no match in GW15
    assert PLV.gameweek_rows(d, 31, 15).empty
    assert PLV.matches_like_this(d, 31)["matches"] == [] and PLV.build_up(d, 31) is None
    html = PLR.page(PL.page(d, 31, so))
    assert "expected · GW15: no match" in html


def test_no_range_says_so(so):
    """A file before step 3d.1: no floor, ceiling or dots; the rest of the page shows."""
    d = fake.projection_data()  # no range columns
    assert PLV.matches_like_this(d, 31)["matches"][0]["dots"] is None
    html = PLR.page(PL.page(d, 31, so))
    assert "No range for this match: the saved numbers have no floor and ceiling." in html
    assert "NEXT 6" in html and "60+ minutes in GW13" in html


# ---------- unknown, low and medium confidence, IN THIS WEEK ----------

def test_an_unknown_player_gives_a_message_and_a_way_back(data, so):
    assert PL.page(data, 999, so) is None
    html = PR.unknown("record")
    assert "No player with this link." in html and "href='?section=record'>Go to Record</a>" in html
    assert "href='?section=players'>Go to Players</a>" in PR.unknown("nope")


def test_confidence_lines_carry_the_label_s_numbers(data, so):
    assert PLV.confidence_line(data, 31) is None  # high: no line
    medium = PLV.confidence_line(data, 22)
    assert medium["text"] == "Medium confidence: rotation. His chance of 60+ minutes is 50%, between 30% and 70%."
    low = PLV.confidence_line(data, 32)
    assert low["level"] == conf.LOW and low["text"].startswith("Low confidence: new player")
    assert "<p class='pl-conf'>Medium confidence: rotation." in PLR.page(PL.page(data, 22, so))


def test_in_this_week_shows_only_for_the_advice_s_incoming_players(data, so):
    assert PLV.head(data, 31, PLV.info(data, 31), incoming=[31])["in_this_week"] is True
    assert PLV.head(data, 31, PLV.info(data, 31))["in_this_week"] is False
    assert "IN THIS WEEK" in PLR.page(PL.page(data, 31, so, incoming=[31]))
    assert "IN THIS WEEK" not in PLR.page(PL.page(data, 31, so))


# ---------- the page in the app ----------

@pytest.fixture
def player_page(page, monkeypatch):
    """The whole app with the fake world, ranges, and the hand-made expected so far (made at once)."""
    monkeypatch.setattr(sources, "projection_data", lambda *a, **k: with_ranges(fake.projection_data()))
    monkeypatch.setattr(sources, "season_so_far", lambda *a, **k: season_tables())
    monkeypatch.setattr(sources, "season_so_far_key", lambda *a, **k: "so-test")


def words_of(at: AppTest) -> str:
    """The page's words and error boxes, without its CSS."""
    return re.sub(r"<style>.*?</style>", "", texts(at), flags=re.S) + "\n".join(e.value for e in at.error)


def open_page(player, section: str | None = "players") -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30)
    if section is not None:
        at.query_params["section"] = section
    at.query_params["player"] = player
    run(at)
    time.sleep(0.3)  # expected so far: a thread (instant here)
    return run(at)


BACK = re.compile(r"<a class='back' href='(\?section=\w+)'><span class='chev' aria-hidden='true'>‹</span>(\w+)</a>")


def test_the_address_opens_his_page_with_a_back_link_in_the_header(player_page):
    """Step 11.1b: the back link "‹ Players" takes the name's place in the header (pictures 04 and 14); the tab bar
    shows Players selected. A tap on it opens Players, with no player in the address."""
    at = open_page("31")
    words = words_of(at)
    assert "Striker" in words and "POINTS VS PREDICTION" in words and "NEXT 6" in words  # step 11.1e: Player lean
    header = nav_html(at, "hdr")
    assert BACK.findall(header) == [("?section=players", "Players")]
    assert "class='title'" not in header  # the back link in place of the name
    assert selected_tab(at) == "players"
    follow(at, BACK.findall(header)[0][0])
    assert "player" not in at.query_params and at.query_params["section"] == "players"
    assert selected_tab(at) == "players" and "The steeper the line, the more points each extra £m buys." in texts(at)
    assert "class='title'" in nav_html(at, "hdr")  # the name is back


def test_the_back_link_returns_to_record(player_page):
    at = open_page("41", "record")
    assert BACK.findall(nav_html(at, "hdr")) == [("?section=record", "Record")]
    assert selected_tab(at) == "record"
    follow(at, "?section=record")
    assert selected_tab(at) == "record" and "How far off" in texts(at)


def test_an_unknown_link_shows_a_message(player_page):
    for value in ("999", "abc"):
        at = open_page(value)
        assert "No player with this link." in texts(at)
        assert not at.exception


def test_a_hidden_player_s_page_opens(player_page, monkeypatch):
    monkeypatch.setattr(sources, "projection_data",
                        lambda *a, **k: with_ranges(fake.projection_data(hidden={12: "Has joined Getafe on loan"})))
    at = open_page("12")
    words = words_of(at)
    assert "Hidden by FPL: Has joined Getafe on loan" in words and "POINTS VS PREDICTION" in words  # step 11.1e
    assert "matches like this one" not in words and "NEXT 6" not in words


def test_a_failed_expected_so_far_shows_a_message_and_the_forecast(player_page, monkeypatch):
    def broken(*a, **k):
        raise OSError("disk gone")
    monkeypatch.setattr(sources, "season_so_far", broken)
    at = open_page("31")
    words = words_of(at)
    assert "Expected so far did not load. The page shows the rest. Details: OSError: disk gone" in words
    assert "disk gone" in words and "NEXT 6" in words and "60+ minutes in GW13" in words  # step 11.1e: Player lean


def test_the_list_and_the_map_open_the_page_with_a_tap():
    """Step 11e's tap script is gone (step 11.1f): every dot, card and row of Players is a plain link to the Player page,
    drawn in a nav box (show_nav), whose handler turns a plain tap into a change of address with no reload. The handler
    runs only in a browser, so this test reads the source (taps checked in Chromium at 390 px)."""
    from app import players_lean_render as PYLR
    source = Path(APP).read_text(encoding="utf-8")
    assert "event.target.closest('[data-pid]')" not in source and 'tapped("players_list"' not in source
    for key in ("players_map", "players_cards", "players_list"):
        assert f'show_nav("{key}"' in source
    assert "event.target.closest('a[href^=\"?\"]')" in source
    assert "event.metaKey || event.ctrlKey || event.shiftKey || event.altKey" in source  # a new tab stays a link
    assert PYLR.link(7) == "?section=players&amp;player=7"
