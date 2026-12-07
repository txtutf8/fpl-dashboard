"""Step 11.1b: the Advanced tab (docs/design.md, "The Advanced tab"; picture 13-advanced).

The index: the title "Advanced metrics", its line, then one card per screen group (WEEK, PLAYER, PLAYERS, PLAN, RECORD)
with one row per Advanced screen. A row shows only when its screen is built; a card shows only when it has a row.
With no screen built: "The Advanced screens come with steps 11.1c to 11.1g."
The registry below lists the 11 screens (step 4.3 added the eleventh). The step that builds a screen sets built=True and gives the page its view
(app/streamlit_app.py, ADVANCED_VIEWS); a test checks that the two agree.
Two shared parts for the later steps: the "Advanced metrics" row at the end of a screen (row) and the frame of an
Advanced screen (frame: the label "ADVANCED · PLAYER", the title, one or two lines; the header holds "‹ Advanced").
Addresses: ?section=advanced (the index), &screen=<name> (one screen), &player=<id> (a player screen).
The index reads no data. Pure HTML and rules: no Streamlit here.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from html import escape

from .nav import href

SECTION = "advanced"
TITLE = "Advanced metrics"
LINE = "The detail behind each screen. Same numbers, more charts."
EMPTY = "The Advanced screens come with steps 11.1c to 11.1g."
UNKNOWN = "No Advanced screen with this name."


@dataclass(frozen=True)
class Screen:
    name: str  # the address word: ?section=advanced&screen=<name>
    title: str  # the row's words and the screen's title
    short: str  # its name in the "Advanced metrics" row of its own screen
    card: str  # the group: week, player, players, plan, record
    step: str  # the step that builds it
    built: bool = False  # True once its step is merged: its row shows
    player: bool = False  # a player screen: the address adds &player=<id>


# The screen groups, in the index's order: (label, line). Docs/design.md, "The Advanced tab".
GROUPS = {
    "week": ("WEEK", "Why the call, and how sure"),
    "player": ("PLAYER", "Everything about one player"),
    "players": ("PLAYERS", "Value, form and price"),
    "plan": ("PLAN", "Every squad place, week by week"),
    "record": ("RECORD", "Is our data right? How did past seasons go?"),
}

# The 10 screens (the step file's table). Step 11.1c built the two of RECORD; step 11.1d The call: 10 runs;
# step 11.1e the three of PLAYER; step 11.1f the three of PLAYERS; step 11.1g Squad lanes (all ten built).
# Step 4.3 added an eleventh under RECORD: What explains the misses.
SCREENS = (
    Screen("call-runs", "The call: 10 runs", "the call: 10 runs", "week", "11.1d", built=True),
    Screen("twenty-matches", "20 matches like this one", "20 matches", "player", "11.1e", built=True, player=True),
    Screen("build-up", "How the points build up", "build-up", "player", "11.1e", built=True, player=True),
    Screen("minutes", "Minutes", "minutes", "player", "11.1e", built=True, player=True),
    Screen("value", "Points per extra £m", "value per £m", "players", "11.1f", built=True),
    Screen("hot-cold", "Hot and cold", "hot and cold", "players", "11.1f", built=True),
    Screen("price-tonight", "Price tonight", "price tonight", "players", "11.1f", built=True),
    Screen("squad-lanes", "Squad lanes", "squad lanes", "plan", "11.1g", built=True),
    Screen("spot-check", "Spot check", "spot check", "record", "11.1c", built=True),
    Screen("back-test", "Back-test by season", "back-test by season", "record", "11.1c", built=True),
    Screen("misses", "What explains the misses", "what explains the misses", "record", "4.3", built=True),
)


def all_built(screens=SCREENS) -> tuple[Screen, ...]:
    """A registry where every screen is built (tests and the screenshot of picture 13)."""
    return tuple(replace(s, built=True) for s in screens)


def find(name, screens=SCREENS) -> Screen | None:
    """The screen an address names; None for an unknown name."""
    word = str(name or "").strip().lower()
    return next((s for s in screens if s.name == word), None)


def link(s: Screen, player: int | None = None) -> str:
    """The address of one Advanced screen (a player screen adds its player when there is one)."""
    return href(SECTION, s.name, player if s.player else None)


def _count(n: int) -> str:
    return f"{n} screen{'s' if n != 1 else ''}"


def index(screens=SCREENS, note: str = "") -> str:
    """The Advanced index (picture 13): the title, its line, a note (an unknown or not yet built screen), then one card
    per group with a built screen, one row per built screen (46 px, the name and ›)."""
    head = (f"<p class='adv-title' role='heading' aria-level='1'>{TITLE}</p><p class='adv-line'>{LINE}</p>"
            + (f"<p class='adv-note' role='status'>{escape(note)}</p>" if note else ""))
    cards = []
    for group, (label, line) in GROUPS.items():
        rows = [s for s in screens if s.card == group and s.built]
        if not rows:
            continue
        links = "".join(f"<a class='arow' href='{link(s)}'>{escape(s.title)}<span class='chev' aria-hidden='true'>›</span>"
                        f"</a>" for s in rows)
        cards.append(f"<section class='adv-card' aria-label='{label.title()}'><div class='ahead'>"
                     f"<p class='albl'>{label}</p><span class='acount'>{_count(len(rows))}</span></div>"
                     f"<p class='aline'>{escape(line)}</p><div class='arows'>{links}</div></section>")
    body = "".join(cards) or f"<p class='adv-note'>{EMPTY}</p>"
    return f"<div class='adv'>{head}{body}</div>"


def row(group: str, screens=SCREENS, player: int | None = None) -> str:
    """The "Advanced metrics" row at the end of a screen: 44 px or more, it names the screen's own Advanced screens.
    One screen: the whole row links to it. Several: each name links to its screen, and "Advanced metrics" to the
    index. No built screen: no row ("")."""
    rows = [s for s in screens if s.card == group and s.built]
    if not rows:
        return ""
    chev = "<span class='chev' aria-hidden='true'>›</span>"
    if len(rows) == 1:
        s = rows[0]
        return (f"<a class='adv-row' href='{link(s, player)}'><span>{TITLE} <span class='anames'>· {escape(s.short)}"
                f"</span></span>{chev}</a>")
    # Each name keeps its comma on its line (step 11.1f: the 44 px links wrapped before a comma at 390 px).
    names = " ".join(f"<span class='an'><a href='{link(s, player)}'>{escape(s.short)}</a>{',' if i < len(rows) - 1 else ''}"
                     "</span>" for i, s in enumerate(rows))
    return (f"<div class='adv-row' role='group' aria-label='{TITLE}'><span><a class='aidx' href='{href(SECTION)}'>"
            f"{TITLE}</a> <span class='anames'>· {names}</span></span>{chev}</div>")


def frame(s: Screen, lines: list[str] | tuple[str, ...] = ()) -> str:
    """The top of an Advanced screen (picture 14): "ADVANCED · WEEK", the title large, one or two lines that say
    what it shows. The header above it holds the back link "‹ Advanced"."""
    label = GROUPS[s.card][0]
    text = "".join(f"<p class='aline'>{escape(x)}</p>" for x in lines if x)
    return (f"<div class='adv-frame'><p class='albl'>ADVANCED · {label}</p>"
            f"<p class='atitle' role='heading' aria-level='1'>{escape(s.title)}</p>{text}</div>")


def not_built(s: Screen) -> str:
    """The note on the index when an address names a screen that its step has not built yet."""
    return f"{s.title} comes with step {s.step}."
