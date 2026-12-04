"""Step 11f: the HTML of Plan. Pure functions: plan_view's dicts in, HTML text out. Every text from the data (names,
FPL's words) is escaped.

The drawings follow docs/design.md's visual grammar: the runs (decision 10) as a strip of 10 bars from 0, lime above 0
and magenta at 0 or below, the average dashed; the lanes' cells: lime for an arrival (Ink text), Lime dim after it,
Surface 2 for today's player; the played column outlined, lime edge at 6+, dashed and Muted on the bench. Colour never
carries meaning alone: each cell's label says "arrives", "stays" or "today's player", the key says it in words, and the
headers say "fixed". Every drawing is HTML boxes (st.html keeps no inline svg).
"""

from __future__ import annotations

from html import escape

from . import player_render as PR
from . import player_view as PV
from . import plan_view as V
from . import render as R
from . import week_render as WR

pct = PR.pct
para = WR.para
WORDS = {V.ARRIVE: "arrives", V.AFTER: "stays after arriving", V.STAY: "today's player"}


def wrap(html: str) -> str:
    """Every block of Plan sits in Week's frame (fonts, links, notes, cards)."""
    return f"<div class='pp wkp plp'>{html}</div>"


# ---------- 1. the summary ----------

def strip(r: dict | None) -> str:
    """The 10 runs as a strip of bars from 0 (decision 10): lime above 0, magenta at 0 or below, the average dashed,
    on one scale (printed under it). The words say N; the lime bars are N."""
    if r is None:
        return ""
    lo, hi = r["low"], r["high"]
    zero = pct(0, lo, hi)
    bars = []
    for v in r["values"]:
        a, b = pct(min(0.0, v), lo, hi), pct(max(0.0, v), lo, hi)
        if b - a < 2.0:  # a run at 0 shows as a short magenta mark under the line
            a = b - 2.0 if v <= 0 else a
            b = a + 2.0
        bars.append(f"<div class='rc'><i class='{'up' if v > 0 else 'dn'}' style='bottom:{a:.1f}%;"
                    f"height:{b - a:.1f}%'></i></div>")
    label = (f"{r['n']} of 10 runs come out ahead. Average {WR.W.signed(r['average'])} points. "
             f"Scale {PV.points(lo, 0)} to {PV.points(hi, 0)}.")
    key = ("<div class='skey'><span><i class='k rk up'></i>ahead</span><span><i class='k rk dn'></i>behind</span>"
           "<span><i class='k avg'></i>average</span></div>")
    return (f"{key}<div class='rstrip' role='img' aria-label='{escape(label)}'>"
            f"<i class='rz' style='bottom:{zero:.1f}%'></i>"
            f"<i class='ra' style='bottom:{pct(r['average'], lo, hi):.1f}%'></i>{''.join(bars)}</div>"
            f"<p class='pnote muted rsc'>Scale: {escape(PV.points(lo, 0))} to {escape(PV.points(hi, 0))} points, "
            "one bar per run, 0 marked.</p>")


def count_tiles(n: int) -> str:
    """A file saved before step 11a: "better in N of 10" as step 5.2's ten tiles (N lime), with no values."""
    n = max(0, min(10, int(n)))
    return (R.better_dots(f"better in {n} of 10")
            + "<p class='pnote muted'>Saved before step 11a: the count only, no values for the runs.</p>")


def summary(s: dict, top: str = "", r18: list[str] | None = None) -> str:
    """"THE NEXT 6 GAMEWEEKS": the gain large (lime above 0), "points over holding every week", "ahead in N of 10
    runs", the strip (or the count only), the status lines, "Only GWnn is fixed." top: a line above (the model team's
    "Plan for GW14, fixed at the deadline …"). r18: risk R18's two lines (your team)."""
    parts = [para(top)] if top else []
    if s["gain"] is None:
        parts.append(para("No plan gain in this file.", "pnote muted"))
    else:
        tone = "good" if s["gain"] > 0 else ""
        parts.append(f"<div class='wbig'><b class='{tone}'>{escape(WR.W.signed(s['gain']))}</b>"
                     f"<span>{escape(V.gain_words(s))}</span></div>")
    ahead = V.ahead_words(s)
    if ahead:
        parts.append(f"<p class='pnote ahead'><b>{escape(ahead)}</b></p>")
    if s["runs"] is not None:
        parts.append(strip(s["runs"]))
    elif s["count_only"]:
        parts.append(count_tiles(s["better_in"]))
    parts += [para(x, "pnote muted") for x in s["lines"]]
    if s["fixed"]:
        parts.append(para(s["fixed"]))
    if r18:
        parts.append(WR.r18(r18))
    return wrap(WR.card("".join(parts), s["title"], cls="psum"))


# ---------- 2. the lanes, 3. the rows under them ----------

def _played_head(p: dict | None) -> str:
    if p is None:
        return ""
    word = "so far" if p["live"] else "scored"
    return f"<div class='lh pl' role='columnheader'>GW{p['gameweek']}<span>{word}</span></div>"


def _played_cell(c: dict | None, gw: int) -> str:
    if c is None:
        return "<div class='lc pl b' role='cell' aria-label='No result'>–</div>"
    pts = "–" if c["points"] is None else str(c["points"])
    cls = "lc pl" + (" h" if c["haul"] else "") + (" b" if c["bench"] else "")
    words = (f"GW{gw}: " + ("no points yet" if c["points"] is None else f"{c['points']} points")
             + (", not in the 11" if c["bench"] else ""))
    return f"<div class='{cls}' role='cell' aria-label='{escape(words)}'>{escape(pts)}</div>"


def _cell(c: dict, gw: int) -> str:
    cls = f"lc {c['kind']}" + (" hid" if c["hidden"] else "")
    words = f"GW{gw}: {c['name']}, {WORDS[c['kind']]}" + (", hidden by FPL" if c["hidden"] else "")
    return (f"<div class='{cls}' role='cell' title='{escape(c['name'])}' aria-label='{escape(words)}'>"
            f"{escape(c['code'])}</div>")


def _value(row: dict, k: int, gw: int) -> str:
    v = row["values"][k]
    kind = row["kind"]
    if kind == "captain":
        return (f"<div class='lv cap' role='cell' aria-label='GW{gw} captain: {escape(row['words'][k])}'>"
                f"{escape(str(v))}</div>")
    if kind == "hit":
        inner = f"<span class='hit'>−{v}</span>" if v else ""
        return f"<div class='lv' role='cell' aria-label='GW{gw}: {'hit −' + str(v) if v else 'no hit'}'>{inner}</div>"
    if kind == "chip":
        inner = (f"<span class='chip' aria-hidden='true'>{escape(v)}</span><span class='sr'>{escape(row['words'][k])}"
                 "</span>") if v else ""
        return f"<div class='lv' role='cell'>{inner}</div>"
    text = "–" if v is None else str(v)
    return f"<div class='lv' role='cell' aria-label='GW{gw} {row['label'].lower()}: {escape(text)}'>{escape(text)}</div>"


KEY = ("<div class='skey'><span><i class='k lk arrive'></i>arrives</span><span><i class='k lk after'></i>stays after "
       "arriving</span><span><i class='k lk stay'></i>today's player</span>{played}</div>")
PLAYED_KEY = "<span><i class='k lk pl'></i>scored: lime edge 6+, dashed on the bench</span>"


def lanes(v: dict, moves: list[str] | None = None, lines: list[str] | None = None, title: str = "Squad lanes",
          note: str = "") -> str:
    """The lanes card: the key, the header (the played column, this gameweek solid, the later weeks dashed), one row per
    squad place in groups, the rows under the lanes, the sentence and the key sentence, the moves in full names, and
    lines (step 6b.1's chip lines, notes). Each row is a grid with the same columns, so nothing scrolls sideways."""
    p = v["played"]
    n = len(v["columns"]) + (1 if p is not None else 0)
    head = ["<div class='lnm' role='columnheader'><span class='sr'>Squad place</span></div>", _played_head(p)]
    for c in v["columns"]:
        if c["fixed"]:
            head.append(f"<div class='lh fx' role='columnheader'>GW{c['gameweek']}<span>fixed</span></div>")
        else:
            head.append(f"<div class='lh cg' role='columnheader'>GW{c['gameweek']}<span class='sr'>, can change"
                        "</span></div>")
    rows = [f"<div class='lrw lhd' role='row'>{''.join(head)}</div>"]
    for g in v["groups"]:
        rows.append(f"<div class='lgp' aria-hidden='true'>{escape(g['position'])}</div>")
        for r in g["rows"]:
            cells = [f"<div class='lnm{' hid' if r['hidden'] else ''}' role='rowheader' title='{escape(r['name'])}'>"
                     f"{escape(r['name'])}<span class='sr'>, {escape(g['position'])}</span></div>"]
            if p is not None:
                cells.append(_played_cell(r["played"], p["gameweek"]))
            cells += [_cell(c, v["columns"][k]["gameweek"]) for k, c in enumerate(r["cells"])]
            rows.append(f"<div class='lrw' role='row'>{''.join(cells)}</div>")
    for j, u in enumerate(v["under"]):
        cells = [f"<div class='lnm lul' role='rowheader'>{escape(u['label'])}</div>"]
        if p is not None:
            cells.append("<div role='cell'></div>")
        cells += [_value(u, k, c["gameweek"]) for k, c in enumerate(v["columns"])]
        rows.append(f"<div class='lrw lun{' first' if j == 0 else ''}' role='row'>{''.join(cells)}</div>")
    grid = (f"<div class='lanes' role='table' aria-label='Squad lanes: one row per squad place, one column per "
            f"gameweek' style='--n:{n}'>{''.join(rows)}</div>")
    key = KEY.format(played=PLAYED_KEY if p is not None else "")
    text = [para(v["sentence"]), para(v["key"])]
    text += [para(x, "pnote muted") for x in moves or []]
    if v["cut"]:
        text.append(para(f"The plan runs to GW{v['last']}; the lanes show its first {len(v['columns'])} gameweeks.",
                         "pnote muted"))
    for x in v["lost"]:
        text.append(para(f"A move names a player who holds no place, so it is not drawn: {x}", "pnote muted"))
    text += [para(x, "pnote chipnote") for x in lines or []]
    foot = ("Solid header: fixed at the deadline. Dashed: planned, can change. A code is the first letters of the "
            "name.")
    if note:
        foot += f" {note}"
    span = f" · {WR.W.span(v['columns'][0]['gameweek'], v['columns'][-1]['gameweek'])}" if v["columns"] else ""
    return wrap(WR.card(key + grid + "".join(text), f"{title}{span}", escape(foot), cls="lanes-card"))


def small_print(lines: list[str]) -> str:
    """The model team's move line and rule line, in small print (decision 1)."""
    body = "".join(para(x, "pnote muted small") for x in lines if x)
    return wrap(f"<div class='psmall'>{body}</div>") if body else ""


def message(text: str, title: str = "Plan", r18: list[str] | None = None) -> str:
    return WR.message(text, r18, title=title).replace("class='pp wkp'", "class='pp wkp plp'", 1)
