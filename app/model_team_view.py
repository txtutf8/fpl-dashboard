"""Step 6a.1, chunk 3: the words of the model team on Plan, and the numbers of its points card. Plain dicts and tables
in, rows and text out (no Streamlit here). The step file is docs/steps/step-6a.1-model-team.md.

Step 11f moved the model team to Plan (decision 1): plan_view.from_file reads its newest saved file into the lanes. This
module keeps the words around them:
- the move line ("Move: X → Y, +2.4 points over 6 gameweeks, better in 8 of 10" or "Hold: …"), in small print. A file
  of step 6a.1 (one `move`, no plan) still reads;
- before the deadline "Plan for GW15, fixed at the deadline"; after it "Played in GW15";
- step 6b.1: the chip line (the file's `chip_decision`, in chips_view's words), a Wildcard or Free Hit in place of the
  move line, and the chips' planned weeks; in the score a chip column and each team's chip points. Files without chips
  still read;
- the rule line (RULES) and the detail line (when and on what it was decided, its settings).
The numbers of the card "Model team: points" (src/fpl/record/model_team.py): the three teams' totals, then one row
per gameweek; during a live gameweek each team's points so far (step 4.5), marked provisional. Since step 11.1c the
card is a row on Record (app/record_lean.py, decision 8); before (step 6a.1 to 11f) it sat at the bottom of Plan.
Before (step 6a.1 to 11e): the newest decision on a pitch (app/pitch.py, deleted in step 11f) with a strip "Plan".
Step 6a.2: under main's three teams, one line per challenger's team (challenger_tiles: its points since its start,
main's model team's points over the same gameweeks, the gap, its bank), and its points in each gameweek's line.
"""

from __future__ import annotations

import pandas as pd

from src.fpl.optimizer import chips as C
from src.fpl.optimizer import team as T

from . import chips_view as CV
from . import times

TEAM_NAMES = T.TEAM_NAMES
NO_FILE = ("The model team has no saved decision yet. It starts at the first deadline after step 6a.1 is merged: in "
           "the 24 hours before it, the save job picks a fresh £100m squad on our projections.")
NO_SCORE = "No gameweek is scored yet. The points show when FPL locks the model team's first gameweek."
LIVE_NOTE = ("Provisional: the 11's points so far, the captain twice. FPL makes automatic substitutions, and moves the "
             "captain's double to the vice, only at the end.")
RULES = ("The model team plays FPL by FPL's rules: £100m, one free transfer a gameweek (up to 5 saved), 4 points for "
         "each move beyond the free ones, and the chips. Its plan and its chips must pass the same margins as your "
         "advice; only this week's moves are made. FPL's numbers team plays the model team's chip in the same week; "
         "the no-transfers team plays none.")  # the rule line, in small print on Plan (step 11f)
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


def bank_text(bank) -> str:
    """Step 4.6: "Bank £12.6m"; "Bank –" when the file has none."""
    return "Bank –" if bank is None or pd.isna(bank) else f"Bank £{float(bank):.1f}m"


def banks_line(banks: dict, newest: dict) -> str:
    """Step 4.6 (risk R21), before any gameweek is scored: "Bank after the newest file: Model team £0.0m (GW14) · ...".
    banks: team -> its bank after its newest file; newest: team -> (gameweek, decision). "" with no bank."""
    rivals = sorted(t for t in banks if T.is_challenger(t))  # step 6a.2
    parts = [f"{T.team_name(t)} {bank_text(banks[t]).removeprefix('Bank ')}"
             + (f" (GW{newest[t][0]})" if t in newest else "") for t in (T.MODEL, T.FPL, T.HOLD, *rivals) if t in banks]
    return f"Bank after the newest file: {' · '.join(parts)}." if parts else ""


def tiles(totals: dict, banks: dict | None = None) -> list[tuple[str, str, str]]:
    """(label, value, sub-line) per team: total points, and the model team against the other two.
    banks (step 4.6, risk R21): team -> its bank after its newest file, shown next to its total."""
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
        value = f"{t['points']}" + (f" · {bank_text(banks[team])}" if banks and team in banks else "")
        out.append((TEAM_NAMES[team], value, sub))
    return out


def challenger_tiles(lines: list[dict]) -> list[tuple[str, str, str]]:
    """Step 6a.2: (label, value, sub-line) per challenger's team (src.fpl.record.model_team.challengers), as main's
    tiles: "Challenger c1", "112 · Bank £0.3m", "Model team 108 in the same 3 gameweeks · gap +4 · since GW16"."""
    out = []
    for c in lines:
        label = T.team_name(c["team"])
        bank = bank_text(c["bank"])
        if not c["gameweeks"]:
            out.append((label, f"– · {bank}", f"started GW{c['start']}, no gameweek scored yet"
                        + (f" · stopped after GW{c['stopped']}" if c["stopped"] is not None else "")))
            continue
        sub = f"since GW{c['since']}"
        if c["model"] is not None:
            sign = "+" if c["diff"] >= 0 else "−"
            sub = (f"Model team {c['model']} in the same {_gws(c['shared'])} · gap {sign}{abs(c['diff'])} · " + sub)
        if c["stopped"] is not None:
            sub += f" · stopped after GW{c['stopped']}"
        out.append((label, f"{c['points']} · {bank}", sub))
    return out


def table_rows(by_gw: pd.DataFrame) -> list[dict]:
    """One row per gameweek, newest first: GW, the three teams' points, the model team's move and captain.
    Step 6a.2: with a challenger's team, "challengers": its points that gameweek (None before its start), and its bank
    in "banks"."""
    out = []
    rivals = [c for c in by_gw.columns if T.is_challenger(c)]
    for r in by_gw.to_dict("records"):
        cap = r["captain"] if isinstance(r["captain"], str) else "–"
        if r["vice_used"]:
            cap += " (vice)"
        chip = r.get("chip")
        banks = {t: r.get(f"bank_{t}") for t in [*T.TEAMS, *rivals]}  # step 4.6
        out.append({"gameweek": int(r["gameweek"]),
                    **{t: (None if pd.isna(r[t]) else int(r[t])) for t in T.TEAMS},
                    "move": r["move"] or ("missed deadline" if r["source"] == "missed" else "–"), "captain": cap,
                    "chip": C.name(chip) if isinstance(chip, str) and chip else "",
                    "banks": {t: (None if b is None or pd.isna(b) else float(b)) for t, b in banks.items()},
                    **({"challengers": {t: (None if pd.isna(r[t]) else int(r[t])) for t in rivals}} if rivals else {})})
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
