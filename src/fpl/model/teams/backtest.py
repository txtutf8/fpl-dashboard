"""Step 3a back-test (with step 3a.1): predict each gameweek with only the data from before its deadline.

For this season (step 2) and for each past season (step 2b), for each gameweek N from first_gameweek on:
1. Load the tables as of the GW N deadline. The loaders hide everything from GW N and later.
2. Fit the model and predict the GW N matches. The model has start ratings from last season (step 3a.1),
   so it can predict GW1 too.
3. Make two comparison predictions with the same data:
   - "step 3a": the step 3a method (no start ratings, plain Poisson). It cannot predict GW1.
   - the baseline: league average goals for home and away clubs, and the league's clean-sheet rate for
     home and away clubs, from the same matches the model may use. It knows home advantage, but not which
     club is better. It cannot predict GW1.
4. Compare with the real scores (loaded with no time limit).
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load, past

from . import model, start

FIRST_GAMEWEEK = 1
BASELINE_FROM = 5  # step 3a's rule: the model must beat the baseline from GW5 on
EARLY_GAMEWEEKS = 10  # step 3a.1: the goals error must also be lower in GW1 to GW10
CS_BINS = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 1.0]
# Calibration margin, in standard errors. With 2, a perfect model failed in 2 of 10 fake seasons.
MARGIN_SE = 3
K_GRID = np.exp(np.linspace(np.log(1), np.log(1000), 400))  # candidate values of k, 1 to 1000


@dataclass
class Season:
    """Where one season's tables come from. this_season() uses step 2, past_season() uses step 2b."""
    name: str
    tables_at: Callable  # as_of -> the four tables, as known at that time
    deadline: Callable  # gameweek -> its deadline (KeyError if it has none)
    truth: pd.DataFrame  # every finished match, with the real score
    gameweeks: list[int]  # every gameweek of the season
    team_xg: pd.Series  # real xG per (team_id, gameweek), for gameweeks with one match


def _team_xg(pg: pd.DataFrame) -> pd.Series:
    """Real team xG per club per gameweek, for gameweeks where the club played one match."""
    pg = pg.dropna(subset=["team_id"])
    grouped = pg.groupby(["team_id", "gameweek"])
    g = pd.DataFrame({"xg": grouped["xg"].sum(min_count=1), "n": grouped["n_fixtures"].max()})
    return g.loc[g["n"] == 1, "xg"]


def this_season(data_dir: Path = load.DATA_DIR) -> Season:
    """This season, from step 2."""
    truth = load.fixtures(data_dir=data_dir)
    gws = load.gameweeks(data_dir=data_dir)
    name = start.season_of({"gameweeks": gws}) or "this season"
    return Season(name=name, tables_at=lambda as_of: model.load_tables(as_of, data_dir),
                  deadline=lambda gw: load.deadline(gw, data_dir),
                  truth=truth[truth["finished"].fillna(False)], gameweeks=sorted(gws["gameweek"].astype(int)),
                  team_xg=_team_xg(load.player_gameweeks(data_dir=data_dir)))


def past_season(season: str, data_dir: Path = load.DATA_DIR) -> Season:
    """A past season, from step 2b."""
    truth = past.fixtures(season, data_dir=data_dir)
    gws = past.gameweeks(season, data_dir=data_dir)
    return Season(name=season,
                  tables_at=lambda as_of: {name: getattr(past, name)(season, as_of, data_dir) for name in start.TABLES},
                  deadline=lambda gw: past.deadline(season, gw, data_dir),
                  truth=truth[truth["finished"].fillna(False)], gameweeks=sorted(gws["gameweek"].astype(int)),
                  team_xg=_team_xg(past.player_gameweeks(season, data_dir=data_dir)))


def baseline(tables: dict[str, pd.DataFrame], as_of) -> dict[str, float]:
    """League averages from the matches that the model may use at as_of. Empty (NaN) with no matches."""
    obs, sides, _, _ = model.team_gameweeks(tables, as_of)
    played = sides.drop_duplicates(["fixture_id", "team_id"])
    home, away = played[played["home"] == 1], played[played["home"] == 0]
    if played.empty:
        return {"home_goals": np.nan, "away_goals": np.nan, "home_cs": np.nan, "away_cs": np.nan}
    return {
        "home_goals": float(home["goals_for"].mean()), "away_goals": float(away["goals_for"].mean()),
        "home_cs": float((home["goals_against"] == 0).mean()), "away_cs": float((away["goals_against"] == 0).mean()),
    }


def _predict(fitted: model.TeamModel | None, target: pd.DataFrame) -> pd.DataFrame:
    """match_predictions for target. With no fit (no data yet), the same rows with empty predictions."""
    if fitted is not None:
        return model.predictions_table(fitted, target)
    fx = target.dropna(subset=["home_team_id", "away_team_id"])
    return model._frame("match_predictions", {
        "fixture_id": fx["fixture_id"].to_numpy(), "gameweek": fx["gameweek"].to_numpy(),
        "home_team_id": fx["home_team_id"].to_numpy(), "away_team_id": fx["away_team_id"].to_numpy(),
        **{c: np.nan for c in ("home_goals_pred", "away_goals_pred", "home_cs_prob", "away_cs_prob")}})


def run(season: Season, first_gameweek: int = FIRST_GAMEWEEK, data_dir: Path = load.DATA_DIR,
        to_average: float = model.START_TO_AVERAGE, use_start: bool = True, **fit_options) -> pd.DataFrame:
    """The back-test of one season. One row per club per finished match in GW first_gameweek and later.

    Columns: season, gameweek, fixture_id, team_id, opponent_id, home, as_of (the GW deadline),
    last_gameweek and last_kickoff (the newest data the fit used; 0 and empty for the start ratings only),
    start_from (the season of the start ratings, empty if none),
    goals_pred, conceded_pred (the opponent's expected goals), cs_prob (gamma-Poisson), cs_prob_poisson
    (the same expected goals, plain Poisson), old_goals_pred and old_cs_prob (step 3a's method),
    base_goals_pred, base_cs_prob (baseline), goals, conceded, clean_sheet, xg (the club's real xG;
    empty in a double gameweek). Predictions that a method cannot make (GW1 for step 3a) are empty.
    to_average and use_start go to the start ratings; fit_options go to model.fit (for example goals_k)."""
    gws_with_matches = set(season.truth["gameweek"].dropna().astype(int))
    the_start = None
    parts = []
    for gw in season.gameweeks:
        if gw < first_gameweek or gw not in gws_with_matches:
            continue
        try:
            as_of = season.deadline(gw)
        except KeyError:  # a gameweek with no matches has no deadline
            continue
        tables = season.tables_at(as_of)
        if use_start and the_start is None:
            the_start = start.season_start(tables, data_dir, to_average, **fit_options)
        try:
            fitted = model.fit(tables, as_of, start=the_start, **fit_options)
        except ValueError:  # no finished match yet, and no start ratings: the model cannot predict
            continue
        try:
            old = model.fit(tables, as_of)  # step 3a's method and settings
        except ValueError:  # no finished match yet
            old = None
        target = model.future_matches(tables["fixtures"], as_of)
        target = target[target["gameweek"] == gw]
        pred, old_pred = model.predictions_table(fitted, target), _predict(old, target)
        base = baseline(tables, as_of)
        poisson = model.predictions_table(replace(fitted, goals_k=np.inf), target)

        both = (pred.merge(old_pred, on="fixture_id", suffixes=("", "_old"))
                .merge(poisson[["fixture_id", "home_cs_prob", "away_cs_prob"]], on="fixture_id",
                       suffixes=("", "_poisson"))
                .merge(season.truth[["fixture_id", "home_goals", "away_goals"]], on="fixture_id"))
        for side, other, home in (("home", "away", 1), ("away", "home", 0)):
            parts.append(pd.DataFrame({
                "season": season.name, "gameweek": gw, "fixture_id": both["fixture_id"],
                "team_id": both[f"{side}_team_id"], "opponent_id": both[f"{other}_team_id"], "home": home,
                "as_of": as_of, "last_gameweek": fitted.last_gameweek, "last_kickoff": fitted.last_kickoff,
                "start_from": fitted.start_from,
                "goals_pred": both[f"{side}_goals_pred"], "conceded_pred": both[f"{other}_goals_pred"],
                "cs_prob": both[f"{side}_cs_prob"], "cs_prob_poisson": both[f"{side}_cs_prob_poisson"],
                "old_goals_pred": both[f"{side}_goals_pred_old"], "old_cs_prob": both[f"{side}_cs_prob_old"],
                "base_goals_pred": base[f"{side}_goals"], "base_cs_prob": base[f"{side}_cs"],
                "goals": both[f"{side}_goals"].astype("float64"), "conceded": both[f"{other}_goals"].astype("float64"),
            }))
    if not parts:
        return pd.DataFrame()
    out = pd.concat(parts, ignore_index=True)
    out["clean_sheet"] = out["conceded"] == 0
    keys = pd.MultiIndex.from_arrays([out["team_id"].astype("int64"), out["gameweek"].astype("int64")])
    out["xg"] = season.team_xg.reindex(keys).to_numpy(dtype="float64", na_value=np.nan)
    return out.sort_values(["gameweek", "fixture_id", "home"], ascending=[True, True, False]).reset_index(drop=True)


def backtest(first_gameweek: int = FIRST_GAMEWEEK, data_dir: Path = load.DATA_DIR, **options) -> pd.DataFrame:
    """The back-test of this season (step 2). See run() for the columns and the options."""
    return run(this_season(data_dir), first_gameweek, data_dir, **options)


def backtest_past(seasons: list[str] | None = None, data_dir: Path = load.DATA_DIR, **options) -> pd.DataFrame:
    """The back-test of past seasons (step 2b), GW1 to GW38 each, in one table. See run() for the columns.
    seasons: None = every saved season that has a saved season before it (so it has start ratings).
    2022/23 has none: it gives the start ratings for 2023/24."""
    saved = past.saved_seasons(data_dir)
    if seasons is None:
        seasons = [s for s in saved if start.previous_season(s) in saved]
    parts = [run(past_season(s, data_dir), 1, data_dir, **options) for s in seasons]
    parts = [p for p in parts if not p.empty]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def log_loss(prob: pd.Series, outcome: pd.Series) -> float:
    p = prob.clip(1e-6, 1 - 1e-6)
    return float(-(outcome * np.log(p) + (1 - outcome) * np.log(1 - p)).mean())


def errors(bt: pd.DataFrame) -> pd.DataFrame:
    """Back-test errors (lower is better). One row per method: model, poisson (the model's expected goals with
    a plain Poisson curve: the same goals, other clean-sheet chances), step_3a, baseline.
    Each method is judged only on the rows where it has a prediction (n = club-matches).
    goals_rmse: typical error in goals per club per match. cs_brier: mean of (chance - result)², result 1 or 0.
    xg_rmse: typical error against the club's real xG (less luck than goals). cs_log_loss: punishes sure misses.
    cs_pred and cs_real: the average predicted clean-sheet chance and the real clean-sheet rate."""
    rows = {}
    methods = (("model", "goals_pred", "cs_prob"), ("poisson", "goals_pred", "cs_prob_poisson"),
               ("step_3a", "old_goals_pred", "old_cs_prob"), ("baseline", "base_goals_pred", "base_cs_prob"))
    for name, g, p in methods:
        if g not in bt or p not in bt:
            continue
        b = bt.dropna(subset=[g, p])
        cs = b["clean_sheet"].astype(float)
        has_xg = b["xg"].notna()
        rows[name] = {
            "n": len(b),
            "goals_rmse": float(np.sqrt(((b[g] - b["goals"]) ** 2).mean())),
            "xg_rmse": float(np.sqrt(((b.loc[has_xg, g] - b.loc[has_xg, "xg"]) ** 2).mean())),
            "cs_brier": float(((b[p] - cs) ** 2).mean()),
            "cs_log_loss": log_loss(b[p], cs),
            "cs_pred": float(b[p].mean()), "cs_real": float(cs.mean()),
        }
    return pd.DataFrame(rows).T


def estimate_k(bt: pd.DataFrame) -> float:
    """The spread k of the goals curve that fits the clean sheets best: the lowest clean-sheet log loss,
    with chance = (1 + conceded_pred / k) ** -k. Each conceded_pred was made before its match.
    Infinite if the best k is at the top of the range (1000): then the plain Poisson curve fits best."""
    b = bt.dropna(subset=["conceded_pred"])
    mu = b["conceded_pred"].to_numpy(float)[None, :]
    cs = b["clean_sheet"].to_numpy(float)[None, :]
    k = K_GRID[:, None]
    p = np.clip((1 + mu / k) ** (-k), 1e-6, 1 - 1e-6)
    loss = -(cs * np.log(p) + (1 - cs) * np.log(1 - p)).mean(axis=1)
    best = int(np.argmin(loss))
    return math.inf if best == len(K_GRID) - 1 else float(K_GRID[best])  # the top of the range: no extra spread


def calibration(bt: pd.DataFrame, column: str = "cs_prob") -> pd.DataFrame:
    """Clean-sheet calibration: matches grouped by predicted chance.
    Columns: group, matches, predicted (average chance), actual (share of clean sheets),
    margin (MARGIN_SE standard errors: the real rate can differ this much by chance)."""
    groups = pd.cut(bt[column], CS_BINS, right=False)
    t = bt.groupby(groups, observed=False).agg(matches=(column, "size"), predicted=(column, "mean"),
                                               actual=("clean_sheet", "mean"))
    t["margin"] = MARGIN_SE * np.sqrt(t["predicted"] * (1 - t["predicted"]) / t["matches"].where(t["matches"] > 0))
    t.index = [f"{int(i.left * 100)}–{int(i.right * 100)}%" for i in t.index]
    return t.rename_axis("group").reset_index()
