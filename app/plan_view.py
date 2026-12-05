"""Step 11f: the numbers and words of Plan. Plain inputs in, plain dicts and words out (no Streamlit, no HTML here).

The design is docs/design.md, "Screen: Plan", items 0 to 3, with the visual grammar and decisions 1, 2 and 10. The step
file is docs/steps/step-11f-plan.md. One shape for both squads (`Squad`), so both draw the same way:
- your team: step 6b's plan for your squad (src.fpl.optimizer.plan, with step 6b.1's chips), made by Week's advice;
- the model team: its newest saved file (src/fpl/optimizer/team.py). Files of step 6a.1 (one move, no plan), 6b (a plan,
  no runs) and 11a (a plan with runs) all read.
In this order:
0. The switch: Your team · Model team (decision 1). With no team ID the page opens on Model team.
1. Summary: the whole plan's gain against holding every week, "ahead in N of 10 runs" (decision 10: N is the margin's
   own count), the 10 runs as bars; a file without runs shows the count only, as ten tiles. "Only GWnn is fixed."
2. Squad lanes: one row per squad place (today's player), grouped GK, DEF, MID, FWD. Columns: the last played
   gameweek (that player's points, outlined), then this gameweek (fixed) and the next 5 (can change). A cell holds a
   three-letter code for the player who holds the place that week: an arrival (lime), a player who stays after
   arriving (Lime dim), today's player (plain).
3. Rows under the lanes: Captain, Moves, Free, Hit (only with a hit), Chip (only with a chip); the sentence from the
   data and the key.
Rules of the lanes:
- A move (out, in) puts the in player in the place the out player holds. Moves are like for like (FPL keeps 2 GK, 5 DEF,
  5 MID and 3 FWD; step 6a's moves and step 6b.1's squad changes are paired by position).
- A Free Hit this week: its squad holds the places this week only; the next week starts from the squad before it (the
  squad returns), and the plan's later moves are made from that squad (chips.apply). A Free Hit planned for a later
  week changes no lane: the plan holds no squad for it, so only the Chip row shows it.
- A Wildcard: its squad changes stay.
Every sentence states numbers. FPL's numbers team is not here: it has no plan of its own (one gameweek).
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field

import pandas as pd

from src.fpl import live as L
from src.fpl.optimizer import chips as C
from src.fpl.optimizer import plan as PL
from src.fpl.optimizer import team as T

from . import advice_view as AV
from . import chips_view as CV
from . import week_view as WV
from .selectable import HIDDEN_STATUS

MINE, MODEL = "mine", "model"
SWITCH = {MINE: "Your team", MODEL: "Model team"}  # the switch's labels (decision 1)
WEEKS = 6  # forecast columns: this gameweek (fixed) and the next 5 (can change)
POSITIONS = ("GK", "DEF", "MID", "FWD")
STAY, ARRIVE, AFTER = "stay", "arrive", "after"  # today's player · an arrival this week · stays after arriving
HAUL = 6  # the played column's lime edge: 6 points or more (the visual grammar)
KEY = "Read across a row to follow one squad place, from what it scored last week to who holds it next."
KEY_NO_PLAYED = "Read across a row to follow one squad place, week by week."
FIXED_MINE = "The rest is redrawn after every update."
FIXED_MODEL = "The rest is redrawn at the model team's next save."


# ---------- one shape for both squads ----------

@dataclass(frozen=True)
class Week:
    """One gameweek of the plan that is followed."""
    gameweek: int
    moves: tuple  # ((out, in), ...)
    free: int | None  # free transfers at this deadline (None: a first squad)
    hit: int  # points
    captain: int | None
    chip: str | None  # FPL's chip name (wildcard, freehit, bboost, 3xc), or None
    fixed: bool


@dataclass
class Squad:
    """One squad's plan: today's 15 (the lanes' labels, in order), the plan's weeks and its numbers."""
    team: str  # MINE or MODEL
    places: list  # dicts: player_id, name, position. Today's players: before this week's moves
    weeks: list  # Week, this week first
    names: dict  # player_id -> FPL's short name (every player in the plan)
    hidden: set = field(default_factory=set)  # players FPL hides (status u): greyed
    free_hit_now: bool = False  # this week plays a Free Hit: the squad returns the week after
    horizon: int = 0  # the gameweeks the gain is over
    gain: float | None = None  # the whole plan's gain against holding every week, after hits (decision 10)
    better_in: int | None = None  # "ahead in N of 10 runs": the margin's own count, rounded down
    runs: tuple | None = None  # the 10 runs (step 11a); None: a file saved before step 11a, or no draws
    hits: int = 0  # hit points over the plan
    status: str = ""  # step 6b's plan status: move, save, hold, no move, no lineup
    problem: str = ""
    settings: dict = field(default_factory=dict)  # the margins (min_share, min_gain, hit_min_share, hit_min_gain)
    first_squad: bool = False  # the model team's first squad: picked fresh at this deadline
    note: str = ""  # a file of step 6a.1: it holds this week only


def _pos(position) -> str:
    return str(position) if isinstance(position, str) and position in POSITIONS else ""


def from_plan(plan: PL.Plan, team, data) -> Squad:
    """Your team: step 6b's plan for the squad at your last deadline (step 1.8). The places are FPL's slots (the 11,
    then the bench), so each position lists its starters first."""
    info = data.players.dropna(subset=["player_id"]).drop_duplicates("player_id", keep="last")
    position = {int(p): q for p, q in zip(info["player_id"], info["position"])} if "position" in info else {}
    names = AV.names(data)
    squad = team.squad.sort_values("slot") if "slot" in team.squad else team.squad
    places = [{"player_id": int(p), "name": names.get(int(p), f"Player {int(p)}"), "position": _pos(position.get(int(p)))}
              for p in squad["player_id"]]
    weeks = [Week(int(w.gameweek), tuple((int(o), int(i)) for o, i in w.moves), w.free, int(w.hit or 0),
                  w.lineup.captain if w.lineup is not None else None, getattr(w, "chip", None), bool(w.fixed))
             for w in plan.weeks]
    hidden = {int(p) for p, s in zip(info["player_id"], info["status"]) if s == HIDDEN_STATUS} \
        if "status" in info else set()
    f = plan.followed
    return Squad(MINE, places, weeks, names, hidden, AV.squad_chip(plan) == C.FREE_HIT, len(plan.weeks),
                 f.gain if f is not None else None, f.better_in if f is not None else None,
                 f.runs if f is not None else None, f.hits if f is not None else 0, plan.status, plan.problem,
                 dict(plan.settings or {}))


def from_file(d: dict) -> Squad:
    """The model team: its saved file. The file's squad is after this week's moves (a Free Hit: the Free Hit squad), so
    today's players come back from this week's transfers (in -> out, the same position). The places follow the file's
    11, then its bench, so each position lists its starters first."""
    rows = {int(p["player_id"]): p for p in d.get("squad") or []}
    names = {pid: str(p.get("name") or f"Player {pid}") for pid, p in rows.items()}
    made = T.transfers_of(d)
    back = {int(m["in"]): m for m in made}
    for m in made:
        names.setdefault(int(m["out"]), str(m.get("out_name") or f"Player {m['out']}"))
        names.setdefault(int(m["in"]), str(m.get("in_name") or f"Player {m['in']}"))
    order = [int(p) for p in list(d.get("starters") or []) + list(d.get("bench") or [])]
    order += [p for p in rows if p not in order]
    places = []
    for pid in order:
        pos = _pos((rows.get(pid) or {}).get("position"))
        if pid in back:
            out = int(back[pid]["out"])
            places.append({"player_id": out, "name": names[out], "position": pos})
        else:
            places.append({"player_id": pid, "name": names.get(pid, f"Player {pid}"), "position": pos})
    plan = d.get("plan") or {}
    weeks = []
    for k, w in enumerate(plan.get("weeks") or []):
        for m in w.get("moves") or []:
            names.setdefault(int(m["out"]), str(m.get("out_name") or f"Player {m['out']}"))
            names.setdefault(int(m["in"]), str(m.get("in_name") or f"Player {m['in']}"))
        cap = d.get("captain") if k == 0 else w.get("captain")  # this week: the file's own captain
        if k and w.get("captain") is not None and w.get("captain_name"):
            names.setdefault(int(w["captain"]), str(w["captain_name"]))
        weeks.append(Week(int(w["gameweek"]), tuple((int(m["out"]), int(m["in"])) for m in w.get("moves") or []),
                          w.get("free_transfers"), int(w.get("hit") or 0), None if cap is None else int(cap),
                          w.get("chip"), bool(w.get("fixed", k == 0))))
    note = ""
    if not weeks:  # step 6a.1's file: this week only
        weeks = [Week(int(d["gameweek"]), tuple((int(m["out"]), int(m["in"])) for m in made), d.get("free_transfers"),
                      int(d.get("hit") or 0), None if d.get("captain") is None else int(d["captain"]), d.get("chip"),
                      True)]
        note = "This file was saved before step 6b: it holds this week's move only, no plan for the later weeks."
    f = plan.get("followed") if plan else d.get("move")  # step 6a.1: the one move's numbers (None: it held)
    hidden = {pid for pid, p in rows.items() if p.get("status") == HIDDEN_STATUS}
    settings = d.get("settings") or {}
    return Squad(MODEL, places, weeks, names, hidden, d.get("chip") == C.FREE_HIT,
                 len(d.get("horizon") or []) or len(weeks), None if f is None else float(f["gain"]),
                 None if f is None else f.get("better_in"), None if f is None or not f.get("runs") else
                 tuple(float(x) for x in f["runs"]), int((f or {}).get("hits") or 0), str(plan.get("status") or ""),
                 str(d.get("problem") or ""), dict(settings), d.get("status") == T.FIRST_SQUAD, note)


# ---------- the lanes ----------

def holders(places: list[int], weeks: list[Week], free_hit_now: bool = False):
    """Per week, the player who holds each place, the places that changed that week, and the moves that found no
    place. A move puts the in player in the out player's place. A Free Hit this week: the squad returns next week."""
    now = list(places)
    held, arrived, lost = [], [], []
    for k, w in enumerate(weeks):
        before = list(now)
        changed = set()
        for o, i in w.moves:
            if o in now:
                at = now.index(o)
                now[at] = i
                changed.add(at)
            else:  # cannot happen with the plan's own moves; the page says so rather than guess
                lost.append((w.gameweek, o, i))
        held.append(list(now))
        arrived.append(changed)
        if k == 0 and free_hit_now:
            now = before
    return held, arrived, lost


LATIN = str.maketrans({"Ø": "O", "ø": "o", "Ł": "L", "ł": "l", "Æ": "AE", "æ": "ae", "Œ": "OE", "œ": "oe",
                       "ß": "ss", "Đ": "D", "đ": "d", "Þ": "TH", "þ": "th", "ð": "d", "ı": "i"})  # NFKD keeps these


def _plain(text: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFKD", text.translate(LATIN)) if ch.isascii() and ch.isalnum())


def letters(name: str) -> str:
    """The letters (and digits) of a name after its initial, in capitals, accents dropped: "B.Fernandes" ->
    "FERNANDES", "O'Nien" -> "ONIEN", "Ødegaard" -> "ODEGAARD", "Gyökeres" -> "GYOKERES"."""
    part = name.rsplit(".", 1)[-1] if "." in name else name
    return (_plain(part) or _plain(name) or "X").upper()


def codes(order: list[int], names: dict) -> dict[int, str]:
    """A three-letter code per player, unique on one screen: the first three letters; when that is taken, the first,
    second and last letters, then the first and the last two, then two letters and a digit, then the first letter and
    two digits. First come, first served, in the order given (today's players first, then the arrivals week by week).
    """
    used, out = set(), {}
    for pid in order:
        if pid in out:
            continue
        s = letters(names.get(pid, f"Player {pid}"))
        tries = [s[:3]]
        if len(s) > 3:
            tries += [s[0] + s[1] + s[-1], s[0] + s[-2:]]
        tries += [f"{s[:2]}{k}" for k in range(2, 10)] + [f"{s[0]}{k:02d}" for k in range(100)]
        code = next(t for t in tries if t not in used)  # 15 places and 30 arrivals at most: always one free
        used.add(code)
        out[pid] = code
    return out


def results(live: L.Live, proj=None) -> dict[int, dict]:
    """One gameweek's points and match state per player, from a saved results file or a live read (step 4.5's form).
    Step 11.1g: with proj (sources.LiveProjection, main's file saved before that deadline) also "expected", his own
    projection for the matches FPL lists for him (step 4.5.1's rule, team_view.own_projection); None without a row."""
    from . import team_view as TV
    states = L.player_states(live).set_index("player_id")["state"] if not live.matches.empty else pd.Series(dtype=str)
    own = TV.own_projection(proj, live.matches) if proj is not None else pd.Series(dtype="float64")
    out = {}
    for pid, tp in zip(live.players["player_id"], live.players["total_points"]):
        if pd.isna(pid):
            continue
        pid = int(pid)
        out[pid] = {"points": int(tp) if pd.notna(tp) else 0, "state": str(states.get(pid, L.NO_MATCH)),
                    "expected": float(own[pid]) if pid in own.index else None}
    return out


def played(gameweek: int, players: dict, counted, live: bool, source: str | None = None, failed: bool = False) -> dict:
    """The played column: one gameweek's points per player (players: results() or Week's result inputs), the players
    who counted for the team that gameweek (its 11; with Bench Boost all 15), and whether it is still being played.
    Step 11.1g: source and failed say where the projection under each place comes from (sources.SAVED, REBUILT, None:
    no file; failed: the file did not load)."""
    return {"gameweek": int(gameweek), "players": players, "counted": {int(p) for p in counted}, "live": bool(live),
            "source": source, "failed": bool(failed)}


def counted_of(s: L.TeamSoFar) -> set[int]:
    """The players who counted (step 4.5's multiplier above 0): the 11, or all 15 with Bench Boost."""
    return {int(p) for p in s.rows.loc[s.rows["counts"], "player_id"]}


def played_cell(p: dict | None, pid: int) -> dict | None:
    """One place's played cell: his points (None: no match, or his match has not started), lime edge at 6+, dashed
    when he was not in the 11 (the bench, or outside a Free Hit squad; with Bench Boost all 15 count). FPL's own
    points for him: no automatic substitutions (step 4.5's rule), so a bench player FPL brought on is still dashed."""
    if p is None:
        return None
    r = p["players"].get(int(pid))
    pts = None
    if r is not None and r["state"] not in (L.NO_MATCH, L.NOT_STARTED):
        pts = int(r["points"])
    return {"points": pts, "haul": pts is not None and pts >= HAUL, "bench": int(pid) not in p["counted"]}


def lanes(sq: Squad, p: dict | None = None, weeks: int = WEEKS) -> dict:
    """The lanes: groups (GK, DEF, MID, FWD) of rows, one per place; each row today's player, his played cell and one
    cell per week; the columns; the rows under the lanes; the sentence and the key."""
    shown = list(sq.weeks[:weeks])
    ids = [int(x["player_id"]) for x in sq.places]
    held, arrived, lost = holders(ids, shown, sq.free_hit_now)
    code = codes(ids + [h for week in held for h in week], sq.names)
    rows = []
    for idx, place in enumerate(sq.places):
        pid = ids[idx]
        cells = []
        for k, w in enumerate(shown):
            h = held[k][idx]
            kind = ARRIVE if idx in arrived[k] else STAY if h == pid else AFTER
            cells.append({"player_id": h, "code": code[h], "name": sq.names.get(h, f"Player {h}"), "kind": kind,
                          "hidden": h in sq.hidden})
        rows.append({**place, "code": code[pid], "hidden": pid in sq.hidden, "played": played_cell(p, pid),
                     "cells": cells, "index": idx})
    rank = {q: n for n, q in enumerate(POSITIONS)}
    rows.sort(key=lambda r: (rank.get(r["position"], len(POSITIONS)), r["index"]))
    groups = []
    for q in list(POSITIONS) + [""]:
        g = [r for r in rows if r["position"] == q]
        if g:
            groups.append({"position": q or "Other", "rows": g})
    columns = [{"gameweek": w.gameweek, "fixed": w.fixed} for w in shown]
    return {"groups": groups, "columns": columns, "played": None if p is None else
            {"gameweek": p["gameweek"], "live": p["live"]}, "under": under(shown, code, sq.names),
            "sentence": sentence(shown), "key": KEY if p is not None else KEY_NO_PLAYED,
            "lost": [f"GW{g}: {sq.names.get(o, o)} → {sq.names.get(i, i)}" for g, o, i in lost],
            "cut": max(0, len(sq.weeks) - len(shown)), "last": sq.weeks[-1].gameweek if sq.weeks else None}


def under(shown: list[Week], code: dict, names: dict) -> list[dict]:
    """The rows under the lanes, from the plan's own weeks: Captain (codes), Moves (number), Free (free transfers),
    Hit (only when the plan takes one) and Chip (only when a chip is in the plan)."""
    out = [{"label": "Captain", "kind": "captain",
            "values": [code.get(w.captain, "–") if w.captain is not None else "–" for w in shown],
            "words": [names.get(w.captain, "–") if w.captain is not None else "–" for w in shown]},
           {"label": "Moves", "kind": "moves", "values": [len(w.moves) for w in shown]},
           {"label": "Free", "kind": "free", "values": [w.free for w in shown]}]
    if any(w.hit for w in shown):
        out.append({"label": "Hit", "kind": "hit", "values": [int(w.hit or 0) for w in shown]})
    if any(w.chip for w in shown):
        out.append({"label": "Chip", "kind": "chip", "values": [CV.tag(w.chip) for w in shown],
                    "words": [C.name(w.chip) if w.chip else "" for w in shown]})
    return out


def sentence(shown: list[Week]) -> str:
    """The sentence under the lanes, from the data: the hits, or "No hits: …" only when no week has a hit."""
    hits = [w for w in shown if w.hit]
    if hits:
        parts = ", ".join(f"−{w.hit} in GW{w.gameweek}" for w in hits)
        return f"Hits: {parts}. Each move beyond the free transfers costs 4 points."
    chip = [w for w in shown if w.chip in C.SQUAD_CHIPS and w.moves]
    other = sum(len(w.moves) for w in shown if w not in chip)
    if chip:
        names = " and ".join(sorted({C.name(w.chip) for w in chip}))
        if other:
            return f"No hits: the {names}'s moves are free, and every other move fits inside the free transfers."
        return f"No hits: the {names}'s moves are free."
    if other:
        return "No hits: every move fits inside the free transfers."
    return "No moves: the plan holds every week."


def moves_lines(sq: Squad, weeks: int = WEEKS) -> list[str]:
    """The moves in full names, week by week ("GW16: Palmer → Saka, Ahoka → Hughes."): the lanes show codes only. A
    Wildcard or Free Hit week: its count (step 6b.1's chip line names its moves)."""
    out = []
    for w in sq.weeks[:weeks]:
        if not w.moves:
            continue
        if w.chip in C.SQUAD_CHIPS:
            n = len(w.moves)
            out.append(f"GW{w.gameweek}: {C.name(w.chip)}, {n} move{'' if n == 1 else 's'}, no hit.")
        else:
            pairs = ", ".join(f"{sq.names.get(o, f'Player {o}')} → {sq.names.get(i, f'Player {i}')}" for o, i in w.moves)
            out.append(f"GW{w.gameweek}: {pairs}.")
    return out


# ---------- the summary ----------

def margin_words(s: dict) -> str:
    """"better in 7 of 10 and 1.0 point or more; with a hit 8 of 10 and 2.0 points" (the settings the plan used)."""
    if not s or "min_share" not in s:
        return ""
    text = f"better in {s['min_share'] * 10:g} of 10 and {s['min_gain']:.1f} points or more"
    if "hit_min_share" in s and "hit_min_gain" in s:
        text += f"; with a hit {s['hit_min_share'] * 10:g} of 10 and {s['hit_min_gain']:.1f} points"
    return text


def summary(sq: Squad) -> dict:
    """"The next 6 gameweeks": the whole plan's gain against holding every week (after hits), "ahead in N of 10 runs",
    the 10 runs (decision 10: the whole plan's), or the count only (a file saved before step 11a), and the status line.
    """
    n = sq.horizon or len(sq.weeks)
    title = f"The next {n} gameweeks" if n > 1 else "This gameweek"
    runs = None
    if sq.runs is not None and sq.better_in is not None and sq.gain is not None:
        runs = WV.runs_view(sq.runs, sq.better_in, sq.gain, "")
    later = sum(len(w.moves) for w in sq.weeks[1:])
    lines = []
    if sq.first_squad:
        lines.append("First squad: picked fresh for £100m at this deadline, so no move this week.")
    if sq.status == PL.HOLD:
        m = margin_words(sq.settings)
        text = f"No plan passes the margin ({m})" if m else "No plan passes the margin"
        if sq.first_squad:
            text += "."
        else:
            text += ", so this week holds."
        if later:
            text += " The later moves are the best plan so far, below the margin: they can change."
        lines.append(text)
    elif sq.status == PL.NO_MOVE and sq.problem:
        lines.append(f"This week holds: {sq.problem[0].lower()}{sq.problem[1:]}")
    if sq.gain is not None and abs(sq.gain) < 1e-9 and not later and not any(w.moves for w in sq.weeks):
        lines.append("The plan holds every week.")
    chip = sq.weeks[0].chip if sq.weeks else None
    if chip in C.SQUAD_CHIPS:  # step 6b.1: the plan's numbers are the later weeks' (chips.apply)
        after = "that returns" if chip == C.FREE_HIT else "it builds"
        lines.append(f"GW{sq.weeks[0].gameweek} plays the {C.name(chip)}: the chip line under the lanes gives its own "
                     f"gain. The number above is the rest of the plan, from the squad {after}.")
    if sq.note:
        lines.append(sq.note)
    first = sq.weeks[0].gameweek if sq.weeks else None
    rest = FIXED_MINE if sq.team == MINE else FIXED_MODEL
    return {"title": title, "gain": sq.gain, "better_in": sq.better_in, "runs": runs,
            "count_only": runs is None and sq.better_in is not None, "hits": sq.hits,
            "fixed": f"Only GW{first} is fixed. {rest}" if first is not None else "", "lines": lines}


def gain_words(s: dict) -> str:
    """"points over holding" (with a hit: "after hits"); the line under the big number."""
    return "points over holding every week" + (", after hits" if s["hits"] else "")


def ahead_words(s: dict) -> str:
    n = s["better_in"]
    return "" if n is None else f"ahead in {n} of 10 runs"


# ---------- the model team: what it played, and the deadlines it missed ----------

def model_played(files: dict, gameweek: int, results_of, live: bool = False, proj=None) -> dict | None:
    """The played column of the model team: the gameweek before its newest file. results_of: that gameweek's results
    (a saved file, or FPL's live answer when it is being played; step 4.5's form; None: none). live: it is still being
    played ("so far"). None: no results, or the team had no squad then (its first file). The decision that played it
    is step 6a.1's rule (a missed deadline plays the newest earlier file; after a Free Hit, the squad that returns).
    Step 11.1g: proj, main's projection saved before that deadline (step 4.5.1's file), gives each place's "expected"."""
    from src.fpl.record import model_team as RM
    if results_of is None:
        return None
    decision, source = RM.decision_for(files, gameweek - 1)
    if decision is None:
        return None
    s = L.team_so_far(RM.picks(decision), RM.chip_of(decision, source), results_of)
    return played(gameweek - 1, results(results_of, proj), counted_of(s), live,
                  proj.source if proj is not None else None, bool(proj is not None and proj.failed))


def no_played_line(sq: Squad, gameweek: int | None) -> str:
    """Why the played column is missing (the first squad, or no results yet)."""
    if gameweek is None:
        return ""
    if sq.first_squad:
        return f"No GW{gameweek - 1} column: the model team's first squad is for GW{gameweek}."
    return f"No GW{gameweek - 1} column: its results are not saved yet."


def missed_line(newest: int, deadlines: dict | None, now) -> str:
    """A deadline after the newest file that has passed with no file (F37, E29): the team kept its squad."""
    if not deadlines or now is None:
        return ""
    now = pd.Timestamp(now)
    gone = []
    for g, t in sorted(deadlines.items()):
        if int(g) <= newest or t is None or (not isinstance(t, str) and pd.isna(t)):
            continue
        t = pd.Timestamp(t)
        t = t.tz_localize("UTC") if t.tzinfo is None else t
        if t <= now:
            gone.append(int(g))
    if not gone:
        return ""
    which = ", ".join(f"GW{g}" for g in gone)
    return (f"No decision was saved for {which}: the team kept its squad, 11 and captain there, and gains a free "
            f"transfer for each (a missed deadline). The lanes are the GW{newest} plan.")
