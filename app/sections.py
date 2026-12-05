"""Step 11b: the sections of the page; step 11.1b: five tabs at the bottom (docs/design.md, "Navigation"; lean
decision 1).

The tab bar shows Week · Players · Plan · Record · Advanced. The page address holds the open section: ?section=plan.
A link opens the right section; an address with no section, or one the page does not know, opens Week.
The browser's Back and Forward change the address, and the address then opens its section.
Pure names and rules: the tab bar itself is in app/nav.py, the page's routing in app/streamlit_app.py.
Record shows step 11.1c's lean screen. Until steps 11.1d to 11.1g rebuild them, Week, Players and Plan show the
screens of steps 11d to 11f.
Advanced is new (step 11.1b): its index lists the Advanced screens that are built (app/advanced.py).
Before (step 11b, 4 Dec to 5 Dec 2026): a section bar at the top (a segmented control), four sections, no Advanced.
"""

from __future__ import annotations

PARAM = "section"  # the name in the page address: ?section=plan
NAMES = {"week": "Week", "players": "Players", "plan": "Plan", "record": "Record",
         "advanced": "Advanced"}  # address word -> label, in the tab bar's order
DEFAULT = "week"
TODAY = {"week": "Your team", "players": "Projections", "plan": "Model team", "record": "Track record"}  # decision 7: the old tab of each section


def from_address(value) -> str:
    """The section a value of the address asks for ("plan", "Plan " or ["players", "plan"]: the last one counts).
    Anything else, or nothing: Week."""
    if isinstance(value, (list, tuple)):
        value = value[-1] if value else None
    word = str(value).strip().lower() if value is not None else ""
    return word if word in NAMES else DEFAULT
