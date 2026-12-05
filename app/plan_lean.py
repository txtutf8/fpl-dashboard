"""Step 11.1g: the numbers and words of Plan (lean) and of the Advanced screen "Squad lanes". Plain inputs in, plain
dicts and words out (no Streamlit, no HTML here; plan_lean_render.py draws them).

The design: docs/design.md, "Screen: Plan (lean)" and "Advanced: Squad lanes", lean decision 10, Forecast decisions 1
(the switch), 2 (no pitch) and 10 (the runs). The step file: docs/steps/step-11.1g-plan-lean.md. Pictures 06, 21 and
22 in docs/design/lean-electric/.
Every number comes from step 11f's code (plan_view.py) on step 6b and 6b.1's plan, so Plan lean shows the same numbers
as step 11f for the same plans (tests/app/test_app_plan_lean.py checks it):
- the ring: the whole plan's gain against holding every week, after hits, and N of 10 (Forecast decision 10: the
  margin's own count), as step 11f's summary (plan_view.summary);
- one row per gameweek: the plan's own moves, free transfers, hit, captain and chip (step 11f's rows under the lanes);
- the bars: step 11f's holders (plan_view.holders): a move fills the place of the player who leaves; a Free Hit squad
  holds its places for its week only (E47); a Wildcard's arrivals stay. One bar per player per stay;
- the left column: step 11f's played column (his points, a good edge at 6+, dashed on the bench) and his projection
  saved before that deadline (step 4.5.1's file and rule);
- the free moves: one dot per free transfer each week (the plan's own numbers), filled when a move uses it.
Codes stay unique on one screen (E48): one code map for the rows and the lanes (plan_view.codes).
"""

from __future__ import annotations

from src.fpl import live as L
from src.fpl.optimizer import chips as C
from src.fpl.optimizer import plan as PL

from . import chips_view as CV
from . import plan_view as V
from . import sources
from . import week_view as W

NOW, PLANNED, TODAY = "now", "planned", "today"  # a bar: comes in this week (fixed) · a planned move · in the squad now
UP, DOWN = "up", "down"  # the left column's arrow: beat the projection · fell short
COLUMN = 86  # px: one week's column in Squad lanes (picture 21); the step file asks for 64 px or more
LEFT = 66  # px: the left column ("GW13 proj · pts") beside the weeks
SHOWN_AT_390 = 3  # whole week columns in view at 390 px before a swipe (the rest: "Swipe for GW17–19")
LEAD = {V.MINE: "Each bar is one player's time in your squad. A break in a lane is a transfer. Bright green is this "
                "week's move; the rest is the plan. Swipe the weeks sideways.",
        V.MODEL: "Each bar is one player's time in the model team's squad. A break in a lane is a transfer. Bright "
                 "green is this week's move; the rest is the plan. Swipe the weeks sideways."}
SUB = "pts vs holding"  # the line under the ring's number (picture 06)
NOW_SQUAD = {V.MINE: "in your squad now", V.MODEL: "in the squad now"}
UNDER_LANES, BELOW = "the chip line under the lanes gives", "the chip line below gives"  # Plan has no lanes now


def _name(sq: V.Squad, pid: int) -> str:
    return sq.names.get(int(pid), f"Player {int(pid)}")


def total_moves(sq: V.Squad) -> int:
    """The plan's moves over its weeks (the sum of step 11f's Moves row)."""
    return sum(len(w.moves) for w in sq.weeks)


def hit_points(sq: V.Squad) -> int:
    """The plan's hit points over its weeks (the sum of step 11f's Hit row): 4 for each move beyond the free ones."""
    return sum(int(w.hit or 0) for w in sq.weeks)


def passes(sq: V.Squad) -> bool:
    """The plan passed the margin (Week's rule, week_lean.passes): a move or a saved transfer. A file of step 6a.1 has
    no plan status: its one move is there only when it passed."""
    return sq.status in (PL.MOVE, PL.SAVE) or (not sq.status and sq.gain is not None)


def headline(moves: int, hits: int) -> list[str]:
    """"10 moves." and "No hits." (or "1 hit, −4."): two sentences, one per line (picture 06)."""
    first = "No moves." if moves == 0 else W.plural(moves, "move") + "."
    n = hits // 4
    second = "No hits." if hits == 0 else f"{W.plural(n, 'hit')}, −{hits}."
    return [first, second]


# ---------- Plan: 1. the ring ----------

def hero(sq: V.Squad) -> dict:
    """THE NEXT 6 WEEKS (SURFACE_HERO): the ring fills to N of 10 (the whole plan's runs ahead, Forecast decision 10),
    the gain in its centre ("+32.9", "pts vs holding"); "10 moves. No hits."; "8 of 10 runs come out ahead" (the count
    in good when the plan passes the margin). The status lines are step 11f's (plan_view.summary): a first squad, a
    hold with its margin, a Free Hit or Wildcard this week, a file of step 6a.1."""
    s = V.summary(sq)
    n = sq.horizon or len(sq.weeks)
    title = f"THE NEXT {n} WEEKS" if n > 1 else "THIS GAMEWEEK"
    moves, hits = total_moves(sq), hit_points(sq)
    ok = passes(sq)
    gain = sq.gain
    centre = "–" if gain is None else W.signed(gain)
    ahead = "" if sq.better_in is None else f"{sq.better_in} of 10"
    words = headline(moves, hits)
    if gain is None:
        alt = "No plan gain in this file."
    else:
        alt = f"{centre} points against holding every week" + (", after hits" if hits else "")
        if sq.better_in is not None:
            alt += f"; the ring is {sq.better_in} of 10 full: {sq.better_in} of 10 runs come out ahead"
        alt += "."
    return {"title": title, "gain": gain, "centre": centre, "sub": SUB, "n": sq.better_in, "ahead": ahead,
            "passes": ok, "good": ok and gain is not None and gain > 0, "headline": words, "alt": alt,
            "moves": moves, "hits": hits, "lines": [x.replace(UNDER_LANES, BELOW) for x in s["lines"]],
            "fixed": s["fixed"], "runs": s["runs"], "count_only": s["count_only"]}


# ---------- one code map for the screen (E48) ----------

def _shown(sq: V.Squad, weeks: int):
    shown = list(sq.weeks[:weeks])
    ids = [int(x["player_id"]) for x in sq.places]
    held, arrived, lost = V.holders(ids, shown, sq.free_hit_now)
    return shown, ids, held, arrived, lost


def screen_codes(sq: V.Squad, shown, ids, held) -> dict[int, str]:
    """Step 11f's codes, in its order (today's players, then the holders week by week); then any other player the
    rows name (a move that finds no place, a captain), so every code on the screen is unique."""
    extra = [p for w in shown for m in w.moves for p in m] + [w.captain for w in shown if w.captain is not None]
    return V.codes(ids + [h for week in held for h in week] + extra, sq.names)


# ---------- Plan: 2. one row per gameweek ----------

def free_text(free) -> str:
    return "first squad" if free is None else f"{free} free"


def rows(sq: V.Squad, weeks: int = V.WEEKS) -> dict:
    """GW14 to GW19: the gameweek, "5 free" (the free transfers at that deadline; a first squad has none), the moves
    as codes ("EVA → HAA"; the fixed week's arrival in VIOLET), the captain's code, the chip (6b.1) and the hit. Every
    number is the plan's own (step 11f's rows under the lanes)."""
    shown, ids, held, _, lost = _shown(sq, weeks)
    code = screen_codes(sq, shown, ids, held)
    out = []
    for w in shown:
        moves = [{"out": code[o], "in": code[i], "out_name": _name(sq, o), "in_name": _name(sq, i)} for o, i in w.moves]
        cap = w.captain
        out.append({"gameweek": w.gameweek, "fixed": bool(w.fixed), "free": w.free, "free_text": free_text(w.free),
                    "moves": moves, "captain": code.get(cap, "–") if cap is not None else "–",
                    "captain_name": _name(sq, cap) if cap is not None else "", "chip": CV.tag(w.chip),
                    "chip_name": C.name(w.chip) if w.chip else "", "hit": int(w.hit or 0)})
    return {"rows": out, "cut": max(0, len(sq.weeks) - len(shown)), "last": sq.weeks[-1].gameweek if sq.weeks else None,
            "lost": [f"GW{g}: {_name(sq, o)} → {_name(sq, i)}" for g, o, i in lost]}


def row_words(r: dict) -> str:
    """A row's words for a screen reader: "GW14, fixed, 5 free transfers: Evanilson to Haaland, Ajer to Gabriel.
    Captain Haaland. Free Hit. Hit −4." """
    head = f"GW{r['gameweek']}" + (", fixed" if r["fixed"] else ", planned, can change")
    free = "first squad" if r["free"] is None else W.plural(r["free"], "free transfer")
    moves = ", ".join(f"{m['out_name']} to {m['in_name']}" for m in r["moves"]) or "no moves"
    text = f"{head}, {free}: {moves}."
    if r["captain_name"]:
        text += f" Captain {r['captain_name']}."
    if r["chip_name"]:
        text += f" {r['chip_name']}."
    if r["hit"]:
        text += f" Hit −{r['hit']}."
    return text


# ---------- Squad lanes: the tiles ----------

def tiles(sq: V.Squad) -> list[dict]:
    """Four tiles (picture 21): "+32.9" vs holding (good above 0), the moves, the hits, "8/10" runs ahead. The same
    numbers as the ring on Plan."""
    h = hero(sq)
    n = h["hits"] // 4
    return [{"value": h["centre"], "label": "vs holding", "tone": "good" if h["gain"] is not None and h["gain"] > 0
             else ""},
            {"value": str(h["moves"]), "label": "move" if h["moves"] == 1 else "moves", "tone": ""},
            {"value": str(n), "label": ("hit" if n == 1 else "hits") + (f", −{h['hits']}" if h["hits"] else ""),
             "tone": ""},
            {"value": "–" if sq.better_in is None else f"{sq.better_in}/10", "label": "runs ahead", "tone": ""}]


# ---------- Squad lanes: the left column ----------

def left_cell(p: dict | None, pid: int) -> dict | None:
    """One place's left cell: his projection saved before the played gameweek's deadline, ▲ or ▼, and his points in a
    box (step 11f's played cell: a good edge at 6+, dashed when he was not in the 11). The arrow only once every
    match of his has finished (step 4.5.1's rule); "–" for a missing projection or no points yet."""
    c = V.played_cell(p, pid)
    if c is None:
        return None
    r = p["players"].get(int(pid)) or {}
    proj = r.get("expected")
    proj = None if proj is None else float(proj)
    done = r.get("state") == L.FINISHED
    arrow = ""
    if done and proj is not None and c["points"] is not None:
        arrow = UP if c["points"] > proj else DOWN if c["points"] < proj else ""
    gw = p["gameweek"]
    words = f"GW{gw}: projected {W.pts(proj)}" if proj is not None else f"GW{gw}: no projection"
    words += ", no points yet" if c["points"] is None else f", scored {c['points']}"
    words += {UP: ", beat it", DOWN: ", fell short", "": ""}[arrow]
    words += ", on the bench" if c["bench"] else ""
    return {**c, "proj": proj, "proj_text": "–" if proj is None else W.pts(proj), "arrow": arrow, "words": words}


# ---------- Squad lanes: the bars ----------

def bars(sq: V.Squad, idx: int, place_id: int, shown, held, arrived) -> list[dict]:
    """One lane's bars: one per player per stay (a run of weeks in which he holds the place). A stay starts with an
    arrival (a move puts him in), or with today's player. A player who leaves and comes back (a Free Hit squad that
    returns, or a player bought back) gets a bar for each stay; his name is written once per bar."""
    n = len(shown)
    out = []
    k = 0
    while k < n:
        h = held[k][idx]
        start, arrival = k, idx in arrived[k]
        k += 1
        while k < n and held[k][idx] == h and idx not in arrived[k]:
            k += 1
        end = k - 1
        before = held[start - 1][idx] if start else place_id
        if arrival:
            kind = NOW if shown[start].fixed else PLANNED
        else:
            kind = TODAY if h == place_id else PLANNED
        caps = [shown[j].gameweek for j in range(start, end + 1) if shown[j].captain == h]
        ends = end < n - 1
        name = _name(sq, h)
        span = W.span(shown[start].gameweek, shown[end].gameweek)
        what = {NOW: f"comes in this week for {_name(sq, before)}",
                PLANNED: f"planned to come in for {_name(sq, before)}" if arrival else "planned move",
                TODAY: NOW_SQUAD[sq.team]}[kind]
        words = f"{name}, {what}, {span}"
        if ends:
            words += f", goes out after GW{shown[end].gameweek}"
        if caps:
            words += ", captain in " + ", ".join(f"GW{g}" for g in caps)
        if h in sq.hidden:
            words += ", hidden by FPL"
        out.append({"player_id": h, "name": name, "start": start, "end": end, "kind": kind,
                    "out": _name(sq, before) if kind == NOW else "", "out_id": before if arrival else None,
                    "ends": ends, "captain": [j - start for j in range(start, end + 1) if shown[j].captain == h],
                    "captain_gws": caps, "hidden": h in sq.hidden, "words": words + "."})
    return out


def free_cell(w: V.Week) -> dict:
    """One week's free moves (picture 21): one dot per free transfer (filled: a move uses it; hollow: saved) and
    "2 of 5"; a hit "−4". A Wildcard or Free Hit week: its moves are free (no dot is used), its tag shows. A first
    squad: "–". Every number is the plan's own."""
    squad_chip = w.chip in C.SQUAD_CHIPS
    moves = len(w.moves)
    tag, chip = CV.tag(w.chip), C.name(w.chip) if w.chip else ""
    if w.free is None:
        return {"free": None, "used": 0, "dots": [], "text": "–", "hit": int(w.hit or 0), "chip": tag,
                "chip_name": chip, "words": f"GW{w.gameweek}: first squad, no free transfers"}
    free = int(w.free)
    used = 0 if squad_chip else min(moves, free)
    if squad_chip:
        text = "moves free"
        words = f"GW{w.gameweek}: {chip}, {W.plural(moves, 'move')} with no free transfer used; {free} kept"
    else:
        text = f"{used} of {free}"
        words = f"GW{w.gameweek}: {used} of {W.plural(free, 'free transfer')} used"
    if w.hit:
        words += f", hit −{int(w.hit)}"
    if chip and not squad_chip:
        words += f", {chip}"
    return {"free": free, "used": used, "dots": [i < used for i in range(free)], "text": text, "hit": int(w.hit or 0),
            "chip": tag, "chip_name": chip, "words": words + "."}


def lanes(sq: V.Squad, p: dict | None = None, weeks: int = V.WEEKS) -> dict:
    """The lanes card (pictures 21 and 22): the columns (this week fixed, the next 5 can change), the left column's
    head, the groups GK, DEF, MID, FWD of lanes (one per squad place; today's player first in its group as in step
    11f), each with its left cell and its bars; the free moves; the swipe hint."""
    shown, ids, held, arrived, lost = _shown(sq, weeks)
    out = []
    for idx, place in enumerate(sq.places):
        pid = ids[idx]
        out.append({**place, "index": idx, "left": left_cell(p, pid), "bars": bars(sq, idx, pid, shown, held, arrived),
                    "hidden": pid in sq.hidden})
    rank = {q: n for n, q in enumerate(V.POSITIONS)}
    out.sort(key=lambda r: (rank.get(r["position"], len(V.POSITIONS)), r["index"]))
    groups = []
    for q in list(V.POSITIONS) + [""]:
        g = [r for r in out if r["position"] == q]
        if g:
            groups.append({"position": q or "Other", "lanes": g})
    columns = [{"gameweek": w.gameweek, "fixed": bool(w.fixed)} for w in shown]
    hint = ""
    if len(shown) > SHOWN_AT_390:
        hint = f"Swipe for {W.span(shown[SHOWN_AT_390].gameweek, shown[-1].gameweek)}"
    played = None
    if p is not None:
        played = {"gameweek": p["gameweek"], "live": p["live"], "source": p.get("source"), "failed": p.get("failed")}
    return {"groups": groups, "columns": columns, "free": [free_cell(w) for w in shown], "played": played,
            "hint": hint, "team": sq.team, "cut": max(0, len(sq.weeks) - len(shown)),
            "last": sq.weeks[-1].gameweek if sq.weeks else None,
            "lost": [f"GW{g}: {_name(sq, o)} → {_name(sq, i)}" for g, o, i in lost]}


# ---------- Squad lanes: the key and the lines under it ----------

def key(team: str) -> list[tuple[str, str]]:
    """The key's swatches and words (picture 21)."""
    return [("now", "comes in this week (fixed)"), ("planned", "planned move"), ("today", NOW_SQUAD[team]),
            ("ends", "goes out"), ("cap", "captain that week"), ("dots", "free transfer used, saved")]


def left_line(sq: V.Squad, v: dict) -> str:
    """The line under the key (picture 21): what the left column is, and which week is fixed. No left column: step
    11f's line (a first squad, or no results yet)."""
    first = v["columns"][0]["gameweek"] if v["columns"] else None
    rest = "the rest is redrawn after every update." if sq.team == V.MINE else \
        "the rest is redrawn at the model team's next save."
    fixed = f"Only GW{first} is fixed; {rest}" if first is not None else ""
    p = v["played"]
    if p is None:
        return " ".join(x for x in (V.no_played_line(sq, first), fixed) if x)
    gw = p["gameweek"]
    scored = "has scored so far" if p["live"] else "scored"
    text = (f"Left: what the model projected for each place in GW{gw}, and what it {scored} (▲ beat it, ▼ fell short; "
            "dashed: on the bench).")
    if p.get("failed"):
        text += f" The GW{gw} projection did not load."
    elif p.get("source") is None:
        text += f" No projection was saved before the GW{gw} deadline."
    elif p.get("source") == sources.REBUILT:
        text += f" The GW{gw} projection is a rebuilt file (made after the deadline, by rule)."
    return f"{text} {fixed}".strip()


def moves_lines(sq: V.Squad, weeks: int = V.WEEKS) -> list[str]:
    """Step 11f's moves lines in full names. A Wildcard or Free Hit week names its moves too ("GW14: Free Hit, 3 moves,
    no hit: Moss → Pike, ..."): its bars are one week wide, so a long name is cut with "…" there."""
    moved = [w for w in sq.weeks[:weeks] if w.moves]
    out = []
    for line, w in zip(V.moves_lines(sq, weeks), moved):
        if w.chip in C.SQUAD_CHIPS:
            pairs = ", ".join(f"{sq.names.get(o, f'Player {o}')} → {sq.names.get(i, f'Player {i}')}" for o, i in w.moves)
            line = f"{line[:-1]}: {pairs}."
        out.append(line)
    return out


def lines(sq: V.Squad, v: dict, weeks: int = V.WEEKS) -> list[str]:
    """The lines under the key: step 11f's sentence (the hits), the moves in full names week by week (the bars show
    one name each), a plan longer than the lanes, a move that finds no place."""
    shown = list(sq.weeks[:weeks])
    out = [V.sentence(shown)] + moves_lines(sq, weeks)
    if v["cut"]:
        out.append(f"The plan runs to GW{v['last']}; the lanes show its first {len(v['columns'])} gameweeks.")
    out += [f"A move names a player who holds no place, so it is not drawn: {x}" for x in v["lost"]]
    return out


def frame_line(team: str) -> str:
    return LEAD[team]
