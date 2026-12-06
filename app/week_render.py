"""Step 11d: the HTML of Week's shared parts. Pure functions: week_view's dicts in, HTML text out. Every text from the
data (names, FPL's news) is escaped.

Step 11.1d (Week lean) deleted step 11d's deadline card, the call (its runs, swaps and captain tiles), the flag strip,
the lineup card and "After this week": week_lean_render.py draws Week now. Left here: the last week card (it opens
under Week's pill), the message and setup cards, R18's lines and the card frame (Plan uses them), the fold-outs.
The last week card follows docs/design.md's visual grammar: a white dot is the forecast, a diamond your points, a tick
FPL's average.
"""

from __future__ import annotations

from html import escape

from . import player_render as PR
from . import player_view as PV
from . import render as R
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


# ---------- last week, or this week so far: the card under Week's pill (step 11.1d) ----------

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
    for text in (r.get("subs", ""), r.get("captain", ""), r["chip"], r["bench"]):  # step 4.6: the subs first
        parts.append(para(text, "pnote muted"))
    tags = []
    if live:
        tags.append("Provisional: bonus points can still change, and FPL makes automatic substitutions at the end.")
    elif r["average"] is not None and not r["average_final"]:
        tags.append("Provisional: FPL had not checked this gameweek when the average was saved, so it can still change.")
    note = "".join(f"<p class='note prov'>{escape(t)}</p>" for t in tags)
    # Step 11.1d: the key names FPL's average only when its tick is drawn (a live gameweek has none).
    average_key = "<span><i class='k avk'></i>FPL's average</span>" if r["average"] is not None else ""
    key = (f"<div class='skey'>{average_key}<span><i class='k xdot'></i>forecast</span>"
           "<span><i class='k dia'></i>your points</span></div>") if c is not None else ""
    return wrap(card(key + "".join(parts) + note, title, kind="live" if live else "plain"))


# ---------- risk R18's lines and the message card ----------

def r18(lines: list[str]) -> str:
    """Risk R18's two lines, in every case with a squad (the message card)."""
    return "<div class='r18'>" + "".join(f"<p>{escape(x)}</p>" for x in lines) + "</div>"


def message(text: str, r18_lines: list[str] | None = None, title: str = "The call") -> str:
    """A plain card with one message (no team ID, FPL did not answer, no advice). With a squad, R18's lines too."""
    body = para(text) + (r18(r18_lines) if r18_lines else "")
    return wrap(card(body, title))


def setup(steps: list[str]) -> str:
    return wrap(R.team_setup(steps))


# ---------- the fold-outs ----------

def fold(summary: str, body: str) -> str:
    """A fold-out: HTML details, closed at first. It needs no script and works with a screen reader."""
    if not body:
        return ""
    return wrap(f"<details class='fold'><summary>{escape(summary)}</summary><div class='fbody'>{body}</div></details>")
