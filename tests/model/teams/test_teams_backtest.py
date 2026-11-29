import numpy as np
import pandas as pd
import pytest

from fake_tables import START, build, install
from src.fpl.model import teams
from src.fpl.model.teams import backtest


@pytest.fixture
def fake(monkeypatch):
    return install(monkeypatch, build())


def test_one_row_per_club_per_match_from_gw5(fake):
    bt = backtest.backtest()
    assert sorted(bt.gameweek.unique()) == list(range(5, 13))
    assert len(bt) == 8 * 2 * 2  # 8 gameweeks x 2 matches x 2 clubs
    assert (bt.groupby("fixture_id").home.sum() == 1).all()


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
