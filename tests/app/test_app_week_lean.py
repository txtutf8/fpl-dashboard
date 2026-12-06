"""Step 11.1d: Week lean (app/week_lean.py, app/week_lean_render.py) and the Advanced screen "The call: 10 runs".

Hand-made squads and the fake team ID only (tests/team/fake_fpl.py): no real team ID anywhere.
1. Same numbers: the lean parts show step 11d's numbers (week_view.py) on the same tables: the gain, N of 10, each
   swap's gain, the captain's count, last week's points and forecast, the lineup's numbers. Commit 1 of the step
   checked them against step 11d's old cards too, before they were deleted.
2. Lean decision 7's status words, one test per word (Hold and Check included; edge case E49).
3. The call: 10 runs: the runs, the margin rows from a hand-made config/optimizer.json, the split bar adds up to the
   gain, the captain's tiles.
4. Risk R18's two lines on Week and on The call: 10 runs; risk R4's line on the Season view.
5. The page: Week with the fake team, the views, the Advanced row, the call screen, no team ID.
"""

from __future__ import annotations

import base64
import json
import re
import sys
from dataclasses import replace
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fake_pitch  # noqa: E402
from app import advanced as ADV  # noqa: E402
from app import freshness  # noqa: E402
from app import advice_view as AV  # noqa: E402
from app import player_view as PV  # noqa: E402
from app import style as S  # noqa: E402
from app import week_lean as WL  # noqa: E402
from app import week_lean_render as WLR  # noqa: E402
from app import week_render as WR  # noqa: E402
from app import week_view as WV  # noqa: E402
from src.fpl import live as L  # noqa: E402
from src.fpl import optimizer as O  # noqa: E402
from src.fpl import team as T  # noqa: E402
from src.fpl.optimizer import plan as PL  # noqa: E402
from src.fpl.optimizer import runs as RU  # noqa: E402
from test_app_advice import REAL_FETCH, SETTINGS, pitch_page, with_secret, world  # noqa: E402,F401
from test_app_page import APP, follow, page, run, texts  # noqa: E402,F401
from test_app_projected import projected  # noqa: E402
from test_app_team import page_dump  # noqa: E402
from test_app_week import (DEADLINES, HOLD, gw12_live, gw12_projection, held, moved, so_far,  # noqa: E402,F401
                           week_page)

R18 = ["Settings not yet tested.", "Moves made since the GW12 deadline are not counted."]


def numbers(html: str) -> list[str]:
    """The number at the right of each row of a lineup (step 11d's .lr rows, the lean .wl-tr rows), as text."""
    return [re.sub(r"<[^>]+>", "", x) for x in re.findall(r"<b>(.*?)</b></div>", html)]


def lime_bars(html: str) -> int:
    return html.count("class='cr-bar up'")


def ring_svg(html: str) -> str:
    data = re.search(r"src='data:image/svg\+xml;base64,([^']+)'", html).group(1)
    return base64.b64decode(data).decode("utf-8")


# ---------- 1. same numbers: step 11d's numbers (week_view.py) on the lean parts ----------
# Commit 1 of step 11.1d drew step 11d's old cards and the lean parts from the same tables and checked the same
# numbers on both. Then the old cards were deleted. These tests keep each lean number tied to its source in
# week_view.py and step 6's plan.

def shown(v: dict, view: str) -> list[str]:
    """Each row's number as step 11d's view gives it: the forecast, the points (– before his match), the gap."""
    if view == "forecast":
        return [PV.points(r["expected"]) for r in v["rows"]]
    if view == "result":
        return [str(r["scored"]) if r["state"] not in (L.NO_MATCH, L.NOT_STARTED) else "–" for r in v["rows"]]
    return [WV.signed(r["gap"], 0) if r["counted"] else "–" for r in v["rows"]]


def test_same_numbers_the_ring_and_the_runs_are_the_deciding_plans(moved, held):
    """The gain and N of 10: the candidate whose runs decide (step 11d's decision) on the ring and the runs card."""
    for mine, data, plan in ((moved[0], moved[1], moved[3]), held):
        cand, _ = WV.decision(plan)
        ring = WL.ring(plan, data)
        assert (ring["n"], ring["gain"]) == (cand.better_in, pytest.approx(cand.gain))
        assert cand.better_in == RU.above(cand.runs)
        new_html = WLR.call(ring)
        assert f"{ring['n']} of 10</strong> runs come out ahead" in new_html
        assert f">{WV.signed(ring['gain'], 0)}</span>" in new_html
        assert ring["headline"] == WV.headline(plan, data)
        card = WL.call_screen(plan, data, mine, None)["runs"]
        assert card["values"] == sorted(float(x) for x in cand.runs) and card["n"] == cand.better_in
        assert card["average"] == pytest.approx(cand.gain)
        assert lime_bars(WLR.runs_card(card)) == card["n"]


def test_same_numbers_each_swap(moved):
    """Each swap: the in player's points, the out player's, the gain (step 11d's swaps)."""
    mine, data, _, plan = moved
    old = WV.swaps(plan, data)
    gws = [w.gameweek for w in plan.weeks]
    c = WL.cards(plan, data)
    assert [(m["player_id"], m["out_id"]) for m in c["moves"]] == [(r["in_id"], r["out_id"]) for r in old["rows"]]
    new_html = WLR.cards(c)
    for m, r in zip(c["moves"], old["rows"]):
        assert (m["points"], m["out_points"], m["gain"]) == (r["in_pts"], r["out_pts"], r["gain"])
        assert r["in_pts"] == pytest.approx(WV.projected_sum(data, r["in_id"], gws))
        for text in (PV.points(r["in_pts"]), PV.points(r["out_pts"]), escape(WV.signed(r["gain"]))):
            assert text in new_html, text
    parts = WL.split(plan, data)["parts"]
    assert {p["label"]: p["value"] for p in parts if p["kind"] == "swap"} == {
        f"{r['in']} for {r['out']}": r["gain"] for r in old["rows"]}


@pytest.mark.parametrize("share", [0.85, 0.69, 0.5, 0.35])
def test_same_numbers_the_captains_count(moved, share):
    mine, data, _, plan = moved
    p = replace(plan, captain_share=share)
    old = WV.captain(p, data)
    block = WL.captain_block(p, data)
    assert block["n"] == old["n"] == WL.captain(p, data)["n"] == p.captain_better_in
    new_html = WLR.captain(block)
    assert new_html.count("class='cr-t on'") == old["n"] and new_html.count("class='cr-t'") == 10 - old["n"]
    for x in (old["captain_xpts"], old["vice_xpts"]):
        assert PV.points(x) in new_html
    assert old["captain_xpts"] == pytest.approx(plan.xpts[201])


@pytest.mark.parametrize("live", [True, False])
def test_same_numbers_last_weeks_points_and_forecast(live):
    """The pill and step 11d's card (kept: a tap on the pill opens it): the same points and the same comparison
    (step 4.5.1's numbers)."""
    fixtures = None
    if not live:
        import fake_live
        fixtures = [{**f, "started": True, "finished_provisional": True, "finished": True} for f in fake_live.FIXTURES]
    p, s = projected(fixtures=fixtures) if fixtures else projected()
    r = WV.team_result(s, p, {}, live=live, average=None if live else (48, True))
    old_html = WR.result(r)
    pill = WL.pill(r)
    assert pill["points"] == r["points"] == s.points and f">{r['points']}</b>" in old_html
    whole = r["compare"]["whole"]
    assert pill["how"] == (f"{abs(whole)} above the forecast" if whole > 0 else f"{abs(whole)} below the forecast"
                           if whole < 0 else "the same as the forecast")
    assert str(abs(whole)) in WV.result_words(r)  # the card's words give the same whole points
    assert pill["gameweek"] == f"GW{s.gameweek}" + (" so far" if live else "")
    new_html = WLR.pill(pill, old_html)
    assert f"{r['points']} pts</strong>" in new_html and old_html in new_html  # a tap opens the same card


def test_same_numbers_the_lineup_in_three_views(moved):
    """The 11's numbers in each view: step 11d's view rows and the lean rows."""
    mine, data, _, plan = moved
    views = {"forecast": WV.forecast_view(plan, data),
             "result": WV.result_view(plan, data, WV.result_inputs(gw12_live(), gw12_projection(), data), False),
             "season": WV.season_view(plan, data, so_far({201: 12.0, 113: -6.0}))}
    for view, v in views.items():
        new_html = WLR.team(v, view, WL.team_line(v, view), WL.team_notes(v, view, plan, None))
        assert numbers(new_html) == shown(v, view) and len(numbers(new_html)) == 11, view
    f = views["forecast"]
    line = WL.team_line(f, "forecast")
    assert line["value"] == PV.points(f["total"]) and f["times"] in line["label"]
    res = views["result"]
    inside = WL.team_line(res, "result")
    assert f"Inside the range the model gave before the match: {inside['inside']} of {inside['of']}." in res["lines"]
    season = views["season"]
    line = WL.team_line(season, "season")
    assert f"This XI so far: {line['label'].split(': ')[1]}, {line['value']}." == season["lines"][0]


# ---------- 2. lean decision 7: the status words ----------

def test_transfers_good_for_a_move_and_a_saved_transfer(moved):
    mine, data, _, plan = moved
    t = WL.transfers(plan, data)
    total = sum(r["gain"] for r in WV.swaps(plan, data)["rows"])
    assert (t["word"], t["tone"]) == ("Good", WL.GOOD)
    assert t["line"] == f"2 of 5 free, no hit · swaps {WV.signed(total)} over 6 GWs"
    gains = np.array([-1.0] * 3 + [2.0] * 6 + [3.0])
    chosen = PL.Candidate(((), ((104, 204),), (), (), (), ()), float(gains.mean()), float((gains > 0).mean()), 0,
                          runs=RU.runs(gains))
    saving = replace(plan, status=PL.SAVE, chosen=chosen, weeks=[replace(plan.weeks[0], moves=())] + plan.weeks[1:],
                     chips=None)
    t = WL.transfers(saving, data)
    assert t["word"] == "Good" and t["line"] == f"Save your 5 free transfers · the plan {WV.signed(chosen.gain)} over 6 GWs"
    r = WL.ring(saving, data)
    assert r["n"] == 7 and r["passes"] and not r["below"]


def test_transfers_hold(held, moved):
    mine, data, plan = held
    t = WL.transfers(plan, data)
    assert (t["word"], t["tone"]) == ("Hold", WL.MUTED)
    assert t["line"] == f"No plan passes the margin · best plan {WV.signed(plan.best.gain)}, {plan.best.better_in} of 10"
    r = WL.ring(plan, data)
    assert not r["passes"] and r["below"] == "Below the margin, so hold."
    assert S.FAINT in ring_svg(WLR.call(r)) and S.GOOD not in ring_svg(WLR.call(r)).split("<circle")[-1]
    broke = T.Team(mine.last_gameweek, mine.squad_gameweek, None, mine.squad.assign(selling_price=3.0), 0.0, None,
                   mine.free_transfers, mine.chips)
    none = AV.build(broke, data, SETTINGS)
    assert none.status == PL.NO_MOVE and WL.transfers(none, data)["word"] == "Hold"
    assert WL.ring(none, data)["n"] is None and "No plan was judged" in WL.ring(none, data)["alt"]


@pytest.mark.parametrize("share, n, word", [(0.85, 8, "Clear"), (0.7, 7, "Clear"), (0.69, 6, "Coin flip"),
                                            (0.5, 5, "Coin flip"), (0.4, 4, "Coin flip"), (0.35, 3, "Check"),
                                            (0.0, 0, "Check")])
def test_the_captain_word(moved, share, n, word):
    """Clear at 7 or more, Coin flip at 4 to 6, Check at 3 or fewer (edge case E49: the captain wins 3 runs or fewer,
    so the words say who wins more runs and who has more expected)."""
    mine, data, _, plan = moved
    c = WL.captain(replace(plan, captain_share=share), data)
    assert (c["n"], c["word"], c["tone"]) == (n, word, WL.WORDS[word])
    lines = {"Clear": f"Star Mid over Striker A in {n} of 10 runs",
             "Coin flip": ("Star Mid or Striker A: 5 of 10 runs each" if n == 5
                           else f"Star Mid or Striker A: Star Mid in {n} of 10 runs"),
             "Check": "Striker A wins more runs; Star Mid has more expected"}
    assert c["line"] == lines[word]
    block = WL.captain_block(replace(plan, captain_share=share), data)
    assert block["word"] == word and block["sentence"].startswith(f"Star Mid scores at least as much as Striker A in "
                                                                  f"{n} of 10 runs.")


def test_the_flags_word(moved):
    """Check: a flagged player starts. Covered: every flagged player is on the bench or sold. None: nobody."""
    mine, data, _, plan = moved
    f = WL.flags(mine, plan, data)
    assert (f["word"], f["line"]) == ("Check", "Back C 75%, starts") if 105 in plan.lineup.starters else True
    assert f["word"] == ("Check" if 105 in plan.lineup.starters else "Covered")
    bench = [p for p in plan.lineup.bench if p != plan.lineup.bench[0]][0]
    name = WV.names_of(data)[bench]
    on_bench = replace(data, players=fake_pitch.players(flags={bench: ("d", 75, "Knee"), 104: ("i", 0, "Out")}))
    f = WL.flags(mine, plan, on_bench)
    assert f["word"] == "Covered" and f["tone"] == WL.GOOD
    assert f["line"] == f"{name} 75%, on your bench; Back B 0%, sold this week"
    nobody = replace(data, players=fake_pitch.players(flags={}))
    f = WL.flags(mine, plan, nobody)
    assert (f["word"], f["line"], f["tone"]) == ("None", "Nobody in your 15 is flagged", WL.MUTED)
    html = WLR.status(WL.status_rows(mine, plan, data))
    assert html.count("class='wl-srow'") == 3 and "WHAT&#x27;S BEHIND IT" in html


def test_every_word_has_one_tone():
    assert set(WL.WORDS.values()) <= {WL.GOOD, WL.LOOK, WL.BAD, WL.MUTED}
    for word, tone in WL.WORDS.items():
        html = WLR.word(word)
        assert f"class='wl-word {WLR.TONES[tone]}'" in html and html.endswith(f"{escape(word)}</span>")


# ---------- the move cards, the ring, your team ----------

def test_the_move_cards(moved):
    mine, data, _, plan = moved
    c = WL.cards(plan, data)
    assert [m["name"] for m in c["moves"]] == ["Club 1 Def", "Star Mid"] and c["span"] == "GW13–18"
    assert [m["initials"] for m in c["moves"]] == ["C1", "SM"]
    assert all(m["fixture"].startswith(("at ", "v ")) for m in c["moves"])
    html = WLR.cards(c)
    assert html.count("class='wl-buy'>BUY") == 2 and "pts GW13–18" in html
    assert "href='?section=week&player=201'" in html and "href='?section=week&player=111'" in html
    assert WL.cards(replace(plan, status=PL.HOLD), data)["moves"] == []  # a hold: no move card
    assert WL.initials("Gibbs-White") == "GW" and WL.initials("Mac Allister") == "MA" and WL.initials("Haaland") == "HA"


def test_the_ring_fills_to_n_of_10(moved):
    mine, data, _, plan = moved
    r = WL.ring(plan, data)
    svg = ring_svg(WLR.call(r))
    arc = re.search(r"stroke='([^']+)' stroke-width='11' stroke-linecap='round' stroke-dasharray='([\d.]+) ([\d.]+)'",
                    svg)
    assert arc.group(1) == S.GOOD and r["passes"]
    assert float(arc.group(2)) / float(arc.group(3)) == pytest.approx(r["n"] / 10, abs=0.001)
    assert r["sub"] == "pts · 6 GWs" and r["centre"] == WV.signed(r["gain"], 0)
    assert "<svg" not in WLR.call(r)  # st.html keeps no inline svg: the ring is an image


def test_the_team_head_and_the_switch_labels(moved):
    mine, data, _, plan = moved
    assert WL.team_head(plan) == f"{WV.formation(plan)} · after the moves"
    assert WL.view_labels(13, 12, False) == {"forecast": "GW13", "result": "GW12 result", "season": "Season"}
    assert WL.view_labels(13, 12, True)["result"] == "GW12 so far"


def test_a_double_and_a_blank_gameweek_in_your_team(moved):
    """Edge case D19: a double gameweek shows "2 matches" under the name; a blank shows "no match" and 0."""
    mine, data, _, plan = moved
    v14 = WV.forecast_view(plan, replace(data, made_for=14))
    html = WLR.team(v14, "forecast", WL.team_line(v14, "forecast"), [])
    assert "<span class='wl-tnote'>2 matches</span>" in html
    v15 = WV.forecast_view(plan, replace(data, made_for=15))
    html = WLR.team(v15, "forecast", WL.team_line(v15, "forecast"), [])
    star = html.split("player=201'")[1].split("class='wl-tr'")[0]
    assert "<span class='wl-tnote'>no match</span>" in star and "<b>0.0</b>" in star


def test_the_result_view_during_a_live_gameweek(moved):
    mine, data, _, plan = moved
    v = WV.result_view(plan, data, WV.result_inputs(gw12_live(finished=False), gw12_projection(), data), live=True)
    html = WLR.team(v, "result", WL.team_line(v, "result"), WL.team_notes(v, "result", plan, None))
    star = html.split("player=201'")[1].split("class='wl-tr'")[0]
    assert "class='sd" not in star and "<b>–</b>" in star and L.NOT_STARTED in star
    assert "Provisional: FPL&#x27;s live points." in html


def test_r4s_line_on_the_season_view(moved):
    mine, data, _, plan = moved
    so = so_far({201: 12.0})
    v = WV.season_view(plan, data, so)
    lines = WL.team_notes(v, "season", plan, so)
    assert lines == ["Expected: back-test to GW11 (in-sample), saved forecasts after."]
    assert escape(lines[0]) in WLR.team(v, "season", WL.team_line(v, "season"), lines)
    assert WL.team_notes(WV.season_view(plan, data, None), "season", plan, None) == []  # still loading


# ---------- 3. The call: 10 runs ----------

def test_the_runs_card_and_its_sentence(moved):
    mine, data, _, plan = moved
    d = WL.call_screen(plan, data, mine, None)
    r = d["runs"]
    assert r["n"] == r["ahead"] == sum(x > 0 for x in r["values"]) == plan.chosen.this_week.better_in
    html = WLR.runs_card(r)
    assert lime_bars(html) == r["n"] and html.count("class='cr-bar dn'") == 10 - r["n"]
    assert f"{r['n']} of 10</p>" in html and escape(r["sentence"]) in html
    assert WL.runs_sentence([-9, -4, -1, 12, 20, 27, 33, 40, 46, 56], 7) == (
        "The worst run loses 9 points, the best wins 56. 3 runs lose points; the other 7 win 12 or more.")
    assert WL.runs_sentence([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 10) == (
        "The worst run wins 1, the best wins 10. All 10 runs win 1 or more.")
    assert WL.runs_sentence([0, 1, 2, 3, 4, 5, 6, 7, 8, 9], 9) == (
        "The worst run gains nothing, the best wins 9. 1 run gains nothing; the other 9 win 1 or more.")
    assert d["lead"] == ("We play GW13 to GW18 ten times, with the moves and without them. Each bar is one run: the "
                         "points the moves win or lose.")


def test_the_margin_rows_read_a_hand_made_settings_file(tmp_path):
    """WHY IT PASSED: every number comes from config/optimizer.json, here a hand-made one (6 of 10, +1.5; with a hit
    9 of 10, +3.0)."""
    raw = json.loads((Path(__file__).resolve().parents[2] / "config" / "optimizer.json").read_text())
    raw.update(min_share=0.6, min_gain=1.5, hit_min_share=0.9, hit_min_gain=3.0)
    path = tmp_path / "optimizer.json"
    path.write_text(json.dumps(raw))
    mine, data, _, plan = world(settings=O.load_settings(path))
    assert plan.status == PL.MOVE and plan.settings["min_share"] == 0.6
    d = WL.deciding(plan)
    rows = {r["title"]: r for r in WL.margin_rows(plan)}
    assert rows["Ahead"]["line"] == "The margin needs 6 of 10" and rows["Ahead"]["word"] == "Passed"
    assert rows["Ahead"]["value"] == f"in {d['n']} of 10"
    assert rows["Gain"]["line"] == "The margin needs +1.5 over 6 gameweeks" and rows["Gain"]["word"] == "Passed"
    assert rows["No hit"]["line"] == "A −4 would need 9 of 10 and +3.0 after the hit"
    assert rows["No hit"]["word"] == "Not used"
    html = WLR.margin("WHY IT PASSED", WL.margin_rows(plan), WV.r18_lines(mine))
    assert html.count("class='wl-srow cr-mrow'") == len(rows) and "Passed</span>" in html


def test_the_margin_rows_with_a_hit_and_on_a_hold(moved, held):
    mine, data, _, plan = moved
    runs = RU.runs(np.array([-2.0] + [3.0] * 9))
    hit = PL.Candidate(plan.chosen.weeks, 5.0, 0.9, 4, runs=runs)
    with_hit = replace(plan, chosen=hit)
    rows = {r["title"]: r for r in WL.margin_rows(with_hit)}
    assert rows["Ahead"]["line"] == "With a hit, the margin needs 8 of 10" and rows["Ahead"]["word"] == "Passed"
    assert rows["Gain"]["line"] == "With a hit, the margin needs +2.0 after the hit"
    assert rows["A −4 hit"]["line"] == "Without a hit the margin needs 7 of 10 and +1.0 over 6 gameweeks"
    assert rows["A −4 hit"]["word"] == "Not used"
    _, data, hold = held
    rows = WL.margin_rows(hold)
    assert {r["word"] for r in rows if r["title"] in ("Ahead", "Gain")} >= {"Failed"}
    assert rows[1]["line"] == "The margin needs +1000.0 over 6 gameweeks" and rows[1]["word"] == "Failed"
    assert WL.call_screen(hold, data, mine, None)["margin_title"] == "WHY IT HOLDS"


def test_the_split_bar_adds_up_to_the_gain(moved):
    mine, data, _, plan = moved
    s = WL.split(plan, data)
    d = WL.deciding(plan)
    assert sum(p["value"] for p in s["parts"]) == pytest.approx(d["gain"])  # never a guess: the rest is the gap
    assert [p["kind"] for p in s["parts"]] == ["swap", "swap", "rest"]
    assert s["parts"][0]["value"] >= s["parts"][1]["value"]  # the larger swap first
    assert s["parts"][-1]["label"] == "Star Mid's armband, and the rest"  # the captain is bought this week
    assert s["title"] == f"WHERE THE {WV.signed(d['gain'], 0)} COMES FROM"
    html = WLR.split(s, "")
    assert html.count("class='cr-seg ") == 3 and html.count("class='cr-prow'") == 3
    widths = [float(w) for w in re.findall(r"class='cr-seg [a-z]+' style='width:([\d.]+)%'", html)]
    assert sum(widths) == pytest.approx(100.0, abs=0.2)
    assert WL.split(replace(plan, status=PL.HOLD), data) is None


def test_the_running_hot_sentence_uses_step_11ds_rule(moved):
    mine, data, _, plan = moved
    assert WL.hot_sentence(plan, data, so_far({104: 13.0})) == (
        "Running hot: Back B 13 points above the model so far. Regular starters sit +3 on average.")
    assert WL.hot_sentence(plan, data, so_far({104: 12.9})) == ""  # 9.9 above the starters: not hot
    both = WL.hot_sentence(plan, data, so_far({104: 20.0, 111: 15.0}))
    assert both.startswith("Both players going out are running hot: Back B 20 and Mid D 15 points above")
    assert WV.HOT == 10.0 and WV.hot_out(WV.swaps(plan, data), so_far({104: 13.0})) == [("Back B", 13.0)]


def test_the_chip_runs_and_rows_when_a_chip_plays(moved):
    """Two chips that end at this deadline: one plays (its set ends: it plays if it gains anything)."""
    mine, data, _, _ = moved
    ending = pd.DataFrame([{"set": 1, "name": n, "start": 1, "stop": 13, "status": "left", "used_in": None}
                           for n in ("bboost", "3xc")])
    plan = AV.build(replace(mine, chips=ending), data, SETTINGS)
    name = AV.C.name(plan.chips.chip.name)
    c = WL.cards(plan, data)
    assert c["chip"]["tag"] == name.upper() and c["chip"]["line"] == AV.chip_line(plan, data)
    rows = {r["title"]: r for r in WL.margin_rows(plan)}
    assert rows[name]["line"] == "Its set ends at this deadline: it plays if it gains anything"
    d = WL.call_screen(plan, data, mine, None)
    if plan.chips.chosen.runs is not None:
        assert d["chip_runs"]["n"] == plan.chips.chosen.better_in
    assert f"Play {name}." in WL.ring(plan, data)["headline"]


# ---------- 4. R18 and R4 ----------

def test_r18s_lines_on_week_and_on_the_call_screen_in_every_case_with_a_squad(moved, held):
    mine, data, _, plan = moved
    assert WV.r18_lines(mine) == R18
    joined = " ".join(R18)
    for p in (plan, held[2]):
        assert WL.call_screen(p, data, mine, None)["r18"] == R18
        html = WLR.margin("WHY IT PASSED", WL.margin_rows(p), WV.r18_lines(mine))
        assert all(escape(x) in html for x in R18)
    assert all(escape(x) in WLR.advanced(ADV.row("week"), R18) for x in R18)
    assert all(escape(x) in WLR.message("The advice did not load.", R18) for x in R18)
    assert joined  # the two lines read as one paragraph (CSS joins them)


# ---------- 5. the page ----------

def deadline_line() -> str:
    """The small print's first line for the page's own clock. The page fixture fixes `freshness.utc_now` (step 5's
    fake clock), so read it there. Fixed 6 Dec 2026: this helper read the real clock, and the test failed from
    DEADLINES' GW12 time (6 Dec 2026, 11:00 UTC) on, while the page still showed GW12."""
    return WL.deadline_line(WV.deadline(DEADLINES, freshness.utc_now()))


def test_week_with_a_fake_team(week_page):
    at = run(run(with_secret()))  # the second run: step 11a's tables are ready (they load in the background)
    page_text = texts(at)
    for text in ("GW12</span> · <strong", "THE CALL", "Make 2 transfers. Captain Star Mid.", "runs come out ahead",
                 "class='wl-buy'>BUY", "WHAT&#x27;S BEHIND IT", "Transfers", "Captain", "Flags", "YOUR TEAM",
                 "after the moves", "Expected, captain counted twice", "Advanced metrics", "the call: 10 runs",
                 *map(escape, R18), "Best single moves", "Squad, bank and chips", "How this was worked out",
                 "Bench, in order", "No chip this week.", deadline_line(), "2,000 runs per decision",
                 "Call built in"):
        assert text in page_text, text
    order = [page_text.index(t) for t in ("GW12</span> · <strong", "THE CALL", "class='wl-buy'", "WHAT&#x27;S BEHIND",
                                          "YOUR TEAM", "Expected, captain counted", "Best single moves",
                                          "Squad, bank and chips", "How this was worked out", deadline_line())]
    assert order == sorted(order)
    assert list(at.button_group(key=S.LINEUP_KEY).options) == ["GW13", "GW12 result", "Season"]
    for gone in ("<h3>GW13 deadline</h3>", "The call · GW13", "10 ways GW13", "Flagged by FPL", "<h3>After this week",
                 "Your lineup · ", "class='ct on'", "class='swap'"):
        assert gone not in page_text, gone  # step 11d's cards that moved or went
    dump = page_dump(at)
    assert fake_pitch.fake_fpl.TEAM_ID not in dump and "Striker A" in dump
    assert not at.warning and not at.error and not at.exception


def test_each_view_of_your_team(week_page):
    at = run(with_secret())
    assert "Expected, captain counted twice" in texts(at)
    at.button_group(key=S.LINEUP_KEY).set_value("result")
    page_text = texts(run(at))
    assert "Inside the range given before the match" in page_text and "The saved projection" not in page_text
    at.button_group(key=S.LINEUP_KEY).set_value("season")
    page_text = texts(run(run(at)))
    assert "This XI so far: " in page_text
    assert "Expected: back-test to GW11 (in-sample), saved forecasts after." in page_text  # R4


def test_without_a_team_id_week_shows_the_two_steps_and_nothing_else(week_page, monkeypatch):
    from app import sources
    monkeypatch.setattr(sources, "projection_data", lambda *a, **k: pytest.fail("Week waited for the projections"))
    at = run(AppTest.from_file(APP, default_timeout=30))
    page_text = texts(at)
    assert "Your team is not set up" in page_text
    for text in ("THE CALL", "YOUR TEAM", "Settings not yet tested.", "the call: 10 runs"):
        assert text not in page_text, text
    assert not re.search(r"small'>(GW\d+ deadline: |No deadline is left)", page_text)  # the header's pill keeps it


def test_the_call_screen_from_the_advanced_row(week_page):
    at = run(with_secret())
    from test_app_page import nav_html
    row = nav_html(at, "week_adv")
    link = re.search(r"href='(\?section=advanced&amp;screen=call-runs|\?section=advanced&screen=call-runs)'", row)
    assert link, row
    at = follow(at, link.group(1).replace("&amp;", "&"))
    at = run(at)
    page_text = texts(at)
    for text in ("ADVANCED · WEEK", "The call: 10 runs", "We play GW13 to GW18 ten times", "runs come out ahead",
                 "points on average", "worst run", "best run", "WHY IT PASSED", "The margin needs 7 of 10",
                 "The margin needs +1.0 over 6 gameweeks", "A −4 would need 8 of 10 and +2.0 after the hit",
                 *map(escape, R18), "COMES FROM", "armband, and the rest", "CAPTAIN"):
        assert text in page_text, text
    assert page_text.index("WHY IT PASSED") < page_text.index(escape(R18[0])) < page_text.index("COMES FROM")
    assert "class='cr-bar up'" in page_text and fake_pitch.fake_fpl.TEAM_ID not in page_dump(at)


def test_the_advanced_index_shows_the_week_card(week_page):
    at = AppTest.from_file(APP, default_timeout=30)
    at.query_params["section"] = "advanced"
    page_text = texts(run(at))
    assert "aria-label='Week'" in page_text and "The call: 10 runs" in page_text
    assert ADV.find("call-runs").built


def test_the_call_screen_without_a_team_id_shows_the_two_steps(week_page):
    at = AppTest.from_file(APP, default_timeout=30)
    at.query_params["section"] = "advanced"
    at.query_params["screen"] = "call-runs"
    page_text = texts(run(at))
    assert "The call: 10 runs" in page_text and "Your team is not set up" in page_text
    assert "<p class='wl-lbl'>WHY IT PASSED" not in page_text


def test_the_advice_is_made_once_for_week_and_the_call_screen(week_page, monkeypatch):
    calls = []
    real = AV.build
    monkeypatch.setattr(AV, "build", lambda *a, **k: calls.append(1) or real(*a, **k))
    at = run(with_secret())
    at.button_group(key=S.LINEUP_KEY).set_value("season")
    run(at)
    follow(at, "?section=advanced&screen=call-runs")
    assert len(calls) == 1


def test_a_live_gameweek_shows_the_pill_so_far(week_page, monkeypatch):
    from app import sources
    monkeypatch.setattr(sources, "live_gameweek", lambda *a, **k: 12)
    monkeypatch.setattr(sources, "saved_results", lambda *a, **k: pytest.fail("a live gameweek has no saved file"))
    monkeypatch.setattr(L, "fetch", lambda gw: gw12_live(finished=False))
    at = run(with_secret())
    page_text = texts(at)
    assert "GW12 so far</span>" in page_text and "This week so far · GW12" in page_text  # the pill and its card
    assert list(at.button_group(key=S.LINEUP_KEY).options)[1] == "GW12 so far"
    assert fake_pitch.fake_fpl.TEAM_ID not in page_dump(at)
