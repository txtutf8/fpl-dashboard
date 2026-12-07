"""Step 11.1g: Plan (lean) and the Advanced screen Squad lanes (app/plan_lean.py, app/plan_lean_render.py; the step
file is docs/steps/step-11.1g-plan-lean.md).

Hand-made squads only: step 11f's made-up names and plan files (test_app_plan.py), the optimizer tests' made-up world
(tests/app/fake_pitch.py) and the fake team ID (tests/team/fake_fpl.py; FPL has no such team). No real team ID and no
real manager's data.
"""

import re
from html import escape

import pytest

from app import advanced as ADV
from app import plan_lean as PL
from app import plan_lean_render as PLR
from app import plan_view as V
from app import sources
from app import style as S
from app import week_lean_render as WLR
from app import week_view as WV
from src.fpl import live as L
from src.fpl.optimizer import chips as C
from src.fpl.optimizer import team as T
from test_app_advice import world
from test_app_plan import RUNS, STARTERS, fake_id_absent, plan_file, wk
from test_app_model_team import write
from test_app_page import APP, nav_html, page, run, texts  # noqa: F401  (page: the step 5 fixture)
from test_app_week import week_page  # noqa: F401  (the fixture)
from test_app_advice import pitch_page, with_secret  # noqa: F401  (week_page's fixture)
from streamlit.testing.v1 import AppTest

STAY, ARRIVE, AFTER = "stay", "arrive", "after"  # step 11f's cell kinds: today's player, an arrival, stays after it


# ---------- the hand-made plans (each a model team file of step 6b or 11a) ----------

def scenarios() -> dict:
    fh = [(13, 16), (9, 17), (3, 19)]
    wc = [(13, 16), (9, 17), (3, 19), (12, 20)]
    return {
        # This week Moss → Pike; GW16 two moves on two free transfers; GW17 two moves on one, a −4 hit; the 10 runs.
        "moves_hit": plan_file([wk(14, [(13, 16)], 1, captain=16, fixed=True), wk(15, (), 1, captain=16),
                                wk(16, [(9, 17), (14, 18)], 2, 0, captain=8),
                                wk(17, [(12, 20), (11, 21)], 1, 4, captain=16), wk(18, (), 1, captain=16),
                                wk(19, (), 2, captain=16)],
                               now=[(13, 16)], hits=4, captain=16, runs=RUNS, better_in=7, gain=3.4),
        # A Free Hit this week: its squad holds GW14 only, then today's squad returns (E47).
        "free_hit": plan_file([wk(14, fh, 1, chip=C.FREE_HIT, captain=16, fixed=True), wk(15, (), 1),
                               wk(16, [(14, 18)], 2)] + [wk(g, (), 1) for g in (17, 18, 19)],
                              now=fh, chip=C.FREE_HIT, captain=16),
        # A Wildcard this week: its arrivals stay.
        "wildcard": plan_file([wk(14, wc, 1, chip=C.WILDCARD, fixed=True)] + [wk(g, (), 2) for g in range(15, 20)],
                              now=wc, chip=C.WILDCARD),
        # A Bench Boost in GW16 and a Free Hit in GW18: the plan holds no squad for them, so no lane changes.
        "later_chips": plan_file([wk(14, (), 1, fixed=True), wk(15, (), 2), wk(16, (), 3, chip=C.BENCH_BOOST),
                                  wk(17, (), 4), wk(18, (), 5, chip=C.FREE_HIT), wk(19, (), 5)],
                                 status="save", file_status=T.HOLD_STATUS),
        # E31 and E34: 5 free transfers every week; Pike comes in GW15 and goes in GW17 (Reed takes the place).
        "bought_then_sold": plan_file([wk(14, (), 5, fixed=True), wk(15, [(13, 16)], 5), wk(16, (), 5),
                                       wk(17, [(16, 18)], 5), wk(18, (), 5), wk(19, (), 5)],
                                      status="save", file_status=T.HOLD_STATUS),
        # Moss goes in GW15 and is bought back in GW17: two stays, two bars.
        "bought_back": plan_file([wk(14, (), 1, fixed=True), wk(15, [(13, 16)], 2), wk(16, (), 1),
                                  wk(17, [(16, 13)], 2), wk(18, (), 2), wk(19, (), 3)],
                                 status="save", file_status=T.HOLD_STATUS, gain=2.2, better_in=7),
        # A hold: no plan passes the margin; the later move is the best plan so far. No runs: the count only.
        "hold": plan_file([wk(14, (), 1, fixed=True), wk(15, [(13, 16)], 2)] + [wk(g, (), 1) for g in (16, 17, 18, 19)],
                          status="hold", file_status=T.HOLD_STATUS, gain=0.6, better_in=5),
    }


# GW13's points and the projection saved before its deadline, by hand (the played column, step 4.5.1's numbers).
PLAYED = {1: {"points": 2, "state": L.FINISHED, "expected": 3.1}, 13: {"points": 13, "state": L.FINISHED, "expected": 5.2},
          2: {"points": 7, "state": L.FINISHED, "expected": 2.6}, 8: {"points": 0, "state": L.NOT_STARTED, "expected": 4.4},
          9: {"points": 0, "state": L.NO_MATCH, "expected": None}, 3: {"points": 4, "state": L.FINISHED, "expected": 4.0}}


def played(name: str):
    return V.played(13, PLAYED, set(STARTERS), False, sources.SAVED) if name == "moves_hit" else None


# ---------- 1. same numbers: step 11f's Plan and the lean screens, on the same plans ----------
# Step 11f's numbers on these plans (plan_view.summary, plan_view.lanes and the rows under the lanes), recorded in
# commit 1 of step 11.1g, where test_step_11f_gives_the_recorded_numbers ran step 11f's code on the same plans and
# found these values. Commit 2 deleted step 11f's lanes, rows and summary card (app/plan_render.py, plan_view.lanes);
# OLD keeps their numbers, so this test still holds. The lean screens must show the same numbers: the gain, N of 10, the moves, the free transfers, the hits, the captain and the
# chip per week, who holds each place each week and where a move arrives, the played column, the sentences.
# cells: the places whose holder changes, per week (step 11f's kind, the holder); every other place is today's player.
OLD = {
    "moves_hit": dict(
        gameweeks=[14, 15, 16, 17, 18, 19], gain=3.4, better_in=7, runs_n=7, count_only=False,
        moves=[1, 0, 2, 2, 0, 0], free=[1, 1, 2, 1, 1, 2], hit=[0, 0, 0, 4, 0, 0],
        captain=["PIK", "PIK", "HAR", "PIK", "PIK", "PIK"], chip=["", "", "", "", "", ""],
        cells={9: [(STAY, 9), (STAY, 9), (ARRIVE, 17), (AFTER, 17), (AFTER, 17), (AFTER, 17)],
               11: [(STAY, 11), (STAY, 11), (STAY, 11), (ARRIVE, 21), (AFTER, 21), (AFTER, 21)],
               12: [(STAY, 12), (STAY, 12), (STAY, 12), (ARRIVE, 20), (AFTER, 20), (AFTER, 20)],
               13: [(ARRIVE, 16), (AFTER, 16), (AFTER, 16), (AFTER, 16), (AFTER, 16), (AFTER, 16)],
               14: [(STAY, 14), (STAY, 14), (ARRIVE, 18), (AFTER, 18), (AFTER, 18), (AFTER, 18)]},
        sentence="Hits: −4 in GW17. Each move beyond the free transfers costs 4 points.",
        moves_lines=["GW14: Moss → Pike.", "GW16: Ives → Quinn, Nash → Reed.", "GW17: Lowe → Tate, Kerr → Upton."],
        lines=[], fixed="Only GW14 is fixed. The rest is redrawn at the model team's next save.",
        played={1: (2, False, False), 2: (7, True, True), 3: (4, False, False), 7: (None, False, True),
                8: (None, False, False), 9: (None, False, False), 12: (None, False, True), 13: (13, True, False),
                15: (None, False, True)}),
    "free_hit": dict(
        gameweeks=[14, 15, 16, 17, 18, 19], gain=12.5, better_in=8, runs_n=None, count_only=True,
        moves=[3, 0, 1, 0, 0, 0], free=[1, 1, 2, 1, 1, 1], hit=[0, 0, 0, 0, 0, 0],
        captain=["PIK", "MOS", "MOS", "MOS", "MOS", "MOS"], chip=["FH", "", "", "", "", ""],
        cells={3: [(ARRIVE, 19), (STAY, 3), (STAY, 3), (STAY, 3), (STAY, 3), (STAY, 3)],
               9: [(ARRIVE, 17), (STAY, 9), (STAY, 9), (STAY, 9), (STAY, 9), (STAY, 9)],
               13: [(ARRIVE, 16), (STAY, 13), (STAY, 13), (STAY, 13), (STAY, 13), (STAY, 13)],
               14: [(STAY, 14), (STAY, 14), (ARRIVE, 18), (AFTER, 18), (AFTER, 18), (AFTER, 18)]},
        sentence="No hits: the Free Hit's moves are free, and every other move fits inside the free transfers.",
        moves_lines=["GW14: Free Hit, 3 moves, no hit.", "GW16: Nash → Reed."],
        lines=["GW14 plays the Free Hit: the chip line under the lanes gives its own gain. The number above is the rest "
               "of the plan, from the squad that returns."],
        fixed="Only GW14 is fixed. The rest is redrawn at the model team's next save."),
    "wildcard": dict(
        gameweeks=[14, 15, 16, 17, 18, 19], gain=12.5, better_in=8, runs_n=None, count_only=True,
        moves=[4, 0, 0, 0, 0, 0], free=[1, 2, 2, 2, 2, 2], hit=[0, 0, 0, 0, 0, 0],
        captain=["MOS", "MOS", "MOS", "MOS", "MOS", "MOS"], chip=["WC", "", "", "", "", ""],
        cells={3: [(ARRIVE, 19)] + [(AFTER, 19)] * 5, 9: [(ARRIVE, 17)] + [(AFTER, 17)] * 5,
               12: [(ARRIVE, 20)] + [(AFTER, 20)] * 5, 13: [(ARRIVE, 16)] + [(AFTER, 16)] * 5},
        sentence="No hits: the Wildcard's moves are free.", moves_lines=["GW14: Wildcard, 4 moves, no hit."],
        lines=["GW14 plays the Wildcard: the chip line under the lanes gives its own gain. The number above is the rest "
               "of the plan, from the squad it builds."],
        fixed="Only GW14 is fixed. The rest is redrawn at the model team's next save."),
    "later_chips": dict(
        gameweeks=[14, 15, 16, 17, 18, 19], gain=12.5, better_in=8, runs_n=None, count_only=True,
        moves=[0, 0, 0, 0, 0, 0], free=[1, 2, 3, 4, 5, 5], hit=[0, 0, 0, 0, 0, 0],
        captain=["MOS", "MOS", "MOS", "MOS", "MOS", "MOS"], chip=["", "", "BB", "", "FH", ""], cells={},
        sentence="No moves: the plan holds every week.", moves_lines=[], lines=[],
        fixed="Only GW14 is fixed. The rest is redrawn at the model team's next save."),
    "bought_then_sold": dict(
        gameweeks=[14, 15, 16, 17, 18, 19], gain=12.5, better_in=8, runs_n=None, count_only=True,
        moves=[0, 1, 0, 1, 0, 0], free=[5, 5, 5, 5, 5, 5], hit=[0, 0, 0, 0, 0, 0],
        captain=["MOS", "MOS", "MOS", "MOS", "MOS", "MOS"], chip=["", "", "", "", "", ""],
        cells={13: [(STAY, 13), (ARRIVE, 16), (AFTER, 16), (ARRIVE, 18), (AFTER, 18), (AFTER, 18)]},
        sentence="No hits: every move fits inside the free transfers.",
        moves_lines=["GW15: Moss → Pike.", "GW17: Pike → Reed."], lines=[],
        fixed="Only GW14 is fixed. The rest is redrawn at the model team's next save."),
    "bought_back": dict(
        gameweeks=[14, 15, 16, 17, 18, 19], gain=2.2, better_in=7, runs_n=None, count_only=True,
        moves=[0, 1, 0, 1, 0, 0], free=[1, 2, 1, 2, 2, 3], hit=[0, 0, 0, 0, 0, 0],
        captain=["MOS", "MOS", "MOS", "MOS", "MOS", "MOS"], chip=["", "", "", "", "", ""],
        cells={13: [(STAY, 13), (ARRIVE, 16), (AFTER, 16), (ARRIVE, 13), (STAY, 13), (STAY, 13)]},
        sentence="No hits: every move fits inside the free transfers.",
        moves_lines=["GW15: Moss → Pike.", "GW17: Pike → Moss."], lines=[],
        fixed="Only GW14 is fixed. The rest is redrawn at the model team's next save."),
    "hold": dict(
        gameweeks=[14, 15, 16, 17, 18, 19], gain=0.6, better_in=5, runs_n=None, count_only=True,
        moves=[0, 1, 0, 0, 0, 0], free=[1, 2, 1, 1, 1, 1], hit=[0, 0, 0, 0, 0, 0],
        captain=["MOS", "MOS", "MOS", "MOS", "MOS", "MOS"], chip=["", "", "", "", "", ""],
        cells={13: [(STAY, 13), (ARRIVE, 16), (AFTER, 16), (AFTER, 16), (AFTER, 16), (AFTER, 16)]},
        sentence="No hits: every move fits inside the free transfers.", moves_lines=["GW15: Moss → Pike."],
        lines=["No plan passes the margin (better in 7 of 10 and 1.0 points or more; with a hit 8 of 10 and 2.0 points), "
               "so this week holds. The later moves are the best plan so far, below the margin: they can change."],
        fixed="Only GW14 is fixed. The rest is redrawn at the model team's next save."),
}


def holders_of(v: dict) -> dict[int, list[tuple[bool, int]]]:
    """Per place (today's player): per week (a move arrives this week, the holder), from the lean screen's bars."""
    n = len(v["columns"])
    out = {}
    for g in v["groups"]:
        for lane in g["lanes"]:
            weeks = [None] * n
            for b in lane["bars"]:
                for k in range(b["start"], b["end"] + 1):
                    assert weeks[k] is None, "two bars in one week"
                    weeks[k] = (k == b["start"] and b["out_id"] is not None, b["player_id"])
            assert None not in weeks, "a week with no bar"
            out[lane["player_id"]] = weeks
    return out


@pytest.mark.parametrize("name", list(OLD))
def test_plan_lean_shows_the_same_numbers(name):
    """The ring, the rows, the tiles, the bars, the free moves and the left column give OLD's numbers."""
    old = OLD[name]
    sq = V.from_file(scenarios()[name])
    h, r, ts = PL.hero(sq), PL.rows(sq), PL.tiles(sq)
    v = PL.lanes(sq, played(name))
    rows = r["rows"]
    # the ring and the tiles: the gain, N of 10, the runs or the count only
    assert h["gain"] == old["gain"] and h["n"] == old["better_in"] and h["count_only"] == old["count_only"]
    assert (None if h["runs"] is None else h["runs"]["n"]) == old["runs_n"]
    assert h["moves"] == sum(old["moves"]) and h["hits"] == sum(old["hit"])
    assert [t["value"] for t in ts] == [WV.signed(old["gain"]), str(sum(old["moves"])), str(sum(old["hit"]) // 4),
                                        f"{old['better_in']}/10"]
    assert h["ahead"] == f"{old['better_in']} of 10"
    # one row per gameweek: the plan's own numbers
    assert [x["gameweek"] for x in rows] == old["gameweeks"] == [c["gameweek"] for c in v["columns"]]
    assert [len(x["moves"]) for x in rows] == old["moves"]
    assert [x["free"] for x in rows] == old["free"]
    assert [x["hit"] for x in rows] == old["hit"]
    assert [x["captain"] for x in rows] == old["captain"]
    assert [x["chip"] for x in rows] == old["chip"]
    # the free moves: one dot per free transfer, the moves that use them filled (a Wildcard or Free Hit uses none)
    for f, x, chip in zip(v["free"], rows, old["chip"]):
        assert len(f["dots"]) == x["free"] and f["hit"] == x["hit"] and f["chip"] == chip
        assert sum(f["dots"]) == (0 if chip in ("WC", "FH") else min(len(x["moves"]), x["free"]))
    # the bars: who holds each place each week, and the week a move arrives
    held = holders_of(v)
    n = len(old["gameweeks"])
    for pid, weeks in held.items():
        want = old["cells"].get(pid, [(STAY, pid)] * n)
        assert [w[1] for w in weeks] == [c[1] for c in want], pid
        assert [w[0] for w in weeks] == [c[0] == ARRIVE for c in want], pid
    # the sentences: step 11f's, now under the key of Squad lanes and under the ring of Plan
    # a Wildcard or Free Hit week keeps step 11f's words and names its moves after them (its bars are one week wide)
    new = PL.lines(sq, v)
    assert new[0] == old["sentence"] and len(new) == 1 + len(old["moves_lines"])
    for line, was in zip(new[1:], old["moves_lines"]):
        assert line == was if " no hit." not in was else line.startswith(was[:-1] + ": ")
    assert h["lines"] == [x.replace(PL.UNDER_LANES, PL.BELOW) for x in old["lines"]]
    assert h["fixed"] == old["fixed"]
    # the left column: step 11f's played cells
    if "played" in old:
        cells = {lane["player_id"]: lane["left"] for g in v["groups"] for lane in g["lanes"]}
        for pid, (pts, haul, bench) in old["played"].items():
            assert (cells[pid]["points"], cells[pid]["haul"], cells[pid]["bench"]) == (pts, haul, bench), pid
    else:
        assert all(lane["left"] is None for g in v["groups"] for lane in g["lanes"])


@pytest.mark.parametrize("name", list(OLD))
def test_the_html_shows_the_same_numbers(name):
    old = OLD[name]
    sq = V.from_file(scenarios()[name])
    h, r = PL.hero(sq), PL.rows(sq)
    v = PL.lanes(sq, played(name))
    plan = PLR.hero(h) + PLR.rows(r, h["fixed"])
    lanes = PLR.top(PL.tiles(sq), h, []) + PLR.lanes_screen(v)
    assert f"<span class='wl-gain good'>{escape(WV.signed(old['gain']))}</span>" in plan or \
        f"<span class='wl-gain '>{escape(WV.signed(old['gain']))}</span>" in plan
    assert f"{old['better_in']} of 10</strong> runs come out ahead" in plan
    assert f"<b class='good'>{escape(WV.signed(old['gain']))}</b>" in lanes and f"<b class=''>{old['better_in']}/10</b>" in lanes
    for gw, free, hit, cap in zip(old["gameweeks"], old["free"], old["hit"], old["captain"]):
        assert f"<b>GW{gw}</b><span>{free} free</span>" in plan
        if hit:
            assert f"<span class='pn-hit'>−{hit}</span>" in plan
    assert plan.count("<span class='pn-c'>C</span>") == len(old["gameweeks"])
    for gw, chip in zip(old["gameweeks"], old["chip"]):
        if chip:
            assert f"<span class='pn-tag'>{chip}</span>" in plan and f"<span class='sl-chip'>{chip}</span>" in lanes
    assert escape(old["fixed"]) in plan
    assert lanes.count("class='sl-lane'") == 15 and len(re.findall(r"class='sl-h(?: fx)?'>GW", lanes)) == len(old["gameweeks"])


# ---------- 2. Plan: the ring and the rows ----------

def test_the_ring_says_the_plan_its_moves_and_its_hits():
    h = PL.hero(V.from_file(scenarios()["moves_hit"]))
    assert h["title"] == "THE NEXT 6 WEEKS" and h["centre"] == "+3.4" and h["sub"] == "pts vs holding"
    assert h["headline"] == ["5 moves.", "1 hit, −4."] and h["passes"] and h["good"]
    assert h["alt"] == ("+3.4 points against holding every week, after hits; the ring is 7 of 10 full: 7 of 10 runs come "
                        "out ahead.")
    html = PLR.hero(h)
    assert "<span>5 moves.</span><span>1 hit, −4.</span>" in html and "class='hero wl-call pn-hero'" in html
    assert "<strong class='good'>7 of 10</strong> runs come out ahead" in html
    assert html.count("<img src='data:image/svg+xml;base64,") == 1 and "<svg" not in html


def test_a_hold_has_a_faint_ring_and_says_the_margin():
    h = PL.hero(V.from_file(scenarios()["hold"]))
    assert not h["passes"] and not h["good"] and h["headline"] == ["1 move.", "No hits."]
    html = PLR.hero(h)
    assert "<strong class=''>5 of 10</strong>" in html and "No plan passes the margin" in html
    assert WLR.ring_svg(5, False) in html  # Faint, no glow


def test_one_move_one_hit_and_no_moves_words():
    assert PL.headline(1, 0) == ["1 move.", "No hits."]
    assert PL.headline(0, 0) == ["No moves.", "No hits."]
    assert PL.headline(10, 8) == ["10 moves.", "2 hits, −8."]


def test_a_row_per_gameweek_with_codes_captain_chip_and_hit():
    sq = V.from_file(scenarios()["moves_hit"])
    r = PL.rows(sq)
    first = r["rows"][0]
    assert first["fixed"] and first["moves"] == [{"out": "MOS", "in": "PIK", "out_name": "Moss", "in_name": "Pike"}]
    assert PL.row_words(r["rows"][3]) == ("GW17, planned, can change, 1 free transfer: Lowe to Tate, Kerr to Upton. "
                                          "Captain Pike. Hit −4.")
    html = PLR.rows(r, "Only GW14 is fixed.")
    assert "<div class='pn-row fx'>" in html and html.count("<div class='pn-row'>") == 5
    assert "<span class='i fx' title='Pike'>PIK</span>" in html  # this week's arrival in Violet
    assert "<span class='i' title='Quinn'>QUI</span>" in html
    assert html.count("<span class='pn-none'>no moves</span>") == 3
    assert "<p class='pn-fixed'>Only GW14 is fixed.</p>" in html


def test_a_squad_chip_week_names_its_moves_under_the_key():
    """Step 11f's line gave a Wildcard or Free Hit week's count only; Squad lanes names the moves after it, because
    the arrivals' bars are one week wide and cut a long name with "…" (the step file's "What can go wrong")."""
    fh = PL.moves_lines(V.from_file(scenarios()["free_hit"]))
    assert fh == ["GW14: Free Hit, 3 moves, no hit: Moss → Pike, Ives → Quinn, Cole → Stone.", "GW16: Nash → Reed."]
    wc = PL.moves_lines(V.from_file(scenarios()["wildcard"]))
    assert wc == ["GW14: Wildcard, 4 moves, no hit: Moss → Pike, Ives → Quinn, Cole → Stone, Lowe → Tate."]


def test_e48_codes_are_unique_on_one_screen():
    """E48: two players whose names start alike get different codes on one screen (step 11f's rule, one code map for
    the rows and every captain)."""
    places = [{"player_id": p, "name": n, "position": "FWD"} for p, n in ((1, "Pike"), (2, "Pikett"), (3, "Pikeman"))]
    weeks = [V.Week(14, ((1, 4),), 1, 0, 3, None, True), V.Week(15, ((2, 5),), 1, 0, 4, None, False)]
    names = {1: "Pike", 2: "Pikett", 3: "Pikeman", 4: "Pikes", 5: "Pikestaff"}
    r = PL.rows(V.Squad(V.MODEL, places, weeks, names))["rows"]
    codes = [r[0]["moves"][0]["out"], r[0]["moves"][0]["in"], r[1]["moves"][0]["out"], r[1]["moves"][0]["in"],
             r[0]["captain"]]
    assert codes == ["PIK", "PIS", "PIT", "PIF", "PIN"] and len(set(codes)) == 5
    assert r[1]["captain"] == "PIS"


def test_a_first_squad_row_and_free_cell():
    w = V.Week(14, (), None, 0, 13, None, True)
    assert PL.free_text(None) == "first squad"
    assert PL.free_cell(w) == {"free": None, "used": 0, "dots": [], "text": "–", "hit": 0, "chip": "", "chip_name": "",
                               "words": "GW14: first squad, no free transfers"}


def test_a_plan_longer_than_six_weeks_says_so():
    weeks = [wk(g, (), 1, fixed=g == 14) for g in range(14, 24)]
    sq = V.from_file(plan_file(weeks))
    r = PL.rows(sq)
    assert len(r["rows"]) == 6 and r["cut"] == 4 and r["last"] == 23
    assert "The plan runs to GW23; the rows show its first 6 gameweeks." in PLR.rows(r, "")
    v = PL.lanes(sq)
    assert "The plan runs to GW23; the lanes show its first 6 gameweeks." in PL.lines(sq, v)


# ---------- 3. Squad lanes: the bars ----------

def bars_of(v, pid):
    return [(b["name"], b["start"], b["end"], b["kind"], b["ends"]) for g in v["groups"] for lane in g["lanes"]
            if lane["player_id"] == pid for b in lane["bars"]]


def test_one_bar_per_player_per_stay():
    v = PL.lanes(V.from_file(scenarios()["moves_hit"]))
    assert bars_of(v, 13) == [("Pike", 0, 5, PL.NOW, False)]  # comes in this week, stays
    assert bars_of(v, 9) == [("Ives", 0, 1, PL.TODAY, True), ("Quinn", 2, 5, PL.PLANNED, False)]
    assert bars_of(v, 1) == [("Alder", 0, 5, PL.TODAY, False)]
    pike = next(b for g in v["groups"] for lane in g["lanes"] if lane["player_id"] == 13 for b in lane["bars"])
    assert pike["out"] == "Moss" and pike["captain"] == [0, 1, 3, 4, 5]
    assert pike["words"] == "Pike, comes in this week for Moss, GW14–19, captain in GW14, GW15, GW17, GW18, GW19."


def test_a_free_hit_player_and_the_returning_player_get_a_bar_each():
    """E47: the Free Hit's Pike holds GW14 only; Moss's place returns to him from GW15: two bars in one lane."""
    v = PL.lanes(V.from_file(scenarios()["free_hit"]))
    assert bars_of(v, 13) == [("Pike", 0, 0, PL.NOW, True), ("Moss", 1, 5, PL.TODAY, False)]
    html = PLR.lanes(v)
    lane = re.search(r"aria-label='Moss&#x27;s place, FWD'>(.*?)</div></div>(?=<div class='sl-lane'|<div class='sl-gap')",
                     html).group(1)
    assert lane.count("class='sl-bar") == 2 and lane.count(">Moss<") == 1 and lane.count(">Pike <span") == 1
    f = v["free"][0]
    assert f["text"] == "moves free" and f["dots"] == [False] and f["chip"] == "FH"
    assert f["words"] == "GW14: Free Hit, 3 moves with no free transfer used; 1 kept."


def test_a_player_bought_back_gets_two_bars_and_his_name_twice():
    v = PL.lanes(V.from_file(scenarios()["bought_back"]))
    assert bars_of(v, 13) == [("Moss", 0, 0, PL.TODAY, True), ("Pike", 1, 2, PL.PLANNED, True),
                              ("Moss", 3, 5, PL.PLANNED, False)]
    html = PLR.lanes(v)
    lane = html.split("aria-label='Moss&#x27;s place, FWD'>", 1)[1].split("class='sl-lane'", 1)[0]
    assert lane.count("<span class='sl-nm' aria-hidden='true'>Moss</span>") == 2  # once per bar


def test_a_bought_then_sold_player_and_a_wildcard():
    v = PL.lanes(V.from_file(scenarios()["bought_then_sold"]))
    assert bars_of(v, 13) == [("Moss", 0, 0, PL.TODAY, True), ("Pike", 1, 2, PL.PLANNED, True),
                              ("Reed", 3, 5, PL.PLANNED, False)]
    w = PL.lanes(V.from_file(scenarios()["wildcard"]))
    assert bars_of(w, 13) == [("Pike", 0, 5, PL.NOW, False)]
    assert w["free"][0]["text"] == "moves free" and w["free"][0]["chip"] == "WC"


def test_a_captain_line_for_each_week_he_is_captain():
    v = PL.lanes(V.from_file(scenarios()["moves_hit"]))
    html = PLR.lanes(v)
    assert html.count("class='sl-cap'") == 6  # Pike 5 weeks, Hart GW16
    # Pike's bar spans 6 weeks: each line is a sixth of it
    assert "left:calc(0.000% + 5px);width:calc(16.667% - 10px)" in html
    hart = html.split(">Hart<", 1)[1].split("</div>", 1)[0]
    assert hart.count("class='sl-cap'") == 1 and "left:calc(33.333% + 5px)" in hart


def test_a_bar_is_placed_by_its_weeks():
    v = PL.lanes(V.from_file(scenarios()["moves_hit"]))
    html = PLR.lanes(v)
    assert "class='sl-bar planned' style='left:calc(33.333% + 1.5px);width:calc(66.667% - 3px)' title='Quinn'" in html
    assert "class='sl-bar today ends' style='left:calc(0.000% + 1.5px);width:calc(33.333% - 3px)' title='Ives'" in html
    assert "<span class='sl-nm' aria-hidden='true'>Pike <span class='for'>for Moss</span></span>" in html


def test_hidden_players_are_greyed_in_the_lanes():
    v = PL.lanes(V.from_file(plan_file([wk(14, (), 1, fixed=True)] + [wk(g, (), 2) for g in range(15, 20)],
                                       hidden=(12,), status="hold", file_status=T.HOLD_STATUS)))
    b = next(b for g in v["groups"] for lane in g["lanes"] if lane["player_id"] == 12 for b in lane["bars"])
    assert b["hidden"] and b["words"].endswith("hidden by FPL.")
    assert "class='sl-bar today hid'" in PLR.lanes(v)


def test_a_move_from_a_player_who_holds_no_place_is_named_not_drawn():
    sq = V.from_file(plan_file([wk(14, (), 1, fixed=True), wk(15, [(21, 22)], 2)] + [wk(g, (), 1) for g in (16, 17, 18, 19)]))
    v = PL.lanes(sq)
    assert v["lost"] == ["GW15: Upton → Vale"]
    assert "A move names a player who holds no place, so it is not drawn: GW15: Upton → Vale" in PL.lines(sq, v)


# ---------- 4. Squad lanes: the left column, the weeks, the free moves ----------

def test_the_left_column_projection_arrow_and_points():
    v = PL.lanes(V.from_file(scenarios()["moves_hit"]), played("moves_hit"))
    cell = {lane["player_id"]: lane["left"] for g in v["groups"] for lane in g["lanes"]}
    assert (cell[13]["proj_text"], cell[13]["arrow"], cell[13]["points"]) == ("5.2", PL.UP, 13)
    assert (cell[1]["proj_text"], cell[1]["arrow"], cell[1]["points"]) == ("3.1", PL.DOWN, 2)
    assert (cell[3]["arrow"], cell[3]["points"]) == ("", 4)  # 4 on a 4.0 projection: no arrow
    assert (cell[8]["proj_text"], cell[8]["arrow"], cell[8]["points"]) == ("4.4", "", None)  # not started
    assert cell[9]["proj_text"] == "–" and cell[15]["proj_text"] == "–"
    assert cell[2]["words"] == "GW13: projected 2.6, scored 7, beat it, on the bench"
    html = PLR.lanes(v)
    assert "GW13<br>proj · pts" in html
    assert ("<div class='sl-lp' role='img' aria-label='Moss&#x27;s place. GW13: projected 5.2, scored 13, beat it.'>"
            "<span class='p'>5.2</span><span class='a up'>▲</span><span class='sl-bx h'>13</span></div>") in html
    assert "<span class='sl-bx h b'>7</span>" in html and "<span class='a dn'>▼</span>" in html


def test_the_left_line_says_where_the_projection_comes_from():
    sq = V.from_file(scenarios()["moves_hit"])
    v = PL.lanes(sq, played("moves_hit"))
    assert PL.left_line(sq, v) == (
        "Left: what the model projected for each place in GW13, and what it scored (▲ beat it, ▼ fell short; dashed: "
        "on the bench). Only GW14 is fixed; the rest is redrawn at the model team's next save.")
    for source, failed, text in ((sources.REBUILT, False, "The GW13 projection is a rebuilt file"),
                                 (None, False, "No projection was saved before the GW13 deadline."),
                                 (sources.SAVED, True, "The GW13 projection did not load.")):
        p = V.played(13, PLAYED, set(STARTERS), True, source, failed)
        line = PL.left_line(sq, PL.lanes(sq, p))
        assert text in line and "has scored so far" in line
    none = PL.left_line(sq, PL.lanes(sq))
    assert none.startswith("No GW13 column: its results are not saved yet.")


def test_the_weeks_and_the_free_moves():
    v = PL.lanes(V.from_file(scenarios()["moves_hit"]))
    assert v["hint"] == "Swipe for GW17–19"
    html = PLR.lanes(v)
    assert "<span class='sl-h fx'>GW14 · fixed</span>" in html and html.count("<span class='sl-h'>") == 5
    assert ("<div class='sl-scroll' role='region' aria-label='Squad lanes, GW14 to GW19. Scroll sideways for later "
            "weeks.' tabindex='0'>") in html
    assert "class='sl-tint'" in html and "style='--n:6'" in html
    assert v["free"][3]["text"] == "1 of 1" and v["free"][3]["hit"] == 4
    assert "<span class='t'>1 of 1 <b class='sl-hit'>−4</b></span>" in html
    assert "aria-label='GW17: 1 of 1 free transfer used, hit −4.'" in html


def test_three_weeks_show_at_390_px_and_each_column_is_64_px_or_more():
    """390 px: the page's padding (16 px a side), the card 8 px wider each side with a 1 px edge and 10 px padding at
    the left, the left column and its gap; the weeks' box has 12 px padding at its right, inside its scroll."""
    pad = re.search(r"\.block-container \{[^}]*padding-left: 1rem; padding-right: 1rem;", S.PAGE_CSS)
    assert pad, "the page's side padding changed: work the width out again"
    assert S.SL_COLUMN == PL.COLUMN >= 64 and S.SL_LEFT == PL.LEFT
    card = 390 - 2 * 16 + 2 * 8 - 2 * 1
    view = card - 10 - PL.LEFT - 6
    assert view // PL.COLUMN == PL.SHOWN_AT_390 == 3, view
    assert ".sl-card {{ margin: 12px -8px 0 -8px;".replace("{{", "{") in S.PAGE_CSS
    assert f"width: max(100%, calc(var(--n) * {S.SL_COLUMN}px))" in S.PAGE_CSS
    assert "scroll-snap-type: x mandatory" in S.PAGE_CSS and ".sl-h {" in S.PAGE_CSS
    assert re.search(r"\.sl-h \{[^}]*scroll-snap-align: start", S.PAGE_CSS)
    assert re.search(r"\.sl-nm \{[^}]*position: sticky; left: 8px", S.PAGE_CSS)
    assert re.search(r"\.sl-bar \{[^}]*overflow: clip", S.PAGE_CSS)


def test_the_key_and_the_lines():
    sq = V.from_file(scenarios()["moves_hit"])
    v = PL.lanes(sq)
    html = PLR.under(PL.key(sq.team), PL.left_line(sq, v), PL.lines(sq, v), ["Chip line."], None)
    for words in ("comes in this week (fixed)", "planned move", "in the squad now", "goes out", "captain that week",
                  "free transfer used, saved", "GW16: Ives → Quinn, Nash → Reed.", "Chip line."):
        assert escape(words) in html, words
    assert PL.key(V.MINE)[2] == ("today", "in your squad now")
    assert "wl-r18" not in html


# ---------- 5. R18 and R4 ----------

def test_r18_both_lines_under_the_advanced_row_and_under_the_key():
    """Risk R18: Plan (your team) and Squad lanes (your team) both show the two lines."""
    mine, data, advice, plan = world()
    lines = WV.r18_lines(mine)
    assert lines[0] == WV.R18 and lines[1].startswith("Moves made since")
    row = PLR.advanced(ADV.row("plan", ADV.all_built()), lines)
    assert "Advanced metrics <span class='anames'>· squad lanes</span>" in row
    sq = V.from_plan(plan, mine, data)
    v = PL.lanes(sq)
    under = PLR.under(PL.key(sq.team), PL.left_line(sq, v), PL.lines(sq, v), [], lines)
    for html in (row, under):
        for x in lines:
            assert escape(x) in html


def test_r4_label_is_not_on_plan():
    """The step file: R4's in-sample label is not on Plan (Plan shows no back-test)."""
    from app import record_lean as RL
    sq = V.from_file(scenarios()["moves_hit"])
    h = PL.hero(sq)
    html = PLR.hero(h) + PLR.rows(PL.rows(sq), h["fixed"]) + PLR.top(PL.tiles(sq), h, [])
    assert "in-sample" not in html.lower() and "back-test" not in html.lower()
    assert RL.R4_UNDER_ROW not in html and RL.R4_BACKTEST_TOP not in html


# ---------- 6. your team: Week's plan ----------

def test_your_team_reads_weeks_plan():
    """The made-up world's squad: the rows and the bars are step 6b's plan, week by week."""
    mine, data, advice, plan = world()
    sq = V.from_plan(plan, mine, data)
    r = PL.rows(sq)["rows"]
    assert [x["gameweek"] for x in r] == [w.gameweek for w in plan.weeks][:V.WEEKS]
    assert [len(x["moves"]) for x in r] == [len(w.moves) for w in plan.weeks][:V.WEEKS]
    assert [x["free"] for x in r] == [w.free for w in plan.weeks][:V.WEEKS]
    assert [x["hit"] for x in r] == [int(w.hit) for w in plan.weeks][:V.WEEKS]
    h = PL.hero(sq)
    assert h["gain"] == pytest.approx(plan.followed.gain) and h["n"] == plan.followed.better_in
    v = PL.lanes(sq)
    arrivals = sum(b["out_id"] is not None for g in v["groups"] for lane in g["lanes"] for b in lane["bars"])
    assert arrivals == sum(len(w.moves) for w in plan.weeks[:V.WEEKS])
    assert sorted(lane["player_id"] for g in v["groups"] for lane in g["lanes"]) == sorted(mine.squad["player_id"])
    assert PL.left_line(sq, v).endswith("the rest is redrawn after every update.")


def test_the_squad_lanes_screen_leads_by_team():
    assert PL.frame_line(V.MINE).startswith("Each bar is one player's time in your squad.")
    assert PL.frame_line(V.MODEL).startswith("Each bar is one player's time in the model team's squad.")


def test_the_runs_fold_out_and_the_count_only():
    h = PL.hero(V.from_file(scenarios()["moves_hit"]))
    html = PLR.runs_fold(h)
    assert html.startswith("<details class='fold sl-runs'><summary>The whole plan&#x27;s 10 runs</summary>")
    assert html.count("<i class='up'") == 7 and html.count("<i class='dn'") == 3
    c = PLR.runs_fold(PL.hero(V.from_file(scenarios()["hold"])))
    assert c.count("class='d on'") == 5 and "Saved before step 11a" in c
    assert PLR.runs_fold({**h, "runs": None, "count_only": False}) == ""


# ---------- 7. the page: Plan and Advanced · Squad lanes ----------

def open_lanes(at: AppTest | None = None) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30) if at is None else at  # an AppTest before its first run is falsy
    at.query_params["section"] = "advanced"
    at.query_params["screen"] = "squad-lanes"
    return run(at)


def page_html(at: AppTest) -> str:
    return "\n".join(str(e.proto.body) for e in at.get("html"))


def test_the_advanced_index_has_the_plan_card_and_all_ten_screens_are_built(page):
    assert all(s.built for s in ADV.SCREENS) and len(ADV.SCREENS) == 11  # step 4.3 added one
    at = AppTest.from_file(APP, default_timeout=30)
    at.query_params["section"] = "advanced"
    html = nav_html(run(at), "advanced")
    assert "<p class='albl'>PLAN</p>" in html and "href='?section=advanced&screen=squad-lanes'" in html
    assert ADV.EMPTY not in html


def test_squad_lanes_with_the_model_teams_file(page):
    """No team ID: the screen opens on Model team. The frame, the tiles, the runs' fold-out, the lanes and the key;
    the switch keeps its choice between Plan and Squad lanes."""
    weeks = [wk(14, [(13, 16)], 1, captain=16, fixed=True), wk(15, (), 1, captain=16),
             wk(16, [(9, 17)], 2, captain=16, chip=C.BENCH_BOOST)] + [wk(g, (), 1, captain=16) for g in (17, 18, 19)]
    write(sources.DATA_DIR, plan_file(weeks, now=[(13, 16)], runs=RUNS, better_in=7, gain=3.4, captain=16))
    at = open_lanes()
    assert at.button_group(key=S.PLAN_KEY).value == V.MODEL and not at.error
    html = page_html(at)
    for text in ("ADVANCED · PLAN", ">Squad lanes<", escape(PL.frame_line(V.MODEL)), "<b class='good'>+3.4</b>",
                 "<b class=''>7/10</b>", "The whole plan&#x27;s 10 runs", "<span class='sl-h fx'>GW14 · fixed</span>",
                 "Swipe for GW17–19", "Pike <span class='for'>for Moss</span>", "<span class='sl-chip'>BB</span>",
                 "comes in this week (fixed)", "in the squad now", "Plan for GW14"):
        assert text in html, text
    assert "<div class='wl-r18'>" not in html  # R18: your team only
    at.button_group(key=S.PLAN_KEY).set_value(V.MINE)
    at = run(at)
    assert "Your team is not set up" in page_html(at) and escape(PL.frame_line(V.MINE)) in page_html(at)
    at.query_params["section"] = "plan"  # the tab bar's link to Plan: the switch stays on Your team
    del at.query_params["screen"]
    at = run(at)
    assert at.button_group(key=S.PLAN_KEY).value == V.MINE


def test_squad_lanes_with_the_fake_team_shows_r18(week_page):
    """The fake team ID (FPL has no such team) and the made-up world: your plan's lanes, GW12's points and its
    projection column, R18's two lines under the key; never the ID."""
    at = with_secret()
    at.query_params["section"] = "advanced"
    at.query_params["screen"] = "squad-lanes"
    at = run(run(at))
    assert at.button_group(key=S.PLAN_KEY).value == V.MINE
    html = page_html(at)
    for text in (escape(PL.frame_line(V.MINE)), "<span class='sl-h fx'>GW13 · fixed</span>", "GW12<br>proj · pts",
                 "in your squad now", "Settings not yet tested.", "Moves made since the GW12 deadline are not counted.",
                 "the rest is redrawn after every update."):
        assert text in html, text
    assert html.count("class='sl-lane'") == 15 and fake_id_absent(html) and fake_id_absent(texts(at))


def test_plan_shows_no_r4_label(week_page):
    """R4 is not on Plan: no back-test words on your team's Plan."""
    at = with_secret()
    at.query_params["section"] = "plan"
    w = texts(run(run(at)))
    assert "THE NEXT 6 WEEKS" in w and "in-sample" not in w and "flattering" not in w


def test_a_model_team_without_a_file_on_squad_lanes(page):
    html = page_html(open_lanes())
    assert escape(PL.frame_line(V.MODEL)) in html and "The model team has no saved decision yet." in html
    assert "class='sl-card'" not in html
