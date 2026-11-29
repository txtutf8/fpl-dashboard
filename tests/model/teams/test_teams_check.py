import pandas as pd
import pytest

from fake_tables import build, install
from src.fpl import load
from src.fpl.model.teams import backtest, check, model


def statuses(results):
    return [s for s, _ in results]


@pytest.fixture
def season(monkeypatch):
    return install(monkeypatch, build(n_gameweeks=30, seed=1))


def test_fake_season_gives_no_problem(season, capsys):
    _, errors, calibration, results = check.run_checks()
    assert "PROBLEM" not in statuses(results), results
    assert errors.at["model", "goals_rmse"] < errors.at["baseline", "goals_rmse"]
    assert check.main() == 0
    out = capsys.readouterr().out
    assert "Back-test: GW5 to GW30" in out and "| Goals: typical error (RMSE) |" in out
    assert "| 30–40% |" in out and "Result: all checks OK." in out


@pytest.fixture
def bt(season):
    return backtest.backtest()


def test_look_ahead_is_a_problem(bt):
    bt.loc[bt.gameweek == 9, "last_gameweek"] = 9
    out = check.check_backtest(bt)
    assert out[0][0] == "PROBLEM" and "GW 9" in out[0][1]


def test_model_worse_than_baseline_is_a_problem(bt):
    bt["goals_pred"] = bt["goals"] + 3  # far off
    text = [t for s, t in check.check_backtest(bt) if s == "PROBLEM"]
    assert any(t.startswith("Goals:") for t in text)


def test_bad_calibration_is_a_problem(bt):
    bt["cs_prob"] = 0.35  # every club in the 30-40% group
    bt["clean_sheet"] = False  # and none keeps a clean sheet
    text = [t for s, t in check.check_backtest(bt) if s == "PROBLEM"]
    assert any(t.startswith("Calibration: teams given 30–40%") for t in text)


def test_small_lead_is_info(bt):
    # The model and the baseline are the same, except in one match where the model is right and the baseline
    # is 1 goal off. The model leads, but one match can be luck.
    bt["base_goals_pred"] = bt["goals_pred"]
    one = bt["fixture_id"] == bt["fixture_id"].iloc[0]
    bt.loc[one, "goals_pred"] = bt.loc[one, "goals"]
    bt.loc[one, "base_goals_pred"] = bt.loc[one, "goals"] + 1
    out = check.check_backtest(bt)
    assert any(s == "OK" and t.startswith("Goals: the model's error is lower") for s, t in out)
    assert ("INFO", "Goals: the lead is small. With 52 matches it can still be luck. "
                    "It becomes clear only with more gameweeks.") in out


def test_lead_is_clear_only_beyond_chance():
    frame = pd.DataFrame({"fixture_id": range(10), "goals": 0.0, "base": 1.0, "pred": 0.0})
    assert check._lead_is_clear(frame, "pred", "base", "goals")  # better in every match
    frame["pred"] = [0.0, 0.9] * 5  # squared errors 0 and 0.81 against the baseline's 1: better, but varied
    frame["base"] = [1.0, 0.0] * 5
    assert not check._lead_is_clear(frame, "pred", "base", "goals")


def test_no_backtest_rows_is_a_problem():
    assert statuses(check.check_backtest(pd.DataFrame())) == ["PROBLEM"]


def test_bad_current_tables_are_a_problem(season):
    ratings, preds = model.team_ratings(), model.match_predictions()
    assert statuses(check.check_current(ratings, preds, 4)) == ["OK"]
    assert statuses(check.check_current(ratings, preds, 5)) == ["PROBLEM"]
    preds.loc[0, "home_cs_prob"] = 1.2
    assert statuses(check.check_current(ratings, preds, 4)) == ["PROBLEM"]


def test_model_error_is_a_problem_not_a_crash(monkeypatch):
    def broken(*args, **kwargs):
        raise FileNotFoundError("no files")
    for name in ("teams", "gameweeks", "fixtures", "player_gameweeks"):
        monkeypatch.setattr(load, name, broken)
    _, _, _, results = check.run_checks()
    assert statuses(results) == ["PROBLEM"] and "does not run" in results[0][1]
