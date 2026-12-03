"""Step 6a: the optimizer's settings in config/optimizer.json (src/fpl/optimizer/settings.py)."""

import json

import pytest

from src.fpl.model.points import ranges
from src.fpl.optimizer import settings as S

GOOD = {"horizon": 6, "draws": 2000, "seed": 20261130, "min_share": 0.7, "min_gain": 1.0}


def test_the_start_values_in_the_file():
    s = S.load()
    assert s.to_dict() == GOOD
    assert s.draws == ranges.DRAWS and s.seed == ranges.SEED  # step 3d.1's number of draws and its seed


@pytest.mark.parametrize("change", [
    {"horizon": None},  # missing
    {"risk_mode": "chase"},  # unknown
    {"horizon": 0}, {"horizon": 39}, {"horizon": 6.5}, {"draws": 5}, {"seed": True}, {"min_share": 1.2},
    {"min_gain": -1},
])
def test_a_bad_file_is_refused(tmp_path, change):
    values = {**GOOD, **change}
    values = {k: v for k, v in values.items() if v is not None}
    path = tmp_path / "optimizer.json"
    path.write_text(json.dumps(values))
    with pytest.raises(ValueError):
        S.load(path)


def test_the_about_line_is_allowed(tmp_path):
    path = tmp_path / "optimizer.json"
    path.write_text(json.dumps({"about": "text", **GOOD}))
    assert S.load(path).horizon == 6
