"""Step 6a, chunk 3: one move or hold (src/fpl/optimizer/moves.py). Hand-made squads, prices and draws only
(fake_optimizer.py). Money in £0.1m."""

import pytest

import fake_optimizer as fake
from src.fpl.optimizer import moves as M


def cands(bank=fake.BANK, buyable=None, selling=None):
    buyable = set(fake.CANDIDATES) - {24} if buyable is None else buyable
    selling = selling or {p: 50 for p in fake.SQUAD}
    return M.candidates(fake.SQUAD, selling, bank, fake.info(), buyable)


# ---------- candidates: the bank, the club limit, FPL's hidden players ----------

def test_candidates_follow_the_bank_and_the_position():
    found = set(cands())
    midfielders = [8, 9, 10, 11, 12]
    assert {(o, 21, 0) for o in midfielders} <= found  # 50 + 5 = 55: fits, with nothing left
    assert not any(i == 22 for _, i, _ in found)  # 56: £0.1m too dear for every out player
    assert {(o, 25, 15) for o in (3, 4, 5, 6, 7)} <= found  # a defender for a defender, 15 left in the bank
    assert not any(fake.POSITION.get(o) != fake.CANDIDATES[i][0] for o, i, _ in found)


def test_a_full_club_allows_only_a_move_out_of_that_club():
    found = set(cands())
    assert [(o, i) for o, i, _ in found if i == 23] == [(8, 23)]  # club 1 already has 3: only for its midfielder


def test_a_player_fpl_hides_is_never_bought_but_can_be_sold():
    found = cands()
    assert not any(i == 24 for _, i, _ in found)
    # a hidden squad player is an out player like any other (the buyable set does not limit who goes out)
    assert any(o == 12 for o, _, _ in cands(buyable={21}))


def test_no_move_fits_the_bank():
    assert cands(bank=0, selling={p: 30 for p in fake.SQUAD}) == []


def test_a_player_with_no_known_selling_price_is_not_sold():
    selling = {p: 50 for p in fake.SQUAD}
    selling[12] = None
    assert not any(o == 12 for o, _, _ in cands(selling=selling))


def test_money_counts_in_whole_tenths():
    assert M.tenths(5.5) == 55 and M.tenths(0.3) == 3 and M.tenths(None) is None and M.tenths(float("nan")) is None


# ---------- the gain on the same draws ----------

# 21 (MID, 5.6 expected points): 7 points in 8 draws, 0 in 2. For 12 (bench, 2 points) he starts in a 3-5-2, and
# defender 6 (3 points in every draw) goes to the bench. Gain per draw = 21's points - 6's: +4 in 8 draws, -3 in 2.
STAR = (5.6, [7] * 8 + [0, 0])


def test_a_clear_move_by_hand():
    pts = fake.hand_points({**fake.squad_spec(), 21: [STAR]})
    (move,) = M.gains(fake.SQUAD, fake.positions(), pts, [(12, 21, 0)])
    assert move.gain == pytest.approx((8 * 4 - 2 * 3) / 10) and move.share == pytest.approx(0.8)
    assert move.better_in == 8 and move.bank_after == 0.0
    assert M.passes(move, 0.7, 1.0)


def test_a_move_between_bench_players_gains_nothing():
    pts = fake.hand_points({**fake.squad_spec(), 25: [(1.5, 2)]})  # a defender who would not start either
    (move,) = M.gains(fake.SQUAD, fake.positions(), pts, [(7, 25, 15)])
    assert move.gain == 0 and move.share == 0 and not M.passes(move, 0.7, 1.0)


def test_the_gain_sums_the_horizon_and_counts_the_captain_twice():
    # Over two gameweeks, 21 scores 12 in every draw: he is the captain (above 13's 8), counted twice.
    # The squad without him: captain 13 (8, twice). With him in for 12: 21 x2 = 24; 13 x1 = 8; 6 goes to the bench.
    spec = {**fake.squad_spec(gameweeks=2), 21: [(12.0, 12)] * 2}
    pts = fake.hand_points(spec, gameweeks=(13, 14))
    (move,) = M.gains(fake.SQUAD, fake.positions(), pts, [(12, 21, 0)])
    # each gameweek: with = 61 - 8 (13's second count) - 3 (6 to the bench) + 24 = 74; without = 61: +13
    assert move.gain == pytest.approx(2 * 13) and move.share == 1.0


def test_a_blank_in_the_horizon_counts_zero():
    spec = {**fake.squad_spec(gameweeks=2), 21: [STAR, None]}  # 21 has no match in the second gameweek
    pts = fake.hand_points(spec, gameweeks=(13, 14))
    (move,) = M.gains(fake.SQUAD, fake.positions(), pts, [(12, 21, 0)])
    assert move.gain == pytest.approx((8 * 4 - 2 * 3) / 10)  # the second gameweek: 12 sat on the bench, 21 too


# ---------- hold or move ----------

@pytest.mark.parametrize("gain, share, ok", [
    (2.6, 0.8, True),  # both pass
    (0.9, 0.9, False),  # the gain is below 1.0 point
    (5.0, 0.6, False),  # better in 6 of 10 only
    (1.0, 0.7, True),  # exactly on both limits
])
def test_hold_below_the_margin(gain, share, ok):
    assert M.passes(M.Move(12, 21, gain, share, 0.0), 0.7, 1.0) is ok
    assert not M.passes(None, 0.7, 1.0)


def test_better_in_rounds_down():
    assert M.Move(1, 2, 1.0, 0.69, 0.0).better_in == 6
    assert M.Move(1, 2, 1.0, 0.7, 0.0).better_in == 7
    assert M.Move(1, 2, 1.0, 1.0, 0.0).better_in == 10


# ---------- price breaks a tie, never more ----------

def test_price_breaks_a_tie_within_a_tenth_of_a_point():
    a = M.Move(8, 21, 3.00, 0.8, 0.0, signal=0)
    b = M.Move(9, 21, 2.95, 0.8, 0.0, signal=1)  # within 0.1: his in player rises tonight
    c = M.Move(10, 21, 2.85, 0.8, 0.0, signal=2)  # 0.15 below a: price does not count
    assert M.rank([a, b, c]) == [b, a, c]


def test_then_the_bank_breaks_a_tie():
    a = M.Move(8, 21, 3.00, 0.8, 0.0)
    b = M.Move(9, 25, 2.95, 0.8, 1.5)  # within 0.1, the same price signal, more money left
    assert M.rank([a, b]) == [b, a]
    far = M.Move(9, 25, 2.80, 0.8, 1.5)
    assert M.rank([a, far]) == [a, far]


def test_the_price_signal_comes_from_step_1_9s_marks():
    spec = {**fake.squad_spec(), 21: [STAR], 23: [STAR]}
    pts = fake.hand_points(spec)
    marks = {12: M.FALL, 23: M.RISE, 21: "locked"}
    out = {(m.out_id, m.in_id): m.signal for m in M.gains(fake.SQUAD, fake.positions(), pts,
                                                          [(12, 21, 0), (8, 23, 0), (12, 23, 0)], marks)}
    assert out == {(12, 21): 1, (8, 23): 1, (12, 23): 2}


def test_only_the_best_three_show():
    moves = [M.Move(8, i, float(i), 0.8, 0.0) for i in range(30, 36)]
    assert [m.in_id for m in M.rank(moves)] == [35, 34, 33]


# ---------- the suggestion: the best move that passes the margin (decided 2 Dec 2026) ----------

# 21 for 12 (bench): 21 has 7 expected points, 14 in 5 draws and 0 in 5. He starts in a 3-5-2; defender 6 (3) goes to
# the bench. Gain per draw = 21's points - 3: +11 in 5 draws, -3 in 5. Gain 4.0, better in 5 of 10: it fails.
RISKY = (7.0, [14] * 5 + [0] * 5)


def test_a_higher_gain_that_fails_the_margin_does_not_hide_a_smaller_move_that_passes():
    # 25 for 7 (both defenders): 25 scores 5 in every draw and starts in the 4-4-2 in place of 6 (3). Gain +2 in
    # every draw: gain 2.0, better in 10 of 10. It passes.
    pts = fake.hand_points({**fake.squad_spec(), 21: [RISKY], 25: [(5.0, 5)]})
    found = {m.in_id: m for m in M.gains(fake.SQUAD, fake.positions(), pts, [(12, 21, 0), (7, 25, 15)])}
    big, small = found[21], found[25]
    assert big.gain == pytest.approx(4.0) and big.share == pytest.approx(0.5) and not M.passes(big, 0.7, 1.0)
    assert small.gain == pytest.approx(2.0) and small.share == 1.0 and M.passes(small, 0.7, 1.0)
    suggested, shown = M.choose([big, small], 0.7, 1.0)
    assert suggested == small and shown == [small, big]  # the suggestion first, then the highest gain
    # No move passes (a minimum gain of 3 points): hold, and the highest expected gain shows first, as before.
    assert M.choose([big, small], 0.7, 3.0) == (None, [big, small])


def test_the_suggestion_comes_first_then_the_highest_gains():
    fail = [M.Move(8, i, float(i), 0.6, 0.0) for i in range(30, 34)]  # gains 30 to 33, better in 6 of 10: all fail
    ok = M.Move(9, 25, 2.0, 0.9, 1.5)
    tied = M.Move(10, 26, 2.05, 0.9, 0.0)  # passes too, within 0.1 of ok: ok leaves more money in the bank
    suggested, shown = M.choose(fail + [tied, ok], 0.7, 1.0)
    assert suggested == ok and [m.in_id for m in shown] == [25, 33, 32]
    assert M.choose([], 0.7, 1.0) == (None, [])
