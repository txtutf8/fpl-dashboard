from datetime import datetime, timezone
import gzip
import json

import pytest

from src.fpl.collect import collector as collect


def event(id_, deadline, is_next=False, finished=False, checked=False):
    return {"id": id_, "deadline_time": deadline, "is_next": is_next,
            "finished": finished, "data_checked": checked}


NOW = datetime(2026, 11, 28, 9, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize("deadline,have_copy,expected", [
    ("2026-11-28T11:00:00Z", False, True),   # 2 h before, no copy: save
    ("2026-11-28T11:00:00Z", True, True),    # 2 h before, copy exists: refresh
    ("2026-11-28T12:00:00Z", True, True),    # exactly 3 h, copy exists: refresh
    ("2026-11-28T12:01:00Z", True, False),   # 3 h 1 min, copy exists: keep the copy
    ("2026-11-28T20:00:00Z", False, True),   # 11 h before, no copy: safety copy
    ("2026-11-29T09:00:00Z", False, True),   # exactly 24 h, no copy: safety copy
    ("2026-11-29T09:01:00Z", False, False),  # more than 24 h: too early
    ("2026-11-28T09:00:00Z", False, False),  # deadline now: frozen
    ("2026-11-28T08:00:00Z", True, False),   # after deadline: frozen
])
def test_snapshot_window(deadline, have_copy, expected):
    assert collect.should_snapshot(event(13, deadline, is_next=True), NOW, have_copy) is expected


def test_snapshot_safety_copy_then_refresh(tmp_path, monkeypatch):
    """A run 20 h before saves a safety copy. A run 10 h before keeps it. A run 1 h before refreshes it."""
    boot = {"events": [event(13, "2026-11-29T05:00:00Z", is_next=True)], "elements": []}
    monkeypatch.setattr(collect, "fetch_json", lambda path, retries=3: [] if path == "fixtures" else boot)
    monkeypatch.setattr(collect, "DAILY_HOUR_UTC", 25)  # no daily files in this test
    meta = tmp_path / "deadlines" / "gw13" / "meta.json"
    assert collect.run(now=datetime(2026, 11, 28, 9, 0, tzinfo=timezone.utc), data_dir=tmp_path) == ["deadline snapshot GW13"]
    first = json.loads(meta.read_text())["saved_at"]
    assert collect.run(now=datetime(2026, 11, 28, 19, 0, tzinfo=timezone.utc), data_dir=tmp_path) == []
    assert json.loads(meta.read_text())["saved_at"] == first
    assert collect.run(now=datetime(2026, 11, 29, 4, 0, tzinfo=timezone.utc), data_dir=tmp_path) == ["deadline snapshot GW13"]
    assert json.loads(meta.read_text())["saved_at"] == "2026-11-29T04:00:00+00:00"


def test_no_next_event():
    assert collect.should_snapshot(None, NOW) is False


def test_gameweeks_to_save_skips_saved_and_unchecked(tmp_path):
    (tmp_path / "gameweeks").mkdir()
    (tmp_path / "gameweeks" / "gw01.json.gz").write_bytes(b"x")
    events = [
        event(1, "2026-08-21T17:30:00Z", finished=True, checked=True),   # saved already
        event(2, "2026-08-29T10:00:00Z", finished=True, checked=True),   # to save
        event(3, "2026-09-12T10:00:00Z", finished=True, checked=False),  # not checked yet
        event(4, "2026-09-19T10:00:00Z"),                                # not finished
    ]
    assert collect.gameweeks_to_save(events, tmp_path) == [2]


def test_run_end_to_end(tmp_path, monkeypatch):
    bootstrap = {
        "events": [
            event(12, "2026-11-21T11:00:00Z", finished=True, checked=True),
            event(13, "2026-11-28T11:00:00Z", is_next=True),
        ],
        "elements": [{"id": 1, "web_name": "Player", "team": 3, "element_type": 4,
                      "now_cost": 140, "status": "a", "news": "", "ep_next": "6.1", "code": 223094,
                      "penalties_order": 1, "corners_and_indirect_freekicks_order": None, "direct_freekicks_order": 2,
                      "penalties_text": "Takes them all"}],
    }
    calls = []

    def fake_fetch(path, retries=3):
        calls.append(path)
        if path == "bootstrap-static":
            return bootstrap
        if path == "fixtures":
            return [{"id": 1}]
        if path == "event/12/live":
            return {"elements": [{"id": 1, "stats": {"minutes": 90}}]}
        raise AssertionError(path)

    monkeypatch.setattr(collect, "fetch_json", fake_fetch)
    monkeypatch.setattr(collect.time, "sleep", lambda s: None)
    saved = collect.run(now=NOW, data_dir=tmp_path)

    assert saved == ["deadline snapshot GW13", "results GW12", "daily players 2026-11-28",
                     "daily fixtures 2026-11-28", "daily season info 2026-11-28"]
    meta = json.loads((tmp_path / "deadlines" / "gw13" / "meta.json").read_text())
    assert meta["gameweek"] == 13
    with gzip.open(tmp_path / "gameweeks" / "gw12.json.gz", "rt") as fh:
        assert json.load(fh)["elements"][0]["stats"]["minutes"] == 90
    with gzip.open(tmp_path / "daily" / "2026-11-28.csv.gz", "rt") as fh:
        lines = fh.read().splitlines()
    assert lines[0].startswith("id,web_name,team")
    assert lines[1].startswith("1,Player,3,4,140,a")
    # Step 2.1: FPL's stable player code comes after the older columns, so they keep their place.
    # Step 1.6: the three set-piece orders come last, after the code. Empty when FPL gives none.
    assert lines[0].endswith(",expected_goals_conceded,code,"
                             "penalties_order,corners_and_indirect_freekicks_order,direct_freekicks_order")
    assert lines[1].endswith(",223094,1,,2")
    assert "text" not in lines[0]  # the free-text fields are not saved
    with gzip.open(tmp_path / "daily" / "2026-11-28-season.json.gz", "rt") as fh:
        season = json.load(fh)
    assert [e["id"] for e in season["events"]] == [12, 13]
    assert "elements" not in season

    # Second run after the deadline: nothing new. Snapshot frozen, GW12 and today's file exist.
    calls.clear()
    bootstrap["events"][1]["deadline_time"] = "2026-11-28T08:00:00Z"
    saved = collect.run(now=NOW, data_dir=tmp_path)
    assert saved == []
    assert calls == ["bootstrap-static"]


def test_daily_fills_missing_files_only(tmp_path, monkeypatch):
    """A day with only the players file (old collector) gets the two new files, once."""
    (tmp_path / "daily").mkdir()
    (tmp_path / "daily" / "2026-11-28.csv.gz").write_bytes(b"old")
    calls = []

    def fake_fetch(path, retries=3):
        calls.append(path)
        return [] if path == "fixtures" else {"events": [], "elements": [], "teams": []}

    monkeypatch.setattr(collect, "fetch_json", fake_fetch)
    saved = collect.run(now=NOW, data_dir=tmp_path)
    assert saved == ["daily fixtures 2026-11-28", "daily season info 2026-11-28"]
    assert (tmp_path / "daily" / "2026-11-28.csv.gz").read_bytes() == b"old"
    assert collect.run(now=NOW, data_dir=tmp_path) == []


def test_daily_waits_for_price_changes(tmp_path, monkeypatch):
    early = datetime(2026, 11, 28, 1, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(collect, "fetch_json", lambda path, retries=3: {"events": [], "elements": []})
    assert collect.run(now=early, data_dir=tmp_path) == []
    assert not (tmp_path / "daily").exists()


def test_daily_file_holds_its_save_time_in_the_gzip_header(tmp_path):
    # Step 2 reads this time to know when a daily players file existed. Keep it.
    import time as _time
    path = tmp_path / "x.csv.gz"
    before = int(_time.time())
    collect.write_text_gz(path, "id\n1\n")
    after = int(_time.time())
    saved = int.from_bytes(path.read_bytes()[4:8], "little")
    assert before <= saved <= after


def test_run_writes_the_run_time_into_each_daily_file(tmp_path, monkeypatch):
    # The header holds the run's time, so the save time is always on the file's own day.
    monkeypatch.setattr(collect, "fetch_json",
                        lambda path, retries=3: [] if path == "fixtures" else {"events": [], "elements": [], "teams": []})
    collect.run(now=NOW, data_dir=tmp_path)
    for f in (tmp_path / "daily").iterdir():
        assert int.from_bytes(f.read_bytes()[4:8], "little") == int(NOW.timestamp()), f.name
