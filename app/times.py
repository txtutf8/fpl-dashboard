"""Step 11b: the time helper. Every time on the page goes through it (docs/design.md, decision 3).

The page shows each time in the reader's own time zone, with the zone's name: "12:00 CET", "Sat 5 Dec, 12:00 CET".
The browser gives the zone (Streamlit's st.context.timezone, an IANA name such as "Europe/Oslo").
No zone, or one that Python does not know: UTC, named "UTC" (edge case F43).
Saved files, the repo and the checks stay UTC. Only the words on the page change.

How the zone reaches every time: the page calls use() once, at the start of each run. A run makes all its words in
one thread, and the zone is kept per thread (a context variable), so two readers never see each other's zone.
A thread that never called use() (the tests, a background job) gets UTC.

Two kinds of words:
- a time: converted to the reader's zone, with the zone's name (clock, day_clock), or the reader's date (day);
- a calendar day that is not a time: FPL's UK price night, named as it is (calendar_day). It has no zone.
Standard library and pandas only. No other file in app/ formats an hour or a day (tests/app/test_app_times.py).
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import timezone, tzinfo
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pandas as pd

UTC = timezone.utc
MINUS = "−"
_reader: ContextVar[tzinfo] = ContextVar("reader_zone", default=UTC)


def zone(name) -> tzinfo:
    """The zone of an IANA name ("Europe/Oslo"). UTC for no name, or a name Python does not know (F43)."""
    if not isinstance(name, str) or not name.strip():
        return UTC
    try:
        return ZoneInfo(name.strip())
    except (ZoneInfoNotFoundError, ValueError, OSError):  # an unknown zone, or not a zone name at all ("../x")
        return UTC


def use(name) -> tzinfo:
    """The page: the reader's zone for this run (st.context.timezone). Returns the zone it uses."""
    z = zone(name)
    _reader.set(z)
    return z


def reader() -> tzinfo:
    """The zone of this run's reader; UTC when the page did not set one."""
    return _reader.get()


@contextmanager
def reading(name) -> Iterator[tzinfo]:
    """The tests: words made inside this block use the zone `name`; the zone before it comes back after it."""
    token = _reader.set(zone(name))
    try:
        yield _reader.get()
    finally:
        _reader.reset(token)


def local(ts) -> pd.Timestamp | None:
    """The time in the reader's zone. A time with no zone counts as UTC (every saved time is UTC). None: no time."""
    if ts is None or (not isinstance(ts, str) and pd.isna(ts)):
        return None
    t = pd.Timestamp(ts)
    if pd.isna(t):
        return None
    t = t.tz_localize("UTC") if t.tzinfo is None else t
    return t.tz_convert(reader())


def zone_name(t: pd.Timestamp) -> str:
    """The zone's short name at that time: "CET" in winter, "CEST" in summer. UTC is "UTC". A zone with no letters
    in its name (Python gives "+03"): "UTC+3", "UTC+5:30", "UTC−3"."""
    if reader() is UTC:
        return "UTC"
    name = t.tzname() or ""
    if name and name[0] not in "+-":
        return name
    minutes = int(t.utcoffset().total_seconds() // 60)
    if minutes == 0:
        return "UTC"
    hours, rest = divmod(abs(minutes), 60)
    return f"UTC{'+' if minutes > 0 else MINUS}{hours}" + (f":{rest:02d}" if rest else "")


def clock(ts) -> str:
    """"14:05 CET": the hour and minute in the reader's zone, and the zone's name. "–" for no time."""
    t = local(ts)
    return "–" if t is None else f"{t:%H:%M} {zone_name(t)}"


def day(ts) -> str:
    """"Sat 5 Dec": the reader's date of a time (a deadline's day). "–" for no time."""
    t = local(ts)
    return "–" if t is None else f"{t:%a} {t.day} {t:%b}"


def day_clock(ts) -> str:
    """"Sat 5 Dec, 14:05 CET": the date and the time in the reader's zone (decision 3). "–" for no time."""
    t = local(ts)
    return "–" if t is None else f"{day(t)}, {clock(t)}"


def clock_or_day(ts, now) -> str:
    """The time only when it falls on the reader's today ("10:00 CET"); else with its date ("Wed 12 Aug, 10:00 CET")."""
    t, n = local(ts), local(now)
    if t is None:
        return "–"
    return clock(t) if n is not None and t.date() == n.date() else day_clock(t)


def calendar_day(value) -> str:
    """"Mon 30 Nov": a calendar day that is not a time, such as FPL's UK price night ("2026-11-30"). No zone, so
    every reader sees the same day. "–" for no day."""
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return "–"
    t = pd.Timestamp(value)
    return "–" if pd.isna(t) else f"{t:%a} {t.day} {t:%b}"


def weekday(value) -> str:
    """"Sun": the weekday of a calendar day that is not a time, such as FPL's UK price night ("2026-12-06"). No zone,
    so every reader sees the same day (step 11.1f: "▲ Sun night"). "–" for no day."""
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return "–"
    t = pd.Timestamp(value)
    return "–" if pd.isna(t) else f"{t:%a}"
