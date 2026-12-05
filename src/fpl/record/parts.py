"""Step 11.1a: season points by part. The step file is docs/steps/step-11.1a-season-parts.md; the design is
docs/design.md ("Data the lean screens need", first row, and lean decision 10).

Every player's FPL points per gameweek, split into eight parts from FPL's own breakdown (`explain` in the results
files data/gameweeks/gwNN.json.gz). The build-up screen (step 11.1e) puts what he really scored a week next to each
part of next match's forecast.

- ITEMS maps each of FPL's items (`identifier`) to one part. It is the one place to change when FPL adds a rule.
- An item that is not in ITEMS goes to `other`: kept, never dropped. The check prints PROBLEM with its name (F47).
- `total` is FPL's own `total_points` for the gameweek (step 2's results table). In every row the eight parts plus
  `other` equal it; the check counts the rows where they do not.
- A double gameweek: both matches' items add into the one row; `fixtures` = 2 (F48).
- A player with no match in a gameweek (a blank: no fixture in his breakdown) has no row, unless FPL still gives him
  points (then the row stays, with `fixtures` = 0, so no point is lost).
- A gameweek with no results file has no row (step 11a's rule, F40).
- as_of: a gameweek counts only when step 2's results table (load.player_gameweeks) counts it at that time.
  No look-ahead. The same table gives `total` and the minutes for `weeks_played`.

Nothing is saved: tracking scores, it does not save (spheres rule 4). Not on the hourly jobs' path.
Time: 0.5 seconds for 13 gameweeks on the build machine (the step's limit is 5 seconds).
"""

from __future__ import annotations

import gzip
import json
import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.fpl import load

PARTS = ("playing", "goals", "assists", "clean_sheets", "saves", "defending", "bonus", "points_lost")
OTHER = "other"

# FPL's item (`identifier` in `explain`) -> part. The 13 items seen in GW1 to GW13 of 2026/27 (5 Dec 2026).
ITEMS = {
    "minutes": "playing",
    "goals_scored": "goals",
    "assists": "assists",
    "clean_sheets": "clean_sheets",
    "saves": "saves",
    "penalties_saved": "saves",
    "defensive_contribution": "defending",
    "bonus": "bonus",
    "goals_conceded": "points_lost",
    "yellow_cards": "points_lost",
    "red_cards": "points_lost",
    "own_goals": "points_lost",
    "penalties_missed": "points_lost",
}

TABLE_COLUMNS = {"player_id": "int64", "gameweek": "int64", "fixtures": "int64",
                 **{p: "int64" for p in PARTS}, OTHER: "int64", "total": "Int64"}
SEASON_COLUMNS = {"player_id": "int64", **{p: "int64" for p in PARTS}, OTHER: "int64", "total": "Int64",
                  "weeks": "int64", "weeks_played": "int64"}
UNKNOWN_COLUMNS = {"item": "string", "rows": "int64", "points": "int64"}


@dataclass
class Parts:
    """One read of the results files: the table (one row per player per gameweek), the items that are not in ITEMS
    (item, rows, points) for the check, and step 2's minutes (player_id, gameweek, minutes) for weeks_played."""
    table: pd.DataFrame
    unknown: pd.DataFrame
    minutes: pd.DataFrame


def _files(data_dir: Path) -> dict[int, Path]:
    """Gameweek -> its results file (step 1's names, gwNN.json.gz)."""
    folder = Path(data_dir) / "gameweeks"
    files = sorted(folder.glob("gw*.json.gz")) if folder.exists() else []
    return {int(re.search(r"gw(\d+)", p.name).group(1)): p for p in files}


def _read_file(gw: int, path: Path, unknown: dict) -> list[dict]:
    """One row per player in one results file: player_id, gameweek, fixtures, the parts and other."""
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        elements = json.load(fh).get("elements") or []
    rows = []
    for el in elements:
        row = {"player_id": int(el["id"]), "gameweek": gw, **{p: 0 for p in PARTS}, OTHER: 0}
        fixtures, seen = set(), set()
        for match in el.get("explain") or []:
            if match.get("fixture") is not None:
                fixtures.add(match["fixture"])
            for item in match.get("stats") or []:
                name, points = item.get("identifier"), int(item.get("points") or 0)
                part = ITEMS.get(name)
                if part is None:
                    part = OTHER
                    u = unknown.setdefault(str(name), [0, 0])
                    u[1] += points
                    if name not in seen:
                        u[0] += 1
                        seen.add(name)
                row[part] += points
        row["fixtures"] = len(fixtures)
        rows.append(row)
    return rows


def read(as_of=None, data_dir: Path = load.DATA_DIR) -> Parts:
    """The table, the unknown items and the minutes. Step 2's results table gives the gameweeks that count at as_of,
    FPL's total and the minutes; this module reads the same files once more for the breakdown."""
    data_dir = Path(data_dir)
    pg = load.player_gameweeks(as_of=as_of, data_dir=data_dir).dropna(subset=["player_id", "gameweek"])
    res = pd.DataFrame({"player_id": pg["player_id"].astype("int64"), "gameweek": pg["gameweek"].astype("int64"),
                        "total": pg["total_points"].astype("Int64"), "minutes": pg["minutes"].astype("Int64")})
    counted = set(res["gameweek"])
    files = _files(data_dir)
    rows, unknown = [], {}
    for gw in sorted(counted & set(files)):
        rows += _read_file(gw, files[gw], unknown)
    t = pd.DataFrame(rows, columns=[c for c in TABLE_COLUMNS if c != "total"])
    if len(t):
        t = t.merge(res.drop(columns="minutes"), on=["player_id", "gameweek"], how="left", validate="one_to_one")
        scored = t[[*PARTS, OTHER]].ne(0).any(axis=1) | t["total"].fillna(0).ne(0)
        t = t[(t["fixtures"] > 0) | scored]  # a blank gameweek with no points: no row
    t = t.reindex(columns=list(TABLE_COLUMNS)).astype(TABLE_COLUMNS)
    t = t.sort_values(["player_id", "gameweek"]).reset_index(drop=True)
    u = pd.DataFrame([(k, v[0], v[1]) for k, v in sorted(unknown.items())], columns=list(UNKNOWN_COLUMNS))
    return Parts(t, u.astype(UNKNOWN_COLUMNS), res.drop(columns="total").reset_index(drop=True))


def table(as_of=None, data_dir: Path = load.DATA_DIR) -> pd.DataFrame:
    """One row per player per gameweek: player_id, gameweek, fixtures (1, or 2 in a double), the eight parts (PARTS),
    other and total (FPL's points). points_lost is 0 or less."""
    return read(as_of, data_dir).table


def season(as_of=None, data_dir: Path = load.DATA_DIR, given: Parts | None = None) -> pd.DataFrame:
    """One row per player with a row in the table: the sums of the eight parts, other and total; weeks (gameweeks
    with a row) and weeks_played (of those, gameweeks with minutes above 0). "A week this season" = sum / weeks.
    total is empty when FPL gave no total in one of his gameweeks (the loader never guesses a value).
    given: a read() already made (then as_of and data_dir are not used)."""
    p = read(as_of, data_dir) if given is None else given
    t = p.table
    if t.empty:
        return pd.DataFrame({c: pd.Series(dtype=d) for c, d in SEASON_COLUMNS.items()})
    t = t.merge(p.minutes, on=["player_id", "gameweek"], how="left", validate="one_to_one")
    t = t.assign(played=t["minutes"].fillna(0).gt(0).astype("int64"), no_total=t["total"].isna())
    g = t.groupby("player_id")
    out = g[[*PARTS, OTHER]].sum()
    out["total"] = g["total"].sum().astype("Int64").mask(g["no_total"].any())
    out["weeks"] = g.size()
    out["weeks_played"] = g["played"].sum()
    out = out.rename_axis("player_id").reset_index()
    return out.reindex(columns=list(SEASON_COLUMNS)).astype(SEASON_COLUMNS).reset_index(drop=True)


# ---------- the check's measures ----------

def not_adding_up(t: pd.DataFrame) -> pd.DataFrame:
    """Rows where the eight parts plus other differ from FPL's points (or FPL gave none): player_id, gameweek,
    parts (their sum) and total."""
    s = t[[*PARTS, OTHER]].sum(axis=1)
    bad = (s != t["total"]).fillna(True)
    return pd.DataFrame({"player_id": t["player_id"], "gameweek": t["gameweek"], "parts": s,
                         "total": t["total"]})[bad].reset_index(drop=True)


def season_differences(s: pd.DataFrame, totals: pd.Series) -> pd.DataFrame:
    """The players FPL lists (totals: player_id -> total_points) whose season total differs: player_id, season (his
    total here; 0 with no row) and total_points."""
    own = s.set_index("player_id")["total"].astype("Float64").reindex(totals.index).fillna(0.0)
    own[totals.index.isin(s.loc[s["total"].isna(), "player_id"])] = pd.NA
    bad = (own != totals.astype("Float64")).fillna(True)
    return pd.DataFrame({"player_id": totals.index[bad].astype("int64"), "season": own[bad].to_numpy(),
                         "total_points": totals[bad].to_numpy()}).sort_values("player_id", ignore_index=True)
