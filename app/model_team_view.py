"""Step 6a.1, chunk 3: the numbers and words of the "Model team" tab. Plain dicts and tables in, cards, rows and text
out (no Streamlit here). The step file is docs/steps/step-6a.1-model-team.md.

The model team's newest saved decision (src/fpl/optimizer/team.py) on the same pitch as "Your team" (pitch.py):
- the squad that plays, after the move: the best 11, the bench in order, the captain and vice, the new player marked IN;
- the move line ("Move: X → Y, +2.4 points over 6 gameweeks, better in 8 of 10" or "Hold: …");
- before the deadline "Plan for GW15, fixed at the deadline"; after it "Played in GW15".
Under it the score (src/fpl/record/model_team.py): the three teams' totals, then one row per gameweek; during a live
gameweek each team's points so far (step 4.5), marked provisional.
The cards show what the model knew at the deadline: its points, and FPL's flag in the list it used.
"""

from __future__ import annotations

import pandas as pd

from src.fpl.optimizer import team as T

from .pitch import Card

TEAM_NAMES = T.TEAM_NAMES
NO_FILE = ("The model team has no saved decision yet. It starts at the first deadline after step 6a.1 is merged: in "
           "the 24 hours before it, the save job picks a fresh £100m squad on our projections.")
NO_SCORE = "No gameweek is scored yet. The points show when FPL locks the model team's first gameweek."
LIVE_NOTE = ("Provisional: the 11's points so far, the captain twice. FPL makes automatic substitutions, and moves the "
             "captain's double to the vice, only at the end.")
SCORE_NOTE = ("Points: the final 11 after FPL's automatic substitutions (bench order, keeper for keeper, a valid "
              "formation), the captain twice (the vice if the captain played 0 minutes). Each decision was saved "
              "before its deadline and cannot change. A missed deadline keeps the last squad, 11 and captain.")


def _pts(x: float) -> str:
    return f"{x:.1f}".replace("-", "−")


def _gws(n: int) -> str:
    return f"{n} gameweek" if n == 1 else f"{n} gameweeks"


def _time(text: str | None) -> str:
    return f"{pd.Timestamp(text):%a %d %b %H:%M} UTC" if text else "–"


def flagged(entry: dict) -> bool:
    """FPL flagged him in the list the decision used: a status other than "available", or a chance below 100%."""
    status, chance = entry.get("status"), entry.get("chance")
    return (status is not None and status != "a") or (chance is not None and int(chance) < 100)


def cards(decision: dict) -> tuple[list[Card], list[Card]]:
    """(the 11's cards, the bench's cards in order): FPL's short name, the decision's points for the gameweek."""
    by_id = {int(p["player_id"]): p for p in decision["squad"]}

    def one(pid) -> Card:
        p = by_id.get(int(pid), {})
        return Card(int(pid), str(p.get("name", f"Player {pid}")), str(p.get("position", "")), p.get("points"),
                    flagged(p))

    return [one(p) for p in decision["starters"]], [one(p) for p in decision["bench"]]


def incoming(decision: dict) -> int | None:
    """The player the move bought: marked IN on the pitch."""
    m = decision.get("move")
    return int(m["in"]) if m else None


def name(decision: dict, pid) -> str:
    return next((p["name"] for p in decision["squad"] if int(p["player_id"]) == int(pid)), f"Player {pid}")


def when_line(decision: dict, now: pd.Timestamp) -> str:
    """"Plan for GW15, fixed at the deadline (Sat 12 Dec 13:30 UTC)." before the deadline; "Played in GW15." after."""
    g = decision["gameweek"]
    deadline = pd.Timestamp(decision["deadline_time"])
    if now < deadline:
        return f"Plan for GW{g}, fixed at the deadline ({deadline:%a %d %b %H:%M} UTC)."
    return f"Played in GW{g}."


def move_line(decision: dict) -> str:
    """The move or hold, in words."""
    status, m = decision["status"], decision.get("move")
    over = _gws(len(decision.get("horizon") or [])) if decision.get("numbers") == "xpts" else "next gameweek"
    if status == T.FIRST_SQUAD:
        return f"First squad: picked fresh for £100m. £{decision['bank']:.1f}m left in the bank."
    if status == T.NO_TRANSFERS:
        return "No transfers: this team keeps its first squad all season."
    if m is not None:
        text = f"Move: {m['out_name']} → {m['in_name']}, {'+' if m['gain'] >= 0 else ''}{_pts(m['gain'])} points over {over}"
        return text + (f", better in {m['better_in']} of 10." if m.get("better_in") is not None else ".")
    best = (decision.get("moves") or [None])[0]
    if status == T.HOLD_STATUS and best is not None:
        text = (f"Hold: save the transfer. The best move ({best['out_name']} → {best['in_name']}) gains "
                f"{_pts(best['gain'])} points over {over}")
        return text + (f", better in {best['better_in']} of 10." if best.get("better_in") is not None else ".")
    problem = decision.get("problem") or "no move is worked out."
    return f"Hold: {problem[0].lower()}{problem[1:]}"


def captain_line(decision: dict) -> str:
    return f"Captain {name(decision, decision['captain'])}, vice {name(decision, decision['vice'])}."


def detail_line(decision: dict) -> str:
    """When and on what the decision was made, and its free transfers, bank and settings."""
    numbers = "our projections (main)" if decision.get("numbers") == "xpts" else "FPL's ep_next"
    text = (f"Decided on {numbers}, saved {_time(decision.get('saved_at'))}, from the player list of "
            f"{_time(decision.get('players_saved_at'))}.")
    free = decision.get("free_transfers")
    text += f" Free transfers: {free if free is not None else '– (a first squad)'}. Bank: £{decision['bank']:.1f}m."
    s = decision.get("settings") or {}
    if "min_share" in s:
        text += (f" Settings: horizon {s['horizon']}, {s['min_share'] * 10:g} of 10, {s['min_gain']:.1f} "
                 f"point{'' if s['min_gain'] == 1 else 's'}.")
    if decision.get("missed"):
        text += (f" Missed deadlines before it: {', '.join(f'GW{g}' for g in decision['missed'])} (the team kept its "
                 "squad, 11 and captain, and gained a free transfer).")
    return text


def tiles(totals: dict) -> list[tuple[str, str, str]]:
    """(label, value, sub-line) per team: total points, and the model team against the other two."""
    out = []
    for team in T.TEAMS:
        t = totals["teams"].get(team)
        if t is None:
            continue
        sub = f"since GW{t['since']}"
        vs = totals["vs"].get(team)
        if vs is not None:
            sign = "+" if vs["diff"] >= 0 else "−"
            sub = f"Model team {sign}{abs(vs['diff'])} since GW{vs['since']}"
        out.append((TEAM_NAMES[team], f"{t['points']}", sub))
    return out


def table_rows(by_gw: pd.DataFrame) -> list[dict]:
    """One row per gameweek, newest first: GW, the three teams' points, the model team's move and captain."""
    out = []
    for r in by_gw.itertuples(index=False):
        cap = r.captain if isinstance(r.captain, str) else "–"
        if r.vice_used:
            cap += " (vice)"
        out.append({"gameweek": int(r.gameweek),
                    **{t: (None if pd.isna(getattr(r, t)) else int(getattr(r, t))) for t in T.TEAMS},
                    "move": r.move or ("missed deadline" if r.source == "missed" else "–"), "captain": cap})
    return out


def live_line(so_far: dict, gameweek: int) -> str:
    """"GW15 so far (provisional): Model team 38, No transfers 35, FPL's numbers 40. 7 of 11 of the model team's
    players' matches finished." so_far: team -> (TeamSoFar, source)."""
    parts = [f"{TEAM_NAMES[t]} {so_far[t][0].points}" for t in T.TEAMS if t in so_far]
    if not parts:
        return ""
    text = f"GW{gameweek} so far (provisional): {', '.join(parts)}."
    if T.MODEL in so_far:
        s = so_far[T.MODEL][0]
        text += f" {s.done} of {s.players} of the model team's players' matches finished."
    return text
