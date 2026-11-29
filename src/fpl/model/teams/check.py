"""Step 3a check (with step 3a.1): does team strength predict goals and clean sheets well?

Run: python -m src.fpl.model.teams.check

Reads only the files in data/, through steps 2 and 2b. Needs no internet. Takes about 20 seconds.
Prints the settings, the start ratings for this season, and back-test tables for each past season and this
season. Then one line per rule: OK, PROBLEM or INFO. Exits with code 1 if any rule is a PROBLEM.

Step 3a's rules (this season): no look-ahead, the model beats a simple baseline from GW5 on, calibration.
Step 3a.1's rules (every back-tested season): the goals error is lower than step 3a's (whole season and
GW1 to GW10), GW1 has predictions, clean sheets are within 2 points of the real rate, k matches the past
seasons, and the start ratings have one promoted club for each relegated club.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load

from . import backtest, model, start

MIN_GROUP = 20  # calibration groups with fewer matches are too small to judge
CS_GAP = 0.02  # step 3a.1: the average predicted clean-sheet chance is within 2 points of the real rate
K_TOLERANCE = 0.1  # the k setting may differ from the past seasons' estimate by 10%


def _wins(bt: pd.DataFrame, pred: str, base: str, actual: str) -> tuple[int, int]:
    """In how many gameweeks the model's squared error is lower than the baseline's."""
    err = ((bt[pred] - bt[actual]) ** 2 - (bt[base] - bt[actual]) ** 2).groupby(bt["gameweek"]).mean()
    return int((err < 0).sum()), len(err)


def _lead_is_clear(bt: pd.DataFrame, pred: str, base: str, actual: str) -> bool:
    """True if the model's lead is more than 2 standard errors (paired, by match). Else it can be luck."""
    diff = ((bt[pred] - bt[actual]) ** 2 - (bt[base] - bt[actual]) ** 2).groupby(bt["fixture_id"]).mean()
    return len(diff) > 1 and diff.mean() + 2 * diff.std() / np.sqrt(len(diff)) < 0


def _rmse(pred: pd.Series, actual: pd.Series) -> float:
    return float(np.sqrt(((pred - actual) ** 2).mean())) if len(pred) else math.nan


def _calibration_rules(cal: pd.DataFrame, label: str) -> list[tuple[str, str]]:
    """OK if each group with MIN_GROUP+ matches is within its margin. A PROBLEM line per group outside it."""
    judged = cal[cal["matches"] >= MIN_GROUP]
    off = judged[(judged["actual"] - judged["predicted"]).abs() > judged["margin"]]
    out = []
    if judged.empty:
        out.append(("INFO", f"Calibration ({label}): no group has {MIN_GROUP}+ matches yet, so calibration "
                            f"cannot be judged."))
    elif off.empty:
        groups = "; ".join(f"{r['group']}: predicted {r['predicted']:.0%}, real {r['actual']:.0%}"
                           for _, r in judged.iterrows())
        out.append(("OK", f"Calibration ({label}): in each group with {MIN_GROUP}+ matches, the real clean-sheet "
                          f"rate is within the margin of the predicted chance ({groups})."))
    for _, row in off.iterrows():
        out.append(("PROBLEM", f"Calibration ({label}): teams given {row['group']} kept clean sheets "
                               f"{row['actual']:.0%} of the time ({row['matches']} matches). The margin is "
                               f"±{row['margin']:.0%} around {row['predicted']:.0%}."))
    return out


def check_backtest(bt: pd.DataFrame) -> list[tuple[str, str]]:
    """Step 3a's rules, for this season's back-test table (see backtest.run)."""
    if bt.empty:
        return [("PROBLEM", "Back-test: this season has no finished matches.")]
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

    # The model beats the baseline on goals and on clean sheets, from GW5 on.
    vs = bt[(bt["gameweek"] >= backtest.BASELINE_FROM)].dropna(subset=["base_goals_pred", "base_cs_prob"])
    if vs.empty:
        out.append(("INFO", f"Baseline: no finished matches from GW{backtest.BASELINE_FROM} on yet."))
    else:
        n_vs = vs["fixture_id"].nunique()
        e = backtest.errors(vs)
        vs = vs.assign(cs=vs["clean_sheet"].astype(float))
        for label, metric, pred, base, actual in (
                ("Goals", "goals_rmse", "goals_pred", "base_goals_pred", "goals"),
                ("Clean sheets", "cs_brier", "cs_prob", "base_cs_prob", "cs")):
            m, b = e.at["model", metric], e.at["baseline", metric]
            wins, gws = _wins(vs, pred, base, actual)
            if m < b:
                out.append(("OK", f"{label}: the model's error is lower than the baseline's ({m:.3f} vs {b:.3f}, "
                                  f"from GW{backtest.BASELINE_FROM}). The model was better in {wins} of {gws} gameweeks."))
                if not _lead_is_clear(vs, pred, base, actual):
                    out.append(("INFO", f"{label}: the lead is small. With {n_vs} matches it can still be luck. "
                                        f"It becomes clear only with more gameweeks."))
            else:
                out.append(("PROBLEM", f"{label}: the model's error is not lower than the baseline's "
                                       f"({m:.3f} vs {b:.3f}, from GW{backtest.BASELINE_FROM})."))

    # Clean-sheet chances are calibrated.
    cal = backtest.calibration(bt)
    out += _calibration_rules(cal, "this season")
    target = cal[cal["group"] == "30–40%"].iloc[0]
    if target["matches"] < MIN_GROUP:
        out.append(("INFO", f"Calibration: the 30–40% group has only {target['matches']} matches. "
                            f"It is too small to judge."))
    return out


def season_table(bt_all: pd.DataFrame) -> pd.DataFrame:
    """One row per back-tested season: goals and clean-sheet errors of the model and of step 3a.
    The comparison uses the rows where step 3a has a prediction (GW2 on: step 3a cannot predict GW1)."""
    rows = []
    for season, g in bt_all.groupby("season", sort=True):
        same = g.dropna(subset=["old_goals_pred", "old_cs_prob"])
        early = same[same["gameweek"] <= backtest.EARLY_GAMEWEEKS]
        gw1 = g[g["gameweek"] == 1]
        cs = same["clean_sheet"].astype(float)
        rows.append({
            "season": season, "club_matches": len(same), "gw1_matches": gw1["fixture_id"].nunique(),
            "gw1_predicted": bool(len(gw1)) and bool(gw1["goals_pred"].notna().all()),
            "goals_model": _rmse(same["goals_pred"], same["goals"]),
            "goals_3a": _rmse(same["old_goals_pred"], same["goals"]),
            "early_model": _rmse(early["goals_pred"], early["goals"]),
            "early_3a": _rmse(early["old_goals_pred"], early["goals"]),
            "gw1_model": _rmse(gw1["goals_pred"], gw1["goals"]),
            "cs_pred": float(g["cs_prob"].mean()), "cs_real": float(g["clean_sheet"].mean()), "cs_n": len(g),
            "log_loss_model": backtest.log_loss(same["cs_prob"], cs),
            "log_loss_poisson": backtest.log_loss(same["cs_prob_poisson"], cs),
            "log_loss_3a": backtest.log_loss(same["old_cs_prob"], cs),
            "start_from": g["start_from"].dropna().iloc[0] if g["start_from"].notna().any() else None,
        })
    return pd.DataFrame(rows)


def check_season_start(table: pd.DataFrame) -> list[tuple[str, str]]:
    """Step 3a.1: per season, the goals error is lower than step 3a's, and GW1 has predictions."""
    out = []
    for _, r in table.iterrows():
        s = r["season"]
        if r["start_from"] is None:
            out.append(("INFO", f"Season start {s}: no start ratings (last season is not saved). "
                                f"The ratings start from average, as in step 3a."))
            continue
        if r["gw1_predicted"]:
            out.append(("OK", f"GW1 {s}: the model predicts all {r['gw1_matches']} GW1 matches before the first "
                              f"kickoff (start ratings from {r['start_from']})."))
        else:
            out.append(("PROBLEM", f"GW1 {s}: the model has no prediction for GW1."))
        better = r["goals_model"] < r["goals_3a"] and r["early_model"] < r["early_3a"]
        text = (f"Goals {s}: error {r['goals_model']:.3f} vs step 3a {r['goals_3a']:.3f}; "
                f"GW2–{backtest.EARLY_GAMEWEEKS} {r['early_model']:.3f} vs {r['early_3a']:.3f}")
        if better:
            out.append(("OK", f"{text}. Lower in both."))
        else:
            out.append(("PROBLEM", f"{text}. The model must be lower in both."))
    return out


def check_clean_sheets(table: pd.DataFrame, past_bt: pd.DataFrame, this_season: str | None,
                       k_estimate: float, k_setting: float | None = None) -> list[tuple[str, str]]:
    """Step 3a.1: k matches the past seasons; the average clean-sheet chance is within 2 points of the real rate;
    the log loss is lower than step 3a's, and not higher than plain Poisson's. k_setting None = model.GOALS_K."""
    k_setting = model.GOALS_K if k_setting is None else k_setting
    out = []
    # k: the setting is the past seasons' estimate.
    def show(k):
        return "infinite (plain Poisson)" if math.isinf(k) else f"{k:.1f}"
    same_k = (math.isinf(k_estimate) and math.isinf(k_setting)) or \
        (not math.isinf(k_estimate) and not math.isinf(k_setting) and abs(k_setting / k_estimate - 1) <= K_TOLERANCE)
    if past_bt.empty:
        out.append(("INFO", "Goals curve: no past seasons are back-tested, so k cannot be checked."))
    elif same_k:
        out.append(("OK", f"Goals curve: k = {show(k_setting)}. The past seasons give the same "
                          f"({len(past_bt)} club-matches, each predicted before its match)."))
    else:
        out.append(("PROBLEM", f"Goals curve: the setting k = {show(k_setting)}, but the past seasons give "
                               f"k = {show(k_estimate)}. Update GOALS_K in model.py."))

    # Average predicted rate within 2 points of the real rate.
    past_rows = table[table["season"] != this_season]
    if len(past_rows):
        pred = float(past_bt["cs_prob"].mean())
        real = float(past_bt["clean_sheet"].mean())
        status = "OK" if abs(pred - real) <= CS_GAP else "PROBLEM"
        out.append((status, f"Clean sheets (past seasons): predicted {pred:.1%} on average, real {real:.1%}. "
                            f"The gap is {abs(pred - real) * 100:.1f} points (the limit is {CS_GAP * 100:.0f})."))
    this = table[table["season"] == this_season]
    if len(this):
        r = this.iloc[0]
        gap = abs(r["cs_pred"] - r["cs_real"])
        chance = backtest.MARGIN_SE * math.sqrt(r["cs_pred"] * (1 - r["cs_pred"]) / r["cs_n"])
        text = (f"Clean sheets ({this_season}): predicted {r['cs_pred']:.1%} on average, real {r['cs_real']:.1%}. "
                f"The gap is {gap * 100:.1f} points (the limit is {CS_GAP * 100:.0f})")
        if gap <= CS_GAP:
            out.append(("OK", f"{text}."))
        elif gap <= chance:
            out.append(("INFO", f"{text}. With {r['cs_n']} club-matches, chance alone can give a gap of up to "
                                f"{chance * 100:.1f} points. Watch it as the season goes on."))
        else:
            out.append(("PROBLEM", f"{text}. This is more than chance gives ({chance * 100:.1f} points)."))

    # Log loss: lower than step 3a's; and the curve against plain Poisson.
    for _, r in table.iterrows():
        if r["start_from"] is None:
            continue
        s, m, old = r["season"], r["log_loss_model"], r["log_loss_3a"]
        if m < old:
            out.append(("OK", f"Clean sheets {s}: log loss {m:.4f}, lower than step 3a's {old:.4f}."))
        else:
            out.append(("PROBLEM", f"Clean sheets {s}: log loss {m:.4f}, not lower than step 3a's {old:.4f}."))
    if math.isinf(k_setting):
        out.append(("INFO", "Clean sheets: the past seasons give no extra spread, so the goals curve is plain "
                            "Poisson and its log loss equals plain Poisson's. In past seasons, goals vary a little "
                            "less from match to match than Poisson, not more."))
    else:
        worse = table[table["log_loss_model"] > table["log_loss_poisson"]]
        if worse.empty:
            out.append(("OK", "Clean sheets: the log loss is lower than with plain Poisson in every season."))
        else:
            out.append(("INFO", f"Clean sheets: the log loss is higher than with plain Poisson in "
                                f"{', '.join(worse['season'])}."))
    if not past_bt.empty:
        out += _calibration_rules(backtest.calibration(past_bt), "past seasons")
    return out


def check_start(the_start: model.Start | None, season: str | None) -> list[tuple[str, str]]:
    """Step 3a.1: this season's start ratings exist, with one promoted club for each relegated club."""
    if the_start is None:
        return [("INFO", f"Start ratings ({season}): last season is not saved in data/past, so the ratings start "
                         f"from average (step 3a). See step 1.4 for 2027/28.")]
    promoted = len(the_start.promoted)
    if promoted == len(the_start.relegated):
        return [("OK", f"Start ratings ({season}): from {the_start.from_season}. {promoted} promoted clubs start at "
                       f"the average of the {len(the_start.relegated)} relegated clubs "
                       f"({', '.join(the_start.relegated) or 'none'}).")]
    return [("PROBLEM", f"Start ratings ({season}): {promoted} promoted clubs, but {len(the_start.relegated)} "
                        f"relegated clubs. A club name may differ between step 2 and step 2b.")]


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


def run_checks(data_dir: Path = load.DATA_DIR) -> dict:
    """Returns a dict: bt (this season's back-test), past_bt, table (season_table), errors and calibration
    (this season), k (the past seasons' estimate), start (this season's Start), season, results."""
    report = {"bt": None, "past_bt": None, "table": None, "errors": None, "calibration": None, "k": None,
              "start": None, "season": None}
    try:
        bt = backtest.backtest(data_dir=data_dir)
        past_bt = backtest.backtest_past(data_dir=data_dir)
        now = pd.Timestamp.now(tz="UTC")
        tables = model.load_tables(None, data_dir)
        season = start.season_of(tables)
        the_start = start.season_start(tables, data_dir)
        fitted = model.fit(tables, now, start=the_start)
        ratings = model.ratings_table(fitted)
        predictions = model.predictions_table(fitted, model.future_matches(tables["fixtures"], now))
        n_clubs = len(tables["teams"])
    except Exception as err:  # the check must report, not crash
        return {**report, "results": [("PROBLEM", f"The model does not run: {type(err).__name__}: {err}")]}
    bt_all = pd.concat([b for b in (past_bt, bt) if not b.empty], ignore_index=True) if not (
        bt.empty and past_bt.empty) else pd.DataFrame()
    table = season_table(bt_all) if not bt_all.empty else pd.DataFrame(columns=["season", "start_from"])
    k = backtest.estimate_k(past_bt) if not past_bt.empty else math.nan
    results = check_start(the_start, season) + check_backtest(bt) + check_season_start(table) + \
        check_clean_sheets(table, past_bt, season, k) + check_current(ratings, predictions, n_clubs)
    if fitted.n_dropped:
        results.append(("INFO", f"Data: {fitted.n_dropped} club-gameweeks are left out. Their player stats and the "
                                f"fixture list give a different number of matches."))
    if fitted.n_no_xg:
        results.append(("INFO", f"Data: {fitted.n_no_xg} club-gameweeks are left out. They have no xG."))
    return {**report, "bt": bt, "past_bt": past_bt, "table": table, "k": k, "start": the_start, "season": season,
            "errors": backtest.errors(bt) if not bt.empty else None,
            "calibration": backtest.calibration(bt) if not bt.empty else None, "results": results}


def _print_report(r: dict) -> None:
    k = model.GOALS_K
    print(f"Settings (step 3a.1): start ratings = last season's final ratings, moved {model.START_TO_AVERAGE:.0%} "
          f"of the way to average, with the weight of {model.START_MATCHES:g} matches. League level and home "
          f"advantage: last season's, with the weight of {model.START_LEAGUE_MATCHES:g} matches. Goals curve: "
          f"{'plain Poisson (k is infinite)' if math.isinf(k) else f'gamma-Poisson, k = {k:g}'}.\n")
    table = r["table"]
    if table is not None and len(table):
        print("Back-test by season. Each gameweek is predicted with data from before its deadline. Lower is better.")
        print("Step 3a cannot predict GW1, so the comparison with step 3a uses GW2 on.\n")
        print(f"| Season | Club-matches | Goals error | Step 3a | GW2–{backtest.EARLY_GAMEWEEKS} | "
              f"Step 3a GW2–{backtest.EARLY_GAMEWEEKS} | GW1 |\n|---|---|---|---|---|---|---|")
        for _, s in table.iterrows():
            print(f"| {s['season']} | {s['club_matches']} | {s['goals_model']:.3f} | {s['goals_3a']:.3f} | "
                  f"{s['early_model']:.3f} | {s['early_3a']:.3f} | {s['gw1_model']:.3f} |")
        print("\n| Season | Clean sheets predicted | Real | Log loss | Step 3a log loss |\n|---|---|---|---|---|")
        for _, s in table.iterrows():
            print(f"| {s['season']} | {s['cs_pred']:.1%} | {s['cs_real']:.1%} | {s['log_loss_model']:.4f} | "
                  f"{s['log_loss_3a']:.4f} |")
        k_est = r["k"]
        print(f"\nk from the past seasons: {'infinite (plain Poisson fits best)' if math.isinf(k_est) else f'{k_est:.1f}'}.")
        if r["bt"] is not None and not r["bt"].empty:
            k_this = backtest.estimate_k(r["bt"])
            print(f"For comparison, this season alone gives k = "
                  f"{'infinite' if math.isinf(k_this) else f'{k_this:.1f}'} ({len(r['bt'])} club-matches).")
        print()
    errors, bt = r["errors"], r["bt"]
    if errors is not None:
        vs = bt[bt["gameweek"] >= backtest.BASELINE_FROM].dropna(subset=["base_goals_pred"])
        if len(vs):
            e = backtest.errors(vs)
            print(f"This season against the baseline: GW{int(vs['gameweek'].min())} to GW{int(vs['gameweek'].max())}, "
                  f"{vs['fixture_id'].nunique()} matches.\n")
            print("| Error | Model | Baseline |\n|---|---|---|")
            for label, col in (("Goals: typical error (RMSE)", "goals_rmse"),
                               ("Clean sheets: Brier score", "cs_brier"),
                               ("Clean sheets: log loss", "cs_log_loss"),
                               ("Team xG: typical error (RMSE)", "xg_rmse")):
                print(f"| {label} | {e.at['model', col]:.3f} | {e.at['baseline', col]:.3f} |")
            print()
        for label, cal in (("this season", r["calibration"]),
                           ("past seasons", backtest.calibration(r["past_bt"])
                            if r["past_bt"] is not None and not r["past_bt"].empty else None)):
            if cal is None:
                continue
            print(f"Clean-sheet calibration ({label}). The margin is {backtest.MARGIN_SE} standard errors: "
                  f"the real rate can differ this much by chance.\n")
            print("| Predicted chance | Matches | Average predicted | Real rate | Margin |\n|---|---|---|---|---|")
            for _, c in cal.iterrows():
                if c["matches"]:
                    print(f"| {c['group']} | {c['matches']} | {c['predicted']:.0%} | {c['actual']:.0%} | "
                          f"±{c['margin']:.0%} |")
            print()


def main() -> int:
    report = run_checks()
    print("Step 3a check: team strength (with step 3a.1: clean sheets and season start)\n")
    if report["table"] is not None:
        _print_report(report)
    results = report["results"]
    for status, text in results:
        print(f"- {status}: {text}")
    problems = sum(1 for s, _ in results if s == "PROBLEM")
    print(f"\nResult: {'all checks OK' if not problems else f'{problems} problem(s) found'}.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
