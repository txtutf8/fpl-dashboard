"""Step 11.1a: season points by part (src/fpl/record/parts.py), on a hand-made season (fake_parts.py).
No test reads the real data/ folder."""

import pandas as pd
import pytest

import fake_parts as fake
from src.fpl import load
from src.fpl.record import check, parts

ALL_ITEMS = {"minutes", "goals_scored", "assists", "clean_sheets", "saves", "penalties_saved",
             "defensive_contribution", "bonus", "goals_conceded", "yellow_cards", "red_cards", "own_goals",
             "penalties_missed"}


def statuses(lines):
    return [s for s, _ in lines]


@pytest.fixture
def world(tmp_path):
    return fake.build(tmp_path / "data")


def row(t: pd.DataFrame, pid: int, gw: int) -> pd.Series:
    r = t[(t["player_id"] == pid) & (t["gameweek"] == gw)]
    assert len(r) == 1, (pid, gw, r)
    return r.iloc[0]


# ---------- the map ----------

def test_the_map_has_the_13_items_seen_and_eight_parts():
    assert set(parts.ITEMS) == ALL_ITEMS
    assert set(parts.ITEMS.values()) == set(parts.PARTS) and len(parts.PARTS) == 8
    assert parts.OTHER not in parts.PARTS


def test_the_hand_made_season_uses_every_item():
    seen = {n for players in fake.items(False).values() for matches in players.values() for _, s in matches
            for n, _, _ in s}
    assert seen == ALL_ITEMS


# ---------- the table ----------

def test_the_table_and_the_season_have_the_step_files_columns(world):
    t = parts.table(data_dir=world)
    assert list(t.columns) == ["player_id", "gameweek", "fixtures", *parts.PARTS, "other", "total"]
    assert t.dtypes.astype(str).to_dict() == parts.TABLE_COLUMNS
    s = parts.season(data_dir=world)
    assert list(s.columns) == ["player_id", *parts.PARTS, "other", "total", "weeks", "weeks_played"]
    assert s.dtypes.astype(str).to_dict() == parts.SEASON_COLUMNS


def test_each_item_goes_to_its_part(world):
    t = parts.table(data_dir=world)
    r = row(t, 11, 1)
    assert (r.playing, r.goals, r.assists, r.bonus, r.points_lost, r.total) == (2, 4, 3, 3, -1, 11)
    r = row(t, 12, 1)  # saves include saved penalties
    assert (r.playing, r.clean_sheets, r.saves, r.bonus, r.total) == (2, 4, 2 + 5, 1, 14)
    r = row(t, 21, 1)  # points lost: goals conceded and an own goal
    assert (r.playing, r.defending, r.points_lost, r.total) == (2, 2, -1 - 2, 1)
    r = row(t, 31, 1)  # points lost: a missed penalty and a red card
    assert (r.playing, r.points_lost, r.total) == (1, -2 - 3, -4)
    assert int(t["other"].abs().sum()) == 0


def test_the_parts_add_up_in_every_row(world):
    t = parts.table(data_dir=world)
    assert len(t) == 5 + 5 + 3  # GW3: clubs 3 and 4 do not play
    assert (t[[*parts.PARTS, "other"]].sum(axis=1) == t["total"]).all()
    assert parts.not_adding_up(t).empty


def test_points_lost_is_0_or_less(world):
    t = parts.table(data_dir=world)
    assert (t["points_lost"] <= 0).all() and t["points_lost"].min() < 0


def test_a_double_gameweek_sums_both_matches(world):
    t = parts.table(data_dir=world)
    r = row(t, 11, 2)
    assert (r.fixtures, r.playing, r.goals, r.total) == (2, 2 + 2, 8, 12)
    r = row(t, 12, 2)
    assert (r.fixtures, r.playing, r.saves, r.points_lost, r.total) == (2, 2, 1, -2, 1)
    r = row(t, 21, 2)  # on the bench in both matches: a row of 0 points, two fixtures
    assert (r.fixtures, r.total) == (2, 0)
    assert set(t.loc[t["gameweek"] == 1, "fixtures"]) == {1}


def test_a_blank_gameweek_has_no_row(world):
    t = parts.table(data_dir=world)
    assert set(t.loc[t["gameweek"] == 3, "player_id"]) == {11, 12, 21}  # clubs 3 and 4 do not play
    s = parts.season(data_dir=world).set_index("player_id")
    assert s.loc[31, "weeks"] == 2 and s.loc[41, "weeks"] == 2


def test_points_in_a_gameweek_with_no_match_are_kept(tmp_path):
    odd = fake.element(31, [], total=1)  # FPL gives a point with no match: never seen, but no point is lost
    data = fake.build(tmp_path / "data", overrides={(3, 31): odd})
    t = parts.table(data_dir=data)
    r = row(t, 31, 3)
    assert (r.fixtures, r.total) == (0, 1)
    assert len(parts.not_adding_up(t)) == 1  # and the check names it


def test_an_unknown_item_goes_to_other(tmp_path):
    data = fake.build(tmp_path / "data", unknown=True)
    p = parts.read(data_dir=data)
    r = row(p.table, 31, 2)
    assert (r.other, r.playing, r.clean_sheets, r.total) == (2, 2, 1, 5)
    assert parts.not_adding_up(p.table).empty  # kept, never dropped: the row still adds up
    assert p.unknown.to_dict("records") == [{"item": "new_rule", "rows": 1, "points": 2}]
    assert parts.season(given=p).set_index("player_id").loc[31, "other"] == 2


def test_as_of_leaves_out_a_gameweek_known_later(world):
    before = fake.deadline(4) - pd.Timedelta(hours=1)  # GW3's results count from GW4's deadline (step 2)
    t = parts.table(as_of=before, data_dir=world)
    assert sorted(set(t["gameweek"])) == [1, 2]
    assert sorted(set(parts.table(as_of=fake.deadline(4), data_dir=world)["gameweek"])) == [1, 2, 3]
    assert sorted(set(parts.table(as_of=fake.deadline(2), data_dir=world)["gameweek"])) == [1]
    assert parts.table(as_of=fake.deadline(1), data_dir=world).empty
    s = parts.season(as_of=before, data_dir=world).set_index("player_id")
    assert s.loc[11, "weeks"] == 2 and s.loc[11, "total"] == 11 + 12


@pytest.mark.parametrize("hours", [-200, -1, 0, 24])
def test_the_gameweeks_are_step_2s(world, hours):
    when = fake.deadline(4) + pd.Timedelta(hours=hours)
    want = set(load.player_gameweeks(as_of=when, data_dir=world)["gameweek"].astype(int))
    assert set(parts.table(as_of=when, data_dir=world)["gameweek"]) == want


def test_a_missing_results_file_has_no_row(tmp_path):
    data = fake.build(tmp_path / "data", gameweeks=(1, 3))
    t = parts.table(data_dir=data)
    assert sorted(set(t["gameweek"])) == [1, 3]
    assert parts.season(data_dir=data).set_index("player_id").loc[11, "weeks"] == 2


def test_no_results_file_gives_empty_tables(tmp_path):
    data = fake.build(tmp_path / "data", gameweeks=())
    assert parts.table(data_dir=data).empty
    s = parts.season(data_dir=data)
    assert s.empty and list(s.columns) == list(parts.SEASON_COLUMNS)


# ---------- the season ----------

def test_the_season_sums_the_parts_and_counts_the_weeks(world):
    t = parts.table(data_dir=world)
    s = parts.season(data_dir=world).set_index("player_id")
    sums = t.groupby("player_id")[[*parts.PARTS, "other", "total"]].sum()
    for col in [*parts.PARTS, "other", "total"]:
        assert (s[col].astype(int) == sums[col].astype(int)).all(), col
    assert s.loc[11, "total"] == 25 and s.loc[11, "goals"] == 12 and s.loc[11, "weeks"] == 3
    assert s.loc[21, "weeks"] == 3 and s.loc[21, "weeks_played"] == 2  # GW2: two matches on the bench
    assert s.loc[41, "weeks"] == 2 and s.loc[41, "weeks_played"] == 0 and s.loc[41, "total"] == 0
    assert 51 not in s.index  # FPL lists him, but he has no results row


def test_the_season_equals_fpls_total(world):
    from src.fpl.record import so_far
    totals, _ = so_far.fpl_totals(world, 3)
    assert parts.season_differences(parts.season(data_dir=world), totals).empty


def test_no_total_from_fpl_stays_empty(tmp_path):
    odd = fake.element(11, fake.ITEMS[2][11], total=None)
    data = fake.build(tmp_path / "data", overrides={(2, 11): odd})
    p = parts.read(data_dir=data)
    assert pd.isna(row(p.table, 11, 2).total)
    assert pd.isna(parts.season(given=p).set_index("player_id").loc[11, "total"])
    assert len(parts.not_adding_up(p.table)) == 1


def test_nothing_is_written(world):
    before = sorted((p, p.stat().st_mtime_ns) for p in world.rglob("*"))
    parts.season(data_dir=world)
    check.check_parts(parts.read(data_dir=world), world)
    assert sorted((p, p.stat().st_mtime_ns) for p in world.rglob("*")) == before


# ---------- the check line ----------

def test_the_check_is_ok_on_the_hand_made_season(world):
    lines = check.check_parts(parts.read(data_dir=world), world)
    assert lines == [("OK", "Season points by part: 13 rows, GW1 to GW3; the parts equal FPL's points in every row; "
                            "the season equals FPL's total for 6 of 6 players (the GW4 deadline copy, saved 04 Sep "
                            "15:30 UTC).")]


def test_the_check_prints_problem_for_an_unknown_item(tmp_path):
    data = fake.build(tmp_path / "data", unknown=True)
    lines = check.check_parts(parts.read(data_dir=data), data)
    assert statuses(lines) == ["INFO", "PROBLEM"]
    assert "the parts equal FPL's points in every row" in lines[0][1]
    assert '"new_rule"' in lines[1][1] and "1 row, +2 points" in lines[1][1]


def test_the_check_prints_problem_for_a_row_that_does_not_add_up(tmp_path):
    odd = fake.element(12, fake.ITEMS[1][12], total=15)
    data = fake.build(tmp_path / "data", overrides={(1, 12): odd}, totals={12: 22})
    lines = check.check_parts(parts.read(data_dir=data), data)
    assert statuses(lines) == ["INFO", "PROBLEM"]
    assert "1 row: player 12 GW1: 14 against 15" in lines[1][1]


def test_the_check_prints_problem_for_a_season_that_differs(tmp_path):
    data = fake.build(tmp_path / "data", totals={21: 9})
    lines = check.check_parts(parts.read(data_dir=data), data)
    assert statuses(lines) == ["INFO", "PROBLEM"]
    assert "for 1 of 6 players: player 21: 7 against 9" in lines[1][1]


def test_a_missing_results_file_shows_in_the_check(tmp_path):
    data = fake.build(tmp_path / "data", gameweeks=(1, 3))
    lines = check.check_parts(parts.read(data_dir=data), data)
    assert "GW1 to GW3 (none for GW2)" in lines[0][1]
    assert statuses(lines) == ["INFO", "PROBLEM"]  # the season is short of GW2's points


def test_the_check_says_when_it_cannot_compare_the_season(tmp_path):
    data = fake.build(tmp_path / "data", copy=False)
    lines = check.check_parts(parts.read(data_dir=data), data)
    assert statuses(lines) == ["INFO"] and "no deadline copy of GW4" in lines[0][1]
    data = fake.build(tmp_path / "empty", gameweeks=())
    assert check.check_parts(parts.read(data_dir=data), data) == [
        ("INFO", "Season points by part: no gameweek with results yet.")]
