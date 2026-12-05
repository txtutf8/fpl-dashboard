"""Step 11f: Plan's numbers (app/plan_view.py) and the page. The step file is docs/steps/step-11f-plan.md.
Step 11.1g (Plan lean) deleted step 11f's lanes, rows under them and summary card (app/plan_render.py). Their tests
moved to tests/app/test_app_plan_lean.py, where step 11f's numbers on the same plans are kept (OLD); the helpers below
(the made-up people and plan files) serve both files.

Hand-made squads only: made-up names, the optimizer tests' made-up world (tests/app/fake_pitch.py) and the fake team ID
(tests/team/fake_fpl.py; FPL has no such team). No real team ID and no real manager's data.
"""

from html import escape
from pathlib import Path

import pandas as pd
import pytest

from app import model_team_view as MV
from app import plan_lean as PNL
from app import plan_view as V
from app import sources
from app import style as S
from src.fpl.optimizer import chips as C
from src.fpl.optimizer import team as T
from test_app_advice import with_secret
from test_app_model_team import model_tab, write
from test_app_page import at_section, page, run, texts  # noqa: F401  (page: the step 5 fixture)
from test_app_week import week_page  # noqa: F401  (the fixture)
from test_app_advice import pitch_page  # noqa: F401  (week_page's fixture)

ROOT = Path(__file__).resolve().parents[2]

# Today's 15 (made-up names), and players who are not in the squad today.
PEOPLE = {1: ("Alder", "GK"), 2: ("Birch", "GK"), 3: ("Cole", "DEF"), 4: ("Dunn", "DEF"), 5: ("Earl", "DEF"),
          6: ("Frost", "DEF"), 7: ("Gale", "DEF"), 8: ("Hart", "MID"), 9: ("Ives", "MID"), 10: ("Joyce", "MID"),
          11: ("Kerr", "MID"), 12: ("Lowe", "MID"), 13: ("Moss", "FWD"), 14: ("Nash", "FWD"), 15: ("Orr", "FWD"),
          16: ("Pike", "FWD"), 17: ("Quinn", "MID"), 18: ("Reed", "FWD"), 19: ("Stone", "DEF"), 20: ("Tate", "MID"),
          21: ("Upton", "MID"), 22: ("Vale", "DEF")}
STARTERS, BENCH = [1, 3, 4, 5, 6, 8, 9, 10, 11, 13, 14], [2, 12, 15, 7]


def mv(o, i):
    return {"out": o, "in": i, "out_name": PEOPLE[o][0], "in_name": PEOPLE[i][0]}


def wk(gw, moves=(), free=1, hit=0, captain=13, chip=None, fixed=False):
    w = {"gameweek": gw, "moves": [mv(o, i) for o, i in moves], "free_transfers": free, "hit": hit, "bank": 0.5,
         "captain": captain, "captain_name": PEOPLE[captain][0], "vice": 8, "expected": 55.0, "fixed": fixed}
    if chip:
        w["chip"] = chip
    return w


def after(ids, moves):
    out = list(ids)
    for o, i in moves:
        if o in out:
            out[out.index(o)] = i
    return out


def entry(pid, hidden=()):
    return {"player_id": pid, "name": PEOPLE[pid][0], "position": PEOPLE[pid][1], "club": pid % 8, "buy_price": 5.0,
            "price": 5.0, "selling_price": 5.0, "points": 4.0, "playing": True,
            "status": "u" if pid in hidden else "a", "chance": None}


def plan_file(weeks, now=(), chip=None, hit=0, gain=12.5, better_in=8, hits=0, runs=None, status="move",
              file_status=T.MOVE, hidden=(), gameweek=14, captain=13) -> dict:
    """A model team file of step 6b (runs=None) or 11a (runs: the 10 runs): today's 15 with this week's moves `now`
    made (a Free Hit: its squad, with the squad that returns in `returns_to`)."""
    starters, bench = after(STARTERS, now), after(BENCH, now)
    followed = {"gain": gain, "share": better_in / 10 + 0.05, "better_in": better_in, "hits": hits,
                "now": [mv(o, i) for o, i in now], "later": sum(len(w["moves"]) for w in weeks[1:]),
                "this_week": None}
    if runs is not None:
        followed["runs"] = list(runs)
    d = {"team": T.MODEL, "gameweek": gameweek, "deadline_time": f"2026-12-{gameweek - 1:02d}T11:00:00Z",
         "saved_at": f"2026-12-{gameweek - 1:02d}T09:00:00Z", "start_gameweek": 13, "status": file_status,
         "problem": "", "numbers": "xpts", "horizon": [w["gameweek"] for w in weeks], "missed": [],
         "free_transfers": weeks[0]["free_transfers"], "transfers": [{**mv(o, i), "selling_price": 5.0, "price": 5.0}
                                                                     for o, i in now],
         "transfers_made": len(now), "hit": hit, "bank": 0.5,
         "squad": [entry(p, hidden) for p in starters + bench], "starters": starters, "bench": bench,
         "captain": captain, "vice": 8, "formation": [4, 4, 2], "chip": chip,
         "plan": {"status": status, "passes": status in ("move", "save"), "followed": followed, "best": followed,
                  "plans": 40, "weeks": weeks, "settings": {}},
         "settings": {"horizon": 6, "draws": 2000, "seed": 1, "min_share": 0.7, "min_gain": 1.0, "beam": 20,
                      "singles": 30, "pair_pool": 12, "max_moves": 2, "hit_min_share": 0.8, "hit_min_gain": 2.0},
         "players_saved_at": "2026-12-12T05:00:00Z"}
    if chip == C.FREE_HIT:
        d["returns_to"] = {"gameweek": gameweek + 1, "squad": [entry(p) for p in STARTERS + BENCH], "bank": 0.5,
                           "starters": STARTERS, "bench": BENCH, "captain": 13, "vice": 8, "formation": [4, 4, 2]}
    return d


# ---------- the sentence and the codes ----------

def test_no_hits_sentence_only_when_no_week_has_a_hit():
    weeks = [wk(14, [(13, 16)], 1, fixed=True), wk(15, (), 1), wk(16, [(9, 17)], 2)] + [wk(g, (), 2) for g in (17, 18, 19)]
    assert V.sentence(V.from_file(plan_file(weeks, now=[(13, 16)])).weeks) == \
        "No hits: every move fits inside the free transfers."
    hold = V.from_file(plan_file([wk(14, (), 1, fixed=True)] + [wk(g, (), 2) for g in range(15, 20)],
                                 status="hold", file_status=T.HOLD_STATUS, gain=0.0, better_in=0))
    assert V.sentence(hold.weeks) == "No moves: the plan holds every week."


def test_the_codes_are_unique_and_follow_the_rule():
    names = {1: "Gabriel", 2: "Gabriel", 3: "B.Fernandes", 4: "Fernández", 5: "Ødegaard", 6: "O'Nien",
             7: "Gab", 8: "G", **{k: "Gabriel" for k in range(9, 30)}}
    code = V.codes(list(names), names)
    assert code[1] == "GAB" and code[2] == "GAL" and code[3] == "FER" and code[4] == "FEZ"
    assert code[5] == "ODE" and code[6] == "ONI" and code[8] == "G"
    assert len(set(code.values())) == len(code)  # unique on one screen, however many share a name


def test_holders_follow_the_moves_and_a_free_hit_returns():
    """The holders (step 11f's rule, kept by step 11.1g's bars): a move fills the out player's place; a Free Hit
    this week holds GW14 only."""
    weeks = [V.Week(14, ((13, 16),), 1, 0, 16, C.FREE_HIT, True), V.Week(15, (), 1, 0, 13, None, False),
             V.Week(16, ((14, 18),), 2, 0, 13, None, False)]
    held, arrived, lost = V.holders([13, 14], weeks, free_hit_now=True)
    assert held == [[16, 14], [13, 14], [13, 18]] and arrived == [{0}, set(), {1}] and lost == []
    held, _, _ = V.holders([13, 14], weeks)
    assert held == [[16, 14], [16, 14], [16, 18]]


# ---------- the summary: the whole plan's gain and its 10 runs (decision 10) ----------

RUNS = (-1.2, -0.4, 0.0, 0.9, 1.8, 2.5, 3.0, 4.1, 5.6, 9.3)


def test_the_summary_with_the_runs_of_step_11a():
    weeks = [wk(14, [(13, 16)], 1, fixed=True)] + [wk(g, (), 1) for g in range(15, 20)]
    sq = V.from_file(plan_file(weeks, now=[(13, 16)], runs=RUNS, better_in=7, gain=3.4))
    s = V.summary(sq)
    assert s["title"] == "The next 6 gameweeks" and s["gain"] == 3.4 and not s["count_only"]
    assert s["runs"]["n"] == 7 == sum(x > 0 for x in RUNS)  # the good bars are the margin's own count
    assert s["fixed"] == f"Only GW14 is fixed. {V.FIXED_MODEL}"


def test_a_file_without_runs_shows_the_count_only():
    weeks = [wk(14, [(13, 16)], 1, fixed=True)] + [wk(g, (), 1) for g in range(15, 20)]
    s = V.summary(V.from_file(plan_file(weeks, now=[(13, 16)], better_in=8)))
    assert s["runs"] is None and s["count_only"]


def test_a_hold_says_the_margin_and_marks_the_later_moves():
    weeks = [wk(14, (), 1, fixed=True), wk(15, [(13, 16)], 2)] + [wk(g, (), 1) for g in (16, 17, 18, 19)]
    s = V.summary(V.from_file(plan_file(weeks, status="hold", file_status=T.HOLD_STATUS, gain=0.6, better_in=5)))
    assert s["lines"] == ["No plan passes the margin (better in 7 of 10 and 1.0 points or more; with a hit 8 of 10 "
                          "and 2.0 points), so this week holds. The later moves are the best plan so far, below the "
                          "margin: they can change."]


def test_a_missed_deadline_is_said():
    """F37 and E29: a deadline after the newest file passed with no file: the team kept its squad."""
    deadlines = {14: "2026-12-13T11:00:00Z", 15: "2026-12-20T11:00:00Z", 16: "2026-12-27T11:00:00Z"}
    now = pd.Timestamp("2026-12-21T12:00Z")
    assert V.missed_line(14, deadlines, now) == (
        "No decision was saved for GW15: the team kept its squad, 11 and captain there, and gains a free transfer for "
        "each (a missed deadline). The lanes are the GW14 plan.")
    assert V.missed_line(14, deadlines, pd.Timestamp("2026-12-14T12:00Z")) == ""
    assert V.missed_line(14, None, now) == ""


# ---------- step 11f's code that step 11.1g deleted, and the pitch ----------

def test_step_11fs_lanes_rows_and_summary_card_are_gone():
    """Step 11.1g, chunk 10: Plan stays one answer. Step 11f's HTML module and its lane rules are gone."""
    assert not (ROOT / "app" / "plan_render.py").exists()
    with pytest.raises(ImportError):
        __import__("app.plan_render")
    for name in ("lanes", "under", "gain_words", "ahead_words", "KEY", "KEY_NO_PLAYED", "STAY", "ARRIVE", "AFTER"):
        assert not hasattr(V, name), name
    for rule in (".lanes .lrw", ".card.lanes-card", ".lanes .lc", "LANE_MIN"):
        assert rule not in S.PAGE_CSS
    assert not hasattr(S, "LANE_MIN")


def test_the_pitch_is_gone():
    assert not (ROOT / "app" / "pitch.py").exists()
    with pytest.raises(ImportError):
        __import__("app.pitch")
    assert ".pitch {" not in S.PAGE_CSS and ".pc {" not in S.PAGE_CSS and "movebox" not in S.PAGE_CSS
    assert not hasattr(MV, "cards") and not hasattr(MV, "plan_rows")


# ---------- the page ----------

def test_plan_opens_on_the_model_team_without_a_team_id(page, monkeypatch):
    monkeypatch.setattr(sources, "projection_data", lambda *a, **k: pytest.fail("the model team waited for the "
                                                                                "projections"))
    at = run(at_section("plan"))
    switch = at.button_group(key=S.PLAN_KEY)
    assert switch.value == V.MODEL and list(switch.options) == ["Your team", "Model team"]
    assert MV.NO_FILE in model_tab(at)
    switch.set_value(V.MINE)
    html = model_tab(run(at))
    assert "Your team is not set up" in html and MV.NO_FILE not in html


def test_plan_with_the_fake_team_opens_on_your_team(week_page):
    """The fake team ID (FPL has no such team) and the made-up world: your plan as the ring and the rows, the
    Advanced row with R18's lines; never the ID."""
    at = with_secret()
    at.query_params["section"] = "plan"
    at = run(run(at))
    assert at.button_group(key=S.PLAN_KEY).value == V.MINE
    html = model_tab(at)
    for text in ("THE NEXT 6 WEEKS", PNL.SUB, "<b>GW13</b>", "<div class='pn-row fx'>",
                 f"Only GW13 is fixed. {V.FIXED_MINE}"):
        assert text in html, text
    row = texts(at)
    for text in ("Advanced metrics <span class='anames'>· squad lanes</span>", "Settings not yet tested.",
                 "Moves made since the GW12 deadline are not counted."):
        assert text in row, text
    assert fake_id_absent(html) and fake_id_absent(row)
    at.button_group(key=S.PLAN_KEY).set_value(V.MODEL)
    at = run(at)
    html = model_tab(at)
    assert MV.NO_FILE in html and "THE NEXT 6 WEEKS" not in html and "Settings not yet tested." not in texts(at)


def fake_id_absent(html: str) -> bool:
    from test_app_advice import fake_pitch
    return str(fake_pitch.fake_fpl.TEAM_ID) not in html


def test_the_model_team_view(page):
    """The model team's newest file: when it was fixed, the ring, the rows; its move line and rule line in the small
    print. Step 11.1c: the card "Model team: points" moved to Record's row "Model team"."""
    weeks = [wk(14, [(13, 16)], 1, fixed=True)] + [wk(g, (), 1) for g in range(15, 20)]
    d = plan_file(weeks, now=[(13, 16)], runs=RUNS, better_in=7, gain=3.4)
    write(sources.DATA_DIR, d)
    html = model_tab(run(at_section("plan")))
    for text in ("Plan for GW14", "+3.4", "7 of 10</strong> runs come out ahead", "<b>GW19</b>",
                 "Move: Moss → Pike", escape(MV.RULES), "<span class='i fx' title='Pike'>PIK</span>"):
        assert text in html, text
    assert html.index("<b>GW19</b>") < html.index("Move: Moss → Pike") and "Model team: points" not in html


def test_plan_is_in_the_page_texts(page):
    """The page's own words: the switch and the message card, no Streamlit error."""
    at = run(at_section("plan"))
    assert not at.error and list(at.button_group(key=S.PLAN_KEY).options) == ["Your team", "Model team"]
    assert MV.NO_FILE in texts(at)
