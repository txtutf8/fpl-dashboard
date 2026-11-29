"""Step 3d: FPL's scoring rules (scoring.py)."""

import math

import numpy as np
import pandas as pd
import pytest

from src.fpl.model.points import scoring

STAT_DEFAULTS = dict(minutes=90, goals=0, assists=0, clean_sheets=0, goals_conceded=0, saves=0, penalties_saved=0,
                     penalties_missed=0, yellow_cards=0, red_cards=0, own_goals=0, bonus=0, defensive_contribution=0)


def score(position, **stats):
    row = pd.DataFrame([{**STAT_DEFAULTS, **stats, "position": position}])
    return scoring.actual_parts(row).iloc[0]


def test_appearance_points_jump_at_60_minutes():
    assert score("MID", minutes=0)["points"] == 0
    assert score("MID", minutes=59)["points"] == 1
    assert score("MID", minutes=60)["points"] == 2


def test_goal_points_per_position():
    assert [score(p, goals=1)["pts_goals"] for p in ("GK", "DEF", "MID", "FWD")] == [10, 6, 5, 4]


def test_clean_sheet_points_per_position():
    assert [score(p, clean_sheets=1)["pts_clean_sheet"] for p in ("GK", "DEF", "MID", "FWD")] == [4, 4, 1, 0]


def test_goals_conceded_counts_at_any_minutes():
    # FPL's real data: a defender who comes on and sees 2 goals loses a point (not only at 60+ minutes).
    sub = score("DEF", minutes=20, goals_conceded=2)
    assert sub["pts_deductions"] == -1 and sub["points"] == 0
    assert score("GK", goals_conceded=5)["pts_deductions"] == -2
    assert score("MID", goals_conceded=4)["pts_deductions"] == 0


def test_saves_cards_own_goals_penalties():
    gk = score("GK", saves=7, penalties_saved=1)
    assert gk["pts_saves"] == 2 + 5
    bad = score("FWD", yellow_cards=1, red_cards=1, own_goals=1, penalties_missed=1)
    assert bad["pts_deductions"] == -1 - 3 - 2 - 2


def test_defensive_contribution_threshold_per_position():
    assert score("DEF", defensive_contribution=10)["pts_defensive"] == 2
    assert score("DEF", defensive_contribution=9)["pts_defensive"] == 0
    assert score("MID", defensive_contribution=11)["pts_defensive"] == 0
    assert score("FWD", defensive_contribution=12)["pts_defensive"] == 2
    assert score("GK", defensive_contribution=30)["pts_defensive"] == 0


def test_parts_add_up_to_points():
    row = score("DEF", goals=1, assists=1, clean_sheets=1, bonus=3, defensive_contribution=11, yellow_cards=1)
    assert row["points"] == 2 + 6 + 3 + 4 + 3 + 2 - 1


@pytest.mark.parametrize("lam", [0.0, 0.3, 1.0, 2.4, 5.0])
def test_poisson_floor_mean_matches_the_closed_form_for_pairs(lam):
    closed = (lam - (1 - math.exp(-2 * lam)) / 2) / 2  # E[floor(N / 2)]
    assert scoring.poisson_floor_mean(lam, 2) == pytest.approx(closed, abs=1e-12)


def test_poisson_floor_mean_for_three_by_direct_sum():
    lam = 2.97
    direct = sum((n // 3) * math.exp(-lam) * lam ** n / math.factorial(n) for n in range(60))
    assert scoring.poisson_floor_mean(np.array([lam]), 3)[0] == pytest.approx(direct, abs=1e-12)


FPL_RULES = {  # FPL's game_config.scoring on 29 Nov 2026 (the keys the engine uses, and some zero keys)
    "long_play": 2, "short_play": 1, "goals_conceded": {"DEF": -1, "FWD": 0, "GKP": -1, "MID": 0}, "saves": 1,
    "goals_scored": {"DEF": 6, "FWD": 4, "GKP": 10, "MID": 5}, "assists": 3,
    "clean_sheets": {"DEF": 4, "FWD": 0, "GKP": 4, "MID": 1}, "penalties_saved": 5, "penalties_missed": -2,
    "yellow_cards": -1, "red_cards": -3, "own_goals": -2, "bonus": 1, "bps": 0, "special_multiplier": 1,
    "defensive_contribution": {"DEF": 2, "FWD": 2, "GKP": 0, "MID": 2}, "tackles": 0,
    "mng_win": {"DEF": 0, "FWD": 0, "GKP": 0, "MID": 0},
}


def test_rules_equal_fpls_own_settings():
    assert scoring.compare_with_fpl(FPL_RULES) == []


def test_a_changed_rule_is_reported():
    changed = {**FPL_RULES, "goals_scored": {**FPL_RULES["goals_scored"], "MID": 6}, "mng_win": {"MID": 3}}
    diffs = scoring.compare_with_fpl(changed)
    assert any("goals_scored (MID)" in d for d in diffs)
    assert any("mng_win" in d for d in diffs)
