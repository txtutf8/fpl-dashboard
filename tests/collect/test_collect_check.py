from datetime import date
import gzip
import json

import pytest

from src.fpl.collect import check


def gz(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt") as fh:
        json.dump(payload, fh)


def good_gameweek(path):
    stats = {"minutes": 90, "total_points": 2, "expected_goals": "0.1", "expected_assists": "0.0"}
    gz(path, {"elements": [{"id": i, "stats": stats} for i in range(600)]})


def statuses(results):
    return [s for s, _ in results]


def test_gameweeks_ok_and_gap(tmp_path):
    good_gameweek(tmp_path / "gameweeks" / "gw01.json.gz")
    good_gameweek(tmp_path / "gameweeks" / "gw03.json.gz")
    res = check.check_gameweeks(tmp_path)
    assert res[0][0] == "PROBLEM" and "missing GW 2" in res[0][1]
    assert res[1][0] == "OK"


def test_gameweek_with_too_few_players(tmp_path):
    gz(tmp_path / "gameweeks" / "gw01.json.gz", {"elements": [{"id": 1, "stats": {}}]})
    assert "PROBLEM" in statuses(check.check_gameweeks(tmp_path))


def test_daily_fresh_and_stale(tmp_path):
    folder = tmp_path / "daily"
    folder.mkdir()
    (folder / "2026-11-28.csv.gz").write_bytes(b"x")
    assert statuses(check.check_daily(tmp_path, date(2026, 11, 29))) == ["OK", "INFO"]
    assert statuses(check.check_daily(tmp_path, date(2026, 12, 5)))[0] == "PROBLEM"


def test_daily_gap(tmp_path):
    folder = tmp_path / "daily"
    folder.mkdir()
    for d in ("2026-11-28", "2026-11-30"):
        (folder / f"{d}.csv.gz").write_bytes(b"x")
    assert "PROBLEM" in statuses(check.check_daily(tmp_path, date(2026, 11, 30)))


def test_deadline_snapshot_saved_late(tmp_path):
    d = tmp_path / "deadlines" / "gw13"
    gz(d / "bootstrap.json.gz", {})
    gz(d / "fixtures.json.gz", [])
    (d / "meta.json").write_text(json.dumps({"gameweek": 13, "deadline_time": "2026-11-28T11:00:00Z",
                                              "saved_at": "2026-11-28T11:05:00+00:00"}))
    res = check.check_deadlines(tmp_path)
    assert any(s == "PROBLEM" and "after the deadline" in t for s, t in res)


def test_no_deadlines_is_info(tmp_path):
    assert statuses(check.check_deadlines(tmp_path)) == ["INFO"]


def _gz_with_time(path, seconds):
    import gzip as _gzip
    path.parent.mkdir(parents=True, exist_ok=True)
    with _gzip.GzipFile(filename=str(path), mode="wb", mtime=seconds) as fh:
        fh.write(b"id\n1\n")


def test_save_times_ok(tmp_path):
    _gz_with_time(tmp_path / "daily" / "2026-11-28.csv.gz", 1795856400)  # 2026-11-28 09:00 UTC
    assert statuses(check.check_save_times(tmp_path)) == ["OK"]


def test_save_time_missing_or_wrong_day(tmp_path):
    _gz_with_time(tmp_path / "daily" / "2026-11-28.csv.gz", 0)                    # no time
    _gz_with_time(tmp_path / "daily" / "2026-11-28-season.json.gz", 1795942800)   # next day
    res = check.check_save_times(tmp_path)
    assert statuses(res) == ["PROBLEM"] and "2 daily files" in res[0][1]


def players_file(path, header, rows):
    """A daily players file with these columns and rows."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", newline="") as fh:
        fh.write(",".join(header) + "\n" + "".join(",".join(r) + "\n" for r in rows))


OLD = (["id", "web_name"], [["1", "A"], ["2", "B"]])                      # before step 2.1: no code
NEW = (["id", "web_name", "code"], [["1", "A", "501"], ["2", "B", "502"]])


def test_codes_none_yet_is_info(tmp_path):
    players_file(tmp_path / "daily" / "2026-11-28.csv.gz", *OLD)
    assert statuses(check.check_codes(tmp_path)) == ["INFO"]


def test_codes_ok_and_old_files_info(tmp_path):
    players_file(tmp_path / "daily" / "2026-11-28.csv.gz", *OLD)
    players_file(tmp_path / "daily" / "2026-11-29.csv.gz", *OLD)
    players_file(tmp_path / "daily" / "2026-11-30.csv.gz", *NEW)
    res = check.check_codes(tmp_path)
    assert statuses(res) == ["OK", "INFO"]
    assert "from 2026-11-30 on" in res[0][1]
    assert "2 older daily players files (2026-11-28 to 2026-11-29)" in res[1][1]


@pytest.mark.parametrize("later", [
    OLD,                                                       # the code column is gone again
    (["id", "code"], [["1", "501"], ["2", ""]]),               # one player has no code
    (["id", "code"], [["1", "501"], ["2", "501"]]),            # one code twice
])
def test_codes_missing_after_the_first_coded_file_is_a_problem(tmp_path, later):
    players_file(tmp_path / "daily" / "2026-11-30.csv.gz", *NEW)
    players_file(tmp_path / "daily" / "2026-12-01.csv.gz", *later)
    res = check.check_codes(tmp_path)
    assert res[0][0] == "PROBLEM" and "2026-12-01.csv.gz" in res[0][1]


def test_codes_no_daily_files_gives_no_line(tmp_path):
    assert check.check_codes(tmp_path) == []



# ---------- step 1.6: set-piece orders ----------

ORDERS = ["penalties_order", "corners_and_indirect_freekicks_order", "direct_freekicks_order"]


def orders_file(day, rows, tmp_path, header=("id", "team", "code", *ORDERS)):
    """A daily players file. rows: (id, team, penalties, corners, direct free kicks); "" = no order."""
    players_file(tmp_path / "daily" / f"{day}.csv.gz", list(header),
                 [[str(r[0]), str(r[1]), str(500 + r[0]), *map(str, r[2:])][:len(header)] for r in rows])


TWO_CLUBS = [(1, 1, 1, 1, 1), (2, 1, 2, "", ""), (3, 2, 1, 1, 1), (4, 2, "", 2, 2)]  # one taker of each kind per club


def test_set_pieces_none_yet_is_info(tmp_path):
    players_file(tmp_path / "daily" / "2026-11-30.csv.gz", *NEW)
    res = check.check_set_pieces(tmp_path)
    assert statuses(res) == ["INFO"] and "no daily players file has set-piece orders yet" in res[0][1]


def test_set_pieces_ok_and_old_files_info(tmp_path):
    players_file(tmp_path / "daily" / "2026-11-30.csv.gz", *NEW)
    orders_file("2026-12-01", TWO_CLUBS, tmp_path)
    orders_file("2026-12-02", TWO_CLUBS, tmp_path)
    res = check.check_set_pieces(tmp_path)
    assert statuses(res) == ["OK", "INFO"]
    assert "all 2 daily players files from 2026-12-01 on have the three order columns" in res[0][1]
    assert "1 older daily players file (2026-11-30) has no orders. It is from before step 1.6." in res[1][1]


def test_two_first_choice_takers_at_one_club_is_info(tmp_path):
    # Review, 30 Nov 2026: FPL lists two first-choice takers at times (past seasons: corners, free kicks). Not a PROBLEM.
    orders_file("2026-12-01", [(1, 1, 1, 1, 1), (2, 1, 1, "", ""), (3, 2, 1, 1, 1)], tmp_path)
    gz(tmp_path / "daily" / "2026-12-01-season.json.gz", {"teams": [{"id": 1, "short_name": "ARS"},
                                                                    {"id": 2, "short_name": "AVL"}]})
    res = check.check_set_pieces(tmp_path)
    assert statuses(res) == ["OK", "INFO"]
    assert res[1] == ("INFO", "Set-piece orders: a club lists more than one first-choice taker (order 1) in 1 case: "
                              "2026-12-01 ARS penalties (2 players). FPL does this at times (past seasons: corners, free kicks). "
                              "Step 4.3 decides how to use them.")


def test_club_with_no_first_choice_taker_is_info(tmp_path):
    orders_file("2026-12-01", [(1, 1, 1, 1, 1), (3, 2, 2, 1, "")], tmp_path)  # club 2: no penalty or free-kick taker
    res = check.check_set_pieces(tmp_path)
    assert statuses(res) == ["OK", "INFO"]
    assert res[1][1] == ("Set-piece orders: in the newest file (2026-12-01), some clubs have no first-choice taker. "
                         "penalties: club 2; direct free kicks: club 2. FPL may not set one.")


@pytest.mark.parametrize("header", [("id", "team", "code"), ("id", "team", "code", *ORDERS[:2])])
def test_set_piece_columns_missing_after_the_first_file_with_orders_is_a_problem(tmp_path, header):
    orders_file("2026-12-01", TWO_CLUBS, tmp_path)
    orders_file("2026-12-02", TWO_CLUBS, tmp_path, header=header)
    res = check.check_set_pieces(tmp_path)
    assert res[0][0] == "PROBLEM" and "2026-12-02.csv.gz" in res[0][1]


def test_set_pieces_no_daily_files_gives_no_line(tmp_path):
    assert check.check_set_pieces(tmp_path) == []
