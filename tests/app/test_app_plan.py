"""Step 11f: Plan (app/plan_view.py, app/plan_render.py, the page). The step file is docs/steps/step-11f-plan.md.

Hand-made squads only: made-up names, the optimizer tests' made-up world (tests/app/fake_pitch.py) and the fake team ID
(tests/team/fake_fpl.py; FPL has no such team). No real team ID and no real manager's data.
The rows under the lanes must equal the plan's own numbers, so most tests build a plan by hand and read it back.
"""

import re
from html import escape
from pathlib import Path

import pandas as pd
import pytest

from app import model_team_view as MV
from app import plan_render as PR
from app import plan_view as V
from app import sources
from app import style as S
from src.fpl import live as L
from src.fpl.optimizer import chips as C
from src.fpl.optimizer import team as T
from test_app_advice import with_secret, world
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


def row_of(v, pid):
    return next(r for g in v["groups"] for r in g["rows"] if r["player_id"] == pid)


def kinds(row):
    return [(c["kind"], c["player_id"]) for c in row["cells"]]


def under(v):
    return {u["label"]: u["values"] for u in v["under"]}


# ---------- the lanes: one row per squad place ----------

def test_a_move_this_week_and_later_moves_with_a_hit():
    """This week: Moss → Pike (arrives, then stays). GW16: two moves with two free transfers. GW17: two moves with one
    free transfer, a −4 hit. Every other place keeps today's player. The rows under the lanes are the plan's own
    numbers. The plan follows FPL's rules (review of #74, 4 Dec 2026): the free transfers add up, the hit is the move
    beyond them, and each captain is in the squad that week (Moss is sold this week, so he is never captain)."""
    weeks = [wk(14, [(13, 16)], 1, captain=16, fixed=True), wk(15, (), 1, captain=16),
             wk(16, [(9, 17), (14, 18)], 2, 0, captain=8), wk(17, [(12, 20), (11, 21)], 1, 4, captain=16),
             wk(18, (), 1, captain=16), wk(19, (), 2, captain=16)]
    d = plan_file(weeks, now=[(13, 16)], hits=4, captain=16)
    sq = V.from_file(d)
    assert [p["player_id"] for p in sq.places] == STARTERS + BENCH  # today's players: before this week's moves
    v = V.lanes(sq)
    assert [g["position"] for g in v["groups"]] == ["GK", "DEF", "MID", "FWD"]
    assert [len(g["rows"]) for g in v["groups"]] == [2, 5, 5, 3]
    assert [r["player_id"] for r in v["groups"][2]["rows"]] == [8, 9, 10, 11, 12]  # the 11 first, then the bench
    assert kinds(row_of(v, 13)) == [(V.ARRIVE, 16)] + [(V.AFTER, 16)] * 5
    assert kinds(row_of(v, 9)) == [(V.STAY, 9)] * 2 + [(V.ARRIVE, 17)] + [(V.AFTER, 17)] * 3
    assert kinds(row_of(v, 12)) == [(V.STAY, 12)] * 3 + [(V.ARRIVE, 20)] + [(V.AFTER, 20)] * 2
    assert kinds(row_of(v, 11)) == [(V.STAY, 11)] * 3 + [(V.ARRIVE, 21)] + [(V.AFTER, 21)] * 2
    assert kinds(row_of(v, 1)) == [(V.STAY, 1)] * 6
    assert [c["fixed"] for c in v["columns"]] == [True] + [False] * 5
    u = under(v)
    assert u["Moves"] == [len(w["moves"]) for w in weeks] == [1, 0, 2, 2, 0, 0]
    assert u["Free"] == [w["free_transfers"] for w in weeks] == [1, 1, 2, 1, 1, 2]
    assert u["Hit"] == [w["hit"] for w in weeks] == [0, 0, 0, 4, 0, 0]
    assert u["Captain"] == ["PIK", "PIK", "HAR", "PIK", "PIK", "PIK"]  # this week: the file's own captain
    # FPL's rules on the example itself: one new free transfer a week (5 at most), a hit for each move beyond the
    # free ones, and no free transfer left after a hit; each captain holds a place that week.
    for a, b in zip(weeks, weeks[1:]):
        left = max(a["free_transfers"] - len(a["moves"]), 0)
        assert a["hit"] == 4 * max(len(a["moves"]) - a["free_transfers"], 0)
        assert b["free_transfers"] == min(left + 1, 5)
    held = V.holders([p["player_id"] for p in sq.places], sq.weeks)[0]
    assert all(w.captain in squad for w, squad in zip(sq.weeks, held))
    assert "Chip" not in u
    assert v["sentence"] == "Hits: −4 in GW17. Each move beyond the free transfers costs 4 points."
    assert V.moves_lines(sq) == ["GW14: Moss → Pike.", "GW16: Ives → Quinn, Nash → Reed.",
                                 "GW17: Lowe → Tate, Kerr → Upton."]
    html = PR.lanes(v, V.moves_lines(sq))
    assert html.count("class='lc arrive'") == 5 and "<span class='hit'>−4</span>" in html
    assert "aria-label='GW14: Pike, arrives'" in html and "aria-label='GW15: Pike, stays after arriving'" in html
    assert "GW14<span>fixed</span>" in html and html.count("<span class='sr'>, can change</span>") == 5
    assert "Squad lanes · GW14–19" in html


def test_no_hits_sentence_only_when_no_week_has_a_hit():
    weeks = [wk(14, [(13, 16)], 1, fixed=True), wk(15, (), 1), wk(16, [(9, 17)], 2)] + [wk(g, (), 2) for g in (17, 18, 19)]
    v = V.lanes(V.from_file(plan_file(weeks, now=[(13, 16)])))
    assert v["sentence"] == "No hits: every move fits inside the free transfers."
    assert "Hit" not in under(v)
    hold = V.lanes(V.from_file(plan_file([wk(14, (), 1, fixed=True)] + [wk(g, (), 2) for g in range(15, 20)],
                                         status="hold", file_status=T.HOLD_STATUS, gain=0.0, better_in=0)))
    assert hold["sentence"] == "No moves: the plan holds every week."


def test_a_free_hit_squad_returns_the_week_after():
    """Step 6b.1: a Free Hit this week holds its squad for GW14 only; GW15 starts from today's squad again (chips.apply),
    and the plan's later move is made from it."""
    fh = [(13, 16), (9, 17), (3, 19)]
    weeks = [wk(14, fh, 1, chip=C.FREE_HIT, captain=16, fixed=True), wk(15, (), 1), wk(16, [(14, 18)], 2)] + \
        [wk(g, (), 1) for g in (17, 18, 19)]
    d = plan_file(weeks, now=fh, chip=C.FREE_HIT, captain=16)
    sq = V.from_file(d)
    assert sq.free_hit_now and [p["player_id"] for p in sq.places] == STARTERS + BENCH
    v = V.lanes(sq)
    assert kinds(row_of(v, 13)) == [(V.ARRIVE, 16)] + [(V.STAY, 13)] * 5  # the squad returns
    assert kinds(row_of(v, 3)) == [(V.ARRIVE, 19)] + [(V.STAY, 3)] * 5
    assert kinds(row_of(v, 14)) == [(V.STAY, 14)] * 2 + [(V.ARRIVE, 18)] + [(V.AFTER, 18)] * 3
    u = under(v)
    assert u["Chip"] == ["FH", "", "", "", "", ""] and u["Moves"] == [3, 0, 1, 0, 0, 0]
    assert v["sentence"] == "No hits: the Free Hit's moves are free, and every other move fits inside the free transfers."
    assert V.moves_lines(sq)[0] == "GW14: Free Hit, 3 moves, no hit."
    s = V.summary(sq)
    assert any(x.startswith("GW14 plays the Free Hit: the chip line under the lanes gives its own gain.") and
               x.endswith("from the squad that returns.") for x in s["lines"])
    html = PR.lanes(v)
    assert "<span class='chip' aria-hidden='true'>FH</span><span class='sr'>Free Hit</span>" in html


def test_a_wildcard_squad_stays():
    wc = [(13, 16), (9, 17), (3, 19), (12, 20)]
    weeks = [wk(14, wc, 1, chip=C.WILDCARD, fixed=True)] + [wk(g, (), 2) for g in range(15, 20)]
    sq = V.from_file(plan_file(weeks, now=wc, chip=C.WILDCARD))
    assert not sq.free_hit_now
    v = V.lanes(sq)
    for o, i in wc:
        assert kinds(row_of(v, o)) == [(V.ARRIVE, i)] + [(V.AFTER, i)] * 5
    assert v["sentence"] == "No hits: the Wildcard's moves are free."
    assert under(v)["Chip"][0] == "WC"


def test_a_chip_planned_later_shows_in_the_chip_row_only():
    """A Bench Boost planned for GW16 and a Free Hit for GW18: the plan holds no squad for them, so no lane changes."""
    weeks = [wk(14, (), 1, fixed=True), wk(15, (), 2), wk(16, (), 3, chip=C.BENCH_BOOST), wk(17, (), 4),
             wk(18, (), 5, chip=C.FREE_HIT), wk(19, (), 5)]
    v = V.lanes(V.from_file(plan_file(weeks, status="save", file_status=T.HOLD_STATUS)))
    u = under(v)
    assert u["Chip"] == ["", "", "BB", "", "FH", ""]
    assert all(c["kind"] == V.STAY for g in v["groups"] for r in g["rows"] for c in r["cells"])
    chip_row = next(x for x in v["under"] if x["label"] == "Chip")
    assert chip_row["words"] == ["", "", "Bench Boost", "", "Free Hit", ""]


def test_e31_five_free_transfers_and_e34_bought_then_sold():
    """E31: the Free row shows FPL's 5 at most (the plan's own numbers). E34: Pike arrives in GW15 and leaves in GW17;
    the place then holds Reed."""
    weeks = [wk(14, (), 5, fixed=True), wk(15, [(13, 16)], 5), wk(16, (), 5), wk(17, [(16, 18)], 5), wk(18, (), 5),
             wk(19, (), 5)]
    v = V.lanes(V.from_file(plan_file(weeks, status="save", file_status=T.HOLD_STATUS)))
    assert under(v)["Free"] == [5] * 6
    assert kinds(row_of(v, 13)) == [(V.STAY, 13), (V.ARRIVE, 16), (V.AFTER, 16), (V.ARRIVE, 18), (V.AFTER, 18),
                                    (V.AFTER, 18)]


def test_a_move_from_a_player_who_holds_no_place_is_named_not_drawn():
    weeks = [wk(14, (), 1, fixed=True), wk(15, [(21, 22)], 2)] + [wk(g, (), 1) for g in (16, 17, 18, 19)]
    v = V.lanes(V.from_file(plan_file(weeks)))
    assert v["lost"] == ["GW15: Upton → Vale"]
    assert "A move names a player who holds no place, so it is not drawn: GW15: Upton → Vale" in PR.lanes(v)


def test_the_codes_are_unique_and_follow_the_rule():
    names = {1: "Gabriel", 2: "Gabriel", 3: "B.Fernandes", 4: "Fernández", 5: "Ødegaard", 6: "O'Nien",
             7: "Gab", 8: "G", **{k: "Gabriel" for k in range(9, 30)}}
    code = V.codes(list(names), names)
    assert code[1] == "GAB" and code[2] == "GAL" and code[3] == "FER" and code[4] == "FEZ"
    assert code[5] == "ODE" and code[6] == "ONI" and code[8] == "G"
    assert len(set(code.values())) == len(code)  # unique on one screen, however many share a name


def test_hidden_players_are_greyed():
    weeks = [wk(14, (), 1, fixed=True)] + [wk(g, (), 2) for g in range(15, 20)]
    v = V.lanes(V.from_file(plan_file(weeks, hidden=(12,), status="hold", file_status=T.HOLD_STATUS)))
    r = row_of(v, 12)
    assert r["hidden"] and all(c["hidden"] for c in r["cells"])
    html = PR.lanes(v)
    assert "class='lnm hid'" in html and "class='lc stay hid'" in html and "Lowe, today&#x27;s player, hidden by FPL" in html


def test_the_played_column():
    """The played gameweek: his points, outlined; a lime edge at 6+; dashed when he did not count (the bench); "–"
    for a match not started and for no match."""
    weeks = [wk(14, [(13, 16)], 1, fixed=True)] + [wk(g, (), 1) for g in range(15, 20)]
    sq = V.from_file(plan_file(weeks, now=[(13, 16)]))
    players = {1: {"points": 2, "state": L.FINISHED}, 13: {"points": 13, "state": L.FINISHED},
               2: {"points": 7, "state": L.FINISHED}, 8: {"points": 0, "state": L.NOT_STARTED},
               9: {"points": 0, "state": L.NO_MATCH}}
    p = V.played(13, players, set(STARTERS), False)
    v = V.lanes(sq, p)
    assert v["played"] == {"gameweek": 13, "live": False} and v["key"] == V.KEY
    assert row_of(v, 13)["played"] == {"points": 13, "haul": True, "bench": False}  # Moss scored before he left
    assert row_of(v, 2)["played"] == {"points": 7, "haul": True, "bench": True}
    assert row_of(v, 8)["played"]["points"] is None and row_of(v, 9)["played"]["points"] is None
    assert row_of(v, 15)["played"] == {"points": None, "haul": False, "bench": True}  # no row in the results
    html = PR.lanes(v)
    assert "class='lc pl h' role='cell' aria-label='GW13: 13 points'" in html
    assert "class='lc pl h b' role='cell' aria-label='GW13: 7 points, not in the 11'" in html
    assert "GW13<span>scored</span>" in html
    live = PR.lanes(V.lanes(sq, V.played(13, players, set(STARTERS), True)))
    assert "GW13<span>so far</span>" in live
    none = V.lanes(sq)
    assert none["played"] is None and none["key"] == V.KEY_NO_PLAYED and "class='lc pl" not in PR.lanes(none)


# ---------- the summary: the whole plan's gain and its 10 runs (decision 10) ----------

RUNS = (-1.2, -0.4, 0.0, 0.9, 1.8, 2.5, 3.0, 4.1, 5.6, 9.3)


def test_the_summary_with_the_runs_of_step_11a():
    weeks = [wk(14, [(13, 16)], 1, fixed=True)] + [wk(g, (), 1) for g in range(15, 20)]
    sq = V.from_file(plan_file(weeks, now=[(13, 16)], runs=RUNS, better_in=7, gain=3.4))
    s = V.summary(sq)
    assert s["title"] == "The next 6 gameweeks" and s["gain"] == 3.4 and not s["count_only"]
    assert s["runs"]["n"] == 7 == sum(x > 0 for x in RUNS)  # the lime bars are the margin's own count
    assert s["fixed"] == f"Only GW14 is fixed. {V.FIXED_MODEL}"
    html = PR.summary(s, top="Plan for GW14")
    assert "<b class='good'>+3.4</b><span>points over holding every week</span>" in html
    assert "ahead in 7 of 10 runs" in html
    assert html.count("<i class='up'") == 7 and html.count("<i class='dn'") == 3
    assert "role='img' aria-label='7 of 10 runs come out ahead. Average +3.4 points." in html  # Week's rule: the gain


def test_a_file_without_runs_shows_the_count_only():
    weeks = [wk(14, [(13, 16)], 1, fixed=True)] + [wk(g, (), 1) for g in range(15, 20)]
    s = V.summary(V.from_file(plan_file(weeks, now=[(13, 16)], better_in=8)))
    assert s["runs"] is None and s["count_only"]
    html = PR.summary(s)
    assert html.count("class='d on'") == 8 and html.count("class='d'") == 2
    assert "Saved before step 11a: the count only, no values for the runs." in html
    assert "class='rstrip'" not in html


def test_a_hold_says_the_margin_and_marks_the_later_moves():
    weeks = [wk(14, (), 1, fixed=True), wk(15, [(13, 16)], 2)] + [wk(g, (), 1) for g in (16, 17, 18, 19)]
    s = V.summary(V.from_file(plan_file(weeks, status="hold", file_status=T.HOLD_STATUS, gain=0.6, better_in=5)))
    assert s["lines"] == ["No plan passes the margin (better in 7 of 10 and 1.0 points or more; with a hit 8 of 10 "
                          "and 2.0 points), so this week holds. The later moves are the best plan so far, below the "
                          "margin: they can change."]
    assert "+0.6" in PR.summary(s)


def test_a_missed_deadline_is_said():
    """F37 and E29: a deadline after the newest file passed with no file: the team kept its squad."""
    deadlines = {14: "2026-12-13T11:00:00Z", 15: "2026-12-20T11:00:00Z", 16: "2026-12-27T11:00:00Z"}
    now = pd.Timestamp("2026-12-21T12:00Z")
    assert V.missed_line(14, deadlines, now) == (
        "No decision was saved for GW15: the team kept its squad, 11 and captain there, and gains a free transfer for "
        "each (a missed deadline). The lanes are the GW14 plan.")
    assert V.missed_line(14, deadlines, pd.Timestamp("2026-12-14T12:00Z")) == ""
    assert V.missed_line(14, None, now) == ""


# ---------- your team: Week's plan ----------

def test_your_team_reads_weeks_plan():
    """The made-up world's squad: the lanes and the rows under them are step 6b's plan, week by week."""
    mine, data, advice, plan = world()
    sq = V.from_plan(plan, mine, data)
    assert sorted(p["player_id"] for p in sq.places) == sorted(mine.squad["player_id"])
    v = V.lanes(sq)
    assert [len(g["rows"]) for g in v["groups"]] == [2, 5, 5, 3]
    u = under(v)
    assert [c["gameweek"] for c in v["columns"]] == [w.gameweek for w in plan.weeks][:V.WEEKS]
    assert u["Moves"] == [len(w.moves) for w in plan.weeks][:V.WEEKS]
    assert u["Free"] == [w.free for w in plan.weeks][:V.WEEKS]
    assert u.get("Hit", [0] * len(u["Moves"])) == [int(w.hit) for w in plan.weeks][:V.WEEKS]
    code = V.codes([p["player_id"] for p in sq.places] + [i for w in plan.weeks for _, i in w.moves], sq.names)
    assert u["Captain"] == [code[w.lineup.captain] for w in plan.weeks][:V.WEEKS]
    arrivals = sum(c["kind"] == V.ARRIVE for g in v["groups"] for r in g["rows"] for c in r["cells"])
    assert arrivals == sum(len(w.moves) for w in plan.weeks[:V.WEEKS])
    s = V.summary(sq)
    assert s["gain"] == pytest.approx(plan.followed.gain) and s["better_in"] == plan.followed.better_in
    if plan.followed.runs is not None:
        assert s["runs"]["n"] == plan.followed.better_in
    assert s["fixed"].endswith(V.FIXED_MINE)


# ---------- the width at 390 px and the pitch gone ----------

def test_each_column_is_37_px_or_more_at_390_px():
    """390 px: the page's side padding (1rem = 16 px each side), the lanes card's (10 px and a 1 px edge each side).
    The name column and 7 columns (the played one and 6 gameweeks) at their minimums, with the gaps, must fit."""
    pad = re.search(r"\.block-container \{[^}]*padding-left: 1rem; padding-right: 1rem;", S.PAGE_CSS)
    assert pad, "the page's side padding changed: work the width out again"
    inner = 390 - 2 * 16 - 2 * (S.LANE_PAD + 1)
    assert S.LANE_COLUMNS == V.WEEKS + 1
    need = S.LANE_NAME + S.LANE_COLUMNS * S.LANE_MIN + S.LANE_COLUMNS * S.LANE_GAP
    assert S.LANE_MIN >= 37 and need <= inner, (need, inner)
    assert (f"grid-template-columns: minmax({S.LANE_NAME}px, 1.6fr) repeat(var(--n), minmax({S.LANE_MIN}px, 1fr))"
            in S.PAGE_CSS)
    assert f".card.lanes-card {{ padding-left: {S.LANE_PAD}px; padding-right: {S.LANE_PAD}px; }}" in S.PAGE_CSS
    weeks = [wk(g, (), 1, fixed=g == 14) for g in range(14, 24)]  # a plan longer than 6 weeks shows its first 6
    v = V.lanes(V.from_file(plan_file(weeks)))
    assert len(v["columns"]) == V.WEEKS and v["cut"] == 4 and v["last"] == 23
    assert "The plan runs to GW23; the lanes show its first 6 gameweeks." in PR.lanes(v)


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
    """The fake team ID (FPL has no such team) and the made-up world: your plan, its lanes, GW12's points, R18's lines."""
    at = with_secret()
    at.query_params["section"] = "plan"
    at = run(run(at))
    assert at.button_group(key=S.PLAN_KEY).value == V.MINE
    html = model_tab(at)
    for text in ("The next 6 gameweeks", "points over holding every week", "Squad lanes · GW13–18", "GW12<span>scored</span>",
                 "GW13<span>fixed</span>", "Settings not yet tested.", "Moves made since the GW12 deadline are not counted.",
                 f"Only GW13 is fixed. {V.FIXED_MINE}"):
        assert text in html, text
    assert fake_id_absent(html)
    at.button_group(key=S.PLAN_KEY).set_value(V.MODEL)
    html = model_tab(run(at))
    assert MV.NO_FILE in html and "Squad lanes" not in html


def fake_id_absent(html: str) -> bool:
    from test_app_advice import fake_pitch
    return str(fake_pitch.fake_fpl.TEAM_ID) not in html


def test_the_model_team_view_has_no_points_card(page):
    """Step 11.1c: the card "Model team: points" moved to Record's row "Model team"."""
    weeks = [wk(14, [(13, 16)], 1, fixed=True)] + [wk(g, (), 1) for g in range(15, 20)]
    d = plan_file(weeks, now=[(13, 16)], runs=RUNS, better_in=7, gain=3.4)
    write(sources.DATA_DIR, d)
    html = model_tab(run(at_section("plan")))
    for text in ("Plan for GW14", "+3.4", "ahead in 7 of 10 runs", "Squad lanes · GW14–19", "Move: Moss → Pike",
                 escape(MV.RULES)):
        assert text in html, text
    assert html.index("Squad lanes") < html.index("Move: Moss → Pike") and "Model team: points" not in html
    assert "No GW13 column" in html  # the made-up world has no GW13 results


def test_plan_is_in_the_page_texts(page):
    """The page's own words: the switch and the cards, no Streamlit error."""
    at = run(at_section("plan"))
    assert not at.error and "Model team" in texts(at)
