"""Step 1 check: is the saved data complete and correct?

Run: python -m src.fpl.collect.check

Reads only the files in data/. Needs no internet.
Prints one line per check: OK, PROBLEM or INFO. Exits with code 1 if any check is a PROBLEM.
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from src.fpl import accepted, sanity
from .collector import CAPTURES, COPY_FILES, DATA_DIR, PRICE_FIELDS, PRICES, SET_PIECE_FIELDS, parse_time

MIN_PLAYERS = 500
MAX_DAILY_AGE_DAYS = 2
NEEDED_STATS = {"minutes", "total_points", "expected_goals", "expected_assists"}
# Step 1.9: a price file's field may be empty in every row only when FPL has no value for anyone: no player is locked.
PRICE_MAY_BE_EMPTY = {"price_change_locked_until"}
SET_PIECE_NAMES = {  # step 1.6: the plain name of each set-piece order column
    "penalties_order": "penalties",
    "corners_and_indirect_freekicks_order": "corners and indirect free kicks",
    "direct_freekicks_order": "direct free kicks",
}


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


def check_codes(data_dir: Path) -> list[tuple[str, str]]:
    """Step 2.1: from the first daily players file with a code column on, every players file
    gives each player one code. Older files have no code: step 2 fills it from the player ID."""
    folder = data_dir / "daily"
    files = sorted(folder.glob("????-??-??.csv.gz")) if folder.exists() else []
    if not files:
        return []
    old, coded, bad = [], [], []
    for f in files:
        try:
            with gzip.open(f, "rt", encoding="utf-8", newline="") as fh:
                reader = csv.DictReader(fh)
                codes = [row.get("code") or "" for row in reader] if "code" in (reader.fieldnames or []) else None
        except (OSError, ValueError, csv.Error):
            bad.append(f.name)
            continue
        if codes is None:
            (bad if coded else old).append(f.name)  # a file without codes after the first coded file is a PROBLEM
        elif not codes or "" in codes or len(set(codes)) < len(codes):
            coded.append(f.name)
            bad.append(f.name)
        else:
            coded.append(f.name)
    if not coded:
        return [("INFO", "Player codes: no daily players file has player codes yet. "
                         "The next daily file after 03:00 UTC adds them (step 2.1).")]
    out = []
    if bad:
        shown = ", ".join(bad[:3]) + (f" and {len(bad) - 3} more" if len(bad) > 3 else "")
        out.append(("PROBLEM", f"Player codes: {len(bad)} daily players files miss a code or give one code twice: {shown}."))
    else:
        files_text = "the daily players file" if len(coded) == 1 else f"all {len(coded)} daily players files"
        verb = "gives" if len(coded) == 1 else "give"
        out.append(("OK", f"Player codes: {files_text} from {coded[0][:10]} on {verb} each player one code."))
    if old:
        out.append(("INFO", f"Player codes: {len(old)} older daily players files ({old[0][:10]} to {old[-1][:10]}) "
                            "have no codes. They are from before step 2.1. Step 2 fills them from the player ID."))
    return out


def _shown(names: list[str]) -> str:
    return ", ".join(names[:3]) + (f" and {len(names) - 3} more" if len(names) > 3 else "")


def _club_names(data_dir: Path, day: str) -> dict[str, str]:
    """Club ID (as text) -> short name, from the same day's season file. Empty if the file is missing."""
    try:
        teams = _gz_json(data_dir / "daily" / f"{day}-season.json.gz").get("teams") or []
        return {str(t["id"]): t.get("short_name") or str(t["id"]) for t in teams}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def check_set_pieces(data_dir: Path) -> list[tuple[str, str]]:
    """Step 1.6: from the first daily players file with set-piece orders on, every players file has the
    three order columns. Two first-choice takers (order 1) for one kind at one club are INFO, not PROBLEM (review,
    30 Nov 2026): FPL does this at times. Past seasons' lists had it for corners (2 clubs, 2023/24) and direct free
    kicks (2 clubs, 2024/25). A PROBLEM would turn the hourly run red for weeks over FPL's own choice.
    Older files have no orders: step 2 leaves them empty."""
    folder = data_dir / "daily"
    files = sorted(folder.glob("????-??-??.csv.gz")) if folder.exists() else []
    if not files:
        return []
    old, ordered, bad, doubles = [], [], [], []
    newest_clubs, newest_firsts = set(), {}
    for f in files:
        try:
            with gzip.open(f, "rt", encoding="utf-8", newline="") as fh:
                reader = csv.DictReader(fh)
                has_orders = set(SET_PIECE_FIELDS) <= set(reader.fieldnames or [])
                rows = list(reader) if has_orders else []
        except (OSError, ValueError, csv.Error):
            bad.append(f.name)
            continue
        if not has_orders:
            (bad if ordered else old).append(f.name)  # a file without orders after the first one with orders
            continue
        ordered.append(f.name)
        firsts = {kind: Counter(r.get("team") or "?" for r in rows if (r.get(kind) or "").strip() == "1")
                  for kind in SET_PIECE_FIELDS}
        doubles += [(f.name[:10], club, kind, n) for kind, counts in firsts.items()
                    for club, n in sorted(counts.items()) if n > 1]
        newest_clubs = {r.get("team") for r in rows if r.get("team")}
        newest_firsts = firsts
    if not ordered:
        return [("INFO", "Set-piece orders: no daily players file has set-piece orders yet. "
                         "The next daily file after 03:00 UTC adds them (step 1.6).")]
    out = []
    if bad:
        out.append(("PROBLEM", f"Set-piece orders: {len(bad)} daily players files from after the first file with orders "
                               f"have no order columns, or cannot be read: {_shown(bad)}."))
    if doubles:
        cases = ", ".join(f"{day} {_club_names(data_dir, day).get(club, f'club {club}')} {SET_PIECE_NAMES[kind]} "
                          f"({n} players)" for day, club, kind, n in doubles[:3])
        more = f" and {len(doubles) - 3} more" if len(doubles) > 3 else ""
        doubles_line = ("INFO", f"Set-piece orders: a club lists more than one first-choice taker (order 1) "
                                f"in {len(doubles)} {'case' if len(doubles) == 1 else 'cases'}: {cases}{more}. "
                                "FPL does this at times (past seasons: corners, free kicks). Step 4.3 decides how to use them.")
    if not bad:
        files_text = "the daily players file" if len(ordered) == 1 else f"all {len(ordered)} daily players files"
        verb = "has" if len(ordered) == 1 else "have"
        out.append(("OK", f"Set-piece orders: {files_text} from {ordered[0][:10]} on {verb} the three order columns."))
    if doubles:
        out.append(doubles_line)
    day = ordered[-1][:10]
    missing = {kind: sorted(newest_clubs - set(newest_firsts[kind]), key=lambda c: int(c) if c.isdigit() else 0)
               for kind in SET_PIECE_FIELDS}
    if any(missing.values()):
        names = _club_names(data_dir, day)
        parts = [f"{SET_PIECE_NAMES[k]}: {', '.join(names.get(c, f'club {c}') for c in clubs)}"
                 for k, clubs in missing.items() if clubs]
        out.append(("INFO", f"Set-piece orders: in the newest file ({day}), some clubs have no first-choice taker. "
                            f"{'; '.join(parts)}. FPL may not set one."))
    if old:
        text = (f"1 older daily players file ({old[0][:10]}) has no orders. It is from before step 1.6."
                if len(old) == 1 else f"{len(old)} older daily players files ({old[0][:10]} to {old[-1][:10]}) "
                "have no orders. They are from before step 1.6.")
        out.append(("INFO", f"Set-piece orders: {text} Step 2 leaves their orders empty."))
    return out


def _read_players(path: Path) -> list[dict]:
    with gzip.open(path, "rt", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def check_players(data_dir: Path) -> list[tuple[str, str]]:
    """Step 5b (risk R14): the newest daily players file passes the sanity rule (src.fpl.sanity), against the
    daily players file before it. A renamed or dropped field is otherwise silent: the file saves it empty.
    Only the newest file counts: older files are frozen, and a past problem would keep the check red for ever."""
    folder = data_dir / "daily"
    files = sorted(folder.glob("????-??-??.csv.gz")) if folder.exists() else []
    if not files:
        return []
    newest = files[-1]
    try:
        rows = _read_players(newest)
    except (OSError, ValueError, csv.Error) as err:
        return [("PROBLEM", f"Player data: {newest.name} cannot be read: {err}.")]
    before, what = None, "no older file"
    if len(files) > 1:
        try:
            before, what = len(_read_players(files[-2])), f"{files[-2].name[:10]}'s file"
        except (OSError, ValueError, csv.Error):
            what = f"{files[-2].name[:10]}'s file (it cannot be read)"
    empty = sanity.empty_fields(rows, some_row=sanity.MODEL_FIELDS)
    found, notes = sanity.problems(len(rows), (r.get("team") for r in rows), before, sanity.DAILY_MAX_DROP, empty,
                                   what=what)
    day = newest.name[:10]
    out = [("PROBLEM", f"Player data: {day}: {text}.") for text in found]
    out += [("INFO", f"Player data: {day}: {text}.") for text in notes]
    if not found:
        compared = f", against {what} ({before:,} players)" if before else ""
        out.insert(0, ("OK", f"Player data: {day} has {len(rows):,} players from {sanity.CLUBS} clubs, and every "
                             f"field the model uses has values{compared}."))
    return out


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


def _sha(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def check_captures(data_dir: Path, now: datetime | None = None) -> list[tuple[str, str]]:
    """Step 1.7: the capture archive, data/deadlines/gwNN/captures/<time>/.
    - Every capture has its three files, a check result, and a save time before its deadline.
    - A deadline copy that names a capture holds the same two data files as that capture (SHA-256).
    - The newest capture of a coming deadline failed the data check: PROBLEM. A new run can still replace the copy.
    - Any other failed capture: INFO. It stayed out of the deadline copy, as the rule says."""
    now = now or datetime.now(timezone.utc)
    folder = data_dir / "deadlines"
    gws = sorted(d for d in folder.glob("gw*") if (d / CAPTURES).is_dir()) if folder.exists() else []
    if not gws:
        return [("INFO", "Deadline captures: none yet. From step 1.7, each deadline copy is also kept as a capture "
                         "in its gameweek's captures/ folder.")]
    total, bad, late, differ, coming, kept_out = 0, [], [], [], [], []
    for d in gws:
        caps = []
        for c in sorted(p for p in (d / CAPTURES).iterdir() if p.is_dir()):
            try:
                meta = json.loads((c / "meta.json").read_text(encoding="utf-8"))
                saved, deadline, result = parse_time(meta["saved_at"]), parse_time(meta["deadline_time"]), \
                    meta["check"]["result"]
            except (OSError, ValueError, KeyError, TypeError):
                bad.append(f"{d.name}/{c.name}")
                continue
            if not all((c / n).is_file() for n in COPY_FILES):
                bad.append(f"{d.name}/{c.name}")
                continue
            if saved >= deadline:
                late.append(f"{d.name}/{c.name}")
            caps.append((saved, c.name, deadline, result, meta.get("check", {}).get("problems") or []))
        total += len(caps)
        try:
            named = json.loads((d / "meta.json").read_text(encoding="utf-8")).get("capture")
        except (OSError, ValueError, AttributeError):
            named = None
        if named and any(_sha(d / CAPTURES / named / n) != _sha(d / n) or _sha(d / n) is None for n in COPY_FILES):
            differ.append(f"{d.name} (capture {named})")
        if not caps:
            continue
        newest = max(caps, key=lambda c: (c[0], c[1]))
        for c in caps:
            if c[3] != "fail":
                continue
            if c is newest and now < c[2]:
                coming.append(f"GW{d.name[2:]}'s newest capture ({c[1]}) failed: {'; '.join(c[4]) or 'no reason saved'}")
            else:
                kept_out.append(f"{d.name}/{c[1]}")
    numbers = [int(d.name[2:]) for d in gws]
    out = []
    if bad:
        out.append(("PROBLEM", f"Deadline captures: {_shown(bad)} cannot be read or miss a file."))
    if late:
        out.append(("PROBLEM", f"Deadline captures: {_shown(late)} were saved after the deadline."))
    if differ:
        out.append(("PROBLEM", f"Deadline captures: the deadline copy of {', '.join(differ)} differs from that capture, "
                               "or the capture is missing. A saved file was changed or removed."))
    if coming:
        out.append(("PROBLEM", f"Deadline captures: {'. '.join(coming)}. The deadline copy kept an older capture. "
                               "Run Actions › Collect FPL data again before the deadline."))
    if not (bad or late or differ):
        out.insert(0, ("OK", f"Deadline captures: {total} kept (GW{min(numbers)} to GW{max(numbers)}). Each deadline "
                             "copy that names a capture holds the same files."))
    if kept_out:
        out.append(("INFO", f"Deadline captures: {len(kept_out)} failed the data check and stayed out of the deadline "
                            f"copy: {_shown(kept_out)}."))
    return out


def check_prices(data_dir: Path) -> list[tuple[str, str]]:
    """Step 1.9: FPL's price forecast, data/prices/YYYY-MM-DD/HH.csv.gz (one file per UTC hour).
    Only the newest file counts for the fields (older files are frozen; a past problem would keep the check red):
    every column is there, it has players, its fetched_at is in its own hour, and no field is empty in every row
    (FPL renamed or dropped it). price_change_locked_until may be empty: no player is locked.
    A missing hour is INFO: GitHub skips timed runs, and FPL does not answer while it updates the game."""
    folder = data_dir / PRICES
    files = []
    for f in sorted(folder.glob("????-??-??/??.csv.gz")) if folder.exists() else []:
        try:
            files.append((datetime.strptime(f"{f.parent.name} {f.name[:2]}", "%Y-%m-%d %H").replace(
                tzinfo=timezone.utc), f))
        except ValueError:
            continue
    if not files:
        return [("INFO", "Price forecast: no hour file yet. From step 1.9 the first collector run in each UTC hour "
                         "saves one.")]
    (first, _), (hour, newest) = files[0], files[-1]
    name = f"{hour:%Y-%m-%d %H}:00 UTC"
    try:
        rows = _read_players(newest)
        with gzip.open(newest, "rt", encoding="utf-8", newline="") as fh:
            columns = next(csv.reader(fh), [])
    except (OSError, ValueError, csv.Error) as err:
        return [("PROBLEM", f"Price forecast: the newest file ({name}) cannot be read: {err}.")]
    found = []
    missing = [c for c in PRICE_FIELDS if c not in columns]
    if missing:
        found.append(f"it has no column {', '.join(missing)}")
    if not rows:
        found.append("it has no players")
    else:
        found += sanity.empty_fields(rows, some_row=[c for c in PRICE_FIELDS if c in columns
                                                     and c not in PRICE_MAY_BE_EMPTY])
        late = sum(1 for r in rows if not (r.get("fetched_at") or "").startswith(f"{hour:%Y-%m-%dT%H}:"))
        if late:
            found.append(f"fetched_at is not in the file's hour in {late:,} of {len(rows):,} rows")
    out = [("PROBLEM", f"Price forecast: the newest file ({name}): {text}.") for text in found]
    days = len({h.date() for h, _ in files})
    if not found:
        out.append(("OK", f"Price forecast: {len(files):,} hour {'file' if len(files) == 1 else 'files'} on "
                          f"{days} {'day' if days == 1 else 'days'}. The newest ({name}) has {len(rows):,} players, "
                          "and every field has values."))
    hours = int((hour - first).total_seconds() // 3600) + 1
    if hours > len(files):
        out.append(("INFO", f"Price forecast: {hours - len(files):,} of {hours:,} hours from {first:%Y-%m-%d %H}:00 "
                            f"to {name} have no file. GitHub skipped the runs, or FPL did not answer."))
    return out


def run_checks(data_dir: Path = DATA_DIR, today: date | None = None, now: datetime | None = None
               ) -> list[tuple[str, str]]:
    today = today or datetime.now(timezone.utc).date()
    return (check_gameweeks(data_dir) + check_daily(data_dir, today)
            + check_save_times(data_dir) + check_codes(data_dir) + check_set_pieces(data_dir)
            + check_players(data_dir) + check_deadlines(data_dir) + check_captures(data_dir, now)
            + check_prices(data_dir))


def main() -> int:
    results = run_checks()
    print("Step 1 check: data collector\n")
    return accepted.finish(results, "src.fpl.collect.check")  # step 4.1: config/accepted.json


if __name__ == "__main__":
    sys.exit(main())
