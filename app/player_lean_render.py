"""Step 11.1e: the HTML of Player (lean) and of its three Advanced screens. Pure functions: player_lean's dicts in,
HTML text out. No Streamlit here. Every text from the data (names, FPL's news) is escaped.

The pictures: docs/design/lean-electric/04-player, 15-advanced-20-matches, 16-advanced-build-up and
17-advanced-minutes. Their sizes and spacing are in PLAYER_LEAN_CSS (app/style.py); every colour is a name of
app/style.py. The charts are straight lines, bars, dots and tiles: HTML and CSS (no slanted line, so no SVG image).
Every drawing has its words in a role="img" label or in a sentence next to it.
The chips and the search results are plain links that set the address (?section=…&player=<id>): the page shows them
in its nav component, so a tap swaps the player in place (no reload); without the script each link still works.
"""

from __future__ import annotations

from html import escape

from . import player_lean as PL
from . import player_render as PR
from . import player_view as V
from . import style as S

pct = PR.pct
TONES = {PL.GOOD: "good", PL.BAD: "bad", PL.LOOK: "look", PL.MUTED: "muted"}
PLOT = 96  # px: POINTS VS PREDICTION's plot height (picture 04)
BAR_SHARE = 0.72  # Minutes: a chance of 100% fills 72% of the bar's box; its percentage sits right of it (picture 17)
LABEL_GAP = 14.0  # % of the scale: two labels under a range bar closer than this go into one line under it


def _p(text: str, cls: str) -> str:
    return f"<p class='{cls}'>{escape(text)}</p>" if text else ""


def wrap(html: str) -> str:
    """Player lean's frame: the fonts and the link look of the Player page, the row and word styles of Week lean."""
    return f"<div class='pp wl pl'>{html}</div>"


def word(w: str | None) -> str:
    """A status word: a dot and the word, in its tone (lean decision 7). The word goes with the colour."""
    if not w:
        return "<span class='wl-word muted'>…</span>"
    cls = TONES[PL.WORDS[w]]
    return f"<span class='wl-word {cls}'><span class='wl-dot' aria-hidden='true'></span>{escape(w)}</span>"


def label(text: str, right: str = "", small: bool = False) -> str:
    """A section label in capitals ("NEXT 6"), with a number at the right ("28.6"), or a small span ("GW1–13")."""
    r = f"<span class='pl-lr{' sm' if small else ''}'>{right}</span>" if right else ""
    return f"<div class='pl-lh'><p class='wl-lbl'>{escape(text)}</p>{r}</div>"


# ---------- 1. search and chips (shown in the nav component: links set the address) ----------

def found(f: dict, link) -> str:
    """The search's results: one row per player (44 px), a tap opens him in place. link(pid) gives the address."""
    if not f["text"]:
        return ""
    if not f["rows"]:
        return f"<p class='pl-none' role='status'>No player matches “{escape(f['text'])}”.</p>"
    rows = "".join(f"<a class='pl-hit' href='{escape(link(r['player_id']))}'><span class='pl-hn'>{escape(r['name'])}</span>"
                   f"<span class='pl-hl'>{escape(r['line'])}</span></a>" for r in f["rows"])
    more = (f"<p class='pl-none'>{f['more']} more match “{escape(f['text'])}”: type more letters.</p>"
            if f["more"] else "")
    return f"<div class='pl-hits' role='list' aria-label='Players found'>{rows}</div>{more}"


def chips(cs: list[dict], link) -> str:
    """The players opened this session, the newest first; the selected one in Violet fill. The row scrolls sideways
    in its own box (one of the two boxes the design allows)."""
    if not cs:
        return ""
    out = []
    for c in cs:
        cur = " aria-current='page'" if c["selected"] else ""
        out.append(f"<a class='pl-chip{' on' if c['selected'] else ''}' href='{escape(link(c['player_id']))}'{cur}>"
                   f"<span>{escape(c['name'])}</span></a>")  # the pill is 36 px (picture 04); its tap area 44 px
    return f"<nav class='pl-chips' aria-label='Players you opened'>{''.join(out)}</nav>"


# ---------- 2. the player card ----------

def range_bar(low: float, high: float, xpts: float, scale, labels: bool = True) -> str:
    """Floor to ceiling (Faint) on a Track line, the white dot at expected; "floor 1" and "ceiling 11" under their
    ends, or in one line under the bar when they are close."""
    lo, hi = scale
    a, b, x = pct(low, lo, hi), pct(high, lo, hi), pct(xpts, lo, hi)
    words = f"Floor {V.outcome(low)}, ceiling {V.outcome(high)}, expected {V.points(xpts)}."
    marks = (f"<span class='pl-track'></span><span class='pl-rng' style='left:{a:.1f}%;width:{max(b - a, 1.0):.1f}%'>"
             f"</span><span class='pl-xd' style='left:{x:.1f}%'></span>")
    under = ""
    if labels:
        if b - a >= 2 * LABEL_GAP:
            under = (f"<span class='pl-rl' style='left:{a:.1f}%'>floor {V.outcome(low)}</span>"
                     f"<span class='pl-rl' style='left:{b:.1f}%'>ceiling {V.outcome(high)}</span>")
            return f"<div class='pl-range' role='img' aria-label='{escape(words)}'>{marks}{under}</div>"
        under = f"<p class='pl-rline'>floor {V.outcome(low)} · ceiling {V.outcome(high)}</p>"
    return f"<div class='pl-range short' role='img' aria-label='{escape(words)}'>{marks}</div>{under}"


def tags(c: dict) -> str:
    out = []
    if c["flag"]:
        out.append(f"<span class='pl-flag'>{escape(c['flag'])}</span>")
    if c["in_this_week"]:
        out.append("<span class='ptag in'>IN THIS WEEK</span>")
    if c["price_mark"]:
        out.append(f"<span class='ptag price'>{escape(c['price_mark'])}</span>")
    return f"<div class='pl-tags'>{''.join(out)}</div>" if out else ""


def card(c: dict, no_forecast: bool = False) -> str:
    """The player card (picture 04): initials, the name, the line, the tags; his next match large with its range."""
    head = (f"<div class='pl-who'><span class='pl-ini' aria-hidden='true'>{escape(c['initials'])}</span>"
            f"<div class='pl-nm'><h2 class='pl-name'>{escape(c['name'])}</h2>"
            f"<p class='pl-line'>{escape(c['line'])}</p></div></div>{tags(c)}")
    body = ""
    if c["hidden"]:
        news = f": {c['news']}" if c["news"] else ""
        body = f"<p class='pl-news'>Hidden by FPL{escape(news)}</p><p class='pl-small'>No forecast: FPL hides him.</p>"
    elif no_forecast:
        body = "<p class='pl-small'>No forecast: he has no match left this season.</p>"
    elif c["next"] is not None:
        n = c["next"]
        if n["matches"] == 0:
            body = (f"<div class='pl-xp'><b>0.0</b><span>expected · GW{n['gameweek']}: no match</span></div>"
                    f"<p class='pl-small'>No match in GW{n['gameweek']}. Expected: 0.</p>")
        else:
            body = (f"<div class='pl-xp'><b>{V.points(n['xpts'])}</b><span>expected · GW{n['gameweek']} "
                    f"{escape(n['fixtures'])}</span></div>")
            if n["low"] is not None:
                body += range_bar(n["low"], n["high"], n["xpts"], n["scale"])
            elif n["matches"] > 1:
                body += f"<p class='pl-small'>Double gameweek: {n['matches']} matches. No range for the sum.</p>"
            else:
                body += "<p class='pl-small'>No range for this match: the saved numbers have no floor and ceiling.</p>"
        if c["confidence"]:
            body += f"<p class='pl-conf'>{escape(c['confidence']['text'])}</p>"
    return f"<section class='hero pl-card' aria-label='{escape(c['name'])}'>{head}{body}</section>"


# ---------- 3. NEXT 6 ----------

def next_six(n: dict | None) -> str:
    if n is None:
        return ""
    cells = []
    for c in n["cells"]:
        opp = "".join(f"<span>{escape(o)}</span>" for o in c["opponents"])
        if c["xpts"] is None:
            cell = "<span class='pl-hc blank'>–</span>"
        else:
            cell = (f"<span class='pl-hc' style='{heat(c['xpts'])}'>{V.points(c['xpts'])}"
                    + (f"<i>×{c['matches']}</i>" if c["matches"] > 1 else "") + "</span>")
        cells.append(f"<div class='pl-h'><span class='pl-hg'>GW{c['gameweek']}</span>{cell}<span class='pl-ho'>{opp}</span>"
                     "</div>")
    words = ", ".join(f"GW{c['gameweek']} {'no match' if c['xpts'] is None else V.points(c['xpts'])}"
                      for c in n["cells"])
    return (f"<section class='pl-sec'>{label('NEXT 6', V.points(n['total']))}"
            f"<div class='pl-heat' role='img' aria-label='Next 6: {escape(words)}. Sum {V.points(n['total'])}.'>"
            f"{''.join(cells)}</div></section>")


def heat(x: float) -> str:
    """A heat cell's colours: background and text from app/style.py's heat steps (the same steps as Players)."""
    bg, fg = S.cell_colours(x)
    return f"background:{bg};color:{fg}"


# ---------- 4. POINTS VS PREDICTION ----------

def _y(v: float) -> float:
    """A value's top on the 0-15 plot, in px: bigger hauls sit at the top, a score below 0 at the bottom."""
    return PLOT * (1 - max(0.0, min(float(v), PL.SCALE)) / PL.SCALE)


def column(c: dict, numbered: bool) -> str:
    marks = ""
    if c["kind"] == "played":
        e, s = _y(c["expected"]), _y(c["scored"])
        top, bottom = min(e, s), max(e, s)
        if c["beat"] or c["short"]:
            marks += (f"<i class='pl-ln {'up' if c['beat'] else 'dn'}' style='top:{top:.1f}px;"
                      f"height:{bottom - top:.1f}px'></i>")
        marks += f"<i class='pl-pd' style='top:{e:.1f}px'></i>"
        marks += f"<i class='pl-sd{' h' if c['haul'] else ''}' style='top:{s:.1f}px'></i>"
        if c["matches"] > 1:
            marks += f"<b class='pl-x2'>×{c['matches']}</b>"
        num = (f"<span class='pl-sc{' good' if c['haul'] else ''}'>{V.points(c['scored'], 0)}</span>"
               if numbered else "")
    else:
        num = "<span class='pl-sc muted'>–</span>" if numbered else ""
    gw = f"<span class='pl-gw'>{c['gameweek'] if c['label'] else ''}</span>"
    return f"<div class='pl-col'><div class='pl-plot'>{marks}</div>{num}{gw}</div>"


def history(h: dict | None, name: str, loading: bool) -> str:
    if h is None:
        return (f"<section class='pl-sec'>{label('POINTS VS PREDICTION')}"
                f"<p class='pl-small'>{escape(PL.LOADING if loading else 'No season data.')}</p></section>")
    span = f"GW{h['first']}–{h['last']}" if h["first"] is not None and h["last"] != h["first"] else (
        f"GW{h['first']}" if h["first"] is not None else "")
    key = ("<div class='pl-key'><span><i class='k pd'></i>predicted</span>"
           "<span><i class='k sd'></i>scored · <b class='good'>6+</b></span>"
           "<span><i class='k up'></i>beat it</span><span><i class='k dn'></i>fell short</span></div>")
    if not h["columns"]:
        return (f"<section class='pl-sec'>{label('POINTS VS PREDICTION', span, small=True)}"
                "<p class='pl-small'>No gameweek played yet.</p></section>")
    n = len(h["columns"])
    cols = "".join(column(c, h["numbered"]) for c in h["columns"])
    gap = V.whole(h["gap"])
    tone = "good" if gap > 0 else "bad" if gap < 0 else ""
    plot = (f"<div class='pl-cols{'' if h['numbered'] else ' dense'}' style='grid-template-columns:repeat({n},"
            f"minmax(0,1fr))' role='img' aria-label='{escape(PL.history_alt(name, h))}'>{cols}</div>")
    totals = (f"<div class='pl-tot'><span>{V.points(h['scored'], 0)} scored · {V.points(h['expected'])} predicted"
              f"</span><b class='{tone}'>{V.signed(h['gap'])}</b></div>")
    return (f"<section class='pl-sec'>{label('POINTS VS PREDICTION', span, small=True)}{key}{plot}{totals}"
            f"{_p(PL.history_sentence(h), 'pl-small')}{_p(h['source'], 'pl-src')}</section>")


# ---------- 5. the status rows ----------

def rows(rs: list[dict]) -> str:
    out = []
    for r in rs:
        out.append(f"<div class='wl-srow'><div><span class='wl-stitle'>{escape(r['title'])}</span>"
                   f"<span class='wl-sline'>{escape(r['line'])}</span></div>{word(r['word'])}</div>")
    return f"<section class='wl-status'>{label('WHAT’S BEHIND IT')}<div class='wl-rows'>{''.join(out)}</div></section>"


# ---------- the page ----------

def page(p: dict) -> str:
    """Player lean under the search and the chips: the card, NEXT 6, POINTS VS PREDICTION, the two status rows. The
    Advanced metrics row follows in the nav component (its links set the address)."""
    c = p["card"]
    parts = [card(c, p["no_forecast"]), next_six(p["next6"]), history(p["history"], c["name"], p["loading"]),
             rows(p["rows"])]
    return wrap("".join(x for x in parts if x))


def unknown(section: str = "players") -> str:
    """Edge case F44: step 11c's message and a way back."""
    return PR.unknown(section)


def pick() -> str:
    """An Advanced player screen with no player in the address and none opened this session."""
    return wrap("<p class='pl-small'>Pick a player: search above, or open one from Players.</p>")


def hidden_note(name: str, news: str) -> str:
    n = f": {news}" if news else ""
    return f"<p class='pl-news'>{escape(name)} is hidden by FPL{escape(n)}. No forecast.</p>"


def _head(name: str, gameweek, fixture: str, right: str) -> str:
    return (f"<div class='pl-ch'><span class='pl-cn'>{escape(name)} <span class='muted'>GW{gameweek} "
            f"{escape(fixture)}</span></span>{right}</div>")


def no_match(name: str, gameweek) -> str:
    return wrap(f"<section class='hero pl-card'>{_head(name, gameweek, 'no match', '')}"
                f"<p class='pl-small'>No match in GW{gameweek}. Expected: 0.</p></section>")


# ---------- Advanced: 20 matches like this one (picture 15) ----------

def outcome_tiles(d: dict) -> str:
    tiles = (["<span class='pl-t no'></span>"] * d["hollow"] + ["<span class='pl-t gr'></span>"] * d["grey"]
             + ["<span class='pl-t hl'></span>"] * d["lime"])
    counts = (f"<div class='pl-cnt'><div><b>{d['hollow']}</b><span><i class='k no'></i>doesn't play</span></div>"
              f"<div><b>{d['grey']}</b><span><i class='k gr'></i>plays, under {V.HAUL}</span></div>"
              f"<div><b class='good'>{d['lime']}</b><span><i class='k hl'></i>hauls, {V.HAUL} or more</span></div></div>")
    return (f"<div class='pl-tiles' role='img' aria-label='{escape(PL.dot_words(d))}'>{''.join(tiles)}</div>{counts}")


def fmc(m: dict) -> str:
    """FLOOR, MIDDLE, CEILING: the range bar, a tick at the middle outcome, the white dot at expected (its value over
    it), the three numbers under it; the sentence; "1 match in 10 …"."""
    lo, hi = m["scale"]
    a, b, mid, x = (pct(m["low"], lo, hi), pct(m["high"], lo, hi), pct(m["middle"], lo, hi), pct(m["xpts"], lo, hi))
    words = (f"Floor {V.outcome(m['low'])}, middle {V.outcome(m['middle'])}, ceiling {V.outcome(m['high'])}, "
             f"expected {V.points(m['xpts'])}.")
    marks = (f"<span class='pl-track'></span><span class='pl-rng' style='left:{a:.1f}%;width:{max(b - a, 1.0):.1f}%'>"
             f"</span><span class='pl-tick' style='left:{mid:.1f}%'></span>"
             f"<span class='pl-xd' style='left:{x:.1f}%'></span>"
             f"<span class='pl-xv' style='left:{x:.1f}%'>{V.points(m['xpts'])}</span>")
    pos = sorted([a, mid, b])
    apart = min(pos[1] - pos[0], pos[2] - pos[1]) >= LABEL_GAP
    three = [("floor", m["low"], a), ("middle", m["middle"], mid), ("ceiling", m["high"], b)]
    if apart:
        under = "".join(f"<span class='pl-fl' style='left:{p:.1f}%'>{w}<br><strong>{V.outcome(v)}</strong></span>"
                        for w, v, p in three)
        bar = f"<div class='pl-fmc' role='img' aria-label='{escape(words)}'>{marks}{under}</div>"
    else:
        under = "".join(f"<div>{w}<br><strong>{V.outcome(v)}</strong></div>" for w, v, _ in three)
        bar = (f"<div class='pl-fmc short' role='img' aria-label='{escape(words)}'>{marks}</div>"
               f"<div class='pl-fmc3'>{under}</div>")
    return (bar + _p(m["why"], "pl-sent")
            + _p("1 match in 10 lands below the floor, 1 in 10 above the ceiling.", "pl-small"))


def season_tiles(s: dict | None, loading: bool) -> str:
    title = label("THIS SEASON SO FAR")
    if s is None:
        return f"<section class='pl-sec'>{title}{_p(PL.LOADING if loading else 'No season data.', 'pl-small')}</section>"
    if not s["tiles"]:
        return f"<section class='pl-sec'>{title}<p class='pl-small'>No counted gameweek yet.</p></section>"
    kind = {"haul": "hl", "plays": "gr", "none": "no"}
    tiles = "".join(f"<div><span class='pl-t {kind[t['kind']]}'></span><span class='pl-gw'>{t['gameweek']}</span></div>"
                    for t in s["tiles"])
    words = f"Hauled, {V.HAUL} or more, in {s['hauls']} of {s['weeks']} counted gameweeks."
    return (f"<section class='pl-sec'>{title}<div class='pl-stiles' role='img' aria-label='{escape(words)}'>{tiles}</div>"
            f"<div class='pl-tot'><span>Hauled in <strong>{s['hauls']} of {s['weeks']}</strong> weeks</span>"
            f"<span class='muted'>= {s['in20']} in {PL.TILES}</span></div></section>")


def twenty(t: dict) -> str:
    """20 matches like this one: one card per match of the next gameweek (the first is the main card), then THIS
    SEASON SO FAR."""
    out = []
    if t["hidden"]:
        out.append(hidden_note(t["name"], t["news"]))
    elif t["gameweek"] is not None and not t["matches"]:
        out.append(f"<section class='hero pl-card'>{_head(t['name'], t['gameweek'], 'no match', '')}"
                   f"<p class='pl-small'>No match in GW{t['gameweek']}. Expected: 0.</p></section>")
    for i, m in enumerate(t["matches"]):
        right = f"<span class='pl-cx'>{V.points(m['xpts'])} <span>expected</span></span>"
        body = _head(t["name"], t["gameweek"], m["fixture"], right)
        if m["dots"] is None:
            body += "<p class='pl-small'>No range for this match: the saved numbers have no floor and ceiling.</p>"
            out.append(f"<section class='{'hero' if i == 0 else 'card'} pl-card'>{body}</section>")
            continue
        out.append(f"<section class='{'hero' if i == 0 else 'card'} pl-card'>{body}{outcome_tiles(m['dots'])}</section>")
        out.append(f"<section class='pl-sec'>{label('FLOOR, MIDDLE, CEILING')}{fmc(m)}</section>")
    if len(t["matches"]) > 1:
        out.append(f"<p class='pl-small'>Double gameweek: {len(t['matches'])} matches, one set each.</p>")
    out.append(season_tiles(t["season"], t["loading"]))
    out.append(_p(t["often"], "pl-small"))
    return wrap("".join(out))


# ---------- Advanced: How the points build up (picture 16) ----------

ARROW = {"up": ("good", "▲"), "down": ("bad", "▼"), "": ("", "")}


def season_cell(value: float | None, w: str, total: bool = False) -> str:
    if value is None:
        return "<span class='pl-bs muted'>–</span>"
    cls, arrow = ARROW[w]
    a = f"<span class='pl-ar' aria-label='{'more' if w == 'up' else 'less'}'>{arrow}</span> " if arrow else ""
    return f"<span class='pl-bs {cls}{' tot' if total else ''}'>{a}{V.points(value, 2)}</span>"


def waterfall(b: dict) -> str:
    top = b["top"]
    ticks = "".join(f"<span style='left:{100 * k / 4:.0f}%'>{V.points(top * k / 4, 0)}</span>" for k in range(5))
    grid = "".join(f"<span class='pl-g' style='left:{k * 25}%'></span>" for k in (1, 2, 3))
    out = [f"<div class='pl-wr pl-wh'><span>points</span><span class='pl-wt'>{ticks}</span><span></span></div>"]
    for s in b["steps"]:
        a, z = pct(min(s["start"], s["end"]), 0, top), pct(max(s["start"], s["end"]), 0, top)
        neg = s["points"] < 0
        num = V.points(s["points"], 2) if neg else "+" + V.points(s["points"], 2)
        if s["name"] == "other":
            bar, txt = "", "<span class='pl-wv muted' style='left:0'>not in the forecast</span>"
        else:
            bar = f"<span class='pl-wb {s['colour']}' style='left:{a:.1f}%;width:{max(z - a, 0.8):.1f}%'></span>"
            if z > 75:  # the bar ends past 75% of the scale: the number sits left of its start
                txt = f"<span class='pl-wv{' bad' if neg else ''}' style='right:calc({100 - a:.1f}% + 5px)'>{num}</span>"
            else:
                txt = f"<span class='pl-wv{' bad' if neg else ''}' style='left:calc({z:.1f}% + 5px)'>{num}</span>"
        out.append(f"<div class='pl-wr'><span class='pl-wl'>{escape(s['part'])}</span><span class='pl-wa'>{grid}{bar}"
                   f"{txt}</span>{season_cell(s['season'], s['way'])}</div>")
    t = pct(b["total"], 0, top)
    tv = (f"<span class='pl-wtv' style='left:calc({t:.1f}% + 6px)'>{V.points(b['total'], 2)}</span>" if t <= 75 else
          f"<span class='pl-wtv in' style='right:calc({100 - t:.1f}% + 6px)'>{V.points(b['total'], 2)}</span>")
    out.append(f"<div class='pl-wr tot'><span class='pl-wl'>Expected</span><span class='pl-wa'>"
               f"<span class='pl-wb t' style='left:0;width:{t:.1f}%'></span>{tv}</span>"
               f"{season_cell(b['season_total'], b['total_way'] or '', True)}</div>")
    words = ", ".join(f"{s['part']} {V.signed(s['points'], 2)}" for s in b["steps"] if s["name"] != "other")
    return f"<div class='pl-wf' role='img' aria-label='Expected {V.points(b['total'], 2)}: {escape(words)}.'>{''.join(out)}</div>"


GROUP_CLASS = {"playing": "playing", "attack": "attack", "defence": "defence", "bonus": "bonus"}


def split_bar(values: dict, width: float, words: str) -> str:
    total = sum(values.values())
    segs = "".join(f"<span class='pl-seg {GROUP_CLASS[g]}' style='width:{100 * v / total:.1f}%'></span>"
                   for g, v in values.items() if total > 0 and v > 0)
    return f"<div class='pl-split' style='width:{width:.1f}%' role='img' aria-label='{escape(words)}'>{segs}</div>"


def in_one_line(b: dict) -> str:
    o = b["one"]
    big = max(o["next_gained"], o["season_gained"] or 0.0, 1e-9)
    nw = ", ".join(f"{g} {V.points(v, 2)}" for g, v in o["next"].items())
    out = [label("IN ONE LINE"),
           _p("Next match against a real week this season, in points gained. Both bars use the same scale; points "
              "lost are left out.", "pl-small"),
           f"<div class='pl-ol'><span>Next match</span><span><span class='pl-gl'>gained </span>"
           f"<b>{V.points(o['next_gained'], 2)}</b></span></div>",
           split_bar(o["next"], 100 * o["next_gained"] / big, f"Next match {V.points(o['next_gained'], 2)}: {nw}.")]
    if o["season"] is not None:
        s = b["season"]
        sw = ", ".join(f"{g} {V.points(v, 2)}" for g, v in o["season"].items())
        tone = PL.way(o["season_gained"], o["next_gained"])
        cls = {"up": "good", "down": "bad", "": ""}[tone]
        out += [f"<div class='pl-ol'><span>A week this season <span class='muted'>· {s['total_sum']} in "
                f"{s['weeks']}</span></span><span><span class='pl-gl'>gained </span>"
                f"<b class='{cls}'>{V.points(o['season_gained'], 2)}</b></span></div>",
                split_bar(o["season"], 100 * o["season_gained"] / big,
                          f"A week this season {V.points(o['season_gained'], 2)}: {sw}.")]
    keys = []
    for g in PL.GROUPS:
        n = V.points(o["next"][g], 2)
        if o["season"] is not None:
            w = PL.way(o["season"][g], o["next"][g])
            cls = {"up": "good", "down": "bad", "": ""}[w]
            sv = f" · <strong class='{cls}'>{V.points(o['season'][g], 2)}</strong>"
        else:
            sv = ""
        keys.append(f"<div><span class='pl-kk'><i class='k {GROUP_CLASS[g]}'></i>{PL.GROUP_WORDS[g]}</span>"
                    f"<span class='pl-kv'>{n}{sv}</span></div>")
    out.append(f"<div class='pl-keys'>{''.join(keys)}</div>")
    if o["season"] is not None:
        out.append("<p class='pl-small'>Next match · a week this season. <span class='good'>Green</span>: he scored "
                   "more this season. <span class='bad'>Red</span>: less.</p>")
    out += [_p(b["gap"], "pl-sent"), _p(b["small"], "pl-small")]
    return f"<section class='pl-sec'>{''.join(out)}</section>"


def factors(b: dict) -> str:
    """Step 5's fixture and form factors and the two-method sentence (step 11c's build-up card, kept)."""
    form_sub = (f"since GW{b['form_since']}" if b["form_factor"] is not None
                else "shows after the first saved deadline")
    tiles = ("<div class='tiles pfac'>" + PR.tile("Fixture factor", PR.factor(b["fixture_factor"]),
                                                 f"{escape(b['factor_fixtures'])}, against his average match")
             + PR.tile("Form factor", PR.factor(b["form_factor"]), form_sub) + "</div>")
    note = ("Fixture factor: his points in a full match in this fixture against his average remaining match. Form "
            "factor: the same matches now against an earlier saved forecast.")
    return (f"<section class='pl-sec'>{label('FIXTURE AND FORM')}{tiles}{_p(b['method'], 'pl-sent')}"
            f"{_p(note, 'pl-small')}</section>")


def build(name: str, b: dict) -> str:
    """How the points build up: the main card (the waterfall with the season column), IN ONE LINE, FIXTURE AND
    FORM."""
    right = f"<span class='pl-cbig'>{V.points(b['total'], 2)}</span>"
    double = (f"<p class='pl-small'>Double gameweek: {b['matches']} matches. The parts add up both.</p>"
              if b["matches"] > 1 else "")
    wait = (f"<p class='pl-small'>The season figures are loading.</p>" if b["parts_loading"] else "")
    note = ("<p class='pl-small'>Right: what he really scored a week this season. <span class='good'>▲</span> more "
            "than expected next match, <span class='bad'>▼</span> less. Points lost: cards and goals conceded. Parts "
            "are rounded.</p>")
    card_html = (f"<section class='hero pl-card'>{_head(name, b['gameweek'], b['fixtures'], right)}"
                 f"{waterfall(b)}{double}{wait}{note}</section>")
    return wrap(card_html + in_one_line(b) + factors(b))


def build_page(x: dict) -> str:
    """The build-up screen for one player: his hidden note, "no match", "no gameweek left", or the build-up."""
    if x["hidden"]:
        return wrap(hidden_note(x["name"], x["news"]))
    if x["gameweek"] is None:
        return wrap("<p class='pl-small'>No forecast: the season has no gameweek left.</p>")
    if x["build"] is None:
        return no_match(x["name"], x["gameweek"])
    return build(x["name"], x["build"])


# ---------- Advanced: Minutes (picture 17) ----------

def bucket_rows(m: dict) -> str:
    head = "<div class='pl-mr pl-mh'><span></span><span>chance</span><span>points if so</span></div>"
    out = [head]
    for b in m["buckets"]:
        w = BAR_SHARE * 100 * b["chance"]
        pts = "0" if b["kind"] == "no" else V.points(b["points"], 2)
        out.append(f"<div class='pl-mr'><span class='pl-ml'><i class='k {b['kind']}'></i>{escape(b['bucket'])}</span>"
                   f"<span class='pl-mb'><span class='pl-mbar {b['kind']}' style='width:{w:.1f}%'></span>"
                   f"<span class='pl-mv' style='left:calc({w:.1f}% + 6px)'>{V.whole(100 * b['chance'])}%</span></span>"
                   f"<span class='pl-mp'>{pts}</span></div>")
    words = "; ".join(f"{b['bucket']} {V.whole(100 * b['chance'])}%" for b in m["buckets"])
    return f"<div class='pl-mt' role='img' aria-label='{escape(words)}.'>{''.join(out)}</div>"


def minutes_card(name: str, gameweek, m: dict, hero: bool) -> str:
    tone = TONES[PL.WORDS[m["word"]]]
    right = (f"<span class='pl-mc'><b class='{tone}'>{V.whole(100 * m['chance60'])}%</b>"
             f"<span>chance of 60+ minutes</span>{word(m['word'])}</span>")
    total = (f"<div class='pl-msum'><span>Chance × points, added up</span><b>{V.points(m['sum'], 2)}</b></div>")
    return (f"<section class='{'hero' if hero else 'card'} pl-card'>{_head(name, gameweek, m['fixture'], right)}"
            f"{bucket_rows(m)}{total}</section>")


SEASON_CLASS = {"f90": "f90", "f60": "f60", "u60": "u60", "no": "no"}


def season_bars(s: dict | None, loading: bool, sentence: str) -> str:
    title = label("THIS SEASON")
    if s is None:
        return (f"<section class='pl-sec'>{title}{_p('Loading the season’s minutes.' if loading else 'No season data.', 'pl-small')}"
                "</section>")
    if not s["bars"]:
        return f"<section class='pl-sec'>{title}{_p(sentence, 'pl-sent')}</section>"
    bars = []
    for b in s["bars"]:
        h = 64 * min(b["per_match"], 90) / 90
        x2 = f"<span class='pl-gw'>×{b['matches']}</span>" if b["matches"] > 1 else ""
        bar = (f"<span class='pl-mn {b['kind']}' style='height:{max(h, 6):.1f}px'></span>" if b["kind"] != "no" else
               "<span class='pl-mn no'></span>")
        bars.append(f"<div><span class='pl-gw'>{V.points(b['minutes'], 0)}</span><div class='pl-mbox'>{bar}</div>"
                    f"<span class='pl-gw'>{b['gameweek']}</span>{x2}</div>")
    words = ", ".join(f"GW{b['gameweek']} {V.points(b['minutes'], 0)}" for b in s["bars"])
    counts = "".join(f"<span><b>{s['counts'][k]}</b>{w}</span>" for k, w in PL.SEASON_BUCKETS)
    when = f"GW{s['first']} to GW{s['last']}" if s["last"] != s["first"] else f"GW{s['first']}"
    double = " A double gameweek: the minutes of both matches, the bar per match." if any(
        b["matches"] > 1 for b in s["bars"]) else ""
    small = f"Minutes in Premier League gameweeks, {when}. A flag from FPL caps his chance to play.{double}"
    return (f"<section class='pl-sec'>{title}<div class='pl-mins' role='img' aria-label='Minutes by gameweek: "
            f"{escape(words)}.'>{''.join(bars)}</div><div class='pl-mcount'>{counts}</div>{_p(sentence, 'pl-sent')}"
            f"{_p(small, 'pl-small')}</section>")


def minutes(m: dict) -> str:
    out = []
    if m["hidden"]:
        out.append(hidden_note(m["name"], m["news"]))
    elif m["gameweek"] is not None and not m["matches"]:
        out.append(f"<section class='hero pl-card'>{_head(m['name'], m['gameweek'], 'no match', '')}"
                   f"<p class='pl-small'>No match in GW{m['gameweek']}. Expected: 0.</p></section>")
    for i, x in enumerate(m["matches"]):
        out.append(minutes_card(m["name"], m["gameweek"], x, i == 0))
    if m["matches"] and m["expected_minutes"] is not None:
        each = " per match" if len(m["matches"]) > 1 else ""
        out.append(_p(f"Expected minutes{each}: {V.points(m['expected_minutes'], 0)}.", "pl-small"))
    out.append(season_bars(m["season"], m["loading"], m["sentence"]))
    return wrap("".join(out))
