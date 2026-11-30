"""Step 4: the live record (rows.py) from fake saved projection files, and the two records together."""

import numpy as np
import pandas as pd
import pytest

import fake_record as fake
from src.fpl import record
from src.fpl.record import rows as R


@pytest.fixture
def world(monkeypatch, tmp_path):
    """The fake world with main's files for GW1 to GW4, each saved 2 hours before its deadline."""
    pg = fake.install(monkeypatch)
    data = tmp_path / "data"
    for gw in range(1, 5):
        fake.write_file(data, fake.projections("main", gw), "main", gw)
    return data, pg


def test_live_rows_use_the_files_own_gameweek(world):
    data, pg = world
    rows, notes = R.live_rows(data)
    assert sorted(set(rows["gameweek"])) == [1, 2, 3, 4]
    assert set(rows["record"]) == {"live"} and set(rows["season"]) == {"2026-27"}
    assert notes.scored == [("main", g) for g in range(1, 5)] and not notes.not_proven
    # Player 41 in GW2: the GW2 file's projection, not the GW1 file's projection for GW2.
    r = rows[(rows["player_id"] == 41) & (rows["gameweek"] == 2)].iloc[0]
    assert r["projected"] == pytest.approx(fake.xpts(41, 2))
    real = pg[(pg["player_id"] == 41) & (pg["gameweek"] == 2)].iloc[0]
    assert r["actual"] == real["total_points"] and r["minutes"] == real["minutes"]


def test_double_gameweek_is_one_row_with_both_matches(world):
    data, pg = world
    rows, _ = R.live_rows(data)
    r = rows[(rows["player_id"] == 14) & (rows["gameweek"] == 4)]
    assert len(r) == 1 and r["n_fixtures"].iloc[0] == 2
    assert r["projected"].iloc[0] == pytest.approx(2 * fake.xpts(14, 4))
    assert not ((rows["player_id"] // 10 == 2) & (rows["gameweek"] == 4)).any()  # club 2 has a blank


def test_fpl_number_and_season_average(world):
    data, pg = world
    rows, _ = R.live_rows(data)
    r = rows[(rows["player_id"] == 36) & (rows["gameweek"] == 3)].iloc[0]
    assert r["fpl"] == pytest.approx(fake.xpts(36, 3) * 1.2)  # the list saved before the GW3 deadline
    earlier = pg[(pg["player_id"] == 36) & (pg["gameweek"] < 3)]["total_points"]
    assert r["season_average"] == pytest.approx(earlier.mean())


def test_a_file_saved_after_the_deadline_is_left_out(monkeypatch, tmp_path):
    fake.install(monkeypatch)
    data = tmp_path / "data"
    fake.write_file(data, fake.projections("main", 1), "main", 1, saved_at=fake.deadline(1) + pd.Timedelta(minutes=5))
    fake.write_file(data, fake.projections("main", 2), "main", 2, meta=False)  # no meta file: no proof
    fake.write_file(data, fake.projections("main", 3), "main", 3)
    rows, notes = R.live_rows(data)
    assert sorted(notes.not_proven) == [("main", 1), ("main", 2)]
    assert set(rows["gameweek"]) == {3}


def test_a_file_without_results_waits(monkeypatch, tmp_path):
    fake.install(monkeypatch, pg=fake.player_gameweeks(gws=(1, 2)))
    data = tmp_path / "data"
    for gw in (2, 3):
        fake.write_file(data, fake.projections("main", gw), "main", gw)
    rows, notes = R.live_rows(data)
    assert notes.waiting == [("main", 3)] and notes.scored == [("main", 2)]
    assert set(rows["gameweek"]) == {2}


def test_a_match_moved_after_the_deadline_is_not_scored(monkeypatch, tmp_path):
    """Edge case D2: the frozen file has the old schedule; the record scores against the real schedule."""
    moved = {302: 4}  # club 2 against club 4: GW3 at the deadline, played in GW4
    fake.install(monkeypatch, moved=moved)
    data = tmp_path / "data"
    fake.write_file(data, fake.projections("main", 3), "main", 3)  # made with the old schedule
    rows, notes = R.live_rows(data)
    clubs = set(rows["player_id"] // 10)
    assert clubs == {1, 3}  # clubs 2 and 4 are left out of GW3
    assert notes.schedule_changed == 12  # 12 players of clubs 2 and 4


def test_players_with_no_result_and_with_no_projection(monkeypatch, tmp_path):
    fake.install(monkeypatch, pg=fake.player_gameweeks(players=[p for p in fake.PLAYERS if p != 11]))
    data = tmp_path / "data"
    proj = fake.projections("main", 1)
    proj = proj[proj["player_id"] != 12]  # player 12 has no projection
    fake.write_file(data, proj, "main", 1)
    rows, notes = R.live_rows(data)
    assert notes.no_result == 1  # player 11 has no result row
    assert 11 not in set(rows["player_id"]) and 12 not in set(rows["player_id"])
    pg = fake.player_gameweeks(players=[p for p in fake.PLAYERS if p != 11])
    played = int(((pg["player_id"] == 12) & (pg["gameweek"] == 1) & (pg["minutes"] > 0)).sum())
    assert notes.not_projected == played


def test_two_variants_fill_every_table_and_compare_on_the_same_rows(monkeypatch, tmp_path):
    fake.install(monkeypatch)
    data = tmp_path / "data"
    for gw in range(1, 5):
        fake.write_file(data, fake.projections("main", gw), "main", gw)
        fake.write_file(data, fake.projections("b", gw, scale=0.8), "b", gw)
    rec = record.live_record(data, fake.variants_file(tmp_path, ("main", "b")))
    for name in record.TABLES:
        t = rec.tables[name]
        want = {"b"} if name == "variant_comparison" else {"main", "b"}
        assert set(t["variant"]) == want, name
        assert set(t["record"]) == {"live"}, name
    for name in ("summary", "pick_quality", "biggest_misses", "errors"):
        t = rec.tables[name]
        for v in ("main", "b"):
            assert set(t.loc[t["variant"] == v, "gameweek"].dropna()) == {1, 2, 3, 4}, name
    pq = rec.tables["pick_quality"]
    assert set(pq["ranked_by"]) == {"variant", "fpl", "season_average"}
    vc = rec.tables["variant_comparison"].iloc[0]
    assert vc["rows"] == (rec.rows["variant"] == "main").sum() and vc["gameweeks"] == 4
    assert rec.tables["luck"]["player_id"].nunique() == (fake.player_gameweeks().groupby("player_id")["minutes"].sum() > 0).sum()
    for name, cols in record.COLUMNS.items():
        assert list(rec.tables[name].columns) == list(cols), name
    assert list(rec.tables["luck"].columns) == list(record.LUCK_COLUMNS)


def test_with_no_saved_file_the_luck_table_still_fills(monkeypatch, tmp_path):
    fake.install(monkeypatch)
    rec = record.live_record(tmp_path / "data", fake.variants_file(tmp_path))
    assert rec.rows.empty and rec.tables["errors"].empty and rec.notes.files == 0
    lk = rec.tables["luck"]
    assert len(lk) == lk["player_id"].nunique() > 0 and lk["points"].isna().all()


def test_backtest_record_with_two_variants(monkeypatch, tmp_path):
    fake.install(monkeypatch)
    bt = fake.backtest_frame()
    rec = record.backtest_record(tmp_path / "data", fake.variants_file(tmp_path, ("main", "b")), bt=bt)
    assert set(rec.rows["record"]) == {"backtest"} and set(rec.rows["variant"]) == {"main", "b"}
    for name in record.TABLES:
        assert len(rec.tables[name]), name
    m, b = (rec.rows[rec.rows["variant"] == v].set_index(["gameweek", "player_id"]) for v in ("main", "b"))
    assert (b["pts_assists"] < m["pts_assists"].reindex(b.index)).any()  # b gives fewer assists per goal
    assert np.allclose(b["pts_goals"], m["pts_goals"].reindex(b.index))  # the same inputs
    vc = rec.tables["variant_comparison"].iloc[0]
    assert vc["rows"] == len(m) and vc["variant"] == "b"


def test_live_and_backtest_never_mix(world, tmp_path):
    data, _ = world
    live = record.live_record(data, fake.variants_file(tmp_path))
    bt = record.backtest_record(data, fake.variants_file(tmp_path), bt=fake.backtest_frame())
    alone = record.live_record(data, fake.variants_file(tmp_path))
    for name in record.TABLES:
        assert set(live.tables[name]["record"]) <= {"live"} and set(bt.tables[name]["record"]) <= {"backtest"}
        pd.testing.assert_frame_equal(live.tables[name], alone.tables[name])
    mixed = pd.concat([live.rows, bt.rows], ignore_index=True)
    with pytest.raises(ValueError):
        record.build(mixed, "live", "main", {}, ["main"])


def test_tables_function(world, tmp_path):
    data, _ = world
    t = record.tables("live", data, fake.variants_file(tmp_path))
    assert set(t) == set(record.TABLES) | set(record.SCOREBOARD)
    with pytest.raises(ValueError):
        record.tables("other", data)


# ---------- step 3e: rebuilt files and missing gameweeks ----------

LIVE = "c" * 40  # the fake live commit of every deadline


def write_rebuilt(data, gw, variant="main", code_version=LIVE, as_of=None, age=15.0):
    """A rebuilt file as rebuild.py writes it (data/rebuilt/<variant>/), with a rule-5 meta."""
    import json
    folder = data / "rebuilt" / variant
    folder.mkdir(parents=True, exist_ok=True)
    fake.projections(variant, gw).to_csv(folder / f"gw{gw:02d}.csv.gz", index=False, compression="gzip")
    iso = lambda t: t.isoformat().replace("+00:00", "Z")  # noqa: E731
    (folder / f"gw{gw:02d}.meta.json").write_text(json.dumps({
        "variant": variant, "gameweek": gw, "rebuilt": True, "as_of": iso(as_of or fake.deadline(gw)),
        "deadline_time": iso(fake.deadline(gw)), "code_version": code_version, "data_age_hours": age}))


def checker(deadline):
    return LIVE


def test_a_rebuilt_file_is_scored_for_a_gameweek_with_no_saved_file(monkeypatch, tmp_path):
    fake.install(monkeypatch)
    data = tmp_path / "data"
    fake.write_file(data, fake.projections("main", 1), "main", 1)
    write_rebuilt(data, 2, age=15.4)
    rows, notes = R.live_rows(data, [], checker)
    assert notes.rebuilt_used == [("main", 2)] and notes.scored == [("main", 1), ("main", 2)]
    by_gw = rows.groupby("gameweek").first()
    assert by_gw.loc[1, "source"] == "saved" and pd.isna(by_gw.loc[1, "data_age_hours"])
    assert by_gw.loc[2, "source"] == "rebuilt" and by_gw.loc[2, "data_age_hours"] == 15.4
    r = rows[(rows["player_id"] == 41) & (rows["gameweek"] == 2)].iloc[0]
    assert r["projected"] == pytest.approx(fake.xpts(41, 2))


def test_a_rebuilt_file_that_breaks_rule_5_is_not_scored(monkeypatch, tmp_path):
    fake.install(monkeypatch)
    data = tmp_path / "data"
    write_rebuilt(data, 1, code_version="d" * 40)  # made with other code than the live commit
    write_rebuilt(data, 2, as_of=fake.deadline(2) + pd.Timedelta(hours=1))  # data from after the deadline
    fake.write_file(data, fake.projections("main", 3), "main", 3)
    write_rebuilt(data, 3)  # a saved file exists: the rebuilt one never replaces it
    rows, notes = R.live_rows(data, [], checker)
    assert set(rows["gameweek"]) == {3} and set(rows["source"]) == {"saved"}
    reasons = {(v, g): why for v, g, why in notes.rebuilt_not_used}
    assert "not the live commit" in reasons[("main", 1)]
    assert "not the deadline" in reasons[("main", 2)]
    assert "a saved file exists" in reasons[("main", 3)]


def test_without_git_history_the_meta_counts_and_the_notes_say_so(monkeypatch, tmp_path):
    fake.install(monkeypatch)
    data = tmp_path / "data"
    write_rebuilt(data, 2, code_version="d" * 40)
    rows, notes = R.live_rows(data, [], None)
    assert set(rows["gameweek"]) == {2} and notes.code_checked is False


def test_a_gameweek_with_results_and_no_file_is_missing_and_fails_the_bar(monkeypatch, tmp_path):
    import json
    from src.fpl.record import scoreboard as SB
    fake.install(monkeypatch)
    data = tmp_path / "data"
    fake.write_file(data, fake.projections("main", 1), "main", 1)
    write_rebuilt(data, 2)
    bar_file = tmp_path / "bar.json"
    bar_file.write_text(json.dumps({
        "decided_on": "2026-08-01", "season": "2026-27", "first_gameweek": 1, "last_gameweek": 4,
        "gameweeks_needed": 3, "rules": [{"name": "Beat the season average", "measure": "rmse",
                                          "against": "season_average", "test": "matches_or_beats", "margin": 99}]}))
    rec = record.live_record(data, fake.variants_file(tmp_path), bar_file, checker)
    assert rec.notes.missing == [("main", 3), ("main", 4)]
    bs = rec.tables["bar_status"]
    per = bs[bs["rule"] == "gameweek"].set_index("gameweek")["result"].to_dict()
    assert per == {1: "pass", 2: "pass", 3: "fail", 4: "fail"}
    assert set(bs.loc[bs["rule"] == SB.MISSING_RULE, "gameweek"]) == {3, 4}
    total = bs[bs["rule"] == "bar"].iloc[0]
    # Before step 3e the two gaps stayed "left" and the bar stayed open. Now 2 passes of 3 needed, none left: fail.
    assert (total["result"], total["gameweeks_passed"], total["gameweeks_left"]) == ("fail", 2, 0)
    te = rec.tables["top_end"]
    te = te[te["gameweek"].notna()].set_index("gameweek")
    assert te.loc[2, "source"] == "rebuilt" and te.loc[2, "data_age_hours"] == 15.0 and te.loc[1, "source"] == "saved"


def test_the_check_names_rebuilt_unused_and_missing_files(monkeypatch, tmp_path):
    from src.fpl.record import check as C
    fake.install(monkeypatch)
    data = tmp_path / "data"
    write_rebuilt(data, 1)
    write_rebuilt(data, 2, code_version="d" * 40)
    rec = record.live_record(data, fake.variants_file(tmp_path), tmp_path / "no-bar.json", checker)
    lines = C.check_live_files(rec, data)
    text = " | ".join(f"{level} {msg}" for level, msg in lines)
    assert "INFO Live record: 1 rebuilt files stand in for a missing save" in text and "main/gw01" in text
    assert "INFO Live record: the rebuilt file main/gw02 is not scored: it was made with ddddddd" in text
    assert "main/gw02, main/gw03, main/gw04" in text and "Rebuild projections" in text
    assert not any(level == "PROBLEM" for level, _ in lines)
