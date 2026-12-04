"""Step 6b.1: the words of the chips, for "Your team" and "Model team". Plain dicts in, text out (no Streamlit here).
The step file is docs/steps/step-6b.1-chips.md.

Both tabs read the chips' decision in one shape: the model team's file field `chip_decision` (team.chip_dict). "Your
team" makes the same dict from its plan (chip_dict(plan.chips)), so the two tabs say the same thing the same way.
- chip_line(): the move card's chip line: "Play Triple Captain: Haaland scores three times. +5.2 points against
  waiting, better in 7 of 10." or "No chip this week. …" (with the best chip now and why it waits).
- squad_line(): a Wildcard or Free Hit this week, in place of the move line: the moves (no hit), and for a Free Hit the
  deadline the squad returns at.
- lines(): under the plan strip: the chips planned inside the horizon, later (beyond it), on hold, not planned, and each
  set that ends inside the horizon with chips left ("Set 1 ends at the GW19 deadline (Fri 1 Jan): 3 chips left, 6
  deadlines.").
- NOTE: FPL shows a chip only after the deadline, so the advice cannot know a chip you set for the coming gameweek.
"""

from __future__ import annotations

import pandas as pd

from src.fpl.optimizer import chips as C

from . import times

NOTE = "If you already played a chip for GW{g}, this advice does not know it. FPL shows a chip only after the deadline."
NONE_LEFT = "No chips left to play."


def _pts(x: float) -> str:
    return f"{'+' if x >= 0 else '−'}{abs(x):.1f}"


def _label(chip: str, chip_set: int | None, two: set) -> str:
    """"Wildcard", or "Wildcard (set 2)" when a chip of that name is left in both sets."""
    return C.name(chip) + (f" (set {chip_set})" if chip in two and chip_set is not None else "")


def _two(cd: dict) -> set:
    names = [p["chip"] for p in cd.get("planned") or []]
    return {n for n in names if names.count(n) > 1}


def _against(o: dict) -> str:
    better = f", better in {o['better_in']} of 10" if o.get("better_in") is not None else ""
    return f"{_pts(o['gain'])} points against waiting{better}"


def _margin(cd: dict, chip: str) -> str:
    s = cd.get("settings") or {}
    share, gain = ("wildcard_min_share", "wildcard_min_gain") if chip == C.WILDCARD else ("chip_min_share",
                                                                                         "chip_min_gain")
    if share not in s:
        return "below the margin"
    return f"below the margin ({s[share] * 10:g} of 10 and {s[gain]:.1f} points)"


def chip_line(cd: dict | None, names: dict, gameweek: int | None, captain: int | None = None) -> str:
    """The chip line of the move card. cd: the chips' decision (team.chip_dict); None: no chip was looked at (no
    line). names: player_id -> FPL's short name. captain: the 11's captain (the Triple Captain goes to the vice when
    the captain has no match)."""
    if not cd:
        return ""
    if cd.get("status") == C.NONE_LEFT:
        return NONE_LEFT
    played = cd.get("played")
    if cd.get("status") == C.PLAY and played:
        chip = played["chip"]
        if chip == C.TRIPLE_CAPTAIN:
            who = names.get(cd.get("captain"), f"Player {cd.get('captain')}")
            vice = (" (the vice: the captain has no match)" if captain is not None and cd.get("captain") is not None
                    and int(cd["captain"]) != int(captain) else "")
            what = f"{who}{vice} scores three times"
        elif chip == C.BENCH_BOOST:
            what = "your four bench players' points count too"
        elif chip == C.FREE_HIT:
            what = f"a new squad for GW{gameweek} only" if gameweek else "a new squad for one gameweek"
        else:
            what = "a new squad for good, with no hit"
        text = f"Play {C.name(chip)}: {what}. {_against(played)}."
        if played.get("last"):
            text += f" Set {played['set']} ends at this deadline, so the chip plays when it gains anything (no margin)."
        return text
    text = "No chip this week."
    best = cd.get("best")
    if best:
        text += (f" The best chip now, {_label(best['chip'], best.get('set'), _two(cd))}, gains {_against(best)}: "
                 f"{_margin(cd, best['chip'])}.")
    return text


def squad_line(chip: str, pairs: str, moves: int, returns_to: int | None, free_next: int | None) -> str:
    """A Wildcard or Free Hit this week, in place of the move line: "Free Hit for this gameweek: A → B, C → D (2
    moves, no hit). Your squad returns at the GW15 deadline. It keeps your 1 free transfer, with no new one."."""
    when = "for this gameweek" if chip == C.FREE_HIT else "this week"
    count = f"{moves} move" if moves == 1 else f"{moves} moves"
    text = f"{C.name(chip)} {when}: {pairs} ({count}, no hit)." if moves else f"{C.name(chip)} {when}: no change."
    if chip == C.FREE_HIT and returns_to is not None:
        text += f" Your squad returns at the GW{returns_to} deadline."
    if free_next is not None:
        word = "free transfer" if free_next == 1 else "free transfers"
        text += f" The next deadline keeps your {free_next} {word}, with no new one."
    return text


def _day(ts) -> str:
    """The deadline's day in the reader's zone ("Fri 1 Jan"; step 11b: app/times.py)."""
    return times.day(ts)


def lines(cd: dict | None, deadlines: dict | None = None) -> list[str]:
    """Under the plan strip: each chip left and its week, then each set that ends inside the horizon with chips left.
    deadlines: gameweek -> deadline time (UTC), for the set's last deadline."""
    if not cd or cd.get("status") == C.NONE_LEFT:
        return []
    two = _two(cd)
    groups: dict[str, list[str]] = {C.PLANNED: [], C.LATER: [], C.HOLD: [], C.NOT_PLANNED: []}
    for p in sorted(cd.get("planned") or [], key=lambda p: p.get("gameweek") or 99):  # by week; on hold last
        if p["kind"] in groups:
            label = _label(p["chip"], p.get("set"), two)
            groups[p["kind"]].append(f"{label} GW{p['gameweek']}" if p.get("gameweek") else label)
    out = []
    if groups[C.PLANNED]:
        out.append(f"Planned: {', '.join(groups[C.PLANNED])}.")
    if groups[C.LATER]:
        out.append(f"Later, beyond the horizon: {', '.join(groups[C.LATER])}.")
    if groups[C.HOLD]:
        out.append(f"On hold: {', '.join(groups[C.HOLD])}. A Free Hit or Wildcard waits for a week inside the "
                   "horizon.")
    if groups[C.NOT_PLANNED]:
        out.append(f"Not planned: {', '.join(groups[C.NOT_PLANNED])}. It gains no points in the weeks the advice "
                   "looks at (one chip a gameweek; a Wildcard: this week only). If nothing changes, it is lost at its "
                   "set's end.")
    for s in cd.get("sets") or []:
        ts = (deadlines or {}).get(int(s["stop"]))
        day = f" ({_day(pd.Timestamp(ts))})" if ts is not None and pd.notna(ts) else ""
        n, k = int(s["left"]), int(s["deadlines_left"])
        text = (f"Set {s['set']} ends at the GW{s['stop']} deadline{day}: {n} chip{'' if n == 1 else 's'} left, "
                f"{k} deadline{'' if k == 1 else 's'}.")
        if n > k:
            text += f" One chip a gameweek: {n - k} will be lost."
        out.append(text)
    return out


def tag(chip: str | None) -> str:
    """The plan strip's tag: WC, FH, BB, TC; empty with no chip."""
    return C.tag(chip) if chip else ""
