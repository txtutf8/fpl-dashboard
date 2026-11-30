"""Step 4 check: the Track record.

Run: python -m src.fpl.record.check

Reads only the files in data/ (through steps 2, 2b and 3d) and config/variants.json. Needs no internet.
Takes about 1 to 2 minutes (most of it is step 3d's back-test).
Prints the back-test record and the live record in plain English: average error against FPL's, the top-10 hit
rate, pick quality, the calibration (also the 1-point groups above 3 points), the bias by position, why we missed,
the biggest misses, luck and the repeat test. Then the live error against the back-test error for the same
gameweeks. Then one line per rule: OK, PROBLEM or INFO. Exits with code 1 if any rule is a PROBLEM.

The step's rules (docs/steps/step-4-record.md, "Done when"):
- Every table fills for every active variant, and for every gameweek with projections and results.
- With two or more variants, variant_comparison compares each challenger with main on the same rows.
- The luck table has a row for each player with minutes this season.
- The hand-checked example of 10 players matches the errors table.
- Live and back-test rows never mix.
- pick_quality fills for each gameweek, for each variant and for the two benchmarks (where FPL's number is saved).
- The live error and the back-test error for the same gameweeks are close.
- Step 4.1: "other" holds less than 10% of the error size (each miss is named by a part).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from src.fpl import accepted, load

from . import Record, backtest_record, examples, live_record, luck, metrics
from .metrics import REASONS, TABLES

LIVE_GAP = 0.10  # live and back-test: a gap in average error above 0.10 points per player-gameweek is a PROBLEM
MIN_SHARED = 1000  # ... judged only with 1,000+ shared player-gameweeks (about 2 gameweeks)
NORMAL_BEYOND_TWO = 0.0455  # the share of a normal curve beyond 2 standard deviations (points luck scores)
OTHER_LIMIT = 0.10  # step 4.1: "other" must hold less than 10% of the error size


def _variant_names(rec: Record) -> list[str]:
    """The variants with rows in a record, main first."""
    names = set(rec.rows["variant"]) if len(rec.rows) else set()
    return sorted(names, key=lambda v: (v != rec.main, v))


def _players(n: int) -> str:
    return f"{n} player" if n == 1 else f"{n} players"


# ---------- rules ----------

def check_example_rules() -> list[tuple[str, str]]:
    """The 10 hand-checked rows, through errors(): the same error, buckets and reason as by hand."""
    res = examples.compare(metrics.errors(examples.scored_rows()))
    bad = res[~res["ok"]]
    if len(bad):
        return [("PROBLEM", f"Hand example (rules): {len(bad)} of {len(res)} players differ from the hand "
                            f"calculation (player IDs {', '.join(map(str, bad['player_id']))}).")]
    return [("OK", f"Hand example (rules): all {len(res)} players match the hand calculation: error, buckets "
                   "and reason.")]


def check_example_table(err: pd.DataFrame, main: str = "main") -> list[tuple[str, str]]:
    """The same 10 players in the back-test record's errors table (the main variant)."""
    if err.empty:
        return [("PROBLEM", "Hand example (back-test): the back-test record has no rows.")]
    res = examples.compare(err[err["variant"] == main])
    where = f"GW{examples.GAMEWEEK} of {examples.SEASON}"
    missing = res[~res["found"]]
    if len(missing):
        return [("PROBLEM", f"Hand example (back-test): {len(missing)} of the 10 players are not in the errors "
                            f"table for {where}.")]
    wrong = res[~res["same_result"]]
    if len(wrong):
        return [("PROBLEM", f"Hand example (back-test): the real result of {len(wrong)} players differs from FPL's "
                            f"file ({where}).")]
    moved = res[res["projected_gap"] > examples.TOLERANCE]
    if len(moved):
        return [("INFO", f"Hand example (back-test): the projection of {len(moved)} players changed (largest gap "
                         f"{moved['projected_gap'].max():.2f} points). An input step changed its back-test. "
                         "The rules still match the hand example; update its projected points.")]
    if (~res["same_rules"]).any():
        return [("PROBLEM", "Hand example (back-test): the errors table differs from the hand calculation.")]
    return [("OK", f"Hand example (back-test): the errors table matches the hand calculation for all 10 players "
                   f"({where}).")]


def check_fills(rec: Record, variant_names: list[str]) -> list[tuple[str, str]]:
    """Every table has rows for each variant, and the per-gameweek tables for each scored gameweek."""
    label = "Live" if rec.kind == "live" else "Back-test"
    t = rec.tables
    gaps = []
    for v in variant_names:
        empty = [name for name in TABLES if t[name].empty or not (t[name]["variant"] == v).any()]
        if name_list := [n for n in empty if not (n == "variant_comparison")]:
            gaps.append(f"{v}: no rows in {', '.join(name_list)}")
    scored = rec.rows[["variant", "season", "gameweek"]].drop_duplicates() if len(rec.rows) else pd.DataFrame()
    for name in ("errors", "summary", "pick_quality", "biggest_misses"):
        have = t[name][["variant", "season", "gameweek"]].dropna().astype({"gameweek": "int64"}).drop_duplicates()
        missing = scored.merge(have, how="left", indicator=True)
        missing = missing[missing["_merge"] == "left_only"]
        if len(missing):
            gaps.append(f"{name}: {len(missing)} gameweeks with no rows")
    pq = t["pick_quality"]
    if len(pq):
        per_gw = pq.groupby(["variant", "season", "gameweek"])["ranked_by"].apply(set)
        short = per_gw[per_gw.apply(lambda s: not {"variant", "season_average"} <= s)]
        if len(short):
            gaps.append(f"pick_quality: {len(short)} gameweeks without the variant's or the season-average ranking")
    if gaps:
        return [("PROBLEM", f"{label} record: {'; '.join(gaps)}.")]
    n_gw = len(scored)
    fpl_gws = pq[pq["ranked_by"] == "fpl"][["variant", "season", "gameweek"]].drop_duplicates() if len(pq) else pq
    return [("OK", f"{label} record: every table fills for {len(variant_names)} variant(s) "
                   f"({', '.join(variant_names)}) and for each of {n_gw} variant-gameweeks. pick_quality ranks by the "
                   f"variant and by the season average in each, and by FPL's number in {len(fpl_gws)} "
                   "(where it is saved).")]


def check_comparison(rec: Record) -> list[tuple[str, str]]:
    label = "live" if rec.kind == "live" else "back-test"
    names = _variant_names(rec)
    challengers = [v for v in names if v != rec.main]
    if not challengers:
        return [("INFO", f"Variant comparison ({label}): one variant ({', '.join(names) or 'none'}). Nothing to compare.")]
    vc = rec.tables["variant_comparison"]
    out = []
    keys = ["season", "gameweek", "player_id"]
    main_rows = rec.rows[rec.rows["variant"] == rec.main][keys]
    for v in challengers:
        row = vc[(vc["variant"] == v) & (vc["season"] == (metrics.ALL if vc["season"].eq(metrics.ALL).any()
                                                          else vc["season"].max()))]
        shared = len(rec.rows[rec.rows["variant"] == v][keys].merge(main_rows, on=keys))
        if row.empty or int(row["rows"].sum()) != shared:
            out.append(("PROBLEM", f"Variant comparison ({label}): {v} against {rec.main} does not use the "
                                   f"{shared:,} shared rows."))
            continue
        r = row.iloc[0]
        out.append(("OK", f"Variant comparison ({label}): {v} against {rec.main} on the same {shared:,} rows: average "
                          f"error {r['mae']:.3f} against {r['main_mae']:.3f}, typical error {r['rmse']:.3f} against "
                          f"{r['main_rmse']:.3f}; a lower typical error in {int(r['better_gameweeks'])} of "
                          f"{int(r['gameweeks'])} gameweeks."))
    return out


def check_luck(rec: Record) -> list[tuple[str, str]]:
    """The luck table has a row for each player with minutes this season, for each variant."""
    label = "live" if rec.kind == "live" else "back-test"
    if not rec.stats:
        return [("INFO", f"Luck ({label}): no player stats this season yet.")]
    season = max(rec.stats)
    s = rec.stats[season]
    want = set(s.loc[pd.to_numeric(s["minutes"], errors="coerce").fillna(0) > 0, "player_id"].dropna().astype(int))
    lk = rec.tables["luck"]
    out = []
    names = sorted(set(lk["variant"])) if len(lk) else []
    if not names:
        return [("PROBLEM", f"Luck ({label}): no rows.")]
    for v in names:
        have = set(lk.loc[(lk["variant"] == v) & (lk["season"] == season), "player_id"].dropna().astype(int))
        if have != want:
            out.append(("PROBLEM", f"Luck ({label}, {v}, {season}): {len(want - have)} players with minutes have no "
                                   f"row, {len(have - want)} rows have no minutes."))
    if out:
        return out
    return [("OK", f"Luck ({label}, {season}): a row for each of the {len(want)} players with minutes, for "
                   f"{len(names)} variant(s).")]


def check_reasons(rec: Record) -> list[tuple[str, str]]:
    """Step 4.1: each miss has a reason that names a part. "Other" holds less than OTHER_LIMIT of the error size."""
    label = "live" if rec.kind == "live" else "back-test"
    err = rec.tables["errors"]
    if err.empty:
        return []
    out, worst = [], []
    for variant, e in err.groupby("variant", sort=True):
        size = e["error"].abs()
        total = size.sum()
        share = float(size[e["reason"] == "other"].sum() / total) if total else 0.0
        worst.append(share)
        if share >= OTHER_LIMIT:
            out.append(("PROBLEM", f"Why we missed ({label}, {variant}): \"Other\" holds {share:.0%} of the error "
                                   f"size (limit {OTHER_LIMIT:.0%}). A part of the points has no reason."))
    if out:
        return out
    return [("OK", f"Why we missed ({label}): \"Other\" holds {max(worst):.1%} of the error size (limit "
                   f"{OTHER_LIMIT:.0%}). Each other miss is named by injury, 0 minutes or the part with the largest gap.")]


def check_never_mix(live: Record, bt: Record, active: list[str]) -> list[tuple[str, str]]:
    """Each record's tables hold only its own rows. Live rows come only from saved files with results."""
    bad = []
    for rec in (live, bt):
        for name, t in rec.tables.items():
            if len(t) and set(t["record"].dropna()) != {rec.kind}:
                bad.append(f"{rec.kind} {name} holds {sorted(set(t['record'].dropna()))}")
    scored = set(live.notes.scored) if live.notes else set()
    if len(live.rows):
        pairs = set(zip(live.rows["variant"], live.rows["gameweek"].astype(int)))
        if not pairs <= scored:
            bad.append(f"live rows for {sorted(pairs - scored)} have no proven saved file")
    if len(bt.rows) and not set(bt.rows["variant"]) <= set(active):
        bad.append("back-test rows for a variant that is not active")
    if bad:
        return [("PROBLEM", f"Live and back-test rows mix: {'; '.join(bad)}.")]
    return [("OK", f"Live and back-test rows never mix: {len(live.rows):,} live rows, all from saved files; "
                   f"{len(bt.rows):,} back-test rows.")]


def check_live_files(live: Record, data_dir: Path = load.DATA_DIR) -> list[tuple[str, str]]:
    n = live.notes
    out = []
    if n is None or n.files == 0:
        gws = load.gameweeks(data_dir=data_dir)
        nxt = gws[gws["deadline_time"] > pd.Timestamp.now(tz="UTC")].sort_values("deadline_time")
        when = (f" The first file comes before the GW{int(nxt.iloc[0]['gameweek'])} deadline "
                f"({nxt.iloc[0]['deadline_time']:%a %d %b %Y %H:%M} UTC), its results after its last match."
                if len(nxt) else "")
        return [("INFO", f"Live record: no saved projections yet.{when} The back-test fills every table now.")]
    if n.not_proven:
        out.append(("PROBLEM", f"Live record: {len(n.not_proven)} saved files have no proof of a save before the "
                               f"deadline, so they are left out: {', '.join(f'{v}/gw{g:02d}' for v, g in n.not_proven)}."))
    if n.waiting:
        out.append(("INFO", f"Live record: {len(n.waiting)} saved files wait for their results: "
                            f"{', '.join(f'{v}/gw{g:02d}' for v, g in n.waiting)}."))
    if n.schedule_changed:
        out.append(("INFO", f"Live record: {n.schedule_changed} player-gameweeks are left out: a match moved after "
                            "the deadline (edge case D2). The record scores only matches that were projected."))
    if n.no_result:
        out.append(("INFO", f"Live record: {n.no_result} projected player-gameweeks have no result row (for example "
                            "a player who left the game). They are left out."))
    if n.not_projected:
        out.append(("INFO", f"Live record: {n.not_projected} player-gameweeks with minutes had no projection "
                            "(a new player, or a match added after the deadline)."))
    if n.scored and not out:
        out.append(("OK", f"Live record: {len(n.scored)} saved files with results, each saved before its deadline."))
    elif n.scored:
        out.append(("OK", f"Live record: {len(n.scored)} saved files with results are scored."))
    return out


def live_vs_backtest(live: Record, bt: Record) -> dict | None:
    """The same player-gameweeks in both records (main): the average error of each. None without shared rows."""
    if live.rows.empty or bt.rows.empty:
        return None
    keys = ["season", "gameweek", "player_id"]
    lv = live.tables["errors"]
    lv = lv[lv["variant"] == live.main]
    bv = bt.tables["errors"]
    bv = bv[bv["variant"] == bt.main]
    j = lv[keys + ["error"]].merge(bv[keys + ["error"]], on=keys, suffixes=("_live", "_bt"))
    if j.empty:
        return None
    gws = sorted(j["gameweek"].astype(int).unique())
    return {"rows": len(j), "gameweeks": gws, "live_mae": float(j["error_live"].abs().mean()),
            "bt_mae": float(j["error_bt"].abs().mean()), "live_bias": float(j["error_live"].mean()),
            "bt_bias": float(j["error_bt"].mean())}


def check_live_vs_backtest(cmp: dict | None) -> list[tuple[str, str]]:
    if cmp is None:
        return [("INFO", "Live against back-test: no gameweek in both records yet (from GW13).")]
    gap = cmp["live_mae"] - cmp["bt_mae"]
    text = (f"Live against back-test (GW{cmp['gameweeks'][0]} to GW{cmp['gameweeks'][-1]}, the same "
            f"{cmp['rows']:,} player-gameweeks): average error {cmp['live_mae']:.3f} live, {cmp['bt_mae']:.3f} in "
            f"the back-test")
    if cmp["rows"] < MIN_SHARED:
        return [("INFO", f"{text}. Too few rows to judge (needs {MIN_SHARED:,}).")]
    if gap > LIVE_GAP:
        return [("PROBLEM", f"{text}. The live error is {gap:.3f} higher: the live path and the back-test path "
                            "differ. Compare their inputs.")]
    return [("OK", f"{text}. The two paths agree (limit: live at most {LIVE_GAP} higher).")]


# ---------- the run ----------

def run_checks(data_dir: Path = load.DATA_DIR, variants_file: Path | None = None, bt_rows: pd.DataFrame | None = None
               ) -> dict:
    """All the checks. Returns the records and the rule lines ("results")."""
    from src.fpl.model.points import variants
    report: dict = {"results": []}
    res = report["results"]
    active = [v.name for v in variants.active(variants_file)]
    report["active"] = active
    res += check_example_rules()
    report["live"] = live = live_record(data_dir, variants_file)
    try:
        report["bt"] = bt = backtest_record(data_dir, variants_file, bt_rows)
    except Exception as err:  # noqa: BLE001 - step 3d's back-test uses the back-test code of steps 3a to 3c
        res.append(("PROBLEM", f"Back-test record: step 3d's back-test does not run: {type(err).__name__}: {err}"))
        report["bt"] = bt = Record("backtest", pd.DataFrame(columns=live.rows.columns), main=live.main)
        bt.tables = {name: t.iloc[0:0] for name, t in live.tables.items()}
    res += check_example_table(bt.tables["errors"], bt.main)
    res += check_fills(bt, active)
    res += check_comparison(bt)
    res += check_luck(bt)
    res += check_reasons(bt)
    res += check_live_files(live, data_dir)
    if len(live.rows):
        res += check_fills(live, _variant_names(live))
        res += check_comparison(live)
        res += check_reasons(live)
    res += check_luck(live)
    res += check_never_mix(live, bt, active)
    report["live_vs_bt"] = cmp = live_vs_backtest(live, bt)
    res += check_live_vs_backtest(cmp)
    return report


# ---------- the report ----------

def _pm(x: float) -> str:
    return "–" if x is None or pd.isna(x) else f"±{x:.2f}"


def pick_averages(pq: pd.DataFrame) -> pd.DataFrame:
    """Per variant and season: each ranking's average top 5, 10 and 20, over the gameweeks where every ranking
    has a row (so the three rank the same players in the same gameweeks)."""
    out = []
    for (variant, season), g in pq.groupby(["variant", "season"], sort=True):
        methods = set(g["ranked_by"])
        n = g.groupby("gameweek")["ranked_by"].nunique()
        common = n[n == len(methods)].index
        x = g[g["gameweek"].isin(common)]
        for method, m in x.groupby("ranked_by", sort=False):
            out.append({"variant": variant, "season": season, "ranked_by": method, "gameweeks": len(common),
                        **{f"top_{k}": float(m[f"top_{k}"].mean()) for k in metrics.TOPS}})
    return pd.DataFrame(out)


def _print_record(rec: Record, variant: str) -> None:
    t = rec.tables
    s = t["summary"]
    s = s[s["variant"] == variant]
    totals = s[s["gameweek"].isna()]
    past_seasons = [x for x in totals["season"] if x != metrics.ALL]
    scope = metrics.ALL if (totals["season"] == metrics.ALL).any() else (totals["season"].max() if len(totals) else None)
    overall = totals[totals["season"] == scope]
    if len(overall):
        o = overall.iloc[0]
        fpl = (f" FPL's error: {_pm(o['fpl_mae'])} (on its {int(o['fpl_rows']):,} rows; ours there {_pm(o['mae_on_fpl_rows'])})."
               if o["fpl_rows"] else " FPL's error: no saved number yet.")
        print(f"  Average error: {_pm(o['mae'])} points per player per gameweek.{fpl}")
        print(f"  Bias: {o['bias']:+.2f} (+ = too high). Top-10 hit rate: {o['top10_hit_rate']:.0%} of our top 10 were "
              f"in the real top 10.")
    print(f"\n  {'Season':<9} {'GWs':>4} {'Rows':>7} {'Avg error':>10} {'Typical':>8} {'Bias':>6} {'Top-10 hit':>11}"
          f" {'FPL rows':>9} {'Ours':>6} {'FPL':>6}")
    for r in totals.itertuples():
        f = (f" {r.fpl_rows:>9,} {r.mae_on_fpl_rows:>6.3f} {r.fpl_mae:>6.3f}" if r.fpl_rows else f" {0:>9} {'–':>6} {'–':>6}")
        print(f"  {r.season:<9} {r.gameweeks:>4} {r.rows:>7,} {r.mae:>10.3f} {r.rmse:>8.3f} {r.bias:>+6.2f}"
              f" {r.top10_hit_rate:>11.0%}{f}")
    if rec.kind == "live":
        per = s[s["gameweek"].notna()]
        for r in per.itertuples():
            print(f"  GW{r.gameweek}: average error {_pm(r.mae)}, FPL's {_pm(r.fpl_mae)}, bias {r.bias:+.2f}, "
                  f"top-10 hit {r.top10_hit_rate:.0%}")

    pa = pick_averages(t["pick_quality"][t["pick_quality"]["variant"] == variant])
    if len(pa):
        names = {"variant": "Our projection", "fpl": "FPL's number", "season_average": "Season average"}
        print("\n  Pick quality: the average real points of the top 5, 10 and 20 players by each ranking")
        print(f"  {'Season':<9} {'Ranked by':<16} {'GWs':>4} {'Top 5':>6} {'Top 10':>7} {'Top 20':>7}")
        for r in pa.itertuples():
            print(f"  {r.season:<9} {names.get(r.ranked_by, r.ranked_by):<16} {r.gameweeks:>4} {r.top_5:>6.2f}"
                  f" {r.top_10:>7.2f} {r.top_20:>7.2f}")

    cal = t["calibration"]
    cal = cal[(cal["variant"] == variant) & (cal["season"] == scope)]
    if len(cal):
        print("\n  Calibration: average projected and real points per projection group")
        print(f"  {'Group':<8} {'Rows':>7} {'Projected':>10} {'Real':>6} {'Gap':>6}")
        for groups, g in cal.groupby("groups", sort=False):
            print(f"  {groups}:")
            for r in g.itertuples():
                if r.rows:
                    print(f"  {r.group:<8} {r.rows:>7,} {r.projected:>10.2f} {r.actual:>6.2f} {r.difference:>+6.2f}")

    bp = t["bias_by_position"]
    bp = bp[(bp["variant"] == variant) & (bp["season"] == scope)]
    if len(bp):
        print("\n  Bias by position (+ = too high)")
        for r in bp.itertuples():
            print(f"  {r.position:<4} {r.rows:>7,} rows  average error {r.mae:.3f}  bias {r.bias:+.3f}")

    rs = metrics.reason_shares(t["errors"][t["errors"]["variant"] == variant])
    if len(rs):
        print("\n  Why we missed: share of the error size per reason (step 4.1: injury, 0 minutes, else the part with "
              "the largest gap)")
        piv = rs.pivot(index="reason", columns="season", values="error_share").reindex(list(REASONS))
        print(f"  {'Reason':<26} " + " ".join(f"{s:>8}" for s in piv.columns))
        for reason, r in piv.iterrows():
            print(f"  {REASONS[reason]:<26} " + " ".join(f"{v:>8.0%}" for v in r))

    bm = t["biggest_misses"]
    bm = bm[bm["variant"] == variant]
    if len(bm):
        last = bm.sort_values(["season", "gameweek"]).iloc[-1]
        top = bm[(bm["season"] == last["season"]) & (bm["gameweek"] == last["gameweek"])].head(5)
        print(f"\n  Biggest misses, GW{last['gameweek']} of {last['season']}")
        for r in top.itertuples():
            print(f"  {str(r.name):<24} {r.position:<4} projected {r.projected:4.1f}, scored {r.actual:4.0f}  "
                  f"{REASONS.get(r.reason, r.reason)}")

    lk = t["luck"]
    if len(lk):
        season = max(lk["season"])
        x = lk[(lk["variant"] == variant) & (lk["season"] == season)]
        print(f"\n  Luck, {season}: players with a luck score beyond +2 or -2, and how many luck alone gives")
        g_exp = luck.expected_beyond_two(x["xg"])
        a_exp = luck.expected_beyond_two(x["expected_assists"])
        p = x["points_luck"].dropna()
        print(f"  Goals - xG: {_players(int((x['goals_luck'].abs() > 2).sum()))} (luck alone: about {g_exp:.0f}).")
        print(f"  Assists - expected assists: {_players(int((x['assists_luck'].abs() > 2).sum()))} (luck alone: "
              f"about {a_exp:.0f}). FPL gives {luck.assists_per_xa(rec.stats[season]):.2f} assists per xA this season.")
        if len(p):
            print(f"  Points - projected: {int((p.abs() > 2).sum())} of {_players(len(p))} (luck alone: about "
                  f"{NORMAL_BEYOND_TWO * len(p):.0f}).")
        by_gap = x.dropna(subset=["goals_luck"]).sort_values(["goals_gap", "player_id"], ascending=[False, True])
        for label, rows in (("Most goals above xG", by_gap.head(3)), ("Most goals below xG", by_gap.tail(3).iloc[::-1])):
            text = "; ".join(f"{r.name} {r.goals:.0f} from {r.xg:.2f} xG (score {r.goals_luck:+.1f}, luck alone "
                             f"{r.goals_chance:.0%})" for r in rows.itertuples())
            print(f"  {label}: {text}.")

    if rec.kind == "backtest" and rec.stats:
        rt = luck.repeat_test(t["errors"], {k: v for k, v in rec.stats.items() if k in past_seasons}, variant)
        rt = rt[rt["players"] > 0]
        if len(rt):
            print("\n  Repeat test: the share of a first-half gap that repeats in the second half "
                  f"({rt['seasons'].iloc[0]})")
            names = {"goals": "Goals - xG", "assists": "Assists - expected assists", "points": "Points - projected"}
            for r in rt.itertuples():
                print(f"  {names[r.gap]:<28} {r.share:>5.0%}  ({r.players} players)")
            print("  0% = pure luck. 100% = it all repeats (skill, or something the model misses).")


def main() -> int:
    report = run_checks()
    print("Step 4 check: track record\n")
    active = report["active"]
    live, bt = report["live"], report["bt"]
    print(f"Active variants: {', '.join(active)}. Main: {bt.main}.")
    for v in _variant_names(bt):
        print(f"\nBack-test record, {v} (projections made afterwards, with only the data from before each deadline)")
        _print_record(bt, v)
    print("\nLive record (projections saved at real deadlines)")
    n = live.notes
    if n and n.files:
        print(f"  Saved files: {n.files}. With results: {len(n.scored)}. Waiting for results: {len(n.waiting)}.")
        for v in _variant_names(live):
            print(f"\n  Live record, {v}")
            _print_record(live, v)
    else:
        print("  No saved projections yet.")
    cmp = report["live_vs_bt"]
    if cmp:
        print(f"\nLive against back-test (main, GW{cmp['gameweeks'][0]} to GW{cmp['gameweeks'][-1]}, "
              f"{cmp['rows']:,} shared player-gameweeks)")
        print(f"  Average error: live {cmp['live_mae']:.3f}, back-test {cmp['bt_mae']:.3f}. "
              f"Bias: live {cmp['live_bias']:+.3f}, back-test {cmp['bt_bias']:+.3f}.")
    results = report["results"]
    print()
    return accepted.finish(results, "src.fpl.record.check")  # step 4.1: config/accepted.json


if __name__ == "__main__":
    sys.exit(main())
