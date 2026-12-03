"""Step 6b: the transfer plan over the horizon (src/fpl/optimizer/plan.py). Hand-made worlds only (fake_optimizer.py):
no real team ID and no real manager's data.

Most tests use the hand-made squad of fake_optimizer.py (15 players, 3 at each of clubs 1 to 5) with draws written by
hand (every draw equals the expected points unless a test says so), and a few candidates at clubs 6 to 9:
| Player | Position | Club | Price (£0.1m) |
| 31, 32 | FWD | 6, 7 | 50 |
| 33 | MID | 8 | 50 |
| 34 | FWD | 9 | 55 |
Each squad player sells for 50; the bank holds 5. Best 11 by hand (fake_optimizer.py): 4-4-2, 61 points, captain 13.
"""

from dataclasses import dataclass, replace

import pandas as pd
import pytest

import fake_optimizer as fake
import fake_team as F
from src.fpl import optimizer as O
from src.fpl.model.points import engine
from src.fpl.optimizer import moves as M
from src.fpl.optimizer import plan as PL

SETTINGS = replace(F.SETTINGS, horizon=2, draws=10)
EXTRA = {31: ("FWD", 6, 50), 32: ("FWD", 7, 50), 33: ("MID", 8, 50), 34: ("FWD", 9, 55)}


def info(extra=EXTRA) -> dict:
    out = {p: M.Player(fake.POSITION[p], fake.CLUB[p], 50) for p in fake.SQUAD}
    out.update({p: M.Player(pos, club, price) for p, (pos, club, price) in extra.items()})
    return out


def spec(weeks: int, **items) -> dict:
    """The hand-made squad's draws for `weeks` gameweeks. items: p<ID>=[one item per week] (None: no match)."""
    out = fake.squad_spec(weeks)
    for key, per_week in items.items():
        out[int(key[1:])] = list(per_week)
    return out


def run(spec_: dict, gameweeks=(13, 14), free=1, bank=5, settings=SETTINGS, extra=EXTRA, rule=None, selling=None,
        first=False, marks=None) -> PL.Plan:
    board = PL.Board.of_points(fake.hand_points(spec_, gameweeks))
    inf = info(extra)
    pos = {p: x.position for p, x in inf.items()}
    sell = {p: 50 for p in fake.SQUAD} if selling is None else selling
    return PL.search(board, list(fake.SQUAD), pos, sell, bank, free, inf, set(extra), settings,
                     rule or PL.margin(settings), None, marks, first)


# ---------- FPL's rules for free transfers and hits ----------

@pytest.mark.parametrize("free, used, after, hit", [
    (1, 0, 2, 0), (1, 1, 1, 0), (1, 2, 1, 4), (1, 3, 1, 8), (2, 2, 1, 0), (2, 3, 1, 4), (0, 1, 1, 4), (4, 0, 5, 0),
    (5, 0, 5, 0), (5, 1, 5, 0), (5, 2, 4, 0)])
def test_free_transfers_and_hits_follow_fpls_rules(free, used, after, hit):
    """One more free transfer each week, 5 at most; 4 points for each move beyond the free ones (a hit leaves none)."""
    assert PL.next_free(free, used) == after and PL.hit_points(free, used) == hit


def test_never_more_than_5_free_transfers_are_saved():
    """5 saved and nothing worth a move: holding wastes one. The plan counts 5 each week, never 6."""
    p = run(spec(3), gameweeks=(13, 14, 15), free=5, settings=replace(SETTINGS, horizon=3), extra={})
    assert p.status == PL.NO_MOVE and [w.free for w in p.weeks] == [5, 5, 5] and [w.moves for w in p.weeks] == [()] * 3
    four = run(spec(3), gameweeks=(13, 14, 15), free=4, settings=replace(SETTINGS, horizon=3), extra={})
    assert [w.free for w in four.weeks] == [4, 5, 5]


# ---------- saving a transfer ----------

def save_world() -> dict:
    """GW13: forwards 13 (8), 14 (5) and 15 (6) all start (3-4-3); 31 and 32 have no match. GW14: 13 and 14 have no
    match (a blank); 31 and 32 play twice (a double), 10 points each. Selling any forward now loses GW13's points;
    two moves in GW14 need 2 free transfers, so the plan saves this week's."""
    return spec(2, p13=[(8, 8), None], p14=[(5, 5), None], p15=[(6, 6), (2, 2)], p31=[None, (10, 10)],
                p32=[None, (10, 10)])


def two_in(c: PL.Candidate, week: int, ins: set) -> bool:
    """The plan's moves in that week buy exactly these players (which forward goes can tie: they score the same)."""
    return {i for _, i in c.weeks[week]} == ins and len(c.weeks[week]) == len(ins)


def test_saving_a_transfer_pays_when_next_week_has_a_clear_double_move():
    p = run(save_world())
    assert p.status == PL.SAVE and p.moves == () and p.hit == 0  # this week: save the transfer
    assert p.chosen.now == () and two_in(p.chosen, 1, {31, 32}) and p.chosen.hits == 0 and p.chosen.better_in == 10
    assert {o for o, _ in p.chosen.weeks[1]} <= {13, 14, 15}
    assert [w.free for w in p.weeks] == [1, 2] and [w.fixed for w in p.weeks] == [True, False]
    assert p.weeks[1].lineup.captain in (31, 32)
    # Moving one forward now and one next week also makes two moves with no hit, but it loses GW13's points.
    now = run(save_world(), settings=replace(SETTINGS, max_moves=1))
    assert now.chosen.now and now.chosen.gain < p.chosen.gain


def test_the_beam_keeps_hold_so_far_even_when_it_keeps_one_plan():
    """beam 1: many single moves gain in GW13, yet the best plan for each count of free transfers is kept, so the plan
    that saves is still found."""
    p = run(save_world(), settings=replace(SETTINGS, beam=1))
    assert p.status == PL.SAVE and p.chosen.now == () and two_in(p.chosen, 1, {31, 32})


def test_a_blank_gameweek_in_the_horizon_counts_0_and_the_plan_may_save_for_it():
    p = run(save_world())
    held = p.weeks[0]  # this week: the 15 held, all three forwards start in GW13
    assert {13, 14, 15} <= set(held.lineup.starters)
    after = p.weeks[1].lineup
    assert {31, 32} <= set(after.starters) and not {13, 14} & set(after.starters)  # no blank player starts


# ---------- hits ----------

def pair_world(weeks: int = 1) -> dict:
    """One gameweek (or more, each the same): 31 (FWD, 12) and 33 (MID, 11) would both start and the captain is 31.
    Selling bench players 15 (FWD) and 12 (MID): each single gains about 10, the pair about 18 before the hit."""
    return spec(weeks, p31=[(12, 12)] * weeks, p33=[(11, 11)] * weeks)


def test_a_hit_is_counted_4_points_per_extra_move():
    one = run(pair_world(), gameweeks=(13,), settings=replace(SETTINGS, horizon=1, hit_min_gain=0.0))
    two = run(pair_world(), gameweeks=(13,), free=2, settings=replace(SETTINGS, horizon=1, hit_min_gain=0.0))
    assert one.chosen.weeks == two.chosen.weeks and two_in(one.chosen, 0, {31, 33})
    assert one.chosen.hits == 4 and two.chosen.hits == 0 and one.hit == 4 and two.hit == 0
    assert two.chosen.gain - one.chosen.gain == pytest.approx(4.0)
    assert one.weeks[0].free == 1 and two.weeks[0].free == 2


def test_a_hit_is_taken_only_when_it_passes_the_hit_margin():
    taken = run(pair_world(), gameweeks=(13,), settings=replace(SETTINGS, horizon=1, hit_min_gain=0.0))
    pair = taken.chosen
    assert taken.status == PL.MOVE and pair.hits == 4 and len(taken.moves) == 2
    by_gain = run(pair_world(), gameweeks=(13,), settings=replace(SETTINGS, horizon=1, hit_min_gain=pair.gain + 0.1))
    assert by_gain.status == PL.MOVE and len(by_gain.moves) == 1 and by_gain.chosen.hits == 0  # the best single
    assert by_gain.best == pair  # the pair still shows as the best plan
    # On the share: draws where 31 and 33 score 0 make the pair worse than holding in 3 of 10 draws.
    noisy = spec(1, p31=[(12, [24, 24, 24, 24, 24, 0, 0, 0, 12, 8])], p33=[(11, [22, 22, 22, 22, 22, 0, 0, 0, 0, 0])])
    plain = run(noisy, gameweeks=(13,), settings=replace(SETTINGS, horizon=1, hit_min_gain=0.0, hit_min_share=0.0))
    share = plain.chosen.share
    assert plain.chosen.hits == 4 and share < 1.0
    held = run(noisy, gameweeks=(13,), settings=replace(SETTINGS, horizon=1, hit_min_gain=0.0,
                                                         hit_min_share=share + 0.05))
    assert held.chosen is None or held.chosen.hits == 0


def test_a_pair_before_a_double_gameweek_can_pass_the_hit_margin():
    """GW14 is a double for 31 and 33 (twice the points). The pair now, with a hit, is a clear win."""
    world = spec(2, p31=[(12, 12), (24, 24)], p33=[(11, 11), (22, 22)])
    p = run(world)
    assert p.status == PL.MOVE and two_in(p.chosen, 0, {31, 33}) and p.chosen.hits == 4
    assert p.chosen.gain >= SETTINGS.hit_min_gain and p.chosen.better_in >= 8


def test_the_bank_allows_no_pair_so_singles_only():
    dear = {31: ("FWD", 6, 54), 33: ("MID", 8, 54)}  # each fits 50 + 5; both together need 108 > 105
    p = run(pair_world(), gameweeks=(13,), extra=dear, settings=replace(SETTINGS, horizon=1, hit_min_gain=0.0))
    assert p.status == PL.MOVE and len(p.moves) == 1 and p.weeks[0].bank == 1
    assert all(len(w) <= 1 for w in p.best.weeks)


def test_a_player_bought_this_week_and_sold_next_week_sells_at_his_price():
    """31 is great in GW13 and has no match in GW14; 34 (£5.5m) is great in GW14. Buy 31 now, sell him next week."""
    world = spec(2, p31=[(14, 14), None], p34=[None, (14, 14)])
    p = run(world, extra={31: ("FWD", 6, 52), 34: ("FWD", 9, 55)})
    assert p.chosen.weeks == (((15, 31),), ((31, 34),)) and p.chosen.hits == 0
    assert [w.bank for w in p.weeks] == [5 + 50 - 52, 5 + 50 - 52 + 52 - 55]  # sold at the price he was bought for


# ---------- the margin and the decision ----------

def test_hold_when_no_plan_passes_shows_the_best_plans_numbers():
    p = run(save_world(), settings=replace(SETTINGS, min_gain=1000.0, hit_min_gain=1000.0))
    assert p.status == PL.HOLD and p.chosen is None and p.moves == ()
    assert p.best is not None and p.best.gain > 0  # the line names it
    assert not p.followed.now  # the plan shown holds this week


@dataclass(frozen=True)
class WholePlanOnly(PL.Margin):
    """The rule before the review of 3 Dec 2026: (a) only, the whole plan against hold every week."""
    def passes(self, c):
        return self.beats_hold(c)


def ride_world() -> dict:
    """GW13: 31 (FWD) and 33 (MID) for bench players 15 and 12, a pair with a hit: better in 7 of 10 alone (draws 8 to
    10 lose). GW14: 31 and 33 have no match; 34 (FWD, 7) adds a few points in every draw, which lifts the whole plan to
    8 of 10. The single 31 alone is better in 8 of 10."""
    d31, d33 = [12, 12, 12, 12, 12, 12, 12, 9, 4, 4], [11, 11, 11, 11, 11, 11, 11, 1, 6, 1]
    return spec(2, p31=[(sum(d31) / 10, d31), None], p33=[(sum(d33) / 10, d33), None], p34=[None, (7, 7)])


def test_this_weeks_pair_with_a_hit_must_pass_the_hit_margin_alone():
    """Rule (b): the pair rides on next week's move. The whole plan passes; the pair alone (then hold) does not."""
    rule = PL.margin(SETTINGS)
    old = run(ride_world(), rule=WholePlanOnly(**vars(rule)))
    ride = old.chosen  # the old rule makes the pair this week, with a −4
    assert two_in(ride, 0, {31, 33}) and ride.hits == 4 and ride.weeks[1]
    assert rule.beats_hold(ride) and ride.better_in == 8  # (a): the whole plan passes the hit margin
    alone = ride.this_week
    assert alone.weeks == (ride.now, ()) and alone.hits == 4 and alone.better_in == 7 and alone.gain >= 2.0
    assert not rule.beats_hold(alone) and not rule.passes(ride)  # (b) fails: 7 of 10 is below the hit margin

    p = run(ride_world())
    assert p.best == ride  # still the plan with the highest gain
    assert p.status == PL.MOVE and p.hit == 0 and p.moves == ((15, 31),)  # the pair is not made this week


def test_a_single_move_that_passes_alone_is_still_made():
    """31 alone (then hold) is better in 8 of 10: step 6a's margin. The plan makes it, with next week's move after it."""
    p = run(ride_world())
    c = p.chosen
    assert c.now == ((15, 31),) and c.weeks[1] and c.hits == 0
    assert c.this_week.weeks == (((15, 31),), ()) and c.this_week.better_in == 8 and c.this_week.gain >= 1.0
    assert PL.margin(SETTINGS).passes(c)


def test_a_stepping_stone_is_not_made_this_week():
    """The written limit: 31 now is better in 6 of 10 alone, so it fails step 6a's margin. Next week 31 (no match)
    goes for 34, and the whole plan is better in 10 of 10. The plan saves the transfer instead."""
    d31 = [12, 12, 12, 12, 12, 12, 4, 4, 4, 4]
    world = spec(2, p31=[(sum(d31) / 10, d31), None], p34=[None, (7, 7)])
    rule = PL.margin(SETTINGS)
    stone = run(world, rule=WholePlanOnly(**vars(rule))).chosen
    assert stone.now == ((15, 31),) and stone.better_in == 10 and stone.this_week.better_in == 6
    p = run(world)
    assert p.status == PL.SAVE and p.moves == () and not rule.passes(stone)


def test_with_a_horizon_of_1_rule_b_is_rule_a():
    p = run(pair_world(), gameweeks=(13,), settings=replace(SETTINGS, horizon=1, hit_min_gain=0.0))
    assert p.chosen.alone is None and p.chosen.this_week is p.chosen


def test_fpls_numbers_need_a_gain_only():
    rule = PL.fpl_margin(replace(SETTINGS, fpl_min_gain=1.0, hit_min_gain=2.0))
    assert rule.passes(PL.Candidate(((),), 1.0, None, 0)) and not rule.passes(PL.Candidate(((),), 0.9, None, 0))
    assert not rule.passes(PL.Candidate(((),), 1.9, None, 4)) and rule.passes(PL.Candidate(((),), 2.0, None, 4))
    assert not PL.fpl_margin(replace(SETTINGS, fpl_min_gain=0.0)).passes(PL.Candidate(((),), 0.0, None, 0))


def test_a_first_squad_makes_no_move_this_week_and_has_1_free_transfer_next():
    p = run(save_world(), free=None, first=True)
    assert p.moves == () and p.weeks[0].free is None and p.weeks[1].free == 1
    assert all(not c for c in p.followed.now)
    assert p.status in (PL.SAVE, PL.HOLD) and all(len(w) <= 2 for w in p.followed.weeks)
    assert p.followed.hits in (0, 4)


def test_price_breaks_a_tie_between_plans():
    """Two single moves with the same gain: the one whose in player rises tonight goes first (step 6a's rule)."""
    world = spec(1, p31=[(12, 12)], p32=[(12, 12)])
    s = replace(SETTINGS, horizon=1, max_moves=1)
    assert run(world, gameweeks=(13,), settings=s).chosen.now == ((15, 31),)  # the lower ID, with no signal
    assert run(world, gameweeks=(13,), settings=s, marks={32: M.RISE}).chosen.now == ((15, 32),)


# ---------- against step 6a, on the engine world (step 3d.1's real draws) ----------

def make(squad=None, settings=None, marks=None, players=None):
    settings = settings or replace(F.SETTINGS, draws=300)
    return O.plan.make(squad or fake.world_squad(), fake.players() if players is None else players,
                       fake.engine_rows(), 13, engine.SETTINGS, settings, marks or {}, fake.HIDDEN)


def advise(squad=None, settings=None, marks=None):
    settings = settings or replace(F.SETTINGS, draws=300)
    return O.advise(squad or fake.world_squad(), fake.players(), fake.engine_rows(), 13, engine.SETTINGS, settings,
                    marks or {}, fake.HIDDEN)


@pytest.mark.parametrize("change", [{}, {"min_gain": 1000.0}, {"min_share": 1.0}, {"min_gain": 0.0, "min_share": 0.0},
                                    {"seed": 7}])
@pytest.mark.parametrize("squad", ["plain", "rich", "poor"])
def test_with_a_horizon_of_1_and_1_move_6b_gives_6as_decision(change, squad):
    s = replace(F.SETTINGS, draws=300, horizon=1, max_moves=1, pair_pool=1, **change)
    sq = {"plain": fake.world_squad(), "rich": fake.world_squad(bank=5.0, free=2),
          "poor": fake.world_squad(bank=0.0, selling={p: 3.0 for p in fake.WORLD_SQUAD})}[squad]
    marks = {201: M.RISE, 205: M.RISE, 112: M.FALL}
    a, p = advise(sq, s, marks), make(sq, s, marks)
    if a.status == O.MOVE:
        assert p.status == PL.MOVE and p.moves == ((a.suggested.out_id, a.suggested.in_id),)
        assert p.chosen.gain == a.suggested.gain and p.chosen.share == a.suggested.share
    else:
        assert p.status == {O.HOLD: PL.HOLD, O.NO_MOVE: PL.NO_MOVE}[a.status] and p.moves == ()
    assert p.advice.lineup == a.lineup and p.advice.moves == a.moves  # the same draws


def test_6b_never_gives_worse_advice_than_6a():
    """6a's move passes: the plan's choice passes too and gains at least as much. 6a's numbers are the plan's."""
    for change in ({}, {"min_gain": 5.0}, {"min_share": 0.8}, {"max_moves": 1}):
        s = replace(F.SETTINGS, draws=300, **change)
        a, p = advise(settings=s), make(settings=s)
        if a.status == O.MOVE:
            assert p.chosen is not None and p.chosen.gain >= a.suggested.gain - 1e-9, change
            assert PL.margin(s).passes(p.chosen)


def test_a_6a_move_that_passes_stays_a_single_move_when_nothing_more_passes(monkeypatch):
    """Only 6a's single move passes (the beam's plans are made to fail): the plan is that single move."""
    s = replace(F.SETTINGS, draws=300)
    a = advise(settings=s)
    assert a.status == O.MOVE
    real = PL.Search.per_draw

    def worse(self, weeks):  # every plan of the beam loses in every draw
        return real(self, weeks) - (1000 if any(w.moves for w in weeks) else 0)

    monkeypatch.setattr(PL.Search, "per_draw", worse)
    p = make(settings=s)
    assert p.status == PL.MOVE and p.moves == ((a.suggested.out_id, a.suggested.in_id),)
    assert p.chosen.gain == a.suggested.gain and all(w == () for w in p.chosen.weeks[1:])


def test_the_plan_search_gives_the_same_plan_for_the_same_seed():
    one = make()
    two = O.plan.make(fake.world_squad(), fake.players(), fake.engine_rows().sample(frac=1, random_state=5), 13,
                      engine.SETTINGS, replace(F.SETTINGS, draws=300), {}, fake.HIDDEN)
    assert one.chosen == two.chosen and one.best == two.best and one.plans == two.plans
    assert [(w.moves, w.free, w.hit, w.bank, w.lineup) for w in one.weeks] == [
        (w.moves, w.free, w.hit, w.bank, w.lineup) for w in two.weeks]


def test_the_plan_on_the_engine_world_follows_fpls_rules():
    p = make()
    assert p.status in (PL.MOVE, PL.SAVE, PL.HOLD) and len(p.weeks) == 6
    assert [w.gameweek for w in p.weeks] == [13, 14, 15, 16, 17, 18] and p.weeks[0].fixed
    assert not any(w.fixed for w in p.weeks[1:])
    squad, free = list(fake.WORLD_SQUAD), 1
    for w in p.weeks:
        assert w.free == free and w.hit == PL.hit_points(free, len(w.moves)) and len(w.moves) <= 2
        for o, i in w.moves:
            assert o in squad and i not in squad and i not in fake.HIDDEN
            squad[squad.index(o)] = i
        clubs = pd.Series([fake.WORLD[x][1] for x in squad]).value_counts()
        assert clubs.max() <= 3 and w.bank >= 0 and set(w.lineup.starters) <= set(squad)
        free = PL.next_free(free, len(w.moves))
    assert p.settings == {k: replace(F.SETTINGS, draws=300).to_dict()[k] for k in PL.PLAN_SETTINGS}


def test_no_bank_or_no_free_transfer_gives_no_move_and_a_hold_plan():
    for sq, problem in ((fake.world_squad(bank=None), O.advice.NO_BANK), (fake.world_squad(free=0), O.advice.NO_FREE)):
        p = make(sq)
        assert p.status == PL.NO_MOVE and p.problem == problem and all(w.moves == () for w in p.weeks)
        assert p.weeks and p.weeks[0].lineup is not None


def test_players_the_list_does_not_know_give_no_plan():
    players = fake.players()
    p = make(players=players[~players["player_id"].isin([103, 104, 105])])
    assert p.status == PL.NO_LINEUP and "3 of your players are not in it" in p.problem and p.weeks == []


def test_the_plan_changes_no_row():
    rows = fake.engine_rows()
    before = rows.copy()
    O.plan.make(fake.world_squad(), fake.players(), rows, 13, engine.SETTINGS, replace(F.SETTINGS, draws=100), {},
                fake.HIDDEN)
    pd.testing.assert_frame_equal(rows, before)
