"""Step 2b tables: past seasons in the same form as step 2's tables, with a season column.

Use:
    from src.fpl import past
    past.player_gameweeks(season="2024-25")
    past.load_all("2024-25", as_of=past.deadline("2024-25", 10))   # GW1 to GW9 of 2024-25 only

Every table function takes three optional arguments:
- season: one season, for example "2024-25". None gives all saved seasons in one table.
  A club's team_id and a player's player_id change between seasons. For a model, pass one season.
- as_of: a time. With as_of, a table holds only data that was known at that time.
  The rules are step 2's rules (see docs/steps/step-2-loader.md):
  - A match score: from kickoff + 3 hours.
  - A gameweek's player stats and its "finished" flag: from the next gameweek's deadline.
    For the last gameweek: from 1 day after its last kickoff.
  - "relegated": from the end of the season. Before that it is empty.
  Club names and the fixture list are the final ones (the source keeps no older versions).
- data_dir: the data folder. Tests pass a folder with small fake files.

What the tables do to the source files (the check reports each one):
1. A row that is an exact copy of another row is removed. (2025-26 has 10 such rows.)
2. Assistant-manager rows (position "AM", 2024-25 only) are removed. They are not players.
3. Stats that FPL added during a season (xG, xA, xGC, starts, defensive stats) stay empty
   before the first gameweek with a non-zero value. FPL saved 0 before the stat existed.
   A stat that a season does not have stays empty in every row.
4. A player's club in a match comes from the fixture: the home club if he played at home, else the away club.
5. Deadlines: the source has none. deadline_time = first kickoff of the gameweek - 90 minutes.
   This is FPL's rule: all 38 deadlines of 2026/27 follow it. A gameweek with no matches has no deadline.
6. A double gameweek gives one row per player, with n_fixtures = 2 and summed stats (as in step 2).
   A player whose club has no match in a gameweek has no row. (Step 2 gives a row with n_fixtures = 0.)

7. past_players: one row per player per gameweek, with the source's values for that gameweek:
   name, position, price and ownership. The source gives ownership as a number of managers ("selected").
   selected_pct = selected ÷ managers × 100, where managers = (sum of selected over all players) ÷ 15,
   because every squad has exactly 15 players. In a gameweek where a club has no match, its players
   have no row, so the sum is too small: there selected_pct stays empty.
   Proof on the real data: at GW38 the result matches FPL's own season-end ownership to 0.03 points on average.

Step 2b depends on nothing else in this repo, so this module imports nothing from other steps.
"""

from __future__ import annotations

import gzip
import json
from functools import lru_cache
from pathlib import Path

import pandas as pd

from .fetch import CLUB_LIST_FILES, DATA_DIR, SEASON_FILES, SEASONS

RESULT_DELAY = pd.Timedelta(hours=3)
LAST_GW_DELAY = pd.Timedelta(days=1)
DEADLINE_BEFORE_KICKOFF = pd.Timedelta(minutes=90)
NOT_PLAYERS = {"AM"}  # assistant managers (2024-25)
POSITIONS = ("GK", "DEF", "MID", "FWD")
SQUAD_SIZE = 15  # every FPL squad has 15 players, so the sum of "selected" = 15 x managers

# Output column -> (FPL stat name, kind). The same as step 2. The source uses FPL's names too.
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
# Stats that FPL added during or after 2022/23. Before their first non-zero gameweek they stay empty.
LATE_STATS = ("starts", "xg", "xa", "xgc", "cbit", "recoveries", "tackles", "defensive_contribution")

# Each table: season + step 2's columns (same order, same types) + this step's extra columns.
COLUMNS = {
    "teams": {
        "season": "string", "team_id": "Int64", "name": "string", "short_name": "string",
        "club": "string", "promoted": "boolean", "relegated": "boolean",
    },
    "gameweeks": {
        "season": "string", "gameweek": "Int64", "deadline_time": "datetime64[ns, UTC]", "finished": "boolean",
    },
    "fixtures": {
        "season": "string", "fixture_id": "Int64", "gameweek": "Int64", "kickoff_time": "datetime64[ns, UTC]",
        "home_team_id": "Int64", "away_team_id": "Int64", "home_goals": "Int64", "away_goals": "Int64",
        "finished": "boolean",
    },
    "player_gameweeks": {
        "season": "string", "player_id": "Int64", "gameweek": "Int64", "team_id": "Int64", "n_fixtures": "Int64",
        **{col: ("Int64" if kind == "int" else "float64") for col, (_, kind) in GW_STATS.items()},
        "player_code": "Int64",
    },
    # Not a step 2 table: the source's player values for each gameweek.
    "players": {
        "season": "string", "gameweek": "Int64", "player_id": "Int64", "player_code": "Int64", "name": "string",
        "club": "string", "position": "string", "price": "float64", "selected_pct": "float64",
    },
}
TABLES = tuple(COLUMNS)


# ---------- small helpers ----------

def _as_of(as_of) -> pd.Timestamp | None:
    if as_of is None:
        return None
    ts = pd.Timestamp(as_of)
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


def _frame(table: str, df: pd.DataFrame) -> pd.DataFrame:
    """A table with the contract's columns, in order, with fixed types."""
    out = pd.DataFrame(index=df.index)
    for col, dtype in COLUMNS[table].items():
        values = df[col] if col in df else pd.Series(pd.NA, index=df.index, dtype="object")
        values = values.astype("object").where(values.notna(), None)
        if dtype.startswith("datetime64"):
            out[col] = pd.to_datetime(values, utc=True).astype(dtype)
        elif dtype in ("Int64", "float64"):
            out[col] = pd.to_numeric(values).astype(dtype)
        else:
            out[col] = values.astype(dtype)
    return out.reset_index(drop=True)


def _season_shift(season: str, years: int) -> str:
    start = int(season[:4]) + years
    return f"{start}-{str(start + 1)[2:]}"


def _read_meta(folder: Path) -> dict | None:
    path = folder / "meta.json"
    return json.loads(path.read_text()) if path.exists() else None


def _complete(folder: Path, files: dict[str, str]) -> bool:
    meta = _read_meta(folder)
    return meta is not None and all(n in meta.get("files", {}) and (folder / n).exists() for n in files)


def saved_seasons(data_dir: Path = DATA_DIR) -> list[str]:
    """The full seasons in data/past, oldest first."""
    past = data_dir / "past"
    folders = sorted(p for p in past.iterdir() if p.is_dir()) if past.exists() else []
    return [p.name for p in folders if _complete(p, SEASON_FILES) and _read_meta(p).get("kind") == "season"]


def _club_list_folders(data_dir: Path) -> list[Path]:
    """Every saved folder with a club list (full seasons and club-list seasons)."""
    past = data_dir / "past"
    folders = sorted(p for p in past.iterdir() if p.is_dir()) if past.exists() else []
    return [p for p in folders if _complete(p, CLUB_LIST_FILES)]


def _stamp(data_dir: Path) -> tuple:
    """Every source file with its size and change time. The cache rebuilds when one changes."""
    past = data_dir / "past"
    files = sorted(past.glob("*/*")) if past.exists() else []
    return tuple((str(p), p.stat().st_size, p.stat().st_mtime_ns) for p in files if p.is_file())


def _csv(path: Path) -> pd.DataFrame:
    with gzip.open(path, "rt", encoding="utf-8", newline="") as fh:
        return pd.read_csv(fh, low_memory=False)


def _true(values: pd.Series) -> pd.Series:
    return values.astype("string").str.strip().str.lower().eq("true").fillna(False).astype(bool)


# ---------- building the full tables (no as_of) ----------

def _club_names(data_dir: Path) -> tuple[dict[str, set[int]], dict[int, str], dict[int, list[str]]]:
    """From every saved club list: the club codes in each season, the newest name of each club code,
    and every name that each code had."""
    codes, newest, names = {}, {}, {}
    for folder in _club_list_folders(data_dir):
        raw = _csv(folder / "teams.csv.gz")
        codes[folder.name] = set(raw["code"].astype(int))
        for code, name in zip(raw["code"].astype(int), raw["name"].astype(str)):
            newest[code] = name  # folders are sorted oldest first, so the newest name wins
            names.setdefault(code, [])
            if name not in names[code]:
                names[code].append(name)
    return codes, newest, names


def _build_season(folder: Path, codes: dict[str, set[int]], newest: dict[int, str]) -> tuple[dict, dict]:
    season = folder.name
    notes: dict = {"season": season, "meta": _read_meta(folder)}

    # Clubs.
    raw_teams = _csv(folder / "teams.csv.gz")
    team_code = raw_teams["code"].astype(int)
    before, after = codes.get(_season_shift(season, -1)), codes.get(_season_shift(season, 1))
    teams = pd.DataFrame({
        "season": season, "team_id": raw_teams["id"], "name": raw_teams["name"],
        "short_name": raw_teams["short_name"], "club": team_code.map(newest),
        "promoted": [pd.NA if before is None else c not in before for c in team_code],
        "relegated": [pd.NA if after is None else c not in after for c in team_code],
    })

    # Matches.
    raw_fx = _csv(folder / "fixtures.csv.gz")
    fixtures = pd.DataFrame({
        "season": season, "fixture_id": raw_fx["id"], "gameweek": raw_fx["event"],
        "kickoff_time": raw_fx["kickoff_time"], "home_team_id": raw_fx["team_h"], "away_team_id": raw_fx["team_a"],
        "home_goals": raw_fx["team_h_score"], "away_goals": raw_fx["team_a_score"],
        "finished": _true(raw_fx["finished"]),
    })
    fixtures = _frame("fixtures", fixtures)

    # Gameweeks 1 to the last gameweek with a match. Deadline = first kickoff - 90 minutes.
    by_gw = fixtures.groupby("gameweek")
    last_gw = int(fixtures["gameweek"].max())
    gws = pd.DataFrame({"gameweek": range(1, last_gw + 1)})
    first_kickoff = gws["gameweek"].map(by_gw["kickoff_time"].min())
    last_kickoff = gws["gameweek"].map(by_gw["kickoff_time"].max())
    all_done = gws["gameweek"].map(by_gw["finished"].all()).fillna(True)  # a gameweek with no matches: done
    gameweeks = _frame("gameweeks", pd.DataFrame({
        "season": season, "gameweek": gws["gameweek"],
        "deadline_time": first_kickoff - DEADLINE_BEFORE_KICKOFF, "finished": all_done.astype(bool),
    }))
    # When each gameweek's results count as known: the next deadline that exists
    # (a gameweek with no matches has none), and for the last gameweek: last kickoff + 1 day.
    next_deadline = gameweeks["deadline_time"].shift(-1).bfill()
    known_from = next_deadline.fillna(last_kickoff + LAST_GW_DELAY)
    gameweeks["_known_from"] = known_from.astype("datetime64[ns, UTC]")

    # Player rows: one per player per match in the source.
    raw = _csv(folder / "merged_gw.csv.gz")
    n_raw = len(raw)
    raw = raw.drop_duplicates()
    notes["copies_removed"] = n_raw - len(raw)
    not_player = raw["position"].astype("string").isin(NOT_PLAYERS).fillna(False) if "position" in raw else \
        pd.Series(False, index=raw.index)
    notes["not_players_removed"] = int(not_player.sum())
    raw = raw[~not_player.to_numpy()].reset_index(drop=True)
    notes["conflicting_copies"] = int(raw.duplicated(["element", "fixture"], keep=False).sum())

    fx_index = fixtures.set_index("fixture_id")
    fid = pd.to_numeric(raw["fixture"]).astype("Int64")
    home = _true(raw["was_home"])
    source_round = pd.to_numeric(raw["round"], errors="coerce") if "round" in raw else pd.NA
    gameweek = fid.map(fx_index["gameweek"]).fillna(source_round)  # the fixture's gameweek; else FPL's round
    team_id = fid.map(fx_index["home_team_id"]).where(home, fid.map(fx_index["away_team_id"]))
    rows = pd.DataFrame({"player_id": pd.to_numeric(raw["element"]).astype("Int64"),
                         "gameweek": gameweek.astype("Int64"), "team_id": team_id.astype("Int64")})
    for col, (key, _) in GW_STATS.items():
        rows[col] = pd.to_numeric(raw[key], errors="coerce") if key in raw else float("nan")

    # Stats that FPL added later: empty before the first gameweek with a non-zero value.
    first_gw = {}
    for col in LATE_STATS:
        nonzero = rows[col].fillna(0) != 0
        first_gw[col] = int(rows.loc[nonzero, "gameweek"].min()) if nonzero.any() else None
        rows.loc[(rows["gameweek"] < first_gw[col]) if first_gw[col] else rows.index, col] = float("nan")
    notes["first_gameweek"] = first_gw

    # One row per player per gameweek. Stats are summed. A sum of empty values stays empty.
    keys = ["player_id", "gameweek"]
    grouped = rows.groupby(keys, sort=True)
    pg = grouped[list(GW_STATS)].sum(min_count=1)
    pg["n_fixtures"] = grouped.size()
    pg["team_id"] = grouped["team_id"].first()
    notes["two_clubs_in_a_gameweek"] = int((grouped["team_id"].nunique() > 1).sum())
    pg = pg.reset_index()
    players_raw = _csv(folder / "players_raw.csv.gz")
    code = dict(zip(pd.to_numeric(players_raw["id"]).astype(int), pd.to_numeric(players_raw["code"]).astype(int)))
    pg["player_code"] = pg["player_id"].map(lambda p: code.get(int(p)) if pd.notna(p) else None)
    pg["season"] = season
    notes["players"] = int(pg["player_id"].nunique())

    players = _players(season, raw, rows, fid.map(fx_index["kickoff_time"]), fixtures, teams, players_raw, notes)
    return {"teams": _frame("teams", teams), "gameweeks": gameweeks, "fixtures": fixtures,
            "player_gameweeks": _frame("player_gameweeks", pg), "players": players}, notes


def _players(season: str, raw: pd.DataFrame, rows: pd.DataFrame, kickoff: pd.Series, fixtures: pd.DataFrame,
             teams: pd.DataFrame, players_raw: pd.DataFrame, notes: dict) -> pd.DataFrame:
    """past_players: one row per player per gameweek. The values of his first match in the gameweek."""
    def col(name):
        return raw[name] if name in raw else pd.Series(pd.NA, index=raw.index, dtype="object")

    info = pd.DataFrame({
        "player_id": rows["player_id"], "gameweek": rows["gameweek"], "team_id": rows["team_id"], "kickoff": kickoff,
        "name": col("name"), "position": col("position"),
        "value": pd.to_numeric(col("value"), errors="coerce"), "selected": pd.to_numeric(col("selected"), errors="coerce"),
    })
    first = info.sort_values("kickoff", kind="stable").groupby(["player_id", "gameweek"], sort=True).first().reset_index()

    # Managers per gameweek = sum of selected ÷ 15. Only where every club has a match: else rows are missing.
    sides = pd.concat([fixtures[["gameweek", "home_team_id"]].set_axis(["gameweek", "team_id"], axis=1),
                       fixtures[["gameweek", "away_team_id"]].set_axis(["gameweek", "team_id"], axis=1)])
    clubs_playing = sides.groupby("gameweek")["team_id"].nunique()
    full = set(clubs_playing[clubs_playing == len(teams)].index.astype(int))
    managers = first.groupby("gameweek")["selected"].sum(min_count=1) / SQUAD_SIZE
    managers = managers[[int(g) in full for g in managers.index]]
    pct = first["selected"] / first["gameweek"].map(managers) * 100

    club = dict(zip(teams["team_id"].astype(int), teams["club"]))
    out = _frame("players", pd.DataFrame({
        "season": season, "gameweek": first["gameweek"], "player_id": first["player_id"],
        "player_code": first["player_id"].map(dict(zip(pd.to_numeric(players_raw["id"]).astype(int),
                                                       pd.to_numeric(players_raw["code"]).astype(int)))),
        "name": first["name"], "club": first["team_id"].map(lambda t: club.get(int(t)) if pd.notna(t) else None),
        "position": first["position"], "price": first["value"] / 10, "selected_pct": pct,
    }))
    notes["managers"] = {int(g): float(m) for g, m in managers.items()}
    notes["ownership_empty_gameweeks"] = sorted(set(out["gameweek"].astype(int)) - set(notes["managers"]))

    # Proof: at the last gameweek, compare with FPL's season-end ownership and prices in players_raw.
    last = out[out["gameweek"] == out["gameweek"].max()].set_index("player_id")
    end = players_raw.assign(id=pd.to_numeric(players_raw["id"]).astype(int)).set_index("id")
    if "selected_by_percent" in end and last["selected_pct"].notna().any():
        diff = (last["selected_pct"] - pd.to_numeric(end["selected_by_percent"], errors="coerce")
                .reindex(last.index)).abs().dropna()
        notes["ownership_vs_fpl"] = {"gameweek": int(out["gameweek"].max()), "players": len(diff),
                                     "mean": float(diff.mean()), "max": float(diff.max())}
    if "now_cost" in end:
        same = last["price"] == pd.to_numeric(end["now_cost"], errors="coerce").reindex(last.index) / 10
        notes["price_vs_fpl"] = {"gameweek": int(out["gameweek"].max()), "share": float(same.mean())}
    return out


@lru_cache(maxsize=4)
def _build_all(data_dir: str, stamp: tuple) -> tuple[dict[str, pd.DataFrame], dict[str, dict]]:
    """All saved seasons, full tables, built once per set of files."""
    data_dir = Path(data_dir)
    codes, newest, names = _club_names(data_dir)
    parts, notes = {t: [] for t in TABLES}, {}
    for season in saved_seasons(data_dir):
        tables, season_notes = _build_season(data_dir / "past" / season, codes, newest)
        for t in TABLES:
            parts[t].append(tables[t])
        notes[season] = season_notes
    notes["_club_names"] = names
    notes["_club_codes"] = codes
    return {t: pd.concat(parts[t], ignore_index=True) for t in TABLES}, notes


def _full(data_dir: Path) -> tuple[dict[str, pd.DataFrame], dict[str, dict]]:
    data_dir = Path(data_dir)
    if not saved_seasons(data_dir):
        raise FileNotFoundError(f"No past seasons in {data_dir / 'past'}. "
                                f"Start the 'Save past seasons' job on GitHub (Actions page).")
    return _build_all(str(data_dir), _stamp(data_dir))


def _notes(data_dir: Path = DATA_DIR) -> dict[str, dict]:
    """What the tables did to each season's source files. The check prints this."""
    return _full(data_dir)[1]


# ---------- the as_of rules ----------

def _select(data_dir: Path, table: str, season: str | None) -> pd.DataFrame:
    full, _ = _full(data_dir)
    df = full[table]
    if season is not None:
        if season not in set(full["gameweeks"]["season"]):
            raise FileNotFoundError(f"Season {season} is not saved in data/past. "
                                    f"Saved: {', '.join(saved_seasons(data_dir))}.")
        df = df[df["season"] == season]
    return df.copy()


def _finished(data_dir: Path, season: str | None, as_of: pd.Timestamp | None) -> pd.DataFrame:
    gws = _select(data_dir, "gameweeks", season)
    if as_of is not None:
        gws["finished"] = (gws["finished"] & (gws["_known_from"] <= as_of).fillna(False)).astype("boolean")
    return gws


# ---------- tables ----------

def teams(season: str | None = None, as_of=None, data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """One row per club per season: season, team_id, name, short_name, club, promoted, relegated.
    club: one stable name per club in every season (FPL's newest name for the club).
    promoted: the club was not in the league the season before. relegated: not in the league the season after.
    With as_of, relegated stays empty until the season's last gameweek is known."""
    as_of = _as_of(as_of)
    df = _select(data_dir, "teams", season)
    if as_of is not None:
        gws = _finished(data_dir, season, as_of)
        ended = set(gws.groupby("season")["finished"].all().loc[lambda s: s].index)
        df["relegated"] = df["relegated"].where(df["season"].isin(ended), pd.NA)
    return df.sort_values(["season", "team_id"]).reset_index(drop=True)


def gameweeks(season: str | None = None, as_of=None, data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """One row per gameweek per season: season, gameweek, deadline_time, finished.
    deadline_time = first kickoff - 90 minutes (FPL's rule). Empty for a gameweek with no matches.
    With as_of, a gameweek is finished only from the next gameweek's deadline."""
    df = _finished(data_dir, season, _as_of(as_of))
    return df[list(COLUMNS["gameweeks"])].sort_values(["season", "gameweek"]).reset_index(drop=True)


def fixtures(season: str | None = None, as_of=None, data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """One row per match: season, fixture_id, gameweek, kickoff_time, home_team_id, away_team_id,
    home_goals, away_goals, finished. With as_of, a score shows only from kickoff + 3 hours."""
    as_of = _as_of(as_of)
    df = _select(data_dir, "fixtures", season)
    if as_of is not None:
        known = df["finished"] & (df["kickoff_time"] + RESULT_DELAY <= as_of).fillna(False)
        df.loc[~known, ["home_goals", "away_goals"]] = pd.NA
        df["finished"] = known.astype("boolean")
    return df.sort_values(["season", "kickoff_time", "fixture_id"], na_position="last").reset_index(drop=True)


def players(season: str | None = None, as_of=None, data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """past_players: one row per player per gameweek: season, gameweek, player_id, player_code, name, club,
    position (GK/DEF/MID/FWD), price (£m) and selected_pct, FPL's values for that gameweek.
    selected_pct is empty in a gameweek where a club has no match (see rule 7 at the top).
    With as_of, a gameweek's rows show from its deadline: price and ownership are known then."""
    as_of = _as_of(as_of)
    df = _select(data_dir, "players", season)
    if as_of is not None:
        gws = _select(data_dir, "gameweeks", season)
        open_ = set(zip(gws.loc[(gws["deadline_time"] <= as_of).fillna(False), "season"],
                        gws.loc[(gws["deadline_time"] <= as_of).fillna(False), "gameweek"].astype(int)))
        df = df[[(s, int(g)) in open_ for s, g in zip(df["season"], df["gameweek"])]]
    return df.sort_values(["season", "gameweek", "player_id"]).reset_index(drop=True)


def player_gameweeks(season: str | None = None, as_of=None, data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """One row per player per gameweek: season, step 2's player_gameweeks columns, and player_code
    (FPL's stable player code: the same in every season). With as_of, a gameweek shows only from
    the next gameweek's deadline."""
    as_of = _as_of(as_of)
    df = _select(data_dir, "player_gameweeks", season)
    if as_of is not None:
        gws = _finished(data_dir, season, as_of)
        done = set(zip(gws.loc[gws["finished"].fillna(False), "season"],
                       gws.loc[gws["finished"].fillna(False), "gameweek"].astype(int)))
        df = df[[(s, int(g)) in done for s, g in zip(df["season"], df["gameweek"])]]
    return df.sort_values(["season", "gameweek", "player_id"]).reset_index(drop=True)


def deadline(season: str, gameweek: int, data_dir: Path = DATA_DIR) -> pd.Timestamp:
    """The deadline of one gameweek of a past season. Use it as as_of: as_of=deadline("2024-25", 10)
    gives data up to GW9 of 2024-25."""
    gws = gameweeks(season, data_dir=data_dir).set_index("gameweek")
    if gameweek not in gws.index:
        raise KeyError(f"No gameweek {gameweek} in season {season}.")
    value = gws.at[gameweek, "deadline_time"]
    if pd.isna(value):
        raise KeyError(f"Gameweek {gameweek} of {season} has no matches, so it has no deadline.")
    return value


def load_all(season: str | None = None, as_of=None, data_dir: Path = DATA_DIR) -> dict[str, pd.DataFrame]:
    """The five tables in one dict, keyed teams, gameweeks, fixtures, player_gameweeks, players.
    The first four have step 2's names and columns (+ season). players is past_players: not step 2's players.
    For one season, the dict works where step 2's tables work, for example in step 3a's fit()."""
    return {
        "teams": teams(season, as_of, data_dir),
        "gameweeks": gameweeks(season, as_of, data_dir),
        "fixtures": fixtures(season, as_of, data_dir),
        "player_gameweeks": player_gameweeks(season, as_of, data_dir),
        "players": players(season, as_of, data_dir),
    }


__all__ = ["COLUMNS", "DATA_DIR", "SEASONS", "deadline", "fixtures", "gameweeks", "load_all",
           "player_gameweeks", "players", "saved_seasons", "teams"]
