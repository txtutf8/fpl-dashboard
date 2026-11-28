"""Collect FPL API data and save it to data/.

Run: python -m src.fpl.collect

Each run does three jobs:
1. Deadline snapshot: if the next deadline is less than SNAPSHOT_WINDOW_HOURS away,
   save the full player and fixture data for that gameweek. Runs only BEFORE the
   deadline, so a snapshot is frozen once the deadline passes.
2. Gameweek results: for every finished gameweek without a saved file, save the
   per-player match stats (minutes, points, xG, xA, defensive stats).
3. Daily status: once a day, save prices, injury flags and news for every player.
"""

from __future__ import annotations

import csv
import gzip
import io
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

BASE_URL = "https://fantasy.premierleague.com/api"
DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SNAPSHOT_WINDOW_HOURS = 3
DAILY_HOUR_UTC = 3
HEADERS = {"User-Agent": "fpl-dashboard data collector (personal project)"}

DAILY_FIELDS = [
    "id", "web_name", "team", "element_type", "now_cost", "status",
    "chance_of_playing_this_round", "chance_of_playing_next_round",
    "news", "news_added", "selected_by_percent", "form", "ep_this", "ep_next",
    "transfers_in_event", "transfers_out_event", "minutes", "total_points",
    "expected_goals", "expected_assists", "expected_goals_conceded",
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


def write_json_gz(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        json.dump(payload, fh, separators=(",", ":"))


def write_text_gz(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", newline="") as fh:
        fh.write(text)


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def next_event(events: list[dict]) -> dict | None:
    return next((e for e in events if e.get("is_next")), None)


def should_snapshot(event: dict | None, now: datetime, window_hours: float = SNAPSHOT_WINDOW_HOURS) -> bool:
    """True only in the window before the deadline. Never after it."""
    if not event or not event.get("deadline_time"):
        return False
    deadline = parse_time(event["deadline_time"])
    return now < deadline <= now + timedelta(hours=window_hours)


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


def run(now: datetime | None = None, data_dir: Path = DATA_DIR) -> list[str]:
    now = now or datetime.now(timezone.utc)
    saved: list[str] = []

    bootstrap = fetch_json("bootstrap-static")
    events = bootstrap.get("events", [])

    # 1. Deadline snapshot (frozen after the deadline)
    nxt = next_event(events)
    if should_snapshot(nxt, now):
        gw_dir = data_dir / "deadlines" / f"gw{nxt['id']:02d}"
        fixtures = fetch_json("fixtures")
        write_json_gz(gw_dir / "bootstrap.json.gz", bootstrap)
        write_json_gz(gw_dir / "fixtures.json.gz", fixtures)
        (gw_dir / "meta.json").write_text(json.dumps({
            "gameweek": nxt["id"],
            "deadline_time": nxt["deadline_time"],
            "saved_at": now.isoformat(timespec="seconds"),
        }, indent=2) + "\n")
        saved.append(f"deadline snapshot GW{nxt['id']}")

    # 2. Results for finished gameweeks (backfills the season on the first run)
    for gw in gameweeks_to_save(events, data_dir):
        live = fetch_json(f"event/{gw}/live")
        write_json_gz(data_dir / "gameweeks" / f"gw{gw:02d}.json.gz", live)
        saved.append(f"results GW{gw}")
        time.sleep(1)

    # 3. Daily status: one file per day, written by the first run after DAILY_HOUR_UTC
    #    (after the overnight price changes). Never overwritten.
    day = now.strftime("%Y-%m-%d")
    daily_path = data_dir / "daily" / f"{day}.csv.gz"
    if now.hour >= DAILY_HOUR_UTC and not daily_path.exists():
        write_text_gz(daily_path, daily_rows(bootstrap))
        saved.append(f"daily status {day}")

    return saved


def main() -> int:
    try:
        saved = run()
    except RuntimeError as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1
    for item in saved:
        print(f"saved: {item}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
