"""Step 11.1b: the header and the tab bar (docs/design.md, "Navigation"; lean decision 1).

The header, on every screen: FPL·ORBIT at the left (its dot in good), or a back link ("‹ Players", "‹ Advanced") on
the Player page and the Advanced screens. At the right: the data dot and "Data 16 h" (risk R12), then a pill with the
next deadline's gameweek and the time left ("GW14 · 1d 3h"; the time left in Violet). The pill's label holds the
deadline's day and time in the reader's zone (app/times.py).
The tab bar, at the bottom of every screen: Week · Players · Plan · Record · Advanced, an icon (an SVG image) over a word.
Each tab is a plain link that sets ?section= (step 11b's address). The page shows them in its nav component
(app/streamlit_app.py): a plain tap stays in the app (no reload); without its script each link still works.
Pure HTML and rules: no Streamlit here.
"""

from __future__ import annotations

import re
from html import escape
from urllib.parse import parse_qsl, quote, urlencode

import pandas as pd

from . import style as S
from . import times
from .freshness import age_text
from .sections import DEFAULT, NAMES, PARAM, from_address

NAME = "FPL·ORBIT"
SCREEN = "screen"  # an Advanced screen in the address: ?section=advanced&screen=minutes
PLAYER = "player"  # a player in the address (app/player_view.py, PARAM)
CHECK_WORDS = {False: "The data check finds nothing.", True: "The data check warns: see Check the data."}

# The five tabs' icons: line drawings on a 24 px grid, drawn with the tab's colour (an SVG image: st.html keeps no
# inline svg). Week: a calendar; Players: a person; Plan: a route; Record: a tick; Advanced: bars.
ICONS = {
    "week": "<rect x='4' y='5' width='16' height='15' rx='2'/><path d='M4 10h16M9 3v4M15 3v4'/>",
    "players": "<circle cx='12' cy='8' r='4'/><path d='M4 21c1-4 4-6 8-6s7 2 8 6'/>",
    "plan": ("<circle cx='6' cy='18' r='2.5'/><circle cx='18' cy='6' r='2.5'/>"
             "<path d='M8.5 18H15a3 3 0 0 0 0-6H9a3 3 0 0 1 0-6h6.5'/>"),
    "record": "<path d='M5 12.5l4.5 4.5L19 7'/>",
    "advanced": "<path d='M4 20V12M10 20V4M16 20v-6M22 20H2'/>",
}


def href(section: str, screen: str | None = None, player: int | None = None) -> str:
    """The address of a screen: "?section=plan", "?section=advanced&screen=minutes&player=411"."""
    parts = [(PARAM, section)]
    if screen:
        parts.append((SCREEN, screen))
    if player is not None:
        parts.append((PLAYER, str(int(player))))
    return "?" + urlencode(parts)


def address(link: str) -> dict[str, str]:
    """The address a link of the page asks for, as the page's query: {"section": ..., "screen": ..., "player": ...}.
    Only these three names; an unknown section is Week (step 11b's rule); a player that is not a whole number goes."""
    text = str(link or "")
    query = dict(parse_qsl(text.split("?", 1)[1] if "?" in text else text, keep_blank_values=False))
    out = {PARAM: from_address(query.get(PARAM))}
    screen = str(query.get(SCREEN, "")).strip().lower()
    if out[PARAM] == "advanced" and re.fullmatch(r"[a-z0-9-]{1,40}", screen):
        out[SCREEN] = screen
    player = str(query.get(PLAYER, "")).strip()
    if player.isdigit():
        out[PLAYER] = str(int(player))
    return out


def icon(section: str, selected: bool) -> str:
    """The tab's icon as an SVG data address: Violet when selected, Muted otherwise."""
    colour = S.VIOLET if selected else S.MUTED
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='{S.ICON}' height='{S.ICON}' viewBox='0 0 24 24' fill='none' "
           f"stroke='{colour}' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'>{ICONS[section]}</svg>")
    return "data:image/svg+xml," + quote(svg, safe="/:=' ")


def tab_bar(selected: str) -> str:
    """The five tabs, each a link that sets ?section=. The selected one: aria-current, a Violet icon, a white word."""
    selected = selected if selected in NAMES else DEFAULT
    links = []
    for section, label in NAMES.items():
        on = section == selected
        current = " aria-current='page'" if on else ""
        links.append(f"<a href='{href(section)}'{current}><img src=\"{icon(section, on)}\" alt='' aria-hidden='true'>"
                     f"{escape(label)}</a>")
    return f"<nav class='tabbar' aria-label='Sections'>{''.join(links)}</nav>"


def pill_left(seconds: float) -> str:
    """The time left in whole days and hours, rounded down: "1d 3h", "5h", "under 1h"."""
    days, hours = _days_hours(seconds)
    if days:
        return f"{days}d {hours}h"
    return f"{hours}h" if hours else "under 1h"


def spoken_left(seconds: float) -> str:
    """The same time in words for screen readers: "1 day 3 hours", "1 day", "5 hours", "less than 1 hour"."""
    days, hours = _days_hours(seconds)
    if not days and not hours:
        return "less than 1 hour"
    words = [f"{days} day{'s' if days != 1 else ''}"] if days else []
    return " ".join(words + ([f"{hours} hour{'s' if hours != 1 else ''}"] if hours else []))


def _days_hours(seconds: float) -> tuple[int, int]:
    days, rest = divmod(max(0, int(seconds)), 86400)
    return days, rest // 3600


def pill(d: dict | None, now) -> str:
    """"GW14 · 1d 3h" (the time left in Violet). Its label (title and the words screen readers hear) holds the deadline's
    day and time in the reader's zone. d: step 11d's deadline helper (week_view.deadline); None: "No deadline left"."""
    if d is None:
        return "<span class='pill none'>No deadline left</span>"
    seconds = (pd.Timestamp(d["time"]) - pd.Timestamp(now)).total_seconds()
    left = pill_left(seconds)
    label = f"GW{int(d['gameweek'])} deadline: {times.day_clock(d['time'])}"
    return (f"<span class='pill' title='{escape(label)}'><span aria-hidden='true'>GW{int(d['gameweek'])} · "
            f"<span class='left'>{escape(left)}</span></span>"
            f"<span class='sr'>{escape(label)}, {spoken_left(seconds)} left.</span></span>")


def header(saved_at: pd.Timestamp | None = None, now: pd.Timestamp | None = None, stale: bool = False,
           deadline: dict | None | bool = False, back: tuple[str, str] | None = None, clock=None) -> str:
    """The header of every screen. At the left the name, or a back link (label, address). At the right a dot and the
    data age ("Data 16 h", risk R12): green when the data check finds nothing, amber when it warns (the banner under
    the header says what; the words go with the colour). Then the deadline pill. No age when the check did not run
    (now is None): the banner says so. deadline=False: no pill (the deadlines did not load); None: no deadline left.
    clock: the time the pill counts from (the data check's now, else the real clock)."""
    if now is None:
        age = ""
    else:
        text = "No data saved yet" if saved_at is None else f"Data {age_text(now - saved_at)}"
        warn = stale or saved_at is None
        age = (f"<span class='age'><span class='ddot{' warn' if warn else ''}' aria-hidden='true'></span>{text}"
               f"<span class='sr'>{' old' if saved_at is not None else ''}. {CHECK_WORDS[warn]}</span></span>")
    if back is None:
        name = NAME.replace("·", "<span class='dot'>·</span>")
        left = f"<p class='title' aria-label='{NAME}'>{name}</p>"
    else:
        label, link = back
        left = (f"<a class='back' href='{escape(link)}'><span class='chev' aria-hidden='true'>‹</span>"
                f"{escape(label)}</a>")
    right = age + ("" if deadline is False else pill(deadline, clock if clock is not None else now))
    return f"<header class='hdr'>{left}<div class='hright'>{right}</div></header>"
