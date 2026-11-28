"""Step 3a check: does team strength predict goals and clean sheets better than a simple baseline?

Run: python -m src.fpl.model.teams.check

Reads only the files in data/, through step 2. Needs no internet.
Prints the back-test errors for the model and the baseline, and a clean-sheet calibration table.
Then one line per rule: OK, PROBLEM or INFO. Exits with code 1 if any rule is a PROBLEM.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load

from . import backtest, model

MIN_GROUP = 20  # calibration groups with fewer matches are too small to judge


def _wins(bt: pd.DataFrame, pred: str, base: str, actual: str) -> tuple[int, int]:
    """In how many gameweeks the model's squared error is lower than the baseline's."""
    err = ((bt[pred] - bt[actual]) ** 2 - (bt[base] - bt[actual]) ** 2).groupby(bt["gameweek"]).mean()
    return int((err < 0).sum()), len(err)


def _lead_is_clear(bt: pd.DataFrame, pred: str, base: str, actual: str) -> bool:
    """True if the model's lead is more than 2 standard errors (paired, by match). Else it can be luck."""
    diff = ((bt[pred] - bt[actual]) ** 2 - (bt[base] - bt[actual]) ** 2).groupby(bt["fixture_id"]).mean()
    return len(diff) > 1 and diff.mean() + 2 * diff.std() / np.sqrt(len(diff)) < 0


def check_backtest(bt: pd.DataFrame) -> list[tuple[str, str]]:
    """The rules in the step 3a "Done when" list, for a back-test table (see backtest.backtest)."""
    if bt.empty:
        return [("PROBLEM", f"Back-test: no finished matches from GW{backtest.FIRST_GAMEWEEK} on.")]
    out = []
    first, last, n = int(bt["gameweek"].min()), int(bt["gameweek"].max()), bt["fixture_id"].nunique()

    # Each prediction uses only data from before that gameweek.
    leak = bt[(bt["last_gameweek"] >= bt["gameweek"]) | (bt["last_kickoff"] >= bt["as_of"])]
    if len(leak):
        out.append(("PROBLEM", f"No look-ahead: {leak['fixture_id'].nunique()} predictions use data from their own "
                               f"gameweek or later (GW {', '.join(map(str, sorted(set(leak['gameweek']))))})."))
    else:
        out.append(("OK", f"No look-ahead: each GW N prediction uses only GW1 to GW N-1, and only matches "
                          f"that kicked off before the GW N deadline. GW{first} to GW{last}, {n} matches."))

    # The model beats the baseline on goals and on clean sheets.
    e = backtest.errors(bt)
    bt = bt.assign(cs=bt["clean_sheet"].astype(float))
    for label, metric, pred, base, actual in (
            ("Goals", "goals_rmse", "goals_pred", "base_goals_pred", "goals"),
            ("Clean sheets", "cs_brier", "cs_prob", "base_cs_prob", "cs")):
        m, b = e.at["model", metric], e.at["baseline", metric]
        wins, gws = _wins(bt, pred, base, actual)
        if m < b:
            out.append(("OK", f"{label}: the model's error is lower than the baseline's ({m:.3f} vs {b:.3f}). "
                              f"The model was better in {wins} of {gws} gameweeks."))
            if not _lead_is_clear(bt, pred, base, actual):
                out.append(("INFO", f"{label}: the lead is small. With {n} matches it can still be luck. "
                                    f"It becomes clear only with more gameweeks."))
        else:
            out.append(("PROBLEM", f"{label}: the model's error is not lower than the baseline's ({m:.3f} vs {b:.3f})."))

    # Clean-sheet chances are calibrated.
    cal = backtest.calibration(bt)
    judged = cal[cal["matches"] >= MIN_GROUP]
    off = judged[(judged["actual"] - judged["predicted"]).abs() > judged["margin"]]
    target = cal[cal["group"] == "30–40%"].iloc[0]
    if judged.empty:
        out.append(("INFO", f"Calibration: no group has {MIN_GROUP}+ matches yet, so calibration cannot be judged."))
    elif off.empty:
        groups = "; ".join(f"{r['group']}: predicted {r['predicted']:.0%}, real {r['actual']:.0%}"
                           for _, r in judged.iterrows())
        out.append(("OK", f"Calibration: in each group with {MIN_GROUP}+ matches, the real clean-sheet rate is "
                          f"within the margin of the predicted chance ({groups})."))
    for _, row in off.iterrows():
        out.append(("PROBLEM", f"Calibration: teams given {row['group']} kept clean sheets {row['actual']:.0%} "
                               f"of the time ({row['matches']} matches). The margin is ±{row['margin']:.0%} "
                               f"around {row['predicted']:.0%}."))
    if target["matches"] < MIN_GROUP:
        out.append(("INFO", f"Calibration: the 30–40% group has only {target['matches']} matches. "
                            f"It is too small to judge."))
    return out


def check_current(ratings: pd.DataFrame, predictions: pd.DataFrame, n_clubs: int) -> list[tuple[str, str]]:
    """The tables for now: one rating per club, sensible numbers, one prediction per future match."""
    problems = []
    if list(ratings.columns) != list(model.COLUMNS["team_ratings"]) or \
            list(predictions.columns) != list(model.COLUMNS["match_predictions"]):
        problems.append("the columns differ from the step 3a file")
    if len(ratings) != n_clubs or ratings["team_id"].duplicated().any():
        problems.append(f"team_ratings has {len(ratings)} rows for {n_clubs} clubs")
    if predictions["fixture_id"].duplicated().any():
        problems.append("a match has more than one prediction")
    goals = predictions[["home_goals_pred", "away_goals_pred"]]
    chances = predictions[["home_cs_prob", "away_cs_prob"]]
    if goals.isna().any().any() or (goals <= 0).any().any() or (goals > 6).any().any():
        problems.append("a predicted goal number is empty, 0 or below, or above 6")
    if chances.isna().any().any() or (chances <= 0).any().any() or (chances >= 1).any().any():
        problems.append("a clean-sheet chance is empty, or not between 0 and 1")
    if problems:
        return [("PROBLEM", f"Current tables: {'; '.join(problems)}.")]
    gw = ratings["as_of_gameweek"].iloc[0]
    return [("OK", f"Current tables: {len(ratings)} club ratings and {len(predictions)} future matches "
                   f"(ratings for GW{gw}). Goals and chances are in range.")]


def run_checks(data_dir: Path = load.DATA_DIR):
    """Returns (back-test table, errors table, calibration table, results)."""
    try:
        bt = backtest.backtest(data_dir=data_dir)
        now = pd.Timestamp.now(tz="UTC")
        tables = model.load_tables(None, data_dir)
        fitted = model.fit(tables, now)
        ratings = model.ratings_table(fitted)
        predictions = model.predictions_table(fitted, model.future_matches(tables["fixtures"], now))
        n_clubs = len(tables["teams"])
    except Exception as err:  # the check must report, not crash
        return None, None, None, [("PROBLEM", f"The model does not run: {type(err).__name__}: {err}")]
    results = check_backtest(bt) + check_current(ratings, predictions, n_clubs)
    if fitted.n_dropped:
        results.append(("INFO", f"Data: {fitted.n_dropped} club-gameweeks are left out. Their player stats and the "
                                f"fixture list give a different number of matches."))
    errors = backtest.errors(bt) if not bt.empty else None
    calibration = backtest.calibration(bt) if not bt.empty else None
    return bt, errors, calibration, results


def main() -> int:
    bt, errors, calibration, results = run_checks()
    print("Step 3a check: team strength\n")
    if errors is not None:
        first, last = int(bt["gameweek"].min()), int(bt["gameweek"].max())
        print(f"Back-test: GW{first} to GW{last}, {bt['fixture_id'].nunique()} matches. "
              f"Each gameweek is predicted with data from before its deadline. Lower is better.\n")
        print("| Error | Model | Baseline |\n|---|---|---|")
        for label, col in (("Goals: typical error (RMSE)", "goals_rmse"),
                           ("Clean sheets: Brier score", "cs_brier"),
                           ("Clean sheets: log loss", "cs_log_loss"),
                           ("Team xG: typical error (RMSE)", "xg_rmse")):
            print(f"| {label} | {errors.at['model', col]:.3f} | {errors.at['baseline', col]:.3f} |")
        print(f"\nClean-sheet calibration (model). The margin is {backtest.MARGIN_SE} standard errors: "
              f"the real rate can differ this much by chance.\n")
        print("| Predicted chance | Matches | Average predicted | Real rate | Margin |\n|---|---|---|---|---|")
        for _, r in calibration.iterrows():
            if r["matches"]:
                print(f"| {r['group']} | {r['matches']} | {r['predicted']:.0%} | {r['actual']:.0%} | ±{r['margin']:.0%} |")
        print()
    for status, text in results:
        print(f"- {status}: {text}")
    problems = sum(1 for s, _ in results if s == "PROBLEM")
    print(f"\nResult: {'all checks OK' if not problems else f'{problems} problem(s) found'}.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
