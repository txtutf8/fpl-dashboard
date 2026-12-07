"""Step 4.3: what explains the misses (src/fpl/record/drivers.py), on hand-made rows (fake_drivers.py).
No test reads the real data/ folder. No team ID anywhere.

1. Each group's rule, and a test per group: a later match does not change the group (no look-ahead).
2. The hindsight rows are marked.
3. The test rules (fixed in the step file before the first run).
4. Clubs (chunk 4) and the bar's lost gameweeks (chunk 5).
"""

import math

import numpy as np
import pandas as pd
import pytest

import fake_drivers as F
from src.fpl.record import drivers, scoreboard
from src.fpl.stats import tables as stat_tables

NONE, TOP, BOTTOM = drivers.NONE, drivers.TOP, drivers.BOTTOM


def gw_rows(gw: int, pids, **kw) -> pd.DataFrame:
    """One gameweek's misses rows for these players (the g that members() reads)."""
    return F.rows([{"gameweek": gw, "player_id": p, **kw} for p in pids])


def stats_members(ctx, g) -> dict:
    return F.found(drivers.members(ctx, g, None))


# ---------- 1. the groups: each rule, and no look-ahead ----------

def lists(*saves) -> pd.DataFrame:
    """Hand-made player lists: each save is (saved_at, [dicts with player_id, team_id and any of the orders, the
    status and chance_next])."""
    out = []
    for saved_at, players in saves:
        for p in players:
            out.append({"saved_at": pd.Timestamp(saved_at), "status": "a", "chance_next": np.nan,
                        **{c: np.nan for c in drivers.ORDER_COLUMNS}, **p})
    df = pd.DataFrame(out)
    df["chance_next"] = df["chance_next"].astype("Float64")
    return df


def test_b4_a_later_list_does_not_change_the_penalty_taker():
    before = (F.deadline(3) - pd.Timedelta(days=2),
              [{"player_id": 1, "team_id": 1, "penalties_order": 1}, {"player_id": 2, "team_id": 1, "penalties_order": 2}])
    later = (F.deadline(3) + pd.Timedelta(days=2),
             [{"player_id": 1, "team_id": 1, "penalties_order": 2}, {"player_id": 2, "team_id": 1, "penalties_order": 1}])
    g = gw_rows(3, [1, 2])
    early = F.context(3)
    early.orders, early.orders_hindsight = drivers.orders_this_season(lists(before), F.deadline(3))
    late = F.context(3)
    late.orders, late.orders_hindsight = drivers.orders_this_season(lists(before, later), F.deadline(3))
    assert stats_members(early, g)[("B4", NONE)] == {1}
    assert stats_members(late, g)[("B4", NONE)] == {1}
    assert not early.orders_hindsight and not late.orders_hindsight
    # The later list counts from its own save on (the test has teeth).
    after = F.context(4)
    after.orders, _ = drivers.orders_this_season(lists(before, later), F.deadline(4))
    assert stats_members(after, gw_rows(4, [1, 2]))[("B4", NONE)] == {2}


def test_b5_a_later_list_does_not_change_the_set_piece_takers():
    c, d = "corners_and_indirect_freekicks_order", "direct_freekicks_order"
    before = (F.deadline(3) - pd.Timedelta(days=2),
              [{"player_id": 1, "team_id": 1, c: 1, d: 2}, {"player_id": 2, "team_id": 1, c: 2, d: 1},
               {"player_id": 3, "team_id": 1, c: 3, d: 3}])
    later = (F.deadline(3) + pd.Timedelta(hours=1),
             [{"player_id": 1, "team_id": 1, c: 3, d: 3}, {"player_id": 2, "team_id": 1, c: 2, d: 2},
              {"player_id": 3, "team_id": 1, c: 1, d: 1}])
    g = gw_rows(3, [1, 2, 3])
    for saves in ((before,), (before, later)):
        ctx = F.context(3)
        ctx.orders, ctx.orders_hindsight = drivers.orders_this_season(lists(*saves), F.deadline(3))
        assert stats_members(ctx, g)[("B5", NONE)] == {1, 2}  # first in corners, first in direct free kicks
    ctx = F.context(4)
    ctx.orders, _ = drivers.orders_this_season(lists(before, later), F.deadline(4))
    assert stats_members(ctx, gw_rows(4, [1, 2, 3]))[("B5", NONE)] == {3}


def test_b4_the_first_taker_flagged_out_gives_the_next_one():
    """Edge case A21: the first-choice taker is injured: the next one in the order who is not flagged out."""
    save = (F.deadline(3) - pd.Timedelta(days=1),
            [{"player_id": 1, "team_id": 1, "penalties_order": 1, "status": "i", "chance_next": 0},
             {"player_id": 2, "team_id": 1, "penalties_order": 2},
             {"player_id": 3, "team_id": 2, "penalties_order": 1, "status": "d", "chance_next": 75}])
    orders, hindsight = drivers.orders_this_season(lists(save), F.deadline(3))
    assert not hindsight
    assert drivers.takers(orders, ("penalties_order",)) == {(2, 1), (3, 2)}


def test_flagged_out_is_a_chance_of_0_or_an_empty_chance_with_a_0_status():
    p = pd.DataFrame({"chance_next": pd.array([0, None, None, 75, None], dtype="Int64"),
                      "status": ["d", "i", "a", "d", "s"]})
    assert drivers.flagged_out(p).tolist() == [True, True, False, False, True]


def test_list_at_reads_the_newest_list_at_the_deadline_only():
    ls = lists((F.deadline(2) - pd.Timedelta(days=1), [{"player_id": 1, "team_id": 1, "status": "a"}]),
               (F.deadline(2) + pd.Timedelta(days=1), [{"player_id": 1, "team_id": 1, "status": "i",
                                                         "chance_next": 0}]))
    at = drivers.list_at(ls, F.deadline(2))
    assert at["status"].tolist() == ["a"]
    assert not drivers.flagged_out(at).any()


def a6_matches(gws, early_off: dict) -> list[dict]:
    """Ten midfielders of club A, each starting every match, all won 3-0. early_off: gameweek -> players off at 55."""
    out = []
    for gw in gws:
        for p in range(1, 11):
            out.append({"gameweek": gw, "player_id": p, "fixture_id": gw, "starts": 1, "team_goals": 3,
                        "opponent_goals": 0, "minutes": 55 if p in early_off.get(gw, ()) else 90})
    return out


def test_a6_a_later_match_does_not_change_the_group():
    early = a6_matches(range(1, 4), {1: {1}, 2: {1}, 3: {1}})
    later = a6_matches(range(4, 8), {4: {2}, 5: {2}, 6: {2}, 7: {2}})
    g = gw_rows(4, range(1, 11), win_chance=0.8)
    assert stats_members(F.context(4, early), g)[("A6", NONE)] == {1}
    assert stats_members(F.context(4, early + later), g)[("A6", NONE)] == {1}
    # Read after the later matches, player 2 is the one who comes off early (the test has teeth).
    assert stats_members(F.context(8, early + later), gw_rows(8, range(1, 11), win_chance=0.8))[("A6", NONE)] == {2}


def test_a6_needs_a_win_chance_of_70_percent():
    early = a6_matches(range(1, 4), {1: {1}, 2: {1}, 3: {1}})
    g = gw_rows(4, range(1, 11), win_chance=0.69)
    assert ("A6", NONE) not in stats_members(F.context(4, early), g)


def test_a6_win_chance_is_poisson():
    p = drivers.win_chance([1.3, 3.0], [1.3, 0.5])
    k = np.arange(21)
    pmf = np.exp(k * math.log(1.3) - 1.3 - np.array([math.lgamma(x + 1) for x in k]))
    tie = float((pmf ** 2).sum())
    assert p[0] == pytest.approx((1 - tie) / 2, abs=1e-9)
    assert p[1] > drivers.WIN_CHANCE
    assert np.isnan(drivers.win_chance([np.nan], [1.0])[0])


def test_a7_a_later_match_does_not_change_the_group():
    early = [{"gameweek": gw, "player_id": 1, "yellow_cards": 1} for gw in range(1, 5)] + \
            [{"gameweek": gw, "player_id": 2, "yellow_cards": 1} for gw in range(1, 4)] + \
            [{"gameweek": 4, "player_id": 2, "yellow_cards": 0}]
    later = [{"gameweek": 5, "player_id": 2, "yellow_cards": 1}, {"gameweek": 5, "player_id": 1, "yellow_cards": 0}]
    g = gw_rows(5, [1, 2])
    assert stats_members(F.context(5, early), g)[("A7", NONE)] == {1}
    assert stats_members(F.context(5, early + later), g)[("A7", NONE)] == {1}
    assert stats_members(F.context(6, early + later), gw_rows(6, [1, 2]))[("A7", NONE)] == {1, 2}  # both have 4 now


def test_a7_windows():
    """4 yellow cards in GW1 to GW19, 9 in GW20 to GW32, nothing after GW32."""
    four = [{"gameweek": gw, "player_id": 1, "yellow_cards": 1} for gw in range(1, 5)]
    nine = [{"gameweek": gw, "player_id": 1, "yellow_cards": 1} for gw in range(1, 10)]
    assert stats_members(F.context(19, four), gw_rows(19, [1])).get(("A7", NONE)) == {1}
    assert ("A7", NONE) not in stats_members(F.context(20, four), gw_rows(20, [1]))
    assert stats_members(F.context(20, nine), gw_rows(20, [1])).get(("A7", NONE)) == {1}
    assert ("A7", NONE) not in stats_members(F.context(33, nine), gw_rows(33, [1]))


def b6_matches(threat: dict, gws) -> list[dict]:
    """threat: player -> function of the gameweek. 90 minutes, creativity 10 in every match."""
    return [{"gameweek": gw, "player_id": p, "fixture_id": gw, "minutes": 90, "threat": f(gw), "creativity": 10.0}
            for gw in gws for p, f in threat.items()]


def test_b6_a_later_match_does_not_change_the_group():
    threat = {1: lambda gw: 5.0 if gw <= 5 else 30.0, 2: lambda gw: 10.0 if gw <= 10 else 40.0,
              3: lambda gw: 30.0 if gw <= 5 else 5.0}
    early, later = b6_matches(threat, range(1, 11)), b6_matches(threat, range(11, 16))
    g = gw_rows(11, [1, 2, 3])
    for m in (early, early + later):
        f = stats_members(F.context(11, m), g)
        assert f[("B6", TOP)] == {1} and f[("B6", BOTTOM)] == {3}
    f = stats_members(F.context(16, early + later), gw_rows(16, [1, 2, 3]))
    assert 2 in f[("B6", TOP)]


def b3_matches(gws, without: set, p5_minutes: dict | None = None) -> list[dict]:
    """Club A: player 1 (the key scorer) misses the gameweeks in `without`. Player 5 plays every match."""
    out = []
    for gw in gws:
        xg = {1: 0.8, 2: 0.4, 3: 0.3, 5: 0.1 if gw not in without else 0.3}
        for p, x in xg.items():
            minutes = 0 if (p == 1 and gw in without) else (p5_minutes or {}).get(gw, 90) if p == 5 else 90
            out.append({"gameweek": gw, "player_id": p, "fixture_id": gw, "minutes": minutes,
                        "xg": x if minutes else 0.0, "xa": 0.0})
    return out


def flagged_list(*flagged) -> pd.DataFrame:
    return pd.DataFrame({"player_id": [1, 2, 3, 5], "status": ["i" if p in flagged else "a" for p in (1, 2, 3, 5)],
                         "chance_next": pd.array([0 if p in flagged else None for p in (1, 2, 3, 5)], dtype="Int64")})


def test_b3_a_later_match_does_not_change_the_group():
    early = b3_matches(range(1, 7), without={4, 5, 6})
    later = b3_matches([7], without={7}, p5_minutes={7: 10})  # 10 minutes without him: edge case B8
    g = gw_rows(7, [5])
    for m in (early, early + later):
        f = stats_members(F.context(7, m, players=flagged_list(1)), g)
        assert f[("B3", TOP)] == {5}
    # Read after the later match, he has a match of 10 minutes without the key scorer: out of the group (B8).
    f = stats_members(F.context(8, early + later, players=flagged_list(1)), gw_rows(8, [5]))
    assert ("B3", TOP) not in f


def test_b3_needs_the_key_teammate_flagged_out_at_the_deadline():
    m = b3_matches(range(1, 7), without={4, 5, 6})
    assert ("B3", TOP) not in stats_members(F.context(7, m, players=flagged_list()), gw_rows(7, [5]))


def test_b3_needs_3_matches_without_him_with_30_minutes_each():
    """Edge case B8: with or without at low minutes."""
    src = F.source_of(b3_matches(range(1, 7), without={4, 5, 6}, p5_minutes={5: 20}))
    assert not drivers.teammate_minutes_ok(src.rows, 5, 1, "A")
    src = F.source_of(b3_matches(range(1, 6), without={4, 5}))
    assert not drivers.teammate_minutes_ok(src.rows, 5, 1, "A")  # 2 matches without him
    src = F.source_of(b3_matches(range(1, 7), without={4, 5, 6}))
    assert drivers.teammate_minutes_ok(src.rows, 5, 1, "A")


def c2_matches(rounds: dict) -> list[dict]:
    """12 clubs C1 to C12 (IDs 1 to 12), one defender each. rounds: gameweek -> {club: his defensive actions}.
    Each round: C1 v C2, C3 v C4, ... A club's factor is its opponents' actions."""
    out = []
    for gw, acts in rounds.items():
        for c in range(1, 13):
            opp = c + 1 if c % 2 else c - 1
            out.append({"gameweek": gw, "player_id": c, "fixture_id": gw * 100 + (c + 1) // 2, "position": "DEF",
                        "club": f"C{c}", "opponent": f"C{opp}", "minutes": 90, "defensive_actions": float(acts[c])})
    return out


def test_c2_a_later_match_does_not_change_the_group():
    names = {c: f"C{c}" for c in range(1, 13)}
    early = c2_matches({1: {c: c for c in range(1, 13)}})
    later = c2_matches({2: {**{c: c for c in range(1, 13)}, 1: 100, 2: 100}})
    g = F.rows([{"gameweek": 2, "player_id": 100, "opponent_id": 11}, {"gameweek": 2, "player_id": 101,
                                                                       "opponent_id": 2},
                {"gameweek": 2, "player_id": 102, "opponent_id": 11, "position": "GK"}])
    for m in (early, early + later):
        f = stats_members(F.context(2, m, names=names), g)
        assert f[("C2", TOP)] == {100} and f[("C2", BOTTOM)] == {101}  # a keeper is never in C2
    g3 = g.assign(gameweek=3)
    f = stats_members(F.context(3, early + later, names=names), g3)
    assert 101 in f[("C2", TOP)]


def b7_matches(gws, special: dict) -> list[dict]:
    """Ten midfielders, 90 minutes, xA 0.1 each match. special: (player, gameweek) -> fields."""
    out = []
    for gw in gws:
        for p in range(1, 11):
            out.append({"gameweek": gw, "player_id": p, "fixture_id": gw, "minutes": 90, "xa": 0.1,
                        **special.get((p, gw), {})})
    return out


@pytest.fixture
def scoring_dir(tmp_path):
    """A data folder with a deadline copy, for FPL's scoring rules (step 4.4 reads them from it)."""
    return F.fake_stats.build_this(tmp_path / "data")


def b7_special(gws) -> dict:
    s = {}
    for gw in gws:
        s[(1, gw)] = {"xg": 0.8}  # unlucky: chances, no goals
        s[(2, gw)] = {"goals": 1, "xg": 0.1, "total_points": 5}  # lucky
    s[(4, 1)] = {"assists": 1, "total_points": 3}
    return s


def test_b7_a_later_match_does_not_change_the_group(scoring_dir):
    early = b7_matches(range(1, 7), b7_special(range(1, 7)))
    later = b7_matches([7], {(3, 7): {"goals": 6, "total_points": 30}})
    g = gw_rows(7, range(1, 11))
    for m in (early, early + later):
        f = stats_members(F.context(7, m, data_dir=scoring_dir), g)
        assert f[("B7", TOP)] == {1} and f[("B7", BOTTOM)] == {2}
    f = stats_members(F.context(8, early + later, data_dir=scoring_dir), gw_rows(8, range(1, 11)))
    assert f[("B7", BOTTOM)] == {3}


def test_b7_scales_xg_to_goals_with_step_3a_goal_scale(scoring_dir):
    m = b7_matches(range(1, 7), b7_special(range(1, 7)))
    one = drivers.deserved_scaled(F.context(7, m, data_dir=scoring_dir, goal_scale=1.0))
    two = drivers.deserved_scaled(F.context(7, m, data_dir=scoring_dir, goal_scale=2.0))
    a = one[one["player_id"] == 1]["deserved"].to_numpy()
    b = two[two["player_id"] == 1]["deserved"].to_numpy()
    assert b - a == pytest.approx(np.full(6, 0.8 * 5))  # 0.8 xG more, at 5 points a midfielder's goal
    assert (one["real"] == two["real"]).all()


def test_b7_needs_all_6_matches():
    t = pd.DataFrame({"player_id": [1] * 5, "gameweek": range(1, 6),
                      "kickoff_time": [F.deadline(g) + pd.Timedelta(days=1) for g in range(1, 6)]})
    ctx = F.context(6, [{"gameweek": 1, "player_id": 1}])
    ctx.tables["deserved"] = t.assign(minutes=90, n_fixtures=1, deserved=1.0, real=0.0)
    assert drivers.rule_b7(ctx, gw_rows(6, [1])) == {}


def history(club_rows: dict) -> pd.DataFrame:
    """Club matches: {club: [(gameweek, miss, xg_gap), ...]}."""
    return pd.DataFrame([{"season": F.THIS, "gameweek": gw, "club_id": c, "miss": m, "xg_gap": x}
                         for c, ms in club_rows.items() for gw, m, x in ms])


def test_b9_a_later_match_does_not_change_the_group():
    early = {1: [(gw, 5.0, 0.3) for gw in range(1, 7)], 2: [(gw, -5.0, -0.3) for gw in range(1, 7)],
             3: [(gw, 5.0, -0.3) for gw in range(1, 7)]}
    late = {1: early[1] + [(7, -100.0, -5.0), (8, -100.0, -5.0)], 2: early[2], 3: early[3]}
    for h in (history(early), history(late)):
        assert drivers.club_trend(h, 7) == {TOP: {1}, BOTTOM: {2}}  # club 3: points up, xG down: neither
    assert drivers.club_trend(history(late), 9)[BOTTOM] == {1, 2}
    g = F.rows([{"gameweek": 7, "player_id": p, "club_id": c} for p, c in ((1, 1), (2, 2), (3, 3))])
    f = F.found(drivers.members(None, g, history(late)))
    assert f[("B9", TOP)] == {1} and f[("B9", BOTTOM)] == {2}


def test_b9_needs_6_club_matches():
    h = history({1: [(gw, 5.0, 0.3) for gw in range(1, 6)]})
    assert drivers.club_trend(h, 6) == {TOP: set(), BOTTOM: set()}


def row_items(gw: int) -> list[dict]:
    """A gameweek's rows that hit D1 and K1 to K5. Player IDs 1 to 20; club 1 has two keepers."""
    out = [{"gameweek": gw, "player_id": p, "club_id": 1 + p % 4, "pts_goals": 0.05 * p} for p in range(1, 21)]
    out[0].update({"projected": 5.0})  # K1 (5.0 counts)
    out[1].update({"projected": 4.99})
    out[2].update({"position": "FWD", "confidence": "medium"})  # K2
    out[3].update({"p_60_89": 0.2, "p_90": 0.2})  # K3: 40% counts
    out[4].update({"p_60_89": 0.3, "p_90": 0.2})  # 50%: out
    out[5].update({"position": "DEF", "confidence": "low"})  # K4
    out[6].update({"position": "GK", "club_id": 1, "p_0": 0.1})  # club 1's first keeper
    out[7].update({"position": "GK", "club_id": 1, "p_0": 0.8})  # K5
    return out


def test_d1_and_k1_to_k5_a_later_gameweek_does_not_change_them():
    early = F.rows(row_items(1) + row_items(2))
    late_items = row_items(3)
    for r in late_items:
        r.update({"projected": 9.0, "pts_goals": 3.0, "p_60_89": 0.25, "p_90": 0.2})
    late = F.rows(row_items(1) + row_items(2) + late_items)
    a = drivers.groups(inputs=F.inputs(early))
    b = drivers.groups(inputs=F.inputs(late))
    keys = ["season", "gameweek", "player_id", "group_id", "end"]
    pd.testing.assert_frame_equal(a[keys].reset_index(drop=True),
                                  b[b["gameweek"] <= 2][keys].reset_index(drop=True))
    one = F.found([r for r in drivers.members(None, early[early["gameweek"] == 1], None)])
    assert one[("K1", NONE)] == {1}
    assert one[("K2", NONE)] == {3}
    assert one[("K3", NONE)] == {4}
    assert one[("K4", NONE)] == {6}
    assert one[("K5", NONE)] == {8}
    assert one[("D1", NONE)] == {19, 20}  # the top 10% of 20 rows by the chance of a goal or an assist
    assert len(b[(b["gameweek"] == 3) & (b["group_id"] == "K1")]) == 20  # the later rows have their own groups


def test_k5_a_tie_gives_the_lower_id():
    g = F.rows([{"player_id": 9, "position": "GK", "p_0": 0.2}, {"player_id": 4, "position": "GK", "p_0": 0.2}])
    assert drivers.first_keepers(g) == {4}


def test_d1_chance_of_returns():
    g = F.rows([{"player_id": 1, "position": "MID", "pts_goals": 5 * 0.2, "pts_assists": 3 * 0.1, "pts_clean_sheet": 0.3},
                {"player_id": 2, "position": "DEF", "pts_goals": 0.0, "pts_assists": 0.0, "pts_clean_sheet": 4 * 0.5},
                {"player_id": 3, "position": "FWD", "pts_goals": 0.0, "pts_assists": 0.0, "pts_clean_sheet": 0.0}])
    c = drivers.chance_of_returns(g)
    assert c[0] == pytest.approx(1 - math.exp(-0.3))  # a midfielder's clean sheet does not count
    assert c[1] == pytest.approx(0.5)
    assert c[2] == pytest.approx(0.0)


def test_one_match_groups_leave_out_double_gameweeks():
    r = F.rows([{"player_id": 1, "p_60_89": 0.2, "p_90": 0.25, "n_fixtures": 2, "projected": 6.0},
                {"player_id": 2, "p_60_89": 0.2, "p_90": 0.25}])
    inp = F.inputs(r)
    g = drivers.groups(inputs=inp)
    assert set(g[g["group_id"] == "K3"]["player_id"]) == {2}
    assert inp.notes["left_out"]["K3"] == 1
    assert set(g[g["group_id"] == "K1"]["player_id"]) == {1}  # K1 is not a one-match group
    assert {c: str(t) for c, t in g.dtypes.items()} == drivers.GROUP_COLUMNS


def test_known_src_drops_rows_after_the_deadline():
    ctx = F.context(3, [{"gameweek": gw, "player_id": 1} for gw in range(1, 6)])
    assert sorted(drivers.known_src(ctx).rows["gameweek"]) == [1, 2]
    assert len(ctx.src.rows) == 5  # step 4.4's read itself is not changed


# ---------- 2. hindsight ----------

def test_past_season_orders_are_marked_with_hindsight(tmp_path):
    folder = tmp_path / "past" / "2024-25"
    folder.mkdir(parents=True)
    pd.DataFrame({"id": [1, 2], "team": [1, 1], "penalties_order": [1, 2],
                  "corners_and_indirect_freekicks_order": [2, 1], "direct_freekicks_order": [None, None]}) \
        .to_csv(folder / "players_raw.csv.gz", index=False)
    orders = drivers.orders_past("2024-25", tmp_path)
    assert not orders["flagged"].any()
    ctx = F.context(5, season="2024-25", orders=orders, orders_hindsight=True)
    r = F.rows([{"season": "2024-25", "gameweek": 5, "player_id": p} for p in (1, 2)])
    g = drivers.groups(inputs=F.inputs(r, contexts={("2024-25", 5): ctx}))
    b4, b5 = g[g["group_id"] == "B4"], g[g["group_id"] == "B5"]
    assert b4["player_id"].tolist() == [1] and b5["player_id"].tolist() == [2]
    assert b4["hindsight"].all() and b5["hindsight"].all()
    assert not g[~g["group_id"].isin(["B4", "B5"])]["hindsight"].any()


def test_this_season_before_the_first_list_with_orders_is_marked_with_hindsight():
    first = (F.deadline(13) + pd.Timedelta(days=1), [{"player_id": 1, "team_id": 1, "penalties_order": 1}])
    orders, hindsight = drivers.orders_this_season(lists(first), F.deadline(5))
    assert hindsight and not orders["flagged"].any()
    orders, hindsight = drivers.orders_this_season(lists(first), F.deadline(14))
    assert not hindsight
    # With as_of before the first list with orders: no orders at all.
    assert drivers.orders_this_season(lists(first), F.deadline(5), as_of=F.deadline(6)) == (None, False)


# ---------- 3. the test rules ----------

ALL_SEASONS = {"2023-24": (25, 5), "2024-25": (25, 5), "2025-26": (25, 5), F.THIS: (25, 5)}


def k1_row(r, g) -> pd.Series:
    t = drivers.list_table(r, g, F.THIS, list(F.PAST))
    return t[(t["id"] == "K1")].iloc[0]


def test_an_effect_of_one_point_in_500_matches_is_worth_a_challenger():
    r, g = F.misses({"id": "K1", "effect": 1.0, "sd": 2.0, "per_season": {s: (25, 5) for s in F.PAST} | {F.THIS: (25, 5)}})
    row = k1_row(r, g)
    assert row["matches"] == 500 and row["clusters"] == 100
    assert row["luck_chance"] < drivers.LUCK_LIMIT
    assert row["past_seasons_same_sign"] == 3
    assert row["verdict"] == drivers.WORTH
    assert row["mean_miss"] == pytest.approx(1.0, abs=0.3)
    assert row["points_per_season"] == pytest.approx(row["mean_miss"] * row["matches_per_season"])


def test_a_group_with_no_effect_is_not_shown():
    r, g = F.misses({"id": "K1", "symmetric": True, "sd": 1.0, "per_season": {s: (25, 6) for s in F.PAST}
                     | {F.THIS: (25, 6)}})
    row = k1_row(r, g)
    assert row["mean_miss"] == pytest.approx(0.0)
    assert row["luck_chance"] == pytest.approx(1.0)
    assert row["verdict"] == drivers.NOT_SHOWN


def test_one_player_repeated_100_times_is_one_cluster():
    r, g = F.misses({"id": "K1", "effect": 1.0, "sd": 0.5, "per_season": {"2025-26": (1, 100)}})
    row = k1_row(r, g)
    assert row["matches"] == 100 and row["clusters"] == 1
    assert np.isnan(row["se"])  # one cluster: no standard error, so no evidence
    se, n = drivers.clustered_se(np.ones(100) + np.arange(100) % 2, [("2025-26", 1)] * 100)
    assert n == 1 and np.isnan(se)
    # Plain rows would give a tiny standard error; the clustered one does not.
    r, g = F.misses({"id": "K1", "effect": 1.0, "sd": 0.5, "per_season": {"2025-26": (1, 300)}})
    row = k1_row(r, g)
    assert row["matches"] == 300 and row["clusters"] == 1 and row["verdict"] == drivers.NOT_SHOWN


def test_clustered_se_formula():
    values = [1.0, 3.0, 2.0, 6.0]
    clusters = ["a", "a", "b", "b"]
    u = np.array(values) - 3.0
    sums = np.array([u[0] + u[1], u[2] + u[3]])
    expect = math.sqrt(2 / 1 * (sums ** 2).sum() / 16)
    se, n = drivers.clustered_se(values, clusters)
    assert n == 2 and se == pytest.approx(expect)
    assert drivers.luck_chance(0.0, 1.0) == pytest.approx(1.0)
    assert drivers.luck_chance(1.96, 1.0) == pytest.approx(0.05, abs=1e-3)


def test_a_group_of_150_matches_is_too_few():
    r, g = F.misses({"id": "K1", "effect": 3.0, "sd": 0.5, "per_season": {s: (10, 5) for s in F.PAST}})
    row = k1_row(r, g)
    assert row["matches"] == 150 and row["verdict"] == drivers.TOO_FEW


def test_the_verdict_rules():
    v = drivers.verdict
    assert v(500, 0.001, 1.0, 3, 120, 0.5) == drivers.WORTH
    assert v(500, 0.02, 1.0, 3, 120, 0.5) == drivers.NOT_SHOWN  # luck 1% or more
    assert v(500, 0.001, 1.0, 2, 120, 0.5) == drivers.NOT_SHOWN  # 2 of the past seasons
    assert v(500, 0.001, 1.0, 3, 120, -0.5) == drivers.NOT_SHOWN  # this season's sign is the opposite
    assert v(500, 0.001, 1.0, 3, 99, -0.5) == drivers.WORTH  # under 100 matches this season: its sign does not count
    assert v(500, 0.001, 1.0, 3, 120, 0.5, hindsight=True, clean_mean=0.2) == drivers.WORTH
    assert v(500, 0.001, 1.0, 3, 120, 0.5, hindsight=True, clean_mean=-0.2) == drivers.NOT_SHOWN
    assert v(500, 0.001, 1.0, 3, 120, 0.5, hindsight=True, clean_mean=np.nan) == drivers.NOT_SHOWN
    assert v(199, 0.0, 1.0, 3, 120, 0.5) == drivers.TOO_FEW
    assert v(0, np.nan, np.nan, 0, 0, np.nan, needs="step 12") == drivers.NEEDS_DATA


def test_this_season_opposite_sign_with_100_matches_is_not_shown():
    group = {"id": "K1", "effect": 1.0, "sd": 1.0, "per_season": {s: (25, 5) for s in F.PAST} | {F.THIS: (25, 5)}}
    r, g = F.misses(group)
    this = r["season"] == F.THIS
    member = r["player_id"] < 10_000
    r.loc[this & member, "miss"] = -r.loc[this & member, "miss"]  # the same size, the other sign
    row = k1_row(r, g)
    assert row["this_season_matches"] == 125 and row["verdict"] == drivers.NOT_SHOWN


def test_hindsight_rows_need_this_season_clean_rows_with_the_same_sign():
    group = {"id": "B4", "effect": 1.0, "sd": 1.0, "per_season": {s: (25, 5) for s in F.PAST} | {F.THIS: (25, 5)},
             "hindsight": {s: True for s in F.PAST}}
    r, g = F.misses(group)
    r["gap_finishing"] = r["miss"]
    t = drivers.list_table(r, g, F.THIS, list(F.PAST))
    row = t[t["id"] == "B4"].iloc[0]
    assert row["hindsight"] and row["verdict"] == drivers.WORTH
    # Every row with hindsight, also this season's: no clean rows, so not worth a challenger.
    g2 = g.assign(hindsight=True)
    row = drivers.list_table(r, g2, F.THIS, list(F.PAST)).query("id == 'B4'").iloc[0]
    assert row["verdict"] == drivers.NOT_SHOWN


def test_the_list_has_every_idea_and_end_in_order():
    r, g = F.misses({"id": "K1", "effect": 1.0, "sd": 2.0, "per_season": {s: (25, 5) for s in F.PAST}
                     | {F.THIS: (25, 5)}})
    t = drivers.list_table(r, g, F.THIS, list(F.PAST))
    assert len(t) == sum(len(i.ends) for i in drivers.IDEAS) == 24  # 19 ideas, 5 of them with two ends
    assert t.iloc[0]["id"] == "K1"  # worth a challenger first
    rank = t["verdict"].map({drivers.WORTH: 0, drivers.NOT_SHOWN: 1, drivers.TOO_FEW: 1, drivers.NEEDS_DATA: 2})
    assert rank.is_monotonic_increasing
    assert set(t[t["verdict"] == drivers.NEEDS_DATA]["id"]) == {"A3", "A4", "A5", "D3"}
    contract = ["id", "idea", "end", "rule", "part", "matches", "matches_per_season", "mean_miss", "se",
                "luck_chance", "past_seasons_same_sign", "mean_miss_2023_24", "mean_miss_2024_25", "mean_miss_2025_26",
                "this_season_backtest_mean", "this_season_live_mean", "this_season_matches", "points_per_season",
                "rmse_gain_all", "rmse_gain_group", "top20_share", "top20_mean_miss", "hindsight", "verdict"]
    assert all(c in t.columns for c in contract)


def test_the_gain_is_the_typical_error_with_the_group_mean_removed():
    r = F.rows([{"player_id": p, "projected": 2.0, "actual": a} for p, a in ((1, 4.0), (2, 4.0), (3, 2.0), (4, 0.0))])
    member = pd.Series([True, True, False, False], index=r.index)
    e = drivers.evaluate(r, member, "miss", F.THIS, list(F.PAST))
    before = math.sqrt((4 + 4 + 0 + 4) / 4)
    after = math.sqrt((0 + 0 + 0 + 4) / 4)
    assert e["rmse_gain_all"] == pytest.approx(before - after)
    assert e["rmse_gain_group"] == pytest.approx(2.0)


def test_the_two_records_stay_apart_this_season():
    r = F.rows([{"player_id": 1, "gameweek": 5, "actual": 3.0}, {"player_id": 2, "gameweek": 14, "actual": 0.0,
                                                                  "record": drivers.LIVE}])
    e = drivers.evaluate(r, pd.Series([True, True], index=r.index), "miss", F.THIS, list(F.PAST))
    assert e["this_season_backtest_mean"] == pytest.approx(1.0)
    assert e["this_season_live_mean"] == pytest.approx(-2.0)


def test_two_part_ideas_use_the_sum_of_their_parts():
    r = F.rows([{"player_id": 1, "gap_finishing": 0.5, "gap_assists": 0.25}])
    assert drivers.part_column(next(i for i in drivers.IDEAS if i.id == "B6")) == "part_finishing_assists"
    assert drivers.add_parts(r)["part_finishing_assists"].iloc[0] == pytest.approx(0.75)


# ---------- 4. clubs ----------

def test_club_match_table_xg_gap_uses_the_goal_scale():
    r = F.rows([{"gameweek": 1, "player_id": 1, "club_id": 1, "opponent_id": 2, "actual": 5.0, "goals_pred": 2.4,
                 "conceded_pred": 1.2},
                {"gameweek": 1, "player_id": 2, "club_id": 1, "opponent_id": 2, "actual": 1.0, "goals_pred": 2.4,
                 "conceded_pred": 1.2},
                {"gameweek": 1, "player_id": 3, "club_id": 2, "opponent_id": 1, "actual": 0.0, "goals_pred": 1.2,
                 "conceded_pred": 2.4}])
    team_xg = {F.THIS: pd.Series([1.5, 0.4], index=pd.MultiIndex.from_tuples([(1, 1), (2, 1)]))}
    cm = drivers.club_match_table(r, team_xg, {(F.THIS, 1): 1.2})
    c1 = cm[cm["club_id"] == 1].iloc[0]
    assert c1["miss"] == pytest.approx(3.0 + -1.0)
    assert c1["xg_for_gap"] == pytest.approx(1.5 - 2.4 / 1.2)
    assert c1["xg_against_gap"] == pytest.approx(0.4 - 1.2 / 1.2)
    assert c1["xg_gap"] == pytest.approx(c1["xg_for_gap"] - c1["xg_against_gap"])


def test_clubs_gives_every_club_and_its_last_6():
    cm = pd.DataFrame({"season": F.THIS, "gameweek": range(1, 9), "club_id": 1, "opponent_id": 2, "players": 11,
                       "miss": [10.0, 10.0, -1.0, -2.0, -3.0, -4.0, -5.0, -6.0], "xg_for_gap": 0.0,
                       "xg_against_gap": 0.0, "xg_gap": [0.5] * 2 + [-0.5] * 6})
    names = {i: f"Club {i}" for i in range(2, 21)} | {1: "Man Utd"}
    t = drivers.club_rows(cm, names, F.THIS)
    assert len(t) == 20
    mu = t[t["club"] == "Man Utd"].iloc[0]
    assert mu["matches"] == 8
    assert mu["miss_per_match"] == pytest.approx(-1.0 / 8)
    assert mu["miss_last6"] == pytest.approx(-21.0 / 6)
    assert mu["xg_gap_last6"] == pytest.approx(-0.5)
    assert t[t["club"] == "Club 2"].iloc[0]["matches"] == 0  # a club with no match yet still has its row


# ---------- 5. the bar's lost gameweeks ----------

BAR = {"season": F.THIS, "first_gameweek": 13, "last_gameweek": 18}


def bar_status(rows) -> pd.DataFrame:
    return pd.DataFrame([{"variant": "main", "season": F.THIS, "gameweek": gw, "rule": rule, "measure": measure,
                          "result": result} for gw, rule, measure, result in rows])


def errors(gw: int, n: int = 30) -> pd.DataFrame:
    """n players: ours misses player p by p / 2 points; FPL's by 1 point. Reasons alternate."""
    reasons = ["minutes", "goals", "assists"]
    return pd.DataFrame([{"variant": "main", "season": F.THIS, "gameweek": gw, "player_id": p, "name": f"P{p}",
                          "projected": 2.0 + p / 2, "fpl_projected": 3.0, "actual": 2.0 if p % 4 else 1.0,
                          "reason": reasons[p % 3]} for p in range(1, n + 1)])


def test_a_failed_gameweek_gives_the_20_players_and_the_reason_counts():
    bs = bar_status([(14, "rmse vs fpl", "rmse", scoreboard.FAIL), (14, "top20 vs fpl", "top20", scoreboard.FAIL),
                     (14, "gameweek", None, scoreboard.FAIL), (13, "rmse vs fpl", "rmse", scoreboard.PASS)])
    t = drivers.losses_from(pd.concat([errors(13), errors(14)]), bs, BAR)
    err = t[t["rule"] == "rmse vs fpl"]
    assert len(err) == 20 and set(err["gameweek"]) == {14}
    gap = err["our_miss"].abs() - err["fpl_miss"].abs()
    assert gap.is_monotonic_decreasing  # where FPL beat ours by the most, first
    assert set(err["player_id"]) == set(range(11, 31))
    counts = drivers.reason_counts(t[t["rule"] == "rmse vs fpl"])
    assert counts["count"].sum() == 20
    assert counts["count"].is_monotonic_decreasing  # the largest count is the first place to look
    assert set(counts["label"]) <= {"Minutes and rotation", "Goals", "Assists"}
    top = t[t["rule"] == "top20 vs fpl"]
    # Our top 20 by projection are players 11 to 30; those who scored 2 or less: all of them, lowest first.
    assert set(top["player_id"]) == set(range(11, 31))
    assert top["actual"].is_monotonic_increasing
    assert {c: str(d) for c, d in t.dtypes.items()} == drivers.LOSS_COLUMNS


def test_a_missing_file_gives_one_row_with_no_player():
    bs = bar_status([(15, scoreboard.MISSING_RULE, "rmse", scoreboard.FAIL)])
    t = drivers.losses_from(errors(14), bs, BAR)
    assert len(t) == 1 and t.iloc[0]["rule"] == scoreboard.MISSING_RULE and pd.isna(t.iloc[0]["player_id"])


def test_no_lost_gameweek_gives_an_empty_table():
    bs = bar_status([(13, "rmse vs fpl", "rmse", scoreboard.PASS)])
    assert drivers.losses_from(errors(13), bs, BAR).empty
    assert drivers.bar_losses(inputs=F.inputs(F.rows([{}]))).empty
    assert drivers.NO_LOSS == "No gameweek lost so far."


def test_gameweeks_outside_the_bar_are_not_listed():
    bs = bar_status([(12, "rmse vs fpl", "rmse", scoreboard.FAIL), (19, "rmse vs fpl", "rmse", scoreboard.FAIL)])
    assert drivers.losses_from(pd.concat([errors(12), errors(19)]), bs, BAR).empty


# ---------- the words ----------

def test_r4_line():
    assert drivers.R4_LINE == "Past seasons: tuned on these, so flattering."


def test_key_teammates_are_step_4_4s():
    src = F.source_of(b3_matches(range(1, 4), without=set()))
    assert stat_tables.key_teammates(src.rows) == {"A": [1, 2, 3]}
