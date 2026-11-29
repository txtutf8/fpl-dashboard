"""Step 2b job: save four past FPL seasons from the vaastav/Fantasy-Premier-League repository, once.

Run: python -m src.fpl.past.fetch                      (the newest commit of the source)
     python -m src.fpl.past.fetch --commit <40 characters>

What it saves, in data/past/<season>/:
- The four seasons (SEASONS): merged_gw.csv, fixtures.csv, teams.csv and players_raw.csv, gzip-compressed.
- The seasons next to them (CLUB_LIST_SEASONS): teams.csv only. The tables use these club lists
  to mark promoted and relegated clubs, and to give each club its newest name.
- meta.json: the source commit, the save time and a fingerprint (SHA-256) of each file.
  The check uses the fingerprints to prove that no file changed after the job saved it.

Rules:
- A season is saved once. If its meta.json lists all its files, the job does not touch it again.
- The job downloads all files of a season first. It writes them only if every download worked.
  meta.json is written last, so a stopped run leaves no half-saved season.
- All files come from one fixed commit, so a second run gives the same bytes.

This module uses only Python's own modules and requests, like the step 1 collector.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

SOURCE = "vaastav/Fantasy-Premier-League"
GIT_URL = f"https://github.com/{SOURCE}"
RAW_URL = "https://raw.githubusercontent.com/" + SOURCE + "/{commit}/data/{season}/{path}"
DATA_DIR = Path(__file__).resolve().parents[3] / "data"
SEASONS = ("2022-23", "2023-24", "2024-25", "2025-26")
CLUB_LIST_SEASONS = ("2021-22", "2026-27")  # club lists only: promoted clubs in 2022-23, relegated in 2025-26
SEASON_FILES = {  # saved name -> path in the source season folder
    "merged_gw.csv.gz": "gws/merged_gw.csv",
    "fixtures.csv.gz": "fixtures.csv",
    "teams.csv.gz": "teams.csv",
    "players_raw.csv.gz": "players_raw.csv",
}
CLUB_LIST_FILES = {"teams.csv.gz": "teams.csv"}
HEADERS = {"User-Agent": "fpl-dashboard past-seasons job (personal project)"}
COMMIT_PATTERN = re.compile(r"^[0-9a-f]{40}$")


def files_for(season: str, seasons=SEASONS) -> dict[str, str]:
    """A full season has four files. A club-list season has only teams.csv."""
    return SEASON_FILES if season in seasons else CLUB_LIST_FILES


def is_saved(folder: Path, files: dict[str, str]) -> bool:
    """True if meta.json lists every file and every file exists."""
    meta_path = folder / "meta.json"
    if not meta_path.exists():
        return False
    listed = json.loads(meta_path.read_text()).get("files", {})
    return all(name in listed and (folder / name).exists() for name in files)


def newest_commit(run=subprocess.run) -> str:
    """The newest commit of the source's master branch (from git, no GitHub API key needed)."""
    out = run(["git", "ls-remote", GIT_URL, "refs/heads/master"], capture_output=True, text=True,
              timeout=60, check=True).stdout.split()
    if not out or not COMMIT_PATTERN.match(out[0]):
        raise RuntimeError(f"Could not read the newest commit of {GIT_URL}.")
    return out[0]


def download(url: str, get=requests.get, retries: int = 3) -> bytes:
    """Get one file. Retry on network errors and 5xx answers. A 404 fails at once."""
    for attempt in range(1, retries + 1):
        try:
            resp = get(url, headers=HEADERS, timeout=60)
            if resp.status_code >= 500:
                raise requests.HTTPError(f"{resp.status_code} from {url}")
            if resp.status_code == 404:
                raise FileNotFoundError(f"404: {url} does not exist.")
            resp.raise_for_status()
            return resp.content
        except requests.RequestException as err:
            if attempt == retries:
                raise RuntimeError(f"Failed to download {url}: {err}") from err
            time.sleep(5 * attempt)
    raise AssertionError("unreachable")


def _looks_like_csv(content: bytes) -> bool:
    first_line = content.split(b"\n", 1)[0]
    return len(content) > 0 and b"," in first_line and b"<html" not in first_line.lower()


def _write_gz(path: Path, content: bytes, saved_at: datetime) -> None:
    """Write gzip-compressed bytes. The gzip header holds the save time. Write to a temp file, then rename."""
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as fh, gzip.GzipFile(filename=path.name[:-3], mode="wb", fileobj=fh,
                                              mtime=int(saved_at.timestamp())) as gz:
        gz.write(content)
    os.replace(tmp, path)


def save_season(season: str, commit: str, past_dir: Path, get=requests.get,
                saved_at: datetime | None = None, full: bool = True) -> bool:
    """Save one season's files (full=False: the club list only). Returns False if it was already saved."""
    folder, files = past_dir / season, (SEASON_FILES if full else CLUB_LIST_FILES)
    if is_saved(folder, files):
        return False
    saved_at = saved_at or datetime.now(timezone.utc)
    contents = {}
    for name, path in files.items():
        url = RAW_URL.format(commit=commit, season=season, path=path)
        content = download(url, get)
        if not _looks_like_csv(content):
            raise RuntimeError(f"{url} is not a CSV file.")
        contents[name] = (url, content)
    folder.mkdir(parents=True, exist_ok=True)
    for name, (_, content) in contents.items():
        _write_gz(folder / name, content, saved_at)
    meta = {
        "season": season,
        "kind": "season" if full else "club list",
        "source": SOURCE,
        "commit": commit,
        "saved_at": saved_at.isoformat(timespec="seconds"),
        "files": {name: {"url": url, "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}
                  for name, (url, content) in contents.items()},
    }
    (folder / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    return True


def run(past_dir: Path = DATA_DIR / "past", commit: str | None = None, get=requests.get,
        seasons=SEASONS, club_lists=CLUB_LIST_SEASONS, newest=newest_commit,
        saved_at: datetime | None = None) -> list[str]:
    """Save every season that is not saved yet. Returns the list of what it saved."""
    todo = [s for s in (*club_lists, *seasons) if not is_saved(past_dir / s, files_for(s, seasons))]
    if not todo:
        return []
    commit = commit or newest()
    if not COMMIT_PATTERN.match(commit):
        raise ValueError(f"The commit must be 40 characters 0-9 and a-f, not {commit!r}.")
    saved_at = saved_at or datetime.now(timezone.utc)
    saved = []
    for season in todo:
        full = season in seasons
        if save_season(season, commit, past_dir, get, saved_at, full):
            kind = "season" if full else "club list"
            saved.append(f"{season} ({kind}, commit {commit[:7]})")
    return saved


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Save past FPL seasons to data/past/ (step 2b).")
    parser.add_argument("--commit", default="", help="Source commit, 40 characters. Empty: the newest commit.")
    args = parser.parse_args(argv)
    saved = run(commit=args.commit.strip().lower() or None)
    if not saved:
        print("All past seasons are saved already. Nothing new.")
    for line in saved:
        print(f"Saved {line}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
