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


# ---------- step 5b: the field check (risk R14) ----------

FIELDS = ("id", "web_name", "team", "element_type", "now_cost", "status", "chance_of_playing_next_round", "news",
          "ep_next", "code")


def daily_players(tmp_path, day, n=600, clubs=20, header=FIELDS, rename=None):
    """A daily players file with n players spread over the clubs. One player in ten has a flag and news.
    rename: (old, new) renames one column, as FPL would."""
    if rename:
        header = tuple(rename[1] if h == rename[0] else h for h in header)
    rows = []
    for i in range(1, n + 1):
        flagged = i % 10 == 0
        values = {"id": i, "web_name": f"P{i}", "team": 1 + i % clubs, "element_type": 1 + i % 4, "now_cost": 50,
                  "status": "d" if flagged else "a", "chance_of_playing_next_round": 75 if flagged else "",
                  "news": "Knock - 75% chance of playing" if flagged else "", "ep_next": "2.5", "code": 1000 + i}
        if rename:
            values[rename[1]] = values.pop(rename[0])
        rows.append([str(values[h]) for h in header])
    players_file(tmp_path / "daily" / f"{day}.csv.gz", header, rows)


def test_player_data_ok(tmp_path):
    daily_players(tmp_path, "2026-11-29", n=600)
    daily_players(tmp_path, "2026-11-30", n=601)
    res = check.check_players(tmp_path)
    assert res == [("OK", "Player data: 2026-11-30 has 601 players from 20 clubs, and every field the model uses has "
                          "values, against 2026-11-29's file (600 players).")]


def test_a_renamed_field_is_a_problem(tmp_path):
    """R14's "Done when": a test with a renamed field gives PROBLEM. The file still saves the old name, empty."""
    daily_players(tmp_path, "2026-11-29")
    daily_players(tmp_path, "2026-11-30", rename=("chance_of_playing_next_round", "chance_next_round"),
                  header=FIELDS)
    res = check.check_players(tmp_path)
    assert ("PROBLEM", "Player data: 2026-11-30: chance_of_playing_next_round is empty in every row "
                       "(FPL may have renamed or dropped it).") in res
    assert "OK" not in statuses(res)


def test_a_field_saved_empty_is_a_problem(tmp_path):
    """What the collector really writes after a rename: the column stays (DAILY_FIELDS), every value empty."""
    daily_players(tmp_path, "2026-11-30")
    path = tmp_path / "daily" / "2026-11-30.csv.gz"
    with gzip.open(path, "rt") as fh:
        lines = fh.read().splitlines()
    col = lines[0].split(",").index("ep_next")
    lines = [lines[0]] + [",".join("" if i == col else v for i, v in enumerate(l.split(","))) for l in lines[1:]]
    with gzip.open(path, "wt") as fh:
        fh.write("\n".join(lines) + "\n")
    assert any(s == "PROBLEM" and "ep_next is empty in every row" in t for s, t in check.check_players(tmp_path))


def test_a_fall_of_more_than_10_percent_is_a_problem(tmp_path):
    daily_players(tmp_path, "2026-11-29", n=700)
    daily_players(tmp_path, "2026-11-30", n=629)
    assert check.check_players(tmp_path) == [
        ("PROBLEM", "Player data: 2026-11-30: the player count fell by 10.1% (700 players in 2026-11-29's file, "
                    "629 now); the limit is 10%.")]
    daily_players(tmp_path, "2026-11-30", n=631)
    assert statuses(check.check_players(tmp_path)) == ["OK"]


def test_a_rise_is_a_note(tmp_path):
    daily_players(tmp_path, "2026-11-29", n=500)
    daily_players(tmp_path, "2026-11-30", n=600)
    assert statuses(check.check_players(tmp_path)) == ["OK", "INFO"]


def test_a_missing_club_is_a_problem(tmp_path):
    daily_players(tmp_path, "2026-11-30", clubs=19)
    assert ("PROBLEM", "Player data: 2026-11-30: 19 of 20 clubs have players.") in check.check_players(tmp_path)


def test_only_the_newest_file_counts(tmp_path):
    """Older files are frozen: a past problem would keep the check red for ever."""
    daily_players(tmp_path, "2026-11-28", rename=("news", "story"))
    daily_players(tmp_path, "2026-11-29")
    daily_players(tmp_path, "2026-11-30")
    assert statuses(check.check_players(tmp_path)) == ["OK"]


def test_player_data_no_daily_files_gives_no_line(tmp_path):
    assert check.check_players(tmp_path) == []


def test_the_check_runs_the_player_data_rule(tmp_path):
    daily_players(tmp_path, "2026-11-30", rename=("news", "story"))
    assert any(t.startswith("Player data: 2026-11-30: news is empty") for _, t in check.run_checks(tmp_path))
