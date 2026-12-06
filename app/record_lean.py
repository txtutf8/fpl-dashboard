"""Step 11.1c: Record lean. The numbers and the words of the screen; record_render.py draws them. No Streamlit here.

The design: docs/design.md, "Screen: Record (lean)", "Advanced: Back-test by season", lean decisions 7 and 10; the
pictures 07 to 12 in docs/design/lean-electric/. The step file: docs/steps/step-11.1c-record-lean.md.

1. The test: a ring in six parts, one per gameweek of the bar (config/bar.json). A part follows the bar's own result
   per gameweek (step 4.2): pass, fail, no data; "provisional" for the gameweek being played (step 4.5's numbers, the
   same rules), at 55%; "not yet" for the rest. A gameweek with results and no saved or rebuilt file fails (rule 5).
   The centre: our typical error in the newest scored gameweek.
   Step 4.6: one line under the ring per total rule of the bar (the captain total so far against FPL's, in the ring's
   own words: ahead, behind, level) and the bar's verdict word (open, passed, failed). After the bar's last gameweek
   the headline follows the verdict, so a captain total below FPL's fails the test.
2. What's behind it: one row per part of the answer. Each row has a title, a value line and a status word (lean
   decision 7). One row opens at a time; How far off opens first.
Every number comes from an old card's own function (app/record_view.py, step 4's tables, step 4.2's scoreboard,
step 4.5, step 6a.1, step 1.9, step 11a). Nothing here computes a new statistic: it picks and words them.
Live first: the ring, How far off and Floor to ceiling use the live record. The back-test shows only in the open rows
and on Back-test by season, each time with its label (risk R4).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import pandas as pd

from src.fpl.record import REASONS as _REASONS
from src.fpl.record.scoreboard import FAIL, NO_DATA, PASS, gameweek_result, rule_result
from src.fpl.record.so_far import STARTER_MINUTES

from . import record_view as RV

# ---------- the rows (order: the pictures' six, then the rows the pictures do not draw) ----------

# Step 11.1f moved the row "Price forecast" (step 1.9's score) to Advanced › Price tonight (lean decision 10).
SO_FAR, HOW_FAR, FLOOR, BIAS, WHY, MISSES, HOT, LUCK, MODEL, COMPARE = (
    "so-far", "how-far-off", "floor-to-ceiling", "too-high-or-low", "why-we-missed", "biggest-misses",
    "running-hot", "luck", "model-team", "model-comparison")
TITLES = {SO_FAR: "This gameweek so far", HOW_FAR: "How far off", FLOOR: "Floor to ceiling",
          BIAS: "Too high or too low", WHY: "Why we missed", MISSES: "Biggest misses",
          HOT: "Running hot, running cold", LUCK: "Luck: goals against xG", MODEL: "Model team",
          COMPARE: "Model comparison"}
FIRST_OPEN = HOW_FAR  # "How far off" is open at first (the step file)

# ---------- the status words (lean decision 7): word -> its tone. One word, one meaning ----------

GOOD, BAD, LOOK, MUTED = "good", "bad", "look", "muted"
WORDS = {"Better": GOOD, "Worse": BAD, "Same": MUTED, "On target": GOOD, "Off": LOOK, "Watch": LOOK, "Fine": GOOD,
         "As expected": MUTED, "Info": MUTED, "Ahead": GOOD, "Behind": BAD, "Level": MUTED}
INFO = "Info"  # a word that no rule sets

RANGE_TOLERANCE = 0.02  # Floor to ceiling: "On target" within 2 percentage points of the promise
BAND_ROWS = 50  # Too high or too low: a band with fewer rows is too few to read (dashed)
BAND_WATCH = 0.5  # ... and "Watch" when a band with 50+ rows is this many points or more off
BAND_SCALE = 2.0  # the dots' scale: ±2 points
REASON_WATCH = 0.40  # Why we missed: "Watch" when one reason holds 40% or more of the error
MISS_SCALE = 20  # Biggest misses: dot (expected) to diamond (scored) on 0-20, raised when a value is higher
SEASON_SCALE = 90  # Running hot: on 0-90, raised when a value is higher (the visual grammar)
HOT_ROWS = 3  # Running hot: 3 rows each way (picture 12)
HOT_CLUB_POOL = 5  # ... and a club with 2+ players among the 5 furthest ahead (or behind) names the value line
PROVISIONAL_SHARE = 0.55  # the ring: a provisional part at 55%

# Risk R4: the back-test's labels on this screen (a test checks each one).
R4_UNDER_ROW = "Too high or too low and the back-test lines: tuned on the back-test, so flattering."
R4_BACKTEST_TOP = ("Projections made afterwards for past gameweeks, with only the data from before each deadline. "
                   "Main's settings were tuned on them, so these numbers flatter the model.")
SAVED_LINE = "Each projection is saved at the deadline and cannot change later."
LOADING = "The back-test is loading (about 3 minutes). This screen updates by itself."


@dataclass
class Row:
    key: str
    title: str
    value: str  # the value line
    word: str  # the status word (WORDS)
    body: dict = field(default_factory=dict)  # what the open row draws (record_render.py)

    @property
    def tone(self) -> str:
        return WORDS[self.word]


def _f(x) -> float | None:
    return None if x is None or pd.isna(x) else float(x)


def _2(x) -> str:
    return "–" if x is None or pd.isna(x) else f"{float(x):.2f}"


def pct(x, d: int = 0) -> str:
    return "–" if x is None or pd.isna(x) else f"{100 * float(x):.{d}f}%"


# ---------- the status words' rules (lean decision 7; a test per row and per word) ----------

def word_how_far(ours, fpl) -> str:
    """How far off: "Better" when ours is lower than FPL's, "Worse" when higher, "Same" when equal at 2 decimals.
    No FPL number: "Info" (no rule can judge it)."""
    if ours is None or fpl is None or pd.isna(ours) or pd.isna(fpl):
        return INFO
    a, b = round(float(ours), 2), round(float(fpl), 2)
    return "Same" if a == b else ("Better" if a < b else "Worse")


def word_range(inside, expected) -> str:
    """Floor to ceiling: "On target" within 2 percentage points of the promise; else "Off"."""
    if inside is None or expected is None or pd.isna(inside) or pd.isna(expected):
        return INFO
    return "On target" if abs(float(inside) - float(expected)) <= RANGE_TOLERANCE + 1e-12 else "Off"


def word_bands(bands: pd.DataFrame) -> str:
    """Too high or too low: "Watch" when a band with 50+ rows is 0.5 points or more off; else "Fine"."""
    if bands is None or bands.empty or not (bands["rows"] > 0).any():
        return INFO
    big = bands[(bands["rows"] >= BAND_ROWS) & bands["difference"].notna()]
    return "Watch" if (big["difference"].abs() >= BAND_WATCH - 1e-12).any() else "Fine"


def word_reasons(reasons: pd.DataFrame) -> str:
    """Why we missed: "Watch" when one reason holds 40% or more of the error; else "As expected"."""
    if reasons is None or reasons.empty:
        return INFO
    return "Watch" if float(reasons["share"].max()) >= REASON_WATCH - 1e-12 else "As expected"


def word_model_team(diff) -> str:
    """The model team against FPL's numbers over the gameweeks both have: "Ahead", "Behind" or "Level"."""
    if diff is None or pd.isna(diff):
        return INFO
    return "Level" if diff == 0 else ("Ahead" if diff > 0 else "Behind")


# ---------- 1. the test (the ring) ----------

def _so_far_value(so, who: str, measure: str) -> float | None:
    """Step 4.5's numbers in the bar's terms: (measure, who) -> the provisional value."""
    key = {"season_average": "average"}.get(who, who)
    if measure in ("rmse", "mae"):
        return _f(so.errors.get(measure, {}).get(key))
    if measure == "top20":
        return _f(so.top20.get(key))
    if measure == "captain":
        return _f((so.captain.get(key) or {}).get("points"))
    return None


def provisional_result(bar: dict | None, so) -> str | None:
    """The bar's rules on step 4.5's provisional numbers: "pass", "fail" or "no data". None when there is nothing to
    judge (no bar, no saved file, no finished match)."""
    if not bar or so is None or not getattr(so, "has_file", False) or not getattr(so, "players", 0):
        return None
    results = [rule_result(rule, _so_far_value(so, "ours", rule["measure"]),
                           _so_far_value(so, rule["against"], rule["measure"])) for rule in bar["rules"]]
    return gameweek_result(results)


def scored_gameweeks(t: dict, variant: str) -> pd.DataFrame:
    """The live record's gameweeks with a typical error (step 4.2), newest first. Missing gameweeks (no file) are
    left out here: they have no number. They still fail in the ring (the bar's result)."""
    season = RV.scoreboard_season(t, "live")
    if season is None:
        return pd.DataFrame()
    g = RV.scoreboard_gameweeks(t, variant, season)
    return g[g["rmse"].notna()].reset_index(drop=True) if "rmse" in g else g.iloc[0:0]


def ring(t: dict, variant: str, bar: dict | None, problems: list | None = None, so=None) -> dict:
    """The test: the six parts, the centre, and the words (lean decision 7)."""
    newest = scored_gameweeks(t, variant)
    top = newest.iloc[0] if len(newest) else None
    out = {"label": "THE TEST", "parts": [], "centre": _f(top["rmse"]) if top is not None else None,
           "versus": None, "headline": "", "lines": [], "alt": "", "totals": []}
    if top is not None:
        ours, fpl = _f(top["rmse"]), _f(top["rmse_fpl"])
        word = {"Better": "ahead", "Worse": "behind", "Same": "level"}.get(word_how_far(ours, fpl))
        out["versus"] = {"gameweek": int(top["gameweek"]), "word": word, "ours": ours, "fpl": fpl}
    if problems:
        out["headline"] = "The bar cannot be used."
        out["lines"].append(f"config/bar.json: {'; '.join(str(p) for p in problems)}.")
        return out
    if not bar:
        out["headline"] = "No pass or fail bar yet."
        return out
    first, last, need = int(bar["first_gameweek"]), int(bar["last_gameweek"]), int(bar["gameweeks_needed"])
    weeks = last - first + 1
    out["label"] = f"THE TEST · GW{first}–{last}"
    results = RV.bar_gameweeks(t, variant, bar)
    so_gw = getattr(so, "gameweek", None)
    prov = provisional_result(bar, so) if so_gw is not None and so_gw not in results else None
    for g in range(first, last + 1):
        r = results.get(g)
        if r in (PASS, FAIL, NO_DATA):
            state = r
        elif g == so_gw and prov is not None:
            state = f"provisional {prov}"
        else:
            state = "not yet"
        out["parts"].append({"gameweek": g, "state": state})
    passed = sum(1 for p in out["parts"] if p["state"] == PASS)
    decided = sum(1 for p in out["parts"] if p["state"] in (PASS, FAIL, NO_DATA))
    verdict = (RV.bar_total(t, variant) or {}).get("result")  # step 4.6: the bar's verdict, the total rules in it
    out["totals"] = [total_line(x, weeks, verdict) for x in RV.bar_totals(t, variant)]
    if decided == weeks:  # after the bar's last gameweek (lean decision 7)
        ok = verdict == PASS if verdict in (PASS, FAIL) else passed >= need
        out["headline"] = (f"Passed in {passed} of {weeks} weeks." if ok
                           else f"Failed on the captain total: {passed} of {weeks} weeks passed." if passed >= need
                           else f"Failed: {passed} of {weeks} weeks passed.")
    else:
        out["headline"] = f"Needs {need} of {weeks} weeks. {passed} passed so far."
    if top is None:
        out["lines"].append(f"No live gameweek is scored yet. The test starts when GW{first}'s results are saved.")
    if prov is not None:
        out["lines"].append(f"GW{so_gw} is provisional until FPL locks it.")
    words = {PASS: "pass", FAIL: "fail", NO_DATA: "no data", "not yet": "to come"}
    out["alt"] = (f"The test, GW{first} to GW{last}: "
                  + ", ".join(f"GW{p['gameweek']} {words.get(p['state'], p['state'])}" for p in out["parts"]) + ".")
    return out


TOTAL_LABELS = {"captain": "Captain total"}  # step 4.6: a total rule's measure, in words
AGAINST = {"fpl": "FPL's", "season_average": "the season average's", "best": "the best"}
VERDICT_WORDS = {PASS: ("passed", GOOD), FAIL: ("failed", BAD), "open": ("open", MUTED)}


def total_line(x: dict, weeks: int, verdict: str | None) -> dict:
    """Step 4.6: one total rule under the ring: "Captain total: behind, 16 vs FPL's 20 after 1 of 6 weeks. The test:
    open." The comparison in the ring's own words (ahead, behind, level: more points is ahead); the verdict word is
    the bar's (open, passed, failed)."""
    ours, bench = _f(x.get("ours")), _f(x.get("benchmark"))
    word = None if ours is None or bench is None else ("level" if ours == bench else
                                                        "ahead" if ours > bench else "behind")
    v, tone = VERDICT_WORDS.get(verdict, (None, MUTED))
    return {"label": TOTAL_LABELS.get(x.get("measure"), str(x.get("rule"))), "word": word, "ours": ours,
            "against": AGAINST.get(x.get("against"), str(x.get("against"))), "benchmark": bench,
            "weeks": int(x.get("gameweeks_scored") or 0), "of": weeks, "verdict": v, "verdict_tone": tone}


# ---------- 2. the rows ----------

def _newest_gameweek_bands(t: dict, variant: str, season: str, gameweek: int) -> pd.Series | None:
    ob = t["outcome_bands"]
    ob = ob[(ob["variant"] == variant) & (ob["season"].astype(str) == str(season)) & (ob["gameweek"] == gameweek)
            & (ob["band"] == "all")]
    return ob.iloc[0] if len(ob) else None


def backtest_line(bt: dict | None, variant: str, loading: str = "") -> str:
    """How far off's back-test line (R4): "Back-test, 126 gameweeks: 1.91 · 2.06 · 2.18. Tuned on these, so
    flattering." Ours, the season average's and FPL's typical error, in the bars' order."""
    if bt is None:
        return loading or "Back-test: loading (about 3 minutes)."
    season = RV.scoreboard_season(bt, "backtest")
    s = RV.scoreboard_totals(bt, variant, season) if season else None
    if s is None:
        return "Back-test: no scored gameweek."
    e = s["rmse"]
    nums = " · ".join(_2(e[k]) for k in ("ours", "average", "fpl") if _f(e[k]) is not None)
    return f"Back-test, {s['gameweeks']} gameweeks: {nums}. Tuned on these, so flattering."


def how_far_off(t: dict, variant: str, bt: dict | None = None, bt_note: str = "") -> Row:
    """How far off: the newest scored live gameweek's typical error against FPL's (value line and word). Open: the three
    bars, the back-test line (R4), and the rows the picture does not draw: the average error, our top 20 and captain
    (R5), the season's key numbers, the error by real points and one line per scored live gameweek."""
    season = RV.scoreboard_season(t, "live")
    newest = scored_gameweeks(t, variant)
    body = {"backtest": backtest_line(bt, variant, bt_note)}
    if season is None or newest.empty:
        return Row(HOW_FAR, TITLES[HOW_FAR], "No live gameweek is scored yet.", INFO, body)
    top = newest.iloc[0]
    g = int(top["gameweek"])
    ours, fpl = _f(top["rmse"]), _f(top["rmse_fpl"])
    b = _newest_gameweek_bands(t, variant, season, g)
    avg = _f(b["rmse_season_average"]) if b is not None else None
    head = [f"GW{g}", f"{int(b['rows']):,} players" if b is not None else "", "shorter is better"]
    made = RV.source_text(top.get("source"), top.get("data_age_hours"))
    body.update(
        gameweek=g, head=" · ".join(x for x in [head[0], made, head[1], head[2]] if x),
        bars=[("Our model", ours, GOOD), ("Season average", avg, "slate"), ("FPL's own", fpl, "slate")],
        mae=(None if b is None else {"ours": _f(b["mae"]), "average": _f(b["mae_season_average"]),
                                     "fpl": _f(b["mae_fpl"])}),
        totals=RV.scoreboard_totals(t, variant, season), season=season,
        key=RV.key_numbers(t, variant, RV.newest_season(t) or season),
        bands=RV.outcome_bands(t, variant, season), gameweeks=RV.scoreboard_gameweeks(t, variant, season))
    value = f"GW{g}: ours {_2(ours)}, FPL {_2(fpl)}" if fpl is not None else f"GW{g}: ours {_2(ours)}"
    return Row(HOW_FAR, TITLES[HOW_FAR], value, word_how_far(ours, fpl), body)


def _range(t: dict | None, variant: str, kind: str, season: str | None = None) -> dict | None:
    if t is None:
        return None
    season = season or RV.scoreboard_season(t, kind)
    s = RV.scoreboard_totals(t, variant, season) if season else None
    return dict(s["range"], gameweeks=s["gameweeks"]) if s and s["range"] else None


def floor_to_ceiling_backtest_line(bt: dict | None, variant: str, loading: str = "") -> str:
    """Floor to ceiling's back-test line (R4): "Back-test, 55,897 player-gameweeks: 93.4%. Tuned on it, so
    flattering." """
    if bt is None:
        return loading or "Back-test: loading (about 3 minutes)."
    r = _range(bt, variant, "backtest")
    if r is None:
        return "Back-test: no saved range."
    return f"Back-test, {r['rows']:,} player-gameweeks: {pct(r['inside'], 1)}. Tuned on it, so flattering."


def floor_to_ceiling(t: dict, variant: str, bt: dict | None = None, bt_note: str = "") -> Row:
    """Floor to ceiling: the live record's share of real scores inside the range, every scored live gameweek, with its
    row count (lean decision 7). Open: 100 squares, the share large, then the back-test line (R4)."""
    r = _range(t, variant, "live")
    body = {"backtest": floor_to_ceiling_backtest_line(bt, variant, bt_note), "range": r}
    if r is None:
        return Row(FLOOR, TITLES[FLOOR], "No live gameweek with a range is scored yet.", INFO, body)
    value = f"{pct(r['inside'], 1)} of {r['rows']:,} inside; {pct(r['expected'])} promised"
    return Row(FLOOR, TITLES[FLOOR], value, word_range(r["inside"], r["expected"]), body)


SIZE_WORDS = {"0–2": "Small", "2–4": "Small", "4–6": "Middle", "6–8": "Big", "8+": "Big"}


def bands_line(bands: pd.DataFrame) -> str:
    """The value line of Too high or too low, from the band the word follows (the largest gap among bands with 50+
    rows): "Big forecasts run a little low"; with no band 0.5 points off: "Every forecast level within 0.5 points"."""
    big = bands[(bands["rows"] >= BAND_ROWS) & bands["difference"].notna()] if len(bands) else bands
    if big.empty:
        return "Too few rows to read"
    worst = big.loc[big["difference"].abs().idxmax()]
    d = float(worst["difference"])
    if abs(d) < BAND_WATCH - 1e-12:
        return f"Every forecast level within {BAND_WATCH:g} points"
    size = SIZE_WORDS.get(str(worst["group"]), str(worst["group"]))
    return f"{size} forecasts run {'a little ' if abs(d) < 1 else ''}{'high' if d > 0 else 'low'}"


def too_high_or_low(bt: dict | None, variant: str, t: dict | None = None, bt_note: str = "") -> Row:
    """Too high or too low: the back-test, labelled (lean decision 7: live bands are too thin until about GW20).
    Open: one row per forecast band, then the four positions; then the live record's own bands and positions, labelled,
    so no number of the old tab is lost."""
    live = None
    if t is not None and RV.has_rows(t):
        ls = RV.newest_season(t)
        live = {"season": ls, "bands": RV.calibration(t, variant, ls), "positions": RV.bias(t, variant, ls),
                "rows": int(RV.key_numbers(t, variant, ls)["rows"]) if RV.key_numbers(t, variant, ls) else 0}
    if bt is None:
        return Row(BIAS, TITLES[BIAS], "Back-test loading", INFO, {"loading": bt_note or LOADING, "live": live})
    season = RV.seasons(bt)[0] if RV.seasons(bt) else None
    if season is None:
        return Row(BIAS, TITLES[BIAS], "No scored gameweek", INFO, {"live": live})
    bands = RV.calibration(bt, variant, season)
    k = RV.key_numbers(bt, variant, season)
    label = (f"Back-test, {RV.season_label(season).lower()}, {k['rows']:,} player-gameweeks. Tuned on it, so "
             "flattering." if k else "Back-test. Tuned on it, so flattering.")
    body = {"bands": bands, "positions": RV.bias(bt, variant, season), "label": label, "live": live}
    return Row(BIAS, TITLES[BIAS], bands_line(bands), word_bands(bands), body)


def reason_label(code: str) -> str:
    return _REASONS.get(code, code)


# The value line's short words for step 4's reasons (picture 07: "Goals, minutes, clean sheets: 72%"); the open row
# keeps step 4's labels.
SHORT_REASONS = {"injury": "injuries", "minutes": "minutes", "goals": "goals", "assists": "assists",
                 "clean_sheet": "clean sheets", "deductions": "goals conceded", "defensive": "defending",
                 "bonus": "bonus", "saves": "saves", "other": "other"}


def top_reasons(reasons: pd.DataFrame, n: int = 3) -> tuple[list[str], float]:
    top = reasons.head(n)
    return list(top["label"]), float(top["share"].sum())


def why_we_missed(t: dict, variant: str, season: str | None = None) -> Row:
    """Why we missed (live record): one Slate bar per reason (step 4.1), the top three in the value line."""
    season = season or RV.newest_season(t)
    r = RV.reasons(t, variant, season) if season and RV.has_rows(t) else pd.DataFrame(columns=["label", "share"])
    if r.empty:
        return Row(WHY, TITLES[WHY], "No live gameweek is scored yet.", INFO, {"reasons": r})
    labels, share = top_reasons(r)
    words = [SHORT_REASONS.get(str(c), str(x).lower()) for c, x in zip(r["reason"].head(3), labels)]
    value = f"{', '.join(words)[:1].upper()}{', '.join(words)[1:]}: {pct(share)}"  # picture 07: one line
    return Row(WHY, TITLES[WHY], value, word_reasons(r), {"reasons": r, "top": labels, "top_share": share})


def miss_rows(m: pd.DataFrame) -> list[dict]:
    """Biggest misses as dot (expected) to diamond (scored): gap = scored - expected, the opposite sign of step 4's
    error (projected - actual). The same numbers."""
    out = []
    for r in m.itertuples(index=False):
        out.append({"name": str(r.name), "sub": f"GW{int(r.gameweek)} · {reason_label(str(r.reason)).lower()}",
                    "expected": float(r.projected), "scored": float(r.actual), "gap": float(r.actual - r.projected),
                    "error": float(r.error), "gameweek": int(r.gameweek)})
    return out


def misses_line(rows: list[dict]) -> str:
    if not rows:
        return "No live gameweek is scored yet."
    if all(r["gap"] > 0 for r in rows):
        return "Low forecasts that hauled" if all(r["scored"] >= 6 for r in rows) else "Players who beat the forecast"
    if all(r["gap"] < 0 for r in rows):
        return "Players who fell short of the forecast"
    return "Misses both ways"


def misses_note(rows: list[dict], gameweeks: int) -> str:
    lead = {"Low forecasts that hauled": "Low forecasts that turned into hauls."}.get(misses_line(rows), "")
    tail = "The range allows for that; an average can't."
    span = f"the last {gameweeks} scored gameweek{'s' if gameweeks != 1 else ''}"
    return " ".join(x for x in [lead, tail, f"The {len(rows)} largest misses of {span}. Each row: expected → scored."]
                    if x)


def biggest_misses(t: dict, variant: str, season: str | None = None) -> Row:
    """Biggest misses (live record, step 4's rule: the 5 largest of the last 3 scored gameweeks). "Info": no rule judges
    a miss (lean decision 7). Good and bad for scored against expected, with a sign (the step file)."""
    season = season or RV.newest_season(t)
    m = RV.misses(t, variant, season) if season else pd.DataFrame()
    rows = miss_rows(m) if len(m) else []
    gws = len({r["gameweek"] for r in rows})
    return Row(MISSES, TITLES[MISSES], misses_line(rows), INFO,
               {"rows": rows, "note": misses_note(rows, min(RV.MISS_GAMEWEEKS, max(gws, 1))) if rows else "",
                "scale": scale(rows, MISS_SCALE)})


def scale(rows: list[dict], base: int) -> tuple[float, float]:
    """One scale per list: 0 to base, raised to the next 5 (or 10) when a value is higher; below 0 when one is."""
    values = [v for r in rows for v in (r["expected"], r["scored"])]
    hi = max(values + [base])
    step = 5 if base <= 20 else 10
    lo = min(values + [0])
    return (math.floor(lo / step) * step if lo < 0 else 0.0, math.ceil(hi / step) * step)


def _club_line(group: pd.DataFrame, way: str) -> str:
    """"Brighton's defence hot": a club with 2 or more players in the group (the 5 furthest ahead of the model, or
    the 5 furthest behind it; only players on that side of zero). GK and DEF: defence; MID and FWD:
    attack; as many of each: the club's name alone. Several clubs: the one with the most players, then the largest
    gap."""
    if group.empty:
        return ""
    group = group[group["club_name"] != "?"]  # a player not in the player list names no club
    counts = group.groupby("club_name").agg(n=("player_id", "size"), best=("gap_abs", "max"))
    counts = counts[counts["n"] >= 2]
    if counts.empty:
        return ""
    club = counts.sort_values(["n", "best"], ascending=False).index[0]
    pos = group.loc[group["club_name"] == club, "position"]
    back, front = int(pos.isin(["GK", "DEF"]).sum()), int(pos.isin(["MID", "FWD"]).sum())
    part = "'s defence" if back > front else ("'s attack" if front > back else "")
    return f"{club}{part} {way}"


def running_hot(so: dict | None, players: pd.DataFrame | None, teams: pd.DataFrame | None, error: str = "") -> Row:
    """Running hot, running cold (step 11a): regular starters (600+ minutes) furthest ahead of and behind the model.
    "Info" (lean decision 7); the value line names a club with 2+ players among the 5 furthest each way.
    error: why step 11a's tables did not load (the row says so; the other rows work)."""
    if error:
        return Row(HOT, TITLES[HOT], "Did not load", INFO, {"error": error})
    if so is None:
        return Row(HOT, TITLES[HOT], "Loading (about 30 seconds)", INFO, {"loading": True})
    p = so["players"]
    s = so["summary"].iloc[0] if len(so["summary"]) else None
    p = p[p["minutes"] >= STARTER_MINUTES].copy() if len(p) else p
    if p.empty or players is None:
        return Row(HOT, TITLES[HOT], "No regular starter yet", INFO, {"ahead": [], "behind": []})
    names = players.drop_duplicates("player_id", keep="last").set_index("player_id")
    short = dict(zip(teams["team_id"].astype(int), teams["short_name"].astype(str))) if teams is not None else {}
    full = dict(zip(teams["team_id"].astype(int), teams["name"].astype(str))) if teams is not None else {}

    def info(pid, col, default=""):
        return names.loc[pid, col] if pid in names.index and pd.notna(names.loc[pid, col]) else default

    p["name"] = [str(info(i, "name", f"Player {i}")) for i in p["player_id"]]
    p["position"] = [str(info(i, "position")) for i in p["player_id"]]
    team = [info(i, "team_id", None) for i in p["player_id"]]
    p["club"] = [short.get(int(x), "?") if x is not None else "?" for x in team]
    p["club_name"] = [full.get(int(x), "?") if x is not None else "?" for x in team]
    p["gap_abs"] = p["vs_model"].abs()
    p = p.sort_values(["vs_model", "player_id"], ascending=[False, True])
    ahead, behind = p.head(HOT_ROWS), p.sort_values(["vs_model", "player_id"]).head(HOT_ROWS)
    # Only players on the right side of zero count: a player ahead of the model never makes his club "cold".
    parts = [_club_line(p[p["vs_model"] > 0].head(HOT_CLUB_POOL), "hot"),
             _club_line(p[p["vs_model"] < 0].sort_values(["vs_model", "player_id"]).head(HOT_CLUB_POOL), "cold")]
    value = ", ".join(x for x in parts if x) or "No club stands out"

    def rows(d):
        return [{"name": r.name, "sub": " · ".join(x for x in (r.position, r.club) if x and x != "?"),
                 "expected": float(r.expected),
                 "scored": float(r.scored), "gap": float(r.vs_model), "player_id": int(r.player_id)}
                for r in d.itertuples(index=False)]

    body = {"ahead": rows(ahead), "behind": rows(behind)}
    body["scale"] = scale(body["ahead"] + body["behind"], SEASON_SCALE)
    if s is not None:
        first, last, live_from = (int(s["first_gameweek"]), int(s["last_gameweek"]), int(s["live_from"]))
        avg = _f(s["starters_gap"])
        body["note"] = (f"GW{first}–{last}, 600+ minutes, scale {body['scale'][0]:g}–{body['scale'][1]:g}. "
                        + (f"Regular starters average about {avg:+.0f}, partly because the model allows for being "
                           "dropped, so read these gaps against that. " if avg is not None else ""))
        bt_part = (f"the back-test for GW{first}–{live_from - 1} (tuned on it, so flattering) and "
                   if live_from > first else "")
        body["source"] = (f"Expected so far: {bt_part}the forecasts saved before each deadline from GW{live_from}."
                          + (f" Left out on both sides: {_gws(so)}." if left_out(s) else ""))
    return Row(HOT, TITLES[HOT], value, INFO, body)


def left_out(s) -> list[int]:
    """Step 11a's summary.left_out: the gameweeks with results and no counted row on either side (edge case F40)."""
    x = s["left_out"]
    if isinstance(x, str) or not hasattr(x, "__len__"):  # not a list: no gameweek is named
        return []
    return [int(g) for g in x]


def _gws(so: dict) -> str:
    gws = left_out(so["summary"].iloc[0])
    return f"{', '.join(f'GW{g}' for g in gws)}, with no saved or rebuilt file"


def luck(t: dict, variant: str, season: str | None = None) -> Row:
    """Luck (step 4's luck table and its rules, Forecast decision 5): sorted by how rare, the 2+ xG rule, the note with
    the two counts. "Info"."""
    season = season or RV.newest_season(t) or ""
    lk = RV.luck(t, variant, season) if season else pd.DataFrame()
    rarity = RV.luck_rarity(t, variant, season) if season else None
    if lk is None or lk.empty:
        return Row(LUCK, TITLES[LUCK], "No players with minutes yet", INFO, {"rows": lk, "rarity": rarity})
    if rarity and rarity["gaps"]:
        e = rarity["expected"]
        about = f"{e:.0f}" if e >= 1 else f"{e:.1f}"
        value = f"{rarity['rare']} rare gaps; luck alone gives about {about}"
    else:
        value = "No gap with 2+ xG yet"
    return Row(LUCK, TITLES[LUCK], value, INFO, {"rows": lk, "rarity": rarity,
                                                  "season": RV.season_label(season if season != RV.ALL
                                                                            else RV.newest_season(t) or "")})


def model_team(score, live_line: str = "", live_note: str = "") -> Row:
    """The model team (Forecast decision 1): "Model team 49 · FPL's numbers 50 · No transfers 47"; "Ahead" or "Behind"
    against FPL's numbers over the gameweeks both have, "Level" when equal. Open: three running totals and step
    6a.1's table. score: src.fpl.record.model_team.Score.
    Step 6a.2: body["challengers"]: one tile per challenger's team (MV.challenger_tiles), shown under main's tiles; each
    gameweek's line adds its points. The closed row's value line is unchanged.
    Step 4.6 (risk R21): each team's tile shows its bank after its newest file next to its total ("49 · Bank £0.0m"),
    and each gameweek its banks, so a lead that comes from money left unspent shows. Before the first scored
    gameweek: one line with each team's bank after its newest file."""
    from src.fpl.optimizer import team as T
    from src.fpl.record import model_team as RM

    from . import model_team_view as MV
    body = {"live_line": live_line, "live_note": live_note, "note": MV.SCORE_NOTE}
    if score is not None:  # step 6a.2: one line per challenger's team, under main's teams
        body["challengers"] = MV.challenger_tiles(RM.challengers(score))
    if score is None or score.rows.empty:
        body["empty"] = MV.NO_SCORE if score is not None and score.files.get(T.MODEL) else MV.NO_FILE
        if score is not None:  # step 4.6: the banks show before the first scored gameweek too
            body["banks"] = MV.banks_line(getattr(score, "banks", {}) or {}, score.newest)
        return Row(MODEL, TITLES[MODEL], "No gameweek is scored yet", INFO, body)
    totals = RM.totals(score.rows)
    order = (T.MODEL, T.FPL, T.HOLD)
    value = " · ".join(f"{MV.TEAM_NAMES[t]} {totals['teams'][t]['points']}" for t in order if t in totals["teams"])
    vs = totals["vs"].get(T.FPL)
    body.update(tiles=MV.tiles(totals, getattr(score, "banks", {}) or {}),
                table=MV.table_rows(RM.by_gameweek(score.rows)), lines=running_totals(score.rows))
    return Row(MODEL, TITLES[MODEL], value, word_model_team(vs["diff"] if vs else None), body)


def running_totals(rows: pd.DataFrame) -> dict:
    """Each team's running total by gameweek, from 0 before its first scored gameweek: {team: [(gameweek, total)]}."""
    from src.fpl.optimizer import team as T
    out = {}
    for team in T.TEAMS:
        r = rows[rows["team"] == team].sort_values("gameweek")
        if r.empty:
            continue
        pts = [(int(r["gameweek"].iloc[0]) - 1, 0)]
        total = 0
        for g, p in zip(r["gameweek"], r["points"]):
            total += int(p)
            pts.append((int(g), total))
        out[team] = pts
    return out


def comparison(t: dict, variants: list[dict], season: str | None = None) -> Row | None:
    """Model comparison: only with more than one variant (step 4.2's table). "Info"."""
    season = season or RV.newest_season(t)
    c = RV.comparison(t, variants, season) if season else None
    if c is None or c.empty:
        return None
    others = c[c["role"] != "main"]
    parts = [f"{r.variant}: better than main in {int(r.better_gameweeks)} of {int(r.gameweeks)}"
             for r in others.itertuples() if pd.notna(r.gameweeks) and r.gameweeks]
    value = "; ".join(parts) or f"{len(others)} challenger{'s' if len(others) != 1 else ''}, no shared gameweek yet"
    return Row(COMPARE, TITLES[COMPARE], value, INFO, {"table": c})


def so_far(so=None, gameweek: int | None = None, message: str | None = None) -> Row:
    """This gameweek so far (step 4.5): only during a live gameweek, the first row. Provisional; "Info"."""
    gw = so.gameweek if so is not None else gameweek
    title = f"GW{gw} so far"
    if so is None:
        return Row(SO_FAR, title, message or "Not read", INFO, {"so": None, "gameweek": gw, "message": message})
    if not so.has_file:
        value = "No saved projection"
    elif not so.players:
        value = "No match has finished yet · provisional"
    else:
        e = so.errors["rmse"]
        value = (f"ours {_2(e['ours'])}, FPL {_2(e['fpl'])} · provisional" if _f(e["fpl"]) is not None
                 else f"ours {_2(e['ours'])} · provisional")
    return Row(SO_FAR, title, value, INFO, {"so": so, "gameweek": gw})


# ---------- Back-test by season (an Advanced screen) ----------

def backtest_rows(bt: dict, variant: str, season: str, variants: list[dict]) -> list[Row]:
    """The back-test of one season (or all seasons) in the lean row shape: key numbers, floor to ceiling, too high or
    too low, why we missed, luck, biggest misses; the model comparison with more than one variant. Each open row says
    "Back-test" (R4). Every number is the old Back-test view's."""
    label = RV.season_label(season)
    k = RV.key_numbers(bt, variant, season)
    s = RV.scoreboard_totals(bt, variant, season) if season in _scoreboard_seasons(bt) else None
    if s is not None:
        e = s["rmse"]
        value = f"Typical error {_2(e['ours'])}" + (f", FPL {_2(e['fpl'])}" if _f(e["fpl"]) is not None else "")
        word = word_how_far(e["ours"], e["fpl"])
    elif k is not None:
        value, word = f"Average error ±{k['mae']:.2f}", INFO
    else:
        value, word = "No scored gameweek", INFO
    rows = [Row(HOW_FAR, TITLES[HOW_FAR], value, word,
                {"key": k, "totals": s, "season": season, "label": f"Back-test, {label}. Tuned on it, so flattering.",
                 "bands": RV.outcome_bands(bt, variant, season) if s is not None else pd.DataFrame()})]
    r = s["range"] if s else None
    rows.append(Row(FLOOR, TITLES[FLOOR],
                    f"{pct(r['inside'], 1)} of {r['rows']:,} inside; {pct(r['expected'])} promised" if r
                    else "No saved range", word_range(r["inside"], r["expected"]) if r else INFO,
                    {"range": dict(r, gameweeks=s["gameweeks"]) if r else None,
                     "label": f"Back-test, {label}. Tuned on it, so flattering."}))
    bands = RV.calibration(bt, variant, season)
    rows.append(Row(BIAS, TITLES[BIAS], bands_line(bands) if len(bands) else "No scored gameweek", word_bands(bands),
                    {"bands": bands, "positions": RV.bias(bt, variant, season),
                     "label": f"Back-test, {label}" + (f", {k['rows']:,} player-gameweeks" if k else "")
                              + ". Tuned on it, so flattering.", "live": None}))
    why = why_we_missed(bt, variant, season)
    rows.append(why if why.word != INFO or len(why.body["reasons"]) else
                Row(WHY, TITLES[WHY], "No scored gameweek", INFO, why.body))
    rows.append(luck(bt, variant, season))
    m = biggest_misses(bt, variant, season)
    if not m.body["rows"]:
        m.value = "No scored gameweek"
    rows.append(m)
    c = comparison(bt, variants, season)
    if c is not None:
        rows.append(c)
    return rows


def _scoreboard_seasons(t: dict) -> set[str]:
    te = t["top_end"]
    return {str(x) for x in te.loc[te["gameweek"].isna(), "season"].dropna()}


def seasons(bt: dict) -> list[str]:
    """The season choice: all seasons first, then the newest season first (step 5's order)."""
    return RV.seasons(bt)


# ---------- the spot check (an Advanced screen; risk R7; lean decision 6: nothing stored) ----------

SPOT_LINE = ("Once a week, check 3 players against the FPL app. If our data goes wrong, this is where you see it first. "
             "Tap each line that matches.")
LINES = ("club", "price", "flag", "next", "points")  # five lines per player (picture 23)


def spot_lines(row: dict, last_gameweek: int | None, gameweek: int | None = None) -> list[tuple[str, str, str]]:
    """(line key, label, value) for one player's five lines; the values are step 5's spot check rows."""
    price = f"£{row['price']:.1f}m" if row.get("price") is not None else "–"
    pts = str(row["points"]) if row.get("points") is not None else "–"
    return [("club", "Club", row.get("club_name") or row["club"]), ("price", "Price", price),
            ("flag", "Flag", row["flag"]), ("next", f"Next match · GW{gameweek}" if gameweek else "Next match",
                                             row["next"]),
            ("points", f"GW{last_gameweek} points" if last_gameweek else "Last points", pts)]


def tick_id(player_id: int, line: str) -> str:
    return f"{int(player_id)}:{line}"


def all_ticks(rows: list[dict]) -> set[str]:
    return {tick_id(r["player_id"], k) for r in rows for k in LINES}


def toggle(ticks: set[str], tick: str, allowed: set[str]) -> set[str]:
    """A tap on a circle: it fills (the line matches the FPL app), or empties again. Unknown ticks are ignored."""
    if tick not in allowed:
        return set(ticks)
    return set(ticks) ^ {tick}


def initials(name: str) -> str:
    """Two letters for the player's circle: the first letters of his first and last words, or the first two letters
    of a one-word name ("Donnarumma" -> "DO")."""
    words = [w for w in str(name).replace("-", " ").split() if w[:1].isalpha()]
    if len(words) >= 2:
        return (words[0][0] + words[-1][0]).upper()
    return (words[0][:2] if words else "?").upper()


def check_line(matched: int, total: int, when: str, different: bool) -> str:
    """After "All match" or "Something's different" (lean decision 6), until the page reloads."""
    text = f"This check: {matched} of {total} matched, {when}."
    return text + (" Tell the chat which player and line." if different else "")


# ---------- a tap (the page's record component sends its data-tap value) ----------

OPEN_STATE = {"open": ("record_open", FIRST_OPEN), "bt": ("backtest_open", HOW_FAR)}  # one open row per screen
SPOT_TICKS, SPOT_RESULT, SPOT_ALLOWED = "spot_ticks", "spot_result", "spot_allowed"


def open_row(state, kind: str = "open") -> str | None:
    """The open row of a screen: its session value, else the first (How far off)."""
    key, first = OPEN_STATE[kind]
    return state[key] if key in state else first


def apply_tap(state, tap: str, when: str = "") -> None:
    """What a tap changes, in the session state only (nothing is stored anywhere else):
    "open:<row>" and "bt:<row>": that row opens and the open one closes; a tap on the open row closes it.
    "tick:<player>:<line>": the circle fills or empties. "act:all": every line matches; "act:diff": something is
    different. Both set the card's line "This check: N of 15 matched, <when>." Unknown taps change nothing."""
    kind, _, rest = str(tap or "").partition(":")
    if kind in OPEN_STATE:
        if rest not in TITLES:
            return
        key, _ = OPEN_STATE[kind]
        state[key] = None if open_row(state, kind) == rest else rest
        return
    allowed = set(state[SPOT_ALLOWED]) if SPOT_ALLOWED in state else set()
    ticks = (set(state[SPOT_TICKS]) if SPOT_TICKS in state else set()) & allowed
    if kind == "tick":
        state[SPOT_TICKS] = sorted(toggle(ticks, rest, allowed))
    elif kind == "act" and rest in ("all", "diff") and allowed:
        if rest == "all":
            ticks = set(allowed)
        state[SPOT_TICKS] = sorted(ticks)
        state[SPOT_RESULT] = {"text": check_line(len(ticks), len(allowed), when, rest == "diff"),
                              "different": rest == "diff"}


def reset_spot(state) -> None:
    """"Pick 3 other players": new players, no ticks, no result."""
    for key in (SPOT_TICKS, SPOT_RESULT):
        if key in state:
            del state[key]
