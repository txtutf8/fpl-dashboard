"""Step 4.5, chunk 3: the card "GWnn so far (provisional)" in the Track record tab and your points so far in "Your team".
Hand-made FPL answers only (tests/live/fake_live.py, tests/team/fake_fpl.py). No real team ID."""

import sys
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "live"))

import fake_app as fake  # noqa: E402
import fake_live  # noqa: E402
from app import record_lean as RL  # noqa: E402
from app import record_render as RR  # noqa: E402
from app import sources  # noqa: E402
from app import team_view as TV  # noqa: E402
from src.fpl import live as L  # noqa: E402
from src.fpl.record.live import SoFar  # noqa: E402
from test_app_page import APP, page, run, tap, texts  # noqa: E402,F401  (page: the step 5 fixture)
from test_app_team import page_dump, team_page, with_secret  # noqa: E402,F401

READ = pd.Timestamp("2026-12-05T16:40Z")
REAL_FETCH, REAL_PICKS = L.fetch, L.picks
PROGRESS = {"matches": 10, "finished": 6, "locked": 4, "playing": 1, "postponed": 1}


def so_far(**kw) -> SoFar:
    """A provisional score by hand (src.fpl.record.live is tested on its own: tests/record/test_record_so_far.py)."""
    base = dict(gameweek=14, variant="main", has_file=True, progress=dict(PROGRESS), players=312,
                errors={"rmse": {"ours": 1.82, "fpl": 2.21, "average": 2.05},
                        "mae": {"ours": 0.97, "fpl": 1.15, "average": 1.17}},
                top20={"ours": 4.55, "fpl": 2.95, "average": 4.3, "best": 9.7},
                captain={"ours": {"name": "Striker", "points": 16.0}, "fpl": {"name": "Mid <b>One</b>", "points": 4.0},
                         "average": {"name": "Striker", "points": 16.0}, "best": {"name": "Wall", "points": 30.0}},
                fetched_at=READ)
    base.update(kw)
    return SoFar(**base)


# ---------- the Record row (step 11.1c: was the Track record card) ----------

def row_html(*args, **kwargs) -> str:
    """Record's row "GW14 so far", open (step 11.1c)."""
    row = RL.so_far(*args, **kwargs)
    return RR.row(row, True, RR.BODIES[row.key](row))


def test_the_card_says_how_much_is_in_and_that_it_is_provisional():
    html = row_html(so_far())
    for text in ("GW14 so far", "provisional", "6 of 10 matches finished, 312 players counted. 1 match postponed.",
                 "Read from FPL at 16:40 UTC", "Typical error", "1.82", "FPL 2.21", "season avg 2.05", "Average error",
                 "0.97", "Our top 20", "4.55", "best 9.70", "Our captain", "Striker 16", "best: Wall 30",
                 "Provisional. Bonus points can still change. The official score comes when FPL locks the gameweek.",
                 "Not part of the bar"):
        assert text in html, text
    assert "Mid &lt;b&gt;One&lt;/b&gt; 4" in html  # names are escaped


def test_the_card_before_the_first_match_without_a_file_and_on_failure():
    none_yet = row_html(so_far(players=0, errors={}, progress={**PROGRESS, "finished": 0, "postponed": 0}))
    assert "0 of 10 matches finished, 0 players counted. The numbers show when the first match has finished." in none_yet
    no_file = row_html(so_far(has_file=False, players=0))
    assert "No saved projection for GW14, so there is nothing to score." in no_file
    failed = row_html(None, 14, "FPL did not answer. Try again later.")
    assert "GW14 so far" in failed and "FPL did not answer. Try again later." in failed
    few = row_html(so_far(players=12, top20={"ours": np.nan, "fpl": np.nan, "average": np.nan, "best": np.nan}))
    assert "needs 20 players counted" in few


# ---------- your points so far ----------

def team_so_far(chip=None) -> L.TeamSoFar:
    fpl = fake_live.team_world(chip=chip)
    picks, played = L.picks(fake_live.TEAM_ID, 14, get=fpl)
    return L.team_so_far(picks, played, REAL_FETCH(14, get=fpl, now=READ))


def test_the_line_counts_the_captain_twice_and_not_the_bench():
    assert TV.live_line(team_so_far()) == (
        "GW14 so far: 30 points (provisional), 5 of 11 players' matches finished. Bench: 3 points, not added: FPL makes "
        "automatic substitutions only at the end. Read from FPL at 16:40 UTC.")
    assert TV.live_line(team_so_far("3xc")).startswith("GW14 so far: 38 points (provisional), 5 of 11 players' "
                                                       "matches finished. Triple Captain: the captain counts three")
    assert "33 points (provisional), 7 of 15 players' matches finished. Bench Boost: the bench counts." in \
        TV.live_line(team_so_far("bboost"))
    assert "(provisional, your Free Hit squad)" in TV.live_line(team_so_far(), free_hit=True)


def test_each_player_shows_his_points_so_far():
    s = team_so_far()
    rows = pd.DataFrame({"player_id": fake_live.STARTING + fake_live.BENCH})
    r = TV.with_live(rows, s).set_index("player_id")
    assert (r.loc[101, "live_pts"], r.loc[101, "live_note"]) == (16.0, "×2 · 1 of 2 finished")
    assert (r.loc[201, "live_pts"], r.loc[201, "live_note"]) == (2.0, "finished")
    assert (r.loc[501, "live_note"], r.loc[701, "live_note"], r.loc[901, "live_note"]) == ("playing", "not started",
                                                                                           "no match")
    assert (r.loc[102, "live_pts"], r.loc[102, "live_note"]) == (3.0, "1 of 2 finished · not added")
    assert TV.with_live(rows, None) is rows  # no live gameweek: the rows as they are


# ---------- the whole page ----------

GW12 = [fake_live.fixture(1201, 12, 1, 2, "finished"), fake_live.fixture(1202, 12, 3, 4, "playing")]
GW12_PLAYERS = [fake_live.element(11, [1201], minutes=90, total_points=6),
                fake_live.element(12, [1201], minutes=90, total_points=1),
                fake_live.element(21, [1201], minutes=90, total_points=3),
                fake_live.element(22, [1201], minutes=20, total_points=2),
                fake_live.element(31, [1202], minutes=60, goals=1, total_points=7),
                fake_live.element(32, [1202]),
                fake_live.element(41, [1202], minutes=60, total_points=2)]
# By hand (tests/team/fake_fpl.py's page world, captain 31): 6 + 1 + 2 + 3 + 7 x 2 = 26; 901-906 have no match.
# Finished or no match: 11, 12, 21 and 901-906, so 9 of 11. The bench: 22 has 2 points, not added.
# Step 4.5.1: the fake data folder has no GW12 projection file, so the line says so (tests/app/test_app_projected.py).
PAGE_LINE = ("GW12 so far: 26 points (provisional), 9 of 11 players' matches finished. No projection was saved before "
             "the GW12 deadline. Bench: 2 points, not added: FPL makes automatic substitutions only at the end. Read "
             "from FPL at 16:40 UTC.")


@pytest.fixture
def live_page(team_page, monkeypatch):
    """The step 1.8 page (a fake team at the GW12 deadline) with hand-made live answers for GW12."""
    world = {"gameweek": 12, "fpl": fake_live.FakeFPL(fake_live.answers(12, GW12_PLAYERS, GW12))}
    monkeypatch.setattr(sources, "live_gameweek", lambda *a, **k: world["gameweek"])
    monkeypatch.setattr(L, "fetch", lambda gw: REAL_FETCH(gw, get=world["fpl"], now=READ))
    monkeypatch.setattr(L, "picks", lambda team_id, gw: REAL_PICKS(team_id, gw, get=team_page["fpl"]))
    monkeypatch.setattr(sources, "so_far", lambda answers, *a, **k: so_far(gameweek=answers.gameweek))
    return world


def visit(at: AppTest, *sections: str) -> list[str]:
    """Step 11b: the page opens on Week; then a tap on each section. The text of each, in order (Week first)."""
    out = [texts(run(at))]
    for section in sections:
        out.append(texts(tap(at, section)))
    return out


def test_outside_a_live_gameweek_nothing_is_fetched_and_no_card_shows(live_page):
    live_page["gameweek"] = None
    at = with_secret()
    page_text = "\n".join(visit(at, "record"))
    assert live_page["fpl"].calls == []
    assert "GW12 so far" not in page_text and "provisional" not in page_text
    assert "Your team at the GW12 deadline" in page_text and "How far off" in page_text


def test_during_a_live_gameweek_both_cards_show_and_never_the_id(live_page):
    at = with_secret()
    week, record = visit(at, "record")
    for text in (escape(PAGE_LINE), "GW12 so far</th>", "×2 · playing", "Your team at the GW12 deadline"):
        assert text in week, text
    for text in ("GW12 so far", "provisional", "How far off"):
        assert text in record, text
    rows = record[record.index("WHAT&#x27;S BEHIND IT"):]
    assert rows.index("GW12 so far") < rows.index("How far off")  # step 11.1c: the first row
    assert live_page["fpl"].calls == ["event/12/live/", "fixtures/?event=12"]  # once: kept for both sections
    assert fake_live.TEAM_ID not in page_dump(at) and not at.exception


def test_your_team_line_waits_for_your_teams_own_deadline(live_page):
    live_page["gameweek"] = 13  # FPL's history has no GW13 row for the team yet
    week, record = visit(with_secret(), "record")
    assert "GW13 so far" in record
    assert "GW13 so far:" not in week and "Your team at the GW12 deadline" in week


def test_fpl_not_answering_shows_in_both_places_and_the_rest_works(live_page):
    live_page["fpl"] = fake_live.FakeFPL(fake_live.answers(12, GW12_PLAYERS, GW12), fail={"event/12/live/"})
    at = with_secret()
    week, record, players = visit(at, "record", "players")
    assert "GW12 so far" in record and "GW12 so far: FPL did not answer. Try again later." in week
    assert week.count("FPL did not answer. Try again later.") == 1
    for text, where in (("How far off", record), ("Your team at the GW12 deadline", week), ("Starting 11", week),
                        ("The steeper the line, the more points each extra £m buys.", players)):
        assert text in where, text
    assert not at.warning and not at.exception


def test_after_a_free_hit_the_line_counts_the_free_hit_squad(live_page, team_page):
    fh = list(range(950, 965))  # the Free Hit squad: no live points (not in the answer)
    team_page["fpl"].answers[fake_live.ENTRY + "event/12/picks/"] = fake_live.fake_fpl.picks(fh, 950, 951, 12,
                                                                                             chip="freehit")
    team_page["fpl"].answers[fake_live.ENTRY + "event/11/picks/"] = fake_live.fake_fpl.picks(
        fake_live.fake_fpl.PAGE_SLOTS, 31, 21, 11)
    at = run(with_secret())
    page_text = texts(at)
    assert "GW12 was your Free Hit" in page_text
    assert escape("GW12 so far: 0 points (provisional, your Free Hit squad), 11 of 11 players' matches finished.") \
        in page_text
    assert "GW12 so far</th>" not in page_text  # the table shows the squad that comes back: no live column
    assert "This week so far · GW12" in page_text  # step 11d: Week's card counts the Free Hit squad too (E46)
