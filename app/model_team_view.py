"""Step 6a.1, chunk 3: the numbers and words of the "Model team" tab. Plain dicts and tables in, cards, rows and text
out (no Streamlit here). The step file is docs/steps/step-6a.1-model-team.md.

The model team's newest saved decision (src/fpl/optimizer/team.py) on the same pitch as "Your team" (pitch.py):
- the squad that plays, after the moves: the best 11, the bench in order, the captain and vice, the new players marked IN;
- the move line ("Move: X → Y, +2.4 points over 6 gameweeks, better in 8 of 10" or "Hold: …");
- step 6b: the strip "Plan", one row per gameweek of the saved plan (this week fixed, the later weeks can change).
  A file of step 6a.1 (one `move`, no plan) still reads: its move line as before, and no strip.
- before the deadline "Plan for GW15, fixed at the deadline"; after it "Played in GW15".
- step 6b.1: the chip line (the file's `chip_decision`, in chips_view's words), a Wildcard or Free Hit in place of the
  move line, a chip tag in the strip and the chips' planned weeks under it; in the score a chip column and each team's
  chip points. Files without chips still read.
Under it the score (src/fpl/record/model_team.py): the three teams' totals, then one row per gameweek; during a live
gameweek each team's points so far (step 4.5), marked provisional.
The cards show what the model knew at the deadline: its points, and FPL's flag in the list it used.
"""

from __future__ import annotations

import pandas as pd

from src.fpl.optimizer import chips as C
from src.fpl.optimizer import team as T

from . import chips_view as CV
from . import times
from .pitch import Card

TEAM_NAMES = T.TEAM_NAMES
NO_FILE = ("The model team has no saved decision yet. It starts at the first deadline after step 6a.1 is merged: in "
           "the 24 hours before it, the save job picks a fresh £100m squad on our projections.")
NO_SCORE = "No gameweek is scored yet. The points show when FPL locks the model team's first gameweek."
LIVE_NOTE = ("Provisional: the 11's points so far, the captain twice. FPL makes automatic substitutions, and moves the "
             "captain's double to the vice, only at the end.")
SCORE_NOTE = ("Points: the final 11 after FPL's automatic substitutions (bench order, keeper for keeper, a valid "
              "formation), the captain twice (the vice if the captain played 0 minutes). Chips: Triple Captain "
              "counts that player three times; Bench Boost counts all 15, with no substitutions; a Free Hit squad "
              "scores for its gameweek, then the old squad returns; a Wildcard takes no hit. Chip points: the points "
              "with the chip minus the same 11 without it (a Free Hit: minus the squad that returns). Each decision "
              "was saved before its deadline and cannot change. A missed deadline keeps the last squad, 11 and "
              "captain.")


def _pts(x: float) -> str:
    return f"{x:.1f}".replace("-", "−")


def _gws(n: int) -> str:
    return f"{n} gameweek" if n == 1 else f"{n} gameweeks"


def _time(text: str | None) -> str:
    return times.day_clock(text) if text else "–"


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


def incoming(decision: dict) -> list[int]:
    """The players this week's moves bought: marked IN on the pitch (step 6b: one or two)."""
    return [int(m["in"]) for m in T.transfers_of(decision)]


def _pairs(moves: list[dict]) -> str:
    return ", ".join(f"{m['out_name']} → {m['in_name']}" for m in moves)


def _gain(gain: float, better_in, over: str, hits: int = 0) -> str:
    """"+2.4 points over 6 gameweeks (hits taken off), better in 8 of 10"."""
    text = f"{'+' if gain >= 0 else ''}{_pts(gain)} points over {over}" + (" (hits taken off)" if hits else "")
    return text + (f", better in {better_in} of 10" if better_in is not None else "")


def _alone(c: dict, moves: int, over: str) -> str:
    """Rule (b)'s numbers (the file's `this_week`): "These moves, then hold, gain …". None in a file saved before."""
    now = c.get("this_week")
    if not now:
        return ""
    one = moves == 1
    return (f"{'This move' if one else 'These moves'}, then hold, gain{'s' if one else ''} "
            f"{_gain(now['gain'], now['better_in'], over, now['hits'])}.")


def _moves(n: int) -> str:
    return f"{n} move" if n == 1 else f"{n} moves"


def name(decision: dict, pid) -> str:
    return next((p["name"] for p in decision["squad"] if int(p["player_id"]) == int(pid)), f"Player {pid}")


def when_line(decision: dict, now: pd.Timestamp) -> str:
    """"Plan for GW15, fixed at the deadline (Sat 12 Dec, 13:30 UTC)." before the deadline; "Played in GW15." after.
    Step 11b: the deadline in the reader's zone, named (app/times.py)."""
    g = decision["gameweek"]
    deadline = pd.Timestamp(decision["deadline_time"])
    if now < deadline:
        return f"Plan for GW{g}, fixed at the deadline ({times.day_clock(deadline)})."
    return f"Played in GW{g}."


def chip_line(decision: dict) -> str:
    """Step 6b.1: the chip line ("Play Bench Boost: …" or "No chip this week. …"). Empty in a file without chips."""
    names = {int(p["player_id"]): p["name"] for p in decision["squad"]}
    return CV.chip_line(decision.get("chip_decision"), names, decision["gameweek"], decision.get("captain"))


def chip_plays(decision: dict) -> bool:
    return bool(decision.get("chip"))


def chip_lines(decision: dict, deadlines: dict | None = None) -> list[str]:
    """Step 6b.1: under the strip, each chip's planned week and the sets that end inside the horizon."""
    return CV.lines(decision.get("chip_decision"), deadlines)


def move_line(decision: dict) -> str:
    """This week's moves or hold, in words. Step 6b's file: the plan's numbers; step 6a.1's file: its one move's.
    Step 6b.1: a Wildcard or Free Hit names its moves (no hit) and, for a Free Hit, the deadline the squad returns at."""
    status = decision["status"]
    made, plan = T.transfers_of(decision), decision.get("plan") or {}
    if decision.get("chip") in C.SQUAD_CHIPS:
        weeks = plan.get("weeks") or []
        back = decision.get("returns_to") or {}
        return CV.squad_line(decision["chip"], _pairs(made), len(made), back.get("gameweek"),
                             weeks[1].get("free_transfers") if len(weeks) > 1 else None)
    over = _gws(len(decision.get("horizon") or [])) if decision.get("numbers") == "xpts" else "next gameweek"
    if status == T.FIRST_SQUAD:
        return f"First squad: picked fresh for £100m. £{decision['bank']:.1f}m left in the bank."
    if status == T.NO_TRANSFERS:
        return "No transfers: this team keeps its first squad all season."
    if made:
        hit = f" (−{decision['hit']})" if decision.get("hit") else ""
        f = plan.get("followed")
        if f:
            gain, better, hits, later = f["gain"], f["better_in"], f["hits"], f["later"]
        else:  # step 6a.1's file
            gain, better, hits, later = made[0]["gain"], made[0].get("better_in"), 0, 0
        head = f"Move{'s' if len(made) > 1 else ''}: {_pairs(made)}{hit}"
        if not later:
            return f"{head}, {_gain(gain, better, over, hits)}."
        parts = [f"{head}.", _alone(f, len(made), over), f"The whole plan gains {_gain(gain, better, over, hits)}.",
                 f"It makes {_moves(later)} later."]
        return " ".join(x for x in parts if x)
    f, b = plan.get("followed"), plan.get("best")
    if status == T.HOLD_STATUS and plan.get("status") == "save" and f:
        return (f"Save the transfer: the plan makes {_moves(f['later'])} later and gains "
                f"{_gain(f['gain'], f['better_in'], over, f['hits'])}.")
    if status == T.HOLD_STATUS and b:
        what = f"{_pairs(b['now'])} this week" if b["now"] else "save this week, move later"
        text = (f"Hold: save the transfer. No plan passes the margin. The best plan ({what}) gains "
                f"{_gain(b['gain'], b['better_in'], over, b['hits'])}.")
        alone = _alone(b, len(b["now"]), over) if b["now"] and b.get("later") else ""
        return f"{text} {alone}" if alone else text
    best = (decision.get("moves") or [None])[0]
    if status == T.HOLD_STATUS and best is not None:
        text = (f"Hold: save the transfer. The best move ({best['out_name']} → {best['in_name']}) gains "
                f"{_pts(best['gain'])} points over {over}")
        return text + (f", better in {best['better_in']} of 10." if best.get("better_in") is not None else ".")
    problem = decision.get("problem") or "no move is worked out."
    return f"Hold: {problem[0].lower()}{problem[1:]}"


def makes_move(decision: dict) -> bool:
    """Step 5.2: the decision makes a move this week (the move card is lime), else it saves, holds or picks a first
    squad (a plain edge). Step 6b.1: a chip is a move too."""
    return chip_plays(decision) or (decision.get("status") not in (T.FIRST_SQUAD, T.NO_TRANSFERS)
                                    and bool(T.transfers_of(decision)))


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
                 f"point{'' if s['min_gain'] == 1 else 's'}")
        if "hit_min_share" in s:  # step 6b
            text += (f"; with a hit {s['hit_min_share'] * 10:g} of 10, {s['hit_min_gain']:.1f} point"
                     f"{'' if s['hit_min_gain'] == 1 else 's'}; up to {_moves(s['max_moves'])} a week")
        text += "."
    if decision.get("missed"):
        text += (f" Missed deadlines before it: {', '.join(f'GW{g}' for g in decision['missed'])} (the team kept its "
                 "squad, 11 and captain, and gained a free transfer).")
    return text


def plan_rows(decision: dict) -> list[dict]:
    """Step 6b's strip: one row per gameweek of the saved plan (advice_view.plan_rows' shape). A file of step 6a.1 has
    no plan: no rows. A first squad's week says "First squad". This week's row names the file's own captain, the one
    on the pitch and in the captain line (one captain per card)."""
    weeks = (decision.get("plan") or {}).get("weeks") or []
    chip = decision.get("chip")
    out = []
    for k, w in enumerate(weeks):
        if k == 0 and chip in C.SQUAD_CHIPS:  # step 6b.1: the move line lists the pairs; the strip counts them
            n = len(w["moves"])
            moves = f"{C.name(chip)}: {n} move{'' if n == 1 else 's'}, no hit"
        elif w["moves"]:
            moves = _pairs(w["moves"])
        else:
            moves = "First squad" if k == 0 and decision["status"] == T.FIRST_SQUAD else "Save"
        captain = w.get("captain_name") or "–"
        if k == 0 and decision.get("captain") is not None:
            captain = name(decision, decision["captain"])
        out.append({"gameweek": int(w["gameweek"]), "moves": moves, "hit": int(w.get("hit") or 0),
                    "free": w.get("free_transfers"), "captain": captain, "fixed": bool(w.get("fixed")),
                    "chip": CV.tag(w.get("chip"))})
    return out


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
        if t.get("chips"):  # step 6b.1: the chips played and their points, inside the total
            pts = int(t.get("chip_points") or 0)
            sub += (f" · chips {'+' if pts >= 0 else '−'}{abs(pts)} "
                    f"({', '.join(C.tag(c) for c in t['chips'])})")
        out.append((TEAM_NAMES[team], f"{t['points']}", sub))
    return out


def table_rows(by_gw: pd.DataFrame) -> list[dict]:
    """One row per gameweek, newest first: GW, the three teams' points, the model team's move and captain."""
    out = []
    for r in by_gw.itertuples(index=False):
        cap = r.captain if isinstance(r.captain, str) else "–"
        if r.vice_used:
            cap += " (vice)"
        chip = getattr(r, "chip", None)
        out.append({"gameweek": int(r.gameweek),
                    **{t: (None if pd.isna(getattr(r, t)) else int(getattr(r, t))) for t in T.TEAMS},
                    "move": r.move or ("missed deadline" if r.source == "missed" else "–"), "captain": cap,
                    "chip": C.name(chip) if isinstance(chip, str) and chip else ""})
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
