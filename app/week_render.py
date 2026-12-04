"""Step 11d: the HTML of Week. Pure functions: week_view's dicts in, HTML text out. Every text from the data (names,
FPL's news) is escaped.

The drawings follow docs/design.md's visual grammar: a white dot is what the model expected, a diamond what was scored
(lime at 6 or more), the line between them lime (beat the forecast) or magenta (fell short), a Faint mark bar from floor
to ceiling, a dashed line for an average. The runs (decision 10): one bar per run from 0, lime above 0, magenta at 0 or
below. Every drawing is HTML boxes (st.html keeps no inline svg) with its words in a role="img" label and in a sentence.
"""

from __future__ import annotations

from html import escape

from src.fpl import live as L

from . import player_render as PR
from . import player_view as PV
from . import render as R
from . import times
from . import week_view as W

pct = PR.pct


def para(text: str, cls: str = "pnote") -> str:
    return f"<p class='{cls}'>{escape(text)}</p>" if text else ""


def wrap(html: str) -> str:
    """Every block of Week sits in the Player page's frame (fonts, links, notes)."""
    return f"<div class='pp wkp'>{html}</div>"


def card(body: str, title: str, note: str = "", kind: str = "plain", cls: str = "") -> str:
    foot = f"<p class='note'>{note}</p>" if note else ""
    head = f"<h3>{escape(title)}</h3>" if title else ""
    return f"<div class='card k-{kind}{' ' + cls if cls else ''}'>{head}{body}{foot}</div>"


# ---------- 1. the deadline ----------

def deadline(d: dict | None) -> str:
    """"GW14 DEADLINE", the time left in lime, the deadline in the reader's zone, a thin bar of the time gone."""
    if d is None:
        return wrap(card(para("No deadline is left this season.", "pnote muted"), "Deadline"))
    bar = ""
    if d["gone"] is not None:
        bar = (f"<div class='bar-track dlbar' role='img' aria-label='{100 * d['gone']:.0f}% of the time since the last "
               f"deadline has gone'><i style='width:{100 * d['gone']:.1f}%'></i></div>")
    body = (f"<div class='dl'><b class='left'>{escape(d['left'])}</b><span>left · {escape(times.day_clock(d['time']))}"
            f"</span></div>{bar}")
    return wrap(card(body, f"GW{d['gameweek']} deadline", cls="wdl"))


# ---------- 2. last week, or this week so far ----------

def mark(cls: str, x: float, lo: float, hi: float) -> str:
    return f"<i class='{cls}' style='left:{pct(x, lo, hi):.1f}%'></i>"


def link_line(a: float, b: float, lo: float, hi: float, up: bool) -> str:
    x, y = pct(min(a, b), lo, hi), pct(max(a, b), lo, hi)
    if y - x <= 0.5:
        return ""
    return f"<i class='ln {'up' if up else 'dn'}' style='left:{x:.1f}%;width:{y - x:.1f}%'></i>"


def result(r: dict | None, message: str = "") -> str:
    """"Last week · GW13" (or "This week so far · GW14", amber): your points large, lime when they beat the forecast
    of the same players, magenta when they fell short; a scale line with FPL's average (a tick), the forecast (a dot)
    and your points (a diamond); the top scorers, the bench and the chip."""
    if r is None:
        return wrap(card(para(message, "pnote muted"), "Last week")) if message else ""
    live = r["live"]
    title = f"This week so far · GW{r['gameweek']}" if live else f"Last week · GW{r['gameweek']}"
    c = r["compare"]
    tone = "" if c is None or c["whole"] == 0 else (" good" if c["whole"] > 0 else " bad")
    big = (f"<div class='wbig'><b class='{tone.strip()}'>{r['points']}</b><span>{escape(W.result_words(r))}"
           f"</span></div>")
    parts = [big]
    if c is not None:
        hi = W.result_scale(r)
        marks = [link_line(c["forecast"], c["points"], 0, hi, c["points"] > c["forecast"])]
        words = [f"forecast {PV.points(c['forecast'])}", f"you {c['points']}"]
        if r["average"] is not None:
            marks.insert(0, f"<i class='av' style='left:{pct(r['average'], 0, hi):.1f}%'></i>")
            words.insert(0, f"avg {r['average']}{'' if r['average_final'] else ' (provisional)'}")
        marks += [mark("xd", c["forecast"], 0, hi), mark("sd" + (" h" if c["points"] >= c["forecast"] else ""),
                                                         c["points"], 0, hi)]
        label = " · ".join(words)
        parts.append(f"<div class='sline' role='img' aria-label='{escape(label)}'>{''.join(marks)}</div>"
                     f"<div class='slbl' aria-hidden='true'><span>0</span><span>{PV.points(hi, 0)}</span></div>"
                     + para(label, "pnote muted"))
        if c["rebuilt"]:
            parts.append(para("The forecast is a rebuilt file: made again after the deadline, by rule.", "pnote muted"))
    elif r["message"]:
        parts.append(para(r["message"], "pnote muted"))
    parts.append(para(W.scorer_words(r["top"])))
    for text in (r["chip"], r["bench"]):
        parts.append(para(text, "pnote muted"))
    tags = []
    if live:
        tags.append("Provisional: bonus points can still change, and FPL makes automatic substitutions at the end.")
    elif r["average"] is not None and not r["average_final"]:
        tags.append("Provisional: FPL had not checked this gameweek when the average was saved, so it can still change.")
    note = "".join(f"<p class='note prov'>{escape(t)}</p>" for t in tags)
    key = ("<div class='skey'><span><i class='k avk'></i>FPL's average</span><span><i class='k xdot'></i>forecast</span>"
           "<span><i class='k dia'></i>your points</span></div>") if c is not None else ""
    return wrap(card(key + "".join(parts) + note, title, kind="live" if live else "plain"))


# ---------- 3. the call ----------

def runs(r: dict | None) -> str:
    """The 10 runs as bars from 0 (decision 10): lime above 0, magenta at 0 or below, the average dashed. The words
    say N; the lime bars are N; the margin's "better in N of 10" is N."""
    if r is None:
        return ""
    lo, hi = r["low"], r["high"]
    zero = pct(0, lo, hi)
    rows = []
    for v in r["values"]:
        a, b = pct(min(0.0, v), lo, hi), pct(max(0.0, v), lo, hi)
        rows.append(f"<div class='rr'><i class='rb {'up' if v > 0 else 'dn'}' style='left:{a:.1f}%;"
                    f"width:{max(b - a, 0.8):.1f}%'></i></div>")
    avg = f"<i class='ravg' style='left:{pct(r['average'], lo, hi):.1f}%'></i>"
    zero_line = f"<i class='rzero' style='left:{zero:.1f}%'></i>"
    ahead = f"{r['n']} of 10 runs come out ahead"
    label = f"{ahead}. Average {W.signed(r['average'])} points."
    head = (f"<div class='rhead'><span>{escape(r['title'])}</span></div>" if r["title"] else "")
    nums = (f"<div class='rnums'><b class='{'good' if r['n'] and not r['below'] else ''}'>{escape(ahead)}</b>"
            f"<span>{escape(W.signed(r['average']))} pts avg</span></div>")
    scale = (f"<div class='rscale' aria-hidden='true'><span>{PV.points(lo, 0)}</span><span style='left:{zero:.1f}%'>0"
             f"</span><span>{PV.points(hi, 0)}</span></div>")
    return (f"<div class='runs'>{head}{nums}<div class='rplot' role='img' aria-label='{escape(label)}'>{zero_line}{avg}"
            f"{''.join(rows)}</div>{scale}</div>")


def swaps(s: dict | None) -> str:
    """Each swap: the out player's bar (Faint) and the in player's bar (lime) on one scale, and the gain."""
    if s is None:
        return ""
    top = s["top"]
    out = []
    for r in s["rows"]:
        out.append(
            "<div class='swap'>"
            f"<div class='sw'><span class='who'>Out {PR.link(r['out_id'], r['out'], 'week')}</span>"
            f"<div class='bar-track'><i class='o' style='width:{pct(r['out_pts'], 0, top):.1f}%'></i></div>"
            f"<b>{PV.points(r['out_pts'])}</b></div>"
            f"<div class='sw'><span class='who'>In {PR.link(r['in_id'], r['in'], 'week')}</span>"
            f"<div class='bar-track'><i class='n' style='width:{pct(r['in_pts'], 0, top):.1f}%'></i></div>"
            f"<b>{PV.points(r['in_pts'])}</b></div>"
            f"<p class='sgain'><b class='{'good' if r['gain'] > 0 else 'bad'}'>{escape(W.signed(r['gain']))}</b> "
            f"projected points over {escape(s['span'])}</p></div>")
    return f"<div class='swaps'>{''.join(out)}</div>"


def captain(c: dict | None) -> str:
    """"Captain Haaland 4.9 · vice Silva 4.8" and ten tiles: N filled (the captain's letter), the rest open (the
    vice's). N is step 6a's captain share rounded down."""
    if c is None:
        return ""
    ci, vi = c["letters"]
    tiles = "".join(f"<span class='ct{' on' if i < c['n'] else ''}'>{escape(ci if i < c['n'] else vi)}</span>"
                    for i in range(10))
    cx = "" if c["captain_xpts"] is None else f" {PV.points(c['captain_xpts'])}"
    vx = "" if c["vice_xpts"] is None else f" {PV.points(c['vice_xpts'])}"
    return (f"<div class='cap'><p class='pnote'><b>Captain {PR.link(c['captain_id'], c['captain'], 'week')}{cx}</b>"
            f" · vice {PR.link(c['vice_id'], c['vice'], 'week')}{vx}</p>"
            f"<div class='ctiles' role='img' aria-label='{escape(c['words'])}'>{tiles}</div>"
            f"{para(c['words'], 'pnote muted')}</div>")


def r18(lines: list[str]) -> str:
    """Risk R18's two lines, on the call in every case with a squad."""
    return "<div class='r18'>" + "".join(f"<p>{escape(x)}</p>" for x in lines) + "</div>"


def notes(lines: list[str]) -> str:
    return "".join(f"<p class='note prov'>{escape(x)}</p>" for x in lines)


def call(c: dict, gameweek: int | None) -> str:
    """"The call": the one line, the runs, each swap, why, the captain, the chip, R18's lines and rule 8's notes. The
    lime edge and the page's one glow (style.CARDS["call"])."""
    parts = [f"<p class='callh'>{escape(c['headline'])}</p>"]
    if c["squad_line"]:
        parts.append(para(c["squad_line"]))
    if c["chip_runs"] is not None:
        parts.append(runs(c["chip_runs"]))
    parts.append(runs(c["runs"]))
    if c["below"]:
        parts.append(para(f"Below the margin, so hold. {c['below']}"))
    parts.append(swaps(c["swaps"]))
    parts.append(para(c["why"]))
    parts.append(captain(c["captain"]))
    if c["chip"]:
        parts.append(para(c["chip"], "pnote" if c["chip_plays"] else "pnote muted"))
    parts.append(r18(c["r18"]))
    parts.append(notes(c["notes"]))
    title = f"The call · GW{gameweek}" if gameweek else "The call"
    return wrap(card("".join(parts), title, kind="call"))


def message(text: str, r18_lines: list[str] | None = None, title: str = "The call") -> str:
    """A plain card with one message (no team ID, FPL did not answer, no advice). With a squad, R18's lines too."""
    body = para(text) + (r18(r18_lines) if r18_lines else "")
    return wrap(card(body, title))


def setup(steps: list[str]) -> str:
    return wrap(R.team_setup(steps))


def flags(lines: list[str], note: str) -> str:
    html = R.flag_alerts(lines, note)
    return wrap(html) if html else ""


# ---------- 5. your lineup ----------

def tags(r: dict) -> str:
    out = "".join(f"<span class='lt {t.lower()}'>{t}</span>" for t in r["tags"])
    if r["flag"]:
        out += f"<span class='lt fl'>{escape(r['flag'])}</span>"
    return out


def lrow(r: dict, marks: str, number: str, label: str) -> str:
    return (f"<div class='lr'><div class='nm'>{PR.link(r['player_id'], r['name'], 'week')}{tags(r)}"
            f"<span class='sub'>{escape(r['second'])}</span></div>"
            f"<div class='lb' role='img' aria-label='{escape(label)}'>{marks}</div><b>{number}</b></div>")


def forecast_rows(v: dict) -> str:
    lo, hi = v["bottom"], v["top"]
    out = []
    for r in v["rows"]:
        marks = ""
        if r["low"] is not None:
            a, b = pct(r["low"], lo, hi), pct(r["high"], lo, hi)
            marks += f"<i class='rg' style='left:{a:.1f}%;width:{max(b - a, 1.0):.1f}%'></i>"
        marks += mark("xd", r["expected"], lo, hi)
        label = f"{r['name']}: expected {PV.points(r['expected'])}"
        if r["low"] is not None:
            label += f", floor {PV.points(r['low'], 0)}, ceiling {PV.points(r['high'], 0)}"
        out.append(lrow(r, marks, PV.points(r["expected"]), label))
    return "".join(out)


def result_rows(v: dict) -> str:
    lo, hi = v["bottom"], v["top"]
    out = []
    for r in v["rows"]:
        marks = ""
        label = f"{r['name']}: scored {r['scored']}"
        if r["low"] is not None:
            a, b = pct(r["low"], lo, hi), pct(r["high"], lo, hi)
            marks += f"<i class='rg' style='left:{a:.1f}%;width:{max(b - a, 1.0):.1f}%'></i>"
        if r["expected"] is not None:
            if r["done"]:
                marks += link_line(r["expected"], r["scored"], lo, hi, r["scored"] > r["expected"])
            marks += mark("xd", r["expected"], lo, hi)
            label += f", expected {PV.points(r['expected'])}"
        started = r["state"] not in (L.NO_MATCH, L.NOT_STARTED)
        if started:
            marks += mark("sd" + (" h" if r["scored"] >= 6 else ""), r["scored"], lo, hi)
        else:
            label = f"{r['name']}: {r['state']}" + (f", expected {PV.points(r['expected'])}"
                                                    if r["expected"] is not None else "")
        out.append(lrow(r, marks, str(r["scored"]) if started else "–", label))
    return "".join(out)


def season_rows(v: dict) -> str:
    lo, hi = v["bottom"], v["top"]
    out = []
    for r in v["rows"]:
        marks = ""
        if r["counted"]:
            marks = (link_line(r["expected"], r["scored"], lo, hi, r["gap"] > 0) + mark("xd", r["expected"], lo, hi)
                     + mark("sd", r["scored"], lo, hi))
        label = f"{r['name']}: {PV.points(r['scored'], 0)} scored, {PV.points(r['expected'], 0)} expected"
        gap = W.signed(r["gap"], 0) if r["counted"] else "–"
        out.append(lrow(r, marks, f"<span class='{'good' if r['gap'] > 0 else 'bad' if r['gap'] < 0 else ''}'>"
                               f"{escape(gap)}</span>", label))
    return "".join(out)


def axis(lo: float, hi: float) -> str:
    return (f"<div class='lr lx' aria-hidden='true'><span></span><div class='lxs'><span>{PV.points(lo, 0)}</span>"
            f"<span>{PV.points(hi, 0)}</span></div><span></span></div>")


KEYS = {
    "forecast": ("<span><i class='k xdot'></i>expected</span><span><i class='k rng h'></i>floor to ceiling</span>"),
    "result": ("<span><i class='k xdot'></i>expected</span><span><i class='k dia'></i>scored, lime at 6+</span>"
               "<span><i class='k rng h'></i>floor to ceiling</span>"),
    "season": "<span><i class='k xdot'></i>expected so far</span><span><i class='k dia w'></i>scored so far</span>",
}


def lineup(v: dict, view: str, formation: str, label: str) -> str:
    """Your lineup: the 11 after this week's moves, in one of three views, one scale per view."""
    title = f"Your lineup · {formation}" if formation else "Your lineup"
    if v.get("loading"):
        text = PV.LOADING if view == "season" else "This gameweek's results are not read yet."
        return wrap(card(para(text, "pnote muted"), f"{title} · {label}"))
    key = f"<div class='skey'>{KEYS[view]}</div>"
    if view == "forecast":
        body = forecast_rows(v)
        lines = [f"Expected for the XI, captain counted {v['times']}: {PV.points(v['total'])}.", v["sentence"]]
        if v["bench"]:
            lines.append("Bench, in order: " + ", ".join(f"{b['name']} {PV.points(b['expected'])}"
                                                         + (f" ({b['flag']})" if b["flag"] else "") for b in v["bench"])
                         + ".")
        note = (f"Scale: {PV.points(v['bottom'], 0)} to {PV.points(v['top'], 0)} points, one scale for every row. "
                "A double gameweek: the sum of both matches, no range. A blank: 0, no match.")
    elif view == "result":
        body = result_rows(v)
        lines = v["lines"]
        note = (f"Scale: {PV.points(v['bottom'], 0)} to {PV.points(v['top'], 0)} points. The line from dot to diamond: "
                "lime when he beat the forecast, magenta when he fell short. The forecast is the file saved before the "
                "deadline.")
        if v["live"]:
            note += " A line shows only when all his matches have finished."
    else:
        body = season_rows(v)
        lines = v["lines"] + [v["label"]]
        note = (f"Scale: {PV.points(v['bottom'], 0)} to {PV.points(v['top'], 0)} points so far. The number: scored "
                "minus expected so far (vs model).")
    sentences = "".join(para(x) for x in lines if x)
    return wrap(card(key + f"<div class='lrows'>{body}</div>" + axis(v["bottom"], v["top"]) + sentences,
                     f"{title} · {label}", escape(note)))


# ---------- 6. after this week ----------

def after(a: dict | None) -> str:
    if a is None:
        return ""
    tiles = []
    for t in a["tiles"]:
        what = ("Save" if not t["moves"] else f"{t['moves']} move{'' if t['moves'] == 1 else 's'}")
        chip = f"<span class='chip'>{escape(t['chip'])}</span>" if t["chip"] else ""
        hit = f" <span class='hit'>−{t['hit']}</span>" if t["hit"] else ""
        free = "" if t["free"] is None else f"{t['free']} free"
        tiles.append(f"<div class='at'><b>GW{t['gameweek']}</b><span>{chip}{escape(what)}{hit}</span>"
                     f"<span class='sub'>{escape(free)}</span></div>")
    whole = ""
    if a["whole"] is not None:
        whole = para(a["whole"]["words"])
    lines = "".join(para(x, "pnote chipnote") for x in a["lines"])
    body = (f"<div class='atiles'>{''.join(tiles)}</div>{whole}{lines}"
            "<p class='pnote'><a class='plink' href='?section=plan'>See the plan</a></p>")
    return wrap(card(body, f"After this week · {a['span']}"))


# ---------- 7. the fold-outs, 8. the small print ----------

def fold(summary: str, body: str) -> str:
    """A fold-out: HTML details, closed at first. It needs no script and works with a screen reader."""
    if not body:
        return ""
    return wrap(f"<details class='fold'><summary>{escape(summary)}</summary><div class='fbody'>{body}</div></details>")


def small_print(text: str) -> str:
    return wrap(para(text, "pnote muted small")) if text else ""
