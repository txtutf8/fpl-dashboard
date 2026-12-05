"""Step 11.1d: the HTML of Week (lean) and of the Advanced screen "The call: 10 runs". Pure functions: week_lean's
dicts in, HTML text out. No Streamlit here. Every text from the data (names, FPL's news) is escaped.

The pictures: docs/design/lean-electric/01-week, 02-week-gw13-result, 03-week-season and
14-advanced-the-call-10-runs. Their sizes and spacing are in WEEK_LEAN_CSS (app/style.py); every colour is a name of
app/style.py. The ring is an SVG image (st.html keeps no inline svg). Every drawing has its words in a role="img"
label or in a sentence next to it. The last week pill is an HTML details: a tap opens step 11d's card under it, with
no script.
"""

from __future__ import annotations

import base64
import math
from html import escape

from src.fpl import live as L

from . import player_render as PR
from . import player_view as PV
from . import style as S
from . import week_lean as WL
from . import week_view as W

pct = PR.pct
TONES = {WL.GOOD: "good", WL.BAD: "bad", WL.LOOK: "look", WL.MUTED: "muted", "": ""}


def _img(svg: str) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def _p(text: str, cls: str) -> str:
    return f"<p class='{cls}'>{escape(text)}</p>" if text else ""


def wrap(html: str) -> str:
    """Week lean's frame: the fonts, the links (the Player page's link look) and the spacing."""
    return f"<div class='pp wl'>{html}</div>"


def word(w: str) -> str:
    """A status word: a dot and the word, in its tone (lean decision 7). The word goes with the colour."""
    cls = TONES[WL.WORDS[w]]
    return f"<span class='wl-word {cls}'><span class='wl-dot' aria-hidden='true'></span>{escape(w)}</span>"


# ---------- 1. the last week pill ----------

def pill(p: dict | None, card: str = "") -> str:
    """"GW13 · 78 pts · 31 above the forecast ›". A tap opens step 11d's card under it (card: its HTML). A message
    (FPL did not answer) is a plain pill that opens nothing."""
    if p is None:
        return ""
    if p["message"]:
        return f"<p class='wl-pill wl-pmsg' role='status'>{escape(p['message'])}</p>"
    tone = TONES[p["tone"]]
    pts = f"<strong class='{tone}'>{p['points']} pts</strong>"
    how = f" · {escape(p['how'])}" if p["how"] else ""
    summary = (f"<summary class='wl-pill'><span><span class='muted'>{escape(p['gameweek'])}</span> · {pts}{how}</span>"
               "<span class='chev' aria-hidden='true'>›</span></summary>")
    return f"<details class='wl-pfold'>{summary}<div class='wl-pbody'>{card}</div></details>"


# ---------- 2. the call ----------

RING_R, RING_W = 52, 11
RING_C = 2 * math.pi * RING_R


def ring_svg(n: int | None, good: bool) -> str:
    """The call's ring (picture 01): the Track circle, then an arc of N/10 of the circle, in good when the call passes
    (with the ring's glow), else Faint. N = the runs ahead (Forecast decision 10): the same N as the words."""
    colour = S.GOOD if good else S.FAINT
    arc = ""
    if n:
        length = RING_C * min(int(n), 10) / 10
        glow = " filter='url(#g)'" if good else ""
        arc = (f"<circle cx='64' cy='64' r='{RING_R}' fill='none' stroke='{colour}' stroke-width='{RING_W}' "
               f"stroke-linecap='round' stroke-dasharray='{length:.1f} {RING_C:.1f}' transform='rotate(-90 64 64)'"
               f"{glow}/>")
    defs = (f"<defs><filter id='g' x='-30%' y='-30%' width='160%' height='160%'><feDropShadow dx='0' dy='0' "
            f"stdDeviation='2.5' flood-color='{S.GOOD}' flood-opacity='0.55'/></filter></defs>")
    return _img("<svg xmlns='http://www.w3.org/2000/svg' width='128' height='128' viewBox='0 0 128 128'>" + defs
                + f"<circle cx='64' cy='64' r='{RING_R}' fill='none' stroke='{S.TRACK}' stroke-width='{RING_W}'/>"
                + arc + "</svg>")


def call(r: dict) -> str:
    """The call (SURFACE_HERO): the ring with the gain in its centre, "THE CALL", step 11d's line, "7 of 10 runs come
    out ahead" (the count in good when the call passes), and "Below the margin, so hold." on a hold."""
    good = "good" if r["passes"] else ""
    ahead = ""
    if r["ahead"]:
        ahead = f"<p class='wl-ahead'><strong class='{good}'>{escape(r['ahead'])}</strong> runs come out ahead</p>"
    below = _p(r["below"], "wl-below")
    return (f"<section class='hero wl-call' aria-label='The call'>"
            f"<div class='wl-ring' role='img' aria-label='{escape(r['alt'])}'><img src='{ring_svg(r['n'], r['passes'])}'"
            f" alt='' width='128' height='128'><div class='wl-centre'><span class='wl-gain {good}'>"
            f"{escape(r['centre'])}</span><span class='wl-sub'>{escape(r['sub'])}</span></div></div>"
            f"<div class='wl-words'><p class='wl-lbl'>THE CALL</p><p class='wl-head'>{escape(r['headline'])}</p>"
            f"{ahead}{below}</div></section>")


def notes(lines: list[str]) -> str:
    """Rule 8's notes (stale data, low confidence): amber, under the call."""
    return "".join(f"<p class='note prov wl-note'>{escape(x)}</p>" for x in lines)


# ---------- 3. the move cards ----------

def move_card(m: dict, span: str) -> str:
    gain = "good" if m["gain"] > 0 else "bad"
    return (f"<article class='wl-card' aria-label='Buy {escape(m['name'])}'>"
            f"<div class='wl-ctop'><span class='wl-buy'>BUY</span><span class='wl-cgain {gain}'>"
            f"{escape(W.signed(m['gain']))}</span></div>"
            f"<div class='wl-who'><span class='wl-ini' aria-hidden='true'>{escape(m['initials'])}</span>"
            f"<div class='wl-nm'><span class='wl-name'>{PR.link(m['player_id'], m['name'], 'week')}</span>"
            f"<span class='wl-pos'>{escape(m['position'])} · {escape(m['fixture'])}</span></div></div>"
            f"<div class='wl-big'><b>{PV.points(m['points'])}</b><span>pts {escape(span)}</span></div>"
            f"<p class='wl-for'>for {PR.link(m['out_id'], m['out'], 'week')} {PV.points(m['out_points'])}</p></article>")


def cards(c: dict) -> str:
    """Two cards side by side; a Wildcard or Free Hit (and a chip) one card across both columns."""
    out = [move_card(m, c["span"]) for m in c["moves"]]
    for key in ("squad", "chip"):
        x = c[key]
        if x is not None:
            cls = "wl-buy" if key == "squad" else "wl-chip"
            out.append(f"<article class='wl-card wide'><div class='wl-ctop'><span class='{cls}'>{escape(x['tag'])}"
                       f"</span></div><p class='wl-line'>{escape(x['line'])}</p></article>")
    return f"<section class='wl-cards' aria-label='This week'>{''.join(out)}</section>" if out else ""


# ---------- 4. the three status rows ----------

def status(rows: list[dict], title: str = "WHAT'S BEHIND IT") -> str:
    out = "".join(f"<div class='wl-srow'><div class='wl-st'><span class='wl-stitle'>{escape(r['title'])}</span>"
                  f"<span class='wl-sline'>{escape(r['line'])}</span></div>{word(r['word'])}</div>" for r in rows)
    return (f"<section class='wl-status' aria-label='{escape(title.capitalize())}'><p class='wl-lbl'>{escape(title)}"
            f"</p><div class='wl-rows'>{out}</div></section>")


def team_head(text: str) -> str:
    """"YOUR TEAM" and, at the right, "4-4-2 · after the moves". The segment control follows (Streamlit's)."""
    return (f"<div class='wl-thead'><p class='wl-lbl'>YOUR TEAM</p><span class='wl-tsub'>{escape(text)}</span></div>")


def top(p: str, call_html: str, note_html: str, cards_html: str, status_html: str, head: str) -> str:
    return wrap(p + call_html + note_html + cards_html + status_html + head)


def message(text: str, r18: list[str] | None = None, p: str = "") -> str:
    """A plain card with one message, under the pill; with a squad, R18's two lines too."""
    lines = "".join(f"<p>{escape(x)}</p>" for x in (r18 or []))
    r18_html = f"<div class='wl-r18 in'>{lines}</div>" if lines else ""
    return wrap(p + f"<div class='card k-plain'><p class='pnote' style='margin:0'>{escape(text)}</p>{r18_html}</div>")


# ---------- 5. your team ----------

KEYS = {
    "forecast": ("<span><i class='k rng'></i>floor → ceiling</span><span><i class='k xdot'></i>expected</span>"),
    "result": ("<span><i class='k rng'></i>floor → ceiling</span><span><i class='k xdot'></i>expected</span>"
               "<span><i class='k dia'></i>scored</span>"),
    "season": "<span><i class='k xdot'></i>expected</span><span><i class='k dia'></i>scored</span>",
}


def _mark(cls: str, x: float, lo: float, hi: float) -> str:
    return f"<i class='{cls}' style='left:{pct(x, lo, hi):.1f}%'></i>"


def _line(a: float, b: float, lo: float, hi: float, up: bool) -> str:
    x, y = pct(min(a, b), lo, hi), pct(max(a, b), lo, hi)
    if y - x <= 0.5:
        return ""
    return f"<i class='ln {'up' if up else 'dn'}' style='left:{x:.1f}%;width:{y - x:.1f}%'></i>"


def _range(low, high, lo: float, hi: float) -> str:
    if low is None:
        return ""
    a, b = pct(low, lo, hi), pct(high, lo, hi)
    return f"<i class='rg' style='left:{a:.1f}%;width:{max(b - a, 1.0):.1f}%'></i>"


def _tags(r: dict) -> str:
    """C and IN (the design: the name with the C and IN tags), and FPL's flag ("75%") when he has one."""
    out = "".join(f"<span class='wl-tag {t.lower()}'>{t}</span>" for t in r["tags"] if t in ("C", "IN"))
    if r.get("flag"):
        out += f"<span class='wl-tag fl'>{escape(r['flag'])}</span>"
    return out


def trow(r: dict, marks: str, number: str, label: str, sub: str) -> str:
    sub_html = f"<span class='wl-tnote'>{escape(sub)}</span>" if sub else ""
    return (f"<div class='wl-tr'><div class='wl-tn'><span class='wl-tname'>{PR.link(r['player_id'], r['name'], 'week')}"
            f"{_tags(r)}</span>{sub_html}</div><div class='lb' role='img' aria-label='{escape(label)}'>{marks}</div>"
            f"<b>{number}</b></div>")


def forecast_rows(v: dict) -> str:
    lo, hi = v["bottom"], v["top"]
    out = []
    for r in v["rows"]:
        marks = _range(r["low"], r["high"], lo, hi) + _mark("xd", r["expected"], lo, hi)
        label = f"{r['name']}: expected {PV.points(r['expected'])}"
        if r["low"] is not None:
            label += f", floor {PV.points(r['low'], 0)}, ceiling {PV.points(r['high'], 0)}"
        out.append(trow(r, marks, PV.points(r["expected"]), label, WL.note(r, "forecast")))
    return "".join(out)


def result_rows(v: dict) -> str:
    lo, hi = v["bottom"], v["top"]
    out = []
    for r in v["rows"]:
        marks = _range(r["low"], r["high"], lo, hi)
        label = f"{r['name']}: scored {r['scored']}"
        if r["expected"] is not None:
            if r["done"]:
                marks += _line(r["expected"], r["scored"], lo, hi, r["scored"] > r["expected"])
            marks += _mark("xd", r["expected"], lo, hi)
            label += f", expected {PV.points(r['expected'])}"
        started = r["state"] not in (L.NO_MATCH, L.NOT_STARTED)
        if started:
            marks += _mark("sd" + (" h" if r["scored"] >= 6 else ""), r["scored"], lo, hi)
        else:
            label = f"{r['name']}: {r['state']}" + (f", expected {PV.points(r['expected'])}"
                                                    if r["expected"] is not None else "")
        number = (f"<span class='{'good' if r['scored'] >= 6 else ''}'>{r['scored']}</span>" if started else "–")
        out.append(trow(r, marks, number, label, WL.note(r, "result")))
    return "".join(out)


def season_rows(v: dict) -> str:
    lo, hi = v["bottom"], v["top"]
    out = []
    for r in v["rows"]:
        marks = ""
        if r["counted"]:
            marks = (_line(r["expected"], r["scored"], lo, hi, r["gap"] > 0) + _mark("xd", r["expected"], lo, hi)
                     + _mark("sd", r["scored"], lo, hi))
        label = f"{r['name']}: {PV.points(r['scored'], 0)} scored, {PV.points(r['expected'], 0)} expected"
        gap = W.signed(r["gap"], 0) if r["counted"] else "–"
        tone = "good" if round(r["gap"]) > 0 else "bad" if round(r["gap"]) < 0 else ""
        out.append(trow(r, marks, f"<span class='{tone}'>{escape(gap)}</span>", label, WL.note(r, "season")))
    return "".join(out)


ROWS = {"forecast": forecast_rows, "result": result_rows, "season": season_rows}


def team(v: dict, view: str, line: dict, small: list[str]) -> str:
    """The key, the 11 rows on one scale (each row's number is its value), the view's line ("Expected, captain counted twice 51.0")
    and its small lines (the projection's source; R4 on Season)."""
    if v.get("loading"):
        text = PV.LOADING if view == "season" else "This gameweek's results are not read yet."
        return wrap(f"<p class='pnote muted'>{escape(text)}</p>")
    key = f"<div class='skey wl-key'>{KEYS[view]}</div>"
    value = (f"<b class='wl-tval {TONES[line['tone']]}'>{escape(line['value'])}</b>" if line["value"] else "")
    total = (f"<div class='wl-total'><span>{escape(line['label'])}</span>{value}</div>" if line["label"] else "")
    lines = "".join(_p(x, "wl-small") for x in small)
    return wrap(f"{key}<div class='wl-trows'>{ROWS[view](v)}</div>{total}{lines}")


def r18(lines: list[str]) -> str:
    """Risk R18's two lines, under the Advanced metrics row (every case with a squad)."""
    return "<div class='wl-r18'>" + "".join(f"<p>{escape(x)}</p>" for x in lines) + "</div>"


def advanced(row_html: str, lines: list[str]) -> str:
    """The Advanced metrics row ("· the call: 10 runs"), then R18's two lines. Shown in the page's nav box: a tap opens
    the screen with no reload."""
    return f"<div class='pp wl'>{row_html}{r18(lines)}</div>"


def small_print(lines: list[str]) -> str:
    return wrap("".join(_p(x, "pnote muted small") for x in lines if x))


# ---------- 7. The call: 10 runs (Advanced) ----------

PLOT_H, TOP_PAD, BOTTOM_PAD = 160, 8, 22  # px: the runs' plot (picture 14), room for the values under the bars


def runs_plot(r: dict) -> str:
    """Ten bars from worst to best (picture 14): good above 0, bad at 0 or below, each with its value; the zero line,
    the dashed average with its label, "worst run" and "best run" under the ends. HTML boxes, no svg."""
    v = r["values"]
    hi = max(max(v), r["average"], 0.0)
    lo = min(min(v), r["average"], 0.0)
    per = (PLOT_H - TOP_PAD - BOTTOM_PAD) / (hi - lo) if hi > lo else 1.0
    zero = TOP_PAD + hi * per
    bars = []
    for x in v:
        size = abs(x) * per
        if x > 0:
            bar = f"<i class='cr-bar up' style='top:{zero - size:.1f}px;height:{size:.1f}px'></i>"
            lbl = f"<span class='cr-val good' style='top:{zero - size - 16:.1f}px'>{escape(W.signed(x, 0))}</span>"
        else:
            size = max(size, 2.0)
            bar = f"<i class='cr-bar dn' style='top:{zero:.1f}px;height:{size:.1f}px'></i>"
            lbl = f"<span class='cr-val bad' style='top:{zero + size + 2:.1f}px'>{escape(W.signed(x, 0))}</span>"
        bars.append(f"<div class='cr-col'>{bar}{lbl}</div>")
    avg_y = zero - r["average"] * per
    label_y = max(avg_y - 16, -18.0)  # the plot's margin above holds a label near the top
    return (f"<div class='cr-plot' role='img' aria-label='{escape(r['alt'])}' style='height:{PLOT_H}px'>"
            f"<i class='cr-zero' style='top:{zero:.1f}px' aria-hidden='true'></i>"
            f"<i class='cr-avg' style='top:{avg_y:.1f}px' aria-hidden='true'></i>"
            f"<span class='cr-avgl' style='top:{label_y:.1f}px' aria-hidden='true'>average "
            f"{escape(W.signed(r['average']))}</span><div class='cr-cols'>{''.join(bars)}</div></div>"
            "<div class='cr-ends' aria-hidden='true'><span>worst run</span><span>best run</span></div>")


def runs_card(r: dict | None, hero: bool = True) -> str:
    """"7 of 10" (good when the call passes), "runs come out ahead"; the average gain at the right; the plot; the
    sentence from the runs."""
    if r is None:
        return ""
    good = "good" if r["passes"] and r["n"] else ""
    title = _p(r["title"], "cr-title")
    return (f"<section class='{'hero' if hero else 'card k-plain'} cr-runs' aria-label='The runs'>{title}"
            f"<div class='cr-top'><div><p class='cr-n {good}'>{r['n']} of 10</p><p class='cr-sub'>runs come out ahead"
            f"</p></div><div class='cr-right'><p class='cr-avgn'>{escape(W.signed(r['average']))}</p>"
            f"<p class='cr-sub'>points on average</p></div></div>{runs_plot(r)}"
            f"<p class='cr-sent'>{escape(r['sentence'])}</p></section>")


def margin(title: str, rows: list[dict], lines: list[str]) -> str:
    """WHY IT PASSED: one row per margin rule of config/optimizer.json, then R18's two lines."""
    out = []
    for r in rows:
        value = r.get("value") or ""
        tone = "good" if r["word"] == "Passed" and value else ""
        val = f" <span class='{tone}'>{escape(value)}</span>" if value else ""
        out.append(f"<div class='wl-srow cr-mrow'><div class='wl-st'><span class='wl-stitle'>{escape(r['title'])}{val}"
                   f"</span><span class='wl-sline'>{escape(r['line'])}</span></div>{word(r['word'])}</div>")
    return (f"<section class='cr-sec' aria-label='{escape(title.capitalize())}'><p class='wl-lbl'>{escape(title)}</p>"
            f"<div class='wl-rows'>{''.join(out)}</div>{r18(lines)}</section>")


def split(s: dict | None, hot: str) -> str:
    """WHERE THE +22 COMES FROM: one bar split by size (each swap in good, the rest in Violet; a part below 0 in bad),
    then a row each; then step 11d's running-hot sentence."""
    if s is None:
        return _p(hot, "cr-hot") if hot else ""
    whole = sum(abs(p["value"]) for p in s["parts"]) or 1.0
    segs, rows = [], []
    for p in s["parts"]:
        kind = "rest" if p["kind"] == "rest" else ("up" if p["value"] >= 0 else "dn")
        w = 100.0 * abs(p["value"]) / whole
        if w > 0:
            segs.append(f"<i class='cr-seg {kind}' style='width:{w:.1f}%'></i>")
        rows.append(f"<div class='cr-prow'><i class='cr-key {kind}' aria-hidden='true'></i><span>{escape(p['label'])}"
                    f"</span><b>{escape(W.signed(p['value']))}</b></div>")
    return (f"<section class='cr-sec' aria-label='Where the gain comes from'><p class='wl-lbl'>{escape(s['title'])}</p>"
            f"<div class='cr-split' role='img' aria-label='{escape(s['alt'])}'>{''.join(segs)}</div>"
            f"<div class='cr-parts'>{''.join(rows)}</div>{_p(hot, 'cr-hot')}</section>")


def captain(c: dict | None) -> str:
    """CAPTAIN: "Haaland 4.9 or Silva 4.8" and the word; ten tiles, N filled with the captain's letter, the rest open
    with the vice's; the sentence."""
    if c is None:
        return ""
    ci, vi = c["letters"]
    tiles = "".join(f"<span class='cr-t{' on' if i < c['n'] else ''}'>{escape(ci if i < c['n'] else vi)}</span>"
                    for i in range(10))
    cx = "" if c["captain_xpts"] is None else f" <span class='muted'>{PV.points(c['captain_xpts'])}</span>"
    vx = "" if c["vice_xpts"] is None else f" <span class='muted'>{PV.points(c['vice_xpts'])}</span>"
    return (f"<section class='cr-sec' aria-label='Captain'><p class='wl-lbl'>CAPTAIN</p><div class='cr-chead'>"
            f"<span class='cr-cn'>{PR.link(c['captain_id'], c['captain'], 'week')}{cx} or "
            f"{PR.link(c['vice_id'], c['vice'], 'week')}{vx}</span>{word(c['word'])}</div>"
            f"<div class='cr-tiles' role='img' aria-label='{escape(c['sentence'])}'>{tiles}</div>"
            f"{_p(c['sentence'], 'cr-small')}</section>")


def call_screen(d: dict) -> str:
    """The call: 10 runs (picture 14), under its frame (advanced.frame: the label, the title, the lead line)."""
    return wrap(runs_card(d["runs"]) + runs_card(d["chip_runs"], hero=False)
                + margin(d["margin_title"], d["margin"], d["r18"]) + split(d["split"], d["hot"])
                + captain(d["captain"]))
