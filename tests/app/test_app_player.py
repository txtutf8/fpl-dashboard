"""Step 11c: the Player page (player_view.py, player_render.py, and the page in streamlit_app.py).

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
from app import player_render as PR
from app import player_view as PLV
from app import sources
from app import style as S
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


@pytest.mark.parametrize("chances", [[0.6, 0.3, 0.05, 0.05], [0.325, 0.325, 0.35, 0.0], [0.25] * 4,
                                     [0.0, 0.0, 0.0, 1.0], [0.333, 0.333, 0.334, 0.0], [0.9, 0.08, 0.01, 0.01]])
def test_minutes_squares_add_up_to_20(chances):
    sq = PLV.squares(chances)
    assert sum(sq) == PLV.SQUARES and min(sq) >= 0
    assert sq[int(np.argmax(chances))] >= max(sq) - 1  # only the largest chance takes the difference


def test_ordinals_and_rounding():
    assert [PLV.ordinal(n) for n in (1, 2, 3, 4, 11, 12, 13, 21, 22, 101, 111, 571)] == [
        "1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st", "22nd", "101st", "111th", "571st"]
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
    for pid in fake.PLAYERS:
        m = PLV.minutes(data, pid)
        rows = data.projections[(data.projections["player_id"] == pid) & (data.projections["target_gameweek"] == 13)]
        assert sum(b["chance"] * b["points"] for b in m["buckets"]) == pytest.approx(rows["xpts"].sum())
        assert [b["bucket"] for b in m["buckets"]] == ["full 90", "60–89", "under 60", "not at all"]
        assert sum(b["squares"] for b in m["buckets"]) == 20
        assert m["expected_minutes"] == fake.EXPECTED_MINUTES


def test_the_two_methods_and_the_factors(data):
    """Step 5's panel numbers, now on the page: the fixture factor, points per minute and the difference."""
    b = PLV.build_up(data, 31)
    proj = data.projections[data.projections["player_id"] == 31]
    nxt = proj[proj["target_gameweek"] == 13]
    assert b["fixture_factor"] == pytest.approx(nxt["pts_90"].mean() / proj["pts_90"].mean())
    assert b["per_minute"] == pytest.approx(nxt["pts_90"].sum() * fake.EXPECTED_MINUTES / 90)
    assert b["difference"] == pytest.approx(b["total"] - b["per_minute"])
    assert b["form_factor"] is None  # no saved file from an earlier deadline
    html = PR.build(b)
    assert "shows after the first saved deadline" in html
    assert f"gives {b['per_minute']:.2f}, a difference of" in html


def test_form_factor_compares_the_same_matches_with_an_earlier_saved_file():
    ref = fake.projections()
    ref.loc[ref["player_id"] == 31, "pts_90"] /= 1.10  # he was 10% lower then
    ref = ref[ref["target_gameweek"] >= 15]  # the earlier file shares only some matches
    d = with_ranges(fake.projection_data(reference=ref, reference_gameweek=12))
    b = PLV.build_up(d, 31)
    assert b["form_factor"] == pytest.approx(1.10)
    assert "since GW12" in PR.build(b)


def test_compare_sentence_by_sign():
    assert "agree" in PLV.compare_sentence(0.01)
    assert "60+ minutes" in PLV.compare_sentence(-0.4)
    assert "appearance point" in PLV.compare_sentence(0.4)


def test_the_tiles_are_step_11a_s_numbers(data, so):
    """So far and vs model come from step 11a's players row, unchanged. GW13: his matches. GW13-38: his rank among
    the players you can pick (step 3d's value table)."""
    for pid in fake.PLAYERS:
        t = PLV.page(data, pid, so)["tiles"]
        row = so["players"].set_index("player_id").loc[pid]
        assert t["so_far"]["scored"] == row["scored"] and t["so_far"]["vs_model"] == pytest.approx(row["vs_model"])
        assert t["so_far"]["gameweeks"] == row["gameweeks"] == 11 and t["so_far"]["of"] == 11
        assert t["rest"]["total"] == pytest.approx(data.value.set_index("player_id").loc[pid, "xpts_to_gw38"])
    t = PLV.page(data, 31, so)["tiles"]
    assert t["so_far"]["scored"] == STRIKER_SCORED and t["so_far"]["vs_model"] == STRIKER_SCORED - STRIKER_EXPECTED
    assert t["next"]["fixtures"] == "LIV (H)" and t["next"]["matches"] == 1
    assert PLV.page(data, 41, so)["tiles"]["rest"]["rank"] == 1  # Wall: the top projection to GW38
    assert PLV.page(data, 41, so)["tiles"]["rest"]["of"] == 7
    html = PR.tiles(t, None)
    assert "<span class='good'>+9</span> vs model" in html and ">64<" in html


def test_his_season_adds_up_to_the_tiles_and_the_forecast(data, so):
    s = PLV.page(data, 31, so)["season"]
    assert s["past"][0] == (0, 0.0, 0.0) and s["now"] == 12
    assert s["past"][-1][1] == STRIKER_SCORED and s["past"][-1][2] == STRIKER_EXPECTED
    assert s["past"][5][1:] == s["past"][4][1:]  # GW5: left out, so both lines stay flat
    rest = data.projections[data.projections["player_id"] == 31]["xpts"].sum()  # GW13-20 in the fake world
    assert s["by38"] == pytest.approx(STRIKER_SCORED + rest)
    assert s["ahead"][0] == (12, STRIKER_SCORED) and s["ahead"][-1][0] == 38
    assert s["top"] % PLV.SEASON_STEP == 0 and s["top"] >= s["by38"]


# ---------- the sentences: numbers, and judgement words only by a rule ----------

FAR_WORDS = re.compile(r"far (beyond|below)")


def season_dict(gap: float, starters: list[float], minutes: float = 990.0) -> dict:
    return {"vs_model": gap, "starters_gap": float(np.mean(starters)), "starters": starters, "minutes": minutes,
            "starter": minutes >= so_far.STARTER_MINUTES}


def test_far_beyond_only_when_fewer_than_10_percent_of_starters_are_further_out():
    """The rule (FAR): among n regular starters, k are further out on his side of their average. k < 0.10 x n:
    "far beyond" (ahead) or "far below" (behind). Else the count alone, with no judgement word."""
    starters = [float(x) for x in range(-9, 11)]  # 20 starters, average +0.5
    one = PLV.season_sentences(season_dict(9.5, starters))  # 1 further ahead (10): 1 < 2
    assert one[-1] == "+10 is far beyond that: 1 of 20 regular starters are further ahead."
    two = PLV.season_sentences(season_dict(8.5, starters))  # 2 further ahead (9, 10): not fewer than 2
    assert two[-1] == "2 of 20 regular starters are further ahead." and not FAR_WORDS.search(" ".join(two))
    low = PLV.season_sentences(season_dict(-8.5, starters))  # 1 further behind (-9)
    assert low[-1] == "−8 is far below that: 1 of 20 regular starters are further behind."
    sub = PLV.season_sentences(season_dict(9.5, starters, minutes=220))  # not a regular starter: no comparison
    assert sub[-1] == "He has 220 minutes so far, under the 600 of a regular starter."
    assert not FAR_WORDS.search(" ".join(sub))


def test_the_season_sentences_on_the_hand_made_season(data, so):
    """Striker has the largest gap of the 5 regular starters: 0 are further ahead, 0 < 0.5."""
    s = PLV.page(data, 31, so)["season"]
    assert s["sentences"][0] == "He is 9 points ahead of what the model expected week by week."
    assert s["sentences"][-1] == "+9 is far beyond that: 0 of 5 regular starters are further ahead."
    w = PLV.page(data, 41, so)["season"]
    assert w["sentences"][0] == "He scored what the model expected week by week, within 1 point."
    assert w["sentences"][-1] == "2 of 5 regular starters are further ahead."  # Striker and Back


JUDGEMENT = re.compile(r"\b(great|good|bad|poor|excellent|strong|weak|elite|terrible|best|worst|lucky|unlucky|"
                       r"hot|cold|in form|out of form|must|avoid|bargain|steal|overpriced|underpriced)\b", re.I)


def page_words(html: str) -> str:
    words = re.sub(r"<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", words)


def test_every_sentence_states_numbers_and_has_no_free_judgement_word(data, so):
    """The words of every player's page: no judgement word outside the written rules (far beyond, far below: FAR;
    the two methods agree: AGREE; the middle outcome: SAME). Each sentence of the cards holds a number."""
    for pid in fake.PLAYERS:
        p = PLV.page(data, pid, so)
        words = page_words(PR.page(p))
        assert not JUDGEMENT.search(words), (pid, JUDGEMENT.search(words))
        sentences = (p["season"]["sentences"] + [p["weeks"]["sentence"], p["top"]["sentence"],
                                                  PLV.haul_sentence(p["matches"]["hauls"]),
                                                  PLV.minutes_words(p["minutes"]),
                                                  PLV.bucket_points_sentence(p["minutes"])]
                     + [m["why"] for m in p["matches"]["matches"]] + [m["words"] for m in p["matches"]["matches"]])
        for text in sentences:
            if text:
                assert re.search(r"\d", text), (pid, text)


def test_the_middle_outcome_sentence_by_rule():
    assert PLV.middle_sentence(4.9, 3) == ("Expected, 4.9, is above the middle outcome, 3, because his hauls pull "
                                           "the average up.")
    assert "below the middle outcome, 2" in PLV.middle_sentence(1.6, 2)
    assert PLV.middle_sentence(3.02, 3) == "Expected and the middle outcome are both about 3."
    assert PLV.middle_sentence(3.0, None) == ""


# ---------- the back-test label (risk R4) and the gameweeks left out (edge case F40) ----------

def test_the_label_says_where_expected_so_far_comes_from(data, so):
    label = PLV.page(data, 31, so)["season"]["label"]
    assert label.startswith("Expected so far: the back-test (in-sample) for GW1–4, GW6–11 plus the forecast saved "
                            "for GW12.")
    assert "GW5 is not counted, on either side: no forecast was saved or made again." in label
    assert "1 of his gameweeks with points has no forecast, so it is not counted on either side." in label
    assert "his gameweeks with points" not in PLV.page(data, 41, so)["season"]["label"]  # Wall: none left out
    html = PR.season(PLV.page(data, 31, so)["season"], False)
    assert "back-test (in-sample)" in html


def test_a_rebuilt_gameweek_says_so():
    t = season_tables()
    t["weeks"].loc[t["weeks"]["gameweek"] == 12, "source"] = so_far.REBUILT
    d = with_ranges(fake.projection_data())
    label = PLV.page(d, 31, t)["season"]["label"]
    assert "the forecast made again after the deadline for GW12." in label


def test_a_new_player_shows_so_far_over_his_own_gameweeks(data):
    """Edge case F42: Sub (32) joined in GW8: his so far counts GW8-12 only, and the tile says so. A player with no
    row yet (a signing before his first match) shows 0 in 0 of 11, and the rest of the page works."""
    t = season_tables()
    t["weeks"] = t["weeks"][~((t["weeks"]["player_id"] == 32) & (t["weeks"]["gameweek"] < 8))].reset_index(drop=True)
    t["players"] = so_far._players(t["weeks"], pd.DataFrame(columns=["player_id", "gameweek", "scored"]),
                                   pd.Series({pid: 1000 + pid for pid in SEASON}))
    p = PLV.page(data, 32, t)
    assert p["tiles"]["so_far"] == {"scored": 5.0, "vs_model": -2.5, "gameweeks": 5, "of": 11}
    assert "in 5 of 11 gameweeks" in PR.tiles(p["tiles"], None)
    assert p["season"]["past"][7] == (7, 0.0, 0.0) and p["season"]["past"][8] == (8, 1.0, 1.5)
    t["weeks"] = t["weeks"][t["weeks"]["player_id"] != 32]
    t["players"] = t["players"][t["players"]["player_id"] != 32]
    p = PLV.page(data, 32, t)
    assert p["tiles"]["so_far"] == {"scored": 0.0, "vs_model": 0.0, "gameweeks": 0, "of": 11}
    assert "0 vs model<br>in 0 of 11 gameweeks" in PR.tiles(p["tiles"], None)
    assert p["season"]["sentences"][-1] == "He has 0 minutes so far, under the 600 of a regular starter."
    assert p["confidence"]["text"].startswith("Low confidence: new player")


# ---------- week by week ----------

def test_week_by_week_columns(data, so):
    w = PLV.page(data, 31, so)["weeks"]
    kinds = {c["gameweek"]: c["kind"] for c in w["columns"]}
    assert [kinds[g] for g in (1, 5, 12, 13, 15, 18)] == ["played", "empty", "played", "forecast", "blank",
                                                           "forecast"]
    assert max(kinds) == 18  # the next 6 forecast weeks: GW13-18
    assert w["top"] == 15 and w["bottom"] == 0  # one scale: 0-15 (his ceilings are 15 at most)
    assert w["sentence"].startswith("Last week, GW12, he scored 4 against an expected 5.0. Next six: LIV (H), ")
    assert "no match" in w["sentence"]  # GW15: a blank for club 3
    html = PR.weeks(w, False)
    assert len(re.findall(r"<div class='c(?: nw)?'>", html)) == len(w["columns"])
    assert "class='l up'" in html and "class='l dn'" in html  # lime above the forecast, magenta below


def test_a_score_above_15_raises_the_scale_in_steps_of_5(data):
    t = season_tables()
    t["weeks"].loc[(t["weeks"]["player_id"] == 31) & (t["weeks"]["gameweek"] == 3), "scored"] = 17.0
    t["weeks"].loc[(t["weeks"]["player_id"] == 12) & (t["weeks"]["gameweek"] == 3), "scored"] = -2.0
    assert PLV.page(data, 31, t)["weeks"]["top"] == 20
    assert PLV.page(data, 12, t)["weeks"]["bottom"] == -5  # a negative score: the scale goes below 0


# ---------- double and blank gameweeks (edge case group D) ----------

def test_a_double_gameweek_shows_both_matches(so):
    d = with_ranges(fake.projection_data())
    d.made_for = 14  # clubs 1 and 4 play twice in GW14
    p = PLV.page(d, 12, so)
    assert p["tiles"]["next"]["fixtures"] == "FUL (H), LIV (A)" and p["tiles"]["next"]["matches"] == 2
    assert len(p["matches"]["matches"]) == 2  # one set of dots per match
    assert p["build"]["matches"] == 2 and p["minutes"]["matches"] == 2
    rows = d.projections[(d.projections["player_id"] == 12) & (d.projections["target_gameweek"] == 14)]
    assert p["build"]["total"] == pytest.approx(rows["xpts"].sum())
    gw14 = [c for c in p["weeks"]["columns"] if c["gameweek"] == 14][0]
    assert gw14["matches"] == 2 and gw14["low"] is None  # a double: the sum, no range
    html = PR.page(p)
    assert "Double gameweek: 2 matches. The parts add up both." in html and "×2" in html
    assert "minutes expected per match" in html


def test_a_blank_gameweek_says_no_match(so):
    d = with_ranges(fake.projection_data())
    d.made_for = 15  # clubs 2 and 3: no match in GW15
    p = PLV.page(d, 31, so)
    assert p["tiles"]["next"] == {"gameweek": 15, "fixtures": "no match", "xpts": 0.0, "matches": 0}
    assert p["matches"]["matches"] == [] and p["build"] is None and p["minutes"] is None
    html = PR.page(p)
    assert "No match in GW15. Expected: 0." in html and "GW15 · no match" in html


def test_no_range_says_so(so):
    """A file before step 3d.1: no floor, ceiling or dots; the rest of the page shows."""
    d = fake.projection_data()  # no range columns
    p = PLV.page(d, 31, so)
    assert p["matches"]["matches"][0]["dots"] is None
    html = PR.page(p)
    assert "No range for this match: the saved numbers have no floor and ceiling." in html
    assert "How the" in html and "Minutes · GW13" in html


# ---------- hidden, unknown, loading, low and medium confidence ----------

def test_a_hidden_player_shows_his_season_and_no_forecast(so):
    d = with_ranges(fake.projection_data(hidden={12: "Has joined <b>Getafe</b> on loan"}))
    p = PLV.page(d, 12, so)
    assert p["hidden"] and p["tiles"]["next"] is None and p["tiles"]["rest"] is None
    assert p["matches"] is None and p["build"] is None and p["minutes"] is None and p["top"] is None
    assert p["season"]["ahead"] == [] and p["season"]["by38"] is None
    assert not [c for c in p["weeks"]["columns"] if c["kind"] in ("forecast", "blank")]
    html = PR.page(p)
    assert "Hidden by FPL: Has joined &lt;b&gt;Getafe&lt;/b&gt; on loan" in html and "<b>Getafe" not in html
    assert "matches like this one" not in html and "builds up" not in html and "by GW38" not in html


def test_an_unknown_player_gives_a_message_and_a_way_back(data, so):
    assert PLV.page(data, 999, so) is None
    html = PR.unknown("record")
    assert "No player with this link." in html and "href='?section=record'>Go to Record</a>" in html
    assert "href='?section=players'>Go to Players</a>" in PR.unknown("nope")


def test_while_expected_so_far_loads_the_forecast_shows(data):
    p = PLV.page(data, 31, None)
    assert p["loading"] and p["tiles"]["so_far"] is None and p["season"] is None
    assert p["tiles"]["next"] is not None and p["build"] is not None
    assert p["matches"]["hauls"] is None and p["top"]["rows"][0]["so_far"] is None
    html = PR.page(p)
    assert PLV.LOADING in html and "loading" in html
    assert "So far he hauled" not in html


def test_confidence_lines_carry_the_label_s_numbers(data, so):
    assert PLV.page(data, 31, so)["confidence"] is None  # high: no line
    medium = PLV.page(data, 22, so)["confidence"]
    assert medium["text"] == "Medium confidence: rotation. His chance of 60+ minutes is 50%, between 30% and 70%."
    low = PLV.page(data, 32, so)["confidence"]
    assert low["level"] == conf.LOW and low["text"].startswith("Low confidence: new player")
    assert "<p class='pconf'>Medium confidence: rotation." in PR.tiles(PLV.page(data, 22, so)["tiles"], medium)


def test_in_this_week_shows_only_for_the_advice_s_incoming_players(data, so):
    assert PLV.page(data, 31, so, incoming=[31])["head"]["in_this_week"] is True
    assert PLV.page(data, 31, so)["head"]["in_this_week"] is False
    assert "IN THIS WEEK" in PR.head(PLV.page(data, 31, so, incoming=[31])["head"])


# ---------- top at his position, and the links ----------

def test_top_at_his_position_and_his_own_row(data, so):
    t = PLV.page(data, 31, so)["top"]
    assert [r["player_id"] for r in t["rows"]] == [31, 32] and t["position"] == "forwards" and t["of"] == 2
    assert t["rows"][0]["me"] and t["rows"][0]["so_far"] == STRIKER_SCORED
    lead = t["rows"][0]["total"] - t["rows"][1]["total"]
    assert t["sentence"] == f"From here on, Striker leads the next forward by {lead:.1f} points."
    html = PR.top(t, "players")
    assert "<a class='plink' href='?section=players&player=32'>Sub</a>" in html  # a name opens his page
    assert "<b>Striker</b>" in html  # his own row: no link to the page he is on


def test_the_page_escapes_names_and_holds_no_colour_value(data, so):
    html = PR.page(PLV.page(data, 21, so))
    assert "Mid &lt;b&gt;One&lt;/b&gt;" in html and "<b>One</b>" not in html
    words = re.sub(r"src='data:image/svg\+xml;base64,[^']*'", "", html)  # the season image is built from style.py
    assert not re.search(r"#[0-9A-Fa-f]{6}\b", words)  # every colour is a name in style.py (step 5.2)


def test_the_season_image_uses_style_colours(data, so):
    import base64
    html = PR.season(PLV.page(data, 31, so)["season"], False)
    svg = base64.b64decode(re.search(r"base64,([^']*)'", html).group(1)).decode()
    assert S.LIME in svg and S.TEXT in svg and "stroke-dasharray" in svg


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
    assert selected_tab(at) == "players" and "Tap a player to open his page" in texts(at)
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
    """Step 11e: the Players list's and the value map's script sends the tapped row's or dot's player id (decision 8);
    each name is also a plain link. The script runs only in a browser, so this test reads it (taps on a row, a lime
    name, a top dot and a background dot were checked by hand in Chromium at 390 px)."""
    source = Path(APP).read_text(encoding="utf-8")
    assert "event.target.closest('[data-pid]')" in source
    assert "setTriggerValue('open', Number(mark.dataset.pid))" in source
    assert "event.metaKey || event.ctrlKey || event.shiftKey || event.altKey" in source  # a new tab stays a link
    assert 'on_open_change=lambda: None' in source and 'open_player(int(pid), "players")' in source
    assert 'tapped("players_map"' in source and 'tapped("players_list"' in source
