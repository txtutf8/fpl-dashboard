"""Step 6a, chunk 1: the simulated points of the rows the optimizer needs (your 15 and the candidates, `horizon`
gameweeks).

The draws are step 3d.1's team-first simulation (src/fpl/model/points/ranges.py), not a new one:
1. One random generator from the seed.
2. Team goals first, one draw per club per match (ranges.team_goals). Every player of a club in that match uses the
   same draws, so teammates' points move together.
3. Then each player's points, in blocks of ranges.CHUNK rows (ranges.draw_points).
These are the steps of ranges.simulate, in the same order. So ranges.summarise of these draws gives exactly the ranges
that ranges.simulate gives for the same rows and seed (a test proves it). ranges.py does not change: the hourly jobs
keep their code.

Then the draws are added up per player per gameweek: a double gameweek adds both matches, a blank gameweek is 0.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.fpl.model.points import ranges

ROW_ORDER = ["player_id", "gameweek", "fixture_id"]  # the engine's order (engine.combine): the same rows, same draws


def simulate(rows: pd.DataFrame, engine_settings, draws: int, seed: int) -> np.ndarray:
    """His points in each draw (rows x draws, whole numbers), in the order of rows.
    rows: the engine's rows with fixture_id, team_id, opponent_team_id, goals_pred, conceded_pred and the rates.
    engine_settings: the variant's engine.Settings."""
    rows = rows.reset_index(drop=True)
    if rows.empty:
        return np.zeros((0, draws), dtype=np.int32)
    rng = np.random.default_rng(seed)
    sides, own, opp = ranges.team_goals(rows, draws, rng)
    parts = []
    for start in range(0, len(rows), ranges.CHUNK):
        block = slice(start, start + ranges.CHUNK)
        parts.append(ranges.draw_points(rows.iloc[block], sides[own[block]], sides[opp[block]], engine_settings, rng))
    return np.rint(np.vstack(parts)).astype(np.int32)


@dataclass
class Points:
    """Each player's points per gameweek. The first axis follows players, the second gameweeks.
    A player or gameweek with no row has 0 points and no match."""
    players: list[int]
    gameweeks: list[int]
    xpts: np.ndarray  # players x gameweeks: the engine's expected points (a double: both matches)
    playing: np.ndarray  # players x gameweeks: True when he has a match
    draws: np.ndarray  # players x gameweeks x draws: simulated points (int32)

    def __post_init__(self):
        self.index = {p: i for i, p in enumerate(self.players)}

    def row(self, player_id: int) -> int:
        return self.index[int(player_id)]


def points(rows: pd.DataFrame, player_ids, gameweeks: list[int], engine_settings, draws: int, seed: int) -> Points:
    """Points for player_ids in gameweeks, from the engine's scored rows (engine.points: xpts added).
    Only the rows of these players and gameweeks are simulated, in the engine's order."""
    ids = sorted({int(p) for p in player_ids})
    gws = sorted({int(g) for g in gameweeks})
    keep = rows["player_id"].astype("int64").isin(ids) & rows["gameweek"].astype("int64").isin(gws)
    mine = rows[keep].sort_values(ROW_ORDER, kind="stable").reset_index(drop=True)
    sims = simulate(mine, engine_settings, draws, seed)
    p_at = {p: i for i, p in enumerate(ids)}
    g_at = {g: i for i, g in enumerate(gws)}
    pi = mine["player_id"].astype("int64").map(p_at).to_numpy(dtype=np.int64)
    gi = mine["gameweek"].astype("int64").map(g_at).to_numpy(dtype=np.int64)
    xpts = np.zeros((len(ids), len(gws)))
    playing = np.zeros((len(ids), len(gws)), dtype=bool)
    out = np.zeros((len(ids), len(gws), draws), dtype=np.int32)
    if len(mine):
        np.add.at(xpts, (pi, gi), mine["xpts"].to_numpy(float))
        playing[pi, gi] = True
        np.add.at(out, (pi, gi), sims)
    return Points(ids, gws, xpts, playing, out)
