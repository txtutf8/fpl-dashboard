import math

import numpy as np
import pandas as pd
import pytest

from fake_tables import build, install, install_past, past_season
from src.fpl import load
from src.fpl.model.teams import backtest, check, model


def statuses(results):
    return [s for s, _ in results]


@pytest.fixture
def season(monkeypatch):
    return install(monkeypatch, build(n_gameweeks=30, seed=1))


def test_fake_season_gives_no_problem(season, capsys):
    report = check.run_checks()
    results = report["results"]
    assert "PROBLEM" not in statuses(results), results
    assert report["errors"].at["model", "goals_rmse"] < report["errors"].at["baseline", "goals_rmse"]
    # No past season is saved: the ratings start from average (step 3a), and the check says so.
    assert any(s == "INFO" and t.startswith("Start ratings (2026-27): last season is not saved") for s, t in results)
    assert check.main() == 0
    out = capsys.readouterr().out
    assert "This season against the baseline: GW5 to GW30" in out and "| Goals: typical error (RMSE) |" in out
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
    assert any(t.startswith("Calibration (this season): teams given 30–40%") for t in text)


def test_small_lead_is_info(bt):
    # The model and the baseline are the same, except in one match where the model is right and the baseline
    # is 1 goal off. The model leads, but one match can be luck.
    bt["base_goals_pred"] = bt["goals_pred"]
    one = bt["fixture_id"] == bt.loc[bt.gameweek >= 5, "fixture_id"].iloc[0]  # the rule starts at GW5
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


def test_baseline_rules_start_at_gw5(bt):
    assert bt.gameweek.min() == 2  # no past season: GW1 cannot be predicted, GW2 can
    early = bt[bt.gameweek < 5].copy()
    assert statuses(check.check_backtest(early)).count("INFO") >= 1  # no rows from GW5: no baseline verdict
    assert not any(t.startswith("Goals:") for _, t in check.check_backtest(early))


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
    results = check.run_checks()["results"]
    assert statuses(results) == ["PROBLEM"] and "does not run" in results[0][1]


# ---------- step 3a.1 rules ----------


@pytest.fixture
def with_past(monkeypatch):
    install(monkeypatch, build(n_gameweeks=30, seed=1, xg_noise=0.6))
    seasons = {s: past_season(s, n_gameweeks=30, seed=n, xg_noise=0.6) for n, s in ((4, "2024-25"), (5, "2025-26"))}
    install_past(monkeypatch, seasons)
    monkeypatch.setattr(backtest, "estimate_k", lambda bt: math.inf)  # fake seasons are too small to set k


def test_fake_seasons_with_past_run_every_rule(with_past, capsys):
    # 4 fake clubs give too few matches to judge the error rules (they are tested below with set numbers).
    # The rules that do not depend on luck must be OK.
    report = check.run_checks()
    lines = {t.split(":")[0]: s for s, t in report["results"]}
    for rule in ("Start ratings (2026-27)", "No look-ahead", "GW1 2025-26", "GW1 2026-27", "Goals curve",
                 "Current tables"):
        assert lines[rule] == "OK", (rule, report["results"])
    for rule in ("Goals 2025-26", "Goals 2026-27", "Clean sheets (past seasons)", "Clean sheets (2026-27)",
                 "Clean sheets 2025-26", "Calibration (past seasons)"):
        assert rule in lines
    texts = [t for _, t in report["results"]]
    assert any(t.startswith("GW1 2026-27: the model predicts all 2 GW1 matches before the first kickoff "
                            "(start ratings from 2025-26)") for t in texts)
    assert list(report["table"].season) == ["2025-26", "2026-27"]
    check.main()
    out = capsys.readouterr().out
    assert "Settings (step 3a.1)" in out and "| 2025-26 |" in out and "k from the past seasons: infinite" in out


def season_row(**values):
    row = {"season": "2025-26", "start_from": "2024-25", "club_matches": 740, "gw1_matches": 10,
           "gw1_predicted": True, "goals_model": 1.10, "goals_3a": 1.12, "early_model": 1.05, "early_3a": 1.10,
           "gw1_model": 1.0, "cs_pred": 0.24, "cs_real": 0.23, "cs_n": 760,
           "log_loss_model": 0.51, "log_loss_poisson": 0.51, "log_loss_3a": 0.52}
    return {**row, **values}


def test_goals_must_beat_step_3a_in_the_whole_season_and_early():
    ok = check.check_season_start(pd.DataFrame([season_row()]))
    assert statuses(ok) == ["OK", "OK"]
    worse_early = check.check_season_start(pd.DataFrame([season_row(early_model=1.2)]))
    assert statuses(worse_early) == ["OK", "PROBLEM"]
    no_gw1 = check.check_season_start(pd.DataFrame([season_row(gw1_predicted=False)]))
    assert statuses(no_gw1)[0] == "PROBLEM"
    no_start = check.check_season_start(pd.DataFrame([season_row(start_from=None)]))
    assert statuses(no_start) == ["INFO"]


def cs_bt(pred, real, n=1000):
    """n club-matches with this average chance and this real clean-sheet rate."""
    return pd.DataFrame({"cs_prob": pred, "clean_sheet": np.arange(n) < round(real * n)})


def test_clean_sheet_rules():
    table = pd.DataFrame([season_row(), season_row(season="2026-27", start_from="2025-26",
                                                   cs_pred=0.25, cs_real=0.29, cs_n=220)])
    out = dict((t.split(":")[0], s) for s, t in check.check_clean_sheets(table, cs_bt(0.24, 0.23), "2026-27", math.inf))
    assert out["Goals curve"] == "OK"
    assert out["Clean sheets (past seasons)"] == "OK"
    assert out["Clean sheets (2026-27)"] == "INFO"  # 4 points off, but 220 club-matches: chance can do that
    assert out["Clean sheets 2025-26"] == "OK" and out["Clean sheets"] == "INFO"  # Poisson: same log loss
    far = check.check_clean_sheets(table, cs_bt(0.24, 0.30), "2026-27", math.inf)
    assert ("PROBLEM", "Clean sheets (past seasons): predicted 24.0% on average, real 30.0%. "
                       "The gap is 6.0 points (the limit is 2).") in far
    wrong_k = check.check_clean_sheets(table, cs_bt(0.24, 0.23), "2026-27", 5.0)
    assert wrong_k[0][0] == "PROBLEM" and "Update GOALS_K" in wrong_k[0][1]
    close_k = check.check_clean_sheets(table, cs_bt(0.24, 0.23), "2026-27", 5.2, k_setting=5.0)
    assert close_k[0][0] == "OK"
    way_off = pd.DataFrame([season_row(season="2026-27", cs_pred=0.20, cs_real=0.35, cs_n=220)])
    assert ("PROBLEM" in statuses(check.check_clean_sheets(way_off, cs_bt(0.24, 0.23), "2026-27", math.inf)))
    worse = pd.DataFrame([season_row(log_loss_model=0.53)])
    assert any(s == "PROBLEM" and "not lower than step 3a" in t
               for s, t in check.check_clean_sheets(worse, cs_bt(0.24, 0.23), "2026-27", math.inf))


def test_start_rule():
    st = model.Start(from_season="2025-26", level=0.0, home=0.0, attack={}, defence={}, promoted=[7, 11, 12],
                     relegated=["Burnley", "West Ham", "Wolves"])
    assert statuses(check.check_start(st, "2026-27")) == ["OK"]
    assert statuses(check.check_start(None, "2027-28")) == ["INFO"]
    st.promoted = [7, 11, 12, 13]  # a club name that differs between step 2 and step 2b
    assert statuses(check.check_start(st, "2026-27")) == ["PROBLEM"]
