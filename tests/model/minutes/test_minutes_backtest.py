import numpy as np
import pandas as pd
import pytest

from fake_minutes import build, deadline, install, install_past, past_season
from src.fpl.model import minutes
from src.fpl.model.minutes import backtest, model, tune


@pytest.fixture
def season(monkeypatch):
    return install(monkeypatch, build())


@pytest.fixture
def bt(season):
    return backtest.backtest()


def test_one_row_per_player_match_from_gw5(bt):
    assert set(bt["gameweek"]) == set(range(5, 17)) and (bt["horizon"] == 0).all()
    assert len(bt) == 20 * 12 and not bt.duplicated(["player_id", "gameweek"]).any()
    assert np.allclose(bt[model.PROB_COLUMNS].sum(axis=1), 1)


def test_each_gameweek_uses_only_earlier_gameweeks(bt, season):
    assert (bt["newest"] == bt["made_for"] - 1).all()
    asked = {as_of for name, as_of in season.calls if name == "player_gameweeks" and as_of is not None}
    assert asked == {deadline(gw) for gw in range(5, 17)}


def test_backtest_chances_match_the_public_table(bt, season):
    # The public table adds FPL's flags. A list with no flags gives the same chances as the back-test.
    from fake_minutes import player_list, LIST_SAVED
    season.tables["players"] = player_list(LIST_SAVED, flags={})
    mp = minutes.minute_probs(as_of=deadline(12))
    pub = mp[mp.gameweek == 12].set_index("player_id")[model.PROB_COLUMNS]
    own = bt[bt.gameweek == 12].set_index("player_id")[model.PROB_COLUMNS]
    pd.testing.assert_frame_equal(pub.sort_index(), own.sort_index(), check_dtype=False, check_names=False,
                                  check_index_type=False)


def test_baseline_and_real_minutes(bt):
    row = bt[(bt.player_id == 12) & (bt.gameweek == 10)].iloc[0]  # club 1's sub: 0 minutes in GW10, 25 in GW9
    assert row["bucket"] == 0 and row["minutes"] == 0 and row["base_bucket"] == 1 and row["base_minutes"] == 25
    rot = bt[(bt.player_id == 13) & (bt.gameweek == 7)].iloc[0]  # rotation: 90 in odd gameweeks
    assert rot["bucket"] == 3 and rot["base_bucket"] == 0


def test_a_gameweek_not_played_yet_makes_no_history(season):
    """Step 11a: with results up to GW11, GW12 to GW16 have no target row. Their history is not made (the slow part),
    and the rows of GW5 to GW11 do not change."""
    full = backtest.backtest()
    pg = season.tables["player_gameweeks"]
    season.tables["player_gameweeks"] = pg[pg["gameweek"] <= 11].reset_index(drop=True)
    season.calls.clear()
    out = backtest.backtest()
    asked = {as_of for name, as_of in season.calls if name == "player_gameweeks" and as_of is not None}
    assert asked == {deadline(gw) for gw in range(5, 12)}
    pd.testing.assert_frame_equal(out, full[full["gameweek"] <= 11].reset_index(drop=True))


def test_horizons_predict_later_gameweeks(season):
    out = backtest.run(backtest.this_season(), model.load_formula(), first_gameweek=10, horizons=(0, 3))
    far = out[out.horizon == 3]
    assert set(far["made_for"]) == {10, 11, 12, 13} and (far["gameweek"] == far["made_for"] + 3).all()
    assert (far["newest"] < far["made_for"]).all()


def test_rps():
    p = np.array([[1, 0, 0, 0], [1, 0, 0, 0], [0.5, 0, 0, 0.5]], dtype=float)
    assert list(backtest.rps(p, np.array([0, 3, 3]))) == pytest.approx([0, 1, 0.25])


def test_errors_judge_model_and_baseline_on_the_same_rows():
    bt = pd.DataFrame({"p_0": [0.9, 0.1, 0.5], "p_1_59": [0.1, 0.1, 0.5], "p_60_89": [0, 0.1, 0], "p_90": [0, 0.7, 0],
                       "expected_minutes": [2.5, 70, 12], "minutes": [0, 90, 20], "bucket": [0, 3, 1],
                       "base_bucket": [0, 0, np.nan], "base_minutes": [0, 0, np.nan]})
    e = backtest.errors(bt)
    assert e.at["model", "n"] == 2 and e.at["baseline", "n"] == 2
    assert e.at["baseline", "rps"] == pytest.approx(0.5) and e.at["baseline", "minutes_rmse"] == pytest.approx(90 / np.sqrt(2))
    assert e.at["model", "rps"] < e.at["baseline", "rps"]


def test_calibration_groups_and_ranges():
    rng = np.random.default_rng(1)
    chance = rng.uniform(0, 1, 20000)
    happened = rng.uniform(0, 1, 20000) < chance  # a perfect forecast of 90 minutes
    bt = pd.DataFrame({"p_0": 1 - chance, "p_1_59": 0.0, "p_60_89": 0.0, "p_90": chance, "bucket": np.where(happened, 3, 0)})
    cal = backtest.calibration(bt, "90")
    assert list(cal["group"])[:2] == ["0–10%", "10–20%"] and cal["matches"].sum() == 20000
    assert ((cal["real"] >= cal["low"]) & (cal["real"] <= cal["high"])).all()
    small = backtest.calibration(bt.iloc[:30], "90").dropna()
    assert (small["high"] - small["low"] > 0.1).all()  # few rows: the range widens by chance
    assert (small["low"] >= 0).all() and (small["high"] <= 1).all()
    assert backtest.calibration(bt, "60+")["matches"].sum() == 20000


def test_past_seasons_and_tuning(monkeypatch):
    install_past(monkeypatch, {s: past_season(s) for s in ("2023-24", "2024-25", "2025-26")})
    assert backtest.training_seasons() == ["2024-25", "2025-26"]
    rows = tune.training_rows(horizons=(0, 2))
    assert set(rows["season"]) == {"2024-25", "2025-26"} and set(rows["horizon"]) == {0, 2}
    assert (rows.loc[rows.made_for == 1, "matches"] > 0).all()  # GW1 uses last season
    table = tune.new_player_table(rows)
    w = tune.fit(rows, tune.PARTS, table)
    assert w.shape == (len(model.DESIGN), 3)
    assert tune.fit(rows, (), table).shape == (len(model.ROLE_FEATURES) * 2 + 2, 3)  # step 3b's inputs
    both = tune.both_rows(horizons=(0, 2))
    assert both[True][["key", "gameweek"]].equals(both[False][["key", "gameweek"]])
    preds = tune.run_all(both)
    assert set(preds) == set(tune.VARIANTS)
    by_h = tune.by_horizon(preds, rows)
    assert list(by_h["horizon"]) == [0, 2] and (by_h["3b.2"] < by_h["baseline"]).all()
    assert len(tune.group_calibration(preds)) == 4 and len(tune.keeper_sum_table(preds)) == 2
    groups = tune.groups(preds, rows)
    assert set(groups["group"]) >= {"All rows", "In an absence at the deadline"}
    assert np.isclose(groups.loc[groups.group == "All rows", "rows"].sum(), len(rows) + (rows.horizon == 0).sum())
