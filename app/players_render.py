"""Step 11e: the HTML of the Players screen. Pure functions: players_view's dicts and rows in, HTML text out. Every text
from the data (names, clubs, FPL's news) is escaped.

The value map and the list go into one small tap component (streamlit_app.py, decision 8): a tap on a dot or a row
sends the player's ID back to the page, which opens his Player page. Each name is also a plain link to it, so the page
works without the script and with a screen reader.
Why the map is an SVG image under HTML dots: Streamlit's st.html removes inline <svg> (step 11c), and the map's lines
are slanted. So the grid and the lines are an SVG image (a data address), and every dot is an HTML mark on top of it,
placed in % of the plot: the image holds no links, the dots do. Background dots (Deep slate) are decoration: hidden
from screen readers (decision 11); every player is in the list.
"""

from __future__ import annotations

import base64
from html import escape

import pandas as pd

from . import player_view as PLV
from . import players_view as V
from . import style as S
from .projections_view import PRICE_MARKS

ADDRESS = "?section=players&amp;player={pid}"  # a plain link to a player's page (decision 8)
SORT_TITLES = {"Pts per extra £m": "Most points per extra £m", "To GW38": "Most points to GW38",
               "Owned": "Most owned", "Price change": "Price change tonight"}
POSITION_NOTE = "The value map needs one position. Pick one above."
KEY_SAMPLES = ("1.5", "2.5", "3.5", "4.5", "6.0")  # one value in each heat step (style.CELL_EDGES), for the key


def link(pid: int, name: str, cls: str = "name") -> str:
    return f"<a class='{cls}' href='{ADDRESS.format(pid=int(pid))}'>{escape(str(name))}</a>"


# ---------- 2. the value map ----------

def map_svg(m: dict) -> str:
    """The grid and the lines as an SVG image (a data address). viewBox 0-100 on both axes, stretched to the plot's
    box; the strokes keep their width (non-scaling). Lime lines to the best values, dashed Slate to the top totals."""
    line = "vector-effect='non-scaling-stroke' fill='none'"
    parts = []
    for _, y in m["y_ticks"]:
        parts.append(f"<line x1='0' x2='100' y1='{y:.2f}' y2='{y:.2f}' stroke='{S.TRACK}' stroke-width='1' {line}/>")
    for _, x in m["x_ticks"]:
        parts.append(f"<line x1='{x:.2f}' x2='{x:.2f}' y1='0' y2='100' stroke='{S.TRACK}' stroke-width='1' {line}/>")
    for ln in m["lines"]:
        style = (f"stroke='{S.LIME}' stroke-width='2'" if ln["kind"] == "best"
                 else f"stroke='{S.SLATE}' stroke-width='1.5' stroke-dasharray='5 4'")
        parts.append(f"<line x1='{ln['x1']:.2f}' y1='{ln['y1']:.2f}' x2='{ln['x2']:.2f}' y2='{ln['y2']:.2f}' {style} "
                     f"stroke-linecap='round' {line}/>")
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100' preserveAspectRatio='none'>"
           + "".join(parts) + "</svg>")
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def mark(d: dict) -> str:
    """One dot. A marked player (best, top) or the ring: a plain link with his name next to it. A background dot:
    a tap target with no words, hidden from screen readers."""
    pos = f"left:{d['x']:.2f}%;top:{d['y']:.2f}%"
    pid = int(d["player_id"]) if d.get("player_id") is not None else None
    if d["kind"] == "back":
        return f"<span class='vd back' data-pid='{pid}' aria-hidden='true' style='{pos}'></span>"
    label = (f"<span class='vl {d['side']}' style='margin-top:{d['dy']:.0f}px'>{escape(d['label'])}</span>"
             if d["label"] else "")
    if pid is None:  # a replacement with no ID (no player has his points and price): the ring, no link
        return f"<span class='vd {d['kind']}' style='{pos}'>{label}</span>"
    return (f"<a class='vd {d['kind']}' data-pid='{pid}' href='{ADDRESS.format(pid=pid)}' style='{pos}'>"
            f"{label}</a>")


def value_map(m: dict | None) -> str:
    """The value map's card (or the note for All)."""
    if m is None:
        return f"<p class='vnote'>{escape(POSITION_NOTE)}</p>"
    title = f"Value map · {m['word'].capitalize()}"
    sub = f"<p class='vsub'>points GW{m['first']}–38 against price</p>" if m["first"] else ""
    if not m["count"]:
        return f"<div class='card'><h3>{escape(title)}</h3>{sub}<p class='note'>{escape(m['caption'])}</p></div>"
    key = ("<div class='vkey' aria-hidden='true'>"
           "<span><i class='k best'></i>most points per extra £m</span>"
           "<span><i class='k top'></i>most points</span>"
           + ("<span><i class='k ring'></i>the replacement</span>" if m["ring"] is not None else "")
           + "<span><i class='k back'></i>the others</span></div>")
    yt = "".join(f"<span style='top:{y:.2f}%'>{escape(t)}</span>" for t, y in m["y_ticks"])
    xt = "".join(f"<span style='left:{x:.2f}%'>{escape(t)}</span>" for t, x in m["x_ticks"])
    dots = "".join(mark(d) for d in m["dots"]) + (mark(m["ring"]) if m["ring"] is not None else "")
    plot = (f"<div class='vmap'><div class='vy' aria-hidden='true'>{yt}</div>"
            f"<div class='vplot'><img src='{map_svg(m)}' alt='{escape(m['alt'])}'>{dots}</div></div>"
            f"<div class='vx' aria-hidden='true'>{xt}</div>"
            "<p class='vxl' aria-hidden='true'>price, £m</p>")
    return (f"<div class='card'><h3>{escape(title)}</h3>{sub}{key}{plot}"
            f"<p class='note'>{escape(m['caption'])} Tap a dot to open his page.</p></div>")


# ---------- 3. the list ----------

def forecast_text(x) -> str:
    """A forecast cell: 1 decimal under 10, whole from 10 (the cell is 20 px wide)."""
    return f"{x:.1f}" if x < 9.95 else f"{x:.0f}"


def cells(r: dict, gameweeks: list[int], last_gameweek: int | None) -> str:
    """The strip: last gameweek's points (outlined; lime edge at 6 or more), then one heat cell per forecast
    gameweek. Words for screen readers in the strip's label; each cell's own words in its title."""
    off = bool(r.get("hidden", False))
    words = []
    out = []
    if last_gameweek is not None:
        pts = r.get("last")
        if pts is None or pd.isna(pts):
            why = "no match" if not r.get("last_match", True) else "no result"
            out.append(f"<i class='c ls' title='GW{last_gameweek}: {why}'>–</i>")
            words.append(f"GW{last_gameweek}: {why}")
        else:
            cls = "c ls h" if pts >= PLV.HAUL else "c ls"
            out.append(f"<i class='{cls}' title='GW{last_gameweek}: scored {PLV.points(pts, 0)}'>"
                       f"{PLV.points(pts, 0)}</i>")
            words.append(f"GW{last_gameweek} scored {PLV.points(pts, 0)}")
    for g in gameweeks:
        x, fix = r.get(f"gw_{g}_pts"), r.get(f"gw_{g}_fix") or ""
        if x is None or pd.isna(x):
            out.append(f"<i class='c bl' title='GW{g}: no match'>–</i>")
            words.append(f"GW{g} no match")
            continue
        # The opponents in capitals: step 5's lower case ("easier for him") has no key on this screen
        tip = escape(f"GW{g}: {PLV.points(x)} expected · {fix.upper()}")
        if off:
            out.append(f"<i class='c bl' title='{tip}'>{forecast_text(x)}</i>")
        else:
            bg, fg = S.cell_colours(float(x))
            out.append(f"<i class='c' style='background:{bg};color:{fg}' title='{tip}'>{forecast_text(x)}</i>")
        words.append(f"GW{g} {PLV.points(x)}")
    return f"<span class='st' role='img' aria-label='{escape('; '.join(words))}'>{''.join(out)}</span>"


def so_far(r: dict) -> str:
    """"46 so far · −5 vs model" (the gap lime or magenta, with its sign: decision 9). "so far loading" while step
    11a's tables load. A player with fewer counted gameweeks than the season says how many (edge case F42)."""
    if r.get("loading") or pd.isna(r.get("so_far")):
        return f"<span class='sf muted'>so far {V.LOADING}</span>"
    gap = PLV.whole(r["vs_model"])
    cls = "good" if gap > 0 else ("bad" if gap < 0 else "")
    gap_html = f"<span class='{cls}'>{V.gap_text(r['vs_model'])}</span>" if cls else "0"
    part = ""
    if pd.notna(r.get("so_of")) and int(r["so_gameweeks"]) < int(r["so_of"]):
        part = f" in {int(r['so_gameweeks'])} of {int(r['so_of'])} GWs"
    return f"<span class='sf'>{PLV.points(r['so_far'], 0)} so far{part} · {gap_html} vs model</span>"


def value_cell(r: dict) -> str:
    """Points per extra £m large (lime; "Below floor" magenta; "–" muted), then "with captain" for the likely captains
    and the share of managers who own him (step 5.1: the Owned sort needs its number on the row)."""
    kind = r["value_kind"]
    cls = {"floor": "v floor", "value": "v", "none": "v none"}[kind]
    cap = f"<span class='cap'>{escape(r['captain_text'])}</span>" if r.get("captain_text") else ""
    owned = r.get("owned_text") or "–"
    own = f"<span class='own'>{escape(owned)} owned</span>" if owned != "–" else ""
    return f"<span class='vc'><b class='{cls}'>{escape(r['value_text'])}</b>{cap}{own}</span>"


def row(r: dict, gameweeks: list[int], last_gameweek: int | None) -> str:
    pid = int(r["player_id"])
    off = bool(r.get("hidden", False))
    tags = ""
    if r.get("flag"):
        tags += f"<span class='tg fl'>{escape(r['flag'])}</span>"
    price_word = PRICE_MARKS.get(r.get("price_mark") or "", "")  # step 1.9's mark, as today
    if price_word:  # the arrows in amber ("look here"), "locked" grey: step 1.9's rule, as today
        cls = "tg pm lk" if r.get("price_mark") == "locked" else "tg pm"
        tags += f"<span class='{cls}'>{escape(price_word)}</span>"
    meta = f"{escape(str(r['club']))} · £{r['price']:.1f}m · {PLV.points(r['to_gw38'])} to GW38"
    if off:
        news = r.get("news") or ""
        third = f"<span class='sf news'>Hidden by FPL{': ' + escape(str(news)) if news else ''}</span>"
    else:
        third = so_far(r)
    pos = escape(str(r["position"]))
    return (f"<div class='pr{' off' if off else ''}' role='listitem' data-pid='{pid}'>"
            f"<div class='top'><div class='who'><div class='nm'>{link(pid, r['name'])}{tags}</div>"
            f"<div class='mt'>{pos} · {meta}</div></div>{value_cell(r)}</div>"
            f"<div class='bot'>{third}{cells(r, gameweeks, last_gameweek)}</div></div>")


def key(last_gameweek: int | None, gameweeks: list[int]) -> str:
    """The key: the outlined cell, the heat steps (docs/design.md: under 2, 2–3, 3–4, 4–5, 5 and more)."""
    parts = []
    if last_gameweek is not None:
        parts.append(f"<span><i class='c ls'>6</i>scored in GW{last_gameweek} (lime edge: 6 or more)</span>")
    if gameweeks:
        steps = "".join(f"<i class='c' style='background:{bg};color:{fg}'>{t}</i>"  # a cell of each step, as drawn
                        for bg, fg, t in zip(S.HEAT, S.HEAT_TEXT, KEY_SAMPLES))
        parts.append(f"<span>{steps}expected in GW{gameweeks[0]}–{gameweeks[-1]}: under 2, 2–3, 3–4, 4–5, "
                     "5 or more</span>")
    return f"<div class='lkey'>{''.join(parts)}</div>" if parts else ""


def players_list(t: pd.DataFrame, gameweeks: list[int], last_gameweek: int | None, header: str, sort: str,
                 sentence: str, source: str) -> str:
    """The list's card: the title from the sort, a header in the rows' own layout, the rows, the sentence, the
    back-test label (risk R4) and the key."""
    title = SORT_TITLES.get(sort, SORT_TITLES[V.DEFAULT_SORT])
    head = ("<div class='lh' aria-hidden='true'><div class='top'><span>Player · club · price · to GW38</span>"
            "<span>pts per extra £m · owned</span></div>"
            f"<div class='bot'><span>so far · vs model</span><span>{escape(header)}</span></div></div>")
    body = "".join(row(r._asdict(), gameweeks, last_gameweek) for r in t.itertuples(index=False))
    foot = f"<p class='note'>{escape(sentence)}</p>"
    if source:
        foot += f"<p class='note'>So far: points this season. vs model: so far − expected so far. {escape(source)}</p>"
    return (f"<div class='card'><h3>{escape(title)}</h3>{head}"
            f"<div class='plist' role='list'>{body}</div>{foot}{key(last_gameweek, gameweeks)}</div>")


def value_note(replacements: list[dict]) -> str:
    """The note under the list: the value rule (step 3d) and the replacement per position with his points."""
    repl = "; ".join(f"{escape(r['position'])}: {escape(r['name'])}, {PLV.points(r['points'])} pts, £{r['price']:.1f}m"
                     for r in replacements) or "–"
    return ("<b>Pts per extra £m</b> = (his points − the replacement's points) ÷ (his price − the replacement's price), "
            "to GW38. The replacement is the best cheap player at his position who starts most games, "
            "from the players you can pick in FPL. "
            f"Replacements this week: {repl}. "
            "<span class='floor'>Below floor</span> = he scores less than the replacement. "
            "\"With captain\" counts the gameweeks in which he has the top projection twice.")
