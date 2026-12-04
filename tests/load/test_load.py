
import gzip
import json
import pandas as pd
import pytest

from fake_data import (DEADLINES, FIXTURES, OLD_F7_KICKOFF, PLAYERS, SET_PIECES, build, code, daily_files, element, gz,
                       orders, write_gz)
from src.fpl import load
from src.fpl.load import loader


@pytest.fixture
def data_dir(tmp_path):
    return build(tmp_path)


def test_every_table_has_the_contract_columns(data_dir):
    tables = load.load_all(data_dir=data_dir)
    for name, df in tables.items():
        assert list(df.columns) == list(loader.COLUMNS[name]), name
        assert len(df) > 0, name


def test_players_price_in_pounds_and_position_as_word(data_dir):
    p = load.players(data_dir=data_dir)
    striker = p[(p.player_id == 10) & (p.date == "2026-08-12")].iloc[0]
    assert striker["price"] == 10.5
    assert striker["position"] == "FWD"
    assert set(p.position) == {"GK", "DEF", "MID", "FWD"}
    assert len(p) == 18  # 6 players x (2 daily files + 1 deadline snapshot)


def test_missing_values_stay_empty(data_dir):
    p = load.players(data_dir=data_dir)
    keeper = p[p.player_id == 11].set_index("date")["chance_next"]
    assert keeper[pd.Timestamp("2026-08-05")] == 75
    assert pd.isna(keeper[pd.Timestamp("2026-08-12")])  # FPL gave no chance: not "100"
    others = p[p.player_id != 11]
    assert others["news"].isna().all()  # empty in the CSV and "" in the snapshot: both stay empty
    assert others.loc[others.source == "deadline", "chance_next"].isna().all()


def test_missing_stat_stays_empty(tmp_path):
    build(tmp_path)
    el = element(10, [1], minutes=90)
    del el["stats"]["clearances_blocks_interceptions"]  # older seasons have no CBIT
    gz(tmp_path / "gameweeks" / "gw01.json.gz", {"elements": [el]})
    row = load.player_gameweeks(data_dir=tmp_path).query("gameweek == 1").iloc[0]
    assert pd.isna(row["cbit"])
    assert row["minutes"] == 90


def test_double_gameweek_is_one_row_with_summed_stats(data_dir):
    pg = load.player_gameweeks(data_dir=data_dir)
    row = pg[(pg.player_id == 10) & (pg.gameweek == 2)]
    assert len(row) == 1
    row = row.iloc[0]
    assert row["n_fixtures"] == 2 and row["minutes"] == 180 and row["starts"] == 2
    assert row["xg"] == pytest.approx(0.8)


def test_team_from_match_and_from_player_lists(data_dir):
    pg = load.player_gameweeks(data_dir=data_dir).set_index(["player_id", "gameweek"])["team_id"]
    assert pg[(10, 1)] == 1    # played: his side in the match stats
    assert pg[(30, 2)] == 3    # played twice in the double gameweek
    assert pg[(11, 2)] == 1    # did not play: club 1 is in the player lists and in both matches
    assert pd.isna(pg[(12, 1)])  # lists show club 4 only, but club 4 did not play in his fixture


def test_teams_gameweeks_fixtures(data_dir):
    assert load.teams(data_dir=data_dir).set_index("team_id").at[1, "name"] == "New Name"
    gws = load.gameweeks(data_dir=data_dir)
    assert gws.finished.tolist() == [True, True, False]
    fx = load.fixtures(data_dir=data_dir).set_index("fixture_id")
    assert fx.at[1, "home_goals"] == 2 and fx.at[1, "away_goals"] == 1
    assert pd.isna(fx.at[6, "home_goals"]) and not fx.at[6, "finished"]
    assert load.deadline(2, data_dir) == pd.Timestamp(DEADLINES[2])


def test_as_of_gameweek_2_deadline_holds_only_gameweek_1(data_dir):
    as_of = load.deadline(2, data_dir)
    t = load.load_all(as_of, data_dir)
    assert set(t["player_gameweeks"].gameweek) == {1}
    assert t["gameweeks"].finished.tolist() == [True, False, False]
    fx = t["fixtures"].set_index("fixture_id")
    assert fx.at[1, "finished"] and fx.at[1, "home_goals"] == 2
    assert not fx.at[3, "finished"] and pd.isna(fx.at[3, "home_goals"])  # GW2 match is not played yet
    assert set(t["players"].date) == {pd.Timestamp("2026-08-05")}        # the 12 Aug list does not exist yet
    assert t["deadline_snapshots"].empty
    assert t["teams"].set_index("team_id").at[1, "name"] == "Old Name"


def test_as_of_match_result_shows_3_hours_after_kickoff(data_dir):
    before = load.fixtures("2026-08-10T21:59:00Z", data_dir).set_index("fixture_id")
    after = load.fixtures("2026-08-10T22:00:00Z", data_dir).set_index("fixture_id")
    assert pd.isna(before.at[5, "home_goals"]) and not before.at[5, "finished"]
    assert after.at[5, "away_goals"] == 2 and after.at[5, "finished"]


def test_as_of_gameweek_results_wait_for_next_deadline(data_dir):
    # All GW2 matches ended on 10 Aug, but GW2 stats show only from the GW3 deadline.
    mid_week = load.player_gameweeks("2026-08-13T00:00:00Z", data_dir)
    assert set(mid_week.gameweek) == {1}
    at_deadline = load.player_gameweeks(load.deadline(3, data_dir), data_dir)
    assert set(at_deadline.gameweek) == {1, 2}


def test_daily_players_file_counts_from_its_real_save_time(data_dir):
    p = load.players(data_dir=data_dir)
    assert set(p.loc[p.date == "2026-08-12", "saved_at"]) == {pd.Timestamp("2026-08-12T05:00:00Z")}
    assert set(load.players("2026-08-12T04:59:59Z", data_dir).date) == {pd.Timestamp("2026-08-05")}
    assert pd.Timestamp("2026-08-12") in set(load.players("2026-08-12T05:00:00Z", data_dir).date)


NEW_F7_KICKOFF = pd.Timestamp(next(f[2] for f in FIXTURES if f[0] == 7))


def club_1_name(as_of, data_dir):
    return load.teams(as_of, data_dir).set_index("team_id").at[1, "name"]


def f7_kickoff(as_of, data_dir):
    return load.fixtures(as_of, data_dir).set_index("fixture_id").at[7, "kickoff_time"]


def test_daily_season_and_fixtures_files_count_from_their_real_save_time(data_dir):
    # The 12 Aug files were saved at 05:00 UTC. Before that, the 5 Aug files are the newest.
    assert club_1_name("2026-08-12T04:59:59Z", data_dir) == "Old Name"
    assert club_1_name("2026-08-12T05:00:00Z", data_dir) == "New Name"
    assert f7_kickoff("2026-08-12T04:59:59Z", data_dir) == pd.Timestamp(OLD_F7_KICKOFF)
    assert f7_kickoff("2026-08-12T05:00:00Z", data_dir) == NEW_F7_KICKOFF
    # gameweeks reads the season file too
    assert load.gameweeks("2026-08-12T05:00:00Z", data_dir).deadline_time.tolist() == \
        [pd.Timestamp(d) for d in DEADLINES.values()]


@pytest.mark.parametrize("kind", ["players", "season", "fixtures"])
@pytest.mark.parametrize("header_time", ["0", "2026-08-11T23:00:00Z", "2026-08-13T01:00:00Z"])
def test_daily_file_with_no_or_wrong_header_time_counts_from_the_next_day(tmp_path, kind, header_time):
    build(tmp_path)
    daily_files(tmp_path, "2026-08-12", header_time, kinds=(kind,))
    before, after = "2026-08-12T23:59:59Z", "2026-08-13T00:00:00Z"
    if kind == "players":
        p = load.players(data_dir=tmp_path)
        assert set(p.loc[p.date == "2026-08-12", "saved_at"]) == {pd.Timestamp(after)}
        assert pd.Timestamp("2026-08-12") not in set(load.players(before, tmp_path).date)
        assert pd.Timestamp("2026-08-12") in set(load.players(after, tmp_path).date)
    elif kind == "season":
        assert club_1_name(before, tmp_path) == "Old Name"
        assert club_1_name(after, tmp_path) == "New Name"
    else:
        assert f7_kickoff(before, tmp_path) == pd.Timestamp(OLD_F7_KICKOFF)
        assert f7_kickoff(after, tmp_path) == NEW_F7_KICKOFF


def test_players_include_deadline_snapshot_rows(data_dir):
    p = load.players(data_dir=data_dir)
    snap = p[p.source == "deadline"].set_index("player_id")
    assert len(snap) == 6
    assert set(snap.saved_at) == {pd.Timestamp("2026-08-15T08:00:00Z")}
    assert set(snap.date) == {pd.Timestamp("2026-08-15")}
    assert snap.at[11, "status"] == "d" and snap.at[11, "chance_next"] == 50
    assert snap.at[11, "news"] == "Knock - 50% chance of playing"
    assert snap.at[10, "price"] == 10.6 and snap.at[10, "position"] == "FWD"
    assert set(p[p.source == "daily"].date) == {pd.Timestamp("2026-08-05"), pd.Timestamp("2026-08-12")}


def test_as_of_deadline_snapshot_rows_in_players_from_saved_time(data_dir):
    assert "deadline" not in set(load.players("2026-08-15T07:59:00Z", data_dir).source)
    assert (load.players("2026-08-15T08:00:00Z", data_dir).source == "deadline").sum() == 6


def test_as_of_before_any_file_uses_the_oldest_file(data_dir):
    t = load.teams("2026-07-01", data_dir)  # text with no zone counts as UTC
    assert t.set_index("team_id").at[1, "name"] == "Old Name"
    fx = load.fixtures("2026-07-01", data_dir)
    assert len(fx) == 7 and not fx.finished.any() and fx.home_goals.isna().all()
    assert load.players("2026-07-01", data_dir).empty


def test_as_of_deadline_snapshot_from_saved_time(data_dir):
    assert load.deadline_snapshots("2026-08-15T07:59:00Z", data_dir).empty
    snaps = load.deadline_snapshots("2026-08-15T08:00:00Z", data_dir)
    assert snaps.gameweek.tolist() == [3]
    assert snaps.path.iloc[0].endswith("gw03")


def test_last_gameweek_counts_as_known_1_day_after_last_kickoff():
    gws = pd.DataFrame({"gameweek": [37, 38],
                        "deadline_time": pd.to_datetime(["2027-05-15T10:00Z", "2027-05-23T13:30Z"], utc=True)})
    fx = pd.DataFrame({"gameweek": [37, 38],
                       "kickoff_time": pd.to_datetime(["2027-05-16T15:00Z", "2027-05-23T15:00Z"], utc=True)})
    known = loader._known_from(gws, fx)
    assert known.tolist() == [pd.Timestamp("2027-05-23T13:30Z"), pd.Timestamp("2027-05-24T15:00Z")]


def test_no_season_file_gives_a_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="No season file"):
        load.teams(data_dir=tmp_path)


def test_loader_never_writes_to_data(data_dir):
    before = {p: p.read_bytes() for p in data_dir.rglob("*") if p.is_file()}
    load.load_all(data_dir=data_dir)
    load.load_all(load.deadline(2, data_dir), data_dir)
    after = {p: p.read_bytes() for p in data_dir.rglob("*") if p.is_file()}
    assert before == after


# ---------- step 2.1: player codes ----------

def test_player_code_in_every_row(data_dir):
    p = load.players(data_dir=data_dir)
    assert p["player_code"].notna().all()
    assert (p["player_code"] == p["player_id"].map(code)).all()


def test_list_from_before_step_2_1_gets_the_code_from_the_player_id(data_dir):
    # The 5 Aug file has no code column. Its rows get the code of the same ID from the 12 Aug file.
    p = load.players(data_dir=data_dir)
    old = p[p.date == "2026-08-05"].set_index("player_id")["player_code"]
    assert len(old) == len(PLAYERS)
    assert old.to_dict() == {pid: code(pid) for pid, *_ in PLAYERS}


def test_code_fill_does_not_wait_for_the_time_limit(data_dir):
    # As of 6 Aug only the 5 Aug list exists. The code is a fixed label, so the rows still get it.
    p = load.players("2026-08-06T00:00:00Z", data_dir)
    assert set(p.date) == {pd.Timestamp("2026-08-05")}
    assert p["player_code"].notna().all()


def test_code_stays_empty_if_no_list_gives_one(tmp_path):
    build(tmp_path)
    # Player 99 is only in the old 5 Aug file, which has no codes. No list gives his code.
    text = "id,web_name,team,element_type,now_cost\n10,Striker,1,4,105\n99,Gone,2,3,45\n"
    write_gz(tmp_path / "daily" / "2026-08-05.csv.gz", text, "2026-08-05T05:00:00Z")
    p = load.players(data_dir=tmp_path)
    old = p[p.date == "2026-08-05"].set_index("player_id")["player_code"]
    assert old[10] == code(10)
    assert pd.isna(old[99])


def test_only_lists_without_codes_give_empty_codes(tmp_path):
    daily_files(tmp_path, "2026-08-05", "2026-08-05T05:00:00Z")  # an old file only: no codes anywhere
    p = load.players(data_dir=tmp_path)
    assert len(p) == len(PLAYERS) and p["player_code"].isna().all()


def test_code_from_the_deadline_snapshot(data_dir):
    snap = load.players(data_dir=data_dir).query("source == 'deadline'").set_index("player_id")
    assert snap.at[10, "player_code"] == code(10)



# ---------- step 1.6: set-piece orders ----------

def test_set_piece_orders_come_from_each_list(data_dir):
    p = load.players(data_dir=data_dir)
    for col in SET_PIECES:
        assert str(p[col].dtype) == "Int64", col
    new = p[p.date == "2026-08-12"].set_index("player_id")
    for pid, *_ in PLAYERS:
        for col, value in orders(pid).items():
            assert (pd.isna(new.at[pid, col]) if value is None else new.at[pid, col] == value), (pid, col)


def test_list_from_before_step_1_6_keeps_empty_orders(data_dir):
    # The 5 Aug file has no order columns. A later list has orders, but the loader never fills them in.
    p = load.players(data_dir=data_dir)
    old = p[p.date == "2026-08-05"]
    assert len(old) == len(PLAYERS)
    assert old[SET_PIECES].isna().all().all()


def test_deadline_rows_take_the_orders_from_the_copy(data_dir):
    snap = load.players(data_dir=data_dir).query("source == 'deadline'").set_index("player_id")
    assert snap.at[12, "penalties_order"] == 1 and snap.at[40, "penalties_order"] == 2  # club 4's new taker
    assert snap.at[20, "corners_and_indirect_freekicks_order"] == 1
    assert pd.isna(snap.at[11, "direct_freekicks_order"])


def penalty_taker(as_of, data_dir, club=4):
    """The first-choice penalty taker of a club in the newest list at as_of."""
    p = load.players(as_of, data_dir)
    newest = p[p.saved_at == p.saved_at.max()]
    return int(newest.loc[(newest.team_id == club) & (newest.penalties_order == 1), "player_id"].iloc[0])


def test_set_piece_orders_follow_the_time_limit(data_dir):
    # An order is news: as of a time, a row shows the order saved in its own list.
    assert penalty_taker("2026-08-15T07:59:00Z", data_dir) == 40  # the 12 Aug list
    assert penalty_taker("2026-08-15T08:00:00Z", data_dir) == 12  # the GW3 deadline copy


def test_chip_windows_come_from_the_deadline_copy(data_dir, tmp_path_factory):
    """Step 6b.1: FPL's chips list (start_event, stop_event) in the newest deadline copy at as_of; before any copy,
    the oldest; no copy (or a copy with no list), an empty table. Made-up windows: 2027/28 can change them."""
    snap = data_dir / "deadlines" / "gw03" / "bootstrap.json.gz"
    boot = json.loads(gzip.decompress(snap.read_bytes()))
    assert load.chips(data_dir=data_dir).empty  # the fake copy has no chips list
    boot["chips"] = [{"id": 1, "name": "wildcard", "start_event": 2, "stop_event": 19},
                     {"id": 2, "name": "3xc", "start_event": 1, "stop_event": 19},
                     {"id": 3, "name": "3xc", "start_event": 20, "stop_event": 38}, {"id": 4}]
    snap.write_bytes(gzip.compress(json.dumps(boot).encode()))
    c = load.chips(data_dir=data_dir)
    assert list(c.columns) == ["name", "start", "stop"] and str(c["stop"].dtype) == "Int64"
    assert c.values.tolist() == [["wildcard", 2, 19], ["3xc", 1, 19], ["3xc", 20, 38]]
    assert load.chips("2026-07-01", data_dir).values.tolist() == c.values.tolist()  # before the copy: the oldest
    assert load.chips(data_dir=tmp_path_factory.mktemp("none")).empty
