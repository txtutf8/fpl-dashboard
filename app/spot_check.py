"""Risk R7 (all checks are self-graded): the spot check.

Once a week, a person compares 3 random players on the page with the FPL site: price, flag, next opponent and
last gameweek's points (about 2 minutes). The FPL site is a yardstick that this project did not make.
The players come from step 2's tables only (sources.spot_data), not from the model, so the check tests the data.
Pure functions: tables in, rows out.
"""

from __future__ import annotations

import random

import pandas as pd

N_PLAYERS = 3

# FPL's player status codes. "a" (available) shows as "No flag".
FLAGS = {"d": "Doubtful", "i": "Injured", "s": "Suspended", "u": "Unavailable", "n": "Not eligible"}


def pick(player_ids, seed: int, n: int = N_PLAYERS) -> list[int]:
    """n random players. The same seed gives the same players, so a page reload does not change them."""
    ids = sorted({int(p) for p in player_ids if pd.notna(p)})
    return random.Random(seed).sample(ids, min(n, len(ids)))


def next_gameweek(gameweeks: pd.DataFrame, now: pd.Timestamp) -> int | None:
    """The gameweek of the first deadline after now. None after the last deadline."""
    later = gameweeks.dropna(subset=["deadline_time"])
    later = later[later["deadline_time"] > now].sort_values("deadline_time")
    return int(later["gameweek"].iloc[0]) if len(later) else None


def flag(status, chance, news) -> tuple[str, str]:
    """(the flag in words, FPL's news text). FPL leaves the chance empty for fit players."""
    status = str(status) if status is not None and pd.notna(status) else "a"
    news = str(news) if news is not None and pd.notna(news) else ""
    if status == "a" and not news:
        return "No flag", ""
    word = FLAGS.get(status, "Available" if status == "a" else status)
    if chance is not None and pd.notna(chance):
        word += f", {int(chance)}%"
    return word, news


def opponents(team_id, gameweek: int | None, fixtures: pd.DataFrame, short_names: dict) -> str:
    """The club's matches in the gameweek, as on the FPL site: "CHE (H)". Two matches: "CHE (H), FUL (A)"."""
    if gameweek is None:
        return "Season over"
    if team_id is None or pd.isna(team_id):
        return "–"
    team_id = int(team_id)
    gw = fixtures[fixtures["gameweek"] == gameweek].sort_values(["kickoff_time", "fixture_id"], na_position="last")
    out = []
    for home, away in zip(gw["home_team_id"], gw["away_team_id"]):
        if home == team_id:
            out.append(f"{short_names.get(int(away), '?')} (H)")
        elif away == team_id:
            out.append(f"{short_names.get(int(home), '?')} (A)")
    return ", ".join(out) or "No match"


def rows(players: pd.DataFrame, teams: pd.DataFrame, fixtures: pd.DataFrame, gameweek: int | None,
         last_points: dict, picked: list[int]) -> list[dict]:
    """One row per picked player: name, position, club, price, flag, news, next opponent and last gameweek's points.
    players: the newest player list (one row per player)."""
    short = dict(zip(teams["team_id"].astype(int), teams["short_name"].astype(str)))
    by_id = players.drop_duplicates("player_id", keep="last").set_index("player_id")
    out = []
    for pid in picked:
        if pid not in by_id.index:
            continue
        p = by_id.loc[pid]
        word, news = flag(p.get("status"), p.get("chance_next"), p.get("news"))
        team = p.get("team_id")
        pts = last_points.get(pid)
        out.append({
            "player_id": pid, "name": str(p.get("name")), "position": str(p.get("position")),
            "club": short.get(int(team), "?") if pd.notna(team) else "?",
            "price": float(p["price"]) if pd.notna(p.get("price")) else None,
            "flag": word, "news": news,
            "next": opponents(team, gameweek, fixtures, short),
            "points": int(pts) if pts is not None and pd.notna(pts) else None,
        })
    return out
