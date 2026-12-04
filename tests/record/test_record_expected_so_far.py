"""Step 11a: expected so far (src/fpl/record/so_far.py) and its check line. Step 4's fake world (fake_record.py):
4 clubs, GW1 to GW4; GW4 is a double for club 1 and a blank for club 2. main is live from GW3: GW1 and GW2 come from
the back-test, GW3 and GW4 from the saved files. (The name test_record_so_far.py is step 4.5's.)"""

import gzip
import json

import numpy as np
import pandas as pd
import pytest

import fake_record as fake
from src.fpl import record
from src.fpl.record import check, so_far
from src.fpl.record import rows as R

LIVE_FROM = 3


def variants(tmp_path, start: int = LIVE_FROM):
    path = fake.variants_file(tmp_path)
    d = json.loads(path.read_text())
    d["variants"][0]["start_gameweek"] = start
    path.write_text(json.dumps(d))
    return path


@pytest.fixture
def world(monkeypatch, tmp_path):
    pg = fake.install(monkeypatch)
    data = tmp_path / "data"
    for gw in (3, 4):
        fake.write_file(data, fake.projections("main", gw), "main", gw)
    return data, variants(tmp_path), pg


def make(data, vf, pg=None, **kw) -> dict:
    return so_far.tables(data, vf, bt=fake.backtest_frame(pg=pg), checker=None, **kw)


def total(pg: pd.DataFrame, pid: int, gws=(1, 2, 3, 4)) -> float:
    sel = pg[(pg["player_id"] == pid) & pg["gameweek"].isin(gws)]
    return float(sel["total_points"].sum())


def deadline_copy(data, gw: int, totals: dict) -> None:
    """A deadline copy (step 1's three files) whose player list holds these total_points."""
    folder = data / "deadlines" / f"gw{gw:02d}"
    folder.mkdir(parents=True, exist_ok=True)
    with gzip.open(folder / "bootstrap.json.gz", "wt", encoding="utf-8") as fh:
        json.dump({"elements": [{"id": p, "total_points": int(t)} for p, t in totals.items()]}, fh)
    with gzip.open(folder / "fixtures.json.gz", "wt", encoding="utf-8") as fh:
        json.dump([], fh)
    saved = fake.deadline(gw) - pd.Timedelta(hours=1)
    (folder / "meta.json").write_text(json.dumps({"gameweek": gw, "deadline_time": fake.deadline(gw).isoformat(),
                                                  "saved_at": saved.isoformat()}))


# ---------- the contract ----------

def test_three_tables_with_the_contract_columns(world):
    data, vf, _ = world
    t = make(data, vf)
    assert set(t) == set(so_far.TABLES)
    for name, cols in (("weeks", so_far.WEEK_COLUMNS), ("players", so_far.PLAYER_COLUMNS)):
        assert list(t[name].columns) == list(cols), name
        assert {c: str(t[name][c].dtype) for c in cols} == {c: str(pd.Series(dtype=d).dtype) for c, d in cols.items()}
    assert list(t["summary"].columns) == so_far.SUMMARY_COLUMNS and len(t["summary"]) == 1
    assert (t["weeks"]["code"] == t["weeks"]["player_id"] + 1000).all()  # FPL's player code (step 2's list)
    assert not t["weeks"].duplicated(["player_id", "gameweek"]).any()


def test_the_back_test_before_live_from_then_the_saved_files(world):
    data, vf, pg = world
    t = make(data, vf)
    w, p, s = t["weeks"], t["players"], t["summary"].iloc[0]
    assert set(w.loc[w["gameweek"] < LIVE_FROM, "source"]) == {so_far.BACKTEST}
    assert set(w.loc[w["gameweek"] >= LIVE_FROM, "source"]) == {so_far.SAVED}
    assert (s["first_gameweek"], s["last_gameweek"], s["live_from"], s["left_out"]) == (1, 4, 3, [])
    row = w[(w["player_id"] == 31) & (w["gameweek"] == 3)].iloc[0]  # the saved file's number and FPL's points
    assert row["expected"] == pytest.approx(fake.xpts(31, 3)) and row["scored"] == total(pg, 31, (3,))
    assert row["matches"] == 1 and row["xpts_p90"] == pytest.approx(np.ceil(2.5 * fake.xpts(31, 3)))
    # the back-test part is step 4's back-test rows of main
    main = R.active_variants(vf)[0]
    bt = R.backtest_rows(fake.backtest_frame().query("gameweek < 3").reset_index(drop=True), [main], None)
    want = bt.set_index(["player_id", "gameweek"])["projected"]
    got = w[w["source"] == so_far.BACKTEST].set_index(["player_id", "gameweek"])["expected"]
    pd.testing.assert_series_equal(got.sort_index(), want.sort_index(), check_names=False)
    me = p[p["player_id"] == 31].iloc[0]
    assert me["gameweeks"] == 4 and me["backtest_gameweeks"] == 2 and me["left_out"] == 0
    assert me["scored"] == total(pg, 31) and me["vs_model"] == pytest.approx(me["scored"] - me["expected"])


def test_the_check_can_reuse_step_4s_rows(world):
    """The check passes the two records' rows: the same tables as the back-test made here. Only the back-test's
    ranges can differ by a point: step 3d.1 simulates the rows of one run together, and the record's run has more."""
    data, vf, _ = world
    own = make(data, vf)
    bt = record.backtest_record(data, vf, bt=fake.backtest_frame())
    live = record.live_record(data, vf, bar_file=data / "no_bar.json", checker=None)
    reused = so_far.tables(data, vf, backtest_rows=bt.rows, live=(live.rows, live.notes))
    pd.testing.assert_frame_equal(own["players"], reused["players"])
    ranges = ["xpts_p10", "xpts_p90"]
    pd.testing.assert_frame_equal(own["weeks"].drop(columns=ranges), reused["weeks"].drop(columns=ranges))
    a, b = own["weeks"][ranges], reused["weeks"][ranges]
    assert (a.isna() == b.isna()).all().all() and ((a - b).abs().fillna(0) <= 1).all().all()
    live_rows = own["weeks"]["source"] != so_far.BACKTEST  # the saved files' ranges are the files' own
    pd.testing.assert_frame_equal(a[live_rows], b[live_rows])


# ---------- edge cases F40 to F42, and the double gameweek ----------

def test_a_double_gameweek_sums_both_matches_with_no_range(world):
    data, vf, pg = world
    w = make(data, vf)["weeks"].set_index(["player_id", "gameweek"])
    double = w.loc[(11, 4)]
    assert double["matches"] == 2 and double["expected"] == pytest.approx(2 * fake.xpts(11, 4))
    assert double["scored"] == total(pg, 11, (4,)) and np.isnan(double["xpts_p10"]) and np.isnan(double["xpts_p90"])
    assert (21, 4) not in w.index  # club 2's blank: no row, and nothing left out
    assert not np.isnan(w.loc[(31, 4), "xpts_p90"])


def test_a_gameweek_with_no_file_is_left_out_on_both_sides(world):
    """F40: no saved or rebuilt file for GW3. Both sides leave GW3 out; summary.left_out names it."""
    data, vf, pg = world
    (data / "projections" / "main" / "gw03.csv.gz").unlink()
    (data / "projections" / "main" / "gw03.meta.json").unlink()
    t = make(data, vf)
    w, p = t["weeks"], t["players"].set_index("player_id")
    assert t["summary"].iloc[0]["left_out"] == [3] and 3 not in set(w["gameweek"])
    gw3 = pg[pg["gameweek"] == 3].set_index("player_id")
    counts = (gw3["minutes"] > 0) | (gw3["total_points"] != 0)
    for pid in fake.PLAYERS:
        assert p.at[pid, "left_out"] == int(counts[pid])
        assert p.at[pid, "scored"] == total(pg, pid, (1, 2, 4))  # GW3's points are left out too
    lines = check.check_so_far(t, data)
    assert lines[0][0] == "INFO" and "1 left out (GW3)" in lines[0][1]


def test_a_player_who_moved_clubs_is_one_player(world, monkeypatch):
    """F41: player 14 moves from club 1 to club 3 for GW4 (one match there, not club 1's two). One row per gameweek."""
    data, vf, pg = world
    pg = pg.copy()
    at = (pg["player_id"] == 14) & (pg["gameweek"] == 4)
    pg.loc[at, ["team_id", "n_fixtures"]] = [3, 1]
    fake.install(monkeypatch, pg=pg)
    proj = fake.projections("main", 4)
    moved = proj[(proj["player_id"] == 34) & (proj["target_gameweek"] == 4)].assign(player_id=14)
    proj = pd.concat([proj[~((proj["player_id"] == 14) & (proj["target_gameweek"] == 4))], moved], ignore_index=True)
    fake.write_file(data, proj, "main", 4)
    t = make(data, vf, pg=pg)
    mine = t["weeks"][t["weeks"]["player_id"] == 14]
    assert list(mine["gameweek"]) == [1, 2, 3, 4]
    gw4 = mine[mine["gameweek"] == 4].iloc[0]
    assert gw4["matches"] == 1 and gw4["expected"] == pytest.approx(fake.xpts(34, 4))
    me = t["players"][t["players"]["player_id"] == 14]
    assert len(me) == 1 and me.iloc[0]["gameweeks"] == 4 and me.iloc[0]["scored"] == total(pg, 14)


def test_a_new_player_counts_only_his_gameweeks(world, monkeypatch):
    """F42: player 46 joins in GW3 (no result row in GW1 and GW2). Only his two gameweeks count."""
    data, vf, pg = world
    pg = pg[~((pg["player_id"] == 46) & (pg["gameweek"] < 3))].reset_index(drop=True)
    fake.install(monkeypatch, pg=pg)
    t = make(data, vf, pg=pg)
    me = t["players"][t["players"]["player_id"] == 46].iloc[0]
    assert (me["gameweeks"], me["backtest_gameweeks"], me["left_out"]) == (2, 0, 0)
    assert me["scored"] == total(pg, 46, (3, 4))


def test_left_out_counts_gameweeks_with_minutes_or_points_only(world, monkeypatch):
    """Player 12 sat out GW3 (0 minutes, 0 points), player 13 played; neither has a projection. Only 13's counts."""
    data, vf, pg = world
    pg = pg.copy()
    pg.loc[(pg["player_id"] == 12) & (pg["gameweek"] == 3), ["minutes", "total_points"]] = [0, 0]
    pg.loc[(pg["player_id"] == 13) & (pg["gameweek"] == 3), ["minutes", "total_points"]] = [90, 2]
    fake.install(monkeypatch, pg=pg)
    proj = fake.projections("main", 3)
    fake.write_file(data, proj[~proj["player_id"].isin([12, 13]) | (proj["target_gameweek"] != 3)], "main", 3)
    p = make(data, vf, pg=pg)["players"].set_index("player_id")
    assert p.at[12, "left_out"] == 0 and p.at[12, "gameweeks"] == 3
    assert p.at[13, "left_out"] == 1 and p.at[13, "scored"] == total(pg, 13) - 2


def test_regular_starters_gap(world, monkeypatch):
    """The mean vs_model of players with 600+ minutes (none in the fake world: 4 gameweeks), then with 200+."""
    data, vf, _ = world
    s = make(data, vf)["summary"].iloc[0]
    assert s["starters"] == 0 and np.isnan(s["starters_gap"])
    monkeypatch.setattr(so_far, "STARTER_MINUTES", 200)
    t = make(data, vf)
    p, s = t["players"], t["summary"].iloc[0]
    sel = p[p["minutes"] >= 200]
    assert len(sel) > 0 and s["starters"] == len(sel)
    assert s["starters_gap"] == pytest.approx(sel["vs_model"].mean())


def test_no_results_yet(monkeypatch, tmp_path):
    fake.install(monkeypatch, pg=fake.player_gameweeks(gws=()))
    t = so_far.tables(tmp_path / "data", variants(tmp_path), bt=pd.DataFrame(), checker=None)
    assert t["weeks"].empty and t["players"].empty and pd.isna(t["summary"].iloc[0]["first_gameweek"])
    assert check.check_so_far(t, tmp_path / "data") == [
        ("INFO", "Expected so far (step 11a): no gameweek with results yet.")]


# ---------- the check: FPL's total_points as a second source ----------

def test_scored_so_far_equals_fpls_total_points(world):
    data, vf, pg = world
    t = make(data, vf)
    lines = check.check_so_far(t, data)
    assert lines[0] == ("INFO", "Expected so far: 24 players, GW1 to GW4, 2 gameweeks from the back-test, 0 left out.")
    assert lines[1][0] == "INFO" and "no deadline copy of GW5" in lines[1][1]
    totals = {p: total(pg, p) for p in fake.PLAYERS}
    deadline_copy(data, 5, totals)
    got, where = so_far.fpl_totals(data, 4)
    assert got.to_dict() == totals and where.startswith("the GW5 deadline copy")
    assert so_far.differences(t["players"], got).empty
    assert check.check_so_far(t, data)[1] == ("OK", f"Expected so far: scored so far equals FPL's total_points for "
                                                    f"all 24 players with no gameweek left out ({where}).")


def test_a_different_total_is_a_problem(world):
    data, vf, pg = world
    t = make(data, vf)
    totals = {p: total(pg, p) for p in fake.PLAYERS}
    totals[31] += 3  # FPL corrected a score after the gameweek file was saved
    totals[99] = 5  # a player with points and no row at all
    deadline_copy(data, 5, totals)
    d = so_far.differences(t["players"], so_far.fpl_totals(data, 4)[0])
    assert list(d["player_id"]) == [31, 99] and d.iloc[1]["scored"] == 0
    status, text = check.check_so_far(t, data)[1]
    assert status == "PROBLEM" and "for 2 players" in text and f"player 31: {total(pg, 31):g} against" in text


def test_a_player_with_a_gameweek_left_out_is_not_compared(world):
    """F40 again: with GW3 left out, only players with no gameweek left out are compared with FPL's total."""
    data, vf, pg = world
    (data / "projections" / "main" / "gw03.csv.gz").unlink()
    t = make(data, vf)
    deadline_copy(data, 5, {p: total(pg, p) for p in fake.PLAYERS})
    status, text = check.check_so_far(t, data)[1]
    p = t["players"]
    assert status == "OK" and f"all {int((p['left_out'] == 0).sum())} players" in text
