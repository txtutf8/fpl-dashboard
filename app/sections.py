"""Step 11b: the four sections of the page (docs/design.md, "Navigation and header"; decision 8).

The section bar shows Week · Players · Plan · Record. The page address holds the open section: ?section=plan.
A link opens the right section; an address with no section, or one the page does not know, opens Week.
The browser's Back and Forward change the address, and the address then opens its section.
Pure names and rules: the bar itself is in streamlit_app.py (a segmented control, synced with st.query_params).
Until steps 11c to 11g rebuild them, each section shows one of today's tabs, unchanged (decision 7).
"""

from __future__ import annotations

PARAM = "section"  # the name in the page address: ?section=plan
WRITTEN = "section_address"  # session state: the section word the last run left in the address (Back and Forward)
NAMES = {"week": "Week", "players": "Players", "plan": "Plan", "record": "Record"}  # address word -> label, in order
DEFAULT = "week"
TODAY = {"week": "Your team", "players": "Projections", "plan": "Model team", "record": "Track record"}  # decision 7


def from_address(value) -> str:
    """The section a value of the address asks for ("plan", "Plan " or ["players", "plan"]: the last one counts).
    Anything else, or nothing: Week."""
    if isinstance(value, (list, tuple)):
        value = value[-1] if value else None
    word = str(value).strip().lower() if value is not None else ""
    return word if word in NAMES else DEFAULT
