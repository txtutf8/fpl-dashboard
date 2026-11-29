"""Step 3b: fit the minutes formula on past seasons, and test it on a season it has not seen.

Run: python -m src.fpl.model.minutes.tune          (about 1 minute; prints the tables only)
     python -m src.fpl.model.minutes.tune --save   (also writes weights.json)

1. Back-test rows for each training season (2023/24 to 2025/26): every gameweek, and TRAIN_HORIZONS
   gameweeks ahead. Each row's rules use only data from before its deadline.
2. Leave one season out: fit the formula on the other seasons and predict the season left out.
   Compare it with two simpler methods on the same rows:
   - hand-set rules: recent form and long-run role mixed by hand. Recent form counts RECENT_NEXT for the
     next gameweek, and its weight fades by NEAR_FADE per gameweek ahead toward RECENT_FAR.
   - the baseline: the same minutes as his last match.
3. With --save: fit the formula on all training seasons and write weights.json.
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from src.fpl import load

from . import backtest, model

TRAIN_HORIZONS = (0, 1, 2, 3, 5, 8, 12, 20)
RECENT_NEXT = 0.85  # hand-set rules: weight of recent form for the next gameweek
RECENT_FAR = 0.25  # hand-set rules: weight of recent form far ahead


def training_rows(data_dir=load.DATA_DIR, horizons=TRAIN_HORIZONS) -> pd.DataFrame:
    """Back-test rows with the rule values (f_0 to f_12) for every training season, GW1 to GW38."""
    return backtest.backtest_past(horizons=horizons, data_dir=data_dir, with_features=True, use_formula=False)


def _features(rows: pd.DataFrame) -> np.ndarray:
    return rows[[f"f_{j}" for j in range(len(model.FEATURES))]].to_numpy(float)


def fit(rows: pd.DataFrame) -> np.ndarray:
    """The formula's weights, fitted on back-test rows."""
    return model.fit_formula(model.design(_features(rows), rows["horizon"].to_numpy(float)), rows["bucket"].to_numpy(int))


def hand_set(rows: pd.DataFrame) -> np.ndarray:
    """The hand-set rules: recent form and long-run role, mixed by a weight that fades with the horizon."""
    f = _features(rows)
    a = RECENT_FAR + (RECENT_NEXT - RECENT_FAR) * model.NEAR_FADE ** rows["horizon"].to_numpy(float)
    return a[:, None] * np.exp(f[:, :4]) + (1 - a[:, None]) * np.exp(f[:, 4:8])


def leave_one_out(rows: pd.DataFrame) -> pd.DataFrame:
    """Each season predicted by a formula fitted on the other seasons. Adds the chances to a copy of rows."""
    out = rows.copy()
    p = np.zeros((len(rows), 4))
    for season in sorted(rows["season"].unique()):
        test = (rows["season"] == season).to_numpy()
        w = fit(rows[~test])
        p[test] = model.apply_formula(w, model.design(_features(rows[test]), rows.loc[test, "horizon"].to_numpy(float)))
    return backtest.add_chances(out, p)


def worst_gap(bt: pd.DataFrame, min_matches: int = 50) -> tuple[float, int]:
    """The largest gap between predicted and real rate in calibration groups with min_matches+ rows,
    and the number of groups outside their range (see backtest.calibration)."""
    worst, outside = 0.0, 0
    for b in backtest.CAL_BUCKETS:
        cal = backtest.calibration(bt, b)
        cal = cal[cal["matches"] >= min_matches]
        if len(cal):
            worst = max(worst, float((cal["real"] - cal["predicted"]).abs().max()))
            outside += int(((cal["real"] < cal["low"]) | (cal["real"] > cal["high"])).sum())
    return worst, outside


def compare(rows: pd.DataFrame) -> pd.DataFrame:
    """One row per horizon: the error (rps) and calibration of the formula (left-out season), the hand-set
    rules and the baseline. Rows where the player has no earlier match are left out (no baseline)."""
    formula = leave_one_out(rows)
    rules = backtest.add_chances(rows.copy(), hand_set(rows))
    out = []
    for h in sorted(rows["horizon"].unique()):
        sel = (rows["horizon"] == h).to_numpy()
        ef, er = backtest.errors(formula[sel]), backtest.errors(rules[sel])
        out.append({"horizon": int(h), "rows": int(ef.at["model", "n"]),
                    "formula": ef.at["model", "rps"], "rules": er.at["model", "rps"], "baseline": ef.at["baseline", "rps"],
                    "formula_minutes": ef.at["model", "minutes_rmse"], "rules_minutes": er.at["model", "minutes_rmse"],
                    "baseline_minutes": ef.at["baseline", "minutes_rmse"],
                    "formula_gap": worst_gap(formula[sel])[0], "rules_gap": worst_gap(rules[sel])[0],
                    "formula_outside": worst_gap(formula[sel])[1], "rules_outside": worst_gap(rules[sel])[1]})
    return pd.DataFrame(out)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    seasons = backtest.training_seasons()
    if not seasons:
        print("No training seasons: data/past needs at least two saved seasons.")
        return 1
    rows = training_rows()
    print(f"Training seasons: {', '.join(seasons)}. {len(rows):,} player-matches over horizons "
          f"{', '.join(map(str, TRAIN_HORIZONS))}.\n")
    table = compare(rows)
    print("Each season predicted by a formula fitted on the other seasons (left out). Lower is better.")
    print("Error: ranked probability score. Gap: the largest calibration gap (groups with 50+ player-matches).")
    print("Outside: calibration groups whose real rate is outside the group's range.\n")
    print("| Gameweeks ahead | Player-matches | Formula | Hand-set rules | Baseline | Minutes error: formula | "
          "Rules | Baseline | Gap: formula | Rules | Outside: formula | Rules |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for _, r in table.iterrows():
        print(f"| {int(r['horizon'])} | {int(r['rows']):,} | {r['formula']:.4f} | {r['rules']:.4f} | {r['baseline']:.4f} | "
              f"{r['formula_minutes']:.1f} | {r['rules_minutes']:.1f} | {r['baseline_minutes']:.1f} | "
              f"{r['formula_gap']:.0%} | {r['rules_gap']:.0%} | {int(r['formula_outside'])} | {int(r['rules_outside'])} |")
    if "--save" in argv:
        weights = fit(rows)
        model.save_formula(weights, seasons, len(rows))
        print(f"\nSaved {model.WEIGHTS_FILE.name}: fitted on {len(rows):,} player-matches.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
