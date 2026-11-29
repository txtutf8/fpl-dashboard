"""Steps 3c and 3b.1 check: do the player rates predict the next 4 gameweeks better than the season average?

Run: python -m src.fpl.model.rates.check

Reads only the files in data/, through steps 2 and 2b. Needs no internet. Takes about 1 minute.
Prints the settings, the back-test against the baseline ("his season average"), the finishing-factor tests,
the return-from-absence test and the calibration of the defensive-contribution chance.
Then one line per rule: OK, PROBLEM or INFO. Exits with code 1 if any rule is a PROBLEM.

The step's rules:
- No look-ahead: each prediction uses only gameweeks before its deadline.
- The rates beat the season average for xG and xA over the next 4 gameweeks (this season, and past seasons).
  Past seasons: also bonus, saves, card points and defensive actions.
- Finishing factor: used only if it lowers the error of projected goals by more than chance (2 standard errors).
  The repeat test prints how much of a player's gap between goals and xG repeats in the second half of a season.
- Return from absence: tested against players with no absence. Used only if it lowers the error.
- Defensive-contribution chance: calibrated in 90-minute and 60-89-minute matches.
- Shrinkage: a player with 90 minutes in total gets rates close to his position's average.
- The current table follows the contract.
- Step 3b.1: new signings' xG and xA in their first 4 gameweeks have a lower error when the rates start from their
  price band and position than from their position's average (past seasons).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load, past

from . import backtest, model

MIN_GROUP = 50  # calibration groups with fewer matches are too small to judge
MIN_Z = 2.0  # the finishing factor must lower the error by at least 2 standard errors
MAX_OWN_WEIGHT = 1 / 3  # shrinkage: 90 minutes may move a rate at most a third of the way from the position average
MIN_CODE_SHARE = 0.9  # below this share of players with a code, past seasons barely join this season
PENALTY_XG = 0.76  # FPL's penalty xG is 0.79: a missed penalty with less xG means penalties are not in FPL's xG


def _name(stat: str) -> str:
    """The stat's name inside a sentence: "xG", "xA", "bonus", "card points"."""
    name = backtest.STAT_NAMES[stat]
    return name if stat in ("xg", "xa") else name.lower()


def _better(e: dict) -> bool:
    return bool(e["n_base"]) and e["model_base"] < e["base"]


def check_backtest(bt: pd.DataFrame) -> list[tuple[str, str]]:
    """This season: look-ahead, xG and xA against the season average, and the other rates."""
    if bt.empty:
        return [("PROBLEM", f"Back-test: this season has no finished gameweek from GW{backtest.FIRST_GAMEWEEK} on.")]
    out = []
    first, last = int(bt["made_for"].min()), int(bt["made_for"].max())
    leak = bt[bt["newest"] >= bt["made_for"]]
    if len(leak):
        out.append(("PROBLEM", f"No look-ahead: {len(leak)} predictions use data from their own gameweek or later "
                               f"(GW {', '.join(map(str, sorted(set(leak['made_for']))))})."))
    else:
        out.append(("OK", f"No look-ahead: the rates for GW N use only gameweeks before GW N. "
                          f"Deadlines GW{first} to GW{last}, {len(bt):,} player-matches."))
    for stat in ("xg", "xa"):
        e = backtest.compare(bt, stat)
        name = backtest.STAT_NAMES[stat]
        if not e["n_base"]:
            out.append(("PROBLEM", f"{name}: no player has minutes this season before a deadline, so there is no baseline."))
            continue
        text = (f"{name} (this season, next 4 gameweeks): the model's error is {e['model_base']:.4f}, "
                f"the season average's {e['base']:.4f} ({e['n_base']:,} player-deadlines)")
        out.append(("OK", f"{text}. The model is better.") if _better(e) else ("PROBLEM", f"{text}. The model must be better."))
    worse = [_name(s) for s in ("bonus", "saves", "cards", "dc")
             if backtest.compare(bt, s)["n_base"] and not _better(backtest.compare(bt, s))]
    if worse:
        out.append(("INFO", f"Other rates (this season): the season average is better for {', '.join(worse)}. "
                            f"This season is short; the past seasons decide."))
    else:
        out.append(("OK", "Other rates (this season): the model beats the season average for bonus, saves, "
                          "card points and defensive actions."))
    return out


def check_past(pb: pd.DataFrame) -> list[tuple[str, str]]:
    """Past seasons (from GW5): every rate beats the season average."""
    if pb.empty:
        return [("INFO", "Past seasons: none saved with a season before it, so they are not back-tested.")]
    sel = pb[pb["made_for"] >= backtest.FIRST_GAMEWEEK]
    worse, judged = [], []
    for stat in backtest.STATS:
        e = backtest.compare(sel, stat)
        if not e["n_base"]:
            continue
        judged.append(_name(stat))
        if not _better(e):
            worse.append(_name(stat))
    seasons = ", ".join(sorted(sel["season"].unique()))
    if worse:
        return [("PROBLEM", f"Past seasons ({seasons}): the season average is better for {', '.join(worse)}.")]
    return [("OK", f"Past seasons ({seasons}): the model beats the season average for {', '.join(judged)}.")]


def check_finishing(fin: dict, settings: model.Settings = model.SETTINGS) -> list[tuple[str, str]]:
    """The finishing factor: used only if it lowers the error of projected goals by MIN_Z standard errors."""
    if not fin["n"] or np.isnan(fin["z"]):
        return [("INFO", "Finishing factor: no back-test data, so it is not tested.")]
    k = model.FINISHING_TEST_XG if settings.finishing_prior_xg is None else settings.finishing_prior_xg
    text = (f"projected goals with a factor (pulled toward 1.0 with {k:g} xG) have an error of {fin['with']:.4f}, "
            f"without {fin['without']:.4f} ({fin['n']:,} player-deadlines). The gain is {fin['z']:.1f} standard errors")
    clear = fin["z"] >= MIN_Z
    if settings.finishing_prior_xg is None:
        if clear:
            return [("INFO", f"Finishing factor: 1.0 for all players, but {text}: more than chance. "
                             f"Test the factor as a variant.")]
        return [("OK", f"Finishing factor: 1.0 for all players. Test: {text} (needs {MIN_Z:g}): within chance.")]
    if clear:
        return [("OK", f"Finishing factor: used. {text}.")]
    return [("PROBLEM", f"Finishing factor: used, but {text} (needs {MIN_Z:g}). Set it to 1.0 for all players.")]


def check_repeat(results: dict[str, dict]) -> list[tuple[str, str]]:
    """The repeat test: how much of the first-half gap between goals and xG repeats in the second half."""
    rs = [r for r in results.values() if r["players"]]
    if not rs:
        return [("INFO", "Repeat test: no season has both halves with xG yet.")]
    share = backtest.pooled_share(rs)
    players = sum(r["players"] for r in rs)
    return [("OK", f"Repeat test ({', '.join(s for s, r in results.items() if r['players'])}): {share:.0%} of a "
                   f"player's gap between goals and xG in the first half of a season repeats in the second half "
                   f"({players} players with {backtest.REPEAT_MIN_XG:g}+ xG in each half). The rest is luck.")]


def check_returns(table: pd.DataFrame, test: dict) -> list[tuple[str, str]]:
    """Return from absence: tested against players with no absence. Used only if it lowers the error."""
    if not test["matches"] or np.isnan(test["without"]):
        return [("INFO", "Return from absence: not enough past seasons to test it.")]
    ret = table[table["group"].str.contains("missed")]
    ratios = ", ".join(f"{r.group} {r.ratio:.2f}" for r in ret.itertuples() if r.matches)
    control = table.iloc[0]["ratio"]
    text = (f"Real xG + xA divided by the model's, first 3 matches back: {ratios}; players with no absence "
            f"{control:.2f}. With a return effect the error is {test['with']:.4f}, without {test['without']:.4f} "
            f"(lower in {test['seasons_better']} of {test['seasons']} seasons, each predicted from the others)")
    lowers = test["with"] < test["without"] and test["seasons_better"] > test["seasons"] / 2
    if model.RETURN_EFFECT:
        return [("OK", f"Return from absence: used. {text}.")] if lowers else \
            [("PROBLEM", f"Return from absence: used, but it does not lower the error. {text}.")]
    if lowers:
        return [("INFO", f"Return from absence: not used, but it would lower the error. {text}. "
                         f"Test it as a variant.")]
    return [("OK", f"Return from absence: not used, because it does not lower the error. {text}.")]


def check_dc(bt: pd.DataFrame, pb: pd.DataFrame) -> list[tuple[str, str]]:
    """Calibration of the defensive-contribution chance, in 90-minute and 60-89-minute matches."""
    both = pd.concat([x for x in (pb, bt) if not x.empty], ignore_index=True) if len(pb) or len(bt) else pd.DataFrame()
    if both.empty or both["dc"].notna().sum() == 0:
        return [("INFO", "Defensive contributions: no season with the stats, so the chance is not tested.")]
    out, judged = [], 0
    for bucket in ("90", "60-89"):
        cal = backtest.dc_calibration(both, bucket)
        cal = cal[cal["matches"] >= MIN_GROUP]
        judged += len(cal)
        for r in cal[(cal["real"] < cal["low"]) | (cal["real"] > cal["high"])].itertuples():
            out.append(("PROBLEM", f"Defensive contributions: players given {r.group} in {bucket}-minute matches "
                                   f"reached the threshold {r.real:.0%} of the time ({r.matches} matches). "
                                   f"The range is {r.low:.0%} to {r.high:.0%}."))
    seasons = ", ".join(sorted(both.dropna(subset=["dc"])["season"].unique()))
    if judged == 0:
        return [("INFO", f"Defensive contributions: no group has {MIN_GROUP}+ matches yet.")]
    if not out:
        out.append(("OK", f"Defensive contributions ({seasons}): all {judged} groups with {MIN_GROUP}+ matches are "
                          f"inside their range, in 90-minute and 60-89-minute matches."))
    return out


def check_new_signings(pb: pd.DataFrame, bt: pd.DataFrame) -> list[tuple[str, str]]:
    """Step 3b.1: new signings' first 4 gameweeks, with the start from price band and position against the start from
    the position's average. Past seasons: xG and xA must be lower (PROBLEM if not). This season: INFO."""
    out = []
    for label, data, must in (("past seasons", pb, True), ("this season", bt, False)):
        t = backtest.new_signings(data) if data is not None and len(data) else pd.DataFrame()
        if t.empty or not t["windows"].sum():
            out.append(("INFO", f"New signings ({label}): no player without history in the back-test."))
            continue
        t = t.set_index("stat")
        text = (f"New signings ({label}, first 4 gameweeks, {int(t.at['xg', 'windows']):,} players): xG error "
                f"{t.at['xg', 'model']:.4f} with the start from price and position, {t.at['xg', 'position_average']:.4f} "
                f"from the position's average; xA {t.at['xa', 'model']:.4f} against {t.at['xa', 'position_average']:.4f}")
        lower = all(t.at[s, "model"] < t.at[s, "position_average"] for s in ("xg", "xa"))
        same = all(abs(t.at[s, "model"] - t.at[s, "position_average"]) < 1e-12 for s in ("xg", "xa"))
        if not must:
            note = (" The saved lists (with prices) start on 28 Nov 2026, so this season's back-test has no prices yet."
                    if same else "")
            out.append(("INFO", f"{text}.{note}"))
        elif lower:
            out.append(("OK", f"{text}. Price and position help."))
        else:
            out.append(("PROBLEM", f"{text}. Price and position must lower the error of xG and xA."))
    return out


def own_weights(history: model.History) -> dict[str, float]:
    """How far 90 minutes move each rate from the position average toward the player's own rate (0 to 1).
    A made-up player with one 90-minute match in an average team, far from the average in every rate."""
    key = -(10 ** 12)
    on = history.on_pitch_per_match
    t = pd.DataFrame(0.0, index=pd.Index([key], name="key"), columns=history.table.columns)
    own = {"xg": 1.0, "xa": 1.0, "bonus": 3.0, "saves": 9.0, "cards": 3.0, "dc_def": 30.0, "dc_att": 30.0}
    for rate, value in own.items():
        den = on.get(rate, 1.0) if rate in ("xg", "xa") else 1.0
        den = 1.0 if np.isnan(den) else den
        t.loc[key, f"{rate}_num"], t.loc[key, f"{rate}_den"] = value * den, den
    h = model.History(history.season, t, history.averages, history.on_pitch_per_match, settings=history.settings)
    # band_factors stay empty: the test is about the shrinkage toward the position's average
    out = {}
    for rate, pos, col in (("xg", "MID", "xg_share"), ("xa", "MID", "xa_share"), ("bonus", "MID", "bonus_90"),
                           ("saves", "GK", "saves_90"), ("cards", "MID", "cards_90")):
        avg = history.averages[rate].get(pos, history.averages[rate].get("all", 0.0))
        r = model.rates(h, [key], [pos])[col].iloc[0]
        out[rate] = float((r - avg) / (own[rate] - avg))
    s = history.settings
    out["dc"] = 1.0 / (1.0 + s.prior_matches["dc"])  # dc_90 is not in the table: the same formula, per 90 minutes
    return out


def check_shrinkage(history: model.History) -> list[tuple[str, str]]:
    """A player with 90 minutes gets rates close to his position's average: at most MAX_OWN_WEIGHT of the way."""
    if not history.averages.get("xg"):
        return [("INFO", "Shrinkage: no history, so there are no position averages.")]
    w = own_weights(history)
    text = ", ".join(f"{_name(k)} {v:.0%}" for k, v in w.items())
    if max(w.values()) <= MAX_OWN_WEIGHT + 1e-9:
        return [("OK", f"Shrinkage: 90 minutes move a rate at most a third of the way from the position average "
                       f"to the player's own rate ({text}).")]
    return [("PROBLEM", f"Shrinkage: 90 minutes move a rate more than a third of the way ({text}).")]


def check_current(table: pd.DataFrame, plist: pd.DataFrame) -> list[tuple[str, str]]:
    """The current table: contract columns, one row per player in the newest list, sensible values."""
    if table.empty:
        return [("PROBLEM", "Current table: no rows. Is there a saved player list?")]
    if list(table.columns) != list(model.COLUMNS["player_rates"]):
        return [("PROBLEM", "Current table: the columns differ from the step 3c file.")]
    problems = []
    if table["player_id"].duplicated().any():
        problems.append("a player has two rows")
    if set(table["player_id"]) != set(plist["player_id"].dropna()):
        problems.append(f"{len(table)} rows, but the newest player list has {plist['player_id'].nunique()} players")
    rates = table[model.RATE_COLUMNS]
    if rates.isna().any().any() or (rates < 0).any().any():
        problems.append("a rate is empty or below 0")
    for col in ("xg_share", "xa_share", "dc_prob_90", "dc_prob_60_89"):
        if (table[col] > 1).any():
            problems.append(f"{col} is above 1")
    if (table["dc_prob_60_89"] > table["dc_prob_90"] + 1e-12).any():
        problems.append("a chance in 60-89 minutes is above the chance in 90 minutes")
    gk = table["position"] == "GK"
    if (table.loc[gk, ["dc_prob_90", "dc_prob_60_89"]] != 0).any().any():
        problems.append("a goalkeeper has a defensive-contribution chance")
    if (table.loc[~gk, "saves_90"] != 0).any():
        problems.append("an outfield player has saves")
    if problems:
        return [("PROBLEM", f"Current table: {'; '.join(problems)}.")]
    return [("OK", f"Current table: {len(table)} players, as of GW{int(table['as_of_gameweek'].dropna().max())} "
                   f"(the next gameweek). One row each, all rates filled.")
            if table["as_of_gameweek"].notna().any() else
            ("OK", f"Current table: {len(table)} players. One row each, all rates filled.")]


def penalty_xg(data_dir: Path = load.DATA_DIR) -> tuple[int, int]:
    """Matches with a missed penalty (single-match gameweeks, with xG), and how many of them have xG of at least
    PENALTY_XG. If FPL's xG holds penalties, every such match has at least 0.79."""
    parts = [load.player_gameweeks(data_dir=data_dir)]
    parts += [past.player_gameweeks(s, data_dir=data_dir) for s in past.saved_seasons(data_dir)]
    pg = pd.concat([p[["n_fixtures", "penalties_missed", "xg"]] for p in parts], ignore_index=True)
    pg = pg[(pg["n_fixtures"] == 1) & (pg["penalties_missed"].fillna(0) > 0)].dropna(subset=["xg"])
    return len(pg), int((pg["xg"].astype(float) >= PENALTY_XG).sum())


def info_lines(plist: pd.DataFrame, codes: dict, history: model.History, penalties: tuple[int, int]) -> list:
    """Facts that are not problems: player codes, players with no history, penalties in FPL's xG."""
    out = []
    if len(plist):
        with_code = plist["player_id"].astype(int).isin(codes).mean()
        if with_code < MIN_CODE_SHARE:
            out.append(("INFO", f"Player codes: {with_code:.0%} of the players have a code, so past seasons barely "
                                f"join this season. The first daily file with codes (step 2.1) fixes this. "
                                f"Until then the rates use this season only."))
        keys = model.player_keys(plist["player_id"], codes).astype("int64")
        new = int((~keys.isin(history.table.index)).sum())
        if new:
            out.append(("INFO", f"New players: {new} players have no match in the history. Their rates start from "
                                f"their position's average times their price band's factor (step 3b.1). Their own "
                                f"matches then take over."))
    n, high = penalties
    if n:
        if high == n:
            out.append(("INFO", f"Penalties: FPL's xG includes penalties. All {n} matches with a missed penalty have "
                                f"xG of 0.79 or more. The data has no penalty goals, so the finishing test uses all "
                                f"goals and all xG."))
        else:
            out.append(("INFO", f"Penalties: {n - high} of {n} matches with a missed penalty have xG below "
                                f"{PENALTY_XG}. FPL's xG may not include every penalty."))
    return out


def run_checks(data_dir: Path = load.DATA_DIR) -> dict:
    """Returns a dict: bt (this season's back-test), pb (past seasons), finishing, repeat, returns, return_test,
    table (current player_rates), history, results."""
    report = {"bt": None, "pb": None, "finishing": None, "repeat": None, "returns": None, "return_test": None,
              "table": None, "history": None}
    try:
        bt = backtest.backtest(data_dir=data_dir)
        pb, seasons = backtest.backtest_past(data_dir=data_dir)
        both = pd.concat([x for x in (pb[pb["made_for"] >= backtest.FIRST_GAMEWEEK] if len(pb) else pb, bt)
                          if not x.empty], ignore_index=True)
        fin = backtest.finishing(both) if len(both) else backtest.finishing(pd.DataFrame())
        repeat = {name: backtest.repeat_test(s.truth) for name, s in seasons.items()}
        rr = backtest.return_rows(pb, seasons)
        returns = backtest.return_table(rr) if len(rr) else pd.DataFrame()
        return_test = backtest.return_effect_test(rr) if len(rr) else {"matches": 0, "without": np.nan}
        now = pd.Timestamp.now(tz="UTC")
        tables = model.load_tables(now, data_dir)
        season = model.season_of(tables["gameweeks"])
        codes = model.player_codes(data_dir)
        history = model.history_at(tables, codes, model.player_positions(data_dir), model.earlier_seasons(season, data_dir))
        plist = model.newest_list(tables["players"])
        table = model.predict(plist, history, codes, model.as_of_gameweek(tables["gameweeks"]))
        penalties = penalty_xg(data_dir)
    except Exception as err:  # the check must report, not crash
        return {**report, "results": [("PROBLEM", f"The model does not run: {type(err).__name__}: {err}")]}
    results = check_backtest(bt) + check_past(pb) + check_finishing(fin) + check_repeat(repeat)
    results += check_returns(returns, return_test) if len(returns) else \
        [("INFO", "Return from absence: no past seasons, so it is not tested.")]
    results += check_dc(bt, pb) + check_new_signings(pb, bt) + check_shrinkage(history) + check_current(table, plist)
    results += info_lines(plist, codes, history, penalties)
    return {"bt": bt, "pb": pb, "finishing": fin, "repeat": repeat, "returns": returns, "return_test": return_test,
            "table": table, "history": history, "results": results}


# ---------- printing ----------

def _errors_table(bt: pd.DataFrame, label: str) -> None:
    print(f"{label}: each player's total over the next 4 gameweeks, at each deadline from GW{backtest.FIRST_GAMEWEEK}. "
          f"Typical error (RMSE), lower is better. Players with minutes this season (the baseline needs them).\n")
    print("| Rate | Player-deadlines | Model | Season average |\n|---|---|---|---|")
    for stat in backtest.STATS:
        e = backtest.compare(bt, stat)
        if e["n_base"]:
            print(f"| {backtest.STAT_NAMES[stat]} | {e['n_base']:,} | {e['model_base']:.4f} | {e['base']:.4f} |")
    print()


def _dc_table(both: pd.DataFrame) -> None:
    print("Defensive contributions: the chance to reach the threshold. Each cell: average predicted chance → real "
          "rate (matches). * = outside the range.\n")
    print("| Predicted | 90 minutes | 60–89 minutes |\n|---|---|---|")
    cals = {b: backtest.dc_calibration(both, b).set_index("group") for b in ("90", "60-89")}
    for g in cals["90"].index:
        cells = []
        for b in ("90", "60-89"):
            r = cals[b].loc[g]
            if r["matches"] == 0:
                cells.append("")
                continue
            mark = "*" if r["matches"] >= MIN_GROUP and not r["low"] <= r["real"] <= r["high"] else ""
            cells.append(f"{r['predicted']:.0%} → {r['real']:.0%} ({int(r['matches']):,}){mark}")
        if any(cells):
            print(f"| {g} | " + " | ".join(cells) + " |")
    print()


def _print_report(r: dict) -> None:
    s = model.SETTINGS
    print(f"Settings: a match counts half after {s.half_life:g} newer matches he played; earlier seasons count "
          f"{s.earlier_season_weight:.0%}. Each rate starts with this many matches at the position average: "
          + ", ".join(f"{_name(k)} {v:g}" for k, v in s.prior_matches.items()) + ". "
          f"Finishing factor: {'1.0 for all' if s.finishing_prior_xg is None else s.finishing_prior_xg}. "
          f"Defensive contributions: spread {s.dc_spread:g}, a 60–89-minute match counts as {s.dc_minutes_60_89:g} "
          f"minutes. Step 3b.1: {', '.join(_name(k) for k in s.price_prior)} start from the position's average times "
          f"the price band's factor (bands: £{', £'.join(f'{b:g}' for b in model.PRICE_BANDS)}m above the position's "
          f"lowest price).\n")
    bt, pb = r["bt"], r["pb"]
    if bt is not None and not bt.empty:
        _errors_table(bt, "This season")
    if pb is not None and not pb.empty:
        _errors_table(pb[pb["made_for"] >= backtest.FIRST_GAMEWEEK], "Past seasons")
        print("Finishing factor by season: projected goals over the next 4 gameweeks, with and without the factor.\n")
        print("| Season | Player-deadlines | With | Without |\n|---|---|---|---|")
        both = pd.concat([pb[pb["made_for"] >= backtest.FIRST_GAMEWEEK], bt], ignore_index=True)
        for season, g in both.groupby("season"):
            f = backtest.finishing(g)
            print(f"| {season} | {f['n']:,} | {f['with']:.4f} | {f['without']:.4f} |")
        f = r["finishing"]
        print(f"| All | {f['n']:,} | {f['with']:.4f} | {f['without']:.4f} |\n")
        print("Repeat test: share of the first-half gap (goals − xG) that repeats in the second half.\n")
        print("| Season | Players | Share |\n|---|---|---|")
        for season, rep in r["repeat"].items():
            if rep["players"]:
                print(f"| {season} | {rep['players']} | {rep['share']:.0%} |")
        print()
        if r["returns"] is not None and len(r["returns"]):
            print("Return from absence (past seasons): real xG + xA against the model, in the first 3 matches back. "
                  "Ratio 1.00 = the model was right. Cases: first matches back.\n")
            print("| Group | Cases | Matches | Real | Model | Ratio | ± 2 standard errors |\n|---|---|---|---|---|---|---|")
            for x in r["returns"].itertuples():
                print(f"| {x.group} | {x.cases:,} | {x.matches:,} | {x.real:.1f} | {x.model:.1f} | {x.ratio:.2f} | "
                      f"{2 * x.se:.2f} |")
            print()
        _dc_table(both)
        t = backtest.new_signings(pb)
        if len(t) and t["windows"].sum():
            print("New signings (step 3b.1, past seasons): each player's first 4 gameweeks, at a deadline with no match "
                  "in his history. Typical error (RMSE), lower is better.\n")
            print("| Rate | Players | Start from price and position | Start from the position's average |\n|---|---|---|---|")
            for x in t.itertuples():
                print(f"| {backtest.STAT_NAMES[x.stat]} | {x.windows:,} | {x.model:.4f} | {x.position_average:.4f} |")
            print()


def main() -> int:
    report = run_checks()
    print("Steps 3c and 3b.1 check: player rates\n")
    if report["bt"] is not None:
        _print_report(report)
    results = report["results"]
    for status, text in results:
        print(f"- {status}: {text}")
    problems = sum(1 for s, _ in results if s == "PROBLEM")
    print(f"\nResult: {'all checks OK' if not problems else f'{problems} problem(s) found'}.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
