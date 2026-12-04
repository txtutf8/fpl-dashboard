"""Step 1.7: every reader of data/deadlines/ ignores the captures/ folders.

A capture sits inside its gameweek's folder: data/deadlines/gwNN/captures/<time>/, with the same three files as the
deadline copy. Only the collector and the step 1 check read captures, on purpose. Every other reader must see the
deadline copy only, as before step 1.7.
1. A scan: every file under src/ and app/ that names the folder "deadlines" is in READERS. A new reader fails the scan
   until it is added here, with a test below.
2. Each reader in READERS gives the same answer with and without captures that hold different, newer data.
   The readers that go through step 2 (the model, its back-tests and checks, the Track record, the rebuild's model run,
   the past seasons' tables) are covered by step 2's tables: the scan proves that they do not open the folder.
3. The step 5c dry run replays the deadline copy, not a capture.
"""

from __future__ import annotations

import ast
import gzip
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "load"))

import fake_data  # noqa: E402
import test_dry_run as dry  # noqa: E402
from app import freshness  # noqa: E402
from src.fpl import load  # noqa: E402
from src.fpl.collect import check, collector  # noqa: E402
from src.fpl.model.points import rebuild  # noqa: E402

READERS = {
    "src/fpl/collect/collector.py": "writes the copy and the captures; reads the copy (not a capture) to check one",
    "src/fpl/collect/check.py": "checks the copies (check_deadlines) and, on purpose, the captures (check_captures)",
    "src/fpl/load/loader.py": "step 2: each copy as a player list, a season file and a fixture file",
    "src/fpl/model/points/rebuild.py": "does a gameweek have a complete deadline copy?",
    "app/freshness.py": "the save time of a copy, and the newest save",
    "app/sources.py": "a fingerprint of the folder (file names, sizes, times) for the page's cache; reads no content. "
                      "A new capture changes it, so the page makes its tables again: the same tables (test below)",
}


def names_the_folder(path: Path) -> bool:
    """True when the file has the string "deadlines" as a value (a path part), not only in its text."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return any(isinstance(n, ast.Constant) and n.value == "deadlines" for n in ast.walk(tree))


def test_every_reader_of_the_folder_is_known():
    found = {p.relative_to(ROOT).as_posix() for base in ("src", "app") for p in (ROOT / base).rglob("*.py")
             if names_the_folder(p)}
    assert found == set(READERS), (f"New: {sorted(found - set(READERS))}. Gone: {sorted(set(READERS) - found)}. "
                                   "Add each new reader to READERS, with a test that it ignores captures/.")


# ---------- the same answers with captures ----------

GW3 = 3
CAPTURES = [("2026-08-15T0900Z", "2026-08-15T09:00:00+00:00"), ("2026-08-15T093015Z", "2026-08-15T09:30:15+00:00")]


def read_gz(path: Path):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def add_captures(data_dir: Path) -> None:
    """Two captures in GW3's folder, newer than the copy (saved 08:00), with different data: every price +£1.0m,
    one player gone, club 1 renamed, a fixture moved. A reader that read them would answer differently."""
    gw = data_dir / "deadlines" / f"gw{GW3:02d}"
    boot, fixtures = read_gz(gw / "bootstrap.json.gz"), read_gz(gw / "fixtures.json.gz")
    boot["elements"] = [{**e, "now_cost": e["now_cost"] + 10} for e in boot["elements"][1:]]
    boot["teams"] = [{**t, "name": "Captured Name"} if t["id"] == 1 else t for t in boot["teams"]]
    fixtures = [{**f, "kickoff_time": "2026-08-30T15:00:00Z"} if i == 0 else f for i, f in enumerate(fixtures)]
    for name, saved in CAPTURES:
        folder = gw / collector.CAPTURES / name
        fake_data.gz(folder / "bootstrap.json.gz", boot, saved)
        fake_data.gz(folder / "fixtures.json.gz", fixtures, saved)
        (folder / "meta.json").write_text(json.dumps({
            "gameweek": GW3, "deadline_time": fake_data.DEADLINES[GW3], "saved_at": saved, "code_version": "x",
            "check": {"result": "fail", "problems": ["test"]}, "deadline_copy": False}))


FIXED_SAVE = "2026-08-15T07:00:00Z"  # the save time of every file the fake season would save "now"


def fixed_save_time(monkeypatch) -> None:
    """fake_data saves some gzip files with no save time, so their header holds "now". Two builds a clock tick apart
    then differ in the newest save, and the page's check differs (a flaky test, found 3 Dec 2026). One fixed time."""
    write = fake_data.write_gz
    monkeypatch.setattr(fake_data, "write_gz", lambda path, text, saved_at=None: write(
        path, text, FIXED_SAVE if saved_at is None else saved_at))


@pytest.fixture
def worlds(tmp_path, monkeypatch):
    """The fake season twice: without captures, and with them. Both with the same save times (fixed_save_time)."""
    fixed_save_time(monkeypatch)
    plain = fake_data.build(tmp_path / "plain")
    with_captures = fake_data.build(tmp_path / "captures")
    add_captures(with_captures)
    assert len(list((with_captures / "deadlines" / "gw03" / "captures").iterdir())) == 2
    return plain, with_captures


def same_frames(a: dict, b: dict) -> None:
    assert a.keys() == b.keys()
    for name in a:
        pd.testing.assert_frame_equal(a[name].reset_index(drop=True), b[name].reset_index(drop=True), obj=name)


@pytest.mark.parametrize("as_of", [None, "2026-08-15T08:30:00Z", "2026-08-15T09:45:00Z", "2026-08-20T00:00:00Z"])
def test_step_2_tables_ignore_captures(worlds, as_of):
    """All six tables, now and at times between the copy and the captures. The model, the back-tests, the checks
    and the Track record read the deadline copies only through these tables."""
    plain, with_captures = worlds
    a, b = load.load_all(as_of, data_dir=plain), load.load_all(as_of, data_dir=with_captures)
    for frame in (a, b):  # the path column holds the temporary folder: compare the folder's name only
        frame["deadline_snapshots"]["path"] = frame["deadline_snapshots"]["path"].map(lambda p: Path(p).name)
    same_frames(a, b)
    assert list(b["deadline_snapshots"]["path"]) == ["gw03"]


def test_the_step_1_check_of_the_copies_ignores_captures(worlds):
    plain, with_captures = worlds
    assert check.check_deadlines(plain) == check.check_deadlines(with_captures)


def test_the_collector_compares_with_the_copy_not_a_capture(worlds):
    plain, with_captures = worlds
    gw = with_captures / "deadlines" / "gw03"
    boot = read_gz(gw / "bootstrap.json.gz")
    found = collector.capture_check(boot, gw)
    assert found == collector.capture_check(boot, plain / "deadlines" / "gw03")
    assert "a copy from before step 1.7, saved 2026-08-15T08:00:00+00:00" in found["against"]
    event = {"id": GW3, "deadline_time": fake_data.DEADLINES[GW3]}
    now = datetime(2026, 8, 15, 9, 50, tzinfo=timezone.utc)
    assert collector.should_snapshot(event, now, (gw / "meta.json").exists()) is True  # a refresh, as before


def test_the_rebuild_sees_the_copy_only(worlds, tmp_path):
    plain, with_captures = worlds
    assert rebuild.has_deadline_copy(plain, GW3) and rebuild.has_deadline_copy(with_captures, GW3)
    only = tmp_path / "only" / "deadlines" / "gw04" / collector.CAPTURES / "2026-08-22T0900Z"
    for name in (*collector.COPY_FILES, "meta.json"):
        fake_data.gz(only / name, {})
    assert not rebuild.has_deadline_copy(tmp_path / "only", 4)  # a capture alone is not a deadline copy


def test_the_page_ignores_captures(worlds):
    plain, with_captures = worlds
    assert freshness.newest_save(plain) == pd.Timestamp("2026-08-15T08:00:00Z")  # the deadline copy; no file is "now"
    now = pd.Timestamp("2026-08-15T09:45:00Z")
    assert freshness.deadline_copy_saved_at(plain, GW3) == freshness.deadline_copy_saved_at(with_captures, GW3)
    assert freshness.newest_save(plain) == freshness.newest_save(with_captures)
    gws = load.gameweeks(data_dir=plain)
    a, b = freshness.check(plain, now, gws), freshness.check(with_captures, now, gws)
    assert (a.warnings, a.newest_save) == (b.warnings, b.newest_save)


def test_the_dry_run_replays_the_copy_not_a_capture(worlds):
    plain, with_captures = worlds
    a, b = dry.SavedFPL(plain), dry.SavedFPL(with_captures)
    assert b.source.name == "gw03" and (a.saved_at, a.bootstrap, a.fixtures) == (b.saved_at, b.bootstrap, b.fixtures)


def test_step_6b_1_chip_windows_ignore_captures(worlds):
    """Step 6b.1: load.chips reads FPL's chip windows from the deadline copy, never from a capture. The captures here
    hold other windows; the answer stays the copy's."""
    plain, with_captures = worlds
    copy = [{"name": "bboost", "start_event": 1, "stop_event": 19}, {"name": "3xc", "start_event": 20, "stop_event": 38}]
    for data in (plain, with_captures):
        path = data / "deadlines" / f"gw{GW3:02d}" / "bootstrap.json.gz"
        fake_data.gz(path, {**read_gz(path), "chips": copy}, "2026-08-15T08:00:00Z")
    for name, saved in CAPTURES:
        path = with_captures / "deadlines" / f"gw{GW3:02d}" / collector.CAPTURES / name / "bootstrap.json.gz"
        fake_data.gz(path, {**read_gz(path), "chips": [{"name": "wildcard", "start_event": 2, "stop_event": 10}]}, saved)
    for as_of in (None, "2026-08-15T09:45:00Z"):
        a, b = load.chips(as_of, data_dir=plain), load.chips(as_of, data_dir=with_captures)
        pd.testing.assert_frame_equal(a, b)
        assert list(b["name"]) == ["bboost", "3xc"] and list(b["stop"]) == [19, 38]
