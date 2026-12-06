"""Step 4.4: the match rows that the five stats read. The step file is docs/steps/step-4.4-own-stats.md.

One row per player per gameweek with a match, for one season, as known at as_of:
- This season: step 2's tables (src.fpl.load). A past season: step 2b's tables (src.fpl.past). Both with as_of.
- A gameweek with one match for the player is one match. Its fixture, opponent and score come from the fixtures table:
  the one match of his club in that gameweek. A double gameweek stays one row with n_fixtures = 2 and no fixture:
  step 2 and step 2b sum both matches, and this season's results files give xG only per gameweek. The stats that need
  one match leave it out (the rule of step 3d's scoring test: "use single matches only").
- Threat and creativity are not in step 2's or step 2b's tables. They come from the saved source files of the same
  rows: this season's results files (data/gameweeks/gwNN.json.gz, `stats`) and step 2b's saved season file
  (data/past/<season>/merged_gw.csv.gz). Only rows that the table holds at as_of get them (a left join on player and
  gameweek), so a later gameweek never shows. Step 11.1a reads the results files the same way. The loader and the
  past-season code are on the hourly jobs' path, so this step does not change them.
  The check proves the join: the source file's minutes equal the table's minutes in every row.
- Position and player code are fixed labels within a season (FPL does not change them), so they come from every
  saved list, with no time limit. The model reads them the same way (step 3c's player_positions).
- Current club: his club in the newest player list at as_of (step 2's players; step 2b's past_players). With no list
  at as_of (this season before 28 Nov 2026, the first daily file): the club of his newest match with minutes.
- Defensive actions: CBIT (clearances, blocks, interceptions and tackles) for defenders; CBIRT (also recoveries) for
  midfielders and forwards, as in step 3c. Goalkeepers have none (FPL gives them no defensive points).

Nothing is saved. Sphere 3 (tracking): it imports step 2 and step 2b only.
"""

from __future__ import annotations

import gzip
import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load, past

DATA_DIR = load.DATA_DIR
STATS = ("minutes", "starts", "goals", "assists", "own_goals", "xg", "xa", "xgc", "clean_sheets", "goals_conceded",
         "cbit", "recoveries", "tackles", "defensive_contribution", "saves", "penalties_saved", "penalties_missed",
         "yellow_cards", "red_cards", "bonus", "bps", "total_points")
RAW = ("threat", "creativity")  # from the saved source files, not step 2's tables
OUTFIELD = ("DEF", "MID", "FWD")

ROW_COLUMNS = {
    "season": "string", "player_id": "int64", "player_code": "Int64", "gameweek": "int64", "n_fixtures": "int64",
    "team_id": "Int64", "club": "string", "current_club": "string", "position": "string",
    "fixture_id": "Int64", "kickoff_time": "datetime64[ns, UTC]", "opponent_id": "Int64", "opponent": "string",
    "home": "boolean", "team_goals": "Int64", "opponent_goals": "Int64",
    **{c: "float64" for c in STATS}, **{c: "float64" for c in RAW}, "defensive_actions": "float64",
}


@dataclass
class Source:
    """One season's match rows at as_of, and what the read found (for the check).
    notes: rows (all), single (one match in the gameweek), double (n_fixtures 2), no_fixture (one match, but the
    fixtures table does not give exactly one match of his club), raw_missing (no threat or creativity in the source
    file), minutes_differ (the source file's minutes differ from the table's), fields (the stats a season lacks)."""
    season: str
    as_of: pd.Timestamp | None
    rows: pd.DataFrame
    this_season: bool
    data_dir: Path = DATA_DIR
    notes: dict = field(default_factory=dict)
    cache: dict = field(default_factory=dict)  # tables made from this read (step 4.4's match_stats)


# ---------- seasons ----------

def season_name(gameweeks: pd.DataFrame) -> str | None:
    """This season's name, for example "2026-27": the season starts in the year of the GW1 deadline (August).
    The same rule as steps 3a and 3c, written here: this step imports no model code."""
    first = gameweeks["deadline_time"].dropna().min() if len(gameweeks) else pd.NaT
    if pd.isna(first):
        return None
    year = first.year if first.month >= 7 else first.year - 1
    return f"{year}-{str(year + 1)[2:]}"


def this_season(data_dir: Path = DATA_DIR) -> str | None:
    """The name of the season in step 1's files, or None if there are none."""
    try:
        return season_name(load.gameweeks(data_dir=data_dir))
    except (FileNotFoundError, StopIteration, ValueError, KeyError, IndexError):
        return None


def seasons(data_dir: Path = DATA_DIR) -> list[str]:
    """Every season with data: the saved past seasons (step 2b), oldest first, then this season (step 2)."""
    out = list(past.saved_seasons(data_dir))
    now = this_season(data_dir)
    if now and now not in out:
        out.append(now)
    return out


def _as_of(as_of) -> pd.Timestamp | None:
    if as_of is None:
        return None
    ts = pd.Timestamp(as_of)
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


# ---------- the saved source files (threat and creativity) ----------

def _stamp(path: Path) -> tuple:
    s = path.stat()
    return (s.st_size, s.st_mtime_ns)


@lru_cache(maxsize=64)
def _results_file(path: str, stamp: tuple) -> pd.DataFrame:
    """One results file (step 1): player_id, raw_minutes, threat, creativity. FPL writes threat as text ("12.0")."""
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        elements = json.load(fh).get("elements") or []
    rows = [{"player_id": el.get("id"), "raw_minutes": (el.get("stats") or {}).get("minutes"),
             **{c: (el.get("stats") or {}).get(c) for c in RAW}} for el in elements]
    out = pd.DataFrame(rows, columns=["player_id", "raw_minutes", *RAW])
    return out.apply(pd.to_numeric, errors="coerce")


@lru_cache(maxsize=8)
def _merged_file(path: str, stamp: tuple) -> pd.DataFrame:
    """Step 2b's saved season file: one row per player per match. Exact copies are removed first, as step 2b does.
    Returns player_id, fixture_id, round, raw_minutes, threat, creativity."""
    with gzip.open(path, "rt", encoding="utf-8", newline="") as fh:
        raw = pd.read_csv(fh, low_memory=False).drop_duplicates()

    def col(name):
        return pd.to_numeric(raw[name], errors="coerce") if name in raw else pd.Series(np.nan, index=raw.index)
    return pd.DataFrame({"player_id": col("element"), "fixture_id": col("fixture"), "round": col("round"),
                         "raw_minutes": col("minutes"), **{c: col(c) for c in RAW}})


def _raw_this_season(rows: pd.DataFrame, data_dir: Path) -> pd.DataFrame:
    """player_id, gameweek, raw_minutes, threat, creativity for the gameweeks in rows (from the results files)."""
    parts = []
    for gw in sorted(rows["gameweek"].unique()):
        path = Path(data_dir) / "gameweeks" / f"gw{int(gw):02d}.json.gz"
        if path.exists():
            parts.append(_results_file(str(path), _stamp(path)).assign(gameweek=int(gw)))
    if not parts:
        return pd.DataFrame(columns=["player_id", "gameweek", "raw_minutes", *RAW])
    out = pd.concat(parts, ignore_index=True).dropna(subset=["player_id"])
    return out.drop_duplicates(["player_id", "gameweek"], keep="first")


def _raw_past(season: str, data_dir: Path) -> pd.DataFrame:
    """player_id, gameweek, raw_minutes, threat, creativity for a past season, summed per gameweek (as step 2b sums).
    A match's gameweek is its fixture's gameweek in step 2b's fixtures table; else FPL's round (step 2b's rule)."""
    path = Path(data_dir) / "past" / season / "merged_gw.csv.gz"
    if not path.exists():
        return pd.DataFrame(columns=["player_id", "gameweek", "raw_minutes", *RAW])
    raw = _merged_file(str(path), _stamp(path))
    fx = past.fixtures(season, data_dir=data_dir)
    gw_of = dict(zip(fx["fixture_id"].astype("float64"), fx["gameweek"].astype("float64")))
    gameweek = raw["fixture_id"].map(gw_of).fillna(raw["round"])
    raw = raw.assign(gameweek=gameweek).dropna(subset=["player_id", "gameweek"])
    out = raw.groupby(["player_id", "gameweek"])[["raw_minutes", *RAW]].sum(min_count=1).reset_index()
    return out.astype({"player_id": "int64", "gameweek": "int64"})


# ---------- fixed labels and the current club ----------

def _text(values: pd.Series, name_of) -> pd.Series:
    """A text column (club names) from a column of IDs. Always text: with no name at all (no player list at as_of),
    pandas would type an empty map as a number, and the fallback names could not go in."""
    return pd.Series([name_of(v) for v in values], index=values.index, dtype="object")


def _newest(df: pd.DataFrame, order: list[str], key: str, value: str) -> dict:
    df = df.dropna(subset=[key, value]).sort_values(order, kind="stable")
    return dict(zip(df[key].astype(int), df[value]))


def _labels_this_season(data_dir: Path, as_of) -> tuple[dict, dict, dict]:
    """player_id -> position and player code (every list: fixed labels), and -> current club id (lists at as_of)."""
    lists = load.players(data_dir=data_dir)
    position = _newest(lists, ["saved_at"], "player_id", "position")
    code = _newest(lists, ["saved_at"], "player_id", "player_code")
    at = lists if as_of is None else lists[lists["saved_at"] <= as_of]
    club = _newest(at, ["saved_at"], "player_id", "team_id")
    return position, code, club


def _labels_past(season: str, data_dir: Path, as_of) -> tuple[dict, dict, dict]:
    """The same for a past season, from step 2b's past_players. The current club is a club name there."""
    lists = past.players(season, data_dir=data_dir)
    position = _newest(lists, ["gameweek"], "player_id", "position")
    code = _newest(lists, ["gameweek"], "player_id", "player_code")
    at = past.players(season, as_of, data_dir) if as_of is not None else lists
    club = _newest(at, ["gameweek"], "player_id", "club")
    return position, code, club


# ---------- the sides of each match ----------

def sides(fixtures: pd.DataFrame) -> pd.DataFrame:
    """Two rows per match, one per club: fixture_id, gameweek, kickoff_time, team_id, opponent_id, home, team_goals,
    opponent_goals. A score shows only when the fixtures table shows it (as_of: from kickoff + 3 hours)."""
    fx = fixtures.dropna(subset=["home_team_id", "away_team_id", "gameweek"])
    home = pd.DataFrame({"fixture_id": fx["fixture_id"], "gameweek": fx["gameweek"], "kickoff_time": fx["kickoff_time"],
                         "team_id": fx["home_team_id"], "opponent_id": fx["away_team_id"], "home": True,
                         "team_goals": fx["home_goals"], "opponent_goals": fx["away_goals"]})
    away = pd.DataFrame({"fixture_id": fx["fixture_id"], "gameweek": fx["gameweek"], "kickoff_time": fx["kickoff_time"],
                         "team_id": fx["away_team_id"], "opponent_id": fx["home_team_id"], "home": False,
                         "team_goals": fx["away_goals"], "opponent_goals": fx["home_goals"]})
    out = pd.concat([home, away], ignore_index=True)
    return out.astype({"gameweek": "int64", "team_id": "int64", "opponent_id": "int64"})


def defensive_actions(position: pd.Series, cbit, tackles, recoveries) -> pd.Series:
    """CBIT for defenders, CBIRT for midfielders and forwards (step 3c), empty for goalkeepers and missing stats.
    FPL's `clearances_blocks_interceptions` is CBI: tackles are added here, and recoveries for MID and FWD."""
    pos = position.astype("object")
    cbit_total = pd.Series(cbit, index=position.index) + pd.Series(tackles, index=position.index)
    cbirt = cbit_total + pd.Series(recoveries, index=position.index)
    out = pd.Series(np.nan, index=position.index, dtype="float64")
    out[pos.eq("DEF").fillna(False).to_numpy()] = cbit_total[pos.eq("DEF").fillna(False).to_numpy()]
    att = pos.isin(["MID", "FWD"]).fillna(False).to_numpy()
    out[att] = cbirt[att]
    return out


# ---------- the read ----------

def read(as_of=None, season: str | None = None, data_dir: Path = DATA_DIR) -> Source:
    """One season's match rows at as_of. season: None or this season's name = this season (step 2); a saved past
    season (for example "2025-26") = step 2b. Raises FileNotFoundError for a season with no data."""
    as_of = _as_of(as_of)
    data_dir = Path(data_dir)
    now = this_season(data_dir)
    saved = past.saved_seasons(data_dir)
    if season is None or (season == now and season not in saved):
        if now is None:
            raise FileNotFoundError(f"No season in {data_dir}: step 1 has saved no season file yet.")
        return _read_this_season(now, as_of, data_dir)
    if season not in saved:
        raise FileNotFoundError(f"Season {season} has no data. Seasons: {', '.join(seasons(data_dir)) or 'none'}.")
    return _read_past(season, as_of, data_dir)


def _read_this_season(season: str, as_of, data_dir: Path) -> Source:
    pg = load.player_gameweeks(as_of, data_dir)
    pg = pg[pg["n_fixtures"].fillna(0) >= 1].copy()
    teams = load.teams(as_of, data_dir)
    names = {int(t): str(n) for t, n in zip(teams["team_id"], teams["name"]) if pd.notna(t) and pd.notna(n)}
    position, code, club_id = _labels_this_season(data_dir, as_of)
    pg["season"] = season
    pg["player_code"] = pg["player_id"].map(lambda p: code.get(int(p)))
    pg["club"] = _text(pg["team_id"], lambda t: names.get(int(t)) if pd.notna(t) else None)
    pg["current_club"] = _text(pg["player_id"], lambda p: names.get(int(club_id[int(p)])) if int(p) in club_id else None)
    raw = _raw_this_season(pg, data_dir)
    return _finish(season, as_of, pg, position, load.fixtures(as_of, data_dir), names, raw, True, data_dir)


def _read_past(season: str, as_of, data_dir: Path) -> Source:
    pg = past.player_gameweeks(season, as_of, data_dir).copy()
    teams = past.teams(season, data_dir=data_dir)
    names = {int(t): str(n) for t, n in zip(teams["team_id"], teams["club"]) if pd.notna(t) and pd.notna(n)}
    position, _, club_name = _labels_past(season, data_dir, as_of)
    pg["club"] = _text(pg["team_id"], lambda t: names.get(int(t)) if pd.notna(t) else None)
    pg["current_club"] = _text(pg["player_id"], lambda p: club_name.get(int(p)))
    raw = _raw_past(season, data_dir)
    return _finish(season, as_of, pg, position, past.fixtures(season, as_of, data_dir), names, raw, False, data_dir)


def _finish(season: str, as_of, pg: pd.DataFrame, position: dict, fixtures: pd.DataFrame, names: dict,
            raw: pd.DataFrame, this: bool, data_dir: Path) -> Source:
    """The common part: position, the one match of a single-match gameweek, the source file's fields, the
    current club's fallback and the defensive actions."""
    rows = pg.reset_index(drop=True)
    rows["player_id"] = rows["player_id"].astype("int64")
    rows["gameweek"] = rows["gameweek"].astype("int64")
    rows["n_fixtures"] = rows["n_fixtures"].astype("int64")
    rows["position"] = rows["player_id"].map(position)

    # The one match of his club in a single-match gameweek.
    sd = sides(fixtures)
    count = sd.groupby(["gameweek", "team_id"]).size().rename("matches_of_club")
    sd = sd.join(count, on=["gameweek", "team_id"])
    sd = sd[sd["matches_of_club"] == 1].drop(columns="matches_of_club")
    key = rows["team_id"].astype("float64")
    single = (rows["n_fixtures"] == 1) & key.notna()
    left = rows.assign(_team=key.where(single))
    sd = sd.assign(_team=sd["team_id"].astype("float64")).drop(columns="team_id")
    rows = left.merge(sd, how="left", left_on=["gameweek", "_team"], right_on=["gameweek", "_team"]).drop(columns="_team")
    rows["opponent"] = _text(rows["opponent_id"], lambda t: names.get(int(t)) if pd.notna(t) else None)

    # Threat and creativity from the source file of the same rows.
    raw = raw.astype({"player_id": "int64", "gameweek": "int64"}) if len(raw) else raw
    rows = rows.merge(raw, how="left", on=["player_id", "gameweek"]) if len(raw) else \
        rows.assign(raw_minutes=np.nan, **{c: np.nan for c in RAW})
    minutes = pd.to_numeric(rows["minutes"], errors="coerce")
    differ = rows["raw_minutes"].notna() & minutes.notna() & (rows["raw_minutes"] != minutes)

    # Current club: the newest list at as_of; else his newest match with minutes.
    played = rows[(minutes > 0) & rows["club"].notna()].sort_values(["gameweek", "kickoff_time"], kind="stable")
    last_club = dict(zip(played["player_id"], played["club"]))
    rows["current_club"] = rows["current_club"].where(rows["current_club"].notna(), rows["player_id"].map(last_club))

    stats = {c: pd.to_numeric(rows[c], errors="coerce").astype("float64") for c in STATS}
    rows["defensive_actions"] = defensive_actions(rows["position"], stats["cbit"], stats["tackles"],
                                                  stats["recoveries"])
    out = pd.DataFrame(index=rows.index)
    for col, dtype in ROW_COLUMNS.items():
        values = rows[col] if col in rows else pd.Series(pd.NA, index=rows.index, dtype="object")
        if col in STATS or col in RAW:
            values = pd.to_numeric(values, errors="coerce")
        if dtype.startswith("datetime64"):
            out[col] = pd.to_datetime(values, utc=True).astype(dtype)
        elif dtype in ("Int64", "int64", "float64"):
            out[col] = pd.to_numeric(values.astype("object").where(values.notna(), None)).astype(dtype)
        else:
            out[col] = values.astype("object").where(values.notna(), None).astype(dtype)
    out = out.sort_values(["gameweek", "kickoff_time", "player_id"], kind="stable").reset_index(drop=True)

    double = int((rows["n_fixtures"] >= 2).sum())
    notes = {
        "rows": len(out), "single": int((rows["n_fixtures"] == 1).sum()), "double": double,
        "no_fixture": int(((rows["n_fixtures"] == 1) & rows["fixture_id"].isna()).sum()),
        "raw_missing": int(rows[list(RAW)].isna().any(axis=1).sum()), "minutes_differ": int(differ.sum()),
        "fields": {c: bool(stats[c].notna().any()) for c in STATS},
        "first_gameweek": {c: (int(out.loc[out[c].notna(), "gameweek"].min()) if out[c].notna().any() else None)
                           for c in ("xg", "xa", "xgc", "starts", "cbit", "recoveries", "tackles")},
    }
    return Source(season=season, as_of=as_of, rows=out, this_season=this, data_dir=Path(data_dir), notes=notes)
