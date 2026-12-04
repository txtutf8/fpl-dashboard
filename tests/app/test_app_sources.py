"""Step 5: the data layer (sources.py): saved files, the form factor's file, the fingerprint, background work."""

import json
import threading
import time

import pandas as pd

import fake_app  # noqa: F401  (puts tests/record on the path)
from app import sources


def test_reference_gameweek_rule():
    assert sources.reference_gameweek([], 14) is None
    assert sources.reference_gameweek([14], 14) is None  # not older than the next gameweek
    assert sources.reference_gameweek([13], 14) == 13  # the oldest, while none is 4 back
    assert sources.reference_gameweek([13, 14, 15, 16, 17], 18) == 14  # the newest at least 4 back
    assert sources.reference_gameweek([13, 14, 15, 16, 17], 20) == 16
    assert sources.reference_gameweek([13], None) is None


def test_saved_files_and_read(tmp_path):
    folder = tmp_path / "projections" / "main"
    folder.mkdir(parents=True)
    pd.DataFrame({"player_id": [1], "fixture_id": [5], "pts_90": [4.0]}).to_csv(folder / "gw13.csv.gz", index=False)
    (folder / "gw13.meta.json").write_text("{}")
    files = sources.saved_files(tmp_path, "main")
    assert list(files) == [13]
    assert sources.read_saved(files[13])["pts_90"].iloc[0] == 4.0
    assert sources.saved_files(tmp_path, "other") == {}


def test_fingerprint_changes_with_new_data(tmp_path):
    (tmp_path / "gameweeks").mkdir()
    a = sources.fingerprint([tmp_path / "gameweeks"])
    (tmp_path / "gameweeks" / "gw12.json.gz").write_bytes(b"x")
    assert sources.fingerprint([tmp_path / "gameweeks"]) != a
    assert sources.fingerprint([tmp_path / "missing"]) == sources.fingerprint([tmp_path / "missing"])


def test_projection_key_changes_every_hour(tmp_path):
    a = sources.projection_key(tmp_path, pd.Timestamp("2026-12-01 18:10", tz="UTC"))
    b = sources.projection_key(tmp_path, pd.Timestamp("2026-12-01 18:50", tz="UTC"))
    c = sources.projection_key(tmp_path, pd.Timestamp("2026-12-01 19:05", tz="UTC"))
    assert a == b != c


def test_variants_active_main_first(tmp_path):
    path = tmp_path / "variants.json"
    path.write_text(json.dumps({"variants": [
        {"name": "b", "role": "challenger", "start_gameweek": 15, "active": True},
        {"name": "old", "role": "challenger", "start_gameweek": 13, "active": False},
        {"name": "main", "role": "main", "start_gameweek": 13, "active": True}]}))
    assert [v["name"] for v in sources.variants(path)] == ["main", "b"]
    assert sources.main_variant(path) == "main"


def test_background_page_load_does_not_wait():
    bg = sources.Background()
    gate = threading.Event()

    def slow():
        gate.wait(5)
        return "tables"

    start = time.monotonic()
    res, stale = bg.get("backtest", "k1", slow)
    assert res is None and stale and time.monotonic() - start < 0.5  # no waiting
    assert bg.busy("backtest")
    gate.set()
    for _ in range(100):
        res, stale = bg.get("backtest", "k1", slow)
        if res is not None:
            break
        time.sleep(0.02)
    assert res.value == "tables" and not stale and not bg.busy("backtest")


def test_background_keeps_the_old_result_while_new_data_is_made():
    bg = sources.Background()
    bg.get("p", "old", lambda: "old tables", wait=True)
    gate = threading.Event()
    res, stale = bg.get("p", "new", lambda: gate.wait(5) and "new tables")
    assert res.value == "old tables" and stale
    gate.set()
    for _ in range(100):
        res, stale = bg.get("p", "new", lambda: "never")
        if res.key == "new":
            break
        time.sleep(0.02)
    assert res.value == "new tables" and not stale


def test_background_reports_an_error():
    bg = sources.Background()

    def broken():
        raise ValueError("no data")

    res, _ = bg.get("p", "k", broken, wait=True)
    assert res.value is None and "no data" in res.error


def test_season_so_far_has_its_own_key_and_reads_step_11a(tmp_path, monkeypatch):
    """Step 11a: the key changes with new results or a new saved file; the loader passes the folder and the variants."""
    from src.fpl.record import so_far
    vf = tmp_path / "variants.json"
    vf.write_text("{}")
    (tmp_path / "gameweeks").mkdir()
    one = sources.season_so_far_key(tmp_path, vf)
    assert one.startswith("so_far-") and one == sources.season_so_far_key(tmp_path, vf)
    (tmp_path / "gameweeks" / "gw01.json.gz").write_bytes(b"x")
    two = sources.season_so_far_key(tmp_path, vf)
    (tmp_path / "projections" / "main").mkdir(parents=True)
    (tmp_path / "projections" / "main" / "gw02.csv.gz").write_bytes(b"x")
    assert len({one, two, sources.season_so_far_key(tmp_path, vf)}) == 3
    seen = {}
    monkeypatch.setattr(so_far, "tables", lambda data_dir, variants_file: seen.update(d=data_dir, v=variants_file)
                        or {"summary": "made"})
    assert sources.season_so_far(tmp_path, vf) == {"summary": "made"} and seen == {"d": tmp_path, "v": vf}

