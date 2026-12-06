"""Step 4.4: the back-test helper. Two tests, each with no look-ahead.

1. next_match: do deserved points of earlier matches predict a player's next match better than real points of
   earlier matches? (The step file's "Done when", stat 1.)
   - Rows: single-match gameweeks where he played (minutes > 0) and deserved points exist.
   - For each such match with at least MIN_EARLIER earlier ones in the season (any club): the average real points
     (no bonus) of the earlier matches, and the average deserved points of the same matches. The target is the
     match's real points with no bonus: like for like, since deserved points leave the bonus out.
   - Deserved points seen at a deadline use the season's FPL assists per xA known at that deadline (gameweeks before
     it), exactly as match_stats(as_of=that deadline) gives them. A test proves it.
   - Errors: the typical error (RMSE, the project's deciding number), the average error and the bias.
2. defence_grid: the weights of the club defence factor (stat 2).
   - For each gameweek g from FIRST_GAMEWEEK: the factors from the matches before g (league rates from them too).
     Each match of g gives two predictions: the actions of the players who faced each club = the club's factor x
     the actions the league's rates give for their positions and real minutes. The error is the real actions minus
     the prediction (real minutes, so the test is of the factor only, not of minutes).
   - For each half-life and shrinkage weight k in the grid, and for no factor (all 1.0).
   - python -m src.fpl.stats.tune runs it on the newest past season with the data (tuning) and on this season (a test
     the choice never saw), and records the best pair in defence_weights.json.

Reads only through source.read (step 2 and step 2b). Writes nothing.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import rules, source, tables

MIN_EARLIER = 3  # earlier matches needed for a prediction (a guess, 6 Dec 2026)
FIRST_GAMEWEEK = 2  # the defence grid predicts from GW2 (GW1 has no earlier match)
HALF_LIVES = (None, 4.0, 8.0, 16.0, 32.0)  # club matches; None = no decay
KS = (0.0, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0)  # shrinkage toward 1.0, in (weighted) club matches


def _errors(target: np.ndarray, pred: np.ndarray) -> dict:
    e = target - pred
    return {"rmse": float(np.sqrt(np.mean(e ** 2))) if len(e) else np.nan,
            "mae": float(np.mean(np.abs(e))) if len(e) else np.nan,
            "bias": float(np.mean(pred - target)) if len(e) else np.nan}


# ---------- 1. deserved points against real points, next match ----------

def assists_per_xa_by_gameweek(rows: pd.DataFrame) -> pd.Series:
    """gameweek -> the season's FPL assists per xA known at that gameweek's deadline (gameweeks before it)."""
    s = rows[rows["xa"].notna()]
    by = s.groupby("gameweek")[["assists", "xa"]].sum().sort_index()
    gws = sorted(set(rows["gameweek"].astype(int)) | {int(rows["gameweek"].max()) + 1} if len(rows) else set())
    by = by.reindex(gws, fill_value=0.0)
    prev = by.cumsum().shift(1, fill_value=0.0)
    return pd.Series(np.where(prev["xa"] > 0, prev["assists"] / prev["xa"].where(prev["xa"] > 0), np.nan),
                     index=by.index)


def next_match(src: source.Source, min_earlier: int = MIN_EARLIER) -> pd.DataFrame:
    """One row per predicted match: season, player_id, gameweek, earlier (matches), target, pred_real, pred_deserved."""
    rows = src.rows
    scoring = rules.scoring(None, src.data_dir)
    d = rules.deserved(rows, scoring, 1.0)
    x = rows.assign(real=d["real_points_no_bonus"], base=d["deserved_base"])
    x = x[(x["n_fixtures"] == 1) & (x["minutes"] > 0) & x["base"].notna()]
    x = x.sort_values(["player_id", "gameweek", "kickoff_time"], kind="stable")
    if x.empty or scoring is None:
        return pd.DataFrame(columns=["season", "player_id", "gameweek", "earlier", "target", "pred_real",
                                     "pred_deserved"])
    g = x.groupby("player_id", sort=False)
    n = g.cumcount().to_numpy(dtype=float)
    prev = {c: (g[c].cumsum() - x[c]).to_numpy(dtype=float) for c in ("real", "base", "xa")}
    ratio = x["gameweek"].map(assists_per_xa_by_gameweek(rows)).to_numpy(dtype=float)
    assist = float(scoring.values["assists"])
    with np.errstate(invalid="ignore", divide="ignore"):
        pred_real = prev["real"] / n
        pred_deserved = (prev["base"] + assist * ratio * prev["xa"]) / n
    out = pd.DataFrame({"season": src.season, "player_id": x["player_id"].to_numpy(),
                        "gameweek": x["gameweek"].to_numpy(), "earlier": n.astype(int), "target": x["real"].to_numpy(),
                        "pred_real": pred_real, "pred_deserved": pred_deserved})
    keep = (out["earlier"] >= min_earlier) & out["pred_deserved"].notna()
    return out[keep].reset_index(drop=True)


def next_match_summary(predictions: pd.DataFrame) -> pd.DataFrame:
    """Per season and for all seasons together ("all"): rows, and the errors of both predictions."""
    out = []
    groups = [(s, g) for s, g in predictions.groupby("season", sort=True)] + [("all", predictions)]
    for season, g in groups:
        t = g["target"].to_numpy(dtype=float)
        real, des = _errors(t, g["pred_real"].to_numpy(dtype=float)), _errors(t, g["pred_deserved"].to_numpy(dtype=float))
        out.append({"season": season, "rows": len(g), **{f"real_{k}": v for k, v in real.items()},
                    **{f"deserved_{k}": v for k, v in des.items()}})
    return pd.DataFrame(out)


# ---------- 2. the club defence factor's weights ----------

def _sums(cm: pd.DataFrame, rates: np.ndarray, half_life: float | None) -> pd.DataFrame:
    """Per club: weighted actions, weighted expected actions and the summed weights (tables.factors, before k)."""
    f = tables.factors(cm, rates, half_life, 0.0)
    return f.set_index("club")[["raw", "weight"]]


def defence_grid(src: source.Source, half_lives=HALF_LIVES, ks=KS,
                 first_gameweek: int = FIRST_GAMEWEEK) -> pd.DataFrame:
    """One row per (half_life, k) and one for no factor (half_life and k empty, no_factor True): season,
    club_matches (predictions), rmse, mae. Empty for a season with no defensive actions."""
    cm = tables.club_matches(src.rows)
    acc: dict = {}
    if cm.empty:
        return pd.DataFrame(columns=["season", "half_life", "k", "no_factor", "club_matches", "rmse", "mae"])
    actual = cm[[f"actions_{p}" for p in tables.OUTFIELD]].sum(axis=1).to_numpy(dtype=float)
    for gw in sorted(cm["gameweek"].unique()):
        if gw < first_gameweek:
            continue
        hist_mask = (cm["gameweek"] < gw).to_numpy()
        tgt_mask = (cm["gameweek"] == gw).to_numpy()
        if not hist_mask.any() or not tgt_mask.any():
            continue
        hist, tgt = cm[hist_mask], cm[tgt_mask]
        rates = tables.league_rates(hist)
        e = tables.expected_actions(tgt, rates)
        a = actual[tgt_mask]
        acc.setdefault(("none", None, None), []).append(a - e)
        for hl in half_lives:
            s = _sums(hist, rates, hl).reindex(tgt["club"])
            raw, n = s["raw"].to_numpy(dtype=float), s["weight"].to_numpy(dtype=float)
            for k in ks:
                if k > 0:
                    f = np.where(np.isnan(raw), 1.0, (np.nan_to_num(n) * np.nan_to_num(raw) + k) / (np.nan_to_num(n) + k))
                else:
                    f = np.where(np.isnan(raw), 1.0, raw)
                acc.setdefault(("grid", hl, k), []).append(a - f * e)
    out = []
    for (kind, hl, k), errs in acc.items():
        err = np.concatenate(errs)
        out.append({"season": src.season, "half_life": hl, "k": k, "no_factor": kind == "none",
                    "club_matches": len(err), "rmse": float(np.sqrt(np.mean(err ** 2))),
                    "mae": float(np.mean(np.abs(err)))})
    return pd.DataFrame(out)


def best(grid: pd.DataFrame) -> pd.Series:
    """The grid row with the lowest RMSE (no-factor row excluded). A tie goes to the earlier row (less decay, less
    shrinkage come first in the grid)."""
    g = grid[~grid["no_factor"]]
    return g.loc[g["rmse"].idxmin()]


def defence_seasons(data_dir: Path = source.DATA_DIR) -> tuple[str | None, str | None]:
    """(tuning season, test season): the newest past season with defensive actions, and this season."""
    tuning = None
    for season in source.past.saved_seasons(data_dir):
        rows = source.read(None, season, data_dir).rows
        if rows["defensive_actions"].notna().any():
            tuning = season
    return tuning, source.this_season(data_dir)
