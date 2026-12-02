"""Step 6a, chunk 2: the best 11, the bench order, the captain and the vice (src/fpl/optimizer/lineup.py).
Hand-made squads only (fake_optimizer.py)."""

import pytest

import fake_optimizer as fake
from src.fpl.optimizer.lineup import FORMATIONS, Entry, best_eleven


def squad(xpts: dict, blank=(), positions=None) -> list[Entry]:
    """Entries of a squad: player_id -> expected points. blank: players with no match (their points are 0)."""
    positions = positions or fake.POSITION
    return [Entry(p, positions[p], 0.0 if p in blank else float(x), p not in blank) for p, x in xpts.items()]


def counts(lineup) -> dict:
    out = {}
    for p in lineup.starters:
        out[fake.POSITION[p]] = out.get(fake.POSITION[p], 0) + 1
    return out


def test_fpls_formations():
    assert sorted(FORMATIONS) == [(3, 4, 3), (3, 5, 2), (4, 3, 3), (4, 4, 2), (4, 5, 1), (5, 2, 3), (5, 3, 2),
                                  (5, 4, 1)]


def test_the_hand_made_squad_by_hand():
    lineup = best_eleven(squad(fake.SQUAD_XPTS))
    assert sorted(lineup.starters) == sorted(fake.BEST_11) and lineup.formation == (4, 4, 2)
    assert lineup.starters[0] == 1 and lineup.starters[-2:] == (13, 14)  # GK first, forwards last
    assert lineup.bench == fake.BENCH  # the other keeper first, then 12 and 15 (2 each, lower ID first), then 7
    assert (lineup.captain, lineup.vice) == (13, 8)
    assert lineup.expected == pytest.approx(53 + 8)
    assert lineup.weights() == {**{p: 1 for p in fake.BEST_11}, 13: 2}


@pytest.mark.parametrize("xpts, formation", [
    # five strong defenders and midfielders, weak forwards: 5 DEF at most, 1 FWD at least
    ({1: 5, 2: 1, 3: 9, 4: 9, 5: 9, 6: 9, 7: 9, 8: 8, 9: 8, 10: 8, 11: 8, 12: 8, 13: 1, 14: 1, 15: 1}, (5, 4, 1)),
    # three strong forwards and weak defenders: 3 FWD at most, 3 DEF at least
    ({1: 5, 2: 1, 3: 1, 4: 1, 5: 1, 6: 1, 7: 1, 8: 6, 9: 6, 10: 6, 11: 6, 12: 6, 13: 9, 14: 9, 15: 9}, (3, 4, 3)),
    # weak midfielders: 2 MID at least
    ({1: 5, 2: 1, 3: 7, 4: 7, 5: 7, 6: 7, 7: 7, 8: 1, 9: 1, 10: 1, 11: 1, 12: 1, 13: 9, 14: 9, 15: 9}, (5, 2, 3)),
])
def test_the_formation_stays_inside_fpls_rules(xpts, formation):
    lineup = best_eleven(squad(xpts))
    c = counts(lineup)
    assert lineup.formation == formation and len(lineup.starters) == 11
    assert c["GK"] == 1 and 3 <= c["DEF"] <= 5 and 2 <= c["MID"] <= 5 and 1 <= c["FWD"] <= 3


def test_the_bench_orders_by_points_after_the_keeper():
    xpts = dict(fake.SQUAD_XPTS)
    xpts.update({12: 2.5, 15: 0.5, 7: 2.8})  # still below 6 (3 points): the 11 does not change
    lineup = best_eleven(squad(xpts))
    assert sorted(lineup.starters) == sorted(fake.BEST_11) and lineup.bench == (2, 7, 12, 15)


def test_captain_and_vice_are_the_two_highest_of_the_11():
    xpts = dict(fake.SQUAD_XPTS)
    xpts.update({3: 9.5, 8: 9.0})  # a defender and a midfielder above the forward
    lineup = best_eleven(squad(xpts))
    assert (lineup.captain, lineup.vice) == (3, 8)


def test_a_blank_player_does_not_start_if_a_playing_player_can():
    lineup = best_eleven(squad(fake.SQUAD_XPTS, blank={14}))  # 14 has no match: a bench player with one starts
    assert 14 not in lineup.starters and 14 in lineup.bench
    # One more starter is needed, and every candidate scores 0: defender 7 has a match (out injured, 0 points);
    # 6, 12 and 15 have none. 7 starts, although 6 has the lower ID.
    xpts = {**fake.SQUAD_XPTS, 7: 0.0}
    lineup = best_eleven(squad(xpts, blank={6, 12, 15}))
    assert 7 in lineup.starters and {6, 12, 15}.isdisjoint(lineup.starters)


def test_a_blank_gameweek_for_several_players_brings_in_the_bench():
    lineup = best_eleven(squad(fake.SQUAD_XPTS, blank={3, 4, 9}))  # two defenders and a midfielder have no match
    c = counts(lineup)
    assert c["DEF"] >= 3 and {3, 4, 9}.isdisjoint(lineup.starters)
    assert 7 in lineup.starters and 12 in lineup.starters  # bench players with a match start


def test_fewer_than_11_players_with_a_match_still_fills_the_11():
    blank = {3, 4, 5, 6, 8, 9}  # only 1 defender and 3 midfielders have a match
    lineup = best_eleven(squad(fake.SQUAD_XPTS, blank=blank))
    playing = [p for p in lineup.starters if p not in blank]
    assert len(lineup.starters) == 11 and len(playing) == 8  # GK 1, DEF 7, MID 10 11 12, FWD 13 14 15
    assert counts(lineup)["DEF"] == 3  # two of them with no match and 0 points


def test_two_keepers_without_a_match_still_fill_the_keeper_slot():
    lineup = best_eleven(squad(fake.SQUAD_XPTS, blank={1, 2}))
    assert lineup.starters[0] == 1 and lineup.bench[0] == 2  # both 0: the lower ID starts, the other is first on the bench


def test_a_squad_that_cannot_fill_a_formation_gives_none():
    known = {p: x for p, x in fake.SQUAD_XPTS.items() if p not in (3, 4, 5)}  # 2 defenders left
    assert best_eleven(squad(known)) is None
    unknown = {**fake.POSITION, 3: "", 4: "", 5: ""}  # positions the player list does not know
    assert best_eleven(squad(fake.SQUAD_XPTS, positions=unknown)) is None


def test_a_double_gameweek_counts_both_matches():
    """The optimizer's points add both matches (draws.points); a player with two matches can pass a better single."""
    xpts = dict(fake.SQUAD_XPTS)
    xpts[7] = 2.2 + 2.3  # two matches of a weak defender add up to more than 6's one match (3)
    assert 7 in best_eleven(squad(xpts)).starters
