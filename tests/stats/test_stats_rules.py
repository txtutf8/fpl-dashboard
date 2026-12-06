"""Step 4.4: FPL's scoring rules and deserved points (src/fpl/stats/rules.py), on hand-made matches.
No test reads the real data/ folder."""

import ast
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import fake_stats as fake
from src.fpl.stats import rules

RULES = rules.Scoring(values=rules._ours(fake.SCORING), source="hand-made")


def floor_half(lam: float) -> float:
    """E[floor(N / 2)] for N Poisson(lam), summed by hand."""
    return sum((n // 2) * math.exp(-lam) * lam ** n / math.factorial(n) for n in range(60))


def one(row: dict, per_xa: float = 1.4) -> pd.Series:
    src = fake.source_of([row])
    return rules.deserved(src.rows, RULES, per_xa).iloc[0]


# ---------- deserved points: the step file's rule 1 ----------

def test_a_forward_with_a_lucky_goal():
    """1 goal from 0.3 xG, no assist from 0.2 xA, 2 bonus: FPL gives 2 + 4 + 2 = 8."""
    d = one({"position": "FWD", "minutes": 90, "goals": 1, "xg": 0.3, "xa": 0.2, "xgc": 1.2, "goals_conceded": 1,
             "bonus": 2, "total_points": 8})
    assert d["real_points_no_bonus"] == 6
    assert d["deserved_base"] == pytest.approx(6 - 4 + 0.3 * 4)
    assert d["deserved_points"] == pytest.approx(3.2 + 0.2 * 1.4 * 3)


def test_a_defender_clean_sheet_and_assist_become_chances():
    """Assist, clean sheet, a yellow card and 1 bonus: FPL gives 2 + 3 + 4 - 1 + 1 = 9."""
    d = one({"position": "DEF", "minutes": 90, "assists": 1, "xg": 0.1, "xa": 0.4, "clean_sheets": 1, "xgc": 0.7,
             "yellow_cards": 1, "bonus": 1, "total_points": 9})
    real_no_bonus = 8
    want = real_no_bonus - (3 + 4) + 0.1 * 6 + math.exp(-0.7) * 4 - floor_half(0.7) + 0.4 * 1.4 * 3
    assert d["deserved_points"] == pytest.approx(want)


def test_under_60_minutes_no_clean_sheet_but_goals_conceded_count():
    """A defender on for 45 minutes who sees 2 goals: -1 (FPL counts it at any minutes); no clean-sheet chance."""
    d = one({"position": "DEF", "minutes": 45, "goals_conceded": 2, "xgc": 0.9, "total_points": 0})
    assert d["deserved_points"] == pytest.approx(0 - (-1) - floor_half(0.9))


def test_a_midfielder_clean_sheet_is_one_point_and_no_deduction():
    d = one({"position": "MID", "minutes": 90, "clean_sheets": 1, "xgc": 0.5, "goals_conceded": 0,
             "total_points": 3})
    assert d["deserved_points"] == pytest.approx(3 - 1 + math.exp(-0.5) * 1)


def test_a_keeper_goal_is_worth_ten_points_a_goal():
    d = one({"position": "GK", "minutes": 90, "xg": 0.05, "xgc": 2.0, "goals_conceded": 2, "saves": 4,
             "total_points": 2 - 1 + 1})
    assert d["deserved_points"] == pytest.approx(2 - (-1) + 0.05 * 10 + math.exp(-2.0) * 4 - floor_half(2.0))


def test_the_bonus_is_left_out_and_kept_in_its_own_column():
    src = fake.source_of([{"position": "FWD", "minutes": 90, "goals": 2, "xg": 2.0, "bonus": 3, "total_points": 13}])
    d = rules.deserved(src.rows, RULES, 1.4).iloc[0]
    assert d["real_points_no_bonus"] == 10
    assert d["deserved_points"] == pytest.approx(10 - 8 + 8)


def test_appearance_saves_defence_and_cards_stay_real():
    """Only goals, assists, clean sheets and goals conceded change: the rest of FPL's points stay."""
    d = one({"position": "DEF", "minutes": 90, "defensive_contribution": 11, "yellow_cards": 1, "xgc": 0.3,
             "goals_conceded": 1, "total_points": 2 + 2 - 1})
    assert d["deserved_points"] == pytest.approx(3 + math.exp(-0.3) * 4 - floor_half(0.3))
    d = one({"position": "DEF", "minutes": 90, "defensive_contribution": 11, "yellow_cards": 1, "xgc": 0.0,
             "clean_sheets": 1, "total_points": 2 + 2 - 1 + 4})
    assert d["deserved_points"] == pytest.approx(2 + 2 - 1 + 4)


def test_a_double_gameweek_has_no_deserved_points():
    d = one({"position": "FWD", "minutes": 180, "n_fixtures": 2, "fixture_id": None, "goals": 1, "xg": 0.8,
             "total_points": 8, "bonus": 1})
    assert np.isnan(d["deserved_points"])
    assert d["real_points_no_bonus"] == 7  # linear: still given


@pytest.mark.parametrize("missing", ["xg", "xa", "xgc"])
def test_no_xg_means_no_deserved_points(missing):
    """2022/23 before GW16: FPL had no xG yet. Not filled in."""
    d = one({"position": "MID", "minutes": 90, "xg": 0.1, "xa": 0.1, "xgc": 0.1, missing: None, "total_points": 2})
    assert np.isnan(d["deserved_points"])


def test_no_position_means_no_deserved_points():
    assert np.isnan(one({"position": None, "minutes": 90, "total_points": 2})["deserved_points"])


def test_no_settings_gives_empty_columns():
    src = fake.source_of([{"minutes": 90, "total_points": 2}])
    d = rules.deserved(src.rows, None, 1.4)
    assert d.isna().all().all()


def test_assists_per_xa_uses_rows_with_xa_only():
    src = fake.source_of([{"assists": 2, "xa": 1.0}, {"assists": 1, "xa": 0.5, "gameweek": 2},
                          {"assists": 5, "xa": None, "gameweek": 3}])
    assert rules.assists_per_xa(src.rows) == pytest.approx(3 / 1.5)
    assert np.isnan(rules.assists_per_xa(fake.source_of([{"xa": None}]).rows))


def test_poisson_floor_mean_matches_the_hand_sum():
    for lam in (0.0, 0.3, 1.0, 2.5):
        assert rules.poisson_floor_mean([lam], 2)[0] == pytest.approx(floor_half(lam))


# ---------- FPL's points from the settings (the check's second source) ----------

@pytest.mark.parametrize("row, points", [
    ({"position": "DEF", "minutes": 90, "defensive_contribution": 10}, 4),  # 10 CBIT: +2
    ({"position": "DEF", "minutes": 90, "defensive_contribution": 9}, 2),
    ({"position": "MID", "minutes": 90, "defensive_contribution": 12}, 4),  # 12 CBIRT: +2
    ({"position": "FWD", "minutes": 30, "defensive_contribution": 11}, 1),
    ({"position": "GK", "minutes": 90, "saves": 5, "defensive_contribution": 20}, 3),  # 1 per 3 saves; GK no DC
    ({"position": "GK", "minutes": 90, "goals_conceded": 3, "penalties_saved": 1}, 2 - 1 + 5),
    ({"position": "MID", "minutes": 59, "goals": 1, "assists": 1, "red_cards": 1}, 1 + 5 + 3 - 3),
    ({"position": "FWD", "minutes": 90, "own_goals": 1, "penalties_missed": 1, "bonus": 2}, 2 - 2 - 2 + 2),
])
def test_fpl_points_follow_fpl_rules(row, points):
    src = fake.source_of([row])
    assert rules.fpl_points(src.rows, RULES)[0] == points


# ---------- reading FPL's settings from a deadline copy ----------

def _copy(data_dir: Path, gw: int, saved_at: str, scoring: dict) -> None:
    snap = data_dir / "deadlines" / f"gw{gw:02d}"
    fake.gz(snap / "bootstrap.json.gz", {"elements": [], "game_config": {"scoring": scoring}})
    fake.gz(snap / "fixtures.json.gz", [])
    (snap / "meta.json").write_text(json.dumps({"gameweek": gw, "deadline_time": saved_at, "saved_at": saved_at}))


def test_scoring_comes_from_the_newest_copy_at_as_of_else_the_oldest(tmp_path):
    d = fake.build_this(tmp_path / "data")  # GW7's copy, saved 2 hours before its deadline
    _copy(d, 6, "2026-09-18T15:00:00Z", {**fake.SCORING, "assists": 4})
    assert rules.scoring(None, d).values["assists"] == 3
    assert "GW7" in rules.scoring(None, d).source
    assert rules.scoring(fake.deadline(7) - pd.Timedelta(hours=1), d).values["assists"] == 3
    between = rules.scoring("2026-09-20T00:00:00Z", d)
    assert between.values["assists"] == 4 and "GW6" in between.source and "newest" in between.source
    early = rules.scoring(fake.deadline(1), d)  # no copy saved yet: the oldest
    assert early.values["assists"] == 4 and "oldest" in early.source


def test_scoring_uses_our_position_names(tmp_path):
    d = fake.build_this(tmp_path / "data")
    s = rules.scoring(None, d)
    assert s.values["goals_scored"] == {"DEF": 6, "FWD": 4, "GK": 10, "MID": 5}


def test_no_copy_or_a_missing_rule_gives_none(tmp_path):
    assert rules.scoring(None, fake.build_this(tmp_path / "a", copy=False)) is None
    broken = {k: v for k, v in fake.SCORING.items() if k != "clean_sheets"}
    assert rules.scoring(None, fake.build_this(tmp_path / "b", scoring=broken)) is None


def test_no_step_3d_code():
    """The step file's rule: FPL's own settings, and no import of step 3d's code (or any model code)."""
    root = Path(__file__).resolve().parents[2] / "src" / "fpl" / "stats"
    for path in root.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith("src.fpl.model"), path.name
                assert not node.module.startswith("src.fpl.record"), path.name
            if isinstance(node, ast.Import):
                assert not any(a.name.startswith("src.fpl.model") for a in node.names), path.name
