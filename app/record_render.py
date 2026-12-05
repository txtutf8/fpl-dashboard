"""Step 11.1c: the HTML of Record (lean), Spot check and Back-test by season. Numbers in (record_lean.py), HTML out.
No Streamlit here. Every text from the data (names, clubs) is escaped.

The pictures: docs/design/lean-electric/07 to 12 (Record, each row open) and 23 (Spot check). Their sizes and
spacing are in RECORD_CSS (app/style.py); every colour is a name of app/style.py.
A tap on a row, a circle or a spot check button is a button with data-tap: the page's record component sends its value
back (app/streamlit_app.py). Links (the Advanced metrics row) are plain links that set the address.
"""

from __future__ import annotations

import base64
import math
from html import escape

import pandas as pd

from . import record_lean as L
from . import style as S
from . import times
from .render import MINUS, num, pct, signed

TONE_CLASS = {L.GOOD: "good", L.BAD: "bad", L.LOOK: "look", L.MUTED: "muted"}
CHEVRON = {True: "⌃", False: "⌄"}


def _img(svg: str) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def _int(x) -> str:
    return "–" if x is None or pd.isna(x) else f"{int(round(float(x))):d}".replace("-", MINUS)


# ---------- 1. the test: the ring ----------

RING_R, RING_W, RING_C = 52, 11, 2 * math.pi * 52
PART = 47.5  # the picture's part length on the 326.7 circle: six parts with a small gap


RING_COLOURS = {"pass": S.GOOD, "fail": S.BAD, "no data": S.FAINT, "not yet": S.TRACK}


def part_colour(state: str) -> tuple[str, float]:
    """(colour, opacity) of one part: "provisional pass" is good at 55%, "provisional fail" bad at 55%."""
    if state.startswith("provisional "):
        return RING_COLOURS.get(state.split(" ", 1)[1], S.FAINT), L.PROVISIONAL_SHARE
    return RING_COLOURS.get(state, S.TRACK), 1


def ring_svg(parts: list[dict]) -> str:
    """Six parts round a circle (picture 07): good for a pass, bad for a fail, each at 55% while provisional; Faint for
    no data; Track for not yet. An SVG image (st.html keeps no inline svg)."""
    n = max(len(parts), 1)
    step = 360 / n
    length = RING_C / n - (RING_C / 6 - PART)
    out = []
    for i, p in enumerate(parts):
        colour, opacity = part_colour(p["state"])
        rot = -90 + 3.5 + i * step
        out.append(f"<circle cx='64' cy='64' r='{RING_R}' fill='none' stroke='{colour}' stroke-opacity='{opacity}' "
                   f"stroke-width='{RING_W}' stroke-dasharray='{length:.1f} {RING_C:.1f}' "
                   f"transform='rotate({rot:.1f} 64 64)'/>")
    if not parts:
        out.append(f"<circle cx='64' cy='64' r='{RING_R}' fill='none' stroke='{S.TRACK}' stroke-width='{RING_W}'/>")
    return _img("<svg xmlns='http://www.w3.org/2000/svg' width='128' height='128' viewBox='0 0 128 128'>"
                + "".join(out) + "</svg>")


def test_card(r: dict) -> str:
    """The test (SURFACE_HERO): the ring with our newest typical error in its centre, the words beside it."""
    centre = num(r["centre"], 2)
    sub = "off per player" if r["centre"] is not None else "no week scored"
    vs = ""
    v = r.get("versus")
    if v is not None and v["fpl"] is not None:
        cls = {"ahead": "good", "behind": "bad"}.get(v["word"], "muted")
        vs = (f"<p class='rc-vs'>GW{v['gameweek']}: <strong class='{cls}'>{escape(v['word'])}</strong>, "
              f"{num(v['ours'], 2)} vs FPL's {num(v['fpl'], 2)}</p>")
    elif v is not None:
        vs = f"<p class='rc-vs'>GW{v['gameweek']}: {num(v['ours'], 2)}; no FPL number</p>"
    lines = "".join(f"<p class='rc-small'>{escape(x)}</p>" for x in r["lines"])
    alt = escape(r["alt"] or "The test")
    return (f"<section class='hero rc-test' aria-label='The test'>"
            f"<div class='rc-ring' role='img' aria-label='{alt}'><img src='{ring_svg(r['parts'])}' alt='' "
            f"width='128' height='128'><div class='rc-centre'><span class='rc-num'>{centre}</span>"
            f"<span class='rc-off'>{sub}</span></div></div>"
            f"<div class='rc-words'><p class='rc-lbl'>{escape(r['label'])}</p>"
            f"<p class='rc-head'>{escape(r['headline'])}</p>{vs}{lines}</div></section>")


# ---------- 2. the rows ----------

def word(w: str) -> str:
    cls = TONE_CLASS[L.WORDS[w]]
    return f"<span class='rc-word {cls}'><span class='rc-dot' aria-hidden='true'></span>{escape(w)}</span>"


def row(r: L.Row, is_open: bool, body: str, prefix: str = "open") -> str:
    """One row: a button (title, value line, status word, chevron) and, when open, its chart under it."""
    rid = f"rc-{prefix}-{r.key}"
    head = (f"<button type='button' class='rc-rowbtn' data-tap='{prefix}:{r.key}' aria-expanded='{str(is_open).lower()}'"
            f" aria-controls='{rid}'><span class='rc-t'><span class='rc-title'>{escape(r.title)}</span>"
            f"<span class='rc-val'>{escape(r.value)}</span></span>{word(r.word)}"
            f"<span class='rc-chev' aria-hidden='true'>{CHEVRON[is_open]}</span></button>")
    inner = f"<div class='rc-body' id='{rid}'>{body}</div>" if is_open else ""
    return f"<div class='rc-row{' open' if is_open else ''}'>{head}{inner}</div>"


def rows_block(rows: list[L.Row], open_key: str | None, prefix: str = "open", title: str = "WHAT'S BEHIND IT",
               hint: str = "Tap a row. One opens at a time.") -> str:
    out = [row(r, r.key == open_key, BODIES[r.key](r) if r.key == open_key else "", prefix) for r in rows]
    head = (f"<p class='rc-lbl'>{escape(title)}</p><p class='rc-hint'>{escape(hint)}</p>" if title else "")
    label = escape(title.capitalize() if title else "The back-test, row by row")
    return f"<section class='rc-behind' aria-label='{label}'>{head}<div class='rc-rows'>{''.join(out)}</div></section>"


def _line(text: str, cls: str = "rc-note") -> str:
    return f"<p class='{cls}'>{text}</p>" if text else ""


def _sub(text: str) -> str:
    return f"<p class='rc-subhd'>{escape(text)}</p>"


# ---------- How far off (picture 07) ----------

def _bar_scale(values: list[float]) -> float:
    top = max([v for v in values if v is not None] + [0.5])
    s = math.ceil(top / 0.5) * 0.5
    return s + 0.5 if s - top < 1e-9 else s


def error_bars(bars: list[tuple[str, float | None, str]]) -> str:
    """Three bars: ours in good, the season average and FPL's own in Slate (decision 9). Shorter is better."""
    scale = _bar_scale([v for _, v, _ in bars])
    out = []
    for i, (label, value, tone) in enumerate(bars):
        w = 0 if value is None else 100 * value / scale
        fill = S.GOOD if tone == L.GOOD else S.SLATE
        strong = " b" if i == 0 else ""
        out.append(f"<div class='rc-ebar{strong}'><span>{escape(label)}</span><span class='rc-track'>"
                   f"<span style='width:{w:.1f}%;background:{fill}'></span></span><span class='rc-n'>{num(value, 2)}"
                   f"</span></div>")
    return f"<div class='rc-ebars' role='img' aria-label='{_bars_alt(bars)}'>{''.join(out)}</div>"


def _bars_alt(bars) -> str:
    return escape("Typical error: " + ", ".join(f"{a} {num(v, 2)}" for a, v, _ in bars) + ". Shorter is better.")


def _vs(parts: list[tuple[str, object]], d: int = 2) -> str:
    return " · ".join(f"{label} {num(v, d)}" for label, v in parts if v is not None and not pd.isna(v))


def bands_grid(b: pd.DataFrame) -> str:
    """The typical error by real points (step 4.2's four bands): ours, FPL's, the season average's."""
    if b is None or b.empty:
        return ""
    head = ("<div class='rc-grid rc-ghead'><span>Real points</span><span>Players</span><span>Ours</span>"
            "<span>FPL</span><span>Avg</span></div>")
    rows = "".join(f"<div class='rc-grid'><span>{escape(str(r.label))}</span><span>{int(r.rows):,}</span>"
                   f"<span><b>{num(r.rmse, 2)}</b></span><span>{num(r.rmse_fpl, 2)}</span>"
                   f"<span>{num(r.rmse_season_average, 2)}</span></div>" for r in b.itertuples(index=False))
    return _sub("Typical error by real points") + f"<div class='rc-table'>{head}{rows}</div>"


def top_end_lines(s: dict | None, title: str = "Season so far") -> str:
    """R5: our top 20 and our captain against FPL's, the season average's and the best, over the season."""
    if not s:
        return ""
    t, c, e, r = s["top20"], s["captain"], s["rmse"], s["range"]
    share = "" if pd.isna(s["share_of_best"]) else f" ({pct(s['share_of_best'])} of best)"
    rng = (f"{pct(r['inside'], 1)} of real points inside p10–p90 · expected {pct(r['expected'], 1)}"
           if r else "no saved file with ranges yet")
    return (_sub(f"{title} · {s['gameweeks']} gameweek{'s' if s['gameweeks'] != 1 else ''}")
            + "<ul class='rc-list'>"
            + f"<li><b>Our top 20</b> {num(t['ours'], 2)} points per player · "
              f"{_vs([('FPL', t['fpl']), ('avg', t['average']), ('best', t['best'])])}{share}</li>"
            + f"<li><b>Our captain</b> {num(c['ours'], 1)} points per gameweek · "
              f"{_vs([('FPL', c['fpl']), ('avg', c['average']), ('best', c['best'])], 1)}</li>"
            + f"<li><b>Typical error</b> {num(e['ours'], 2)} · "
              f"{_vs([('FPL', e['fpl']), ('season avg', e['average'])]) or '–'}</li>"
            + f"<li><b>Range</b> {rng}</li></ul>" + _line(escape(TOP_END_NOTE)))


# Step 4.2's scoreboard note, kept with its numbers (step 11.1c).
TOP_END_NOTE = ("Top 20: the real points per player of the 20 highest projections. Captain: the real points × 2 of the "
                "number 1 (0 if he did not play). Typical error: on the same players as FPL's number. Points are whole "
                "numbers, so about 93% inside p10–p90 is expected, not 80%.")


def key_lines(k: dict | None, fpl_note: str = "FPL's own projection is saved only from GW13 of 2026/27.") -> str:
    """Step 5's four key numbers: the average error (the easy number to read), the bias, the top-10 hit rate, and our
    average error against FPL's on FPL's rows."""
    if k is None:
        return ""
    top10 = "–" if k["top10"] is None else f"{10 * k['top10']:.1f} of 10"
    fpl = (f"ours ±{k['ours_on_fpl']:.2f} vs FPL's ±{k['fpl']:.2f} on {k['fpl_rows']:,} player-gameweeks"
           if k["fpl"] is not None else fpl_note)
    return ("<ul class='rc-list'>"
            f"<li><b>Average error</b> ±{k['mae']:.2f} points per player per gameweek · {k['gameweeks']} gameweeks, "
            f"{k['rows']:,} player-gameweeks</li>"
            f"<li><b>Overall bias</b> {signed(k['bias'])} (+ = model too high)</li>"
            f"<li><b>Top-10 hit rate</b> {top10} of our top 10 were in the real top 10</li>"
            f"<li><b>Against FPL's projection</b> {fpl}</li></ul>")


def _paren(parts: list[tuple[str, object]], d: int = 2, tail: str = "") -> str:
    """" (FPL 4.40, best 5.40)", or "" when no number is known."""
    text = ", ".join(f"{label} {num(v, d)}" for label, v in parts if v is not None and not pd.isna(v))
    return f" ({text}{tail})" if text else ""


def week_lines(g: pd.DataFrame) -> str:
    """One line per scored live gameweek (step 4.2), newest first; step 3e's "rebuilt" and "no saved or rebuilt
    file"."""
    if g is None or g.empty:
        return ""
    out = []
    for r in g.itertuples(index=False):
        bar = "" if pd.isna(r.bar) else str(r.bar)
        cls = {"pass": "good", "fail": "bad"}.get(bar, "muted")
        made = L.RV.source_text(getattr(r, "source", None), getattr(r, "data_age_hours", None))
        made = f" · {escape(made)}" if made else ""
        if getattr(r, "source", None) == "missing":
            out.append(f"<li><b>GW{int(r.gameweek)}</b>{made} · <span class='{cls}'>{escape(bar) or '–'}</span></li>")
            continue
        cap = "–" if pd.isna(r.ours_points) else f"{escape(str(r.ours_name))} {num(r.ours_points, 0)}"
        best = f", {escape(str(r.best_name))}" if not pd.isna(r.best_name) else ""
        rng = (f" · range {pct(r.inside)}" + (f" (expected {pct(r.expected)})" if not pd.isna(r.expected) else "")
               if not pd.isna(r.inside) else "")
        top = _paren([("FPL", r.fpl_top20), ("best", r.best_top20)])
        capb = _paren([("FPL", r.fpl_points), ("best", r.best_points)], 0, best)
        out.append(f"<li><b>GW{int(r.gameweek)}</b>{made} · <span class='{cls}'>{escape(bar) or '–'}</span>"
                   f"<span class='rc-subl'>Error {num(r.rmse, 2)}{_paren([('FPL', r.rmse_fpl)])}{rng}</span>"
                   f"<span class='rc-subl'>Top 20 {num(r.ours_top20, 2)}{top} · captain {cap}{capb}</span></li>")
    return _sub("Week by week") + f"<ul class='rc-list rc-weeks'>{''.join(out)}</ul>"


def body_how_far(r: L.Row) -> str:
    b = r.body
    if "label" in b:  # Back-test by season: step 5's key numbers and step 4.2's scoreboard of one season
        what = L.RV.season_label(b["season"])
        return (_line(escape(b["label"]), "rc-note rc-plain") + top_end_lines(b["totals"], f"Back-test, {what}")
                + key_lines(b["key"]) + bands_grid(b["bands"]))
    if "bars" not in b:
        return _line(escape(b.get("backtest", "")))
    m = b.get("mae")
    mae = (f"Average error, GW{b['gameweek']}: ours {num(m['ours'], 2)} · season average {num(m['average'], 2)} · "
           f"FPL's own {num(m['fpl'], 2)}. The easy number to read; the typical error weighs big misses more."
           if m else "")
    return (f"<p class='rc-cap'>{escape(b['head'])}</p>{error_bars(b['bars'])}"
            f"{_line(escape(b['backtest']))}{_line(escape(mae), 'rc-note rc-plain')}{_line(escape(L.SAVED_LINE))}"
            f"{top_end_lines(b['totals'])}{key_lines(b['key'])}{bands_grid(b['bands'])}{week_lines(b['gameweeks'])}")


# ---------- Floor to ceiling (picture 08) ----------

def squares(inside: float) -> str:
    """100 squares: one per 1 in 100. In: Slate; out: a bad outline (a mark)."""
    n = max(0, min(100, int(round(100 * float(inside)))))
    cells = "<span class='sq'></span>" * n + "<span class='sq out'></span>" * (100 - n)
    return f"<div class='rc-squares' role='img' aria-label='{n} of 100 inside, {100 - n} outside'>{cells}</div>"


def body_floor(r: L.Row) -> str:
    b, rg = r.body, r.body.get("range")
    if rg is None:
        return _line(escape(b["backtest"]))
    gws = rg.get("gameweeks")
    live = (f"Live, {gws} scored gameweek{'s' if gws != 1 else ''}, {rg['rows']:,} player-gameweeks. "
            "Each square is 1 in 100.")
    return (f"<div class='rc-floor'>{squares(rg['inside'])}<p class='rc-big'><span>{pct(rg['inside'], 1)}</span><br>"
            f"of real scores landed between floor and ceiling. The promise was about {pct(rg['expected'])}.</p></div>"
            f"{_line(escape(b.get('label', live)))}{_line(escape(b['backtest'])) if 'backtest' in b else ''}")


# ---------- Too high or too low (picture 09) ----------

def dot_row(label: str, sub: str, value, thin: bool) -> str:
    """A band on a ±2 scale: the centre line, a Slate line from it, a white dot (dashed when thin), the gap."""
    if value is None or pd.isna(value):
        return (f"<div class='rc-dotrow'><div><b>{escape(label)}</b><span>{escape(sub)}</span></div>"
                f"<div class='rc-axis'><span class='mid'></span></div><b class='rc-gap'>–</b></div>")
    v = max(-L.BAND_SCALE, min(L.BAND_SCALE, float(value)))
    pos = 50 + 50 * v / L.BAND_SCALE
    left, width = (50, pos - 50) if v >= 0 else (pos, 50 - pos)
    dot = "dot thin" if thin else "dot"
    return (f"<div class='rc-dotrow'><div><b>{escape(label)}</b><span>{escape(sub)}</span></div>"
            f"<div class='rc-axis'><span class='mid'></span><span class='arm' style='left:{left:.1f}%;width:{width:.1f}%'>"
            f"</span><span class='{dot}' style='left:{pos:.1f}%'></span></div><b class='rc-gap'>{signed(value)}</b></div>")


def bands_chart(bands: pd.DataFrame) -> str:
    rows = "".join(dot_row(str(x.group), f"{int(x.rows):,}" if x.rows else "no rows",
                           x.difference if x.rows else None, bool(x.rows) and x.rows < L.BAND_ROWS)
                   for x in bands.itertuples(index=False))
    head = "<div class='rc-dirs' aria-hidden='true'><span>◀ too low</span><span>too high ▶</span></div>"
    thin = [f"The {x.group} row has only {int(x.rows):,} case{'s' if x.rows != 1 else ''}, too few to read."
            for x in bands.itertuples(index=False) if 0 < x.rows < L.BAND_ROWS]
    return (f"<div class='rc-dots' role='img' aria-label='{escape(_bands_alt(bands))}'>{head}{rows}</div>"
            + _line(escape(" ".join([f"Scale ±{L.BAND_SCALE:g} points."] + thin))))


def _bands_alt(bands: pd.DataFrame) -> str:
    parts = [f"{x.group}: {signed(x.difference)}" for x in bands.itertuples(index=False) if x.rows]
    return "Forecast minus real points, by forecast band: " + ", ".join(parts) + ". Plus means too high."


def position_lines(b: pd.DataFrame) -> str:
    """Bias by position (step 4): too high or too low by how much; the words say the way."""
    items = [f"<li><b>{p.position}</b> {escape(L.RV.bias_text(p.bias))}"
             + (f" · {int(p.rows):,} rows" if p.rows else "") + "</li>" for p in b.itertuples(index=False)]
    return f"<ul class='rc-list rc-cols'>{''.join(items)}</ul>"


def calibration_lines(c: pd.DataFrame) -> str:
    """Each band's average forecast and real points (step 4's calibration), under the dots."""
    items = [f"<li><b>{escape(str(x.group))}</b> forecast {num(x.projected, 2)} · real {num(x.actual, 2)}</li>"
             for x in c.itertuples(index=False) if x.rows]
    return f"<ul class='rc-list rc-cols'>{''.join(items)}</ul>" if items else ""


def body_bias(r: L.Row) -> str:
    b = r.body
    out = []
    if "loading" in b:
        out.append(_line(escape(b["loading"])))
    if "bands" in b:
        out += [bands_chart(b["bands"]), _line(escape(b["label"])), calibration_lines(b["bands"]),
                _sub("By position"), position_lines(b["positions"])]
    live = b.get("live")
    if live and live["rows"]:
        out += [_sub(f"Live, {L.RV.season_label(live['season'])}, {live['rows']:,} player-gameweeks"),
                _line("Too thin to judge until about GW20; shown so no number is lost."),
                bands_chart(live["bands"]), calibration_lines(live["bands"]), position_lines(live["positions"])]
    return "".join(out)


# ---------- Why we missed (picture 10) ----------

REASONS_NOTE = ("Injury after the deadline: a 75%+ chance to play, then 0 minutes. Minutes and rotation: 0 minutes, or "
                "the appearance points differ most. Else the part of the points that differs most in the direction of "
                "the miss.")


def body_why(r: L.Row) -> str:
    rs = r.body["reasons"]
    if rs is None or rs.empty:
        return _line("No scored gameweek yet.")
    top = max(float(x) for x in rs["share"]) or 1e-9
    bars = "".join(f"<div class='rc-rbar'><span>{escape(x.label)}</span><span class='rc-track'><span "
                   f"style='width:{100 * x.share / top:.1f}%;background:{S.SLATE}'></span></span>"
                   f"<span class='rc-n'>{pct(x.share)}</span></div>" for x in rs.itertuples(index=False))
    labels = r.body.get("top") or []
    names = ", ".join(labels[:-1]) + (" and " if len(labels) > 1 else "") + labels[-1] if labels else ""
    lead = (f"Share of all the error. {names[:1].upper() + names[1:].lower() if names else ''} make up "
            f"{pct(r.body.get('top_share', 0))}.")
    return f"<div class='rc-rbars'>{bars}</div>{_line(escape(lead))}{_line(escape(REASONS_NOTE))}"


# ---------- Biggest misses, Running hot (pictures 11 and 12) ----------

def track_row(x: dict, lo: float, hi: float, diamond_tone: bool, d: int = 0) -> str:
    """Dot (expected) to diamond (scored) on one scale; the line and the gap in good (ahead) or bad (behind)."""
    span = (hi - lo) or 1.0

    def at(v):
        return 100 * (max(lo, min(hi, v)) - lo) / span

    e, s = at(x["expected"]), at(x["scored"])
    tone = "good" if x["gap"] > 0 else ("bad" if x["gap"] < 0 else "muted")
    fill = {"good": S.GOOD, "bad": S.BAD, "muted": S.MUTED}[tone]
    left, width = min(e, s), abs(s - e)
    dia = f"background:{fill}" if diamond_tone else f"background:{S.TEXT}"
    gap = x["gap"]
    gap_text = f"{'+' if round(gap, d) > 0 else MINUS if round(gap, d) < 0 else ''}{abs(gap):.{d}f}"
    return (f"<div class='rc-trow'><div class='rc-who'><b>{escape(x['name'])}</b><span>{escape(x['sub'])}</span></div>"
            f"<div class='rc-line'><span class='base'></span><span class='arm' style='left:{left:.1f}%;width:"
            f"{width:.1f}%;background:{fill}'></span><span class='e' style='left:{e:.1f}%'></span>"
            f"<span class='s' style='left:{s:.1f}%;{dia}'></span></div>"
            f"<b class='rc-gap {tone}'>{gap_text}</b></div>")


def _track_alt(rows: list[dict]) -> str:
    return "; ".join(f"{x['name']}: expected {x['expected']:.1f}, scored {x['scored']:.0f}" for x in rows)


def body_misses(r: L.Row) -> str:
    rows = r.body["rows"]
    if not rows:
        return _line("No scored gameweek yet.")
    lo, hi = r.body["scale"]
    out = "".join(track_row(dict(x, sub=f"{x['sub']} · {x['expected']:.1f} → {x['scored']:.0f}"), lo, hi, True, 1)
                  for x in rows)
    note = f"{r.body['note']} Scale {lo:g}–{hi:g} points. The gap: scored − expected."
    return (f"<div class='rc-tracks' role='img' aria-label='{escape(_track_alt(rows))}'>{out}</div>"
            + _line(escape(note)))


def body_hot(r: L.Row) -> str:
    b = r.body
    if b.get("error"):
        return _line(escape(f"Expected so far did not load. Details: {b['error']}"))
    if b.get("loading"):
        return _line("Expected so far is loading (about 30 seconds). This row updates by itself.")
    if not b.get("ahead"):
        return _line("No regular starter (600+ minutes) yet.")
    lo, hi = b["scale"]
    ahead = "".join(track_row(x, lo, hi, False) for x in b["ahead"])
    behind = "".join(track_row(x, lo, hi, False) for x in b["behind"])
    return (f"<p class='rc-way good'>Furthest ahead</p><div class='rc-tracks' role='img' "
            f"aria-label='{escape(_track_alt(b['ahead']))}'>{ahead}</div>"
            f"<p class='rc-way bad'>Furthest behind</p><div class='rc-tracks' role='img' "
            f"aria-label='{escape(_track_alt(b['behind']))}'>{behind}</div>"
            + _line(escape(b.get("note", ""))) + _line(escape(b.get("source", ""))))


# ---------- the rows the pictures do not draw ----------

def luck_cell(label: str, gap, score) -> str:
    s = "" if score is None or pd.isna(score) else signed(score, 1)
    cls = "good" if (s and score > 0) else ("bad" if s else "muted")
    return f"{label} {signed(gap, 1)} <span class='{cls}'>({'score ' + s if s else 'no score'})</span>"


def body_luck(r: L.Row) -> str:
    lk, rarity = r.body["rows"], r.body.get("rarity")
    if lk is None or lk.empty:
        return _line("No players with minutes yet.")
    items = []
    for x in lk.itertuples(index=False):
        chance = f"{100 * x.chance:.1f}%" if x.chance >= 0.001 else "<0.1%"
        items.append(
            f"<li><div class='rc-lk'><b>{escape(str(x.name))}</b><span class='rc-rare'>How rare {escape(chance)} · "
            f"{escape(str(x.chance_of))}</span></div><span class='rc-subl'>{escape(str(x.position))} · "
            f"{int(x.goals)} goals from {x.xg:.1f} xG, {int(x.assists)} assists from {x.expected_assists:.1f}</span>"
            f"<span class='rc-subl'>{luck_cell('Goals − xG', x.goals_gap, x.goals_score)} · "
            f"{luck_cell('assists − exp.', x.assists_gap, x.assists_score)} · "
            f"{luck_cell('points − projected', x.points_gap, x.points_luck)}</span></li>")
    note = ("How rare: the chance that luck alone gives a gap this big or bigger. Rarest first. " + rarity_note(rarity)
            + "The score shows only with 2+ xG (or 2+ expected assists). A big luck score usually does not last. "
            "Most players return toward their xG.")
    return (_sub(f"Luck · {r.body.get('season', '')}") + f"<ul class='rc-list rc-luck'>{''.join(items)}</ul>"
            + _line(escape(note)))


def rarity_note(rarity: dict | None) -> str:
    if not rarity or not rarity.get("gaps"):
        return ""
    e = rarity["expected"]
    about = f"{e:.0f}" if e >= 1 else f"{e:.1f}"
    return (f"A rare gap is not proof of skill. Of {rarity['gaps']} gaps with 2+ xG or 2+ expected assists, "
            f"luck alone puts about {about} under {100 * rarity['cut']:.0f}%. Here: {rarity['rare']}. ")


def running_lines(lines: dict, names: dict) -> str:
    """Three running totals (Forecast decision 1): Model team solid Text, No transfers dashed Slate, FPL's numbers
    dotted Faint; each named at its end (HTML labels beside the image, pushed apart so they never overlap)."""
    if not lines:
        return ""
    w, h = 300, 120
    g0 = min(p[0][0] for p in lines.values())
    g1 = max(p[-1][0] for p in lines.values())
    top = max(max(t for _, t in p) for p in lines.values()) or 1
    styles = {"model": (S.TEXT, "", "2.25"), "hold": (S.SLATE, "6 4", "2"), "fpl": (S.FAINT, "1.5 4", "2.25")}

    def x(g):
        return 4 + (w - 8) * (g - g0) / max(g1 - g0, 1)

    def y(t):
        return h - 6 - (h - 12) * t / top

    parts, ends = [], []
    for team, pts in lines.items():
        colour, dash, width = styles.get(team, (S.MUTED, "", "2"))
        dash_attr = f" stroke-dasharray='{dash}'" if dash else ""
        parts.append(f"<polyline points='{' '.join(f'{x(g):.1f},{y(t):.1f}' for g, t in pts)}' fill='none' "
                     f"stroke='{colour}' stroke-width='{width}' stroke-linecap='round'{dash_attr}/>")
        ends.append([y(pts[-1][1]) / h * 100, names.get(team, team), pts[-1][1]])
    ends.sort(key=lambda e: e[0])
    for i in range(1, len(ends)):  # 13% apart at least (one line of 11 px text on 120 px)
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 13)
    labels = "".join(f"<span style='top:{min(t, 92):.1f}%'>{escape(n)} {v}</span>" for t, n, v in ends)
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' preserveAspectRatio='none'>"
           + "".join(parts) + "</svg>")
    alt = "Running totals: " + ", ".join(f"{n} {v}" for _, n, v in ends)
    return (f"<div class='rc-run' role='img' aria-label='{escape(alt)}'><img src='{_img(svg)}' alt=''>"
            f"<div class='rc-ends' aria-hidden='true'>{labels}</div></div>")


def body_model(r: L.Row) -> str:
    from src.fpl.optimizer import team as T
    b = r.body
    live = (f"<p class='rc-note prov'><b>{escape(b['live_line'])}</b> {escape(b['live_note'])}</p>"
            if b.get("live_line") else "")
    if "empty" in b:
        return live + _line(escape(b["empty"]))
    tiles = "".join(f"<li><b>{escape(a)}</b> {escape(v)} <span class='rc-subl'>{escape(s)}</span></li>"
                    for a, v, s in b["tiles"])
    chips = any(x.get("chip") for x in b["table"])
    weeks = []
    for x in b["table"]:
        pts = " · ".join(f"{escape(T.TEAM_NAMES[t])} {num(x[t], 0)}" for t in T.TEAMS)
        chip = f" · chip {escape(x['chip'] or '–')}" if chips else ""
        weeks.append(f"<li><b>GW{x['gameweek']}</b> {pts}<span class='rc-subl'>Move: {escape(x['move'])} · "
                     f"captain {escape(x['captain'])}{chip}</span></li>")
    return (live + running_lines(b["lines"], T.TEAM_NAMES) + f"<ul class='rc-list'>{tiles}</ul>"
            + _sub("By gameweek") + f"<ul class='rc-list rc-weeks'>{''.join(weeks)}</ul>" + _line(escape(b["note"])))


def body_compare(r: L.Row) -> str:
    c = r.body["table"]
    items = []
    for x in c.itertuples(index=False):
        if x.role == "main":
            better = "–"
        elif pd.notna(x.gameweeks) and x.gameweeks:
            better = f"in {int(x.better_gameweeks)} of {int(x.gameweeks)} gameweeks"
        else:
            better = "no shared gameweeks yet"
        diff = "" if pd.isna(x.rmse_difference) else f" ({signed(x.rmse_difference, 3)} vs main)"
        items.append(f"<li><b>{escape(str(x.variant))}</b> · {escape(str(x.role))} · from GW{x.start_gameweek}"
                     f"<span class='rc-subl'>Typical error {num(x.rmse, 3)}{diff} · average error {num(x.mae, 3)} · "
                     f"bias {signed(x.bias)} · top-5 picks {num(x.top5, 2)} · better than main: {better}</span></li>")
    note = ("\"Better\" = a lower typical error in that gameweek, on the same players. Not the average error: it "
            "favours projections that are too low, because most players score 0 or 1. All other rows show main.")
    return f"<ul class='rc-list'>{''.join(items)}</ul>" + _line(escape(note))


def _count_share(hits, whole, share) -> str:
    if whole is None or pd.isna(whole):
        return "–"
    return f"{int(hits)} of {int(whole)}" + (f" ({pct(share)})" if whole else "")


PRICE_NIGHTS = 7  # the newest nights in the row (step 1.9's card)
PRICE_NOTE = ("Each night: FPL's last hour file before 00:00 UK time forecast a rise (100% or more) or a fall (−100% or "
              "less). The real change: the price 3 hours or more after midnight. Happened: forecast changes that came "
              "true. Foreseen: real changes that FPL forecast. Locked players have no forecast change.")


def body_price(r: L.Row) -> str:
    score = r.body["score"]
    if score is None:
        return _line("Loading…")
    from src.fpl.record import prices
    text = prices.summary(score)
    out = [_line(escape(text[:1].upper() + text[1:]), "rc-note rc-plain")]
    n = score.nights
    if len(n):
        items = []
        for x in n.tail(PRICE_NIGHTS).iloc[::-1].itertuples(index=False):
            day = escape(times.calendar_day(x.night))
            if x.status != "scored":
                items.append(f"<li><b>{day}</b> <span class='muted'>{escape(str(x.status))}</span></li>")
                continue
            fc, rc = int(x.forecast_rises) + int(x.forecast_falls), int(x.real_rises) + int(x.real_falls)
            items.append(f"<li><b>{day}</b><span class='rc-subl'>forecast {fc} (▲{int(x.forecast_rises)} "
                         f"▼{int(x.forecast_falls)}) · happened {_count_share(x.hits, fc, x.happened_share)} · real "
                         f"{rc} (▲{int(x.real_rises)} ▼{int(x.real_falls)}) · foreseen "
                         f"{_count_share(x.hits, rc, x.forecast_share)}</span></li>")
        out.append(_sub("The newest nights") + f"<ul class='rc-list'>{''.join(items)}</ul>")
        lk = score.likelihood
        lk = lk[(lk["forecasts"] > 0) | (lk["real_changes"] > 0)] if len(lk) else lk
        if len(lk):
            head = ("<div class='rc-grid rc-g4 rc-ghead'><span>Likelihood</span><span>Players</span><span>Happened"
                    "</span><span>Foreseen</span></div>")
            rows = "".join(f"<div class='rc-grid rc-g4'><span>{int(x.likelihood):+d}</span><span>{int(x.players):,}"
                           f"</span><span>{_count_share(x.hits, x.forecasts, x.happened_share)}</span>"
                           f"<span>{_count_share(x.hits, x.real_changes, x.forecast_share)}</span></div>"
                           for x in lk.itertuples(index=False))
            out.append(_sub("Per likelihood (FPL's own, −5 to +5)") + f"<div class='rc-table'>{head}{rows}</div>")
    out.append(_line(escape(PRICE_NOTE)))
    return "".join(out)


SO_FAR_NOTE = ("Provisional. Bonus points can still change. The official score comes when FPL locks the gameweek. "
               "Only players whose every match has finished count; a match not started or still on is left out, "
               "never counted as 0. Not part of the bar until FPL locks it.")


def so_far_progress(p: dict, players: int | None = None) -> str:
    """"6 of 10 matches finished, 312 players counted. 1 match postponed." (step 4.5)"""
    text = f"{p['finished']} of {p['matches']} matches finished"
    if players is not None:
        text += f", {players:,} players counted"
    text += "."
    if p.get("postponed"):
        text += f" {p['postponed']} match{'es' if p['postponed'] > 1 else ''} postponed."
    return text


def body_so_far(r: L.Row) -> str:
    s = r.body["so"]
    if s is None:
        return _line(escape(r.body.get("message") or "")) + _line(escape(SO_FAR_NOTE))
    read = f" Read from FPL at {times.clock(s.fetched_at)}." if s.fetched_at is not None else ""
    if not s.has_file:
        return _line(escape(f"No saved projection for GW{s.gameweek}, so there is nothing to score. "
                            f"{so_far_progress(s.progress)}{read}")) + _line(escape(SO_FAR_NOTE))
    if not s.players:
        return _line(escape(f"{so_far_progress(s.progress, 0)} The numbers show when the first match has finished."
                            f"{read}")) + _line(escape(SO_FAR_NOTE))
    e, m, t, c = s.errors["rmse"], s.errors["mae"], s.top20, s.captain

    def who(x: dict) -> str:
        return "–" if x["name"] is None else f"{escape(x['name'])} {num(x['points'], 0)}"

    top_sub = (_vs([("FPL", t["fpl"]), ("avg", t["average"]), ("best", t["best"])])
               if not pd.isna(t["ours"]) else "needs 20 players counted")
    cap = f" · FPL: {who(c['fpl'])} · best: {who(c['best'])}" if c["best"]["name"] else ""
    return (_line(escape(so_far_progress(s.progress, s.players)) + escape(read), "rc-note rc-plain")
            + "<ul class='rc-list'>"
            + f"<li><b>Typical error</b> {num(e['ours'], 2)} · {_vs([('FPL', e['fpl']), ('season avg', e['average'])]) or '–'}</li>"
            + f"<li><b>Average error</b> {num(m['ours'], 2)} · {_vs([('FPL', m['fpl']), ('season avg', m['average'])]) or '–'}</li>"
            + f"<li><b>Our top 20</b> {num(t['ours'], 2)} points per player · {top_sub}</li>"
            + f"<li><b>Our captain</b> {who(c['ours'])}{cap}</li></ul>" + _line(escape(SO_FAR_NOTE)))


BODIES = {L.SO_FAR: body_so_far, L.HOW_FAR: body_how_far, L.FLOOR: body_floor, L.BIAS: body_bias, L.WHY: body_why,
          L.MISSES: body_misses, L.HOT: body_hot, L.LUCK: body_luck, L.MODEL: body_model, L.COMPARE: body_compare,
          L.PRICE: body_price}


# ---------- the screens ----------

def record(ring: dict, rows: list[L.Row], open_key: str | None, advanced_row: str, loading: str = "") -> str:
    """Record (picture 07): the test, the rows (one open), the Advanced metrics row, then R4's line."""
    wait = f"<p class='rc-small rc-wait' role='status'>{escape(loading)}</p>" if loading else ""
    return (f"<div class='rc'>{test_card(ring)}{wait}{rows_block(rows, open_key)}{advanced_row}"
            f"<p class='rc-r4'>{escape(L.R4_UNDER_ROW)}</p></div>")


def backtest(rows: list[L.Row], open_key: str | None, note: str = "") -> str:
    """Back-test by season: the rows of one season in the lean shape, one open at a time."""
    lead = f"<p class='rc-small'>{escape(note)}</p>" if note else ""
    return f"<div class='rc'>{lead}{rows_block(rows, open_key, prefix='bt', title='', hint='')}</div>"


DIFFERENT = "Something's different"


def spot(rows: list[dict], ticks: set[str], result: dict | None, last_gameweek: int | None, list_saved_at,
         gameweek: int | None = None) -> str:
    """Spot check (picture 23): the count, three player cards with five lines and a 44 px circle each, two buttons,
    the small line. Nothing is stored (lean decision 6)."""
    total = len(L.all_ticks(rows))
    done = len([t for t in ticks if t in L.all_ticks(rows)])
    share = 100 * done / total if total else 0
    line = ""
    if result is not None:
        line = (f"<p class='sc-result' role='status'><span class='sc-mark {'bad' if result['different'] else 'good'}'"
                f" aria-hidden='true'>{'!' if result['different'] else '✓'}</span>{escape(result['text'])}</p>")
    count = (f"<section class='hero sc-count' aria-label='This week'><div class='sc-top'><span>This week</span>"
             f"<b>{done} of {total}</b></div><div class='sc-bar' role='progressbar' aria-valuemin='0' "
             f"aria-valuemax='{total}' aria-valuenow='{done}'><span style='width:{share:.1f}%'></span></div>{line}"
             "</section>")
    cards = []
    for r in rows:
        lines = []
        for key, label, value in L.spot_lines(r, last_gameweek, gameweek):
            t = L.tick_id(r["player_id"], key)
            on = t in ticks
            news = (f"<span class='sc-news'>{escape(r['news'])}</span>" if key == "flag" and r.get("news") else "")
            lines.append(f"<div class='sc-line'><span class='sc-lab'>{escape(label)}</span><span class='sc-val'>"
                         f"{escape(value)}{news}</span><button type='button' class='sc-tick{' on' if on else ''}' "
                         f"data-tap='tick:{t}' aria-pressed='{str(on).lower()}' aria-label='{escape(r['name'])}: "
                         f"{escape(label)} matches the FPL app'><span aria-hidden='true'>{'✓' if on else ''}</span>"
                         "</button></div>")
        cards.append(f"<section class='sc-card' aria-label='{escape(r['name'])}'><div class='sc-who'><span "
                     f"class='sc-ini' aria-hidden='true'>{escape(L.initials(r['name']))}</span><div><b>"
                     f"{escape(r['name'])}</b><span>{escape(r['position'])} · {escape(r['club'])}</span></div></div>"
                     f"{''.join(lines)}</section>")
    if not cards:
        cards = ["<p class='rc-note'>No player list is saved.</p>"]
    buttons = ("<div class='sc-acts'><button type='button' class='sc-all' data-tap='act:all'>All match</button>"
               f"<button type='button' class='sc-diff' data-tap='act:diff'>{escape(DIFFERENT)}</button></div>")
    day = times.calendar_day(list_saved_at) if list_saved_at is not None else None
    data = (f"the player list saved {times.day_clock(list_saved_at)}" if day else "no saved player list")
    data += f" and the GW{last_gameweek} results" if last_gameweek else ""
    small = (f"<p class='rc-small sc-small'>Three players you can pick, chosen at random each week. Our data: {data}. "
             "FPL may have changed a price or a flag since then. Any other difference is a fault in the data.</p>")
    return f"<div class='rc sc'>{count}{''.join(cards)}{buttons if rows else ''}{small}</div>"
