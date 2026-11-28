"""Step 1 check: is the saved data complete and correct?

Run: python -m src.fpl.collect.check

Reads only the files in data/. Needs no internet.
Prints one line per check: OK, PROBLEM or INFO. Exits with code 1 if any check is a PROBLEM.
"""

from __future__ import annotations

import gzip
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .collector import DATA_DIR, parse_time

MIN_PLAYERS = 500
MAX_DAILY_AGE_DAYS = 2
NEEDED_STATS = {"minutes", "total_points", "expected_goals", "expected_assists"}


def _gz_json(path: Path):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def check_gameweeks(data_dir: Path) -> list[tuple[str, str]]:
    folder = data_dir / "gameweeks"
    files = sorted(folder.glob("gw*.json.gz")) if folder.exists() else []
    if not files:
        return [("PROBLEM", "Gameweek results: no files saved.")]
    numbers = [int(re.search(r"gw(\d+)", f.name).group(1)) for f in files]
    out = []
    missing = sorted(set(range(1, max(numbers) + 1)) - set(numbers))
    if missing:
        out.append(("PROBLEM", f"Gameweek results: missing GW {', '.join(map(str, missing))}."))
    else:
        out.append(("OK", f"Gameweek results: GW1 to GW{max(numbers)} saved, no gaps."))
    bad = []
    for f, n in zip(files, numbers):
        try:
            elements = _gz_json(f).get("elements", [])
            stats = elements[0].get("stats", {}) if elements else {}
            if len(elements) < MIN_PLAYERS or not NEEDED_STATS <= set(stats):
                bad.append(n)
        except (OSError, ValueError):
            bad.append(n)
    if bad:
        out.append(("PROBLEM", f"Gameweek results: GW {', '.join(map(str, bad))} have too few players or missing stats."))
    else:
        out.append(("OK", f"Gameweek results: every file has {MIN_PLAYERS}+ players with minutes, points, xG and xA."))
    return out


def check_daily(data_dir: Path, today: date) -> list[tuple[str, str]]:
    folder = data_dir / "daily"
    days = sorted(
        date.fromisoformat(p.name[:10]) for p in folder.glob("????-??-??.csv.gz")
    ) if folder.exists() else []
    if not days:
        return [("PROBLEM", "Daily files: none saved.")]
    out = []
    latest = days[-1]
    age = (today - latest).days
    if age > MAX_DAILY_AGE_DAYS:
        out.append(("PROBLEM", f"Daily files: the newest is from {latest}, {age} days ago. The collector may have stopped."))
    else:
        out.append(("OK", f"Daily files: {len(days)} {'day' if len(days) == 1 else 'days'} saved. Newest: {latest}."))
    all_days = {days[0] + timedelta(d) for d in range((latest - days[0]).days + 1)}
    gaps = sorted(all_days - set(days))
    if gaps:
        out.append(("PROBLEM", f"Daily files: missing {len(gaps)} days, for example {gaps[0]}."))
    s = latest.isoformat()
    if (folder / f"{s}-fixtures.json.gz").exists() and (folder / f"{s}-season.json.gz").exists():
        out.append(("OK", f"Daily files: {s} also has the fixtures and season files."))
    else:
        out.append(("INFO", f"Daily files: {s} has no fixtures or season file yet. The next run after 03:00 UTC adds them."))
    return out


def gz_save_time(path: Path) -> datetime | None:
    """The save time in a gzip file's header, or None if the header has no time."""
    with open(path, "rb") as fh:
        header = fh.read(10)
    seconds = int.from_bytes(header[4:8], "little") if len(header) == 10 else 0
    return datetime.fromtimestamp(seconds, timezone.utc) if seconds else None


def check_save_times(data_dir: Path) -> list[tuple[str, str]]:
    """Step 2 needs the save time in each daily file. It must be on the file's own day (UTC)."""
    folder = data_dir / "daily"
    files = sorted(folder.glob("????-??-??*.gz")) if folder.exists() else []
    if not files:
        return []
    bad = []
    for f in files:
        saved = gz_save_time(f)
        if saved is None or saved.date().isoformat() != f.name[:10]:
            bad.append(f.name)
    if bad:
        shown = ", ".join(bad[:3]) + (f" and {len(bad) - 3} more" if len(bad) > 3 else "")
        return [("PROBLEM", f"Save times: {len(bad)} daily files have no save time on their own day: {shown}. "
                            "Step 2 then uses these files one day late.")]
    return [("OK", f"Save times: all {len(files)} daily files hold a save time on their own day.")]


def check_deadlines(data_dir: Path) -> list[tuple[str, str]]:
    folder = data_dir / "deadlines"
    dirs = sorted(d for d in folder.glob("gw*") if d.is_dir()) if folder.exists() else []
    if not dirs:
        return [("INFO", "Deadline snapshots: none yet. The first one is saved before the next deadline.")]
    out = []
    late, incomplete = [], []
    for d in dirs:
        meta_path = d / "meta.json"
        if not (meta_path.exists() and (d / "bootstrap.json.gz").exists() and (d / "fixtures.json.gz").exists()):
            incomplete.append(d.name)
            continue
        meta = json.loads(meta_path.read_text())
        if parse_time(meta["saved_at"]) >= parse_time(meta["deadline_time"]):
            late.append(d.name)
    numbers = [int(d.name[2:]) for d in dirs]
    out.append(("OK", f"Deadline snapshots: {len(dirs)} saved (GW{min(numbers)} to GW{max(numbers)})."))
    expected = set(range(min(numbers), max(numbers) + 1))
    missing = sorted(expected - set(numbers))
    if missing:
        out.append(("PROBLEM", f"Deadline snapshots: missing GW {', '.join(map(str, missing))}. GitHub may have started runs late."))
    if incomplete:
        out.append(("PROBLEM", f"Deadline snapshots: {', '.join(incomplete)} miss a file."))
    if late:
        out.append(("PROBLEM", f"Deadline snapshots: {', '.join(late)} were saved after the deadline."))
    elif not incomplete:
        out.append(("OK", "Deadline snapshots: all were saved before their deadline."))
    return out


def run_checks(data_dir: Path = DATA_DIR, today: date | None = None) -> list[tuple[str, str]]:
    today = today or datetime.now(timezone.utc).date()
    return (check_gameweeks(data_dir) + check_daily(data_dir, today)
            + check_save_times(data_dir) + check_deadlines(data_dir))


def main() -> int:
    results = run_checks()
    print("Step 1 check: data collector\n")
    for status, text in results:
        print(f"- {status}: {text}")
    problems = sum(1 for s, _ in results if s == "PROBLEM")
    print(f"\nResult: {'all checks OK' if not problems else f'{problems} problem(s) found'}.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
