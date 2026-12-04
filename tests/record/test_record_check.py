"""Step 4: the check's rules (check.py), with the fake world."""

import pandas as pd
import pytest

import fake_record as fake
from src.fpl import record
from src.fpl.record import check, examples, metrics


def statuses(lines):
    return [s for s, _ in lines]


@pytest.fixture
def two(monkeypatch, tmp_path):
    """The fake world: live files for GW1 to GW4 of main and b, and a back-test frame."""
    fake.install(monkeypatch)
    data = tmp_path / "data"
    for gw in range(1, 5):
        fake.write_file(data, fake.projections("main", gw), "main", gw)
        fake.write_file(data, fake.projections("b", gw, scale=0.8), "b", gw)
    vf = fake.variants_file(tmp_path, ("main", "b"))
    return data, vf


def test_example_rules():
    assert statuses(check.check_example_rules()) == ["OK"]


def test_example_rules_find_a_wrong_hand_value(monkeypatch):
    monkeypatch.setitem(examples.HAND, 661, (3.9636, 0.9513, "60-89", "0", "minutes"))
    assert statuses(check.check_example_rules()) == ["PROBLEM"]


def test_example_table_rule():
    err = metrics.errors(examples.scored_rows())
    assert statuses(check.check_example_table(err)) == ["OK"]
    assert statuses(check.check_example_table(err.iloc[1:])) == ["PROBLEM"]  # a player is missing
    moved = err.assign(projected=err["projected"] + 0.5, error=err["error"] + 0.5)
    assert statuses(check.check_example_table(moved)) == ["INFO"]  # an input step changed its projections
    wrong = err.assign(actual=err["actual"] + 1)
    assert statuses(check.check_example_table(wrong)) == ["PROBLEM"]
    assert statuses(check.check_example_table(err.iloc[0:0])) == ["PROBLEM"]


def test_fills_and_comparison_rules(two):
    data, vf = two
    live = record.live_record(data, vf)
    assert statuses(check.check_fills(live, ["main", "b"])) == ["OK"]
    assert statuses(check.check_comparison(live)) == ["OK"]
    live.tables["summary"] = live.tables["summary"][live.tables["summary"]["gameweek"] != 2]
    assert statuses(check.check_fills(live, ["main", "b"])) == ["PROBLEM"]
    assert statuses(check.check_fills(live, ["main", "b", "c"])) == ["PROBLEM"]  # c has no rows


def test_comparison_with_one_variant_is_info(monkeypatch, tmp_path):
    fake.install(monkeypatch)
    data = tmp_path / "data"
    fake.write_file(data, fake.projections("main", 1), "main", 1)
    live = record.live_record(data, fake.variants_file(tmp_path))
    assert statuses(check.check_comparison(live)) == ["INFO"]


def test_luck_rule(two):
    data, vf = two
    live = record.live_record(data, vf)
    assert statuses(check.check_luck(live)) == ["OK"]
    live.tables["luck"] = live.tables["luck"].iloc[1:]
    assert statuses(check.check_luck(live)) == ["PROBLEM"]


def test_reasons_rule(two):
    data, vf = two
    live = record.live_record(data, vf)
    assert statuses(check.check_reasons(live)) == ["OK"]
    e = live.tables["errors"]
    big = e["error"].abs() >= e["error"].abs().quantile(0.5)  # half of the rows, most of the error size
    live.tables["errors"] = e.assign(reason=e["reason"].where(~big, "other"))
    assert statuses(check.check_reasons(live)) == ["PROBLEM", "PROBLEM"]  # main and b
    live.tables["errors"] = e.iloc[0:0]
    assert check.check_reasons(live) == []


def test_never_mix_rule(two):
    data, vf = two
    live = record.live_record(data, vf)
    bt = record.backtest_record(data, vf, bt=fake.backtest_frame())
    assert statuses(check.check_never_mix(live, bt, ["main", "b"])) == ["OK"]
    bt.tables["errors"] = pd.concat([bt.tables["errors"], live.tables["errors"]], ignore_index=True)
    assert statuses(check.check_never_mix(live, bt, ["main", "b"])) == ["PROBLEM"]


def test_live_files_rule(monkeypatch, tmp_path):
    fake.install(monkeypatch, pg=fake.player_gameweeks(gws=(1, 2)))
    data = tmp_path / "data"
    vf = fake.variants_file(tmp_path)
    lines = check.check_live_files(record.live_record(data, vf), data)
    # Step 3e: GW1 and GW2 have results and no file: "missing", a fail in the bar (INFO, with the fix).
    assert statuses(lines) == ["INFO"] and "main/gw01, main/gw02" in lines[0][1]
    fake.write_file(data, fake.projections("main", 1), "main", 1)
    fake.write_file(data, fake.projections("main", 2), "main", 2)
    assert statuses(check.check_live_files(record.live_record(data, vf), data)) == ["OK"]
    fake.write_file(data, fake.projections("main", 3), "main", 3)  # no results yet
    assert statuses(check.check_live_files(record.live_record(data, vf), data)) == ["INFO", "OK"]
    fake.write_file(data, fake.projections("main", 2), "main", 2, saved_at=fake.deadline(2) + pd.Timedelta(hours=1))
    assert "PROBLEM" in statuses(check.check_live_files(record.live_record(data, vf), data))


def test_live_against_backtest_rule():
    assert statuses(check.check_live_vs_backtest(None)) == ["INFO"]
    base = {"gameweeks": [13, 14], "live_bias": 0.0, "bt_bias": 0.0}
    assert statuses(check.check_live_vs_backtest({**base, "rows": 500, "live_mae": 2.0, "bt_mae": 1.0})) == ["INFO"]
    assert statuses(check.check_live_vs_backtest({**base, "rows": 1200, "live_mae": 1.05, "bt_mae": 1.0})) == ["OK"]
    assert statuses(check.check_live_vs_backtest({**base, "rows": 1200, "live_mae": 0.80, "bt_mae": 1.0})) == ["OK"]
    assert statuses(check.check_live_vs_backtest({**base, "rows": 1200, "live_mae": 1.2, "bt_mae": 1.0})) == ["PROBLEM"]


def test_live_against_backtest_uses_the_same_rows(two):
    data, vf = two
    live = record.live_record(data, vf)
    bt = record.backtest_record(data, vf, bt=fake.backtest_frame())
    cmp = check.live_vs_backtest(live, bt)
    single = live.rows[(live.rows["variant"] == "main") & (live.rows["n_fixtures"] == 1)]
    assert cmp["rows"] == len(single)  # the back-test has single-match gameweeks only
    assert cmp["gameweeks"] == [1, 2, 3, 4]


def test_run_checks_on_the_fake_world(two, monkeypatch):
    data, vf = two
    monkeypatch.setattr(check, "check_example_table", lambda err, main="main": [("OK", "fake world")])
    report = check.run_checks(data, vf, bt_rows=fake.backtest_frame())
    lines = report["results"]
    assert not [t for s, t in lines if s == "PROBLEM"], lines
    assert report["live_vs_bt"]["rows"] > 0
    assert any(s == "OK" and t.startswith("Variant comparison (live)") for s, t in lines)
    # step 11a: main is live from GW1 here, so every gameweek comes from the saved files
    assert ("INFO", "Expected so far: 24 players, GW1 to GW4, 0 gameweeks from the back-test, 0 left out.") in lines


def test_pick_averages_use_common_gameweeks():
    pq = pd.DataFrame({"variant": "main", "season": "x", "gameweek": [1, 1, 1, 2, 2], "ranked_by":
                       ["variant", "fpl", "season_average", "variant", "season_average"],
                       "top_5": [6.0, 4.0, 5.0, 100.0, 100.0], "top_10": 1.0, "top_20": 1.0})
    pa = check.pick_averages(pq).set_index("ranked_by")
    assert pa.loc["variant", "top_5"] == 6.0 and pa.loc["variant", "gameweeks"] == 1  # GW2 has no FPL ranking


def test_the_report_prints_both_records(two, monkeypatch, capsys):
    data, vf = two
    monkeypatch.setattr(check, "check_example_table", lambda err, main="main": [("OK", "fake world")])
    report = check.run_checks(data, vf, bt_rows=fake.backtest_frame())
    monkeypatch.setattr(check, "run_checks", lambda: report)
    assert check.main() == 0
    out = capsys.readouterr().out
    assert "Back-test record, b" in out and "Live record, main" in out and "Live against back-test" in out
    assert "1-point above 3" in out and "Average error: ±" in out and "Result: all checks OK." in out
