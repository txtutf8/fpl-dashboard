"""Steps 3b, 3b.1 and 3b.2 check: do the minute-bucket chances fit what happened?

Run: python -m src.fpl.model.minutes.check

Reads only the files in data/, through steps 2 and 2b. Needs no internet. Takes about 1 minute.
Prints the formula's source, the back-test against the baseline ("the same minutes as last match"),
a calibration table per bucket, and the past seasons further ahead. Then one line per rule:
OK, PROBLEM or INFO. Exits with code 1 if any rule is a PROBLEM.

The step's rules:
- No look-ahead: each prediction uses only gameweeks before its deadline.
- The model beats the baseline (this season, GW5 to the latest gameweek): bucket error and minutes error.
- Calibration (the next gameweek): in each group with MIN_GROUP+ player-matches, the real rate is inside the
  group's range (for example 70-80%), widened by chance for small groups. Each bucket, and 60+ minutes.
- The current table follows the contract, and FPL's flags cap the chance to play.
Step 3b.1's rules (past seasons, with the saved formula: they taught it, so the fair test is the tune script):
- Players back from absence: the first-look table with the model beside the real shares, and the calibration
  of returning players for each absence length (1, 2-3, 4-7, 8+ matches).
- New players: the error in their first 3 matches is lower with the price-and-position start than with the
  average new player's shares.
Step 3b.2's rules:
- Keepers: in the current table, no team's keepers add up to more than the keepers' limit (weights.json), in any
  gameweek. Past seasons: the keepers' calibration groups are inside their ranges. The report prints each club's
  keepers for the next gameweek.
- INFO: movers' first 10 matches at a new club (past seasons): error and calibration.
- INFO: fit players with at most LOW_SHARE of this season's possible minutes and a 50%+ chance to play, with the
  reason the model uses. The report lists them, so a person can look.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import accepted, load

from . import backtest, flags, model, tune

MIN_GROUP = 50  # calibration groups with fewer player-matches are too small to judge
FAR_HORIZONS = (1, 3, 10)  # past seasons: also judged this many gameweeks ahead
MIN_CODE_SHARE = 0.9  # below this share of players with a code, past seasons barely join this season
LOW_SHARE = 0.25  # step 3b.2: "few minutes this season" = at most 25% of the possible minutes
LOW_PLAY = 0.5  # ... and a chance to play of 50% or more in the next gameweek


def _calibration_rules(bt: pd.DataFrame, label: str, status_off: str = "PROBLEM") -> list[tuple[str, str]]:
    """OK if each judged group of each bucket is inside its range. One line per group outside it."""
    out, judged, off = [], 0, 0
    for b in backtest.CAL_BUCKETS:
        cal = backtest.calibration(bt, b)
        cal = cal[cal["matches"] >= MIN_GROUP]
        judged += len(cal)
        for _, r in cal[(cal["real"] < cal["low"]) | (cal["real"] > cal["high"])].iterrows():
            off += 1
            out.append((status_off, f"Calibration ({label}): players given {r['group']} for {b} minutes got it "
                                    f"{r['real']:.0%} of the time ({r['matches']} player-matches). "
                                    f"The range is {r['low']:.0%} to {r['high']:.0%}."))
    if judged == 0:
        return [("INFO", f"Calibration ({label}): no group has {MIN_GROUP}+ player-matches yet.")]
    if off == 0:
        out.append(("OK", f"Calibration ({label}): all {judged} groups with {MIN_GROUP}+ player-matches are inside "
                          f"their range, in each bucket and for 60+ minutes."))
    return out


def check_backtest(bt: pd.DataFrame) -> list[tuple[str, str]]:
    """The step's rules for this season's back-test table (see backtest.run): look-ahead, baseline, calibration."""
    if bt.empty:
        return [("PROBLEM", f"Back-test: this season has no finished gameweek from GW{backtest.FIRST_GAMEWEEK} on.")]
    out = []
    first, last = int(bt["gameweek"].min()), int(bt["gameweek"].max())
    leak = bt[bt["newest"] >= bt["made_for"]]
    if len(leak):
        out.append(("PROBLEM", f"No look-ahead: {len(leak)} predictions use data from their own gameweek or later "
                               f"(GW {', '.join(map(str, sorted(set(leak['made_for']))))})."))
    else:
        out.append(("OK", f"No look-ahead: each GW N prediction uses only gameweeks before GW N. "
                          f"GW{first} to GW{last}, {len(bt):,} player-matches."))
    e = backtest.errors(bt)
    if e.empty:
        out.append(("PROBLEM", "Baseline: no player has an earlier match, so the model cannot be compared."))
    else:
        for label, col, unit in (("Buckets", "rps", ""), ("Minutes", "minutes_rmse", " minutes")):
            m, b = e.at["model", col], e.at["baseline", col]
            text = f"{label}: the model's error is {m:.4g}{unit}, the baseline's {b:.4g}{unit}"
            if m < b:
                out.append(("OK", f"{text}. The model is better (GW{first} to GW{last})."))
            else:
                out.append(("PROBLEM", f"{text}. The model must be better."))
    out += _calibration_rules(bt, "this season")
    return out


def check_past(past_bt: pd.DataFrame) -> list[tuple[str, str]]:
    """Past seasons: calibration of the next gameweek, and the baseline and calibration further ahead."""
    if past_bt.empty:
        return [("INFO", "Past seasons: none saved with a season before it, so they are not back-tested.")]
    out = _calibration_rules(past_bt[past_bt["horizon"] == 0], "past seasons, next gameweek")
    worse, off_far = [], 0
    for h in FAR_HORIZONS:
        sel = past_bt[past_bt["horizon"] == h]
        if sel.empty:
            continue
        e = backtest.errors(sel)
        if not e.empty and e.at["model", "rps"] >= e.at["baseline", "rps"]:
            worse.append(h)
        off_far += sum(1 for s, _ in _calibration_rules(sel, "x", "OFF") if s == "OFF")
    if worse:
        out.append(("PROBLEM", f"Further ahead (past seasons): the model is not better than the baseline "
                               f"{', '.join(map(str, worse))} gameweeks ahead."))
    else:
        out.append(("OK", f"Further ahead (past seasons): the model beats the baseline "
                          f"{', '.join(map(str, FAR_HORIZONS))} gameweeks ahead."))
    if off_far:
        out.append(("INFO", f"Further ahead (past seasons): {off_far} calibration groups are outside their range. "
                            f"Known: players given 40-70% for 0 minutes play a little more often than predicted "
                            f"(by 5 to 9 points). The step judges calibration on the next gameweek."))
    return out


def check_returns(past_bt: pd.DataFrame, bt: pd.DataFrame) -> list[tuple[str, str]]:
    """Step 3b.1: calibration of returning players for each absence length (next gameweek). Past seasons: a PROBLEM
    if a group is outside its range. This season: the same, as INFO (few cases)."""
    out = []
    for label, data, status_off in (("past seasons", past_bt, "PROBLEM"), ("this season", bt, "INFO")):
        if data is None or data.empty or "after_t" not in data:
            continue
        rr = backtest.return_rows(data[data["horizon"] == 0])
        if rr.empty:
            out.append(("INFO", f"Returns ({label}): no player came back from an absence in the back-test."))
            continue
        cls = model.gap_class(rr["after_gap"])
        judged, lines = 0, []
        for j, (_, _, name) in enumerate(model.GAP_CLASSES):
            for status, text in _calibration_rules(rr[cls == j], f"{label}, back after {name} missed", status_off):
                if status == status_off and "players given" in text:
                    lines.append((status, text.replace("Calibration", "Returns", 1)))
            judged += sum(len(c[c["matches"] >= MIN_GROUP]) for c in
                          (backtest.calibration(rr[cls == j], b) for b in backtest.CAL_BUCKETS))
        if judged == 0:
            out.append(("INFO", f"Returns ({label}): no group of returning players has {MIN_GROUP}+ player-matches yet "
                                f"({len(rr):,} player-matches in the 5 matches after an absence)."))
        elif not lines:
            out.append(("OK", f"Returns ({label}): all {judged} calibration groups of returning players are inside "
                              f"their range, for each absence length ({len(rr):,} player-matches in the 5 matches "
                              f"after an absence; the first match back given that he plays)."))
        out += lines
    return out


def new_player_errors(past_bt: pd.DataFrame, formula: model.Formula) -> dict:
    """New players' first 3 matches (next gameweek): the error (rps) with the price-and-position start, and with the
    average new player's shares for everyone (the same formula). Returns n, model, average."""
    rows = backtest.new_player_rows(past_bt[past_bt["horizon"] == 0]) if len(past_bt) else past_bt
    if rows is None or rows.empty or formula.new_player is None:
        return {"n": 0, "model": np.nan, "average": np.nan}
    real = rows["bucket"].to_numpy(int)
    p = rows[model.PROB_COLUMNS].to_numpy(float)
    avg = average_prior_chances(rows, formula, {"all": formula.new_player["all"]})
    return {"n": len(rows), "model": float(backtest.rps(p, real).mean()), "average": float(backtest.rps(avg, real).mean())}


def average_prior_chances(rows: pd.DataFrame, formula: model.Formula, table: dict) -> np.ndarray:
    """The chances of back-test rows (with the raw history columns) when every player starts from the shares in table."""
    c = model.choose_role(rows)
    for col in model.STATE_COLUMNS + ["all_long_w"]:
        c[col] = rows[col].to_numpy(float)
    priors = model.prior_shares(table, rows["position"], rows["band"])
    f = np.hstack([model.role_features(c, priors), model.return_features(c, rows["horizon"].to_numpy(float)),
                   model.missed_features(c)])
    return model.apply_formula(formula.weights, model.design(f, rows["horizon"].to_numpy(float)))


def check_new_players(e: dict) -> list[tuple[str, str]]:
    """Step 3b.1: new players' first 3 matches, past seasons."""
    if not e["n"]:
        return [("INFO", "New players (past seasons): no new player in the back-test.")]
    text = (f"New players (past seasons, first 3 matches, next gameweek): the error is {e['model']:.4f} with the start "
            f"from price and position, {e['average']:.4f} with the average new player's shares "
            f"({e['n']:,} player-matches)")
    return [("OK", f"{text}. Price and position help.")] if e["model"] < e["average"] else \
        [("PROBLEM", f"{text}. Price and position must lower the error.")]


def check_keepers(table: pd.DataFrame, rows: pd.DataFrame, positions: pd.Series, formula: model.Formula,
                  past_bt: pd.DataFrame | None = None) -> list[tuple[str, str]]:
    """Step 3b.2: one keeper per match. The current table: no team's keepers add up to more than the limit.
    Past seasons (next gameweek): the keepers' calibration groups are inside their ranges.
    rows: model.target_rows() for the table (their team_id). positions: player_id -> position."""
    limit = formula.keeper_limit
    if limit is None:
        return [("PROBLEM", "Keepers: weights.json has no keepers' limit. Run: python -m src.fpl.model.minutes.tune --save")]
    out = []
    sums = keeper_table(table, rows, positions)
    if sums.empty:
        out.append(("INFO", "Keepers: the current table has no goalkeepers."))
    else:
        over = sums[sums["sum"] > limit + 1e-9]
        top = sums.loc[sums["sum"].idxmax()]
        if len(over):
            worst = over.loc[over["sum"].idxmax()]
            out.append(("PROBLEM", f"Keepers: in {len(over)} team-gameweeks the keepers add up to more than {limit:.1%}. "
                                   f"Highest: team {int(worst['team_id'])} in GW{int(worst['gameweek'])}, {worst['sum']:.0%}."))
        else:
            out.append(("OK", f"Keepers: in each of {len(sums):,} team-gameweeks the keepers' chances to play add up to "
                              f"at most {limit:.1%} (one keeper, plus keeper substitutions in past seasons). "
                              f"Highest: {top['sum']:.1%}."))
    if past_bt is not None and not past_bt.empty and "club" in past_bt:
        h0 = past_bt[past_bt["horizon"] == 0]
        for status, text in _calibration_rules(backtest.keeper_rows(h0), "keepers, past seasons, next gameweek"):
            out.append((status, text.replace("Calibration (keepers", "Keepers (calibration", 1)))
    return out


def keeper_table(table: pd.DataFrame, rows: pd.DataFrame, positions: pd.Series) -> pd.DataFrame:
    """The keepers' chances to play added up per team and gameweek: team_id, gameweek, keepers, sum."""
    t = table.assign(team_id=rows["team_id"].to_numpy(), position=table["player_id"].map(positions).to_numpy())
    k = t[t["position"] == "GK"]
    if k.empty:
        return pd.DataFrame(columns=["team_id", "gameweek", "keepers", "sum"])
    return k.assign(play=1 - k["p_0"]).groupby(["team_id", "gameweek"], as_index=False).agg(
        keepers=("player_id", "size"), sum=("play", "sum"))


def check_movers(past_bt: pd.DataFrame | None) -> list[tuple[str, str]]:
    """Step 3b.2 (INFO): movers' first 10 matches at a new club, past seasons, next gameweek."""
    if past_bt is None or past_bt.empty or "club_t" not in past_bt:
        return []
    m = backtest.mover_rows(past_bt[past_bt["horizon"] == 0])
    if m.empty:
        return [("INFO", "Movers (past seasons): no player moved between clubs in the back-test.")]
    err = float(backtest.rps(m[model.PROB_COLUMNS].to_numpy(float), m["bucket"].to_numpy(int)).mean())
    worst, outside, judged = tune.worst_gap(m, MIN_GROUP)
    return [("INFO", f"Movers (past seasons, first {backtest.CLUB_MATCHES} matches at the new club, next gameweek): "
                     f"error {err:.4f} ({len(m):,} player-matches). {outside} of {judged} calibration groups are outside "
                     f"their range (largest gap {worst:.0%}). Movers are hard to predict; step 3b.1 had groups outside too. "
                     f"The fair test is the tune script (seasons left out).")]


def low_minutes(plist: pd.DataFrame, pg: pd.DataFrame, table: pd.DataFrame, history: model.History,
                codes: dict, teams: pd.DataFrame | None = None) -> pd.DataFrame:
    """Step 3b.2: fit players (no FPL flag) with at most LOW_SHARE of this season's possible minutes and a chance to
    play of LOW_PLAY or more in the next gameweek, with the reason the model uses.
    pg: this season's player_gameweeks. Possible minutes: 90 per club match he had this season.
    Reasons, the first that fits: "new player" (fewer than 3 matches in the history), "back from an absence"
    (step 3b.1: he came back from an absence, or he is in one), "substitute role" (most of his chance to play is
    1-59 minutes), else "role before this season" (his long-run role comes from earlier matches).
    Columns: player_id, name, club, minutes_share, play, play_60, reason."""
    cols = ["player_id", "name", "club", "minutes_share", "play", "play_60", "reason"]
    if table.empty or plist.empty:
        return pd.DataFrame(columns=cols)
    nxt = table[table["gameweek"] == table["gameweek"].min()].set_index("player_id")
    fit = plist[~model.is_flagged(plist["status"], plist["chance_next"]) & (plist["status"].fillna("a") == "a")]
    season = pg.groupby("player_id").agg(m=("minutes", "sum"), n=("n_fixtures", "sum"))
    share = (season["m"] / (90.0 * season["n"].where(season["n"] > 0))).fillna(0.0)
    p = fit.drop_duplicates("player_id").set_index("player_id")
    p = p[p.index.isin(nxt.index)]
    p = p.assign(minutes_share=share.reindex(p.index).fillna(0.0).to_numpy(),
                 play=(1 - nxt.loc[p.index, "p_0"]).to_numpy(),
                 play_60=(nxt.loc[p.index, "p_60_89"] + nxt.loc[p.index, "p_90"]).to_numpy(),
                 sub=nxt.loc[p.index, "p_1_59"].to_numpy())
    p = p[(p["minutes_share"] <= LOW_SHARE) & (p["play"] >= LOW_PLAY)]
    if p.empty:
        return pd.DataFrame(columns=cols)
    keys = model.player_keys(pd.Series(p.index), codes).astype("int64").to_numpy()
    h = history.table.reindex(pd.Index(keys))
    reason = np.select(
        [h["matches"].fillna(0).to_numpy() < backtest.NEW_MATCHES,
         (h["ret_len"].fillna(0).to_numpy() > 0) | (h["out_len"].fillna(0).to_numpy() > 0),
         p["sub"].to_numpy() >= p["play_60"].to_numpy()],
        ["new player", "back from an absence", "substitute role"], "role before this season")
    short = short_names(teams)
    club = p["team_id"].map(lambda t: short.get(int(t), str(t)) if pd.notna(t) else "")
    out = pd.DataFrame({"player_id": p.index, "name": p["name"].to_numpy(), "club": club.to_numpy(),
                        "minutes_share": p["minutes_share"].to_numpy(), "play": p["play"].to_numpy(),
                        "play_60": p["play_60"].to_numpy(), "reason": reason})
    return out.sort_values(["reason", "play"], ascending=[True, False]).reset_index(drop=True)


def short_names(teams: pd.DataFrame | None) -> dict[int, str]:
    """team_id -> the club's short name (for example "ARS"). Empty if unknown."""
    if teams is None or teams.empty or "short_name" not in teams:
        return {}
    t = teams.dropna(subset=["team_id", "short_name"])
    return dict(zip(t["team_id"].astype(int), t["short_name"].astype(str)))


def check_low_minutes(low: pd.DataFrame) -> list[tuple[str, str]]:
    """Step 3b.2 (INFO): the count of fit players with few minutes this season and a 50%+ chance to play, by reason."""
    if low.empty:
        return [("INFO", f"Few minutes, high chance: no fit player has at most {LOW_SHARE:.0%} of this season's possible "
                         f"minutes and a {LOW_PLAY:.0%}+ chance to play.")]
    counts = low["reason"].value_counts()
    parts = ", ".join(f"{n} {r}" for r, n in counts.items())
    return [("INFO", f"Few minutes, high chance: {len(low)} fit players have at most {LOW_SHARE:.0%} of this season's "
                     f"possible minutes and a {LOW_PLAY:.0%}+ chance to play in the next gameweek ({parts}). "
                     f"The report lists them: look at each one.")]


def check_formula(formula: model.Formula | None, error: str | None, training: list[str]) -> list[tuple[str, str]]:
    """The formula's weights load, and they come from the past seasons that are saved now."""
    if formula is None:
        return [("PROBLEM", f"Formula: {error}")]
    if not training:
        return [("INFO", f"Formula: fitted on {', '.join(formula.seasons)} ({formula.rows:,} player-matches). "
                         f"No past seasons are saved here, so this cannot be compared.")]
    if formula.seasons == training:
        return [("OK", f"Formula: fitted on the saved past seasons {', '.join(formula.seasons)} "
                       f"({formula.rows:,} player-matches, {formula.made_at}).")]
    return [("INFO", f"Formula: fitted on {', '.join(formula.seasons)}, but the saved past seasons are now "
                     f"{', '.join(training)}. To use them, run the tune script and test the new weights as a variant.")]


def check_current(table: pd.DataFrame, rows: pd.DataFrame, plist: pd.DataFrame,
                  gameweeks: pd.DataFrame) -> list[tuple[str, str]]:
    """The current table: contract columns, chances add up to 1, one row per player-gameweek, flags respected.
    rows: model.target_rows() for the same time (their kickoffs give the caps)."""
    if table.empty:
        return [("PROBLEM", "Current table: no rows. Is there a saved player list and a future gameweek?")]
    problems = []
    if list(table.columns) != list(model.COLUMNS["minute_probs"]):
        problems.append("the columns differ from the step 3b file")
    p = table[model.PROB_COLUMNS]
    if p.isna().any().any() or (p < -1e-9).any().any() or (p > 1 + 1e-9).any().any():
        problems.append("a chance is empty or not between 0 and 1")
    if (p.sum(axis=1) - 1).abs().max() > 1e-6:
        problems.append("the four chances do not add up to 1")
    if table.duplicated(["player_id", "gameweek"]).any():
        problems.append("a player has two rows for one gameweek")
    em = table["expected_minutes"]
    if em.isna().any() or (em < 0).any() or (em > 90).any():
        problems.append("expected minutes are empty or not between 0 and 90")
    labels = table[model.LABEL_COLUMNS]
    if labels.isna().any().any() or (labels < 0).any().any():
        problems.append("a label input (step 3d.1) is empty or below 0")
    if len(rows) != len(table) or (rows["player_id"].to_numpy() != table["player_id"].to_numpy()).any():
        return [("PROBLEM", f"Current table: {len(table)} rows, but {len(rows)} player-gameweeks have a match.")]
    cap = flags.caps(plist, rows, gameweeks)
    over = (1 - table["p_0"].to_numpy()) > cap + 1e-9
    if over.any():
        problems.append(f"{int(over.sum())} rows have a chance to play above FPL's chance")
    if problems:
        return [("PROBLEM", f"Current table: {'; '.join(problems)}.")]
    flagged = int((cap < 1).sum())
    return [("OK", f"Current table: {table['player_id'].nunique()} players, GW{int(table['gameweek'].min())} to "
                   f"GW{int(table['gameweek'].max())}, {len(table):,} rows. Chances add up to 1. "
                   f"FPL's flags cap {flagged:,} rows. Label inputs (step 3d.1): "
                   f"{int((table['history_matches'] == 0).sum()):,} rows of new players, "
                   f"{int((table['absence_len'] > 0).sum()):,} rows out or back from an absence.")]


def run_checks(data_dir: Path = load.DATA_DIR) -> dict:
    """Returns a dict: bt (this season's back-test), past_bt, errors, formula, table (current minute_probs),
    results."""
    report = {"bt": None, "past_bt": None, "errors": None, "formula": None, "table": None, "new_players": None,
              "keepers": None, "low": None}
    try:
        formula, error = model.load_formula(), None
    except (FileNotFoundError, ValueError, KeyError) as err:
        formula, error = None, str(err)
    if formula is None:
        return {**report, "results": check_formula(None, error, [])}
    try:
        training = backtest.training_seasons(data_dir)
        bt = backtest.backtest(data_dir=data_dir, formula=formula)
        past_bt = backtest.backtest_past(horizons=(0, *FAR_HORIZONS), data_dir=data_dir, formula=formula,
                                         with_features=True)
        now = pd.Timestamp.now(tz="UTC")
        tables = model.load_tables(now, data_dir)
        season = model.season_of(tables["gameweeks"])
        codes = model.player_codes(data_dir)
        history = model.this_season_history(tables, codes, model.earlier_seasons(season, data_dir))
        table = model.predict(tables, history, formula, now, codes, model.player_positions(data_dir))
        rows = model.target_rows(tables, now)
        plist = model.newest_list(tables["players"])
        news = model.news_returns(rows, plist, history, model.player_keys(rows["player_id"], codes), tables, now) \
            if len(rows) else pd.DataFrame({"ret_len": []})
        new_players = new_player_errors(past_bt, formula)
        positions = pd.Series(model.player_positions(data_dir), dtype="object")
        low = low_minutes(plist, tables["player_gameweeks"], table, history, codes, tables.get("teams"))
        keepers = keeper_report(table, rows, positions, plist, tables.get("teams"))
    except Exception as err:  # the check must report, not crash
        return {**report, "formula": formula,
                "results": [("PROBLEM", f"The model does not run: {type(err).__name__}: {err}")]}
    results = check_formula(formula, None, training) + check_backtest(bt) + check_past(past_bt) + \
        check_returns(past_bt, bt) + check_new_players(new_players) + check_current(table, rows, plist, tables["gameweeks"])
    results += check_keepers(table, rows, positions, formula, past_bt) + check_movers(past_bt)
    results += info_lines(plist, codes, history, table, news) + check_low_minutes(low)
    return {**report, "bt": bt, "past_bt": past_bt, "errors": backtest.errors(bt) if not bt.empty else None,
            "formula": formula, "table": table, "new_players": new_players, "keepers": keepers, "low": low,
            "results": results}


def keeper_report(table: pd.DataFrame, rows: pd.DataFrame, positions: pd.Series, plist: pd.DataFrame,
                  teams: pd.DataFrame | None) -> pd.DataFrame:
    """Each club's keepers in the next gameweek: club, keepers ("Raya 93%, Arrizabalaga 5%"), sum. FPL's flags show
    after the name (for example "(i 0%)")."""
    if table.empty:
        return pd.DataFrame(columns=["club", "keepers", "sum"])
    t = table.assign(team_id=rows["team_id"].to_numpy(), position=table["player_id"].map(positions).to_numpy())
    t = t[(t["position"] == "GK") & (t["gameweek"] == t["gameweek"].min())]
    info = plist.drop_duplicates("player_id").set_index("player_id")
    short = short_names(teams)
    out = []
    for team, g in t.assign(play=1 - t["p_0"]).sort_values("play", ascending=False).groupby("team_id", sort=True):
        names = []
        for pid, play in zip(g["player_id"], g["play"]):
            name = str(info.at[pid, "name"]) if pid in info.index else str(pid)
            status = str(info.at[pid, "status"]) if pid in info.index and pd.notna(info.at[pid, "status"]) else "a"
            flag = "" if status == "a" else f" ({status} {info.at[pid, 'chance_next'] if pd.notna(info.at[pid, 'chance_next']) else ''}%)"
            names.append(f"{name}{flag} {play:.0%}")
        out.append({"club": short.get(int(team), str(team)), "keepers": ", ".join(names), "sum": float(g["play"].sum())})
    return pd.DataFrame(out)


def info_lines(plist: pd.DataFrame, codes: dict, history: model.History, table: pd.DataFrame,
               news: pd.DataFrame | None = None) -> list[tuple[str, str]]:
    """Facts that are not problems: player codes, players with no history, absences now, FPL's flags."""
    out = []
    if len(plist):
        with_code = plist["player_id"].astype(int).isin(codes).mean()
        if with_code < MIN_CODE_SHARE:
            out.append(("INFO", f"Player codes: {with_code:.0%} of the players have a code, so past seasons barely "
                                f"join this season. The first daily file with codes (step 2.1) fixes this. "
                                f"Until then the back-test of this season is weaker."))
        keys = model.player_keys(plist["player_id"], codes).astype("int64")
        new = int((~keys.isin(history.table.index)).sum())
        if new:
            out.append(("INFO", f"New players: {new} players have no match in the history. They start from the "
                                f"chances of new players at their price and position in past seasons (step 3b.1). "
                                f"Their own matches then take over."))
        state = history.table.reindex(pd.Index(keys))
        out_now = int((state["out_len"].fillna(0) > 0).sum())
        with_date = int(table.loc[news["ret_len"].notna().to_numpy(), "player_id"].nunique()) \
            if news is not None and len(news) == len(table) else 0
        out.append(("INFO", f"Absences now: {out_now} players are in an absence. {with_date} of them (or other flagged "
                            f"players) have a return date in FPL's news: after it, they count as back (step 3b.1)."))
    out.append(("INFO", "FPL's flags do not cap the back-test: past seasons have none, and this season's saved "
                        "lists start on 28 Nov 2026. The news return dates are not back-tested yet. "
                        "See the watch list: check the flags after GW13 and the return dates after GW20."))
    return out


def _cal_table(bt: pd.DataFrame, label: str) -> None:
    print(f"Calibration ({label}). Each cell: average predicted chance → real rate (player-matches). "
          f"* = outside the range.\n")
    print("| Predicted | " + " | ".join(f"{b} minutes" for b in backtest.CAL_BUCKETS) + " |")
    print("|---|" + "---|" * len(backtest.CAL_BUCKETS))
    cals = {b: backtest.calibration(bt, b).set_index("group") for b in backtest.CAL_BUCKETS}
    for g in cals["0"].index:
        cells = []
        for b in backtest.CAL_BUCKETS:
            r = cals[b].loc[g]
            if r["matches"] == 0:
                cells.append("")
                continue
            mark = "*" if r["matches"] >= MIN_GROUP and not r["low"] <= r["real"] <= r["high"] else ""
            cells.append(f"{r['predicted']:.0%} → {r['real']:.0%} ({int(r['matches']):,}){mark}")
        print(f"| {g} | " + " | ".join(cells) + " |")
    print()


def _print_report(r: dict) -> None:
    f = r["formula"]
    print(f"Settings: recent form half-life {model.SHORT_HALF_LIFE:g} matches, long-run role {model.LONG_HALF_LIFE:g} "
          f"matches, earlier seasons count {model.LAST_SEASON_WEIGHT:.0%}. The formula's near weights fade "
          f"{1 - model.NEAR_FADE:.0%} per gameweek ahead.")
    print(f"Absences (step 3b.1): a regular starter ({model.REGULAR_STARTS} of his last {model.REGULAR_MATCHES} role "
          f"matches with 60+ minutes) who misses matches, or a player with an FPL flag. Absences of "
          f"{model.SKIP_MIN_GAP}+ matches (or flagged) do not count as his role once he is back. The return inputs "
          f"fade {1 - model.BACK_FADE:.0%} per match back. New players start from their price band and position.")
    print(f"Step 3b.2: the regular-starter test of an absence counts only matches at the club of the 0-minute run. "
          f"A team's keepers share one place: their chances to play add up to at most "
          f"{f.keeper_limit if f.keeper_limit is not None else float('nan'):.1%} per match.")
    print(f"Formula: fitted on {', '.join(f.seasons)} ({f.rows:,} player-matches, {f.made_at}).\n")
    bt, e = r["bt"], r["errors"]
    if e is not None and not e.empty:
        print(f"This season against the baseline (the same minutes as last match): GW{int(bt['gameweek'].min())} "
              f"to GW{int(bt['gameweek'].max())}, {int(e.at['model', 'n']):,} player-matches with an earlier match. "
              f"Lower is better.\n")
        print("| Error | Model | Baseline |\n|---|---|---|")
        print(f"| Buckets: ranked probability score | {e.at['model', 'rps']:.4f} | {e.at['baseline', 'rps']:.4f} |")
        print(f"| Minutes: typical error (RMSE) | {e.at['model', 'minutes_rmse']:.1f} | "
              f"{e.at['baseline', 'minutes_rmse']:.1f} |")
        print(f"| Log loss | {e.at['model', 'log_loss']:.3f} | (a sure miss: infinite) |\n")
        _cal_table(bt, "this season, next gameweek")
    pb = r["past_bt"]
    if pb is not None and not pb.empty:
        _cal_table(pb[pb["horizon"] == 0], "past seasons, next gameweek")
        h0 = pb[pb["horizon"] == 0]
        print("Players back from absence (step 3b.1, past seasons, next gameweek). Real share → model. "
              "Regular starters who missed matches, then played again at the same club.")
        print("1st back: given that he plays (it is the first match he plays). The past seasons taught the formula; "
              "the fair test is the tune script.\n")
        tune.print_returns(backtest.returns_table(h0))
        print()
        e = r["new_players"]
        if e and e["n"]:
            print(f"New players (step 3b.1, past seasons, first 3 matches, next gameweek, {e['n']:,} player-matches): "
                  f"error {e['model']:.4f} with the start from price and position, {e['average']:.4f} with the "
                  f"average new player's shares.\n")
        print("Past seasons by gameweeks ahead. The chances are made at one deadline for a later gameweek.\n")
        print("| Gameweeks ahead | Player-matches | Model | Baseline | Minutes error: model | Baseline |")
        print("|---|---|---|---|---|---|")
        for h in sorted(pb["horizon"].unique()):
            e = backtest.errors(pb[pb["horizon"] == h])
            if e.empty:
                continue
            print(f"| {h} | {int(e.at['model', 'n']):,} | {e.at['model', 'rps']:.4f} | {e.at['baseline', 'rps']:.4f} | "
                  f"{e.at['model', 'minutes_rmse']:.1f} | {e.at['baseline', 'minutes_rmse']:.1f} |")
        print()


def _print_now(r: dict) -> None:
    """Step 3b.2: each club's keepers in the next gameweek, and the fit players with few minutes and a high chance."""
    k = r.get("keepers")
    if k is not None and len(k):
        print("Keepers in the next gameweek (step 3b.2): chance to play. One keeper per match.\n")
        print("| Club | Keepers | Added up |\n|---|---|---|")
        for _, row in k.iterrows():
            print(f"| {row['club']} | {row['keepers']} | {row['sum']:.0%} |")
        print()
    low = r.get("low")
    if low is not None and len(low):
        print(f"Fit players with at most {LOW_SHARE:.0%} of this season's possible minutes and a {LOW_PLAY:.0%}+ chance "
              f"to play in the next gameweek (step 3b.2). Look at each one.\n")
        print("| Player | Club | Minutes this season | Chance to play | 60+ minutes | Reason |\n|---|---|---|---|---|---|")
        for _, row in low.iterrows():
            print(f"| {row['name']} | {row['club']} | {row['minutes_share']:.0%} | {row['play']:.0%} | "
                  f"{row['play_60']:.0%} | {row['reason']} |")
        print()


def main() -> int:
    report = run_checks()
    print("Steps 3b, 3b.1 and 3b.2 check: minutes\n")
    if report["bt"] is not None:
        _print_report(report)
        _print_now(report)
    results = report["results"]
    return accepted.finish(results, "src.fpl.model.minutes.check")  # step 4.1: config/accepted.json


if __name__ == "__main__":
    sys.exit(main())
