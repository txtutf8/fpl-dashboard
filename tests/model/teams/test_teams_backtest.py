import numpy as np
import pandas as pd
import pytest

from fake_tables import START, build, install, install_past, past_season
from src.fpl.model import teams
from src.fpl.model.teams import backtest, tune


@pytest.fixture
def fake(monkeypatch):
    return install(monkeypatch, build())


def test_one_row_per_club_per_match(fake):
    bt = backtest.backtest()
    # No past season is saved, so GW1 has no start ratings and no prediction. GW2 on has.
    assert sorted(bt.gameweek.unique()) == list(range(2, 13))
    assert len(bt) == 11 * 2 * 2  # 11 gameweeks x 2 matches x 2 clubs
    assert (bt.groupby("fixture_id").home.sum() == 1).all()
    assert sorted(backtest.backtest(first_gameweek=5).gameweek.unique()) == list(range(5, 13))


def test_each_gameweek_uses_only_data_from_before_its_deadline(fake):
    bt = backtest.backtest()
    assert (bt.last_gameweek == bt.gameweek - 1).all()
    assert (bt.last_kickoff < bt.as_of).all()
    for gw, as_of in bt.groupby("gameweek").as_of.first().items():
        assert as_of == START + pd.Timedelta(days=7 * (gw - 1))  # the GW deadline
    assert {t for _, t in fake.calls if t is not None} >= set(bt.as_of)


def test_predictions_match_the_public_function(fake):
    bt = backtest.backtest()
    gw9 = bt[(bt.gameweek == 9) & (bt.home == 1)].set_index("fixture_id")
    public = teams.match_predictions(as_of=fake.deadline(9)).set_index("fixture_id")
    for fid, row in gw9.iterrows():
        assert row.goals_pred == pytest.approx(public.at[fid, "home_goals_pred"])
        assert row.cs_prob == pytest.approx(public.at[fid, "home_cs_prob"])


def test_baseline_is_league_average_from_earlier_matches(fake):
    bt = backtest.backtest()
    fx = fake.tables["fixtures"]
    earlier = fx[fx.gameweek < 7]
    row = bt[(bt.gameweek == 7) & (bt.home == 1)].iloc[0]
    assert row.base_goals_pred == pytest.approx(earlier.home_goals.mean())
    assert row.base_cs_prob == pytest.approx((earlier.away_goals == 0).mean())
    away = bt[(bt.gameweek == 7) & (bt.home == 0)].iloc[0]
    assert away.base_goals_pred == pytest.approx(earlier.away_goals.mean())


def test_actual_results_and_xg(fake):
    bt = backtest.backtest()
    fx = fake.tables["fixtures"].set_index("fixture_id")
    row = bt[bt.home == 0].iloc[0]
    assert row.goals == fx.at[row.fixture_id, "away_goals"]
    assert row.clean_sheet == (fx.at[row.fixture_id, "home_goals"] == 0)
    pg = fake.tables["player_gameweeks"]
    assert row.xg == pytest.approx(pg[(pg.team_id == row.team_id) & (pg.gameweek == row.gameweek)].xg.sum())


def test_errors_and_calibration_tables():
    bt = pd.DataFrame({
        "gameweek": [5, 5], "fixture_id": [1, 1], "goals_pred": [1.0, 2.0], "base_goals_pred": [1.5, 1.5],
        "goals": [1.0, 0.0], "xg": [1.2, np.nan], "cs_prob": [0.25, 0.35], "base_cs_prob": [0.3, 0.3],
        "clean_sheet": [True, False],
    })
    e = backtest.errors(bt)
    assert e.at["model", "goals_rmse"] == pytest.approx(np.sqrt((0 + 4) / 2))
    assert e.at["baseline", "goals_rmse"] == pytest.approx(np.sqrt((0.25 + 2.25) / 2))
    assert e.at["model", "xg_rmse"] == pytest.approx(0.2)  # only the row with xG
    assert e.at["model", "cs_brier"] == pytest.approx((0.75 ** 2 + 0.35 ** 2) / 2)
    cal = backtest.calibration(bt).set_index("group")
    assert cal.at["20–30%", "matches"] == 1 and cal.at["20–30%", "actual"] == 1.0
    assert cal.at["30–40%", "predicted"] == pytest.approx(0.35)
    assert cal.at["30–40%", "margin"] == pytest.approx(3 * np.sqrt(0.35 * 0.65))


# ---------- step 3a.1: past seasons, GW1, k ----------


@pytest.fixture
def with_past(monkeypatch):
    install(monkeypatch, build())
    return install_past(monkeypatch, {s: past_season(s, seed=n) for n, s in enumerate(["2024-25", "2025-26"], 2)})


def test_past_backtest_covers_whole_seasons_with_start_ratings(with_past):
    bt = backtest.backtest_past()
    assert set(bt.season) == {"2025-26"}  # 2024-25 has no saved season before it, so no start ratings
    assert sorted(bt.gameweek.unique()) == list(range(1, 13)) and (bt.start_from == "2024-25").all()
    gw1 = bt[bt.gameweek == 1]
    assert len(gw1) == 4 and gw1.goals_pred.notna().all() and (gw1.last_gameweek == 0).all()
    assert gw1.old_goals_pred.isna().all() and gw1.base_goals_pred.isna().all()  # step 3a and baseline cannot
    assert (bt.last_gameweek < bt.gameweek).all() and (bt.last_kickoff.dropna() < bt.as_of[bt.last_kickoff.notna()]).all()
    assert bt.loc[bt.gameweek > 1, "old_goals_pred"].notna().all()
    truth = with_past.seasons["2025-26"]["fixtures"].set_index("fixture_id")
    row = bt[bt.home == 1].iloc[5]
    assert row.goals == truth.at[row.fixture_id, "home_goals"]
    assert row.conceded_pred == pytest.approx(bt[(bt.fixture_id == row.fixture_id) & (bt.home == 0)].goals_pred.iloc[0])


def test_this_season_backtest_starts_at_gw1_with_last_season(with_past):
    bt = backtest.backtest()
    assert bt.gameweek.min() == 1 and (bt.start_from == "2025-26").all() and (bt.season == "2026-27").all()
    # the gamma-Poisson column and the plain Poisson column use the same expected goals
    assert np.allclose(bt.cs_prob_poisson, np.exp(-bt.conceded_pred))


def test_errors_judge_each_method_on_its_own_rows(with_past):
    bt = backtest.backtest()
    e = backtest.errors(bt)
    assert list(e.index) == ["model", "poisson", "step_3a", "baseline"]
    assert e.at["model", "n"] == len(bt) and e.at["step_3a", "n"] == len(bt) - 4  # step 3a has no GW1
    assert e.at["model", "cs_real"] == pytest.approx(bt.clean_sheet.mean())
    assert e.at["model", "cs_pred"] == pytest.approx(bt.cs_prob.mean())


def test_estimate_k_finds_the_spread():
    rng = np.random.default_rng(7)
    mu = rng.uniform(0.8, 2.2, 20000)
    wide = rng.poisson(rng.gamma(shape=3.0, scale=mu / 3.0))  # gamma-Poisson with k = 3
    bt = pd.DataFrame({"conceded_pred": mu, "clean_sheet": wide == 0})
    assert 2.0 < backtest.estimate_k(bt) < 4.5
    plain = pd.DataFrame({"conceded_pred": mu, "clean_sheet": rng.poisson(mu) == 0})
    assert backtest.estimate_k(plain) == np.inf or backtest.estimate_k(plain) > 30


def test_tune_grid(with_past):
    table = tune.grid(to_average=(0.0, 1.0), start_matches=(5,))
    assert list(table.columns) == ["to_average", "start_matches", "rmse", "rmse_gw1_10", "xg_rmse"]
    assert len(table) == 2 and table.rmse.notna().all()
