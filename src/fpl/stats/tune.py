"""Step 4.4: choose the club defence factor's weights, and record them with the back-test that chose them.

Run: python -m src.fpl.stats.tune   (about 10 seconds; reads data/, writes src/fpl/stats/defence_weights.json)

- Tuning season: the newest past season with CBIT, recoveries and tackles (2025/26: FPL added them that season).
- The grid: half-life (club matches; none = no decay) x k (shrinkage toward 1.0, in club matches). backtest.py.
- The chosen pair has the lowest typical error (RMSE) on the tuning season. This season is a test the choice never
  saw: only the chosen pair and "no factor" are recorded for it.
The check (python -m src.fpl.stats.check) runs the grid again and says if the recorded pair is no longer the best.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from . import backtest, source, tables


def _num(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), 4)


def run(data_dir: Path = source.DATA_DIR, path: Path = tables.WEIGHTS_FILE, today: str | None = None) -> dict:
    tuning, test = backtest.defence_seasons(data_dir)
    if tuning is None:
        raise SystemExit("No past season has CBIT, recoveries and tackles: the weights cannot be chosen.")
    grid = backtest.defence_grid(source.read(None, tuning, data_dir))
    pick = backtest.best(grid)
    base = grid[grid["no_factor"]].iloc[0]
    out = {
        "about": ("Step 4.4: the club defence factor's weights. Made by python -m src.fpl.stats.tune. half_life: a "
                  "match counts 0.5 ** (newer matches of the club / half_life); null = every match counts 1. k: "
                  "shrinkage toward 1.0, in club matches. Chosen by the lowest typical error (RMSE) on the tuning "
                  "season; the test season never took part in the choice. See src/fpl/stats/backtest.py."),
        "made_on": today or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "tuning_season": tuning,
        "first_gameweek": backtest.FIRST_GAMEWEEK,
        "grid": {"half_life": list(backtest.HALF_LIVES), "k": list(backtest.KS)},
        "chosen": {"half_life": None if pick["half_life"] is None or np.isnan(pick["half_life"]) else pick["half_life"],
                   "k": float(pick["k"])},
        "tuning": {"club_matches": int(pick["club_matches"]), "rmse": _num(pick["rmse"]), "mae": _num(pick["mae"]),
                   "rmse_no_factor": _num(base["rmse"]), "mae_no_factor": _num(base["mae"])},
        "results": [{"half_life": None if r.half_life is None or np.isnan(r.half_life) else r.half_life,
                     "k": float(r.k), "rmse": _num(r.rmse), "mae": _num(r.mae)}
                    for r in grid[~grid["no_factor"]].itertuples()],
    }
    if test and test != tuning:
        tg = backtest.defence_grid(source.read(None, test, data_dir), half_lives=(out["chosen"]["half_life"],),
                                   ks=(out["chosen"]["k"],))
        if len(tg):
            chosen, none = tg[~tg["no_factor"]].iloc[0], tg[tg["no_factor"]].iloc[0]
            out["test"] = {"season": test, "club_matches": int(chosen["club_matches"]), "rmse": _num(chosen["rmse"]),
                           "mae": _num(chosen["mae"]), "rmse_no_factor": _num(none["rmse"]),
                           "mae_no_factor": _num(none["mae"])}
    Path(path).write_text(json.dumps(out, indent=1) + "\n")
    return out


def main() -> int:
    out = run()
    c, t = out["chosen"], out["tuning"]
    hl = "no decay" if c["half_life"] is None else f"half-life {c['half_life']:g} matches"
    print(f"Chosen on {out['tuning_season']}: {hl}, k {c['k']:g}. Typical error {t['rmse']} against {t['rmse_no_factor']} "
          f"with no factor ({t['club_matches']} club-matches).")
    if "test" in out:
        x = out["test"]
        print(f"Test on {x['season']}: {x['rmse']} against {x['rmse_no_factor']} with no factor "
              f"({x['club_matches']} club-matches).")
    print(f"Written: {tables.WEIGHTS_FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
