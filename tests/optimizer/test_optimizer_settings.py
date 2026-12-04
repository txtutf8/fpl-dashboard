"""Step 6a: the optimizer's settings in config/optimizer.json (src/fpl/optimizer/settings.py)."""

import json

import pytest

from src.fpl.model.points import ranges
from src.fpl.optimizer import settings as S

GOOD = {"horizon": 6, "draws": 2000, "seed": 20261130, "min_share": 0.7, "min_gain": 1.0, "fpl_min_gain": 1.0,
        "start_gameweek": None,  # step 6a.1: the model team's two settings
        "beam": 20, "singles": 30, "pair_pool": 12, "max_moves": 2, "hit_min_share": 0.8, "hit_min_gain": 2.0,  # 6b
        "chip_min_share": 0.7, "chip_min_gain": 2.0, "wildcard_min_share": 0.8, "wildcard_min_gain": 6.0}  # 6b.1


def test_the_start_values_in_the_file():
    s = S.load()
    assert s.to_dict() == GOOD
    assert s.draws == ranges.DRAWS and s.seed == ranges.SEED  # step 3d.1's number of draws and its seed


@pytest.mark.parametrize("change", [
    {"horizon": None},  # missing
    {"risk_mode": "chase"},  # unknown
    {"horizon": 0}, {"horizon": 39}, {"horizon": 6.5}, {"draws": 5}, {"seed": True}, {"min_share": 1.2},
    {"min_gain": -1},
    {"fpl_min_gain": -0.5}, {"start_gameweek": 0}, {"start_gameweek": 39}, {"start_gameweek": 14.0},  # step 6a.1
    {"beam": 0}, {"singles": 0}, {"max_moves": 0}, {"max_moves": 4}, {"pair_pool": 1}, {"hit_min_share": 1.5},
    {"hit_min_gain": -2}, {"beam": 2.0},  # step 6b
    {"chip_min_share": 1.1}, {"chip_min_gain": -1}, {"wildcard_min_share": -0.1}, {"wildcard_min_gain": -6},  # 6b.1
])
def test_a_bad_file_is_refused(tmp_path, change):
    values = {**GOOD, **change}
    values = {k: v for k, v in values.items() if v is not None or k == "start_gameweek"}
    path = tmp_path / "optimizer.json"
    path.write_text(json.dumps(values))
    with pytest.raises(ValueError):
        S.load(path)


def test_the_about_line_is_allowed(tmp_path):
    path = tmp_path / "optimizer.json"
    path.write_text(json.dumps({"about": "text", **GOOD}))
    assert S.load(path).horizon == 6


def test_step_6a_1_settings_must_be_in_the_file(tmp_path):
    """start_gameweek null is a value (the first deadline the save job reaches); a missing key is refused."""
    path = tmp_path / "optimizer.json"
    path.write_text(json.dumps({**GOOD, "start_gameweek": 15}))
    assert S.load(path).start_gameweek == 15
    for name in ("fpl_min_gain", "start_gameweek"):
        path.write_text(json.dumps({k: v for k, v in GOOD.items() if k != name}))
        with pytest.raises(ValueError, match=name):
            S.load(path)


def test_step_6b_settings_must_be_in_the_file(tmp_path):
    """Step 6b: the plan's search and its hit margin. Every key must be in the file; 3 moves a week is allowed."""
    path = tmp_path / "optimizer.json"
    path.write_text(json.dumps({**GOOD, "max_moves": 3}))
    assert S.load(path).max_moves == 3
    for name in ("beam", "singles", "pair_pool", "max_moves", "hit_min_share", "hit_min_gain"):
        path.write_text(json.dumps({k: v for k, v in GOOD.items() if k != name}))
        with pytest.raises(ValueError, match=name):
            S.load(path)


def test_step_6b_1_settings_must_be_in_the_file(tmp_path):
    """Step 6b.1: the chips' margin against waiting. Every key must be in the file."""
    path = tmp_path / "optimizer.json"
    for name in ("chip_min_share", "chip_min_gain", "wildcard_min_share", "wildcard_min_gain"):
        path.write_text(json.dumps({k: v for k, v in GOOD.items() if k != name}))
        with pytest.raises(ValueError, match=name):
            S.load(path)
