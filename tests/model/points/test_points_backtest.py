"""Step 3d: the back-test's measures and FPL's projection (backtest.py), on hand-made rows."""

import gzip

import numpy as np
import pandas as pd
import pytest

import fake_points as fake
from src.fpl.model.points import backtest


def rows(projected, real, fpl=None, season="2024-25", positions=None):
    n = len(projected)
    return pd.DataFrame({"season": season, "player_id": range(1, n + 1), "gameweek": 5,
                         "position": positions or ["MID"] * n, "xpts": projected, "real_points": real,
                         "fpl": fpl if fpl is not None else [np.nan] * n, "baseline": [1.0] * n})


def test_errors():
    e = backtest.errors(rows([1.0, 3.0], [2.0, 0.0]))
    assert e == {"rows": 2, "mae": 2.0, "rmse": pytest.approx(np.sqrt(5)), "bias": 1.0}


def test_compare_uses_the_same_rows_for_each_method():
    bt = rows([1.0, 3.0, 2.0], [2.0, 0.0, 2.0], fpl=[2.0, np.nan, 2.0])
    c = backtest.compare(bt, ("xpts", "fpl")).set_index("method")
    assert c.loc["xpts", "rows"] == c.loc["fpl", "rows"] == 2
    assert c.loc["fpl", "mae"] == 0.0


def test_calibration_groups_and_the_range_rule():
    n = 200
    good = rows([3.0] * n, [3.0 + (i % 3 - 1) for i in range(n)])
    cal = backtest.calibration(good).set_index("group")
    assert cal.loc["2–4", "rows"] == n and cal.loc["2–4", "inside"]
    assert cal.loc["0–2", "inside"] is None  # too few rows to judge
    bad = rows([3.0] * n, [7.0 + (i % 3 - 1) for i in range(n)])
    assert backtest.calibration(bad).set_index("group").loc["2–4", "inside"] is False


def test_season_average_uses_only_earlier_gameweeks():
    truth = pd.DataFrame({"player_id": [1, 1, 1, 2], "gameweek": [1, 2, 3, 3], "n_fixtures": [1, 1, 1, 1],
                          "total_points": [2, 6, 100, 5]})
    target = pd.DataFrame({"player_id": [1, 1, 2], "gameweek": [1, 3, 3]})
    base = backtest.season_average(target, truth)
    assert list(base) == [0.0, 4.0, 0.0]  # GW1: no match yet; GW3: (2 + 6) / 2; player 2: none before GW3


def test_this_seasons_fpl_projection_comes_from_the_list_before_the_deadline(monkeypatch):
    from src.fpl import load
    early = fake.player_list(fake.deadline(3) - pd.Timedelta(days=2)).assign(ep_next=1.0)
    late = fake.player_list(fake.deadline(3) - pd.Timedelta(hours=1)).assign(ep_next=3.0)
    after = fake.player_list(fake.deadline(3) + pd.Timedelta(hours=1)).assign(ep_next=9.0)  # this is for GW4
    lists = pd.concat([early, late, after], ignore_index=True)
    monkeypatch.setattr(load, "players", lambda as_of=None, data_dir=None: lists)
    monkeypatch.setattr(load, "gameweeks", lambda as_of=None, data_dir=None: fake.gameweeks())
    target = pd.DataFrame({"player_id": [13, 13, 13], "gameweek": [2, 3, 4]})
    out = backtest.fpl_projection(None, target)
    assert np.isnan(out["fpl"].iloc[0])  # no list between the GW1 and GW2 deadlines
    assert out["fpl"].iloc[1] == 3.0 and out["fpl"].iloc[2] == 9.0
    assert out["fpl_same_gw"].isna().all()


def test_past_seasons_use_the_number_saved_for_the_previous_gameweek(monkeypatch, tmp_path):
    from src.fpl import past
    folder = tmp_path / "past" / "2024-25"
    folder.mkdir(parents=True)
    raw = pd.DataFrame({"element": [7, 8, 7, 8, 7, 8], "fixture": [1, 2, 3, 4, 5, 6],
                        "xP": [2.0, 0.5, 0.0, 0.0, 4.0, 1.0]})  # GW2: every player 0 = not saved
    with gzip.open(folder / "merged_gw.csv.gz", "wt") as fh:
        raw.to_csv(fh, index=False)
    fx = pd.DataFrame({"fixture_id": [1, 2, 3, 4, 5, 6], "gameweek": [1, 1, 2, 2, 3, 3]})
    monkeypatch.setattr(past, "fixtures", lambda season=None, as_of=None, data_dir=None: fx)
    target = pd.DataFrame({"player_id": [7, 7, 8], "gameweek": [2, 3, 2]})
    out = backtest.fpl_projection("2024-25", target, tmp_path)
    assert list(out["fpl"].fillna(-1)) == [2.0, -1, 0.5]  # GW3's fair number is GW2's: not saved
    assert list(out["fpl_same_gw"].fillna(-1)) == [-1, 4.0, -1]


def test_look_ahead_measures():
    rng = np.random.default_rng(1)
    n = 400
    real = rng.poisson(2.0, size=(n, 2)).astype(float)
    bt = pd.DataFrame({"season": "2024-25", "player_id": np.repeat(np.arange(n), 2), "gameweek": np.tile([1, 2], n),
                       "real_points": real.ravel(), "xpts": 2.0 + rng.normal(0, 0.1, 2 * n)})
    bt["fpl_same_gw"] = bt["real_points"] + rng.normal(0, 0.5, 2 * n)  # knows the result
    la = backtest.look_ahead(bt)
    assert la["rows"] == n and la["source_this"] > 0.9 and abs(la["source_next"]) < 0.2


def test_parts_table_and_by_position():
    bt = rows([1.0, 2.0], [1.0, 4.0], positions=["DEF", "FWD"])
    for c in backtest.ACTUAL_PARTS:
        bt[c], bt[f"real_{c}"] = 0.5, 0.25
    parts = backtest.parts_table(bt).set_index("part")
    assert parts.loc["pts_goals", "ratio"] == 2.0
    pos = backtest.by_position(bt, ("xpts",)).set_index("position")
    assert pos.loc["FWD", "xpts_bias"] == -2.0 and pos.loc["GK", "rows"] == 0


def test_last_gameweek_stops_the_season_back_test(monkeypatch):
    """Step 11a: last_gameweek limits the gameweeks that steps 3a and 3b's back-tests make. None: every gameweek."""
    from dataclasses import dataclass

    from src.fpl.model.minutes import backtest as mb
    from src.fpl.model.rates import backtest as rb
    from src.fpl.model.teams import backtest as tb

    @dataclass
    class Season:
        gameweeks: list

    seen = {}
    monkeypatch.setattr(tb, "this_season", lambda data_dir: Season(list(range(1, 39))))
    monkeypatch.setattr(mb, "this_season", lambda data_dir: Season(list(range(1, 39))))
    monkeypatch.setattr(rb, "this_season", lambda data_dir: None)
    monkeypatch.setattr(backtest.load, "player_gameweeks", lambda *a, **k: pd.DataFrame())
    sides = pd.DataFrame({c: [1] for c in ("gameweek", "fixture_id", "team_id", "opponent_id", "home", "goals_pred",
                                           "conceded_pred", "cs_prob")})
    monkeypatch.setattr(tb, "run", lambda season, first, data_dir: seen.update(teams=season.gameweeks) or sides)
    monkeypatch.setattr(mb, "run", lambda season, *a, **k: seen.update(minutes=season.gameweeks) or pd.DataFrame())
    assert backtest.season_inputs(None, last_gameweek=12).empty
    assert seen == {"teams": list(range(1, 13)), "minutes": list(range(1, 13))}
    backtest.season_inputs(None)
    assert seen == {"teams": list(range(1, 39)), "minutes": list(range(1, 39))}
