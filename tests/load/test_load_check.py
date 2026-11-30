import pandas as pd

from fake_data import build, element, gz
from src.fpl.load import check, loader


def statuses(results):
    return [s for s, _ in results]


def problems(results):
    return [t for s, t in results if s == "PROBLEM"]


def run(data_dir, n=1):
    tables = loader.load_all(data_dir=data_dir)
    return check.check_tables(tables) + check.check_as_of(data_dir, tables["gameweeks"], n=n)


def test_fake_season_is_all_ok(tmp_path):
    results = run(build(tmp_path))
    assert problems(results) == []
    assert any("Team IDs: 1 player-gameweek rows have no club" in t for s, t in results if s == "INFO")
    assert ("OK", "Player codes: all 18 rows in players have a code (6 players).") in results


def code_results(tables):
    return [(s, t) for s, t in check.check_tables(tables) if t.startswith("Player codes:")]


def test_row_without_code_is_a_problem(tmp_path):
    tables = loader.load_all(data_dir=build(tmp_path))
    tables["players"].loc[0, "player_code"] = pd.NA
    res = code_results(tables)
    assert res[0][0] == "PROBLEM" and "1 rows in players have no code" in res[0][1]


def test_one_id_with_two_codes_is_a_problem(tmp_path):
    tables = loader.load_all(data_dir=build(tmp_path))
    pl = tables["players"]
    pl.loc[(pl.player_id == 10) & (pl.source == "deadline"), "player_code"] = 9999
    res = code_results(tables)
    assert res[-1][0] == "PROBLEM" and "1 player IDs have more than one code (10)" in res[-1][1]


def test_one_code_for_two_ids_is_a_problem(tmp_path):
    tables = loader.load_all(data_dir=build(tmp_path))
    pl = tables["players"]
    pl.loc[pl.player_id == 11, "player_code"] = pl.loc[pl.player_id == 10, "player_code"].iloc[0]
    res = code_results(tables)
    assert res[-1][0] == "PROBLEM" and "1 codes belong to more than one player ID" in res[-1][1]


def test_no_codes_yet_is_info(tmp_path):
    tables = loader.load_all(data_dir=build(tmp_path))
    tables["players"]["player_code"] = pd.NA
    assert statuses(code_results(tables)) == ["INFO"]


def test_run_checks_reports_counts(tmp_path):
    counts, results = check.run_checks(build(tmp_path))
    assert counts["player_gameweeks"] == 11 and counts["teams"] == 4
    # The fake season has no GW9, so the as-of rule reports INFO.
    assert statuses(results)[-1] == "INFO"


def test_goals_mismatch_is_a_problem(tmp_path):
    build(tmp_path)
    gz(tmp_path / "gameweeks" / "gw01.json.gz", {"elements": [element(10, [1], minutes=90, goals_scored=1)]})
    assert any(t.startswith("Goals:") and "GW1: players 1, matches 3" in t for t in problems(run(tmp_path)))


def test_unknown_player_is_a_problem(tmp_path):
    build(tmp_path)
    gz(tmp_path / "gameweeks" / "gw01.json.gz", {"elements": [
        element(10, [1], minutes=90, goals_scored=2), element(20, [1], minutes=90, goals_scored=1),
        element(999, [2])]})
    assert any(t.startswith("Player IDs: 1 ") for t in problems(run(tmp_path)))


def test_too_many_minutes_is_a_problem(tmp_path):
    build(tmp_path)
    gz(tmp_path / "gameweeks" / "gw01.json.gz", {"elements": [
        element(10, [1], minutes=95, goals_scored=2), element(20, [1], minutes=90, goals_scored=1)]})
    assert any(t.startswith("Minutes: 1 rows") for t in problems(run(tmp_path)))


def test_missing_season_file_is_a_problem_not_a_crash(tmp_path):
    counts, results = check.run_checks(tmp_path)
    assert counts == {} and statuses(results) == ["PROBLEM"]


# ---------- step 1.6: set-piece orders ----------

def set_piece_results(tables):
    return [(s, t) for s, t in check.check_tables(tables) if t.startswith("Set-piece orders:")]


def test_set_piece_orders_ok_and_older_list_info(tmp_path):
    res = set_piece_results(loader.load_all(data_dir=build(tmp_path)))
    assert res == [
        ("OK", "Set-piece orders: 2 of 3 saved player lists have orders. Every value is empty or a whole number from 1."),
        ("INFO", "Set-piece orders: 1 older player list (2026-08-05) has no orders. "
                 "It is from before step 1.6. Its rows stay empty."),
    ]


def test_set_piece_order_below_1_is_a_problem(tmp_path):
    tables = loader.load_all(data_dir=build(tmp_path))
    pl = tables["players"]
    pl.loc[(pl.player_id == 20) & (pl.source == "deadline"), "direct_freekicks_order"] = 0
    res = set_piece_results(tables)
    assert res[0] == ("PROBLEM", "Set-piece orders: 1 value is not a whole number from 1.")


def test_missing_set_piece_column_is_a_problem(tmp_path):
    tables = loader.load_all(data_dir=build(tmp_path))
    tables["players"] = tables["players"].drop(columns="penalties_order")
    assert statuses(set_piece_results(tables)) == ["PROBLEM"]


def test_no_set_piece_orders_yet_is_info(tmp_path):
    tables = loader.load_all(data_dir=build(tmp_path))
    tables["players"][["penalties_order", "corners_and_indirect_freekicks_order", "direct_freekicks_order"]] = pd.NA
    assert statuses(set_piece_results(tables)) == ["INFO"]
