"""Step 3b back-test: predict each gameweek with only the data from before its deadline.

For this season (step 2) and for each past season (step 2b), for each gameweek N from first_gameweek on:
1. Load the player stats as of the GW N deadline. The loaders hide GW N and later.
2. Make the history: this season's finished gameweeks and the seasons before it.
3. For each horizon h (0 = the next gameweek): predict the players with one match in GW N + h.
   A player's chances are made at the GW N deadline, so h gameweeks ahead.
   FPL's flags are not used here: past seasons have none, and this season's lists start on 28 Nov 2026.
4. The baseline: "the same minutes as his last match". It gives his last match's bucket 100%.
5. Compare with the real minutes (loaded with no time limit).

The errors (lower is better):
- rps (ranked probability score): the buckets are in order, so a 60-89 forecast is less wrong for a
  90-minute match than a 0 forecast. 0 = perfect. The baseline can score it too.
- minutes_rmse: the typical error of expected minutes, in minutes.
- log_loss: punishes sure misses. The baseline cannot be scored (a sure miss is infinite).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load, past

from . import model

FIRST_GAMEWEEK = 5  # the step's back-test starts at GW5
HORIZONS = (0,)  # the check judges the next gameweek
MARGIN_SE = 3  # calibration: chance can move a group's real rate this many standard errors
CAL_EDGES = np.linspace(0, 1, 11)  # calibration groups: 0-10%, 10-20%, ..., 90-100%
CAL_BUCKETS = ("0", "1-59", "60-89", "90", "60+")


@dataclass
class Season:
    """Where one season's data comes from. this_season() uses step 2, past_season() uses step 2b."""
    name: str
    stats_at: Callable  # as_of -> player_gameweeks as known at that time
    deadline: Callable  # gameweek -> its deadline (KeyError if it has none)
    truth: pd.DataFrame  # player_gameweeks with no time limit: the real minutes
    gameweeks: list[int]
    earlier: pd.DataFrame  # observations from the seasons before this one
    key_of: Callable  # player_gameweeks rows -> player keys (see model.player_keys)


def this_season(data_dir: Path = load.DATA_DIR) -> Season:
    """This season, from step 2. Past seasons join by player code."""
    gws = load.gameweeks(data_dir=data_dir)
    name = model.season_of(gws) or "this season"
    codes = model.player_codes(data_dir)
    return Season(name=name, stats_at=lambda as_of: load.player_gameweeks(as_of, data_dir),
                  deadline=lambda gw: load.deadline(gw, data_dir),
                  truth=load.player_gameweeks(data_dir=data_dir), gameweeks=sorted(gws["gameweek"].astype(int)),
                  earlier=model.earlier_seasons(name, data_dir),
                  key_of=lambda pg: model.player_keys(pg["player_id"], codes))


def past_season(season: str, data_dir: Path = load.DATA_DIR) -> Season:
    """A past season, from step 2b. Every row has a player code."""
    gws = past.gameweeks(season, data_dir=data_dir)
    return Season(name=season, stats_at=lambda as_of: past.player_gameweeks(season, as_of, data_dir),
                  deadline=lambda gw: past.deadline(season, gw, data_dir),
                  truth=past.player_gameweeks(season, data_dir=data_dir), gameweeks=sorted(gws["gameweek"].astype(int)),
                  earlier=model.earlier_seasons(season, data_dir),
                  key_of=lambda pg: pg["player_code"].astype("Int64"))


def run(season: Season, formula: model.Formula | None, first_gameweek: int = FIRST_GAMEWEEK,
        horizons=HORIZONS, with_features: bool = False) -> pd.DataFrame:
    """The back-test of one season. One row per player per predicted match.

    Columns: season, made_for (the deadline's gameweek N), gameweek (the predicted gameweek N + h), horizon,
    as_of, newest (the newest gameweek of this season in the history: must be below made_for), player_id, key,
    matches (his matches in the history), minutes_1_59, minutes_60_89, p_0, p_1_59, p_60_89, p_90,
    expected_minutes (no chances if formula is None), base_bucket and
    base_minutes (the baseline: his last match; empty with no history), bucket and minutes (the real ones).
    with_features: also f_0 to f_12, the rule values (tune.py fits the formula on them).
    formula None: no chances (only the rules and the real minutes, for tune.py)."""
    truth = season.truth[season.truth["n_fixtures"] == 1].dropna(subset=["minutes"])
    truth = truth.assign(key=season.key_of(truth)).dropna(subset=["key"])
    parts = []
    for gw in season.gameweeks:
        if gw < first_gameweek:
            continue
        try:
            as_of = season.deadline(gw)
        except KeyError:  # a gameweek with no matches has no deadline
            continue
        stats = season.stats_at(as_of)
        now = model.observations(stats.assign(key=season.key_of(stats)), season.name)
        history = model.summarise(pd.concat([season.earlier, now], ignore_index=True), season.name)
        for h in horizons:
            target = truth[truth["gameweek"] == gw + h]
            if target.empty:
                continue
            keys = target["key"].astype("int64").to_numpy()
            f = model.features(history, keys)
            known = history.table.reindex(pd.Index(keys, dtype="int64"))
            row = pd.DataFrame({
                "season": season.name, "made_for": gw, "gameweek": gw + h, "horizon": h, "as_of": as_of,
                "newest": history.newest.get(season.name, 0), "player_id": target["player_id"].to_numpy(),
                "key": keys, "matches": known["matches"].fillna(0).to_numpy(int),
                "base_bucket": known["last"].to_numpy(float), "base_minutes": known["last_minutes"].to_numpy(float),
                "minutes": target["minutes"].astype(float).to_numpy(),
            })
            row["bucket"] = model.bucket_of(row["minutes"])
            mins = model.bucket_minutes(history, keys)
            row["minutes_1_59"], row["minutes_60_89"] = mins[:, 0], mins[:, 1]
            if formula is not None:
                add_chances(row, model.apply_formula(formula.weights, model.design(f, h)))
            if with_features:
                for j in range(f.shape[1]):
                    row[f"f_{j}"] = f[:, j]
            parts.append(row)
    if not parts:
        return pd.DataFrame()
    return pd.concat(parts, ignore_index=True)


def add_chances(rows: pd.DataFrame, p: np.ndarray) -> pd.DataFrame:
    """Put the four chances and expected_minutes into back-test rows (in place). Returns rows."""
    for j, col in enumerate(model.PROB_COLUMNS):
        rows[col] = p[:, j]
    rows["expected_minutes"] = p[:, 1] * rows["minutes_1_59"] + p[:, 2] * rows["minutes_60_89"] + p[:, 3] * 90.0
    return rows


def backtest(first_gameweek: int = FIRST_GAMEWEEK, horizons=HORIZONS, data_dir: Path = load.DATA_DIR,
             formula: model.Formula | None = None) -> pd.DataFrame:
    """The back-test of this season (step 2). See run() for the columns."""
    formula = formula or model.load_formula()
    return run(this_season(data_dir), formula, first_gameweek, horizons)


def training_seasons(data_dir: Path = load.DATA_DIR) -> list[str]:
    """The past seasons that the formula learns from: every saved season with a saved season before it.
    The oldest saved season (2022/23) gives history only: its early gameweeks have no history at all."""
    saved = past.saved_seasons(data_dir)
    return [s for s in saved if any(t < s for t in saved)]


def backtest_past(seasons: list[str] | None = None, horizons=HORIZONS, data_dir: Path = load.DATA_DIR,
                  formula: model.Formula | None = None, first_gameweek: int = 1, with_features: bool = False,
                  use_formula: bool = True) -> pd.DataFrame:
    """The back-test of past seasons (step 2b), GW1 to GW38, in one table. See run() for the columns.
    seasons: None = training_seasons()."""
    seasons = training_seasons(data_dir) if seasons is None else seasons
    formula = (formula or model.load_formula()) if use_formula else None
    parts = [run(past_season(s, data_dir), formula, first_gameweek, horizons, with_features) for s in seasons]
    parts = [p for p in parts if not p.empty]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


# ---------- errors and calibration ----------

def rps(p: np.ndarray, bucket: np.ndarray) -> np.ndarray:
    """Ranked probability score per row: the squared gaps between the predicted and the real
    "at most this bucket" chances, averaged over the 3 cut points. 0 = perfect, 1 = sure and wrong."""
    cdf = np.cumsum(p, axis=1)[:, :3]
    real = np.cumsum(np.eye(4)[np.asarray(bucket, dtype=int)], axis=1)[:, :3]
    return ((cdf - real) ** 2).sum(axis=1) / 3


def _probs(bt: pd.DataFrame) -> np.ndarray:
    return bt[model.PROB_COLUMNS].to_numpy(float)


def errors(bt: pd.DataFrame) -> pd.DataFrame:
    """Errors of the model and the baseline (lower is better), on the rows where the baseline exists
    (players with at least one earlier match). Columns: n, rps, minutes_rmse, log_loss."""
    b = bt.dropna(subset=["base_bucket"])
    rows = {}
    if len(b):
        p = _probs(b)
        real = b["bucket"].to_numpy(int)
        rows["model"] = {"n": len(b), "rps": float(rps(p, real).mean()),
                         "minutes_rmse": float(np.sqrt(((b["expected_minutes"] - b["minutes"]) ** 2).mean())),
                         "log_loss": float(-np.log(np.clip(p[np.arange(len(b)), real], 1e-9, 1)).mean())}
        base = np.eye(4)[b["base_bucket"].to_numpy(int)]
        rows["baseline"] = {"n": len(b), "rps": float(rps(base, real).mean()),
                            "minutes_rmse": float(np.sqrt(((b["base_minutes"] - b["minutes"]) ** 2).mean())),
                            "log_loss": np.inf}
    return pd.DataFrame(rows).T


def calibration(bt: pd.DataFrame, bucket: str) -> pd.DataFrame:
    """Calibration of one bucket ("0", "1-59", "60-89", "90" or "60+"): rows grouped by predicted chance.
    Columns: group, matches, predicted (average chance), real (share that happened), low and high.
    A group is calibrated when its real rate is between low and high: the group's range (for example 70-80%),
    widened by chance (MARGIN_SE standard errors around the average prediction) for small groups."""
    if bucket == "60+":
        chance, happened = bt["p_60_89"] + bt["p_90"], bt["bucket"] >= 2
    else:
        j = CAL_BUCKETS.index(bucket)
        chance, happened = bt[model.PROB_COLUMNS[j]], bt["bucket"] == j
    t = pd.DataFrame({"g": pd.cut(chance.clip(upper=0.999999), CAL_EDGES, right=False), "chance": chance,
                      "happened": happened.astype(float)})
    t = t.groupby("g", observed=False).agg(matches=("chance", "size"), predicted=("chance", "mean"),
                                           real=("happened", "mean"))
    se = MARGIN_SE * np.sqrt(t["predicted"] * (1 - t["predicted"]) / t["matches"].where(t["matches"] > 0))
    t["low"] = np.minimum([i.left for i in t.index], t["predicted"] - se).clip(lower=0)
    t["high"] = np.maximum([i.right for i in t.index], t["predicted"] + se).clip(upper=1)
    t.index = [f"{round(i.left * 100)}–{round(i.right * 100)}%" for i in t.index]
    return t.rename_axis("group").reset_index()
