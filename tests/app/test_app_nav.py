"""Step 11.1b: the header (app/nav.py) and the Advanced tab (app/advanced.py, ?section=advanced).

The header: FPL·ORBIT or a back link, the data dot and age (risk R12), and the deadline pill ("GW14 · 1d 3h").
The Advanced tab: the index (picture 13), a row per built screen, the frame of one screen, and the addresses.
The tab bar's links and the sections: tests/app/test_app_sections.py. The look: tests/app/test_app_look.py.
Hand-made deadlines and step 5's fake world only: no real team ID, no call to FPL.
"""

import ast
import re
from pathlib import Path

import pandas as pd
import pytest

from app import advanced as ADV
from app import nav, sections, times
from app import style as S
from test_app_page import APP, at_section, follow, nav_html, page, run, selected_tab, tap, texts  # noqa: F401

NOW = pd.Timestamp("2026-12-05T10:00:00Z")


def deadline(hours: float, gameweek: int = 14) -> dict:
    """Step 11d's deadline helper's answer for a hand-made deadline `hours` after NOW."""
    return {"gameweek": gameweek, "time": NOW + pd.Timedelta(hours=hours), "left": "", "gone": None}


# ---------- the pill ----------

@pytest.mark.parametrize("hours,left,spoken", [
    (27, "1d 3h", "1 day 3 hours"), (27.99, "1d 3h", "1 day 3 hours"), (5, "5h", "5 hours"), (5.5, "5h", "5 hours"),
    (1, "1h", "1 hour"), (0.99, "under 1h", "less than 1 hour"), (0.01, "under 1h", "less than 1 hour"),
    (24, "1d 0h", "1 day"), (49, "2d 1h", "2 days 1 hour"), (24 * 9 + 23.5, "9d 23h", "9 days 23 hours")])
def test_the_time_left_in_whole_days_and_hours_rounded_down(hours, left, spoken):
    assert nav.pill_left(hours * 3600) == left
    assert nav.spoken_left(hours * 3600) == spoken


@pytest.mark.parametrize("hours,left", [(27, "1d 3h"), (5, "5h"), (0.5, "under 1h")])
def test_the_pill_for_a_hand_made_deadline(hours, left):
    html = nav.pill(deadline(hours), NOW)
    assert f"<span aria-hidden='true'>GW14 · <span class='left'>{left}</span></span>" in html
    assert html.startswith("<span class='pill' title='GW14 deadline: ")


def test_no_deadline_left():
    assert nav.pill(None, NOW) == "<span class='pill none'>No deadline left</span>"


def test_the_pills_label_holds_the_deadline_in_the_readers_zone():
    """The deadline: Sat 5 Dec 2026, 13:00 UTC = 14:00 in Oslo (CET). Screen readers hear the time left in words."""
    with times.reading("Europe/Oslo"):
        html = nav.pill(deadline(3), NOW)
    assert "title='GW14 deadline: Sat 5 Dec, 14:00 CET'" in html
    assert "<span class='sr'>GW14 deadline: Sat 5 Dec, 14:00 CET, 3 hours left.</span>" in html
    with times.reading(None):
        assert "title='GW14 deadline: Sat 5 Dec, 13:00 UTC'" in nav.pill(deadline(3), NOW)


def test_the_time_left_is_violet_and_the_pill_sits_on_ink():
    css = S.PAGE_CSS
    assert f".pill .left {{ color: {S.VIOLET}; }}" in css
    assert f"border-radius: {S.R_PILL}; background: {S.INK};" in css
    assert f".pill.none {{ color: {S.MUTED}; }}" in css


# ---------- the header ----------

SAVED = pd.Timestamp("2026-12-04T18:00:00Z")  # 16 h before NOW


def test_the_header_has_the_name_the_data_age_and_the_pill():
    html = nav.header(SAVED, NOW, deadline=deadline(27))
    assert html.startswith("<header class='hdr'><p class='title' aria-label='FPL·ORBIT'>FPL<span class='dot'>·</span>"
                           "ORBIT</p><div class='hright'>")
    assert ("<span class='age'><span class='ddot' aria-hidden='true'></span>Data 16 h<span class='sr'> old. "
            "The data check finds nothing.</span></span>") in html
    assert "GW14 · <span class='left'>1d 3h</span>" in html
    assert html.index("class='age'") < html.index("class='pill'")  # the age, then the pill
    assert f".title .dot {{ color: {S.GOOD}; }}" in S.PAGE_CSS


def test_a_warning_makes_the_dot_amber_and_says_so():
    html = nav.header(SAVED, NOW, stale=True, deadline=None)
    assert "<span class='ddot warn' aria-hidden='true'></span>Data 16 h" in html
    assert "The data check warns: see Check the data." in html  # the dot's colour never stands alone
    assert "No deadline left" in html
    assert f".age .ddot.warn {{ background: {S.AMBER}; }}" in S.PAGE_CSS
    assert f"border-radius: 50%; background: {S.GREEN_DOT}; }}" in S.PAGE_CSS


def test_no_saved_data_and_no_check():
    html = nav.header(None, NOW)
    assert "<span class='ddot warn' aria-hidden='true'></span>No data saved yet<span class='sr'>. " in html
    assert "class='age'" not in nav.header(SAVED, None)  # the check did not run: the banner says so
    assert "class='pill'" not in nav.header(SAVED, NOW)  # deadline=False: the deadlines did not load, no pill


def test_the_pill_counts_from_the_clock():
    html = nav.header(SAVED, None, deadline=deadline(27), clock=NOW + pd.Timedelta(hours=22))
    assert "GW14 · <span class='left'>5h</span>" in html


@pytest.mark.parametrize("label,link", [("Players", "?section=players"), ("Advanced", "?section=advanced"),
                                        ("Record", "?section=record")])
def test_a_back_link_in_place_of_the_name(label, link):
    html = nav.header(SAVED, NOW, deadline=deadline(5), back=(label, link))
    assert html.startswith(f"<header class='hdr'><a class='back' href='{link}'><span class='chev' aria-hidden='true'>"
                           f"‹</span>{label}</a><div class='hright'>")
    assert "FPL·ORBIT" not in html and "class='age'" in html and "class='pill'" in html


def test_the_header_and_the_tabs_are_tap_targets_of_44_px():
    css = S.PAGE_CSS
    assert f"justify-content: space-between; gap: 10px; min-height: {S.TAP};" in css
    assert f"a.back {{ display: inline-flex; align-items: center; min-height: {S.TAP};" in css


# ---------- the address ----------

@pytest.mark.parametrize("link,query", [
    ("?section=plan", {"section": "plan"}),
    ("?section=nope", {"section": "week"}),
    ("", {"section": "week"}),
    ("?section=advanced&screen=minutes&player=411", {"section": "advanced", "screen": "minutes", "player": "411"}),
    ("?section=advanced&screen=Minutes", {"section": "advanced", "screen": "minutes"}),
    ("?section=advanced&screen=../x", {"section": "advanced"}),  # not a screen name: the index
    ("?section=players&screen=minutes", {"section": "players"}),  # a screen only in Advanced
    ("?section=players&player=12", {"section": "players", "player": "12"}),
    ("?section=players&player=12x", {"section": "players"}),
    ("?section=record&other=1", {"section": "record"}),  # only the page's names
    ("https://example.org/?section=plan", {"section": "plan"})])
def test_the_address_a_link_asks_for(link, query):
    assert nav.address(link) == query


def test_href_writes_each_screens_address():
    assert nav.href("plan") == "?section=plan"
    assert nav.href("advanced", "minutes", 411) == "?section=advanced&screen=minutes&player=411"
    for s in ADV.SCREENS:  # every address the Advanced tab writes reads back the same
        link = ADV.link(s, 7)
        assert nav.address(link) == {"section": "advanced", "screen": s.name, **({"player": "7"} if s.player else {})}


# ---------- the registry ----------

STEP_TABLE = [("call-runs", "The call: 10 runs", "week", "11.1d"),
              ("twenty-matches", "20 matches like this one", "player", "11.1e"),
              ("build-up", "How the points build up", "player", "11.1e"),
              ("minutes", "Minutes", "player", "11.1e"),
              ("value", "Points per extra £m", "players", "11.1f"),
              ("hot-cold", "Hot and cold", "players", "11.1f"),
              ("price-tonight", "Price tonight", "players", "11.1f"),
              ("squad-lanes", "Squad lanes", "plan", "11.1g"),
              ("spot-check", "Spot check", "record", "11.1c"),
              ("back-test", "Back-test by season", "record", "11.1c"),
              ("misses", "What explains the misses", "record", "4.3")]  # step 4.3: an eleventh screen


def test_the_registry_lists_the_11_screens_all_built():
    assert [(s.name, s.title, s.card, s.step) for s in ADV.SCREENS] == STEP_TABLE
    assert [s.name for s in ADV.SCREENS if s.built] == [n for n, _, _, _ in STEP_TABLE]  # steps 11.1c to 11.1g, 4.3
    assert [s.name for s in ADV.SCREENS if s.player] == ["twenty-matches", "build-up", "minutes"]
    assert list(ADV.GROUPS) == ["week", "player", "players", "plan", "record"]
    assert all(re.fullmatch(r"[a-z0-9-]{1,40}", s.name) for s in ADV.SCREENS)  # nav.address keeps each name


def test_the_registry_lines_follow_the_design():
    text = (Path(__file__).resolve().parents[2] / "docs" / "design.md").read_text(encoding="utf-8")
    part = text[text.index("### The Advanced tab"):text.index("### Advanced: The call: 10 runs")]
    for label, line in ADV.GROUPS.values():
        assert f"| {label} | {line} |" in part, label
    assert f"\"{ADV.TITLE}\", then \"{ADV.LINE}\"" in part


def test_the_page_has_a_view_for_each_built_screen_and_no_other():
    """The step that builds a screen sets built=True in the registry and adds its view to ADVANCED_VIEWS."""
    tree = ast.parse(Path(APP).read_text(encoding="utf-8"))
    views = next(n for n in tree.body if isinstance(n, ast.AnnAssign) and getattr(n.target, "id", "") == "ADVANCED_VIEWS")
    keys = [k.value for k in views.value.keys] if isinstance(views.value, ast.Dict) else None
    assert sorted(keys) == sorted(s.name for s in ADV.SCREENS if s.built)


def test_find():
    assert ADV.find("minutes").title == "Minutes"
    assert ADV.find(" Minutes ") == ADV.find("minutes")
    assert ADV.find("nope") is None and ADV.find(None) is None and ADV.find("") is None


# ---------- the index ----------

def none_built():
    """A hand-made registry with no screen built (the real one has Record's two since step 11.1c)."""
    from dataclasses import replace
    return tuple(replace(s, built=False) for s in ADV.SCREENS)


def test_the_index_with_no_screen_built():
    html = ADV.index(none_built())
    assert html == ("<div class='adv'><p class='adv-title' role='heading' aria-level='1'>Advanced metrics</p>"
                    "<p class='adv-line'>The detail behind each screen. Same numbers, more charts.</p>"
                    "<p class='adv-note'>The Advanced screens come with steps 11.1c to 11.1g.</p></div>")


def test_the_index_with_every_screen_built_matches_picture_13():
    html = ADV.index(ADV.all_built())
    cards = re.findall(r"<section class='adv-card' aria-label='(\w+)'><div class='ahead'><p class='albl'>(\w+)</p>"
                       r"<span class='acount'>([\w ]+)</span></div><p class='aline'>([^<]+)</p>", html)
    assert cards == [("Week", "WEEK", "1 screen", "Why the call, and how sure"),
                     ("Player", "PLAYER", "3 screens", "Everything about one player"),
                     ("Players", "PLAYERS", "3 screens", "Value, form and price"),
                     ("Plan", "PLAN", "1 screen", "Every squad place, week by week"),
                     ("Record", "RECORD", "3 screens", "Is our data right? How did past seasons go?")]  # 4.3
    rows = re.findall(r"<a class='arow' href='([^']+)'>([^<]+)<span class='chev' aria-hidden='true'>›</span></a>", html)
    assert [t.replace("&amp;", "&") for _, t in rows] == [t for _, t, _, _ in STEP_TABLE]
    assert [h.replace("&amp;", "&") for h, _ in rows] == [f"?section=advanced&screen={n}" for n, _, _, _ in STEP_TABLE]
    assert "adv-note" not in html
    assert f"min-height: 46px; padding: 0 14px;\n  border-radius: {S.R_ROW}; background: {S.SURFACE_2};" in S.PAGE_CSS


def test_a_card_shows_only_its_built_rows():
    screens = tuple(s if s.name not in ("minutes", "spot-check") else ADV.all_built((s,))[0] for s in none_built())
    html = ADV.index(screens)
    assert re.findall(r"<p class='albl'>(\w+)</p><span class='acount'>([\w ]+)</span>", html) == [
        ("PLAYER", "1 screen"), ("RECORD", "1 screen")]
    assert ">Minutes<" in html and ">Spot check<" in html and ">Squad lanes<" not in html


def test_a_note_on_the_index():
    html = ADV.index(note=ADV.UNKNOWN)
    assert "<p class='adv-note' role='status'>No Advanced screen with this name.</p>" in html
    assert ADV.not_built(ADV.find("minutes")) == "Minutes comes with step 11.1e."


# ---------- the "Advanced metrics" row and the frame ----------

def test_no_row_until_a_screen_of_the_group_is_built():
    for group in ADV.GROUPS:
        assert ADV.row(group) != ""  # steps 11.1c to 11.1g: every group has a built screen
        assert ADV.row(group, ADV.SCREENS[:0]) == ""  # no built screen: no row
    assert ADV.row("plan") == ("<a class='adv-row' href='?section=advanced&screen=squad-lanes'><span>Advanced metrics "
                               "<span class='anames'>· squad lanes</span></span><span class='chev' "
                               "aria-hidden='true'>›</span></a>")  # step 11.1g
    assert ADV.row("week") == ("<a class='adv-row' href='?section=advanced&screen=call-runs'><span>Advanced metrics "
                               "<span class='anames'>· the call: 10 runs</span></span><span class='chev' "
                               "aria-hidden='true'>›</span></a>")  # one screen: the whole row links to it
    html = ADV.row("record")
    assert "href='?section=advanced&screen=spot-check'>spot check</a>" in html
    assert "href='?section=advanced&screen=back-test'>back-test by season</a>" in html
    assert "href='?section=advanced&screen=misses'>what explains the misses</a>" in html  # step 4.3


def test_a_row_with_one_screen_links_to_it():
    html = ADV.row("week", ADV.all_built())
    assert html == ("<a class='adv-row' href='?section=advanced&screen=call-runs'><span>Advanced metrics "
                    "<span class='anames'>· the call: 10 runs</span></span><span class='chev' aria-hidden='true'>›"
                    "</span></a>")


def test_a_row_with_several_screens_links_each_and_the_index():
    html = ADV.row("player", ADV.all_built(), player=411)
    assert html.startswith("<div class='adv-row' role='group' aria-label='Advanced metrics'><span>"
                           "<a class='aidx' href='?section=advanced'>Advanced metrics</a> <span class='anames'>· ")
    assert re.findall(r"<a href='([^']+)'>([^<]+)</a>", html) == [
        ("?section=advanced&screen=twenty-matches&player=411", "20 matches"),
        ("?section=advanced&screen=build-up&player=411", "build-up"),
        ("?section=advanced&screen=minutes&player=411", "minutes")]
    assert f".adv-row .anames a {{ display: inline-flex; align-items: center; min-height: {S.TAP};" in S.PAGE_CSS
    # Step 11.1f: each comma stays with its name (a line never starts with a comma at 390 px)
    assert re.findall(r"<span class='an'><a href='[^']+'>[^<]+</a>(,?)</span>", html) == [",", ",", ""]
    assert ".adv-row .anames .an { white-space: nowrap; }" in S.PAGE_CSS


def test_the_frame_of_an_advanced_screen():
    html = ADV.frame(ADV.find("minutes"), ["Chance of each minute band.", ""])
    assert html == ("<div class='adv-frame'><p class='albl'>ADVANCED · PLAYER</p>"
                    "<p class='atitle' role='heading' aria-level='1'>Minutes</p>"
                    "<p class='aline'>Chance of each minute band.</p></div>")


# ---------- the page ----------

def test_the_page_header_shows_the_name_the_age_and_the_next_deadline(page, monkeypatch):
    """The fake world: the data check's now is 12 Aug, 12:00 UTC. A hand-made deadline: GW14, 13 Aug, 15:30 UTC."""
    from app import sources
    monkeypatch.setattr(sources, "deadline_times", lambda *a, **k: {13: "2026-08-10T10:00:00Z",
                                                                    14: "2026-08-13T15:30:00Z"})
    hdr = nav_html(run(at_section("record")), "hdr")
    assert "FPL<span class='dot'>·</span>ORBIT" in hdr and "Data 7 h<span class='sr'> old." in hdr
    assert "GW14 · <span class='left'>1d 3h</span>" in hdr
    assert "title='GW14 deadline: Thu 13 Aug, 15:30 UTC'" in hdr
    monkeypatch.setattr(sources, "deadline_times", lambda *a, **k: {13: "2026-08-10T10:00:00Z"})
    assert "<span class='pill none'>No deadline left</span>" in nav_html(run(at_section("record")), "hdr")


def test_a_failed_deadline_read_shows_no_pill_and_the_page_works(page, monkeypatch):
    from app import sources

    def broken(*a, **k):
        raise OSError("no deadlines")
    monkeypatch.setattr(sources, "deadline_times", broken)
    at = run(at_section("plan"))
    assert "class='pill" not in nav_html(at, "hdr") and "Data 7 h" in nav_html(at, "hdr")
    assert selected_tab(at) == "plan"


def test_the_advanced_tab_shows_the_index(page):
    at = run(at_section("advanced"))
    assert selected_tab(at) == "advanced"
    html = nav_html(at, "advanced")
    assert ADV.TITLE in html and ADV.LINE in html and ADV.EMPTY not in html
    assert "<p class='albl'>RECORD</p><span class='acount'>3 screens</span>" in html  # step 11.1c; 4.3
    assert "<p class='albl'>PLAYER</p><span class='acount'>3 screens</span>" in html  # step 11.1e
    assert "FPL<span class='dot'>·</span>ORBIT" in nav_html(at, "hdr")  # the index: the name, no back link


def test_a_built_screen_opens_under_its_frame_with_a_back_link(page, monkeypatch):
    """A hand-made registry where every screen is built (the real one has six since step 11.1e)."""
    monkeypatch.setattr(ADV, "SCREENS", ADV.all_built())
    at = run(at_section("advanced"))
    assert ">Minutes<span class='chev'" in nav_html(at, "advanced")
    follow(at, "?section=advanced&screen=minutes&player=1")
    w = texts(at)
    assert "<p class='albl'>ADVANCED · PLAYER</p><p class='atitle' role='heading' aria-level='1'>Minutes</p>" in w
    hdr = nav_html(at, "hdr")
    assert "<a class='back' href='?section=advanced'><span class='chev' aria-hidden='true'>‹</span>Advanced</a>" in hdr
    assert selected_tab(at) == "advanced" and nav_html(at, "advanced") == ""
    assert at.query_params["screen"] == "minutes"
    follow(at, "?section=advanced")  # the back link: the index again
    assert ADV.TITLE in nav_html(at, "advanced") and "class='back'" not in nav_html(at, "hdr")


def test_the_last_screen_built_opens_its_screen(page):
    """Step 11.1g built the last screen (Squad lanes): its address opens it, with the back link; no index note. An
    unbuilt screen's note is checked on a hand-made registry (test_a_note_on_the_index, test_a_card_shows_only...)."""
    at = run(at_section("advanced"))
    follow(at, "?section=advanced&screen=squad-lanes")
    assert "Squad lanes comes with step 11.1g." not in nav_html(at, "advanced")
    assert "class='back'" in nav_html(at, "hdr")
    assert any(">Squad lanes<" in str(e.proto.body) for e in at.get("html"))
    assert ADV.not_built(ADV.find("squad-lanes")) == "Squad lanes comes with step 11.1g."


def test_an_unknown_screen_opens_the_index_with_one_line(page):
    at = run(at_section("advanced"))
    follow(at, "?section=advanced&screen=nope")
    assert "<p class='adv-note' role='status'>No Advanced screen with this name.</p>" in nav_html(at, "advanced")
    assert selected_tab(at) == "advanced"


def test_back_to_the_last_tab(page):
    """Record, then Advanced, then the browser's Back: Record again (the address of the step before)."""
    at = run(at_section("record"))
    tap(at, "advanced")
    assert selected_tab(at) == "advanced"
    follow(at, "?section=record")  # what Back does
    assert selected_tab(at) == "record" and "How far off" in texts(at)
    assert nav_html(at, "advanced") == ""


def test_the_tab_bar_names_every_section():
    assert list(sections.NAMES) == [*sections.TODAY, "advanced"]
