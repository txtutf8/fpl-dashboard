"""Steps 3b, 3b.1 and 3b.2: fit the minutes formula on past seasons, and test it on a season it has not seen.

Run: python -m src.fpl.model.minutes.tune          (about 8 minutes; prints the tables only)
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
   Step 3b.2's parts (the back-test rows are made twice: with and without the club rule):
   - "club": the regular-starter test of an absence counts only matches at the club of the run.
   - "keepers": a team's keepers share one place (model.one_keeper). The limit comes from the other seasons.
   Variants: step 3b (none of the parts), step 3b.1, step 3b.2 (all parts), and step 3b.2 without each of its parts.
   (Step 3b.1's own tests without each of its parts are in its step file.)
   Also two simpler methods on the same rows (step 3b's comparison):
   - hand-set rules: recent form and long-run role mixed by hand. Recent form counts RECENT_NEXT for the
     next gameweek, and its weight fades by NEAR_FADE per gameweek ahead toward RECENT_FAR.
   - the baseline: the same minutes as his last match.
4. With --save: fit the formula with all parts on all training seasons and write weights.json, with the
   new-player table and the keepers' limit from the same seasons.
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
PARTS_3B1 = ("skip", "returns", "price")
PARTS = PARTS_3B1 + ("club", "keepers")
VARIANTS = {
    "3b": (),
    "3b.1": PARTS_3B1,
    "3b.2": PARTS,
    "without club": PARTS_3B1 + ("keepers",),
    "without keepers": PARTS_3B1 + ("club",),
}


def training_rows(data_dir=load.DATA_DIR, horizons=TRAIN_HORIZONS, same_club: bool = True) -> pd.DataFrame:
    """Back-test rows with the raw history (see backtest.run) for every training season, GW1 to GW38.
    same_club: step 3b.2's club rule for absences (the "club" part)."""
    return backtest.backtest_past(horizons=horizons, data_dir=data_dir, with_features=True, use_formula=False,
                                  same_club=same_club)


def both_rows(data_dir=load.DATA_DIR, horizons=TRAIN_HORIZONS) -> dict[bool, pd.DataFrame]:
    """The training rows with (True) and without (False) the club rule. The same player-matches in the same order."""
    rows = {flag: training_rows(data_dir, horizons, flag) for flag in (True, False)}
    a, b = rows[True], rows[False]
    same = ["season", "made_for", "gameweek", "horizon", "key"]
    if len(a) != len(b) or not a[same].reset_index(drop=True).equals(b[same].reset_index(drop=True)):
        raise RuntimeError("The rows with and without the club rule differ. They must be the same player-matches.")
    return rows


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
    """Each season predicted by a formula (and a new-player table) fitted on the other seasons, then the keeper rule
    if "keepers" is in parts. Adds the chances to a copy of rows. rows: made with the club rule if "club" is in
    parts (see both_rows)."""
    out = rows.copy()
    p = np.zeros((len(rows), 4))
    for season in sorted(rows["season"].unique()):
        test = (rows["season"] == season).to_numpy()
        table = new_player_table(rows[~test])
        w = fit(rows[~test], parts, table)
        p[test] = model.apply_formula(w, inputs(rows[test], parts, table))
    out = backtest.add_chances(out, p)
    return with_keepers(out) if "keepers" in parts else out


def with_keepers(preds: pd.DataFrame) -> pd.DataFrame:
    """Left-out predictions after the keeper rule. Each season's keepers' limit comes from the other seasons."""
    p = preds[model.PROB_COLUMNS].to_numpy(float).copy()
    for season in sorted(preds["season"].unique()):
        test = (preds["season"] == season).to_numpy()
        limit = backtest.keeper_limit(preds[~test])["limit"]
        p[test] = backtest.keeper_chances(preds[test], p[test], limit)
    return backtest.add_chances(preds.copy(), p)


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


def run_all(rows: dict[bool, pd.DataFrame], variants=VARIANTS) -> dict[str, pd.DataFrame]:
    """Each variant's left-out predictions: variant name -> rows with chances. rows: both_rows().
    Variants that differ only in "keepers" share one fit."""
    out, fits = {}, {}
    for name, parts in variants.items():
        base = tuple(x for x in parts if x != "keepers")
        if base not in fits:
            fits[base] = leave_one_out(rows["club" in parts], base)
        out[name] = with_keepers(fits[base]) if "keepers" in parts else fits[base]
    return out


def by_horizon(preds: dict[str, pd.DataFrame], rows: pd.DataFrame) -> pd.DataFrame:
    """One row per horizon: the error (rps) of each variant, the hand-set rules and the baseline, on the rows
    where the player has an earlier match (the baseline needs one), and the minutes error and calibration of
    steps 3b.1 and 3b.2."""
    rules = backtest.add_chances(rows.copy(), hand_set(rows))
    out = []
    for h in sorted(rows["horizon"].unique()):
        sel = (rows["horizon"] == h).to_numpy() & rows["base_bucket"].notna().to_numpy()
        row = {"horizon": int(h), "rows": int(sel.sum())}
        for name, p in preds.items():
            row[name] = mean_rps(p[sel])
        old, new = preds["3b.1"][sel], preds["3b.2"][sel]
        row["rules"] = mean_rps(rules[sel])
        row["baseline"] = float(backtest.errors(new).at["baseline", "rps"])
        row["minutes_3b.1"] = float(backtest.errors(old).at["model", "minutes_rmse"])
        row["minutes_3b.2"] = float(backtest.errors(new).at["model", "minutes_rmse"])
        row["outside_3b.1"] = worst_gap(old)[1]
        row["outside_3b.2"], row["judged"] = worst_gap(new)[1:]
        out.append(row)
    return pd.DataFrame(out)


def groups(preds: dict[str, pd.DataFrame], rows: pd.DataFrame) -> pd.DataFrame:
    """The error (rps) of each variant on groups of rows (next gameweek, and all horizons): all rows,
    the 5 matches after an absence (and split: the first match back given that he plays, because it is chosen by
    the outcome, and matches 2 to 5), players in an absence at the deadline, new players' first 3 matches (step
    3b.1); movers' first 10 matches at the new club, and keepers (step 3b.2). Also the minutes error (RMSE)."""
    first = (rows["after_t"] == 1).to_numpy()
    sets = {
        "All rows": np.ones(len(rows), bool),
        "5 matches after an absence": (rows["after_t"] >= 1).to_numpy(),
        "1st match back, given that he plays": first,
        "Matches 2 to 5 after an absence": (rows["after_t"] >= 2).to_numpy(),
        "In an absence at the deadline": (rows["out_len"] > 0).to_numpy(),
        "New players, first 3 matches": rows.index.isin(backtest.new_player_rows(rows).index),
        "Movers, first 10 matches at the new club": (rows["club_t"] >= 1).to_numpy(),
        "Keepers": (rows["position"] == "GK").to_numpy(),
    }
    out = []
    for label, sel in sets.items():
        for hl, hsel in (("next gameweek", (rows["horizon"] == 0).to_numpy()), ("all horizons", np.ones(len(rows), bool))):
            s = sel & hsel
            row = {"group": label, "horizons": hl, "rows": int(s.sum())}
            for name, p in preds.items():
                part = backtest.given_play(p[s]) if label.startswith("1st match back") else p[s]
                row[name] = mean_rps(part)
                row[f"minutes {name}"] = float(np.sqrt(((p[s]["expected_minutes"] - p[s]["minutes"]) ** 2).mean())) \
                    if s.any() else np.nan
            out.append(row)
    return pd.DataFrame(out)


def group_calibration(preds: dict[str, pd.DataFrame], names=("3b.1", "3b.2"), min_matches: int = 50) -> pd.DataFrame:
    """Calibration (left out, next gameweek) of step 3b.2's groups: keepers, and movers' first 10 matches at the new
    club. One row per group and variant: player-matches, groups judged, outside, largest gap."""
    out = []
    for label, pick in (("Keepers", backtest.keeper_rows), ("Movers, first 10 matches", backtest.mover_rows)):
        for name in names:
            g = pick(preds[name][preds[name]["horizon"] == 0])
            worst, outside, judged = worst_gap(g, min_matches)
            out.append({"group": label, "variant": name, "rows": len(g), "judged": judged, "outside": outside,
                        "worst": worst})
    return pd.DataFrame(out)


def keeper_sum_table(preds: dict[str, pd.DataFrame], names=("3b.1", "3b.2")) -> pd.DataFrame:
    """The keepers' chances to play added up per team and match (left out, next gameweek): share above 1.1, highest."""
    out = []
    for name in names:
        s = backtest.keeper_sums(preds[name][preds[name]["horizon"] == 0])
        out.append({"variant": name, "team_matches": len(s), "above_1_1": float((s > 1.1).mean()),
                    "highest": float(s.max()), "average": float(s.mean())})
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
          "Minutes error: 3b.1 | 3b.2 | Outside: 3b.1 | 3b.2 |")
    print("|---|---|" + "---|" * (len(names) + 6))
    for _, r in table.iterrows():
        print(f"| {int(r['horizon'])} | {int(r['rows']):,} | " + " | ".join(f"{r[n]:.4f}" for n in names)
              + f" | {r['rules']:.4f} | {r['baseline']:.4f} | {r['minutes_3b.1']:.2f} | {r['minutes_3b.2']:.2f} | "
                f"{int(r['outside_3b.1'])} | {int(r['outside_3b.2'])} of {int(r['judged'])} |")
    print("\n2. Groups (left out). Error: ranked probability score, all players in the group. "
          "Then the minutes error (RMSE) of steps 3b.1 and 3b.2.\n")
    print("| Group | Gameweeks ahead | Player-matches | " + " | ".join(names) + " | Minutes: 3b.1 | 3b.2 |")
    print("|---|---|---|" + "---|" * (len(names) + 2))
    for _, r in groups(preds, rows).iterrows():
        print(f"| {r['group']} | {r['horizons']} | {int(r['rows']):,} | " + " | ".join(f"{r[n]:.4f}" for n in names)
              + f" | {r['minutes 3b.1']:.2f} | {r['minutes 3b.2']:.2f} |")
    print("\n3. Step 3b.2's groups: calibration (left out, next gameweek).\n")
    print("| Group | Variant | Player-matches | Groups judged | Outside | Largest gap |\n|---|---|---|---|---|---|")
    for _, r in group_calibration(preds).iterrows():
        print(f"| {r['group']} | {r['variant']} | {int(r['rows']):,} | {int(r['judged'])} | {int(r['outside'])} | "
              f"{r['worst']:.0%} |")
    print("\n| Keepers added up per team and match (next gameweek) | Team-matches | Above 110% | Highest | Average |"
          "\n|---|---|---|---|---|")
    for _, r in keeper_sum_table(preds).iterrows():
        print(f"| {r['variant']} | {int(r['team_matches']):,} | {r['above_1_1']:.1%} | {r['highest']:.0%} | "
              f"{r['average']:.0%} |")
    new = preds["3b.2"]
    print("\n4. Players back from absence (step 3b.2, left out, next gameweek). Real share → model.")
    print("1st back: given that he plays (it is the first match he plays).\n")
    print_returns(backtest.returns_table(new[new["horizon"] == 0]))
    print("\n5. Calibration of returning players (step 3b.2, left out, next gameweek), per absence length.\n")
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
    both = both_rows()
    rows = both[True]
    keepers = backtest.keeper_limit(rows)
    print(f"Training seasons: {', '.join(seasons)}. {len(rows):,} player-matches over horizons "
          f"{', '.join(map(str, TRAIN_HORIZONS))}.")
    print(f"Keepers' limit (step 3b.2): {keepers['limit']:.4f} keepers play per team and match "
          f"({keepers['with_two']} of {keepers['team_matches']:,} team-matches had a keeper substitution).\n")
    _print_tables(rows, run_all(both))
    if "--save" in argv:
        table = new_player_table(rows)
        weights = fit(rows, PARTS, table)
        model.save_formula(weights, seasons, len(rows), table, keepers)
        print(f"\nSaved {model.WEIGHTS_FILE.name}: fitted on {len(rows):,} player-matches.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
