"""Step 11d: the numbers and words of Week. Plain tables in, plain dicts and words out (no Streamlit, no HTML here).

The design is docs/design.md, "Screen: Week", with the visual grammar and decisions 2, 3, 6, 8, 9 and 10. The step
file is docs/steps/step-11d-week.md. In this order:
1. Deadline: the next deadline, the time left, the share of the time gone since the last deadline.
2. Last week · GWnn (a finished gameweek) or This week so far · GWnn (a live one): your points against the forecast
   for the same players, by step 4.5.1's own functions (team_view.projected): decision 6.
3. The call: one line, the 10 runs of the number that decides (decision 10), each swap, one sentence on why, the
   captain against the vice in ten tiles, the chip (step 6b.1), risk R18's two lines, rule 8's notes.
4. The flag strip (advice_view.alerts).
5. Your lineup: the 11 after this week's moves, three views on one scale each: next gameweek's forecast, the last
   gameweek's result (or this gameweek so far), the season so far (step 11a).
6. After this week: the plan's later weeks as tiles, the whole plan's gain and runs.
Every sentence states numbers. A judgement word comes only from a rule here: "running hot" (HOT), "a coin flip" (COIN).
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from src.fpl import live as L
from src.fpl.optimizer import chips as C
from src.fpl.optimizer import plan as PL
from src.fpl.optimizer import runs as RU
from src.fpl.record.so_far import BACKTEST, REBUILT, SAVED

from . import advice_view as AV
from . import player_view as PV
from . import sources
from . import team_view as TV
from .spot_check import flag

HOT = 10.0  # "running hot": his vs model is this many points or more above the regular starters' average (a guess)
COIN = (4, 5, 6)  # "a coin flip": the captain scores at least as much as the vice in 4, 5 or 6 of 10 runs
RUNS_STEP = 5  # the runs' axis: steps of 5 points, at least −5 to +5, 0 always on it
LINEUP_SCALE = PV.WEEK_SCALE  # one gameweek: 0–15, raised in steps of 5 (docs/design.md, the visual grammar)
SEASON_SCALE, SEASON_STEP = 90, 30  # a season so far: 0–90, raised in steps of 30
SWAP_STEP = 10  # the swaps' bars: one scale, raised in steps of 10 points
TOP_SCORERS = 2  # "Most points": the two players who counted with the most points
VIEWS = ("forecast", "result", "season")
POSITIONS = ("GK", "DEF", "MID", "FWD")
MINUS = PV.MINUS
HOW_RUNS = ("Gain: the expected points over the horizon against holding every week, after hits. The 10 runs sum up "
            "the simulations: N runs come from the simulations that come out ahead, the others from those that do "
            "not, each the middle of its slice. N is \"better in N of 10\", rounded down.")
R18 = "Settings not yet tested."  # risk R18's first line; the second names the last deadline (r18_lines)


# ---------- small rules ----------

def signed(x, d: int = 1) -> str:
    """+8.4, −2.0; 0.0 without a sign."""
    return PV.signed(x, d)


def pts(x, d: int = 1) -> str:
    return PV.points(x, d)


def plural(n: int, word: str, many: str | None = None) -> str:
    return f"{n} {word if n == 1 else (many or word + 's')}"


def span(first: int, last: int) -> str:
    """"GW14–19" or "GW14"."""
    return f"GW{first}" if first == last else f"GW{first}–{last}"


def scale_top(values, least: float, step: float) -> float:
    return PV.scale_top(values, least, step)


# ---------- 1. the deadline ----------

def time_left(seconds: float) -> str:
    """"1d 3h", "5h 12m", "12m" (whole minutes, rounded down)."""
    s = max(0, int(seconds))
    days, rest = divmod(s, 86400)
    hours, rest = divmod(rest, 3600)
    if days:
        return f"{days}d {hours}h"
    if hours:
        return f"{hours}h {rest // 60}m"
    return f"{rest // 60}m"


def deadline(deadlines: dict | None, now) -> dict | None:
    """The next deadline after now: gameweek, time (UTC), time left, and the share of the time from the last deadline
    to this one that has gone (None before the first deadline). None: no deadline is left (the season is over)."""
    if not deadlines or now is None:
        return None
    now = pd.Timestamp(now)
    found = []
    for g, t in deadlines.items():
        if t is None or (not isinstance(t, str) and pd.isna(t)):
            continue
        t = pd.Timestamp(t)
        found.append((t.tz_localize("UTC") if t.tzinfo is None else t, int(g)))
    found.sort()
    nxt = next(((t, g) for t, g in found if t > now), None)
    if nxt is None:
        return None
    before = [t for t, _ in found if t <= now]
    left = (nxt[0] - now).total_seconds()
    gone = None
    if before:
        whole = (nxt[0] - before[-1]).total_seconds()
        gone = min(1.0, max(0.0, 1.0 - left / whole)) if whole > 0 else None
    return {"gameweek": nxt[1], "time": nxt[0], "left": time_left(left), "gone": gone}


# ---------- 2. last week, or this week so far ----------

def names_of(data) -> dict[int, str]:
    return AV.names(data)


def top_scorers(s: L.TeamSoFar, names: dict, n: int = TOP_SCORERS) -> list[dict]:
    """The players who counted with the most points (counted: captain x2), most first; 0 points or less: none."""
    rows = s.rows[s.rows["counts"]].sort_values(["counted_points", "slot"], ascending=[False, True])
    out = []
    for r in rows.head(n).itertuples(index=False):
        if int(r.counted_points) <= 0:
            continue
        out.append({"player_id": int(r.player_id), "name": names.get(int(r.player_id), f"Player {int(r.player_id)}"),
                    "points": int(r.points), "counted": int(r.counted_points), "multiplier": int(r.multiplier)})
    return out


def scorer_words(top: list[dict]) -> str:
    """"Most points: Striker 9 (captain, ×2: 18), Wall 7."."""
    if not top:
        return ""
    parts = []
    for t in top:
        extra = f" (captain, ×{t['multiplier']}: {t['counted']})" if t["multiplier"] > 1 else ""
        parts.append(f"{t['name']} {t['points']}{extra}")
    return f"Most points: {', '.join(parts)}."


def team_result(s: L.TeamSoFar, p: TV.Projected, names: dict, live: bool, average: tuple | None = None) -> dict:
    """The card "Last week · GWnn" (a finished gameweek, live False) or "This week so far · GWnn" (live True).
    The numbers are step 4.5.1's (decision 6): s from src.fpl.live.team_so_far, p from team_view.projected, so the
    card and step 4.5.1's line agree for the same inputs. compare: the players who count whose every match has
    finished (or who have no match), on both sides: their points (p.points) and their forecast (p.total). None
    before the first of them finishes, or with no file. average: (FPL's average manager's points, final), only for
    a finished gameweek."""
    compare, message = None, ""
    if p.failed:
        message = "The saved projection did not load."
    elif p.source is None:
        message = f"No projection was saved before the GW{s.gameweek} deadline."
    elif p.played == 0:
        message = "No comparison yet: none of your players' matches has finished."
    else:
        diff = p.points - p.total
        compare = {"points": p.points, "forecast": p.total, "players": p.done, "all": p.done == p.players,
                   "diff": diff, "whole": PV.whole(diff), "rebuilt": p.source == sources.REBUILT}
    avg, avg_final = (average or (None, False))
    if live:
        avg = None  # FPL's average moves during the gameweek; the saved season file is a day old
    bench = ""
    if s.chip == L.BENCH_BOOST:
        bench = "Bench Boost: the bench counted."
    elif live:
        bench = (f"Bench: {plural(s.bench_points, 'point')} so far, not added: FPL makes automatic substitutions "
                 "only at the end.")
    elif s.bench_points:
        bench = (f"Bench: {plural(s.bench_points, 'point')}, not counted here. FPL's automatic substitutions can "
                 "add some of them; this page does not.")
    chip = "Triple Captain: the captain counted three times." if s.chip == L.TRIPLE_CAPTAIN else ""
    return {"gameweek": s.gameweek, "live": live, "points": s.points, "players": s.players, "done": s.done,
            "compare": compare, "message": message, "average": avg, "average_final": bool(avg_final),
            "top": top_scorers(s, names), "bench": bench, "chip": chip, "fetched_at": s.fetched_at, "s": s, "p": p}


def result_words(r: dict) -> str:
    """The line under the big number: "points, 31 more than the forecast" (whole points, half up)."""
    c = r["compare"]
    if c is None:
        return "points so far (provisional)" if r["live"] else "points"
    n = c["whole"]
    how = ("the same as the forecast" if n == 0 else
           f"{plural(abs(n), 'more', 'more')} than the forecast" if n > 0 else f"{abs(n)} fewer than the forecast")
    if r["live"]:
        who = "every player" if c["all"] else f"the {plural(c['players'], 'finished player')}"
        return f"points so far (provisional). For {who}: {c['points']}, {how}"
    return f"points, {how}"


def result_scale(r: dict) -> float:
    c = r["compare"]
    values = [r["points"], r["average"]] + ([c["points"], c["forecast"]] if c else [])
    return scale_top(values, 10, 10)


# ---------- 3. the call ----------

def horizon_span(plan: PL.Plan) -> str:
    if not plan.weeks:
        return ""
    return span(plan.weeks[0].gameweek, plan.weeks[-1].gameweek)


def headline(plan: PL.Plan, data) -> str:
    """The call in one line, cut from step 6a and 6b's move line: "Make 2 transfers (−4). Captain Haaland.",
    "Save the transfer. Captain Haaland.", "Hold: no plan passes the margin. Captain Haaland.", "Hold: no move fits
    the bank. Captain Haaland." Step 6b.1: "Play your Free Hit: 11 moves, no hit. Captain X." or "Make 1 transfer.
    Play Bench Boost. Captain X."."""
    n = names_of(data)
    lu = plan.lineup
    cap = f" Captain {n.get(lu.captain, lu.captain)}." if lu is not None else ""
    chip = AV.squad_chip(plan)
    if chip is not None:
        return f"Play your {C.name(chip)}: {plural(len(plan.moves), 'move')}, no hit.{cap}"
    parts = []
    if plan.status == PL.MOVE and plan.moves:
        hit = f" (−{plan.hit})" if plan.hit else ""
        parts.append(f"Make {plural(len(plan.moves), 'transfer')}{hit}.")
    elif plan.status == PL.SAVE:
        free = plan.weeks[0].free if plan.weeks else None
        parts.append("Save the transfer." if not free or free <= 1 else f"Save your {free} free transfers.")
    elif plan.status == PL.HOLD:
        parts.append("Hold: no plan passes the margin.")
    elif plan.status == PL.NO_MOVE:
        problem = plan.problem or "no move is worked out."
        parts.append(f"Hold: {problem[0].lower()}{problem[1:]}")
    if AV.chip_plays(plan):
        parts.append(f"Play {C.name(plan.chips.chip.name)}.")
    return " ".join(parts) + cap


def runs_view(values, better_in: int | None, gain: float, title: str, below: bool = False) -> dict | None:
    """The 10 runs as the page draws them (decision 10): low to high, lime above 0 and magenta at 0 or below, the
    average dashed, on an axis in steps of RUNS_STEP with 0 on it. n: the margin's own "better in N of 10";
    ahead: the runs above 0. runs.py makes them equal; the tests check it."""
    if values is None or better_in is None:
        return None
    v = [float(x) for x in values]
    lo = min(-RUNS_STEP, math.floor(min(v + [gain]) / RUNS_STEP) * RUNS_STEP)
    hi = max(RUNS_STEP, math.ceil(max(v + [gain]) / RUNS_STEP) * RUNS_STEP)
    return {"values": v, "n": int(better_in), "ahead": RU.above(v), "average": float(gain), "title": title,
            "below": below, "low": float(lo), "high": float(hi)}


def decision(plan: PL.Plan) -> tuple[PL.Candidate | None, str]:
    """The candidate whose runs decide this week (decision 10) and what it is: a move this week: "these moves, then
    hold" (step 6b's rule b); a saved transfer: the whole plan; a hold: the best plan, which failed the margin."""
    if plan.status == PL.MOVE and plan.chosen is not None:
        return plan.chosen.this_week, "move"
    if plan.status == PL.SAVE and plan.chosen is not None:
        return plan.chosen, "save"
    if plan.status == PL.HOLD and plan.best is not None:
        return plan.best, "hold"
    return None, ""


def call_runs(plan: PL.Plan) -> dict | None:
    """The runs under the call's line. None: a Wildcard or Free Hit this week (the chip's runs decide), or no plan
    was judged (no move fits the bank, no free transfer)."""
    if AV.squad_chip(plan) is not None:
        return None
    c, kind = decision(plan)
    if c is None:
        return None
    gws = horizon_span(plan)
    title = {"move": f"10 ways {gws} could go after {'this move' if len(plan.moves) == 1 else 'these moves'}",
             "save": f"10 ways {gws} could go with this plan",
             "hold": f"10 ways {gws} could go with the best plan"}[kind]
    return runs_view(c.runs, c.better_in, c.gain, title, below=kind == "hold")


def chip_runs(plan: PL.Plan) -> dict | None:
    """The chip's runs against waiting, when a chip plays this week (step 6b.1)."""
    if not AV.chip_plays(plan) or plan.chips.chosen is None:
        return None
    o = plan.chips.chosen
    return runs_view(o.runs, o.better_in, o.gain, f"10 ways it could go with {C.name(o.chip.name)} now, against "
                                                  "waiting")


def margin_words(plan: PL.Plan) -> str:
    s = plan.settings
    if "min_share" not in s:
        return ""
    text = f"The margin: better in {s['min_share'] * 10:g} of 10 and {s['min_gain']:.1f} points or more"
    if "hit_min_share" in s:
        text += f"; with a hit {s['hit_min_share'] * 10:g} of 10 and {s['hit_min_gain']:.1f} points"
    return text + "."


def projected_sum(data, pid: int, gameweeks: list[int]) -> float:
    p = data.projections
    rows = p[(p["player_id"].astype("int64") == pid) & p["target_gameweek"].isin(gameweeks)]
    return float(rows["xpts"].sum())


def swaps(plan: PL.Plan, data) -> dict | None:
    """Each swap this week: the out player's and the in player's projected points over the horizon, and the
    difference. None: no move this week, or a Wildcard or Free Hit (its line lists the moves)."""
    if not (plan.status == PL.MOVE and plan.moves) or AV.squad_chip(plan) is not None:
        return None
    gws = [w.gameweek for w in plan.weeks]
    n = names_of(data)
    rows = []
    for o, i in plan.moves:
        a, b = projected_sum(data, o, gws), projected_sum(data, i, gws)
        rows.append({"out_id": int(o), "out": n.get(o, f"Player {o}"), "out_pts": a,
                     "in_id": int(i), "in": n.get(i, f"Player {i}"), "in_pts": b, "gain": b - a})
    return {"rows": rows, "span": horizon_span(plan), "top": scale_top([x for r in rows for x in (r["out_pts"],
                                                                                              r["in_pts"])], 10,
                                                                     SWAP_STEP)}


def starters_gap(so: dict | None) -> float | None:
    if so is None:
        return None
    s = so["summary"]
    if s.empty or pd.isna(s["starters_gap"].iloc[0]):
        return None
    return float(s["starters_gap"].iloc[0])


def hot_out(sw: dict | None, so: dict | None) -> list[tuple[str, float]]:
    """The players out who are "running hot": (name, vs model), in the swaps' order. A player out is running hot only
    when his vs model is HOT points or more above the regular starters' average (step 11a's starters_gap). One rule
    for step 11d's sentence, the lean screen's sentence (step 11.1d) and Player's "Hot" (lean decision 7)."""
    gap = starters_gap(so)
    if sw is None or gap is None:
        return []
    players = so["players"].set_index("player_id")
    return [(r["out"], float(players.at[r["out_id"], "vs_model"])) for r in sw["rows"]
            if r["out_id"] in players.index and float(players.at[r["out_id"], "vs_model"]) - gap >= HOT - 1e-9]


def why(plan: PL.Plan, data, so: dict | None) -> str:
    """One sentence on why, from the data. A player out is "running hot" only when his vs model is HOT points or
    more above the regular starters' average (step 11a's starters_gap). Then the swaps' gains. Then, when the
    decision's gain differs from the swaps' sum by half a point or more, why: the 11, the captain and the hit."""
    sw = swaps(plan, data)
    if sw is None:
        return ""
    out = []
    gap = starters_gap(so)
    if gap is not None:
        hot = hot_out(sw, so)
        if hot:
            first = f"{hot[0][0]} is {pts(hot[0][1], 0)} points above what the model expected so far"
            rest = "".join(f", {name} {pts(v, 0)}" for name, v in hot[1:])
            lead = "Both players out are running hot: " if len(hot) == 2 == len(sw["rows"]) else (
                "The player out is running hot: " if len(sw["rows"]) == 1 else "Running hot: ")
            out.append(f"{lead}{first}{rest}. Regular starters sit {signed(gap, 0)} on average.")
    gains = [r["gain"] for r in sw["rows"]]
    words = " and ".join(signed(g) for g in gains)
    out.append(f"The swap{'s gain' if len(gains) > 1 else ' gains'} {words} projected points over {sw['span']}.")
    c, _ = decision(plan)
    if c is not None and abs(c.gain - sum(gains)) >= 0.5:
        how = "larger" if c.gain > sum(gains) else "smaller"
        hit = ", and the hit" if c.hits else ""
        out.append(f"The decision's gain, {signed(c.gain)}, is {how} than the swaps' sum: it counts only the 11 who "
                   f"play each week and the captain twice{hit}.")
    return " ".join(out)


def initials(a: str, b: str) -> tuple[str, str]:
    """The tiles' letters: the first letter of each name; "C" and "V" when they are the same letter."""
    x, y = (a.strip()[:1] or "C").upper(), (b.strip()[:1] or "V").upper()
    return ("C", "V") if x == y else (x, y)


def captain(plan: PL.Plan, data) -> dict | None:
    """Captain and vice with this gameweek's expected points, and the ten tiles: N filled, N = step 6a's captain
    share rounded down (decision 10). A tie counts for the captain, so the words say "scores at least as much as"."""
    lu = plan.lineup
    n = plan.captain_better_in
    if lu is None or n is None:
        return None
    names = names_of(data)
    c, v = names.get(lu.captain, f"Player {lu.captain}"), names.get(lu.vice, f"Player {lu.vice}")
    ci, vi = initials(c, v)
    lead = "A coin flip: " if n in COIN else ""
    return {"captain": c, "vice": v, "captain_id": lu.captain, "vice_id": lu.vice,
            "captain_xpts": plan.xpts.get(lu.captain), "vice_xpts": plan.xpts.get(lu.vice), "n": int(n),
            "letters": (ci, vi), "words": f"{lead}{c} scores at least as much as {v} in {n} of 10 runs."}


def r18_lines(team) -> list[str]:
    """Risk R18's two lines: shown on the call in every case with a squad. The deadline is the last passed one: FPL
    shows moves made since then only after the next deadline (step 1.8)."""
    gw = getattr(team, "last_gameweek", None)
    when = f"the GW{gw} deadline" if gw else "the last deadline"
    return [R18, f"Moves made since {when} are not counted."]


def call(plan: PL.Plan, data, team, so: dict | None, warnings: list[str] | None) -> dict:
    """Everything "The call" card shows (docs/design.md, "Screen: Week", item 3)."""
    chip_line = AV.chip_line(plan, data)
    return {"headline": headline(plan, data), "runs": call_runs(plan), "chip_runs": chip_runs(plan),
            "below": margin_words(plan) if plan.status == PL.HOLD else "",
            "swaps": swaps(plan, data), "why": why(plan, data, so), "captain": captain(plan, data),
            "chip": chip_line, "chip_plays": AV.chip_plays(plan),
            "squad_line": AV.move_line(plan, data) if AV.squad_chip(plan) is not None else "",
            "r18": r18_lines(team), "notes": AV.notes(plan, data, warnings), "moved": AV.makes_move(plan)}


# ---------- 5. your lineup ----------

def _info(data) -> pd.DataFrame:
    p = data.players.dropna(subset=["player_id"]).drop_duplicates("player_id", keep="last")
    return p.assign(player_id=p["player_id"].astype("int64")).set_index("player_id")


def flag_tag(p) -> str:
    """A short amber tag for an FPL flag: "75%", or the flag's word ("Injured") with no chance."""
    if p is None or not AV.flagged(p):
        return ""
    chance = p.get("chance_next")
    if chance is not None and pd.notna(chance):
        return f"{int(chance)}%"
    word, _ = flag(p.get("status"), chance, p.get("news"))
    return word.split(",")[0]


def player_rows(plan: PL.Plan, data, ids) -> list[dict]:
    """name, position, tags (C, V, IN, the flag) for a list of player ids, in that order."""
    info = _info(data)
    lu = plan.lineup
    incoming = set(AV.incoming(plan))
    out = []
    for pid in ids:
        pid = int(pid)
        p = info.loc[pid] if pid in info.index else None
        tags = []
        if lu is not None and pid == lu.captain:
            tags.append("C")
        if lu is not None and pid == lu.vice:
            tags.append("V")
        if pid in incoming:
            tags.append("IN")
        out.append({"player_id": pid, "name": str(p["name"]) if p is not None else f"Player {pid}",
                    "position": str(p["position"]) if p is not None else "", "tags": tags, "flag": flag_tag(p)})
    return out


def formation(plan: PL.Plan) -> str:
    """"3-4-3" (decision 2: the formation in the card's title, in place of the pitch)."""
    lu = plan.lineup
    return "-".join(str(x) for x in lu.formation) if lu is not None else ""


def captain_times(plan: PL.Plan) -> int:
    """How many times the captain counts this week: 3 with Triple Captain, else 2."""
    return 3 if AV.chip_plays(plan) and plan.chips.chip.name == C.TRIPLE_CAPTAIN else 2


def forecast_view(plan: PL.Plan, data) -> dict:
    """Next gameweek: each starter's expected points, floor and ceiling (one match; a double: the sum, no range;
    a blank: 0, "no match"), the XI's total (captain counted twice, or three times), and the bench."""
    lu = plan.lineup
    gw = data.made_for
    short = PV.short_names(data)
    rows = []
    for r in player_rows(plan, data, lu.starters):
        mine = PV.gameweek_rows(data, r["player_id"], gw)
        n = len(mine)
        x = float(mine["xpts"].sum()) if n else 0.0
        low = high = None
        if n == 1 and {"xpts_p10", "xpts_p90"} <= set(mine.columns) and pd.notna(mine["xpts_p10"].iloc[0]) \
                and pd.notna(mine["xpts_p90"].iloc[0]):
            low, high = float(mine["xpts_p10"].iloc[0]), float(mine["xpts_p90"].iloc[0])
        second = (f"{r['position']} · no match" if n == 0 else f"{r['position']} · {plural(n, 'match', 'matches')}"
                  if n > 1 else f"{r['position']} · {PV.fixtures_text(mine, short)}")
        rows.append({**r, "second": second, "expected": x, "low": low, "high": high, "matches": n})
    times_c = captain_times(plan)
    total = sum(r["expected"] for r in rows) + (times_c - 1) * next(
        (r["expected"] for r in rows if r["player_id"] == lu.captain), 0.0)
    bench = []
    for r in player_rows(plan, data, lu.bench):
        mine = PV.gameweek_rows(data, r["player_id"], gw)
        bench.append({**r, "expected": float(mine["xpts"].sum()) if len(mine) else 0.0, "matches": len(mine)})
    ranged = [r for r in rows if r["low"] is not None]
    sentence = ""
    if ranged:
        floors = [PV.whole(r["low"]) for r in ranged]
        ceilings = [PV.whole(r["high"]) for r in ranged]
        lo = (f"Every floor is {min(floors)}" if min(floors) == max(floors)
              else f"Floors run from {min(floors)} to {max(floors)}")
        hi = (f"every ceiling is {min(ceilings)}" if min(ceilings) == max(ceilings)
              else f"ceilings from {min(ceilings)} to {max(ceilings)}")
        who = "" if len(ranged) == len(rows) else f" (the {len(ranged)} starters with one match)"
        sentence = f"{lo} and {hi}{who}. One match in 10 lands below the floor, one in 10 above the ceiling."
    values = [v for r in rows for v in (r["expected"], r["high"])]
    times_word = "three times" if times_c == 3 else "twice"
    return {"gameweek": gw, "rows": rows, "bench": bench, "total": total, "times": times_word,
            "sentence": sentence, "top": scale_top(values, LINEUP_SCALE, PV.SCALE_STEP),
            "bottom": PV.scale_bottom([r["expected"] for r in rows], PV.SCALE_STEP)}


def result_inputs(live: L.Live, proj: sources.LiveProjection | None, data) -> dict:
    """One gameweek's results per player (a finished gameweek from its saved file, or the live read), with the
    projection saved before its deadline for the same matches (step 4.5.1's rule: team_view.own_projection).
    The range only for a player with one match and a file with step 3d.1's columns."""
    states = L.player_states(live).set_index("player_id")
    points = live.players.dropna(subset=["player_id"]).astype({"player_id": "int64"}).set_index("player_id")
    own = TV.own_projection(proj, live.matches)
    short = PV.short_names(data)
    rng, opp = {}, {}
    if proj is not None and proj.source is not None and not proj.rows.empty:
        now = live.matches[["player_id", "fixture_id"]].astype("int64").drop_duplicates()
        rows = proj.rows.astype({"player_id": "int64", "fixture_id": "int64"}).merge(now, on=["player_id",
                                                                                              "fixture_id"])
        for pid, g in rows.groupby("player_id"):
            if len(g) == 1 and {"xpts_p10", "xpts_p90"} <= set(g.columns) and pd.notna(g["xpts_p10"].iloc[0]) \
                    and pd.notna(g["xpts_p90"].iloc[0]):
                rng[int(pid)] = (float(g["xpts_p10"].iloc[0]), float(g["xpts_p90"].iloc[0]))
            if {"opponent_team_id", "home"} <= set(g.columns):
                opp[int(pid)] = PV.fixtures_text(g, short)
    out = {}
    for pid in points.index:
        st = states.loc[pid] if pid in states.index else None
        tp = points.at[pid, "total_points"]
        out[int(pid)] = {"points": int(tp) if pd.notna(tp) else 0, "state": str(st["state"]) if st is not None else
                         L.NO_MATCH, "matches": int(st["matches"]) if st is not None else 0,
                         "expected": float(own[pid]) if pid in own.index else None,
                         "range": rng.get(int(pid)), "opponent": opp.get(int(pid), "")}
    return {"gameweek": live.gameweek, "players": out, "source": proj.source if proj is not None else None,
            "failed": bool(proj is not None and proj.failed)}


def result_view(plan: PL.Plan, data, res: dict | None, live: bool) -> dict:
    """The last gameweek (or this gameweek so far) for the 11 after this week's moves: the saved range, the dot
    (expected), the diamond (scored), the line between them; the bench's points; who beat the ceiling and who fell
    furthest short. During a live gameweek a line shows only for a player whose every match has finished."""
    if res is None:
        return {"gameweek": None, "rows": [], "loading": True}
    lu = plan.lineup
    gw = res["gameweek"]
    players = res["players"]
    rows = []
    for r in player_rows(plan, data, lu.starters):
        x = players.get(r["player_id"])
        if x is None or x["state"] == L.NO_MATCH:
            rows.append({**r, "second": f"{r['position']} · no match", "scored": 0, "expected": None, "low": None,
                         "high": None, "state": L.NO_MATCH, "done": True, "matches": 0})
            continue
        low, high = x["range"] if x["range"] else (None, None)
        where = x["opponent"] or plural(x["matches"], "match", "matches")
        state = x["state"]
        second = f"{r['position']} · {where}" + ("" if state == L.FINISHED else f" · {state}")
        rows.append({**r, "second": second, "scored": x["points"], "expected": x["expected"], "low": low,
                     "high": high, "state": state, "done": state == L.FINISHED, "matches": x["matches"]})
    bench = [{**r, "scored": (players.get(r["player_id"]) or {}).get("points", 0)}
             for r in player_rows(plan, data, lu.bench)]
    done = [r for r in rows if r["done"] and r["state"] != L.NO_MATCH]
    ranged = [r for r in done if r["low"] is not None]
    inside = sum(r["low"] <= r["scored"] <= r["high"] for r in ranged)
    lines = []
    if ranged:
        lines.append(f"Inside the range the model gave before the match: {inside} of {len(ranged)}.")
    above = sorted((r for r in ranged if r["scored"] > r["high"]), key=lambda r: r["high"] - r["scored"])
    if above:
        lines.append("Above the ceiling: " + ", ".join(f"{r['name']} ({r['scored']}, ceiling {pts(r['high'], 0)})"
                                                       for r in above) + ".")
    short = [r for r in done if r["expected"] is not None and r["scored"] < r["expected"]]
    if short:
        worst = min(short, key=lambda r: r["scored"] - r["expected"])
        lines.append(f"Furthest short: {worst['name']}, {worst['scored']} against {pts(worst['expected'])} "
                     "expected.")
    if bench:
        lines.append("Bench: " + ", ".join(f"{b['name']} {b['scored']}" for b in bench) + ". Bench points count only "
                     "through FPL's automatic substitutions.")
    if res["failed"]:
        lines.append("The saved projection did not load: points only.")
    elif res["source"] is None:
        lines.append(f"No projection was saved before the GW{gw} deadline: points only.")
    elif res["source"] == sources.REBUILT:
        lines.append("The projection is a rebuilt file (made again after the deadline by rule).")
    values = [v for r in rows for v in (r["scored"], r["expected"], r["high"])]
    return {"gameweek": gw, "rows": rows, "bench": bench, "lines": lines, "live": live, "loading": False,
            "top": scale_top(values, LINEUP_SCALE, PV.SCALE_STEP),
            "bottom": PV.scale_bottom([r["scored"] for r in rows], PV.SCALE_STEP)}


def season_label(so: dict, ids) -> str:
    """The back-test label (risk R4) for the counted gameweeks of these players: "Expected so far: the back-test
    (in-sample) for GW1–12 plus the forecasts saved for GW13."."""
    w = so["weeks"]
    w = w[w["player_id"].isin([int(i) for i in ids])]
    by = {k: sorted({int(g) for g in w.loc[w["source"] == k, "gameweek"]}) for k in (BACKTEST, SAVED, REBUILT)}
    parts = []
    if by[BACKTEST]:
        parts.append(f"the back-test (in-sample) for {PV.span(by[BACKTEST])}")
    if by[SAVED]:
        parts.append(f"the forecast{'s' if len(by[SAVED]) > 1 else ''} saved for {PV.span(by[SAVED])}")
    if by[REBUILT]:
        parts.append(f"the forecast{'s' if len(by[REBUILT]) > 1 else ''} made again after the deadline for "
                     f"{PV.span(by[REBUILT])}")
    text = ("Expected so far: " + " plus ".join(parts) + ".") if parts else "Expected so far: no counted gameweek."
    left = so["summary"]["left_out"].iloc[0] if len(so["summary"]) else []
    if left:
        left = [int(g) for g in left]
        text += f" {PV.span(left)} {'is' if len(left) == 1 else 'are'} not counted, on either side."
    return text


def season_view(plan: PL.Plan, data, so: dict | None) -> dict:
    """The season so far for the 11 (step 11a): scored and expected so far, vs model (lime +, magenta −), on one
    scale; the XI's totals, the bench's gaps, and the regular starters' average gap. None while 11a loads."""
    if so is None:
        return {"rows": [], "loading": True}
    lu = plan.lineup
    players = so["players"].set_index("player_id")

    def one(r: dict) -> dict:
        pid = r["player_id"]
        if pid not in players.index:
            return {**r, "scored": 0.0, "expected": 0.0, "gap": 0.0, "counted": False,
                    "second": f"{r['position']} · no counted gameweek"}
        p = players.loc[pid]
        s, e = float(p["scored"]), float(p["expected"])
        return {**r, "scored": s, "expected": e, "gap": s - e, "counted": True,
                "second": f"{pts(s, 0)} scored · {pts(e, 0)} expected"}

    rows = [one(r) for r in player_rows(plan, data, lu.starters)]
    bench = [one(r) for r in player_rows(plan, data, lu.bench)]
    s, e = sum(r["scored"] for r in rows), sum(r["expected"] for r in rows)
    lines = [f"This XI so far: {pts(s, 0)} scored, {pts(e, 0)} expected, {signed(s - e, 0)}."]
    if bench:
        lines.append("Bench: " + ", ".join(f"{b['name']} {signed(b['gap'], 0)}" for b in bench) + ".")
    gap = starters_gap(so)
    counted = [r for r in rows if r["counted"]]
    if gap is not None:
        text = f"Regular starters average {signed(gap, 0)} vs model, partly because the model allows for being dropped."
        if counted:
            lead = max(counted, key=lambda r: r["gap"])
            text += f" {lead['name']} leads this XI with {signed(lead['gap'], 0)}."
        lines.append(text)
    values = [v for r in rows for v in (r["scored"], r["expected"])]
    return {"rows": rows, "bench": bench, "lines": lines, "label": season_label(so, list(lu.starters) + list(lu.bench)),
            "loading": False, "top": scale_top(values, SEASON_SCALE, SEASON_STEP),
            "bottom": PV.scale_bottom(values, SEASON_STEP)}


VIEW_NAMES = {"forecast": "GW{next} forecast", "result": "GW{last} result", "live": "GW{last} so far",
              "season": "Season so far"}


def view_labels(next_gw: int | None, last_gw: int | None, live: bool) -> dict[str, str]:
    """The switch's three labels: "GW14 forecast · GW13 result · Season so far" (live: "GW14 so far")."""
    out = {"forecast": f"GW{next_gw} forecast" if next_gw else "Forecast"}
    if last_gw:
        out["result"] = f"GW{last_gw} so far" if live else f"GW{last_gw} result"
    else:
        out["result"] = "Last result"
    out["season"] = "Season so far"
    return out


# ---------- 6. after this week ----------

def after(plan: PL.Plan, data) -> dict | None:
    """The plan's later weeks as tiles (moves, free transfers, chip, hit), the whole plan's gain and runs, and step
    6b.1's chip lines. None: a plan of one week."""
    if len(plan.weeks) <= 1:
        return None
    tiles = [{"gameweek": w.gameweek, "moves": len(w.moves), "free": w.free, "hit": w.hit,
              "chip": AV.CV.tag(getattr(w, "chip", None))} for w in plan.weeks[1:6]]
    f = plan.followed
    whole = None
    if f is not None:
        n = f.better_in
        if f.gain == 0 and not any(f.weeks):
            words = "Whole plan: hold every week."
        else:
            words = f"Whole plan {signed(f.gain)} pts" + (f", ahead in {n} of 10 runs" if n is not None else "") + "."
        whole = {"words": words + " Only this week is fixed.", "runs": runs_view(f.runs, n, f.gain, "")}
    return {"tiles": tiles, "whole": whole, "lines": AV.chip_lines(plan, data), "span": horizon_span(plan)}


# ---------- 8. small print ----------

def small_print(data, plan: PL.Plan | None, seconds: float | None, live: bool) -> str:
    """"Projections made 21:16 UTC · 2,000 runs per decision · so-far numbers from the back-test and the saved files ·
    Call built in 7 s". The seconds are the advice's own (step 6b's settings line gives the same number): the part that
    can take long. None: no time (no advice was made)."""
    from . import times
    parts = []
    made = getattr(data, "made_at", None)
    if made is not None:
        parts.append(f"Projections made {times.clock(made)}")
    draws = (plan.settings or {}).get("draws") if plan is not None else None
    if draws:
        parts.append(f"{int(draws):,} runs per decision")
    parts.append("so-far numbers from the back-test (in-sample) and the saved files")
    if live:
        parts.append("this gameweek's points from FPL's live answers, provisional")
    if seconds is not None:
        parts.append(f"Call built in {seconds:.1f} s" if seconds < 10 else f"Call built in {seconds:.0f} s")
    return " · ".join(parts)


def counts(values) -> int:
    """How many numbers in a list are above 0 (for the tests: the lime runs)."""
    return int(np.sum(np.asarray(values, dtype=float) > 0))
