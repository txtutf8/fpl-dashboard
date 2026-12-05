"""Step 11.1e: the numbers and words of Player (lean) and of its three Advanced screens: 20 matches like this one, How
the points build up and Minutes. Plain tables in, plain dicts and words out (no Streamlit, no HTML here;
player_lean_render.py draws them).

The design: docs/design.md, "Screen: Player (lean)", "Advanced: 20 matches like this one", "Advanced: How the points
build up", "Advanced: Minutes", lean decisions 4 and 7. The step file: docs/steps/step-11.1e-player-lean.md.
Pictures 04, 15, 16 and 17 in docs/design/lean-electric/.
Every number keeps its source, so the lean screens show step 11c's numbers for the same tables
(tests/app/test_app_player_lean.py checks it):
- the player card and NEXT 6: step 3d's projections made now and step 3d.1's floor and ceiling, through step 11c's
  functions in player_view.py (gameweek_rows, forecast_by_gameweek, matches_like_this);
- POINTS VS PREDICTION and Form: step 11a's expected so far (season_part, week_columns: the same columns as step
  11c's "Week by week"), with R4's line (where the prediction comes from);
- 20 matches: step 11c's outcome dots, floor, middle outcome and ceiling; the season's tiles from step 11a's weeks;
- How the points build up: step 3d's parts of next match (step 5's waterfall) next to step 11.1a's season figure per
  part (parts.season: the sum per part ÷ the weeks counted); step 5's fixture and form factors;
- Minutes: step 3b's four bucket chances and step 3d's points per bucket (step 11c's minutes card), and step 2's
  minutes per gameweek (step 11.1a's read).
A judgement word comes only from a rule here (WORDS: lean decision 7; HOT from week_view; SAME from player_view).
"""

from __future__ import annotations

import math

import pandas as pd

from src.fpl.record.so_far import BACKTEST, REBUILT, SAVED

from . import player_view as V
from . import selectable
from . import week_lean as WL
from . import week_view as W

GOOD, LOOK, BAD, MUTED = WL.GOOD, WL.LOOK, WL.BAD, WL.MUTED

# Every status word and its tone (lean decision 7). One word, one meaning; a word no rule sets is "Info".
WORDS = {
    "Nailed": GOOD,  # Minutes: 80% or more chance of 60+ minutes in the next gameweek
    "Likely": GOOD,  # Minutes: 60 to 79%
    "Rotation risk": LOOK,  # Minutes: under 60%
    "Out": BAD,  # Minutes: his chance to play at all is 0 (for example an FPL flag at 0%)
    "Hot": GOOD,  # Form: his gap is HOT points or more above the regular starters' average gap
    "Cold": BAD,  # Form: HOT points or more below it
    "Normal": MUTED,  # Form: in between
    "Info": MUTED,  # no rule sets a word (no match next gameweek; no regular starters to compare with)
}
NAILED, LIKELY = 80, 60  # Minutes: the whole percentage shown, 80+ "Nailed", 60 to 79 "Likely" (lean decision 7)
HOT = W.HOT  # Form: one rule with step 11d's "running hot" (lean decision 7)
CHIPS = 8  # the chips: the players opened this session, at most 8, the newest first
FOUND = 8  # the search: at most 8 players listed; "type more letters" for the rest
NEXT = 6  # NEXT 6: the next six gameweeks
SCALE = 15  # POINTS VS PREDICTION: one 0-15 scale; bigger hauls sit at the top, a score below 0 at the bottom
NUMBERED = 19  # up to 19 columns, each shows his score and its gameweek; more: every 5th gameweek and the last
RANGE_TOP, RANGE_STEP = 15, 5  # the range bars (card, FLOOR, MIDDLE, CEILING): 0-15, raised in steps of 5
TILES = 20  # 20 matches like this one
BUILD_TOP, BUILD_STEP = 8, 4  # the waterfall's scale: 0-8, raised in steps of 4
LOADING = V.LOADING

# The lines under each Advanced screen's title (docs/design.md, the three "Advanced:" sections).
FRAME_LINES = {
    "twenty-matches": "If his next match were played 20 times, this is how his points would land.",
    "build-up": ("His expected points for the next match, split into what scores them. Each bar starts where the one "
                 "above ends; the scale on top is points."),
    "minutes": ("How long he plays decides his points. At 60 minutes he gets 2 points for playing, and a defender or "
                "keeper can keep a clean sheet."),
}
SEARCH = "Search any player"

# Step 3d's part column, step 11.1a's part, the row's words, its colour group and its IN ONE LINE group. The order is
# the waterfall's (picture 16). Points lost (cards, goals conceded) come last and are left out of "gained".
PARTS = [("pts_appearance", "playing", "Playing", "playing", "playing"),
         ("pts_goals", "goals", "Goals", "attack", "attack"),
         ("pts_assists", "assists", "Assists", "attack", "attack"),
         ("pts_clean_sheet", "clean_sheets", "Clean sheet", "defence", "defence"),
         ("pts_saves", "saves", "Saves", "defence", "defence"),
         ("pts_defensive", "defending", "Defending", "defence", "defence"),
         ("pts_bonus", "bonus", "Bonus", "bonus", "bonus"),
         ("pts_deductions", "points_lost", "Points lost", "lost", None)]
GROUPS = ("playing", "attack", "defence", "bonus")  # IN ONE LINE: the four parts of "gained"
GROUP_WORDS = {"playing": "playing", "attack": "attack", "defence": "defence", "bonus": "bonus"}

# Minutes: (chance column, words, points column, class). Picture 17's order.
BUCKETS = [("p_90", "Full 90", "pts_90", "f90"), ("p_60_89", "60 to 89", "pts_60_89", "f60"),
           ("p_1_59", "1 to 59", "pts_1_59", "u60"), ("p_0", "Doesn't play", None, "no")]
SEASON_BUCKETS = [("f90", "full 90"), ("f60", "60 to 89"), ("u60", "1 to 59"), ("no", "didn't play")]

points, signed, whole, span = V.points, V.signed, V.whole, V.span


def _plural(n: int, one: str, many: str | None = None) -> str:
    return f"{n} {one if n == 1 else (many or one + 's')}"


# ---------- 1. chips and search ----------

def remember(history, pid: int, limit: int = CHIPS) -> list[int]:
    """The chips after a player opens: he goes first, an earlier chip of his goes, at most `limit` (the oldest go)."""
    pid = int(pid)
    out = [pid]
    for x in history or ():
        try:
            x = int(x)
        except (TypeError, ValueError):
            continue
        if x not in out:
            out.append(x)
    return out[:limit]


def _names(data) -> dict[int, str]:
    p = data.players.dropna(subset=["player_id"]).drop_duplicates("player_id", keep="last")
    return {int(i): str(n) for i, n in zip(p["player_id"], p["name"])}


def chips(data, history, selected: int | None) -> list[dict]:
    """One chip per remembered player the list still knows: player_id, name, selected."""
    names = _names(data)
    return [{"player_id": int(i), "name": names[int(i)], "selected": int(i) == selected}
            for i in history if int(i) in names]


def search(data, text: str, limit: int = FOUND) -> dict:
    """The players whose name holds the text (any position, also a player FPL hides: he has a page too), by name.
    {"text", "rows": [player_id, name, line], "more": how many matched beyond the limit}."""
    text = str(text or "").strip()
    if not text:
        return {"text": "", "rows": [], "more": 0}
    p = data.players.dropna(subset=["player_id"]).drop_duplicates("player_id", keep="last")
    p = p[p["name"].astype(str).str.contains(text, case=False, regex=False, na=False)]
    p = p.assign(_hidden=selectable.hidden(p).to_numpy()).sort_values(["_hidden", "name", "player_id"])
    short = V.short_names(data)
    rows = []
    for _, r in p.head(limit).iterrows():
        club = short.get(int(r["team_id"]), "") if pd.notna(r.get("team_id")) else ""
        price = f"£{float(r['price']):.1f}m" if pd.notna(r.get("price")) else ""
        line = " · ".join(x for x in (str(r.get("position") or ""), club, price) if x)
        if r["_hidden"]:
            line += " · hidden by FPL"
        rows.append({"player_id": int(r["player_id"]), "name": str(r["name"]), "line": line})
    return {"text": text, "rows": rows, "more": max(0, len(p) - limit)}


# ---------- 2. the player card ----------

def initials(name: str) -> str:
    return WL.initials(name)


def club_name(data, team_id) -> str:
    """FPL's club name ("Man City"); the short name when the table has no name."""
    if team_id is None or pd.isna(team_id):
        return ""
    t = data.teams.dropna(subset=["team_id"])
    t = t[t["team_id"].astype("int64") == int(team_id)]
    if t.empty:
        return ""
    name = t["name"].iloc[0] if "name" in t and pd.notna(t["name"].iloc[0]) else t["short_name"].iloc[0]
    return str(name)


def range_scale(values) -> tuple[float, float]:
    """The range bars' scale: 0-15, raised in steps of 5 above the highest value, below 0 when a value is."""
    return (V.scale_bottom(values, RANGE_STEP), V.scale_top(values, RANGE_TOP, RANGE_STEP))


def next_match(data, pid: int) -> dict | None:
    """His next gameweek: expected (a double: the sum of both matches), "at BRE" or "v CHE", the matches, and step
    3d.1's floor and ceiling of a single match (none for a double or a file before step 3d.1). None: no gameweek
    left. A blank: no match, expected 0."""
    gw = data.made_for
    if gw is None:
        return None
    rows = V.gameweek_rows(data, pid, gw)
    single = len(rows) == 1
    r = rows.iloc[0] if single else None
    has = (single and "xpts_p10" in rows and pd.notna(r.get("xpts_p10")) and pd.notna(r.get("xpts_p90")))
    xpts = float(rows["xpts"].sum())
    low = float(r["xpts_p10"]) if has else None
    high = float(r["xpts_p90"]) if has else None
    lo, hi = range_scale([xpts] + ([low, high] if has else []))
    return {"gameweek": int(gw), "xpts": xpts, "matches": len(rows), "fixtures": WL.fixture_words(data, pid, gw),
            "low": low, "high": high, "scale": (lo, hi)}


def card(data, pid: int, p: pd.Series, incoming=(), now=None) -> dict:
    """Player card (SURFACE_HERO): initials, the name, "FWD · Man City · £15.7m · owned by 76%", the flag chip
    ("75%", look here), step 11c's tags (IN THIS WEEK, the price mark), his next match with its range, and step 3d.1's
    confidence line when it is not high. A player FPL hides: "Hidden by FPL: <FPL's news>" and no forecast."""
    h = V.head(data, pid, p, incoming, now)
    hidden = h["hidden"]
    price = f"£{h['price']:.1f}m" if h["price"] is not None else ""
    owned = f"owned by {h['owned']}" if h["owned"] != "–" else ""
    line = " · ".join(x for x in (h["position"], club_name(data, p.get("team_id")), price, owned) if x)
    return {"player_id": int(pid), "name": h["name"], "initials": initials(h["name"]), "line": line,
            "hidden": hidden, "news": h["news"], "flag": "" if hidden else W.flag_tag(p),
            "in_this_week": h["in_this_week"], "price_mark": h["price_mark"], "price_kind": h["price_kind"],
            "next": None if hidden else next_match(data, pid),
            "confidence": None if hidden else V.confidence_line(data, pid)}


# ---------- 3. NEXT 6 ----------

def next_six(data, pid: int) -> dict | None:
    """Six heat cells: the gameweek over each, his expected points (a double: the sum; a blank: no match), the
    opponents under it ("BRE A"); the sum at the right. The numbers are step 11c's forecast weeks. None: no gameweek
    left."""
    if data.made_for is None:
        return None
    f = V.forecast_by_gameweek(data, pid)
    by = f.set_index("gameweek") if len(f) else None
    short = V.short_names(data)
    cells = []
    for gw in range(data.made_for, min(V.LAST_GAMEWEEK, data.made_for + NEXT - 1) + 1):
        rows = V.gameweek_rows(data, pid, gw)
        if by is None or gw not in by.index:
            cells.append({"gameweek": gw, "xpts": None, "matches": 0, "opponents": ["no match"]})
            continue
        opp = [f"{short.get(int(o), '?')} {'H' if int(h) == 1 else 'A'}"
               for o, h in zip(rows["opponent_team_id"], rows["home"])]
        cells.append({"gameweek": gw, "xpts": float(by.loc[gw, "xpts"]), "matches": int(by.loc[gw, "matches"]),
                      "opponents": opp})
    total = sum(c["xpts"] for c in cells if c["xpts"] is not None)
    return {"cells": cells, "total": total, "first": cells[0]["gameweek"], "last": cells[-1]["gameweek"]}


# ---------- 4. POINTS VS PREDICTION ----------

def source_line(season: dict) -> str:
    """R4: where the prediction comes from. "Predicted: back-test for GW1–12 (in-sample), saved forecasts from
    GW13." The gameweeks left out (edge case F40) and his own gameweeks with points and no forecast follow, in step
    11c's words."""
    w = season["weeks"]
    by = {k: sorted(int(g) for g in w.loc[w["source"] == k, "gameweek"]) for k in (BACKTEST, SAVED, REBUILT)}
    last = max((g for gws in by.values() for g in gws), default=None)
    parts = []
    if by[BACKTEST]:
        parts.append(f"back-test for {span(by[BACKTEST])} (in-sample)")
    if by[SAVED]:
        s = by[SAVED]
        run = s == list(range(s[0], s[-1] + 1)) and s[-1] == last
        parts.append(f"saved forecasts from GW{s[0]}" if run else f"saved forecasts for {span(s)}")
    if by[REBUILT]:
        parts.append(f"forecasts made again after the deadline for {span(by[REBUILT])}")
    text = ("Predicted: " + ", ".join(parts) + ".") if parts else "Predicted: no counted gameweek yet."
    left = season["left_out_gameweeks"]
    if left:
        text += (f" {span(left)} {'is' if len(left) == 1 else 'are'} not counted, on either side: no forecast was "
                 "saved or made again.")
    if season["left_out"]:
        n = season["left_out"]
        text += (f" {n} of his gameweeks with points {'has' if n == 1 else 'have'} no forecast, so "
                 f"{'it is' if n == 1 else 'they are'} not counted on either side.")
    return text


def history(season: dict | None) -> dict | None:
    """One column per gameweek from GW1 to the last played: step 11c's "Week by week" columns (played: predicted and
    scored; empty: no counted row). The totals are step 11a's players row; the gap is his vs model. None while
    expected so far loads."""
    if season is None:
        return None
    cols = [c for c in V.week_columns(season, None, None, None)["columns"] if c["kind"] in ("played", "empty")]
    played = [c for c in cols if c["kind"] == "played"]
    beat = sum(1 for c in played if c["scored"] > c["expected"])
    first = cols[0]["gameweek"] if cols else None
    last = cols[-1]["gameweek"] if cols else None
    out = []
    for c in cols:
        if c["kind"] != "played":
            out.append({"gameweek": c["gameweek"], "kind": "empty"})
            continue
        e, s = c["expected"], c["scored"]
        out.append({"gameweek": c["gameweek"], "kind": "played", "expected": e, "scored": s, "matches": c["matches"],
                    "beat": s > e, "short": s < e, "haul": s >= V.HAUL, "over": s > SCALE, "under": s < 0})
    numbered = len(out) <= NUMBERED
    for c in out:
        g = c["gameweek"]
        c["label"] = numbered or g == first or g % 5 == 0 or g == last
    return {"columns": out, "first": first, "last": last, "numbered": numbered,
            "scored": season["scored"], "expected": season["expected"], "gap": season["vs_model"],
            "beat": beat, "weeks": len(played), "source": source_line(season),
            "below_zero": any(c.get("under") for c in out)}


def history_sentence(h: dict) -> str:
    """"Beat the prediction in 9 of 13 weeks. Scale 0–15; bigger hauls sit at the top." """
    text = (f"Beat the prediction in {h['beat']} of {_plural(h['weeks'], 'week')}. Scale 0–{SCALE}; bigger hauls sit "
            "at the top.")
    if h["below_zero"]:
        text += " A score below 0 sits at the bottom."
    return text


def history_alt(name: str, h: dict) -> str:
    return (f"{name}: {points(h['scored'], 0)} scored against {points(h['expected'])} predicted over "
            f"{_plural(h['weeks'], 'gameweek')}. Beat the prediction in {h['beat']} of {h['weeks']}.")


# ---------- 5. the two status rows ----------

def minutes_word(chance60: float, chance_play: float) -> str:
    """Lean decision 7, on the whole percentages the row shows: "Out" when his chance to play at all is 0%; "Nailed" at
    80% or more chance of 60+ minutes; "Likely" at 60 to 79%; "Rotation risk" under 60%."""
    if whole(100 * chance_play) == 0:
        return "Out"
    pct = whole(100 * chance60)
    return "Nailed" if pct >= NAILED else "Likely" if pct >= LIKELY else "Rotation risk"


def minutes_row(data, pid: int) -> dict | None:
    """Minutes: "88% chance of 60+ minutes in GW14" and its word. The chances are step 3b's for his next gameweek
    (the same for each match of a double). A blank: "No match in GW15." with "Info". None: no gameweek left."""
    gw = data.made_for
    if gw is None:
        return None
    rows = V.gameweek_rows(data, pid, gw)
    if rows.empty:
        return {"title": "Minutes", "line": f"No match in GW{gw}.", "word": "Info", "chance60": None}
    r = rows.iloc[0]
    c60 = float(r["p_60_89"]) + float(r["p_90"])
    play = 1.0 - float(r["p_0"])
    word = minutes_word(c60, play)
    each = f" in each of his {len(rows)} GW{gw} matches" if len(rows) > 1 else f" in GW{gw}"
    line = (f"0% chance to play{each}." if word == "Out" else f"{whole(100 * c60)}% chance of 60+ minutes{each}")
    return {"title": "Minutes", "line": line, "word": word, "chance60": c60, "chance_play": play}


def form_word(gap: float, average: float | None) -> str:
    """Lean decision 7: "Hot" when his gap is HOT (10) points or more above the regular starters' average gap; "Cold"
    when 10 or more below it; else "Normal". No average: "Info"."""
    if average is None:
        return "Info"
    d = float(gap) - float(average)
    return "Hot" if d >= HOT - 1e-9 else "Cold" if d <= -HOT + 1e-9 else "Normal"


def form_row(season: dict | None) -> dict:
    """Form: "25 more points than predicted. Regulars average about +6." The gap is step 11a's vs model; regulars are
    the regular starters (600+ minutes). While expected so far loads: "loading"."""
    if season is None:
        return {"title": "Form", "line": "Loading: about 30 seconds after new data.", "word": None, "loading": True}
    gap, avg = season["vs_model"], season["starters_gap"]
    g = whole(gap)
    if g == 0:
        line = "The same points as predicted, within 1 point."
    else:
        word = "more" if g > 0 else "fewer"
        line = f"{abs(g)} {word} point{'s' if abs(g) != 1 else ''} than predicted."
    if avg is not None:
        line += f" Regulars average about {signed(avg)}."
    return {"title": "Form", "line": line, "word": form_word(gap, avg), "gap": gap, "average": avg, "loading": False}


# ---------- the page ----------

def page(data, pid: int, so: dict | None = None, incoming=(), now=None) -> dict | None:
    """Everything Player (lean) shows for one player. None: the newest player list does not know him (edge case F44).
    so: step 11a's tables, or None while they load (POINTS VS PREDICTION and Form say "loading"). A player FPL hides:
    his card says so; no forecast (no NEXT 6, no Minutes row); POINTS VS PREDICTION and Form still show."""
    p = V.info(data, pid)
    if p is None:
        return None
    season = V.season_part(so, pid)
    c = card(data, pid, p, incoming, now)
    hidden = c["hidden"]
    no_forecast = not hidden and V.forecast_by_gameweek(data, pid).empty  # step 11c's rule: no match left
    forecast = not hidden and not no_forecast
    rows = [x for x in (minutes_row(data, pid),) if x is not None] if forecast else []
    return {"player_id": int(pid), "card": c, "hidden": hidden, "loading": so is None,
            "next6": next_six(data, pid) if forecast else None, "no_forecast": no_forecast,
            "history": history(season), "rows": rows + [form_row(season)]}


# ---------- Advanced: 20 matches like this one ----------

def middle_sentence(xpts: float, p50) -> str:
    """Step 11c's rule (SAME), picture 15's words: above when expected is SAME or more over the middle outcome, below
    when SAME or more under it, else close to it."""
    if p50 is None or pd.isna(p50):
        return ""
    x = points(xpts)
    if xpts - float(p50) >= V.SAME:
        return f"The expected {x} sits above the middle outcome: the hauls pull it up."
    if float(p50) - xpts >= V.SAME:
        return f"The expected {x} sits below the middle outcome: the blanks pull it down."
    return f"The expected {x} is close to the middle outcome, {V.outcome(p50)}."


def season_tiles(season: dict | None) -> dict | None:
    """THIS SEASON SO FAR: one tile per counted gameweek (step 11a's weeks, the weeks step 11c's haul count used):
    a haul (6+), played and under 6, or no minutes. "Hauled in 9 of 13 weeks" and the same share in 20."""
    if season is None:
        return None
    w = season["weeks"].sort_values("gameweek")
    tiles = []
    for _, r in w.iterrows():
        s = float(r["scored"])
        kind = "haul" if s >= V.HAUL else ("none" if float(r["minutes"]) <= 0 else "plays")
        tiles.append({"gameweek": int(r["gameweek"]), "kind": kind, "scored": s})
    hauls, weeks = sum(1 for t in tiles if t["kind"] == "haul"), len(tiles)
    return {"tiles": tiles, "hauls": hauls, "weeks": weeks, "in20": whole(TILES * hauls / weeks) if weeks else None}


def often_sentence(in20: int | None, lime: int | None) -> str:
    """"More often than the 7 in 20 the forecast gives now." (or "Less often than", "The same as")."""
    if in20 is None or lime is None:
        return ""
    if in20 > lime:
        return f"More often than the {lime} in {TILES} the forecast gives now."
    if in20 < lime:
        return f"Less often than the {lime} in {TILES} the forecast gives now."
    return f"The same as the {lime} in {TILES} the forecast gives now."


def twenty(data, pid: int, so: dict | None) -> dict | None:
    """20 matches like this one (picture 15). One set per match of the next gameweek (a double: two): the 20 tiles
    (step 11c's outcome dots: doesn't play, plays and scores under 6, hauls 6+), the three counts, floor, middle
    outcome and ceiling with the sentence; then THIS SEASON SO FAR. None: an unknown player."""
    p = V.info(data, pid)
    if p is None:
        return None
    season = V.season_part(so, pid)
    hidden = bool(selectable.hidden(pd.DataFrame([p])).iloc[0])
    matches = []
    if not hidden and data.made_for is not None:
        m = V.matches_like_this(data, pid, season)
        rows = V.gameweek_rows(data, pid, data.made_for)
        for x, (_, r) in zip(m["matches"], rows.iterrows()):
            words = WL.fixture_words(data, pid, data.made_for) if len(rows) == 1 else (
                f"{'v' if int(r['home']) == 1 else 'at'} {V.short_names(data).get(int(r['opponent_team_id']), '?')}")
            has = x["low"] is not None
            scale = range_scale([x["xpts"]] + ([x["low"], x["middle"], x["high"]] if has else []))
            matches.append({"fixture": words, "xpts": x["xpts"], "dots": x["dots"], "low": x["low"],
                            "middle": x["middle"], "high": x["high"], "scale": scale,
                            "why": middle_sentence(x["xpts"], x["middle"]) if has else ""})
    st = season_tiles(season)
    first = next((x["dots"]["lime"] for x in matches if x["dots"] is not None), None)
    return {"player_id": int(pid), "name": str(p.get("name", pid)), "gameweek": data.made_for, "hidden": hidden,
            "news": V.flag(p.get("status"), p.get("chance_next"), p.get("news"))[1] if hidden else "",
            "matches": matches, "season": st, "loading": so is None,
            "often": often_sentence(st["in20"], first) if st else ""}


def dot_words(d: dict) -> str:
    return (f"In {TILES} matches: {d['hollow']} without playing, {d['grey']} playing and under {V.HAUL} points, "
            f"{d['lime']} with {V.HAUL} or more.")


# ---------- Advanced: How the points build up ----------

def season_row(parts: dict | None, pid: int) -> dict | None:
    """Step 11.1a's season figures for one player: each part's sum ÷ the weeks counted (parts.season's weeks), `other`
    the same way, the total a week (FPL's total ÷ weeks), and the gameweeks counted. None: no row (no match yet)."""
    if parts is None:
        return None
    s = parts["season"]
    row = s[s["player_id"] == int(pid)]
    if row.empty or int(row["weeks"].iloc[0]) == 0:
        return None
    r = row.iloc[0]
    weeks = int(r["weeks"])
    part_sums = {name: int(r[name]) for _, name, _, _, _ in PARTS}
    other = int(r["other"])
    total = int(r["total"]) if pd.notna(r["total"]) else sum(part_sums.values()) + other
    t = parts["table"]
    gws = sorted(int(g) for g in t.loc[t["player_id"] == int(pid), "gameweek"])
    return {"weeks": weeks, "sums": part_sums, "per_week": {k: v / weeks for k, v in part_sums.items()},
            "other_sum": other, "other": other / weeks, "total_sum": total, "total": total / weeks,
            "gameweeks": gws}


def build_scale(values) -> float:
    """The waterfall's top: 0-8, raised in steps of 4 above the highest point a bar reaches."""
    top = max([0.0] + [float(v) for v in values])
    return float(max(BUILD_TOP, math.ceil(top / BUILD_STEP) * BUILD_STEP))


def build_up(data, pid: int, parts: dict | None, parts_loading: bool = False) -> dict | None:
    """How the points build up (picture 16): next match's parts (step 5's waterfall, step 3d's columns; a double: both
    matches summed), each bar starting where the last ended, and step 11.1a's season figure per part at the right
    with ▲ (more) or ▼ (less). A part at 0 both ways is left out; `other` is its own row when it is not 0 (F47).
    Then IN ONE LINE (gained: playing, attack, defence, bonus; points lost left out) and the biggest gap. Then step
    5's fixture and form factors and the two-method sentence (step 11c's card, kept). None: no match next gameweek."""
    gw = data.made_for
    rows = V.gameweek_rows(data, pid, gw)
    if rows.empty:
        return None
    season = season_row(parts, pid)
    total = float(rows["xpts"].sum())
    steps, at = [], 0.0
    for col, name, label, colour, group in PARTS:
        v = float(rows[col].sum()) if col in rows else 0.0
        s = season["per_week"][name] if season else None
        if round(v, 2) == 0 and (s is None or round(s, 2) == 0):
            continue
        steps.append({"part": label, "name": name, "points": v, "start": at, "end": at + v, "colour": colour,
                      "group": group, "season": s, "way": way(s, v)})
        at += v
    if season and round(season["other"], 2) != 0:
        steps.append({"part": "Other", "name": "other", "points": 0.0, "start": at, "end": at, "colour": "other",
                      "group": None, "season": season["other"], "way": way(season["other"], 0.0)})
    top = build_scale([x for s in steps for x in (s["start"], s["end"])] + [total])
    nxt = {g: 0.0 for g in GROUPS}
    sea = {g: 0.0 for g in GROUPS} if season else None
    for col, name, _, _, group in PARTS:
        if group is None:
            continue
        nxt[group] += float(rows[col].sum()) if col in rows else 0.0
        if season:
            sea[group] += season["per_week"][name]
    lost_next = float(rows["pts_deductions"].sum()) if "pts_deductions" in rows else 0.0
    one = {"next": nxt, "season": sea, "next_gained": sum(nxt.values()),
           "season_gained": sum(sea.values()) if sea else None, "lost_next": lost_next,
           "lost_season": season["per_week"]["points_lost"] if season else None}
    b = V.build_up(data, pid)  # step 5's factors and the two-method sentence (step 11c's numbers)
    return {"gameweek": gw, "fixtures": WL.fixture_words(data, pid, gw), "matches": len(rows), "total": total,
            "steps": steps, "top": top, "season": season, "season_total": season["total"] if season else None,
            "total_way": way(season["total"], total) if season else None, "one": one,
            "gap": biggest_gap(one), "small": small_line(one, season),
            "parts_loading": parts_loading and season is None,
            "fixture_factor": b["fixture_factor"], "form_factor": b["form_factor"], "form_since": b["form_since"],
            "factor_fixtures": b["fixtures"], "method": V.method_sentence(b)}


def build_screen(data, pid: int, parts: dict | None, parts_loading: bool = False) -> dict | None:
    """How the points build up for one player: his name, FPL's hidden rule (no forecast), the gameweek, and build_up
    (None: no match next gameweek, or no gameweek left). None: an unknown player."""
    p = V.info(data, pid)
    if p is None:
        return None
    hidden = bool(selectable.hidden(pd.DataFrame([p])).iloc[0])
    b = None if hidden or data.made_for is None else build_up(data, pid, parts, parts_loading)
    return {"player_id": int(pid), "name": str(p.get("name", pid)), "gameweek": data.made_for, "hidden": hidden,
            "news": V.flag(p.get("status"), p.get("chance_next"), p.get("news"))[1] if hidden else "", "build": b}


def way(season: float | None, forecast: float) -> str:
    """▲ ("up", good) when the season figure is more than next match's, ▼ ("down", bad) when less, "" when equal at
    2 decimals or when there is no season figure."""
    if season is None or round(season, 2) == round(forecast, 2):
        return ""
    return "up" if season > forecast else "down"


def biggest_gap(one: dict) -> str:
    """"Biggest gap: attack, 3.38 a week this season against 2.23 expected next match." """
    if one["season"] is None:
        return "No week this season yet: only next match shows."
    gaps = [(abs(round(one["season"][g], 2) - round(one["next"][g], 2)), -i, g) for i, g in enumerate(GROUPS)]
    size, _, g = max(gaps)
    if size == 0:
        return "Next match and a week this season are the same in every part, to 2 decimals."
    return (f"Biggest gap: {GROUP_WORDS[g]}, {points(one['season'][g], 2)} a week this season against "
            f"{points(one['next'][g], 2)} expected next match.")


def small_line(one: dict, season: dict | None) -> str:
    """Points lost both ways, what attack, defence and season mean; `other` when it is not 0 (F47)."""
    lost = (f"Points lost: {points(one['lost_next'], 2)} next match"
            + (f", {points(one['lost_season'], 2)} a week this season." if season else "."))
    text = lost + " Attack: goals and assists. Defence: clean sheets, saves, defending."
    if season:
        gws = season["gameweeks"]
        when = f"GW{gws[0]} to GW{gws[-1]}" if gws and gws[-1] != gws[0] else (f"GW{gws[0]}" if gws else "")
        text += f" Season: FPL's final points, {when}, per week with a match ({_plural(season['weeks'], 'week')})."
        if round(season["other"], 2) != 0:
            text += f" Other: {points(season['other'], 2)} a week, from an FPL item the app does not know yet."
    return text


# ---------- Advanced: Minutes ----------

def minute_buckets(r: pd.Series) -> dict:
    """One match: the four bucket chances (step 3b) and his points if he plays that long (step 3d; 0 when he does not
    play); chance × points, added up, is the match's expected points."""
    buckets = [{"bucket": w, "kind": k, "chance": float(r[c]), "points": float(r[p]) if p else 0.0}
               for c, w, p, k in BUCKETS]
    return {"buckets": buckets, "chance60": float(r["p_60_89"]) + float(r["p_90"]),
            "chance_play": 1.0 - float(r["p_0"]), "sum": sum(b["chance"] * b["points"] for b in buckets),
            "xpts": float(r["xpts"])}


def season_minutes(parts: dict | None, pid: int) -> dict | None:
    """THIS SEASON: one bar per gameweek with a match (step 2's minutes; a double: the minutes per match), its bucket,
    the four counts, and 60+ in N of M weeks. None while step 11.1a's read loads."""
    if parts is None:
        return None
    t = parts["table"]
    t = t[t["player_id"] == int(pid)][["gameweek", "fixtures"]]
    m = parts["minutes"]
    m = m[m["player_id"] == int(pid)][["gameweek", "minutes"]]
    rows = t.merge(m, on="gameweek", how="left").sort_values("gameweek")
    bars = []
    for _, r in rows.iterrows():
        n = int(r["fixtures"])
        if n <= 0:  # FPL gave him points with no match: not a week of minutes
            continue
        mins = float(r["minutes"]) if pd.notna(r["minutes"]) else 0.0
        per = mins / n
        kind = "f90" if per >= 90 else "f60" if per >= 60 else "u60" if per > 0 else "no"
        bars.append({"gameweek": int(r["gameweek"]), "minutes": mins, "matches": n, "per_match": per, "kind": kind})
    counts = {k: sum(1 for b in bars if b["kind"] == k) for k, _ in SEASON_BUCKETS}
    sixty = counts["f90"] + counts["f60"]
    return {"bars": bars, "counts": counts, "sixty": sixty, "weeks": len(bars),
            "first": bars[0]["gameweek"] if bars else None, "last": bars[-1]["gameweek"] if bars else None}


def minutes_sentence(s: dict, chance60: float | None) -> str:
    """"Played 60+ in 13 of 13 weeks (100%). The model gives 88% for the next match." """
    if not s["weeks"]:
        text = "No week with a match this season yet."
    else:
        text = (f"Played 60+ in {s['sixty']} of {_plural(s['weeks'], 'week')} "
                f"({whole(100 * s['sixty'] / s['weeks'])}%).")
    if chance60 is not None:
        text += f" The model gives {whole(100 * chance60)}% for the next match."
    return text


def minutes_screen(data, pid: int, parts: dict | None) -> dict | None:
    """Minutes (picture 17): per match of the next gameweek the chance of 60+ and its word (lean decision 7), the
    four buckets with chance and points if so, chance × points added up (= his expected points), his expected minutes
    (step 3b); then THIS SEASON from step 2's minutes. None: an unknown player."""
    p = V.info(data, pid)
    if p is None:
        return None
    hidden = bool(selectable.hidden(pd.DataFrame([p])).iloc[0])
    gw = data.made_for
    matches = []
    if not hidden and gw is not None:
        rows = V.gameweek_rows(data, pid, gw)
        short = V.short_names(data)
        for _, r in rows.iterrows():
            words = WL.fixture_words(data, pid, gw) if len(rows) == 1 else (
                f"{'v' if int(r['home']) == 1 else 'at'} {short.get(int(r['opponent_team_id']), '?')}")
            b = minute_buckets(r)
            matches.append({**b, "fixture": words, "word": minutes_word(b["chance60"], b["chance_play"])})
    m = data.minutes[(data.minutes["player_id"] == pid) & (data.minutes["gameweek"] == gw)] if gw is not None else None
    expected = float(m["expected_minutes"].iloc[0]) if m is not None and len(m) else None
    s = season_minutes(parts, pid)
    chance60 = matches[0]["chance60"] if matches else None
    return {"player_id": int(pid), "name": str(p.get("name", pid)), "gameweek": gw, "hidden": hidden,
            "news": V.flag(p.get("status"), p.get("chance_next"), p.get("news"))[1] if hidden else "",
            "matches": matches, "expected_minutes": expected, "season": s,
            "sentence": minutes_sentence(s, chance60) if s is not None else "",
            "loading": parts is None}
