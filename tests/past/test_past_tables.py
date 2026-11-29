import gzip

import pandas as pd
import pytest

from fake_past import ROWS, build, merged_csv
from src.fpl import past
from src.fpl.load import loader as step2


@pytest.fixture
def data_dir(tmp_path):
    return build(tmp_path)


def row(df, **match):
    sel = df
    for k, v in match.items():
        sel = sel[sel[k] == v]
    assert len(sel) == 1, match
    return sel.iloc[0]


def test_tables_have_season_then_step_2_columns_then_extras(data_dir):
    extras = {"teams": ["club", "promoted", "relegated"], "gameweeks": [], "fixtures": [],
              "player_gameweeks": ["player_code"]}
    tables = past.load_all(data_dir=data_dir)
    assert list(tables) == ["teams", "gameweeks", "fixtures", "player_gameweeks", "players"]
    for name, df in tables.items():
        if name == "players":
            continue  # not a step 2 table: see the past_players tests
        assert list(df.columns) == ["season", *step2.COLUMNS[name], *extras[name]], name
        for col, dtype in step2.COLUMNS[name].items():
            assert str(df[col].dtype) == dtype, (name, col)
        assert len(df) > 0, name


def test_club_has_one_stable_name_and_the_newest_wins(data_dir):
    t = past.teams(data_dir=data_dir)
    old = row(t, season="2022-23", team_id=2)
    assert old["name"] == "Bravo" and old["club"] == "Bravo Town"  # renamed in 2023-24
    assert row(t, season="2023-24", team_id=2)["club"] == "Bravo Town"
    # Delta is team 4 in 2022-23 and team 3 in 2023-24: one club name ties the two together.
    assert row(t, season="2022-23", team_id=4)["club"] == row(t, season="2023-24", team_id=3)["club"] == "Delta"


def test_promoted_and_relegated_come_from_the_club_lists_next_to_each_season(data_dir):
    t = past.teams(data_dir=data_dir)
    marked = {s: (set(g.loc[g.promoted, "club"]), set(g.loc[g.relegated, "club"])) for s, g in t.groupby("season")}
    assert marked == {"2022-23": ({"Delta"}, {"Charlie"}), "2023-24": ({"Foxtrot"}, {"Foxtrot"})}


def test_deadline_is_first_kickoff_minus_90_minutes(data_dir):
    gw = past.gameweeks("2022-23", data_dir=data_dir)
    assert list(gw["gameweek"]) == [1, 2, 3]
    assert row(gw, gameweek=1)["deadline_time"] == pd.Timestamp("2022-08-05T17:30:00Z")
    assert row(gw, gameweek=3)["deadline_time"] == pd.Timestamp("2022-08-20T12:30:00Z")
    assert past.deadline("2023-24", 2, data_dir=data_dir) == pd.Timestamp("2023-08-19T12:30:00Z")


def test_gameweek_with_no_matches_has_no_deadline_and_no_player_rows(data_dir):
    gw2 = row(past.gameweeks("2022-23", data_dir=data_dir), gameweek=2)
    assert pd.isna(gw2["deadline_time"]) and gw2["finished"]
    assert 2 not in set(past.player_gameweeks("2022-23", data_dir=data_dir)["gameweek"])
    with pytest.raises(KeyError, match="no matches"):
        past.deadline("2022-23", 2, data_dir=data_dir)
    with pytest.raises(KeyError):
        past.deadline("2022-23", 9, data_dir=data_dir)


def test_fixtures_have_scores_and_are_finished(data_dir):
    fx = past.fixtures("2023-24", data_dir=data_dir)
    f2 = row(fx, fixture_id=2)
    assert (f2["home_team_id"], f2["away_team_id"], f2["home_goals"], f2["away_goals"]) == (3, 4, 2, 2)
    assert fx["finished"].all() and len(fx) == 5


def test_double_gameweek_gives_one_row_with_summed_stats(data_dir):
    pg = past.player_gameweeks("2022-23", data_dir=data_dir)
    r = row(pg, player_id=10, gameweek=3)
    assert (r["n_fixtures"], r["minutes"], r["goals"], r["starts"]) == (2, 180, 2, 2)
    assert r["xg"] == pytest.approx(0.8) and r["team_id"] == 1
    back = row(pg, player_id=30, gameweek=3)
    assert (back["n_fixtures"], back["minutes"], back["own_goals"], back["team_id"]) == (2, 150, 1, 3)


def test_exact_copy_and_assistant_manager_rows_are_removed(data_dir):
    pg = past.player_gameweeks("2022-23", data_dir=data_dir)
    mid = row(pg, player_id=20, gameweek=3)
    assert (mid["n_fixtures"], mid["goals"]) == (1, 1)  # the copy is not counted twice
    assert 99 not in set(pg["player_id"])
    notes = past.tables._notes(data_dir)["2022-23"]
    assert (notes["copies_removed"], notes["not_players_removed"], notes["conflicting_copies"]) == (1, 1, 0)


def test_stats_before_fpl_saved_them_stay_empty(data_dir):
    pg = past.player_gameweeks(data_dir=data_dir)
    gw1 = row(pg, season="2022-23", player_id=10, gameweek=1)
    assert gw1["goals"] == 2 and gw1["minutes"] == 90
    assert all(pd.isna(gw1[c]) for c in ("xg", "xa", "xgc", "starts"))  # all 0 in GW1: not saved yet
    assert row(pg, season="2022-23", player_id=11, gameweek=3)["xg"] == 0  # GW3: a real 0
    # 2022-23 has no defensive stats at all; 2023-24 has them from GW1.
    s1, s2 = pg[pg.season == "2022-23"], pg[pg.season == "2023-24"]
    for col in ("cbit", "recoveries", "tackles", "defensive_contribution"):
        assert s1[col].isna().all() and s2[col].notna().all(), col
    assert row(pg, season="2023-24", player_id=21, gameweek=1)["tackles"] == 3
    first = past.tables._notes(data_dir)["2022-23"]["first_gameweek"]
    assert first["xg"] == 3 and first["cbit"] is None


def test_player_code_is_stable_while_player_id_changes(data_dir):
    pg = past.player_gameweeks(data_dir=data_dir)
    ids = pg[pg.player_code == 5010].groupby("season")["player_id"].unique()
    assert {s: list(v) for s, v in ids.items()} == {"2022-23": [10], "2023-24": [15]}
    assert pg["player_code"].notna().all()


def test_club_in_a_match_comes_from_the_fixture(data_dir):
    pg = past.player_gameweeks("2023-24", data_dir=data_dir)
    assert row(pg, player_id=41, gameweek=2)["team_id"] == 3  # away at club 2 in f3
    assert row(pg, player_id=60, gameweek=2)["team_id"] == 4  # at home in f4


def test_one_season_or_all(data_dir):
    assert set(past.fixtures(data_dir=data_dir)["season"]) == {"2022-23", "2023-24"}
    assert set(past.fixtures("2023-24", data_dir=data_dir)["season"]) == {"2023-24"}
    assert past.saved_seasons(data_dir) == ["2022-23", "2023-24"]  # club-list folders are not seasons
    with pytest.raises(FileNotFoundError, match="not saved"):
        past.teams("2019-20", data_dir=data_dir)


def test_no_files_give_a_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="Save past seasons"):
        past.player_gameweeks(data_dir=tmp_path)


def test_as_of_hides_scores_until_three_hours_after_kickoff(data_dir):
    early = past.fixtures("2022-23", as_of="2022-08-05T21:59:00Z", data_dir=data_dir)
    late = past.fixtures("2022-23", as_of="2022-08-05T22:00:00Z", data_dir=data_dir)
    assert pd.isna(row(early, fixture_id=1)["home_goals"]) and not row(early, fixture_id=1)["finished"]
    assert row(late, fixture_id=1)["home_goals"] == 2 and row(late, fixture_id=1)["finished"]


def test_as_of_shows_player_stats_from_the_next_deadline(data_dir):
    gw3_deadline = past.deadline("2023-24", 3, data_dir=data_dir)
    t = past.load_all("2023-24", gw3_deadline, data_dir)
    assert set(t["player_gameweeks"]["gameweek"]) == {1, 2}
    assert list(t["gameweeks"]["finished"]) == [True, True, False]
    before = past.player_gameweeks("2023-24", gw3_deadline - pd.Timedelta(minutes=1), data_dir)
    assert set(before["gameweek"]) == {1}


def test_as_of_a_gameweek_before_one_with_no_matches_waits_for_the_next_deadline(data_dir):
    # 2022-23 GW2 has no matches. GW1 counts as known from the GW3 deadline, the next one that exists.
    gw3_deadline = past.deadline("2022-23", 3, data_dir=data_dir)
    assert past.player_gameweeks("2022-23", gw3_deadline - pd.Timedelta(minutes=1), data_dir).empty
    assert set(past.player_gameweeks("2022-23", gw3_deadline, data_dir)["gameweek"]) == {1}


def test_as_of_last_gameweek_is_known_one_day_after_its_last_kickoff(data_dir):
    last_kickoff = pd.Timestamp("2023-08-26T14:00:00Z")
    almost = past.load_all("2023-24", last_kickoff + pd.Timedelta(hours=23), data_dir)
    known = past.load_all("2023-24", last_kickoff + pd.Timedelta(days=1), data_dir)
    assert 3 not in set(almost["player_gameweeks"]["gameweek"]) and 3 in set(known["player_gameweeks"]["gameweek"])


def test_as_of_hides_relegation_until_the_season_ends(data_dir):
    mid = past.teams("2023-24", as_of="2023-08-20T00:00:00Z", data_dir=data_dir)
    end = past.teams("2023-24", as_of="2023-09-01T00:00:00Z", data_dir=data_dir)
    assert mid["relegated"].isna().all() and mid["promoted"].notna().all()
    assert set(end.loc[end.relegated.fillna(False), "club"]) == {"Foxtrot"}


def test_as_of_a_time_before_a_season_shows_its_fixture_list_without_results(data_dir):
    t = past.load_all(as_of="2023-01-01T00:00:00Z", data_dir=data_dir)
    s2 = t["fixtures"][t["fixtures"].season == "2023-24"]
    assert len(s2) == 5 and s2["home_goals"].isna().all() and not s2["finished"].any()
    assert set(t["player_gameweeks"]["season"]) == {"2022-23"}


def test_two_different_versions_of_one_row_are_kept_and_noted(tmp_path):
    rows = dict(ROWS)
    rows["2022-23"] = ROWS["2022-23"] + [(40, 4, {"minutes": 45, "starts": 1})]  # differs from the first f4 row
    build(tmp_path, rows=rows)
    assert past.tables._notes(tmp_path)["2022-23"]["conflicting_copies"] == 2


def test_tables_follow_a_changed_file(data_dir):
    assert row(past.player_gameweeks("2023-24", data_dir=data_dir), player_id=15, gameweek=1)["goals"] == 1
    rows = [(p, f, {**s, "goals_scored": 3} if (p, f) == (15, 1) else s) for p, f, s in ROWS["2023-24"]]
    path = data_dir / "past" / "2023-24" / "merged_gw.csv.gz"
    with gzip.open(path, "wb") as fh:
        fh.write(merged_csv("2023-24", rows) + b"\n")  # different bytes, so the cache cannot reuse the old table
    assert row(past.player_gameweeks("2023-24", data_dir=data_dir), player_id=15, gameweek=1)["goals"] == 3


def test_tables_never_change_the_files(data_dir):
    before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in data_dir.rglob("*") if p.is_file()}
    past.load_all(data_dir=data_dir)
    past.load_all("2022-23", as_of="2022-08-21T00:00:00Z", data_dir=data_dir)
    after = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in data_dir.rglob("*") if p.is_file()}
    assert after == before


def test_returned_tables_are_copies(data_dir):
    t = past.player_gameweeks("2022-23", data_dir=data_dir)
    t["goals"] = 99
    assert past.player_gameweeks("2022-23", data_dir=data_dir)["goals"].max() < 99
