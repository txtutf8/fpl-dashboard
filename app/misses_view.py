"""Step 4.3: Advanced › What explains the misses (docs/steps/step-4.3-what-explains-the-misses.md, chunk 6).

Under Record. It reads step 4.3's three tables (src.fpl.record.drivers: the list, the clubs, the bar's lost
gameweeks), made in the background when the screen opens, then kept until the data change. Nothing is saved.
- The frame's line is R4's: "Past seasons: tuned on these, so flattering." (the page's ADVANCED_LINES).
- "Built in N s": the time the three tables took.
- The headline: how many ideas are worth a challenger.
- One row per idea and end, in the list's order: its name, the verdict word, points per season, the chance of pure
  luck and this season's sign. A tap opens the row (HTML details): the group's rule in one line, the mean miss per
  season (this season's back-test and live apart), the size, the gain and the top end.
- Two fold-outs: the clubs this season (chunk 4) and the bar's lost gameweeks (chunk 5).
- The small print: the fixed rules of the verdict.
The electric look: Record's classes (rc-) and existing names of app/style.py only. Pure HTML: no Streamlit here.
"""

from __future__ import annotations

from html import escape

import numpy as np
import pandas as pd

from src.fpl.record import drivers as D
from src.fpl.record import metrics, scoreboard

R4_LINE = D.R4_LINE
LOADING = "Building the list: about 3 minutes after a restart. The page updates by itself."
UPDATING = "Updating the list with new data…"
TONE = {D.WORTH: "look", D.NOT_SHOWN: "muted", D.TOO_FEW: "muted", D.NEEDS_DATA: "muted"}
WORDS = {D.WORTH: "Worth a challenger", D.NOT_SHOWN: "Not shown", D.TOO_FEW: "Too few", D.NEEDS_DATA: "Needs data"}
READ = ("Miss = real points − projected points, per match (+: he scored more). Each idea is tested on the part of the "
        "points it acts on. Luck: the chance that luck alone gives a mean this far from 0.")
RULES = ("Worth a challenger: luck under 1%, the same sign in 3 of the past seasons, and this season not the opposite "
         "(when it has 100+ matches). With hindsight, this season's own rows must have the same sign. "
         "Too few: under 200 matches. Needs data: no data yet. Not shown: every other idea. "
         "The rules were fixed before the first run.")
PAST_NOTE = "2022/23 has no rows: step 3d's back-test starts at 2023/24. So 3 past seasons count, not 4."
HINDSIGHT = "With hindsight: past seasons' set-piece orders come from the season's end."
CLUBS_TITLE = "Clubs this season"
CLUBS_LINE = ("Per match: the points miss of its players, and its xG gap (real xG for and against minus step 3a's "
              "expected xG). Miss 6 and xG 6: the same over its last 6 matches. A real fall shows in both; bad luck "
              "in points only.")
BAR_TITLE = "The bar's lost gameweeks"


# ---------- numbers to words ----------

def _finite(x) -> bool:
    return x is not None and not (isinstance(x, float) and np.isnan(x)) and pd.notna(x)


def signed(x, d: int = 2) -> str:
    """+0.17 or −0.17 (a real minus sign); "–" with no value."""
    if not _finite(x):
        return "–"
    v = float(x)
    text = f"{abs(v):.{d}f}"
    if float(text) == 0:
        return f"{0:.{d}f}"
    return ("+" if v > 0 else "−") + text


def percent(p) -> str:
    """The chance of pure luck: "under 0.01%", "0.18%", "8.8%", "60%"; "–" with no value."""
    if not _finite(p):
        return "–"
    v = float(p) * 100
    if v < 0.01:
        return "under 0.01%"
    return f"{v:.0f}%" if v >= 10 else f"{v:.2g}%"


def season_label(season: str) -> str:
    return str(season).replace("-", "/")


def per_season(points) -> str:
    return "no data" if not _finite(points) else f"{signed(points, 0)} points a season"


def this_season(row: dict) -> str:
    """This season's sign (both records), with its value and matches."""
    n = int(row.get("this_season_matches", 0) or 0)
    if n == 0:
        return "this season: no rows"
    return f"this season {signed(row.get('this_season_mean'))} ({n:,})"


def headline(t: pd.DataFrame) -> str:
    n = int((t["verdict"] == D.WORTH).sum()) if len(t) else 0
    total = len(t)
    if n == 0:
        return f"No idea of {total} is worth a challenger yet."
    return f"{n} of {total} ideas are worth a challenger."


def past_columns(t: pd.DataFrame) -> list[str]:
    return sorted(c for c in t.columns if c.startswith("mean_miss_") and c[10:11].isdigit())


# ---------- the rows ----------

def word(verdict: str) -> str:
    return (f"<span class='rc-word {TONE.get(verdict, 'muted')}'><span class='rc-dot' aria-hidden='true'></span>"
            f"{escape(WORDS.get(verdict, verdict))}</span>")


def body(row: dict, past: list[str]) -> str:
    """The open row: its rule in one line, then the per-season numbers, the size, the gain and the top end."""
    out = [f"<p class='rc-note rc-plain'>{escape(row['rule'])}</p>"]
    if row["verdict"] == D.NEEDS_DATA:
        return "".join(out)
    part = row["part"]
    out.append(f"<p class='rc-subhd'>Mean miss per match · {escape(part)}</p>")
    cells = [(season_label(c[10:].replace("_", "-")), row.get(c)) for c in past]
    cells += [("This season, back-test", row.get("this_season_backtest_mean")),
              ("This season, live", row.get("this_season_live_mean"))]
    out.append("<ul class='rc-list rc-cols'>" + "".join(
        f"<li>{escape(label)} <b>{signed(v)}</b></li>" for label, v in cells) + "</ul>")
    out.append(f"<p class='rc-note'>{int(row['matches']):,} matches ({row['matches_per_season']:.0f} a season, "
               f"{int(row.get('clusters', 0)):,} player-seasons). Mean {signed(row['mean_miss'], 3)} "
               f"± {row['se']:.3f} in its part, {signed(row.get('mean_miss_total'), 3)} in total. "
               f"Luck {percent(row['luck_chance'])}. Same sign in {int(row['past_seasons_same_sign'])} past seasons. "
               f"This season {int(row['this_season_matches']):,} matches.</p>"
               if _finite(row.get("se")) else
               f"<p class='rc-note'>{int(row['matches']):,} matches, "
               f"{int(row.get('clusters', 0)):,} player-season{'s' if int(row.get('clusters', 0)) != 1 else ''}: "
               "too few to measure the spread.</p>")
    out.append(f"<p class='rc-note'>Gain in typical error with its mean removed (an upper limit): "
               f"{signed(row['rmse_gain_all'], 4)} on all rows, {signed(row['rmse_gain_group'], 4)} in the group.</p>")
    if _finite(row.get("top20_share")):
        out.append(f"<p class='rc-note'>Top end: {float(row['top20_share']):.1%} of each gameweek's top 20 projected"
                   f"{'; mean miss there ' + signed(row['top20_mean_miss']) if _finite(row.get('top20_mean_miss')) else ''}."
                   "</p>")
    if bool(row.get("hindsight")):
        out.append(f"<p class='rc-note prov'>{escape(HINDSIGHT)}</p>")
    return "".join(out)


def idea_row(row: dict, past: list[str]) -> str:
    """One idea: a tap target (its name; the verdict word, points per season, luck, this season's sign) and its body."""
    title = f"{row['id']} · {row['idea']}"
    nums = (per_season(row.get("points_per_season")) + " · luck " + percent(row.get("luck_chance")) + " · "
            + this_season(row)) if row["verdict"] != D.NEEDS_DATA else "no data yet"
    return (f"<details class='rc-row mx-row'><summary class='rc-rowbtn mx-sum'><span class='rc-t'>"
            f"<span class='rc-title'>{escape(title)}</span><span class='mx-sub'>{word(row['verdict'])} "
            f"<span class='mx-nums'>{escape(nums)}</span></span></span>"
            f"<span class='rc-chev' aria-hidden='true'>⌄</span></summary>"
            f"<div class='rc-body'>{body(row, past)}</div></details>")


def rows_block(t: pd.DataFrame) -> str:
    past = past_columns(t)
    rows = "".join(idea_row(r, past) for r in t.to_dict("records"))
    return (f"<section class='rc-behind' aria-label='The list'><p class='rc-lbl'>THE LIST</p>"
            f"<p class='rc-hint'>Tap a row for its seasons and its rule.</p><div class='rc-rows'>{rows}</div></section>")


# ---------- the fold-outs ----------

def clubs_fold(c: pd.DataFrame) -> str:
    """Chunk 4: the clubs, the furthest below their projection first."""
    if c is None or c.empty:
        body_html = "<p class='rc-note'>No club has a match yet.</p>"
    else:
        c = c.sort_values(["miss_per_match", "club"], na_position="last")
        head = ("<div class='rc-grid mx-cgrid rc-ghead'><span>Club</span><span>Miss</span><span>xG gap</span>"
                "<span>Miss 6</span><span>xG 6</span></div>")
        lines = "".join(
            f"<div class='rc-grid mx-cgrid'><span>{escape(str(r['club']))} <span class='rc-subl'>{int(r['matches'])} "
            f"matches</span></span><span>{signed(r['miss_per_match'], 1)}</span><span>{signed(r['xg_gap_per_match'])}"
            f"</span><span>{signed(r['miss_last6'], 1)}</span><span>{signed(r['xg_gap_last6'])}</span></div>"
            for r in c.to_dict("records"))
        body_html = f"<p class='rc-note'>{escape(CLUBS_LINE)}</p>{head}{lines}"
    return (f"<details class='fold mx-fold'><summary>{escape(CLUBS_TITLE)}</summary><div class='fbody'>{body_html}</div>"
            "</details>")


def losses_fold(losses: pd.DataFrame) -> str:
    """Chunk 5: per lost gameweek and rule, the count of each reason (the largest first), then the players."""
    if losses is None or losses.empty:
        body_html = f"<p class='rc-note rc-plain'>{escape(D.NO_LOSS)}</p>"
    else:
        parts = []
        counts = D.reason_counts(losses)
        for (gw, rule), g in losses.groupby(["gameweek", "rule"], sort=True):
            if rule == scoreboard.MISSING_RULE:
                parts.append(f"<p class='rc-subhd'>GW{int(gw)} · {escape(rule)}</p>")
                continue
            parts.append(f"<p class='rc-subhd'>GW{int(gw)} · {escape(str(rule))} · {len(g)} players</p>")
            cg = counts[(counts["gameweek"] == gw) & (counts["rule"] == rule)]
            parts.append("<p class='rc-note rc-plain'>" + " · ".join(
                f"{escape(str(r['label']))} {int(r['count'])}" for r in cg.to_dict("records")) + "</p>")
            parts.append("<ul class='rc-list'>" + "".join(
                f"<li>{escape(str(r['name']))} <span class='rc-subl'>ours {signed(r['our_miss'], 1)}, FPL's "
                f"{signed(r['fpl_miss'], 1)} · {escape(metrics.REASONS.get(r['reason'], str(r['reason'])))}"
                "</span></li>" for r in g.to_dict("records")) + "</ul>")
        body_html = "".join(parts)
    return (f"<details class='fold mx-fold'><summary>{escape(BAR_TITLE)}</summary><div class='fbody'>{body_html}"
            "</div></details>")


# ---------- the screen ----------

def built_line(seconds: float | None) -> str:
    if seconds is None or not np.isfinite(seconds):
        return ""
    return f"Built in {max(1, round(seconds))} s. Made when the screen opens; kept until the data change."


def screen(data: dict, seconds: float | None, updating: bool = False) -> str:
    """The whole screen under its frame. data: the list ("table"), "clubs" and "losses" (drivers' three tables)."""
    t = data["table"]
    top = [f"<p class='rc-small'>{escape(built_line(seconds))}</p>" if built_line(seconds) else "",
           f"<p class='rc-wait rc-small'>{escape(UPDATING)}</p>" if updating else "",
           f"<p class='rc-head mx-head'>{escape(headline(t))}</p>",
           f"<p class='rc-note'>{escape(READ)}</p>"]
    tail = [f"<p class='rc-r4'>{escape(RULES)}</p>", f"<p class='rc-r4'>{escape(PAST_NOTE)}</p>"]
    return (f"<div class='rc mx'>{''.join(top)}{rows_block(t)}<div class='mx-folds'>{clubs_fold(data['clubs'])}"
            f"{losses_fold(data['losses'])}</div>{''.join(tail)}</div>")
