"""Risk R12 (skipped runs are silent): the age of the saved data, and warnings when a save is missing or late.

GitHub skips some timed runs and gives no alert. So the page checks the saved files itself, on every page load:
1. The header shows the age of the newest file the collector saved (daily files, deadline copies, results).
2. A warning shows when:
   - the newest daily players file is older than 30 hours;
   - a deadline passed with no saved projection file of main (from main's start gameweek), and no rebuilt file
     (step 3e: data/rebuilt/, made by Actions › Rebuild projections; its meta must say rebuilt, with as_of = the
     deadline). The page does not check the rebuilt file's commit: the Track record does (it needs git);
   - the next deadline is less than 24 hours away and its deadline copy or main's projection file is missing;
   - the next deadline is less than 2 hours away and one of the two files is older than 6 hours.
Why the age check starts 2 hours before the deadline: both jobs save one safety copy up to 24 hours before,
and refresh it only on each run in the last 3 hours (src/fpl/collect/collector.py, src/fpl/model/points/save.py).
Between those times an old file is normal. The first hour of the refresh is a grace for skipped runs.

The save time of a daily file comes from its gzip header, with step 2's rule (src/fpl/load/loader.py).
The page reads the headers itself, so the check works even when the loader or the model fails.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from . import times

DAILY_MAX_AGE = pd.Timedelta(hours=30)  # the newest daily file must be younger than this (R12)
WINDOW = pd.Timedelta(hours=24)  # the jobs save a safety copy in the last 24 hours before a deadline
REFRESH = pd.Timedelta(hours=3)  # the jobs refresh both files on each run in the last 3 hours
GRACE = pd.Timedelta(hours=1)  # the first hour of the refresh: a skipped run is normal
MAX_AGE = pd.Timedelta(hours=6)  # from REFRESH - GRACE before the deadline: a file older than this was not refreshed

FIX = "To fix: on GitHub, run Actions › Collect FPL data, then Actions › Save projections."
REBUILD_FIX = "To fix: on GitHub, run Actions › Rebuild projections (mode fill)."  # step 3e: after the deadline


@dataclass
class Status:
    now: pd.Timestamp | None  # None: the check did not run (the header then shows no age)
    newest_save: pd.Timestamp | None  # the newest file the collector saved
    warnings: list[str] = field(default_factory=list)
    fix: bool = False  # True when a run by hand can still fix a warning


def utc_now() -> pd.Timestamp:
    return pd.Timestamp.now(tz="UTC")


# ---------- save times ----------

def gzip_saved_at(path: Path) -> pd.Timestamp | None:
    """The save time in the gzip header, or None (no time, not a gzip file, or not readable)."""
    try:
        with open(path, "rb") as fh:
            head = fh.read(8)
    except OSError:
        return None
    if len(head) < 8 or head[:2] != b"\x1f\x8b":
        return None
    seconds = int.from_bytes(head[4:8], "little")
    return pd.Timestamp(seconds, unit="s", tz="UTC") if seconds else None


def daily_saved_at(path: Path) -> pd.Timestamp:
    """Step 2's rule: the gzip header's time if it is on the file's day D, else D+1 00:00 UTC."""
    day = pd.Timestamp(Path(path).name[:10], tz="UTC")
    saved = gzip_saved_at(path)
    return saved if saved is not None and day <= saved < day + pd.Timedelta(days=1) else day + pd.Timedelta(days=1)


def _meta_saved_at(path: Path) -> pd.Timestamp | None:
    try:
        ts = pd.Timestamp(json.loads(Path(path).read_text(encoding="utf-8"))["saved_at"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


def newest_daily(data_dir: Path) -> pd.Timestamp | None:
    """The save time of the newest daily players file (data/daily/YYYY-MM-DD.csv.gz)."""
    folder = Path(data_dir) / "daily"
    times = [daily_saved_at(p) for p in folder.glob("????-??-??.csv.gz")] if folder.is_dir() else []
    return max(times) if times else None


def deadline_copy_saved_at(data_dir: Path, gameweek: int) -> pd.Timestamp | None:
    """The save time of a complete deadline copy (meta.json, bootstrap and fixtures, as step 2 needs). None: missing."""
    d = Path(data_dir) / "deadlines" / f"gw{gameweek:02d}"
    if not all((d / n).is_file() for n in ("meta.json", "bootstrap.json.gz", "fixtures.json.gz")):
        return None
    return _meta_saved_at(d / "meta.json")


def projection_file(data_dir: Path, variant: str, gameweek: int) -> Path:
    return Path(data_dir) / "projections" / variant / f"gw{gameweek:02d}.csv.gz"


def projection_saved_at(data_dir: Path, variant: str, gameweek: int) -> pd.Timestamp | None:
    """The save time of a projection file (from its meta file). None: the file or its save time is missing."""
    path = projection_file(data_dir, variant, gameweek)
    if not path.is_file():
        return None
    return _meta_saved_at(path.with_name(f"gw{gameweek:02d}.meta.json"))


def has_rebuilt_file(data_dir: Path, variant: str, gameweek: int, deadline: pd.Timestamp) -> bool:
    """Step 3e: a rebuilt file of a passed deadline whose meta says rebuilt, with as_of = the deadline (rule 5)."""
    folder = Path(data_dir) / "rebuilt" / variant
    if not (folder / f"gw{gameweek:02d}.csv.gz").is_file():
        return False
    try:
        meta = json.loads((folder / f"gw{gameweek:02d}.meta.json").read_text(encoding="utf-8"))
        as_of = pd.Timestamp(meta["as_of"])
    except (OSError, ValueError, KeyError, TypeError):
        return False
    as_of = as_of.tz_localize("UTC") if as_of.tzinfo is None else as_of.tz_convert("UTC")
    return meta.get("rebuilt") is True and as_of == deadline


def newest_save(data_dir: Path) -> pd.Timestamp | None:
    """The newest file the collector saved: daily files, deadline copies and gameweek results."""
    data_dir = Path(data_dir)
    times = []
    daily = data_dir / "daily"
    if daily.is_dir():
        times += [daily_saved_at(p) for p in daily.glob("????-??-??*.gz")]
    deadlines = data_dir / "deadlines"
    if deadlines.is_dir():
        times += [_meta_saved_at(p) for p in deadlines.glob("gw*/meta.json")]
    results = data_dir / "gameweeks"
    if results.is_dir():
        times += [gzip_saved_at(p) for p in results.glob("gw*.json.gz")]
    times = [t for t in times if t is not None]
    return max(times) if times else None


# ---------- plain words ----------

def age_text(delta: pd.Timedelta) -> str:
    """How long ago, in words: "25 min", "3 h", "4 days". Never below 1 min."""
    minutes = max(1, int(delta.total_seconds() // 60))
    if minutes < 60:
        return f"{minutes} min"
    hours = minutes // 60
    return f"{hours} h" if hours < 48 else f"{hours // 24} days"


def time_left_text(delta: pd.Timedelta) -> str:
    """How long until the deadline: "20 h", "1 h 30 min", "45 min"."""
    minutes = max(0, int(delta.total_seconds() // 60))
    hours, rest = divmod(minutes, 60)
    if hours == 0:
        return f"{rest} min"
    if hours >= 3 or rest == 0:
        return f"{hours} h"
    return f"{hours} h {rest} min"


def stamp(ts: pd.Timestamp) -> str:
    """"Wed 12 Aug, 05:00 CEST": a save time in the reader's zone (step 11b: app/times.py)."""
    return times.day_clock(ts)


def _gw_list(gws: list[int]) -> str:
    return ", ".join(f"GW{g}" for g in gws)


# ---------- the checks ----------

def check(data_dir: Path, now: pd.Timestamp, gameweeks: pd.DataFrame | None, variant: str = "main",
          start_gameweek: int | None = None, gameweeks_error: str | None = None) -> Status:
    """Every warning for the page, in plain words. gameweeks: step 2's gameweeks table (gameweek, deadline_time),
    or None when it did not load (gameweeks_error says why). start_gameweek: main's first live gameweek."""
    status = Status(now=now, newest_save=newest_save(data_dir))

    daily = newest_daily(data_dir)
    if daily is None:
        status.warnings.append("No daily player file is saved.")
        status.fix = True
    elif now - daily > DAILY_MAX_AGE:
        status.warnings.append(f"The newest daily player file is {age_text(now - daily)} old (saved {stamp(daily)}). "
                               "It should be less than 30 h old. The hourly job may have stopped.")
        status.fix = True

    if gameweeks is None:
        status.warnings.append("The deadline list did not load, so the page cannot check the deadline files."
                               + (f" Details: {gameweeks_error}" if gameweeks_error else ""))
        return status
    gws = gameweeks.dropna(subset=["gameweek", "deadline_time"]).sort_values("deadline_time")
    start = 1 if start_gameweek is None else int(start_gameweek)

    passed = [int(g) for g, t in zip(gws["gameweek"], gws["deadline_time"])
              if t <= now and int(g) >= start and not projection_file(data_dir, variant, int(g)).is_file()
              and not has_rebuilt_file(data_dir, variant, int(g), t)]
    if len(passed) == 1:
        status.warnings.append(f"{_gw_list(passed)}: the deadline passed with no saved or rebuilt projection file. "
                               f"Once its results are saved, the bar counts {_gw_list(passed)} as a fail. {REBUILD_FIX}")
    elif passed:
        status.warnings.append(f"{_gw_list(passed)}: the deadlines passed with no saved or rebuilt projection file. "
                               f"Once their results are saved, the bar counts them as a fail. {REBUILD_FIX}")

    later = gws[gws["deadline_time"] > now]
    if later.empty:
        return status
    gw, deadline = int(later["gameweek"].iloc[0]), later["deadline_time"].iloc[0]
    left = deadline - now
    if left > WINDOW:
        return status
    files = [("deadline copy", deadline_copy_saved_at(data_dir, gw))]
    if gw >= start:
        files.append(("projection file", projection_saved_at(data_dir, variant, gw)))
    for name, saved in files:
        if saved is None:
            status.warnings.append(f"GW{gw}: the deadline is in {time_left_text(left)}, and the {name} is missing.")
            status.fix = True
        elif left <= REFRESH - GRACE and now - saved > MAX_AGE:
            status.warnings.append(
                f"GW{gw}: the deadline is in {time_left_text(left)}, and the {name} is {age_text(now - saved)} old "
                f"(saved {stamp(saved)}). The jobs refresh it on each run in the last 3 hours.")
            status.fix = True
    return status
