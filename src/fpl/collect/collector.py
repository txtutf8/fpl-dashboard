"""Collect FPL API data and save it to data/.

Run: python -m src.fpl.collect
Dry run (step 3e, the merge check): python -m src.fpl.collect --now 2026-12-01T17:00Z --data-dir <a copy of data/>.
--now sets the clock that decides what to save and the save times. The data still comes from FPL now.

Each run does three jobs:
1. Deadline snapshot: a safety copy as soon as the deadline is less than SAFETY_WINDOW_HOURS away,
   then a fresh copy on every run in the last REFRESH_WINDOW_HOURS. The last run before the deadline wins.
   (GitHub often skips timed runs. The long window makes sure that at least one copy exists.)
   A copy holds the full player and fixture data for that gameweek. It is written only BEFORE
   the deadline, so a snapshot is frozen once the deadline passes. Its meta.json holds the save time and (step 3e)
   code_version, the commit of the job's checkout.
2. Gameweek results: for every finished gameweek without a saved file, save the
   per-player match stats (minutes, points, xG, xA, defensive stats).
3. Daily files: once a day, save three files:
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
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from src.fpl.version import code_version

BASE_URL = "https://fantasy.premierleague.com/api"
DATA_DIR = Path(__file__).resolve().parents[3] / "data"
SAFETY_WINDOW_HOURS = 24  # save a first copy as soon as the deadline is this close
REFRESH_WINDOW_HOURS = 3  # replace the copy on every run this close to the deadline
DAILY_HOUR_UTC = 3
HEADERS = {"User-Agent": "fpl-dashboard data collector (personal project)"}

# Step 1.6: FPL's order of set-piece takers at his club (1 = first choice, empty = none).
SET_PIECE_FIELDS = ["penalties_order", "corners_and_indirect_freekicks_order", "direct_freekicks_order"]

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
    This limits the copies to about 1 + 3 per deadline, so the repo stays small."""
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
        fixtures = fetch_json("fixtures")
        write_json_gz(gw_dir / "bootstrap.json.gz", bootstrap, now)
        write_json_gz(gw_dir / "fixtures.json.gz", fixtures, now)
        (gw_dir / "meta.json").write_text(json.dumps({
            "gameweek": nxt["id"],
            "deadline_time": nxt["deadline_time"],
            "saved_at": now.isoformat(timespec="seconds"),
            "code_version": code_version(),  # step 3e: the commit of the job's checkout
        }, indent=2) + "\n")
        saved.append(f"deadline snapshot GW{nxt['id']}")

    # 2. Results for finished gameweeks (backfills the season on the first run)
    for gw in gameweeks_to_save(events, data_dir):
        live = fetch_json(f"event/{gw}/live")
        write_json_gz(data_dir / "gameweeks" / f"gw{gw:02d}.json.gz", live, now)
        saved.append(f"results GW{gw}")
        time.sleep(1)

    # 3. Daily files: written by the first run after DAILY_HOUR_UTC (after the overnight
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
        print(f"saved: {item}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
