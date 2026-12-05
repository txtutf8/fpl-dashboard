"""Step 11.1e: Player lean (app/player_lean.py, app/player_lean_render.py) and its three Advanced screens: 20 matches
like this one, How the points build up and Minutes.

Hand-made data only: step 5's fake world (fake_app.py: 7 players at 4 clubs, made for GW13) with step 11c's hand-made
ranges and expected so far (test_app_player.py), and a hand-made table of step 11.1a's season points by part
(hand_parts below). No real team ID, no real manager, no FPL answer anywhere.
1. Same numbers: the lean screens show step 11c's numbers (player_view.py) for the same tables: expected next match,
   floor, ceiling, next 6, scored and expected so far, the gap, the 20 tiles' counts, the minutes chances and points
   per bucket, the build-up's parts. Commit 1 of the step checked them against step 11c's old cards too,
   before they were deleted.
2. The build-up's season column is step 11.1a's sums ÷ weeks; the waterfall adds up to the expected points.
3. Lean decision 7's status words, one test per word ("Out" included).
4. The chips (at most 8, the newest first) and the search (any position).
5. Risk R4's line under POINTS VS PREDICTION.
6. Double and blank gameweeks, the hidden player, the unknown link, the flag chip, loading.
7. The page and the three Advanced screens in the app.
"""

from __future__ import annotations

import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fake_app as fake  # noqa: E402
from app import advanced as ADV  # noqa: E402
from app import player_lean as PL  # noqa: E402
from app import player_lean_render as PLR  # noqa: E402
from app import player_render as PR  # noqa: E402
from app import player_view as PLV  # noqa: E402
from app import sources  # noqa: E402
from app import style as S  # noqa: E402
from src.fpl.record import parts as P  # noqa: E402
from src.fpl.record import so_far  # noqa: E402
from test_app_page import APP, follow, nav_html, page, run, selected_tab, texts  # noqa: E402,F401
from test_app_player import STRIKER_EXPECTED, STRIKER_SCORED, season_tables, with_ranges  # noqa: E402

R4 = "Predicted: back-test for GW1–12 (in-sample), saved forecasts from GW13."


@pytest.fixture
def data():
    return with_ranges(fake.projection_data())


@pytest.fixture
def so():
    return season_tables()


def hand_parts() -> dict:
    """Step 11.1a's read, by hand: GW1 to GW12 for the 7 players. Striker (31): 2 for playing each week, a goal (4) and a
    bonus point in odd weeks, two matches in GW7 (4 for playing, 180 minutes). Sub (32): no match in GW3 (FPL's
    fixtures 0), 20 minutes in the others. Back (12): 1 point lost in GW2. Cheap Mid (22): 1 point from an item the
    app does not know (other) in GW4 (edge case F47)."""
    rows, mins = [], []
    for pid in (11, 12, 21, 22, 31, 32, 41):
        for g in range(1, 13):
            fx = 0 if (pid == 32 and g == 3) else (2 if (pid == 31 and g == 7) else 1)
            r = {"player_id": pid, "gameweek": g, "fixtures": fx, "playing": 2 * fx,
                 "goals": 4 if (pid == 31 and g % 2) else 0, "assists": 3 if (pid == 21 and g % 3 == 0) else 0,
                 "clean_sheets": 4 if (pid in (11, 12, 41) and g % 4 == 0) else 0, "saves": 1 if pid == 11 else 0,
                 "defending": 2 if pid == 41 else 0, "bonus": 1 if (pid == 31 and g % 2) else 0,
                 "points_lost": -1 if (pid == 12 and g == 2) else 0, "other": 1 if (pid == 22 and g == 4) else 0}
            r["total"] = sum(r[k] for k in (*P.PARTS, P.OTHER))
            rows.append(r)
            mins.append({"player_id": pid, "gameweek": g, "minutes": 0 if fx == 0 else (20 if pid == 32 else 90 * fx)})
    t = pd.DataFrame(rows).astype(P.TABLE_COLUMNS)
    m = pd.DataFrame(mins)
    read = P.Parts(table=t, unknown=pd.DataFrame({c: pd.Series(dtype=d) for c, d in P.UNKNOWN_COLUMNS.items()}),
                   minutes=m)
    return {"table": t, "season": P.season(given=read), "minutes": m}


def season_r4() -> dict:
    """Step 11a's tables with GW1-12 from the back-test and GW13 saved: the design's R4 case."""
    rows = [{"player_id": 31, "code": 1031, "gameweek": g, "expected": 5.0, "scored": 8.0 if g % 2 else 4.0,
             "xpts_p10": 0.0, "xpts_p90": 10.0, "minutes": 90.0, "source": so_far.BACKTEST if g <= 12 else so_far.SAVED,
             "matches": 1} for g in range(1, 14)]
    weeks = pd.DataFrame(rows).astype(so_far.WEEK_COLUMNS)
    lost = pd.DataFrame(columns=["player_id", "gameweek", "scored"])
    players = so_far._players(weeks, lost, pd.Series({31: 1031}))
    return {"weeks": weeks, "players": players, "summary": so_far._summary(list(range(1, 14)), set(range(1, 14)), 13,
                                                                           players)}


def words(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


# ---------- 1. same numbers: step 11c's numbers (player_view.py) on the lean screens ----------
# Commit 1 of step 11.1e drew step 11c's old cards and the lean screens from the same tables and checked the same
# numbers on both. Then the old cards were deleted. These tests keep each lean number tied to its source in
# player_view.py (steps 3d, 3d.1 and 11a's numbers, unchanged).

def old_weeks(data, pid: int, so: dict | None) -> dict:
    """Step 11c's "Week by week" columns, as its page made them (player_view.week_columns)."""
    season = PLV.season_part(so, pid)
    last = season["last_gameweek"] if season is not None else data.updated_after
    return PLV.week_columns(season, PLV.forecast_by_gameweek(data, pid), data.made_for, last)


@pytest.mark.parametrize("pid", [11, 12, 21, 22, 31, 32, 41])
def test_the_card_and_next_6_show_step_11c_s_numbers(data, so, pid):
    """Expected next match (step 11c's next-gameweek tile: the sum of his rows), floor and ceiling (step 11c's 20
    matches), and the next 6 (step 11c's forecast columns of Week by week) for the same tables."""
    new = PL.page(data, pid, so)
    n = new["card"]["next"]
    rows = PLV.gameweek_rows(data, pid, data.made_for)
    assert n["xpts"] == float(rows["xpts"].sum()) and n["matches"] == len(rows) and n["gameweek"] == data.made_for
    m = PLV.matches_like_this(data, pid)["matches"][0]
    assert (n["low"], n["high"]) == (m["low"], m["high"])
    cols = old_weeks(data, pid, so)["columns"]
    fc = {c["gameweek"]: c["expected"] for c in cols if c["kind"] == "forecast"}
    cells = {c["gameweek"]: c["xpts"] for c in new["next6"]["cells"] if c["xpts"] is not None}
    assert cells == fc and new["next6"]["total"] == pytest.approx(sum(fc.values()))
    blank = [c["gameweek"] for c in cols if c["kind"] == "blank"]
    assert [c["gameweek"] for c in new["next6"]["cells"] if c["xpts"] is None] == blank
    assert new["card"]["confidence"] == PLV.confidence_line(data, pid)
    new_html = PLR.page(new)
    assert PLV.points(n["xpts"]) in new_html
    assert f"floor {PLV.outcome(n['low'])}" in new_html and f"ceiling {PLV.outcome(n['high'])}" in new_html


@pytest.mark.parametrize("pid", [11, 12, 21, 22, 31, 32, 41])
def test_points_vs_prediction_shows_step_11c_s_season(data, so, pid):
    """Scored and expected so far, the gap (step 11a's players row, step 11c's tiles), and each played week (step
    11c's Week by week)."""
    h, sf = PL.page(data, pid, so)["history"], PLV.season_part(so, pid)
    assert h["scored"] == sf["scored"] and h["gap"] == sf["vs_model"] and h["expected"] == sf["expected"]
    old = [(c["gameweek"], c["expected"], c["scored"]) for c in old_weeks(data, pid, so)["columns"]
           if c["kind"] == "played"]
    assert [(c["gameweek"], c["expected"], c["scored"]) for c in h["columns"] if c["kind"] == "played"] == old
    assert [c["gameweek"] for c in h["columns"] if c["kind"] == "empty"] == [5]  # GW5: left out (F40)
    html = PLR.history(h, "x", False)
    assert f"{PLV.points(h['scored'], 0)} scored · {PLV.points(h['expected'])} predicted" in html
    assert PLV.signed(h["gap"]) in html


def test_the_striker_s_season_by_hand(data, so):
    h = PL.page(data, 31, so)["history"]
    assert h["scored"] == STRIKER_SCORED and h["expected"] == STRIKER_EXPECTED  # GW5's 2 points: no forecast, out
    assert h["beat"] == 5 and h["weeks"] == 11  # 8 in the odd weeks beat 5
    assert PL.history_sentence(h) == "Beat the prediction in 5 of 11 weeks. Scale 0–15; bigger hauls sit at the top."


@pytest.mark.parametrize("pid", [11, 22, 31, 32])
def test_20_matches_shows_step_11c_s_dots_and_range(data, so, pid):
    new, old = PL.twenty(data, pid, so), PLV.matches_like_this(data, pid)
    assert len(new["matches"]) == len(old["matches"]) == 1
    a, b = new["matches"][0], old["matches"][0]
    assert a["dots"] == b["dots"] and sum(a["dots"].values()) == 20
    assert (a["low"], a["middle"], a["high"], a["xpts"]) == (b["low"], b["middle"], b["high"], b["xpts"])
    html = PLR.twenty(new)
    for k in ("hollow", "grey", "lime"):
        assert f"<b>{a['dots'][k]}</b>" in html or f"<b class='good'>{a['dots'][k]}</b>" in html
    assert html.count("<span class='pl-t ") == 20 + len(new["season"]["tiles"])


# Step 11c's minutes card: (chance column, points column) per bucket, in its order (full 90, 60-89, under 60, not at all)
OLD_BUCKETS = {"f90": ("p_90", "pts_90"), "f60": ("p_60_89", "pts_60_89"), "u60": ("p_1_59", "pts_1_59"),
               "no": ("p_0", None)}


@pytest.mark.parametrize("pid", [11, 12, 21, 22, 31, 32, 41])
def test_minutes_shows_step_11c_s_chances_and_points_per_bucket(data, pid):
    """Step 11c's minutes card read the four chances and the points per bucket from his first row of the next
    gameweek, and the expected minutes from step 3b's table."""
    m = PL.minutes_screen(data, pid, None)
    new = m["matches"][0]
    r = PLV.gameweek_rows(data, pid, data.made_for).iloc[0]
    old_by = {k: (float(r[c]), float(r[p]) if p else 0.0) for k, (c, p) in OLD_BUCKETS.items()}
    assert {b["kind"]: (b["chance"], b["points"]) for b in new["buckets"]} == old_by
    mins = data.minutes[(data.minutes["player_id"] == pid) & (data.minutes["gameweek"] == data.made_for)]
    assert m["expected_minutes"] == float(mins["expected_minutes"].iloc[0])
    # Chance × points, added up, is his expected points (step 3d's buckets)
    assert new["sum"] == pytest.approx(new["xpts"], abs=1e-9)


@pytest.mark.parametrize("pid", [11, 12, 21, 22, 31, 32, 41])
def test_the_build_up_shows_step_11c_s_parts_and_factors(data, pid):
    new, old = PL.build_up(data, pid, None), PLV.build_up(data, pid)
    assert [round(s["points"], 6) for s in new["steps"]] == [round(s["points"], 6) for s in old["steps"]]
    assert [(round(s["start"], 6), round(s["end"], 6)) for s in new["steps"]] == [
        (round(s["start"], 6), round(s["end"], 6)) for s in old["steps"]]
    assert new["total"] == old["total"] and new["fixture_factor"] == old["fixture_factor"]
    assert new["form_factor"] == old["form_factor"] and new["method"] == PLV.method_sentence(old)
    assert PR.factor(new["fixture_factor"]) in PLR.build("x", new)


# ---------- 2. the build-up: the season column and the waterfall's sum ----------

def test_the_season_column_is_step_11_1a_s_sums_over_weeks(data):
    parts = hand_parts()
    s = PL.season_row(parts, 31)
    assert s["weeks"] == 12 and s["gameweeks"] == list(range(1, 13))
    row = parts["season"].set_index("player_id").loc[31]
    for name in P.PARTS:
        assert s["per_week"][name] == pytest.approx(row[name] / row["weeks"])
    assert s["per_week"]["playing"] == pytest.approx(26 / 12)  # 2 a week, 4 in GW7's two matches
    assert s["per_week"]["goals"] == pytest.approx(24 / 12) and s["per_week"]["bonus"] == pytest.approx(6 / 12)
    assert s["total"] == pytest.approx(56 / 12)
    b = PL.build_up(data, 31, parts)
    by = {x["name"]: x for x in b["steps"]}
    assert by["goals"]["season"] == pytest.approx(2.0) and by["playing"]["season"] == pytest.approx(26 / 12)
    assert b["season_total"] == pytest.approx(56 / 12)
    html = PLR.build("Striker", b)
    assert "2.00</span>" in html and "4.67</span>" in html  # goals a week; the total a week (56 ÷ 12)
    assert b["one"]["season_gained"] == pytest.approx(56 / 12)  # no points lost: gained = the total
    assert "· 56 in 12" in html  # "A week this season · 56 in 12"


@pytest.mark.parametrize("pid", [11, 12, 21, 22, 31, 32, 41])
def test_the_waterfall_adds_up_to_the_expected_points(data, pid):
    b = PL.build_up(data, pid, hand_parts())
    parts = [s for s in b["steps"] if s["name"] != "other"]
    assert round(sum(s["points"] for s in parts), 2) == round(b["total"], 2)
    assert round(parts[-1]["end"], 2) == round(b["total"], 2)
    for a, c in zip(parts, parts[1:]):
        assert c["start"] == pytest.approx(a["end"])  # each bar starts where the last ended


def test_arrows_part_at_0_both_ways_points_lost_and_other(data):
    parts = hand_parts()
    b = PL.build_up(data, 31, parts)
    names = [s["name"] for s in b["steps"]]
    assert "saves" not in names  # 0 next match and 0 a week this season: left out
    by = {s["name"]: s for s in b["steps"]}
    assert by["goals"]["way"] == "up" and by["playing"]["way"] == "down"  # 2.00 > 1.37; 2.17 < 2.47
    assert PL.way(1.0, 1.0) == "" and PL.way(None, 1.0) == ""
    # Points lost are left out of "gained"; the biggest gap names its group
    assert b["one"]["next_gained"] == pytest.approx(b["total"] - by["points_lost"]["points"])
    assert b["gap"].startswith("Biggest gap: defence, 0.00 a week this season against ")
    other = PL.build_up(data, 22, parts)  # Cheap Mid: 1 point from an item the app does not know (F47)
    o = [s for s in other["steps"] if s["name"] == "other"]
    assert len(o) == 1 and o[0]["season"] == pytest.approx(1 / 12) and o[0]["points"] == 0.0
    html = PLR.build("Cheap Mid", other)
    assert ">Other<" in html and "not in the forecast" in html
    assert "Other: 0.08 a week, from an FPL item the app does not know yet." in other["small"]
    assert "Other" not in [s["part"] for s in b["steps"]]


def test_the_build_up_while_the_season_loads(data):
    b = PL.build_up(data, 31, None, parts_loading=True)
    assert b["season"] is None and all(s["season"] is None for s in b["steps"]) and b["parts_loading"]
    html = PLR.build("Striker", b)
    assert "The season figures are loading." in html
    assert b["gap"] == "No week this season yet: only next match shows."


def test_the_waterfall_numbers_sit_right_of_the_bar_or_left_of_its_start(data):
    b = PL.build_up(data, 31, hand_parts())
    b = {**b, "top": 8.0, "steps": [{**b["steps"][0], "start": 0.0, "end": 6.5, "points": 6.5}]}
    html = PLR.waterfall(b)
    assert "style='right:calc(100.0% + 5px)'>+6.50" in html  # ends past 75% of the scale: left of its start
    b["steps"][0].update(end=2.0, points=2.0)
    assert "style='left:calc(25.0% + 5px)'>+2.00" in PLR.waterfall(b)


# ---------- 3. lean decision 7's status words ----------

@pytest.mark.parametrize("c60,play,word", [(0.80, 0.95, "Nailed"), (0.795, 0.95, "Nailed"), (0.79, 0.95, "Likely"),
                                            (0.60, 0.9, "Likely"), (0.59, 0.9, "Rotation risk"),
                                            (0.0, 0.004, "Out"), (0.0, 0.0, "Out")])
def test_the_minutes_word(c60, play, word):
    assert PL.minutes_word(c60, play) == word


def set_minutes(d, pid, p0, p159, p6089, p90):
    p = d.projections
    p.loc[p["player_id"] == pid, ["p_0", "p_1_59", "p_60_89", "p_90"]] = [p0, p159, p6089, p90]
    return d


@pytest.mark.parametrize("probs,word,line", [
    ((0.05, 0.05, 0.30, 0.60), "Nailed", "90% chance of 60+ minutes in GW13"),
    ((0.10, 0.20, 0.30, 0.40), "Likely", "70% chance of 60+ minutes in GW13"),
    ((0.20, 0.30, 0.20, 0.30), "Rotation risk", "50% chance of 60+ minutes in GW13"),
    ((1.00, 0.00, 0.00, 0.00), "Out", "0% chance to play in GW13.")])
def test_the_minutes_row_by_word(data, so, probs, word, line):
    d = set_minutes(data, 31, *probs)
    r = PL.minutes_row(d, 31)
    assert (r["word"], r["line"]) == (word, line)
    html = PLR.rows([r])
    tone = {"Nailed": "good", "Likely": "good", "Rotation risk": "look", "Out": "bad"}[word]
    assert f"<span class='wl-word {tone}'><span class='wl-dot' aria-hidden='true'></span>{word}</span>" in html
    m = PL.minutes_screen(d, 31, None)["matches"][0]
    assert m["word"] == word  # the Minutes screen: the same word


@pytest.mark.parametrize("gap,avg,word", [(16.0, 6.0, "Hot"), (15.9, 6.0, "Normal"), (-4.0, 6.0, "Cold"),
                                          (-3.9, 6.0, "Normal"), (6.0, 6.0, "Normal"), (25.0, None, "Info")])
def test_the_form_word(gap, avg, word):
    assert PL.form_word(gap, avg) == word
    assert PL.WORDS[word] == {"Hot": PL.GOOD, "Cold": PL.BAD, "Normal": PL.MUTED, "Info": PL.MUTED}[word]


def test_the_form_row_s_words(so):
    season = PLV.season_part(so, 31)
    r = PL.form_row(season)
    gap, avg = season["vs_model"], season["starters_gap"]
    assert r["line"] == (f"{abs(PLV.whole(gap))} more points than predicted. Regulars average about "
                         f"{PLV.signed(avg)}.")
    assert r["word"] == PL.form_word(gap, avg)
    assert PL.form_row({**season, "vs_model": -1.0})["line"].startswith("1 fewer point than predicted.")
    assert PL.form_row({**season, "vs_model": 0.3})["line"].startswith("The same points as predicted")
    loading = PL.form_row(None)
    assert loading["word"] is None and "<span class='wl-word muted'>…</span>" in PLR.rows([loading])


def test_every_word_has_a_tone_and_the_hot_rule_is_week_s():
    assert PL.HOT == 10 and set(PL.WORDS) == {"Nailed", "Likely", "Rotation risk", "Out", "Hot", "Cold", "Normal", "Info"}
    assert all(PLR.TONES[t] for t in PL.WORDS.values())


# ---------- 4. chips and search ----------

def test_the_chips_keep_8_the_newest_first():
    h = []
    for pid in (1, 2, 3, 4, 5, 6, 7, 8, 9):
        h = PL.remember(h, pid)
    assert h == [9, 8, 7, 6, 5, 4, 3, 2]  # at most 8: the oldest went
    assert PL.remember(h, 5) == [5, 9, 8, 7, 6, 4, 3, 2]  # an earlier chip of his moves to the front
    assert PL.remember(["x", None, "3"], 3) == [3]


def test_the_chips_show_the_players_the_list_knows(data):
    cs = PL.chips(data, [31, 999, 12], 31)
    assert [(c["player_id"], c["name"], c["selected"]) for c in cs] == [(31, "Striker", True), (12, "Back", False)]
    html = PLR.chips(cs, lambda p: f"?section=players&player={p}")
    assert ("<a class='pl-chip on' href='?section=players&amp;player=31' aria-current='page'><span>Striker</span></a>"
            in html)
    assert "<a class='pl-chip' href='?section=players&amp;player=12'><span>Back</span></a>" in html
    assert "<nav class='pl-chips' aria-label='Players you opened'>" in html
    assert PLR.chips([], str) == ""


def test_a_chip_is_a_44_px_tap_and_a_36_px_pill():
    assert f"a.pl-chip {{ flex: none; display: flex; align-items: center; min-height: {S.TAP};" in S.PAGE_CSS
    assert "a.pl-chip span { display: flex; align-items: center; height: 36px;" in S.PAGE_CSS
    assert f"a.pl-chip.on span {{ background: {S.VIOLET_FILL};" in S.PAGE_CSS
    assert ".pl-chips { display: flex; gap: 6px; overflow-x: auto;" in S.PAGE_CSS  # its own sideways box


def test_the_search_finds_any_position(data):
    f = PL.search(data, "e")  # Keeper, Back? no; Striker, Sub? no: every name with an e
    names = [r["name"] for r in f["rows"]]
    assert names == sorted(names, key=str) and "Keeper" in names and "Striker" in names
    positions = {r["line"].split(" · ")[0] for r in f["rows"]}
    assert positions == {"GK", "MID", "FWD"}  # Keeper, Cheap Mid, Striker
    assert PL.search(data, "WALL")["rows"][0] == {"player_id": 41, "name": "Wall", "line": "DEF · LIV · £6.0m"}
    assert PL.search(data, "  ") == {"text": "", "rows": [], "more": 0}
    assert PL.search(data, "m", limit=2)["more"] == len(PL.search(data, "m")["rows"]) - 2
    none = PL.search(data, "zzz")
    assert none["rows"] == [] and "No player matches “zzz”." in PLR.found(none, str)


def test_the_search_lists_hidden_players_last_and_escapes():
    d = with_ranges(fake.projection_data(hidden={22: "Has joined <b>Getafe</b>"}))
    f = PL.search(d, "mid")
    assert [r["name"] for r in f["rows"]] == ["Mid <b>One</b>", "Cheap Mid"]
    assert f["rows"][1]["line"].endswith(" · hidden by FPL")
    html = PLR.found(f, lambda p: f"?section=players&player={p}")
    assert "Mid &lt;b&gt;One&lt;/b&gt;" in html and "<b>One</b>" not in html
    assert "href='?section=players&amp;player=22'" in html
    assert f"a.pl-hit {{ display: flex; flex-direction: column; justify-content: center; min-height: {S.TAP};" in (
        S.PAGE_CSS)


# ---------- 5. risk R4's line ----------

def test_r4_line_under_points_vs_prediction(data):
    h = PL.history(PLV.season_part(season_r4(), 31))
    assert h["source"] == R4
    html = PLR.history(h, "Striker", False)
    assert html.index("POINTS VS PREDICTION") < html.index("Beat the prediction") < html.index(R4)
    assert f"<p class='pl-src'>{R4}</p>" in html


def test_r4_line_names_left_out_and_rebuilt_gameweeks(so):
    h = PL.history(PLV.season_part(so, 31))
    assert h["source"] == ("Predicted: back-test for GW1–4, GW6–11 (in-sample), saved forecasts from GW12. GW5 is not "
                           "counted, on either side: no forecast was saved or made again. 1 of his gameweeks with "
                           "points has no forecast, so it is not counted on either side.")
    s = season_r4()
    s["weeks"].loc[s["weeks"]["gameweek"] == 13, "source"] = so_far.REBUILT
    assert PL.history(PLV.season_part(s, 31))["source"] == (
        "Predicted: back-test for GW1–12 (in-sample), forecasts made again after the deadline for GW13.")


# ---------- 6. the chart's rules ----------

def test_a_haul_over_15_sits_at_the_top_and_a_score_below_0_at_the_bottom(data):
    s = season_r4()
    s["weeks"].loc[s["weeks"]["gameweek"] == 3, "scored"] = 21.0
    s["weeks"].loc[s["weeks"]["gameweek"] == 4, "scored"] = -2.0
    s["players"] = so_far._players(s["weeks"], pd.DataFrame(columns=["player_id", "gameweek", "scored"]),
                                   pd.Series({31: 1031}))
    h = PL.history(PLV.season_part(s, 31))
    c3, c4 = h["columns"][2], h["columns"][3]
    assert c3["over"] and c3["haul"] and c4["under"] and h["below_zero"]
    html = PLR.column(c3, True)
    assert "<i class='pl-sd h' style='top:0.0px'></i>" in html and "<span class='pl-sc good'>21</span>" in html
    assert f"<i class='pl-sd' style='top:{PLR.PLOT:.1f}px'></i>" in PLR.column(c4, True)
    assert PL.history_sentence(h).endswith("A score below 0 sits at the bottom.")


def test_more_than_19_columns_label_every_5th_and_the_last():
    weeks = pd.DataFrame([{"player_id": 31, "code": 1031, "gameweek": g, "expected": 4.0, "scored": 4.0,
                           "xpts_p10": 0.0, "xpts_p90": 8.0, "minutes": 90.0, "source": so_far.BACKTEST,
                           "matches": 1} for g in range(1, 24)]).astype(so_far.WEEK_COLUMNS)
    players = so_far._players(weeks, pd.DataFrame(columns=["player_id", "gameweek", "scored"]), pd.Series({31: 1031}))
    s = {"weeks": weeks, "players": players, "summary": so_far._summary(list(range(1, 24)), set(range(1, 24)), 23,
                                                                          players)}
    h = PL.history(PLV.season_part(s, 31))
    assert not h["numbered"] and [c["gameweek"] for c in h["columns"] if c["label"]] == [1, 5, 10, 15, 20, 23]
    html = PLR.history(h, "Striker", False)
    assert "pl-cols dense" in html and "pl-sc" not in html


def test_the_middle_sentence_follows_step_11c_s_rule():
    assert PL.middle_sentence(4.8, 3) == "The expected 4.8 sits above the middle outcome: the hauls pull it up."
    assert PL.middle_sentence(2.5, 3) == "The expected 2.5 sits below the middle outcome: the blanks pull it down."
    assert PL.middle_sentence(3.02, 3) == "The expected 3.0 is close to the middle outcome, 3."
    assert PLV.SAME == 0.05


def test_this_season_s_tiles_and_the_share_in_20(so):
    t = PL.season_tiles(PLV.season_part(so, 31))
    assert t["hauls"] == 5 and t["weeks"] == 11 and t["in20"] == PLV.whole(20 * 5 / 11)  # 9
    assert PL.often_sentence(9, 7) == "More often than the 7 in 20 the forecast gives now."
    assert PL.often_sentence(5, 7) == "Less often than the 7 in 20 the forecast gives now."
    assert PL.often_sentence(7, 7) == "The same as the 7 in 20 the forecast gives now."
    html = PLR.season_tiles(t, False)
    assert "Hauled in <strong>5 of 11</strong> weeks" in html and "= 9 in 20" in html


def test_season_minutes_by_bucket_with_a_double_and_a_week_without_a_match():
    parts = hand_parts()
    s = PL.season_minutes(parts, 31)
    gw7 = [b for b in s["bars"] if b["gameweek"] == 7][0]
    assert gw7["minutes"] == 180 and gw7["matches"] == 2 and gw7["kind"] == "f90"
    assert s["counts"] == {"f90": 12, "f60": 0, "u60": 0, "no": 0} and s["sixty"] == 12
    sub = PL.season_minutes(parts, 32)
    assert [b["gameweek"] for b in sub["bars"]] == [g for g in range(1, 13) if g != 3]  # GW3: no match
    assert sub["counts"]["u60"] == 11
    assert PL.minutes_sentence(s, 0.9) == "Played 60+ in 12 of 12 weeks (100%). The model gives 90% for the next match."
    html = PLR.season_bars(s, False, PL.minutes_sentence(s, 0.9))
    assert "<b>12</b>full 90" in html and "A double gameweek: the minutes of both matches" in html


JUDGEMENT = re.compile(r"\b(great|good|bad|poor|excellent|strong|weak|elite|terrible|best|worst|lucky|unlucky|"
                       r"hot|cold|in form|out of form|must|avoid|bargain|steal|overpriced|underpriced)\b", re.I)


def test_no_free_judgement_word_on_the_lean_screens(data, so):
    """Step 11c's rule on the lean screens: no judgement word outside the written rules (lean decision 7's status
    words; the middle outcome: SAME; the two methods agree: AGREE). Moved from test_app_player.py (step 11c)."""
    parts = hand_parts()
    for pid in fake.PLAYERS:
        html = (PLR.page(PL.page(data, pid, so)) + PLR.twenty(PL.twenty(data, pid, so))
                + PLR.build_page(PL.build_screen(data, pid, parts)) + PLR.minutes(PL.minutes_screen(data, pid, parts)))
        text = words(html)
        for w in PL.WORDS:  # the status words, set by rule (capitals: a free "hot" in a sentence still fails)
            text = re.sub(rf"\b{re.escape(w)}\b", " ", text)
        assert not JUDGEMENT.search(text), (pid, JUDGEMENT.search(text))


# ---------- 7. double and blank gameweeks, hidden, unknown, flag, loading (edge cases D18, F44) ----------

def test_a_double_gameweek(so):
    d = with_ranges(fake.projection_data())
    d.made_for = 14  # clubs 1 and 4 play twice in GW14
    p = PL.page(d, 12, so)
    n = p["card"]["next"]
    assert n["matches"] == 2 and n["low"] is None and n["fixtures"] == "v FUL, at LIV"  # step 11c: FUL (H), LIV (A)
    assert n["xpts"] == float(PLV.gameweek_rows(d, 12, 14)["xpts"].sum())  # step 11c's tile: the sum
    assert "Double gameweek: 2 matches. No range for the sum." in PLR.page(p)
    assert p["next6"]["cells"][0]["matches"] == 2 and "<i>×2</i>" in PLR.next_six(p["next6"])
    assert p["rows"][0]["line"] == "80% chance of 60+ minutes in each of his 2 GW14 matches"
    t = PL.twenty(d, 12, so)
    assert len(t["matches"]) == 2 and "Double gameweek: 2 matches, one set each." in PLR.twenty(t)
    m = PL.minutes_screen(d, 12, None)
    assert len(m["matches"]) == 2 and "Expected minutes per match:" in PLR.minutes(m)
    b = PL.build_up(d, 12, None)
    assert b["matches"] == 2 and "The parts add up both." in PLR.build("Back", b)


def test_a_blank_gameweek(so):
    d = with_ranges(fake.projection_data())
    d.made_for = 15  # clubs 2 and 3: no match in GW15
    p = PL.page(d, 31, so)
    assert p["card"]["next"]["matches"] == 0 and p["card"]["next"]["xpts"] == 0.0
    assert "No match in GW15. Expected: 0." in PLR.page(p)
    assert p["rows"][0] == {"title": "Minutes", "line": "No match in GW15.", "word": "Info", "chance60": None}
    assert p["next6"]["cells"][0]["opponents"] == ["no match"] and "pl-hc blank" in PLR.next_six(p["next6"])
    assert PL.twenty(d, 31, so)["matches"] == [] and "No match in GW15." in PLR.twenty(PL.twenty(d, 31, so))
    x = PL.build_screen(d, 31, None)
    assert x["build"] is None and "No match in GW15. Expected: 0." in PLR.build_page(x)
    assert "No match in GW15." in PLR.minutes(PL.minutes_screen(d, 31, None))


def test_a_hidden_player(so):
    d = with_ranges(fake.projection_data(hidden={12: "Has joined <b>Getafe</b> on loan"}))
    p = PL.page(d, 12, so)
    assert p["hidden"] and p["next6"] is None and [r["title"] for r in p["rows"]] == ["Form"]
    assert p["history"] is not None
    html = PLR.page(p)
    assert "Hidden by FPL: Has joined &lt;b&gt;Getafe&lt;/b&gt; on loan" in html and "<b>Getafe" not in html
    assert "POINTS VS PREDICTION" in html and "NEXT 6" not in html and "expected · GW" not in html
    for screen in (PLR.twenty(PL.twenty(d, 12, so)), PLR.build_page(PL.build_screen(d, 12, None)),
                   PLR.minutes(PL.minutes_screen(d, 12, None))):
        assert "Back is hidden by FPL: Has joined &lt;b&gt;Getafe&lt;/b&gt; on loan. No forecast." in screen


def test_an_unknown_player(data, so):
    for fn in (lambda: PL.page(data, 999, so), lambda: PL.twenty(data, 999, so),
               lambda: PL.build_screen(data, 999, None), lambda: PL.minutes_screen(data, 999, None)):
        assert fn() is None
    html = PLR.unknown("record")
    assert "No player with this link." in html and "href='?section=record'>Go to Record</a>" in html


def test_the_flag_chip(data, so):
    p = data.players
    p.loc[p["player_id"] == 31, ["status", "chance_next", "news"]] = ["d", 75.0, "Knock - 75% chance of playing"]
    c = PL.page(data, 31, so)["card"]
    assert c["flag"] == "75%" and "<span class='pl-flag'>75%</span>" in PLR.card(c)
    assert f".pl-flag {{ font-size: 12px; font-weight: 700; padding: 2px 9px; border-radius: {S.R_PILL}; " in S.PAGE_CSS
    assert PL.page(data, 12, so)["card"]["flag"] == ""


def test_while_expected_so_far_loads_the_card_and_next_6_show(data):
    p = PL.page(data, 31, None)
    assert p["loading"] and p["history"] is None and p["card"]["next"] is not None and p["next6"] is not None
    html = PLR.page(p)
    assert PL.LOADING in html and "NEXT 6" in html and "Loading: about 30 seconds after new data." in html
    t = PL.twenty(data, 31, None)
    assert t["season"] is None and t["often"] == "" and PL.LOADING in PLR.twenty(t)


def test_the_card_s_line_and_the_range_labels(data, so):
    c = PL.page(data, 31, so)["card"]
    assert c["line"] == "FWD · Fulham · £9.0m · owned by 30%" and c["initials"] == "ST"
    assert c["next"]["fixtures"] == "v LIV" and c["next"]["scale"] == (0.0, 15.0)
    html = PLR.card(c)
    assert "<b>5.5</b><span>expected · GW13 v LIV</span>" in html
    assert "<span class='pl-rl' style='left:6.7%'>floor 1</span>" in html  # far apart: under their ends
    near = PLR.range_bar(2.0, 3.0, 2.5, (0, 15))
    assert "<p class='pl-rline'>floor 2 · ceiling 3</p>" in near  # close: in one line under the bar


def test_the_page_holds_no_colour_value_outside_heat_cells_and_escapes(data, so):
    html = PLR.page(PL.page(data, 21, so)) + PLR.twenty(PL.twenty(data, 21, so)) + PLR.build(
        "Mid", PL.build_up(data, 21, hand_parts())) + PLR.minutes(PL.minutes_screen(data, 21, hand_parts()))
    assert "Mid &lt;b&gt;One&lt;/b&gt;" in html and "<b>One</b>" not in html
    rest = re.sub(r"style='background:#[0-9A-Fa-f]{6};color:#[0-9A-Fa-f]{6}'", "", html)  # the heat cells (style.py)
    assert not re.search(r"#[0-9A-Fa-f]{6}\b", rest)


# ---------- 8. the page and the Advanced screens in the app ----------

@pytest.fixture
def lean_page(page, monkeypatch):
    """The whole app with the fake world, ranges, hand-made expected so far and season points by part."""
    monkeypatch.setattr(sources, "projection_data", lambda *a, **k: with_ranges(fake.projection_data()))
    monkeypatch.setattr(sources, "season_so_far", lambda *a, **k: season_tables())
    monkeypatch.setattr(sources, "season_so_far_key", lambda *a, **k: "so-test")
    monkeypatch.setattr(sources, "season_parts", lambda *a, **k: hand_parts())
    monkeypatch.setattr(sources, "season_parts_key", lambda *a, **k: "parts-test")


def settle(at: AppTest) -> AppTest:
    run(at)
    time.sleep(0.3)  # the background tables: a thread (instant here)
    return run(at)


def open_address(link: str) -> AppTest:
    from app import nav
    at = AppTest.from_file(APP, default_timeout=30)
    for name, value in nav.address(link).items():
        at.query_params[name] = value
    return settle(at)


def page_words(at: AppTest) -> str:
    return re.sub(r"<style>.*?</style>", "", texts(at), flags=re.S) + "\n".join(e.value for e in at.error)


def test_the_page_shows_the_lean_screen(lean_page):
    at = open_address("?section=players&player=31")
    w = page_words(at)
    for part in ("Striker", "FWD · Fulham · £9.0m · owned by 30%", "expected · GW13 v LIV", "NEXT 6",
                 "POINTS VS PREDICTION", "Beat the prediction in 5 of 11 weeks.", "WHAT’S BEHIND IT",
                 "90% chance of 60+ minutes in GW13", "Nailed", "Regulars average about"):
        assert part in w, part
    assert "Predicted: back-test for GW1–4, GW6–11 (in-sample), saved forecasts from GW12." in w  # R4
    for gone in ("His season", "Week by week", "Top forwards", "How the 5.5 builds up", "Minutes · GW13"):
        assert gone not in w, gone  # step 11c's cards moved to Advanced or went (decision 4)
    adv = nav_html(at, "player_adv")
    assert re.findall(r"<a href='([^']+)'>([^<]+)</a>", adv) == [
        ("?section=advanced&screen=twenty-matches&player=31", "20 matches"),
        ("?section=advanced&screen=build-up&player=31", "build-up"),
        ("?section=advanced&screen=minutes&player=31", "minutes")]
    assert "aria-current='page'><span>Striker</span>" in nav_html(at, "player_chips")
    assert selected_tab(at) == "players"


def test_a_search_and_a_chip_swap_the_player_in_place(lean_page):
    at = open_address("?section=players&player=31")
    at.text_input(key=S.PLAYER_SEARCH_KEY).input("keep").run()
    found = nav_html(at, "player_found")
    assert "<a class='pl-hit' href='?section=players&amp;player=11'><span class='pl-hn'>Keeper</span>" in found
    follow(at, "?section=players&player=11")  # the result's link (the tap handler sets the address)
    assert "GK · Arsenal" in page_words(at) and at.text_input(key=S.PLAYER_SEARCH_KEY).value == ""
    chips = re.findall(r"<span>(\w+)</span></a>", nav_html(at, "player_chips"))
    assert chips == ["Keeper", "Striker"]  # the newest first
    assert "player=31'><span>Striker</span>" in nav_html(at, "player_chips")
    follow(at, "?section=players&player=31")  # a tap on the Striker chip
    assert re.findall(r"<span>(\w+)</span></a>", nav_html(at, "player_chips")) == ["Striker", "Keeper"]


def test_the_three_advanced_screens_open_from_the_row(lean_page):
    at = open_address("?section=advanced&screen=twenty-matches&player=31")
    w = page_words(at)
    assert "ADVANCED · PLAYER" in w and "20 matches like this one" in w and PL.FRAME_LINES["twenty-matches"] in w
    assert "FLOOR, MIDDLE, CEILING" in w and "THIS SEASON SO FAR" in w and "= 9 in 20" in w
    assert "aria-current='page'><span>Striker</span>" in nav_html(at, "player_chips")
    follow(at, "?section=advanced&screen=build-up&player=31")
    settle(at)
    w = page_words(at)
    assert "How the points build up" in w and "IN ONE LINE" in w and "Biggest gap: defence" in w
    assert "· 56 in 12" in w and "FIXTURE AND FORM" in w
    follow(at, "?section=advanced&screen=minutes&player=31")
    settle(at)
    w = page_words(at)
    assert "Chance × points, added up" in w and "THIS SEASON" in w
    assert "Played 60+ in 12 of 12 weeks (100%). The model gives 90% for the next match." in w
    assert selected_tab(at) == "advanced"


def test_an_advanced_screen_without_a_player_takes_the_newest_chip(lean_page):
    at = open_address("?section=advanced&screen=minutes")
    assert "Pick a player: search above, or open one from Players." in page_words(at)
    follow(at, "?section=players&player=41")
    follow(at, "?section=advanced")  # the index shows no chips: the list stays (its own session key)
    follow(at, "?section=advanced&screen=minutes")
    settle(at)
    assert "Wall" in page_words(at) and "Chance × points, added up" in page_words(at)


def test_the_advanced_index_shows_the_player_card_with_three_rows(lean_page):
    at = open_address("?section=advanced")
    html = nav_html(at, "advanced")
    assert "<p class='albl'>PLAYER</p><span class='acount'>3 screens</span>" in html
    for s in ("twenty-matches", "build-up", "minutes"):
        assert f"href='?section=advanced&screen={s}'>{ADV.find(s).title}<span class='chev'" in html


def test_unknown_players_in_the_app(lean_page):
    for link in ("?section=players&player=999", "?section=advanced&screen=minutes&player=999"):
        assert "No player with this link." in page_words(open_address(link))


def test_a_hidden_player_in_the_app(lean_page, monkeypatch):
    monkeypatch.setattr(sources, "projection_data",
                        lambda *a, **k: with_ranges(fake.projection_data(hidden={12: "Has joined Getafe on loan"})))
    w = page_words(open_address("?section=players&player=12"))
    assert "Hidden by FPL: Has joined Getafe on loan" in w and "POINTS VS PREDICTION" in w and "NEXT 6" not in w


def broken(*a, **k):
    raise OSError("disk gone")


def test_a_failed_season_parts_read_shows_a_message_and_the_rest(lean_page, monkeypatch):
    monkeypatch.setattr(sources, "season_parts", broken)
    w = page_words(open_address("?section=advanced&screen=build-up&player=31"))
    assert "The season's points by part did not load. The page shows the rest. Details: OSError: disk gone" in w
    assert "Goals" in w and "The season figures are loading." not in w


def test_a_failed_expected_so_far_shows_a_message_and_the_card(lean_page, monkeypatch):
    monkeypatch.setattr(sources, "season_so_far", broken)
    w = page_words(open_address("?section=players&player=31"))
    assert "Expected so far did not load. The page shows the rest. Details: OSError: disk gone" in w
    assert "NEXT 6" in w and "expected · GW13 v LIV" in w


def test_season_parts_is_step_11_1a_s_read(tmp_path, monkeypatch):
    """sources.season_parts gives step 11.1a's table, its season sums and step 2's minutes; the key follows the files."""
    seen = {}

    def read(data_dir=None, **k):
        seen["dir"] = data_dir
        return P.Parts(table=hand_parts()["table"], unknown=pd.DataFrame(), minutes=hand_parts()["minutes"])
    monkeypatch.setattr(P, "read", read)
    out = sources.season_parts(tmp_path)
    assert seen["dir"] == tmp_path and set(out) == {"table", "season", "minutes"}
    assert out["season"].set_index("player_id").loc[31, "weeks"] == 12
    assert sources.season_parts_key(tmp_path).startswith("parts-")
    assert np.isclose(out["season"]["total"].astype(float).sum(), hand_parts()["season"]["total"].astype(float).sum())
