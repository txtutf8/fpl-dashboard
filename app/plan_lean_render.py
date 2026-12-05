"""Step 11.1g: the HTML of Plan (lean) and of the Advanced screen "Squad lanes". Pure functions: plan_lean's dicts in,
HTML text out. No Streamlit here. Every text from the data (names, FPL's words) is escaped.

The pictures: docs/design/lean-electric/06-plan, 21-advanced-squad-lanes and 22-advanced-squad-lanes-swiped. Their
sizes and spacing are in PLAN_LEAN_CSS (app/style.py); every colour is a name of app/style.py. The ring is Week's SVG
image (st.html keeps no inline svg). Every drawing has its words for a screen reader: a row's words, a bar's words, a
place's left cell, a week's free moves.
The swipe: the weeks of Squad lanes scroll sideways inside their own box (role region, a tab stop), with snap points on
the week headers. The names stick to the box's left edge while the weeks move (position: sticky on the name, overflow:
clip on the bar). The left column and the group labels sit outside the box, so they stay. The page itself stays 390 px
wide. No script.
"""

from __future__ import annotations

from html import escape

from . import player_render as PR
from . import player_view as PV
from . import plan_lean as PL
from . import render as R
from . import week_lean_render as WLR
from . import week_view as W

pct = PR.pct


def _p(text: str, cls: str) -> str:
    return f"<p class='{cls}'>{escape(text)}</p>" if text else ""


def wrap(html: str) -> str:
    """Plan lean's frame: Week lean's fonts and ring (.wl), Plan's own rules (.pn)."""
    return f"<div class='pp wl pn'>{html}</div>"


# ---------- Plan: 1. the ring ----------

def hero(h: dict, top: str = "") -> str:
    """THE NEXT 6 WEEKS (SURFACE_HERO): the ring (Week's SVG image, filled to N of 10; good when the plan passes the
    margin, else Faint), the gain in its centre, "10 moves. No hits.", "8 of 10 runs come out ahead". Then step 11f's
    status lines. top: the model team's line above ("Plan for GW14, fixed at the deadline …")."""
    good = "good" if h["passes"] else ""
    gain_cls = "good" if h["good"] else ""
    ahead = ""
    if h["ahead"]:
        ahead = f"<p class='wl-ahead'><strong class='{good}'>{escape(h['ahead'])}</strong> runs come out ahead</p>"
    head = "".join(f"<span>{escape(x)}</span>" for x in h["headline"])
    lines = "".join(_p(x, "pn-note") for x in h["lines"])
    return wrap(_p(top, "pn-top")
                + f"<section class='hero wl-call pn-hero' aria-label='{escape(h['title'].capitalize())}'>"
                f"<div class='wl-ring' role='img' aria-label='{escape(h['alt'])}'><img src='{WLR.ring_svg(h['n'], h['passes'])}'"
                f" alt='' width='128' height='128'><div class='wl-centre'><span class='wl-gain {gain_cls}'>"
                f"{escape(h['centre'])}</span><span class='wl-sub'>{escape(h['sub'])}</span></div></div>"
                f"<div class='wl-words'><p class='wl-lbl'>{escape(h['title'])}</p><p class='pn-head'>{head}</p>"
                f"{ahead}</div></section>" + lines)


# ---------- Plan: 2. one row per gameweek ----------

def move_chip(m: dict, fixed: bool) -> str:
    """"EVA → HAA": the codes; in the fixed week the player who comes in is in VIOLET. The full names are in the row's
    words and in each code's title."""
    cls = "i fx" if fixed else "i"
    return (f"<span class='pn-mc'><span class='o' title='{escape(m['out_name'])}'>{escape(m['out'])}</span>"
            f"<span class='ar'>→</span><span class='{cls}' title='{escape(m['in_name'])}'>{escape(m['in'])}</span>"
            "</span>")


def row(r: dict) -> str:
    """One gameweek: GW14 large and "5 free" under it; the chip's pill, the moves, the hit ("−4" in bad); the captain
    at the right (a C badge over his code). The fixed week is a box with a Violet edge."""
    parts = []
    if r["chip"]:
        parts.append(f"<span class='pn-tag'>{escape(r['chip'])}</span>")
    parts += [move_chip(m, r["fixed"]) for m in r["moves"]]
    if not r["moves"]:
        parts.append("<span class='pn-none'>no moves</span>")
    if r["hit"]:
        parts.append(f"<span class='pn-hit'>−{r['hit']}</span>")
    cap = (f"<span class='pn-c'>C</span><b title='{escape(r['captain_name'])}'>{escape(r['captain'])}</b>"
           if r["captain_name"] else "<b>–</b>")
    return (f"<div class='pn-row{' fx' if r['fixed'] else ''}'><span class='sr'>{escape(PL.row_words(r))}</span>"
            f"<div class='pn-gw' aria-hidden='true'><b>GW{r['gameweek']}</b><span>{escape(r['free_text'])}</span></div>"
            f"<div class='pn-mv' aria-hidden='true'>{''.join(parts)}</div>"
            f"<div class='pn-cap' aria-hidden='true'>{cap}</div></div>")


def rows(v: dict, fixed: str) -> str:
    """The rows, then "Only GW14 is fixed. The rest is redrawn after every update." (and a plan longer than the rows)."""
    body = "".join(row(r) for r in v["rows"])
    cut = ""
    if v["cut"]:
        cut = _p(f"The plan runs to GW{v['last']}; the rows show its first {len(v['rows'])} gameweeks.", "pn-fixed")
    return wrap(f"<section class='pn-rows' aria-label='The plan, week by week'>{body}</section>"
                + _p(fixed, "pn-fixed") + cut)


def advanced(row_html: str, r18: list[str] | None) -> str:
    """The Advanced metrics row ("· squad lanes"), then R18's two lines with your team (Week lean's look)."""
    return WLR.advanced(row_html, r18 or []) if r18 else f"<div class='pp wl'>{row_html}</div>"


def small_print(lines: list[str]) -> str:
    """The small print: your team's chip line and settings line; the model team's move line, chip line, detail line
    and rule line (step 11f)."""
    return wrap("".join(_p(x, "pnote muted small") for x in lines if x))


def message(text: str, r18: list[str] | None = None) -> str:
    """A plain card with one message (no advice, FPL did not answer, no model team file); with a squad, R18's lines."""
    return WLR.message(text, r18)


# ---------- Squad lanes: the tiles and the runs ----------

def tiles(ts: list[dict]) -> str:
    """Four tiles (picture 21): "+32.9 vs holding", the moves, the hits, "8/10 runs ahead"."""
    out = "".join(f"<div class='sl-tile'><b class='{t['tone']}'>{escape(t['value'])}</b><span>{escape(t['label'])}"
                  "</span></div>" for t in ts)
    return f"<div class='sl-tiles'>{out}</div>"


def strip(r: dict | None) -> str:
    """The whole plan's 10 runs as a strip of bars from 0 (Forecast decision 10; step 11f's drawing): good above 0, bad
    at 0 or below, the average dashed, on one scale (printed under it). The words say N; the good bars are N."""
    if r is None:
        return ""
    lo, hi = r["low"], r["high"]
    zero = pct(0, lo, hi)
    bars = []
    for v in r["values"]:
        a, b = pct(min(0.0, v), lo, hi), pct(max(0.0, v), lo, hi)
        if b - a < 2.0:  # a run at 0 shows as a short bad mark under the line
            a = b - 2.0 if v <= 0 else a
            b = a + 2.0
        bars.append(f"<div class='rc'><i class='{'up' if v > 0 else 'dn'}' style='bottom:{a:.1f}%;"
                    f"height:{b - a:.1f}%'></i></div>")
    label = (f"{r['n']} of 10 runs come out ahead. Average {W.signed(r['average'])} points. "
             f"Scale {PV.points(lo, 0)} to {PV.points(hi, 0)}.")
    key = ("<div class='skey'><span><i class='k rk up'></i>ahead</span><span><i class='k rk dn'></i>behind</span>"
           "<span><i class='k avg'></i>average</span></div>")
    return (f"{key}<div class='rstrip' role='img' aria-label='{escape(label)}'>"
            f"<i class='rz' style='bottom:{zero:.1f}%'></i>"
            f"<i class='ra' style='bottom:{pct(r['average'], lo, hi):.1f}%'></i>{''.join(bars)}</div>"
            f"<p class='pnote muted rsc'>Scale: {escape(PV.points(lo, 0))} to {escape(PV.points(hi, 0))} points, "
            "one bar per run, 0 marked.</p>")


def count_tiles(n: int) -> str:
    """A file saved before step 11a: "better in N of 10" as step 5.2's ten tiles (N good), with no values."""
    n = max(0, min(10, int(n)))
    return (R.better_dots(f"better in {n} of 10")
            + "<p class='pnote muted'>Saved before step 11a: the count only, no values for the runs.</p>")


RUNS_TITLE = "The whole plan's 10 runs"


def runs_fold(h: dict) -> str:
    """The whole plan's 10 runs (step 11f's bars) as a fold-out under the tiles, closed. A file saved before step 11a:
    the count only (ten tiles). No count: nothing."""
    if h["runs"] is not None:
        body = (_p(f"{h['runs']['n']} of 10 runs come out ahead. Each bar is one run: the points the whole plan wins or "
                   "loses against holding every week.", "pnote") + strip(h["runs"]))
    elif h["count_only"]:
        body = count_tiles(h["n"])
    else:
        return ""
    return (f"<details class='fold sl-runs'><summary>{escape(RUNS_TITLE)}</summary><div class='fbody'>{body}</div>"
            "</details>")


def top(ts: list[dict], h: dict, notes: list[str]) -> str:
    """Squad lanes under the switch: the tiles, the runs' fold-out, the model team's lines (when the plan was fixed, a
    missed deadline)."""
    return wrap(tiles(ts) + runs_fold(h) + "".join(_p(x, "pn-note") for x in notes))


# ---------- Squad lanes: the lanes card ----------

def _pc(x: float) -> str:
    return f"{x:.3f}%"


def bar(b: dict, n: int) -> str:
    """One player's stay: placed by its weeks (one column = 100/n %), his name once (sticky), "for Ajer" after the
    name of this week's arrival, a Violet line along the bottom in each week he is captain, a fade where it ends."""
    size = b["end"] - b["start"] + 1
    cls = f"sl-bar {b['kind']}" + (" ends" if b["ends"] else "") + (" c" if b["captain"] else "") \
        + (" hid" if b["hidden"] else "")
    name = escape(b["name"])
    if b["out"]:
        name += f" <span class='for'>for {escape(b['out'])}</span>"
    caps = "".join(f"<i class='sl-cap' aria-hidden='true' style='left:calc({_pc(100 * j / size)} + 5px);"
                   f"width:calc({_pc(100 / size)} - 10px)'></i>" for j in b["captain"])
    return (f"<div class='{cls}' style='left:calc({_pc(100 * b['start'] / n)} + 1.5px);"
            f"width:calc({_pc(100 * size / n)} - 3px)' title='{escape(b['name'])}'>"
            f"<span class='sl-nm' aria-hidden='true'>{name}</span><span class='sr'>{escape(b['words'])}</span>{caps}</div>")


def left(lane: dict) -> str:
    """The left cell: the projection, ▲ or ▼, the points in a box (good edge at 6+, dashed on the bench)."""
    c = lane["left"]
    if c is None:
        return "<div class='sl-lp'></div>"
    arrow = {PL.UP: "<span class='a up'>▲</span>", PL.DOWN: "<span class='a dn'>▼</span>", "": "<span class='a'></span>"}
    box = "sl-bx" + (" h" if c["haul"] else "") + (" b" if c["bench"] else "")
    pts = "–" if c["points"] is None else str(c["points"])
    words = f"{lane['name']}'s place. {c['words']}."
    return (f"<div class='sl-lp' role='img' aria-label='{escape(words)}'><span class='p'>{escape(c['proj_text'])}"
            f"</span>{arrow[c['arrow']]}<span class='{box}'>{escape(pts)}</span></div>")


def free_cell(f: dict) -> str:
    dots = "".join(f"<i class='{'on' if d else ''}'></i>" for d in f["dots"])
    chip = f"<span class='sl-chip'>{escape(f['chip'])}</span>" if f["chip"] else ""
    top_line = f"<span class='sl-dots'>{dots}{chip}</span>" if dots or chip else ""
    hit = f" <b class='sl-hit'>−{f['hit']}</b>" if f["hit"] else ""
    return (f"<div class='sl-fc' role='img' aria-label='{escape(f['words'])}'>{top_line}"
            f"<span class='t'>{escape(f['text'])}{hit}</span></div>")


def lanes(v: dict) -> str:
    """The lanes card (pictures 21 and 22): the swipe hint; the left column (GW13 proj · pts, the group labels, one
    cell per place, "free moves"); the weeks in their own sideways box: the headers (GW14 · fixed in Violet fill, its
    column tinted; later weeks dashed), one lane per place with its bars, the free moves; the fade at the right edge."""
    n = len(v["columns"])
    p = v["played"]
    if p is not None:
        word = "so far" if p["live"] else "pts"
        head = f"<div class='sl-lh'>GW{p['gameweek']}<br>proj · {word}</div>"
    else:
        head = "<div class='sl-lh'></div>"
    lcol, lanes_html = [head], []
    for g in v["groups"]:
        lcol.append(f"<div class='sl-gl'>{escape(g['position'])}</div>")
        lanes_html.append("<div class='sl-gap' aria-hidden='true'></div>")
        for lane in g["lanes"]:
            lcol.append(left(lane) if p is not None else "<div class='sl-lp'></div>")
            label = f"{lane['name']}'s place, {g['position']}"
            lanes_html.append(f"<div class='sl-lane' role='group' aria-label='{escape(label)}'>"
                              f"{''.join(bar(b, n) for b in lane['bars'])}</div>")
    lcol.append("<div class='sl-fl'>free<br>moves</div>")
    heads = []
    for c in v["columns"]:
        if c["fixed"]:
            heads.append(f"<span class='sl-h fx'>GW{c['gameweek']} · fixed</span>")
        else:
            heads.append(f"<span class='sl-h'>GW{c['gameweek']}</span>")
    tint = "<div class='sl-tint' aria-hidden='true'></div>" if v["columns"] and v["columns"][0]["fixed"] else ""
    free = "".join(free_cell(f) for f in v["free"])
    first, last = (v["columns"][0]["gameweek"], v["columns"][-1]["gameweek"]) if v["columns"] else (0, 0)
    region = f"Squad lanes, GW{first} to GW{last}. Scroll sideways for later weeks."
    hint = (f"<p class='sl-hint'>{escape(v['hint'])} <span aria-hidden='true'>›</span></p>" if v["hint"] else "")
    return (f"<section class='sl-card' aria-label='Squad lanes'>{hint}"
            f"<div class='sl-grid{'' if p is not None else ' nol'}' style='--n:{n}'>"
            f"<div class='sl-left'>{''.join(lcol)}</div>"
            f"<div class='sl-wrap'><div class='sl-scroll' role='region' aria-label='{escape(region)}' tabindex='0'>"
            f"<div class='sl-in'>{tint}<div class='sl-heads' aria-hidden='true'>{''.join(heads)}</div>"
            f"{''.join(lanes_html)}<div class='sl-free'>{free}</div></div></div>"
            "<div class='sl-fade' aria-hidden='true'></div></div></div></section>")


KEY_MARKS = {"now": "<i class='k sk now'></i>", "planned": "<i class='k sk planned'></i>",
             "today": "<i class='k sk today'></i>", "ends": "<i class='k sk ends'></i>", "cap": "<i class='k sk cap'></i>",
             "dots": "<i class='k sd on'></i><i class='k sd'></i>"}


def key(items: list[tuple[str, str]]) -> str:
    out = "".join(f"<span>{KEY_MARKS[k]}{escape(w)}</span>" for k, w in items)
    return f"<div class='sl-key' aria-hidden='true'>{out}</div>"


def under(items: list[tuple[str, str]], line: str, lines: list[str], chip_lines: list[str],
          r18: list[str] | None) -> str:
    """Under the card: the key, the line about the left column and the fixed week (picture 21); step 11f's sentence,
    the moves in full names, step 6b.1's chip lines; R18's two lines (your team)."""
    body = key(items) + _p(line, "sl-line") + "".join(_p(x, "sl-small") for x in lines)
    body += "".join(_p(x, "sl-small chip") for x in chip_lines)
    if r18:
        body += WLR.r18(r18)
    return wrap(body)


def lanes_screen(v: dict) -> str:
    return wrap(lanes(v))
