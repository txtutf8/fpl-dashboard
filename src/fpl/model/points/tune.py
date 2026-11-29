"""Step 3d: repeat the test that chose main's settings. It saves nothing.

Run: python -m src.fpl.model.points.tune   (about 1 minute)

The back-test rows (backtest.py: past seasons and this season, each gameweek projected at its deadline) with
main's settings and with one setting changed at a time. Lower is better. The step file has the result.
"""

from __future__ import annotations

import sys

from . import backtest, engine

VARIANTS = {
    "main (factors on, assists 0.90, goals 0.96)": engine.Settings(),
    "no bucket factors": engine.Settings(bucket_factors={k: list(v) for k, v in engine.NO_BUCKET_FACTORS.items()}),
    "assists per goal 0.85": engine.Settings(assists_per_goal=0.85),
    "assists per goal 0.95": engine.Settings(assists_per_goal=0.95),
    "goals per goal 1.00 (own goals count)": engine.Settings(player_goals_per_goal=1.0),
}


def main() -> int:
    rows = backtest.backtest()
    seasons = sorted(rows["season"].unique())
    print("Step 3d settings test: average error / typical error per player per gameweek (lower is better)\n")
    print(f"  {'Settings':<44}" + "".join(f"{s:>16}" for s in seasons + ["all"]))
    for name, settings in VARIANTS.items():
        bt = backtest.add_projection(rows, settings)
        cells = []
        for s in seasons + ["all"]:
            e = backtest.errors(bt if s == "all" else bt[bt["season"] == s])
            cells.append(f"{e['mae']:.4f}/{e['rmse']:.4f}")
        print(f"  {name:<44}" + "".join(f"{c:>16}" for c in cells))
    return 0


if __name__ == "__main__":
    sys.exit(main())
