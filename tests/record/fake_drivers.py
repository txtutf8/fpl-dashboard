"""Hand-made rows for step 4.3 (src/fpl/record/drivers.py). No real data, no team ID.

- rows(): the misses table that drivers.read() makes (one row per player and gameweek), with defaults.
- inputs(): a drivers.Inputs of hand-made rows, contexts and club matches.
- context(): what one deadline knew, with step 4.4's read made from hand-made match rows (fake_stats.source_of).
- misses(): many rows with a chosen effect in a group, for the test rules (chunk 3).
- table(), club_table(), losses(): the screen's three tables, hand-made (the app tests).
Gameweek deadlines are fake_stats's: Fridays 17:30 UTC from 14 Aug 2026; each match kicks off the next day.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stats"))

import fake_stats  # noqa: E402

from src.fpl.record import drivers  # noqa: E402

THIS = "2026-27"
PAST = ("2023-24", "2024-25", "2025-26")
deadline = fake_stats.deadline
source_of = fake_stats.source_of

BASE = {"season": THIS, "gameweek": 1, "player_id": 1, "record": drivers.BACKTEST, "n_fixtures": 1, "club_id": 1,
        "opponent_id": 2, "position": "MID", "name": None, "projected": 2.0, "actual": 2.0, "p_0": 0.1,
        "p_60_89": 0.2, "p_90": 0.6, "confidence": "high", "pts_goals": 0.2, "pts_assists": 0.1,
        "pts_clean_sheet": 0.1, "win_chance": 0.5, "goals_pred": 1.3, "conceded_pred": 1.3,
        "gap_minutes": 0.0, "gap_finishing": 0.0, "gap_assists": 0.0, "gap_clean_sheet": 0.0, "gap_bonus": 0.0,
        "gap_other": 0.0, "gap_defensive": 0.0, "reason": "other"}


def rows(items: list[dict]) -> pd.DataFrame:
    """The misses table: each dict gives what it needs, the rest are BASE. miss = actual - projected (unless given)."""
    df = pd.DataFrame([{**BASE, "name": f"P{r.get('player_id', 1)}", **r} for r in items])
    if "miss" not in df or df["miss"].isna().any():
        given = df["miss"] if "miss" in df else pd.Series(np.nan, index=df.index)
        df["miss"] = given.fillna(df["actual"] - df["projected"])
    for c in ("club_id", "opponent_id"):
        df[c] = pd.to_numeric(df[c], errors="coerce").astype("Int64")
    df = df.sort_values(["season", "gameweek", "player_id"], kind="stable").reset_index(drop=True)
    df["top20"] = drivers.top20(df)
    return df


def inputs(r: pd.DataFrame, contexts: dict | None = None, club_matches: pd.DataFrame | None = None,
           past: tuple = PAST, live=None) -> drivers.Inputs:
    return drivers.Inputs(as_of=None, data_dir=Path("."), this_season=THIS, past_seasons=list(past), rows=r,
                          live=live, contexts=contexts or {}, club_matches=club_matches)


def context(gameweek: int, match_rows: list[dict] | None = None, season: str = THIS, data_dir: Path | None = None,
            **kw) -> drivers.Context:
    """The deadline of a gameweek, with step 4.4's read of these hand-made match rows (None: no read)."""
    src = source_of(match_rows, season=season, data_dir=data_dir) if match_rows is not None else None
    return drivers.Context(season=season, gameweek=gameweek, deadline=deadline(gameweek), src=src, **kw)


def found(members: list[dict]) -> dict:
    """drivers.members() as {(group_id, end): {player IDs}}."""
    out: dict = {}
    for m in members:
        out.setdefault((m["group_id"], m["end"]), set()).add(m["player_id"])
    return out


def misses(group: dict, others: int = 2000, seed: int = 7) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Rows and a group table for the test rules. group: {"id": group ID, "effect": mean miss in the group,
    "sd": spread, "per_season": {season: (players, matches each)}, "symmetric": True for a mean of exactly 0,
    "hindsight": {season: True}}. The other rows: miss with mean 0. Returns (rows, groups)."""
    rng = np.random.default_rng(seed)
    items, members = [], []
    pid = 1
    for season, (players, each) in group["per_season"].items():
        for _ in range(players):
            for k in range(each):
                if group.get("symmetric"):
                    miss = group.get("sd", 1.0) * (1 if k % 2 == 0 else -1)
                else:
                    miss = group["effect"] + rng.normal(0, group.get("sd", 1.0))
                gw = k + 1
                record = drivers.LIVE if season == THIS and gw >= 13 else drivers.BACKTEST
                items.append({"season": season, "gameweek": gw, "player_id": pid, "record": record,
                              "projected": 2.0, "actual": 2.0 + miss})
                members.append({"season": season, "gameweek": gw, "player_id": pid, "record": record,
                                "group_id": group["id"], "end": drivers.NONE,
                                "hindsight": bool(group.get("hindsight", {}).get(season, False))})
            pid += 1
    seasons = list(group["per_season"])
    for i in range(others):
        season = seasons[i % len(seasons)]
        items.append({"season": season, "gameweek": 1 + (i // len(seasons)) % 12, "player_id": 10_000 + i,
                      "projected": 2.0, "actual": 2.0 + rng.normal(0, 1.0)})
    r = rows(items)
    g = pd.DataFrame(members).astype(drivers.GROUP_COLUMNS)
    return r, g


# ---------- the screen's tables, hand-made ----------

def table() -> pd.DataFrame:
    """A list of four rows: one worth a challenger, one not shown, one too few, one that needs data."""
    t = pd.DataFrame([
        {"id": "B4", "idea": "Penalty taker", "end": "none", "rule": "The first player in FPL's penalty order.",
         "part": "finishing", "matches": 2448, "clusters": 82, "matches_per_season": 732.0, "mean_miss": 0.173,
         "se": 0.056, "luck_chance": 0.0018, "mean_miss_total": 0.322, "past_seasons_same_sign": 3,
         "mean_miss_2022_23": np.nan, "mean_miss_2023_24": 0.303, "mean_miss_2024_25": 0.1, "mean_miss_2025_26": 0.075,
         "this_season_backtest_mean": 0.304, "this_season_live_mean": 0.335, "this_season_matches": 259,
         "this_season_mean": 0.31,
         "points_per_season": 127.0, "rmse_gain_all": 0.0007, "rmse_gain_group": 0.0141, "top20_share": 0.307,
         "top20_mean_miss": 0.192, "hindsight": True, "verdict": drivers.WORTH},
        {"id": "K1", "idea": "The top end", "end": "none", "rule": "Projected 5 points or more.", "part": "total",
         "matches": 423, "clusters": 88, "matches_per_season": 127.0, "mean_miss": 0.539, "se": 0.254,
         "luck_chance": 0.0342, "mean_miss_total": 0.539, "past_seasons_same_sign": 2, "mean_miss_2022_23": np.nan,
         "mean_miss_2023_24": 0.846, "mean_miss_2024_25": 1.027, "mean_miss_2025_26": -0.099,
         "this_season_backtest_mean": 0.154, "this_season_live_mean": -1.535, "this_season_matches": 32,
         "this_season_mean": -0.2,
         "points_per_season": 68.2, "rmse_gain_all": 0.0003, "rmse_gain_group": 0.0284, "top20_share": 0.167,
         "top20_mean_miss": 0.539, "hindsight": False, "verdict": drivers.NOT_SHOWN},
        {"id": "B3", "idea": "A key teammate is out: he takes more", "end": "top", "rule": "A key teammate is out.",
         "part": "finishing, assists", "matches": 21, "clusters": 9, "matches_per_season": 61.0, "mean_miss": 0.044,
         "se": 0.4, "luck_chance": 0.9, "mean_miss_total": 0.1, "past_seasons_same_sign": 0,
         "mean_miss_2022_23": np.nan, "mean_miss_2023_24": np.nan, "mean_miss_2024_25": np.nan,
         "mean_miss_2025_26": np.nan, "this_season_backtest_mean": np.nan, "this_season_live_mean": 0.044,
         "this_season_matches": 21, "this_season_mean": 0.044, "points_per_season": 2.7, "rmse_gain_all": 0.0, "rmse_gain_group": 0.0,
         "top20_share": 0.0, "top20_mean_miss": np.nan, "hindsight": False, "verdict": drivers.TOO_FEW},
        {"id": "A4", "idea": "Team news", "end": "none", "rule": "Needs data: team news (step 12).", "part": "—",
         "matches": 0, "clusters": 0, "matches_per_season": 0.0, "mean_miss": np.nan, "se": np.nan,
         "luck_chance": np.nan, "mean_miss_total": np.nan, "past_seasons_same_sign": 0, "mean_miss_2022_23": np.nan,
         "mean_miss_2023_24": np.nan, "mean_miss_2024_25": np.nan, "mean_miss_2025_26": np.nan,
         "this_season_backtest_mean": np.nan, "this_season_live_mean": np.nan, "this_season_matches": 0,
         "this_season_mean": np.nan, "points_per_season": np.nan, "rmse_gain_all": np.nan, "rmse_gain_group": np.nan, "top20_share": np.nan,
         "top20_mean_miss": np.nan, "hindsight": False, "verdict": drivers.NEEDS_DATA},
    ])
    return t


def club_table(n: int = 20) -> pd.DataFrame:
    names = ["Man Utd"] + [f"Club {i}" for i in range(2, n + 1)]
    return drivers.club_rows(pd.DataFrame({
        "season": [THIS] * n, "gameweek": [1] * n, "club_id": list(range(1, n + 1)),
        "opponent_id": [(i % n) + 1 for i in range(1, n + 1)], "players": [11] * n,
        "miss": [-13.7] + [0.5] * (n - 1), "xg_for_gap": [-0.3] + [0.1] * (n - 1),
        "xg_against_gap": [0.25] + [0.0] * (n - 1), "xg_gap": [-0.55] + [0.1] * (n - 1)}),
        dict(zip(range(1, n + 1), names)), THIS)


def losses() -> pd.DataFrame:
    """One lost gameweek (GW14): three players on the error rule, with step 4.1's reasons."""
    t = pd.DataFrame([
        {"gameweek": 14, "rule": "rmse vs fpl", "player_id": 1, "name": "P1", "our_miss": -6.0, "fpl_miss": -2.0,
         "reason": "minutes", "projected": 7.0, "fpl_projected": 3.0, "actual": 1.0},
        {"gameweek": 14, "rule": "rmse vs fpl", "player_id": 2, "name": "P2", "our_miss": 8.0, "fpl_miss": 5.0,
         "reason": "goals", "projected": 2.0, "fpl_projected": 5.0, "actual": 10.0},
        {"gameweek": 14, "rule": "rmse vs fpl", "player_id": 3, "name": "P3", "our_miss": -4.0, "fpl_miss": -1.0,
         "reason": "minutes", "projected": 5.0, "fpl_projected": 2.0, "actual": 1.0},
    ])
    return t.astype({c: t_ for c, t_ in drivers.LOSS_COLUMNS.items() if c in t})
