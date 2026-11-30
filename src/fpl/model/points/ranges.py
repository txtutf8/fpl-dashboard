"""Step 3d.1: a range for every projection. The step file is docs/steps/step-3d.1-ranges.md.

No model is perfect. Even a perfect model knows only the average: one player-match scores 1 or 13 points.
This module simulates each match many times (DRAWS) and gives the spread of his points in it:
xpts_sd, xpts_p10, xpts_p50, xpts_p90 and p_6plus (the chance of 6 or more points, a "haul").

Method: team first, then the players.
1. Team goals. For each club in each match: goals ~ Poisson(step 3a's expected goals). Every player of a club in that
   match uses the same draws, so teammates' points move together (a clean sheet helps a whole defence).
2. His minutes bucket (0, 1-59, 60-89, 90) from step 3b's chances.
3. Given the bucket and the team's goals, the same rules as the engine (engine.bucket_parts), one part at a time:
   - Goals and assists: each team goal is his with chance q (the engine's goals rate per team goal), his assist with
     chance a, or neither. So he cannot score and assist the same goal.
   - Goals conceded while he is on the pitch: each of the opponent's goals falls in his minutes with chance
     minutes / 90. Clean sheet (60+ minutes): none of them. Deduction (GK, DEF): 1 point per 2.
   - Saves (GK): Poisson, 1 point per 3. Defensive contribution: yes or no, with the engine's chance.
   - Bonus follows his returns in the draw, as in past seasons (bonus.json): by position, goals, and other returns
     (assists, and a clean sheet for GK and DEF). A forward's goal brought bonus in 69% of matches, his assist in 4%.
     Each player's chances are fitted so that the mean is the engine's expected bonus (see draw_bonus).
     Without this link the spread was 9% too small (back-test, 30 Nov 2026).
   - Cards: one yellow card (-1) with the chance that gives the engine's expected card points.
4. Every part has the engine's expected value, so the mean of the draws equals xpts, except for chance
   (about sd / sqrt(DRAWS)). The check tests this. The engine's xpts stays the number we use; the draws give the spread.

Points are whole numbers, so the percentiles are whole numbers too. The range xpts_p10 to xpts_p90 includes both ends,
so it holds more than 80% of the draws (often 85% to 95%): the share for each row is in inside_share (check only).

The draws use a fixed seed (SEED): the same inputs give the same ranges. The meta file of each saved projection
file records DRAWS and SEED.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from . import scoring

DRAWS = 2000  # draws per match: the chance error of p_6plus is about 0.01, of the mean about 0.05 points
SEED = 20261130  # fixed: the same inputs give the same ranges
CHUNK = 1000  # rows per block of draws (memory); fixed, so the result does not depend on the machine
HAUL = 6  # p_6plus: the chance of HAUL or more points
RANGE_COLUMNS = ["xpts_sd", "xpts_p10", "xpts_p50", "xpts_p90", "p_6plus"]
EXTRA_COLUMNS = ["sim_mean", "inside_share"]  # for the check and the tests only, not in the table

# Bonus follows returns (FPL's bonus system rewards goals most). The table (bonus.json, made by fit_bonus from all saved
# past seasons) gives, per position, goals (0, 1, 2+) and other returns (assists, and a clean sheet for GK and DEF:
# 0, 1, 2+), the chance of any bonus and the chance of 1, 2 or 3 points when he gets bonus.
# Past seasons: a forward's goal brought bonus in 69% of matches, his assist in 4%, a defender's clean sheet in 29%.
BONUS_FILE = Path(__file__).with_name("bonus.json")
BONUS_CS_POSITIONS = ("GK", "DEF")
BONUS_CLASSES = 3  # 0, 1, 2+ goals; 0, 1, 2+ other returns
BONUS_SHRINK = 50  # a small cell starts with 50 matches of all positions' cell
BONUS_ROUNDS = 3  # rounds of scaling (a chance above 1 gives its rest to the other draws)


def settings() -> dict:
    """The simulation's settings. The save job writes them into each meta file."""
    return {"draws": DRAWS, "seed": SEED, "haul": HAUL, "bonus_table_seasons": list(load_bonus()["seasons"])}


def _side_keys(rows: pd.DataFrame, team: str, mean: str) -> pd.Series:
    """One key per club in one match: (season,) fixture_id, the club and its expected goals. The back-test has
    several seasons. The expected goals are in the key, so a row never takes draws made with another mean."""
    parts = [rows["fixture_id"].astype("int64").astype(str), rows[team].astype("int64").astype(str),
             rows[mean].astype(float).map(repr)]
    if "season" in rows:
        parts.insert(0, rows["season"].astype(str))
    key = parts[0]
    for p in parts[1:]:
        key = key + "|" + p
    return key


def team_goals(rows: pd.DataFrame, draws: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Team first: one Poisson draw of goals per club per match (sides x draws), shared by every row of that club in
    that match. Returns the draws, and for each row the side of his club and the side of the opponent."""
    own, opp = _side_keys(rows, "team_id", "goals_pred"), _side_keys(rows, "opponent_team_id", "conceded_pred")
    means = pd.concat([pd.Series(rows["goals_pred"].to_numpy(float), index=own.to_numpy()),
                       pd.Series(rows["conceded_pred"].to_numpy(float), index=opp.to_numpy())])
    means = means[~means.index.duplicated(keep="first")].sort_index()
    sides = rng.poisson(np.clip(means.to_numpy(float), 0.0, None)[:, None], size=(len(means), draws))
    where = pd.Series(np.arange(len(means)), index=means.index)
    return sides, where.reindex(own.to_numpy()).to_numpy(), where.reindex(opp.to_numpy()).to_numpy()


def bucket_tables(rows: pd.DataFrame, settings) -> dict[str, np.ndarray]:
    """For each row, the values that depend on his minutes bucket (rows x 4: 0, 1-59, 60-89, 90 minutes), with the
    engine's rules (engine.bucket_parts): the share of a full match on the pitch, the chance that a team goal is his
    goal (q) or his assist (a), his expected saves, his defensive-contribution chance and his chance of a card."""
    n = len(rows)
    zero = np.zeros(n)

    def col(name):
        return rows[name].to_numpy(float)

    def per_bucket(per_90, rate):
        f = np.asarray(settings.bucket_factors[rate], dtype=float)
        return np.column_stack([zero] + [per_90 * frac[:, j + 1] * f[j] for j in range(3)])

    frac = np.column_stack([zero, col("minutes_1_59") / 90.0, col("minutes_60_89") / 90.0, np.ones(n)])
    q = per_bucket(settings.player_goals_per_goal * col("xg_share") * col("finishing_factor"), "xg")
    a = per_bucket(settings.assists_per_goal * col("xa_share"), "xa")
    total = q + a
    scale = np.where(total > 1.0, 1.0 / np.where(total > 0, total, 1.0), 1.0)  # a goal is his or not: at most 1
    q, a = np.clip(q * scale, 0.0, 1.0), np.clip(a * scale, 0.0, 1.0)
    assist_left = np.where(q < 1.0, a / np.where(q < 1.0, 1.0 - q, 1.0), 0.0)  # his assist, given not his goal
    is_gk = (rows["position"].astype("object") == "GK").to_numpy()
    return {"frac": np.clip(frac, 0.0, 1.0), "q": q, "assist_left": np.clip(assist_left, 0.0, 1.0),
            "saves": np.where(is_gk[:, None], np.clip(per_bucket(col("saves_90"), "saves"), 0.0, None), 0.0),
            "dc": np.column_stack([zero, zero, col("dc_prob_60_89"), col("dc_prob_90")]),
            "cards": np.clip(per_bucket(col("cards_90"), "cards"), 0.0, 1.0)}


def draw_points(rows: pd.DataFrame, goals: np.ndarray, conceded: np.ndarray, settings,
                rng: np.random.Generator) -> np.ndarray:
    """His points in each draw (rows x draws), given the team's goals and the opponent's goals in each draw.
    rows: the engine's input rows (engine.combine), settings: the variant's engine.Settings."""
    n, d = goals.shape
    pos = rows["position"].astype("object").fillna("").to_numpy()

    def per_pos(rule):
        return np.array([scoring.RULES[rule].get(p, 0) for p in pos], dtype=float)[:, None]

    # 1. the minutes bucket, and each row's values for the bucket of each draw
    cum = np.cumsum(rows[["p_0", "p_1_59", "p_60_89", "p_90"]].to_numpy(float), axis=1)
    u = rng.random((n, d))
    bucket = (u >= cum[:, [0]]).astype(np.int32) + (u >= cum[:, [1]]) + (u >= cum[:, [2]])
    flat = bucket + 4 * np.arange(n, dtype=np.int32)[:, None]
    tables = bucket_tables(rows, settings)

    def pick(name):
        return tables[name].ravel()[flat]

    plays, long_play = bucket > 0, bucket >= 2
    # 2. goals and assists: each team goal is his goal (q), his assist, or neither
    his_goals = rng.binomial(goals, pick("q"))
    his_assists = rng.binomial(goals - his_goals, pick("assist_left"))
    # 3. goals conceded while he is on the pitch: each opponent goal falls in his minutes with chance minutes / 90
    on_pitch = rng.binomial(conceded, pick("frac"))
    clean = long_play & (on_pitch == 0)
    points = (np.where(long_play, scoring.RULES["long_play"], np.where(plays, scoring.RULES["short_play"], 0))
              + per_pos("goals_scored") * his_goals + scoring.RULES["assists"] * his_assists
              + per_pos("clean_sheets") * clean
              + per_pos("goals_conceded") * (on_pitch // scoring.GOALS_CONCEDED_PER))
    # 4. saves (goalkeepers only)
    gk = pos == "GK"
    if gk.any():
        points[gk] += scoring.RULES["saves"] * (rng.poisson(pick("saves")[gk]) // scoring.SAVES_PER)
    # 5. defensive contribution: the engine's chance in 60-89 and in 90 minutes, none in 1-59
    points += per_pos("defensive_contribution") * (rng.random((n, d)) < pick("dc"))
    # 6. bonus follows his returns in the draw (goals + assists + a GK/DEF clean sheet), fitted to the engine's bonus
    other = his_assists + (np.isin(pos, BONUS_CS_POSITIONS)[:, None] & clean)
    points += scoring.RULES["bonus"] * draw_bonus(rows, his_goals, other, plays, settings, rng)
    # 7. cards: card points per 90 as the chance of one yellow card
    points += scoring.RULES["yellow_cards"] * (rng.random((n, d)) < pick("cards"))
    return points


def expected_bonus(rows: pd.DataFrame, settings) -> np.ndarray:
    """The engine's expected bonus points of each row (its pts_bonus): the sum over the buckets of chance x bonus_90
    x minutes / 90 x the bucket's factor."""
    p = rows[["p_1_59", "p_60_89", "p_90"]].to_numpy(float)
    frac = np.column_stack([rows["minutes_1_59"].to_numpy(float) / 90.0, rows["minutes_60_89"].to_numpy(float) / 90.0,
                            np.ones(len(rows))])
    factor = np.asarray(settings.bucket_factors["bonus"], dtype=float)[None, :]
    return (p * rows["bonus_90"].to_numpy(float)[:, None] * frac * factor).sum(axis=1)


def fit_bonus(stats: pd.DataFrame, seasons: list[str]) -> dict:
    """The bonus table from real player-matches (one match, minutes > 0): position, goals, assists, clean_sheets,
    minutes, bonus. Per position and cell (goals 0/1/2+ x other returns 0/1/2+): the chance of any bonus, and the
    chance of 1, 2 and 3 points when he gets bonus. A small cell is pulled toward all positions' cell (BONUS_SHRINK)."""
    k = BONUS_CLASSES - 1
    d = stats.dropna(subset=["position"]).copy()
    cs = d["position"].isin(BONUS_CS_POSITIONS) & (d["clean_sheets"] >= 1) & (d["minutes"] >= scoring.LONG_PLAY_MINUTES)
    d["g"] = d["goals"].clip(upper=k).astype(int)
    d["o"] = (d["assists"] + cs.astype(int)).clip(upper=k).astype(int)
    d["b"] = d["bonus"].clip(upper=3).astype(int)
    pooled = d.groupby(["g", "o"])
    table = {}
    for pos in scoring.POSITIONS:
        chance = np.zeros((BONUS_CLASSES, BONUS_CLASSES))
        value = np.zeros((BONUS_CLASSES, BONUS_CLASSES, 3))
        mine = d[d["position"] == pos].groupby(["g", "o"])
        for g in range(BONUS_CLASSES):
            for o in range(BONUS_CLASSES):
                allc = pooled.get_group((g, o)) if (g, o) in pooled.groups else d.iloc[0:0]
                cell = mine.get_group((g, o)) if (g, o) in mine.groups else d.iloc[0:0]
                p_all = float((allc["b"] > 0).mean()) if len(allc) else 0.0
                v_all = np.array([(allc["b"] == v).sum() for v in (1, 2, 3)], dtype=float)
                v_all = v_all / v_all.sum() if v_all.sum() else np.array([1.0, 0.0, 0.0])
                chance[g, o] = ((cell["b"] > 0).sum() + BONUS_SHRINK * p_all) / (len(cell) + BONUS_SHRINK)
                got = np.array([(cell["b"] == v).sum() for v in (1, 2, 3)], dtype=float)
                value[g, o] = (got + BONUS_SHRINK * v_all) / (got.sum() + BONUS_SHRINK)
        table[pos] = {"chance": np.round(chance, 4).tolist(), "value": np.round(value, 4).tolist()}
    return {"about": "Step 3d.1: bonus by position, goals (0, 1, 2+) and other returns (0, 1, 2+). Made by "
                     "python -m src.fpl.model.points.tune --bonus. See ranges.py.",
            "seasons": list(seasons), "rows": int(len(d)), "shrink": BONUS_SHRINK, "table": table}


def save_bonus(payload: dict, path: Path = BONUS_FILE) -> None:
    Path(path).write_text(json.dumps(payload, indent=1) + "\n")
    load_bonus.cache_clear()


@lru_cache(maxsize=4)
def load_bonus(path: Path = BONUS_FILE) -> dict:
    """The bonus table: {"seasons", "rows", "chance": positions x 9 cells, "value": positions x 9 cells x 3}."""
    data = json.loads(Path(path).read_text())
    chance = np.array([np.asarray(data["table"][p]["chance"], dtype=float).ravel() for p in scoring.POSITIONS])
    value = np.array([np.asarray(data["table"][p]["value"], dtype=float).reshape(-1, 3) for p in scoring.POSITIONS])
    return {"seasons": data["seasons"], "rows": data["rows"], "chance": chance, "value": value}


def draw_bonus(rows: pd.DataFrame, goals: np.ndarray, other: np.ndarray, plays: np.ndarray, settings,
               rng: np.random.Generator) -> np.ndarray:
    """His bonus points in each draw (rows x draws), from his goals and other returns in the draw (the bonus table).
    The mean over the draws is the engine's expected bonus (expected_bonus):
    - If his returns give more bonus than the engine expects, all his chances are scaled down.
    - If they give less, the rest comes in the draws where he plays with no return (bonus from other actions,
      for example a keeper's saves). Scaling every chance up instead gave too many hauls (back-test, 30 Nov 2026).
    A chance cannot pass 1: then the other draws take the rest (BONUS_ROUNDS rounds of scaling).
    The fitting works on each row's share of draws per cell (9 cells, and "does not play")."""
    n, d = goals.shape
    k = BONUS_CLASSES - 1
    cells = BONUS_CLASSES * BONUS_CLASSES
    table = load_bonus()
    pos = rows["position"].astype("object").map({p: i for i, p in enumerate(scoring.POSITIONS)})
    pos = pos.fillna(2).astype(int).to_numpy()  # an unknown position: as a midfielder
    cell = np.where(plays, np.minimum(goals, k) * BONUS_CLASSES + np.minimum(other, k), cells).astype(np.int64)
    flat = cell + (cells + 1) * np.arange(n, dtype=np.int64)[:, None]
    share = np.bincount(flat.ravel(), minlength=n * (cells + 1)).reshape(n, cells + 1) / d
    base = np.column_stack([table["chance"][pos], np.zeros(n)])
    size = table["value"][pos]  # rows x cells x 3
    value = np.column_stack([size @ np.array([1.0, 2.0, 3.0]), np.zeros(n)])
    target = expected_bonus(rows, settings)[:, None]

    def mean(chance):
        return (share * chance * value).sum(axis=1, keepdims=True)

    now = mean(base)
    down = now > target  # his returns give more than the engine's bonus: scale all his chances down
    chance = np.where(down, base * np.where(now > 0, target / np.where(now > 0, now, 1.0), 0.0), base)
    room = share[:, [0]] * value[:, [0]]  # the rest comes in the draws where he plays with no return (cell 0)
    extra = np.where(~down & (room > 0), (target - now) / np.where(room > 0, room, 1.0), 0.0)
    chance[:, [0]] = chance[:, [0]] + extra
    chance = np.clip(chance, 0.0, 1.0)
    for _ in range(BONUS_ROUNDS):
        got = mean(chance)
        chance = np.clip(chance * np.where(got > 0, target / np.where(got > 0, got, 1.0), 0.0), 0.0, 1.0)
    gets = rng.random((n, d)) < chance.ravel()[flat]
    cut = np.cumsum(np.concatenate([size, np.tile([[[1.0, 0.0, 0.0]]], (n, 1, 1))], axis=1), axis=2)  # rows x 10 x 3
    c1, c2 = cut[:, :, 0].ravel()[flat], cut[:, :, 1].ravel()[flat]
    u = rng.random((n, d))
    return np.where(gets, 1 + (u >= c1) + (u >= c2), 0)


def summarise(points: np.ndarray, extra: bool = False) -> pd.DataFrame:
    """RANGE_COLUMNS for each row of draws (rows x draws). Percentiles: the smallest whole number of points with at
    least that share of draws at or below it. extra: also sim_mean and inside_share (the share of draws in the range)."""
    p10, p50, p90 = np.quantile(points, [0.1, 0.5, 0.9], axis=1, method="inverted_cdf")
    out = pd.DataFrame({"xpts_sd": points.std(axis=1), "xpts_p10": p10.astype(float), "xpts_p50": p50.astype(float),
                        "xpts_p90": p90.astype(float), "p_6plus": (points >= HAUL).mean(axis=1)})
    if extra:
        out["sim_mean"] = points.mean(axis=1)
        out["inside_share"] = ((points >= p10[:, None]) & (points <= p90[:, None])).mean(axis=1)
    return out


def simulate(rows: pd.DataFrame, settings, draws: int = DRAWS, seed: int = SEED, extra: bool = False) -> pd.DataFrame:
    """RANGE_COLUMNS (and with extra, EXTRA_COLUMNS) for each row, in the order of rows (index 0..n-1).
    rows: the engine's input rows with fixture_id, team_id, opponent_team_id, goals_pred, conceded_pred.
    The same rows in the same order give the same result."""
    cols = RANGE_COLUMNS + (EXTRA_COLUMNS if extra else [])
    if rows.empty:
        return pd.DataFrame(columns=cols, dtype="float64")
    rows = rows.reset_index(drop=True)
    rng = np.random.default_rng(seed)
    sides, own, opp = team_goals(rows, draws, rng)
    parts = []
    for start in range(0, len(rows), CHUNK):
        block = slice(start, start + CHUNK)
        pts = draw_points(rows.iloc[block], sides[own[block]], sides[opp[block]], settings, rng)
        parts.append(summarise(pts, extra))
    return pd.concat(parts, ignore_index=True)[cols]
