"""Step 4: luck (luck.py): the luck score, the chance that luck alone explains a gap, and the repeat test."""

import math

import numpy as np
import pandas as pd
import pytest

from src.fpl.record import luck, metrics


def test_poisson_cdf_matches_the_formula():
    lam = 2.5
    want = [sum(math.exp(-lam) * lam ** i / math.factorial(i) for i in range(k + 1)) for k in range(8)]
    assert np.allclose(luck.poisson_cdf(np.arange(8), lam), want)
    assert luck.poisson_cdf(-1, lam) == 0.0


def test_luck_score_example_from_the_step_file():
    # 9 goals from 5.0 xG: +4 / 2.2 = +1.8
    assert luck.luck_score(9 - 5.0, np.sqrt(5.0)) == pytest.approx(1.79, abs=0.01)
    assert np.isnan(luck.luck_score(1.0, 0.0))


def test_the_chance_matches_a_simulation_of_his_matches():
    """Replay each match with its xG many times: the share of replays with this many goals or more."""
    rng = np.random.default_rng(7)
    xg_per_match = np.array([0.4, 0.1, 0.7, 0.2, 0.3, 0.5, 0.05, 0.6])  # 2.85 xG
    replays = rng.poisson(xg_per_match, size=(200_000, len(xg_per_match))).sum(axis=1)
    for goals in (0, 2, 5, 7):
        if goals >= xg_per_match.sum():
            sim = (replays >= goals).mean()
        else:
            sim = (replays <= goals).mean()
        assert luck.luck_chance(goals, xg_per_match.sum()) == pytest.approx(sim, abs=0.005)
    assert np.isnan(luck.luck_chance(1, 0.0))


def test_expected_count_beyond_two_matches_a_simulation():
    rng = np.random.default_rng(3)
    lam = rng.uniform(0.05, 8.0, size=400)
    draws = rng.poisson(lam, size=(2000, len(lam)))
    score = (draws - lam) / np.sqrt(lam)
    sim = (np.abs(score) > 2).sum(axis=1).mean()
    assert luck.expected_beyond_two(lam) == pytest.approx(sim, rel=0.03)


def test_points_variance():
    assert luck.points_variance([0.0, 2.0]) == pytest.approx([0.0, luck.POINTS_VAR_A * 2 + luck.POINTS_VAR_B * 4])


def stats(rows):
    return pd.DataFrame(rows, columns=["player_id", "gameweek", "minutes", "goals", "xg", "assists", "xa"])


def test_expected_assists_use_the_seasons_assists_per_xa():
    s = stats([(1, 1, 90, 0, 0.5, 2, 1.0), (2, 1, 90, 0, 0.1, 1, 0.5), (3, 1, 0, 0, None, 0, None)])
    assert luck.assists_per_xa(s) == pytest.approx(2.0)
    t = luck.season_stats(s)
    assert list(t.index) == [1, 2]  # player 3 has no minutes
    assert t.loc[1, "expected_assists"] == pytest.approx(2.0) and t.loc[2, "expected_assists"] == pytest.approx(1.0)


def test_luck_table_rows_and_points():
    s = stats([(1, 1, 90, 2, 0.5, 0, 0.2), (1, 2, 90, 1, 0.5, 0, 0.2), (2, 1, 20, 0, 0.1, 1, 0.1),
               (3, 1, 0, 0, 0.0, 0, 0.0)])
    err = pd.DataFrame({"record": "live", "variant": "main", "season": "2026-27", "gameweek": [1, 2],
                        "player_id": [1, 1], "name": "A", "position": "FWD", "projected": [4.0, 4.0],
                        "actual": [13.0, 9.0], **{c: [1.0, 2.0] for c in metrics.GAP_COLUMNS}})
    t = luck.table(err, {"2026-27": s}, "live", ["main"])
    assert list(t.columns) == list(luck.COLUMNS)
    assert sorted(t["player_id"]) == [1, 2]  # player 3 has no minutes
    p1 = t.set_index("player_id").loc[1]
    assert p1["goals"] == 3 and p1["xg"] == 1.0 and p1["goals_gap"] == 2.0 and p1["goals_luck"] == 2.0
    assert p1["goals_chance"] == pytest.approx(1 - math.exp(-1) * (1 + 1 + 0.5))  # P(N >= 3), N ~ Poisson(1)
    assert p1["points"] == 22 and p1["projected"] == 8 and p1["gameweeks"] == 2 and p1["points_gap"] == 14
    assert p1["points_luck"] == pytest.approx(14 / np.sqrt(2 * luck.points_variance(4.0)))
    assert p1["gap_finishing"] == 3.0 and p1["name"] == "A"
    p2 = t.set_index("player_id").loc[2]
    assert pd.isna(p2["points"]) and pd.isna(p2["gameweeks"])  # no scored gameweek: the points part is empty


def test_repeat_test_finds_luck_and_skill():
    rng = np.random.default_rng(11)
    # Luck only: every player has 0.4 xG per match and finishes as well as his xG.
    rows = [(pid, gw, 90, rng.poisson(0.4), 0.4, 0, 0.1) for pid in range(300) for gw in range(1, 39)]
    r = luck.repeat_test(pd.DataFrame(columns=["variant", "season"]), {"x": stats(rows)}, "main")
    assert abs(r.set_index("gap").loc["goals", "share"]) < 0.25
    # Skill: half of the players score 60% more than their xG, in both halves.
    rows = [(pid, gw, 90, rng.poisson(0.4 * (1.0 if pid < 150 else 1.6)), 0.4, 0, 0.1)
            for pid in range(300) for gw in range(1, 39)]
    r = luck.repeat_test(pd.DataFrame(columns=["variant", "season"]), {"x": stats(rows)}, "main")
    assert r.set_index("gap").loc["goals", "share"] > 0.5
    assert r.set_index("gap").loc["points", "players"] == 0  # no errors given
