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
- Step 4.2 (the scoreboard): the four measures fill for each variant and scored gameweek; our top 20 is step 4's
  top 20; the expected-share table matches the simulation; the live ranges hold their expected share; the bar
  (config/bar.json) is valid, and its pass or fail per gameweek prints as INFO (a decision for the chat, not a fault).
  The back-test is marked in-sample (risk R4).
- Step 4.6: the bar's total rules (the captain total over GW13 to GW18, at least FPL's) print one INFO line each, and
  the bar's verdict line names their results. Pass or fail stays INFO (step 4.2's rule). One INFO line per model team
  with its bank after its newest file (risk R21). The step file put this line in the step 3d check; it is here, because
  the step 3d check is in src/fpl/model/ (the hourly jobs' path) and sphere 2 may not import sphere 3's score.
- Step 1.9 (FPL's price forecast): the totals print as INFO. After 4 weeks of nights, the chat decides from them
  whether we need our own price rule.
- Step 11a (expected so far): the count line prints as INFO. Scored so far must equal FPL's total_points (the next
  gameweek's deadline copy) for every player with no gameweek left out (a second source, risk R7).
- Step 11.1a (season points by part): in every row the eight parts plus "other" equal FPL's points; each player's
  season total equals FPL's total_points in the next gameweek's deadline copy (risk R7); an item of FPL's breakdown
  that the map does not know is a PROBLEM, with its name (edge case F47).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from src.fpl import accepted, load

from . import (Record, backtest_record, examples, live_record, luck, metrics, model_team, parts, prices, scoreboard,
               shares, so_far)
from .metrics import REASONS, TABLES

LIVE_GAP = 0.10  # live and back-test: a gap in average error above 0.10 points per player-gameweek is a PROBLEM
MIN_SHARED = 1000  # ... judged only with 1,000+ shared player-gameweeks (about 2 gameweeks)
NORMAL_BEYOND_TWO = 0.0455  # the share of a normal curve beyond 2 standard deviations (points luck scores)
OTHER_LIMIT = 0.10  # step 4.1: "other" must hold less than 10% of the error size
SHARE_GAP = 0.015  # step 4.2: the expected-share table within 1.5 points of the exact share (groups of 200+ rows)
SHARE_GAP_ALL = 0.005  # ... and within 0.5 points over all rows
SHARE_ROWS = 200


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
    if n is None or (n.files == 0 and n.rebuilt_files == 0 and not n.missing):
        gws = load.gameweeks(data_dir=data_dir)
        nxt = gws[gws["deadline_time"] > pd.Timestamp.now(tz="UTC")].sort_values("deadline_time")
        when = (f" The first file comes before the GW{int(nxt.iloc[0]['gameweek'])} deadline "
                f"({nxt.iloc[0]['deadline_time']:%a %d %b %Y %H:%M} UTC), its results after its last match."
                if len(nxt) else "")
        return [("INFO", f"Live record: no saved projections yet.{when} The back-test fills every table now.")]
    if n.not_proven:
        out.append(("PROBLEM", f"Live record: {len(n.not_proven)} saved files have no proof of a save before the "
                               f"deadline, so they are left out: {', '.join(f'{v}/gw{g:02d}' for v, g in n.not_proven)}."))
    # Step 3e: rebuilt files (rule 5) and gameweeks with no file.
    if n.rebuilt_used:
        how = ("each with the live commit's code and as_of = the deadline" if n.code_checked else
               "as_of = the deadline; their code version was not checked here (no full git history)")
        out.append(("INFO", f"Live record: {len(n.rebuilt_used)} rebuilt files stand in for a missing save "
                            f"({how}): {', '.join(f'{v}/gw{g:02d}' for v, g in n.rebuilt_used)}."))
    for v, g, reason in n.rebuilt_not_used:
        out.append(("INFO", f"Live record: the rebuilt file {v}/gw{g:02d} is not scored: {reason}."))
    if n.missing:
        out.append(("INFO", f"Live record: {len(n.missing)} gameweeks have results but no saved or scored rebuilt "
                            f"file, so the bar counts them as a fail: {', '.join(f'{v}/gw{g:02d}' for v, g in n.missing)}. "
                            "To fix while the rule allows it: run Actions › Rebuild projections (fill)."))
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
        out.append(("OK", f"Live record: {len(n.scored)} files with results are scored."))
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


# ---------- step 4.2: the scoreboard ----------

def check_scoreboard(rec: Record) -> list[tuple[str, str]]:
    """The four measures have rows for each variant and each scored gameweek (ranges: each gameweek with a range)."""
    label = "live" if rec.kind == "live" else "back-test, in-sample"
    if rec.rows.empty:
        return []
    t = rec.tables
    scored = rec.rows[["variant", "season", "gameweek"]].drop_duplicates()
    ranged = rec.rows.dropna(subset=["xpts_p10", "xpts_p90", "expected_share"])
    ranged = ranged[["variant", "season", "gameweek"]].drop_duplicates()
    gaps = []
    for name, want in (("ranges", ranged), ("outcome_bands", scored), ("top_end", scored), ("captain", scored)):
        have = t[name][["variant", "season", "gameweek"]].dropna().astype({"gameweek": "int64"}).drop_duplicates()
        missing = want.merge(have, how="left", indicator=True)
        missing = missing[missing["_merge"] == "left_only"]
        if len(missing):
            gaps.append(f"{name}: {len(missing)} gameweeks with no rows")
    if gaps:
        return [("PROBLEM", f"Scoreboard ({label}): {'; '.join(gaps)}.")]
    return [("OK", f"Scoreboard ({label}): the four measures fill for each of {len(scored)} variant-gameweeks; "
                   f"ranges for the {len(ranged)} with a range.")]


def check_top_end(rec: Record) -> list[tuple[str, str]]:
    """Measure 3's top 20 is step 4's pick_quality top 20 (the same pool and sort), in every gameweek."""
    label = "live" if rec.kind == "live" else "back-test"
    te, pq = rec.tables["top_end"], rec.tables["pick_quality"]
    if te.empty:
        return []
    keys = ["variant", "season", "gameweek"]
    a = te[te["gameweek"].notna()][keys + ["ours_top20"]]
    b = pq[pq["ranked_by"] == "variant"][keys + ["top_20"]]
    j = a.merge(b, on=keys, how="outer")
    bad = j[~((j["ours_top20"] - j["top_20"]).abs() < 1e-9) & ~(j["ours_top20"].isna() & j["top_20"].isna())]
    if len(bad):
        return [("PROBLEM", f"Top end ({label}): our top 20 differs from step 4's pick quality in {len(bad)} of "
                            f"{len(j)} gameweeks.")]
    return [("OK", f"Top end ({label}): our top 20 is step 4's top 20 in all {len(j)} variant-gameweeks.")]


def check_shares(bt: Record) -> list[tuple[str, str]]:
    """The expected-share table (shares.py) against the simulation's exact share in the back-test (main)."""
    rows = bt.rows[bt.rows["variant"] == bt.main].dropna(subset=["xpts_p10", "xpts_p90", "expected_share"]) \
        if len(bt.rows) else bt.rows
    if rows.empty:
        return [("INFO", "Expected-share table: the back-test has no ranges, so the table is not compared.")]
    c = shares.compare(rows.rename(columns={"expected_share": "inside_share"}))
    overall = c[c["position"] == shares.ALL_POSITIONS].iloc[0]
    groups = c[(c["position"] != shares.ALL_POSITIONS) & (c["rows"] >= SHARE_ROWS)]
    worst = groups.loc[groups["gap"].abs().idxmax()] if len(groups) else None
    text = (f"over all {int(overall['rows']):,} rows {overall['table']:.1%} against {overall['exact']:.1%}"
            + (f"; largest gap {worst['gap']:+.1%} ({worst['position']} {worst['confidence']}, "
               f"{int(worst['rows']):,} rows)" if worst is not None else ""))
    if abs(overall["gap"]) > SHARE_GAP_ALL or (worst is not None and abs(worst["gap"]) > SHARE_GAP):
        return [("PROBLEM", f"Expected-share table: it differs from the simulation's own share ({text}; limits "
                            f"{SHARE_GAP_ALL:.1%} and {SHARE_GAP:.1%}). Make it again: python -m src.fpl.record.shares")]
    return [("OK", f"Expected-share table: it matches the simulation's own share in the back-test ({text}).")]


def check_ranges_live(live: Record) -> list[tuple[str, str]]:
    """Measure 1 on live data: each position and label (season totals) against its expected share, with step 3d.1's
    rule (expected +- max(2 points, 3 standard errors); groups of 50+ rows). The back-test's groups are judged by the
    step 3d check, so they are not judged twice here."""
    if live.rows.empty:
        return []
    r = live.tables["ranges"]
    no_range = int(live.rows[["xpts_p10", "xpts_p90", "expected_share"]].isna().any(axis=1).sum())
    note = (f" {no_range:,} scored player-gameweeks have no range (a file saved before step 3d.1, or a double "
            "gameweek)." if no_range else "")
    if r.empty:
        return [("INFO", f"Ranges (live): no scored gameweek with ranges yet.{note}")]
    tot = r[r["gameweek"].isna()]
    out = []
    for x in tot[tot["ok"].eq(False).fillna(False)].itertuples():
        out.append(("PROBLEM", f"Ranges (live, {x.variant}, {x.season}), {x.position} {x.label}: {x.inside:.1%} of real "
                               f"points inside the range, expected {x.expected:.1%} (range {x.low:.1%} to "
                               f"{x.high:.1%}, {int(x.rows):,} rows)."))
    if out:
        return out
    a = tot[(tot["position"] == metrics.ALL) & (tot["label"] == metrics.ALL)]
    text = "; ".join(f"{x.variant}: {x.inside:.1%} inside, expected {x.expected:.1%} ({int(x.rows):,} rows)"
                     for x in a.itertuples())
    judged = int(tot["ok"].notna().sum())
    return [("OK" if judged else "INFO",
             f"Ranges (live): {text}. {judged} groups of 50+ rows judged, all inside their range.{note}")]


def _bar_rules(bs: pd.DataFrame, rec: Record, variant: str, gw: int) -> str:
    x = bs[(bs["variant"] == variant) & (bs["gameweek"] == gw) & ~bs["rule"].isin(["gameweek"])]
    return "; ".join(f"{r.rule}: {r.result}" if r.rule == scoreboard.MISSING_RULE
                     else f"{r.rule}: {r.result} ({r.ours:.2f} against {r.benchmark:.2f})" if r.result != scoreboard.NO_DATA
                     else f"{r.rule}: no data" for r in x.itertuples())


def source_text(source, age) -> str:
    """Step 3e: how a live gameweek's file was made, in words: "" (saved) or "rebuilt, data 15 h old"."""
    if source != "rebuilt":
        return ""
    return "rebuilt" if age is None or pd.isna(age) else f"rebuilt, data {age:.0f} h old"


TOTAL_WORDS = {"captain": "Captain total"}  # step 4.6: a total rule's measure in words
AGAINST_WORDS = {"fpl": "FPL's", "season_average": "the season average's", "best": "the best"}


def total_line(r, bar: dict, variant: str, missing: set[int]) -> str:
    """Step 4.6: "Captain total, GW13 to GW18 (live, main): ours 16, FPL's 20 after 1 of 6 gameweeks. ..." """
    first, last = bar["first_gameweek"], bar["last_gameweek"]
    weeks = last - first + 1
    what = TOTAL_WORDS.get(r.measure, r.measure)
    bench = "no data" if pd.isna(r.benchmark) else f"{r.benchmark:g}"
    gone = sorted(g for g in missing if first <= g <= last)
    note = (f" No saved or rebuilt file in {', '.join(f'GW{g}' for g in gone)}: our captain counts 0 there."
            if gone else "")
    return (f"{what}, GW{first} to GW{last} (live, {variant}): ours {r.ours:g}, "
            f"{AGAINST_WORDS.get(r.against, r.against)} {bench} after {int(r.gameweeks_scored)} of {weeks} gameweeks. "
            f"Rule \"{r.rule}\": {r.result.upper()}.{note}")


def check_bar(live: Record, bt: Record) -> list[tuple[str, str]]:
    """The bar (config/bar.json). A broken file is a PROBLEM. Pass or fail is INFO: it is a decision for the chat
    (docs/plan.md), not a fault of the system, and it must never be hidden in config/accepted.json."""
    if live.bar_problems:
        return [("PROBLEM", f"Bar (config/bar.json): the file cannot be used: {'; '.join(live.bar_problems)}.")]
    bar = live.bar
    if bar is None:
        return [("INFO", "Bar: no bar yet (config/bar.json). The scoreboard shows the measures without pass or fail.")]
    out = []
    window = f"GW{bar['first_gameweek']} to GW{bar['last_gameweek']} of {bar['season']}"
    bs = live.tables["bar_status"]
    main = bs[bs["variant"] == live.main]
    per = main[main["rule"] == "gameweek"]
    te = live.tables["top_end"]
    made = {int(g): source_text(s_, a) for g, s_, a in
            zip(te["gameweek"].dropna(), te.loc[te["gameweek"].notna(), "source"],
                te.loc[te["gameweek"].notna(), "data_age_hours"])} if len(te) else {}
    for r in per.itertuples():
        how = made.get(int(r.gameweek), "")
        out.append(("INFO", f"Bar, GW{int(r.gameweek)} of {r.season} (live, {live.main}"
                            f"{', ' + how if how else ''}): {r.result.upper()}. "
                            f"{_bar_rules(bs, live, live.main, int(r.gameweek))}."))
    total = main[main["rule"] == "bar"]
    totals = scoreboard.totals_of(main)
    missing = set(main.loc[main["rule"] == scoreboard.MISSING_RULE, "gameweek"].dropna().astype(int))
    for r in totals.itertuples():  # step 4.6: one line per total rule
        out.append(("INFO", total_line(r, bar, live.main, missing)))
    if len(total):
        t = total.iloc[0]
        rules = "".join(f"; {r.rule}: {r.result}" for r in totals.itertuples())
        out.append(("INFO", f"Bar, {window} (live, {live.main}): {t.result.upper()}. {int(t.gameweeks_passed)} of "
                            f"{int(t.gameweeks_needed)} needed passes, {int(t.gameweeks_scored)} gameweeks scored, "
                            f"{int(t.gameweeks_left)} left{rules}. On a fail: {bar.get('on_fail', 'see docs/plan.md')}"))
    else:
        out.append(("INFO", f"Bar, {window} (live): no scored gameweek of the bar yet."))
    bb = bt.tables["bar_status"]
    seasons = bb[(bb["variant"] == bt.main) & (bb["rule"] == "season")]
    if len(seasons):
        text = "; ".join(f"{r.season}: {int(r.gameweeks_passed)} of {int(r.gameweeks_scored)}" for r in seasons.itertuples())
        out.append(("INFO", f"Bar rules on the back-test (in-sample, {bt.main}): a gameweek passes every rule in "
                            f"{text} (gameweeks with FPL's number)."))
    return out


def check_banks(sc: model_team.Score) -> list[tuple[str, str]]:
    """Step 4.6 (risk R21): one INFO line per model team with its bank after its newest file, and its points so far.
    INFO: the money left is a fact to read next to the points, not a fault."""
    out = []
    totals = model_team.totals(sc.rows)["teams"] if len(sc.rows) else {}
    for team in model_team.TEAMS:
        if team not in sc.newest:
            continue
        gw, _ = sc.newest[team]
        bank = sc.banks.get(team)
        money = "no bank in the file" if bank is None else f"bank £{bank:.1f}m"
        t = totals.get(team)
        pts = f"{t['points']} points in {t['gameweeks']} scored gameweeks" if t else "no gameweek scored yet"
        out.append(("INFO", f"Model team ({team}, {model_team.NAMES[team]}): {money} after its newest file (GW{gw}); "
                            f"{pts}."))
    for c in model_team.challengers(sc):  # step 6a.2: one line per challenger's team, against main's model team
        money = "no bank in the file" if c["bank"] is None else f"bank £{c['bank']:.1f}m"
        pts = (f"{c['points']} points in {c['gameweeks']} scored gameweeks since GW{c['since']}"
               if c["gameweeks"] else "no gameweek scored yet")
        vs = (f"; main's model team {c['model']} in the same {c['shared']} gameweeks, gap "
              f"{'+' if c['diff'] >= 0 else '−'}{abs(c['diff'])}" if c["model"] is not None else "")
        end = f"; stopped after GW{c['stopped']}" if c["stopped"] is not None else ""
        out.append(("INFO", f"Model team ({c['team']}, challenger {c['variant']}, started GW{c['start']}): {money} after "
                            f"its newest file (GW{c['newest']}); {pts}{vs}{end}."))
    return out or [("INFO", "Model team banks (step 4.6): no model team file yet.")]


# ---------- the run ----------

def check_prices(sc: prices.Score) -> list[tuple[str, str]]:
    """Step 1.9: FPL's price forecast against the real changes. INFO only: a decision for the chat, not a fault."""
    out = [("INFO", f"FPL's price forecast (step 1.9): {prices.summary(sc)}")]
    n = sc.nights
    if len(n) and sc.total["nights"]:
        last = n[n["status"] == "scored"].iloc[-1]
        seen = (f"the new prices first showed in the {last['first_seen']:%H}:00 UTC file"
                if pd.notna(last["first_seen"]) else "no price changed in the files after midnight")
        out.append(("INFO", f"FPL's price forecast (step 1.9): the night of {last['night']}: {seen} (the score uses "
                            f"the first file 3 hours or more after midnight: {last['after_hour']:%H}:00 UTC)."))
    left = n[~n["status"].isin(["scored", prices.NOT_SCORED["waiting"]])] if len(n) else n
    if len(left):
        out.append(("INFO", f"FPL's price forecast (step 1.9): {len(left)} "
                            f"{'night is' if len(left) == 1 else 'nights are'} not scored: "
                            + "; ".join(f"{r.night}: {r.status}" for r in left.head(3).itertuples())
                            + (f" and {len(left) - 3} more" if len(left) > 3 else "") + "."))
    return out


def check_so_far(t: dict, data_dir: Path = load.DATA_DIR) -> list[tuple[str, str]]:
    """Step 11a: expected so far. INFO: the count line. A second source (risk R7): FPL's total_points in the next
    gameweek's deadline copy. PROBLEM when a player with no gameweek left out has another scored sum."""
    s, w, p = t["summary"].iloc[0], t["weeks"], t["players"]
    if pd.isna(s["first_gameweek"]):
        return [("INFO", "Expected so far (step 11a): no gameweek with results yet.")]
    first, last = int(s["first_gameweek"]), int(s["last_gameweek"])
    k = int(w.loc[w["source"] == so_far.BACKTEST, "gameweek"].nunique())
    left = list(s["left_out"])
    which = f" ({', '.join(f'GW{g}' for g in left)})" if left else ""
    gap = (f" Regular starters ({int(s['starters'])} players with {so_far.STARTER_MINUTES}+ minutes): "
           f"{s['starters_gap']:+.1f} points vs model on average." if int(s["starters"]) else "")
    out = [("INFO", f"Expected so far: {len(p):,} players, GW{first} to GW{last}, {k} gameweeks from the back-test, "
                    f"{len(left)} left out{which}.{gap}")]
    totals, where = so_far.fpl_totals(data_dir, last)
    if totals is None:
        return out + [("INFO", f"Expected so far: scored so far is not checked against FPL's total_points: {where}.")]
    diff = so_far.differences(p, totals)
    checked = int(((p["left_out"] == 0) & p["player_id"].isin(totals.index)).sum())
    if diff.empty:
        return out + [("OK", f"Expected so far: scored so far equals FPL's total_points for all {checked:,} players "
                             f"with no gameweek left out ({where}).")]
    shown = "; ".join(f"player {r.player_id}: {r.scored:g} against {r.total_points:g}" for r in diff.head(5).itertuples())
    more = f" and {len(diff) - 5} more" if len(diff) > 5 else ""
    return out + [("PROBLEM", f"Expected so far: scored so far differs from FPL's total_points ({where}) for "
                              f"{len(diff)} players with no gameweek left out: {shown}{more}.")]


def _rows(n: int) -> str:
    return f"{n:,} row" if n == 1 else f"{n:,} rows"


def _gameweek_span(gws: list[int]) -> str:
    """"GW1 to GW13", and the gameweeks with no row in between ("none for GW5")."""
    first, last = gws[0], gws[-1]
    gaps = [g for g in range(first, last + 1) if g not in set(gws)]
    span = f"GW{first}" if first == last else f"GW{first} to GW{last}"
    return span + (f" (none for {', '.join(f'GW{g}' for g in gaps)})" if gaps else "")


def check_parts(p: parts.Parts, data_dir: Path = load.DATA_DIR) -> list[tuple[str, str]]:
    """Step 11.1a: season points by part. One count line: OK when every row adds up to FPL's points and every player
    FPL lists has his season total (a second source, risk R7: the next gameweek's deadline copy); INFO when the
    season cannot be compared yet. One PROBLEM line for rows that differ, for players whose season differs, and for
    each item the map does not know (F47)."""
    t, name = p.table, "Season points by part"
    if t.empty:
        return [("INFO", f"{name}: no gameweek with results yet.")]
    gws = sorted(set(t["gameweek"].astype(int)))
    head = f"{name}: {_rows(len(t))}, {_gameweek_span(gws)}"
    good, problems = [], []
    bad = parts.not_adding_up(t)
    if bad.empty:
        good.append("the parts equal FPL's points in every row")
    else:
        shown = "; ".join(f"player {r.player_id} GW{r.gameweek}: {r.parts} against "
                          f"{'none' if pd.isna(r.total) else r.total}" for r in bad.head(5).itertuples())
        more = f" and {len(bad) - 5:,} more" if len(bad) > 5 else ""
        problems.append(f"{name}: the parts differ from FPL's points in {_rows(len(bad))}: {shown}{more}.")
    totals, where = so_far.fpl_totals(data_dir, gws[-1])
    if totals is None:
        good.append(f"the season is not checked against FPL's total_points: {where}")
    else:
        diff = parts.season_differences(parts.season(given=p), totals)
        if diff.empty:
            good.append(f"the season equals FPL's total for {len(totals):,} of {len(totals):,} players ({where})")
        else:
            shown = "; ".join(f"player {r.player_id}: {'none' if pd.isna(r.season) else f'{r.season:g}'} against "
                              f"{r.total_points:g}" for r in diff.head(5).itertuples())
            more = f" and {len(diff) - 5:,} more" if len(diff) > 5 else ""
            problems.append(f"{name}: the season differs from FPL's total ({where}) for {len(diff):,} of "
                            f"{_players(len(totals))}: {shown}{more}.")
    problems += [f"{name}: FPL's breakdown has an item the map does not know: \"{r.item}\" ({_rows(r.rows)}, "
                 f"{r.points:+,} points, kept in \"other\"). Add it to ITEMS in src/fpl/record/parts.py."
                 for r in p.unknown.itertuples()]
    status = "OK" if not problems and totals is not None else "INFO"
    return [(status, "; ".join([head, *good]) + ".")] + [("PROBLEM", x) for x in problems]


def run_checks(data_dir: Path = load.DATA_DIR, variants_file: Path | None = None, bt_rows: pd.DataFrame | None = None,
               bar_file: Path | None = None) -> dict:
    """All the checks. Returns the records and the rule lines ("results")."""
    from src.fpl.model.points import variants
    report: dict = {"results": []}
    res = report["results"]
    active = [v.name for v in variants.active(variants_file)]
    report["active"] = active
    res += check_example_rules()
    report["live"] = live = live_record(data_dir, variants_file, bar_file)
    try:
        report["bt"] = bt = backtest_record(data_dir, variants_file, bt_rows, bar_file)
    except Exception as err:  # noqa: BLE001 - step 3d's back-test uses the back-test code of steps 3a to 3c
        res.append(("PROBLEM", f"Back-test record: step 3d's back-test does not run: {type(err).__name__}: {err}"))
        report["bt"] = bt = Record("backtest", pd.DataFrame(columns=live.rows.columns), main=live.main)
        bt.tables = {name: t.iloc[0:0] for name, t in live.tables.items()}
    res += check_example_table(bt.tables["errors"], bt.main)
    res += check_fills(bt, active)
    res += check_comparison(bt)
    res += check_luck(bt)
    res += check_reasons(bt)
    res += check_scoreboard(bt)
    res += check_top_end(bt)
    res += check_shares(bt)
    res += check_live_files(live, data_dir)
    if len(live.rows):
        res += check_fills(live, _variant_names(live))
        res += check_comparison(live)
        res += check_reasons(live)
        res += check_scoreboard(live)
        res += check_top_end(live)
        res += check_ranges_live(live)
    res += check_luck(live)
    res += check_never_mix(live, bt, active)
    report["live_vs_bt"] = cmp = live_vs_backtest(live, bt)
    res += check_live_vs_backtest(cmp)
    res += check_bar(live, bt)
    try:  # step 11a: from the two records' rows (no second back-test)
        report["so_far"] = sf = so_far.tables(data_dir, variants_file, backtest_rows=bt.rows if len(bt.rows) else None,
                                              live=(live.rows, live.notes))
        res += check_so_far(sf, data_dir)
    except Exception as err:  # noqa: BLE001 - one line, the other checks still run
        res.append(("PROBLEM", f"Expected so far (step 11a): it does not run: {type(err).__name__}: {err}"))
    try:  # step 11.1a: from the results files (0.5 seconds)
        report["parts"] = pp = parts.read(data_dir=data_dir)
        res += check_parts(pp, data_dir)
    except Exception as err:  # noqa: BLE001 - one line, the other checks still run
        res.append(("PROBLEM", f"Season points by part (step 11.1a): it does not run: {type(err).__name__}: {err}"))
    try:  # step 4.6: each trader's bank (risk R21)
        report["model_team"] = mt = model_team.score(data_dir)
        res += check_banks(mt)
    except Exception as err:  # noqa: BLE001 - one line, the other checks still run
        res.append(("PROBLEM", f"Model team banks (step 4.6): the score does not run: {type(err).__name__}: {err}"))
    report["prices"] = sc = prices.score(data_dir)
    res += check_prices(sc)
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


def _print_scoreboard(rec: Record, variant: str) -> None:
    """Step 4.2: the four measures per season (and the bar per gameweek in the live record)."""
    t = rec.tables
    te, cp, ob, rg = (t[n][(t[n]["variant"] == variant) & t[n]["gameweek"].isna()]
                      for n in ("top_end", "captain", "outcome_bands", "ranges"))
    if te.empty:
        return
    tag = " (in-sample)" if rec.kind == "backtest" else ""
    print(f"\n  Scoreboard{tag} (step 4.2). Totals use the gameweeks with FPL's number, where a season has any.")
    print("  Top 20: average real points per player of the top 20 by each ranking, and the real best 20")
    print(f"  {'Season':<9} {'GWs':>4} {'Ours':>6} {'FPL':>6} {'Avg':>6} {'Best':>6} {'Ours/best':>10} {'FPL/best':>9}")
    for r in te.itertuples():
        print(f"  {r.season:<9} {r.gameweeks:>4} {r.ours_top20:>6.2f} {_n(r.fpl_top20):>6} {r.average_top20:>6.2f}"
              f" {r.best_top20:>6.2f} {r.ours_share_of_best:>10.0%} {_p(r.fpl_share_of_best):>9}")
    print("  Captain: real points x 2 of each ranking's number 1, per gameweek")
    print(f"  {'Season':<9} {'GWs':>4} {'Ours':>6} {'FPL':>6} {'Avg':>6} {'Best':>6}")
    for r in cp.itertuples():
        print(f"  {r.season:<9} {r.gameweeks:>4} {r.ours_points:>6.2f} {_n(r.fpl_points):>6} {r.average_points:>6.2f}"
              f" {r.best_points:>6.2f}")
    scope = metrics.ALL if (ob["season"] == metrics.ALL).any() else ob["season"].max()
    o = ob[ob["season"] == scope]
    print(f"  Typical error by outcome band ({scope}, {int(o['gameweeks'].iloc[0])} gameweeks; average error in brackets)")
    print(f"  {'Band':<20} {'Rows':>7} {'Ours':>14} {'FPL':>14} {'Season avg':>14}")
    for r in o.itertuples():
        print(f"  {scoreboard.BANDS[r.band]:<20} {r.rows:>7,} {_e(r.rmse, r.mae):>14} {_e(r.rmse_fpl, r.mae_fpl):>14}"
              f" {_e(r.rmse_season_average, r.mae_season_average):>14}")
    g = rg[rg["season"] == (metrics.ALL if (rg["season"] == metrics.ALL).any() else rg["season"].max())]
    if len(g):
        print(f"  Ranges ({g['season'].iloc[0]}): real points inside p10-p90 against the expected share; typical error "
              "against high's at the same projected points")
        for r in g[g["position"] == metrics.ALL].itertuples():
            print(f"  {'all ' + r.label:<12} {r.rows:>7,} rows  inside {r.inside:.1%}, expected {r.expected:.1%}  "
                  f"typical error {r.rmse:.2f} (high at the same points {r.rmse_high_same:.2f})")
    bs = t["bar_status"]
    per = bs[(bs["variant"] == variant) & (bs["rule"] == "gameweek")] if len(bs) else bs
    if rec.kind == "live" and len(per):
        made = t["top_end"][(t["top_end"]["variant"] == variant) & t["top_end"]["gameweek"].notna()]
        made = {int(g): source_text(s_, a) for g, s_, a in zip(made["gameweek"], made["source"], made["data_age_hours"])}
        missing = set(bs.loc[(bs["variant"] == variant) & (bs["rule"] == scoreboard.MISSING_RULE), "gameweek"].dropna())
        print("  Bar: " + ", ".join(
            f"GW{int(r.gameweek)} {r.result}"
            + (" (no saved or rebuilt file)" if r.gameweek in missing else
               f" ({made[int(r.gameweek)]})" if made.get(int(r.gameweek)) else "")
            for r in per.itertuples()))


def _print_prices(sc: prices.Score) -> None:
    """Step 1.9: FPL's price forecast, per likelihood value over the scored nights."""
    if not sc.total.get("nights"):
        return
    print(f"\nFPL's price forecast (step 1.9): {prices.summary(sc)}")
    print("  Per likelihood (FPL's own, for tonight): forecast changes that happened, real changes that FPL forecast")
    print(f"  {'Likelihood':>10} {'Players':>8} {'Forecast':>9} {'Happened':>9} {'Real':>6} {'Forecast':>9}")
    for r in sc.likelihood.itertuples():
        print(f"  {r.likelihood:>+10d} {r.players:>8,} {r.forecasts:>9,} {_p(r.happened_share):>9} "
              f"{r.real_changes:>6,} {_p(r.forecast_share):>9}")


def _n(x) -> str:
    return "–" if pd.isna(x) else f"{x:.2f}"


def _p(x) -> str:
    return "–" if pd.isna(x) else f"{x:.0%}"


def _e(rmse, mae) -> str:
    return "–" if pd.isna(rmse) else f"{rmse:.2f} ({mae:.2f})"


def main() -> int:
    report = run_checks()
    print("Step 4 check: track record\n")
    active = report["active"]
    live, bt = report["live"], report["bt"]
    print(f"Active variants: {', '.join(active)}. Main: {bt.main}.")
    for v in _variant_names(bt):
        print(f"\nBack-test record, {v} (projections made afterwards, with only the data from before each deadline)")
        print(f"  {scoreboard.IN_SAMPLE}")
        _print_record(bt, v)
        _print_scoreboard(bt, v)
    print("\nLive record (projections saved at real deadlines)")
    n = live.notes
    if n and (n.files or n.rebuilt_used):
        print(f"  Saved files: {n.files}. Rebuilt files used (step 3e): {len(n.rebuilt_used)}. "
              f"With results: {len(n.scored)}. Waiting for results: {len(n.waiting)}.")
        for v in _variant_names(live):
            print(f"\n  Live record, {v}")
            _print_record(live, v)
            _print_scoreboard(live, v)
    else:
        print("  No saved projections yet.")
    cmp = report["live_vs_bt"]
    if cmp:
        print(f"\nLive against back-test (main, GW{cmp['gameweeks'][0]} to GW{cmp['gameweeks'][-1]}, "
              f"{cmp['rows']:,} shared player-gameweeks)")
        print(f"  Average error: live {cmp['live_mae']:.3f}, back-test {cmp['bt_mae']:.3f}. "
              f"Bias: live {cmp['live_bias']:+.3f}, back-test {cmp['bt_bias']:+.3f}.")
    _print_prices(report["prices"])
    results = report["results"]
    print()
    return accepted.finish(results, "src.fpl.record.check")  # step 4.1: config/accepted.json


if __name__ == "__main__":
    sys.exit(main())
