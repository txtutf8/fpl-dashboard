"""Step 6b.1: the chips (src/fpl/optimizer/chips.py). Hand-made worlds only (fake_optimizer.py, fake_team.py): no real
team ID and no real manager's data.

Most tests use the hand-made squad of fake_optimizer.py (15 players, 3 at each of clubs 1 to 5; each sells for 50,
the bank holds 5) with draws written by hand (every draw equals the expected points unless a test says so).
Best 11 by hand: 4-4-2, captain 13 (8 points), vice 8 (6); bench 2, 12, 15, 7 (3 + 2 + 2 + 1 = 8 points).
Players from other clubs, by test:
- BLANK_EXTRA (clubs 6 to 9): eight players who play when clubs 1 to 3 have no match (a blank gameweek).
- WC_EXTRA (clubs 6 to 10): a full squad of 15 at 50 each (750, within the 755 the squad is worth with the bank).
"""

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

import fake_optimizer as fake
import fake_team as F
from app import chips_view as CV
from src.fpl.model.points import engine
from src.fpl.optimizer import chips as C
from src.fpl.optimizer import moves as M
from src.fpl.optimizer import plan as PL

SETTINGS = replace(F.SETTINGS, draws=10)
TC, BB, FH, WC = C.TRIPLE_CAPTAIN, C.BENCH_BOOST, C.FREE_HIT, C.WILDCARD

BLANK_EXTRA = {41: ("GK", 6, 45), 42: ("DEF", 6, 50), 43: ("DEF", 7, 50), 44: ("DEF", 7, 50), 45: ("MID", 8, 50),
               46: ("MID", 8, 50), 47: ("FWD", 9, 50), 48: ("FWD", 9, 50)}
WC_EXTRA = {51: ("GK", 6, 50), 52: ("GK", 7, 50), 53: ("DEF", 6, 50), 54: ("DEF", 7, 50), 55: ("DEF", 8, 50),
            56: ("DEF", 9, 50), 57: ("DEF", 10, 50), 58: ("MID", 6, 50), 59: ("MID", 7, 50), 60: ("MID", 8, 50),
            61: ("MID", 9, 50), 62: ("MID", 10, 50), 63: ("FWD", 8, 50), 64: ("FWD", 9, 50), 65: ("FWD", 10, 50)}


def left(*chips, free_hit_last=None) -> C.Left:
    """Chips left: (name, start, stop) or (name, start, stop, set)."""
    return C.Left(tuple(C.Chip(*c) for c in chips), free_hit_last)


def squad_spec(gameweeks: int, **items) -> dict:
    """The hand-made squad's draws. items: p<ID>=[one item per week] (None: no match)."""
    out = fake.squad_spec(gameweeks)
    for key, per_week in items.items():
        out[int(key[1:])] = list(per_week)
    return out


def chooser(spec: dict, gameweeks: tuple, chips: C.Left, extra: dict | None = None, free=1, bank=5, settings=None,
            far=None, first=False):
    """(the Chooser, step 6b's plan without chips) on a hand-made board."""
    extra = extra or {}
    settings = settings or replace(SETTINGS, horizon=len(gameweeks))
    board = PL.Board.of_points(fake.hand_points(spec, gameweeks))
    info = {p: M.Player(fake.POSITION[p], fake.CLUB[p], 50) for p in fake.SQUAD}
    info.update({p: M.Player(pos, club, price) for p, (pos, club, price) in extra.items()})
    pos = {p: x.position for p, x in info.items()}
    sell = {p: 50 for p in fake.SQUAD}
    plan = PL.search(board, list(fake.SQUAD), pos, sell, bank, None if first else free, info, set(extra), settings,
                     PL.margin(settings), None, None, first)
    ch = C.Chooser(board, plan, list(fake.SQUAD), pos, info, set(extra), sell, bank, None if first else free, chips,
                   settings, far, first, set(extra), None)
    return ch, plan


def planned(out: C.Chips) -> dict:
    """(chip name, set) -> (kind, gameweek)."""
    return {(p.chip.name, p.chip.set): (p.kind, p.gameweek) for p in out.planned}


def blank_spec(gameweeks: int, blank: tuple, extra_now: float = 1, extra_blank: float = 6) -> dict:
    """Clubs 1 to 3 have no match in the weeks of `blank` (week indices). BLANK_EXTRA's players score extra_now, and
    extra_blank in those weeks."""
    out = fake.squad_spec(gameweeks)
    for p in fake.SQUAD:
        if fake.CLUB[p] in (1, 2, 3):
            out[p] = [None if w in blank else out[p][w] for w in range(gameweeks)]
    for p in BLANK_EXTRA:
        out[p] = [(extra_blank, extra_blank) if w in blank else (extra_now, extra_now) for w in range(gameweeks)]
    return out


# ---------- FPL's chip windows and the chips left ----------

def test_the_windows_come_from_fpls_chips_list():
    """Not written in the code: a made-up 2027/28 list with three sets (to GW12, GW25 and GW38) gives three sets."""
    chips = C.windows(F.chip_windows())
    assert [(c.name, c.start, c.stop, c.set) for c in chips] == [
        (WC, 2, 19, 1), (FH, 2, 19, 1), (BB, 1, 19, 1), (TC, 1, 19, 1),
        (WC, 20, 38, 2), (FH, 20, 38, 2), (BB, 20, 38, 2), (TC, 20, 38, 2)]
    other = C.windows(F.chip_windows([(TC, 1, 12), (BB, 13, 25), (TC, 26, 38), (WC, 2, 25)]))
    assert [(c.name, c.stop, c.set) for c in other] == [(TC, 12, 1), (WC, 25, 2), (BB, 25, 2), (TC, 38, 3)]
    assert C.windows(F.chip_windows([])) == [] and C.windows(None) == []


def test_no_chip_after_its_stop_event():
    """At GW20 the first set has ended: its chips are not left, and a chip not played says "ended"."""
    chips = C.windows(F.chip_windows())
    now = C.left_of(chips, [(TC, 5)], 20)
    assert {(c.name, c.set) for c in now.chips} == {(WC, 2), (FH, 2), (BB, 2), (TC, 2)}
    rows = {(r["name"], r["set"]): (r["status"], r["used_in"]) for r in C.status(chips, [(TC, 5), (BB, 25)], 26)}
    assert rows[(TC, 1)] == ("used", 5) and rows[(BB, 1)] == ("ended", None) and rows[(BB, 2)] == ("used", 25)
    assert rows[(TC, 2)] == ("left", None)
    # The chooser never gives a chip a week after its stop: Triple Captain ends at GW13; GW14 (a double for the
    # captain) is out of its window, so it plays now (its last deadline) or never.
    ch, _ = chooser(squad_spec(2, p13=[(8, 8), (16, 16)]), (13, 14), left((TC, 1, 13)))
    out = ch.run()
    assert (TC, 14) not in out.values and out.plays and out.chip.name == TC


def test_one_chip_per_week():
    """GW14 is a double for every player (the captain 13: 14 points). Triple Captain and Bench Boost both value GW14
    most, but one chip per week: Bench Boost takes GW14 (16 against 8), Triple Captain GW13 (8 against 14)."""
    spec = {p: [(x, x), (2 * x, 2 * x)] for p, x in fake.SQUAD_XPTS.items()}
    spec[13] = [(8, 8), (14, 14)]
    ch, _ = chooser(spec, (13, 14), left((TC, 1, 19), (BB, 1, 19)))
    out = ch.run()
    assert out.values[(TC, 13)] == 8 and out.values[(TC, 14)] == 14
    assert out.values[(BB, 13)] == 8 and out.values[(BB, 14)] == 16
    assert out.plays and out.chip.name == TC  # 8 + 16 against waiting (Bench Boost GW14 alone): +8
    assert planned(out) == {(TC, 1): (C.NOW, 13), (BB, 1): (C.PLANNED, 14)}
    weeks = [g for g in out.chosen.weeks if g is not None]
    assert len(weeks) == len(set(weeks))


def test_no_free_hit_in_two_weeks_in_a_row_also_gw19_and_gw20():
    """GW19 and GW20 are both blank for clubs 1 to 3. The first set's Free Hit must play at GW19 (its last
    deadline); the second set's Free Hit cannot play at GW20, the week after."""
    spec = blank_spec(2, blank=(0, 1))
    ch, _ = chooser(spec, (19, 20), left((FH, 2, 19, 1), (FH, 20, 38, 2)), extra=BLANK_EXTRA)
    out = ch.run()
    assert out.values[(FH, 19)] > 0 and out.values[(FH, 20)] > 0
    assert out.plays and out.chip.name == FH and out.chip.set == 1 and out.returns_to == 20
    assert out.chosen.weeks[0] == 19 and out.chosen.weeks[1] != 20
    assert planned(out)[(FH, 2)][0] == C.HOLD
    # At GW20, after a Free Hit in GW19: no Free Hit this week, and none is valued.
    ch20, _ = chooser(spec, (20, 21), left((FH, 20, 38, 2), free_hit_last=19), extra=BLANK_EXTRA)
    out20 = ch20.run()
    assert (FH, 20) not in out20.values and not out20.plays and out20.options == []


# ---------- this week: the margin, the last deadline ----------

SPLIT = [0, 0, 0, 0, 10, 10, 10, 10, 10, 10]  # 6 points on average, above 0 in 6 of 10 draws


def test_a_chip_now_that_fails_the_margin_is_not_played():
    """Triple Captain on a captain who scores in 6 of 10 draws: +6.0 points, but better in 6 of 10 (the margin
    needs 7). No chip; the best chip now is shown with its numbers."""
    spec = squad_spec(1, p13=[(7, SPLIT)])
    ch, _ = chooser(spec, (13,), left((TC, 1, 19)))
    out = ch.run()
    assert out.status == C.NO_CHIP and out.chip is None
    assert out.best.chip.name == TC and out.best.better_in == 6 and out.best.gain == pytest.approx(6.0)
    assert not out.best.passes and out.chosen.chip is None
    seven = squad_spec(1, p13=[(7, [0, 0, 0] + [10] * 7)])
    assert chooser(seven, (13,), left((TC, 1, 19)))[0].run().plays  # 7 of 10 and +7.0: it plays


def test_the_sets_last_deadline_plays_the_best_chip_without_the_margin():
    """The same captain at the set's last deadline (GW13): a chip left is lost after it, so it plays when it gains
    anything. With two chips left, the one with the most points plays; the other is lost (one chip per week)."""
    spec = squad_spec(1, p13=[(7, SPLIT)])
    out = chooser(spec, (13,), left((TC, 1, 13)))[0].run()
    assert out.plays and out.chip.name == TC and out.chosen.last and out.chosen.better_in == 6
    both = chooser(spec, (13,), left((TC, 1, 13), (BB, 1, 13)))[0].run()  # the bench: 8 points in every draw
    assert both.plays and both.chip.name == BB and both.chosen.gain == pytest.approx(8.0)
    assert both.sets == [{"set": 1, "stop": 13, "left": 2, "deadlines_left": 1}]
    line = CV.lines(T_dict(both))
    assert "Set 1 ends at the GW13 deadline: 2 chips left, 1 deadline. One chip a gameweek: 1 will be lost." in line
    nothing = squad_spec(1, p13=[(7, 0)], p8=[(6, 0)])  # the captain and the vice score 0: Triple Captain gains 0
    assert not chooser(nothing, (13,), left((TC, 1, 13)))[0].run().plays


def T_dict(out: C.Chips) -> dict:
    from src.fpl.optimizer import team as T
    return T.chip_dict(out)


def test_triple_captain_goes_to_the_vice_when_the_captain_has_no_match():
    """FPL: "The triple points bonus will be passed to your vice-captain." The 11 is picked first; the vice is 8."""
    spec = squad_spec(1)
    ch, plan = chooser(spec, (13,), left((TC, 1, 13)))
    lu = plan.weeks[0].lineup
    assert lu.captain == 13 and lu.vice == 8
    assert C.captain_of(lu, lambda p: p != 13) == 8 and C.captain_of(lu, lambda p: True) == 13


# ---------- double and blank gameweeks ----------

def test_a_double_gameweek_draws_triple_captain_and_bench_boost():
    """The captain plays twice in GW14 (16 points); the bench plays twice in GW15. Each chip waits for its week."""
    spec = squad_spec(3, p13=[(8, 8), (16, 16), (8, 8)], p2=[(3, 3), (3, 3), (6, 6)], p12=[(2, 2), (2, 2), (4, 4)],
                      p15=[(2, 2), (2, 2), (4, 4)], p7=[(1, 1), (1, 1), (2, 2)])
    ch, plan = chooser(spec, (13, 14, 15), left((TC, 1, 19), (BB, 1, 19)))
    out = ch.run()
    assert out.status == C.NO_CHIP
    assert planned(out) == {(TC, 1): (C.PLANNED, 14), (BB, 1): (C.PLANNED, 15)}
    C.apply(plan, out, ch)
    assert [w.chip for w in plan.weeks] == [None, TC, BB]  # the strip's tags


def test_a_blank_gameweek_draws_the_free_hit():
    """GW14: clubs 1 to 3 have no match (9 of the 15). The Free Hit waits for GW14; GW13's search is skipped by the
    upper bound (no squad can gain 2 points there)."""
    ch, plan = chooser(blank_spec(2, blank=(1,)), (13, 14), left((FH, 2, 19)), extra=BLANK_EXTRA)
    out = ch.run()
    assert out.status == C.NO_CHIP and out.skipped == [13]
    assert planned(out) == {(FH, 1): (C.PLANNED, 14)} and out.values[(FH, 14)] > 10
    fh = ch.free_hit[1]
    assert sum(p in BLANK_EXTRA for p in fh.squad) >= 6 and fh.bank >= 0
    assert sum(fh.cost[p] for p in fh.squad) + fh.bank == 15 * 50 + 5  # the squad's selling value plus the bank


# ---------- the Wildcard ----------

def weak_spec(gameweeks: int, squad_points: float = 1, extra_points: float = 5) -> dict:
    """Every squad player is flagged out and scores squad_points; WC_EXTRA's players score extra_points."""
    out = {p: [(squad_points, squad_points)] * gameweeks for p in fake.SQUAD}
    out.update({p: [(extra_points, extra_points)] * gameweeks for p in WC_EXTRA})
    return out


def test_a_weak_squad_plays_the_wildcard_and_drops_the_planned_hit():
    """Every squad player scores 1 point; 15 others score 5. Step 6b's plan takes a hit to buy two of them now; the
    Wildcard buys all 15, with no hit, and keeps the saved free transfers for the next deadline (no new one)."""
    ch, plan = chooser(weak_spec(2), (13, 14), left((WC, 2, 19)), extra=WC_EXTRA, free=1)
    assert plan.weeks[0].hit == 4 and len(plan.weeks[0].moves) == 2  # the plan without chips
    out = ch.run()
    assert out.plays and out.chip.name == WC and out.chosen.better_in >= 8 and out.chosen.gain >= 6.0
    C.apply(plan, out, ch)
    assert plan.weeks[0].hit == 0 and len(plan.weeks[0].moves) == 15 and plan.weeks[0].chip == WC
    assert sorted(i for _, i in plan.weeks[0].moves) == sorted(WC_EXTRA)
    assert plan.weeks[1].free == 1  # kept, no new one (step 1.8's rule)
    assert all(o in fake.SQUAD and fake.POSITION[o] == WC_EXTRA[i][0] for o, i in plan.weeks[0].moves)


def test_a_strong_squad_holds_the_wildcard():
    """The 15 others score 1 point: a Wildcard loses points. No chip; the Wildcard holds (beyond the horizon)."""
    ch, _ = chooser(weak_spec(2, squad_points=5, extra_points=1), (13, 14), left((WC, 2, 19)), extra=WC_EXTRA)
    out = ch.run()
    assert out.status == C.NO_CHIP and planned(out) == {(WC, 1): (C.HOLD, None)}


def test_no_free_hit_or_wildcard_with_a_first_squad():
    """The model team's first squad is picked at the deadline: no Free Hit or Wildcard that week."""
    ch, _ = chooser(weak_spec(1), (13,), left((WC, 2, 19), (FH, 2, 19)), extra=WC_EXTRA, first=True)
    out = ch.run()
    assert not out.plays and (WC, 13) not in out.values and (FH, 13) not in out.values


# ---------- the Free Hit ----------

def test_a_free_hit_now_and_the_squad_that_returns():
    """GW13 is blank for clubs 1 to 3 and the set ends: the Free Hit plays. This week: the Free Hit squad, no hit, the
    squad returns at GW14's deadline with the saved free transfers (2), no new one."""
    ch, plan = chooser(blank_spec(2, blank=(0,)), (13, 14), left((FH, 2, 13)), extra=BLANK_EXTRA, free=2)
    out = ch.run()
    assert out.plays and out.chip.name == FH and out.returns_to == 14
    C.apply(plan, out, ch)
    first = plan.weeks[0]
    assert first.hit == 0 and first.chip == FH and len(first.moves) >= 6
    assert set(first.lineup.starters) <= set(ch.free_hit[0].squad)
    assert plan.weeks[1].free == 2  # kept, no new one
    back = set(plan.weeks[1].lineup.starters) | set(plan.weeks[1].lineup.bench)
    assert len(back & set(fake.SQUAD)) >= 13  # the squad returns (the plan's later moves aside)


# ---------- the front door ----------

def engine_squad(free=1):
    return fake.world_squad(bank=0.5, free=free)


def test_make_with_no_chip_left_is_step_6bs_plan():
    """No chips (None): step 6b's plan, the same draws. Chips that ended: the same plan, marked "none left"."""
    rows, players = fake.engine_rows(), fake.players()
    plain = PL.make(engine_squad(), players, rows, 13, engine.SETTINGS, SETTINGS)
    none = C.make(engine_squad(), players, rows, 13, engine.SETTINGS, SETTINGS)
    ended = C.make(engine_squad(), players, rows, 13, engine.SETTINGS, SETTINGS, left=left((TC, 1, 12)))
    assert none.chips is None and ended.chips.status == C.NONE_LEFT
    for p in (none, ended):
        assert [(w.moves, w.hit, w.free) for w in p.weeks] == [(w.moves, w.hit, w.free) for w in plain.weeks]


def test_make_with_chips_left_on_the_engine_world():
    """The engine world (8 clubs, a double for club 1 in GW14, a blank for clubs 7 and 8 in GW15): every chip of set 1
    left. The decision has a planned week or "hold" for each chip; the strip tags match the planned weeks."""
    rows, players = fake.engine_rows(), fake.players()
    chips = C.windows(F.chip_windows())
    plan = C.make(engine_squad(), players, rows, 13, engine.SETTINGS, SETTINGS, left=C.left_of(chips, [], 13))
    out = plan.chips
    assert out.status in (C.PLAY, C.NO_CHIP) and len(out.planned) == 8
    tags = {w.gameweek: w.chip for w in plan.weeks if w.chip}
    assert tags == {p.gameweek: p.chip.name for p in out.planned if p.kind in (C.NOW, C.PLANNED)}
    assert len(tags) == len(set(tags))
    assert all(p.gameweek is None or p.chip.start <= p.gameweek <= p.chip.stop for p in out.planned)
    assert out.settings == {"chip_min_share": 0.7, "chip_min_gain": 2.0, "wildcard_min_share": 0.8,
                            "wildcard_min_gain": 6.0}


def test_chip_moves_pair_by_position():
    pos = {1: "GK", 2: "DEF", 3: "DEF", 11: "GK", 12: "DEF", 13: "DEF"}
    assert C.squad_moves([1, 2, 3], [11, 3, 12], pos) == ((1, 11), (2, 12))
    assert C.squad_moves([1, 2, 3], [1, 2, 3], pos) == ()


def test_a_squad_chip_is_never_worse_than_the_squad_on_the_same_numbers():
    """fresh.best_squad starts from your squad too: with nothing better to buy, the Free Hit squad is your squad."""
    ch, _ = chooser(squad_spec(1), (13,), left((FH, 2, 13)), extra={41: ("GK", 6, 45)})
    fh = ch._fresh(list(fake.SQUAD), 5, [0])
    assert sorted(fh.squad) == sorted(fake.SQUAD) and fh.bank == 5


def test_the_settings_are_recorded_and_the_numbers_are_whole_draws():
    ch, _ = chooser(squad_spec(1, p13=[(7, SPLIT)]), (13,), left((TC, 1, 19)))
    arrays, means = ch.values()
    assert arrays[(TC, 0)].dtype == np.int64 and means[(TC, 13)] == pytest.approx(6.0)
    assert ch.run().settings == {k: getattr(SETTINGS, k) for k in C.CHIP_SETTINGS}


@pytest.mark.parametrize("kinds, want", [
    ({"kind": C.PLANNED, "gameweek": 17}, "Planned: Bench Boost GW17."),
    ({"kind": C.LATER, "gameweek": 33}, "Later, beyond the horizon: Bench Boost GW33."),
    ({"kind": C.HOLD, "gameweek": None}, "On hold: Bench Boost."),
])
def test_the_chip_lines(kinds, want):
    cd = {"status": C.NO_CHIP, "planned": [{"chip": BB, "set": 1, **kinds}], "sets": []}
    assert CV.lines(cd)[0].startswith(want)


def test_the_planned_chips_are_in_week_order():
    cd = {"status": C.NO_CHIP, "sets": [], "planned": [
        {"chip": BB, "set": 1, "kind": C.PLANNED, "gameweek": 18}, {"chip": TC, "set": 1, "kind": C.PLANNED,
                                                                    "gameweek": 19},
        {"chip": FH, "set": 1, "kind": C.PLANNED, "gameweek": 15}]}
    assert CV.lines(cd) == ["Planned: Free Hit GW15, Bench Boost GW18, Triple Captain GW19."]


def test_the_chip_line_words():
    names = {13: "Striker", 8: "Mid"}
    play = {"status": C.PLAY, "chip": TC, "captain": 13, "settings": {},
            "played": {"chip": TC, "set": 1, "gain": 5.24, "share": 0.75, "better_in": 7, "last": False}}
    assert CV.chip_line(play, names, 14, 13) == ("Play Triple Captain: Striker scores three times. +5.2 points "
                                                 "against waiting, better in 7 of 10.")
    vice = {**play, "captain": 8}
    assert CV.chip_line(vice, names, 14, 13).startswith("Play Triple Captain: Mid (the vice: the captain has no match)")
    wait = {"status": C.NO_CHIP, "best": {"chip": BB, "set": 1, "gain": 1.2, "better_in": 6},
            "settings": {"chip_min_share": 0.7, "chip_min_gain": 2.0}, "planned": []}
    assert CV.chip_line(wait, names, 14) == ("No chip this week. The best chip now, Bench Boost, gains +1.2 points "
                                             "against waiting, better in 6 of 10: below the margin (7 of 10 and 2.0 "
                                             "points).")
    assert CV.chip_line({"status": C.NONE_LEFT}, names, 14) == CV.NONE_LEFT and CV.chip_line(None, names, 14) == ""
    assert CV.squad_line(FH, "A → B", 1, 15, 1) == ("Free Hit for this gameweek: A → B (1 move, no hit). Your squad "
                                                    "returns at the GW15 deadline. The next deadline keeps your 1 "
                                                    "free transfer, with no new one.")
    deadlines = {19: pd.Timestamp("2027-01-01T18:30Z")}
    sets = {"status": C.NO_CHIP, "planned": [], "sets": [{"set": 1, "stop": 19, "left": 3, "deadlines_left": 6}]}
    assert CV.lines(sets, deadlines) == ["Set 1 ends at the GW19 deadline (Fri 1 Jan): 3 chips left, 6 deadlines."]


def test_a_squad_with_a_free_hit_and_no_bank_is_skipped():
    """No bank (unknown): no budget, so no Free Hit or Wildcard squad."""
    ch, _ = chooser(blank_spec(2, blank=(1,)), (13, 14), left((FH, 2, 19)), extra=BLANK_EXTRA)
    ch.bank = None
    assert ch._fresh(list(fake.SQUAD), None, [1]) is None

