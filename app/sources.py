"""Step 5: the data for the page. It reads only the Outputs of earlier steps:
- step 2: players (names, clubs, prices), teams, player_gameweeks (the newest finished gameweek);
- step 3b: minute_probs (expected minutes, for the Player page's build-up and minutes cards, step 11c);
- step 3d: projections (made now, for main), its value rule on the players you can pick in FPL (step 5.1),
  the saved files in data/projections/ (the form factor), config/variants.json (roles and start gameweeks);
- step 4: record.tables("live") and record.tables("backtest");
- the saved files' own save times (freshness.py: the header's data age and the warnings, risk R12);
- step 2 only, for the spot check (risk R7): the newest player list, fixtures, last gameweek's points and who played;
- step 2's prices (step 1.9): FPL's newest hourly price forecast, for the marks next to the price;
- step 1.9's score (src.fpl.record.prices): FPL's forecast against the real changes, for Record (step 11.1c);
- step 4.5: the live gameweek (from step 2's deadlines and saved results) and its provisional score
  (src.fpl.record.live) from FPL's live answers (src.fpl.live, read by the page and kept 10 minutes);
- step 4.5.1: main's saved projection for the live gameweek (step 3d's file, else step 3e's rebuilt file, chosen as
  step 4 chooses it: src.fpl.record.rows), under your points so far;
- step 6a: the engine's rows behind the projections (kept with them, so the optimizer does not make them again) and
  config/optimizer.json, for the advice in "Your team" (advice_view.py).
- step 6a.1: the model team's saved decisions (data/model_team/, src.fpl.optimizer.team) and their score
  (src.fpl.record.model_team), for the "Model team" tab (model_team_view.py).
- step 4.3: what explains the misses (src.fpl.record.drivers): the list, the clubs and the bar's lost gameweeks, for
  Advanced › What explains the misses. Made in the background with its own key (about 2 minutes).
- step 11a: expected so far (src.fpl.record.so_far.tables): each player's expected and scored points this season. Made
  in the background with its own key (about 30 seconds: this season's back-test). No screen shows it yet (11c on).

The back-test record takes about 1 minute, and the projections about 15 seconds. The page must not wait for them
on every load. So a Background object makes them once per state of the data, in a thread, and keeps the newest
result. While a new result is made, the page shows the previous one.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from src.fpl import load

from . import freshness, selectable

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = load.DATA_DIR
VARIANTS_FILE = ROOT / "config" / "variants.json"
BAR_FILE = ROOT / "config" / "bar.json"  # step 4.2: the pass/fail bar (written by the chat)
OPTIMIZER_FILE = ROOT / "config" / "optimizer.json"  # step 6a: the optimizer's settings
FORM_GAMEWEEKS = 4  # the form factor compares with the projections saved about 4 deadlines ago


# ---------- the state of the data: a new state means new tables ----------

def fingerprint(paths: list[Path]) -> str:
    """A short hash of the names, sizes and change times of every file under the given folders and files.
    New or changed data gives a new fingerprint."""
    h = hashlib.sha1()
    for base in paths:
        if not base.exists():
            h.update(f"{base}:none".encode())
            continue
        files = [base] if base.is_file() else sorted(p for p in base.rglob("*") if p.is_file())
        for p in files:
            st = p.stat()
            h.update(f"{p.relative_to(base.parent)}:{st.st_size}:{st.st_mtime_ns}".encode())
    return h.hexdigest()[:16]


def projection_key(data_dir: Path = DATA_DIR, now: pd.Timestamp | None = None) -> str:
    """Changes with new data, and every hour (a deadline that passes changes the next gameweek)."""
    now = pd.Timestamp.now(tz="UTC") if now is None else now
    folders = [data_dir / d for d in ("daily", "deadlines", "gameweeks", "projections", "prices")]
    hour = int(now.timestamp() // 3600)  # the UTC hour as a number: no time words outside app/times.py (step 11b)
    return f"{fingerprint(folders + [VARIANTS_FILE])}-{hour}"


def record_key(kind: str, data_dir: Path = DATA_DIR) -> str:
    """The live record changes with saved files and results. The back-test changes with results, past seasons
    and the variants. New daily files do not change past gameweeks."""
    folders = [data_dir / d for d in ("gameweeks", "deadlines", "projections")]
    if kind == "backtest":
        folders.append(data_dir / "past")
    return f"{kind}-{fingerprint(folders + [VARIANTS_FILE, BAR_FILE])}"


# ---------- variants (config/variants.json, a step 3d Output) ----------

def variants(path: Path = VARIANTS_FILE) -> list[dict]:
    """The active variants, main first: name, role, start_gameweek, description."""
    items = json.loads(Path(path).read_text(encoding="utf-8")).get("variants", [])
    active = [v for v in items if v.get("active") is True]
    return sorted(active, key=lambda v: (v.get("role") != "main", v.get("name", "")))


def main_variant(path: Path = VARIANTS_FILE) -> str:
    found = [v["name"] for v in variants(path) if v.get("role") == "main"]
    return found[0] if found else "main"


# ---------- saved projection files (step 3d Output) ----------

def saved_files(data_dir: Path = DATA_DIR, variant: str = "main") -> dict[int, Path]:
    """gameweek -> data/projections/<variant>/gwNN.csv.gz."""
    folder = data_dir / "projections" / variant
    out = {}
    for p in sorted(folder.glob("gw*.csv.gz")) if folder.exists() else []:
        digits = p.name[2:4]
        if digits.isdigit():
            out[int(digits)] = p
    return out


def reference_gameweek(saved: list[int], made_for: int | None, back: int = FORM_GAMEWEEKS) -> int | None:
    """The saved file the form factor compares with: the newest one at least `back` deadlines ago.
    If there is none, the oldest saved file before the next gameweek. None if no file is older."""
    if made_for is None:
        return None
    older = sorted(g for g in saved if g < made_for)
    if not older:
        return None
    far = [g for g in older if g <= made_for - back]
    return far[-1] if far else older[0]


def read_saved(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, compression="gzip")


# ---------- the Projections tab ----------

@dataclass
class ProjectionData:
    projections: pd.DataFrame  # step 3d, main, now: one row per player per match (every player)
    value: pd.DataFrame  # step 3d's value rule, main, now: only the players you can pick (step 5.1)
    minutes: pd.DataFrame  # step 3b: player_id, gameweek, expected_minutes
    players: pd.DataFrame  # step 2: the newest player list
    teams: pd.DataFrame  # step 2
    made_for: int | None  # the next gameweek
    updated_after: int | None  # the newest gameweek with saved results
    list_saved_at: pd.Timestamp | None  # when the newest player list was saved
    reference: pd.DataFrame | None = None  # a saved file of main from an earlier deadline (the form factor)
    reference_gameweek: int | None = None
    made_at: pd.Timestamp = field(default_factory=lambda: pd.Timestamp.now(tz="UTC"))
    prices: pd.DataFrame | None = None  # step 1.9: step 2's prices, the newest hour file only (None: no file yet)
    engine_rows: pd.DataFrame | None = None  # step 6a: the engine's rows behind `projections` (engine.live_inputs)
    engine_settings: object = None  # step 6a: main's engine settings (config/variants.json)
    deadlines: dict = field(default_factory=dict)  # step 6b.1: gameweek -> deadline time (UTC), step 2's gameweeks
    # Step 11e: FPL's points in `updated_after`, per player (last_points); None = his club had no match. No key: no row.
    last_points: dict = field(default_factory=dict)


def newest_prices(data_dir: Path = DATA_DIR) -> pd.DataFrame | None:
    """Step 1.9: FPL's newest price forecast (step 2's prices table, the newest hour file only). None: no file."""
    files = load.price_files(data_dir=data_dir)
    return load.prices(data_dir=data_dir, hours=files["hour"].max()) if len(files) else None


def newest_list(players: pd.DataFrame) -> pd.DataFrame:
    if players.empty:
        return players
    newest = players[players["saved_at"] == players["saved_at"].max()]
    return newest.drop_duplicates("player_id", keep="last").reset_index(drop=True)


def updated_after(player_gameweeks: pd.DataFrame) -> int | None:
    """The newest gameweek with saved results (step 2)."""
    gws = player_gameweeks["gameweek"].dropna()
    return int(gws.max()) if len(gws) else None


def last_points(player_gameweeks: pd.DataFrame, gameweek: int | None) -> dict:
    """Step 11e: FPL's points per player in one saved gameweek (step 2's rows: a double gameweek is one summed row).
    None for a player whose club had no match (no fixture in FPL's explain list)."""
    if gameweek is None:
        return {}
    pg = player_gameweeks[player_gameweeks["gameweek"] == gameweek].dropna(subset=["player_id"])
    return {int(p): (float(pts) if pd.notna(pts) and n and n > 0 else None)
            for p, pts, n in zip(pg["player_id"], pg["total_points"], pg["n_fixtures"].fillna(0))}


def selectable_value(proj: pd.DataFrame, plist: pd.DataFrame) -> pd.DataFrame:
    """Step 3d's value table (its own rule, value_table) on the players you can pick in FPL (step 5.1).
    So the replacement in "Pts per extra £m" is a player you can pick. The model keeps every player."""
    from src.fpl.model.points.engine import value_table
    gone = selectable.hidden_ids(plist)
    return value_table(proj[~proj["player_id"].astype("int64").isin(gone)], plist)


def projection_data(data_dir: Path = DATA_DIR, variants_file: Path = VARIANTS_FILE) -> ProjectionData:
    """Everything the Projections tab needs, made now with the newest data (about 15 seconds).
    The projections are step 3d's points.projections() in its two steps (engine.live_inputs, then engine.project), so
    the engine's rows can be kept for the optimizer (step 6a): the same rows, the same numbers."""
    from src.fpl.model import minutes
    from src.fpl.model.points import engine
    from src.fpl.model.points import variants as model_variants
    variant = main_variant(variants_file)
    settings = model_variants.get(variant, variants_file).settings
    inputs = engine.live_inputs(data_dir=data_dir)
    proj = engine.project(inputs, variant, settings)
    mins = minutes.minute_probs(data_dir=data_dir)[["player_id", "gameweek", "expected_minutes"]]
    plist = newest_list(load.players(data_dir=data_dir))
    val = selectable_value(proj, plist)
    made_for = int(proj["made_for_gameweek"].iloc[0]) if len(proj) else None
    files = saved_files(data_dir, variant)
    ref_gw = reference_gameweek(list(files), made_for)
    ref = read_saved(files[ref_gw]) if ref_gw is not None else None
    pg = load.player_gameweeks(data_dir=data_dir)
    last = updated_after(pg)
    return ProjectionData(
        projections=proj, value=val, minutes=mins, players=plist, teams=load.teams(data_dir=data_dir),
        made_for=made_for, updated_after=last, last_points=last_points(pg, last),
        list_saved_at=plist["saved_at"].max() if len(plist) else None, reference=ref, reference_gameweek=ref_gw,
        prices=newest_prices(data_dir), engine_rows=inputs.rows, engine_settings=settings,
        deadlines=deadline_times(data_dir))


def deadline_times(data_dir: Path = DATA_DIR) -> dict:
    """Step 6b.1: gameweek -> deadline time (UTC), from step 2's gameweeks (the set's last deadline on the page)."""
    g = load.gameweeks(data_dir=data_dir).dropna(subset=["gameweek", "deadline_time"])
    return {int(a): b for a, b in zip(g["gameweek"], g["deadline_time"])}


# ---------- the record (step 4's tables; Record and Advanced since step 11.1c) ----------

@dataclass
class RecordData:
    kind: str  # "live" or "backtest"
    tables: dict  # step 4's eight tables and step 4.2's five scoreboard tables
    variants: list[dict]  # the active variants (config/variants.json)
    made_at: pd.Timestamp = field(default_factory=lambda: pd.Timestamp.now(tz="UTC"))
    bar: dict | None = None  # step 4.2: config/bar.json, if it exists and is valid
    bar_problems: list = field(default_factory=list)  # what is wrong with config/bar.json


def record_data(kind: str, data_dir: Path = DATA_DIR, variants_file: Path = VARIANTS_FILE) -> RecordData:
    """Step 4's tables of one record. The back-test takes about 2 to 3 minutes (with step 3d.1's ranges)."""
    from src.fpl import record
    from src.fpl.record import scoreboard
    bar, problems = scoreboard.load_bar()
    return RecordData(kind, record.tables(kind, data_dir=data_dir, variants_file=variants_file),
                      variants(variants_file), bar=bar, bar_problems=problems)


def newest_gameweek(data_dir: Path = DATA_DIR) -> int | None:
    """The newest gameweek with saved results, without waiting for the projections (Plan and Record, step 11b)."""
    return updated_after(load.player_gameweeks(data_dir=data_dir))


# ---------- step 4.5: this gameweek so far ----------

def live_gameweek(newest_saved: int | None, data_dir: Path | None = None,
                  now: pd.Timestamp | None = None) -> int | None:
    """The gameweek being played now: its deadline has passed and its results are not saved yet. From saved data
    only (step 2's deadlines), so outside a live gameweek the page fetches nothing. newest_saved: the newest gameweek
    with saved results (ProjectionData.updated_after, or newest_gameweek())."""
    from src.fpl import live
    data_dir = DATA_DIR if data_dir is None else Path(data_dir)
    now = freshness.utc_now() if now is None else now
    return live.live_gameweek(load.gameweeks(data_dir=data_dir), newest_saved, now)


def so_far(live_answers, data_dir: Path | None = None, variants_file: Path | None = None):
    """Step 4.5's provisional score of main's saved projection (src.fpl.record.live.so_far). About 1 second."""
    from src.fpl.record import live
    return live.so_far(live_answers, DATA_DIR if data_dir is None else Path(data_dir),
                       VARIANTS_FILE if variants_file is None else Path(variants_file))


# ---------- step 4.5.1: the saved projection under your points so far ----------

SAVED, REBUILT = "saved", "rebuilt"  # the same words as step 4's rows (src.fpl.record.rows.SAVED, REBUILT)
LIVE_PROJECTION_COLUMNS = {"player_id": "int64", "fixture_id": "int64", "xpts": "float64"}
LIVE_PROJECTION_EXTRA = ("opponent_team_id", "home", "xpts_p10", "xpts_p90")  # step 11d: kept when the file has them


@dataclass
class LiveProjection:
    gameweek: int
    source: str | None  # SAVED, REBUILT, or None: no file that the Track record scores ("–" under the points)
    rows: pd.DataFrame  # LIVE_PROJECTION_COLUMNS: main's rows made for the gameweek, one per player per match
    failed: bool = False  # the file did not load (the line says so)


def no_projection_rows() -> pd.DataFrame:
    return pd.DataFrame({c: pd.Series(dtype=t) for c, t in LIVE_PROJECTION_COLUMNS.items()})


def live_projection_key(gameweek: int, data_dir: Path | None = None, variants_file: Path | None = None) -> str:
    """Changes with a new saved or rebuilt file of main (a rebuilt file can come after the deadline)."""
    data_dir = DATA_DIR if data_dir is None else Path(data_dir)
    variant = main_variant(VARIANTS_FILE if variants_file is None else Path(variants_file))
    folders = [data_dir / "projections" / variant, data_dir / "rebuilt" / variant]
    return f"projection-{gameweek}-{fingerprint(folders)}"


def live_projection(gameweek: int, data_dir: Path | None = None, variants_file: Path | None = None,
                    checker="git") -> LiveProjection:
    """Step 4.5.1: main's projection for the live gameweek, the file that the Track record (step 4) scores:
    data/projections/main/gwNN.csv.gz if its meta proves a save before the deadline; with no saved file, a rebuilt
    file that meets rule 5 (step 3e). Neither: source None. A saved file that is not proven blocks a rebuilt file, as
    in step 4. Only the rows made for the gameweek itself (made_for_gameweek = target_gameweek = gameweek)."""
    from src.fpl.record import rows as record_rows
    data_dir = DATA_DIR if data_dir is None else Path(data_dir)
    variant = main_variant(VARIANTS_FILE if variants_file is None else Path(variants_file))
    empty = no_projection_rows()
    saved = record_rows.saved_files(data_dir)
    saved = saved[(saved["variant"] == variant) & (saved["gameweek"] == gameweek)]
    path, source = None, None
    if len(saved):
        if bool(saved["proven"].iloc[0]):
            path, source = saved["path"].iloc[0], SAVED
    else:
        rebuilt = record_rows.rebuilt_files(data_dir, checker)
        rebuilt = rebuilt[(rebuilt["variant"] == variant) & (rebuilt["gameweek"] == gameweek)]
        if len(rebuilt) and not rebuilt["reason"].iloc[0]:
            path, source = rebuilt["path"].iloc[0], REBUILT
    if path is None:
        return LiveProjection(gameweek, None, empty)
    t = record_rows.read_projections(path)
    t = t[(t["made_for_gameweek"] == gameweek) & (t["target_gameweek"] == gameweek)]
    extra = [c for c in LIVE_PROJECTION_EXTRA if c in t.columns]  # step 11d: the range and the opponent, when saved
    return LiveProjection(gameweek, source, t[list(LIVE_PROJECTION_COLUMNS) + extra]
                          .astype(LIVE_PROJECTION_COLUMNS).reset_index(drop=True))


# ---------- step 11d: a finished gameweek's results, and FPL's average ----------

def saved_results(gameweek: int, data_dir: Path | None = None):
    """Step 11d: a finished gameweek's results from its saved file (data/gameweeks/gwNN.json.gz: the collector saves
    FPL's event/NN/live answer once the gameweek is finished and checked), in step 4.5's form (src.fpl.live.Live), so
    step 4.5's and 4.5.1's functions score it as they score a live read. Every match counts as finished.
    None: no saved file."""
    from src.fpl import live
    from src.fpl.live import tables
    data_dir = DATA_DIR if data_dir is None else Path(data_dir)
    path = data_dir / "gameweeks" / f"gw{int(gameweek):02d}.json.gz"
    if not path.exists():
        return None
    with gzip.open(path, "rt", encoding="utf-8") as f:
        answer = json.load(f)
    matches = tables.matches(answer)
    fixtures = tables.fixtures([{"id": int(x), "event": int(gameweek), "started": True, "finished_provisional": True,
                                 "finished": True} for x in sorted(set(matches["fixture_id"].astype("int64")))])
    return live.Live(int(gameweek), tables.players(answer, gameweek), matches, fixtures, None)


def average_score(gameweek: int, data_dir: Path | None = None) -> tuple[int | None, bool]:
    """Step 11d: FPL's average manager's points for a gameweek, from the newest saved season file, and whether it is
    final (FPL marks the gameweek finished and its data checked). (None, False): no file or no average yet."""
    from src.fpl.load import loader
    data_dir = DATA_DIR if data_dir is None else Path(data_dir)
    try:
        season = loader._pick(data_dir, "season", None)
    except (FileNotFoundError, OSError, ValueError):
        return None, False
    for e in season.get("events") or []:
        if isinstance(e, dict) and e.get("id") == int(gameweek):
            avg = e.get("average_entry_score")
            if not isinstance(avg, (int, float)) or avg <= 0:
                return None, False
            return int(avg), bool(e.get("finished")) and bool(e.get("data_checked"))
    return None, False


# ---------- step 6a.1: the model team ----------

def model_team_key(data_dir: Path | None = None) -> str:
    """Changes with a new decision or new results. Step 6a.2: and with config/variants.json (a challenger that stops
    is scored only up to its newest file)."""
    data_dir = DATA_DIR if data_dir is None else Path(data_dir)
    return f"model_team-{fingerprint([data_dir / 'model_team', data_dir / 'gameweeks', VARIANTS_FILE])}"


def model_team_data(data_dir: Path | None = None):
    """Step 6a.1's score (src.fpl.record.model_team.score): the saved decisions and their points. About 1 second."""
    from src.fpl.record import model_team
    return model_team.score(DATA_DIR if data_dir is None else Path(data_dir))


def model_team_so_far(live_answers, data_dir: Path | None = None) -> dict:
    """Step 4.5's points so far for each team's decision for the live gameweek (src.fpl.record.model_team.so_far)."""
    from src.fpl.record import model_team
    return model_team.so_far(live_answers, DATA_DIR if data_dir is None else Path(data_dir))


# ---------- step 11a: expected so far ----------

def season_so_far_key(data_dir: Path | None = None, variants_file: Path | None = None) -> str:
    """Changes with new results, player lists, deadline copies, saved or rebuilt files, or variants."""
    data_dir = DATA_DIR if data_dir is None else Path(data_dir)
    folders = [data_dir / d for d in ("daily", "deadlines", "gameweeks", "projections", "rebuilt")]
    return f"so_far-{fingerprint(folders + [VARIANTS_FILE if variants_file is None else Path(variants_file)])}"


def season_so_far(data_dir: Path | None = None, variants_file: Path | None = None) -> dict:
    """Step 11a's three tables (weeks, players, summary): expected so far against scored so far, this season."""
    from src.fpl.record import so_far
    return so_far.tables(DATA_DIR if data_dir is None else Path(data_dir),
                         VARIANTS_FILE if variants_file is None else Path(variants_file))


# ---------- step 11.1a: season points by part (step 11.1e's build-up and Minutes screens) ----------

def season_parts_key(data_dir: Path | None = None) -> str:
    """Changes with new results, deadline copies or player lists (step 2's results table reads them)."""
    data_dir = DATA_DIR if data_dir is None else Path(data_dir)
    return f"parts-{fingerprint([data_dir / d for d in ('daily', 'deadlines', 'gameweeks')])}"


def season_parts(data_dir: Path | None = None) -> dict:
    """Step 11.1a's tables, read once: "table" (one row per player per gameweek: the parts, fixtures and FPL's
    total), "season" (parts.season: the sums and the weeks) and "minutes" (step 2's minutes per player per gameweek).
    About 0.5 seconds; nothing is saved."""
    from src.fpl.record import parts
    p = parts.read(data_dir=DATA_DIR if data_dir is None else Path(data_dir))
    return {"table": p.table, "season": parts.season(given=p), "minutes": p.minutes}


# ---------- step 1.9: the score of FPL's price forecast ----------

def price_score_key(data_dir: Path | None = None) -> str:
    data_dir = DATA_DIR if data_dir is None else Path(data_dir)
    return f"prices-{fingerprint([data_dir / 'prices'])}"


def price_score(data_dir: Path | None = None):
    """Step 1.9's score (src.fpl.record.prices.score): per night, per likelihood and in total."""
    from src.fpl.record import prices
    return prices.score(DATA_DIR if data_dir is None else Path(data_dir))


# ---------- the age of the data and its warnings (risk R12) ----------

def data_status(data_dir: Path | None = None, now: pd.Timestamp | None = None,
                variants_file: Path | None = None) -> freshness.Status:
    """The header's data age and the warnings (freshness.py). Fast: it reads file headers and the deadline list.
    It does not use the model, so it works when the model fails."""
    data_dir = DATA_DIR if data_dir is None else Path(data_dir)
    now = freshness.utc_now() if now is None else now
    variant, start = "main", None
    try:
        main = next((v for v in variants(VARIANTS_FILE if variants_file is None else variants_file)
                     if v.get("role") == "main"), {})
        variant, start = main.get("name", "main"), main.get("start_gameweek")
    except (OSError, ValueError):
        pass  # the check then covers every gameweek of main
    try:
        gws, error = load.gameweeks(data_dir=data_dir), None
    except Exception as exc:  # shown in the warning
        gws, error = None, f"{type(exc).__name__}: {exc}"
    return freshness.check(data_dir, now, gws, variant, start, error)


# ---------- the spot check (risk R7) ----------

@dataclass
class SpotData:
    players: pd.DataFrame  # step 2: the newest player list
    teams: pd.DataFrame  # step 2
    fixtures: pd.DataFrame  # step 2: the newest fixture list
    gameweeks: pd.DataFrame  # step 2: gameweek, deadline_time
    last_gameweek: int | None  # the newest gameweek with saved results
    last_points: dict  # player_id -> FPL points in last_gameweek
    list_saved_at: pd.Timestamp | None
    played: set = field(default_factory=set)  # step 5.1: players with minutes this season


def spot_key(data_dir: Path | None = None) -> str:
    data_dir = DATA_DIR if data_dir is None else Path(data_dir)
    return f"spot-{fingerprint([data_dir / d for d in ('daily', 'deadlines', 'gameweeks')])}"


def spot_data(data_dir: Path | None = None) -> SpotData:
    """Step 2's tables for the spot check. No model: the check is about the saved data."""
    data_dir = DATA_DIR if data_dir is None else Path(data_dir)
    plist = newest_list(load.players(data_dir=data_dir))
    pg = load.player_gameweeks(data_dir=data_dir)
    last = updated_after(pg)
    pts = pg[pg["gameweek"] == last] if last is not None else pg.iloc[0:0]
    return SpotData(
        players=plist, teams=load.teams(data_dir=data_dir), fixtures=load.fixtures(data_dir=data_dir),
        gameweeks=load.gameweeks(data_dir=data_dir), last_gameweek=last,
        last_points={int(p): v for p, v in zip(pts["player_id"], pts["total_points"]) if pd.notna(p)},
        list_saved_at=plist["saved_at"].max() if len(plist) else None, played=played_ids(pg))


def played_ids(player_gameweeks: pd.DataFrame) -> set[int]:
    """Step 5.1: the players with minutes in this season's saved gameweeks (step 2)."""
    mins = player_gameweeks.dropna(subset=["player_id"]).groupby("player_id")["minutes"].sum()
    return {int(p) for p, m in mins.items() if m > 0}


# ---------- step 4.3: what explains the misses ----------

def misses_key(data_dir: Path | None = None) -> str:
    """Changes with new results, player lists, deadline copies, saved or rebuilt files, past seasons, the variants or
    the bar (step 4.3 reads them all)."""
    data_dir = DATA_DIR if data_dir is None else Path(data_dir)
    folders = [data_dir / d for d in ("daily", "deadlines", "gameweeks", "projections", "rebuilt", "past")]
    return f"misses-{fingerprint(folders + [VARIANTS_FILE, BAR_FILE])}"


def misses_data(data_dir: Path | None = None) -> dict:
    """Step 4.3's three tables (src.fpl.record.drivers): "table" (the list), "clubs" and "losses" (the bar's lost
    gameweeks), and "seconds" (each part's time). About 2 minutes: step 3d's back-test, then each deadline's stats.
    Nothing is saved."""
    from src.fpl.record import drivers
    inputs = drivers.read(data_dir=DATA_DIR if data_dir is None else Path(data_dir))
    return {"table": drivers.table(inputs=inputs), "clubs": drivers.clubs(inputs=inputs),
            "losses": drivers.bar_losses(inputs=inputs), "seconds": dict(inputs.seconds)}


# ---------- background work ----------

@dataclass
class Result:
    key: str
    value: object = None
    error: str | None = None
    seconds: float = 0.0


class Background:
    """Makes slow tables in a thread, once per key, and keeps the newest result per name.
    get() never waits, unless wait=True and there is no result yet. While a new key is made, get() gives the
    previous result (marked stale), so a page load does not wait."""

    def __init__(self):
        self._lock = threading.Lock()
        self._done: dict[str, Result] = {}
        self._running: dict[str, tuple[str, threading.Thread]] = {}

    def _work(self, name: str, key: str, fn):
        start = time.monotonic()
        try:
            res = Result(key, fn(), None)
        except Exception as exc:  # shown on the page as a plain message
            res = Result(key, None, f"{type(exc).__name__}: {exc}")
        res.seconds = time.monotonic() - start
        with self._lock:
            self._done[name] = res
            if self._running.get(name, ("", None))[0] == key:
                del self._running[name]

    def get(self, name: str, key: str, fn, wait: bool = False, fresh: bool = False) -> tuple[Result | None, bool]:
        """(the newest result, True if it is for an older key or a new one is being made).
        fresh: wait for the result of this key, also when an older one exists (step 6a: advice for another squad
        must never show)."""
        with self._lock:
            done = self._done.get(name)
            if done is not None and done.key == key:
                return done, False
            running = self._running.get(name)
            if running is None or running[0] != key:
                thread = threading.Thread(target=self._work, args=(name, key, fn), daemon=True,
                                          name=f"dashboard-{name}")
                self._running[name] = (key, thread)
                thread.start()
                running = self._running[name]
        if (done is None and wait) or fresh:
            running[1].join()
            with self._lock:
                done = self._done.get(name)
            return done, done is None or done.key != key
        return done, True

    def peek(self, name: str) -> Result | None:
        """The newest result of a name, made or not for the current key. Starts nothing (step 11c: the Player page
        reads the advice that Week made, and never runs the optimizer)."""
        with self._lock:
            return self._done.get(name)

    def busy(self, name: str) -> bool:
        with self._lock:
            return name in self._running
