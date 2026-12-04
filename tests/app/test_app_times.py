"""Step 11b: the time helper (app/times.py). Every time on the page is in the reader's zone, with the zone's name.
No zone, or a zone the computer does not know: UTC, named (edge case F43). Saved files stay UTC.
The page test (a reader in Oslo, through st.context.timezone) is in test_app_sections.py."""

import re
import threading
from pathlib import Path

import pandas as pd
import pytest

from app import times

APP = Path(__file__).resolve().parents[2] / "app"
WINTER = pd.Timestamp("2026-12-05T13:05:00Z")  # Sat 5 Dec 2026
SUMMER = pd.Timestamp("2026-08-15T10:00:00Z")  # Sat 15 Aug 2026


def test_a_reader_in_oslo_sees_cet_in_winter_and_cest_in_summer():
    with times.reading("Europe/Oslo"):
        assert times.clock(WINTER) == "14:05 CET"
        assert times.day_clock(WINTER) == "Sat 5 Dec, 14:05 CET"
        assert times.clock(SUMMER) == "12:00 CEST"
        assert times.day_clock(SUMMER) == "Sat 15 Aug, 12:00 CEST"


def test_no_time_zone_gives_utc():
    assert times.reader() is times.UTC  # a thread that never set one: the tests, a background job
    assert times.day_clock(WINTER) == "Sat 5 Dec, 13:05 UTC"
    for name in (None, "", "  ", 3):
        with times.reading(name):
            assert times.clock(WINTER) == "13:05 UTC", name


@pytest.mark.parametrize("name", ["Mars/Olympus_Mons", "Not a zone", "../../etc/passwd", "Europe/", "/abs"])
def test_an_unknown_zone_gives_utc_and_no_error(name):
    """Edge case F43: Python's time zone list may lack the reader's zone (or the browser sends rubbish)."""
    assert times.zone(name) is times.UTC
    with times.reading(name):
        assert times.day_clock(WINTER) == "Sat 5 Dec, 13:05 UTC"


def test_the_reader_s_date_can_differ_from_utc():
    """23:30 UTC on Fri 4 Dec is Sat 5 Dec in Oslo and still Fri 4 Dec in New York."""
    late = pd.Timestamp("2026-12-04T23:30:00Z")
    with times.reading("Europe/Oslo"):
        assert times.day(late) == "Sat 5 Dec" and times.clock(late) == "00:30 CET"
    with times.reading("America/New_York"):
        assert times.day_clock(late) == "Fri 4 Dec, 18:30 EST"


def test_zones_with_no_letters_get_an_offset_name():
    """Python names some zones only by their offset ("+03"): the page says "UTC+3"."""
    with times.reading("Europe/Istanbul"):
        assert times.clock(WINTER) == "16:05 UTC+3"
    with times.reading("Asia/Kolkata"):
        assert times.clock(WINTER) in ("18:35 IST", "18:35 UTC+5:30")
    with times.reading("America/Sao_Paulo"):
        assert times.clock(WINTER) == "10:05 UTC−3"
    with times.reading("America/St_Johns"):
        assert times.clock(WINTER) == "09:35 NST"


def test_a_time_with_no_zone_counts_as_utc_and_no_time_gives_a_dash():
    with times.reading("Europe/Oslo"):
        assert times.clock(pd.Timestamp("2026-12-05T13:05:00")) == "14:05 CET"
        assert times.clock("2026-12-05T13:05:00Z") == "14:05 CET"
    for nothing in (None, pd.NaT, float("nan")):
        assert times.clock(nothing) == times.day(nothing) == times.day_clock(nothing) == "–"
        assert times.clock_or_day(nothing, WINTER) == times.calendar_day(nothing) == "–"


def test_the_time_alone_on_the_readers_today():
    now = pd.Timestamp("2026-12-05T20:00:00Z")
    with times.reading("Europe/Oslo"):
        assert times.clock_or_day(WINTER, now) == "14:05 CET"
        assert times.clock_or_day(pd.Timestamp("2026-12-04T22:30:00Z"), now) == "Fri 4 Dec, 23:30 CET"
        assert times.clock_or_day(pd.Timestamp("2026-12-04T23:30:00Z"), now) == "00:30 CET"  # Oslo's today
    assert times.clock_or_day(pd.Timestamp("2026-12-04T23:30:00Z"), now) == "Fri 4 Dec, 23:30 UTC"
    assert times.clock_or_day(WINTER, None) == "Sat 5 Dec, 13:05 UTC"


def test_a_calendar_day_has_no_zone():
    """FPL's UK price night is a day, not a time: every reader sees the same day."""
    for name in (None, "Pacific/Auckland", "America/Los_Angeles"):
        with times.reading(name):
            assert times.calendar_day("2026-11-30") == "Mon 30 Nov"
            assert times.calendar_day(pd.Timestamp("2026-11-30")) == "Mon 30 Nov"


def test_two_readers_never_see_each_others_zone():
    """Streamlit runs each reader's page in its own thread: the zone is kept per thread."""
    seen = {}

    def page(name, key):
        times.use(name)
        barrier.wait(5)  # both threads have set their zone before either reads it
        seen[key] = times.clock(WINTER)

    barrier = threading.Barrier(2)
    a = threading.Thread(target=page, args=("Europe/Oslo", "a"))
    b = threading.Thread(target=page, args=("Asia/Tokyo", "b"))
    for t in (a, b):
        t.start()
    for t in (a, b):
        t.join(10)
    assert seen == {"a": "14:05 CET", "b": "22:05 JST"}
    assert times.reader() is times.UTC  # this thread is untouched


def test_reading_gives_the_zone_back_after_the_block():
    with times.reading("Europe/Oslo"):
        with times.reading("Asia/Tokyo"):
            assert times.clock(WINTER) == "22:05 JST"
        assert times.clock(WINTER) == "14:05 CET"
    assert times.reader() is times.UTC


def test_no_file_in_app_formats_a_time_outside_the_helper():
    """One rule for every time on the page: only app/times.py turns a time into words."""
    codes = re.compile(r"strftime|:%[HMaAbBdmyYS]|%[HM]\b|\.hour\b|\.minute\b|day_name|month_name|\}\s*UTC\b")
    bad = []
    for path in sorted(APP.rglob("*.py")):
        if path.name == "times.py":
            continue
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if codes.search(line):
                bad.append(f"{path.relative_to(APP.parent)}:{n}: {line.strip()}")
    assert not bad, "\n".join(bad)
