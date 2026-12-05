"""Step 1.8: the "Your team" tab (docs/steps/step-1.8-your-team.md, chunk 3).
Hand-made FPL answers (tests/team/fake_fpl.py) and the step 5 fake world (fake_app.py). No real team ID."""

import sys
from html import escape
from pathlib import Path

import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "team"))

import fake_app as fake  # noqa: E402
import fake_fpl  # noqa: E402
from app import render as R  # noqa: E402
from app import team_view as TV  # noqa: E402
from src.fpl import team as T  # noqa: E402
from test_app_page import APP, SECTION_LABELS, page, run, section_labels, tap, texts  # noqa: E402,F401  (page: the step 5 fixture)

FETCHED = pd.Timestamp("2026-08-12T11:55Z")
REAL_FETCH = T.fetch


def my_team(data=None, fpl=None):
    data = fake.projection_data() if data is None else data
    answers = REAL_FETCH(fake_fpl.TEAM_ID, get=fake_fpl.page_world() if fpl is None else fpl, now=FETCHED)
    return T.build(answers, TV.prices_now(data)), data


# ---------- the rows ----------

def test_rows_follow_fpls_order_with_captain_prices_and_points():
    mine, data = my_team()
    rows = TV.rows(mine, data, fake.FRESH)
    assert rows["player_id"].tolist() == fake_fpl.PAGE_SLOTS
    assert rows["starting"].tolist() == [True] * 11 + [False] * 4
    r = rows.set_index("player_id")
    assert r.loc[31, "role"] == "C" and r.loc[21, "role"] == "V" and r.loc[11, "role"] == ""
    assert (r.loc[31, "name"], r.loc[31, "position"], r.loc[31, "club"]) == ("Striker", "FWD", "FUL")
    assert (r.loc[31, "price"], r.loc[31, "buy_price"], r.loc[31, "bought"], r.loc[31, "selling_price"]) == (9.0, 8.5, 2, 8.7)
    assert (r.loc[11, "buy_price"], r.loc[11, "selling_price"]) == (4.8, 4.9)  # first squad, GW1: 4.8; now 5.0
    assert (r.loc[41, "selling_price"], r.loc[21, "selling_price"]) == (5.7, 8.0)
    proj = data.projections
    gw13 = proj[(proj["player_id"] == 31) & (proj["target_gameweek"] == 13)]["xpts"].sum()
    assert r.loc[31, "next_pts"] == pytest.approx(gw13)
    assert r.loc[31, "to_gw38"] == pytest.approx(proj[proj["player_id"] == 31]["xpts"].sum())
    assert r.loc[31, "next_range"] == ""  # this fake world has no ranges (files before step 3d.1)


def test_players_step_2_does_not_know_show_with_dashes():
    mine, data = my_team()
    r = TV.rows(mine, data, fake.FRESH).set_index("player_id")
    assert r.loc[901, "name"] == "Player 901" and pd.isna(r.loc[901, "price"]) and pd.isna(r.loc[901, "selling_price"])
    assert pd.isna(r.loc[901, "next_pts"]) and mine.squad_value is None


def test_range_label_double_and_blank_gameweeks():
    data = fake.projection_data()
    data.projections = data.projections.assign(xpts_p10=1.0, xpts_p90=9.0, confidence="high")
    mine, _ = my_team(data)
    r = TV.rows(mine, data, fake.FRESH).set_index("player_id")
    assert r.loc[31, "next_range"] == "range 1–9 · high"
    data.made_for = 14  # clubs 1 and 4 play twice
    r = TV.rows(mine, data, fake.FRESH).set_index("player_id")
    assert r.loc[11, "next_range"] == "2 matches" and r.loc[31, "next_range"] == "range 1–9 · high"
    data.made_for = 15  # clubs 2 and 3 have no match
    r = TV.rows(mine, data, fake.FRESH).set_index("player_id")
    assert r.loc[21, "next_range"] == "no match" and r.loc[21, "next_pts"] == 0.0


def test_a_player_fpl_now_hides_stays_in_your_squad_flagged():
    data = fake.projection_data(hidden={12: "Has joined Getafe on loan"})
    mine, _ = my_team(data)
    rows = TV.rows(mine, data, fake.FRESH)
    r = rows.set_index("player_id")
    assert bool(r.loc[12, "hidden"]) and r.loc[12, "flag"] == "Unavailable"
    assert r.loc[12, "news"] == "Has joined Getafe on loan"
    html = R.team_table(rows, 13)
    assert "Hidden by FPL. Still in your squad." in html and "Has joined Getafe on loan" in html


def test_the_price_mark_of_step_1_9(tmp_path):
    data = fake.with_prices(fake.projection_data(), tmp_path)
    mine, _ = my_team(data)
    r = TV.rows(mine, data, fake.FRESH).set_index("player_id")
    assert r.loc[31, "price_mark"] == "rise" and r.loc[21, "price_mark"] == "fall" and r.loc[41, "price_mark"] == "locked"
    assert "▲ tonight" in R.team_table(TV.rows(mine, data, fake.FRESH), 13)


# ---------- the tiles, the line and the chips ----------

def test_summary_and_line():
    mine, _ = my_team()
    s = TV.summary(mine)
    assert (s["bank"], s["squad_value"], s["free_transfers"], s["free_for"], s["chips_left"]) == (0.5, None, 5, 13, 7)
    assert s["line"] == ("Your team at the GW12 deadline. Moves you made since show after the next deadline. "
                         "Read from FPL at 11:55 UTC.")
    tiles = R.team_tiles(s)
    for text in ("In the bank", "£0.5m", "Squad value if sold", "–", "Free transfers", "for GW13", "Chips left", ">7<"):
        assert text in tiles, text


def test_the_line_after_a_free_hit():
    mine = T.build(REAL_FETCH(fake_fpl.TEAM_ID, get=fake_fpl.season(), now=FETCHED), fake_fpl.PRICES_NOW)
    assert TV.line(mine).startswith("GW12 was your Free Hit. This is your squad from the GW11 deadline: it comes back "
                                    "for GW13.")


def test_the_chips_card_shows_both_sets():
    mine, _ = my_team()
    html = R.chips_card(mine.chips, 13)
    for text in ("GW1–GW19", "GW20–GW38", "Wildcard", "Free Hit", "Bench Boost", "Triple Captain", "Used GW5", "Left",
                 "From GW20", "ends at the GW19 deadline"):
        assert text in html, text
    assert "Ended" in R.chips_card(mine.chips.assign(status="ended"), 20)


def test_the_note_when_fpls_cost_differs():
    assert R.team_differs([]) == ""
    assert "In GW16, FPL&#x27;s points cost" not in R.team_differs([16])  # plain text, not escaped twice
    assert "In GW16, FPL's points cost for transfers differs" in R.team_differs([16])


# ---------- the whole page (Streamlit's test runner) ----------

def page_dump(at: AppTest) -> str:
    """Every element the page sends to the browser (all tabs), as text."""
    out = []

    def walk(node):
        proto = getattr(node, "proto", None)
        if proto is not None:
            out.append(str(proto))
        for child in (getattr(node, "children", None) or {}).values():
            walk(child)
    walk(at._tree)
    return "\n".join(out)


@pytest.fixture
def team_page(page, monkeypatch):
    """The step 5 page with FPL's answers replaced by hand-made ones, and no secret or environment variable."""
    monkeypatch.delenv(T.ENV, raising=False)
    world = {"fpl": fake_fpl.page_world()}
    monkeypatch.setattr(T, "fetch", lambda team_id: REAL_FETCH(team_id, get=world["fpl"]))
    st.cache_data.clear()
    yield world
    st.cache_data.clear()


def with_secret(value=fake_fpl.TEAM_ID) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30)
    at.secrets[T.ENV] = value
    return at


def test_no_secret_says_how_to_add_it_and_the_page_works(team_page):
    at = run(AppTest.from_file(APP, default_timeout=30))  # step 11b: the page opens on Week (your team)
    page_text = texts(at)
    assert section_labels(at) == SECTION_LABELS
    for text in ("Your team is not set up", "the number after /entry/ in the address", "share.streamlit.io",
                 "FPL_TEAM_ID = &quot;&lt;your ID&gt;&quot;"):
        assert text in page_text, text
    assert "The steeper the line, the more points each extra £m buys." in texts(tap(at, "players"))  # the page works: another section opens
    assert team_page["fpl"].calls == []


def test_a_fake_id_shows_the_team_and_never_the_id(team_page):
    at = run(with_secret())
    page_text = texts(at)
    for text in ("Your team at the GW12 deadline", "Starting 11", "Bench, in order", "Free transfers", "for GW13",
                 "Striker</span> <b>(C)</b>", "Chips", "Used GW5"):
        assert text in page_text, text
    assert team_page["fpl"].calls  # the hand-made FPL was asked
    dump = page_dump(at)
    assert "Striker" in dump  # the dump holds the page's HTML
    assert fake_fpl.TEAM_ID not in dump
    assert not at.warning and not at.exception
    for section in ("players", "plan", "record"):  # step 11b: no other section shows the ID either
        assert fake_fpl.TEAM_ID not in page_dump(tap(at, section)), section


def test_the_environment_variable_works_for_a_local_run(team_page, monkeypatch):
    monkeypatch.setenv(T.ENV, fake_fpl.TEAM_ID)
    at = run(AppTest.from_file(APP, default_timeout=30))
    assert "Your team at the GW12 deadline" in texts(at)
    assert fake_fpl.TEAM_ID not in page_dump(at)


def test_fpl_not_answering_shows_the_message_and_the_rest_works(team_page):
    team_page["fpl"] = fake_fpl.page_world(fail={fake_fpl.ENTRY + "history/"})
    at = run(with_secret())
    assert not at.warning and "FPL did not answer. Try again later." in texts(at)  # step 11d: a plain card
    assert fake_fpl.TEAM_ID not in page_dump(at)
    assert "The steeper the line, the more points each extra £m buys." in texts(tap(at, "players")) and "How far off" in texts(tap(at, "record"))


def test_an_unknown_id_and_a_bad_id_show_messages_without_the_value(team_page):
    del team_page["fpl"].answers[fake_fpl.ENTRY + "history/"]
    at = run(with_secret())
    assert not at.warning and escape(T.NO_TEAM) in texts(at)  # step 11d: messages go in a plain card
    assert fake_fpl.TEAM_ID not in page_dump(at)
    at = run(with_secret("12ab34"))
    assert not at.warning and escape(T.BAD_ID) in texts(at)
    assert "12ab34" not in page_dump(at)


def test_an_unexpected_answer_shows_a_message_without_details(team_page):
    team_page["fpl"].answers[fake_fpl.ENTRY + "history/"] = {"current": "not a list"}
    at = run(with_secret())
    assert not at.warning
    assert escape("Your team did not load: FPL's answer was not as expected. Try again later.") in texts(at)
    assert "The steeper the line, the more points each extra £m buys." in texts(tap(at, "players"))
