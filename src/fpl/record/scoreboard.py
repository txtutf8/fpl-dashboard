"""Step 4.2: the scoreboard. Four measures per scored gameweek, and (with config/bar.json) a pass or fail.

1. ranges: the share of real points inside the range (p10 to p90), by position and label, against the expected share
   (the simulation's own share: about 93%, because points are whole numbers). Also the typical error of each label
   against the "high" rows at the same projected points (step 3d.1's rule).
2. outcome_bands: the typical error (and the average error) for players who did not play, played and scored 2 or
   less, scored 3-4, and 5+. OpenFPL's four groups (docs/literature.md, finding 12: Zeros, Blanks, Tickers, Haulers).
   Ours, FPL's projection and the season-average rule, on the same rows. Band "all" = every row of the pool.
3. top_end: the average real points of our top 20, FPL's top 20, the season-average top 20 and the real best 20.
4. captain: real points x 2 of the number 1 of each ranking, and of the gameweek's best player.
5. bar_status: each rule of the bar (config/bar.json, written by the chat) per gameweek, and the totals.
   Step 3e: a live gameweek with results but no saved file and no scored rebuilt file ("missing") counts as a fail:
   rule MISSING_RULE fails, and so does the gameweek. So a gap cannot keep the bar open, or lift a total.
   Step 4.6: the bar's total rules (total_rules: the captain total over the bar's gameweeks, at least FPL's). Each is
   one row (gameweek empty, measure set): the sums so far, and pass or fail once every gameweek of the bar has results
   (open before). A missing gameweek: our captain counts 0, FPL's counts its real points (missing_captains).
   The verdict (rule "bar"): pass when gameweeks_needed gameweeks pass and every total rule passes; fail when it can
   no longer pass; open before that.
top_end's per-gameweek rows also hold source ("saved" or "rebuilt") and data_age_hours (step 3e), for the page.

The pool (step 4's rule for FPL's number): in a gameweek where at least half of the rows have FPL's number, the rows
with FPL's number; otherwise all rows, and no FPL columns. Every ranking and every error uses the same pool.
Ranges do not use FPL's number: they use every row with a range.

Totals (gameweek empty): one rule for every table. A season total uses the gameweeks where FPL's number counts, if the
season has any; otherwise all its gameweeks. So ours, FPL's and the season average are always on the same gameweeks.
Ranges: all gameweeks. Season "all": all seasons of the record (the back-test has four).
Ties: the lower player ID first, as step 4 sorts. A captain who did not play scores 0 (no vice-captain: step 6).
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl.model.points import backtest, confidence

from .metrics import ALL, MIN_FPL_SHARE, POSITIONS, _groups, frame

BAR_FILE = Path(__file__).resolve().parents[3] / "config" / "bar.json"
TOP = 20  # top-end picks: the top 20
CAPTAIN_FACTOR = 2
# The outcome bands (OpenFPL's groups): code -> label. "all" = every row of the pool.
BANDS = {"did_not_play": "Did not play", "up_to_2": "Played, 2 or less", "3_to_4": "3–4 points",
         "5_plus": "5+ points", "all": "All players"}
LABELS = confidence.LEVELS + (ALL,)  # high, medium, low, all
RANGE_POSITIONS = POSITIONS + (ALL,)
# Measure 1 uses step 3d.1's rule for a group's range: the expected share +- max(2 points, 3 standard errors).
RANGE_TOLERANCE, MARGIN_SE, MIN_GROUP = backtest.RANGE_TOLERANCE, backtest.MARGIN_SE, backtest.MIN_GROUP
IN_SAMPLE = ("In-sample: main's settings were chosen on these back-test rows (risk R4), so they look better than "
             "they are. The live record, from GW13, is the clean test.")

# The bar (config/bar.json): measure -> (table, lower is better, columns of ours and of each benchmark).
MEASURES = {
    "rmse": ("outcome_bands", True, {"ours": "rmse", "fpl": "rmse_fpl", "season_average": "rmse_season_average"}),
    "mae": ("outcome_bands", True, {"ours": "mae", "fpl": "mae_fpl", "season_average": "mae_season_average"}),
    "top20": ("top_end", False, {"ours": "ours_top20", "fpl": "fpl_top20", "season_average": "average_top20",
                                 "best": "best_top20"}),
    "captain": ("captain", False, {"ours": "ours_points", "fpl": "fpl_points", "season_average": "average_points",
                                   "best": "best_points"}),
}
TESTS = ("beats", "matches_or_beats")
# Step 4.6: a total rule sums a measure over the bar's gameweeks. Points add up; an error or an average does not.
TOTAL_MEASURES = ("captain",)
OVER = "first_gameweek to last_gameweek"  # the only span a total rule has: the bar's own gameweeks
PASS, FAIL, NO_DATA, OPEN = "pass", "fail", "no data", "open"
MISSING_RULE = "No saved or rebuilt file"  # step 3e: a missing gameweek fails the bar

S, I, F, B = "string", "Int64", "float64", "boolean"
KEYS = {"record": S, "variant": S, "season": S, "gameweek": I}
COLUMNS = {
    "ranges": {**KEYS, "gameweeks": I, "position": S, "label": S, "rows": I, "inside": F, "expected": F, "low": F,
               "high": F, "ok": B, "rmse": F, "rmse_high_same": F},
    "outcome_bands": {**KEYS, "gameweeks": I, "band": S, "rows": I, "rmse": F, "rmse_fpl": F,
                      "rmse_season_average": F, "mae": F, "mae_fpl": F, "mae_season_average": F},
    "top_end": {**KEYS, "gameweeks": I, "players": I, "ours_top20": F, "fpl_top20": F, "average_top20": F,
                "best_top20": F, "ours_share_of_best": F, "fpl_share_of_best": F, "average_share_of_best": F,
                "source": S, "data_age_hours": F},
    "captain": {**KEYS, "gameweeks": I, "players": I,
                **{f"{who}_{c}": t for who in ("ours", "fpl", "average", "best")
                   for c, t in (("player_id", I), ("name", S), ("points", F))}},
    "bar_status": {**KEYS, "rule": S, "measure": S, "against": S, "ours": F, "benchmark": F, "result": S,
                   "gameweeks_scored": I, "gameweeks_passed": I, "gameweeks_needed": I, "gameweeks_left": I},
}
TABLES = list(COLUMNS)


# ---------- the pool ----------

def pool(g: pd.DataFrame) -> tuple[pd.DataFrame, bool]:
    """One gameweek's pool and whether FPL's number counts (step 4's rule, as in pick_quality)."""
    has_fpl = g["fpl_projected"].notna()
    with_fpl = bool(has_fpl.mean() >= MIN_FPL_SHARE) if len(g) else False
    return (g[has_fpl] if with_fpl else g), with_fpl


def pools(err: pd.DataFrame) -> pd.DataFrame:
    """Every gameweek's pool in one frame, with with_fpl per row. FPL's number is empty where it does not count."""
    parts = []
    for _, g in err.groupby(["record", "variant", "season", "gameweek"], sort=True):
        p, with_fpl = pool(g)
        p = p.assign(with_fpl=with_fpl)
        if not with_fpl:
            p = p.assign(fpl_projected=np.nan)
        parts.append(p)
    return pd.concat(parts, ignore_index=True) if parts else err.assign(with_fpl=pd.Series(dtype=bool))


def total_gameweeks(per_gw: pd.DataFrame) -> pd.DataFrame:
    """The gameweeks a season total uses: where FPL's number counts, if any; else all (see the module text)."""
    return per_gw[per_gw["with_fpl"]] if per_gw["with_fpl"].any() else per_gw


def ranked(p: pd.DataFrame, column: str) -> pd.DataFrame:
    """The pool sorted by a ranking column, highest first; ties: the lower player ID (step 4's sort)."""
    return p.sort_values([column, "player_id"], ascending=[False, True])


# ---------- 1. ranges ----------

def _range_row(g: pd.DataFrame, high_mse: pd.Series) -> dict:
    n = len(g)
    e = g["expected_share"].to_numpy(float)
    inside = ((g["actual"] >= g["xpts_p10"]) & (g["actual"] <= g["xpts_p90"])).to_numpy()
    se = float(np.sqrt((e * (1 - e)).sum()) / n)
    wide = max(RANGE_TOLERANCE, MARGIN_SE * se)
    expected, real = float(e.mean()), float(inside.mean())
    sq = (g["projected"] - g["actual"]) ** 2
    # High's typical error at the same projected points: high's squared error per projection band, weighted by this
    # group's rows per band. Bands with no high rows are left out (the weights of the rest are scaled up).
    w = backtest.xpts_band(g.rename(columns={"projected": "xpts"})).value_counts()
    m = high_mse.reindex(w.index)
    use = m.notna() & (w > 0)
    same = float(np.sqrt((w[use] * m[use]).sum() / w[use].sum())) if use.any() else np.nan
    return {"rows": n, "inside": real, "expected": expected, "low": expected - wide, "high": expected + wide,
            "ok": None if n < MIN_GROUP else bool(expected - wide <= real <= expected + wide),
            "rmse": float(np.sqrt(sq.mean())), "rmse_high_same": same}


def _range_rows(x: pd.DataFrame) -> list[dict]:
    """The rows of one scope (a gameweek or a season): each position and label, and "all"."""
    out = []
    for pos in RANGE_POSITIONS:
        xp = x if pos == ALL else x[x["position"] == pos]
        high = xp[xp["confidence"] == confidence.HIGH]
        high_mse = ((high["projected"] - high["actual"]) ** 2).groupby(
            backtest.xpts_band(high.rename(columns={"projected": "xpts"})), observed=True).mean()
        for label in LABELS:
            g = xp if label == ALL else xp[xp["confidence"] == label]
            if len(g):
                out.append({"position": pos, "label": label, **_range_row(g, high_mse)})
    return out


def ranges(rows: pd.DataFrame) -> pd.DataFrame:
    """Measure 1 from the scored rows (the errors table has no ranges). Only rows with a range: files saved before
    step 3d.1 and double gameweeks have none (edge case F13)."""
    if rows.empty:
        return frame("ranges", [], COLUMNS["ranges"])
    r = rows.dropna(subset=["xpts_p10", "xpts_p90", "expected_share"])
    out = []
    for (record, variant), ev in r.groupby(["record", "variant"], sort=True):
        for season, es in _groups(ev):
            scopes = [(int(g), x) for g, x in es.groupby("gameweek")] if season != ALL else []
            for gw, x in scopes + [(None, es)]:
                keys = {"record": record, "variant": variant, "season": season, "gameweek": gw,
                        "gameweeks": x[["season", "gameweek"]].drop_duplicates().shape[0]}
                out += [{**keys, **r_} for r_ in _range_rows(x)]
    return frame("ranges", out, COLUMNS["ranges"])


# ---------- 2. outcome bands ----------

def band(err: pd.DataFrame) -> np.ndarray:
    """The outcome band of each row: did not play (0 minutes); played and scored 2 or less (0 and minus points too);
    3-4; 5+. OpenFPL's groups."""
    m, a = err["minutes"].to_numpy(float), err["actual"].to_numpy(float)
    return np.select([m <= 0, a <= 2, a <= 4], ["did_not_play", "up_to_2", "3_to_4"], "5_plus")


def _errors(x: pd.DataFrame, column: str) -> tuple[float, float]:
    d = (x[column] - x["actual"]).dropna().to_numpy(float)
    return (float(np.sqrt((d ** 2).mean())), float(np.abs(d).mean())) if len(d) else (np.nan, np.nan)


def _band_rows(x: pd.DataFrame) -> list[dict]:
    out = []
    bands = band(x)
    for code in BANDS:
        g = x if code == "all" else x[bands == code]
        ours, fpl, avg = (_errors(g, c) for c in ("projected", "fpl_projected", "season_average"))
        out.append({"band": code, "rows": len(g), "rmse": ours[0], "rmse_fpl": fpl[0], "rmse_season_average": avg[0],
                    "mae": ours[1], "mae_fpl": fpl[1], "mae_season_average": avg[1]})
    return out


def outcome_bands(err: pd.DataFrame) -> pd.DataFrame:
    """Measure 2: per gameweek and per season, the errors of ours, FPL's and the season average in each band."""
    out = []
    p = pools(err)
    for (record, variant), ev in p.groupby(["record", "variant"], sort=True):
        for season, es in _groups(ev):
            if season != ALL:
                for gw, x in es.groupby("gameweek"):
                    out += [{"record": record, "variant": variant, "season": season, "gameweek": int(gw),
                             "gameweeks": 1, **b} for b in _band_rows(x)]
            gw_fpl = es.groupby(["season", "gameweek"])["with_fpl"].first().reset_index()
            use = total_gameweeks(gw_fpl)
            x = es.merge(use[["season", "gameweek"]], on=["season", "gameweek"])
            out += [{"record": record, "variant": variant, "season": season, "gameweek": None,
                     "gameweeks": len(use), **b} for b in _band_rows(x)]
    return frame("outcome_bands", out, COLUMNS["outcome_bands"])


# ---------- 3. top-end picks and 4. the captain ----------

def _top(p: pd.DataFrame, column: str, n: int = TOP) -> float:
    return float(ranked(p, column)["actual"].head(n).mean()) if len(p) >= n else np.nan


def _first(p: pd.DataFrame, column: str) -> dict:
    if p.empty:
        return {"player_id": None, "name": None, "points": np.nan}
    r = ranked(p, column).iloc[0]
    return {"player_id": int(r["player_id"]), "name": r["name"], "points": float(r["actual"]) * CAPTAIN_FACTOR}


def _per_gameweek(err: pd.DataFrame) -> pd.DataFrame:
    """One row per variant and gameweek: the four top-20 averages and the four captains."""
    out = []
    for (record, variant, season, gw), g in err.groupby(["record", "variant", "season", "gameweek"], sort=True):
        p, with_fpl = pool(g)
        row = {"record": record, "variant": variant, "season": season, "gameweek": int(gw), "with_fpl": with_fpl,
               "players": len(p), "ours_top20": _top(p, "projected"),
               "fpl_top20": _top(p, "fpl_projected") if with_fpl else np.nan,
               "average_top20": _top(p, "season_average"), "best_top20": _top(p, "actual")}
        src = g["source"].dropna() if "source" in g else pd.Series(dtype="object")  # step 3e
        row["source"] = src.iloc[0] if len(src) else None
        row["data_age_hours"] = float(g["data_age_hours"].max()) if "data_age_hours" in g else np.nan
        for who, col in (("ours", "projected"), ("fpl", "fpl_projected"), ("average", "season_average"),
                         ("best", "actual")):
            c = _first(p, col) if (who != "fpl" or with_fpl) else _first(p.iloc[0:0], col)
            row.update({f"{who}_{k}": v for k, v in c.items()})
        out.append(row)
    return pd.DataFrame(out)


def _shares(row: dict) -> dict:
    best = row["best_top20"]
    ok = best is not None and not pd.isna(best) and best > 0
    return {f"{who}_share_of_best": (row[f"{who}_top20"] / best if ok else np.nan)
            for who in ("ours", "fpl", "average")}


def _with_totals(per: pd.DataFrame, value_columns: list[str]) -> list[dict]:
    """The per-gameweek rows and, per variant and season (and "all"), the average over total_gameweeks()."""
    out = []
    for (record, variant), pv in per.groupby(["record", "variant"], sort=True):
        for season, ps in _groups(pv):
            if season != ALL:
                out += [{**r, "gameweeks": 1} for r in ps.to_dict("records")]
            use = total_gameweeks(ps).dropna(subset=[c for c in value_columns if not c.startswith("fpl")])
            row = {"record": record, "variant": variant, "season": season, "gameweek": None, "gameweeks": len(use),
                   "players": None, **{c: float(use[c].mean()) if len(use) else np.nan for c in value_columns}}
            out.append(row)
    return out


def top_end(err: pd.DataFrame) -> pd.DataFrame:
    """Measure 3: the average real points of the top 20 by each ranking, and the real best 20, per gameweek and in
    total. Our top 20 is the same number as step 4's pick_quality top_20 (the same pool and sort)."""
    if err.empty:
        return frame("top_end", [], COLUMNS["top_end"])
    per = _per_gameweek(err)
    cols = ["ours_top20", "fpl_top20", "average_top20", "best_top20"]
    rows = _with_totals(per[["record", "variant", "season", "gameweek", "with_fpl", "players", "source",
                             "data_age_hours"] + cols], cols)
    return frame("top_end", [{**r, **_shares(r)} for r in rows], COLUMNS["top_end"])


def captain(err: pd.DataFrame) -> pd.DataFrame:
    """Measure 4: the real points x 2 of the number 1 of each ranking and of the best player, per gameweek; the
    totals give the average per gameweek (no names)."""
    if err.empty:
        return frame("captain", [], COLUMNS["captain"])
    per = _per_gameweek(err)
    who = [c for c in COLUMNS["captain"] if c.split("_")[0] in ("ours", "fpl", "average", "best")]
    rows = _with_totals(per[["record", "variant", "season", "gameweek", "with_fpl", "players"] + who],
                        [f"{w}_points" for w in ("ours", "fpl", "average", "best")])
    return frame("captain", rows, COLUMNS["captain"])


# ---------- 5. the bar ----------

def load_bar(path: Path | None = None) -> tuple[dict | None, list[str]]:
    """config/bar.json: (the bar, []) or (None, the problems). No file: (None, [])."""
    path = Path(path or BAR_FILE)
    if not path.exists():
        return None, []
    try:
        bar = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        return None, [f"{path.name} is not valid JSON ({err})"]
    problems = bar_problems(bar)
    return (None, problems) if problems else (bar, [])


def bar_problems(bar) -> list[str]:
    """What is wrong with a bar. An empty list: it can be used."""
    if not isinstance(bar, dict):
        return ["the bar is not a JSON object"]
    out = []
    try:
        date.fromisoformat(str(bar.get("decided_on")))
    except ValueError:
        out.append("decided_on must be a date (YYYY-MM-DD)")
    if not isinstance(bar.get("season"), str):
        out.append("season must be a text such as \"2026-27\"")
    first, last, need = bar.get("first_gameweek"), bar.get("last_gameweek"), bar.get("gameweeks_needed")
    if not all(isinstance(x, int) and not isinstance(x, bool) for x in (first, last, need)):
        out.append("first_gameweek, last_gameweek and gameweeks_needed must be whole numbers")
    elif not (1 <= first <= last <= 38 and 1 <= need <= last - first + 1):
        out.append("the gameweeks must be in order, and gameweeks_needed at most the number of gameweeks")
    rules = bar.get("rules")
    if not isinstance(rules, list) or not rules:
        out.append("rules must be a list with at least one rule")
        return out
    names = [r.get("name") for r in rules if isinstance(r, dict)]
    if len(set(names)) != len(rules):
        out.append("each rule needs its own name")
    for i, r in enumerate(rules, 1):
        out += _rule_problems(r, f"rule {i}", MEASURES)
    if "changed_on" in bar:  # step 4.6
        try:
            date.fromisoformat(str(bar.get("changed_on")))
        except ValueError:
            out.append("changed_on must be a date (YYYY-MM-DD)")
    totals = bar.get("total_rules", [])  # step 4.6: optional; a bar without it has per-gameweek rules only
    if not isinstance(totals, list):
        out.append("total_rules must be a list")
        return out
    for i, r in enumerate(totals, 1):
        out += _rule_problems(r, f"total rule {i}", {m: MEASURES[m] for m in TOTAL_MEASURES})
        if isinstance(r, dict) and r.get("over") != OVER:
            out.append(f"total rule {i}: over must be \"{OVER}\"")
    names += [r.get("name") for r in totals if isinstance(r, dict)]
    if len(set(names)) != len(names) and "each rule needs its own name" not in out:
        out.append("each rule needs its own name")
    return out


def _rule_problems(r, label: str, measures: dict) -> list[str]:
    """What is wrong with one rule: its name, measure, benchmark, test and margin."""
    if not isinstance(r, dict) or not isinstance(r.get("name"), str):
        return [f"{label}: needs a name"]
    out = []
    m = measures.get(r.get("measure"))
    if m is None:
        out.append(f"{label}: measure must be one of {', '.join(measures)}")
    elif r.get("against") not in set(m[2]) - {"ours"}:
        out.append(f"{label}: against must be one of {', '.join(k for k in m[2] if k != 'ours')}")
    if r.get("test") not in TESTS:
        out.append(f"{label}: test must be one of {', '.join(TESTS)}")
    margin = r.get("margin", 0)
    if not isinstance(margin, (int, float)) or isinstance(margin, bool) or margin < 0:
        out.append(f"{label}: margin must be a number of 0 or more")
    return out


def rule_result(rule: dict, ours: float, benchmark: float) -> str:
    """pass, fail or no data. "beats": ours is better by more than the margin. "matches_or_beats": ours is worse by at
    most the margin. Better = lower for an error, higher for points."""
    if ours is None or benchmark is None or pd.isna(ours) or pd.isna(benchmark):
        return NO_DATA
    lower = MEASURES[rule["measure"]][1]
    better_by = (benchmark - ours) if lower else (ours - benchmark)
    margin = float(rule.get("margin", 0))
    ok = better_by > margin if rule["test"] == "beats" else better_by >= -margin - 1e-12
    return PASS if ok else FAIL


def gameweek_result(results: list[str]) -> str:
    """A gameweek passes if every rule passes. Any fail: fail. Else, with a rule without data: no data."""
    if FAIL in results:
        return FAIL
    return NO_DATA if NO_DATA in results else PASS


def bar_status(tables: dict, bar: dict | None, missing=(), missing_captains: dict | None = None) -> pd.DataFrame:
    """Each rule per gameweek (rule = the rule's name), the gameweek's result (rule "gameweek"), and two kinds of
    total: rule "bar" for the bar's season and gameweeks (pass, fail or open: not decided yet), and rule "season" for
    each season (all its gameweeks; no result: a reference, for example the in-sample back-test).
    Step 4.6: one row per total rule of the bar (rule = its name, gameweek empty, measure set): see total_rule.
    missing (step 3e): (record, variant, season, gameweek) with results but no file: rule MISSING_RULE and the
    gameweek fail. missing_captains (step 4.6): (season, gameweek) -> {"fpl": FPL's captain's real points x 2} for
    those gameweeks (rows.fpl_captains); our captain counts 0 there."""
    if bar is None:
        return frame("bar_status", [], COLUMNS["bar_status"])
    te = tables["top_end"]
    per = te[te["gameweek"].notna()][["record", "variant", "season", "gameweek"]]
    keys = ["record", "variant", "season", "gameweek"]
    values = {}
    for table in {m[0] for m in MEASURES.values()}:
        t = tables[table]
        t = t[t["gameweek"].notna()]
        if table == "outcome_bands":
            t = t[t["band"] == "all"]
        values[table] = t.set_index(keys)
    out = []
    for k in per.itertuples(index=False):
        key = tuple(k)
        results = []
        for rule in bar["rules"]:
            table, _, cols = MEASURES[rule["measure"]]
            row = values[table].loc[key] if key in values[table].index else None
            ours, bench = (_value(row, cols[who]) for who in ("ours", rule["against"]))
            res = rule_result(rule, ours, bench)
            results.append(res)
            out.append({**k._asdict(), "rule": rule["name"], "measure": rule["measure"], "against": rule["against"],
                        "ours": ours, "benchmark": bench, "result": res})
        out.append({**k._asdict(), "rule": "gameweek", "result": gameweek_result(results)})
    scored = {tuple(k) for k in per.itertuples(index=False)}
    for record, variant, season, gameweek in missing:
        if (record, variant, season, gameweek) in scored:
            continue
        key = {"record": record, "variant": variant, "season": season, "gameweek": int(gameweek)}
        out += [{**key, "rule": MISSING_RULE, "result": FAIL}, {**key, "rule": "gameweek", "result": FAIL}]
    gw = pd.DataFrame([r for r in out if r["rule"] == "gameweek"], columns=keys + ["result"])
    for (record, variant, season), g in gw.groupby(["record", "variant", "season"], sort=True):
        scored = g[g["result"] != NO_DATA]
        out.append({"record": record, "variant": variant, "season": season, "gameweek": None, "rule": "season",
                    "gameweeks_scored": len(scored), "gameweeks_passed": int((scored["result"] == PASS).sum())})
        if season == bar["season"]:
            window = g[(g["gameweek"] >= bar["first_gameweek"]) & (g["gameweek"] <= bar["last_gameweek"])]
            gone = {int(x) for x in window["gameweek"]} - {int(k.gameweek) for k in per.itertuples(index=False)
                                                           if (k.record, k.variant, k.season) == (record, variant, season)}
            totals = [total_rule(rule, bar, tables, (record, variant, season), sorted(int(x) for x in window["gameweek"]),
                                 gone, missing_captains or {}) for rule in bar.get("total_rules", [])]
            out += totals
            out.append(bar_total(bar, g, record, variant, season, [t["result"] for t in totals]))
    return frame("bar_status", out, COLUMNS["bar_status"])


def _value(row, column: str) -> float:
    v = row[column] if row is not None else None
    return np.nan if v is None or pd.isna(v) else float(v)


def total_rule(rule: dict, bar: dict, tables: dict, key: tuple, gameweeks: list[int], missing: set[int],
               missing_captains: dict) -> dict:
    """Step 4.6: one total rule over the bar's gameweeks with results so far (gameweeks: scored and missing).
    ours and benchmark: the sums of step 4.2's per-gameweek values (the captain: real points x 2 of each ranking's
    number 1). A missing gameweek: ours 0, the benchmark from missing_captains (none there: no data).
    result: open while a gameweek of the bar has no results; then the rule's test on the sums (rule_result):
    pass, fail, or no data when a gameweek has no benchmark (FPL's number not saved)."""
    record, variant, season = key
    table, _, cols = MEASURES[rule["measure"]]
    t = tables[table]
    t = t[(t["record"] == record) & (t["variant"] == variant) & (t["season"] == season) & t["gameweek"].notna()]
    values = t.set_index(t["gameweek"].astype(int))
    ours = bench = 0.0
    for g in gameweeks:
        if g in missing:
            ours_g, bench_g = 0.0, (missing_captains.get((season, g)) or {}).get(rule["against"], np.nan)
        else:
            row = values.loc[g] if g in values.index else None
            ours_g, bench_g = _value(row, cols["ours"]), _value(row, cols[rule["against"]])
        ours += ours_g
        bench += np.nan if bench_g is None else bench_g
    left = (bar["last_gameweek"] - bar["first_gameweek"] + 1) - len(gameweeks)
    result = OPEN if left > 0 else rule_result(rule, ours, bench)
    return {"record": record, "variant": variant, "season": season, "gameweek": None, "rule": rule["name"],
            "measure": rule["measure"], "against": rule["against"], "ours": ours, "benchmark": bench, "result": result,
            "gameweeks_scored": len(gameweeks), "gameweeks_left": left}


def totals_of(bs: pd.DataFrame, variant: str | None = None) -> pd.DataFrame:
    """Step 4.6: the total rules' rows of a bar_status table (gameweek empty, measure set), of one variant or all."""
    if bs.empty or "measure" not in bs:
        return bs.iloc[0:0]
    t = bs[bs["gameweek"].isna() & bs["measure"].notna()]
    return t if variant is None else t[t["variant"] == variant]


def bar_total(bar: dict, gw: pd.DataFrame, record: str, variant: str, season: str, totals=()) -> dict:
    """The bar's verdict over its gameweeks. A gameweek with no data counts as scored, not passed.
    totals (step 4.6): the total rules' results (pass, fail, no data, or open while gameweeks are left).
    pass: enough gameweeks passed and every total rule passes. fail: even if every gameweek left passes, too few; or a
    total rule fails, or has no data at the end. open: not decided yet."""
    first, last, need = bar["first_gameweek"], bar["last_gameweek"], bar["gameweeks_needed"]
    g = gw[(gw["gameweek"] >= first) & (gw["gameweek"] <= last)]
    passed = int((g["result"] == PASS).sum())
    left = (last - first + 1) - len(g)
    weeks = PASS if passed >= need else (FAIL if passed + left < need else OPEN)
    if weeks == FAIL or any(t in (FAIL, NO_DATA) for t in totals):
        result = FAIL
    elif weeks == PASS and all(t == PASS for t in totals):
        result = PASS
    else:
        result = OPEN
    return {"record": record, "variant": variant, "season": season, "gameweek": None, "rule": "bar",
            "result": result, "gameweeks_scored": len(g), "gameweeks_passed": passed, "gameweeks_needed": need,
            "gameweeks_left": left}


def build(rows: pd.DataFrame, err: pd.DataFrame, bar: dict | None = None, missing=(),
          missing_captains: dict | None = None) -> dict[str, pd.DataFrame]:
    """The five scoreboard tables of one record. missing and missing_captains: see bar_status (steps 3e and 4.6)."""
    t = {"ranges": ranges(rows), "outcome_bands": outcome_bands(err), "top_end": top_end(err), "captain": captain(err)}
    t["bar_status"] = bar_status(t, bar, missing, missing_captains)
    return t
