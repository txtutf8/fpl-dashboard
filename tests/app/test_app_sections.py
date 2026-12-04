"""Step 11b: the four sections (app/sections.py, the section bar in app/streamlit_app.py).

The page address holds the open section (?section=plan). A link opens that section; an unknown one opens Week.
A tap writes the section into the address; Back and Forward change the address, and the page follows.
Only the open section's code runs: a closed section reads nothing.
Hand-made data only (step 5's fake world): no real team ID, no call to FPL.
"""

import re

import pytest
from streamlit.testing.v1 import AppTest

from app import projections_view as PV
from app import sections, sources
from app import week_view as WV
from test_app_page import (APP, SECTION_LABELS, at_section, page, run, section_labels, tap,  # noqa: F401  (page: fixture)
                           texts)

# One sign of each section: a text that only that section's code writes (today's tabs, decision 7).
SIGN = {"week": "Your team is not set up",  # no team ID in the tests: Week shows how to add one
        "players": "Tap a player to open his page",
        "plan": "The model team has no saved decision yet",  # the fake world saves no model team file
        "record": "Scoreboard"}


def opened(at: AppTest) -> str:
    """The section the bar shows as selected."""
    return at.button_group(key="section").value


def address(at: AppTest) -> str:
    """The section word in the page address after the run (a repeated word: the last one, as the page reads it)."""
    value = at.query_params["section"]
    return value[-1] if isinstance(value, list) else value


# ---------- the names (no page) ----------

@pytest.mark.parametrize("value,section", [
    ("week", "week"), ("players", "players"), ("plan", "plan"), ("record", "record"),
    ("Plan", "plan"), (" RECORD ", "record"), (["players", "plan"], "plan"), ([], "week"),
    (None, "week"), ("", "week"), ("nope", "week"), ("team", "week"), ("../record", "week"), (3, "week")])
def test_the_address_word_gives_the_section(value, section):
    assert sections.from_address(value) == section


def test_four_sections_in_order_each_with_todays_tab():
    assert list(sections.NAMES) == ["week", "players", "plan", "record"]
    assert list(sections.NAMES.values()) == SECTION_LABELS
    assert sections.TODAY == {"week": "Your team", "players": "Projections", "plan": "Model team",
                              "record": "Track record"}  # decision 7: today's tabs move in unchanged
    assert sections.DEFAULT == "week" and sections.PARAM == "section"


# ---------- the page ----------

def test_the_bare_address_opens_week_and_writes_it(page):
    at = run(at_section())
    assert section_labels(at) == SECTION_LABELS
    assert opened(at) == "week" and address(at) == "week"
    assert SIGN["week"].lower() in texts(at).lower()


@pytest.mark.parametrize("section", list(sections.NAMES))
def test_each_section_opens_from_the_address(page, section):
    at = run(at_section(section))
    assert opened(at) == section
    assert address(at) == section
    words = re.sub(r"<style>.*?</style>", "", texts(at), flags=re.S)  # the page's words, not its CSS
    assert SIGN[section].lower() in words.lower(), section
    for other, sign in SIGN.items():  # and no other section's sign: the closed sections did not run
        if other != section:
            assert sign.lower() not in words.lower(), (section, other)


@pytest.mark.parametrize("value,section", [("nope", "week"), ("", "week"), ("Plan", "plan"),
                                           (["players", "record"], "record")])
def test_an_unknown_section_opens_week_and_the_address_is_made_right(page, value, section):
    at = run(at_section(value))
    assert opened(at) == section
    assert address(at) == section  # a shared link now names the open section


def test_a_tap_puts_the_section_in_the_address(page):
    at = run(at_section())
    for section in ("record", "plan", "players", "week"):
        tap(at, section)
        assert opened(at) == section and address(at) == section
        assert SIGN[section].lower() in texts(at).lower(), section


def test_back_and_forward_open_the_section_of_the_address(page):
    """The browser's Back changes the address and reruns the page: the address wins over the bar's last tap.
    (In a browser: tap Record, Back opens Plan, Forward opens Record; checked by hand on 4 Dec 2026.)"""
    at = run(at_section("plan"))
    tap(at, "record")
    at.query_params["section"] = "plan"  # what Back does: the address of the step before
    run(at)
    assert opened(at) == "plan" and address(at) == "plan"
    assert SIGN["plan"].lower() in texts(at).lower()
    at.query_params["section"] = "record"  # Forward
    run(at)
    assert opened(at) == "record" and address(at) == "record"
    tap(at, "week")  # and a tap still decides after it
    assert opened(at) == "week" and address(at) == "week"


def test_a_plain_rerun_keeps_the_section(page):
    """A rerun with the same address (a button inside the section, the auto refresh) keeps the open section."""
    at = run(at_section("record"))
    run(at)
    assert opened(at) == "record" and address(at) == "record"


# ---------- only the open section's code runs ----------

@pytest.fixture
def spies(page, monkeypatch):
    """One spy per section, on a function only that section calls. Each spy counts its calls and then does the
    real work, so the page runs as before."""
    calls = {s: 0 for s in sections.NAMES}
    calls["projections"] = 0

    def spy(name, module, attr):
        real = getattr(module, attr)

        def counted(*a, **k):
            calls[name] += 1
            return real(*a, **k)
        monkeypatch.setattr(module, attr, counted)

    spy("week", WV, "deadline")  # the deadline card: Week only (step 11f: Plan reads the team ID too, for its switch)
    spy("players", PV, "table")  # the players' table: Players only
    spy("plan", sources, "model_team_key")  # the model team's files: Plan only
    spy("record", sources, "record_key")  # the Track record's tables: Record only (and Week with a live team)
    spy("projections", sources, "projection_data")  # the 15-second projections: Week and Players only
    return calls


@pytest.mark.parametrize("section", list(sections.NAMES))
def test_a_closed_sections_code_does_not_run(spies, section):
    run(at_section(section))
    assert spies[section] >= 1, section
    for other in sections.NAMES:
        if other != section:
            assert spies[other] == 0, f"{other} ran while {section} was open"


@pytest.mark.parametrize("section", ["plan", "record"])
def test_plan_and_record_do_not_wait_for_the_projections(spies, section):
    run(at_section(section))
    assert spies["projections"] == 0


def test_players_makes_the_projections(spies):
    run(at_section("players"))
    assert spies["projections"] == 1


def test_week_without_a_team_id_does_not_wait_for_the_projections(spies):
    """Step 11d: with no team ID, Week shows the deadline and the setup card only (its step file: "Nothing else").
    With a team, Week makes the projections: tests/app/test_app_week.py."""
    run(at_section("week"))
    assert spies["week"] >= 1 and spies["projections"] == 0


def test_a_tap_runs_only_the_new_section(spies):
    at = run(at_section("plan"))
    before = dict(spies)
    tap(at, "record")
    assert spies["record"] > before["record"]
    assert spies["plan"] == before["plan"] and spies["week"] == 0 and spies["players"] == 0


# ---------- the reader's time zone on the page ----------

def test_a_reader_in_oslo_sees_cet_on_the_page(page):
    """The fake projections hold team news saved 29 Nov 2026, 03:12 UTC: 04:12 in Oslo (CET, winter time)."""
    at = at_section("players")
    at.context["timezone"] = "Europe/Oslo"
    words = texts(run(at))
    assert "team news saved Sun 29 Nov, 04:12 CET" in words
    assert "UTC" not in words.split("team news saved")[1].split("\n")[0]


def test_no_time_zone_gives_utc_on_the_page(page):
    words = texts(run(at_section("players")))
    assert "team news saved Sun 29 Nov, 03:12 UTC" in words


def test_an_unknown_time_zone_gives_utc_and_the_page_works(page):
    """Edge case F43: a zone the computer does not know shows UTC, named, and nothing breaks."""
    at = at_section("players")
    at.context["timezone"] = "Mars/Olympus_Mons"
    words = texts(run(at))
    assert "team news saved Sun 29 Nov, 03:12 UTC" in words
