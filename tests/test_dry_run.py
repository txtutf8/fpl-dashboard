"""Step 5c: the dry run in the tests (docs/steps/step-5c-dry-run-tests.md).

Every test run, so every pull request, runs the two hourly jobs on a copy of the real data/, with the clock inside the
window of the next deadline. A green run means the change does not break the save, also just before a deadline.

1. Copy the folders of data/ that the jobs read (JOB_FOLDERS) to a temporary folder. The real data/ is never touched.
2. The target: the next deadline in the copy (step 2's gameweeks table). With none left: the last one, and INFO.
   The copy then leaves out the real price files from the hour of the first clock (deadline - 2 h) on: the dry run's
   collector writes those hours itself (fixed 5 Dec 2026: inside the last 2 hours before a deadline, the real file
   of that hour already existed, so the collector wrote none and the dry run failed).
3. Collector at deadline - 2 h. FPL's answers are replayed from the newest deadline copy in the folder, with FPL's
   gameweek flags for the clock (is_previous, is_current, is_next). No other network call: a guard blocks sockets.
   It must write a deadline copy for that gameweek, with code_version. Step 1.7: it must also write one new capture
   folder (captures/<time>/), and the deadline copy must be that capture, byte for byte. Step 1.9: it must also write
   the hour's price file, with one row per player in FPL's list. Every collector run below checks the same.
4. Save job at deadline - 2 h, after the target's files are removed: a first save. Each active variant's file must
   pass step 3d's contract: columns, values, ranges and labels, every player in FPL's list, and one row per match of
   the player's club. Step 6a.1: the same run must save each team's decision (data/model_team/<team>/gwNN.json): a
   valid £100m squad (2/5/5/3, 3 per club at most), a valid 11 and the job's code version and model clock.
   Step 11a: `runs` next to each saved share (10 numbers, better_in of them above 0); FPL's numbers team: none.
5. Collector, then save job, at deadline - 1 h: a refresh. The collector's capture must pass step 1.7's data check
   and become the deadline copy. The save job's refresh must pass step 5b's sanity rule and write the file.
   Step 6a.1: each team's decision is refreshed too.
6. The guard: both jobs at deadline + 1 min. The target's frozen files must not change, and no capture is added.
   Step 6a.1: the model team's files for the target are frozen too. Step 6a.2: every team's, challengers' included.
   The collector still writes the hour's price file: prices are not frozen at a deadline.
In each part the model's clock is the job's clock: the save job fixes it itself (step 3e.1), and each saved meta must
record it (model_clock). No test patch sets it, so the dry run tests the job's own way.

Step 6a.2: each active challenger's team (data/model_team/model-<variant>/) is checked like the model team in parts 4
and 5, with its variant's name in the file and its start_from. The real config has no challenger today. To measure the
save time with hand-made challengers (copies of main with one changed setting, starting at the target):
    DRY_RUN_CHALLENGERS=1 python -m pytest -q -s tests/test_dry_run.py -k challengers   (1 to 3)

Run it alone, with its report:  python -m pytest -q -s tests/test_dry_run.py
"""

from __future__ import annotations

import copy as copying
import gzip
import hashlib
import json
import os
import shutil
import socket
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import pytest
import requests

from src.fpl import load, version
from src.fpl.collect import collector
from src.fpl.model.points import engine, save, variants
from src.fpl.optimizer import team as model_team

REAL_DATA = load.DATA_DIR
# The folders of data/ that the hourly jobs read. Only these are copied (step 5c: keep the copy fast).
JOB_FOLDERS = {
    "daily": "players, fixtures and season files: the collector writes them, the model reads them",
    "deadlines": "deadline copies: the collector writes them, the model reads them, the dry run replays the newest",
    "gameweeks": "results: the collector writes them, the model reads them",
    "past": "past seasons: the model reads them (season-start ratings, rates)",
    "projections": "saved projections: the save job writes them and reads the target's file",
    "prices": "FPL's hourly price forecast (step 1.9): the collector writes one file per UTC hour, and reads the folder "
              "to write each hour once",
    "model_team": "the model team's decisions (step 6a.1): the save job writes them and reads the newest one, the state",
}
# Folders of data/ that the hourly jobs do not read. A new folder must go in one of the two lists (a test checks it).
NOT_COPIED = {
    "rebuilt": "the rebuild job writes it by hand; the Track record reads it; the hourly jobs never do",
}
FIRST = timedelta(hours=-2)  # the first save (a safety copy)
REFRESH = timedelta(hours=-1)  # the refresh, inside the last 3 hours
AFTER = timedelta(minutes=1)  # the guard: after the deadline nothing may change
TIME_LIMIT = 120  # seconds, in CI (step 5c)


class DryRunFailed(AssertionError):
    """The dry run found a break. The message says where, at what clock, and why."""


class NetworkBlocked(RuntimeError):
    """A network call during the dry run. Not an OSError on purpose: no library treats it as a short outage and
    retries."""


# ---------- the clock ----------

def at_text(when: datetime) -> str:
    return f"{when:%a %d %b %Y %H:%M} UTC"


def offset_text(delta: timedelta) -> str:
    minutes = int(delta.total_seconds() // 60)
    sign = "-" if minutes < 0 else "+"
    hours, rest = divmod(abs(minutes), 60)
    return f"deadline {sign} {hours} h" if not rest else f"deadline {sign} {abs(minutes)} min"


def pick_target(gameweeks: pd.DataFrame, today: datetime) -> tuple[int, datetime, list[str]]:
    """The next deadline after today in step 2's gameweeks table. With none left: the last one, with an INFO line."""
    known = gameweeks.dropna(subset=["deadline_time"]).sort_values("deadline_time")
    if known.empty:
        raise DryRunFailed("Dry run: step 2's gameweeks table has no deadline. Nothing to test.")
    later = known[known["deadline_time"] > pd.Timestamp(today)]
    row = later.iloc[0] if len(later) else known.iloc[-1]
    gameweek, deadline = int(row["gameweek"]), row["deadline_time"].to_pydatetime()
    lines = [] if len(later) else [f"INFO: no deadline is left this season. The dry run uses the last one, "
                                   f"GW{gameweek} ({at_text(deadline)})."]
    return gameweek, deadline, lines


# ---------- FPL's answers, replayed ----------

def flags_at(events: list[dict], now: datetime) -> list[dict]:
    """FPL's gameweek flags at a time: current = the newest passed deadline, previous = the one before it,
    next = the first deadline after now. The rest of each event stays as saved."""
    timed = sorted((collector.parse_time(e["deadline_time"]), e["id"]) for e in events if e.get("deadline_time"))
    passed = [gw for when, gw in timed if when <= now]
    upcoming = [gw for when, gw in timed if when > now]
    current = passed[-1] if passed else None
    previous = passed[-2] if len(passed) > 1 else None
    nxt = upcoming[0] if upcoming else None
    return [{**e, "is_previous": e["id"] == previous, "is_current": e["id"] == current, "is_next": e["id"] == nxt}
            for e in events]


class Reply:
    """The part of a requests response that the collector uses."""

    def __init__(self, body):
        self.status_code = 200
        self._body = body

    def json(self):
        return self._body

    def raise_for_status(self):
        return None


class SavedFPL:
    """FPL's answers from the newest deadline copy in a data folder. get() stands in for requests.get.
    Only bootstrap-static and fixtures have a saved answer. Any other request stops the dry run with a clear message."""

    def __init__(self, data_dir: Path):
        found = []
        for meta_path in sorted((Path(data_dir) / "deadlines").glob("gw*/meta.json")):
            folder = meta_path.parent
            if (folder / "bootstrap.json.gz").exists() and (folder / "fixtures.json.gz").exists():
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                found.append((collector.parse_time(meta["saved_at"]), folder))
        if not found:
            raise DryRunFailed(f"Dry run: no complete deadline copy in {Path(data_dir) / 'deadlines'}. "
                               "There is no saved FPL answer to replay.")
        self.saved_at, self.source = max(found)
        self.bootstrap = _read_gz(self.source / "bootstrap.json.gz")
        self.fixtures = _read_gz(self.source / "fixtures.json.gz")
        self.now: datetime | None = None
        self.asked: list[str] = []

    def answer(self, path: str):
        if path == "bootstrap-static":
            body = copying.deepcopy(self.bootstrap)
            body["events"] = flags_at(body.get("events") or [], self.now)
            return body
        if path == "fixtures":
            return copying.deepcopy(self.fixtures)
        raise DryRunFailed(f"The collector asked FPL for '{path}'. The dry run has a saved answer only for "
                           "bootstrap-static and fixtures (the newest deadline copy). "
                           "A results request means a finished gameweek has no file in data/gameweeks.")

    def get(self, url, *args, **kwargs):
        base = collector.BASE_URL.rstrip("/") + "/"
        if not str(url).startswith(base):
            raise DryRunFailed(f"The collector asked for {url}, which is not FPL's API ({collector.BASE_URL}).")
        path = str(url)[len(base):].strip("/")
        self.asked.append(path)
        return Reply(self.answer(path))


def _read_gz(path: Path):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


# ---------- no network ----------

@dataclass
class NetworkGuard:
    attempts: list[str] = field(default_factory=list)

    def install(self, mp: pytest.MonkeyPatch) -> "NetworkGuard":
        """Block every way out: name lookups and socket connections."""
        def blocked(what):
            def refuse(*args, **kwargs):
                target = next((a for a in args if isinstance(a, (str, tuple))), "?")
                self.attempts.append(f"{what} {target!r}")
                raise NetworkBlocked(f"The dry run must not use the network: {what} {target!r} was blocked.")
            return refuse

        mp.setattr(socket, "getaddrinfo", blocked("name lookup"))
        mp.setattr(socket, "create_connection", blocked("connection to"))
        mp.setattr(socket.socket, "connect", blocked("connection to"))
        mp.setattr(socket.socket, "connect_ex", blocked("connection to"))
        return self


# ---------- the copy ----------

def copy_data(source: Path, dest: Path) -> tuple[Path, int, int]:
    """Copy the job folders of source to dest. Returns (dest, files, bytes).
    Refuses a destination inside the real data/."""
    dest, real = Path(dest).resolve(), REAL_DATA.resolve()
    if dest == real or real in dest.parents:
        raise DryRunFailed(f"Dry run: the copy must not be inside the real data folder ({real}).")
    dest.mkdir(parents=True, exist_ok=True)
    for name in JOB_FOLDERS:
        if (Path(source) / name).is_dir():
            shutil.copytree(Path(source) / name, dest / name)
    files = [p for p in dest.rglob("*") if p.is_file()]
    return dest, len(files), sum(p.stat().st_size for p in files)


def drop_later_prices(data: Path, start: datetime) -> list[str]:
    """Remove the copy's price files of the UTC hour of start and later (data/prices/YYYY-MM-DD/HH.csv.gz).
    The collector writes each hour once (step 1.9), so a real file of a dry-run hour would stop it. Returns the
    removed files, oldest first. Only the copy: refuses the real data/."""
    data = Path(data).resolve()
    if data == REAL_DATA.resolve():
        raise DryRunFailed("Dry run: price files are removed only from the copy, never from the real data folder.")
    first = start.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
    gone = []
    for path in sorted((data / collector.PRICES).glob("*/*.csv.gz")):
        try:
            hour = datetime.strptime(f"{path.parent.name} {path.name[:2]}", "%Y-%m-%d %H").replace(tzinfo=timezone.utc)
        except ValueError:
            continue  # not a price file of the hour pattern: leave it
        if hour >= first:
            path.unlink()
            gone.append(str(path.relative_to(data)))
    return gone


def fingerprint(paths) -> dict[str, str]:
    """SHA-256 of each file."""
    return {str(p): hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in sorted(paths) if Path(p).is_file()}


def stat_print(folder: Path) -> dict[str, tuple[int, int]]:
    """Size and change time of every file under a folder. Any write changes it."""
    return {str(p.relative_to(folder)): (p.stat().st_size, p.stat().st_mtime_ns)
            for p in sorted(Path(folder).rglob("*")) if p.is_file()}


def frozen_files(data_dir: Path, gameweek: int) -> list[Path]:
    """The files of one gameweek that are frozen after its deadline: the deadline copy, its captures (step 1.7),
    each variant's projections and each team's decision (step 6a.1). A new file after the deadline shows as a change
    too."""
    out = list((Path(data_dir) / "deadlines" / f"gw{gameweek:02d}").rglob("*"))
    out += list((Path(data_dir) / "projections").glob(f"*/gw{gameweek:02d}.*"))
    out += [model_team.file_path(t, gameweek, data_dir) for t in model_team.TEAMS]
    out += list((Path(data_dir) / model_team.FOLDER).glob(f"{model_team.CHALLENGER}*/gw{gameweek:02d}.json"))  # 6a.2
    return sorted(set(out))


# ---------- step 6a.1's rules for a saved decision ----------

def team_problems(d: dict, gameweek: int, want: dict) -> list[str]:
    """FPL's rules for one saved decision: 15 players (2 GK, 5 DEF, 5 MID, 3 FWD), 3 per club at most, the buy prices
    and the bank within £100m, the 11 and the bench from the squad (1 GK, 3-5 DEF, 2-5 MID, 1-3 FWD), the captain and
    vice in the 11. want: the meta fields the job must write (saved_at, code_version, model_clock)."""
    out = [f"{k} is {d.get(k)!r}, not {v!r}" for k, v in {"gameweek": gameweek, **want}.items() if d.get(k) != v]
    squad = d.get("squad") or []
    ids = [int(p["player_id"]) for p in squad]
    count = Counter(p["position"] for p in squad)
    if len(set(ids)) != model_team.SQUAD_SIZE or dict(count) != model_team.QUOTA:
        out.append(f"the squad is not 15 players in 2/5/5/3: {dict(count)}")
    clubs = Counter(p["club"] for p in squad)
    if clubs and max(clubs.values()) > 3:
        out.append(f"more than 3 players from one club: {clubs.most_common(1)}")
    spent = sum(round(10 * p["buy_price"]) for p in squad) + round(10 * (d.get("bank") or 0))
    if spent > model_team.BUDGET or (d.get("bank") or 0) < 0:
        out.append(f"the buy prices and the bank make £{spent / 10:.1f}m, over £100m (or a negative bank)")
    starters, bench = [int(p) for p in d.get("starters") or []], [int(p) for p in d.get("bench") or []]
    pos = {int(p["player_id"]): p["position"] for p in squad}
    if sorted(starters + bench) != sorted(ids) or len(starters) != 11:
        out.append("the 11 and the bench are not the squad")
    elif not (Counter(pos[p] for p in starters)["GK"] == 1 and 3 <= Counter(pos[p] for p in starters)["DEF"] <= 5
              and 2 <= Counter(pos[p] for p in starters)["MID"] <= 5
              and 1 <= Counter(pos[p] for p in starters)["FWD"] <= 3):
        out.append("the 11 is not a valid formation")
    if d.get("captain") not in starters or d.get("vice") not in starters or d.get("captain") == d.get("vice"):
        out.append("the captain and the vice are not two players of the 11")
    return out


def plan_problems(d: dict, team: str, gameweek: int) -> list[str]:
    """Step 6b: the model team and FPL's numbers save their plan (this gameweek first, fixed); the no-transfers team
    has none. This week's moves in the plan are the moves made, and the hit is 4 points per move beyond the free ones.
    Step 6b.1: with a Wildcard or Free Hit the hit is 0; the plan's first week names the file's chip; the no-transfers
    team plays none; a Free Hit saves the squad that returns."""
    plan = d.get("plan")
    chip = d.get("chip")
    if team == model_team.HOLD:
        out = [] if plan is None else ["the no-transfers team has a plan"]
        return out + (["the no-transfers team played a chip"] if chip else [])
    if not plan or not plan.get("weeks"):
        return ["no plan saved"]
    first = plan["weeks"][0]
    out = []
    if first["gameweek"] != gameweek or not first["fixed"] or any(w["fixed"] for w in plan["weeks"][1:]):
        out.append("the plan's first week is not this gameweek, fixed")
    if [(m["out"], m["in"]) for m in first["moves"]] != [(m["out"], m["in"]) for m in d.get("transfers") or []]:
        out.append("the plan's first week is not the moves made")
    free, n = d.get("free_transfers"), len(d.get("transfers") or [])
    squad_chip = chip in ("wildcard", "freehit")
    if d.get("hit") != (0 if free is None or squad_chip else 4 * max(0, n - free)):
        out.append(f"the hit is {d.get('hit')}, not 4 per move beyond {free} free" + (f" ({chip}: 0)" if chip else ""))
    if "chip" in d and first.get("chip") != chip:
        out.append(f"the plan's first week has chip {first.get('chip')}, the file {chip}")
    if chip == "freehit" and not (d.get("returns_to") or {}).get("squad"):
        out.append("a Free Hit with no squad to return to")
    return out


def runs_problems(d: dict, team: str) -> tuple[list[str], int]:
    """Step 11a: `runs` next to every saved `share`: 10 numbers, low to high, 2 decimals, `better_in` of them above 0
    (decision 10). No draws (FPL's numbers team, a share of None): no runs. Returns the problems and the count of runs."""
    out, found = [], 0

    def walk(node, path):
        nonlocal found
        if isinstance(node, dict):
            if "share" in node:
                runs = node.get("runs", "missing")
                if node["share"] is None or team == model_team.FPL:
                    if runs is not None:
                        out.append(f"{path}: runs {runs!r} with no draws")
                elif not (isinstance(runs, list) and len(runs) == 10 and runs == sorted(runs)
                          and all(round(r, 2) == r for r in runs)
                          and sum(r > 0 for r in runs) == node.get("better_in")):
                    out.append(f"{path}: runs {runs!r} do not give better in {node.get('better_in')} of 10")
                else:
                    found += 1
            for k, v in node.items():
                walk(v, f"{path}.{k}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{path}[{i}]")

    walk(d, "")
    return out, found


# ---------- step 3d's contract for a saved file ----------

def expected_rows(elements: list[dict], fixtures: list[dict], gameweek: int) -> pd.Series:
    """player_id -> the number of matches of the player's club from the gameweek on: one row per match (a double
    gameweek gives two, a blank none; a match with no gameweek gives none)."""
    matches = Counter()
    for f in fixtures:
        if f.get("event") is not None and int(f["event"]) >= gameweek:
            matches[f["team_h"]] += 1
            matches[f["team_a"]] += 1
    return pd.Series({int(e["id"]): matches[e["team"]] for e in elements}, dtype="int64")


def read_saved(path: Path) -> pd.DataFrame:
    """A saved projections file with the contract's types (as step 3d's check reads it)."""
    table = pd.read_csv(path)
    return table.astype({c: t for c, t in engine.COLUMNS["projections"].items() if c in table})


def contract_problems(table: pd.DataFrame, variant: str, gameweek: int, want_rows: pd.Series) -> list[str]:
    """Step 3d's contract: columns, values, ranges and labels (save.table_problems, ranges required), plus the
    variant, the gameweek, every player in FPL's list and one row per match of the player's club."""
    out = list(save.table_problems(table)) if set(engine.COLUMNS["projections"]) <= set(table.columns) else [
        "the columns differ from the contract"]
    if table.empty:
        return out + ["no rows"]
    if "variant" in table and (table["variant"] != variant).any():
        out.append(f"variant is not {variant}")
    if "made_for_gameweek" in table and (table["made_for_gameweek"] != gameweek).any():
        out.append(f"made_for_gameweek is not {gameweek}")
    got = table.groupby("player_id").size()
    extra = got.index.difference(want_rows.index)
    if len(extra):
        out.append(f"{len(extra)} players are not in FPL's list (for example player {extra[0]})")
    have = got.reindex(want_rows.index, fill_value=0)
    wrong = want_rows.index[have != want_rows]
    if len(wrong):
        p = wrong[0]
        out.append(f"{len(wrong)} players do not have one row per match of their club from GW{gameweek} "
                   f"(for example player {p}: {have[p]} rows, {want_rows[p]} matches)")
    return out


# ---------- the dry run ----------

@dataclass
class Report:
    lines: list[str]
    seconds: float
    asked: list[str]
    blocked: list[str]
    gameweek: int


def dry_run(work: Path, source: Path = REAL_DATA, today: datetime | None = None,
            variants_file: Path | None = None) -> Report:
    """Steps 1 to 6 of the module text. Returns the report. Raises DryRunFailed with a clear message on any break."""
    started = time.monotonic()
    data, n_files, n_bytes = copy_data(source, Path(work) / "data")
    lines = [f"Copy: {', '.join(n for n in JOB_FOLDERS if (data / n).is_dir())} ({n_files} files, "
             f"{n_bytes / 1e6:.1f} MB) to a temporary folder. The real data/ is not touched."]
    gameweek, deadline, notes = pick_target(load.gameweeks(data_dir=data), today or datetime.now(timezone.utc))
    lines += notes + [f"Target: GW{gameweek}, deadline {at_text(deadline)}."]
    gone = drop_later_prices(data, deadline + FIRST)
    if gone:
        lines.append(f"Price files of the dry run's own hours left out of the copy ({len(gone)}, from {gone[0]}): "
                     "the dry run's collector writes them.")
    fpl = SavedFPL(data)
    lines.append(f"FPL's answers: replayed from {fpl.source.name}'s deadline copy (saved {at_text(fpl.saved_at)}), "
                 "with the gameweek flags of each clock. No network.")
    active = [v for v in variants.active(variants_file) if v.start_gameweek <= gameweek]
    teams = [*model_team.TEAMS, *(model_team.challenger_team(v.name) for v in active if v.role == "challenger")]
    if not active:
        lines.append(f"INFO: no active variant saves GW{gameweek}. The save job is tested only for its guard.")
    me = version.code_version()
    # FPL's list and fixtures at every clock of the dry run: the replayed answer (only the flags change).
    want_rows = expected_rows(fpl.bootstrap.get("elements") or [], fpl.fixtures, gameweek)
    guard = NetworkGuard()

    with pytest.MonkeyPatch.context() as mp:
        guard.install(mp)
        mp.setattr(collector.requests, "get", fpl.get)

        def run(part: str, when: datetime, job):
            fpl.now = when
            try:
                out = job()
            except Exception as exc:  # any crash of a job is a break
                raise DryRunFailed(f"Dry run failed in {part} (clock {at_text(when)}, {offset_text(when - deadline)}): "
                                   f"{type(exc).__name__}: {exc}") from exc
            bad = [line for line in out if str(line).startswith("PROBLEM")]
            if bad:
                raise DryRunFailed(f"Dry run failed in {part} (clock {at_text(when)}): {' '.join(bad)}")
            return out

        def fail(part: str, when: datetime, text: str):
            raise DryRunFailed(f"Dry run failed in {part} (clock {at_text(when)}, {offset_text(when - deadline)}): "
                               f"{text}")

        def captures(folder: Path) -> set[str]:
            found = folder / collector.CAPTURES
            return {p.name for p in found.iterdir() if p.is_dir()} if found.is_dir() else set()

        players = len(fpl.bootstrap.get("elements") or [])

        def price_file(part: str, when: datetime, saved: list[str]) -> str:
            """Step 1.9: the run wrote the hour's price file, with one row per player in FPL's list."""
            path = collector.price_path(data, when)
            if not path.exists() or not any(str(x).startswith("price forecast") for x in saved):
                fail(part, when, f"no price file for the hour was written ({path.relative_to(data)}; "
                                 f"saved: {saved or 'nothing'}).")
            with gzip.open(path, "rt", encoding="utf-8") as fh:
                n = sum(1 for _ in fh) - 1
            if n != players:
                fail(part, when, f"the price file {path.relative_to(data)} has {n} rows, FPL's list {players}.")
            return f"price file {path.relative_to(data)} ({n} players)"

        def collect(part: str, when: datetime) -> str:
            folder = data / "deadlines" / f"gw{gameweek:02d}"
            had = captures(folder)
            saved = run(part, when, lambda: collector.run(now=when, data_dir=data))
            price_file(part, when, saved)
            missing = [n for n in ("bootstrap.json.gz", "fixtures.json.gz", "meta.json") if not (folder / n).exists()]
            if missing or f"deadline snapshot GW{gameweek}" not in saved:
                fail(part, when, f"no deadline copy for GW{gameweek} was written (saved: {saved or 'nothing'}; "
                                 f"missing: {missing or 'none'}).")
            meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
            want = {"gameweek": gameweek, "saved_at": when.isoformat(timespec="seconds"), "code_version": me}
            wrong = {k: meta.get(k) for k, v in want.items() if meta.get(k) != v}
            if wrong:
                fail(part, when, f"the deadline copy's meta.json is wrong: {wrong} (want {want}).")
            return f"saved {', '.join(saved)}; code version {str(meta['code_version'])[:7]}; " + \
                capture_text(part, when, folder, meta, had)

        def capture_text(part: str, when: datetime, folder: Path, meta: dict, had: set[str]) -> str:
            """Step 1.7: the run wrote one new capture folder, the old ones are still there, the capture passed
            (or is the first copy), and the deadline copy is that capture, byte for byte."""
            new = captures(folder) - had
            if len(new) != 1 or not had <= captures(folder):
                fail(part, when, f"the collector must add exactly one capture folder; new: {sorted(new) or 'none'}.")
            name = new.pop()
            cap = folder / collector.CAPTURES / name
            cmeta = json.loads((cap / "meta.json").read_text(encoding="utf-8")) if (cap / "meta.json").exists() else {}
            result = (cmeta.get("check") or {}).get("result")
            if meta.get("capture") != name or cmeta.get("deadline_copy") is not True or result == "fail":
                fail(part, when, f"capture {name} did not become the deadline copy (copy names "
                                 f"{meta.get('capture')!r}; check {result!r}; {cmeta.get('check')}).")
            differ = [n for n in collector.COPY_FILES if fingerprint([cap / n]).get(str(cap / n))
                      != fingerprint([folder / n]).get(str(folder / n))]
            if differ or cmeta.get("saved_at") != meta.get("saved_at"):
                fail(part, when, f"the deadline copy differs from capture {name}: {differ or 'saved_at'}.")
            kept = len(had) + 1
            return f"capture {name} ({result}; the deadline copy matches it; {kept} capture{'s' * (kept > 1)} kept)"

        def save_job(part: str, when: datetime, kind: str) -> str:
            out = run(part, when, lambda: save.run(now=when, data_dir=data, variants_file=variants_file,
                                                   clock=lambda: when))
            done = []
            for v in active:
                csv_path, meta_path = save.file_paths(v.name, gameweek, data)
                if not any(line.startswith(f"{v.name}: {kind} ") for line in out) or not csv_path.exists():
                    fail(part, when, f"{v.name} did not report '{kind}' for GW{gameweek}. "
                                     f"The job said: {' '.join(out)}")
                table = read_saved(csv_path)
                found = contract_problems(table, v.name, gameweek, want_rows)
                meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
                stamp = when.isoformat(timespec="seconds").replace("+00:00", "Z")
                want = {"variant": v.name, "gameweek": gameweek, "saved_at": stamp, "rows": len(table),
                        "code_version": me, "model_clock": stamp}  # step 3e.1: the job's clock is the model's
                found += [f"meta {k} is {meta.get(k)!r}, not {w!r}" for k, w in want.items() if meta.get(k) != w]
                if found:
                    fail(part, when, f"{v.name}'s {csv_path.name} breaks step 3d's contract: {'; '.join(found)}.")
                done.append(f"{v.name} {kind} {csv_path.name} ({len(table):,} rows, {table['player_id'].nunique()} "
                            f"players, GW{table['target_gameweek'].min()} to GW{table['target_gameweek'].max()})")
            notes = [line for line in out if line.startswith("INFO")]
            return "; ".join(done or ["no variant saves this gameweek"]) + "; contract OK" + (
                f" ({' '.join(notes)})" if notes else "") + "; " + team_files(part, when, kind, out, stamp)

        def team_files(part: str, when: datetime, kind: str, out: list[str], stamp: str) -> str:
            """Step 6a.1: each team reported the save or refresh, and its file keeps FPL's rules and the job's meta.
            Step 6a.2: each active challenger's team too, with its variant's name and its start_from."""
            done = []
            for t in teams:
                path = model_team.file_path(t, gameweek, data)
                said = f"Model team ({t}): {kind} {model_team.FOLDER}/{t}/{path.name}"
                if not any(line.startswith(said) for line in out) or not path.exists():
                    fail(part, when, f"the model team ({t}) did not report '{kind}' for GW{gameweek}. "
                                     f"The job said: {' '.join(out)}")
                d = json.loads(path.read_text(encoding="utf-8"))
                want = {"saved_at": stamp, "code_version": me, "model_clock": stamp}
                if model_team.is_challenger(t):  # step 6a.2: its own variant, and where it started from
                    want.update({"team": t, "variant": model_team.variant_of(t)})
                found = team_problems(d, gameweek, want)
                if model_team.is_challenger(t) and (d.get("start_from") or {}).get("team") != model_team.MODEL:
                    found.append(f"start_from is {d.get('start_from')!r}, not main's model team")
                kind_of = model_team.kind(t)
                found += plan_problems(d, kind_of, gameweek)
                if kind_of != model_team.HOLD and "chips" not in d:  # step 6b.1: the deadline copy lists FPL's chips
                    found.append("no chips in the file")
                bad, n_runs = runs_problems(d, kind_of)  # step 11a: the 10 runs next to each share
                found += bad
                if kind_of == model_team.MODEL and not n_runs:
                    found.append("no runs in the file")
                if found:
                    fail(part, when, f"the model team's {t}/{path.name} breaks FPL's rules: {'; '.join(found)}.")
                said_line = next(line for line in out if line.startswith(said))
                took = said_line.rsplit("decided in ", 1)[-1].split(" s)")[0] if "decided in " in said_line else "?"
                weeks = len((d.get("plan") or {}).get("weeks") or [])
                chip = f", chip {d['chip']}" if d.get("chip") else ""
                runs = f", runs {n_runs}" if n_runs else ""
                done.append(f"{t} ({d['status']}{chip}, bank £{d['bank']:.1f}m, plan {weeks} gameweek"
                            f"{'' if weeks == 1 else 's'}{runs}, {took} s)")
            return f"model team {kind}: {', '.join(done)}, FPL's rules OK"

        # 3. Collector at deadline - 2 h.
        when = deadline + FIRST
        text = collect("part 3, the collector", when)
        lines.append(f"Part 3, collector at {at_text(when)} ({offset_text(FIRST)}): {text}.")
        # 4. Save job, first save: the target's files go first (step 6a.1: the model team's too).
        for v in active:
            for path in save.file_paths(v.name, gameweek, data):
                path.unlink(missing_ok=True)
        for t in teams:
            model_team.file_path(t, gameweek, data).unlink(missing_ok=True)
        lines.append(f"Part 4, save job at {at_text(when)} ({offset_text(FIRST)}), first save: "
                     f"{save_job('part 4, the first save', when, 'saved')}.")
        # 5. Collector, then the save job's refresh, at deadline - 1 h.
        when = deadline + REFRESH
        text = collect("part 5, the collector", when)
        lines.append(f"Part 5, collector at {at_text(when)} ({offset_text(REFRESH)}): {text}. Save job, refresh "
                     f"(sanity rule passed): {save_job('part 5, the refresh', when, 'refreshed')}.")
        # 6. The guard: after the deadline, nothing of the target changes.
        when = deadline + AFTER
        files = frozen_files(data, gameweek)
        before = fingerprint(files)
        after_saved = run("part 6, the collector after the deadline", when,
                          lambda: collector.run(now=when, data_dir=data))
        prices_text = price_file("part 6, the collector after the deadline", when, after_saved)
        run("part 6, the save job after the deadline", when,
            lambda: save.run(now=when, data_dir=data, variants_file=variants_file, clock=lambda: when))
        after = fingerprint(frozen_files(data, gameweek))
        if after != before:
            changed = sorted(Path(p).name for p in set(before) | set(after) if before.get(p) != after.get(p))
            fail("part 6, the guard", when, f"GW{gameweek}'s frozen files changed after the deadline: {changed}.")
        lines.append(f"Part 6, guard at {at_text(when)} ({offset_text(AFTER)}): both jobs ran; GW{gameweek}'s "
                     f"{len(before)} frozen files (deadline copy, captures, projections, model team) are unchanged, "
                     "none added. "
                     f"The collector still saved the {prices_text}.")

    if guard.attempts:
        raise DryRunFailed(f"Dry run: {len(guard.attempts)} network calls were blocked: {guard.attempts[:3]}.")
    seconds = time.monotonic() - started
    asked = ", ".join(f"{p} x{n}" for p, n in Counter(fpl.asked).items())
    lines.append(f"Dry run OK in {seconds:.0f} s (limit {TIME_LIMIT} s). FPL answers replayed: {asked}. "
                 "Network calls: 0.")
    return Report(lines, seconds, list(fpl.asked), list(guard.attempts), gameweek)


# ---------- the tests on the real data ----------

def test_the_dry_run_passes_on_the_real_data(tmp_path, capsys):
    """Step 5c's test: the collector and the save job on a copy of the real data/, inside the next deadline's window."""
    real_before = stat_print(REAL_DATA)
    report = dry_run(tmp_path)
    with capsys.disabled():  # the report shows in the test log, also when the test passes
        print("\nStep 5c dry run:\n  " + "\n  ".join(report.lines))
    assert report.seconds < TIME_LIMIT, f"The dry run took {report.seconds:.0f} s. The limit is {TIME_LIMIT} s."
    assert report.blocked == []
    assert report.asked and set(report.asked) <= {"bootstrap-static", "fixtures"}
    assert stat_print(REAL_DATA) == real_before, "The dry run changed the real data/."


CHALLENGERS = os.environ.get("DRY_RUN_CHALLENGERS", "")


@pytest.mark.skipif(CHALLENGERS not in ("1", "2", "3"), reason="opt-in: DRY_RUN_CHALLENGERS=1, 2 or 3 (step 6a.2's "
                    "timing with hand-made challengers)")
def test_the_dry_run_with_hand_made_challengers(tmp_path, capsys):
    """Step 6a.2: the real data with today's main and 1 to 3 hand-made challengers (main's settings, one changed:
    assists per goal). Each challenger's team starts from main's model team's state at the target deadline. Prints the
    time; config/variants.json is not changed."""
    real = json.loads(variants.VARIANTS_FILE.read_text(encoding="utf-8"))
    main = next(v for v in real["variants"] if v["role"] == "main" and v["active"])
    extra = [{**main, "name": f"try-{n}", "role": "challenger", "start_gameweek": 1,
              "description": f"hand-made challenger {n} (step 6a.2's timing)",
              "settings": {**main["settings"], "assists_per_goal": round(main["settings"]["assists_per_goal"] + d, 2)}}
             for n, d in zip(range(1, int(CHALLENGERS) + 1), (-0.05, 0.05, -0.1))]
    path = tmp_path / "variants.json"
    path.write_text(json.dumps({"variants": [main, *extra]}), encoding="utf-8")
    report = dry_run(tmp_path, variants_file=path)
    with capsys.disabled():
        print(f"\nStep 6a.2 dry run with {CHALLENGERS} hand-made challenger(s):\n  " + "\n  ".join(report.lines))
    data = tmp_path / "data"
    for c in extra:
        d = json.loads(model_team.file_path(model_team.challenger_team(c["name"]), report.gameweek, data).read_text())
        assert d["variant"] == c["name"] and d["start_from"]["team"] == model_team.MODEL


def test_the_dry_run_fails_when_the_engine_raises(tmp_path, monkeypatch):
    """Break the model on purpose: the points engine raises. The dry run must fail and say where and why."""
    def broken(*args, **kwargs):
        raise RuntimeError("the points engine is broken on purpose (step 5c test)")

    monkeypatch.setattr(engine, "points", broken)
    with pytest.raises(DryRunFailed) as caught:
        dry_run(tmp_path)
    text = str(caught.value)
    assert "Dry run failed in part 4, the first save" in text
    assert "deadline - 2 h" in text
    assert "RuntimeError: the points engine is broken on purpose" in text


def test_the_dry_run_fails_when_the_engine_returns_an_empty_table(tmp_path, monkeypatch):
    """Break the model on purpose: the engine returns an empty projections table. The dry run must fail."""
    empty = engine.project(engine.Inputs(1, pd.DataFrame(), pd.DataFrame()))  # the engine's own empty table
    assert empty.empty and list(empty.columns) == list(engine.COLUMNS["projections"])
    monkeypatch.setattr(engine, "project", lambda *args, **kwargs: empty.copy())
    with pytest.raises(DryRunFailed) as caught:
        dry_run(tmp_path)
    text = str(caught.value)
    assert "Dry run failed in part 4, the first save" in text
    assert "the table breaks the contract: no rows" in text


def test_the_dry_run_fails_when_the_collector_keeps_no_capture(tmp_path, monkeypatch):
    """Step 1.7: break the collector on purpose. It writes the deadline copy as before step 1.7, with no capture.
    The dry run must fail in part 3, before the model runs."""
    def old_way(gw_dir, event, bootstrap, fixtures, now):
        collector.write_json_gz(gw_dir / "bootstrap.json.gz", bootstrap, now)
        collector.write_json_gz(gw_dir / "fixtures.json.gz", fixtures, now)
        (gw_dir / "meta.json").write_text(json.dumps({
            "gameweek": event["id"], "deadline_time": event["deadline_time"],
            "saved_at": now.isoformat(timespec="seconds"), "code_version": version.code_version()}))
        return [f"deadline snapshot GW{event['id']}"]

    monkeypatch.setattr(collector, "save_capture", old_way)
    with pytest.raises(DryRunFailed) as caught:
        dry_run(tmp_path)
    text = str(caught.value)
    assert "Dry run failed in part 3, the collector" in text
    assert "the collector must add exactly one capture folder; new: none" in text


# ---------- the tests of the parts (no real model run) ----------

def test_no_network_call_gets_through_the_guard():
    """The guard blocks a real request to FPL, a raw connection and a name lookup, and records each one."""
    with pytest.MonkeyPatch.context() as mp:
        guard = NetworkGuard().install(mp)
        with pytest.raises(NetworkBlocked):
            requests.get(f"{collector.BASE_URL}/bootstrap-static/", timeout=5)
        with pytest.raises(NetworkBlocked):
            socket.create_connection(("fantasy.premierleague.com", 443), timeout=5)
        with pytest.raises(NetworkBlocked):
            socket.getaddrinfo("fantasy.premierleague.com", 443)
        with socket.socket() as sock, pytest.raises(NetworkBlocked):
            sock.connect(("127.0.0.1", 9))
    assert len(guard.attempts) >= 4
    socket.getaddrinfo("localhost", None)  # the guard is gone after the dry run


def write_copy(folder: Path, gameweek: int, saved_at: str, events: list[dict], fixtures: list[dict]) -> None:
    d = folder / "deadlines" / f"gw{gameweek:02d}"
    collector.write_json_gz(d / "bootstrap.json.gz", {"events": events, "elements": [], "teams": []})
    collector.write_json_gz(d / "fixtures.json.gz", fixtures)
    (d / "meta.json").write_text(json.dumps({"gameweek": gameweek, "saved_at": saved_at}))


EVENTS = [{"id": i, "deadline_time": f"2026-12-{d:02d}T18:30:00Z", "is_previous": False, "is_current": False,
           "is_next": i == 13, "finished": i < 13, "data_checked": i < 13} for i, d in ((12, 1), (13, 5), (14, 9))]


def test_the_saved_answer_is_the_newest_copy_and_nothing_else(tmp_path):
    write_copy(tmp_path, 12, "2026-11-30T18:00:00+00:00", EVENTS, [{"id": 1}])
    write_copy(tmp_path, 13, "2026-12-04T19:00:00+00:00", EVENTS, [{"id": 2}])
    fpl = SavedFPL(tmp_path)
    fpl.now = datetime(2026, 12, 9, 16, 30, tzinfo=timezone.utc)
    assert fpl.source.name == "gw13"
    assert fpl.get(f"{collector.BASE_URL}/fixtures/").json() == [{"id": 2}]
    events = fpl.get(f"{collector.BASE_URL}/bootstrap-static/").json()["events"]
    assert [e["id"] for e in events if e["is_next"]] == [14]
    with pytest.raises(DryRunFailed, match="asked FPL for 'event/13/live'"):
        fpl.get(f"{collector.BASE_URL}/event/13/live/")
    with pytest.raises(DryRunFailed, match="not FPL's API"):
        fpl.get("https://example.com/api/fixtures/")
    assert fpl.asked == ["fixtures", "bootstrap-static", "event/13/live"]
    with pytest.raises(DryRunFailed, match="no complete deadline copy"):
        SavedFPL(tmp_path / "empty")


@pytest.mark.parametrize("now,previous,current,nxt", [
    (datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc), None, None, 12),
    (datetime(2026, 12, 1, 18, 30, tzinfo=timezone.utc), None, 12, 13),  # at the deadline: it has passed
    (datetime(2026, 12, 5, 16, 30, tzinfo=timezone.utc), None, 12, 13),
    (datetime(2026, 12, 5, 18, 31, tzinfo=timezone.utc), 12, 13, 14),
    (datetime(2026, 12, 10, 0, 0, tzinfo=timezone.utc), 13, 14, None),
])
def test_the_gameweek_flags_follow_the_clock(now, previous, current, nxt):
    events = flags_at(EVENTS, now)
    pick = lambda flag: next((e["id"] for e in events if e[flag]), None)  # noqa: E731
    assert (pick("is_previous"), pick("is_current"), pick("is_next")) == (previous, current, nxt)
    assert [e["finished"] for e in events] == [e["finished"] for e in EVENTS]  # the rest stays as saved


def test_the_target_is_the_next_deadline_or_the_last_one():
    gws = pd.DataFrame({"gameweek": [12, 13, 14], "deadline_time": pd.to_datetime(
        ["2026-12-01 18:30", "2026-12-05 11:00", "2026-12-12 13:30"], utc=True)})
    gw, deadline, notes = pick_target(gws, datetime(2026, 12, 1, 19, 0, tzinfo=timezone.utc))
    assert (gw, deadline, notes) == (13, datetime(2026, 12, 5, 11, 0, tzinfo=timezone.utc), [])
    gw, _, notes = pick_target(gws, datetime(2027, 6, 1, tzinfo=timezone.utc))
    assert gw == 14 and notes and notes[0].startswith("INFO: no deadline is left this season")


def test_every_folder_of_the_real_data_is_copied_or_named():
    """A new folder in data/ must be named: copied (the jobs read it) or not copied (they never do). Without this,
    the dry run would quietly run without data the jobs read."""
    unknown = sorted(p.name for p in REAL_DATA.iterdir()
                     if p.is_dir() and p.name not in JOB_FOLDERS and p.name not in NOT_COPIED)
    assert unknown == [], f"New in data/: {unknown}. Add each to JOB_FOLDERS or NOT_COPIED in tests/test_dry_run.py."
    assert not set(JOB_FOLDERS) & set(NOT_COPIED)


def test_the_copy_holds_only_the_job_folders(tmp_path):
    source = tmp_path / "source"
    for name in ("daily", "rebuilt"):
        (source / name).mkdir(parents=True)
        (source / name / "a.txt").write_text("x")
    data, files, size = copy_data(source, tmp_path / "copy")
    assert sorted(p.name for p in data.iterdir()) == ["daily"] and (files, size) == (1, 1)
    with pytest.raises(DryRunFailed, match="must not be inside the real data folder"):
        copy_data(source, REAL_DATA / "dry-run")
    assert not (REAL_DATA / "dry-run").exists()


def test_one_row_per_match_counts_a_double_and_a_blank_gameweek():
    elements = [{"id": 1, "team": 1}, {"id": 2, "team": 2}, {"id": 3, "team": 3}]
    fixtures = [{"event": 12, "team_h": 1, "team_a": 2},  # before the gameweek: no row
                {"event": 13, "team_h": 1, "team_a": 3}, {"event": 13, "team_h": 3, "team_a": 1},  # club 1 and 3 twice
                {"event": 14, "team_h": 2, "team_a": 1}, {"event": None, "team_h": 2, "team_a": 3}]  # postponed
    want = expected_rows(elements, fixtures, 13)
    assert want.to_dict() == {1: 3, 2: 1, 3: 2}
    table = pd.DataFrame({"player_id": [1, 1, 1, 2, 3, 9], "variant": "main", "made_for_gameweek": 13})
    found = contract_problems(table, "main", 13, want)
    assert "the columns differ from the contract" in found
    assert "1 players are not in FPL's list (for example player 9)" in found
    assert any(f.startswith("1 players do not have one row per match") and "player 3: 1 rows, 2 matches" in f
               for f in found)


def test_the_copy_leaves_out_the_price_files_of_the_dry_runs_own_hours(tmp_path):
    """Fixed 5 Dec 2026: inside the last 2 hours before a deadline the real price file of the first clock's hour
    already existed, so the dry run's collector wrote none and the dry run failed (main after #78). The copy now
    leaves out every price file from that hour on, and keeps the earlier ones and any other file."""
    day = tmp_path / "data" / "prices" / "2026-12-05"
    day.mkdir(parents=True)
    for name in ("08.csv.gz", "09.csv.gz", "10.csv.gz", "11.csv.gz", "notes.txt"):
        (day / name).write_text("x")
    (tmp_path / "data" / "prices" / "2026-12-04").mkdir()
    (tmp_path / "data" / "prices" / "2026-12-04" / "23.csv.gz").write_text("x")
    gone = drop_later_prices(tmp_path / "data", datetime(2026, 12, 5, 9, 0, tzinfo=timezone.utc))
    assert gone == ["prices/2026-12-05/09.csv.gz", "prices/2026-12-05/10.csv.gz", "prices/2026-12-05/11.csv.gz"]
    left = sorted(str(p.relative_to(tmp_path / "data")) for p in (tmp_path / "data").rglob("*") if p.is_file())
    assert left == ["prices/2026-12-04/23.csv.gz", "prices/2026-12-05/08.csv.gz", "prices/2026-12-05/notes.txt"]
    # A clock inside an hour counts from that hour; the real data/ is never touched.
    assert drop_later_prices(tmp_path / "data", datetime(2026, 12, 5, 8, 37, tzinfo=timezone.utc)) == [
        "prices/2026-12-05/08.csv.gz"]
    with pytest.raises(DryRunFailed, match="never from the real data folder"):
        drop_later_prices(REAL_DATA, datetime(2026, 12, 5, 9, 0, tzinfo=timezone.utc))


def test_the_dry_run_fails_when_the_collector_writes_no_price_file(tmp_path, monkeypatch):
    """Step 1.9: break the collector on purpose. It writes no price file. The dry run must fail in part 3."""
    monkeypatch.setattr(collector, "save_prices", lambda *args, **kwargs: [])
    with pytest.raises(DryRunFailed) as caught:
        dry_run(tmp_path)
    text = str(caught.value)
    assert "Dry run failed in part 3, the collector" in text and "no price file for the hour was written" in text


def test_the_rules_for_a_saved_decision_see_each_break():
    """Step 6a.1: a hand-made decision that keeps FPL's rules passes; each break is named."""
    squad = [{"player_id": i, "position": q, "club": i % 8, "buy_price": 5.0}
             for i, q in enumerate(["GK"] * 2 + ["DEF"] * 5 + ["MID"] * 5 + ["FWD"] * 3, start=1)]
    good = {"gameweek": 14, "saved_at": "x", "squad": squad, "bank": 25.0, "starters": [1, 3, 4, 5, 8, 9, 10, 11, 13,
            14, 15], "bench": [2, 6, 7, 12], "captain": 13, "vice": 8}
    assert team_problems(good, 14, {"saved_at": "x"}) == []
    assert team_problems({**good, "bank": 25.1}, 14, {}) == [
        "the buy prices and the bank make £100.1m, over £100m (or a negative bank)"]
    assert team_problems({**good, "squad": squad[1:] + [{**squad[0], "position": "DEF"}]}, 14, {})[0].startswith(
        "the squad is not 15 players in 2/5/5/3")
    four = [{**p, "club": 1} if p["player_id"] <= 4 else p for p in squad]
    assert team_problems({**good, "squad": four}, 14, {}) == ["more than 3 players from one club: [(1, 5)]"]  # 1-4 and 9
    assert team_problems({**good, "starters": [2] + good["starters"][1:], "bench": [1, 6, 7, 12]}, 14, {}) == []
    assert team_problems({**good, "starters": good["starters"][:-1] + [2], "bench": [15, 6, 7, 12]}, 14, {}) == [
        "the 11 is not a valid formation"]
    assert team_problems({**good, "captain": 2}, 14, {}) == ["the captain and the vice are not two players of the 11"]
    assert team_problems(good, 15, {"saved_at": "y"}) == ["gameweek is 14, not 15", "saved_at is 'x', not 'y'"]


def test_the_runs_rule_for_a_saved_decision_sees_each_break():
    """Step 11a: runs next to each share, better_in of them above 0; FPL's numbers team has none. Each break is named."""
    runs = [-1.5, -0.2, 0.0, 0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.25]  # 6 above 0
    good = {"plan": {"followed": {"share": 0.64, "better_in": 6, "runs": runs}}}
    assert runs_problems(good, model_team.MODEL) == ([], 1)
    wrong = {"plan": {"followed": {"share": 0.74, "better_in": 7, "runs": runs}}}
    assert runs_problems(wrong, model_team.MODEL)[0][0].startswith(".plan.followed: runs")
    assert runs_problems({"plan": {"followed": {"share": 0.64, "better_in": 6}}}, model_team.MODEL)[0] == [
        ".plan.followed: runs 'missing' do not give better in 6 of 10"]
    assert runs_problems({"x": {"share": 0.6, "better_in": 6, "runs": runs[::-1]}}, model_team.MODEL)[0]  # not sorted
    assert runs_problems({"x": {"share": 0.6, "better_in": 6, "runs": [0.123] + runs[1:]}}, model_team.MODEL)[0]
    assert runs_problems({"x": {"share": None, "better_in": None, "runs": None}}, model_team.FPL) == ([], 0)
    assert runs_problems({"x": {"share": None, "better_in": None, "runs": runs}}, model_team.FPL)[0] == [
        f".x: runs {runs!r} with no draws"]
