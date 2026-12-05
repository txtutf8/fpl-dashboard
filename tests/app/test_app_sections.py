"""Step 11b: the sections; step 11.1b: the tab bar at the bottom (app/sections.py, app/nav.py, app/streamlit_app.py).

The page address holds the open section (?section=plan). A link opens that section; an unknown one opens Week.
The tab bar's five links set the address; Back and Forward change the address, and the page follows.
Only the open section's code runs: a closed section reads nothing, and the Advanced index reads no data.
Step 11b's section bar (a segmented control at the top) is gone: these tests check the same rules on the tab links.
Hand-made data only (step 5's fake world): no real team ID, no call to FPL.
"""

import re

import pytest
from streamlit.testing.v1 import AppTest

from app import nav, sections, sources
from app import plan_lean_render as PNLR
from app import projections_view as PV
from app import style as S
from app import week_render as WR
from test_app_page import (APP, SECTION_LABELS, at_section, nav_html, page, run, section_labels,  # noqa: F401
                           selected_tab, tap, texts)

# One sign of each section: a text that only that section's code writes.
SIGN = {"week": "Your team is not set up",  # no team ID in the tests: Week shows how to add one
        "players": "The steeper the line, the more points each extra £m buys.",  # step 11.1f: the value map
        "plan": "The model team has no saved decision yet",  # the fake world saves no model team file
        "record": "How far off",  # step 11.1c: the first row of Record lean
        "advanced": "Is our data right? How did past seasons go?"}  # step 11.1c: the RECORD card (two screens built)

TAB = re.compile(r"<a href='(\?section=(\w+))'( aria-current='page')?><img src=\"(data:image/svg\+xml,[^\"]+)\" "
                 r"alt='' aria-hidden='true'>(\w+)</a>")


def address(at: AppTest) -> str:
    """The section word in the page address after the run (a repeated word: the last one, as the page reads it)."""
    value = at.query_params["section"]
    return value[-1] if isinstance(value, list) else value


def words(at: AppTest) -> str:
    return re.sub(r"<style>.*?</style>", "", texts(at), flags=re.S)  # the page's words, not its CSS


# ---------- the names (no page) ----------

@pytest.mark.parametrize("value,section", [
    ("week", "week"), ("players", "players"), ("plan", "plan"), ("record", "record"), ("advanced", "advanced"),
    ("Plan", "plan"), (" RECORD ", "record"), (["players", "plan"], "plan"), ([], "week"), ("Advanced", "advanced"),
    (None, "week"), ("", "week"), ("nope", "week"), ("team", "week"), ("../record", "week"), (3, "week")])
def test_the_address_word_gives_the_section(value, section):
    assert sections.from_address(value) == section


def test_five_sections_in_the_tab_bars_order():
    assert list(sections.NAMES) == ["week", "players", "plan", "record", "advanced"]
    assert list(sections.NAMES.values()) == SECTION_LABELS
    assert sections.DEFAULT == "week" and sections.PARAM == "section"


# ---------- the tab bar's links (no page) ----------

@pytest.mark.parametrize("selected", list(sections.NAMES))
def test_five_tab_links_and_the_selected_tab(selected):
    """Lean decision 1: five links that set ?section=, an icon (an SVG image) over a word. The selected tab: aria-current,
    a Violet icon (a white word: the CSS). The others: a Muted icon."""
    html = nav.tab_bar(selected)
    assert html.startswith("<nav class='tabbar' aria-label='Sections'>")
    tabs = TAB.findall(html)
    assert [(h, s, w) for h, s, _, _, w in tabs] == [(f"?section={s}", s, w) for s, w in sections.NAMES.items()]
    assert [s for _, s, on, _, _ in tabs if on] == [selected]
    for _, s, on, img, _ in tabs:
        stroke = "%23" + (S.VIOLET if on else S.MUTED)[1:]  # the colour in the SVG data address
        assert f"stroke='{stroke}'" in img, s
        assert "<svg" not in html.replace(img, "")  # no inline svg (st.html keeps none)
    assert len(html) == len(nav.tab_bar(selected))  # the same each time


def test_an_unknown_selected_tab_selects_week():
    assert [s for _, s, on, _, _ in TAB.findall(nav.tab_bar("nope")) if on] == ["week"]


def test_the_tab_bars_css_one_fixed_rule_and_room_under_the_last_row():
    """One rule fixes the tab bar's box to the bottom. The page leaves 68 px and Streamlit's margin under the last row.
    If a Streamlit update breaks the rule (edge case F50), the box is the last part of the page: the links still work."""
    css = S.PAGE_CSS
    assert css.count("position: fixed") == 1
    assert f".st-key-{S.TABBAR_KEY} {{ position: fixed; left: 0; right: 0; bottom: 0; z-index: 999991; }}" in css
    assert f"padding-bottom: calc({S.TABBAR_H}px + 2.5rem + env(safe-area-inset-bottom, 0px));" in css
    assert S.TABBAR_H == 68
    assert f".tabbar {{ height: {S.TABBAR_H}px;" in css
    assert "min-height: 52px;" in css  # each tab: a tap target over 44 px
    assert f'.tabbar a[aria-current="page"] {{ font-weight: 600; color: {S.TEXT}; }}' in css
    assert "st-key-section" not in css  # step 11b's section bar is gone
    assert not hasattr(S, "SECTION_KEY") and not hasattr(S, "BACK_KEY")


# ---------- the page ----------

def test_the_bare_address_opens_week_and_writes_it(page):
    at = run(at_section())
    assert section_labels(at) == SECTION_LABELS
    assert selected_tab(at) == "week" and address(at) == "week"
    assert SIGN["week"].lower() in texts(at).lower()


@pytest.mark.parametrize("section", list(sections.NAMES))
def test_each_section_opens_from_the_address(page, section):
    at = run(at_section(section))
    assert selected_tab(at) == section
    assert address(at) == section
    w = words(at)
    assert SIGN[section].lower() in w.lower(), section
    for other, sign in SIGN.items():  # and no other section's sign: the closed sections did not run
        if other != section:
            assert sign.lower() not in w.lower(), (section, other)


@pytest.mark.parametrize("value,section", [("nope", "week"), ("", "week"), ("Plan", "plan"),
                                           (["players", "record"], "record"), ("ADVANCED", "advanced")])
def test_an_unknown_section_opens_week_and_the_address_is_made_right(page, value, section):
    """Edge case F44: an unknown link opens Week."""
    at = run(at_section(value))
    assert selected_tab(at) == section
    assert address(at) == section  # a shared link now names the open section


def test_a_tap_on_a_tab_puts_the_section_in_the_address(page):
    at = run(at_section())
    for section in ("record", "plan", "advanced", "players", "week"):
        tap(at, section)
        assert selected_tab(at) == section and address(at) == section
        assert SIGN[section].lower() in texts(at).lower(), section


def test_back_and_forward_open_the_section_of_the_address(page):
    """The browser's Back changes the address and reruns the page. (In Chromium at 390 px, 5 Dec 2026: Record, tap
    Plan, Advanced, Players; Back opens Advanced, Back opens Plan, Forward opens Advanced, all with no reload.)"""
    at = run(at_section("plan"))
    tap(at, "record")
    at.query_params["section"] = "plan"  # what Back does: the address of the step before
    run(at)
    assert selected_tab(at) == "plan" and address(at) == "plan"
    assert SIGN["plan"].lower() in texts(at).lower()
    at.query_params["section"] = "record"  # Forward
    run(at)
    assert selected_tab(at) == "record" and address(at) == "record"
    tap(at, "advanced")
    at.query_params["section"] = "record"  # Back from Advanced to the last tab
    run(at)
    assert selected_tab(at) == "record" and SIGN["record"] in texts(at)


def test_a_plain_rerun_keeps_the_section(page):
    """A rerun with the same address (a button inside the section, the auto refresh) keeps the open section."""
    at = run(at_section("record"))
    run(at)
    assert selected_tab(at) == "record" and address(at) == "record"


def test_the_tab_bar_shows_after_a_screen_fails(page, monkeypatch):
    """The tab bar is drawn last, also when the open screen stops with an error: the reader can still leave."""
    def broken(*a, **k):
        raise RuntimeError("broken screen")
    monkeypatch.setattr(sources, "model_team_key", broken)
    at = at_section("plan")
    at.run(timeout=30)
    assert at.exception and "broken screen" in at.exception[0].value
    assert section_labels(at) == SECTION_LABELS and selected_tab(at) == "plan"


# ---------- the tap handler (it runs only in a browser) ----------

def test_the_tap_handler_sends_the_links_address():
    """A plain tap on a link of a nav box sends its address (the trigger "go"); the page makes it the address before
    the next run. A click with a modifier key, or no script, follows the plain link. Checked in Chromium at 390 px."""
    source = open(APP, encoding="utf-8").read()
    js = source[source.index('NAV_JS = """'):source.index('"""\n', source.index('NAV_JS = """') + 12)]
    assert "event.target.closest('a[href^=\"?\"]')" in js and "setTriggerValue('go', link.getAttribute('href'))" in js
    assert "event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0" in js
    assert "event.preventDefault()" in js
    assert 'st.query_params.from_dict(nav.address(target))' in source
    assert 'isolate_styles=False' in source  # the page's CSS styles the nav boxes


# ---------- only the open section's code runs ----------

@pytest.fixture
def spies(page, monkeypatch):
    """One spy per section, on a function only that section calls. Each spy counts its calls and then does the
    real work, so the page runs as before."""
    calls = {s: 0 for s in sections.NAMES if s != "advanced"}
    calls["projections"] = 0
    calls["header"] = 0

    def spy(name, module, attr):
        real = getattr(module, attr)

        def counted(*a, **k):
            calls[name] += 1
            return real(*a, **k)
        monkeypatch.setattr(module, attr, counted)

    # Week's setup card (no team ID in these tests): Week only. Step 11.1d deleted step 11d's deadline card (the
    # header's pill reads the deadline on every screen); Plan opens on Model team without a team ID.
    spy("week", WR, "setup")
    spy("players", PV, "table")  # the players' table: Players only
    # Plan's HTML: Plan only. Step 11.1c: the model team's files (sources.model_team_key) are read by Plan and by
    # Record's Model team row, so the spy sits on Plan's own module. With no team ID and no model team file, Plan
    # shows its message; with a file, its ring (step 11.1g: plan_lean_render).
    spy("plan", PNLR, "message")
    spy("plan", PNLR, "hero")
    spy("record", sources, "record_key")  # the record's tables: Record only (and Week with a live team)
    spy("projections", sources, "projection_data")  # the 15-second projections: Week and Players only
    spy("header", nav, "pill_left")  # the header's pill: every screen
    return calls


@pytest.mark.parametrize("section", list(sections.NAMES))
def test_a_closed_sections_code_does_not_run(spies, section):
    run(at_section(section))
    assert spies["header"] >= 1  # the header with its pill, on every screen
    if section != "advanced":
        assert spies[section] >= 1, section
    for other in ("week", "players", "plan", "record"):
        if other != section:
            assert spies[other] == 0, f"{other} ran while {section} was open"


def test_the_advanced_index_reads_no_data(spies):
    run(at_section("advanced"))
    assert spies["projections"] == 0
    assert all(spies[s] == 0 for s in ("week", "players", "plan", "record"))


@pytest.mark.parametrize("section", ["plan", "record", "advanced"])
def test_plan_record_and_advanced_do_not_wait_for_the_projections(spies, section):
    run(at_section(section))
    assert spies["projections"] == 0


def test_players_makes_the_projections(spies):
    run(at_section("players"))
    assert spies["projections"] == 1


def test_week_without_a_team_id_does_not_wait_for_the_projections(spies):
    """Step 11d: with no team ID, Week shows the setup card only (step 11.1d: "Nothing else"; the deadline card is gone).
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
    w = texts(run(at))
    assert "team news saved Sun 29 Nov, 04:12 CET" in w
    assert "UTC" not in w.split("team news saved")[1].split("\n")[0]


def test_no_time_zone_gives_utc_on_the_page(page):
    w = texts(run(at_section("players")))
    assert "team news saved Sun 29 Nov, 03:12 UTC" in w


def test_an_unknown_time_zone_gives_utc_and_the_page_works(page):
    """Edge case F43: a zone the computer does not know shows UTC, named, and nothing breaks."""
    at = at_section("players")
    at.context["timezone"] = "Mars/Olympus_Mons"
    w = texts(run(at))
    assert "team news saved Sun 29 Nov, 03:12 UTC" in w
