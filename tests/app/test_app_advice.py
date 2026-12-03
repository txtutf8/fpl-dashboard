"""Step 6a, chunk 4: the pitch view, the move or hold, and the alerts in "Your team" (docs/steps/step-6a-this-week.md).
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
from src.fpl import optimizer as O
from src.fpl import team as T
from test_app_page import APP, page, run, texts  # noqa: F401  (page: the step 5 fixture)
from test_app_team import page_dump

REAL_FETCH = T.fetch
SETTINGS = O.load_settings()


def world(data=None):
    data = fake_pitch.projection_data() if data is None else data
    mine = T.build(REAL_FETCH(fake_pitch.fake_fpl.TEAM_ID, get=fake_pitch.fpl()), TV.prices_now(data))
    return mine, data, AV.build(mine, data, SETTINGS)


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


def test_the_model_team_needs_no_move():
    """Step 6a.1 gives the model's own team: no out player, no OUT mark."""
    html = P.pitch(CARDS, BENCH, captain=13, vice=8)
    assert "OUT" not in html and "class='pc out'" not in html


# ---------- the advice's words ----------

def test_cards_follow_the_best_11_and_flag_fpls_flags():
    mine, data, advice = world()
    starters, bench = AV.cards(advice, data)
    assert [c.player_id for c in starters] == list(advice.lineup.starters)
    assert [c.player_id for c in bench] == list(advice.lineup.bench) and bench[0].position == "GK"
    flagged = {c.player_id for c in starters + bench if c.flagged}
    assert flagged == {105}
    assert starters[0].points == pytest.approx(advice.xpts[starters[0].player_id])
    # the points on a card are next gameweek's points in the tab's table
    rows = TV.rows(mine, data).set_index("player_id")
    assert advice.xpts[113] == pytest.approx(rows.loc[113, "next_pts"])


def test_the_alerts_name_each_flagged_player_and_whether_he_starts():
    flags = {105: ("d", 75, "Knee injury - 75% chance of playing"), 112: ("i", 0, "Hamstring injury"),
             109: ("a", 100, "")}  # 109: available, 100%: no alert
    mine, data, advice = world(fake_pitch.projection_data(flags=flags))
    lines = AV.alerts(mine, advice, data)
    assert lines == ["Back C: Doubtful, 75%. Knee injury - 75% chance of playing. Starts in the best 11.",
                     "Mid E: Injured, 0%. Hamstring injury. On the bench."]
    html = R.flag_alerts(lines, AV.CHANCE_NOTE)
    assert "Flagged by FPL" in html and "The projections already use FPL&#x27;s chance of playing." in html
    assert R.flag_alerts([], AV.CHANCE_NOTE) == ""


def test_a_hidden_player_in_your_squad_gets_an_alert_and_can_be_sold():
    flags = {112: ("u", 0, "Has joined Getafe on loan")}
    mine, data, advice = world(fake_pitch.projection_data(flags=flags))
    assert "Mid E: Unavailable, 0%. Has joined Getafe on loan. On the bench." in AV.alerts(mine, advice, data)
    assert any(m.out_id == 112 for m in advice.moves) and all(m.in_id != 203 for m in advice.moves)


def test_the_move_line_the_captain_line_and_the_table():
    mine, data, advice = world()
    assert advice.status == O.MOVE and advice.suggested.out_id == 112 and advice.suggested.in_id == 201
    m = advice.suggested
    assert AV.move_line(advice, data) == (f"Suggested: Mid E → Star Mid, +{m.gain:.1f} points over 6 gameweeks, "
                                          f"better in {m.better_in} of 10.")
    assert AV.captain_line(advice, data) == ("Captain Striker A, vice Mid A. The captain scores at least as much as "
                                             f"the vice in {advice.captain_better_in} of 10 simulations.")
    rows = AV.move_rows(advice, data)
    assert len(rows) == 3 and rows[0]["suggested"] and not rows[1]["suggested"]
    table = R.moves_table(rows)
    assert "Mid E → Star Mid <b>(suggested)</b>" in table and "Bank after" in table and " of 10</td>" in table


def test_hold_and_no_move_lines():
    mine, data, advice = world()
    hold = AV.build(mine, data, O.Settings(6, 2000, 20261130, 0.7, 1000.0, 1.0, None))
    assert hold.status == O.HOLD
    line = AV.move_line(hold, data)
    assert line.startswith("Hold: save the transfer. The best move (Mid E → Star Mid) gains ") and "of 10." in line
    broke = T.Team(mine.last_gameweek, mine.squad_gameweek, None, mine.squad.assign(selling_price=3.0), 0.0, None,
                   mine.free_transfers, mine.chips)
    none = AV.build(broke, data, SETTINGS)
    assert AV.move_line(none, data) == "Hold: no move fits the bank."


def test_rule_8_notes_stale_data_and_low_confidence():
    rows = fake_pitch.world.engine_rows()
    rows.loc[rows["player_id"] == 113, "history_matches"] = 0  # the captain is a new signing: low, "new player"
    mine, data, advice = world(fake_pitch.projection_data(rows=rows))
    assert AV.notes(advice, data, None) == ["Low confidence: Striker A (new player). These numbers stand on little "
                                            "data."]
    _, data2, advice2 = world()
    assert AV.notes(advice2, data2, []) == []
    assert AV.notes(advice2, data2, ["The daily file is 31 hours old."]) == [AV.STALE_NOTE]


def test_the_settings_line_records_what_the_page_used():
    mine, data, advice = world()
    data.made_at = pd.Timestamp("2026-12-02T14:05Z")
    assert AV.settings_line(advice, data, 2.4) == ("For your squad at the GW12 deadline. Settings: horizon 6, 7 of 10, "
                                                   "1.0 point. Projections made 14:05 UTC. Built in 2 s.")


def test_the_advice_card():
    mine, data, advice = world()
    starters, bench = AV.cards(advice, data)
    html = R.advice_card(13, P.pitch(starters, bench, 113, 108, 112), AV.move_line(advice, data),
                         AV.captain_line(advice, data), R.moves_table(AV.move_rows(advice, data)), ["A note."],
                         AV.settings_line(advice, data), 2000)
    for text in ("Best 11 for GW13", "Suggested: Mid E → Star Mid", "Captain Striker A", "Best moves", "A note.",
                 "Settings: horizon 6", "share of 2,000 simulated runs", "<span class='tag'>OUT</span>"):
        assert text in html, text


def test_no_rows_no_advice():
    mine, data, _ = world()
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
    for text in ("Best 11 for GW13", "Suggested: Mid E → Star Mid", "<span class='tag'>OUT</span>", "Flagged by FPL",
                 "Back C: Doubtful, 75%", "already use FPL&#x27;s chance of playing", "Captain Striker A",
                 "For your squad at the GW12 deadline. Settings: horizon 6, 7 of 10, 1.0 point.", "Starting 11",
                 "How the number is built"):
        assert text in page_text, text
    assert page_text.index("Best 11 for GW13") < page_text.index("Starting 11")  # the pitch comes first
    assert fake_pitch.fake_fpl.TEAM_ID not in page_dump(at)
    assert not at.warning and not at.error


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
