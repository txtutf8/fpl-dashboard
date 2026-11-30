"""Step 3d: the check's rules (check.py), with hand-made inputs."""

import json

import numpy as np
import pandas as pd

import fake_points as fake
from src.fpl.model.points import check, engine, examples, save


def statuses(lines):
    return [s for s, _ in lines]


def test_scoring_rule():
    ok = pd.DataFrame({"season": ["2024-25"], "rows": [10], "same": [10], "differ": [0]})
    assert statuses(check.check_scoring(ok)) == ["OK"]
    bad = ok.assign(same=9, differ=1)
    assert statuses(check.check_scoring(bad)) == ["PROBLEM"]


def test_fpl_rules_rule():
    assert statuses(check.check_fpl_rules(None)) == ["INFO"]
    assert statuses(check.check_fpl_rules((13, []))) == ["OK"]
    assert statuses(check.check_fpl_rules((13, ["assists: ours 3, FPL 4"]))) == ["PROBLEM"]


def test_examples_rule():
    assert statuses(check.check_examples(examples.results())) == ["OK"]
    worse = examples.results().assign(ok=False, max_difference=0.5)
    assert statuses(check.check_examples(worse)) == ["PROBLEM"]


def test_variants_rule(tmp_path):
    assert statuses(check.check_variants(fake.variants_file(tmp_path, ("main", "b")))) == ["OK"]
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"variants": []}))
    assert statuses(check.check_variants(bad)) == ["PROBLEM"]


def test_clean_sheet_rule():
    mp = fake.match_predictions()
    assert statuses(check.check_clean_sheets(mp)) == ["OK"]
    assert statuses(check.check_clean_sheets(mp.assign(home_cs_prob=0.5))) == ["PROBLEM"]


def test_current_table_rule(monkeypatch, tmp_path):
    fake.install(monkeypatch)
    inputs = engine.live_inputs(fake.deadline(3) - pd.Timedelta(hours=2))
    table = engine.project(inputs)
    assert statuses(check.check_current(table, inputs, 10)) == ["OK"]
    broken = table.assign(xpts=table["xpts"] + 1)
    assert statuses(check.check_current(broken, inputs, 10)) == ["PROBLEM"]
    empty = engine.project(engine.Inputs(3, pd.DataFrame(), inputs.players))
    assert statuses(check.check_current(empty, engine.Inputs(3, pd.DataFrame(), inputs.players), 0)) == ["PROBLEM"]


def saved(tmp_path, monkeypatch, write_hours_before):
    fake.install(monkeypatch)
    inputs = engine.live_inputs(fake.deadline(3) - pd.Timedelta(hours=5))
    table = engine.project(inputs)
    csv_path, meta_path = save.file_paths("main", 3, tmp_path)
    when = (fake.deadline(3) - pd.Timedelta(hours=write_hours_before)).to_pydatetime()
    assert save.write(table, {"variant": "main"}, csv_path, meta_path, pd.Timestamp("2100-01-01", tz="UTC"),
                      clock=lambda: when)
    return check.saved_files(tmp_path)


def test_saved_projections_before_the_deadline_are_ok(tmp_path, monkeypatch):
    files = saved(tmp_path, monkeypatch, 2)
    assert len(files) == 1 and files["problems"].iloc[0] == []
    assert statuses(check.check_saved(files, tmp_path)) == ["OK"]


def test_saved_projections_after_the_deadline_are_a_problem(tmp_path, monkeypatch):
    files = saved(tmp_path, monkeypatch, -1)  # written 1 hour after the deadline
    assert statuses(check.check_saved(files, tmp_path)) == ["PROBLEM"]


def test_no_saved_projections_is_info(tmp_path, monkeypatch):
    fake.install(monkeypatch)
    lines = check.check_saved(check.saved_files(tmp_path), tmp_path)
    assert statuses(lines) == ["INFO"]


def bt_rows(season, xpts, real, baseline, fpl=np.nan):
    n = len(xpts)
    return pd.DataFrame({"season": season, "player_id": range(n), "gameweek": 5, "position": "MID", "xpts": xpts,
                         "real_points": real, "baseline": baseline, "fpl": fpl})


def test_backtest_rules():
    n = 100
    real = [2.0, 4.0] * (n // 2)
    past = bt_rows("2025-26", [3.0] * n, real, [0.0] * n, fpl=[5.0] * n)
    now = bt_rows("2026-27", [3.0] * n, real, [0.0] * n)
    lines = check.check_backtest(pd.concat([past, now], ignore_index=True))
    assert statuses(lines) == ["OK", "OK", "OK", "INFO", "OK"]  # baseline, FPL (past), baseline, FPL (none), calibration
    worse = bt_rows("2025-26", [3.0] * n, real, [3.0] * n, fpl=[3.0] * n)
    assert statuses(check.check_backtest(worse))[:2] == ["PROBLEM", "INFO"]


def test_backtest_calibration_problem():
    n = 100
    bt = bt_rows("2025-26", [3.0] * n, [7.0, 9.0] * (n // 2), [0.0] * n)
    assert statuses(check.check_backtest(bt))[-1] == "PROBLEM"


def test_look_ahead_line():
    assert check.check_look_ahead({}) == []
    la = {"rows": 10, "source_this": 0.7, "source_next": 0.4, "ours_this": 0.5, "ours_next": 0.5}
    assert statuses(check.check_look_ahead(la)) == ["INFO"]


def test_run_checks_without_backtest_on_the_fake_world(monkeypatch, tmp_path):
    fake.install(monkeypatch)
    from src.fpl.model.points import backtest
    monkeypatch.setattr(backtest, "scoring_test", lambda data_dir=None: pd.DataFrame(
        {"season": ["x"], "rows": [5], "same": [5], "differ": [0]}))
    monkeypatch.setattr(backtest, "deadline_rules", lambda data_dir=None: None)
    report = check.run_checks(tmp_path, fake.variants_file(tmp_path), with_backtest=False,
                              as_of=fake.deadline(3) - pd.Timedelta(hours=2))
    found = {text.split(":")[0]: status for status, text in report["results"]}
    assert found["Scoring rules"] == "OK" and found["Hand examples"] == "OK"
    assert found["Current table"] == "OK" and found["Clean sheets (step 3a)"] == "OK"
    assert found["Postponed matches"] == "INFO"
    assert not [s for s, _ in report["results"] if s == "PROBLEM"]


def test_a_broken_input_step_is_a_problem_line(monkeypatch, tmp_path):
    fake.install(monkeypatch)
    from src.fpl.model import minutes
    from src.fpl.model.points import backtest

    def broken(as_of=None, data_dir=None):
        raise ValueError("no weights")

    monkeypatch.setattr(minutes, "minute_probs", broken)
    monkeypatch.setattr(backtest, "scoring_test", lambda data_dir=None: pd.DataFrame(
        {"season": ["x"], "rows": [5], "same": [5], "differ": [0]}))
    monkeypatch.setattr(backtest, "deadline_rules", lambda data_dir=None: None)
    report = check.run_checks(tmp_path, fake.variants_file(tmp_path), with_backtest=False)
    assert ("PROBLEM", "Current table: the engine does not run: ValueError: no weights") in report["results"]


# ---------- step 3d.1: ranges and labels ----------

def range_bt(n=1200, shift=0, seed=11):
    """Back-test rows whose real points are drawn from the model itself (shift: points added to reality)."""
    from src.fpl.model.points import backtest, ranges
    rng = np.random.default_rng(seed)
    pos = np.array(["DEF", "MID", "FWD", "GK"])[np.arange(n) % 4]
    rows = pd.DataFrame({
        "player_id": np.arange(n), "gameweek": 5, "fixture_id": np.arange(n) // 10, "team_id": np.arange(n) // 10,
        "opponent_team_id": 1000 + np.arange(n) // 10, "position": pos,
        "p_0": 0.1, "p_1_59": 0.1, "p_60_89": 0.3, "p_90": 0.5, "minutes_1_59": 30.0, "minutes_60_89": 75.0,
        "goals_pred": np.repeat(rng.uniform(0.8, 2.2, n // 10 + 1), 10)[:n],
        "conceded_pred": np.repeat(rng.uniform(0.8, 2.0, n // 10 + 1), 10)[:n],
        "xg_share": np.where(pos == "GK", 0.0, rng.uniform(0.02, 0.3, n)), "xa_share": rng.uniform(0.02, 0.25, n),
        "finishing_factor": 1.0, "dc_prob_90": 0.1, "dc_prob_60_89": 0.06, "bonus_90": 0.3,
        "saves_90": np.where(pos == "GK", 3.0, 0.0), "cards_90": 0.1,
        "history_matches": 40, "absence_len": 0, "match_back": 0, "minutes_sample": 3000.0})
    rows.loc[rows.index % 3 == 0, "history_matches"] = 0  # a third are "new players": low
    rows = engine.points(rows)
    sides, own, opp = ranges.team_goals(rows, 1, rng)
    real = ranges.draw_points(rows, sides[own], sides[opp], engine.SETTINGS, rng)[:, 0]
    rows["real_points"] = real + shift
    return backtest.add_ranges(rows)


def line(lines, start):
    return [s for s, text in lines if text.startswith(start)]


def test_range_rules_are_ok_when_reality_follows_the_model():
    lines = check.check_ranges(range_bt())
    assert line(lines, "Ranges: the mean") == ["OK"]
    assert line(lines, "Ranges (back-test)") == ["OK"]  # no group line, and the summary is OK
    assert line(lines, "Hauls") == ["OK"]


def test_range_rules_find_a_shift():
    lines = check.check_ranges(range_bt(shift=3))
    assert set(line(lines, "Ranges (back-test),")) == {"PROBLEM"}  # one line per group
    assert len(line(lines, "Ranges (back-test),")) == 8  # 4 positions x 2 labels
    assert line(lines, "Ranges (back-test):") == ["INFO"]
    assert line(lines, "Hauls") == ["PROBLEM"]
    bt = range_bt()
    bt["sim_mean"] = bt["sim_mean"] + 0.5
    assert line(check.check_ranges(bt), "Ranges: the mean") == ["PROBLEM"]


def test_label_rule():
    bt = range_bt()
    low = bt["confidence"] == "low"
    bt.loc[low, "real_points"] = bt.loc[low, "xpts"].round() + np.where(bt.index[low] % 2, 6, -2)  # big misses
    assert line(check.check_ranges(bt), "Confidence labels") == ["OK"]
    bt.loc[low, "real_points"] = bt.loc[low, "xpts"]  # no error at all
    assert line(check.check_ranges(bt), "Confidence labels") == ["PROBLEM"]
