"""Steps 3b and 3b.1: fit the minutes formula on past seasons, and test it on a season it has not seen.

Run: python -m src.fpl.model.minutes.tune          (about 4 minutes; prints the tables only)
     python -m src.fpl.model.minutes.tune --save   (also writes weights.json)

1. Back-test rows for each training season (2023/24 to 2025/26): every gameweek, and TRAIN_HORIZONS
   gameweeks ahead. Each row's rules use only data from before its deadline.
2. Leave one season out: fit the formula on the other seasons and predict the season left out.
   The new-player table (step 3b.1) also comes from the other seasons only.
3. Step 3b.1's parts, each tested on the seasons left out (keep a part only if it lowers the error):
   - "skip": matches inside an absence do not count as his role (while he is out, they still count).
     Two inputs keep how much he missed before (model.MISSED_FEATURES).
   - "returns": the return inputs (out and back).
   - "price": a player's shares start from new players at his price band and position.
   Variants: step 3b (none of the parts), step 3b.1 (all parts), and step 3b.1 without each part.
   Also two simpler methods on the same rows (step 3b's comparison):
   - hand-set rules: recent form and long-run role mixed by hand. Recent form counts RECENT_NEXT for the
     next gameweek, and its weight fades by NEAR_FADE per gameweek ahead toward RECENT_FAR.
   - the baseline: the same minutes as his last match.
4. With --save: fit the formula with all parts on all training seasons and write weights.json.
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
PARTS = ("skip", "returns", "price")
VARIANTS = {
    "3b": (),
    "3b.1": PARTS,
    "without skip": ("returns", "price"),
    "without returns": ("skip", "price"),
    "without price": ("skip", "returns"),
}


def training_rows(data_dir=load.DATA_DIR, horizons=TRAIN_HORIZONS) -> pd.DataFrame:
    """Back-test rows with the raw history (see backtest.run) for every training season, GW1 to GW38."""
    return backtest.backtest_past(horizons=horizons, data_dir=data_dir, with_features=True, use_formula=False)


def new_player_table(rows: pd.DataFrame) -> dict:
    """The new-player shares by position and price band, from rows of players with no history (horizon 0)."""
    new = rows[(rows["matches"] == 0) & (rows["horizon"] == 0)]
    return model.new_player_table(new["position"], new["band"], new["bucket"])


def inputs(rows: pd.DataFrame, parts=PARTS, table: dict | None = None) -> np.ndarray:
    """The formula's design for back-test rows, with the parts of step 3b.1 in parts.
    Without "returns" (or "skip"), the return inputs (or the missed inputs) are left out of the design."""
    if "skip" in parts:
        c = model.choose_role(rows)
    else:
        c = pd.DataFrame({col: rows[f"all_{col}"].to_numpy(float) for col in model.ROLE_COLUMNS})
    for col in model.STATE_COLUMNS:
        c[col] = rows[col].to_numpy(float)
    priors = model.prior_shares(table if "price" in parts else None, rows["position"], rows["band"])
    f = model.role_features(c, priors)
    if "returns" in parts:
        f = np.hstack([f, model.return_features(c, rows["horizon"].to_numpy(float))])
    if "skip" in parts:
        f = np.hstack([f, model.missed_features(rows)])
    return model.design(f, rows["horizon"].to_numpy(float))


def fit(rows: pd.DataFrame, parts=PARTS, table: dict | None = None) -> np.ndarray:
    """The formula's weights, fitted on back-test rows."""
    return model.fit_formula(inputs(rows, parts, table), rows["bucket"].to_numpy(int))


def hand_set(rows: pd.DataFrame) -> np.ndarray:
    """The hand-set rules (step 3b): recent form and long-run role, mixed by a weight that fades with the horizon."""
    f = model.role_features(
        pd.DataFrame({col: rows["all_" + col].to_numpy(float) for col in model.ROLE_COLUMNS}),
        np.tile(np.asarray(model.NEW_PLAYER), (len(rows), 1)))
    a = RECENT_FAR + (RECENT_NEXT - RECENT_FAR) * model.NEAR_FADE ** rows["horizon"].to_numpy(float)
    return a[:, None] * np.exp(f[:, :4]) + (1 - a[:, None]) * np.exp(f[:, 4:8])


def leave_one_out(rows: pd.DataFrame, parts=PARTS) -> pd.DataFrame:
    """Each season predicted by a formula (and a new-player table) fitted on the other seasons.
    Adds the chances to a copy of rows."""
    out = rows.copy()
    p = np.zeros((len(rows), 4))
    for season in sorted(rows["season"].unique()):
        test = (rows["season"] == season).to_numpy()
        table = new_player_table(rows[~test])
        w = fit(rows[~test], parts, table)
        p[test] = model.apply_formula(w, inputs(rows[test], parts, table))
    return backtest.add_chances(out, p)


def worst_gap(bt: pd.DataFrame, min_matches: int = 50) -> tuple[float, int, int]:
    """The largest gap between predicted and real rate in calibration groups with min_matches+ rows,
    the number of groups outside their range, and the number of groups judged (see backtest.calibration)."""
    worst, outside, judged = 0.0, 0, 0
    for b in backtest.CAL_BUCKETS:
        cal = backtest.calibration(bt, b)
        cal = cal[cal["matches"] >= min_matches]
        judged += len(cal)
        if len(cal):
            worst = max(worst, float((cal["real"] - cal["predicted"]).abs().max()))
            outside += int(((cal["real"] < cal["low"]) | (cal["real"] > cal["high"])).sum())
    return worst, outside, judged


def mean_rps(bt: pd.DataFrame) -> float:
    return float(backtest.rps(bt[model.PROB_COLUMNS].to_numpy(float), bt["bucket"].to_numpy(int)).mean()) \
        if len(bt) else np.nan


def run_all(rows: pd.DataFrame, variants=VARIANTS) -> dict[str, pd.DataFrame]:
    """Each variant's left-out predictions: variant name -> rows with chances."""
    return {name: leave_one_out(rows, parts) for name, parts in variants.items()}


def by_horizon(preds: dict[str, pd.DataFrame], rows: pd.DataFrame) -> pd.DataFrame:
    """One row per horizon: the error (rps) of each variant, the hand-set rules and the baseline, on the rows
    where the player has an earlier match (the baseline needs one), and the calibration of step 3b.1."""
    rules = backtest.add_chances(rows.copy(), hand_set(rows))
    out = []
    for h in sorted(rows["horizon"].unique()):
        sel = (rows["horizon"] == h).to_numpy() & rows["base_bucket"].notna().to_numpy()
        row = {"horizon": int(h), "rows": int(sel.sum())}
        for name, p in preds.items():
            row[name] = mean_rps(p[sel])
        new = preds["3b.1"][sel]
        row["rules"] = mean_rps(rules[sel])
        row["baseline"] = float(backtest.errors(new).at["baseline", "rps"])
        row["minutes_3b"] = float(backtest.errors(preds["3b"][sel]).at["model", "minutes_rmse"])
        row["minutes_3b.1"] = float(backtest.errors(new).at["model", "minutes_rmse"])
        row["outside_3b"] = worst_gap(preds["3b"][sel])[1]
        row["outside_3b.1"], row["judged"] = worst_gap(new)[1:]
        out.append(row)
    return pd.DataFrame(out)


def groups(preds: dict[str, pd.DataFrame], rows: pd.DataFrame) -> pd.DataFrame:
    """The error (rps) of each variant on step 3b.1's groups of rows (next gameweek, and all horizons): all rows,
    the 5 matches after an absence (and split: the first match back given that he plays, because it is chosen by
    the outcome, and matches 2 to 5), players in an absence at the deadline, new players' first 3 matches."""
    first = (rows["after_t"] == 1).to_numpy()
    sets = {
        "All rows": np.ones(len(rows), bool),
        "5 matches after an absence": (rows["after_t"] >= 1).to_numpy(),
        "1st match back, given that he plays": first,
        "Matches 2 to 5 after an absence": (rows["after_t"] >= 2).to_numpy(),
        "In an absence at the deadline": (rows["out_len"] > 0).to_numpy(),
        "New players, first 3 matches": rows.index.isin(backtest.new_player_rows(rows).index),
    }
    out = []
    for label, sel in sets.items():
        for hl, hsel in (("next gameweek", (rows["horizon"] == 0).to_numpy()), ("all horizons", np.ones(len(rows), bool))):
            s = sel & hsel
            row = {"group": label, "horizons": hl, "rows": int(s.sum())}
            for name, p in preds.items():
                part = backtest.given_play(p[s]) if label.startswith("1st match back") else p[s]
                row[name] = mean_rps(part)
            out.append(row)
    return pd.DataFrame(out)


def return_calibration(bt: pd.DataFrame, min_matches: int = 50) -> pd.DataFrame:
    """Calibration of returning players (next gameweek), per absence length: groups judged and outside.
    The first match back is judged given that he plays (see backtest.return_rows)."""
    rr = backtest.return_rows(bt[bt["horizon"] == 0])
    cls = model.gap_class(rr["after_gap"])
    out = []
    for j, (_, _, name) in enumerate(model.GAP_CLASSES):
        worst, outside, judged = worst_gap(rr[cls == j], min_matches)
        out.append({"group": name, "rows": int((cls == j).sum()), "judged": judged, "outside": outside, "worst": worst})
    return pd.DataFrame(out)


def _print_tables(rows: pd.DataFrame, preds: dict[str, pd.DataFrame]) -> None:
    names = list(preds)
    print("1. By gameweeks ahead. Each season predicted by a formula fitted on the other seasons (left out).")
    print("Error: ranked probability score (lower is better), on players with an earlier match. "
          "Outside: calibration groups (50+ player-matches) outside their range.\n")
    table = by_horizon(preds, rows)
    print("| Gameweeks ahead | Player-matches | " + " | ".join(names) + " | Hand-set rules | Baseline | "
          "Minutes error: 3b | 3b.1 | Outside: 3b | 3b.1 |")
    print("|---|---|" + "---|" * (len(names) + 6))
    for _, r in table.iterrows():
        print(f"| {int(r['horizon'])} | {int(r['rows']):,} | " + " | ".join(f"{r[n]:.4f}" for n in names)
              + f" | {r['rules']:.4f} | {r['baseline']:.4f} | {r['minutes_3b']:.1f} | {r['minutes_3b.1']:.1f} | "
                f"{int(r['outside_3b'])} | {int(r['outside_3b.1'])} of {int(r['judged'])} |")
    print("\n2. Step 3b.1's groups (left out). Error: ranked probability score, all players in the group.\n")
    print("| Group | Gameweeks ahead | Player-matches | " + " | ".join(names) + " |")
    print("|---|---|---|" + "---|" * len(names))
    for _, r in groups(preds, rows).iterrows():
        print(f"| {r['group']} | {r['horizons']} | {int(r['rows']):,} | " + " | ".join(f"{r[n]:.4f}" for n in names) + " |")
    new = preds["3b.1"]
    print("\n3. Players back from absence (step 3b.1, left out, next gameweek). Real share → model.")
    print("1st back: given that he plays (it is the first match he plays).\n")
    print_returns(backtest.returns_table(new[new["horizon"] == 0]))
    print("\n4. Calibration of returning players (left out, next gameweek), per absence length.\n")
    print("| Matches missed | Player-matches | Groups judged | Outside | Largest gap |\n|---|---|---|---|---|")
    for _, r in return_calibration(new).iterrows():
        print(f"| {r['group']} | {int(r['rows']):,} | {int(r['judged'])} | {int(r['outside'])} | {r['worst']:.0%} |")


def print_returns(t: pd.DataFrame) -> None:
    """Print backtest.returns_table: real share → model, per absence length."""
    print("| Matches missed | Cases | 1st back: 60+ | 2nd: 60+ | 3rd: 60+ | 1st back: sub |\n|---|---|---|---|---|---|")
    for _, r in t.iterrows():
        cells = [f"{r[f'real_{c}']:.0%} → {r[f'model_{c}']:.0%}" if not np.isnan(r[f"real_{c}"]) else ""
                 for c in ("1", "2", "3", "sub")]
        print(f"| {r['group']} | {int(r['cases']):,} | " + " | ".join(cells) + " |")


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    seasons = backtest.training_seasons()
    if not seasons:
        print("No training seasons: data/past needs at least two saved seasons.")
        return 1
    rows = training_rows()
    print(f"Training seasons: {', '.join(seasons)}. {len(rows):,} player-matches over horizons "
          f"{', '.join(map(str, TRAIN_HORIZONS))}.\n")
    _print_tables(rows, run_all(rows))
    if "--save" in argv:
        table = new_player_table(rows)
        weights = fit(rows, PARTS, table)
        model.save_formula(weights, seasons, len(rows), table)
        print(f"\nSaved {model.WEIGHTS_FILE.name}: fitted on {len(rows):,} player-matches.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
