"""Step 11c: the HTML of the Player page. Pure functions: player_view's dicts in, HTML text out. Every text from the
data (names, clubs, FPL's news) is escaped.

The drawings follow the visual grammar of docs/design.md: a white dot is what the model expected, a diamond what he
scored (lime at 6 or more), the line between them lime (beat the forecast) or magenta (fell short), a Faint mark bar
from floor to ceiling, a dashed line for "now", outcome dots (hollow, grey, lime) and squares.
Why "His season" is an SVG image and the rest plain HTML: Streamlit's st.html removes inline <svg> (its sanitizer keeps
HTML tags only; tested on Streamlit 1.67, 4 Dec 2026). An <img> with an SVG data address passes. The running totals
need slanted lines, so they are an SVG image, with its words in the alt text and in the sentences under it. The other
drawings need only bars and dots, so they are HTML boxes, readable by screen readers.
"""

from __future__ import annotations

import base64
from html import escape

from . import player_view as V
from . import style as S
from .sections import NAMES

ADDRESS = "?section={section}&player={pid}"  # a plain link to a player's page (decision 8)


def link(pid: int, name: str, section: str = "players") -> str:
    """A plain link to a player's page: it works without a script and with a screen reader (decision 8)."""
    return f"<a class='plink' href='{ADDRESS.format(section=section, pid=int(pid))}'>{escape(name)}</a>"


def card(body: str, title: str, note: str = "") -> str:
    foot = f"<p class='note'>{note}</p>" if note else ""
    return f"<div class='card k-plain'><h3>{escape(title)}</h3>{body}{foot}</div>"


def para(text: str, cls: str = "pnote") -> str:
    return f"<p class='{cls}'>{escape(text)}</p>" if text else ""


def pct(x: float, lo: float, hi: float) -> float:
    """x on a scale from lo to hi, as a share of 100 (kept inside 0 to 100)."""
    if hi <= lo:
        return 0.0
    return max(0.0, min(100.0, 100.0 * (float(x) - lo) / (hi - lo)))


# ---------- 1 and 2: the name, the tags and the second line ----------

def head(h: dict) -> str:
    tags = []
    if h["in_this_week"]:
        tags.append("<span class='ptag in'>IN THIS WEEK</span>")
    if h["flag"]:
        tags.append(f"<span class='ptag flag'>{escape(h['flag'])}</span>")
    if h["price_mark"]:
        tags.append(f"<span class='ptag price'>{escape(h['price_mark'])}</span>")
    price = f"£{h['price']:.1f}m" if h["price"] is not None else ""
    line = " · ".join(x for x in (h["position"], h["club"], price, f"owned by {h['owned']}" if h["owned"] != "–" else "")
                      if x)
    results = f"<p class='pres'>Results to GW{h['results_to']}</p>" if h["results_to"] else ""
    if h["hidden"]:
        news = f"<p class='pnews'>Hidden by FPL{': ' + escape(h['news']) if h['news'] else ''}</p>"
    else:
        news = f"<p class='pnews'>{escape(h['news'])}</p>" if h["news"] and h["flag"] else ""
    tags_html = f"<div class='ptags'>{''.join(tags)}</div>" if tags else ""
    return (f"<div class='phead'>{results}<h2 class='pname'>{escape(h['name'])}</h2>{tags_html}"
            f"<p class='pline'>{escape(line)}</p>{news}</div>")


# ---------- 3: the tiles ----------

def tile(label: str, value: str, sub: str = "") -> str:
    under = f"<div class='sub'>{sub}</div>" if sub else ""
    return f"<div class='tile'><div class='lbl'>{label}</div><div class='val'>{value}</div>{under}</div>"


def tiles(t: dict, confidence: dict | None) -> str:
    sf = t["so_far"]
    if sf is None:
        out = [tile("So far", "…", "loading")]
    else:
        gap = sf["vs_model"]
        cls = "good" if V.whole(gap) > 0 else ("bad" if V.whole(gap) < 0 else "")
        sub = f"<span class='{cls}'>{V.signed(gap)}</span> vs model" if cls else "0 vs model"
        if sf["gameweeks"] < sf["of"]:
            sub += f"<br>in {sf['gameweeks']} of {sf['of']} gameweeks"
        out = [tile("So far", V.points(sf["scored"], 0), sub)]
    if t["next"] is not None:
        n = t["next"]
        out.append(tile(f"GW{n['gameweek']} · {escape(n['fixtures'])}", V.points(n["xpts"]), "expected"))
    if t["rest"] is not None:
        r = t["rest"]
        out.append(tile(f"GW{r['first']}–38", V.points(r["total"]), f"{V.ordinal(r['rank'])} of {r['of']}"))
    line = f"<p class='pconf'>{escape(confidence['text'])}</p>" if confidence else ""
    return f"<div class='tiles ptiles'>{''.join(out)}</div>{line}"


# ---------- 4: his season ----------

def season_svg(c: dict, w: float = 380.0, h: float = 150.0) -> str:
    """The running totals as an SVG image (a data address): the gap shaded (lime ahead, magenta behind), expected
    so far dashed Slate, scored so far solid Text, "now" dashed Muted, the forecast dotted Text. The image stretches
    to its box; the strokes keep their width (non-scaling)."""
    lo, hi = c["bottom"], c["top"]

    def x(g):
        return 2 + (w - 4) * g / V.LAST_GAMEWEEK

    def y(v):
        return h - 2 - (h - 8) * (float(v) - lo) / (hi - lo)

    line = "vector-effect='non-scaling-stroke' fill='none' stroke-linejoin='round'"
    parts = []
    step = V.SEASON_STEP
    v = lo
    while v <= hi + 1e-9:
        parts.append(f"<line x1='0' x2='{w}' y1='{y(v):.1f}' y2='{y(v):.1f}' stroke='{S.TRACK}' stroke-width='1' {line}/>")
        v += step
    past = c["past"]
    ahead, behind = S.alpha(S.LIME, 0.28), S.alpha(S.MAGENTA, 0.28)
    for (g0, s0, e0), (g1, s1, e1) in zip(past, past[1:]):
        d0, d1 = s0 - e0, s1 - e1
        if d0 >= 0 and d1 >= 0 or d0 <= 0 and d1 <= 0:
            colour = ahead if d0 + d1 >= 0 else behind
            pts = [(g0, s0), (g1, s1), (g1, e1), (g0, e0)]
            parts.append(f"<polygon points='{' '.join(f'{x(a):.1f},{y(b):.1f}' for a, b in pts)}' fill='{colour}'/>")
        else:  # the lines cross inside the gameweek: two triangles
            t = d0 / (d0 - d1)
            gc, vc = g0 + t, s0 + t * (s1 - s0)
            for pts, d in (([(g0, s0), (gc, vc), (g0, e0)], d0), ([(gc, vc), (g1, s1), (g1, e1)], d1)):
                parts.append(f"<polygon points='{' '.join(f'{x(a):.1f},{y(b):.1f}' for a, b in pts)}' "
                             f"fill='{ahead if d > 0 else behind}'/>")
    if c["ahead"]:
        pts = " ".join(f"{x(g):.1f},{y(v):.1f}" for g, v in c["ahead"])
        parts.append(f"<polyline points='{pts}' stroke='{S.TEXT}' stroke-width='2' stroke-dasharray='1 4' "
                     f"stroke-linecap='round' {line}/>")
    parts.append(f"<polyline points='{' '.join(f'{x(g):.1f},{y(e):.1f}' for g, _, e in past)}' stroke='{S.SLATE}' "
                 f"stroke-width='2' stroke-dasharray='5 4' {line}/>")
    parts.append(f"<polyline points='{' '.join(f'{x(g):.1f},{y(s):.1f}' for g, s, _ in past)}' stroke='{S.TEXT}' "
                 f"stroke-width='2.25' {line}/>")
    if c["now"]:
        parts.append(f"<line x1='{x(c['now']):.1f}' x2='{x(c['now']):.1f}' y1='0' y2='{h}' stroke='{S.MUTED}' "
                     f"stroke-width='1.5' stroke-dasharray='3 3' {line}/>")
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w:.0f} {h:.0f}' preserveAspectRatio='none'>"
           + "".join(parts) + "</svg>")
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def season(s: dict | None, loading: bool) -> str:
    title = "His season · running total"
    if s is None:
        return card(para(V.LOADING if loading else "No season data.", "pnote muted"), title)
    by38 = s["by38"]
    key = (f"<div class='skey'><span><i class='k solid'></i>{V.points(s['scored'], 0)} scored</span>"
           f"<span><i class='k dash'></i>{V.points(s['expected'], 0)} expected</span>"
           + (f"<span><i class='k dot'></i>≈{V.points(by38, 0)} by GW38</span>" if by38 is not None else "")
           + "</div>")
    lo, hi = s["bottom"], s["top"]
    ticks = []
    v = lo
    while v <= hi + 1e-9:
        ticks.append(f"<span style='bottom:{pct(v, lo, hi):.1f}%'>{V.points(v, 0)}</span>")
        v += V.SEASON_STEP
    alt = " ".join(s["sentences"])
    xs = [(1, "GW1")]
    if s["now"] and 4 <= s["now"] <= V.LAST_GAMEWEEK - 4:
        xs.append((s["now"], f"GW{s['now']} now"))
    xs.append((V.LAST_GAMEWEEK, "GW38"))
    xlab = "".join(f"<span style='left:{100 * g / V.LAST_GAMEWEEK:.1f}%'>{escape(t)}</span>" for g, t in xs)
    chart = (f"<div class='schart'><div class='sy' aria-hidden='true'>{''.join(ticks)}</div>"
             f"<div class='splot'><img src='{season_svg(s)}' alt='{escape(alt)}'></div></div>"
             f"<div class='sx' aria-hidden='true'>{xlab}</div>")
    gap = s["vs_model"]
    shade = ("The shade between the lines: lime where he is ahead of the model, magenta where he is behind."
             if V.whole(gap) else "")
    body = key + chart + "".join(para(t) for t in s["sentences"])
    return card(body, title, escape(" ".join(x for x in (s["label"], shade) if x)))


# ---------- 5: week by week ----------

def show_label(g: int, cols: list[dict], now: int) -> bool:
    """Every gameweek number when 20 columns or fewer; else GW1, every 5th, the last played and the first forecast."""
    if len(cols) <= 20:
        return True
    return g == 1 or g % 5 == 0 or g == now or g == now + 1


def column(c: dict, lo: float, hi: float, now: int) -> str:
    marks = []
    kind = c["kind"]
    if kind == "played":
        e, s = c["expected"], c["scored"]
        a, b = pct(min(e, s), lo, hi), pct(max(e, s), lo, hi)
        if b - a > 0.5:
            marks.append(f"<i class='l {'up' if s > e else 'dn'}' style='bottom:{a:.1f}%;height:{b - a:.1f}%'></i>")
        marks.append(f"<i class='x' style='bottom:{pct(e, lo, hi):.1f}%'></i>")
        marks.append(f"<i class='s{' h' if s >= V.HAUL else ''}' style='bottom:{pct(s, lo, hi):.1f}%'></i>")
    elif kind == "forecast":
        if c.get("low") is not None and c.get("high") is not None:
            a, b = pct(c["low"], lo, hi), pct(c["high"], lo, hi)
            marks.append(f"<i class='r' style='bottom:{a:.1f}%;height:{max(b - a, 1.5):.1f}%'></i>")
        marks.append(f"<i class='x' style='bottom:{pct(c['expected'], lo, hi):.1f}%'></i>")
    if c.get("matches", 1) > 1 and kind in ("played", "forecast"):
        marks.append(f"<b class='x2'>×{c['matches']}</b>")
    cls = "c" + (" nw" if c["gameweek"] == now + 1 else "")
    return f"<div class='{cls}'>{''.join(marks)}</div>"


def weeks(w: dict | None, loading: bool) -> str:
    title = "Week by week"
    if w is None or not w["columns"]:
        return card(para("No gameweek to show.", "pnote muted"), title)
    lo, hi, now, cols = w["bottom"], w["top"], w["now"], w["columns"]
    key = ("<div class='skey'><span><i class='k xdot'></i>expected</span>"
           "<span><i class='k dia'></i>scored, lime at 6+</span>"
           "<span><i class='k rng'></i>floor to ceiling</span><span><i class='k nowk'></i>now</span></div>")
    grid, v = [], lo
    while v <= hi + 1e-9:
        grid.append((pct(v, lo, hi), V.points(v, 0)))
        v += V.SCALE_STEP
    lines = "".join(f"<i class='g' style='bottom:{b:.1f}%'></i>" for b, _ in grid)
    ticks = "".join(f"<span style='bottom:{b:.1f}%'>{t}</span>" for b, t in grid)
    body = "".join(column(c, lo, hi, now) for c in cols)
    xl = "".join(f"<span>{c['gameweek'] if show_label(c['gameweek'], cols, now) else ''}</span>" for c in cols)
    plot = (f"<div class='wb'><div class='wy' aria-hidden='true'>{ticks}</div>"
            f"<div class='wplot' role='img' aria-label='{escape(w['sentence'])}'>{lines}<div class='wcols'>{body}</div>"
            f"</div></div><div class='wx' aria-hidden='true'><span></span><div>{xl}</div></div>")
    wait = para("Played weeks: " + V.LOADING, "pnote muted") if loading else ""
    note = (f"Scale: {V.points(lo, 0)} to {V.points(hi, 0)} points per gameweek, one scale for every column. "
            "A line from dot to diamond: lime when he beat the forecast, magenta when he fell short. "
            "A gameweek with no marks: no match, or no counted row. ×2: a double gameweek, the sum of both matches, "
            "no range.")
    return card(key + plot + wait + para(w["sentence"]), title, escape(note))


# ---------- 6: 20 matches like this one ----------

def outcome_dots(d: dict) -> str:
    dots = (["<i class='o h'></i>"] * d["hollow"] + ["<i class='o g'></i>"] * d["grey"]
            + ["<i class='o l'></i>"] * d["lime"])
    return f"<div class='od' role='img' aria-label='{escape(V.dot_words(d))}'>{''.join(dots)}</div>"


def matches(m: dict | None) -> str:
    if m is None:
        return ""
    title = f"GW{m['gameweek']} · {V.DOTS} matches like this one"
    if not m["matches"]:
        return card(para(f"No match in GW{m['gameweek']}. Expected: 0.", "pnote muted"), title)
    blocks = []
    double = len(m["matches"]) > 1
    for x in m["matches"]:
        sub = f"<h4 class='hd psub'>{escape(x['fixture'])} · {V.points(x['xpts'])} expected</h4>" if double else ""
        if x["dots"] is None:
            blocks.append(sub + para("No range for this match: the saved numbers have no floor and ceiling.",
                                     "pnote muted"))
            continue
        nums = ("<div class='tiles pout'>" + tile("Floor", V.outcome(x["low"]), "1 in 10 below")
                + tile("Middle outcome", V.outcome(x["middle"]), f"expected {V.points(x['xpts'])}")
                + tile("Ceiling", V.outcome(x["high"]), "1 in 10 above") + "</div>")
        blocks.append(sub + outcome_dots(x["dots"]) + para(x["words"]) + nums + para(x["why"]))
    key = ("<div class='skey'><span><i class='k oh'></i>he doesn't play</span>"
           "<span><i class='k og'></i>plays, under 6</span><span><i class='k ol'></i>hauls, 6+</span></div>")
    note = ("Each dot is one of 20 matches like this one, from 2,000 simulated matches (step 3d.1). Floor and ceiling: "
            "1 match in 10 lands below the floor, 1 in 10 above the ceiling. A player who plays can score 0 or less "
            "(cards, goals conceded).")
    return card(key + "".join(blocks) + para(V.haul_sentence(m["hauls"])), title, escape(note))


# ---------- 7: how the number builds up ----------

def factor(x) -> str:
    return "–" if x is None or x != x else f"×{x:.2f}"


def build(b: dict | None) -> str:
    if b is None:
        return ""
    title = f"How the {V.points(b['total'])} builds up"
    top = max(b["top"], b["total"], 1e-9)
    rows = []
    for s in b["steps"]:
        a, z = pct(min(s["start"], s["end"]), 0, top), pct(max(s["start"], s["end"]), 0, top)
        neg = s["points"] < 0
        rows.append(f"<div class='wf'><span>{escape(s['part'])}</span><div class='bar-track'>"
                    f"<i class='{'n' if neg else 'p'}' style='left:{a:.1f}%;width:{max(z - a, 0.8):.1f}%'></i></div>"
                    f"<b class='{'bad' if neg else ''}'>{V.signed(s['points'], 2) if neg else V.points(s['points'], 2)}"
                    "</b></div>")
    rows.append(f"<div class='wf tot'><span>Expected</span><div class='bar-track'><i class='t' style='left:0;"
                f"width:{pct(b['total'], 0, top):.1f}%'></i></div><b>{V.points(b['total'], 2)}</b></div>")
    double = (para(f"Double gameweek: {b['matches']} matches. The parts add up both.", "pnote muted")
              if b["matches"] > 1 else "")
    form_sub = (f"since GW{b['form_since']}" if b["form_factor"] is not None
                else "shows after the first saved deadline")
    facts = ("<div class='tiles pfac'>" + tile("Fixture factor", factor(b["fixture_factor"]),
                                               f"{escape(b['fixtures'])}, against his average match")
             + tile("Form factor", factor(b["form_factor"]), form_sub) + "</div>")
    note = ("Each bar starts where the one above it ends. Parts at 0 are left out. Magenta: points he loses (cards, "
            "goals conceded). Fixture factor: his points in a full match in this fixture against his average remaining "
            "match. Form factor: the same matches now against an earlier saved forecast.")
    return card("".join(rows) + double + facts + para(V.method_sentence(b)), title, escape(note))


# ---------- 8: minutes ----------

SQUARE_CLASS = {"full 90": "f90", "60–89": "f60", "under 60": "u60", "not at all": "no"}


def minutes(m: dict | None) -> str:
    if m is None:
        return ""
    sq = "".join(f"<i class='q {SQUARE_CLASS[b['bucket']]}'></i>" * b["squares"] for b in m["buckets"])
    words = V.minutes_words(m)
    big = (f"<div class='mbig'><b>{V.points(m['expected_minutes'], 0)}</b><span>minutes expected"
           f"{' per match' if m['matches'] > 1 else ''}</span></div>")
    key = "<div class='skey'>" + "".join(
        f"<span><i class='k q{SQUARE_CLASS[b['bucket']]}'></i>{escape(b['bucket'])}</span>" for b in m["buckets"]) + "</div>"
    body = (key + big + f"<div class='mq' role='img' aria-label='{escape(words)}'>{sq}</div>" + para(words)
            + para(V.bucket_points_sentence(m)))
    return card(body, f"Minutes · GW{m['gameweek']}", escape(V.BUCKET_NOTE))


# ---------- 9: top at his position ----------

def top(t: dict | None, section: str) -> str:
    if t is None or not t["rows"]:
        return ""
    rows = []
    gap = False
    for r in t["rows"]:
        if r["rank"] > V.TOP and not gap:
            rows.append("<div class='trow gap' aria-hidden='true'>⋯</div>")
            gap = True
        so = "…" if r["so_far"] is None else V.points(r["so_far"], 0)
        w = pct(r["total"], 0, t["top"])
        name = (f"<b>{escape(r['name'])}</b>" if r["me"] else link(r["player_id"], r["name"], section))
        rows.append(f"<div class='trow{' me' if r['me'] else ''}'><span class='rk'>{r['rank']}</span>"
                    f"<span class='nm'>{name}</span><span class='sf'>{so}</span>"
                    f"<span class='tb'><span class='bar-track'><i style='width:{w:.1f}%'></i></span>"
                    f"<b>{V.points(r['total'])}</b></span></div>")
    head = (f"<div class='trow th'><span class='rk'>#</span><span class='nm'>Player</span><span class='sf'>So far</span>"
            f"<span class='tb'>GW{t['first']}–38</span></div>")
    note = f"Of {t['of']} {t['position']} you can pick in FPL. A name opens his page."
    return card(head + "".join(rows) + para(t["sentence"]), f"Top {t['position']}", escape(note))


# ---------- the page ----------

def page(p: dict, section: str = "players") -> str:
    """The whole Player page under the back link, as one block of HTML (a narrow column on a wide screen)."""
    parts = [head(p["head"]), tiles(p["tiles"], p["confidence"])]
    if p["no_forecast"]:
        parts.append(card(para("No forecast: he has no match left this season.", "pnote muted"), "Forecast"))
    parts += [season(p["season"], p["loading"]), weeks(p["weeks"], p["loading"]), matches(p["matches"]),
              build(p["build"]), minutes(p["minutes"]), top(p["top"], section)]
    return f"<div class='pp'>{''.join(x for x in parts if x)}</div>"


def unknown(section: str = "players") -> str:
    """Edge case F44: a link names a player the newest list does not know."""
    section = section if section in NAMES else "players"
    go = f"<p class='pnote'><a class='plink' href='?section={section}'>Go to {escape(NAMES[section])}</a></p>"
    return f"<div class='pp'>{card(para('No player with this link.') + go, 'Player')}</div>"
