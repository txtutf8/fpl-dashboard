"""Step 11.1f: the HTML of Players (lean) and of its three Advanced screens (Points per extra £m, Hot and cold, Price
tonight). Pure functions: players_lean's and players_view's dicts in, HTML text out. No Streamlit here. Every text
from the data (names, clubs, FPL's news) is escaped.

The pictures: docs/design/lean-electric/05-players, 18-advanced-points-per-extra-m, 19-advanced-hot-and-cold and
20-advanced-price-tonight. Their sizes and spacing are in PLAYERS_LEAN_CSS (app/style.py); every colour is a name of
app/style.py.
Why the value map is an SVG image under HTML dots: Streamlit's st.html removes inline <svg> (step 11c), and the map's
lines are slanted. So the grid and the lines are an SVG image (a data address), and every dot is an HTML link on top
of it, placed in % of the plot. Background dots are decoration: hidden from screen readers and from the tab key
(decision 11 of the Forecast design); every player is in the list.
The map, the cards and the list are shown in the nav component (streamlit_app.show_nav): a tap on a link sets the
address in the app (no reload); without the script each link still works.
"""

from __future__ import annotations

import base64
from html import escape

from . import nav
from . import players_lean as PLE
from . import style as S

TONE = {PLE.GOOD: "good", PLE.BAD: "bad", PLE.MUTED: "muted", PLE.PLAIN: "", PLE.LOOK: "look"}
TAG_WORDS = {"SELL": "sell", "BUY": "buy", "YOURS": "yours"}
LOW_RING = 75.0  # % from the plot's top: from here down, the ring's two lines would reach the price axis


def link(pid: int) -> str:
    """A player's page, opened from Players (the header's back link returns here)."""
    return escape(nav.href("players", None, pid))


def _p(text: str, cls: str) -> str:
    return f"<p class='{cls}'>{escape(text)}</p>" if text else ""


def wrap(html: str) -> str:
    return f"<div class='pv'>{html}</div>"


def label(text: str, right: str = "") -> str:
    r = f"<span class='pv-lr'>{escape(right)}</span>" if right else ""
    return f"<div class='pv-lh'><p class='pv-lbl'>{escape(text)}</p>{r}</div>"


def title() -> str:
    return wrap("<p class='pv-title' role='heading' aria-level='1'>Players</p>")


# ---------- 2. the value map (picture 05) ----------

def map_svg(m: dict) -> str:
    """The grid and the lines as an SVG image (a data address). viewBox 0-100 on both axes, stretched to the plot's
    box; the strokes keep their width (non-scaling). Lime lines to the best values, dashed Slate to the top totals."""
    line = "vector-effect='non-scaling-stroke' fill='none'"
    parts = []
    for _, y in m["y_ticks"]:
        parts.append(f"<line x1='0' x2='100' y1='{y:.2f}' y2='{y:.2f}' stroke='{S.TRACK}' stroke-width='1' {line}/>")
    for ln in m["lines"]:
        style = (f"stroke='{S.LIME}' stroke-width='1.5'" if ln["kind"] == "best"
                 else f"stroke='{S.SLATE}' stroke-width='1.5' stroke-dasharray='3 3'")
        parts.append(f"<line x1='{ln['x1']:.2f}' y1='{ln['y1']:.2f}' x2='{ln['x2']:.2f}' y2='{ln['y2']:.2f}' {style} "
                     f"stroke-linecap='round' {line}/>")
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100' preserveAspectRatio='none'>"
           + "".join(parts) + "</svg>")
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def mark(d: dict) -> str:
    """One dot. A marked player (best, top): a link with his name next to it. A background dot: a link with no
    words, hidden from screen readers and from the tab key. The ring: the replacement's name and price under it."""
    pos = f"left:{d['x']:.2f}%;top:{d['y']:.2f}%"
    pid = d.get("player_id")
    if d["kind"] == "ring":
        name, _, rest = d["label"].partition(" · ")
        words = (f"<span class='pv-vl'>{escape(name)}<small>{escape(rest)}</small></span>" if d["label"] else "")
        tag = "a" if pid is not None else "span"
        href = f" href='{link(int(pid))}'" if pid is not None else ""
        low = " low" if d["y"] >= LOW_RING else ""  # near the plot's bottom: the name goes right of the ring
        return f"<{tag} class='pv-d ring{low}'{href} style='{pos}'>{words}</{tag}>"
    if d["kind"] == "back":
        return (f"<a class='pv-d back' href='{link(int(pid))}' aria-hidden='true' tabindex='-1' style='{pos}'></a>")
    words = (f"<span class='pv-vl {d['side']}' style='margin-top:{d['dy']:.0f}px'>{escape(d['label'])}</span>"
             if d["label"] else "")
    return f"<a class='pv-d {d['kind']}' href='{link(int(pid))}' style='{pos}'>{words}</a>"


def value_map(m: dict, right: str) -> str:
    """VALUE MAP with "points GW14–38" at the right, the plot, and the line under it (picture 05)."""
    head = label("VALUE MAP", right)
    if not m["count"]:
        return wrap(f"<section class='pv-map'>{head}{_p(m['caption'], 'pv-mnote')}</section>")
    yt = "".join(f"<span style='top:{y:.2f}%'>{escape(t)}</span>" for t, y in m["y_ticks"])
    xt = "".join(f"<span style='left:{x:.2f}%'>£{escape(t)}m</span>" for t, x in m["x_ticks"])
    dots = "".join(mark(d) for d in m["dots"]) + (mark(m["ring"]) if m["ring"] is not None else "")
    plot = (f"<div class='pv-vmap'><div class='pv-vy' aria-hidden='true'>{yt}</div>"
            f"<div class='pv-vplot'><img src='{map_svg(m)}' alt='{escape(m['alt'])}'>{dots}</div></div>"
            f"<div class='pv-vx' aria-hidden='true'>{xt}</div>")
    return wrap(f"<section class='pv-map' aria-label='Value map'>{head}{plot}"
                "<p class='pv-steep'>The steeper the line, the more points each extra £m buys.</p></section>")


# ---------- 3. BEST VALUE: the cards (picture 05) ----------

def chip(c) -> str:
    if not c:
        return ""
    kind, words = c
    return f"<span class='pv-chip {kind}'>{escape(words)}</span>"


def number(n: dict, cls: str = "pv-big") -> str:
    """The sort's number large, its unit beside it; under £0.5m above the replacement: muted, with the reason."""
    tone = "floor" if n["text"] == "Below floor" else TONE.get(n["tone"], "")
    unit = f"<span>{escape(n['unit'])}</span>" if n["unit"] else ""
    why = f"<span class='pv-why'>{escape(n['why'])}</span>" if n.get("why") else ""
    return f"<div class='{cls}'><b class='{tone}'>{escape(n['text'])}</b>{unit}</div>{why}"


def cards(c: dict) -> str:
    """The position's best values, 2 by 2, in the sort's order. Each card is a link to his page."""
    out = []
    for x in c["cards"]:
        out.append(f"<a class='pv-card' href='{link(x['player_id'])}'><div class='pv-ctop'>"
                   f"<span class='pv-ini' aria-hidden='true'>{escape(x['initials'])}</span>{chip(x['chip'])}</div>"
                   f"<div><span class='pv-cname'>{escape(x['name'])}</span><span class='pv-cline'>"
                   f"{escape(x['line'])}</span></div>{number(x['number'])}</a>")
    grid = f"<div class='pv-cards'>{''.join(out)}</div>" if out else ""
    return wrap(grid + _p(c["line"], "pv-cnote"))


def best_label() -> str:
    return wrap(label("BEST VALUE"))


# ---------- 5. the lighter list ----------

def tags(ts: list) -> str:
    return "".join(f"<span class='pv-tg {kind}'>{escape(words)}</span>" for kind, words in ts)


def players_list(rows: list[dict]) -> str:
    """One line per player: name and tags; club · price; the sort's number. Each row is a link to his page."""
    out = []
    for r in rows:
        n = r["number"]
        tone = "floor" if n["text"] == "Below floor" else TONE.get(n["tone"], "")
        unit = f"<span>{escape(n['unit'])}</span>" if n["unit"] else ""
        why = f"<span class='pv-rwhy'>{escape(n['why'])}</span>" if n.get("why") else ""
        out.append(f"<a class='pv-row{' off' if r['hidden'] else ''}' href='{link(r['player_id'])}'>"
                   f"<span><span class='pv-rn'>{escape(r['name'])}{tags(r['tags'])}</span>"
                   f"<span class='pv-rl'>{escape(r['line'])}</span>{why}</span>"
                   f"<span class='pv-rv'><b class='{tone}'>{escape(n['text'])}</b>{unit}</span></a>")
    return wrap(f"<div class='pv-list' role='list' aria-label='Players'>{''.join(out)}</div>")


def line(text: str, cls: str = "pv-small") -> str:
    return wrap(_p(text, cls)) if text else ""


# ---------- 7. Advanced: Points per extra £m (picture 18) ----------

def _value_row(r: dict, premium: bool = False) -> str:
    num_cls = "pv-num floor" if r["tone"] == PLE.BAD else ("pv-num muted" if r["tone"] == PLE.MUTED else "pv-num")
    bar = (f"<div class='pv-bar' aria-hidden='true'><i class='{'faint' if premium else ''}' "
           f"style='width:{100 * r['share']:.1f}%'></i></div>")
    cap = f" · {escape(r['captain'])}" if r.get("captain") else ""
    return (f"<div class='pv-vrow'><div style='min-width:0'><div class='pv-vwho'>"
            f"<span class='pv-ini sm' aria-hidden='true'>{escape(r['initials'])}</span>"
            f"<span class='pv-vn'>{escape(r['name'])}</span><span class='pv-vc'>{escape(r['line'])}</span>"
            f"{chip(r['chip'])}</div>{bar}<div class='pv-gain'>{escape(r['gain'])}{cap}</div></div>"
            f"<div class='{num_cls}'>{escape(r['value'])}</div></div>")


def value_screen(v: dict) -> str:
    """BEST VALUE (the top 6), PREMIUMS, FOR COMPARISON (the 3 highest-priced), the sentence, HOW IT IS WORKED OUT
    for the first row, the small line."""
    if v["empty"] and not v["best"]:
        body = _p(v["empty"], "pv-text")
        if v["premiums"]:
            body += label("PREMIUMS, FOR COMPARISON") + "".join(_value_row(r, True) for r in v["premiums"])
        return wrap(f"<section class='hero pv-hero'>{body}</section>" + _p(v["small"], "pv-small"))
    best = label("BEST VALUE", "points per £m") + "".join(_value_row(r) for r in v["best"])
    prem = ""
    if v["premiums"]:
        prem = ("<div class='pv-lh' style='padding:14px 0 2px 0'><p class='pv-lbl'>PREMIUMS, FOR COMPARISON</p></div>"
                + "".join(_value_row(r, True) for r in v["premiums"]))
    card = f"<section class='hero pv-hero' aria-label='Best value'>{best}{prem}{_p(v['sentence'], 'pv-sent')}</section>"
    w = v["worked"]
    sum_ = ""
    if w is not None:
        sum_ = (f"<section class='pv-sec'>{label('HOW IT IS WORKED OUT')}<div class='pv-sum'>"
                f"<div><span>{escape(w['name'])}, points to GW38</span><span>{w['points']:.1f}</span></div>"
                f"<div class='m'><span>minus {escape(w['replacement'])}</span>"
                f"<span>− {w['replacement_points']:.1f}</span></div>"
                f"<div class='t'><span>extra points</span><span>{PLE.points(w['extra_points'])}</span></div>"
                f"<div class='m'><span>extra price, £{w['price']:.1f}m − £{w['replacement_price']:.1f}m</span>"
                f"<span>÷ {w['extra_price']:.1f}</span></div>"
                f"<div class='t r'><span>points per extra £m</span><span>{escape(w['value'])}</span></div></div>"
                f"</section>")
    return wrap(card + sum_ + _p(v["small"], "pv-small"))


# ---------- 8. Advanced: Hot and cold (picture 19) ----------

def _at(x: float, low: float, high: float) -> float:
    return 100.0 * (float(x) - low) / (high - low) if high > low else 50.0


def _scale(h: dict) -> str:
    ticks = "".join(f"<span style='left:{_at(t, h['low'], h['high']):.1f}%'>{escape(PLE.signed(t, 0))}</span>"
                    for t in h["ticks"])
    return (f"<div class='pv-scale' aria-hidden='true'><span></span><span class='pv-ticks'>{ticks}</span>"
            "<span></span></div>")


def _gap_row(r: dict, h: dict) -> str:
    """One player: name and tag, the line under it, the bar from 0 to his gap (none with no gap), the gap."""
    low, high = h["low"], h["high"]
    zero = _at(0, low, high)
    at = _at(r["gap"], low, high) if r["gap"] is not None else zero
    left, width = min(zero, at), abs(at - zero)
    avg = (f"<span class='avg' style='left:{_at(h['average'], low, high):.1f}%'></span>"
           if h["average"] is not None else "")
    tone = TONE.get(r["tone"], "")
    tag = (f"<span class='pv-tag {TAG_WORDS[r['tag']]}'>{escape(TAG_WORDS[r['tag']])}</span>" if r["tag"] else "")
    bar_words = f"{r['gap_text']} points against the model" if r["gap"] is not None else PLE.NO_MATCHES
    return (f"<div class='pv-grow'><div style='min-width:0'><div class='pv-gn'><span class='nm'>{escape(r['name'])}"
            f"</span>{tag}</div><div class='pv-gs'>{escape(r['sub'])}</div></div>"
            f"<div class='pv-gbar' role='img' aria-label='{escape(bar_words)}'>"
            f"<span class='z' style='left:{zero:.1f}%'></span>{avg}"
            + (f"<span class='b {tone or 'muted'}' style='left:{left:.1f}%;width:{max(width, 0.6):.1f}%'></span>"
               if r["gap"] is not None else "") + "</div>"
            f"<div class='pv-gv {tone}'>{escape(r['gap_text'])}</div></div>")


def hot_key(h: dict) -> str:
    avg = (f"<span><i class='dash'></i>{escape(h['average_text'])}, the regulars' average</span>"
           if h["average"] is not None else "")
    return wrap(f"<div class='pv-key' aria-hidden='true'><span><i class='good'></i>scored more than expected</span>"
                f"<span><i class='bad'></i>less</span>{avg}</div>")


def hot_screen(h: dict) -> str:
    """The key, PLAYERS YOU'RE LOOKING AT with the call's sentence (or the line to add a team ID), WHOLE LEAGUE with
    the club sentence, WHAT IT MEANS and the small line (R4)."""
    if h["loading"]:
        return wrap(_p("Expected so far is loading (about 30 seconds after new data). This screen fills in by itself.",
                       "pv-text"))
    looking = "".join(_gap_row(r, h) for r in h["looking"]) or _p("No player to show yet.", "pv-sent")
    notes = _p(h["call"], "pv-sent") + _p(h["note"], "pv-sent")
    card1 = (f"<section class='hero pv-hero tight' aria-label=\"Players you're looking at\">"
             f"{label('PLAYERS YOU’RE LOOKING AT')}{_scale(h)}{looking}{notes}</section>")
    ahead = "".join(_gap_row(r, h) for r in h["ahead"])
    behind = "".join(_gap_row(r, h) for r in h["behind"])
    league = ((f"<p class='pv-sub good'>Furthest ahead</p>{ahead}" if ahead else "")
              + (f"<p class='pv-sub bad' style='margin-top:10px'>Furthest behind</p>{behind}" if behind else "")
              or _p("No regular starter yet (600+ minutes).", "pv-sent"))
    card2 = (f"<section class='hero pv-hero tight' style='margin-top:14px' aria-label='Whole league'>"
             f"{label('WHOLE LEAGUE', '600+ minutes')}{_scale(h)}{league}{_p(h['clubs'], 'pv-sent')}</section>")
    means = (f"<section class='pv-sec'>{label('WHAT IT MEANS')}{_p(h['means'], 'pv-text')}"
             f"{_p(h['small'], 'pv-small')}</section>")
    return hot_key(h) + wrap(card1 + card2 + means)


# ---------- 9. Advanced: Price tonight (picture 20) ----------

def price_key() -> str:
    return wrap("<div class='pv-key' aria-hidden='true'><span><i class='good'></i>tonight</span>"
                "<span><i class='dim'></i>in 3 nights, if the trend holds</span>"
                "<span><i class='dash'></i>±100%: the price changes</span></div>")


def _gauge_scale() -> str:
    fall, rise = PLE.gauge(-100.0), PLE.gauge(100.0)
    return (f"<div class='pv-scale p' aria-hidden='true'><span></span><span class='pv-ticks'>"
            f"<span class='bad' style='left:{fall:.1f}%'>fall</span><span style='left:50%'>0</span>"
            f"<span class='good' style='left:{rise:.1f}%'>rise</span></span><span class='r'>tonight</span></div>")


def _bar(at: float | None, tone: str, dim: bool = False) -> str:
    if at is None:
        return ""
    left, width = min(50.0, at), abs(at - 50.0)
    return (f"<span class='b {tone}{' dim' if dim else ''}' style='left:{left:.1f}%;width:{max(width, 0.6):.1f}%'>"
            "</span>")


def _price_row(r: dict) -> str:
    tone = TONE.get(r["tone"], "") or "plain"
    w = r["when"]
    tag = f"<span class='pv-tag {TAG_WORDS[r['tag']]}'>{escape(TAG_WORDS[r['tag']])}</span>" if r["tag"] else ""
    later_tone = tone
    if r["later"] is not None:
        later_tone = "good" if r["later"] >= PLE.gauge(100.0) else "bad" if r["later"] <= PLE.gauge(-100.0) else tone
    gauge = (f"<div class='pv-gauge' role='img' aria-label='{escape(r['figure'])} tonight'><span class='tr'></span>"
             f"<span class='z' style='left:50%'></span><span class='up' style='left:{PLE.gauge(100.0):.1f}%'></span>"
             f"<span class='dn' style='left:{PLE.gauge(-100.0):.1f}%'></span>"
             f"{_bar(r['later'], later_tone, True)}{_bar(r['tonight'], tone)}</div>")
    fig_cls = TONE.get(r["tone"], "") if r["figure"] != "–" else "muted"
    return (f"<div class='pv-prow'><div style='min-width:0'><div class='pv-gn'><span class='nm'>{escape(r['name'])}"
            f"</span>{tag}</div><div class='pv-gs {TONE.get(w['tone'], '')}'>{escape(w['text'])}</div></div>"
            f"{gauge}<div class='pv-pv {fig_cls}'>{escape(r['figure'])}</div></div>")


def _league_row(r: dict) -> str:
    return (f"<div class='pv-lrow'><span><strong>{escape(r['name'])}</strong> <span class='s'>{escape(r['sub'])}</span>"
            f"</span><span class='f {TONE.get(r['tone'], '')}'>{escape(r['figure'])}</span></div>")


def score(sc: dict) -> str:
    """HOW GOOD IS FPL'S FORECAST: two tiles, the sentence, then each night and each likelihood in a fold-out."""
    head = label("HOW GOOD IS FPL'S FORECAST")
    if sc["state"] == "loading":
        return f"<section class='pv-sec'>{head}{_p(sc['sentence'], 'pv-sent')}</section>"
    if sc["state"] == "none":
        fold = _fold(sc) if sc["nights"] else ""
        return f"<section class='pv-sec'>{head}{_p(sc['sentence'], 'pv-sent')}{fold}</section>"
    tiles = (f"<div class='pv-tiles'><div class='pv-tile'><b class='{'good' if sc['seen_good'] else ''}'>"
             f"{escape(sc['seen'])}</b><span>{escape(sc['seen_text'])}</span></div>"
             f"<div class='pv-tile'><b>{escape(sc['tipped'])}</b><span>{escape(sc['tipped_text'])}</span></div></div>")
    return f"<section class='pv-sec'>{head}{tiles}{_p(sc['sentence'], 'pv-sent')}{_fold(sc)}</section>"


def _fold(sc: dict) -> str:
    """Each night (the newest first) and each likelihood, in a fold-out (step 1.9's list and table on Record)."""
    nights = "".join(f"<li><b>{escape(n['day'])}</b><span>{escape(n['line'])}</span></li>" for n in sc["nights"])
    lk = ""
    if sc["likelihood"]:
        lk = ("<p class='pv-sub muted' style='margin-top:10px'>Per likelihood (FPL's own, −5 to +5)</p>"
              "<div class='pv-lk h'><span>Likelihood</span><span>Players</span><span>Happened</span>"
              "<span>Foreseen</span></div>"
              + "".join(f"<div class='pv-lk'><span>{escape(x['likelihood'])}</span><span>{escape(x['players'])}"
                        f"</span><span>{escape(x['happened'])}</span><span>{escape(x['foreseen'])}</span></div>"
                        for x in sc["likelihood"]))
    return (f"<details class='pv-fold'><summary>Each night<span class='chev' aria-hidden='true'>›</span></summary>"
            f"<div class='pv-fbody'><p class='pv-sub muted'>The newest nights</p><ul class='pv-nights'>{nights}</ul>"
            f"{lk}{_p(sc['note'], 'pv-small')}</div></details>")


def price_screen(p: dict) -> str:
    """The key, R16's amber note, THIS WEEK'S MOVES, YOUR SQUAD, WHOLE LEAGUE TONIGHT, HOW GOOD IS FPL'S FORECAST."""
    out = [_p(p["note"], "pv-amber")]
    if p["empty"]:
        out.append(_p(p["empty"], "pv-text"))
        return price_key() + wrap("".join(out) + score(p["score"]))
    if not p["rows_hidden"]:
        if p["no_id"]:
            out.append(_p(p["no_id"], "pv-text"))
        else:
            moves = "".join(_price_row(r) for r in p["moves"])
            buys = "".join(_p(t, "pv-sent") for t in p["buys_text"])
            out.append(f"<section class='hero pv-hero tight' aria-label=\"This week's moves\">"
                       f"{label('THIS WEEK’S MOVES')}{_gauge_scale() if moves else ''}{moves}{buys}"
                       f"{_p(p['moves_note'], 'pv-sent')}</section>")
            squad = "".join(_price_row(r) for r in p["squad"])
            out.append(f"<section class='hero pv-hero tight' style='margin-top:14px' aria-label='Your squad'>"
                       f"{label('YOUR SQUAD', 'change due in 3 nights')}{_gauge_scale() if squad else ''}{squad}"
                       f"{_p(p['squad_line'], 'pv-sent')}</section>")
        rise = "".join(_league_row(r) for r in p["league_rise"]) or _p("No player is due to rise tonight.", "pv-sent")
        fall = "".join(_league_row(r) for r in p["league_fall"]) or _p("No player is due to fall tonight.", "pv-sent")
        out.append(f"<section class='hero pv-hero tight' style='margin-top:14px' aria-label='Whole league tonight'>"
                   f"{label('WHOLE LEAGUE TONIGHT', p['league_count'])}<p class='pv-sub good'>Rise</p>{rise}"
                   f"<p class='pv-sub bad' style='margin-top:10px'>Fall, the {PLE.LEAGUE} surest</p>{fall}</section>")
    sc = score(p["score"])
    return price_key() + wrap("".join(out) + sc + _p(p["small"], "pv-small"))
