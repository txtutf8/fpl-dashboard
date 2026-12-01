"""Collect FPL API data and save it to data/.

Run: python -m src.fpl.collect
Dry run (step 3e, the merge check): python -m src.fpl.collect --now 2026-12-01T17:00Z --data-dir <a copy of data/>.
--now sets the clock that decides what to save and the save times. The data still comes from FPL now.

Each run does four jobs, in this order:
1. Deadline snapshot: a safety copy as soon as the deadline is less than SAFETY_WINDOW_HOURS away,
   then a fresh copy on every run in the last REFRESH_WINDOW_HOURS. The newest good capture before the deadline wins.
   (GitHub often skips timed runs. The long window makes sure that at least one copy exists.)
   A copy holds the full player and fixture data for that gameweek. It is written only BEFORE
   the deadline, so a snapshot is frozen once the deadline passes. Its meta.json holds the save time and (step 3e)
   code_version, the commit of the job's checkout.
   Step 1.7: each of these runs first writes a capture: data/deadlines/gwNN/captures/<YYYY-MM-DDTHHMMZ>/, with the
   same three files. A capture is never overwritten. Its meta.json adds the result of the data check.
   - The first copy of a gameweek: the capture becomes the deadline copy with no check (old data beats no data).
   - A refresh: the capture must pass step 5b's sanity rule (src.fpl.sanity) against the deadline copy it would
     replace: players fell 5% at most, 20 clubs, no field the model reads empty in every row. Pass: its files replace
     the deadline copy, and the copy's meta.json names the capture. Fail: the deadline copy stays, and the run prints
     PROBLEM. The exit code stays 0, so the workflow still pushes the capture; the step 1 check turns the run red.
2. Price forecast (step 1.9): the first run in each UTC hour saves FPL's own price forecast for every player in
   data/prices/YYYY-MM-DD/HH.csv.gz. A file is written once and never changed. A later run in the same hour writes
   nothing. A missing hour (GitHub skipped the runs, or FPL did not answer) stays missing.
   A field that FPL drops is saved empty: the step 1 check then prints PROBLEM. The collector does not stop.
3. Gameweek results: for every finished gameweek without a saved file, save the
   per-player match stats (minutes, points, xG, xA, defensive stats).
4. Daily files: once a day, save three files:
   - players: prices, injury flags, news and set-piece orders for every player (CSV)
   - fixtures: all fixtures of the season, with dates and scores
   - season: clubs, gameweeks with deadlines, and game settings
"""

from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import shutil
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from src.fpl import sanity
from src.fpl.version import code_version

BASE_URL = "https://fantasy.premierleague.com/api"
DATA_DIR = Path(__file__).resolve().parents[3] / "data"
SAFETY_WINDOW_HOURS = 24  # save a first copy as soon as the deadline is this close
REFRESH_WINDOW_HOURS = 3  # replace the copy on every run this close to the deadline
DAILY_HOUR_UTC = 3
HEADERS = {"User-Agent": "fpl-dashboard data collector (personal project)"}

# Step 1.7: every capture before a deadline is kept in data/deadlines/gwNN/captures/<YYYY-MM-DDTHHMMZ>/.
CAPTURES = "captures"
COPY_FILES = ("bootstrap.json.gz", "fixtures.json.gz")  # with meta.json: one deadline copy, one capture
NOT_CHECKED = {"result": "not checked",
               "reason": "the first copy of the gameweek: a copy from older data is better than none"}

# Step 1.6: FPL's order of set-piece takers at his club (1 = first choice, empty = none).
SET_PIECE_FIELDS = ["penalties_order", "corners_and_indirect_freekicks_order", "direct_freekicks_order"]

# Step 1.9: FPL's price forecast (new in 2026/27, in bootstrap-static), saved every hour. FPL gives three projections
# per player, one per coming night (offset 0 = tonight, 1 and 2 = the next two nights). Each has projected_percent
# (100 or more: a rise is expected; -100 or less: a fall) and likelihood (values seen: -5 to +5).
PRICES = "prices"
PRICE_OFFSETS = (0, 1, 2)
PRICE_FIELDS = [
    "player_id", "code", "now_cost", "price_change_percent", "price_change_hourly_rate",
    "price_change_locked_until", "price_change_calibrating",
    *(f"{name}_{k}" for k in PRICE_OFFSETS for name in ("projected_percent", "likelihood")),
    "transfers_in_event", "transfers_out_event", "selected_by_percent", "fetched_at",
]
PRICE_FIELDS_FROM_FPL = {  # file column -> FPL field, where the names differ or the field is not per projection
    "player_id": "id", "code": "code", "now_cost": "now_cost", "price_change_percent": "price_change_percent",
    "price_change_hourly_rate": "price_change_hourly_rate", "price_change_locked_until": "price_change_locked_until",
    "price_change_calibrating": "price_change_calibrating", "transfers_in_event": "transfers_in_event",
    "transfers_out_event": "transfers_out_event", "selected_by_percent": "selected_by_percent",
}

DAILY_FIELDS = [
    "id", "web_name", "team", "element_type", "now_cost", "status",
    "chance_of_playing_this_round", "chance_of_playing_next_round",
    "news", "news_added", "selected_by_percent", "form", "ep_this", "ep_next",
    "transfers_in_event", "transfers_out_event", "minutes", "total_points",
    "expected_goals", "expected_assists", "expected_goals_conceded",
    "code",  # step 2.1: FPL's stable player code, the same in every season. Last, so older columns keep their place.
    *SET_PIECE_FIELDS,  # step 1.6: after the code, for the same reason
]


def fetch_json(path: str, retries: int = 3) -> dict | list:
    """Get one FPL API endpoint. Retry on network errors and 5xx answers."""
    url = f"{BASE_URL}/{path.strip('/')}/"
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=30)
            if resp.status_code >= 500:
                raise requests.HTTPError(f"{resp.status_code} from {url}")
            resp.raise_for_status()
            return resp.json()
        except (requests.RequestException, ValueError) as err:
            if attempt == retries:
                raise RuntimeError(f"Failed to fetch {url}: {err}") from err
            time.sleep(5 * attempt)
    raise AssertionError("unreachable")


def _open_gz(path: Path, saved_at: datetime | None, newline: str | None = None) -> io.TextIOWrapper:
    """Open a gzip file for text. The gzip header stores the save time (step 2 reads it).
    With saved_at, the header holds exactly that time. Without it, gzip uses the current time."""
    path.parent.mkdir(parents=True, exist_ok=True)
    mtime = int(saved_at.timestamp()) if saved_at is not None else None
    raw = gzip.GzipFile(filename=str(path), mode="wb", mtime=mtime)
    return io.TextIOWrapper(raw, encoding="utf-8", newline=newline)


def write_json_gz(path: Path, payload: object, saved_at: datetime | None = None) -> None:
    with _open_gz(path, saved_at) as fh:
        json.dump(payload, fh, separators=(",", ":"))


def write_text_gz(path: Path, text: str, saved_at: datetime | None = None) -> None:
    with _open_gz(path, saved_at, newline="") as fh:
        fh.write(text)


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def next_event(events: list[dict]) -> dict | None:
    return next((e for e in events if e.get("is_next")), None)


def should_snapshot(event: dict | None, now: datetime, have_copy: bool = False) -> bool:
    """True only before the deadline, never after it.
    - No copy yet: True when the deadline is SAFETY_WINDOW_HOURS or less away (a safety copy).
    - A copy exists: True only when the deadline is REFRESH_WINDOW_HOURS or less away (a fresher copy).
    This limits the copies to 1 + at most about 12 per deadline (four tries an hour), so the repo stays small.
    Step 1.7 keeps each one as a capture: about 0.2 MB each, about 2.5 MB a gameweek at most."""
    if not event or not event.get("deadline_time"):
        return False
    deadline = parse_time(event["deadline_time"])
    if not now < deadline:
        return False
    window = REFRESH_WINDOW_HOURS if have_copy else SAFETY_WINDOW_HOURS
    return deadline <= now + timedelta(hours=window)


def gameweeks_to_save(events: list[dict], data_dir: Path) -> list[int]:
    """Finished and checked gameweeks that have no results file yet."""
    out = []
    for e in events:
        if e.get("finished") and e.get("data_checked"):
            if not (data_dir / "gameweeks" / f"gw{e['id']:02d}.json.gz").exists():
                out.append(e["id"])
    return out


def read_json_gz(path: Path):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def new_capture_dir(gw_dir: Path, now: datetime) -> Path:
    """Step 1.7: a new, empty capture folder, never an existing one. The name is the save time to the minute.
    Two captures in the same minute: the second gets the seconds. The same second again: -2, -3 and so on."""
    folder = gw_dir / CAPTURES
    folder.mkdir(parents=True, exist_ok=True)
    minute, second = now.strftime("%Y-%m-%dT%H%MZ"), now.strftime("%Y-%m-%dT%H%M%SZ")
    for name in [minute, second, *(f"{second}-{n}" for n in range(2, 100))]:
        try:
            (folder / name).mkdir()  # fails if the folder exists: an old capture is never touched
        except FileExistsError:
            continue
        return folder / name
    raise RuntimeError(f"No free capture folder name for {second} in {folder}.")


def capture_check(bootstrap: dict, gw_dir: Path) -> dict:
    """Step 1.7: step 5b's sanity rule (src.fpl.sanity) on a capture, against the deadline copy it would replace.
    Players fell by 5% at most (the refresh limit), all 20 clubs have players, and no field the model reads is
    empty in every row. No age part: the capture is the newest data. Returns the check for the capture's meta.json."""
    elements = [e for e in bootstrap.get("elements") or [] if isinstance(e, dict)]
    before, against = None, "the deadline copy (it cannot be read: no player count to compare)"
    try:
        before = len(read_json_gz(gw_dir / "bootstrap.json.gz").get("elements") or [])
        meta = json.loads((gw_dir / "meta.json").read_text(encoding="utf-8"))
        source = f"capture {meta['capture']}" if meta.get("capture") else "a copy from before step 1.7"
        against = f"the deadline copy ({source}, saved {meta.get('saved_at')}, {before:,} players)"
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    empty = sanity.empty_fields(elements, some_row=sanity.MODEL_FIELDS)
    found, notes = sanity.problems(len(elements), (e.get("team") for e in elements), before,
                                   sanity.REFRESH_MAX_DROP, empty, what="the deadline copy")
    return {"result": "fail" if found else "pass", "problems": found, "notes": notes,
            "players": len(elements), "against": against}


def save_capture(gw_dir: Path, event: dict, bootstrap: dict, fixtures: list, now: datetime) -> list[str]:
    """Step 1.7: write a capture, then let it replace the deadline copy if it may. Returns the report lines.
    Order: the capture's two data files, its meta.json (the capture is complete), then the deadline copy's files
    (copied byte for byte from the capture) and its meta.json last, as before step 1.7."""
    gw = event["id"]
    first = not (gw_dir / "meta.json").exists()
    check = dict(NOT_CHECKED) if first else capture_check(bootstrap, gw_dir)
    replaces = check["result"] != "fail"
    base = {
        "gameweek": gw,
        "deadline_time": event["deadline_time"],
        "saved_at": now.isoformat(timespec="seconds"),
        "code_version": code_version(),  # step 3e: the commit of the job's checkout
    }
    cap = new_capture_dir(gw_dir, now)
    write_json_gz(cap / "bootstrap.json.gz", bootstrap, now)
    write_json_gz(cap / "fixtures.json.gz", fixtures, now)
    (cap / "meta.json").write_text(json.dumps({**base, "check": check, "deadline_copy": replaces}, indent=2) + "\n")
    how = {"not checked": "first copy, not checked", "pass": "data check passed",
           "fail": "data check failed: kept in captures/ only"}[check["result"]]
    out = [f"deadline capture GW{gw} {cap.name} ({how})"]
    out += [f"INFO: GW{gw}: capture {cap.name}: {note}." for note in check.get("notes", [])]
    if not replaces:
        out.append(f"PROBLEM: GW{gw}: capture {cap.name} fails the data check: {'; '.join(check['problems'])}. "
                   f"Kept: {check['against']}.")
        return out
    for name in COPY_FILES:
        shutil.copyfile(cap / name, gw_dir / name)
    (gw_dir / "meta.json").write_text(json.dumps({**base, "capture": cap.name}, indent=2) + "\n")
    out.append(f"deadline snapshot GW{gw}")
    return out


def daily_rows(bootstrap: dict) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=DAILY_FIELDS, extrasaction="ignore")
    writer.writeheader()
    for el in bootstrap.get("elements", []):
        writer.writerow({k: el.get(k) for k in DAILY_FIELDS})
    return buf.getvalue()


def season_info(bootstrap: dict) -> dict:
    """The small, slow-changing part of bootstrap: clubs, gameweeks, positions, settings."""
    return {k: bootstrap.get(k) for k in ("teams", "events", "element_types", "game_settings")}


def price_path(data_dir: Path, now: datetime) -> Path:
    """Step 1.9: the price forecast file of the UTC hour of now: data/prices/YYYY-MM-DD/HH.csv.gz."""
    utc = now.astimezone(timezone.utc)
    return data_dir / PRICES / utc.strftime("%Y-%m-%d") / f"{utc:%H}.csv.gz"


def price_rows(elements: list[dict], now: datetime) -> str:
    """Step 1.9: one CSV row per player with FPL's price forecast. A field that FPL drops is empty.
    The three projections are matched by their offset (0, 1, 2), not by their place in FPL's list."""
    fetched = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=PRICE_FIELDS)
    writer.writeheader()
    for el in elements:
        row = {col: el.get(field) for col, field in PRICE_FIELDS_FROM_FPL.items()}
        found = el.get("price_change_projections")
        by_offset = {p.get("offset"): p for p in found if isinstance(p, dict)} if isinstance(found, list) else {}
        for k in PRICE_OFFSETS:
            row[f"projected_percent_{k}"] = by_offset.get(k, {}).get("projected_percent")
            row[f"likelihood_{k}"] = by_offset.get(k, {}).get("likelihood")
        row["fetched_at"] = fetched
        writer.writerow(row)
    return buf.getvalue()


def save_prices(bootstrap: dict, now: datetime, data_dir: Path) -> list[str]:
    """Step 1.9: the first run in a UTC hour writes the hour's price file. A later run in the same hour writes nothing.
    An answer with no players writes nothing, so a later run in the same hour can still write the file."""
    path = price_path(data_dir, now)
    if path.exists():
        return []
    elements = [e for e in bootstrap.get("elements") or [] if isinstance(e, dict)]
    hour = f"{path.parent.name} {path.name[:2]}:00 UTC"
    if not elements:
        return [f"INFO: price forecast {hour}: FPL's answer has no players. No file; the next run in this hour tries "
                "again."]
    write_text_gz(path, price_rows(elements, now), now)
    return [f"price forecast {hour} ({len(elements):,} {'player' if len(elements) == 1 else 'players'})"]


def daily_paths(data_dir: Path, day: str) -> dict[str, Path]:
    folder = data_dir / "daily"
    return {
        "players": folder / f"{day}.csv.gz",
        "fixtures": folder / f"{day}-fixtures.json.gz",
        "season": folder / f"{day}-season.json.gz",
    }


def run(now: datetime | None = None, data_dir: Path = DATA_DIR) -> list[str]:
    now = now or datetime.now(timezone.utc)
    saved: list[str] = []

    bootstrap = fetch_json("bootstrap-static")
    events = bootstrap.get("events", [])

    # 1. Deadline snapshot (frozen after the deadline)
    nxt = next_event(events)
    gw_dir = data_dir / "deadlines" / f"gw{nxt['id']:02d}" if nxt else None
    if nxt and should_snapshot(nxt, now, have_copy=(gw_dir / "meta.json").exists()):
        saved += save_capture(gw_dir, nxt, bootstrap, fetch_json("fixtures"), now)

    # 2. Price forecast (step 1.9): the first run in each UTC hour. After the deadline copy, which stays first.
    #    A run that fails later (a results request) pushes nothing: a later run in the same hour writes the file.
    saved += save_prices(bootstrap, now, data_dir)

    # 3. Results for finished gameweeks (backfills the season on the first run)
    for gw in gameweeks_to_save(events, data_dir):
        live = fetch_json(f"event/{gw}/live")
        write_json_gz(data_dir / "gameweeks" / f"gw{gw:02d}.json.gz", live, now)
        saved.append(f"results GW{gw}")
        time.sleep(1)

    # 4. Daily files: written by the first run after DAILY_HOUR_UTC (after the overnight
    #    price changes). Each file is written once and never overwritten.
    day = now.strftime("%Y-%m-%d")
    paths = daily_paths(data_dir, day)
    if now.hour >= DAILY_HOUR_UTC:
        if not paths["players"].exists():
            write_text_gz(paths["players"], daily_rows(bootstrap), now)
            saved.append(f"daily players {day}")
        if not paths["fixtures"].exists():
            write_json_gz(paths["fixtures"], fetch_json("fixtures"), now)
            saved.append(f"daily fixtures {day}")
        if not paths["season"].exists():
            write_json_gz(paths["season"], season_info(bootstrap), now)
            saved.append(f"daily season info {day}")

    return saved


def parse_now(text: str) -> datetime:
    """A UTC time from the command line, for example 2026-12-01T17:00Z. A time with no zone is UTC."""
    when = parse_time(text)
    return when.replace(tzinfo=timezone.utc) if when.tzinfo is None else when.astimezone(timezone.utc)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m src.fpl.collect", description="Collect FPL data into data/.")
    # Step 3e: the merge check's dry run. Use both on a copy of data/: the clock inside a deadline window.
    parser.add_argument("--now", type=parse_now, help="act as if it is this UTC time (dry runs only)")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR, help="the data folder (default: data/)")
    args = parser.parse_args(argv)
    if args.now is not None:
        print(f"Dry run: the clock is set to {args.now.isoformat(timespec='seconds')}, the data folder is "
              f"{args.data_dir}.")
    try:
        saved = run(args.now, args.data_dir)
    except RuntimeError as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1
    for item in saved:
        print(item if item.startswith(("PROBLEM", "INFO")) else f"saved: {item}")
    # Step 1.7: a capture that fails the data check prints PROBLEM, but the exit code stays 0. The workflow must still
    # push the capture and the run's other files. The step 1 check, at the end of the run, turns the run red.
    return 0


if __name__ == "__main__":
    sys.exit(main())
