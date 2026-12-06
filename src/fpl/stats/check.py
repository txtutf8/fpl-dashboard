"""Step 4.4 check: our own stats. Run: python -m src.fpl.stats.check

Prints one line per rule: OK, INFO or PROBLEM, and exits with code 1 if any rule is a PROBLEM (accepted lines in
config/accepted.json print as INFO; step 4.1). The lines, per the step file:
- Scoring rules: FPL's settings (a deadline copy) and FPL's rules text give FPL's own points, per season (R7).
- Source rows: rows, double gameweeks, rows with no known match, and the join of threat and creativity (minutes equal).
- Fields: the stats a season lacks (2022/23: xG, xA, xGC and starts from GW16; 2022/23 to 2024/25: no CBIT,
  recoveries or tackles). Not filled in: the stats that need them are empty for that season.
- Deserved points (goals): real goals and deserved goals (xG) per season. PROBLEM when a season's gap is more than
  3 standard errors of luck (the square root of the xG): FPL's xG would then look broken. Rule set on 6 Dec 2026.
- Deserved points (next match): the typical error (RMSE) of both predictions, per season and for all seasons.
  PROBLEM when deserved points are worse for all seasons together (the step file's "Done when").
- Club defence factor: the recorded weights, the grid run again (PROBLEM if the recorded pair is no longer the
  best), and per season the range of the factors with the clubs at each end.
- Trends, With or without, Early substitutions: rows, empty values and the largest values.
- Look-ahead: the five tables at an earlier deadline, from the full data and from a copy without the later matches
  (this season and the newest past season). Every value must be equal.
"""

from __future__ import annotations

import gzip
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import accepted, load, past

from . import backtest, rules, source, tables

LUCK_Z = 3.0  # deserved goals: PROBLEM above 3 standard errors of luck
LOOK_AHEAD_BACK = 3  # this season: test at the deadline 3 gameweeks before the newest results
LOOK_AHEAD_PAST_GW = 20  # past season: test at the GW20 deadline (a shorter season: 3 gameweeks before its end)
# The past season's file joins FPL's player list (known at a gameweek's deadline: step 2b's past_players rule) and the
# match stats (known after it). In the copy, the test gameweek keeps these list columns; its match stats are blanked.
LIST_COLUMNS = {"name", "position", "team", "element", "fixture", "opponent_team", "was_home", "kickoff_time", "round",
                "GW", "value", "selected", "transfers_balance", "transfers_in", "transfers_out", "modified"}


def _gws(values) -> str:
    return ", ".join(str(int(v)) for v in values)


# ---------- the lines ----------

def check_scoring(reads: dict[str, source.Source], scoring: rules.Scoring | None) -> list:
    if scoring is None:
        return [("PROBLEM", "Scoring rules: no deadline copy holds FPL's scoring settings, so deserved points cannot be "
                            "made. Step 1 saves one in each deadline window.")]
    parts, bad = [], []
    for season, src in reads.items():
        single = src.rows[(src.rows["n_fixtures"] == 1) & src.rows["position"].notna()]
        diff = int((rules.fpl_points(single, scoring) != single["total_points"].to_numpy(dtype=float)).sum())
        parts.append(f"{season} {len(single) - diff:,} of {len(single):,}")
        if diff:
            bad.append(f"{season}: {diff:,} rows")
    text = (f"Scoring rules: FPL's settings ({scoring.source}) and FPL's rules text give FPL's own points in "
            f"{'; '.join(parts)} single-match rows")
    if bad:
        return [("PROBLEM", f"{text}. They differ in {'; '.join(bad)}: deserved points use the wrong real values "
                            f"there. Find the rule that changed.")]
    return [("OK", text + ".")]


def check_source(reads: dict[str, source.Source]) -> list:
    parts, problems = [], []
    for season, src in reads.items():
        n = src.notes
        parts.append(f"{season} {n['rows']:,} rows ({n['double']:,} in double gameweeks, {n['no_fixture']:,} with no "
                     f"proven club)")
        if n["minutes_differ"] or n["raw_missing"]:
            problems.append(f"{season}: {n['minutes_differ']:,} rows where the source file's minutes differ, "
                            f"{n['raw_missing']:,} rows with no threat or creativity")
    text = f"Source rows: {'; '.join(parts)}"
    if problems:
        return [("PROBLEM", f"{text}. The join of threat and creativity fails: {'; '.join(problems)}.")]
    return [("OK", f"{text}. Threat and creativity join every row, with equal minutes. A double gameweek stays one "
                   f"row: the stats that need one match leave it out.")]


def check_fields(reads: dict[str, source.Source]) -> list:
    out = []
    for season, src in reads.items():
        first = src.notes["first_gameweek"]
        lacks = []
        late = [c for c in ("xg", "xa", "xgc", "starts") if first.get(c) not in (None, 1)]
        if late:
            g = max(first[c] for c in late)
            before = int((src.rows["gameweek"] < g).sum())
            lacks.append(f"xG, xA, xGC and starts start at GW{g} (FPL added them then): the {before:,} rows before "
                         f"have no deserved points, and early substitutions start at GW{g}")
        if not src.notes["fields"]["cbit"]:
            lacks.append("no CBIT, recoveries or tackles (FPL added them in 2025/26): no defensive actions and no club "
                         "defence factor")
        if lacks:
            out.append(("INFO", f"Fields ({season}): {'; '.join(lacks)}. Not filled in."))
    return out


def check_goals(reads: dict[str, source.Source]) -> list:
    parts, bad = [], []
    for season, src in reads.items():
        r = src.rows[src.rows["xg"].notna()]
        if r.empty:
            continue
        xg, goals = float(r["xg"].sum()), float(r["goals"].sum())
        z = (goals - xg) / np.sqrt(xg) if xg > 0 else np.nan
        parts.append(f"{season} real {goals:,.0f}, deserved {xg:,.1f} (real {goals / xg - 1:+.1%}, {z:+.1f} SE)")
        if abs(z) > LUCK_Z:
            bad.append(season)
    if not parts:
        return [("PROBLEM", "Deserved points (goals): no season has xG.")]
    text = f"Deserved points (goals): {'; '.join(parts)}. SE = the luck alone, the square root of the xG"
    if bad:
        return [("PROBLEM", f"{text}. More than {LUCK_Z:g} SE in {', '.join(bad)}: check FPL's xG there.")]
    return [("OK", f"{text}; all within {LUCK_Z:g} SE.")]


def check_next_match(summary: pd.DataFrame) -> list:
    if summary.empty or summary["rows"].sum() == 0:
        return [("PROBLEM", "Deserved points (next match): no rows to test.")]
    per = [f"{r.season} {r.deserved_rmse:.3f} against {r.real_rmse:.3f} ({r.rows:,} matches)"
           for r in summary.itertuples() if r.season != "all"]
    a = summary[summary["season"] == "all"].iloc[0]
    worse = [r.season for r in summary.itertuples() if r.season != "all" and r.deserved_rmse > r.real_rmse]
    text = (f"Deserved points (next match): typical error of the average of his earlier matches (at least "
            f"{backtest.MIN_EARLIER}, minutes > 0), deserved against real points, no bonus: all seasons "
            f"{a.deserved_rmse:.3f} against {a.real_rmse:.3f} ({a.rows:,} matches); {'; '.join(per)}. Average error "
            f"{a.deserved_mae:.3f} against {a.real_mae:.3f}; bias {a.deserved_bias:+.3f} against {a.real_bias:+.3f}")
    if a.deserved_rmse > a.real_rmse:
        return [("PROBLEM", f"{text}. Deserved points predict worse than real points.")]
    tail = f" Worse in {', '.join(worse)}." if worse else " Better in every season."
    return [("OK", text + "." + tail)]


def check_defence(reads: dict[str, source.Source], factors: dict[str, pd.DataFrame], grids: dict) -> list:
    out = []
    try:
        w = tables.read_weights()
        rec = json.loads(tables.WEIGHTS_FILE.read_text())
    except (OSError, KeyError, ValueError) as err:
        return [("PROBLEM", f"Club defence factor: {tables.WEIGHTS_FILE.name} cannot be read ({err}). Run python -m "
                            f"src.fpl.stats.tune.")]
    hl = "no decay" if w["half_life"] is None else f"half-life {w['half_life']:g} matches"
    t = rec.get("tuning", {})
    text = (f"Club defence factor: weights {hl}, k {w['k']:g} (chosen {rec.get('made_on')} on "
            f"{rec.get('tuning_season')}: typical error {t.get('rmse')} against {t.get('rmse_no_factor')} with no factor")
    x = rec.get("test")
    if x:
        text += f"; recorded test on {x['season']}: {x['rmse']} against {x['rmse_no_factor']}"
    text += ")"
    season = rec.get("tuning_season")
    grid = grids.get(season)
    if grid is None or grid.empty:
        out.append(("PROBLEM", f"{text}. The tuning season {season} has no defensive actions now."))
    else:
        b = backtest.best(grid)
        b_hl = None if b["half_life"] is None or np.isnan(b["half_life"]) else float(b["half_life"])
        if b_hl != w["half_life"] or float(b["k"]) != w["k"]:
            out.append(("PROBLEM", f"{text}. The grid now picks {b_hl} and {b['k']:g} (typical error {b['rmse']:.4f}): "
                                   f"run python -m src.fpl.stats.tune and record why."))
        else:
            out.append(("OK", f"{text}. The grid run again picks the same pair."))
    this = source.this_season(next(iter(reads.values())).data_dir) if reads else None
    if this in grids and grids[this] is not None and not grids[this].empty:
        g = grids[this]
        mine = g[(~g["no_factor"]) & (g["k"] == w["k"]) &
                 (g["half_life"].isna() if w["half_life"] is None else g["half_life"] == w["half_life"])]
        none = g[g["no_factor"]]
        if len(mine) and len(none):
            out.append(("INFO", f"Club defence factor ({this}, now): typical error {mine.iloc[0]['rmse']:.4f} against "
                                f"{none.iloc[0]['rmse']:.4f} with no factor ({int(mine.iloc[0]['club_matches'])} "
                                f"club-matches). Step 4.3 decides if the factor is worth a challenger."))
    for season, f in factors.items():
        if f.empty:
            continue
        f = f.sort_values("defensive_actions_forced_factor")
        lo, hi = f.head(3), f.tail(3).iloc[::-1]
        out.append(("INFO", f"Club defence factor ({season}): {len(f)} clubs, {f['defensive_actions_forced_factor'].min():.3f}"
                            f" to {f['defensive_actions_forced_factor'].max():.3f}. Most forced: "
                            + ", ".join(f"{r.club} {r.defensive_actions_forced_factor:.3f}" for r in hi.itertuples())
                            + ". Least: " + ", ".join(f"{r.club} {r.defensive_actions_forced_factor:.3f}"
                                                      for r in lo.itertuples()) + "."))
    return out


def _names(src: source.Source) -> dict[int, str]:
    """player_id -> a name for the report lines (step 2's players or step 2b's past_players)."""
    try:
        p = load.players(data_dir=src.data_dir) if src.this_season else past.players(src.season, data_dir=src.data_dir)
        p = p.dropna(subset=["player_id", "name"])
        return dict(zip(p["player_id"].astype(int), p["name"].astype(str)))
    except Exception:  # noqa: BLE001 - names are only for the report
        return {}


def check_trends(t: dict[str, pd.DataFrame], reads: dict[str, source.Source]) -> list:
    out = []
    for season, d in t.items():
        names = _names(reads[season])
        empty = int(d["threat_90_last5"].isna().sum())
        full = d.dropna(subset=["threat_ratio"])
        full = full[full["threat_90_season"] >= 1.0]  # a ratio of a tiny rate means little
        top = full.sort_values("threat_ratio", ascending=False).head(3)
        text = ", ".join(f"{names.get(int(r.player_id), r.player_id)} ({r.club}) {r.threat_ratio:.2f}"
                         for r in top.itertuples())
        out.append(("OK" if len(d) else "INFO",
                    f"Trends ({season}): {len(d):,} players, {empty:,} with fewer than {tables.TREND_MATCHES} matches of "
                    f"{tables.TREND_MIN_MINUTES}+ minutes (empty rates). Largest threat rise (last 5 / season, season "
                    f"rate 1+ per 90): {text or 'none'}."))
    return out


def check_with_without(t: dict[str, pd.DataFrame], reads: dict[str, source.Source]) -> list:
    out = []
    for season, d in t.items():
        names = _names(reads[season])
        empty = int(d["xg_share_without"].isna().sum())
        top = d.reindex(d["shift_xg"].abs().sort_values(ascending=False).index).head(3)
        text = ", ".join(f"{names.get(int(r.player_id), r.player_id)} without {names.get(int(r.teammate_id), r.teammate_id)}"
                         f" {r.shift_xg:+.3f} ({r.matches_without} without)" for r in top.itertuples())
        out.append(("OK" if len(d) else "INFO",
                    f"With or without ({season}): {len(d):,} player-teammate rows, {empty:,} with no match without the "
                    f"teammate (shift 0). Largest xG-share shifts after shrinkage: {text or 'none'}."))
    return out


def check_early(t: dict[str, pd.DataFrame], reads: dict[str, source.Source]) -> list:
    out = []
    for season, d in t.items():
        names = _names(reads[season])
        won, starts = int(d["starts_won_by_2"].sum()), int(d["starts"].sum())
        e_won, e_other = int(d["early_off_won_by_2"].sum()), int(d["early_off_other"].sum())
        top = d[d["starts_won_by_2"] >= 3].sort_values("early_off_share_won_by_2", ascending=False).head(3)
        text = ", ".join(f"{names.get(int(r.player_id), r.player_id)} {r.early_off_share_won_by_2:.2f} "
                         f"({r.early_off_won_by_2} of {r.starts_won_by_2})" for r in top.itertuples())
        share = (f"off before 60 in {e_won / won:.0%} of {won:,} starts won by 2+, {e_other / (starts - won):.0%} of "
                 f"{starts - won:,} other starts" if won and starts > won else "no starts yet")
        out.append(("OK" if len(d) else "INFO",
                    f"Early substitutions ({season}): {len(d):,} players; {share}. Highest share when won by 2+ (3+ such "
                    f"starts): {text or 'none'}. Weakness: the final margin stands in for the score when he came off."))
    return out


# ---------- look-ahead ----------

def _equal(a: dict[str, pd.DataFrame], b: dict[str, pd.DataFrame]) -> tuple[int, int]:
    """(cells compared, cells that differ) over the five tables."""
    cells, differ = 0, 0
    for name, x in a.items():
        y = b[name]
        if x.shape != y.shape or list(x.columns) != list(y.columns):
            return cells, max(1, x.size)
        x, y = x.reset_index(drop=True), y.reset_index(drop=True)
        for col in x.columns:
            u, v = x[col], y[col]
            if pd.api.types.is_float_dtype(u):
                same = np.isclose(u.to_numpy(dtype=float), v.to_numpy(dtype=float), rtol=0, atol=1e-12, equal_nan=True)
            else:
                same = (u.astype("object").where(u.notna(), None).to_numpy() ==
                        v.astype("object").where(v.notna(), None).to_numpy())
            cells += len(u)
            differ += int((~same).sum())
    return cells, differ


def _cut_folder(data_dir: Path, tmp: Path, this_gw: int | None, past_season: str | None, past_gw: int | None) -> Path:
    """A copy of data/ without the later matches: links to every file, but no results file from this_gw on, and the
    past season's match file without its rows after past_gw (past_gw's rows keep only the player list: LIST_COLUMNS).
    Nothing in data/ is changed."""
    cut = tmp / "data"
    cut.mkdir()
    for entry in data_dir.iterdir():
        if entry.name in ("gameweeks", "past"):
            continue
        (cut / entry.name).symlink_to(entry.resolve())
    (cut / "gameweeks").mkdir()
    for gw, path in ((int(p.name[2:4]), p) for p in sorted((data_dir / "gameweeks").glob("gw??.json.gz"))):
        if this_gw is None or gw < this_gw:
            (cut / "gameweeks" / path.name).symlink_to(path.resolve())
    (cut / "past").mkdir()
    for folder in sorted((data_dir / "past").iterdir()) if (data_dir / "past").exists() else []:
        if folder.name != past_season:
            (cut / "past" / folder.name).symlink_to(folder.resolve())
            continue
        dest = cut / "past" / folder.name
        shutil.copytree(folder, dest)
        fx = past.fixtures(past_season, data_dir=data_dir)
        gw_of = dict(zip(fx["fixture_id"].astype(int), fx["gameweek"].astype(int)))
        with gzip.open(folder / "merged_gw.csv.gz", "rt", encoding="utf-8", newline="") as fh:
            raw = pd.read_csv(fh, low_memory=False)
        gw = pd.to_numeric(raw["fixture"], errors="coerce").map(gw_of).fillna(pd.to_numeric(raw["round"], errors="coerce"))
        raw = raw[(gw <= past_gw).to_numpy()].copy()
        stats = [c for c in raw.columns if c not in LIST_COLUMNS]
        raw.loc[(gw[gw <= past_gw] == past_gw).to_numpy(), stats] = np.nan  # the list is known; the match is not
        with gzip.open(dest / "merged_gw.csv.gz", "wt", encoding="utf-8", newline="") as fh:
            raw.to_csv(fh, index=False)
    return cut


def check_look_ahead(data_dir: Path = source.DATA_DIR) -> list:
    """The five tables at an earlier deadline from the full data and from a copy without the later matches."""
    this = source.this_season(data_dir)
    done = load.gameweeks(data_dir=data_dir)
    done = sorted(done.loc[done["finished"].fillna(False), "gameweek"].astype(int))
    this_gw = done[-1] + 1 - LOOK_AHEAD_BACK if len(done) > LOOK_AHEAD_BACK else None
    past_seasons = past.saved_seasons(data_dir)
    past_season = past_seasons[-1] if past_seasons else None
    past_gw = None
    if past_season:
        gws = past.gameweeks(past_season, data_dir=data_dir).dropna(subset=["deadline_time"])
        last = int(gws["gameweek"].max()) if len(gws) else 0
        past_gw = min(LOOK_AHEAD_PAST_GW, last + 1 - LOOK_AHEAD_BACK)
        past_gw = past_gw if past_gw >= 2 and past_gw in set(gws["gameweek"].astype(int)) else None
    tests = []
    if this_gw:
        tests.append((this, load.deadline(this_gw, data_dir), this_gw))
    if past_gw:
        tests.append((past_season, past.deadline(past_season, past_gw, data_dir), past_gw))
    if not tests:
        return [("INFO", "Look-ahead: no season has enough gameweeks to test.")]
    with tempfile.TemporaryDirectory() as tmp:
        cut = _cut_folder(Path(data_dir), Path(tmp), this_gw, past_season if past_gw else None, past_gw)
        parts, bad = [], []
        for season, as_of, gw in tests:
            full = tables.all_tables(as_of, season, data_dir)
            less = tables.all_tables(as_of, season, cut)
            cells, differ = _equal(full, less)
            parts.append(f"{season} at the GW{gw} deadline: {cells:,} values, {differ:,} differ")
            if differ:
                bad.append(season)
    text = f"Look-ahead: the five tables from the full data and from a copy without the later matches: {'; '.join(parts)}"
    return [("PROBLEM", f"{text}. A later match changes an earlier stat.")] if bad else [("OK", text + ".")]


# ---------- the run ----------

def run_checks(data_dir: Path = source.DATA_DIR, look_ahead: bool = True) -> tuple[list, dict]:
    started = time.perf_counter()
    results: list = []
    seasons = source.seasons(data_dir)
    reads = {s: source.read(None, s, data_dir) for s in seasons}
    scoring = rules.scoring(None, data_dir)
    results += check_scoring(reads, scoring)
    results += check_source(reads)
    results += check_fields(reads)
    results += check_goals(reads)
    preds = pd.concat([backtest.next_match(src) for src in reads.values()], ignore_index=True)
    summary = backtest.next_match_summary(preds)
    results += check_next_match(summary)
    grids = {s: backtest.defence_grid(src) for s, src in reads.items() if src.notes["fields"]["cbit"]}
    all_t = {s: tables.all_tables(src=src) for s, src in reads.items()}
    results += check_defence(reads, {s: t["club_defence_factor"] for s, t in all_t.items()}, grids)
    results += check_trends({s: t["player_trends"] for s, t in all_t.items()}, reads)
    results += check_with_without({s: t["with_without"] for s, t in all_t.items()}, reads)
    results += check_early({s: t["early_subs"] for s, t in all_t.items()}, reads)
    if look_ahead:
        results += check_look_ahead(data_dir)
    rows = {s: {n: len(t) for n, t in tt.items()} for s, tt in all_t.items()}
    results.append(("INFO", f"Run time: {time.perf_counter() - started:.1f} s for {len(seasons)} seasons "
                            f"({', '.join(seasons)}), the back-tests and the look-ahead test."))
    return results, {"tables": all_t, "rows": rows, "summary": summary, "grids": grids}


def main() -> int:
    print("Step 4.4 check: our own stats\n")
    results, report = run_checks()
    print(f"  {'Season':<9} {'match_stats':>12} {'club_factor':>12} {'trends':>7} {'with_without':>13} {'early_subs':>11}")
    for season, n in report["rows"].items():
        print(f"  {season:<9} {n['match_stats']:>12,} {n['club_defence_factor']:>12,} {n['player_trends']:>7,}"
              f" {n['with_without']:>13,} {n['early_subs']:>11,}")
    print()
    return accepted.finish(results, "src.fpl.stats.check")  # step 4.1: config/accepted.json


if __name__ == "__main__":
    sys.exit(main())
