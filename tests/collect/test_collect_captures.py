"""Step 1.7: keep every deadline capture (docs/steps/step-1.7-capture-archive.md).

Each collector run that saves or refreshes a deadline copy first writes a capture to
data/deadlines/gwNN/captures/<YYYY-MM-DDTHHMMZ>/. A capture is never overwritten. A refresh replaces the deadline copy
only when its capture passes step 5b's sanity rule against the copy it would replace. FPL is faked: no network.
"""

import gzip
import hashlib
import json
from datetime import datetime, timezone

import pytest

from src.fpl.collect import collector as collect

from test_collect_collector import event, players

DEADLINE = "2026-12-05T11:00:00Z"
GW = 14


@pytest.fixture(autouse=True)
def no_prices(monkeypatch):
    """Step 1.9: each run also writes the hour's price file. These tests are about captures: leave it out.
    The price file has its own tests (tests/collect/test_collect_prices.py)."""
    monkeypatch.setattr(collect, "save_prices", lambda *args, **kwargs: [])


def sha(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree(folder) -> dict:
    """SHA-256 of every file under a folder: any write, new file or removal changes it."""
    return {p.relative_to(folder).as_posix(): sha(p) for p in sorted(folder.rglob("*")) if p.is_file()}


class FakeFPL:
    """FPL's answer. The tests change it between runs."""

    def __init__(self, elements):
        self.boot = {"events": [event(GW, DEADLINE, is_next=True)], "elements": elements}
        self.fixtures = [{"id": 1, "event": GW}]

    def __call__(self, path, retries=3):
        return self.fixtures if path == "fixtures" else self.boot


def at(hour, minute=0, second=0):
    return datetime(2026, 12, 5, hour, minute, second, tzinfo=timezone.utc)


@pytest.fixture
def fpl(monkeypatch):
    fake = FakeFPL(players())
    monkeypatch.setattr(collect, "fetch_json", fake)
    monkeypatch.setattr(collect, "DAILY_HOUR_UTC", 25)  # no daily files in these tests
    return fake


def gw_dir(data_dir):
    return data_dir / "deadlines" / f"gw{GW:02d}"


def capture_meta(data_dir, name) -> dict:
    return json.loads((gw_dir(data_dir) / "captures" / name / "meta.json").read_text())


def copy_meta(data_dir) -> dict:
    return json.loads((gw_dir(data_dir) / "meta.json").read_text())


def make_bad(fpl, how):
    if how == "a field emptied":
        for row in fpl.boot["elements"]:
            row["chance_of_playing_next_round"] = None  # FPL renamed or dropped it: empty in every row
    elif how == "20% of players gone":
        fpl.boot["elements"] = fpl.boot["elements"][:32]
    elif how == "a club missing":
        fpl.boot["elements"] = [e for e in fpl.boot["elements"] if e["team"] != 7]
    elif how == "no players":
        fpl.boot["elements"] = []


def test_each_refresh_writes_a_new_capture_and_never_touches_an_old_one(tmp_path, fpl):
    """A safety copy, then two refreshes: three capture folders. Each later run leaves the older captures as they
    were (SHA-256 of every file). The deadline copy holds the newest capture's files, byte for byte."""
    seen = {}
    for when in (at(0), at(8, 30), at(10, 45)):
        fpl.boot["elements"][1]["now_cost"] += 1  # FPL's answer changes a little each time
        collect.run(now=when, data_dir=tmp_path)
        captures = gw_dir(tmp_path) / "captures"
        for name, files in seen.items():
            assert tree(captures / name) == files, f"{name} changed"
        seen = {p.name: tree(p) for p in captures.iterdir()}
    assert sorted(seen) == ["2026-12-05T0000Z", "2026-12-05T0830Z", "2026-12-05T1045Z"]
    assert [capture_meta(tmp_path, n)["check"]["result"] for n in sorted(seen)] == ["not checked", "pass", "pass"]
    copy = copy_meta(tmp_path)
    assert copy["capture"] == "2026-12-05T1045Z" and copy["saved_at"] == "2026-12-05T10:45:00+00:00"
    for name in collect.COPY_FILES:
        assert sha(gw_dir(tmp_path) / name) == sha(gw_dir(tmp_path) / "captures" / "2026-12-05T1045Z" / name)
    meta = capture_meta(tmp_path, "2026-12-05T1045Z")
    assert meta["deadline_copy"] is True and meta["gameweek"] == GW and meta["deadline_time"] == DEADLINE
    assert meta["code_version"] == copy["code_version"] and meta["saved_at"] == copy["saved_at"]
    assert meta["check"]["players"] == 40 and meta["check"]["problems"] == []
    assert "capture 2026-12-05T0830Z" in meta["check"]["against"]


def test_the_deadline_copy_keeps_its_place_and_form(tmp_path, fpl):
    """Every reader of the deadline copy stays unchanged: the same three files and meta keys (plus "capture"),
    FPL's full answer, and the save time in the gzip header (step 2 reads it)."""
    collect.run(now=at(9), data_dir=tmp_path)
    names = sorted(p.name for p in gw_dir(tmp_path).iterdir())
    assert names == ["bootstrap.json.gz", "captures", "fixtures.json.gz", "meta.json"]
    assert set(copy_meta(tmp_path)) == {"gameweek", "deadline_time", "saved_at", "code_version", "capture"}
    with gzip.open(gw_dir(tmp_path) / "bootstrap.json.gz", "rt") as fh:
        assert json.load(fh) == fpl.boot
    header = (gw_dir(tmp_path) / "bootstrap.json.gz").read_bytes()[4:8]
    assert int.from_bytes(header, "little") == int(at(9).timestamp())


def test_two_captures_in_the_same_minute_get_the_seconds(tmp_path, fpl):
    for when in (at(9, 0, 0), at(9, 0, 30), at(9, 0, 30)):
        collect.run(now=when, data_dir=tmp_path)
    names = {p.name for p in (gw_dir(tmp_path) / "captures").iterdir()}
    # Names do not sort in time order ("T090030Z" < "T0900Z"): readers sort by the save time in meta.json.
    assert names == {"2026-12-05T0900Z", "2026-12-05T090030Z", "2026-12-05T090030Z-2"}
    assert copy_meta(tmp_path)["capture"] == "2026-12-05T090030Z-2"


@pytest.mark.parametrize("how,reason", [
    ("a field emptied", "chance_of_playing_next_round is empty in every row"),
    ("20% of players gone", "the player count fell by 20.0% (40 players in the deadline copy, 32 now)"),
    ("a club missing", "19 of 20 clubs have players"),
    ("no players", "0 of 20 clubs have players"),
])
def test_a_bad_capture_does_not_replace_the_deadline_copy(tmp_path, fpl, capsys, how, reason):
    """The capture fails step 5b's sanity rule: it stays in captures/ only, the deadline copy stays as it was, and
    the run prints PROBLEM. The exit code stays 0, so the workflow pushes the capture (the step 1 check turns red)."""
    collect.run(now=at(9), data_dir=tmp_path)  # the good first copy
    before = {n: sha(gw_dir(tmp_path) / n) for n in (*collect.COPY_FILES, "meta.json")}
    make_bad(fpl, how)
    assert collect.main(["--now", "2026-12-05T10:00Z", "--data-dir", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "saved: deadline capture GW14 2026-12-05T1000Z (data check failed: kept in captures/ only)" in out
    problem = next(line for line in out.splitlines() if line.startswith("PROBLEM"))
    assert problem.startswith("PROBLEM: GW14: capture 2026-12-05T1000Z fails the data check: ") and reason in problem
    assert "Kept: the deadline copy (capture 2026-12-05T0900Z" in problem
    assert "deadline snapshot" not in out
    assert {n: sha(gw_dir(tmp_path) / n) for n in before} == before
    meta = capture_meta(tmp_path, "2026-12-05T1000Z")
    assert meta["check"]["result"] == "fail" and meta["deadline_copy"] is False
    assert any(reason in text for text in meta["check"]["problems"])
    with gzip.open(gw_dir(tmp_path) / "captures" / "2026-12-05T1000Z" / "bootstrap.json.gz", "rt") as fh:
        assert json.load(fh) == fpl.boot  # the bad answer is kept as it came


def test_a_field_emptied_and_20_percent_gone_together(tmp_path, fpl):
    """The step file's test case: both faults in one capture. Both reasons are named; the copy stays."""
    collect.run(now=at(9), data_dir=tmp_path)
    make_bad(fpl, "20% of players gone")
    make_bad(fpl, "a field emptied")
    saved = collect.run(now=at(10), data_dir=tmp_path)
    assert saved[-1].startswith("PROBLEM") and "fell by 20.0%" in saved[-1]
    assert "chance_of_playing_next_round is empty in every row" in saved[-1]
    assert copy_meta(tmp_path)["capture"] == "2026-12-05T0900Z"


def test_a_good_capture_after_a_bad_one_replaces_the_copy(tmp_path, fpl):
    collect.run(now=at(9), data_dir=tmp_path)
    good = fpl.boot["elements"]
    make_bad(fpl, "20% of players gone")
    collect.run(now=at(9, 15), data_dir=tmp_path)
    fpl.boot["elements"] = good
    assert collect.run(now=at(9, 30), data_dir=tmp_path)[-1] == "deadline snapshot GW14"
    assert copy_meta(tmp_path)["capture"] == "2026-12-05T0930Z"
    # The check compares with the deadline copy (the 09:00 capture), not with the failed 09:15 capture.
    assert "capture 2026-12-05T0900Z" in capture_meta(tmp_path, "2026-12-05T0930Z")["check"]["against"]


def test_more_players_replace_the_copy_with_a_note(tmp_path, fpl):
    collect.run(now=at(9), data_dir=tmp_path)
    fpl.boot["elements"] = players(50)
    saved = collect.run(now=at(10), data_dir=tmp_path)
    assert saved[-1] == "deadline snapshot GW14"
    assert saved[1].startswith("INFO: GW14: capture 2026-12-05T1000Z: the player count rose by 25.0%")


def test_the_first_copy_is_saved_with_no_check(tmp_path, fpl):
    """A copy from older or odd data is better than none: the first capture of a gameweek always becomes the copy."""
    make_bad(fpl, "no players")
    saved = collect.run(now=at(9), data_dir=tmp_path)
    assert saved == ["deadline capture GW14 2026-12-05T0900Z (first copy, not checked)", "deadline snapshot GW14"]
    assert capture_meta(tmp_path, "2026-12-05T0900Z")["check"]["result"] == "not checked"


def test_a_copy_from_before_step_1_7_is_compared_too(tmp_path, fpl):
    """GW13's copy was saved before this step: no captures/, no capture in its meta. A refresh is checked against it,
    and the old copy gets no capture of its own (files saved before the step stay as they are)."""
    d = gw_dir(tmp_path)
    collect.write_json_gz(d / "bootstrap.json.gz", {"elements": players()})
    collect.write_json_gz(d / "fixtures.json.gz", [])
    (d / "meta.json").write_text(json.dumps({"gameweek": GW, "deadline_time": DEADLINE,
                                             "saved_at": "2026-12-04T12:00:00+00:00"}))
    make_bad(fpl, "20% of players gone")
    saved = collect.run(now=at(9), data_dir=tmp_path)
    assert saved[-1].startswith("PROBLEM")
    assert "a copy from before step 1.7, saved 2026-12-04T12:00:00+00:00, 40 players" in saved[-1]
    assert [p.name for p in (d / "captures").iterdir()] == ["2026-12-05T0900Z"]


def test_an_unreadable_copy_is_replaced_by_a_capture_that_passes_the_other_parts(tmp_path, fpl):
    d = gw_dir(tmp_path)
    d.mkdir(parents=True)
    (d / "bootstrap.json.gz").write_bytes(b"not gzip")
    (d / "fixtures.json.gz").write_bytes(b"not gzip")
    (d / "meta.json").write_text("{}")
    saved = collect.run(now=at(9), data_dir=tmp_path)
    assert saved[-1] == "deadline snapshot GW14"
    assert "cannot be read" in capture_meta(tmp_path, "2026-12-05T0900Z")["check"]["against"]


def test_no_capture_after_the_deadline(tmp_path, fpl):
    collect.run(now=at(9), data_dir=tmp_path)
    before = tree(gw_dir(tmp_path))
    for when in (at(11, 0), at(11, 1)):  # at the deadline and after it
        assert collect.run(now=when, data_dir=tmp_path) == []
    assert tree(gw_dir(tmp_path)) == before


# ---------- the step 1 check's capture line ----------

from src.fpl.collect import check  # noqa: E402


def statuses(results):
    return [s for s, _ in results]


def test_check_with_no_captures_is_info(tmp_path):
    assert statuses(check.check_captures(tmp_path)) == ["INFO"]


def test_check_ok_for_a_good_archive(tmp_path, fpl):
    for when in (at(0), at(9), at(10)):
        collect.run(now=when, data_dir=tmp_path)
    res = check.check_captures(tmp_path, now=at(10, 5))
    assert res == [("OK", "Deadline captures: 3 kept (GW14 to GW14). Each deadline copy that names a capture holds "
                          "the same files.")]


def test_check_problem_when_the_newest_capture_of_a_coming_deadline_failed(tmp_path, fpl):
    """The run turns red while a new run can still fix the copy. After the deadline it is history: INFO."""
    collect.run(now=at(9), data_dir=tmp_path)
    make_bad(fpl, "20% of players gone")
    collect.run(now=at(10), data_dir=tmp_path)
    res = check.check_captures(tmp_path, now=at(10, 5))
    assert statuses(res) == ["OK", "PROBLEM"]
    assert "GW14's newest capture (2026-12-05T1000Z) failed: the player count fell by 20.0%" in res[1][1]
    assert "Run Actions › Collect FPL data again before the deadline" in res[1][1]
    after = check.check_captures(tmp_path, now=at(11, 1))
    assert statuses(after) == ["OK", "INFO"] and "1 failed the data check" in after[1][1]
    assert "gw14/2026-12-05T1000Z" in after[1][1]


def test_check_info_when_an_older_capture_failed(tmp_path, fpl):
    collect.run(now=at(9), data_dir=tmp_path)
    good = fpl.boot["elements"]
    make_bad(fpl, "a club missing")
    collect.run(now=at(9, 15), data_dir=tmp_path)
    fpl.boot["elements"] = good
    collect.run(now=at(9, 30), data_dir=tmp_path)
    assert statuses(check.check_captures(tmp_path, now=at(9, 35))) == ["OK", "INFO"]


def test_check_problem_when_the_copy_differs_from_its_capture(tmp_path, fpl):
    collect.run(now=at(9), data_dir=tmp_path)
    collect.write_json_gz(gw_dir(tmp_path) / "fixtures.json.gz", [{"id": 99}])  # changed after the save
    res = check.check_captures(tmp_path, now=at(9, 5))
    assert statuses(res) == ["PROBLEM"] and "gw14 (capture 2026-12-05T0900Z) differs from that capture" in res[0][1]


def test_check_problem_when_the_named_capture_is_missing(tmp_path, fpl):
    collect.run(now=at(9), data_dir=tmp_path)
    collect.run(now=at(10), data_dir=tmp_path)
    meta = copy_meta(tmp_path)
    (gw_dir(tmp_path) / "meta.json").write_text(json.dumps({**meta, "capture": "2026-12-05T0959Z"}))
    assert statuses(check.check_captures(tmp_path, now=at(10, 5))) == ["PROBLEM"]


def test_check_problem_for_a_capture_with_a_missing_file_or_a_late_save(tmp_path, fpl):
    collect.run(now=at(9), data_dir=tmp_path)
    collect.run(now=at(10), data_dir=tmp_path)
    (gw_dir(tmp_path) / "captures" / "2026-12-05T0900Z" / "fixtures.json.gz").unlink()
    meta_path = gw_dir(tmp_path) / "captures" / "2026-12-05T1000Z" / "meta.json"
    meta_path.write_text(json.dumps({**json.loads(meta_path.read_text()), "saved_at": "2026-12-05T11:30:00+00:00"}))
    res = check.check_captures(tmp_path, now=at(12))
    assert statuses(res) == ["PROBLEM", "PROBLEM"]
    assert "gw14/2026-12-05T0900Z cannot be read or miss a file" in res[0][1]
    assert "gw14/2026-12-05T1000Z were saved after the deadline" in res[1][1]


def test_the_full_step_1_check_runs_the_capture_line(tmp_path, fpl):
    collect.run(now=at(9), data_dir=tmp_path)
    texts = [t for _, t in check.run_checks(tmp_path, now=at(9, 5))]
    assert any(t.startswith("Deadline captures: 1 kept") for t in texts)
