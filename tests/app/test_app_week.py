"""Step 11d: Week (docs/steps/step-11d-week.md, docs/design.md "Screen: Week").
Hand-made squads only: step 6a's pitch world (fake_pitch.py: tests/optimizer/fake_optimizer.py's engine world), the
GW14 live world (tests/live/fake_live.py) and a team ID FPL does not have (tests/team/fake_fpl.py). No real team ID and
no real manager's data.
Step 11.1d: Week lean draws these numbers (week_lean.py); its own tests are in test_app_week_lean.py. The tests here
keep step 11d's numbers (week_view.py) and check them on the lean parts."""

import sys
from dataclasses import replace
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "live"))

import fake_live  # noqa: E402
import fake_pitch  # noqa: E402
from app import advice_view as AV  # noqa: E402
from app import sources  # noqa: E402
from app import style as S  # noqa: E402
from app import team_view as TV  # noqa: E402
from app import week_lean as WL  # noqa: E402
from app import week_lean_render as WLR  # noqa: E402
from app import week_render as WR  # noqa: E402
from app import week_view as WV  # noqa: E402
from src.fpl import live as L  # noqa: E402
from src.fpl import team as T  # noqa: E402
from src.fpl.optimizer import plan as PL  # noqa: E402
from src.fpl.optimizer import runs as RU  # noqa: E402
from src.fpl.record import so_far as SF  # noqa: E402
from test_app_advice import REAL_FETCH, SETTINGS, pitch_page, with_secret, world  # noqa: E402,F401
from src.fpl.record import model_team as RM  # noqa: E402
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


def lime_bars(html: str) -> int:
    return html.count("class='cr-bar up'")


# ---------- 1. the deadline ----------

def test_time_left_and_the_share_gone():
    assert [WV.time_left(s) for s in (97_300, 18_720, 720, 59, -5)] == ["1d 3h", "5h 12m", "12m", "0m", "0m"]
    d = WV.deadline(DEADLINES, NOW)
    assert (d["gameweek"], d["left"]) == (13, "1d 3h") and d["gone"] == pytest.approx(141 / 168)
    assert WV.deadline(DEADLINES, pd.Timestamp("2026-12-13T12:00Z")) is None  # no deadline left
    assert WV.deadline({13: DEADLINES[13]}, NOW)["gone"] is None  # before the first deadline
    assert WL.deadline_line(d) == "GW13 deadline: Sun 13 Dec, 11:00 UTC."  # step 11.1d: the small print's first line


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
    assert "FPL's average" not in html and "class='av'" not in html  # step 11.1d: no tick, so no key for it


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
    assert "<i class='k avk'></i>FPL's average" in html and "class='av'" in html  # the tick and its key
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
    cand, kind = WV.decision(plan)
    decided = plan.chosen.this_week
    assert (cand, kind) == (decided, "move")
    d = WL.deciding(plan)
    assert d["n"] == decided.better_in == RU.above(decided.runs) and d["gain"] == pytest.approx(decided.gain)
    r = WL.call_screen(plan, data, mine, None)["runs"]
    assert r["values"] == sorted(float(x) for x in decided.runs) and r["n"] == r["ahead"] == decided.better_in
    html = WLR.runs_card(r)
    assert lime_bars(html) == r["n"] and html.count("class='cr-bar ") == 10
    assert WV.headline(plan, data) == "Make 2 transfers. Captain Star Mid."
    assert "hero wl-call" in WLR.call(WL.ring(plan, data)) and S.CARDS["call"][1] == S.SURFACE_HERO


def test_the_runs_of_a_hold_are_the_best_plans(held):
    mine, data, plan = held
    assert plan.status == PL.HOLD
    assert WV.decision(plan) == (plan.best, "hold")
    r = WL.call_screen(plan, data, mine, None)["runs"]
    assert r["values"] == sorted(float(x) for x in plan.best.runs) and r["n"] == plan.best.better_in
    assert lime_bars(WLR.runs_card(r)) == r["n"]
    assert WV.headline(plan, data).startswith("Hold: no plan passes the margin. Captain ")
    ring = WL.ring(plan, data)
    assert ring["below"] == "Below the margin, so hold." and not ring["passes"]
    assert WV.swaps(plan, data) is None and WL.cards(plan, data)["moves"] == []


def test_the_runs_of_a_saved_transfer_are_the_whole_plan(moved):
    """A plan that passes and holds this week: its runs decide (step 6b)."""
    mine, data, _, plan = moved
    gains = np.array([-1.0] * 3 + [2.0] * 6 + [3.0])  # 7 of 10 ahead
    chosen = PL.Candidate(((), ((104, 204),), (), (), (), ()), float(gains.mean()), float((gains > 0).mean()), 0,
                          runs=RU.runs(gains))
    week = replace(plan.weeks[0], moves=())
    saving = replace(plan, status=PL.SAVE, chosen=chosen, weeks=[week] + plan.weeks[1:], chips=None)
    assert WV.headline(saving, data) == "Save your 5 free transfers. Captain Star Mid."
    assert WV.decision(saving) == (chosen, "save")
    r = WL.call_screen(saving, data, mine, None)["runs"]
    assert r["n"] == chosen.better_in == 7 == lime_bars(WLR.runs_card(r))
    one = replace(saving, weeks=[replace(week, free=1)] + plan.weeks[1:])
    assert WV.headline(one, data).startswith("Save the transfer.")


@pytest.mark.parametrize("share, n, coin", [(0.85, 8, False), (0.69, 6, True), (0.4, 4, True), (0.35, 3, False)])
def test_the_captain_tiles_are_step_6as_count(moved, share, n, coin):
    mine, data, _, plan = moved
    cap = WV.captain(replace(plan, captain_share=share), data)
    assert cap["n"] == n == replace(plan, captain_share=share).captain_better_in
    assert cap["words"].startswith("A coin flip: ") == coin
    assert "Star Mid scores at least as much as Striker A in" in cap["words"]
    html = WLR.captain(WL.captain_block(replace(plan, captain_share=share), data))
    assert html.count("class='cr-t on'") == n and html.count("class='cr-t'") == 10 - n
    assert cap["captain_xpts"] == pytest.approx(plan.xpts[201])


def test_the_swaps(moved):
    mine, data, _, plan = moved
    sw = WV.swaps(plan, data)
    gws = list(range(13, 19))
    assert [(r["out"], r["in"]) for r in sw["rows"]] == [("Back B", "Club 1 Def"), ("Mid D", "Star Mid")]
    for r in sw["rows"]:
        assert r["out_pts"] == pytest.approx(WV.projected_sum(data, r["out_id"], gws))
        assert r["gain"] == pytest.approx(r["in_pts"] - r["out_pts"])
    html = WLR.cards(WL.cards(plan, data))
    assert html.count("class='wl-buy'>BUY") == 2
    assert "href='?section=week&player=201'" in html  # names link to the Player page (11c)
    assert WV.hot_out(sw, None) == []  # step 11a's tables not loaded: nobody runs hot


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


def test_r18s_lines_show_in_every_case_with_a_squad(moved, held):
    mine, data, _, plan = moved
    lines = ["Settings not yet tested.", "Moves made since the GW12 deadline are not counted."]
    assert WV.r18_lines(mine) == lines
    assert WL.call_screen(plan, data, mine, None)["r18"] == lines
    assert WL.call_screen(held[2], data, mine, None)["r18"] == lines
    broke = T.Team(mine.last_gameweek, mine.squad_gameweek, None, mine.squad.assign(selling_price=3.0), 0.0, None,
                   mine.free_transfers, mine.chips)
    none = AV.build(broke, data, SETTINGS)
    c = WL.call_screen(none, data, broke, None)
    assert WV.headline(none, data).startswith("Hold: no move fits the bank.") and c["runs"] is None
    assert c["r18"] == lines
    for html in (WLR.margin("WHY IT HOLDS", WL.margin_rows(none), c["r18"]),
                 WLR.message("The advice did not load.", lines), WR.message("The advice did not load.", lines)):
        assert all(escape(x) in html for x in lines)


def test_a_chip_this_week_leads_the_call_and_shows_its_runs(moved):
    """Two chips that end at this deadline: one plays (no margin). Its runs against waiting show on the call screen."""
    mine, data, _, _ = moved
    ending = pd.DataFrame([{"set": 1, "name": n, "start": 1, "stop": 13, "status": "left", "used_in": None}
                           for n in ("bboost", "3xc")])
    plan = AV.build(replace(mine, chips=ending), data, SETTINGS)
    name = AV.C.name(plan.chips.chip.name)
    assert f"Play {name}." in WV.headline(plan, data) and AV.chip_line(plan, data).startswith(f"Play {name}")
    o = plan.chips.chosen
    if o.runs is not None:
        assert WL.call_screen(plan, data, mine, None)["chip_runs"]["n"] == o.better_in == RU.above(o.runs)
    html = WLR.cards(WL.cards(plan, data))
    assert escape(AV.chip_line(plan, data)) in html  # a chip that plays: its own card on Week
    assert WV.forecast_view(plan, data)["times"] == ("three times" if plan.chips.chip.name == AV.C.TRIPLE_CAPTAIN
                                                     else "twice")


def test_no_chip_this_week_and_the_planned_chips(moved):
    """No chip this week: no chip card; the line sits in the fold "How this was worked out". Plan shows the planned
    chips week by week (step 11f's lanes)."""
    mine, data, _, plan = moved
    line = AV.chip_line(plan, data)
    assert line.startswith("No chip this week.") and WL.cards(plan, data)["chip"] is None
    assert escape(line) not in WLR.cards(WL.cards(plan, data))
    rows = AV.plan_rows(plan, data)
    assert [r["chip"] for r in rows[1:]] == [AV.CV.tag(w.chip) if w.chip else "" for w in plan.weeks[1:]]


# ---------- 4. your team: three views ----------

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
    html = WLR.team(v, "forecast", WL.team_line(v, "forecast"), [])
    assert html.count("class='wl-tr'") == 11 and WL.team_head(plan) == f"{WV.formation(plan)} · after the moves"
    assert "href='?section=week&player=201'" in html and "<span class='wl-tag c'>C</span>" in html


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


def gw12_live(finished: bool = True, off: dict | None = None) -> L.Live:
    """GW12's results for the pitch world: club c plays club c + 1 (c odd). Points by hand.
    off (step 4.6): players with 0 minutes and these points (else everyone played 90 minutes)."""
    club = dict(zip(fake_pitch.players()["player_id"].astype(int), fake_pitch.players()["team_id"].astype(int)))
    points = {109: 12, 105: 8, 201: 3, 204: 1, 113: 9}
    off = off or {}
    fid = {c: 1200 + (c if c % 2 else c - 1) for c in range(1, 9)}
    elements = [fake_live.element(pid, [fid[c]] if c != 6 else [], minutes=0 if pid in off else 90,
                                  total_points=off.get(pid, points.get(pid, 2)))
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
    html = WLR.team(v, "result", WL.team_line(v, "result"), [])
    assert html.count("class='wl-tr'") == 11 and "class='ln up'" in html  # Mid B (12) beat his 3.0


def test_the_season_view_and_r4s_line(moved):
    mine, data, _, plan = moved
    assert WV.season_view(plan, data, None)["loading"]
    so = so_far({201: 12.0, 113: -6.0})
    v = WV.season_view(plan, data, so)
    rows = {r["player_id"]: r for r in v["rows"]}
    assert rows[201]["gap"] == pytest.approx(12.0) and rows[113]["gap"] == pytest.approx(-6.0)
    assert v["lines"][-1] == ("Regular starters average +3 vs model, partly because the model allows for being "
                              "dropped. Star Mid leads this XI with +12.")
    notes = WL.team_notes(v, "season", plan, so)
    assert notes == ["Expected: back-test to GW11 (in-sample), saved forecasts after."]  # risk R4's line
    html = WLR.team(v, "season", WL.team_line(v, "season"), notes)
    assert "back-test to GW11 (in-sample)" in html and "<span class='good'>+12</span>" in html
    assert "<span class='bad'>−6</span>" in html
    assert WV.PV.LOADING in WLR.team(WV.season_view(plan, data, None), "season", {}, [])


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


# Step 11.1d: the page tests of Week lean (with a fake team, each view, no team ID) are in test_app_week_lean.py.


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
    assert "Flagged by FPL" not in texts(at) and "YOUR TEAM" in texts(at) and not at.exception
    assert "Nobody in your 15 is flagged" in texts(at)  # step 11.1d: the Flags row says None


def test_the_advice_is_made_once_per_state(week_page, monkeypatch):
    calls = []
    real = AV.build
    monkeypatch.setattr(AV, "build", lambda *a, **k: calls.append(1) or real(*a, **k))
    at = run(with_secret())
    at.button_group(key=S.LINEUP_KEY).set_value("season")
    run(at)
    assert len(calls) == 1


# ---------- step 4.6: last week as FPL counts it (automatic substitutions, the vice-captain) ----------

TEAM_ID = fake_pitch.fake_fpl.TEAM_ID  # the fake one: FPL has no team with this ID
VALID_SLOTS = [101, 103, 104, 105, 106, 108, 109, 110, 111, 113, 114, 102, 107, 112, 115]  # a 4-4-2; bench keeper first
OFF = {104: 0, 107: 0, 113: 0}  # Back B did not play; club 6 has no match (Back E on the bench, the captain Striker A)
FPL_LIST = [(104, 112), (113, 115)]  # FPL's automatic substitutions: Mid E for Back B, Striker C for Striker A
# FPL's total by hand: the 11 after the substitutions (Keeper A 2, Back A 2, Back C 8, Back D 2, Mid B 12, Mid C 2,
# Mid D 2, Striker B 2, Mid E 2, Striker C 2) and the vice-captain Mid A twice (2 x 2), as the captain did not play.
FPL_TOTAL = 2 + 2 + 8 + 2 + 12 + 2 + 2 + 2 + 2 + 2 + 2 * 2
SUBS_WORDS = "Mid E came on for Back B, Striker C came on for Striker A."


def fpl_with(subs) -> fake_pitch.fake_fpl.FakeFPL:
    """The pitch world's FPL answers with a valid 11 at the GW12 deadline and FPL's automatic substitutions."""
    fpl = fake_pitch.fpl()
    fpl.answers[fake_pitch.fake_fpl.ENTRY + "event/12/picks/"] = fake_pitch.fake_fpl.picks(
        VALID_SLOTS, fake_pitch.CAPTAIN, fake_pitch.VICE, 12, subs=subs)
    return fpl


@pytest.mark.parametrize("subs", [FPL_LIST, []], ids=["fpls-list", "fpls-rule"])
def test_step_46_last_week_counts_fpls_automatic_substitutions(moved, subs):
    """A finished gameweek where a starter played 0 minutes gives FPL's total: once from FPL's automatic_subs, once
    from the fallback rule (FPL's answer lists none). Step 4.5.1's projection follows the same 11."""
    _, data, _, _ = moved
    answers = REAL_FETCH(TEAM_ID, get=fpl_with(subs))
    assert answers.automatic_subs.values.tolist() == [list(x) for x in subs]
    now = gw12_live(off=OFF)
    final = RM.final_team(answers.picks, answers.active_chip, now, answers.automatic_subs, WV.positions_of(data))
    assert final.team.points == FPL_TOTAL == 40 and final.subs == FPL_LIST
    assert final.source == (RM.FPL_SUBS if subs else RM.RULE_SUBS) and final.vice_used and final.doubled == 108
    before = L.team_so_far(answers.picks, answers.active_chip, now)
    assert before.points == FPL_TOTAL - 2 - 2 - 2 == 34  # step 4.5's count: Back B's 0, no one on, no vice
    p = TV.projected(final.team, now.matches, gw12_projection())
    q = TV.projected(before, now.matches, gw12_projection())
    # 3.0 each: before, 10 starters (Striker A has no match, so no projection); after, the final 11
    # (all with a match), and the vice Mid A twice
    assert q.total == pytest.approx(10 * 3.0) and p.total == pytest.approx(12 * 3.0)
    r = WV.team_result(final.team, p, WV.names_of(data), live=False, average=(48, True), final=final)
    assert r["points"] == r["compare"]["points"] == FPL_TOTAL
    assert r["subs"] == (f"FPL's automatic substitutions: {SUBS_WORDS}" if subs else
                         f"Automatic substitutions by FPL's rule (FPL listed none): {SUBS_WORDS}")
    assert r["captain"] == "Captain Striker A played 0 minutes: the vice-captain Mid A counted instead."
    assert r["bench"] == "Bench: 2 points, not counted."  # Keeper B; Back B, Back E and Striker A scored 0
    html = WR.result(r)
    assert escape(r["subs"]) in html and escape(r["captain"]) in html and "this page does not" not in html


def test_step_46_no_one_doubled_and_triple_captain_words(moved):
    _, data, _, _ = moved
    answers = REAL_FETCH(TEAM_ID, get=fpl_with([]))
    now = gw12_live(off={**OFF, 108: 0})  # the vice did not play either
    final = RM.final_team(answers.picks, answers.active_chip, now, answers.automatic_subs, WV.positions_of(data))
    p = TV.projected(final.team, now.matches, gw12_projection())
    r = WV.team_result(final.team, p, WV.names_of(data), live=False, final=final)
    assert final.doubled is None and r["captain"] == ("The captain and the vice-captain played 0 minutes: no one "
                                                       "counted twice.")
    tc = RM.final_team(answers.picks, L.TRIPLE_CAPTAIN, gw12_live(off=OFF), None, WV.positions_of(data))
    r = WV.team_result(tc.team, p, WV.names_of(data), live=False, final=tc)
    assert r["chip"] == "Triple Captain: the vice-captain counted three times." and tc.team.points == FPL_TOTAL + 2
    tc0 = RM.final_team(answers.picks, L.TRIPLE_CAPTAIN, now, None, WV.positions_of(data))
    r = WV.team_result(tc0.team, p, WV.names_of(data), live=False, final=tc0)
    assert r["chip"] == "Triple Captain: the bonus is lost." and r["captain"] == ""


@pytest.mark.parametrize("subs", [FPL_LIST, []], ids=["fpls-list", "fpls-rule"])
def test_step_46_the_page_shows_fpls_total_and_the_substitutions(week_page, monkeypatch, subs):
    week_page["fpl"] = fpl_with(subs)
    monkeypatch.setattr(sources, "saved_results", lambda gw, *a, **k: gw12_live(off=OFF) if gw == 12 else None)
    at = run(with_secret())
    assert not at.exception, at.exception
    page_text = texts(at)
    assert "Last week · GW12" in page_text and f">{FPL_TOTAL}</b>" in page_text
    assert escape(SUBS_WORDS) in page_text and "the vice-captain Mid A counted instead" in page_text
    assert ("FPL&#x27;s automatic substitutions:" in page_text) == bool(subs)
    assert "this page does not" not in page_text
    assert TEAM_ID not in page_dump(at)
