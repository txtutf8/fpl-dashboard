"""Risk R12: the data age in the header and the warnings, with old and fresh fake data.

The fake season (tests/load/fake_data.py): deadlines GW1 1 Aug, GW2 8 Aug, GW3 15 Aug 2026, all 10:00 UTC.
Daily files saved 12 Aug 05:00 UTC. Results of GW1 and GW2 saved 9 Aug 06:00 UTC.
"""

import json

import pandas as pd
import pytest

import fake_app as fake
from app import freshness as F
from app import nav
from app import render as R
from app import sources
from src.fpl import load

T = pd.Timestamp
GW3 = T("2026-08-15T10:00:00Z")


@pytest.fixture
def world(tmp_path):
    """Fake saved data and a variants file with main from GW2 (GW1 needs no projection file)."""
    data = fake.saved_data(tmp_path / "data", projections=(2,))
    vf = tmp_path / "variants.json"
    vf.write_text(json.dumps({"variants": [{"name": "main", "role": "main", "start_gameweek": 2, "active": True}]}))
    return data, vf


@pytest.fixture
def near(world):
    """The same, with a daily players file saved 14 Aug 05:00 UTC: fresh in GW3's last 24 hours."""
    fake.fake_data.daily_csv(world[0] / "daily" / "2026-08-14.csv.gz", saved_at="2026-08-14T05:00:00Z")
    return world


def status(world, now) -> F.Status:
    data, vf = world
    return sources.data_status(data, T(now), vf)


def joined(s: F.Status) -> str:
    return "\n".join(s.warnings)


# ---------- the daily file (older than 30 hours) ----------

def test_fresh_data_gives_no_warning(world):
    s = status(world, "2026-08-12T12:00:00Z")
    assert s.warnings == [] and not s.fix
    assert s.newest_save == T("2026-08-12T05:00:00Z")


def test_daily_file_older_than_30_hours_warns(world):
    assert status(world, "2026-08-13T11:00:00Z").warnings == []  # exactly 30 h: still fine
    s = status(world, "2026-08-13T11:01:00Z")
    assert "The newest daily player file is 30 h old (saved Wed 12 Aug, 05:00 UTC)" in joined(s)
    assert "less than 30 h old" in joined(s) and s.fix
    assert "3 days old" in joined(status(world, "2026-08-15T06:00:00Z"))


def test_no_daily_file_warns(tmp_path):
    vf = tmp_path / "variants.json"
    vf.write_text(json.dumps({"variants": []}))
    s = sources.data_status(tmp_path / "empty", T("2026-08-12T12:00:00Z"), vf)
    assert "No daily player file is saved." in s.warnings
    assert any("The deadline list did not load" in w for w in s.warnings)  # no season file either
    assert s.newest_save is None


# ---------- a deadline passed with no saved projection file ----------

def test_deadline_passed_without_projection_file_warns(world):
    data, _ = world
    (data / "projections" / "main" / "gw02.csv.gz").unlink()
    s = status(world, "2026-08-12T12:00:00Z")
    assert s.warnings == ["GW2: the deadline passed with no saved or rebuilt projection file. Once its results are "
                          "saved, the bar counts GW2 as a fail. To fix: on GitHub, run Actions › Rebuild projections "
                          "(mode fill)."]
    assert not s.fix  # a frozen deadline cannot be fixed by a save run; the rebuild job is named in the warning


def test_gameweeks_before_mains_start_need_no_file(world):
    assert status(world, "2026-08-12T12:00:00Z").warnings == []  # GW1 has no file: main starts at GW2


def test_several_missed_deadlines_in_one_line(world, tmp_path):
    data, _ = world
    (data / "projections" / "main" / "gw02.csv.gz").unlink()
    vf = tmp_path / "v1.json"
    vf.write_text(json.dumps({"variants": [{"name": "main", "role": "main", "start_gameweek": 1, "active": True}]}))
    s = sources.data_status(data, T("2026-08-12T12:00:00Z"), vf)
    assert s.warnings == ["GW1, GW2: the deadlines passed with no saved or rebuilt projection file. Once their "
                          "results are saved, the bar counts them as a fail. To fix: on GitHub, run Actions › Rebuild "
                          "projections (mode fill)."]


def _rebuilt(data, gw, as_of, rebuilt=True):
    folder = data / "rebuilt" / "main"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"gw{gw:02d}.csv.gz").write_bytes(b"x")
    (folder / f"gw{gw:02d}.meta.json").write_text(json.dumps({"rebuilt": rebuilt, "as_of": as_of}))


def test_a_rebuilt_file_of_a_passed_deadline_gives_no_warning(world):
    """Step 3e: the rebuild job filled the gap (rule 5: rebuilt, as_of = the deadline)."""
    data, _ = world
    (data / "projections" / "main" / "gw02.csv.gz").unlink()
    _rebuilt(data, 2, "2026-08-08T10:00:00Z")
    assert status(world, "2026-08-12T12:00:00Z").warnings == []


@pytest.mark.parametrize("as_of, rebuilt", [("2026-08-08T11:00:00Z", True), ("2026-08-08T10:00:00Z", False)])
def test_a_rebuilt_file_that_breaks_the_rule_still_warns(world, as_of, rebuilt):
    data, _ = world
    (data / "projections" / "main" / "gw02.csv.gz").unlink()
    _rebuilt(data, 2, as_of, rebuilt)
    assert "GW2: the deadline passed with no saved or rebuilt" in joined(status(world, "2026-08-12T12:00:00Z"))


def test_meta_file_alone_does_not_count(world):
    data, _ = world
    (data / "projections" / "main" / "gw02.csv.gz").unlink()  # gw02.meta.json stays
    assert "GW2: the deadline passed" in joined(status(world, "2026-08-12T12:00:00Z"))


# ---------- the 24 hours before a deadline ----------

def test_missing_files_inside_24_hours_warn(near):
    assert status(near, GW3 - pd.Timedelta(hours=25)).warnings == []  # outside the window
    s = status(near, GW3 - pd.Timedelta(hours=23))
    assert s.warnings == ["GW3: the deadline is in 23 h, and the deadline copy is missing.",
                          "GW3: the deadline is in 23 h, and the projection file is missing."]
    assert s.fix


def test_saved_files_inside_24_hours_give_no_warning(near):
    data, _ = near
    fake.deadline_copy(data, 3, GW3 - pd.Timedelta(hours=23, minutes=30))
    fake.projection_file(data, 3, GW3 - pd.Timedelta(hours=23, minutes=20))
    assert status(near, GW3 - pd.Timedelta(hours=23)).warnings == []


def test_the_safety_copy_may_be_old_until_2_hours_before(near):
    """The jobs keep the safety copy until 3 hours before the deadline. A literal "older than 6 hours" rule
    would warn here on every healthy deadline; this rule does not."""
    data, _ = near
    fake.deadline_copy(data, 3, GW3 - pd.Timedelta(hours=23, minutes=50))
    fake.projection_file(data, 3, GW3 - pd.Timedelta(hours=23, minutes=40))
    for left in (12, 4, 2.5):  # 2.5 h: the first hour of the refresh is a grace for skipped runs
        assert status(near, GW3 - pd.Timedelta(hours=left)).warnings == [], left


def test_file_not_refreshed_in_the_last_2_hours_warns(near):
    data, _ = near
    fake.deadline_copy(data, 3, GW3 - pd.Timedelta(hours=23, minutes=50))
    fake.projection_file(data, 3, GW3 - pd.Timedelta(minutes=150))  # refreshed 2 h 30 min before
    s = status(near, GW3 - pd.Timedelta(minutes=90))
    assert s.warnings == ["GW3: the deadline is in 1 h 30 min, and the deadline copy is 22 h old "
                          "(saved Fri 14 Aug, 10:10 UTC). The jobs refresh it on each run in the last 3 hours."]
    assert s.fix


def test_file_younger_than_6_hours_is_fine_near_the_deadline(near):
    data, _ = near
    fake.deadline_copy(data, 3, GW3 - pd.Timedelta(hours=7))  # a late safety copy: 5.5 h old at the check
    fake.projection_file(data, 3, GW3 - pd.Timedelta(minutes=20))
    assert status(near, GW3 - pd.Timedelta(minutes=90)).warnings == []
    assert "deadline copy is 6 h old" in joined(status(near, GW3 - pd.Timedelta(minutes=59)))


def test_projection_file_without_save_time_counts_as_missing(near):
    data, _ = near
    fake.deadline_copy(data, 3, GW3 - pd.Timedelta(hours=20))
    fake.projection_file(data, 3, GW3 - pd.Timedelta(hours=20))
    (data / "projections" / "main" / "gw03.meta.json").unlink()
    assert "the projection file is missing" in joined(status(near, GW3 - pd.Timedelta(hours=10)))


def test_incomplete_deadline_copy_counts_as_missing(near):
    data, _ = near
    fake.deadline_copy(data, 3, GW3 - pd.Timedelta(hours=20))
    fake.projection_file(data, 3, GW3 - pd.Timedelta(hours=20))
    (data / "deadlines" / "gw03" / "fixtures.json.gz").unlink()  # step 2 skips a copy without its fixtures
    assert status(near, GW3 - pd.Timedelta(hours=10)).warnings == [
        "GW3: the deadline is in 10 h, and the deadline copy is missing."]


def test_projection_file_needed_only_from_mains_start(near, tmp_path):
    data, _ = near
    vf = tmp_path / "v4.json"
    vf.write_text(json.dumps({"variants": [{"name": "main", "role": "main", "start_gameweek": 4, "active": True}]}))
    s = sources.data_status(data, GW3 - pd.Timedelta(hours=10), vf)
    assert s.warnings == ["GW3: the deadline is in 10 h, and the deadline copy is missing."]


def test_after_the_last_deadline_no_window_check(near):
    s = status(near, "2026-08-16T12:00:00Z")  # GW3's deadline passed, no file: one warning, no window
    assert "GW3: the deadline passed" in joined(s)
    assert "the deadline is in" not in joined(s)


# ---------- the header's data age ----------

def test_newest_save_counts_daily_files_results_and_deadline_copies(world):
    data, _ = world
    assert F.newest_save(data) == T("2026-08-12T05:00:00Z")  # the daily files; results are older
    fake.deadline_copy(data, 3, T("2026-08-14T10:30:00Z"))
    assert F.newest_save(data) == T("2026-08-14T10:30:00Z")


def test_age_and_time_left_in_words():
    m = pd.Timedelta(minutes=1)
    assert [F.age_text(x * m) for x in (0, 25, 59, 60, 179, 47 * 60 + 59, 48 * 60, 100 * 60)] == [
        "1 min", "25 min", "59 min", "1 h", "2 h", "47 h", "2 days", "4 days"]
    assert [F.time_left_text(x * m) for x in (45, 60, 90, 150, 180, 23 * 60 + 59)] == [
        "45 min", "1 h", "1 h 30 min", "2 h 30 min", "3 h", "23 h"]


def test_header_shows_the_data_age():
    """Step 11b: the data age next to a dot (green; amber when the check warns). No tagline.
    Step 11.1b (app/nav.py): "Data 3 h" on the screen; screen readers also hear "old" and the check's words."""
    now = T("2026-08-12T08:10:00Z")
    html = nav.header(T("2026-08-12T05:00:00Z"), now)
    assert "<span class='ddot' aria-hidden='true'></span>Data 3 h<span class='sr'> old." in html
    assert "Data updated after" not in html
    assert "ddot warn" in nav.header(T("2026-08-12T05:00:00Z"), now, stale=True)
    assert "<span class='ddot warn' aria-hidden='true'></span>No data saved yet" in nav.header(None, now)
    assert "class='age'" not in nav.header()  # no time given (the check did not run): no dot, no age


def test_banner_lists_the_warnings_and_escapes_them():
    assert R.warning_banner([]) == ""
    html = R.warning_banner(["Details: <script>x</script>"], F.FIX)
    assert "Check the data" in html and "&lt;script&gt;" in html and "<script>" not in html
    assert "run Actions › Collect FPL data, then Actions › Save projections" in html
    assert "To fix" not in R.warning_banner(["a"], None)


# ---------- one rule with the loader and the jobs ----------

def test_daily_save_time_follows_step_2s_rule(tmp_path):
    """The page reads the gzip header itself. It must give the same time as step 2's players table."""
    data = fake.fake_data.build(tmp_path)
    pl = load.players(data_dir=data)
    assert F.newest_daily(data) == pl.loc[pl["source"] == "daily", "saved_at"].max()
    fake.fake_data.daily_csv(data / "daily" / "2026-08-13.csv.gz", saved_at="0")  # no time in the header
    pl = load.players(data_dir=data)
    assert F.newest_daily(data) == pl.loc[pl["source"] == "daily", "saved_at"].max() == T("2026-08-14T00:00:00Z")


def test_windows_match_the_jobs():
    from src.fpl.collect import collector
    from src.fpl.model.points import save
    assert F.WINDOW == pd.Timedelta(save.WINDOW) == pd.Timedelta(hours=collector.SAFETY_WINDOW_HOURS)
    assert F.REFRESH == pd.Timedelta(save.REFRESH) == pd.Timedelta(hours=collector.REFRESH_WINDOW_HOURS)
    assert F.GRACE < F.REFRESH


def test_check_reads_nothing_it_should_not_write(world):
    """The page only reads: the data folder is the same after a check."""
    data, _ = world
    before = sorted((p, p.stat().st_mtime_ns) for p in data.rglob("*"))
    status(world, GW3 - pd.Timedelta(hours=1))
    assert sorted((p, p.stat().st_mtime_ns) for p in data.rglob("*")) == before
