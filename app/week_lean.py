"""Step 11.1d: the numbers and words of Week (lean) and of the Advanced screen "The call: 10 runs". Plain tables in,
plain dicts and words out (no Streamlit, no HTML here; week_lean_render.py draws them).

The design: docs/design.md, "Screen: Week (lean)" and "Advanced: The call: 10 runs", lean decisions 2 and 7,
Forecast decisions 3, 6 and 10. The step file: docs/steps/step-11.1d-week-lean.md. Pictures 01, 02, 03 and 14 in
docs/design/lean-electric/.
Every number comes from step 11d's functions (week_view.py) on step 6a to 6b.1's plan, so Week lean shows the same
numbers as step 11d for the same tables (tests/app/test_app_week_lean.py checks it):
- the last week pill: step 11d's card (step 4.5.1's numbers, Forecast decision 6);
- the ring: the runs of the number that decides (Forecast decision 10, week_view.decision) and its gain;
- the move cards: step 11d's swaps (each in player's points over the horizon, and the out player's);
- the three status rows: lean decision 7's words, one rule each (WORDS);
- your team: step 11d's three views; one line each;
- The call: 10 runs: the runs, one row per margin rule of config/optimizer.json (the plan's settings are that file's
  values), R18's two lines, each swap and "the armband, and the rest" (the gain minus the swaps, never a guess), and the
  captain's ten tiles.
A judgement word comes only from a rule here or in week_view (HOT, COIN, CLEAR).
"""

from __future__ import annotations

from src.fpl import live as L
from src.fpl.optimizer import chips as C
from src.fpl.optimizer import plan as PL
from src.fpl.record.so_far import BACKTEST, REBUILT, SAVED

from . import advice_view as AV
from . import player_view as PV
from . import week_view as W

GOOD, LOOK, BAD, MUTED = "good", "look", "bad", "muted"  # a status word's tone (a class of the page's CSS)

# Every status word and its tone. One word, one meaning (lean decision 7); a word no rule sets is "Info".
WORDS = {
    "Good": GOOD,  # Transfers: the call passes the margin
    "Hold": MUTED,  # Transfers: no plan passes the margin, or no move is worked out
    "Clear": GOOD,  # Captain: he scores at least as much as the next choice in 7 runs of 10 or more
    "Coin flip": LOOK,  # Captain: in 4, 5 or 6 of 10
    "Check": LOOK,  # Captain: in 3 of 10 or fewer. Flags: a flagged player starts
    "Covered": GOOD,  # Flags: every flagged player is on the bench (or sold this week)
    "None": MUTED,  # Flags: nobody in your 15 is flagged
    "Info": MUTED,  # no rule sets a word
    "Passed": GOOD,  # The call: 10 runs, a margin rule that decided and passed
    "Failed": BAD,  # a margin rule that decided and did not pass (a hold)
    "Not used": MUTED,  # a margin rule that did not decide
}
CLEAR = 7  # Captain: "Clear" at 7 of 10 or more (lean decision 7)
COIN = W.COIN  # Captain: "Coin flip" at 4, 5 or 6 of 10 (step 11d's rule)

TEAM_VIEWS = {"forecast": "GW{next}", "result": "GW{last} result", "live": "GW{last} so far", "season": "Season"}


def _name(data, pid) -> str:
    return W.names_of(data).get(int(pid), f"Player {int(pid)}")


def _plural(n: int, word: str, many: str | None = None) -> str:
    return W.plural(n, word, many)


def weeks_count(plan: PL.Plan) -> int:
    """The horizon in gameweeks: the plan's weeks, else the settings' horizon."""
    return len(plan.weeks) or int(plan.settings.get("horizon", 0) or 0)


# ---------- 1. the last week pill ----------

NO_COMPARE = {  # the pill's last part when step 11d's card has no comparison (its message says why)
    "The saved projection did not load.": "forecast did not load",
    "No comparison yet": "no match finished yet",
}


def pill(r: dict | None, message: str = "") -> dict | None:
    """"GW13 · 78 pts · 31 above the forecast" (a finished gameweek) or "GW14 so far · 23 pts · 4 above the forecast"
    (a live one). r: step 11d's card (week_view.team_result), so the pill and the card under it give the same numbers.
    The comparison is step 4.5.1's: the same players on both sides, in whole points (half up). None: no card (your
    last deadline has no results yet). message: FPL did not answer (the pill holds it; nothing opens)."""
    if r is None:
        return {"message": message} if message else None
    c = r["compare"]
    if c is None:
        text = next((v for k, v in NO_COMPARE.items() if r["message"].startswith(k)), "no forecast saved")
        tone = ""
    else:
        n = c["whole"]
        text = ("the same as the forecast" if n == 0 else f"{abs(n)} above the forecast" if n > 0
                else f"{abs(n)} below the forecast")
        tone = "" if n == 0 else (GOOD if n > 0 else BAD)
    gw = f"GW{r['gameweek']}" + (" so far" if r["live"] else "")
    return {"message": "", "gameweek": gw, "points": int(r["points"]), "how": text, "tone": tone, "live": r["live"],
            "players": c["players"] if c is not None else None, "all": c["all"] if c is not None else True}


# ---------- 2. the call: the ring ----------

def passes(plan: PL.Plan) -> bool:
    """The call passes the margin: a move or a saved transfer (a plan passed), or a Wildcard or Free Hit that plays."""
    return AV.squad_chip(plan) is not None or plan.status in (PL.MOVE, PL.SAVE)


def deciding(plan: PL.Plan) -> dict | None:
    """The number that decides this week (Forecast decision 10): its runs, N of 10 and its gain. A move: "these
    moves, then hold" (step 6b's rule b); a saved transfer: the whole plan; a hold: the best plan, which failed; a
    Wildcard or Free Hit: the chip against waiting. None: no plan was judged (no move fits the bank)."""
    if AV.squad_chip(plan) is not None:
        o = plan.chips.chosen
        if o is None:
            return None
        return {"kind": "chip", "runs": o.runs, "n": o.better_in, "gain": float(o.gain), "share": o.share, "hits": 0,
                "chip": plan.chips.chip.name, "last": bool(o.last), "candidate": None}
    c, kind = W.decision(plan)
    if c is None:
        return None
    return {"kind": kind, "runs": c.runs, "n": c.better_in, "gain": float(c.gain), "share": c.share,
            "hits": int(c.hits), "chip": None, "last": False, "candidate": c}


def ring(plan: PL.Plan, data) -> dict:
    """The call (SURFACE_HERO): the ring fills to N of 10, the gain in its centre ("+22", "pts · 6 GWs"), both in
    good when the call passes the margin; "THE CALL", step 11d's line, "7 of 10 runs come out ahead"."""
    d = deciding(plan)
    ok = passes(plan)
    n = d["n"] if d is not None else None
    gain = d["gain"] if d is not None else None
    ahead = f"{n} of 10" if n is not None else ""
    below = "Below the margin, so hold." if plan.status == PL.HOLD and AV.squad_chip(plan) is None else ""
    return {"n": n, "gain": gain, "centre": W.signed(gain, 0) if gain is not None else "–",
            "sub": f"pts · {weeks_count(plan)} GWs" if gain is not None else "no plan judged", "passes": ok,
            "headline": W.headline(plan, data), "ahead": ahead, "below": below,
            "alt": (f"{n} of 10 runs come out ahead. Gain {W.signed(gain)} points over {weeks_count(plan)} gameweeks."
                    if n is not None else "No plan was judged.")}


# ---------- 3. the move cards ----------

def fixture_words(data, pid: int, gameweek: int | None) -> str:
    """"at BRE" (away), "v BRE" (home); a double gameweek "at BRE, v CHE"; a blank "no match"."""
    rows = PV.gameweek_rows(data, pid, gameweek)
    if rows.empty:
        return "no match"
    short = PV.short_names(data)
    return ", ".join(f"{'v' if int(h) == 1 else 'at'} {short.get(int(o), '?')}"
                     for o, h in zip(rows["opponent_team_id"], rows["home"]))


def initials(name: str) -> str:
    """The circle's letters from FPL's short name (the player list holds no first name): "Gibbs-White" → "GW",
    "Mac Allister" → "MA", "Haaland" → "HA"."""
    parts = [p for p in name.replace("-", " ").replace(".", " ").split() if p]
    if len(parts) >= 2:
        return (parts[0][:1] + parts[1][:1]).upper()
    word = parts[0] if parts else "?"
    return word[:2].upper()


def cards(plan: PL.Plan, data) -> dict:
    """One card per move this week (step 11d's swaps): BUY, the gain, initials, name, "FWD · at BRE", his points over
    the horizon, "for Evanilson 20.3". A Wildcard or Free Hit: one card with step 11d's move line. Triple Captain or
    Bench Boost: one more card with the chip line. A hold or a saved transfer: no move card."""
    chip = AV.squad_chip(plan)
    out = {"moves": [], "squad": None, "chip": None, "span": W.horizon_span(plan)}
    if chip is not None:
        out["squad"] = {"tag": C.name(chip).upper(), "line": AV.move_line(plan, data)}
        return out
    sw = W.swaps(plan, data)
    info = W._info(data)
    for r in (sw["rows"] if sw is not None else []):
        pid = r["in_id"]
        pos = str(info.at[pid, "position"]) if pid in info.index else ""
        out["moves"].append({"player_id": pid, "name": r["in"], "initials": initials(r["in"]), "position": pos,
                             "fixture": fixture_words(data, pid, data.made_for), "points": r["in_pts"],
                             "out_id": r["out_id"], "out": r["out"], "out_points": r["out_pts"], "gain": r["gain"]})
    if AV.chip_plays(plan):
        out["chip"] = {"tag": C.name(plan.chips.chip.name).upper(), "line": AV.chip_line(plan, data)}
    return out


# ---------- 4. three status rows (lean decision 7) ----------

def row(title: str, line: str, word: str) -> dict:
    return {"title": title, "line": line, "word": word, "tone": WORDS[word]}


def transfers(plan: PL.Plan, data) -> dict:
    """"2 of 5 free, no hit · swaps +18.0 over 6 GWs": Good when the call passes the margin; Hold when no plan passes
    (or no move is worked out)."""
    h = weeks_count(plan)
    w0 = plan.weeks[0] if plan.weeks else None
    free = w0.free if w0 is not None else None
    chip = AV.squad_chip(plan)
    if chip is not None:
        return row("Transfers", f"{C.name(chip)}: {_plural(len(plan.moves), 'move')}, no hit", "Good")
    if plan.status == PL.MOVE:
        k = len(plan.moves)
        used = f"{k} of {free} free" if free is not None and k <= free else f"{_plural(k, 'move')}, {free or 0} free"
        hit = f", −{plan.hit} hit" if plan.hit else ", no hit"
        sw = W.swaps(plan, data)
        total = sum(r["gain"] for r in sw["rows"]) if sw is not None else 0.0
        return row("Transfers", f"{used}{hit} · swaps {W.signed(total)} over {h} GWs", "Good")
    if plan.status == PL.SAVE:
        d = deciding(plan)
        keep = "Save the transfer" if not free or free <= 1 else f"Save your {free} free transfers"
        return row("Transfers", f"{keep} · the plan {W.signed(d['gain'])} over {h} GWs", "Good")
    if plan.status == PL.HOLD:
        d = deciding(plan)
        best = f" · best plan {W.signed(d['gain'])}, {d['n']} of 10" if d is not None and d["n"] is not None else ""
        return row("Transfers", f"No plan passes the margin{best}", "Hold")
    problem = (plan.problem or "No move is worked out.").rstrip(".")
    return row("Transfers", problem, "Hold")


def captain_word(n: int) -> str:
    return "Clear" if n >= CLEAR else "Coin flip" if n in COIN else "Check"


def captain(plan: PL.Plan, data) -> dict:
    """"Haaland or Silva: 5 of 10 runs each". N: the runs in which the captain scores at least as much as the next
    choice (the vice; step 6a's captain share, rounded down; a tie counts for the captain). Clear at 7 or more, Coin
    flip at 4 to 6, Check at 3 or fewer ("Silva wins more runs; Haaland has more expected")."""
    cap = W.captain(plan, data)
    if cap is None:
        lu = plan.lineup
        name = _name(data, lu.captain) if lu is not None else "–"
        return row("Captain", f"{name}: no runs to compare", "Info")
    c, v, n = cap["captain"], cap["vice"], cap["n"]
    word = captain_word(n)
    if word == "Clear":
        line = f"{c} over {v} in {n} of 10 runs"
    elif word == "Coin flip":
        line = f"{c} or {v}: 5 of 10 runs each" if n == 5 else f"{c} or {v}: {c} in {n} of 10 runs"
    else:
        line = f"{v} wins more runs; {c} has more expected"
    return {**row("Captain", line, word), "n": n}


def flags(team, plan: PL.Plan, data) -> dict:
    """"Anderson 75%, on your bench". Flagged: FPL's status other than available, or FPL's chance under 100% (step
    6a's rule). Your 15 after this week's moves, and the players the moves sell. Covered: no flagged player starts;
    Check: one starts; None: nobody is flagged."""
    info = W._info(data)
    lu = plan.lineup
    starters = set(lu.starters) if lu is not None else set()
    sold = {int(o) for o, _ in plan.moves}
    ids = [int(p) for p in team.squad["player_id"].astype("int64")] + [int(i) for i in AV.incoming(plan)]
    found = []
    for pid in dict.fromkeys(ids):
        p = info.loc[pid] if pid in info.index else None
        if not AV.flagged(p):
            continue
        where = ("sold this week" if pid in sold else "starts" if pid in starters else "on your bench")
        found.append((0 if where == "starts" else 1 if where == "on your bench" else 2, pid, str(p["name"]),
                      W.flag_tag(p), where))
    if not found:
        return row("Flags", "Nobody in your 15 is flagged", "None")
    found.sort(key=lambda x: x[0])
    line = "; ".join(f"{name} {tag}, {where}" for _, _, name, tag, where in found)
    word = "Check" if any(x[4] == "starts" for x in found) else "Covered"
    return {**row("Flags", line, word), "players": [x[1] for x in found]}


def status_rows(team, plan: PL.Plan, data) -> list[dict]:
    return [transfers(plan, data), captain(plan, data), flags(team, plan, data)]


# ---------- 5. your team: three views, one line each ----------

def view_labels(next_gw: int | None, last_gw: int | None, live: bool) -> dict[str, str]:
    """The segment control: "GW14 · GW13 result · Season" (live: "GW13 so far")."""
    out = {"forecast": f"GW{next_gw}" if next_gw else "Next"}
    if last_gw:
        out["result"] = f"GW{last_gw} so far" if live else f"GW{last_gw} result"
    else:
        out["result"] = "Last result"
    out["season"] = "Season"
    return out


def team_head(plan: PL.Plan) -> str:
    """The right of "YOUR TEAM": the formation (Forecast decision 2) and "after the moves" when this week moves."""
    f = W.formation(plan)
    moved = bool(plan.moves)
    return " · ".join(x for x in (f, "after the moves" if moved else "") if x)


def note(r: dict, view: str) -> str:
    """A row's small second line, only when it says something the number cannot: a blank, a double gameweek, a
    match not finished, no counted gameweek (edge case D19)."""
    if view == "forecast":
        return "" if r.get("matches") == 1 else ("no match" if not r.get("matches") else f"{r['matches']} matches")
    if view == "result":
        state = r.get("state")
        return "" if state == L.FINISHED else ("no match" if state == L.NO_MATCH else str(state))
    return "" if r.get("counted", True) else "no counted gameweek"


def team_line(v: dict, view: str) -> dict:
    """The line under the 11, per view: "Expected, captain counted twice 51.0" · "Inside the range given before the
    match 10 of 11" · "This XI so far: 701 scored, 552 expected +149". The numbers are step 11d's (the views')."""
    if v.get("loading"):
        return {"label": "", "value": "", "tone": ""}
    if view == "forecast":
        return {"label": f"Expected, captain counted {v['times']}", "value": PV.points(v["total"]), "tone": ""}
    if view == "result":
        done = [r for r in v["rows"] if r["done"] and r["state"] != L.NO_MATCH]
        ranged = [r for r in done if r["low"] is not None]
        if ranged:
            inside = sum(r["low"] <= r["scored"] <= r["high"] for r in ranged)
            return {"label": "Inside the range given before the match", "value": f"{inside} of {len(ranged)}",
                    "tone": "", "inside": inside, "of": len(ranged)}
        if not done:
            return {"label": "No match of the 11 has finished yet", "value": "", "tone": ""}
        return {"label": "Scored by the 11 (no saved range)", "value": str(sum(int(r["scored"]) for r in done)),
                "tone": ""}
    s = sum(r["scored"] for r in v["rows"])
    e = sum(r["expected"] for r in v["rows"])
    gap = s - e
    return {"label": f"This XI so far: {PV.points(s, 0)} scored, {PV.points(e, 0)} expected",
            "value": W.signed(gap, 0), "tone": GOOD if round(gap) > 0 else BAD if round(gap) < 0 else "",
            "scored": s, "expected": e}


def r4_line(so: dict, ids) -> str:
    """R4 on the Season view: "Expected: back-test to GW12 (in-sample), saved forecasts after." From step 11a's
    sources for these players' counted gameweeks."""
    w = so["weeks"]
    w = w[w["player_id"].isin([int(i) for i in ids])]
    by = {k: sorted({int(g) for g in w.loc[w["source"] == k, "gameweek"]}) for k in (BACKTEST, SAVED, REBUILT)}
    after = " and ".join(x for x, k in (("saved", SAVED), ("rebuilt", REBUILT)) if by[k])
    if by[BACKTEST]:
        text = f"Expected: back-test to GW{max(by[BACKTEST])} (in-sample)"
        text += f", {after} forecasts after." if after else "."
    elif after:
        text = f"Expected: {after} forecasts."
    else:
        text = "Expected: no counted gameweek."
    left = so["summary"]["left_out"].iloc[0] if len(so["summary"]) else []
    if left:
        left = [int(g) for g in left]
        text += f" {PV.span(left)} {'is' if len(left) == 1 else 'are'} not counted, on either side."
    return text


def team_notes(v: dict, view: str, plan: PL.Plan, so: dict | None) -> list[str]:
    """The small lines under the line: the result view's source (step 4.5.1's rule) and live note; R4 on Season."""
    if v.get("loading"):
        return []
    if view == "result":
        keep = [x for x in v["lines"] if x.startswith(("The saved projection", "No projection was saved",
                                                       "The projection is a rebuilt"))]
        if v.get("live"):
            keep.append("Provisional: FPL's live points. A line shows only when all his matches have finished.")
        return keep
    if view == "season" and so is not None:
        lu = plan.lineup
        return [r4_line(so, list(lu.starters) + list(lu.bench))]
    return []


def bench_line(plan: PL.Plan, data) -> str:
    """Step 11d's bench line (it moves into "How this was worked out"): "Bench, in order: X 1.2, Y 0.8 (75%)."."""
    v = W.forecast_view(plan, data)
    if not v["bench"]:
        return ""
    return ("Bench, in order, with GW" + str(v["gameweek"]) + "'s expected points: "
            + ", ".join(f"{b['name']} {PV.points(b['expected'])}" + (f" ({b['flag']})" if b["flag"] else "")
                        for b in v["bench"]) + ".")


# ---------- 8. the small print ----------

def deadline_line(d: dict | None) -> str:
    """The small print's first line: the deadline's day and time in the reader's zone (the header pill holds the time
    left)."""
    from . import times
    if d is None:
        return "No deadline is left this season."
    return f"GW{d['gameweek']} deadline: {times.day_clock(d['time'])}."


# ---------- 7. The call: 10 runs (Advanced) ----------

def amount(x: float) -> str:
    """A run's size in words: whole points (half up); a size under half a point keeps 1 decimal ("0.3")."""
    a = abs(float(x))
    w = PV.whole(a)
    return f"{a:.1f}" if w == 0 and a > 0 else str(w)


def _end(x: float, loss: str) -> str:
    return f"{loss} {amount(x)}" if x < 0 else f"wins {amount(x)}" if x > 0 else "gains nothing"


def runs_sentence(values, n: int) -> str:
    """"The worst run loses 9 points, the best wins 56. 3 runs lose points; the other 7 win 12 or more." From the runs
    (low to high) and N (the runs ahead: above 0)."""
    v = sorted(float(x) for x in values)
    worst, best = v[0], v[-1]
    first = (f"The worst run {_end(worst, 'loses')}{' points' if worst < 0 else ''}, the best "
             f"{_end(best, 'loses')}.")
    if n >= len(v):
        return f"{first} All {len(v)} runs win {amount(min(v))} or more."
    if n <= 0:
        return f"{first} No run comes out ahead."
    behind = v[: len(v) - n]
    ahead = [x for x in v if x > 0]
    lose = "lose points" if all(x < 0 for x in behind) else "gain nothing or lose points"
    if len(behind) == 1:
        lose = "loses points" if behind[0] < 0 else "gains nothing"
    return (f"{first} {_plural(len(behind), 'run')} {lose}; the other {n} win "
            f"{amount(min(ahead)) if ahead else '0'} or more.")


def runs_card(values, n: int | None, gain: float, passed: bool, title: str = "") -> dict | None:
    """The runs card: "7 of 10", "runs come out ahead", the average gain, the 10 runs from worst to best (good above
    0, bad at 0 or below), the dashed average, the sentence. n is the margin's own count (Forecast decision 10): the
    runs above 0 equal it (runs.py; a test checks it)."""
    if values is None or n is None:
        return None
    v = sorted(float(x) for x in values)
    return {"values": v, "n": int(n), "average": float(gain), "passes": passed, "title": title,
            "ahead": sum(x > 0 for x in v), "sentence": runs_sentence(v, int(n)),
            "alt": ("Ten runs from worst to best: " + ", ".join(W.signed(x, 0) for x in v)
                    + f". Average {W.signed(gain)}.")}


def lead_line(plan: PL.Plan) -> str:
    """The line under the screen's title: what the runs are."""
    span = W.horizon_span(plan)
    first, last = (plan.weeks[0].gameweek, plan.weeks[-1].gameweek) if plan.weeks else (None, None)
    when = f"GW{first} to GW{last}" if first is not None and first != last else (span or "the coming gameweeks")
    d = deciding(plan)
    if d is None:
        return "No plan was judged this week, so there are no runs."
    kind = d["kind"]
    what = {"move": ("with the moves and without them", "the moves win or lose"),
            "save": ("with the plan and without it", "the plan wins or loses"),
            "hold": ("with the best plan and without it", "the best plan would win or lose"),
            "chip": (f"with the {C.name(d['chip'] or '')} now and with it later",
                     f"the {C.name(d['chip'] or '')} now wins or loses against waiting")}[kind]
    return f"We play {when} ten times, {what[0]}. Each bar is one run: the points {what[1]}."


def _needs(share: float, gain: float, h: int, hit: bool) -> str:
    after = " after the hit" if hit else f" over {h} gameweeks"
    return f"{share * 10:g} of 10 and {W.signed(gain)}{after}"


def margin_rows(plan: PL.Plan) -> list[dict]:
    """WHY IT PASSED: one row per margin rule of config/optimizer.json (the plan's settings hold that file's values,
    never numbers written here): the move margin (min_share, min_gain), the hit margin (hit_min_share,
    hit_min_gain), and the chip margin when a chip plays (chip_min_*, a Wildcard wildcard_min_*). A rule that decided:
    Passed or Failed. A rule that did not decide: Not used."""
    s = plan.settings
    d = deciding(plan)
    h = weeks_count(plan)
    out = []
    if d is None or "min_share" not in s:
        return out
    if d["kind"] == "chip":
        out.append(_chip_row(plan))
        out.append(row("Moves this week", f"The {C.name(d['chip'])} replaces them: the move margin "
                       f"({_needs(s['min_share'], s['min_gain'], h, False)}) is not used", "Not used"))
        return out
    c = d["candidate"]
    hit = d["hits"] > 0
    share, gain = (s["hit_min_share"], s["hit_min_gain"]) if hit else (s["min_share"], s["min_gain"])
    ok_share = d["share"] is not None and d["share"] + 1e-12 >= share
    ok_gain = d["gain"] + 1e-12 >= gain
    who = "With a hit, the margin needs" if hit else "The margin needs"
    out.append({**row("Ahead", f"{who} {share * 10:g} of 10", "Passed" if ok_share else "Failed"),
                "value": f"in {d['n']} of 10", "ok": ok_share})
    out.append({**row("Gain", f"{who} {W.signed(gain)} {'after the hit' if hit else f'over {h} gameweeks'}",
                      "Passed" if ok_gain else "Failed"), "value": W.signed(d["gain"]), "ok": ok_gain})
    if hit:
        out.append({**row(f"A −{d['hits']} hit", f"Without a hit the margin needs "
                          f"{_needs(s['min_share'], s['min_gain'], h, False)}", "Not used"), "value": ""})
    else:
        out.append({**row("No hit", f"A −{PL.HIT} would need {_needs(s['hit_min_share'], s['hit_min_gain'], h, True)}",
                          "Not used"), "value": ""})
    other = None  # step 6b's two rules: (a) the whole plan beats hold; (b) this week's moves alone beat it too
    if d["kind"] == "move" and c is not plan.chosen and plan.chosen is not None:
        other = ("Whole plan", plan.chosen)  # the runs are rule (b)'s; rule (a) must pass too
    elif d["kind"] == "hold" and c.now and c.alone is not None:
        other = ("These moves alone", c.alone)  # the best plan's rule (b): often why it fails
    if other is not None:
        label, f = other
        fhit = f.hits > 0
        fs, fg = (s["hit_min_share"], s["hit_min_gain"]) if fhit else (s["min_share"], s["min_gain"])
        ok = f.share is not None and f.share + 1e-12 >= fs and f.gain + 1e-12 >= fg
        out.append({**row(label, f"It must pass too: {_needs(fs, fg, h, fhit)}", "Passed" if ok else "Failed"),
                    "value": f"{W.signed(f.gain)}, {f.better_in} of 10", "ok": ok})
    if AV.chip_plays(plan):
        out.append(_chip_row(plan))
    return out


def _chip_row(plan: PL.Plan) -> dict:
    """The chip margin, when a chip plays: better in chip_min_share and chip_min_gain against waiting (a Wildcard:
    wildcard_min_*). At its set's last deadline the margin does not apply: it plays if it gains anything."""
    ch = plan.chips
    o = ch.chosen
    cs = ch.settings
    name = C.name(ch.chip.name)
    share, gain = ((cs.get("wildcard_min_share"), cs.get("wildcard_min_gain")) if ch.chip.name == C.WILDCARD
                   else (cs.get("chip_min_share"), cs.get("chip_min_gain")))
    value = f"{W.signed(o.gain)}" + (f", {o.better_in} of 10" if o.better_in is not None else "")
    if o.last:
        return {**row(name, "Its set ends at this deadline: it plays if it gains anything", "Passed"), "value": value}
    return {**row(name, f"A chip needs {share * 10:g} of 10 and {W.signed(gain)} against waiting", "Passed"),
            "value": value}


def split(plan: PL.Plan, data) -> dict | None:
    """WHERE THE +22 COMES FROM: each swap's gain (in − out over the horizon, step 11d's swaps), then "the armband,
    and the rest": the deciding gain minus the swaps (the 11 who play each week, the captain twice, the hit). The parts
    add up to the gain, by construction. None: no move this week."""
    sw = W.swaps(plan, data)
    d = deciding(plan)
    if sw is None or d is None or d["kind"] != "move":
        return None
    parts = [{"label": f"{r['in']} for {r['out']}", "value": float(r["gain"]), "kind": "swap"}
             for r in sorted(sw["rows"], key=lambda r: -r["gain"])]
    rest = d["gain"] - sum(p["value"] for p in parts)
    lu = plan.lineup
    cap = lu.captain if lu is not None else None
    label = (f"{_name(data, cap)}'s armband, and the rest" if cap is not None and cap in set(AV.incoming(plan))
             else "The armband, and the rest")
    parts.append({"label": label, "value": rest, "kind": "rest"})
    return {"title": f"WHERE THE {W.signed(d['gain'], 0)} COMES FROM", "gain": d["gain"], "parts": parts,
            "alt": ", ".join(f"{p['label']} {W.signed(p['value'])}" for p in parts)}


def hot_sentence(plan: PL.Plan, data, so: dict | None) -> str:
    """Step 11d's running-hot rule (week_view.hot_out: HOT points above the regular starters' average): "Both players
    going out are running hot: Evanilson 32 and Ajer 25 points above the model so far.".
    """
    sw = W.swaps(plan, data)
    hot = W.hot_out(sw, so)
    if not hot:
        return ""
    names = [f"{n} {PV.points(v, 0)}" for n, v in hot]
    joined = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    n = len(sw["rows"])
    lead = ("Both players going out are running hot: " if len(hot) == 2 == n else
            "The player going out is running hot: " if n == 1 else "Running hot: ")
    return (f"{lead}{joined} points above the model so far. Regular starters sit {W.signed(W.starters_gap(so), 0)} "
            "on average.")


def captain_block(plan: PL.Plan, data) -> dict | None:
    """CAPTAIN: "Haaland 4.9 or Silva 4.8", the status word, ten tiles (N filled), and the sentence. N is step 6a's
    captain share, rounded down; a tie counts for the captain, so the words say "scores at least as much as"."""
    cap = W.captain(plan, data)
    if cap is None:
        return None
    n = cap["n"]
    word = captain_word(n)
    c, v = cap["captain"], cap["vice"]
    text = f"{c} scores at least as much as {v} in {n} of 10 runs."
    if word == "Coin flip":
        text += " Either is fine."
    elif word == "Check":
        text += f" {v} wins more runs; {c} has more expected."
    return {**cap, "word": word, "tone": WORDS[word], "sentence": text}


def call_screen(plan: PL.Plan, data, team, so: dict | None) -> dict:
    """Everything "The call: 10 runs" shows (picture 14)."""
    d = deciding(plan)
    main = runs_card(d["runs"], d["n"], d["gain"], passes(plan)) if d is not None else None
    chip = None
    if AV.chip_plays(plan) and AV.squad_chip(plan) is None and plan.chips.chosen is not None:
        o = plan.chips.chosen
        chip = runs_card(o.runs, o.better_in, o.gain, True, f"{C.name(plan.chips.chip.name)} now, against waiting")
    title = "WHY IT PASSED" if passes(plan) else "WHY IT HOLDS"
    return {"lead": lead_line(plan), "headline": W.headline(plan, data), "runs": main, "chip_runs": chip,
            "margin_title": title, "margin": margin_rows(plan), "r18": W.r18_lines(team), "split": split(plan, data),
            "hot": hot_sentence(plan, data, so), "captain": captain_block(plan, data)}
