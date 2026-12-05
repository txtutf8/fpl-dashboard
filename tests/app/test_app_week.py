"""Step 11d: Week (docs/steps/step-11d-week.md, docs/design.md "Screen: Week").
Hand-made squads only: step 6a's pitch world (fake_pitch.py: tests/optimizer/fake_optimizer.py's engine world), the
GW14 live world (tests/live/fake_live.py) and a team ID FPL does not have (tests/team/fake_fpl.py). No real team ID and
no real manager's data."""

import re
import sys
from dataclasses import replace
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "live"))

import fake_live  # noqa: E402
import fake_pitch  # noqa: E402
from app import advice_view as AV  # noqa: E402
from app import sources  # noqa: E402
from app import style as S  # noqa: E402
from app import team_view as TV  # noqa: E402
from app import week_render as WR  # noqa: E402
from app import week_view as WV  # noqa: E402
from src.fpl import live as L  # noqa: E402
from src.fpl import team as T  # noqa: E402
from src.fpl.optimizer import plan as PL  # noqa: E402
from src.fpl.optimizer import runs as RU  # noqa: E402
from src.fpl.record import so_far as SF  # noqa: E402
from test_app_advice import REAL_FETCH, SETTINGS, pitch_page, with_secret, world  # noqa: E402,F401
from test_app_page import APP, page, run, texts  # noqa: E402,F401  (page: the step 5 fixture)
from test_app_projected import DONE_POINTS, DONE_PROJECTION, projected  # noqa: E402
from test_app_team import page_dump  # noqa: E402

REAL_LIVE = L.fetch
HOLD = replace(SETTINGS, min_gain=1000.0, hit_min_gain=1000.0, chip_min_gain=1000.0, wildcard_min_gain=1000.0)
NOW = pd.Timestamp("2026-12-12T08:00Z")
DEADLINES = {12: pd.Timestamp("2026-12-06T11:00Z"), 13: pd.Timestamp("2026-12-13T11:00Z")}


@pytest.fixture(scope="module")
def moved():
    """(your team, data, advice, plan): 5 free transfers, the plan makes 2 moves (Back B → Club 1 Def, Mid D → Star
    Mid), captain Star Mid."""
    return world()


@pytest.fixture(scope="module")
def held(moved):
    mine, data, _, _ = moved
    return mine, data, AV.build(mine, data, HOLD)


def lime_runs(html: str) -> int:
    return html.count("class='rb up'")


# ---------- 1. the deadline ----------

def test_time_left_and_the_share_gone():
    assert [WV.time_left(s) for s in (97_300, 18_720, 720, 59, -5)] == ["1d 3h", "5h 12m", "12m", "0m", "0m"]
    d = WV.deadline(DEADLINES, NOW)
    assert (d["gameweek"], d["left"]) == (13, "1d 3h") and d["gone"] == pytest.approx(141 / 168)
    assert WV.deadline(DEADLINES, pd.Timestamp("2026-12-13T12:00Z")) is None  # no deadline left
    assert WV.deadline({13: DEADLINES[13]}, NOW)["gone"] is None  # before the first deadline
    html = WR.deadline(d)
    assert "GW13 deadline" in html and "<b class='left'>1d 3h</b>" in html and "Sun 13 Dec, 11:00 UTC" in html


# ---------- 2. last week: step 4.5.1's numbers (decision 6) ----------

def test_this_week_so_far_shows_step_4_5_1s_numbers():
    """The card's comparison is step 4.5.1's line: the same players, the same points, the same projection."""
    p, s = projected()
    r = WV.team_result(s, p, {}, live=True)
    c = r["compare"]
    assert (c["points"], c["forecast"]) == (p.points, p.total) == (DONE_POINTS, pytest.approx(DONE_PROJECTION))
    assert r["points"] == s.points and c["players"] == p.done and not c["all"]
    line = TV.live_line(s, False, p)
    assert f"The {p.done} finished players: {DONE_POINTS} points, projection {DONE_PROJECTION:.1f}." in line
    assert WV.result_words(r) == (f"points so far (provisional). For the {p.done} finished players: {DONE_POINTS}, "
                                  f"4 fewer than the forecast")
    assert r["average"] is None  # live: FPL's average moves
    html = WR.result(r)
    assert f"This week so far · GW{s.gameweek}" in html and "k-live" in html and "class='bad'" in html
    assert "Provisional: bonus points can still change" in html
    assert f"forecast {DONE_PROJECTION:.1f} · you {DONE_POINTS}" in html


def test_last_week_when_every_match_has_finished():
    fixtures = [{**f, "started": True, "finished_provisional": True, "finished": True} for f in fake_live.FIXTURES]
    p, s = projected(fixtures=fixtures)
    r = WV.team_result(s, p, {101: "Captain", 501: "Five"}, live=False, average=(48, False))
    c = r["compare"]
    assert c["all"] and c["points"] == s.points == p.points and c["forecast"] == pytest.approx(p.total)
    assert TV.projection_text(p, 14) == f" Their projection: {p.total:.1f}."  # step 4.5.1's line: the same total
    diff = WV.PV.whole(s.points - p.total)
    assert WV.result_words(r) == ("points, " + (f"{diff} more than the forecast" if diff > 0 else
                                               f"{-diff} fewer than the forecast"))
    assert r["average"] == 48 and not r["average_final"]
    html = WR.result(r)
    assert "Last week · GW14" in html and "avg 48 (provisional)" in html and "FPL had not checked" in html
    assert WV.scorer_words(r["top"]).startswith("Most points: Captain ")  # the captain, ×2
    assert "(captain, ×2:" in WV.scorer_words(r["top"])


def test_last_week_without_a_file_or_before_any_match():
    p, s = projected(source=None)
    r = WV.team_result(s, p, {}, live=True)
    assert r["compare"] is None and r["message"] == "No projection was saved before the GW14 deadline."
    assert WV.result_words(r) == "points so far (provisional)"
    failed = replace(p, failed=True)
    assert WV.team_result(s, failed, {}, live=True)["message"] == "The saved projection did not load."
    none = replace(projected()[0], played=0)
    assert WV.team_result(s, none, {}, live=True)["message"].startswith("No comparison yet")


def test_the_card_names_the_chip_and_the_bench():
    p, s = projected(chip=L.TRIPLE_CAPTAIN)
    assert WV.team_result(s, p, {}, live=True)["chip"] == "Triple Captain: the captain counted three times."
    p, s = projected(chip=L.BENCH_BOOST)
    assert WV.team_result(s, p, {}, live=True)["bench"] == "Bench Boost: the bench counted."
    p, s = projected()
    assert WV.team_result(s, p, {}, live=True)["bench"].startswith(f"Bench: {s.bench_points} point")


# ---------- 3. the call: the runs, the words and the margin agree (decision 10, edge case E45) ----------

def test_the_runs_of_a_move_are_these_moves_then_hold(moved):
    mine, data, _, plan = moved
    assert plan.status == PL.MOVE
    c = WV.call(plan, data, mine, None, None)
    r, decided = c["runs"], plan.chosen.this_week
    assert r["values"] == list(decided.runs)
    assert r["n"] == r["ahead"] == decided.better_in == WV.counts(r["values"]) == RU.above(decided.runs)
    assert r["title"] == "10 ways GW13–18 could go after these moves" and not r["below"]
    assert r["low"] <= min(r["values"]) and r["high"] >= max(r["values"]) and r["low"] < 0 < r["high"]
    html = WR.call(c, 13)
    assert lime_runs(html) == r["n"] and html.count("class='rr'") == 10
    assert f"{r['n']} of 10 runs come out ahead" in html and f"{WV.signed(decided.gain)} pts avg" in html
    assert c["headline"] == "Make 2 transfers. Captain Star Mid."
    assert "k-call" in html and S.CARDS["call"][1] == S.SURFACE_HERO  # step 11.1b: the main card's look


def test_the_runs_of_a_hold_are_the_best_plans(held):
    mine, data, plan = held
    assert plan.status == PL.HOLD
    c = WV.call(plan, data, mine, None, None)
    r = c["runs"]
    assert r["values"] == list(plan.best.runs) and r["n"] == plan.best.better_in == WV.counts(r["values"])
    assert r["title"] == "10 ways GW13–18 could go with the best plan" and r["below"]
    assert c["headline"].startswith("Hold: no plan passes the margin. Captain ")
    html = WR.call(c, 13)
    assert "Below the margin, so hold. The margin: better in 7 of 10 and 1000.0 points or more" in html
    assert lime_runs(html) == r["n"] and c["swaps"] is None and c["why"] == ""


def test_the_runs_of_a_saved_transfer_are_the_whole_plan(moved):
    """A plan that passes and holds this week: its runs decide (step 6b)."""
    mine, data, _, plan = moved
    gains = np.array([-1.0] * 3 + [2.0] * 6 + [3.0])  # 7 of 10 ahead
    chosen = PL.Candidate(((), ((104, 204),), (), (), (), ()), float(gains.mean()), float((gains > 0).mean()), 0,
                          runs=RU.runs(gains))
    week = replace(plan.weeks[0], moves=())
    saving = replace(plan, status=PL.SAVE, chosen=chosen, weeks=[week] + plan.weeks[1:], chips=None)
    c = WV.call(saving, data, mine, None, None)
    assert c["headline"] == "Save your 5 free transfers. Captain Star Mid."
    assert c["runs"]["title"] == "10 ways GW13–18 could go with this plan"
    assert c["runs"]["n"] == chosen.better_in == 7 == lime_runs(WR.runs(c["runs"]))
    one = replace(saving, weeks=[replace(week, free=1)] + plan.weeks[1:])
    assert WV.headline(one, data).startswith("Save the transfer.")


@pytest.mark.parametrize("share, n, coin", [(0.85, 8, False), (0.69, 6, True), (0.4, 4, True), (0.35, 3, False)])
def test_the_captain_tiles_are_step_6as_count(moved, share, n, coin):
    mine, data, _, plan = moved
    cap = WV.captain(replace(plan, captain_share=share), data)
    assert cap["n"] == n == replace(plan, captain_share=share).captain_better_in
    assert cap["words"].startswith("A coin flip: ") == coin
    assert "Star Mid scores at least as much as Striker A in" in cap["words"]
    html = WR.captain(cap)
    assert html.count("class='ct on'") == n and html.count("class='ct'") == 10 - n
    assert cap["captain_xpts"] == pytest.approx(plan.xpts[201])


def test_the_swaps_and_why(moved):
    mine, data, _, plan = moved
    sw = WV.swaps(plan, data)
    gws = list(range(13, 19))
    assert [(r["out"], r["in"]) for r in sw["rows"]] == [("Back B", "Club 1 Def"), ("Mid D", "Star Mid")]
    for r in sw["rows"]:
        assert r["out_pts"] == pytest.approx(WV.projected_sum(data, r["out_id"], gws))
        assert r["gain"] == pytest.approx(r["in_pts"] - r["out_pts"])
    html = WR.swaps(sw)
    assert html.count("class='o'") == 2 and html.count("class='n'") == 2
    assert "href='?section=week&player=201'" in html  # names link to the Player page (11c)
    words = WV.why(plan, data, None)
    assert words.startswith("The swaps gain +") and "running hot" not in words


def so_far(vs_model: dict[int, float], gap: float = 3.0) -> dict:
    """Step 11a's tables, made by hand for the pitch world: GW1-11 back-test, GW12 saved."""
    rows = []
    for pid in list(fake_pitch.SLOTS) + [201, 204]:
        for gw in range(1, 13):
            rows.append({"player_id": pid, "gameweek": gw, "expected": 2.0,
                         "scored": 2.0 + vs_model.get(pid, 0.0) / 12, "source": SF.BACKTEST if gw < 12 else SF.SAVED})
    weeks = pd.DataFrame(rows)
    players = weeks.groupby("player_id").agg(scored=("scored", "sum"), expected=("expected", "sum")).reset_index()
    players["vs_model"] = players["scored"] - players["expected"]
    summary = pd.DataFrame([{"first_gameweek": 1, "last_gameweek": 12, "live_from": 12, "left_out": [],
                             "starters_gap": gap, "starters": 100}])
    return {"weeks": weeks, "players": players, "summary": summary}


def test_running_hot_needs_ten_points_above_the_starters(moved):
    mine, data, _, plan = moved
    hot = WV.why(plan, data, so_far({104: 13.0}))  # 13 − 3 = 10: running hot
    assert hot.startswith("Running hot: Back B is 13 points above what the model expected so far. Regular starters "
                          "sit +3 on average.")
    assert "running hot" not in WV.why(plan, data, so_far({104: 12.9})).lower()  # 9.9 above: not
    both = WV.why(plan, data, so_far({104: 20.0, 111: 15.0}))
    assert both.startswith("Both players out are running hot: Back B is 20 points above") and ", Mid D 15." in both
    assert WV.HOT == 10.0


def test_r18s_lines_show_in_every_case_with_a_squad(moved, held):
    mine, data, _, plan = moved
    lines = ["Settings not yet tested.", "Moves made since the GW12 deadline are not counted."]
    assert WV.r18_lines(mine) == lines
    assert WV.call(plan, data, mine, None, None)["r18"] == lines
    assert WV.call(held[2], data, mine, None, None)["r18"] == lines
    broke = T.Team(mine.last_gameweek, mine.squad_gameweek, None, mine.squad.assign(selling_price=3.0), 0.0, None,
                   mine.free_transfers, mine.chips)
    none = AV.build(broke, data, SETTINGS)
    c = WV.call(none, data, broke, None, None)
    assert c["headline"].startswith("Hold: no move fits the bank.") and c["runs"] is None and c["r18"] == lines
    for html in (WR.call(c, 13), WR.message("The advice did not load.", lines)):
        assert all(escape(x) in html for x in lines)


def test_a_chip_this_week_leads_the_call_and_shows_its_runs(moved):
    """Two chips that end at this deadline: one plays (no margin). Its runs against waiting show in the call."""
    mine, data, _, _ = moved
    ending = pd.DataFrame([{"set": 1, "name": n, "start": 1, "stop": 13, "status": "left", "used_in": None}
                           for n in ("bboost", "3xc")])
    plan = AV.build(replace(mine, chips=ending), data, SETTINGS)
    c = WV.call(plan, data, mine, None, None)
    name = AV.C.name(plan.chips.chip.name)
    assert f"Play {name}." in c["headline"] and c["chip_plays"] and c["chip"].startswith(f"Play {name}")
    o = plan.chips.chosen
    if o.runs is not None:
        assert c["chip_runs"]["n"] == o.better_in == WV.counts(c["chip_runs"]["values"])
    html = WR.call(c, 13)
    assert f"<p class='pnote'>{escape(c['chip'])}</p>" in html  # a chip that plays: not muted
    assert WV.forecast_view(plan, data)["times"] == ("three times" if plan.chips.chip.name == AV.C.TRIPLE_CAPTAIN
                                                     else "twice")


def test_no_chip_is_a_muted_line_and_after_this_week_shows_the_planned_chips(moved):
    mine, data, _, plan = moved
    c = WV.call(plan, data, mine, None, None)
    assert c["chip"].startswith("No chip this week.") and not c["chip_plays"]
    assert f"<p class='pnote muted'>{escape(c['chip'])}</p>" in WR.call(c, 13)
    a = WV.after(plan, data)
    assert [t["gameweek"] for t in a["tiles"]] == [14, 15, 16, 17, 18]
    tags = {t["gameweek"]: t["chip"] for t in a["tiles"] if t["chip"]}
    assert tags == {w.gameweek: AV.CV.tag(w.chip) for w in plan.weeks[1:] if w.chip}
    f = plan.followed
    assert a["whole"]["words"] == f"Whole plan {WV.signed(f.gain)} pts, ahead in {f.better_in} of 10 runs. Only this " \
                                  "week is fixed."
    assert a["lines"] == AV.chip_lines(plan, data)
    html = WR.after(a)
    assert "After this week · GW13–18" in html and "href='?section=plan'" in html
    for t, chip in tags.items():
        assert f"<b>GW{t}</b><span><span class='chip'>{chip}</span>" in html


# ---------- 5. your lineup: three views ----------

def test_the_forecast_view_lists_this_weeks_11_with_tags(moved):
    mine, data, _, plan = moved
    v = WV.forecast_view(plan, data)
    assert [r["player_id"] for r in v["rows"]] == list(plan.lineup.starters)
    assert [b["player_id"] for b in v["bench"]] == list(plan.lineup.bench)
    tags = {r["player_id"]: r["tags"] for r in v["rows"]}
    assert tags[201] == ["C", "IN"] and tags[204] == ["IN"] and tags[113] == ["V"]
    assert {r["player_id"]: r["flag"] for r in v["rows"] if r["flag"]} == {105: "75%"}
    expected = {r["player_id"]: r["expected"] for r in v["rows"]}
    assert expected[201] == pytest.approx(plan.xpts[201])
    assert v["total"] == pytest.approx(sum(expected.values()) + expected[201])  # the captain twice
    assert WV.formation(plan) == "-".join(map(str, plan.lineup.formation))
    html = WR.lineup(v, "forecast", WV.formation(plan), "GW13 forecast")
    assert f"Your lineup · {WV.formation(plan)} · GW13 forecast" in html and html.count("class='lr'") == 11
    assert "href='?section=week&player=201'" in html and "<span class='lt c'>C</span>" in html


def test_a_double_and_a_blank_gameweek(moved):
    """Club 1 plays twice in GW14 (Keeper A, Back A, Club 1 Def); clubs 7 and 8 have no match in GW15 (Star Mid)."""
    mine, data, _, plan = moved
    d14 = replace(data, made_for=14)
    rows = {r["player_id"]: r for r in WV.forecast_view(plan, d14)["rows"]}
    two = rows[204]
    assert two["matches"] == 2 and two["second"] == "DEF · 2 matches" and two["low"] is None
    assert two["expected"] == pytest.approx(WV.projected_sum(data, 204, [14]))
    d15 = replace(data, made_for=15)
    blank = {r["player_id"]: r for r in WV.forecast_view(plan, d15)["rows"]}[201]
    assert (blank["matches"], blank["expected"], blank["second"], blank["low"]) == (0, 0.0, "MID · no match", None)


def gw12_live(finished: bool = True) -> L.Live:
    """GW12's results for the pitch world: club c plays club c + 1 (c odd). Points by hand."""
    club = dict(zip(fake_pitch.players()["player_id"].astype(int), fake_pitch.players()["team_id"].astype(int)))
    points = {109: 12, 105: 8, 201: 3, 204: 1, 113: 9}
    fid = {c: 1200 + (c if c % 2 else c - 1) for c in range(1, 9)}
    elements = [fake_live.element(pid, [fid[c]] if c != 6 else [], minutes=90, total_points=points.get(pid, 2))
                for pid, c in club.items()]  # club 6 has no match (Back E, Striker A)
    fixtures = [fake_live.fixture(1200 + c, 12, c, c + 1, "locked" if finished or c < 5 else "not started")
                for c in (1, 3, 5, 7)]
    return REAL_LIVE(12, get=fake_live.FakeFPL(fake_live.answers(12, elements, fixtures)), now=NOW)


def gw12_projection() -> sources.LiveProjection:
    club = dict(zip(fake_pitch.players()["player_id"].astype(int), fake_pitch.players()["team_id"].astype(int)))
    rows = pd.DataFrame([{"player_id": pid, "fixture_id": 1200 + (c if c % 2 else c - 1), "xpts": 3.0,
                          "opponent_team_id": c + 1 if c % 2 else c - 1, "home": int(c % 2), "xpts_p10": 0.0,
                          "xpts_p90": 7.0} for pid, c in club.items() if c != 6])
    return sources.LiveProjection(12, sources.SAVED, rows.astype(sources.LIVE_PROJECTION_COLUMNS))


def test_the_result_view_uses_the_saved_range_and_step_4_5_1s_projection(moved):
    mine, data, _, plan = moved
    now, proj = gw12_live(), gw12_projection()
    inputs = WV.result_inputs(now, proj, data)
    v = WV.result_view(plan, data, inputs, live=False)
    rows = {r["player_id"]: r for r in v["rows"]}
    assert list(rows) == list(plan.lineup.starters)
    own = TV.own_projection(proj, now.matches)
    assert rows[201]["expected"] == pytest.approx(own[201]) and rows[201]["scored"] == 3
    assert (rows[201]["low"], rows[201]["high"]) == (0.0, 7.0) and rows[201]["second"] == "MID · TOT (A)"
    assert rows[113]["state"] == L.NO_MATCH and rows[113]["second"] == "FWD · no match"  # club 6: a blank
    done = [r for r in v["rows"] if r["low"] is not None]
    inside = sum(r["low"] <= r["scored"] <= r["high"] for r in done)
    assert f"Inside the range the model gave before the match: {inside} of {len(done)}." in v["lines"]
    html = WR.lineup(v, "result", "4-4-2", "GW12 result")
    assert html.count("class='lr'") == 11 and "class='ln up'" in html  # Mid B (12) beat his 3.0


def test_the_result_view_during_a_live_gameweek_draws_only_finished_players(moved):
    mine, data, _, plan = moved
    v = WV.result_view(plan, data, WV.result_inputs(gw12_live(finished=False), gw12_projection(), data), live=True)
    states = {r["player_id"]: r["state"] for r in v["rows"]}
    assert states[201] == L.NOT_STARTED and states[109] == L.FINISHED  # club 8 not started; club 3 locked
    html = WR.result_rows(v)
    star = html.split("player=201'")[1].split("class='lr'")[0]
    assert "class='sd" not in star and "<b>–</b>" in star  # not started: no diamond, no number


def test_the_season_view_and_its_back_test_label(moved):
    mine, data, _, plan = moved
    assert WV.season_view(plan, data, None)["loading"]
    v = WV.season_view(plan, data, so_far({201: 12.0, 113: -6.0}))
    rows = {r["player_id"]: r for r in v["rows"]}
    assert rows[201]["gap"] == pytest.approx(12.0) and rows[113]["gap"] == pytest.approx(-6.0)
    assert v["label"] == ("Expected so far: the back-test (in-sample) for GW1–11 plus the forecast saved for GW12.")
    assert v["lines"][-1] == ("Regular starters average +3 vs model, partly because the model allows for being "
                              "dropped. Star Mid leads this XI with +12.")
    html = WR.lineup(v, "season", "4-4-2", "Season so far")
    assert "back-test (in-sample)" in html and "<span class='good'>+12</span>" in html
    assert "<span class='bad'>−6</span>" in html
    assert WV.PV.LOADING in WR.lineup(WV.season_view(plan, data, None), "season", "4-4-2", "Season so far")


def test_the_switch_labels():
    assert WV.view_labels(13, 12, False) == {"forecast": "GW13 forecast", "result": "GW12 result",
                                             "season": "Season so far"}
    assert WV.view_labels(13, 12, True)["result"] == "GW12 so far"


# ---------- the whole page (Streamlit's test runner) ----------

@pytest.fixture
def week_page(pitch_page, monkeypatch):
    """The pitch world's page with a fixed deadline, GW12's saved results and step 11a's tables, all by hand."""
    monkeypatch.setattr(sources, "deadline_times", lambda *a, **k: DEADLINES)
    monkeypatch.setattr(sources, "saved_results", lambda gw, *a, **k: gw12_live() if gw == 12 else None)
    monkeypatch.setattr(sources, "live_projection", lambda gw, *a, **k: gw12_projection())
    monkeypatch.setattr(sources, "live_projection_key", lambda gw, *a, **k: f"lp-{gw}")
    monkeypatch.setattr(sources, "average_score", lambda gw, *a, **k: (48, True))
    monkeypatch.setattr(sources, "season_so_far", lambda *a, **k: so_far({104: 20.0}))
    monkeypatch.setattr(sources, "season_so_far_key", lambda *a, **k: "so-week")
    return pitch_page


def test_without_a_team_id_week_shows_the_deadline_and_the_setup_card(week_page, monkeypatch):
    monkeypatch.setattr(sources, "projection_data", lambda *a, **k: pytest.fail("Week waited for the projections"))
    at = run(AppTest.from_file(APP, default_timeout=30))
    page_text = texts(at)
    assert re.search(r"<h3>GW1[23] deadline</h3>", page_text)
    assert "Your team is not set up" in page_text
    for text in ("<h3>The call", "<h3>Your lineup", "Settings not yet tested.", "<h3>Last week"):
        assert text not in page_text, text


def test_week_with_a_fake_team(week_page):
    at = run(run(with_secret()))  # the second run: step 11a's tables are ready (they load in the background)
    page_text = texts(at)
    for text in ("deadline</h3>", "Last week · GW12", "avg 48 · forecast", "The call · GW13",
                 "Make 2 transfers. Captain Star Mid.", "10 ways GW13–18 could go after these moves",
                 "Settings not yet tested.", "Moves made since the GW12 deadline are not counted.",
                 "Running hot: Back B is 20 points above", "Flagged by FPL", "Your lineup · ",
                 "After this week · GW13–18", "Best single moves", "Squad, bank and chips", "How this was worked out",
                 "Your team at the GW12 deadline", "2,000 runs per decision", "Call built in"):
        assert text in page_text, text
    order = [page_text.index(t) for t in ("deadline</h3>", "Last week · GW12", "The call · GW13", "Flagged by FPL",
                                          "Your lineup · ", "After this week", "Best single moves")]
    assert order == sorted(order)
    assert list(at.button_group(key=S.LINEUP_KEY).options) == ["GW13 forecast", "GW12 result", "Season so far"]
    dump = page_dump(at)
    assert fake_pitch.fake_fpl.TEAM_ID not in dump and "Striker A" in dump
    assert not at.warning and not at.error and not at.exception


def test_the_lineup_switch_shows_each_view(week_page):
    at = run(with_secret())
    assert "· GW13 forecast" in texts(at)
    at.button_group(key=S.LINEUP_KEY).set_value("result")
    page_text = texts(run(at))
    assert "· GW12 result" in page_text and "Inside the range the model gave before the match" in page_text
    at.button_group(key=S.LINEUP_KEY).set_value("season")
    page_text = texts(run(at))
    assert "· Season so far" in page_text and "back-test (in-sample)" in page_text


def test_a_live_gameweek_shows_this_week_so_far_with_step_4_5_1s_line(week_page, monkeypatch):
    monkeypatch.setattr(sources, "live_gameweek", lambda *a, **k: 12)
    monkeypatch.setattr(sources, "saved_results", lambda *a, **k: pytest.fail("a live gameweek has no saved file"))
    monkeypatch.setattr(L, "fetch", lambda gw: gw12_live(finished=False))
    at = run(with_secret())
    page_text = texts(at)
    assert "This week so far · GW12" in page_text and "<h3>Last week" not in page_text
    answers = REAL_FETCH(fake_pitch.fake_fpl.TEAM_ID, get=fake_pitch.fpl())
    now = gw12_live(finished=False)
    s = L.team_so_far(answers.picks, answers.active_chip, now)
    p = TV.projected(s, now.matches, gw12_projection())
    assert escape(TV.live_line(s, False, p).split(" Read from FPL")[0]) in page_text  # step 4.5.1's line, unchanged
    r = WV.team_result(s, p, WV.names_of(week_page["data"]), live=True)
    assert escape(WV.result_words(r)) in page_text and f">{s.points}</b>" in page_text
    assert r["compare"]["points"] == p.points and r["compare"]["forecast"] == pytest.approx(p.total)
    assert list(at.button_group(key=S.LINEUP_KEY).options)[1] == "GW12 so far"
    assert fake_pitch.fake_fpl.TEAM_ID not in page_dump(at)


def test_a_broken_settings_file_keeps_r18s_lines_and_the_rest(week_page, monkeypatch, tmp_path):
    bad = tmp_path / "optimizer.json"
    bad.write_text('{"horizon": 6}')
    monkeypatch.setattr(sources, "OPTIMIZER_FILE", bad)
    page_text = texts(run(with_secret()))
    for text in ("The optimizer&#x27;s settings did not load", "Settings not yet tested.",
                 "Moves made since the GW12 deadline are not counted.", "Squad, bank and chips", "Last week · GW12"):
        assert text in page_text, text


def test_without_the_models_rows_the_message_card_keeps_r18s_lines(week_page):
    week_page["data"] = fake_pitch.projection_data(engine_rows=False)
    page_text = texts(run(with_secret()))
    assert escape(AV.NO_INPUTS) in page_text and "Settings not yet tested." in page_text
    assert "Your team at the GW12 deadline" in page_text


def test_a_squad_with_no_flag_shows_no_flag_box(week_page):
    week_page["data"] = fake_pitch.projection_data(flags={})
    at = run(with_secret())
    assert "Flagged by FPL" not in texts(at) and "Your lineup · " in texts(at) and not at.exception


def test_the_advice_is_made_once_per_state(week_page, monkeypatch):
    calls = []
    real = AV.build
    monkeypatch.setattr(AV, "build", lambda *a, **k: calls.append(1) or real(*a, **k))
    at = run(with_secret())
    at.button_group(key=S.LINEUP_KEY).set_value("season")
    run(at)
    assert len(calls) == 1
