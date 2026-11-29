from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from fake_rates import LIST_SAVED, build, deadline, install, install_past, past_season, player_list
from src.fpl.model.rates import backtest, check, model


def statuses(results):
    return [s for s, _ in results]


@pytest.fixture
def season(monkeypatch):
    fake = install(monkeypatch, build())
    monkeypatch.setattr(pd.Timestamp, "now", classmethod(lambda cls, tz=None: deadline(12)))
    return fake


@pytest.fixture
def bt(season):
    return backtest.backtest()


def test_fake_season_runs_and_reports(season, capsys):
    report = check.run_checks()
    text = " ".join(t for _, t in report["results"])
    assert "No look-ahead" in text and "xG (this season" in text and "Current table: 20 players" in text
    assert ("INFO", "Past seasons: none saved with a season before it, so they are not back-tested.") in report["results"]
    assert "Penalties: FPL's xG includes penalties. All 4 matches" in text
    check.main()
    out = capsys.readouterr().out
    assert "Steps 3c and 3b.1 check: player rates" in out and "| xG |" in out and "Result:" in out


def test_with_past_seasons_every_rule_reports(season, monkeypatch, capsys):
    install_past(monkeypatch, {"2024-25": past_season("2024-25", 3), "2025-26": past_season("2025-26")})
    report = check.run_checks()
    text = " ".join(t for _, t in report["results"])
    for rule in ("Past seasons (2025-26)", "Finishing factor", "Repeat test", "Return from absence",
                 "Defensive contributions", "Shrinkage"):
        assert rule in text
    check.main()
    assert "Return from absence (past seasons)" in capsys.readouterr().out


def test_look_ahead_is_a_problem(bt):
    bt.loc[bt["made_for"] == 9, "newest"] = 9
    out = check.check_backtest(bt)
    assert out[0][0] == "PROBLEM" and "GW 9" in out[0][1]


def test_a_model_worse_than_the_season_average_is_a_problem(bt):
    bt["xg_share"] = bt["xg_share"] * 3
    bt["xa_share"] = (bt["xa"] / bt["on_pitch_xa"]).fillna(0)  # a perfect xA model
    out = dict((t.split(" (")[0], s) for s, t in check.check_backtest(bt))
    assert out["xG"] == "PROBLEM" and out["xA"] == "OK"


def test_finishing_rules():
    fin = {"n": 100, "with": 0.5, "without": 0.51, "z": 1.0}
    off, on = model.SETTINGS, replace(model.SETTINGS, finishing_prior_xg=40.0)
    assert statuses(check.check_finishing(fin, off)) == ["OK"]
    assert statuses(check.check_finishing(fin, on)) == ["PROBLEM"]
    clear = {**fin, "z": 2.5}
    assert statuses(check.check_finishing(clear, off)) == ["INFO"]
    assert statuses(check.check_finishing(clear, on)) == ["OK"]


def test_return_rules(monkeypatch):
    table = pd.DataFrame({"group": ["No absence (regular starters)", "1 missed"], "cases": [10, 5],
                          "matches": [10, 12], "real": [5.0, 4.0], "model": [5.0, 5.0], "ratio": [1.0, 0.8],
                          "se": [0.1, 0.1]})
    worse = {"matches": 12, "without": 0.18, "with": 0.19, "seasons_better": 0, "seasons": 3}
    better = {"matches": 12, "without": 0.18, "with": 0.17, "seasons_better": 3, "seasons": 3}
    assert statuses(check.check_returns(table, worse)) == ["OK"]
    assert statuses(check.check_returns(table, better)) == ["INFO"]
    monkeypatch.setattr(model, "RETURN_EFFECT", True)
    assert statuses(check.check_returns(table, worse)) == ["PROBLEM"]


def test_dc_calibration_off_is_a_problem(bt):
    bt["dc_prob_90"] = np.where(bt["position"].isin(["DEF", "MID", "FWD"]), 0.05, 0.0)
    out = check.check_dc(pd.concat([bt] * 3, ignore_index=True), pd.DataFrame())
    assert "PROBLEM" in statuses(out)


def test_weak_shrinkage_is_a_problem(season):
    tables = model.load_tables(deadline(12))
    history = model.history_at(tables, model.player_codes(), model.player_positions(), model.empty_observations())
    assert statuses(check.check_shrinkage(history)) == ["OK"]
    history.settings = replace(model.SETTINGS, prior_matches={**model.SETTINGS.prior_matches, "xg": 1.0})
    assert statuses(check.check_shrinkage(history)) == ["PROBLEM"]


def test_a_wrong_current_table_is_a_problem(season):
    table = model.player_rates(as_of=deadline(12))
    plist = model.newest_list(model.load_tables(deadline(12))["players"])
    assert statuses(check.check_current(table, plist)) == ["OK"]
    bad = table.copy()
    bad.loc[bad["position"] == "GK", "dc_prob_90"] = 0.2
    assert "goalkeeper" in check.check_current(bad, plist)[0][1]
    assert "columns" in check.check_current(table.drop(columns="cards_90"), plist)[0][1]
    assert "two rows" in check.check_current(pd.concat([table, table.head(1)]), plist)[0][1]
    assert statuses(check.check_current(table.iloc[0:0], plist)) == ["PROBLEM"]


def test_missing_codes_and_new_players_give_info(monkeypatch):
    tables = build()
    tables["players"] = player_list(LIST_SAVED, codes=False)
    install(monkeypatch, tables)
    monkeypatch.setattr(pd.Timestamp, "now", classmethod(lambda cls, tz=None: deadline(12)))
    report = check.run_checks()
    infos = [t for s, t in report["results"] if s == "INFO"]
    assert any(t.startswith("Player codes: 0%") for t in infos)


def test_a_model_that_does_not_run_is_a_problem(season, monkeypatch):
    def broken(*args, **kwargs):
        raise ValueError("broken")
    monkeypatch.setattr(backtest, "backtest", broken)
    report = check.run_checks()
    assert report["results"] == [("PROBLEM", "The model does not run: ValueError: broken")]
    assert check.main() == 1
