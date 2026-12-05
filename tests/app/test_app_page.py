"""Step 5: the whole page runs (Streamlit's test runner), with the fake world in place of the real data.
Step 11b: the four tabs became four sections (Week, Players, Plan, Record). Only the open section runs, so each test
opens the section it checks: from the page address (at_section) or with a tap on a tab (tap).
Step 11.1b: the tab bar at the bottom (five links, Advanced is new) replaces the section bar. A tap on a tab sets the
page address (?section=plan) and the page runs again: tap() does the same."""

import time
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import fake_app as fake
from app import freshness, sources
from src.fpl import team
from src.fpl.team import read as team_read

APP = str(Path(__file__).resolve().parents[2] / "app" / "streamlit_app.py")


def no_real_fpl(*args, **kwargs):
    raise AssertionError("A test asked FPL for a real team")


@pytest.fixture
def page(monkeypatch, tmp_path):
    """The page with fake projections and fake step 4 tables (two variants: the comparison card shows)."""
    with pytest.MonkeyPatch.context() as mp:  # step 4's fake world replaces step 2's functions only while it builds
        backtest, vf = fake.record_tables(mp, tmp_path, ("main", "b"))
        live, _ = fake.record_tables(mp, tmp_path / "live", ("main", "b"), kind="live")
    tables = {"live": live, "backtest": backtest}
    monkeypatch.setattr(sources, "projection_data", lambda *a, **k: fake.projection_data())
    monkeypatch.setattr(sources, "record_data",
                        lambda kind, *a, **k: sources.RecordData(kind, tables[kind], sources.variants(vf)))
    monkeypatch.setattr(sources, "projection_key", lambda *a, **k: "p-test")
    monkeypatch.setattr(sources, "record_key", lambda kind, *a, **k: f"{kind}-test")
    monkeypatch.setattr(sources, "main_variant", lambda *a, **k: "main")
    # The data age, the warnings and the spot check read step 1's fake files (main from GW1, files for GW1 and GW2).
    monkeypatch.setattr(sources, "DATA_DIR", fake.saved_data(tmp_path / "saved"))
    monkeypatch.setattr(sources, "VARIANTS_FILE", vf)
    monkeypatch.setattr(freshness, "utc_now", lambda: fake.FRESH)
    # Step 1.8: no test reads a real team from FPL, also when FPL_TEAM_ID is set on the computer that runs the tests.
    monkeypatch.delenv(team.ENV, raising=False)
    monkeypatch.setattr(team, "fetch", no_real_fpl)
    # Step 4.5: no test reads FPL's live answers or picks (src.fpl.live looks up this reader at each call).
    monkeypatch.setattr(team_read, "get_json", no_real_fpl)
    st.cache_resource.clear()
    yield
    st.cache_resource.clear()


def texts(at: AppTest) -> str:
    """All text on the page: Markdown, captions, info boxes and HTML blocks."""
    parts = [e.value for e in at.markdown] + [e.value for e in at.caption] + [e.value for e in at.info]
    parts += [getattr(e, "proto", None) and e.proto.body or "" for e in at.get("html")]
    parts += [nav_html(at, key) for key in ("hdr", "advanced", "tabs", "week_adv")]  # step 11.1b: the nav boxes;
    #                                                                     step 11.1d: Week's Advanced row and R18
    parts += [nav_html(at, key) for key in ("player_found", "player_chips", "player_adv")]  # step 11.1e: Player
    parts += [nav_html(at, key) for key in ("players_map", "players_found", "players_cards", "players_list",
                                            "players_adv")]  # step 11.1f: Players lean
    parts += [nav_html(at, "plan_adv")]  # step 11.1g: Plan's Advanced row and R18
    parts += [component_html(at, key) for key in ("record", "backtest", "spot")]  # step 11.1c: Record's boxes
    return "\n".join(str(p) for p in parts)


def run(at: AppTest) -> AppTest:
    at.run(timeout=30)
    assert not at.exception, [e.value for e in at.exception]
    return at


SECTION_LABELS = ["Week", "Players", "Plan", "Record", "Advanced"]


def at_section(section: str | None = None) -> AppTest:
    """Step 11b: the page, opened from an address with ?section=<section> (no section: the bare address)."""
    at = AppTest.from_file(APP, default_timeout=30)
    if section is not None:
        at.query_params["section"] = section
    return at


def follow(at: AppTest, link: str) -> AppTest:
    """Step 11.1b: a tap on a link of the header, the tab bar or the Advanced tab. The link (or its tap handler, in a
    browser) makes the page address the link's address; then the page runs."""
    from app import nav
    for name in list(at.query_params):
        del at.query_params[name]
    for name, value in nav.address(link).items():
        at.query_params[name] = value
    return run(at)


def tap(at: AppTest, section: str) -> AppTest:
    """Step 11.1b: a tap on a tab ("week", "players", "plan", "record" or "advanced"), and the page that follows."""
    import re
    links = dict((s, h) for h, s in re.findall(r"<a href='(\?section=(\w+))'", nav_html(at, "tabs")))
    return follow(at, links[section])


def component_html(at: AppTest, key: str) -> str:
    """The HTML of a component box by its key (a nav box, Record's box; its HTML is its data). "": not shown."""
    import json
    found = [e for e in at.get("bidi_component") if key in e.proto.id]
    return json.loads(found[0].proto.json)["html"] if found else ""


def table_rows(at: AppTest) -> list[int]:
    """The player ids of the Players list, in order (step 11.1f: one link per row, in a nav box)."""
    import re
    return [int(x) for x in re.findall(r"<a class='pv-row[^']*' href='\?section=players&amp;player=(\d+)'",
                                       component_html(at, "players_list"))]


def nav_html(at: AppTest, key: str) -> str:
    """Step 11.1b: the HTML of a nav box ("hdr": the header, "tabs": the tab bar, "advanced": the Advanced index).
    "": not shown."""
    return component_html(at, key)


def section_labels(at: AppTest) -> list[str]:
    """The words of the tab bar, in order (Week · Players · Plan · Record · Advanced)."""
    import re
    return re.findall(r"aria-hidden='true'>(\w+)</a>", nav_html(at, "tabs"))


def selected_tab(at: AppTest) -> str | None:
    """The tab the bar shows as selected (aria-current), as its address word."""
    import re
    found = re.findall(r"<a href='\?section=(\w+)' aria-current='page'>", nav_html(at, "tabs"))
    return found[0] if found else None


def test_expected_so_far_starts_in_the_background_and_no_screen_shows_it(page, monkeypatch):
    """Step 11a: the page starts expected so far with its own key and does not wait for it. Steps 11c on show it."""
    import threading
    started = threading.Event()
    release = threading.Event()

    def slow(*a, **k):
        started.set()
        release.wait(20)  # still running when the page is done: the page did not wait
        return {}

    monkeypatch.setattr(sources, "season_so_far", slow)
    monkeypatch.setattr(sources, "season_so_far_key", lambda *a, **k: "so_far-test")
    at = run(AppTest.from_file(APP, default_timeout=30))
    assert started.wait(10)
    release.set()
    words = texts(at).lower()
    assert "expected so far" not in words and "vs model" not in words


def test_every_section_shows_todays_tab_with_every_element(page):
    """Step 11.1c: Record is the lean screen (the test, then one row per answer). Step 11e: Players is the new screen.
    Week (Your team) and Plan (Model team) have their own tests: test_app_team.py, test_app_model_team.py."""
    at = run(at_section("players"))
    assert section_labels(at) == SECTION_LABELS
    page_text = texts(at)
    assert "FPL·ORBIT" in page_text  # step 5.2: the page's name. Step 11b: no tagline ("Data updated after")
    assert "Data updated after" not in page_text
    # Players (step 11.1f): opens on MID (no All) and the sort Next 6; the map, the cards, the list, the Advanced row
    assert at.button_group(key="position").value == "MID" and at.button_group(key="position").options == [
        "GK", "DEF", "MID", "FWD"]
    assert at.selectbox(key="lean_sort").value == "Next 6"
    for text in ("VALUE MAP", "points GW13–38", "The steeper the line, the more points each extra £m buys.",
                 "BEST VALUE", "pts next 6", "Advanced metrics", "value per £m", "hot and cold", "price tonight"):
        assert text in page_text, text
    assert table_rows(at) == [21, 22]  # Mid One, Cheap Mid: by Next 6
    for gone in ("so far · vs model", "The ranking uses only the forecast from now", "under 2, 2–3, 3–4, 4–5",
                 "The value map needs one position"):
        assert gone not in page_text, gone  # step 11e's list line, sentence and key, and the All note
    # Step 11c: the panel "How the number is built" moved to the Player page; the table links each name to it
    assert "How the number is built" not in page_text and "Step 1 · Minute buckets" not in page_text
    assert "WHAT&#x27;S BEHIND IT" not in page_text  # Record is closed: its code did not run
    # Record (step 11.1c): the test, then the rows; How far off opens first with the live record's numbers
    at = run(at_section("record"))
    time.sleep(0.3)  # the back-test thread (fake: instant)
    run(at)
    page_text = texts(at)
    for text in ("THE TEST", "No pass or fail bar yet.", "WHAT&#x27;S BEHIND IT", "How far off", "Season so far",
                 "Our top 20", "Our captain", "Typical error by real points", "Week by week",
                 "Tuned on these, so flattering.", "Each projection is saved at the deadline and cannot change later",
                 "Average error", "Overall bias", "Top-10 hit rate", "Against FPL's projection", "Floor to ceiling",
                 "Too high or too low", "Why we missed", "Biggest misses", "Running hot, running cold",
                 "Luck: goals against xG", "Model comparison", "Advanced metrics"):
        assert text in page_text, text
    assert "Price forecast" not in page_text  # step 11.1f: Advanced › Price tonight (lean decision 10)


def test_filter_and_the_back_test_line(page):
    at = run(at_section("players"))
    time.sleep(0.3)
    at.text_input(key="search").input("Striker")
    run(at)
    assert "href='?section=players&amp;player=31'" in nav_html(at, "players_found")  # step 11.1f: any position
    assert table_rows(at) == [21, 22]  # the list keeps its position (MID)
    tap(at, "record")  # step 11.1c: no Live / Back-test switch; R4's back-test line sits in How far off
    time.sleep(0.3)
    run(at)
    assert "Back-test, " in texts(at) and "Tuned on these, so flattering." in texts(at)


def test_fresh_data_shows_its_age_and_no_warning(page):
    """Step 11b: the header's dot is green ("ddot" without "warn"). Step 11.1b: the age reads "Data 7 h" (picture 01;
    screen readers hear "Data 7 h old")."""
    at = run(AppTest.from_file(APP, default_timeout=30))
    page_text = texts(at)
    assert "<span class='ddot' aria-hidden='true'></span>Data 7 h<span class='sr'> old." in page_text
    assert "Check the data" not in page_text and "ddot warn" not in page_text


def test_old_data_shows_the_warning_banner(page, monkeypatch):
    monkeypatch.setattr(freshness, "utc_now", lambda: fake.OLD)
    (sources.DATA_DIR / "projections" / "main" / "gw02.csv.gz").unlink()
    at = run(AppTest.from_file(APP, default_timeout=30))
    page_text = texts(at)
    assert "<span class='ddot warn' aria-hidden='true'></span>Data 2 days<span class='sr'> old." in page_text  # amber
    for text in ("Check the data", "The newest daily player file is 2 days old",
                 "GW2: the deadline passed with no saved or rebuilt projection file",
                 "run Actions › Rebuild projections",
                 "GW3: the deadline is in 22 h, and the deadline copy is missing.",
                 "GW3: the deadline is in 22 h, and the projection file is missing.",
                 "run Actions › Collect FPL data, then Actions › Save projections"):
        assert text in page_text, text
    assert section_labels(at) == SECTION_LABELS and "Your team is not set up" in page_text  # the rest still shows


def test_spot_check_shows_3_players_and_picks_others(page):
    """Step 11.1c: the spot check is an Advanced screen; Record's last row links to it."""
    assert "screen=spot-check" in texts(run(at_section("record")))
    at = at_section("advanced")
    at.query_params["screen"] = "spot-check"
    run(at)
    page_text = texts(at)
    for text in ("Spot check", "Next match · GW3", "GW2 points", "the player list saved Wed 12 Aug, 05:00 UTC"):
        assert text in page_text, text
    seed = at.session_state["spot_seed"]
    at.button(key="spot_new").click()
    run(at)
    assert at.session_state["spot_seed"] != seed
    assert "Spot check" in texts(at)


def test_a_failed_data_check_does_not_stop_the_page(page, monkeypatch):
    def broken(*a, **k):
        raise OSError("disk gone")
    monkeypatch.setattr(sources, "data_status", broken)
    at = run(AppTest.from_file(APP, default_timeout=30))
    page_text = texts(at)
    assert "The data check did not run. Details: OSError: disk gone" in page_text
    assert "class='age'" not in page_text and "No data saved yet" not in page_text  # no dot, no age
    assert section_labels(at) == SECTION_LABELS and "Your team is not set up" in page_text


def test_players_fpl_hides_and_the_switch(page, monkeypatch):
    """Step 5.1: Back (12, DEF) has left. The list leaves him out; the search still finds him ("hidden by FPL"); the
    switch shows him greyed, with FPL's news."""
    monkeypatch.setattr(sources, "projection_data",
                        lambda *a, **k: fake.projection_data(hidden={12: "Has joined Getafe on loan"}))
    at = run(at_section("players"))
    at.button_group(key="position").set_value("DEF")
    run(at)
    assert at.toggle(key="show_hidden").label == "Show players FPL hides (1)"
    assert at.toggle(key="show_hidden").value is False and table_rows(at) == [41]
    at.text_input(key="search").input("Back")
    run(at)
    assert "hidden by FPL" in nav_html(at, "players_found")
    at.toggle(key="show_hidden").set_value(True)
    run(at)
    assert table_rows(at) == [41, 12]
    assert "Hidden by FPL: Has joined Getafe on loan" in nav_html(at, "players_list")


def test_sort_by_owned(page):
    """Step 5.1: the Owned sort names its number on each row ("61%", "owned")."""
    at = run(at_section("players"))
    at.selectbox(key="lean_sort").set_value("Owned")
    run(at)
    assert table_rows(at) == [21, 22]
    html = nav_html(at, "players_list")
    assert "<b class=''>61%</b><span>owned</span>" in html


def test_price_forecast_sort_line_and_the_score_on_price_tonight(page, monkeypatch, tmp_path):
    """Step 1.9: the sort "Price change" puts Sub (FPL's 150%) first; the line under the list names the hour. Step
    11.1f: the score left Record for Advanced › Price tonight (no night scored in the fake saved data)."""
    monkeypatch.setattr(sources, "projection_data",
                        lambda *a, **k: fake.with_prices(fake.projection_data(), tmp_path / "prices-src"))
    at = run(at_section("players"))
    assert "FPL's price forecast, 10:00 UTC." in texts(at)
    at.button_group(key="position").set_value("FWD")
    at.selectbox(key="lean_sort").set_value("Price change")
    run(at)
    assert table_rows(at) == [32, 31]  # Sub, Striker
    assert "Price forecast" not in texts(tap(at, "record"))
    at = follow(at, "?section=advanced&screen=price-tonight")
    words = texts(at)
    assert "HOW GOOD IS FPL&#x27;S FORECAST" in words and "No night scored yet" in words


def test_the_sort_and_the_position_stay(page):
    """The reader's sort stays when the position changes; both stay after a visit to another tab."""
    at = run(at_section("players"))
    at.selectbox(key="lean_sort").set_value("Owned")
    run(at)
    at.button_group(key="position").set_value("FWD")
    run(at)
    assert at.selectbox(key="lean_sort").value == "Owned" and table_rows(at) == [31, 32]
    tap(at, "record")
    tap(at, "players")
    assert at.button_group(key="position").value == "FWD" and at.selectbox(key="lean_sort").value == "Owned"
