"""Step 5: HTML for each element of the page. Pure functions: numbers in, HTML text out.
Every text from the data (names, clubs) is escaped."""

from __future__ import annotations

import math
import re
from html import escape

import pandas as pd

from src.fpl.team import CHIP_NAMES, chip_name

from .projections_view import PRICE_MARKS

MINUS = "−"


def num(x, d: int = 1) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)) or pd.isna(x):
        return "–"
    return f"{x:.{d}f}".replace("-", MINUS)


def signed(x, d: int = 2) -> str:
    """+1.20 or −0.30; a value that rounds to 0 shows without a sign."""
    if x is None or pd.isna(x):
        return "–"
    if round(abs(x), d) == 0:
        return f"{0:.{d}f}"
    return ("+" if x > 0 else MINUS) + f"{abs(x):.{d}f}"


def pct(x, d: int = 0) -> str:
    if x is None or pd.isna(x):
        return "–"
    return f"{100 * x:.{d}f}%"


def card(body: str, title: str | None = None, note: str | None = None, kind: str = "plain") -> str:
    """A card. kind: its edge colour, one per card kind (style.CARDS: plain, move, hold, live, call)."""
    head = f"<h3>{escape(title)}</h3>" if title else ""
    foot = f"<p class='note'>{note}</p>" if note else ""
    return f"<div class='card k-{kind}'>{head}{body}{foot}</div>"


# ---------- the page's name (step 11.1b: the header moved to app/nav.py) ----------

NAME = "FPL·ORBIT"  # step 5.2: the page's name (was "FPL Projections")
def warning_banner(warnings: list[str], fix: str | None = None) -> str:
    """The amber banner under the header (risk R12). Empty text when nothing is wrong."""
    if not warnings:
        return ""
    items = "".join(f"<li>{escape(w)}</li>" for w in warnings)
    foot = f"<p class='note'>{escape(fix)}</p>" if fix else ""
    return f"<div class='warn' role='alert'><p class='warn-title'>Check the data</p><ul>{items}</ul>{foot}</div>"


# ---------- shared by Players (step 11e) and the squad table ----------

def price_mark(mark) -> str:
    """Step 1.9: the mark under the price: "▲ tonight" (a rise), "▼ tonight" (a fall), "locked" (grey). Both arrows in
    amber ("look here", step 11b); the arrow and the word say which way. Empty for no mark."""
    if mark not in PRICE_MARKS:
        return ""
    cls = {"rise": "sub good", "fall": "sub bad"}.get(mark, "sub")
    return f"<span class='{cls}'>{escape(PRICE_MARKS[mark])}</span>"


def no_match(hidden: int) -> str:
    """The line under an empty list. hidden: how many players FPL hides match the search (step 5.1)."""
    if hidden <= 0:
        return "No player matches."
    who = "1 player FPL hides matches" if hidden == 1 else f"{hidden} players FPL hides match"
    return f"No player matches. {who}: use the switch below to show them."


def tile(label: str, value: str, sub: str = "", tone: str = "") -> str:
    """A tile. tone (step 5.2): "good" (lime) when ours beats FPL's, "bad" (magenta) when it does not, "" otherwise."""
    s = f"<div class='sub'>{sub}</div>" if sub else ""
    t = f" {tone}" if tone else ""
    return f"<div class='tile{t}'><div class='lbl'>{label}</div><div class='val{t}'>{value}</div>{s}</div>"


def tone(ours, fpl, lower_is_better: bool, ties_win: bool = False) -> str:
    """Step 5.2: "good" when ours beats FPL's number, "bad" when it does not, "" when either is missing.
    ties_win: an equal number counts as a win (the bar's "matches or beats")."""
    if ours is None or fpl is None or pd.isna(ours) or pd.isna(fpl):
        return ""
    if ours == fpl:
        return "good" if ties_win else "bad"
    return "good" if (ours < fpl) == lower_is_better else "bad"


# ---------- step 1.8: your team ----------

def money(x) -> str:
    """£5.5m, or "–" when unknown."""
    return "–" if x is None or pd.isna(x) else f"£{float(x):.1f}m"


def team_setup(steps: list[str]) -> str:
    """No team ID in the app's secrets: how to add it (the step file, "How you add your team ID")."""
    items = "".join(f"<li>{escape(s)}</li>" for s in steps)
    return card("<p style='margin:0 0 6px 0'>Your team is not set up. To show it, add your FPL team ID to the app's "
                f"secrets:</p><ol style='margin:0;padding-left:20px'>{items}</ol>", "Your team",
                "Anyone with the app's link can see the squad, but not whose it is. "
                "The page never shows your name, team name, rank or ID.")


def team_tiles(s: dict) -> str:
    """Bank, squad value if sold, free transfers and chips left."""
    free = "–" if s["free_transfers"] is None else str(s["free_transfers"])
    free_sub = f"for GW{s['free_for']}" if s["free_for"] else ""
    return ("<div class='tiles'>"
            + tile("In the bank", money(s["bank"]))
            + tile("Squad value if sold", money(s["squad_value"]), "the 15 selling prices")
            + tile("Free transfers", free, free_sub)
            + tile("Chips left", str(s["chips_left"]), "both sets") + "</div>")


def team_differs(gameweeks: list[int]) -> str:
    """A note when FPL's cost of transfers differs from the free-transfer rule in some gameweeks."""
    if not gameweeks:
        return ""
    gws = ", ".join(f"GW{g}" for g in gameweeks)
    return (f"<p class='note'><b>Check the free transfers in the FPL app.</b> In {gws}, FPL's points cost for "
            "transfers differs from FPL's rules as this page knows them, so the number may be wrong.</p>")


def team_table(rows: pd.DataFrame, gameweek: int | None, live_gameweek: int | None = None) -> str:
    """One table of your players (the starting 11, or the bench in order), in the step file's order: Player · next
    gameweek's points with the range · To GW38 · Flag · Price (with step 1.9's mark) · Selling (and the buy price).
    The points come first: on a phone they show without a scroll.
    Step 4.5: with live_pts in the rows, a first points column "GWnn so far" (provisional).
    Step 4.5.1: with live_proj_note in the rows, the saved projection under the points ("proj 5.2"), muted: no good
    or bad colour (a miss has a direction, not a value)."""
    nxt = f"GW{gameweek}" if gameweek else "Next GW"
    live = "live_pts" in rows
    with_proj = "live_proj_note" in rows
    so_far = f"<th class='num'>GW{live_gameweek} so far</th>" if live else ""
    head = (f"<tr><th class='sticky'>Player</th>{so_far}<th class='num'>{nxt}</th><th class='num'>To GW38</th>"
            "<th>Flag</th><th class='num'>Price</th><th class='num'>Selling</th></tr>")
    body = []
    for r in rows.to_dict("records"):
        role = f" <b>({escape(r['role'])})</b>" if r["role"] else ""
        club = " · ".join(x for x in (str(r["position"]), str(r["club"])) if x)
        gone = "<span class='sub news'>Hidden by FPL. Still in your squad.</span>" if r["hidden"] else ""
        news = f"<span class='sub news'>{escape(str(r['news']))}</span>" if r["news"] else ""
        if r["bought"] is not None and not pd.isna(r["bought"]):
            bought = f"bought GW{int(r['bought'])} at {money(r['buy_price'])}"
        else:
            bought = f"first squad, {money(r['buy_price'])}" if not pd.isna(r["buy_price"]) else "buy price unknown"
        body.append(
            f"<tr class='{'off' if r['hidden'] else ''}'><td class='sticky'><span class='name'>{escape(str(r['name']))}"
            f"</span>{role}<span class='sub'>{escape(club)}</span>{gone}</td>"
            + (f"<td class='num plain'><b>{num(r['live_pts'], 0)}</b><span class='sub'>{escape(str(r['live_note']))}"
               f"</span>{proj_note(r) if with_proj else ''}</td>" if live else "")
            + f"<td class='num plain'><b>{num(r['next_pts'])}</b><span class='sub'>{escape(str(r['next_range']))}</span></td>"
            f"<td class='num plain'>{num(r['to_gw38'])}</td>"
            f"<td class='wrap plain'>{escape(str(r['flag']))}{news}</td>"
            f"<td class='num plain'>{money(r['price'])}{price_mark(r['price_mark'])}</td>"
            f"<td class='num plain'><b>{money(r['selling_price'])}</b><span class='sub'>{escape(bought)}</span></td></tr>")
    return f"<div class='scroll'><table class='fpl'><thead>{head}</thead><tbody>{''.join(body)}</tbody></table></div>"


def proj_note(r: dict) -> str:
    """Step 4.5.1: "proj 5.2" under a player's points so far, in the muted colour. Nothing for a player with no match."""
    note = r.get("live_proj_note")
    return f"<span class='sub'>{escape(str(note))}</span>" if isinstance(note, str) and note else ""


def team_squad(rows: pd.DataFrame, gameweek: int | None, line: str, tiles: str, differs: str, live_line: str = "",
               live_gameweek: int | None = None) -> str:
    """The card "Your team": the line, step 4.5's line (this gameweek so far), the tiles, the starting 11 and the
    bench."""
    start = rows[rows["starting"]] if len(rows) else rows
    bench = rows[~rows["starting"]] if len(rows) else rows
    so_far = f"<p class='note prov' style='margin:0 0 8px 0'><b>{escape(live_line)}</b></p>" if live_line else ""
    body = (f"<p class='note' style='margin:0 0 8px 0'>{escape(line)}</p>{so_far}{tiles}{differs}"
            "<h4 class='hd' style='margin:12px 0 4px 0;font-size:15px'>Starting 11</h4>"
            f"{team_table(start, gameweek, live_gameweek)}"
            "<h4 class='hd' style='margin:12px 0 4px 0;font-size:15px'>Bench, in order</h4>"
            f"{team_table(bench, gameweek, live_gameweek)}")
    live_note = (f" GW{live_gameweek} so far: FPL's live points, provisional; the captain's are doubled. If the "
                 "captain does not play, FPL gives the vice-captain his points at the end."
                 if "live_pts" in rows else "")
    if "live_proj_note" in rows:
        live_note += (f" proj: our projection for GW{live_gameweek}, saved before its deadline, with the same "
                      "multiplier as the points (a double gameweek: both matches).")
    return card(body, "Your team",
                "Selling: what FPL pays you if you sell him now. Above his buy price, you keep half the rise, rounded "
                "down to £0.1m. A fall counts in full. (C) captain, (V) vice-captain. The range holds about 9 in 10 "
                "outcomes; a double gameweek shows its matches instead." + live_note)


CHIP_STATUS = {"used": "Used GW{used}", "left": "Left", "later": "From GW{start}", "ended": "Ended"}


def chips_card(chips: pd.DataFrame, next_gameweek: int | None) -> str:
    """Chips per set: used (with the gameweek), left, from a later gameweek, or ended (not used in time)."""
    if chips.empty:
        return card("<p class='muted' style='margin:0'>FPL lists no chips.</p>", "Chips")
    names = list(CHIP_NAMES) + sorted(set(chips["name"]) - set(CHIP_NAMES))
    names = [n for n in names if n in set(chips["name"])]
    head = ("<tr><th class='sticky'>Set</th>" + "".join(f"<th>{escape(chip_name(n))}</th>" for n in names) + "</tr>")
    body = []
    for _, s in chips.groupby("set", sort=True):
        label = f"GW{int(s['start'].min())}–GW{int(s['stop'].max())}"
        cells = []
        for n in names:
            c = s[s["name"] == n]
            if c.empty:
                cells.append("<td class='plain muted'>–</td>")
                continue
            c = c.iloc[0]
            key = c["status"]
            if key == "left" and next_gameweek is not None and c["start"] > next_gameweek:
                key = "later"
            text = CHIP_STATUS[key].format(used=c["used_in"], start=int(c["start"]))
            cls = "good" if key == "left" else ("muted" if key in ("used", "ended") else "")
            cells.append(f"<td class='plain'><span class='{cls}'>{escape(text)}</span></td>")
        body.append(f"<tr><td class='sticky'><b>{label}</b></td>{''.join(cells)}</tr>")
    table = f"<div class='scroll'><table class='fpl'><thead>{head}</thead><tbody>{''.join(body)}</tbody></table></div>"
    return card(table, "Chips", "Two sets, one per half. A chip of the first set ends at the GW19 deadline.")


# ---------- step 6a: this week (the move, the alerts) ----------

def flag_alerts(lines: list[str], note: str) -> str:
    """The flag box: one line per flagged player in your 15. Empty text when no one is flagged."""
    if not lines:
        return ""
    items = "".join(f"<li>{escape(x)}</li>" for x in lines)
    return (f"<div class='warn flags' role='alert'><p class='warn-title'>Flagged by FPL</p><ul>{items}</ul>"
            f"<p class='note'>{escape(note)}</p></div>")


def moves_table(rows: list[dict]) -> str:
    """Step 6a's best three single moves: out → in, gain, better in N of 10, bank after. Step 6b: "(this week)" marks
    the plan's move when this week's plan is that one move."""
    if not rows:
        return ""
    body = []
    for r in rows:
        mark = " <b>(this week)</b>" if r["suggested"] else ""
        body.append(f"<tr><td class='plain'>{escape(r['out'])} → {escape(r['in'])}{mark}</td>"
                    f"<td class='num'>{signed(r['gain'], 1)}</td><td class='num'>{r['better_in']} of 10</td>"
                    f"<td class='num'>{money(r['bank_after'])}</td></tr>")
    head = ("<tr><th>Best single moves</th><th class='num'>Gain</th><th class='num'>Better in</th>"
            "<th class='num'>Bank after</th></tr>")
    return (f"<div class='scroll' style='margin-top:8px'><table class='fpl moves'><thead>{head}</thead>"
            f"<tbody>{''.join(body)}</tbody></table></div>")


PLAN_NOTE = "Each move beyond the free transfers costs 4 points (a hit, shown as −4)."


def plan_strip(rows: list[dict], note: str = PLAN_NOTE, lines: list[str] | None = None) -> str:
    """Step 6b: the strip "Plan", one row per gameweek: the moves (or "Save"), the hit, the captain and the free
    transfers. This week: "fixed"; later weeks: "planned, can change". Rows from advice_view.plan_rows (Week's fold-out
    "How this was worked out"; step 11f moved the model team to Plan's lanes). The text wraps: no sideways scroll at
    390 px.
    Step 6b.1: a chip tag (WC, FH, BB, TC) on each week with a chip, with the chip's name for screen readers; lines:
    the chips' planned weeks and the sets that end, under the strip."""
    if not rows:
        return ""
    out = []
    for r in rows:
        state = "fixed" if r["fixed"] else "planned, can change"
        save = r["moves"] in ("Save", "First squad")
        hit = f" <span class='hit'>−{int(r['hit'])}</span>" if r.get("hit") else ""
        chip = r.get("chip") or ""
        tag = (f"<span class='chip' aria-hidden='true'>{escape(chip)}</span>"
               f"<span class='sr'> {escape(CHIP_TAGS.get(chip, chip))}:</span> " if chip else "")
        meta = [f"Captain {escape(str(r['captain']))}"]
        if r.get("free") is not None:
            meta.append(f"{int(r['free'])} free transfer{'' if int(r['free']) == 1 else 's'}")
        out.append(f"<div class='wk{' fixed' if r['fixed'] else ''}' role='listitem'>"
                   f"<div class='g'>GW{int(r['gameweek'])}<span class='st'>{state}</span></div>"
                   f"<div>{tag}<span class='mv{' save' if save else ''}'>{escape(str(r['moves']))}</span>{hit}"
                   f"<span class='meta'>{' · '.join(meta)}</span></div></div>")
    chips = "".join(f"<p class='pnote chipnote'>{escape(x)}</p>" for x in lines or [])
    tail = f"<p class='pnote muted'>{escape(note)}</p>" if note else ""
    return (f"<div class='plan' role='list' aria-label='Plan'><div class='plbl'>Plan</div>{''.join(out)}{chips}"
            f"{tail}</div>")


CHIP_TAGS = {"WC": "Wildcard", "FH": "Free Hit", "BB": "Bench Boost", "TC": "Triple Captain"}


BETTER_IN = re.compile(r"better in (\d+) of 10")


def better_dots(move: str) -> str:
    """Step 5.2: the move line's first "better in N of 10" as ten dots, N filled (lime), the rest empty, with "N of 10"
    next to them and one role="img" label with the same words. The number comes from the line itself, so the dots
    always show what the line says. Empty text when the line has no such number."""
    found = BETTER_IN.search(move or "")
    if not found:
        return ""
    n = max(0, min(10, int(found.group(1))))
    dots = "".join(f"<span class='d{' on' if i < n else ''}'></span>" for i in range(10))
    return (f"<div class='dots' role='img' aria-label='Better in {n} of 10'>{dots}"
            f"<span class='dtxt'>{n} of 10</span></div>")
