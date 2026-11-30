import numpy as np
import pandas as pd
import pytest

from fake_minutes import LIST_SAVED, build, deadline, install, player_list
from src.fpl.model.minutes import backtest, check, model


def statuses(results):
    return [s for s, _ in results]


@pytest.fixture
def season(monkeypatch):
    return install(monkeypatch, build())


@pytest.fixture
def bt(season):
    return backtest.backtest()


def test_fake_season_runs_and_reports(season, monkeypatch, capsys):
    monkeypatch.setattr(pd.Timestamp, "now", classmethod(lambda cls, tz=None: deadline(12)))
    report = check.run_checks()
    results = report["results"]
    text = " ".join(t for _, t in results)
    assert "No look-ahead" in text and "Buckets: the model's error" in text and "Current table: 20 players" in text
    assert ("INFO", "Past seasons: none saved with a season before it, so they are not back-tested.") in results
    assert report["errors"].at["model", "rps"] < report["errors"].at["baseline", "rps"]
    check.main()
    out = capsys.readouterr().out
    assert "Steps 3b, 3b.1 and 3b.2 check: minutes" in out and "| Buckets: ranked probability score |" in out
    assert "| 0–10% |" in out and "Result:" in out


def test_look_ahead_is_a_problem(bt):
    bt.loc[bt.made_for == 9, "newest"] = 9
    out = check.check_backtest(bt)
    assert out[0][0] == "PROBLEM" and "GW 9" in out[0][1]


def test_model_worse_than_baseline_is_a_problem(bt):
    bt[model.PROB_COLUMNS] = 0.25  # no idea at all
    bt["expected_minutes"] = 90.0
    text = [t for s, t in check.check_backtest(bt) if s == "PROBLEM"]
    assert any(t.startswith("Buckets:") for t in text) and any(t.startswith("Minutes:") for t in text)


def test_bad_calibration_is_a_problem(bt):
    bt["p_0"], bt["p_1_59"], bt["p_60_89"], bt["p_90"] = 0.75, 0.05, 0.05, 0.15
    bt["bucket"] = 3  # given 75% for 0 minutes, but everyone plays 90
    text = [t for s, t in check.check_backtest(bt) if s == "PROBLEM"]
    assert any(t.startswith("Calibration (this season): players given 70–80% for 0 minutes got it 0%") for t in text)


def test_no_rows_is_a_problem():
    assert check.check_backtest(pd.DataFrame())[0][0] == "PROBLEM"


def test_formula_rules():
    f = model.load_formula()
    assert check.check_formula(None, "No formula weights", [])[0][0] == "PROBLEM"
    assert check.check_formula(f, None, ["2023-24", "2024-25", "2025-26"])[0][0] == "OK"
    assert check.check_formula(f, None, ["2023-24", "2024-25", "2025-26", "2026-27"])[0][0] == "INFO"
    assert check.check_formula(f, None, [])[0][0] == "INFO"


def current(season):
    tables = {"gameweeks": season.gameweeks(deadline(12)), "fixtures": season.fixtures(deadline(12)),
              "players": season.players(deadline(12)), "player_gameweeks": season.player_gameweeks(deadline(12))}
    history = model.this_season_history(tables, {}, model.earlier_seasons("2026-27"))
    table = model.predict(tables, history, model.load_formula(), deadline(12), {})
    rows = model.target_rows(tables, deadline(12))
    return table, rows, model.newest_list(tables["players"]), tables["gameweeks"]


def test_current_table_rules(season):
    table, rows, plist, gws = current(season)
    assert check.check_current(table, rows, plist, gws)[0][0] == "OK"
    broken = table.assign(p_0=table["p_0"] + 0.1)
    assert "do not add up to 1" in check.check_current(broken, rows, plist, gws)[0][1]
    assert "columns" in check.check_current(table.drop(columns="minutes_60_89"), rows, plist, gws)[0][1]
    # A player flagged 0% who still gets a chance to play.
    injured = table["player_id"] == 15
    uncapped = table.copy()
    uncapped.loc[injured, model.PROB_COLUMNS] = [0.1, 0.1, 0.1, 0.7]
    assert "above FPL's chance" in check.check_current(uncapped, rows, plist, gws)[0][1]
    assert check.check_current(table.iloc[:0], rows, plist, gws)[0][0] == "PROBLEM"


def test_info_lines_about_codes_and_new_players(season):
    table, rows, plist, gws = current(season)
    tables = {"gameweeks": gws, "player_gameweeks": season.player_gameweeks(deadline(12))}
    history = model.this_season_history(tables, {}, model.earlier_seasons("2026-27"))
    text = " ".join(t for _, t in check.info_lines(plist, {}, history, table))
    assert "0% of the players have a code" in text
    newcomer = player_list(LIST_SAVED).assign(player_id=99)
    text = " ".join(t for _, t in check.info_lines(pd.concat([plist, newcomer.iloc[:1]]), {}, history, table))
    assert "New players: 1 players" in text


def test_a_model_that_does_not_run_is_a_problem_not_a_crash(season, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("boom")
    monkeypatch.setattr(backtest, "backtest", broken)
    report = check.run_checks()
    assert report["results"] == [("PROBLEM", "The model does not run: RuntimeError: boom")]


def test_missing_weights_is_a_problem(season, monkeypatch, tmp_path):
    monkeypatch.setattr(model, "WEIGHTS_FILE", tmp_path / "none.json")
    monkeypatch.setattr(model.load_formula, "__defaults__", (tmp_path / "none.json",))
    report = check.run_checks()
    assert statuses(report["results"]) == ["PROBLEM"] and "tune" in report["results"][0][1]
