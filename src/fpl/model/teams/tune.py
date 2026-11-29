"""Step 3a.1: how the start-rating settings were chosen. Repeats the test on whole past seasons.

Run: python -m src.fpl.model.teams.tune   (about 5 minutes; reads only data/, writes nothing)

For each pair of settings, it back-tests 2023/24 to 2025/26 (GW1 to GW38, each gameweek with data from before
its deadline) and prints the goals error (RMSE, lower is better):
- to_average: how far last season's final ratings move toward average (0 = not at all, 1 = all the way).
- start_matches: how many matches the start ratings count as.
The settings in model.py are the pair with the lowest error. The check reports the result of that pair.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load, past

from . import backtest, model, start

TO_AVERAGE = (0.0, 0.15, 0.3, 0.45, 0.6, 0.8, 1.0)
START_MATCHES = (3, 6, 10, 15, 20, 30)


def _cached(season: backtest.Season) -> backtest.Season:
    """The same season, but each set of tables is loaded only once."""
    store: dict = {}
    load_tables = season.tables_at

    def tables_at(as_of):
        if as_of not in store:
            store[as_of] = load_tables(as_of)
        return store[as_of]
    return replace(season, tables_at=tables_at)


def grid(seasons: list[str] | None = None, to_average=TO_AVERAGE, start_matches=START_MATCHES,
         data_dir: Path = load.DATA_DIR) -> pd.DataFrame:
    """One row per pair of settings: to_average, start_matches, rmse (GW1 to GW38), rmse_gw1_10, xg_rmse."""
    saved = past.saved_seasons(data_dir)
    if seasons is None:
        seasons = [s for s in saved if start.previous_season(s) in saved]
    cached = [_cached(backtest.past_season(s, data_dir)) for s in seasons]
    rows = []
    for ta in to_average:
        for sm in start_matches:
            bt = pd.concat([backtest.run(s, 1, data_dir, to_average=ta, start_matches=sm) for s in cached],
                           ignore_index=True)
            err = (bt["goals_pred"] - bt["goals"]) ** 2
            has_xg = bt["xg"].notna()
            rows.append({"to_average": ta, "start_matches": sm, "rmse": float(np.sqrt(err.mean())),
                         "rmse_gw1_10": float(np.sqrt(err[bt["gameweek"] <= backtest.EARLY_GAMEWEEKS].mean())),
                         "xg_rmse": float(np.sqrt(((bt.loc[has_xg, "goals_pred"] - bt.loc[has_xg, "xg"]) ** 2).mean()))})
    return pd.DataFrame(rows)


def main() -> int:
    print("Step 3a.1 tuning: goals error (RMSE) on whole past seasons. Lower is better.\n")
    table = grid()
    for col, label in (("rmse", "GW1 to GW38"), ("rmse_gw1_10", "GW1 to GW10")):
        pivot = table.pivot(index="to_average", columns="start_matches", values=col)
        print(f"{label}. Rows: share of the way to average. Columns: weight in matches.\n")
        print("| To average | " + " | ".join(str(c) for c in pivot.columns) + " |")
        print("|---|" + "---|" * len(pivot.columns))
        for ta, row in pivot.iterrows():
            print(f"| {ta:.0%} | " + " | ".join(f"{v:.4f}" for v in row) + " |")
        print()
    best = table.loc[table["rmse"].idxmin()]
    print(f"Lowest error: {best['to_average']:.0%} of the way to average, {best['start_matches']:g} matches "
          f"(RMSE {best['rmse']:.4f}).")
    print(f"Settings in model.py: {model.START_TO_AVERAGE:.0%} of the way to average, {model.START_MATCHES:g} matches.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
