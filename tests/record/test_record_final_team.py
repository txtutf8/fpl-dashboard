"""Step 4.6, chunk 3: your points in a finished gameweek, as the FPL app counts them (model_team.final_team).
FPL's automatic substitutions (its own list, else FPL's rule on the saved results) and the vice-captain's rule.
Hand-made FPL answers only (tests/live/fake_live.py, tests/team/fake_fpl.py): no real team ID, no real manager.

The world: 15 players, all in one finished match (1201, club 1 v 2). FPL's order: a 3-4-3.
  slot 1 GK 1 · slots 2-4 DEF 2, 3, 4 · slots 5-8 MID 5, 6, 7, 8 · slots 9-11 FWD 9, 10, 11
  bench: GK 12, DEF 13, MID 14, FWD 15. Captain 9, vice 5. Every player 90 minutes and 2 points, unless a test
  says other. The captain scores 6.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "live"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "team"))

import fake_fpl  # noqa: E402
import fake_live  # noqa: E402

from src.fpl import live as L  # noqa: E402
from src.fpl.record import model_team as RM  # noqa: E402
from src.fpl.team import tables as TT  # noqa: E402

GW = 12
SLOTS = list(range(1, 16))
POS = {1: "GK", 2: "DEF", 3: "DEF", 4: "DEF", 5: "MID", 6: "MID", 7: "MID", 8: "MID", 9: "FWD", 10: "FWD",
       11: "FWD", 12: "GK", 13: "DEF", 14: "MID", 15: "FWD"}
CAPTAIN, VICE = 9, 5


def results(minutes: dict[int, int] | None = None, points: dict[int, int] | None = None) -> L.Live:
    """The finished gameweek: every player 90 minutes and 2 points (the captain 6), unless given."""
    minutes, points = minutes or {}, {CAPTAIN: 6, **(points or {})}
    elements = [fake_live.element(p, [1201], minutes=minutes.get(p, 90),
                                  total_points=points.get(p, 2 if minutes.get(p, 90) else 0)) for p in SLOTS]
    fixtures = [fake_live.fixture(1201, GW, 1, 2, "locked")]
    return L.fetch(GW, get=fake_live.FakeFPL(fake_live.answers(GW, elements, fixtures)),
                   now=pd.Timestamp("2026-12-09T08:00Z"))


def picks(slots=SLOTS, chip=None, subs=(), captain=CAPTAIN, vice=VICE):
    """step 1.8's picks and FPL's automatic substitutions, cut from a hand-made FPL answer."""
    answer = fake_fpl.picks(list(slots), captain, vice, GW, chip=chip, subs=list(subs))
    p, c = TT.picks(answer)
    return p, c, TT.automatic_subs(answer)


def final(minutes=None, points=None, slots=SLOTS, chip=None, subs=(), captain=CAPTAIN, vice=VICE, fpl_list=True):
    p, c, s = picks(slots, chip, subs, captain, vice)
    return RM.final_team(p, c, results(minutes, points), s if fpl_list else None, POS)


def counted(f: RM.Final) -> dict[int, int]:
    r = f.team.rows
    return dict(zip(r.loc[r["counts"], "player_id"].astype(int), r.loc[r["counts"], "multiplier"].astype(int)))


def test_no_one_missed_a_match_nothing_changes():
    f = final()
    assert f.subs == [] and f.source == "" and f.doubled == CAPTAIN and not f.vice_used
    assert f.team.points == 10 * 2 + 6 * 2 == 32 and f.team.bench_points == 8 and f.team.players == 11
    same = L.team_so_far(*picks()[:2], results())
    assert f.team.points == same.points and f.team.rows.equals(same.rows)  # step 4.5's count, unchanged


def test_fpls_own_list_makes_the_substitution():
    f = final(minutes={2: 0}, subs=[(2, 13)])
    assert f.subs == [(2, 13)] and f.source == RM.FPL_SUBS
    assert 13 in counted(f) and 2 not in counted(f)
    assert f.team.points == 32 and f.team.bench_points == 2 + 2 + 2 + 0  # 12, 14, 15 and the starter who went off
    before = L.team_so_far(*picks()[:2], results(minutes={2: 0}))
    assert before.points == 30  # step 4.5: the starter's 0 counted, the bench did not


def test_with_no_list_fpls_rule_gives_the_same_total():
    """The fallback: FPL's answer has no list (an empty one, or none read). FPL's rule on the saved results."""
    by_list = final(minutes={2: 0}, subs=[(2, 13)])
    by_rule = final(minutes={2: 0})
    none = final(minutes={2: 0}, fpl_list=False)
    for f in (by_rule, none):
        assert f.subs == [(2, 13)] and f.source == RM.RULE_SUBS
        assert f.team.points == by_list.team.points and counted(f) == counted(by_list)


def test_fpls_list_wins_over_the_rule():
    """FPL is the truth: its list is used as it is, also when the rule would give another bench player."""
    assert final(minutes={10: 0}, fpl_list=False).subs == [(10, 13)]  # the rule: the first bench player fits
    f = final(minutes={10: 0}, subs=[(10, 15)])  # FPL's list says the forward came on
    assert f.subs == [(10, 15)] and f.source == RM.FPL_SUBS and 15 in counted(f) and 13 not in counted(f)


def test_a_bench_player_who_did_not_play_is_skipped():
    f = final(minutes={2: 0, 13: 0}, fpl_list=False)
    assert f.subs == [] and f.team.points == 30  # 14 (MID) or 15 (FWD) for a defender: 2 defenders, not allowed


def test_the_formation_rule_lets_a_midfielder_on_for_a_forward():
    f = final(minutes={10: 0, 13: 0}, fpl_list=False)
    assert f.subs == [(10, 14)]  # 13 did not play; 14 (MID) for 10 (FWD): 3-5-2 is allowed


def test_keeper_for_keeper():
    f = final(minutes={1: 0}, fpl_list=False)
    assert f.subs == [(1, 12)] and 12 in counted(f)
    f = final(minutes={1: 0, 12: 0}, fpl_list=False)
    assert f.subs == [] and 1 in counted(f)  # no keeper played: the starter's 0 counts, no outfield player for him


def test_two_starters_out_two_bench_players_on_in_bench_order():
    f = final(minutes={3: 0, 7: 0}, fpl_list=False)
    assert f.subs == [(3, 13), (7, 14)] and f.team.points == 32


def test_the_captain_did_not_play_the_vice_counts_twice():
    f = final(minutes={CAPTAIN: 0}, points={CAPTAIN: 0, VICE: 7}, fpl_list=False)
    assert f.vice_used and f.doubled == VICE and f.captain == CAPTAIN
    assert f.subs == [(CAPTAIN, 13)]  # the captain goes off like any starter; the first bench player fits (4-4-2)
    assert counted(f)[VICE] == 2 and CAPTAIN not in counted(f)
    assert f.team.points == 9 * 2 + 2 + 7 * 2 == 34  # 9 others (2), the defender who came on (2), the vice x2


def test_the_captain_and_the_vice_did_not_play_no_one_counts_twice():
    f = final(minutes={CAPTAIN: 0, VICE: 0}, points={CAPTAIN: 0}, fpl_list=False)
    assert f.doubled is None and not f.vice_used
    assert set(counted(f).values()) == {1} and f.subs == [(VICE, 13), (CAPTAIN, 14)]  # bench order


def test_triple_captain_goes_to_the_vice():
    f = final(minutes={CAPTAIN: 0}, points={CAPTAIN: 0, VICE: 7}, chip=L.TRIPLE_CAPTAIN, fpl_list=False)
    assert f.vice_used and counted(f)[VICE] == 3 and f.team.points == 9 * 2 + 2 + 7 * 3


def test_bench_boost_counts_all_15_with_no_substitution():
    f = final(minutes={2: 0}, chip=L.BENCH_BOOST, subs=[(2, 13)])
    assert f.subs == [] and f.source == "" and f.team.players == 15 and f.team.bench_points == 0
    assert f.team.points == 13 * 2 + 0 + 6 * 2 == 38


def test_a_picks_answer_that_already_shows_the_swap_is_not_swapped_back():
    """If FPL's picks after the gameweek already show the substitute in the 11 (13 in slot 2, 2 on the bench), its list
    changes nothing: the 11 stays as FPL shows it."""
    shown = [1, 13, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 2, 14, 15]
    f = final(minutes={2: 0}, slots=shown, subs=[(2, 13)])
    assert f.subs == [] and 13 in counted(f) and 2 not in counted(f) and f.team.points == 32


def test_the_rows_follow_the_final_11_for_step_4_5_1s_projection():
    """Step 4.5.1's projection reads the rows' counts and multipliers: they follow the substitute and the vice."""
    f = final(minutes={2: 0, CAPTAIN: 0}, points={CAPTAIN: 0}, subs=[(2, 13), (CAPTAIN, 15)])
    r = f.team.rows.set_index("player_id")
    assert not r.loc[2, "counts"] and r.loc[13, "counts"] and r.loc[13, "multiplier"] == 1
    assert r.loc[VICE, "multiplier"] == 2 and r.loc[CAPTAIN, "multiplier"] == 0
    assert (r["counted_points"] == r["points"] * r["multiplier"]).all()
    assert f.team.points == int(r.loc[r["counts"], "counted_points"].sum())


@pytest.mark.parametrize("subs", [[(99, 13)], [(2, 99)], [(2, 9)]])
def test_a_pair_fpl_cannot_mean_is_ignored(subs):
    """A pair whose starter is not in the 11, or whose bench player is not on the bench: no change."""
    f = final(minutes={2: 0}, subs=subs)
    assert f.subs == [] and f.source == RM.FPL_SUBS and f.team.points == 30
