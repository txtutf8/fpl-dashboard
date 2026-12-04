"""Step 6a, chunk 4: the pitch view, the move or hold, and the alerts in "Your team" (docs/steps/step-6a-this-week.md).
Step 6b: this week's moves come from the transfer plan, with the strip "Plan" (docs/steps/step-6b-transfer-plan.md).
Hand-made squads only (fake_pitch.py, tests/optimizer/fake_optimizer.py, tests/team/fake_fpl.py). No real team ID and
no real manager's data."""

import threading
import time
from html import escape

import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import fake_pitch
from app import advice_view as AV
from app import pitch as P
from app import render as R
from app import sources
from app import team_view as TV
from dataclasses import replace

from src.fpl import optimizer as O
from src.fpl import team as T
from src.fpl.optimizer import plan as PL
from test_app_page import APP, SECTION_LABELS, page, run, section_labels, tap, texts  # noqa: F401  (page: the step 5 fixture)
from test_app_team import page_dump

REAL_FETCH = T.fetch
SETTINGS = O.load_settings()


def world(data=None, settings=SETTINGS):
    """(your team, the page's data, step 6a's advice, step 6b's plan). The hand-made squad has 5 free transfers."""
    data = fake_pitch.projection_data() if data is None else data
    mine = T.build(REAL_FETCH(fake_pitch.fake_fpl.TEAM_ID, get=fake_pitch.fpl()), TV.prices_now(data))
    plan = AV.build(mine, data, settings)
    return mine, data, plan.advice, plan


# ---------- the pitch: plain inputs, so step 6a.1 can reuse it ----------

CARDS = [P.Card(1, "Raya", "GK", 4.6), P.Card(3, "Gabriel", "DEF", 5.1), P.Card(4, "Saliba", "DEF", 4.9, flagged=True),
         P.Card(5, "Timber", "DEF", 4.2), P.Card(8, "<b>Saka</b>", "MID", 6.3), P.Card(9, "Rice", "MID", 4.4),
         P.Card(13, "Haaland", "FWD", 7.8)]
BENCH = [P.Card(2, "Kepa", "GK", 1.0), P.Card(7, "Lewis-Skelly", "DEF", 2.0), P.Card(12, "Nwaneri", "MID", None)]


def test_the_pitch_takes_plain_inputs():
    html = P.pitch(CARDS, BENCH, captain=13, vice=8, out=9)
    rows = html.split("class='prow'")
    assert len(rows) == 1 + 4 + 1  # GK, DEF, MID, FWD, then the bench row
    assert "Raya" in rows[1] and "Gabriel" in rows[2] and "Rice" in rows[3] and "Haaland" in rows[4]
    assert "<span class='badge c' title='Captain'>C</span><div class='nm'>Haaland" in html
    assert "badge v" in html.split("data-pid='8'")[1].split("</div></div>")[0]
    assert "class='pc out' data-pid='9'" in html and "<span class='tag'>OUT</span>" in html
    assert "class='pc flag' data-pid='4'" in html
    assert "&lt;b&gt;Saka&lt;/b&gt;" in html and "<b>Saka</b>" not in html  # names are escaped
    assert [s.split("</span>")[0] for s in html.split("<span class='ord'>")[1:]] == ["1", "2", "3"]  # bench order
    assert ">–</div>" in html and ">7.8</div>" in html


def test_the_pitch_marks_two_moves():
    """Step 6b: this week's plan can make two moves: two OUT marks (your team) or two IN marks (the model team)."""
    html = P.pitch(CARDS, BENCH, captain=13, vice=8, out=[9, 5])
    assert html.count("<span class='tag'>OUT</span>") == 2
    assert "class='pc out' data-pid='9'" in html and "class='pc out' data-pid='5'" in html
    html = P.pitch(CARDS, BENCH, captain=13, vice=8, incoming=(9, 13))
    assert html.count("<span class='tag in'>IN</span>") == 2 and "OUT" not in html
    assert P.pitch(CARDS, BENCH, 13, 8, out=[]) == P.pitch(CARDS, BENCH, 13, 8)


def test_the_model_team_needs_no_move():
    """Step 6a.1 gives the model's own team: no out player, no OUT mark."""
    html = P.pitch(CARDS, BENCH, captain=13, vice=8)
    assert "OUT" not in html and "class='pc out'" not in html


# ---------- the advice's words ----------

def test_cards_follow_the_best_11_and_flag_fpls_flags():
    mine, data, advice, plan = world()
    starters, bench = AV.cards(plan, data)  # the 11 after this week's moves
    assert [c.player_id for c in starters] == list(plan.lineup.starters)
    assert [c.player_id for c in bench] == list(plan.lineup.bench) and bench[0].position == "GK"
    flagged = {c.player_id for c in starters + bench if c.flagged}
    assert flagged == {105}
    assert starters[0].points == pytest.approx(plan.xpts[starters[0].player_id])
    # the points on a card are next gameweek's points in the tab's table, on the same draws as step 6a
    rows = TV.rows(mine, data).set_index("player_id")
    assert plan.xpts[113] == pytest.approx(rows.loc[113, "next_pts"]) == pytest.approx(advice.xpts[113])


def test_the_pitch_the_captain_line_and_the_strip_show_one_captain():
    """Review of 3 Dec 2026: one 11 and one captain per card, after this week's moves. Here the in player Star Mid
    (201) becomes the captain; before the moves it was Striker A (113)."""
    mine, data, advice, plan = world()
    assert plan.moves == ((104, 204), (111, 201)) and advice.lineup.captain == 113  # step 6a's 11: before the moves
    lu = plan.lineup
    assert lu is plan.weeks[0].lineup and lu.captain == 201 and lu.vice == 113
    assert {201, 204} <= set(lu.starters + lu.bench) and not {104, 111} & set(lu.starters + lu.bench)
    assert AV.captain_line(plan, data) == ("Captain Star Mid, vice Striker A. The captain scores at least as much as "
                                           f"the vice in {plan.captain_better_in} of 10 simulations.")
    assert AV.plan_rows(plan, data)[0]["captain"] == "Star Mid"
    starters, bench = AV.cards(plan, data)
    html = P.pitch(starters, bench, lu.captain, lu.vice, incoming=AV.incoming(plan))
    star = html.split("data-pid='201'")[1].split("</div></div>")[0]
    assert "badge c" in star and "<span class='tag in'>IN</span>" in star and "in this week&#x27;s moves" in html
    assert html.count("<span class='tag in'>IN</span>") == 2 and "OUT" not in html
    assert "data-pid='104'" not in html and "data-pid='111'" not in html  # the players out are in the move line


def test_the_alerts_name_each_flagged_player_and_whether_he_starts():
    flags = {105: ("d", 75, "Knee injury - 75% chance of playing"), 112: ("i", 0, "Hamstring injury"),
             109: ("a", 100, "")}  # 109: available, 100%: no alert
    mine, data, advice, plan = world(fake_pitch.projection_data(flags=flags))
    lines = AV.alerts(mine, plan, data)
    assert lines == ["Back C: Doubtful, 75%. Knee injury - 75% chance of playing. Starts in the best 11.",
                     "Mid E: Injured, 0%. Hamstring injury. On the bench."]
    sold = PL.Plan(PL.MOVE, weeks=[replace(plan.weeks[0], moves=((105, 204),))])
    assert AV.alerts(mine, sold, data)[0] == ("Back C: Doubtful, 75%. Knee injury - 75% chance of playing. Sold in "
                                              "this week's moves.")
    html = R.flag_alerts(lines, AV.CHANCE_NOTE)
    assert "Flagged by FPL" in html and "The projections already use FPL&#x27;s chance of playing." in html
    assert R.flag_alerts([], AV.CHANCE_NOTE) == ""


def test_a_hidden_player_in_your_squad_gets_an_alert_and_can_be_sold():
    flags = {112: ("u", 0, "Has joined Getafe on loan")}
    mine, data, advice, plan = world(fake_pitch.projection_data(flags=flags))
    assert any(line.startswith("Mid E: Unavailable, 0%. Has joined Getafe on loan.") for line in
               AV.alerts(mine, plan, data))
    assert any(m.out_id == 112 for m in advice.moves) and all(m.in_id != 203 for m in advice.moves)


def test_the_move_line_the_captain_line_and_the_table():
    """5 free transfers: the plan makes two moves this week (no hit). Step 6a's best single move is still listed."""
    mine, data, advice, plan = world()
    assert advice.status == O.MOVE and advice.suggested.out_id == 112 and advice.suggested.in_id == 201
    assert plan.status == PL.MOVE and plan.moves == ((104, 204), (111, 201)) and plan.hit == 0
    c = plan.chosen
    later, now = sum(len(w) for w in c.weeks[1:]), c.this_week
    assert later and now.weeks == (plan.moves,) + ((),) * 5  # rule (b): this week's moves, then hold
    assert AV.move_line(plan, data) == (f"This week: Back B → Club 1 Def, Mid D → Star Mid. These moves, then hold, "
                                        f"gain +{now.gain:.1f} points over 6 gameweeks, better in {now.better_in} of "
                                        f"10. The whole plan gains +{c.gain:.1f} points over 6 gameweeks, better in "
                                        f"{c.better_in} of 10. It makes {later} more moves later.")
    assert c.gain >= advice.suggested.gain  # never worse than step 6a
    assert AV.captain_line(plan, data).startswith("Captain Star Mid, vice Striker A.")  # after this week's moves
    rows = AV.move_rows(advice, data, plan.moves)
    assert len(rows) == 3 and not any(r["suggested"] for r in rows)  # this week is a pair, not one of the singles
    table = R.moves_table(rows)
    assert "Best single moves" in table and "(this week)" not in table and "Bank after" in table


def test_one_move_a_week_marks_step_6as_move():
    """max_moves 1: this week's move is step 6a's suggestion, marked in the table."""
    mine, data, advice, plan = world(settings=replace(SETTINGS, max_moves=1))
    assert plan.moves == ((advice.suggested.out_id, advice.suggested.in_id),)
    line = AV.move_line(plan, data)
    assert line.startswith("This week: Mid E → Star Mid. This move, then hold, gains +") and "whole plan" in line
    rows = AV.move_rows(advice, data, plan.moves)
    assert rows[0]["suggested"] and not rows[1]["suggested"]
    assert "Mid E → Star Mid <b>(this week)</b>" in R.moves_table(rows)


def test_hold_save_and_no_move_lines():
    mine, data, advice, plan = world()
    # Step 6b.1: the chips' margins too, else a Wildcard beats a plan that holds every week.
    hold = AV.build(mine, data, replace(SETTINGS, min_gain=1000.0, hit_min_gain=1000.0, chip_min_gain=1000.0,
                                        wildcard_min_gain=1000.0))
    assert hold.status == PL.HOLD and hold.moves == ()
    line = AV.move_line(hold, data)
    assert line.startswith("Hold: save the transfer. No plan passes the margin. The best plan (Back B → Club 1 Def, "
                           "Mid D → Star Mid this week) gains +") and "of 10." in line
    assert [r["moves"] for r in AV.plan_rows(hold, data)] == ["Save"] * 6
    saving = PL.Plan(PL.SAVE, chosen=PL.Candidate(((), ((104, 204), (111, 201)), ()), 3.04, 0.75, 0),
                     settings={"horizon": 3})
    assert AV.move_line(saving, data) == ("This week: save the transfer. The plan gains +3.0 points over 3 gameweeks, "
                                          "better in 7 of 10. It makes 2 moves later.")
    hit = PL.Plan(PL.MOVE, weeks=[PL.Week(13, ((104, 204), (111, 201)), 1, 4, 0, None, 0.0, True)],
                  chosen=PL.Candidate((((104, 204), (111, 201)),), 2.5, 0.85, 4), settings={"horizon": 1})
    assert AV.move_line(hit, data) == ("This week: Back B → Club 1 Def, Mid D → Star Mid (−4). The plan gains +2.5 "
                                       "points over 1 gameweek (hits taken off), better in 8 of 10.")
    broke = T.Team(mine.last_gameweek, mine.squad_gameweek, None, mine.squad.assign(selling_price=3.0), 0.0, None,
                   mine.free_transfers, mine.chips)
    none = AV.build(broke, data, SETTINGS)
    assert none.status == PL.NO_MOVE and AV.move_line(none, data) == "Hold: no move fits the bank."


def test_the_plan_strip():
    """One row per gameweek: the moves or "Save", the hit, the captain, the free transfers; this week fixed."""
    mine, data, advice, plan = world()
    rows = AV.plan_rows(plan, data)
    assert [r["gameweek"] for r in rows] == list(range(13, 19))
    assert rows[0] == {"gameweek": 13, "moves": "Back B → Club 1 Def, Mid D → Star Mid", "hit": 0, "free": 5,
                       "captain": "Star Mid", "fixed": True, "chip": ""}  # step 6b.1: no chip this week
    assert not any(r["fixed"] for r in rows[1:])
    html = R.plan_strip(rows)
    assert html.count("role='listitem'") == 6 and html.count("planned, can change") == 5 and ">fixed<" in html
    assert "Captain Star Mid · 5 free transfers" in html and "class='hit'" not in html
    rows[1] = {**rows[1], "hit": 4, "moves": "<b>A</b> → B"}
    html = R.plan_strip(rows)
    assert "<span class='hit'>−4</span>" in html and "&lt;b&gt;A&lt;/b&gt;" in html  # names are escaped
    assert R.plan_strip([]) == ""


def test_rule_8_notes_stale_data_and_low_confidence():
    rows = fake_pitch.world.engine_rows()
    rows.loc[rows["player_id"] == 113, "history_matches"] = 0  # the captain is a new signing: low, "new player"
    mine, data, advice, plan = world(fake_pitch.projection_data(rows=rows))
    assert AV.notes(plan, data, None) == ["Low confidence: Striker A (new player). These numbers stand on little "
                                          "data."]
    _, data2, _, plan2 = world()
    assert AV.notes(plan2, data2, []) == []
    assert AV.notes(plan2, data2, ["The daily file is 31 hours old."]) == [AV.STALE_NOTE]


def test_the_settings_line_records_what_the_page_used():
    mine, data, advice, plan = world()
    data.made_at = pd.Timestamp("2026-12-02T14:05Z")
    assert AV.settings_line(advice, data, 2.4, plan) == ("For your squad at the GW12 deadline. Settings: horizon 6, "
                                                         "7 of 10, 1.0 point; with a hit 8 of 10, 2.0 points; up to 2 "
                                                         "moves a week, 20 plans kept; a chip 7 of 10 and 2.0 points "
                                                         "against waiting, a Wildcard 8 of 10 and 6.0 points. "
                                                         "Projections made 14:05 UTC. "
                                                         "Built in 2 s.")


def test_the_advice_card():
    mine, data, advice, plan = world()
    starters, bench = AV.cards(plan, data)
    pitch = P.pitch(starters, bench, plan.lineup.captain, plan.lineup.vice, incoming=AV.incoming(plan))
    html = R.advice_card(13, pitch, AV.move_line(plan, data),
                         AV.captain_line(plan, data), R.moves_table(AV.move_rows(advice, data, plan.moves)),
                         ["A note."], AV.settings_line(advice, data, None, plan), 2000,
                         R.plan_strip(AV.plan_rows(plan, data)))
    for text in ("Best 11 for GW13", "This week: Back B → Club 1 Def, Mid D → Star Mid", "Captain Star Mid",
                 "Best single moves", "A note.", "Settings: horizon 6", "share of 2,000 simulated runs",
                 "aria-label='Plan'", "planned, can change", "hits taken off"):
        assert text in html, text
    assert html.count("<span class='tag in'>IN</span>") == 2 and "<span class='tag'>OUT</span>" not in html
    assert html.index("class='pitch'") < html.index("aria-label='Plan'") < html.index("Best single moves")


def test_no_rows_no_advice():
    mine, data, *_ = world()
    with pytest.raises(AV.AdviceError):
        AV.build(mine, fake_pitch.projection_data(engine_rows=False), SETTINGS)


# ---------- the background work: advice for another squad never shows ----------

def test_fresh_waits_for_this_keys_result():
    bg = sources.Background()
    bg.get("advice", "old", lambda: "old squad", wait=True)
    gate = threading.Event()

    def slow():
        gate.wait(5)
        return "new squad"

    threading.Timer(0.2, gate.set).start()
    res, stale = bg.get("advice", "new", slow, fresh=True)
    assert res.value == "new squad" and not stale


# ---------- the whole page (Streamlit's test runner) ----------

@pytest.fixture
def pitch_page(page, monkeypatch):
    """The step 5 page with the pitch world and its FPL answers."""
    monkeypatch.delenv(T.ENV, raising=False)
    state = {"data": fake_pitch.projection_data(), "fpl": fake_pitch.fpl()}
    monkeypatch.setattr(sources, "projection_data", lambda *a, **k: state["data"])
    monkeypatch.setattr(T, "fetch", lambda team_id: REAL_FETCH(team_id, get=state["fpl"]))
    st.cache_data.clear()
    yield state
    st.cache_data.clear()


def with_secret() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30)
    at.secrets[T.ENV] = fake_pitch.fake_fpl.TEAM_ID
    return at


def test_the_pitch_shows_at_the_top_of_your_team(pitch_page):
    at = run(with_secret())
    page_text = texts(at)
    for text in ("Best 11 for GW13", "This week: Back B → Club 1 Def, Mid D → Star Mid",
                 "<span class='tag in'>IN</span>", "Flagged by FPL", "Back C: Doubtful, 75%",
                 "already use FPL&#x27;s chance of playing", "Captain Star Mid, vice Striker A",
                 "For your squad at the GW12 deadline. Settings: horizon 6, 7 of 10, 1.0 point;", "Starting 11",
                 "aria-label='Plan'", "planned, can change"):
        assert text in page_text, text
    assert page_text.index("Best 11 for GW13") < page_text.index("Starting 11")  # the pitch comes first
    assert fake_pitch.fake_fpl.TEAM_ID not in page_dump(at)
    assert not at.warning and not at.error


def test_a_squad_with_no_flagged_player_shows_every_tab(pitch_page):
    """Found 4 Dec 2026: with no one in your 15 flagged, the flag box is empty, and Streamlit 1.67 stopped the page on
    an empty st.html. "Your team" ended with an error, and the Model team and Track record tabs did not show.
    Step 11b: Week holds Your team; the bar's four sections still show, and another section opens."""
    pitch_page["data"] = fake_pitch.projection_data(flags={})
    at = run(with_secret())
    page_text = texts(at)
    assert not at.exception, at.exception
    assert not at.error
    assert "Flagged by FPL" not in page_text
    assert "Best 11 for GW13" in page_text  # the pitch still shows
    assert section_labels(at) == SECTION_LABELS  # the section bar after it is there too
    assert "Starting 11" in page_text  # the rest of Your team comes after the empty flag box
    assert "Scoreboard" in texts(tap(at, "record"))


def test_the_page_shows_html_only_through_show_in():
    """One rule for every part of the page: an empty part shows nothing, never an error (show_in)."""
    import re
    from pathlib import Path
    source = Path(APP).read_text(encoding="utf-8")
    calls = [line.strip() for line in source.splitlines() if re.search(r"\.html\(", line)]
    assert calls == ["where.html(html)"], calls


def test_no_team_id_no_pitch(pitch_page):
    at = run(AppTest.from_file(APP, default_timeout=30))
    assert "Best 11 for" not in texts(at) and "Your team is not set up" in texts(at)


def test_without_the_models_rows_the_page_says_so(pitch_page):
    pitch_page["data"] = fake_pitch.projection_data(engine_rows=False)
    at = run(with_secret())
    assert escape(AV.NO_INPUTS) in texts(at) and "Starting 11" in texts(at)


def test_a_broken_settings_file_shows_a_message_and_the_rest_works(pitch_page, monkeypatch, tmp_path):
    bad = tmp_path / "optimizer.json"
    bad.write_text('{"horizon": 6}')
    monkeypatch.setattr(sources, "OPTIMIZER_FILE", bad)
    at = run(with_secret())
    assert "The optimizer&#x27;s settings did not load" in texts(at) and "Starting 11" in texts(at)


def test_the_advice_is_made_once_per_state(pitch_page, monkeypatch):
    calls = []
    real = AV.build

    def counted(*a, **k):
        calls.append(time.monotonic())
        return real(*a, **k)

    monkeypatch.setattr(AV, "build", counted)
    at = run(with_secret())
    at.run(timeout=30)
    assert len(calls) == 1


# ---------- step 6b.1: the chips ----------

def test_your_chips_left_go_to_the_optimizer():
    """Step 1.8's chips table (set, name, start, stop, status, used_in) becomes the chips left and the last Free Hit."""
    mine, *_ = world()
    t = mine.chips
    left = AV.chips_left(mine)
    want = {(n, int(s)) for n, s, st in zip(t["name"], t["set"], t["status"]) if st == "left"}
    assert {(c.name, c.set) for c in left.chips} == want
    fh = pd.DataFrame([{"set": 1, "name": "freehit", "start": 2, "stop": 19, "status": "used", "used_in": 12},
                       {"set": 2, "name": "freehit", "start": 20, "stop": 38, "status": "left", "used_in": None}])
    got = AV.chips_left(replace(mine, chips=fh))
    assert got.free_hit_last == 12 and [(c.name, c.start, c.stop, c.set) for c in got.chips] == [("freehit", 20, 38, 2)]
    assert AV.chips_left(replace(mine, chips=fh.iloc[0:0])) is None


def test_the_card_says_which_chip_to_play():
    """Two chips left, both ending at this deadline (GW13): the one with more points plays, without the margin; the
    other is lost. The card leads with the chip line; the strip tags the week; the note says what FPL does not show."""
    mine, data, _, _ = world()
    ending = pd.DataFrame([{"set": 1, "name": n, "start": 1, "stop": 13, "status": "left", "used_in": None}
                           for n in ("bboost", "3xc")])
    plan = AV.build(replace(mine, chips=ending), data, SETTINGS)
    assert AV.chip_plays(plan) and AV.makes_move(plan) and plan.chips.chosen.last
    line = AV.chip_line(plan, data)
    assert line.startswith("Play ") and "points against waiting, better in" in line
    assert line.endswith("Set 1 ends at this deadline, so the chip plays when it gains anything (no margin).")
    rows = AV.plan_rows(plan, data)
    assert rows[0]["chip"] in ("TC", "BB") and all(r["chip"] == "" for r in rows[1:])
    lines = AV.chip_lines(plan, data)
    assert lines[0].startswith("Not planned: ") and lines[0].endswith("If nothing changes, it is lost at its set's end.")
    assert lines[1] == ("Set 1 ends at the GW13 deadline: 2 chips left, 1 deadline. One chip a gameweek: 1 will be "
                        "lost.")
    assert lines[-1] == "If you already played a chip for GW13, this advice does not know it. FPL shows a chip only " \
                        "after the deadline."
    strip = R.plan_strip(rows, lines=lines)
    assert f"<span class='chip' aria-hidden='true'>{rows[0]['chip']}</span>" in strip and "class='pnote chipnote'" in strip
    html = R.advice_card(13, "", AV.move_line(plan, data), "", "", [], "", plan_html=strip, moved=True, chip=line,
                         chip_plays=True)
    assert html.split("class='pnote mv'><b>")[1].startswith(escape(line))  # the chip leads the move card
    assert "k-move" in html
    used = ending.assign(status="used", used_in=5)
    none = AV.build(replace(mine, chips=used), data, SETTINGS)
    assert AV.chip_line(none, data) == "No chips left to play." and AV.chip_lines(none, data) == []
    assert not AV.chip_plays(none)


def test_no_chip_this_week_is_a_line_under_the_move():
    mine, data, _, plan = world()
    line = AV.chip_line(plan, data)
    assert line.startswith("No chip this week.")
    html = R.advice_card(13, "", "This week: save the transfer.", "", "", [], "", chip=line)
    assert html.split("class='pnote mv'><b>")[1].startswith("This week: save the transfer.")
    assert f"<p class='pnote chipnote'>{escape(line)}</p>" in html
