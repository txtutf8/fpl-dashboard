"""Step 5: HTML for each element of the page. Pure functions: numbers in, HTML text out.
Every text from the data (names, clubs) is escaped."""

from __future__ import annotations

import math
import re
from html import escape

import pandas as pd

from src.fpl.team import CHIP_NAMES, chip_name

from . import style as S
from . import times
from .freshness import age_text, stamp
from .projections_view import BUCKET_NOTE, PRICE_MARKS
from .record_view import REASONS, source_text

MINUS = "−"


def num(x, d: int = 1) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)) or pd.isna(x):
        return "–"
    return f"{x:.{d}f}".replace("-", MINUS)


def signed(x, d: int = 2) -> str:
    """+1.20 or −0.30; a value that rounds to 0 shows without a sign."""
    if x is None or pd.isna(x):
        return "–"
    if round(abs(x), d) == 0:
        return f"{0:.{d}f}"
    return ("+" if x > 0 else MINUS) + f"{abs(x):.{d}f}"


def pct(x, d: int = 0) -> str:
    if x is None or pd.isna(x):
        return "–"
    return f"{100 * x:.{d}f}%"


def card(body: str, title: str | None = None, note: str | None = None, kind: str = "plain") -> str:
    """A card. kind: its edge colour, one per card kind (style.CARDS: plain, move, hold, live, call)."""
    head = f"<h3>{escape(title)}</h3>" if title else ""
    foot = f"<p class='note'>{note}</p>" if note else ""
    return f"<div class='card k-{kind}'>{head}{body}{foot}</div>"


# ---------- header ----------

NAME = "FPL·ORBIT"  # step 5.2: the page's name (was "FPL Projections")
CHECK_WORDS = {False: "The data check finds nothing.", True: "The data check warns: see Check the data."}


def header(saved_at: pd.Timestamp | None = None, now: pd.Timestamp | None = None, stale: bool = False) -> str:
    """Step 11b: the name and, at its right, a dot and the age of the newest saved data ("Data 16 h old", risk R12).
    Green dot: the data check finds nothing. Amber dot (stale): it warns, and the banner under the header says what
    (the dot's colour never stands alone; screen readers hear the words). No age when the check did not run (now is
    None): the banner says so. The tagline and the decor of step 5.2 are gone (docs/design.md)."""
    if now is None:
        age = ""
    else:
        text = "No data saved yet" if saved_at is None else f"Data {age_text(now - saved_at)} old"
        warn = stale or saved_at is None
        age = (f"<span class='age'><span class='ddot{' warn' if warn else ''}' aria-hidden='true'></span>{text}"
               f"<span class='sr'> {CHECK_WORDS[warn]}</span></span>")
    name = NAME.replace("·", "<span class='dot'>·</span>")
    return f"<div class='hdr'><p class='title' aria-label='{NAME}'>{name}</p>{age}</div>"


def warning_banner(warnings: list[str], fix: str | None = None) -> str:
    """The amber banner under the header (risk R12). Empty text when nothing is wrong."""
    if not warnings:
        return ""
    items = "".join(f"<li>{escape(w)}</li>" for w in warnings)
    foot = f"<p class='note'>{escape(fix)}</p>" if fix else ""
    return f"<div class='warn' role='alert'><p class='warn-title'>Check the data</p><ul>{items}</ul>{foot}</div>"


# ---------- the Projections tab ----------

def legend() -> str:
    sw = "".join(f"<span class='sw' style='background:{c}'></span>" for c in S.HEAT)
    return (f"<div class='legend'><span>Low</span>{sw}<span>High</span>"
            "<span style='margin-left:8px'>· Tap a player to see how the number is built</span></div>")


def gw_cell(pts, fixtures: str, off: bool = False) -> str:
    """One gameweek cell. off: a player FPL hides (step 5.1), grey instead of the heat colours."""
    if pts is None or pd.isna(pts):
        return "<td class='gw blank'><span class='pts'>–</span><span class='opp'>no match</span></td>"
    if off:
        return (f"<td class='gw blank'><span class='pts'>{num(pts)}</span>"
                f"<span class='opp'>{escape(fixtures)}</span></td>")
    bg, fg = S.cell_colours(float(pts))
    return (f"<td class='gw' style='background:{bg};color:{fg}'><span class='pts'>{num(pts)}</span>"
            f"<span class='opp'>{escape(fixtures)}</span></td>")


def price_mark(mark) -> str:
    """Step 1.9: the mark under the price: "▲ tonight" (a rise), "▼ tonight" (a fall), "locked" (grey). Both arrows in
    amber ("look here", step 11b); the arrow and the word say which way. Empty for no mark."""
    if mark not in PRICE_MARKS:
        return ""
    cls = {"rise": "sub good", "fall": "sub bad"}.get(mark, "sub")
    return f"<span class='{cls}'>{escape(PRICE_MARKS[mark])}</span>"


def projections_table(rows: pd.DataFrame, gameweeks: list[int], selected: int | None = None) -> str:
    """The projected points table. Each row carries data-pid, so a tap can select the player.
    Step 5.1: an "Owned" column; a player FPL hides shows greyed, with "Hidden by FPL" and FPL's news.
    Step 1.9: a mark under the price from FPL's price forecast ("▲ tonight", "▼ tonight" or "locked")."""
    head = ("<tr><th class='sticky'>Player</th><th class='num'>Price</th><th class='num'>Owned</th>"
            + "".join(f"<th style='text-align:center'>GW{g}</th>" for g in gameweeks)
            + "<th class='num'>To GW38</th><th class='num'>Pts per extra £m</th></tr>")
    body = []
    for r in rows.itertuples(index=False):
        r = r._asdict()
        off = bool(r.get("hidden", False))
        cls = "pick selected" if selected is not None and r["player_id"] == selected else "pick"
        cls += " off" if off else ""
        cells = "".join(gw_cell(r.get(f"gw_{g}_pts"), r.get(f"gw_{g}_fix", ""), off) for g in gameweeks)
        kind = {"floor": "floor", "value": "", "none": "muted"}[r["value_kind"]]
        cap = f"<span class='sub'>{escape(r['captain_text'])}</span>" if r["captain_text"] else ""
        news = r.get("news") or ""
        gone = (f"<span class='sub news'>Hidden by FPL{': ' + escape(str(news)) if news else ''}</span>"
                if off else "")
        body.append(
            f"<tr class='{cls}' data-pid='{int(r['player_id'])}'>"
            f"<td class='sticky'><span class='name'>{escape(str(r['name']))}</span>"
            f"<span class='sub'>{escape(str(r['position']))} · {escape(str(r['club']))}</span>{gone}</td>"
            f"<td class='num plain'>£{r['price']:.1f}m{price_mark(r.get('price_mark', ''))}</td>"
            f"<td class='num plain'>{escape(str(r.get('owned_text', '–')))}</td>{cells}"
            f"<td class='num plain'><b>{num(r['to_gw38'])}</b></td>"
            f"<td class='num plain'><span class='{kind}'>{escape(r['value_text'])}</span>{cap}</td></tr>")
    return f"<div class='scroll'><table class='fpl'><thead>{head}</thead><tbody>{''.join(body)}</tbody></table></div>"


def no_match(hidden: int) -> str:
    """The line under an empty table. hidden: how many players FPL hides match the search (step 5.1)."""
    if hidden <= 0:
        return "No player matches."
    who = "1 player FPL hides matches" if hidden == 1 else f"{hidden} players FPL hides match"
    return f"No player matches. {who}: use the switch below to show them."


def value_note(replacements: list[dict]) -> str:
    repl = "; ".join(f"{escape(r['position'])}: {escape(r['name'])}, {num(r['points'])} pts, £{r['price']:.1f}m"
                     for r in replacements) or "–"
    return ("<b>Pts per extra £m</b> = (his points − the replacement's points) ÷ (his price − the replacement's price), "
            "to GW38. The replacement is the best cheap player at his position who starts most games, "
            "from the players you can pick in FPL. "
            f"Replacements this week: {repl}. "
            "<span class='floor'>Below floor</span> = he scores less than the replacement. "
            "\"With captain\" counts the gameweeks in which he has the top projection twice. "
            "Lower-case opponent = easier fixture (a match worth more to him than his average match).")


def tile(label: str, value: str, sub: str = "", tone: str = "") -> str:
    """A tile. tone (step 5.2): "good" (lime) when ours beats FPL's, "bad" (magenta) when it does not, "" otherwise."""
    s = f"<div class='sub'>{sub}</div>" if sub else ""
    t = f" {tone}" if tone else ""
    return f"<div class='tile{t}'><div class='lbl'>{label}</div><div class='val{t}'>{value}</div>{s}</div>"


def tone(ours, fpl, lower_is_better: bool, ties_win: bool = False) -> str:
    """Step 5.2: "good" when ours beats FPL's number, "bad" when it does not, "" when either is missing.
    ties_win: an equal number counts as a win (the bar's "matches or beats")."""
    if ours is None or fpl is None or pd.isna(ours) or pd.isna(fpl):
        return ""
    if ours == fpl:
        return "good" if ties_win else "bad"
    return "good" if (ours < fpl) == lower_is_better else "bad"


def factor(x) -> str:
    return "–" if x is None or pd.isna(x) else f"×{x:.2f}"


def bar(share: float, colour: str) -> str:
    """A horizontal bar: share 0 to 1 of the track."""
    w = max(0.0, min(100.0, 100 * share))
    return f"<div class='bar-track'><div class='bar-fill' style='width:{w:.1f}%;background:{colour}'></div></div>"


def panel(p: dict | None) -> str:
    """The panel "How the number is built" for the next gameweek."""
    if p is None:
        return card("<p class='muted'>Tap a player in the table.</p>", "How the number is built")
    who = f"{escape(p['name'])} · {escape(p['position'])} · GW{p['gameweek']}"
    if p["blank"]:
        return card(f"<p class='muted'>{who}: no match in this gameweek. Projected points: 0.</p>",
                    "How the number is built")
    double = (f"<p class='note'>Double gameweek: {p['matches']} matches. Points are for all matches; "
              "minutes and chances are for each match.</p>") if p["matches"] > 1 else ""
    form_sub = (f"since GW{p['form_since']}" if p["form_factor"] is not None
                else "shows after the first saved deadline")
    tiles = ("<div class='tiles'>"
             + tile("Expected minutes", num(p["expected_minutes"], 0), "per match")
             + tile("Fixture factor", factor(p["fixture_factor"]), "against his average match")
             + tile("Form factor", factor(p["form_factor"]), form_sub) + "</div>")
    rows = "".join(
        f"<tr><td>{b['bucket']}</td><td style='width:38%'>{bar(b['chance'], S.SLATE)}"
        f"<span class='sub'>{pct(b['chance'])}</span></td><td class='num'>{num(b['points'], 2)}</td>"
        f"<td class='num'>{num(b['weighted'], 2)}</td></tr>" for b in p["buckets"])
    buckets = ("<h4 class='hd' style='margin:12px 0 4px 0;font-size:15px'>Step 1 · Minute buckets</h4>"
               "<div class='scroll'><table class='fpl'><thead><tr><th>Minutes</th><th>Chance</th>"
               "<th class='num'>Points if so</th><th class='num'>Weighted points</th></tr></thead>"
               f"<tbody>{rows}</tbody></table></div><p class='note'>{escape(BUCKET_NOTE)}</p>")
    biggest = max([abs(x["points"]) for x in p["parts"]] + [0.01])
    parts = "".join(
        "<div class='diverge' style='grid-template-columns:150px 1fr 48px'>"
        f"<span>{escape(x['part'])}</span>"
        f"{bar(abs(x['points']) / biggest, S.BAD if x['points'] < 0 else S.SLATE)}"
        f"<span class='num' style='text-align:right'>{signed(x['points'], 2) if x['points'] < 0 else num(x['points'], 2)}"
        "</span></div>" for x in p["parts"])
    parts = ("<h4 class='hd' style='margin:12px 0 4px 0;font-size:15px'>Step 2 · Where the points come from</h4>"
             + parts)
    total = (f"<div class='total' style='margin-top:10px'><span>Projected points</span>"
             f"<span class='val'>{num(p['total'], 2)}</span></div>")
    compare = (f"<div class='compare' style='margin-top:8px'>Points per minute method: <b>{num(p['per_minute'], 2)}</b>"
               f" · difference: <b>{signed(p['difference'], 2)}</b><br>{escape(p['sentence'])}</div>")
    return card(f"<p class='muted' style='margin:0 0 8px 0'>{who}</p>{tiles}{double}{buckets}{parts}{total}{compare}",
                "How the number is built")


# ---------- the Track record tab ----------

def kpis(k: dict | None, fpl_note: str) -> str:
    if k is None:
        return card("<p class='muted'>No scored gameweeks yet.</p>")
    top10 = "–" if k["top10"] is None else f"{10 * k['top10']:.1f} of 10"
    if k["fpl"] is None:
        fpl_val, fpl_sub = "–", fpl_note
    else:
        t = tone(k["ours_on_fpl"], k["fpl"], lower_is_better=True)
        fpl_val = f"<span class='{t}'>±{k['ours_on_fpl']:.2f}</span> vs ±{k['fpl']:.2f}"
        fpl_sub = f"ours vs FPL's own projection, on {k['fpl_rows']:,} player-gameweeks"
    items = [
        ("Average error per player", f"±{k['mae']:.2f}",
         f"points per player per gameweek · {k['gameweeks']} gameweeks, {k['rows']:,} player-gameweeks"),
        ("Overall bias", signed(k["bias"]), "+ = model too high"),
        ("Top-10 hit rate", top10, "of our top 10 were in the real top 10"),
        ("Our error vs FPL's projection", fpl_val, fpl_sub),
    ]
    return "<div class='kpis'>" + "".join(
        f"<div class='kpi'><div class='lbl'>{a}</div><div class='val'>{b}</div><div class='sub'>{c}</div></div>"
        for a, b, c in items) + "</div>"


def calibration_chart(c: pd.DataFrame) -> str:
    top = max([float(x) for x in pd.concat([c["projected"], c["actual"]]).dropna()] + [1.0])
    groups = []
    for r in c.itertuples(index=False):
        if not r.rows:
            groups.append(f"<div class='grp'><div class='diff'>–</div><div class='pair'></div>"
                          f"<div class='lbl'>{r.group}</div></div>")
            continue
        hp, ha = 100 * r.projected / top, 100 * r.actual / top
        groups.append(
            f"<div class='grp'><div class='diff'>{signed(r.difference)}</div><div class='pair'>"
            f"<div class='b' title='projected {r.projected:.2f}' style='height:{max(hp, 1):.0f}%;background:{S.SLATE}'></div>"
            f"<div class='b' title='actual {r.actual:.2f}' style='height:{max(ha, 1):.0f}%;background:{S.FAINT}'></div>"
            f"</div><div class='lbl'>{r.group}<br><span style='font-size:10px'>{int(r.rows):,}</span></div></div>")
    legend = (f"<div class='legend' style='margin-top:6px'><span class='sw' style='background:{S.SLATE}'></span>"
              f"Average projected <span class='sw' style='background:{S.FAINT};margin-left:8px'></span>"
              "Average actual</div>")
    return card(f"<div class='cal'>{''.join(groups)}</div>{legend}", "Calibration",
                "Groups by projected points. The number above each pair: projected − actual. "
                "Equal bars = well calibrated.")


def bias_chart(b: pd.DataFrame, text) -> str:
    big = max([abs(x) for x in b["bias"].dropna()] + [0.1])
    rows = []
    for r in b.itertuples(index=False):
        if pd.isna(r.bias):
            fill = ""
        else:
            w = 50 * abs(r.bias) / big
            left = 50 if r.bias >= 0 else 50 - w
            # Decision 9: a miss either way is an error, so one colour (Slate); the side and the words give the way.
            fill = (f"<div style='position:absolute;top:0;height:14px;left:{left:.1f}%;width:{w:.1f}%;"
                    f"background:{S.SLATE};border-radius:3px'></div>")
        rows.append(f"<div class='diverge'><b>{r.position}</b><div class='axis'>{fill}<div class='mid'></div></div>"
                    f"<span class='muted' style='font-size:12px'>{escape(text(r.bias))}</span></div>")
    return card("".join(rows), "Bias by position",
                "◀ Left of the line = too low. Right of the line = too high ▶. The words say it too.")


def reasons_bar(r: pd.DataFrame) -> str:
    """Why we missed (step 4.1): one bar per reason, largest share first. One colour (Slate, step 11b): the label
    names each bar. Nine reasons are too many for one stacked bar (thin slices, nine colours)."""
    top = max([float(x) for x in r["share"]] + [1e-9])
    rows = "".join(f"<div class='reason'><span>{escape(x.label)}</span><div class='bar-track'><div class='bar-fill' "
                   f"style='width:{100 * x.share / top:.1f}%;background:{S.SLATE}'></div></div>"
                   f"<b>{pct(x.share)}</b></div>" for x in r.itertuples(index=False))
    body = rows or "<p class='muted'>No scored gameweeks yet.</p>"
    return card(body, "Why we missed",
                "Share of the total error per reason. Injury after the deadline: a 75%+ chance to play, then 0 minutes. "
                "Minutes and rotation: 0 minutes, or the appearance points differ most. Else the part of the "
                "points that differs most in the direction of the miss: goals, assists, clean sheets, goals conceded "
                "and cards, defensive contributions, bonus or saves.")


def _luck_cell(gap, score) -> str:
    s = "" if score is None or pd.isna(score) else signed(score, 1)
    cls = "good" if (s and score > 0) else ("bad" if s else "muted")
    return (f"<td class='num plain'>{signed(gap, 1)}</td>"
            f"<td class='num plain'><span class='{cls}'>{s or '–'}</span></td>")


def luck_table(lk: pd.DataFrame, season: str = "", rarity: dict | None = None) -> str:
    title = f"Luck · {season}" if season else "Luck"
    if lk.empty:
        return card("<p class='muted'>No players with minutes yet.</p>", title)
    head = ("<tr><th class='sticky'>Player</th><th class='num'>Goals − xG</th><th class='num'>Score</th>"
            "<th class='num'>Assists − exp. assists</th><th class='num'>Score</th>"
            "<th class='num'>Points − projected</th><th class='num'>Score</th><th class='num'>How rare</th></tr>")
    rows = []
    for r in lk.itertuples(index=False):
        chance = f"{100 * r.chance:.1f}%" if r.chance >= 0.001 else "<0.1%"
        rows.append(
            f"<tr><td class='sticky'><span class='name'>{escape(str(r.name))}</span>"
            f"<span class='sub'>{escape(str(r.position))} · {int(r.goals)} goals from {r.xg:.1f} xG, "
            f"{int(r.assists)} assists from {r.expected_assists:.1f}</span></td>"
            + _luck_cell(r.goals_gap, r.goals_score) + _luck_cell(r.assists_gap, r.assists_score)
            + _luck_cell(r.points_gap, r.points_luck)
            + f"<td class='num plain'>{chance}<span class='sub'>{r.chance_of}</span></td></tr>")
    return card(f"<div class='scroll'><table class='fpl'><thead>{head}</thead><tbody>{''.join(rows)}</tbody>"
                "</table></div>", title,
                "How rare: the chance that luck alone gives a gap this big or bigger. Rarest first. "
                + _rarity_note(rarity)
                + "The score shows only with 2+ xG (or 2+ expected assists). A big luck score usually does not last. "
                "Most players return toward their xG.")


def _rarity_note(rarity: dict | None) -> str:
    """A rare gap is not proof of skill: luck alone always makes some gaps rare (review, 30 Nov 2026)."""
    if not rarity or not rarity.get("gaps"):
        return ""
    e = rarity["expected"]
    about = f"{e:.0f}" if e >= 1 else f"{e:.1f}"
    return (f"A rare gap is not proof of skill. Of {rarity['gaps']} gaps with 2+ xG or 2+ expected assists, "
            f"luck alone puts about {about} under {100 * rarity['cut']:.0f}%. Here: {rarity['rare']}. ")


def misses_list(m: pd.DataFrame, season: str = "") -> str:
    title = f"Biggest misses · {season}" if season else "Biggest misses"
    if m.empty:
        return card("<p class='muted'>No scored gameweeks yet.</p>", title)
    labels = dict(REASONS)
    rows = []
    for r in m.itertuples(index=False):
        way = "too high" if r.error > 0 else "too low"  # decision 9: Slate, with the sign and the word
        rows.append(f"<tr><td class='plain'>GW{int(r.gameweek)}</td><td class='plain'><span class='name'>"
                    f"{escape(str(r.name))}</span><span class='sub'>projected {r.projected:.1f}, scored "
                    f"{int(r.actual)}</span></td><td class='plain'>{escape(labels.get(r.reason, str(r.reason)))}</td>"
                    f"<td class='num plain'><span class='slate'>{signed(r.error, 1)}</span>"
                    f"<span class='sub'>{way}</span></td></tr>")
    head = "<tr><th>GW</th><th>Player</th><th>Reason</th><th class='num'>Miss</th></tr>"
    return card(f"<div class='scroll'><table class='fpl'><thead>{head}</thead><tbody>{''.join(rows)}</tbody>"
                "</table></div>", title,
                "The 5 largest errors of the last 3 scored gameweeks. Miss = projected − scored: "
                "+ = too high, − = too low.")


def comparison_card(c: pd.DataFrame | None) -> str:
    if c is None or c.empty:
        return ""
    head = ("<tr><th class='sticky'>Variant</th><th>Role</th><th class='num'>Start</th>"
            "<th class='num'>Typical error</th><th class='num'>Average error</th><th class='num'>Bias</th>"
            "<th class='num'>Top-5 picks</th><th>Better than main</th></tr>")
    rows = []
    for r in c.itertuples(index=False):
        if r.role == "main":
            better = "–"
        elif r.gameweeks:
            better = f"in {r.better_gameweeks} of {r.gameweeks} gameweeks"
        else:
            better = "no shared gameweeks yet"
        diff = "" if pd.isna(r.rmse_difference) else f"<span class='sub'>{signed(r.rmse_difference, 3)} vs main</span>"
        rows.append(f"<tr><td class='sticky'><span class='name'>{escape(str(r.variant))}</span></td>"
                    f"<td class='plain'>{escape(str(r.role))}</td><td class='num plain'>GW{r.start_gameweek}</td>"
                    f"<td class='num plain'>{num(r.rmse, 3)}{diff}</td><td class='num plain'>{num(r.mae, 3)}</td>"
                    f"<td class='num plain'>{signed(r.bias)}</td><td class='num plain'>{num(r.top5, 2)}</td>"
                    f"<td class='plain'>{better}</td></tr>")
    return card(f"<div class='scroll'><table class='fpl'><thead>{head}</thead><tbody>{''.join(rows)}</tbody>"
                "</table></div>", "Model comparison",
                "\"Better\" = a lower typical error in that gameweek, on the same players. Not the average error: "
                "it favours projections that are too low, because most players score 0 or 1. "
                "All other cards show main.")


# ---------- step 4.2: the scoreboard ----------

def _vs(parts: list[tuple[str, object]], d: int = 2) -> str:
    return " · ".join(f"{label} {num(v, d)}" for label, v in parts if v is not None and not pd.isna(v))


def scoreboard_tiles(s: dict) -> str:
    """Four tiles: top 20, captain, typical error and range, each with its benchmarks."""
    t, c, e, r = s["top20"], s["captain"], s["rmse"], s["range"]
    share = "" if pd.isna(s["share_of_best"]) else f" ({pct(s['share_of_best'])} of best)"
    rng = (tile("Range p10–p90", pct(r["inside"], 1), f"of real points inside · expected {pct(r['expected'], 1)}")
           if r else tile("Range p10–p90", "–", "no saved file with ranges yet"))
    return ("<div class='tiles'>"
            + tile("Our top 20", num(t["ours"], 2), "points per player · " + _vs([("FPL", t["fpl"]), ("avg", t["average"]),
                                                                                ("best", t["best"])]) + share,
                   tone(t["ours"], t["fpl"], lower_is_better=False, ties_win=True))
            + tile("Our captain", num(c["ours"], 1), "points per gameweek · " + _vs([("FPL", c["fpl"]), ("avg", c["average"]),
                                                                                    ("best", c["best"])], 1),
                   tone(c["ours"], c["fpl"], lower_is_better=False, ties_win=True))
            + tile("Typical error", num(e["ours"], 2), _vs([("FPL", e["fpl"]), ("season avg", e["average"])]) or "–",
                   tone(e["ours"], e["fpl"], lower_is_better=True))
            + rng + "</div>")


def bar_line(bar: dict | None, total: dict | None, problems: list | None = None) -> str:
    """The bar's verdict in one line, or why there is none."""
    if problems:
        return f"<p class='note'><b>Bar:</b> config/bar.json cannot be used: {escape('; '.join(problems))}.</p>"
    if bar is None:
        return "<p class='note'><b>Bar:</b> no pass/fail bar yet. The measures show without pass or fail.</p>"
    window = f"GW{bar['first_gameweek']}–GW{bar['last_gameweek']}"
    if total is None:
        return f"<p class='note'><b>Bar {window}:</b> no scored gameweek of the bar yet.</p>"
    cls = {"pass": "good", "fail": "bad"}.get(total["result"], "muted")
    return (f"<p class='note'><b>Bar {window}:</b> <span class='{cls}' style='font-weight:700'>"
            f"{escape(str(total['result']).upper())}</span> · {int(total['gameweeks_passed'])} of "
            f"{int(total['gameweeks_needed'])} needed passes · {int(total['gameweeks_left'])} gameweeks left</p>")


BAR_WORDS = {"pass": "pass", "fail": "fail", "no data": "no data"}  # step 4.2's result per gameweek


def bar_boxes(bar: dict | None, results: dict[int, str]) -> str:
    """Step 5.2: the bar's gameweeks (GW13 to GW18) as boxes: lime edge for a pass, magenta for a fail, a dashed faint edge
    for no data or a gameweek not scored yet. Each box holds its gameweek and the word (nothing before the results).
    results: gameweek -> step 4.2's result ("pass", "fail" or "no data"). Empty text without a bar."""
    if not bar:
        return ""
    first, last = int(bar["first_gameweek"]), int(bar["last_gameweek"])
    boxes = []
    for g in range(first, last + 1):
        r = str(results.get(g) or "")
        word = BAR_WORDS.get(r, "")
        cls = r if r in ("pass", "fail") else "none"
        boxes.append(f"<div class='gwb {cls}' role='listitem'><b>GW{g}</b><span>{escape(word)}</span></div>")
    return f"<div class='gwbar' role='list' aria-label='Bar GW{first}–GW{last}'>{''.join(boxes)}</div>"


def scoreboard_gameweeks(g: pd.DataFrame) -> str:
    """One row per scored gameweek: top 20, captain, typical error, range and the bar's result.
    Step 3e: under the gameweek, "rebuilt, data N h old" or "no saved or rebuilt file"."""
    if g.empty:
        return ""
    head = ("<tr><th class='sticky'>GW</th><th class='num'>Top 20</th><th>Captain</th>"
            "<th class='num'>Typical error</th><th class='num'>Range</th><th>Bar</th></tr>")
    rows = []
    for r in g.itertuples(index=False):
        bar_ = "" if pd.isna(r.bar) else str(r.bar)
        cls = {"pass": "good", "fail": "bad"}.get(bar_, "muted")
        cap = "–" if pd.isna(r.ours_points) else f"{escape(str(r.ours_name))} {num(r.ours_points, 0)}"
        made = source_text(getattr(r, "source", None), getattr(r, "data_age_hours", None))  # step 3e
        made = f"<span class='sub'>{escape(made)}</span>" if made else ""
        rows.append(
            f"<tr><td class='sticky'><b>GW{int(r.gameweek)}</b>{made}</td>"
            f"<td class='num plain'>{num(r.ours_top20, 2)}<span class='sub'>{_vs([('FPL', r.fpl_top20), ('best', r.best_top20)])}</span></td>"
            f"<td class='plain'>{cap}<span class='sub'>{_vs([('FPL', r.fpl_points), ('best', r.best_points)], 0)}"
            f"{' (' + escape(str(r.best_name)) + ')' if not pd.isna(r.best_name) else ''}</span></td>"
            f"<td class='num plain'>{num(r.rmse, 2)}<span class='sub'>{_vs([('FPL', r.rmse_fpl)])}</span></td>"
            f"<td class='num plain'>{pct(r.inside)}<span class='sub'>{'expected ' + pct(r.expected) if not pd.isna(r.expected) else ''}</span></td>"
            f"<td class='plain'><span class='{cls}'>{escape(bar_) or '–'}</span></td></tr>")
    return f"<div class='scroll'><table class='fpl'><thead>{head}</thead><tbody>{''.join(rows)}</tbody></table></div>"


def bands_table(b: pd.DataFrame) -> str:
    """The typical error by outcome band (OpenFPL's groups)."""
    if b.empty:
        return ""
    head = ("<tr><th class='sticky'>Real points</th><th class='num'>Players</th><th class='num'>Ours</th>"
            "<th class='num'>FPL</th><th class='num'>Season avg</th></tr>")
    rows = "".join(f"<tr><td class='sticky'>{escape(str(r.label))}</td><td class='num plain'>{int(r.rows):,}</td>"
                   f"<td class='num plain'><b>{num(r.rmse, 2)}</b></td><td class='num plain'>{num(r.rmse_fpl, 2)}</td>"
                   f"<td class='num plain'>{num(r.rmse_season_average, 2)}</td></tr>" for r in b.itertuples(index=False))
    return ("<h4 class='hd' style='margin:12px 0 4px 0;font-size:14px'>Typical error by real points</h4>"
            f"<div class='scroll'><table class='fpl'><thead>{head}</thead><tbody>{rows}</tbody></table></div>")


def scoreboard_part(title: str, totals: dict | None, empty: str, *, note: str = "", bar: str = "",
                    gameweeks: str = "", bands: str = "") -> str:
    head = f"<h4 class='hd' style='margin:10px 0 6px 0;font-size:15px'>{escape(title)}</h4>"
    if totals is None:
        return f"{head}<p class='muted' style='margin:0'>{escape(empty)}</p>{bar}"
    lead = f"<p class='note' style='margin:0 0 6px 0'>{escape(note)}</p>" if note else ""
    return f"{head}{lead}{scoreboard_tiles(totals)}{bar}{gameweeks}{bands}"


def scoreboard_card(live: str, backtest: str) -> str:
    """The Scoreboard card (step 4.2). Step 11b: a plain card; the bar's boxes carry pass and fail."""
    return card(live + backtest, "Scoreboard",
                "Top 20: the average real points per player of the 20 players with the highest projection, against "
                "FPL's top 20, the season-average top 20 and the real best 20. Captain: real points × 2 of the number 1 "
                "(0 if he did not play). Typical error: on the same players as FPL's number. Range: the share of real "
                "points between p10 and p90; points are whole numbers, so about 93% is expected, not 80%.")


# ---------- step 4.5: this gameweek so far (provisional) ----------

SO_FAR_NOTE = ("Provisional. Bonus points can still change. The official score comes when FPL locks the gameweek. "
               "Only players whose every match has finished count; a match not started or still on is left out, "
               "never counted as 0. Not part of the bar.")


def so_far_progress(p: dict, players: int | None = None) -> str:
    """"6 of 10 matches finished, 312 players counted. 1 match postponed." """
    text = f"{p['finished']} of {p['matches']} matches finished"
    if players is not None:
        text += f", {players:,} players counted"
    text += "."
    if p.get("postponed"):
        text += f" {p['postponed']} match{'es' if p['postponed'] > 1 else ''} postponed."
    return text


def so_far_card(s=None, gameweek: int | None = None, message: str | None = None) -> str:
    """Step 4.5: "GW14 so far (provisional)" above the Scoreboard. s: src.fpl.record.live.SoFar. message: why the
    numbers do not show (FPL did not answer, ...)."""
    gw = s.gameweek if s is not None else gameweek
    title = f"GW{gw} so far (provisional)"
    if s is None:
        return card(f"<p class='muted' style='margin:0'>{escape(message or '')}</p>", title, SO_FAR_NOTE, "live")
    read = f" Read from FPL at {times.clock(s.fetched_at)}." if s.fetched_at is not None else ""
    if not s.has_file:
        return card(f"<p class='muted' style='margin:0'>No saved projection for GW{gw}, so there is nothing to score. "
                    f"{escape(so_far_progress(s.progress))}{read}</p>", title, SO_FAR_NOTE, "live")
    if not s.players:
        return card(f"<p class='muted' style='margin:0'>{escape(so_far_progress(s.progress, 0))} The numbers show "
                    f"when the first match has finished.{read}</p>", title, SO_FAR_NOTE, "live")
    e, m, t, c = s.errors["rmse"], s.errors["mae"], s.top20, s.captain
    best = c["best"]["name"]
    cap = c["ours"]

    def who(x: dict) -> str:
        return "–" if x["name"] is None else f"{escape(x['name'])} {num(x['points'], 0)}"

    top_sub = (_vs([("FPL", t["fpl"]), ("avg", t["average"]), ("best", t["best"])])
               if not pd.isna(t["ours"]) else "needs 20 players counted")
    tiles = ("<div class='tiles'>"
             + tile("Typical error", num(e["ours"], 2), _vs([("FPL", e["fpl"]), ("season avg", e["average"])]) or "–",
                    tone(e["ours"], e["fpl"], lower_is_better=True))
             + tile("Average error", num(m["ours"], 2), _vs([("FPL", m["fpl"]), ("season avg", m["average"])]) or "–",
                    tone(m["ours"], m["fpl"], lower_is_better=True))
             + tile("Our top 20", num(t["ours"], 2), "points per player · " + top_sub,
                    tone(t["ours"], t["fpl"], lower_is_better=False, ties_win=True))
             + tile("Our captain", who(cap), f"FPL: {who(c['fpl'])} · best: {who(c['best'])}" if best else "",
                    tone(cap["points"], c["fpl"]["points"], lower_is_better=False, ties_win=True))
             + "</div>")
    lead = f"<p class='note' style='margin:0 0 6px 0'>{escape(so_far_progress(s.progress, s.players))}{read}</p>"
    return card(lead + tiles, title, SO_FAR_NOTE, "live")


# ---------- step 1.9: FPL's price forecast against the real changes ----------

PRICE_NIGHTS = 7  # the newest nights in the card


def _count_share(hits, whole, share) -> str:
    if whole is None or pd.isna(whole):
        return "–"
    return f"{int(hits)} of {int(whole)}" + (f" ({pct(share)})" if whole else "")


def price_card(score) -> str:
    """The card "FPL's price forecast": the totals, the newest nights, and the share per likelihood value.
    score: src.fpl.record.prices.Score, or None while it loads."""
    title = "FPL's price forecast"
    if score is None:
        return card("<p class='muted' style='margin:0'>Loading…</p>", title)
    from src.fpl.record import prices
    text = prices.summary(score)
    lead = f"<p class='note' style='margin:0 0 6px 0'>{escape(text[:1].upper() + text[1:])}</p>"
    note = ("Each night: FPL's last hour file before 00:00 UK time forecast a rise (100% or more) or a fall (−100% or "
            "less). The real change: the price 3 hours or more after midnight. <b>Happened</b>: forecast changes that "
            "came true. <b>Foreseen</b>: real changes that FPL forecast. Locked players have no forecast change.")
    n = score.nights
    if n.empty:
        return card(lead, title, note)
    head = ("<tr><th class='sticky'>Night</th><th class='num'>Forecast</th><th class='num'>Happened</th>"
            "<th class='num'>Real</th><th class='num'>Foreseen</th></tr>")
    body = []
    for r in n.tail(PRICE_NIGHTS).iloc[::-1].itertuples(index=False):
        label = f"<b>{times.calendar_day(r.night)}</b>"  # FPL's UK night: a calendar day, not a time
        if r.status != "scored":
            body.append(f"<tr><td class='sticky'>{label}</td><td class='plain muted' colspan='4' "
                        f"style='white-space:normal'>{escape(str(r.status))}</td></tr>")
            continue
        fc, rc = int(r.forecast_rises) + int(r.forecast_falls), int(r.real_rises) + int(r.real_falls)
        body.append(
            f"<tr><td class='sticky'>{label}</td>"
            f"<td class='num plain'>{fc}<span class='sub'>▲{int(r.forecast_rises)} ▼{int(r.forecast_falls)}</span></td>"
            f"<td class='num plain'>{_count_share(r.hits, fc, r.happened_share)}</td>"
            f"<td class='num plain'>{rc}<span class='sub'>▲{int(r.real_rises)} ▼{int(r.real_falls)}</span></td>"
            f"<td class='num plain'>{_count_share(r.hits, rc, r.forecast_share)}</td></tr>")
    nights = f"<div class='scroll'><table class='fpl'><thead>{head}</thead><tbody>{''.join(body)}</tbody></table></div>"
    lk = score.likelihood
    lk = lk[(lk["forecasts"] > 0) | (lk["real_changes"] > 0)] if len(lk) else lk
    by_lk = ""
    if len(lk):
        rows = "".join(
            f"<tr><td class='sticky'>{int(r.likelihood):+d}</td><td class='num plain'>{int(r.players):,}</td>"
            f"<td class='num plain'>{_count_share(r.hits, r.forecasts, r.happened_share)}</td>"
            f"<td class='num plain'>{_count_share(r.hits, r.real_changes, r.forecast_share)}</td></tr>"
            for r in lk.itertuples(index=False))
        by_lk = ("<h4 class='hd' style='margin:12px 0 4px 0;font-size:14px'>Per likelihood (FPL's own, −5 to +5)</h4>"
                 "<div class='scroll'><table class='fpl'><thead><tr><th class='sticky'>Likelihood</th>"
                 "<th class='num'>Players</th><th class='num'>Happened</th><th class='num'>Foreseen</th></tr></thead>"
                 f"<tbody>{rows}</tbody></table></div>")
    return card(lead + nights + by_lk, title, note)


# ---------- the spot check (risk R7) ----------

def spot_check(rows: list[dict], gameweek: int | None, last_gameweek: int | None,
               list_saved_at: pd.Timestamp | None) -> str:
    """The Spot check card: 3 players, with what the FPL site also shows."""
    nxt = f"Next match · GW{gameweek}" if gameweek else "Next match"
    last = f"GW{last_gameweek} points" if last_gameweek else "Last points"  # the headers wrap: 5 columns fit a phone
    head = (f"<tr><th class='sticky'>Player</th><th class='num'>Price</th><th>Flag</th>"
            f"<th>{nxt}</th><th class='num'>{last}</th></tr>")
    body = []
    for r in rows:
        news = f"<span class='sub'>{escape(r['news'])}</span>" if r["news"] else ""
        price = f"£{r['price']:.1f}m" if r["price"] is not None else "–"
        pts = str(r["points"]) if r["points"] is not None else "–"
        body.append(
            f"<tr><td class='sticky'><span class='name'>{escape(r['name'])}</span>"
            f"<span class='sub'>{escape(r['position'])} · {escape(r['club'])}</span></td>"
            f"<td class='num'>{price}</td><td class='wrap'>{escape(r['flag'])}{news}</td>"
            f"<td>{escape(r['next'])}</td><td class='num'>{pts}</td></tr>")
    if not body:
        return card("<p class='note' style='margin:0'>No player list is saved.</p>", "Spot check")
    saved = f"The player list was saved {stamp(list_saved_at)}. " if list_saved_at is not None else ""
    note = ("Compare these 3 players with the FPL site once a week (about 2 minutes). "
            f"{saved}FPL may have changed a price or a flag since then. Any other difference is a fault in the data.")
    table = (f"<div class='scroll'><table class='fpl spot'><thead>{head}</thead><tbody>{''.join(body)}</tbody>"
             "</table></div>")
    return card(table, "Spot check", note)


# ---------- step 1.8: your team ----------

def money(x) -> str:
    """£5.5m, or "–" when unknown."""
    return "–" if x is None or pd.isna(x) else f"£{float(x):.1f}m"


def team_setup(steps: list[str]) -> str:
    """No team ID in the app's secrets: how to add it (the step file, "How you add your team ID")."""
    items = "".join(f"<li>{escape(s)}</li>" for s in steps)
    return card("<p style='margin:0 0 6px 0'>Your team is not set up. To show it, add your FPL team ID to the app's "
                f"secrets:</p><ol style='margin:0;padding-left:20px'>{items}</ol>", "Your team",
                "Anyone with the app's link can see the squad, but not whose it is. "
                "The page never shows your name, team name, rank or ID.")


def team_tiles(s: dict) -> str:
    """Bank, squad value if sold, free transfers and chips left."""
    free = "–" if s["free_transfers"] is None else str(s["free_transfers"])
    free_sub = f"for GW{s['free_for']}" if s["free_for"] else ""
    return ("<div class='tiles'>"
            + tile("In the bank", money(s["bank"]))
            + tile("Squad value if sold", money(s["squad_value"]), "the 15 selling prices")
            + tile("Free transfers", free, free_sub)
            + tile("Chips left", str(s["chips_left"]), "both sets") + "</div>")


def team_differs(gameweeks: list[int]) -> str:
    """A note when FPL's cost of transfers differs from the free-transfer rule in some gameweeks."""
    if not gameweeks:
        return ""
    gws = ", ".join(f"GW{g}" for g in gameweeks)
    return (f"<p class='note'><b>Check the free transfers in the FPL app.</b> In {gws}, FPL's points cost for "
            "transfers differs from FPL's rules as this page knows them, so the number may be wrong.</p>")


def team_table(rows: pd.DataFrame, gameweek: int | None, live_gameweek: int | None = None) -> str:
    """One table of your players (the starting 11, or the bench in order), in the step file's order: Player · next
    gameweek's points with the range · To GW38 · Flag · Price (with step 1.9's mark) · Selling (and the buy price).
    The points come first: on a phone they show without a scroll.
    Step 4.5: with live_pts in the rows, a first points column "GWnn so far" (provisional).
    Step 4.5.1: with live_proj_note in the rows, the saved projection under the points ("proj 5.2"), muted: no good
    or bad colour (a miss has a direction, not a value)."""
    nxt = f"GW{gameweek}" if gameweek else "Next GW"
    live = "live_pts" in rows
    with_proj = "live_proj_note" in rows
    so_far = f"<th class='num'>GW{live_gameweek} so far</th>" if live else ""
    head = (f"<tr><th class='sticky'>Player</th>{so_far}<th class='num'>{nxt}</th><th class='num'>To GW38</th>"
            "<th>Flag</th><th class='num'>Price</th><th class='num'>Selling</th></tr>")
    body = []
    for r in rows.to_dict("records"):
        role = f" <b>({escape(r['role'])})</b>" if r["role"] else ""
        club = " · ".join(x for x in (str(r["position"]), str(r["club"])) if x)
        gone = "<span class='sub news'>Hidden by FPL. Still in your squad.</span>" if r["hidden"] else ""
        news = f"<span class='sub news'>{escape(str(r['news']))}</span>" if r["news"] else ""
        if r["bought"] is not None and not pd.isna(r["bought"]):
            bought = f"bought GW{int(r['bought'])} at {money(r['buy_price'])}"
        else:
            bought = f"first squad, {money(r['buy_price'])}" if not pd.isna(r["buy_price"]) else "buy price unknown"
        body.append(
            f"<tr class='{'off' if r['hidden'] else ''}'><td class='sticky'><span class='name'>{escape(str(r['name']))}"
            f"</span>{role}<span class='sub'>{escape(club)}</span>{gone}</td>"
            + (f"<td class='num plain'><b>{num(r['live_pts'], 0)}</b><span class='sub'>{escape(str(r['live_note']))}"
               f"</span>{proj_note(r) if with_proj else ''}</td>" if live else "")
            + f"<td class='num plain'><b>{num(r['next_pts'])}</b><span class='sub'>{escape(str(r['next_range']))}</span></td>"
            f"<td class='num plain'>{num(r['to_gw38'])}</td>"
            f"<td class='wrap plain'>{escape(str(r['flag']))}{news}</td>"
            f"<td class='num plain'>{money(r['price'])}{price_mark(r['price_mark'])}</td>"
            f"<td class='num plain'><b>{money(r['selling_price'])}</b><span class='sub'>{escape(bought)}</span></td></tr>")
    return f"<div class='scroll'><table class='fpl'><thead>{head}</thead><tbody>{''.join(body)}</tbody></table></div>"


def proj_note(r: dict) -> str:
    """Step 4.5.1: "proj 5.2" under a player's points so far, in the muted colour. Nothing for a player with no match."""
    note = r.get("live_proj_note")
    return f"<span class='sub'>{escape(str(note))}</span>" if isinstance(note, str) and note else ""


def team_squad(rows: pd.DataFrame, gameweek: int | None, line: str, tiles: str, differs: str, live_line: str = "",
               live_gameweek: int | None = None) -> str:
    """The card "Your team": the line, step 4.5's line (this gameweek so far), the tiles, the starting 11 and the
    bench."""
    start = rows[rows["starting"]] if len(rows) else rows
    bench = rows[~rows["starting"]] if len(rows) else rows
    so_far = f"<p class='note prov' style='margin:0 0 8px 0'><b>{escape(live_line)}</b></p>" if live_line else ""
    body = (f"<p class='note' style='margin:0 0 8px 0'>{escape(line)}</p>{so_far}{tiles}{differs}"
            "<h4 class='hd' style='margin:12px 0 4px 0;font-size:15px'>Starting 11</h4>"
            f"{team_table(start, gameweek, live_gameweek)}"
            "<h4 class='hd' style='margin:12px 0 4px 0;font-size:15px'>Bench, in order</h4>"
            f"{team_table(bench, gameweek, live_gameweek)}")
    live_note = (f" GW{live_gameweek} so far: FPL's live points, provisional; the captain's are doubled. If the "
                 "captain does not play, FPL gives the vice-captain his points at the end."
                 if "live_pts" in rows else "")
    if "live_proj_note" in rows:
        live_note += (f" proj: our projection for GW{live_gameweek}, saved before its deadline, with the same "
                      "multiplier as the points (a double gameweek: both matches).")
    return card(body, "Your team",
                "Selling: what FPL pays you if you sell him now. Above his buy price, you keep half the rise, rounded "
                "down to £0.1m. A fall counts in full. (C) captain, (V) vice-captain. The range holds about 9 in 10 "
                "outcomes; a double gameweek shows its matches instead." + live_note)


CHIP_STATUS = {"used": "Used GW{used}", "left": "Left", "later": "From GW{start}", "ended": "Ended"}


def chips_card(chips: pd.DataFrame, next_gameweek: int | None) -> str:
    """Chips per set: used (with the gameweek), left, from a later gameweek, or ended (not used in time)."""
    if chips.empty:
        return card("<p class='muted' style='margin:0'>FPL lists no chips.</p>", "Chips")
    names = list(CHIP_NAMES) + sorted(set(chips["name"]) - set(CHIP_NAMES))
    names = [n for n in names if n in set(chips["name"])]
    head = ("<tr><th class='sticky'>Set</th>" + "".join(f"<th>{escape(chip_name(n))}</th>" for n in names) + "</tr>")
    body = []
    for _, s in chips.groupby("set", sort=True):
        label = f"GW{int(s['start'].min())}–GW{int(s['stop'].max())}"
        cells = []
        for n in names:
            c = s[s["name"] == n]
            if c.empty:
                cells.append("<td class='plain muted'>–</td>")
                continue
            c = c.iloc[0]
            key = c["status"]
            if key == "left" and next_gameweek is not None and c["start"] > next_gameweek:
                key = "later"
            text = CHIP_STATUS[key].format(used=c["used_in"], start=int(c["start"]))
            cls = "good" if key == "left" else ("muted" if key in ("used", "ended") else "")
            cells.append(f"<td class='plain'><span class='{cls}'>{escape(text)}</span></td>")
        body.append(f"<tr><td class='sticky'><b>{label}</b></td>{''.join(cells)}</tr>")
    table = f"<div class='scroll'><table class='fpl'><thead>{head}</thead><tbody>{''.join(body)}</tbody></table></div>"
    return card(table, "Chips", "Two sets, one per half. A chip of the first set ends at the GW19 deadline.")


# ---------- step 6a: this week (the pitch, the move, the alerts) ----------

def flag_alerts(lines: list[str], note: str) -> str:
    """The box above the pitch: one line per flagged player in your 15. Empty text when no one is flagged."""
    if not lines:
        return ""
    items = "".join(f"<li>{escape(x)}</li>" for x in lines)
    return (f"<div class='warn flags' role='alert'><p class='warn-title'>Flagged by FPL</p><ul>{items}</ul>"
            f"<p class='note'>{escape(note)}</p></div>")


def moves_table(rows: list[dict]) -> str:
    """Step 6a's best three single moves: out → in, gain, better in N of 10, bank after. Step 6b: "(this week)" marks
    the plan's move when this week's plan is that one move."""
    if not rows:
        return ""
    body = []
    for r in rows:
        mark = " <b>(this week)</b>" if r["suggested"] else ""
        body.append(f"<tr><td class='plain'>{escape(r['out'])} → {escape(r['in'])}{mark}</td>"
                    f"<td class='num'>{signed(r['gain'], 1)}</td><td class='num'>{r['better_in']} of 10</td>"
                    f"<td class='num'>{money(r['bank_after'])}</td></tr>")
    head = ("<tr><th>Best single moves</th><th class='num'>Gain</th><th class='num'>Better in</th>"
            "<th class='num'>Bank after</th></tr>")
    return (f"<div class='scroll' style='margin-top:8px'><table class='fpl moves'><thead>{head}</thead>"
            f"<tbody>{''.join(body)}</tbody></table></div>")


PLAN_NOTE = "Each move beyond the free transfers costs 4 points (a hit, shown as −4)."


def plan_strip(rows: list[dict], note: str = PLAN_NOTE, lines: list[str] | None = None) -> str:
    """Step 6b: the strip "Plan", one row per gameweek: the moves (or "Save"), the hit, the captain and the free
    transfers. This week: "fixed"; later weeks: "planned, can change". Rows from advice_view.plan_rows or
    model_team_view.plan_rows. The text wraps: no sideways scroll at 390 px.
    Step 6b.1: a chip tag (WC, FH, BB, TC) on each week with a chip, with the chip's name for screen readers; lines:
    the chips' planned weeks and the sets that end, under the strip."""
    if not rows:
        return ""
    out = []
    for r in rows:
        state = "fixed" if r["fixed"] else "planned, can change"
        save = r["moves"] in ("Save", "First squad")
        hit = f" <span class='hit'>−{int(r['hit'])}</span>" if r.get("hit") else ""
        chip = r.get("chip") or ""
        tag = (f"<span class='chip' aria-hidden='true'>{escape(chip)}</span>"
               f"<span class='sr'> {escape(CHIP_TAGS.get(chip, chip))}:</span> " if chip else "")
        meta = [f"Captain {escape(str(r['captain']))}"]
        if r.get("free") is not None:
            meta.append(f"{int(r['free'])} free transfer{'' if int(r['free']) == 1 else 's'}")
        out.append(f"<div class='wk{' fixed' if r['fixed'] else ''}' role='listitem'>"
                   f"<div class='g'>GW{int(r['gameweek'])}<span class='st'>{state}</span></div>"
                   f"<div>{tag}<span class='mv{' save' if save else ''}'>{escape(str(r['moves']))}</span>{hit}"
                   f"<span class='meta'>{' · '.join(meta)}</span></div></div>")
    chips = "".join(f"<p class='pnote chipnote'>{escape(x)}</p>" for x in lines or [])
    tail = f"<p class='pnote muted'>{escape(note)}</p>" if note else ""
    return (f"<div class='plan' role='list' aria-label='Plan'><div class='plbl'>Plan</div>{''.join(out)}{chips}"
            f"{tail}</div>")


CHIP_TAGS = {"WC": "Wildcard", "FH": "Free Hit", "BB": "Bench Boost", "TC": "Triple Captain"}


BETTER_IN = re.compile(r"better in (\d+) of 10")


def better_dots(move: str) -> str:
    """Step 5.2: the move line's first "better in N of 10" as ten dots, N filled (lime), the rest empty, with "N of 10"
    next to them and one role="img" label with the same words. The number comes from the line itself, so the dots
    always show what the line says. Empty text when the line has no such number."""
    found = BETTER_IN.search(move or "")
    if not found:
        return ""
    n = max(0, min(10, int(found.group(1))))
    dots = "".join(f"<span class='d{' on' if i < n else ''}'></span>" for i in range(10))
    return (f"<div class='dots' role='img' aria-label='Better in {n} of 10'>{dots}"
            f"<span class='dtxt'>{n} of 10</span></div>")


def _move_box(move: str, moved: bool, body: str) -> str:
    """The move card: a lime edge when it makes or suggests a move, a plain edge when it saves or holds (step 11b)."""
    return (f"<div class='card movebox k-{'move' if moved else 'hold'}'><p class='pnote mv'><b>{escape(move)}</b></p>"
            f"{better_dots(move)}{body}</div>")


def _with_chip(move: str, chip: str, chip_plays: bool) -> tuple[str, str]:
    """Step 6b.1: (the move card's first line, the line under it). A chip that plays leads the card (its "better in"
    gives the dots); else the move line leads and "No chip this week." follows."""
    if not chip:
        return move, ""
    if chip_plays:
        return chip, f"<p class='pnote'>{escape(move)}</p>" if move else ""
    return move, f"<p class='pnote chipnote'>{escape(chip)}</p>"


def advice_card(gameweek: int | None, pitch_html: str, move: str, captain: str, moves: str, notes: list[str],
                settings: str, draws: int = 2000, plan_html: str = "", moved: bool = False, chip: str = "",
                chip_plays: bool = False) -> str:
    """The card at the top of "Your team": the best 11 on a pitch, this week's moves or "save", the captain, the plan
    strip (step 6b), rule 8's notes, the best three single moves and the settings used.
    Step 5.2: the move and everything under it sit in the move card (moved: this week's plan makes a move).
    Step 6b.1: chip: the chip line; chip_plays: a chip plays this week (its line leads the move card)."""
    title = f"Best 11 for GW{gameweek}" if gameweek else "Best 11"
    head, second = _with_chip(move, chip, chip_plays)
    warn = "".join(f"<p class='pnote warnnote'>{escape(n)}</p>" for n in notes)
    cap = f"<p class='pnote'>{escape(captain)}</p>" if captain else ""
    body = (f"{second}{cap}{plan_html}{warn}{moves}"
            f"<p class='pnote muted'>{escape(settings)} Gain: the points of your best 11 (the captain twice) with the "
            f"plan minus holding every week, hits taken off, over the gameweeks counted. A chip's gain: its points "
            f"against waiting, on the same runs. Better in: the share of {draws:,} simulated runs where it gains.</p>")
    return f"<div class='card pitch-card'><h3>{escape(title)}</h3>{pitch_html}{_move_box(head, moved, body)}</div>"


def advice_message(text: str) -> str:
    """The card when there is no pitch (for example, players the list does not know)."""
    return card(f"<p class='muted' style='margin:0'>{escape(text)}</p>", "Best 11")


# ---------- step 6a.1: the model team ----------

def model_team_card(when: str, pitch_html: str, move: str, captain: str, detail: str, plan_html: str = "",
                    moved: bool = False, chip: str = "", chip_plays: bool = False) -> str:
    """The card at the top of "Model team": the newest saved decision on the pitch, its moves or hold, the captain,
    its plan (step 6b; a file of step 6a.1 has none), and when and on what it was decided.
    Step 5.2: the move and everything under it sit in the move card (moved: the decision makes a move).
    Step 6b.1: chip and chip_plays as in advice_card."""
    head, second = _with_chip(move, chip, chip_plays)
    body = (f"{second}<p class='pnote'>{escape(captain)}</p>{plan_html}"
            f"<p class='pnote muted'>{escape(detail)} The model team plays FPL by FPL's rules: £100m, one free "
            "transfer a gameweek (up to 5 saved), 4 points for each move beyond the free ones, and the chips. Its "
            "plan and its chips must pass the same margins as your advice; only this week's moves are made. FPL's "
            "numbers team plays the model team's chip in the same week; the no-transfers team plays none.</p>")
    return (f"<div class='card pitch-card'><h3>Model team</h3><p class='pnote'>{escape(when)}</p>{pitch_html}"
            f"{_move_box(head, moved, body)}</div>")


def model_team_record(tiles: list[tuple[str, str, str]], rows: list[dict], names: dict, live_line: str = "",
                      live_note: str = "", empty: str = "", note: str = "") -> str:
    """The score: the three teams' totals, then one row per gameweek (newest first). During a live gameweek, a line
    with each team's points so far (provisional)."""
    live = (f"<p class='note prov' style='margin:0 0 8px 0'><b>{escape(live_line)}</b> {escape(live_note)}</p>"
            if live_line else "")
    if not rows:
        return card(f"{live}<p class='muted' style='margin:0'>{escape(empty)}</p>", "Model team: points", note)
    top = "<div class='tiles'>" + "".join(tile(escape(a), escape(b), escape(c)) for a, b, c in tiles) + "</div>"
    teams = list(names)
    chips = any(r.get("chip") for r in rows)  # step 6b.1: a column only once a chip has played
    head = ("<tr><th class='sticky'>GW</th>" + "".join(f"<th class='num'>{escape(names[t])}</th>" for t in teams)
            + ("<th>Chip</th>" if chips else "") + "<th>Move</th><th>Captain</th></tr>")
    body = []
    for r in rows:
        cells = "".join(f"<td class='num'>{num(r[t], 0)}</td>" for t in teams)
        chip = f"<td class='plain'>{escape(r.get('chip') or '–')}</td>" if chips else ""
        body.append(f"<tr><td class='sticky'><b>GW{r['gameweek']}</b></td>{cells}{chip}"
                    f"<td class='wrap plain'>{escape(r['move'])}</td><td class='plain'>{escape(r['captain'])}</td></tr>")
    table = (f"<div class='scroll' style='margin-top:8px'><table class='fpl'><thead>{head}</thead>"
             f"<tbody>{''.join(body)}</tbody></table></div>")
    return card(live + top + table, "Model team: points", note)


def model_team_message(text: str) -> str:
    """The card when the model team has no saved decision, or it does not load."""
    return card(f"<p class='muted' style='margin:0'>{escape(text)}</p>", "Model team")
