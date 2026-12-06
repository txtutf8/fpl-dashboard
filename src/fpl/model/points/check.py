"""Step 3d check: the points engine.

Run: python -m src.fpl.model.points.check

Reads only the files in data/ (through steps 2, 2b, 3a, 3b and 3c) and config/variants.json. Needs no internet.
Takes about 2 minutes (most of it is the back-test of three past seasons).
Prints the scoring test, the hand examples, the back-test against FPL's own projection and a baseline, the
calibration, the parts, the current table, the value table and the saved projections.
Then one line per rule: OK, PROBLEM or INFO. Exits with code 1 if any rule is a PROBLEM.

The step's rules:
- Scoring: the engine's rules give FPL's real points for every single-match row of every saved season, and they
  are the same as the rules in the newest deadline copy (FPL's own settings).
- The five hand-calculated examples match the engine to 0.01 points.
- The parts add up to xpts in every row of the current table, and the table follows the contract.
- The variants file is valid: max 4 active, exactly 1 main.
- The saved projections were saved before their deadline.
- Step 6a.1: each team of the model team (data/model_team/) has a file for each passed deadline since its start,
  saved before the deadline. A missed deadline is an INFO line: the team keeps its squad and gains a free transfer.
- Back-test: our error is lower than the baseline's (his season average), and it is shown next to FPL's.
- Calibration: in each projection group (0-2, 2-4, ...), the real average is inside the group's range.
Step 3d.1 (ranges and confidence labels, back-test):
- The mean of the simulation's draws equals xpts (within chance).
- For each position and each label, the share of real points inside the range (xpts_p10 to xpts_p90) is the share
  that the simulation expects, within 2 points (plus chance). Points are whole numbers, so that share is above 80%.
- p_6plus is calibrated in groups (as in step 3b).
- The low label has a larger typical error than the high label at the same projected points.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import accepted, load, past

from src.fpl.optimizer import team as model_team

from . import backtest, confidence, engine, examples, ranges, save, scoring, variants

CS_TOLERANCE = 1e-6  # step 3a's clean-sheet chance must equal exp(-opponent's expected goals) (plain Poisson)
MEAN_SE = 4  # step 3d.1: the average gap between the mean of the draws and xpts, in chance errors
MEAN_WORST = 6  # step 3d.1: the largest gap in one row, in chance errors (+ 0.01 points)


# ---------- rules ----------

def check_scoring(st: pd.DataFrame) -> list[tuple[str, str]]:
    if st.empty:
        return [("PROBLEM", "Scoring rules: no saved season has player stats.")]
    differ = st[st["differ"] > 0]
    total = int(st["rows"].sum())
    if len(differ):
        text = ", ".join(f"{r.season}: {r.differ}" for r in differ.itertuples())
        return [("PROBLEM", f"Scoring rules: FPL's real points differ from the engine's rules in {text} rows. "
                            "FPL may have changed a rule: compare scoring.py with FPL's rules.")]
    return [("OK", f"Scoring rules: the engine's rules give FPL's real points in all {total:,} single-match rows "
                   f"({', '.join(st['season'])}).")]


def check_fpl_rules(found: tuple[int, list[str]] | None) -> list[tuple[str, str]]:
    if found is None:
        return [("INFO", "Scoring rules (FPL's settings): no deadline copy with FPL's settings yet. "
                         "The first copy comes before the GW13 deadline.")]
    gw, diffs = found
    if diffs:
        return [("PROBLEM", f"Scoring rules (FPL's settings, GW{gw} deadline copy): {'; '.join(diffs)}. "
                            "Update scoring.py.")]
    return [("OK", f"Scoring rules: the same as FPL's own settings in the GW{gw} deadline copy.")]


def check_examples(res: pd.DataFrame) -> list[tuple[str, str]]:
    bad = res[~res["ok"]]
    if len(bad):
        return [("PROBLEM", f"Hand examples: {', '.join(bad['example'])} differ from the hand calculation by more "
                            f"than {examples.TOLERANCE} points (largest {bad['max_difference'].max():.4f}).")]
    return [("OK", f"Hand examples: all {len(res)} match the hand calculation to {examples.TOLERANCE} points "
                   f"(largest difference {res['max_difference'].max():.4f}).")]


def check_variants(path: Path | None = None) -> list[tuple[str, str]]:
    try:
        data = variants.read(path)
    except (OSError, json.JSONDecodeError) as err:
        return [("PROBLEM", f"Variants: config/variants.json cannot be read ({err}).")]
    found = variants.problems(data)
    if found:
        return [("PROBLEM", f"Variants: {'; '.join(found)}.")]
    active = [v for v in data["variants"] if v["active"]]
    names = ", ".join(f"{v['name']} ({v['role']}, from GW{v['start_gameweek']})" for v in active)
    return [("OK", f"Variants: {len(active)} active of max {variants.MAX_ACTIVE}: {names}.")]


def check_current(table: pd.DataFrame, inputs: engine.Inputs, minute_rows: int) -> list[tuple[str, str]]:
    if table.empty:
        if inputs.made_for is None:
            return [("INFO", "Current table: no deadline left this season.")]
        return [("PROBLEM", "Current table: no rows. Is there a saved player list?")]
    bad = save.table_problems(table)
    if bad:
        return [("PROBLEM", f"Current table: {'; '.join(bad)}.")]
    doubles = int(table.duplicated(["player_id", "target_gameweek"]).sum())
    shares = table["confidence"].value_counts(normalize=True)
    labels = ", ".join(f"{shares.get(level, 0):.0%} {level}" for level in confidence.LEVELS)
    return [("OK", f"Current table: {len(table):,} rows, {table['player_id'].nunique()} players, GW{inputs.made_for} "
                   f"to GW{int(table['target_gameweek'].max())}. The parts add up to xpts in every row. "
                   f"{minute_rows:,} player-gameweeks from step 3b, {doubles} second matches of double gameweeks. "
                   f"Every row has a range and a label ({labels}).")]


def check_clean_sheets(mp: pd.DataFrame) -> list[tuple[str, str]]:
    """Step 3a.1's contract: plain Poisson, so the clean-sheet chance = exp(-opponent's expected goals).
    The engine uses that curve for 60-89 minutes and for goals conceded. If step 3a changes its curve, this fails."""
    if mp.empty:
        return [("INFO", "Clean sheets (step 3a): no future match.")]
    gap = np.r_[(np.exp(-mp["away_goals_pred"]) - mp["home_cs_prob"]).abs(),
                (np.exp(-mp["home_goals_pred"]) - mp["away_cs_prob"]).abs()]
    if np.nanmax(gap) > CS_TOLERANCE:
        return [("PROBLEM", f"Clean sheets (step 3a): the chance is not exp(-expected goals) (gap up to "
                            f"{np.nanmax(gap):.4f}). Step 3a changed its goals curve: the engine must use it too.")]
    return [("OK", "Clean sheets (step 3a): the chance equals the Poisson chance of 0 goals, as the engine assumes.")]


def saved_files(data_dir: Path = load.DATA_DIR) -> pd.DataFrame:
    """One row per saved projections file: variant, gameweek, path, saved_at (meta), header_time (gzip header),
    deadline (step 2), rows, problems."""
    folder = save.projections_dir(data_dir)
    out = []
    deadlines = load.gameweeks(data_dir=data_dir).set_index("gameweek")["deadline_time"] if folder.exists() else None
    for path in sorted(folder.glob("*/gw*.csv.gz")) if folder.exists() else []:
        variant, gw = path.parent.name, int(path.name[2:4])
        meta_path = path.with_name(f"gw{gw:02d}.meta.json")
        meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
        with open(path, "rb") as fh:
            head = fh.read(8)
        header = pd.Timestamp(int.from_bytes(head[4:8], "little"), unit="s", tz="UTC") if len(head) == 8 else pd.NaT
        table = pd.read_csv(path)
        table = table.astype({c: t for c, t in engine.COLUMNS["projections"].items() if c in table})
        problems = save.table_problems(table, old_ok=True)
        if len(table) and (table["made_for_gameweek"] != gw).any():
            problems.append(f"made_for_gameweek is not {gw}")
        if len(table) and (table["variant"] != variant).any():
            problems.append(f"variant is not {variant}")
        out.append({"variant": variant, "gameweek": gw, "path": str(path),
                    "saved_at": pd.Timestamp(meta["saved_at"]) if "saved_at" in meta else pd.NaT,
                    "header_time": header, "deadline": deadlines.get(gw, pd.NaT), "rows": len(table),
                    "ranges": save.has_ranges(table), "problems": problems})
    return pd.DataFrame(out, columns=["variant", "gameweek", "path", "saved_at", "header_time", "deadline", "rows",
                                      "ranges", "problems"])


def check_saved(files: pd.DataFrame, data_dir: Path = load.DATA_DIR) -> list[tuple[str, str]]:
    if files.empty:
        nxt = save.next_deadline(load.gameweeks(data_dir=data_dir), pd.Timestamp.now(tz="UTC"))
        when = f" before the GW{nxt[0]} deadline ({nxt[1]:%a %d %b %Y %H:%M} UTC)" if nxt else ""
        return [("INFO", f"Saved projections: none yet. The job saves the first{when}.")]
    out = []
    for r in files.itertuples():
        name = f"{r.variant}/gw{r.gameweek:02d}"
        late = [t for t in (r.saved_at, r.header_time) if pd.isna(t) or pd.isna(r.deadline) or t >= r.deadline]
        if late:
            out.append(("PROBLEM", f"Saved projections {name}: not proven to be saved before the deadline "
                                   f"(meta {r.saved_at}, file {r.header_time}, deadline {r.deadline})."))
        if r.problems:
            out.append(("PROBLEM", f"Saved projections {name}: {'; '.join(r.problems)}."))
    if not out:
        gws = sorted(set(files["gameweek"]))
        out.append(("OK", f"Saved projections: {len(files)} files ({', '.join(sorted(set(files['variant'])))}; "
                          f"GW{gws[0]} to GW{gws[-1]}), each saved before its deadline."))
    old = files[~files["ranges"].astype(bool)]
    if len(old):
        names = ", ".join(f"{r.variant}/gw{r.gameweek:02d}" for r in old.itertuples())
        out.append(("INFO", f"Saved projections without ranges (saved before step 3d.1): {names}. They stay as they "
                            "are; step 4.2 can test ranges only on later files."))
    return out


def check_model_team(data_dir: Path = load.DATA_DIR, now: pd.Timestamp | None = None,
                     variants_file: Path | None = None) -> list[tuple[str, str]]:
    """Step 6a.1: a file per team for each passed deadline since its start, each saved before its deadline.
    Step 6a.2: each active challenger's team too, from its variant's start_gameweek (a missed deadline is INFO); a
    challenger's team that stopped is checked up to its newest file."""
    now = pd.Timestamp.now(tz="UTC") if now is None else now
    gameweeks = load.gameweeks(data_dir=data_dir)
    rivals = {t: v.start_gameweek for t, v in model_team.active_challengers(variants_file).items()}
    found = model_team.coverage(data_dir, gameweeks, now, rivals)
    if not any(c["files"] or c["error"] for c in found.values()):
        nxt = save.next_deadline(gameweeks, now)
        when = f" before the GW{nxt[0]} deadline ({nxt[1]:%a %d %b %Y %H:%M} UTC)" if nxt else ""
        return [("INFO", f"Model team: no saved decision yet. The save job saves the first{when}.")]
    out, notes = [], []  # notes (step 6a.2): a challenger's team that stopped, or has no file yet
    for team, c in found.items():
        name = f"Model team ({team})"
        if c["error"]:
            out.append(("PROBLEM", f"{name}: a file cannot be read: {c['error']}."))
            continue
        if c["not_proven"]:
            out.append(("PROBLEM", f"{name}: not proven to be saved before the deadline: "
                                   f"{', '.join(f'GW{g}' for g in c['not_proven'])}. These files do not count."))
        if c["missed"]:
            out.append(("INFO", f"{name}: missed {', '.join(f'GW{g}' for g in c['missed'])}. The team kept its last "
                                "squad, 11 and captain, and gained a free transfer."))
        if c.get("stopped") is not None:
            notes.append(("INFO", f"{name}: {model_team.variant_of(team)} is not an active challenger. The team "
                                  f"stopped after GW{c['stopped']}; its files stay."))
        elif model_team.is_challenger(team) and not c["files"] and not c["missed"]:
            notes.append(("INFO", f"{name}: no file yet. Its first is saved before the GW{c['start']} deadline "
                                  "(its variant's start_gameweek)."))
    if not out:
        start = min(c["start"] for c in found.values() if c["start"] is not None)
        n = sum(len(c["files"]) for c in found.values())
        out.append(("OK", f"Model team: {n} files ({', '.join(t for t, c in found.items() if c['files'])}; from "
                          f"GW{start}), one per passed deadline since the start, each saved before its deadline."))
    return out + notes


def check_backtest(bt: pd.DataFrame) -> list[tuple[str, str]]:
    """Per season: our error against the baseline (must be lower) and against FPL's (shown)."""
    if bt.empty:
        return [("PROBLEM", "Back-test: no rows. The inputs at past deadlines could not be made.")]
    out = []
    past_rows = bt[bt["season"] != this_season_name(bt)]
    groups = [("past seasons", past_rows), (f"this season ({this_season_name(bt)})", bt[bt["season"] == this_season_name(bt)])]
    for label, rows in groups:
        if rows.empty:
            continue
        c = backtest.compare(rows, ("xpts", "baseline")).set_index("method")
        ours, base = c.loc["xpts"], c.loc["baseline"]
        text = (f"Back-test against the baseline ({label}, {int(ours['rows']):,} player-gameweeks): average error "
                f"{ours['mae']:.3f} against {base['mae']:.3f}, typical error {ours['rmse']:.3f} against {base['rmse']:.3f}")
        good = ours["mae"] < base["mae"] and ours["rmse"] < base["rmse"]
        out.append(("OK", f"{text}. The engine is better.") if good else ("PROBLEM", f"{text}. The engine must be better."))
        with_fpl = rows[rows["fpl"].notna()]
        if with_fpl.empty:
            first = "GW13 (the first gameweek with a saved FPL list before its deadline)" if "this" in label else "none"
            out.append(("INFO", f"Back-test against FPL ({label}): no saved FPL projection yet. First: {first}."))
            continue
        c = backtest.compare(with_fpl, ("xpts", "fpl")).set_index("method")
        ours, fpl = c.loc["xpts"], c.loc["fpl"]
        text = (f"Back-test against FPL's projection ({label}, {int(ours['rows']):,} player-gameweeks): average error "
                f"{ours['mae']:.3f} against FPL's {fpl['mae']:.3f}, typical error {ours['rmse']:.3f} against {fpl['rmse']:.3f}")
        if ours["mae"] < fpl["mae"] and ours["rmse"] < fpl["rmse"]:
            out.append(("OK", f"{text}. The engine is better."))
        else:
            out.append(("INFO", f"{text}. FPL's projection is better on at least one measure: review."))
    cal = backtest.calibration(bt)
    bad = cal[cal["inside"] == False]  # noqa: E712 (None = not judged)
    judged = cal[cal["inside"].notna()]
    if len(bad):
        text = "; ".join(f"{r.group}: projected {r.projected:.2f}, real {r.real:.2f} ({r.rows:,} rows)"
                         for r in bad.itertuples())
        out.append(("PROBLEM", f"Calibration (back-test): outside the range: {text}."))
    else:
        out.append(("OK", f"Calibration (back-test): all {len(judged)} groups with {backtest.MIN_GROUP}+ rows are "
                          f"inside their range (widened by {backtest.MARGIN_SE} standard errors)."))
    return out


def check_ranges(bt: pd.DataFrame) -> list[tuple[str, str]]:
    """Step 3d.1's rules on the back-test rows with ranges (backtest.add_ranges)."""
    out = []
    m = backtest.mean_test(bt)
    text = (f"Ranges: the mean of the draws against xpts ({m['rows']:,} back-test rows, {ranges.DRAWS:,} draws each): "
            f"{m['difference']:+.4f} points on average (chance error {m['se']:.4f}); largest gap in a row "
            f"{m['worst']:.1f} chance errors")
    good = abs(m["difference"]) <= max(MEAN_SE * m["se"], 0.002) and m["worst"] <= MEAN_WORST
    out.append(("OK", f"{text}. The simulation keeps xpts.") if good else
               ("PROBLEM", f"{text}. Limits: {MEAN_SE} chance errors on average, {MEAN_WORST} in a row. "
                           "The simulation does not keep xpts: a part is drawn wrong."))
    table = backtest.range_table(bt, ["position", "confidence"])
    judged = table[table["ok"].notna()]
    bad = table[table["ok"] == False]  # noqa: E712 (None = not judged)
    for r in bad.itertuples():  # one line per group, so that one group can be accepted alone (config/accepted.json)
        out.append(("PROBLEM", f"Ranges (back-test), {' '.join(r.group)}: real points inside the range in {r.real:.1%} "
                               f"of {r.rows:,} rows; expected {r.low:.1%} to {r.high:.1%}."))
    every = backtest.range_table(bt.assign(all="all"), ["all"]).iloc[0]
    text = (f"Ranges (back-test): real points inside xpts_p10 to xpts_p90 in {every['real']:.1%} of "
            f"{int(every['rows']):,} rows; the simulation expects {every['model']:.1%} (whole points, so above 80%). "
            f"{len(judged) - len(bad)} of {len(judged)} groups (position x label) are within "
            f"{backtest.RANGE_TOLERANCE:.0%} points of the expected share (plus chance)")
    out.append(("OK", f"{text}.") if bad.empty else ("INFO", f"{text}; the others have their own lines."))
    bands = backtest.range_table(bt.assign(band=backtest.xpts_band(bt)), ["band"])
    top = bands[bands["group"].map(lambda g: g[0]).isin(backtest.XPTS_BAND_NAMES[-2:]) & (bands["ok"] == False)]  # noqa: E712
    if len(top):
        text = "; ".join(f"projected {r.group[0]}: {r.real:.1%} inside, expected {r.low:.1%} to {r.high:.1%} "
                         f"({r.rows:,} rows)" for r in top.itertuples())
        out.append(("INFO", f"Ranges at the top end: {text}. Top players score more, and more often above the range, "
                            "than the model says: the planned top-end challenger variant."))
    cal = backtest.haul_calibration(bt)
    bad = cal[cal["ok"] == False]  # noqa: E712
    real, model = float(bt["haul"].mean()), float(bt["p_6plus"].mean())
    head = f"Hauls (back-test): p_6plus {model:.1%} on average, real 6+ points {real:.1%}"
    if len(bad):
        text = "; ".join(f"{r.group}: predicted {r.predicted:.1%}, real {r.real:.1%}" for r in bad.itertuples())
        out.append(("PROBLEM", f"{head}. Outside the range: {text}."))
    else:
        out.append(("OK", f"{head}. All {int((cal['rows'] > 0).sum())} groups are calibrated (as in step 3b)."))
    le = backtest.label_errors(bt).set_index("confidence")
    if confidence.LOW not in le.index or confidence.HIGH not in le.index:
        out.append(("PROBLEM", "Confidence labels (back-test): no low or no high rows."))
        return out
    low, high = le.loc[confidence.LOW], le.loc[confidence.HIGH]
    text = (f"Confidence labels (back-test): low {low['share']:.0%} of rows, typical error {low['rmse']:.2f}; high rows "
            f"at the same projected points {low['same_as_high']:.2f} ({low['ratio'] - 1:+.0%}). All high rows: "
            f"{high['rmse']:.2f}")
    if low["ratio"] > 1:
        out.append(("OK", f"{text}. Low means more error than high."))
    else:
        out.append(("PROBLEM", f"{text}. Low must mean more error than high: change the rules (confidence.py)."))
    return out


def check_bonus_table(data_dir: Path = load.DATA_DIR) -> list[tuple[str, str]]:
    """Step 3d.1: the bonus table of the ranges (bonus.json) is made from the saved past seasons."""
    try:
        table = ranges.load_bonus()
    except (OSError, KeyError, ValueError) as err:
        return [("PROBLEM", f"Bonus table (ranges): {ranges.BONUS_FILE.name} cannot be read ({err}). "
                            "Run python -m src.fpl.model.points.tune --bonus.")]
    saved = past.saved_seasons(data_dir)
    if list(table["seasons"]) == list(saved):
        return [("OK", f"Bonus table (ranges): made from the saved past seasons {', '.join(saved)} "
                       f"({table['rows']:,} player-matches).")]
    return [("INFO", f"Bonus table (ranges): made from {', '.join(table['seasons'])}, but the saved past seasons are now "
                     f"{', '.join(saved)}. To use them: python -m src.fpl.model.points.tune --bonus. It changes only "
                     "the ranges of later files, not xpts.")]


def check_look_ahead(la: dict) -> list[tuple[str, str]]:
    if not la:
        return []
    return [("INFO", f"FPL's number for past seasons: the source saved it after each gameweek. It relates to that "
                     f"gameweek's points far more than to the next gameweek's ({la['source_this']:.2f} against "
                     f"{la['source_next']:.2f}); a forecast made before the deadline relates to both about equally "
                     f"(ours: {la['ours_this']:.2f} and {la['ours_next']:.2f}). So it knows the result, and the "
                     f"check compares with FPL's number saved for the previous gameweek instead.")]


def this_season_name(bt: pd.DataFrame) -> str:
    return str(max(bt["season"])) if len(bt) else ""


# ---------- the run ----------

def run_checks(data_dir: Path = load.DATA_DIR, variants_file: Path | None = None, with_backtest: bool = True,
               as_of=None) -> dict:
    """All the checks. Returns the tables for the report and the rule lines ("results").
    as_of: the time of the current table (None = now, with everything saved)."""
    report: dict = {"results": []}
    res = report["results"]
    report["scoring"] = st = backtest.scoring_test(data_dir)
    res += check_scoring(st)
    res += check_fpl_rules(backtest.deadline_rules(data_dir))
    report["examples"] = ex = examples.results()
    res += check_examples(ex)
    res += check_variants(variants_file)
    res += check_bonus_table(data_dir)
    try:
        from src.fpl.model import minutes, teams
        inputs = engine.live_inputs(as_of, data_dir)
        main_variant = [v for v in variants.active(variants_file) if v.role == "main"][0]
        table = engine.project(inputs, main_variant.name, main_variant.settings)
        report["table"], report["inputs"] = table, inputs
        report["value"] = engine.value_table(table, inputs.players)
        mp = teams.match_predictions(as_of, data_dir)
        mins = minutes.minute_probs(as_of, data_dir)
        res += check_current(table, inputs, int((mins["gameweek"] >= (inputs.made_for or 0)).sum()))
        res += check_clean_sheets(mp)
        postponed = int(mp["gameweek"].isna().sum())
        if postponed:
            res.append(("INFO", f"Postponed matches: {postponed} future matches have no gameweek yet. They get no "
                                "projection until FPL gives them one."))
    except Exception as err:  # noqa: BLE001 - a broken input step is a PROBLEM line, not a crash
        res.append(("PROBLEM", f"Current table: the engine does not run: {type(err).__name__}: {err}"))
    report["saved"] = files = saved_files(data_dir)
    res += check_saved(files, data_dir)
    try:
        res += check_model_team(data_dir)
    except Exception as err:  # noqa: BLE001 - a broken file is a PROBLEM line, not a crash
        res.append(("PROBLEM", f"Model team: the check does not run: {type(err).__name__}: {err}"))
    report["bt"] = None
    if with_backtest:
        try:
            settings = [v for v in variants.active(variants_file) if v.role == "main"][0].settings
            bt = backtest.add_ranges(backtest.add_projection(backtest.backtest(data_dir), settings), settings)
            report["bt"] = bt
            res += check_backtest(bt)
            res += check_ranges(bt)
            report["look_ahead"] = la = backtest.look_ahead(bt)
            res += check_look_ahead(la)
        except Exception as err:  # noqa: BLE001 - see the exception note in backtest.py
            res.append(("PROBLEM", f"Back-test: it does not run: {type(err).__name__}: {err}. It uses the back-test "
                                   "code of steps 3a, 3b and 3c: did one of them change?"))
    return report


# ---------- the report ----------

def _print_scoring(st: pd.DataFrame) -> None:
    print("Scoring test: the engine's rules on the real match stats, against FPL's real points (single matches)")
    print(f"  {'Season':<12} {'Rows':>8} {'Same':>8} {'Differ':>7}")
    for r in st.itertuples():
        print(f"  {r.season:<12} {r.rows:>8,} {r.same:>8,} {r.differ:>7}")


def _print_examples(ex: pd.DataFrame) -> None:
    print("\nHand examples (main's settings; the step file shows the calculation)")
    print(f"  {'Example':<24} {'Engine':>8} {'By hand':>8} {'Largest gap':>12}")
    for r in ex.itertuples():
        print(f"  {r.example:<24} {r.engine:>8.4f} {r.hand:>8.4f} {r.max_difference:>12.4f}")


def _print_backtest(bt: pd.DataFrame) -> None:
    print("\nBack-test: each gameweek projected at its deadline; real FPL points in that gameweek (single matches)")
    print("  Average error = points per player per gameweek. Typical error = root mean square. Bias: + = too high.")
    print(f"  {'Season':<10} {'Rows':>7} {'Ours':>6} {'Baseline':>9} {'Ours':>7} {'Baseline':>9} {'Bias':>6}"
          f" {'Rows FPL':>9} {'Ours':>6} {'FPL':>6}")
    print(f"  {'':<10} {'':>7} {'average error':>16} {'typical error':>17} {'':>6} {'':>9} {'average error':>13}")
    for season, rows in list(bt.groupby("season")) + [("all", bt)]:
        c = backtest.compare(rows, ("xpts", "baseline")).set_index("method")
        f = rows[rows["fpl"].notna()]
        cf = backtest.compare(f, ("xpts", "fpl")).set_index("method") if len(f) else None
        fpl_part = (f" {len(f):>9,} {cf.loc['xpts', 'mae']:>6.3f} {cf.loc['fpl', 'mae']:>6.3f}" if cf is not None
                    else f" {0:>9} {'–':>6} {'–':>6}")
        print(f"  {season:<10} {int(c.loc['xpts', 'rows']):>7,} {c.loc['xpts', 'mae']:>6.3f} {c.loc['baseline', 'mae']:>9.3f}"
              f" {c.loc['xpts', 'rmse']:>7.3f} {c.loc['baseline', 'rmse']:>9.3f} {c.loc['xpts', 'bias']:>+6.2f}{fpl_part}")
    print("  Baseline: his average points per match this season so far. FPL: past seasons, FPL's number saved for the")
    print("  previous gameweek (see the INFO line); this season, ep_next saved before the deadline (from GW13).")
    f = bt[bt["fpl"].notna()]
    if len(f):
        c = backtest.compare(f, ("xpts", "fpl")).set_index("method")
        print(f"  On the rows with FPL's number: typical error ours {c.loc['xpts', 'rmse']:.3f}, FPL's "
              f"{c.loc['fpl', 'rmse']:.3f}; bias ours {c.loc['xpts', 'bias']:+.3f}, FPL's {c.loc['fpl', 'bias']:+.3f}.")
    print("\nCalibration (all back-test rows)")
    print(f"  {'Projected':<10} {'Rows':>8} {'Avg projected':>14} {'Avg real':>9} {'Inside':>7}")
    for r in backtest.calibration(bt).itertuples():
        inside = "–" if r.inside is None else ("yes" if r.inside else "NO")
        print(f"  {r.group:<10} {r.rows:>8,} {r.projected:>14.2f} {r.real:>9.2f} {inside:>7}")
    if len(f):
        print("  FPL's number on the same scale (past seasons, previous gameweek):")
        for r in backtest.calibration(f.assign(xpts=f["fpl"])).itertuples():
            print(f"  {r.group:<10} {r.rows:>8,} {r.projected:>14.2f} {r.real:>9.2f}")
    print("\nParts: projected and real points per player per gameweek")
    names = {"pts_appearance": "Appearance", "pts_goals": "Goals", "pts_assists": "Assists",
             "pts_clean_sheet": "Clean sheet", "pts_saves": "Saves", "pts_defensive": "Defensive",
             "pts_bonus": "Bonus", "pts_deductions": "Cards, conceded"}
    this = this_season_name(bt)
    past_p = backtest.parts_table(bt[bt["season"] != this]).set_index("part")
    now_p = backtest.parts_table(bt[bt["season"] == this]).set_index("part")
    print(f"  {'Part':<16} {'Past: projected':>15} {'Real':>7} {'This season: projected':>23} {'Real':>7}")
    for part, label in names.items():
        print(f"  {label:<16} {past_p.at[part, 'projected']:>15.3f} {past_p.at[part, 'real']:>7.3f}"
              f" {now_p.at[part, 'projected']:>23.3f} {now_p.at[part, 'real']:>7.3f}")
    print("\nBias by position (all back-test rows; + = too high)")
    for r in backtest.by_position(bt, ("xpts",)).itertuples():
        print(f"  {r.position:<4} {r.rows:>7,} rows  average error {r.xpts_mae:.3f}  bias {r.xpts_bias:+.3f}")


def _print_current(report: dict, data_dir: Path = load.DATA_DIR) -> None:
    table, inputs = report.get("table"), report.get("inputs")
    if table is None or table.empty:
        return
    plist = inputs.players.set_index("player_id")
    clubs = load.teams(data_dir=data_dir).set_index("team_id")["short_name"]
    nxt = table[table["target_gameweek"] == inputs.made_for]
    top = nxt.groupby("player_id", as_index=False).agg(xpts=("xpts", "sum"), p10=("xpts_p10", "first"),
                                                       p90=("xpts_p90", "first"), conf=("confidence", "first"),
                                                       why=("confidence_reason", "first")).nlargest(10, "xpts")
    print(f"\nCurrent table (main): top 10 for GW{inputs.made_for}")
    for r in top.itertuples():
        p = plist.loc[r.player_id]
        opp = nxt[nxt["player_id"] == r.player_id]
        opp_text = ", ".join(f"{clubs.get(o, '?')} {'H' if h else 'A'}" for o, h in zip(opp["opponent_team_id"], opp["home"]))
        why = f", {r.why}" if isinstance(r.why, str) and r.why else ""
        print(f"  {str(p['name']):<16} {p['position']:<4} {clubs.get(p['team_id'], '?'):<4} £{p['price']:.1f}m"
              f"  {r.xpts:5.2f}  range {r.p10:.0f}–{r.p90:.0f}, {r.conf}{why}  ({opp_text})")
    val = report.get("value")
    if val is None or val.empty:
        return
    print("\nValue (main): the replacement per position (the best cheap regular starter), and the likely captains")
    info = val.set_index("player_id").join(plist[["name", "position", "price"]])
    for pos in scoring.POSITIONS:
        rows = info[info["position"] == pos]
        if rows.empty:
            continue
        rx, rp = rows["replacement_xpts"].iloc[0], rows["replacement_price"].iloc[0]
        who = rows[(rows["xpts_to_gw38"].sub(rx).abs() < 1e-9) & (rows["price"].sub(rp).abs() < 1e-9)]
        name = str(who["name"].iloc[0]) if len(who) else "?"
        print(f"  {pos:<4} {name:<16} £{rp:.1f}m  {rx:6.1f} points to GW38")
    caps = info[info["captain_share"] > 0].sort_values("captain_share", ascending=False).head(3)
    for r in caps.itertuples():
        print(f"  Captain {r.name:<16} top projection in {r.captain_share:.0%} of the gameweeks; points per extra £m "
              f"{r.pts_per_extra_m:.1f}, with captain {r.pts_per_extra_m_with_captain:.1f}")


def _print_ranges(bt: pd.DataFrame) -> None:
    spread = float(np.sqrt((bt["xpts_sd"] ** 2).mean()))
    real = float(np.sqrt(((bt["real_points"].astype(float) - bt["xpts"]) ** 2).mean()))
    print(f"\nSpread (step 3d.1, back-test): the simulation's spread {spread:.3f} points, the real typical error {real:.3f}")
    print("\nRanges (step 3d.1, back-test): the share of real points inside xpts_p10 to xpts_p90")
    print("  Points are whole numbers, so the range holds more than 80%. Expected: the simulation's own share.")
    print(f"  {'Group':<16} {'Rows':>7} {'Expected':>9} {'Real':>7} {'Allowed':>15}")
    for by, label in ((["position", "confidence"], None), (["band"], "projected ")):
        rows = bt.assign(band=backtest.xpts_band(bt)) if label else bt
        for r in backtest.range_table(rows, by).itertuples():
            name = (label or "") + " ".join(str(g) for g in r.group)
            flag = "" if r.ok is None or r.ok else "  outside"
            print(f"  {name:<16} {r.rows:>7,} {r.model:>9.1%} {r.real:>7.1%} {r.low:>7.1%}–{r.high:<7.1%}{flag}")
    print("\nHauls: p_6plus (the chance of 6+ points) against real 6+ points, in groups (as in step 3b)")
    print(f"  {'Group':<9} {'Rows':>7} {'Predicted':>10} {'Real':>7}")
    for r in backtest.haul_calibration(bt).itertuples():
        if r.rows:
            print(f"  {r.group:<9} {r.rows:>7,} {r.predicted:>10.1%} {r.real:>7.1%}")
    print("  By position:", ", ".join(f"{pos} {g['p_6plus'].mean():.1%} predicted, {g['haul'].mean():.1%} real"
                                       for pos, g in bt.groupby("position")))
    print("\nConfidence labels: typical error, and high rows' typical error at the same projected points")
    print(f"  {'Label':<8} {'Rows':>7} {'Share':>6} {'Avg xpts':>9} {'Error':>6} {'High at same':>13} {'Ratio':>6}")
    for r in backtest.label_errors(bt).itertuples():
        print(f"  {r.confidence:<8} {r.rows:>7,} {r.share:>6.0%} {r.xpts:>9.2f} {r.rmse:>6.2f} {r.same_as_high:>13.2f}"
              f" {r.ratio:>6.2f}")
    print("  By reason:", "; ".join(f"{r.reason} {r.rows:,} rows, projected {r.xpts:.2f}, real {r.real:.2f}, "
                                     f"error {r.rmse:.2f}" for r in backtest.reason_table(bt).itertuples()))


def _print_saved(files: pd.DataFrame) -> None:
    if files.empty:
        return
    print("\nSaved projections")
    for r in files.itertuples():
        print(f"  {r.variant}/gw{r.gameweek:02d}: saved {r.saved_at:%d %b %H:%M} UTC, deadline {r.deadline:%d %b %H:%M} UTC,"
              f" {r.rows:,} rows")


def main() -> int:
    report = run_checks()
    print("Step 3d check: points engine\n")
    main_v = [v for v in variants.active() if v.role == "main"][0] if not variants.problems(variants.read()) else None
    if main_v is not None:
        s = main_v.settings
        print(f"Settings (main): goals by players per team goal {s.player_goals_per_goal}, FPL assists per team goal "
              f"{s.assists_per_goal}, bucket factors {'on' if s.bucket_factors != engine.NO_BUCKET_FACTORS else 'off'}.\n")
    _print_scoring(report["scoring"])
    _print_examples(report["examples"])
    if report.get("bt") is not None and len(report["bt"]):
        _print_backtest(report["bt"])
        _print_ranges(report["bt"])
    _print_current(report)
    _print_saved(report["saved"])
    results = report["results"]
    print()
    return accepted.finish(results, "src.fpl.model.points.check")  # step 4.1: config/accepted.json


if __name__ == "__main__":
    sys.exit(main())
