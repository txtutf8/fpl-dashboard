"""Step 2: data loader. Turns the step 1 files in data/ into clean tables.

Every table function takes two optional arguments:
- as_of: a time (datetime, pandas Timestamp or ISO text; text or times with no zone are UTC).
  With as_of, a table holds only data that existed at that time. Later steps use it
  to test a model on the past without "seeing the future".
- data_dir: the data folder. Tests pass a folder with small fake files.

When does a piece of data "exist"? (the as_of rules)
- A daily file (players, fixtures or season): from its real save time, read from the gzip header.
  If the header has no time, or a time that is not on the file's day D: from D+1 00:00 UTC.
- A deadline snapshot: from its saved_at time (in meta.json).
- A match result (score, finished): from kickoff + 3 hours.
- A gameweek's player stats and its "finished" flag: from the next gameweek's deadline.
  For the last gameweek: from 1 day after its last kickoff. By then bonus points are final.
Club names, deadlines and the fixture list come from the newest file that existed at as_of.
If no file existed yet, they come from the oldest file. Results stay hidden by the rules above.

Rules from the step 2 contract:
- Price is in £m. Position is GK, DEF, MID or FWD.
- A double gameweek gives one row per player, with n_fixtures = 2 and summed stats.
- Missing values stay empty (NA). The loader never guesses a value.
- players.player_code is FPL's stable player code (step 2.1). Daily files from before step 2.1 have no code.
  Their rows get the code of the same player ID from a later list: a player's ID does not change within a season.
- players.penalties_order, corners_and_indirect_freekicks_order, direct_freekicks_order (step 1.6): FPL's order of
  set-piece takers in that list (1 = first choice). An order is news, so as_of applies. Lists from before step 1.6
  have none: those rows stay empty. The loader never fills an order from another list.
- chips (step 6b.1): FPL's chip windows (name, start, stop), from the newest deadline copy that existed at as_of. The
  daily season file does not hold them. If no copy existed yet: the oldest copy. No copy at all: an empty table.
- prices (step 1.9): FPL's price forecast, one row per player per saved hour file (data/prices/YYYY-MM-DD/HH.csv.gz).
  A file exists from its save time (the gzip header, the same as its fetched_at column). If the header has no time in
  the file's hour: from the end of the hour. price_files lists the files without reading them.

The step 2 contract allows only step 1 Outputs (files in data/), so this module imports
nothing from src.fpl.collect.
"""

from __future__ import annotations

import gzip
import json
import re
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[3] / "data"
RESULT_DELAY = pd.Timedelta(hours=3)
LAST_GW_DELAY = pd.Timedelta(days=1)
POSITIONS = {1: "GK", 2: "DEF", 3: "MID", 4: "FWD"}

# Output column -> (FPL stat name, kind). Kind "int" or "float".
GW_STATS = {
    "minutes": ("minutes", "int"),
    "starts": ("starts", "int"),
    "goals": ("goals_scored", "int"),
    "assists": ("assists", "int"),
    "own_goals": ("own_goals", "int"),
    "xg": ("expected_goals", "float"),
    "xa": ("expected_assists", "float"),
    "xgc": ("expected_goals_conceded", "float"),
    "clean_sheets": ("clean_sheets", "int"),
    "goals_conceded": ("goals_conceded", "int"),
    "cbit": ("clearances_blocks_interceptions", "int"),
    "recoveries": ("recoveries", "int"),
    "tackles": ("tackles", "int"),
    "defensive_contribution": ("defensive_contribution", "int"),
    "saves": ("saves", "int"),
    "penalties_saved": ("penalties_saved", "int"),
    "penalties_missed": ("penalties_missed", "int"),
    "yellow_cards": ("yellow_cards", "int"),
    "red_cards": ("red_cards", "int"),
    "bonus": ("bonus", "int"),
    "bps": ("bps", "int"),
    "total_points": ("total_points", "int"),
}

COLUMNS = {
    "teams": {"team_id": "Int64", "name": "string", "short_name": "string"},
    "gameweeks": {"gameweek": "Int64", "deadline_time": "datetime64[ns, UTC]", "finished": "boolean"},
    "fixtures": {
        "fixture_id": "Int64", "gameweek": "Int64", "kickoff_time": "datetime64[ns, UTC]",
        "home_team_id": "Int64", "away_team_id": "Int64", "home_goals": "Int64", "away_goals": "Int64",
        "finished": "boolean",
    },
    "players": {
        "date": "datetime64[ns]", "player_id": "Int64", "player_code": "Int64", "name": "string", "team_id": "Int64",
        "position": "string", "price": "float64", "status": "string", "chance_next": "Int64",
        "news": "string", "selected_pct": "float64", "ep_next": "float64",
        "penalties_order": "Int64", "corners_and_indirect_freekicks_order": "Int64", "direct_freekicks_order": "Int64",
        "saved_at": "datetime64[ns, UTC]", "source": "string",
    },
    "player_gameweeks": {
        "player_id": "Int64", "gameweek": "Int64", "team_id": "Int64", "n_fixtures": "Int64",
        **{col: ("Int64" if kind == "int" else "float64") for col, (_, kind) in GW_STATS.items()},
    },
    "chips": {"name": "string", "start": "Int64", "stop": "Int64"},  # step 6b.1
    "deadline_snapshots": {
        "gameweek": "Int64", "deadline_time": "datetime64[ns, UTC]",
        "saved_at": "datetime64[ns, UTC]", "path": "string",
    },
    "price_files": {
        "hour": "datetime64[ns, UTC]", "saved_at": "datetime64[ns, UTC]", "next_change": "datetime64[ns, UTC]",
        "path": "string",
    },
    "prices": {
        "hour": "datetime64[ns, UTC]", "saved_at": "datetime64[ns, UTC]", "next_change": "datetime64[ns, UTC]",
        "player_id": "Int64", "player_code": "Int64", "price": "float64",
        "price_change_percent": "float64", "price_change_hourly_rate": "float64",
        "locked_until": "datetime64[ns, UTC]", "calibrating": "boolean",
        "projected_percent_0": "float64", "likelihood_0": "Int64",
        "projected_percent_1": "float64", "likelihood_1": "Int64",
        "projected_percent_2": "float64", "likelihood_2": "Int64",
        "transfers_in_event": "Int64", "transfers_out_event": "Int64", "selected_pct": "float64",
        "forecast": "string",
    },
}
# Step 1.9: FPL changes prices once a night, at 00:00 UK time (00:00 UTC in winter, 23:00 UTC in summer). FPL's own
# settings agree: game_config.settings.price_change_deadlines in the GW13 deadline copy are 00:00 UTC (winter).
UK = "Europe/London"
RISE_AT = 100.0  # FPL's forecast for tonight (projected_percent_0) at or above this: a rise is expected
FALL_AT = -100.0  # ... at or below this: a fall is expected
FORECASTS = ("rise", "fall", "locked", "calibrating", "none")


# ---------- small helpers ----------

def _as_of(as_of) -> pd.Timestamp | None:
    if as_of is None:
        return None
    ts = pd.Timestamp(as_of)
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


def _utc(values) -> pd.Series:
    return pd.to_datetime(pd.Series(values, dtype="object"), utc=True)


def _frame(table: str, rows: list[dict] | pd.DataFrame) -> pd.DataFrame:
    """Build a table with the contract's columns, in order, with fixed types."""
    df = pd.DataFrame(rows)
    out = pd.DataFrame(index=df.index)
    for col, dtype in COLUMNS[table].items():
        values = df[col] if col in df else pd.Series(pd.NA, index=df.index, dtype="object")
        if dtype.startswith("datetime64[ns, UTC]"):
            out[col] = _utc(values.where(values.notna(), None)).astype(dtype)
        elif dtype == "datetime64[ns]":
            out[col] = pd.to_datetime(values).astype(dtype)
        elif dtype == "float64":
            out[col] = pd.to_numeric(values.astype("object").where(values.notna(), None)).astype(dtype)
        elif dtype == "Int64":
            out[col] = pd.to_numeric(values.astype("object").where(values.notna(), None)).astype("Int64")
        else:
            out[col] = values.astype("object").where(values.notna(), None).astype(dtype)
    return out.reset_index(drop=True)


def _gz_json(path: Path):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def _gzip_saved_at(path: Path) -> pd.Timestamp | None:
    """The save time in the gzip header, or None if the header has no time.
    Python's gzip module writes the current time there, and git keeps the bytes unchanged."""
    with open(path, "rb") as fh:
        head = fh.read(8)
    if len(head) < 8 or head[:2] != b"\x1f\x8b":
        return None
    seconds = int.from_bytes(head[4:8], "little")
    return pd.Timestamp(seconds, unit="s", tz="UTC") if seconds else None


def _daily_saved_at(path: Path) -> pd.Timestamp:
    """When a daily file (players, fixtures or season) for day D was saved: the time in its gzip header.
    If the header has no time, or a time that is not on day D, use D+1 00:00 UTC (the safe end of the day)."""
    day = pd.Timestamp(path.name[:10], tz="UTC")
    saved = _gzip_saved_at(path)
    return saved if saved is not None and day <= saved < day + pd.Timedelta(days=1) else day + pd.Timedelta(days=1)


def _snapshot_dirs(data_dir: Path) -> list[tuple[pd.Timestamp, Path, dict]]:
    """Complete deadline snapshots: (saved_at, folder, meta), oldest first."""
    folder = data_dir / "deadlines"
    out = []
    for d in sorted(folder.glob("gw*")) if folder.exists() else []:
        meta_path = d / "meta.json"
        if meta_path.exists() and (d / "bootstrap.json.gz").exists() and (d / "fixtures.json.gz").exists():
            meta = json.loads(meta_path.read_text())
            out.append((_as_of(meta["saved_at"]), d, meta))
    return sorted(out, key=lambda x: x[0])


def _sources(data_dir: Path, kind: str) -> list[tuple[pd.Timestamp, Path]]:
    """Every file that holds 'season' (clubs, gameweeks) or 'fixtures' data, oldest first."""
    daily = data_dir / "daily"
    pattern = "????-??-??-season.json.gz" if kind == "season" else "????-??-??-fixtures.json.gz"
    out = [(_daily_saved_at(p), p) for p in daily.glob(pattern)] if daily.exists() else []
    name = "bootstrap.json.gz" if kind == "season" else "fixtures.json.gz"
    out += [(stamp, d / name) for stamp, d, _ in _snapshot_dirs(data_dir)]
    return sorted(out, key=lambda x: x[0])


def _pick(data_dir: Path, kind: str, as_of: pd.Timestamp | None):
    """The newest file that existed at as_of. If none existed yet, the oldest file."""
    sources = _sources(data_dir, kind)
    if not sources:
        raise FileNotFoundError(f"No {kind} file in {data_dir}. Step 1 saves one each day.")
    if as_of is not None:
        known = [s for s in sources if s[0] <= as_of]
        path = known[-1][1] if known else sources[0][1]
    else:
        path = sources[-1][1]
    return _gz_json(path)


# ---------- tables ----------

def teams(as_of=None, data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """One row per club: team_id, name, short_name."""
    season = _pick(data_dir, "season", _as_of(as_of))
    rows = [{"team_id": t["id"], "name": t.get("name"), "short_name": t.get("short_name")}
            for t in season.get("teams") or []]
    return _frame("teams", rows)


def _raw_fixtures(data_dir: Path, as_of: pd.Timestamp | None) -> pd.DataFrame:
    rows = []
    for f in _pick(data_dir, "fixtures", as_of):
        rows.append({
            "fixture_id": f["id"], "gameweek": f.get("event"), "kickoff_time": f.get("kickoff_time"),
            "home_team_id": f.get("team_h"), "away_team_id": f.get("team_a"),
            "home_goals": f.get("team_h_score"), "away_goals": f.get("team_a_score"),
            "finished": bool(f.get("finished")),
        })
    return _frame("fixtures", rows)


def fixtures(as_of=None, data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """One row per match. With as_of, a score shows only from kickoff + 3 hours."""
    as_of = _as_of(as_of)
    df = _raw_fixtures(data_dir, as_of)
    if as_of is not None:
        known = df["finished"] & (df["kickoff_time"] + RESULT_DELAY <= as_of).fillna(False)
        df.loc[~known, ["home_goals", "away_goals"]] = pd.NA
        df["finished"] = known.astype("boolean")
    return df.sort_values(["kickoff_time", "fixture_id"], na_position="last").reset_index(drop=True)


def _known_from(gws: pd.DataFrame, fx: pd.DataFrame) -> pd.Series:
    """The time from which each gameweek's results count as known."""
    next_deadline = gws["deadline_time"].shift(-1)
    last_kickoff = fx.groupby("gameweek")["kickoff_time"].max()
    fallback = gws["gameweek"].map(last_kickoff).astype("datetime64[ns, UTC]") + LAST_GW_DELAY
    return next_deadline.fillna(fallback)


def gameweeks(as_of=None, data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """One row per gameweek: gameweek, deadline_time, finished.
    With as_of, a gameweek is finished only from the next gameweek's deadline."""
    as_of = _as_of(as_of)
    season = _pick(data_dir, "season", as_of)
    rows = [{"gameweek": e["id"], "deadline_time": e.get("deadline_time"), "finished": bool(e.get("finished"))}
            for e in season.get("events") or []]
    df = _frame("gameweeks", rows).sort_values("gameweek").reset_index(drop=True)
    if as_of is not None:
        known = _known_from(df, _raw_fixtures(data_dir, as_of)) <= as_of
        df["finished"] = (df["finished"] & known.fillna(False)).astype("boolean")
    return df


def deadline(gameweek: int, data_dir: Path = DATA_DIR) -> pd.Timestamp:
    """The deadline of one gameweek. Use it as as_of: as_of=deadline(9) gives data up to GW8."""
    gws = gameweeks(data_dir=data_dir).set_index("gameweek")
    if gameweek not in gws.index:
        raise KeyError(f"No gameweek {gameweek} in the season file.")
    return gws.at[gameweek, "deadline_time"]


PLAYER_FIELDS = {  # output column -> FPL field
    "player_id": "id", "player_code": "code", "name": "web_name", "team_id": "team", "element_type": "element_type",
    "now_cost": "now_cost", "status": "status", "chance_next": "chance_of_playing_next_round",
    "news": "news", "selected_pct": "selected_by_percent", "ep_next": "ep_next",
    # step 1.6: FPL's order of set-piece takers at his club (1 = first choice). Empty in lists from before step 1.6.
    "penalties_order": "penalties_order",
    "corners_and_indirect_freekicks_order": "corners_and_indirect_freekicks_order",
    "direct_freekicks_order": "direct_freekicks_order",
}


def _player_rows(raw: pd.DataFrame, day: str, saved_at: pd.Timestamp, source: str) -> pd.DataFrame:
    """Turn FPL player fields (from a daily CSV or a deadline snapshot) into players rows."""
    raw = raw.reindex(columns=list(PLAYER_FIELDS.values()))
    raw = raw.astype("object").where(raw.notna() & (raw.astype("object") != ""), None)  # "" counts as empty
    return pd.DataFrame({
        "date": day,
        **{col: raw[field] for col, field in PLAYER_FIELDS.items() if col not in ("element_type", "now_cost")},
        "position": pd.to_numeric(raw["element_type"]).map(POSITIONS),
        "price": pd.to_numeric(raw["now_cost"]) / 10,
        "saved_at": saved_at,
        "source": source,
    })


def _player_sources(data_dir: Path) -> list[tuple[pd.Timestamp, str, Path]]:
    """Every saved player list: (saved_at, source, path), oldest first.
    source is "daily" for a daily file and "deadline" for a deadline snapshot."""
    folder = data_dir / "daily"
    out = [(_daily_saved_at(p), "daily", p) for p in folder.glob("????-??-??.csv.gz")] if folder.exists() else []
    out += [(stamp, "deadline", d) for stamp, d, _ in _snapshot_dirs(data_dir)]
    return sorted(out, key=lambda x: (x[0], x[1]))


def _read_player_list(source: str, path: Path) -> pd.DataFrame:
    """The raw FPL player fields of one saved player list (a daily CSV or a deadline snapshot)."""
    if source == "daily":
        return pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])
    return pd.DataFrame(_gz_json(path / "bootstrap.json.gz").get("elements") or [])


def _codes_by_id(sources: list[tuple[pd.Timestamp, str, Path]], wanted: set[int]) -> dict[int, int]:
    """player_id -> player_code for the wanted IDs, from the saved player lists that have a code.
    A player's ID does not change within a season, so any list of the season gives his code.
    The lists are read oldest first. The search stops when every wanted ID has a code.
    The time limit (as_of) does not apply: the code is a fixed label, not news. FPL had it from the start."""
    found: dict[int, int] = {}
    for _, source, path in sources:
        raw = _read_player_list(source, path)
        if "code" not in raw or "id" not in raw:
            continue
        pairs = raw[["id", "code"]].dropna()  # the CSV reader already turns "" into empty
        for pid, code in zip(pd.to_numeric(pairs["id"]).astype(int), pd.to_numeric(pairs["code"]).astype(int)):
            if pid in wanted:
                found.setdefault(pid, code)
        if wanted <= found.keys():
            break
    return found


def players(as_of=None, data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """One row per player per saved player list: the daily files and the deadline snapshots.
    saved_at is the real save time. source is "daily" or "deadline". date is the UTC day of the list.
    On a deadline day a player can have two rows: use saved_at to pick one.
    chance_next stays empty when FPL gives no chance (FPL leaves it empty for fit players).
    player_code: FPL's stable player code. Use it to join this season to past seasons (step 2b).
    A row from a list with no code (a daily file from before step 2.1) gets the code of its player ID
    from another list of the season. If no list gives one, it stays empty.
    The three set-piece orders (step 1.6) come from the row's own list only. Empty when FPL gives none,
    and in lists from before step 1.6."""
    as_of = _as_of(as_of)
    sources = _player_sources(data_dir)
    parts = []
    for saved_at, source, path in sources:
        if as_of is not None and saved_at > as_of:
            continue
        day = path.name[:10] if source == "daily" else saved_at.strftime("%Y-%m-%d")
        parts.append(_player_rows(_read_player_list(source, path), day, saved_at, source))
    rows = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    if len(rows):
        code = pd.to_numeric(rows["player_code"])
        pid = pd.to_numeric(rows["player_id"])
        wanted = set(pid[code.isna()].dropna().astype(int))
        if wanted:
            code = code.fillna(pid.map(_codes_by_id(sources, wanted)))
        rows["player_code"] = code
    df = _frame("players", rows)
    return df.sort_values(["saved_at", "source", "player_id"]).reset_index(drop=True)


def _team_candidates(data_dir: Path) -> dict[int, set[int]]:
    """Every club that each player belonged to in any saved player list (daily or deadline)."""
    p = players(data_dir=data_dir).dropna(subset=["player_id", "team_id"])
    return {int(pid): set(teams.astype(int)) for pid, teams in p.groupby("player_id")["team_id"]}


def _fixture_sides(raw_fixtures: list[dict]) -> tuple[dict[int, tuple], dict[tuple, int]]:
    """Fixture id -> (home, away), and (fixture id, player id) -> club, from the match stats.
    A player appears in the match stats (for example bps) only if he played."""
    teams_by_fixture, side = {}, {}
    for f in raw_fixtures:
        teams_by_fixture[f["id"]] = (f.get("team_h"), f.get("team_a"))
        for stat in f.get("stats") or []:
            for key, team in (("h", f.get("team_h")), ("a", f.get("team_a"))):
                for item in stat.get(key) or []:
                    side[(f["id"], item["element"])] = team
    return teams_by_fixture, side


def _player_team(pid: int, fixture_ids: list[int], teams_by_fixture, side, candidates) -> int | None:
    """The player's club in a gameweek, or None if the files do not prove it.
    1. He played: the match stats give his side.
    2. He did not play: a club that he belonged to in a saved player list, and that
       played in every one of his fixtures. If no club, or two clubs, match: None."""
    for fid in fixture_ids:
        if (fid, pid) in side:
            return side[(fid, pid)]
    if not fixture_ids:
        return None
    possible = set(candidates.get(pid, set()))
    for fid in fixture_ids:
        possible &= set(teams_by_fixture.get(fid, ()))
    return possible.pop() if len(possible) == 1 else None


def _gw_files(data_dir: Path) -> list[tuple[int, Path]]:
    folder = data_dir / "gameweeks"
    files = sorted(folder.glob("gw*.json.gz")) if folder.exists() else []
    return [(int(re.search(r"gw(\d+)", p.name).group(1)), p) for p in files]


def player_gameweeks(as_of=None, data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """One row per player per gameweek. A double gameweek gives one row with summed stats.
    With as_of, a gameweek shows only from the next gameweek's deadline."""
    as_of = _as_of(as_of)
    files = _gw_files(data_dir)
    if as_of is not None:
        gws = gameweeks(as_of, data_dir)
        known = set(gws.loc[gws["finished"].fillna(False), "gameweek"].astype(int))
        files = [(gw, p) for gw, p in files if gw in known]
    rows = []
    if files:
        teams_by_fixture, side = _fixture_sides(_pick(data_dir, "fixtures", None))
        candidates = _team_candidates(data_dir)
    for gw, path in files:
        for el in _gz_json(path).get("elements", []):
            stats = el.get("stats") or {}
            fixture_ids = sorted({x["fixture"] for x in el.get("explain") or [] if "fixture" in x})
            row = {
                "player_id": el["id"], "gameweek": gw, "n_fixtures": len(fixture_ids),
                "team_id": _player_team(el["id"], fixture_ids, teams_by_fixture, side, candidates),
            }
            for col, (key, _) in GW_STATS.items():
                row[col] = stats.get(key)
            rows.append(row)
    df = _frame("player_gameweeks", rows)
    return df.sort_values(["gameweek", "player_id"]).reset_index(drop=True)


def deadline_snapshots(as_of=None, data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """One row per saved deadline snapshot: gameweek, deadline_time, saved_at, path (the folder)."""
    as_of = _as_of(as_of)
    rows = [{"gameweek": meta["gameweek"], "deadline_time": meta["deadline_time"],
             "saved_at": meta["saved_at"], "path": str(d)}
            for stamp, d, meta in _snapshot_dirs(data_dir) if as_of is None or stamp <= as_of]
    return _frame("deadline_snapshots", rows).sort_values("gameweek").reset_index(drop=True)


def chips(as_of=None, data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """Step 6b.1: FPL's chip windows: one row per chip and set. name: FPL's name (wildcard, freehit, bboost, 3xc);
    start and stop: its first and last gameweek. From the newest deadline copy that existed at as_of (bootstrap's
    `chips`: start_event, stop_event). If none existed yet: the oldest copy. No copy: an empty table.
    The windows are FPL's data, not the code's: 2027/28 can change them."""
    as_of = _as_of(as_of)
    snaps = _snapshot_dirs(data_dir)
    known = [x for x in snaps if as_of is None or x[0] <= as_of] or snaps[:1]
    for _, d, _ in reversed(known):
        rows = [{"name": c.get("name"), "start": c.get("start_event"), "stop": c.get("stop_event")}
                for c in _gz_json(d / "bootstrap.json.gz").get("chips") or [] if isinstance(c, dict) and c.get("name")]
        if rows:
            return _frame("chips", rows)
    return _frame("chips", [])


# ---------- step 1.9: FPL's price forecast ----------

def next_price_change(when) -> pd.Timestamp:
    """The first UK midnight after a time, in UTC: the night that FPL's forecast for tonight (offset 0) is about.
    00:00 UTC in winter, 23:00 UTC the day before in summer."""
    day = _as_of(when).tz_convert(UK).date() + pd.Timedelta(days=1)  # a time at 00:00 itself: the next night
    return pd.Timestamp(day, tz=UK).tz_convert("UTC")


def _price_hour(path: Path) -> pd.Timestamp | None:
    """The UTC hour of a price file from its path (data/prices/YYYY-MM-DD/HH.csv.gz), or None for another name."""
    m = re.fullmatch(r"(\d{2})\.csv\.gz", path.name)
    if not m or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", path.parent.name) or int(m.group(1)) > 23:
        return None
    try:
        return pd.Timestamp(f"{path.parent.name} {m.group(1)}:00", tz="UTC")
    except ValueError:
        return None


def price_files(as_of=None, data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """One row per saved price file, oldest first: hour (UTC), saved_at, next_change, path. Reads only file headers.
    saved_at: the save time in the gzip header (the collector writes its fetched_at there). If the header has no
    time in the file's hour: the end of the hour. next_change: the UK midnight that the file's forecast is about."""
    as_of = _as_of(as_of)
    folder = data_dir / "prices"
    rows = []
    for path in sorted(folder.glob("????-??-??/??.csv.gz")) if folder.exists() else []:
        hour = _price_hour(path)
        if hour is None:
            continue
        saved = _gzip_saved_at(path)
        saved = saved if saved is not None and hour <= saved < hour + pd.Timedelta(hours=1) \
            else hour + pd.Timedelta(hours=1)
        if as_of is None or saved <= as_of:
            rows.append({"hour": hour, "saved_at": saved, "next_change": next_price_change(saved), "path": str(path)})
    return _frame("price_files", rows).sort_values("hour").reset_index(drop=True)


PRICE_COLUMNS = {  # output column -> column of the saved file
    "player_id": "player_id", "player_code": "code", "price_change_percent": "price_change_percent",
    "price_change_hourly_rate": "price_change_hourly_rate", "locked_until": "price_change_locked_until",
    "projected_percent_0": "projected_percent_0", "likelihood_0": "likelihood_0",
    "projected_percent_1": "projected_percent_1", "likelihood_1": "likelihood_1",
    "projected_percent_2": "projected_percent_2", "likelihood_2": "likelihood_2",
    "transfers_in_event": "transfers_in_event", "transfers_out_event": "transfers_out_event",
    "selected_pct": "selected_by_percent",
}


def forecast(table: pd.DataFrame) -> pd.Series:
    """Step 1.9: one rule for the page and the score. What FPL's forecast says about the night in next_change:
    "locked" (locked until after that night: he cannot change), "calibrating" (FPL's forecast is not ready),
    "rise" (tonight's projection 100% or more), "fall" (-100% or less), else "none"."""
    pct = pd.to_numeric(table["projected_percent_0"], errors="coerce")
    locked = (table["locked_until"] > table["next_change"]).fillna(False).astype(bool)
    calibrating = table["calibrating"].fillna(False).astype(bool)
    out = pd.Series("none", index=table.index, dtype="object")
    out[(pct >= RISE_AT).fillna(False).astype(bool)] = "rise"
    out[(pct <= FALL_AT).fillna(False).astype(bool)] = "fall"
    out[calibrating] = "calibrating"
    out[locked] = "locked"
    return out.astype("string")


def _price_rows(path: Path, hour, saved_at, next_change) -> pd.DataFrame:
    raw = pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])
    raw = raw.reindex(columns=sorted(set(PRICE_COLUMNS.values()) | {"now_cost", "price_change_calibrating"}))
    calibrating = raw["price_change_calibrating"].str.strip().str.lower().map({"true": True, "false": False})
    # FPL writes lock times with and without microseconds ("...05.066958Z", "...05Z"): read each as ISO 8601.
    locked = pd.to_datetime(raw["price_change_locked_until"], utc=True, format="ISO8601", errors="coerce")
    return pd.DataFrame({
        "hour": hour, "saved_at": saved_at, "next_change": next_change,
        **{col: raw[field] for col, field in PRICE_COLUMNS.items() if col != "locked_until"},
        "locked_until": locked,
        "price": pd.to_numeric(raw["now_cost"]) / 10,
        "calibrating": calibrating,
    })


def prices(as_of=None, data_dir: Path = DATA_DIR, hours=None) -> pd.DataFrame:
    """Step 1.9: one row per player per saved price file (FPL's hourly price forecast), oldest hour first.
    price in £m. price_change_percent: progress to the next change now. projected_percent_k and likelihood_k: FPL's
    forecast for the night k after the next change (0 = tonight). locked_until: no change before this time.
    calibrating: FPL's forecast is not ready. forecast: the rule in forecast(). A field FPL dropped stays empty.
    hours: read only the files of these UTC hours (for example the newest one). The others are not read."""
    files = price_files(as_of, data_dir)
    if hours is not None:
        wanted = {_as_of(h) for h in ([hours] if not isinstance(hours, (list, tuple, set, pd.Series, pd.Index))
                                      else hours)}
        files = files[files["hour"].isin(wanted)]
    parts = [_price_rows(Path(r.path), r.hour, r.saved_at, r.next_change) for r in files.itertuples()]
    rows = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    df = _frame("prices", rows)
    df["forecast"] = forecast(df)
    return df.sort_values(["hour", "player_id"]).reset_index(drop=True)


def load_all(as_of=None, data_dir: Path = DATA_DIR) -> dict[str, pd.DataFrame]:
    """The six tables of step 2 in one dict, keyed by table name. Step 1.9's prices table is not in it: by the
    season's end it holds about 7,000 hour files. Use prices() and price_files()."""
    return {
        "teams": teams(as_of, data_dir),
        "gameweeks": gameweeks(as_of, data_dir),
        "fixtures": fixtures(as_of, data_dir),
        "players": players(as_of, data_dir),
        "player_gameweeks": player_gameweeks(as_of, data_dir),
        "deadline_snapshots": deadline_snapshots(as_of, data_dir),
    }
