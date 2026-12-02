"""Step 4.5, chunk 1: FPL's live answers as clean tables. Pure functions: answers in, tables out.

Two answers (FPL, public, no login):
- event/{gw}/live/: each player's stats so far in the gameweek. The same answer as the collector's saved results file
  (data/gameweeks/gwNN.json.gz), only earlier. Each player's "explain" lists every match of his club in the gameweek,
  also a match that has not started (FPL's answer of 2 Dec 2026, GW13: 70 players had only a match not yet started).
- fixtures/?event={gw}: each match, with started, finished_provisional (the match is over; bonus can still change)
  and finished (FPL has locked it).

players() gives step 2's player_gameweeks form (the same columns, types and FPL stat names: src.fpl.load's GW_STATS),
so step 4 can score it with its own functions. team_id stays empty: step 4 does not use it.
"""

from __future__ import annotations

import pandas as pd

from src.fpl.load.loader import COLUMNS as LOAD_COLUMNS
from src.fpl.load.loader import GW_STATS

PLAYER_COLUMNS = LOAD_COLUMNS["player_gameweeks"]
MATCH_COLUMNS = {"player_id": "int64", "fixture_id": "int64"}
FIXTURE_COLUMNS = {
    "fixture_id": "Int64", "gameweek": "Int64", "kickoff_time": "datetime64[ns, UTC]", "home_team_id": "Int64",
    "away_team_id": "Int64", "home_goals": "Int64", "away_goals": "Int64", "started": "boolean",
    "finished_provisional": "boolean", "finished": "boolean",
}


def _typed(rows: list[dict], columns: dict) -> pd.DataFrame:
    """A table with exactly these columns and types. Missing values stay empty."""
    df = pd.DataFrame(rows).reindex(columns=list(columns))
    for c, t in columns.items():
        if t in ("Int64", "int64", "float64"):
            df[c] = pd.to_numeric(df[c].astype("object"), errors="coerce").astype(t)
        elif t.startswith("datetime64"):
            df[c] = pd.to_datetime(df[c], utc=True).astype(t)
        elif t == "boolean":
            df[c] = df[c].astype("object").map(lambda x: None if x is None or pd.isna(x) else bool(x)).astype(t)
        else:
            df[c] = df[c].astype(t)
    return df


def _elements(answer) -> list[dict]:
    """The player rows of event/{gw}/live/. An answer that is not FPL's form raises ValueError."""
    if not isinstance(answer, dict) or not isinstance(answer.get("elements"), list):
        raise ValueError("event/live: no list of players")
    return [e for e in answer["elements"] if isinstance(e, dict) and e.get("id") is not None]


def _fixture_ids(element: dict) -> list[int]:
    return sorted({int(x["fixture"]) for x in element.get("explain") or []
                   if isinstance(x, dict) and x.get("fixture") is not None})


def players(answer, gameweek: int) -> pd.DataFrame:
    """event/{gw}/live/: one row per player, as step 2's player_gameweeks (n_fixtures = his matches this gameweek)."""
    rows = []
    for el in _elements(answer):
        stats = el.get("stats") or {}
        row = {"player_id": int(el["id"]), "gameweek": int(gameweek), "team_id": None,
               "n_fixtures": len(_fixture_ids(el))}
        for col, (key, _) in GW_STATS.items():
            row[col] = stats.get(key)
        rows.append(row)
    return _typed(rows, PLAYER_COLUMNS).sort_values("player_id").reset_index(drop=True)


def matches(answer) -> pd.DataFrame:
    """event/{gw}/live/: one row per player per match of his club this gameweek (from "explain")."""
    rows = [{"player_id": int(el["id"]), "fixture_id": f} for el in _elements(answer) for f in _fixture_ids(el)]
    return _typed(rows, MATCH_COLUMNS)


def fixtures(answer) -> pd.DataFrame:
    """fixtures/?event={gw}: one row per match. A missing flag counts as False (not started, not finished)."""
    if not isinstance(answer, list):
        raise ValueError("fixtures: not a list of matches")
    rows = [{"fixture_id": f.get("id"), "gameweek": f.get("event"), "kickoff_time": f.get("kickoff_time"),
             "home_team_id": f.get("team_h"), "away_team_id": f.get("team_a"), "home_goals": f.get("team_h_score"),
             "away_goals": f.get("team_a_score"), "started": bool(f.get("started")),
             "finished_provisional": bool(f.get("finished_provisional")), "finished": bool(f.get("finished"))}
            for f in answer if isinstance(f, dict) and f.get("id") is not None]
    return _typed(rows, FIXTURE_COLUMNS).sort_values(["kickoff_time", "fixture_id"]).reset_index(drop=True)
