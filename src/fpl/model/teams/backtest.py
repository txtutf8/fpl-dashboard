"""Step 3a back-test: predict each past gameweek with only the data from before its deadline.

For each gameweek N from first_gameweek on:
1. Load the step 2 tables as of the GW N deadline. The loader hides everything from GW N and later.
2. Fit the model and predict the GW N matches. Also make the baseline prediction.
3. Compare with the real scores (loaded with no time limit).

The baseline: league average goals for home and away clubs, and the league's clean-sheet rate for home and
away clubs, from the same matches the model may use. It knows home advantage, but not which club is better.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load

from . import model

FIRST_GAMEWEEK = 5
CS_BINS = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 1.0]
# Calibration margin, in standard errors. With 2, a perfect model failed in 2 of 10 fake seasons.
MARGIN_SE = 3


def baseline(tables: dict[str, pd.DataFrame], as_of) -> dict[str, float]:
    """League averages from the matches that the model may use at as_of."""
    obs, sides, _ = model.team_gameweeks(tables, as_of)
    played = sides.drop_duplicates(["fixture_id", "team_id"])
    home, away = played[played["home"] == 1], played[played["home"] == 0]
    return {
        "home_goals": float(home["goals_for"].mean()), "away_goals": float(away["goals_for"].mean()),
        "home_cs": float((home["goals_against"] == 0).mean()), "away_cs": float((away["goals_against"] == 0).mean()),
    }


def _team_xg(data_dir: Path) -> pd.Series:
    """Real team xG per club per gameweek, for gameweeks where the club played one match."""
    pg = load.player_gameweeks(data_dir=data_dir).dropna(subset=["team_id"])
    g = pg.groupby(["team_id", "gameweek"]).agg(xg=("xg", "sum"), n=("n_fixtures", "max"))
    return g.loc[g["n"] == 1, "xg"]


def backtest(first_gameweek: int = FIRST_GAMEWEEK, data_dir: Path = load.DATA_DIR, **fit_options) -> pd.DataFrame:
    """One row per club per finished match in GW first_gameweek and later.

    Columns: gameweek, fixture_id, team_id, opponent_id, home, as_of (the GW deadline), last_gameweek and
    last_kickoff (the newest data the fit used), goals_pred, cs_prob, base_goals_pred, base_cs_prob,
    goals, conceded, clean_sheet, xg (the club's real xG; empty in a double gameweek).
    fit_options go to model.fit (for example half_life_days)."""
    truth = load.fixtures(data_dir=data_dir)
    truth = truth[truth["finished"].fillna(False)]
    gws = load.gameweeks(data_dir=data_dir)
    team_xg = _team_xg(data_dir)
    parts = []
    for gw in sorted(set(truth["gameweek"].dropna().astype(int))):
        if gw < first_gameweek or gw not in set(gws["gameweek"].astype(int)):
            continue
        as_of = load.deadline(gw, data_dir)
        tables = model.load_tables(as_of, data_dir)
        fitted = model.fit(tables, as_of, **fit_options)
        target = model.future_matches(tables["fixtures"], as_of)
        pred = model.predictions_table(fitted, target[target["gameweek"] == gw])
        base = baseline(tables, as_of)

        both = pred.merge(truth[["fixture_id", "home_goals", "away_goals"]], on="fixture_id")
        for side, other, home in (("home", "away", 1), ("away", "home", 0)):
            parts.append(pd.DataFrame({
                "gameweek": gw, "fixture_id": both["fixture_id"],
                "team_id": both[f"{side}_team_id"], "opponent_id": both[f"{other}_team_id"], "home": home,
                "as_of": as_of, "last_gameweek": fitted.last_gameweek, "last_kickoff": fitted.last_kickoff,
                "goals_pred": both[f"{side}_goals_pred"], "cs_prob": both[f"{side}_cs_prob"],
                "base_goals_pred": base[f"{side}_goals"], "base_cs_prob": base[f"{side}_cs"],
                "goals": both[f"{side}_goals"].astype("float64"), "conceded": both[f"{other}_goals"].astype("float64"),
            }))
    if not parts:
        return pd.DataFrame()
    out = pd.concat(parts, ignore_index=True)
    out["clean_sheet"] = out["conceded"] == 0
    keys = pd.MultiIndex.from_arrays([out["team_id"].astype("int64"), out["gameweek"].astype("int64")])
    out["xg"] = team_xg.reindex(keys).to_numpy(dtype="float64", na_value=np.nan)
    return out.sort_values(["gameweek", "fixture_id", "home"], ascending=[True, True, False]).reset_index(drop=True)


def errors(bt: pd.DataFrame) -> pd.DataFrame:
    """Back-test errors for the model and the baseline (lower is better).
    goals_rmse: typical error in goals per club per match. cs_brier: mean of (chance - result)², result 1 or 0.
    xg_rmse: typical error against the club's real xG (less luck than goals). cs_log_loss: punishes sure misses."""
    cs = bt["clean_sheet"].astype(float)
    has_xg = bt["xg"].notna()
    rows = {}
    for name, g, p in (("model", "goals_pred", "cs_prob"), ("baseline", "base_goals_pred", "base_cs_prob")):
        prob = bt[p].clip(1e-6, 1 - 1e-6)
        rows[name] = {
            "goals_rmse": float(np.sqrt(((bt[g] - bt["goals"]) ** 2).mean())),
            "xg_rmse": float(np.sqrt(((bt.loc[has_xg, g] - bt.loc[has_xg, "xg"]) ** 2).mean())),
            "cs_brier": float(((bt[p] - cs) ** 2).mean()),
            "cs_log_loss": float(-(cs * np.log(prob) + (1 - cs) * np.log(1 - prob)).mean()),
        }
    return pd.DataFrame(rows).T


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
