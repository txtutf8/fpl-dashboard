"""Step 11.1f: the numbers and words of Players (lean) and of its three Advanced screens: Points per extra £m, Hot and
cold and Price tonight. Plain tables in, plain dicts and words out (no Streamlit, no HTML here; players_lean_render.py
draws them).

The design: docs/design.md, "Screen: Players (lean)", "Advanced: Points per extra £m", "Advanced: Hot and cold",
"Advanced: Price tonight", lean decisions 3, 5 and 10. The step file: docs/steps/step-11.1f-players-lean.md.
Pictures 05, 18, 19 and 20 in docs/design/lean-electric/.
Every number keeps its source, so the lean screens show the numbers of steps 11e, 11.1c and 1.9 for the same tables
(tests/app/test_app_players_lean.py checks it):
- the list, the cards and the value: step 5's projections table (projections_view.table: step 3d's value, points to
  GW38, owned, step 1.9's price marks and FPL's forecast for tonight, the 6 heat cells);
- Next 6: the sum of the 6 heat cells (a blank gameweek counts 0, a double counts both matches);
- lean decision 5: a player counts in the value ranking only when he costs £0.5m or more above the replacement
  (players_view.counted). Step 3d's number does not change; under the gap it shows muted and ranks last;
- Hot and cold: step 11a's expected so far (scored, expected, vs model, minutes) and the regular starters' average gap;
  the club sentence is Record's rule (record_lean.club_line, lean decision 7);
- Price tonight: FPL's own figures from the newest hour file (step 2's prices: projected_percent_0/1/2, locked,
  calibrating) and step 1.9's score (src.fpl.record.prices), moved here from Record's row (lean decision 10).
"""

from __future__ import annotations

import math

import pandas as pd

from src.fpl import load
from src.fpl.record.so_far import BACKTEST, REBUILT, SAVED, STARTER_MINUTES

from . import player_lean as PL
from . import player_view as PLV
from . import players_view as PSV
from . import projections_view as PV
from . import record_lean as RL
from . import selectable
from . import times
from .week_lean import initials
from .week_view import flag_tag

POSITIONS = PV.POSITIONS  # GK · DEF · MID · FWD: no "All" (lean decision 3)
DEFAULT_POSITION = "MID"  # the largest group
SORTS = ("Next 6", "Pts per extra £m", "To GW38", "Owned", "Price change")  # lean decision 3
DEFAULT_SORT = "Next 6"
SORT_WORDS = {"Next 6": "next 6", "Pts per extra £m": "pts per extra £m", "To GW38": "to GW38", "Owned": "owned",
              "Price change": "price change"}  # "Sort: next 6 ▾"
UNITS = {"Next 6": "pts next 6", "Pts per extra £m": "pts per £m", "To GW38": "pts to GW38", "Owned": "owned",
         "Price change": "tonight"}  # the unit next to the sort's number on a card
CARDS = PSV.BEST  # BEST VALUE: the position's 4 best values (the value map's lime lines)
PAGE_ROWS = 20  # the list: 20 rows, then "Show 20 more"
TOP = 6  # Points per extra £m: BEST VALUE, the list's top 6
PREMIUMS = 3  # ... and the 3 highest-priced players of the position
LEAGUE = 5  # Hot and cold: the 5 furthest ahead and behind; Price tonight: the 5 surest falls
NIGHTS = 3  # FPL forecasts tonight and the next two nights
GAUGE = 160.0  # Price tonight: the gauge runs from −160% to +160% (dashed at ±100%)
OLD_FILE = pd.Timedelta(hours=3)  # a price file older than this gets the amber note (risk R16)
PRICE_NIGHTS = 7  # HOW GOOD IS FPL'S FORECAST: the newest nights, one line each (step 1.9's list on Record)
GAP_WORDS = "less than £0.5m above"  # decision 5: the row's reason
NO_ID = "Add your team ID to see your players and this week's call."
NO_MATCHES = "no matches yet"  # Hot and cold: a player with no row in step 11a's table (F53)
LOADING = "loading"
GOOD, BAD, LOOK, MUTED, PLAIN = "good", "bad", "look", "muted", "plain"

# The lines under each Advanced screen's title that need no data (the others come from the data).
MEANS = ("A gap far past {avg} is either something the model misses, or luck. Goals above their xG are mostly luck: in "
         "past seasons only about 1% of a first-half gap carried on into the second half.")
PRICE_LINE = ("FPL's own forecast. A player's price changes when he reaches 100%. Prices change once a night, at "
              "{clock}.")
PRICE_NOTE = ("Each night: FPL's last hour file before 00:00 UK time forecast a rise (100% or more) or a fall (−100% or "
              "less). The real change: the price 3 hours or more after midnight. Happened: forecast changes that came "
              "true. Foreseen: real changes that FPL forecast. Locked players have no forecast change.")

points, signed, whole = PLV.points, PLV.signed, PLV.whole


def _plural(n: int, one: str, many: str | None = None) -> str:
    return f"{n} {one if n == 1 else (many or one + 's')}"


def price_text(x) -> str:
    """£6.9m (FPL's own form). "–" for no price."""
    return "–" if x is None or pd.isna(x) else f"£{float(x):.1f}m"


def percent(x) -> str:
    """FPL's forecast as a whole percentage with its sign: "+79%", "−246%", "0%". "–" for none."""
    if x is None or pd.isna(x):
        return "–"
    return f"{signed(float(x), 0)}%"


def _names(data) -> pd.DataFrame:
    p = data.players.dropna(subset=["player_id"]).drop_duplicates("player_id", keep="last")
    return p.assign(player_id=p["player_id"].astype("int64")).set_index("player_id")


# ---------- 1. the list and the sorts ----------

def table(data, position: str = DEFAULT_POSITION, show_hidden: bool = False, sort: str = DEFAULT_SORT, now=None,
          mine=()) -> pd.DataFrame:
    """The position's players: step 5's table (projections_view.table, its numbers unchanged) with
    - next6: the sum of his 6 heat cells (step 11e's cells; a blank gameweek 0, a double both matches);
    - counted: lean decision 5 (£0.5m or more above the replacement; never for a player FPL hides);
    - flag (step 11d's amber tag), yours (in your 15), and the replacement's name (for the row's reason);
    in the order of the sort (sort_rows)."""
    position = position if position in POSITIONS else DEFAULT_POSITION
    t = PV.table(data, position, "", show_hidden, "To GW38", now)
    gws = PV.shown_gameweeks(data)
    cells = [f"gw_{g}_pts" for g in gws]
    t["next6"] = t[cells].astype("float64").fillna(0.0).sum(axis=1) if cells and len(t) else 0.0
    t["next6"] = t["next6"].astype("float64")
    repl = PSV.replacement(data, position)
    t["counted"] = [bool(not hidden and repl is not None and PSV.counted(price, repl["price"]))
                    for price, hidden in zip(t["price"], t["hidden"])]
    t["replacement"] = repl["name"] if repl is not None else ""
    info = _names(data)
    t["flag"] = ["" if hidden or pid not in info.index else flag_tag(info.loc[pid])
                 for pid, hidden in zip(t["player_id"], t["hidden"])]
    mine = {int(x) for x in (mine or ())}
    t["yours"] = [int(pid) in mine for pid in t["player_id"]]
    return sort_rows(t, sort)


def sort_rows(t: pd.DataFrame, sort: str) -> pd.DataFrame:
    """The sort, highest first; no number last; ties by points to GW38, then ID. "Pts per extra £m" (lean decision 5):
    the counted players first, then the players under £0.5m above the replacement, then no value."""
    sort = sort if sort in SORTS else DEFAULT_SORT
    if t.empty:
        return t.reset_index(drop=True)
    if sort == "Pts per extra £m":
        group = [0 if c and pd.notna(v) else (1 if pd.notna(v) else 2) for c, v in zip(t["counted"], t["value"])]
        t = t.assign(_group=group).sort_values(["_group", "value", "to_gw38", "player_id"],
                                               ascending=[True, False, False, True], na_position="last")
        return t.drop(columns="_group").reset_index(drop=True)
    key = {"Next 6": "next6", "To GW38": "to_gw38", "Owned": "owned", "Price change": "price_change"}[sort]
    by = [key] + (["to_gw38"] if key != "to_gw38" else []) + ["player_id"]
    return t.sort_values(by, ascending=[False] * (len(by) - 1) + [True], na_position="last").reset_index(drop=True)


def number(r, sort: str) -> dict:
    """The sort's number for one row: {"text", "unit", "tone", "why"}. Points per extra £m keeps step 3d's text
    ("Below floor" in bad); under £0.5m above the replacement it is muted with the reason (lean decision 5)."""
    unit = UNITS.get(sort, UNITS[DEFAULT_SORT])
    if sort == "Pts per extra £m":
        kind = r["value_kind"]
        if kind == "floor":
            return {"text": r["value_text"], "unit": "", "tone": BAD, "why": ""}
        if kind == "none":
            return {"text": "–", "unit": unit, "tone": MUTED, "why": ""}
        if not r["counted"]:
            return {"text": r["value_text"], "unit": unit, "tone": MUTED,
                    "why": f"{GAP_WORDS} {r['replacement']}" if r["replacement"] else ""}
        return {"text": r["value_text"], "unit": unit, "tone": PLAIN, "why": ""}
    if sort == "To GW38":
        return {"text": points(r["to_gw38"]), "unit": unit, "tone": PLAIN, "why": ""}
    if sort == "Owned":
        text = r["owned_text"]
        return {"text": text, "unit": unit if text != "–" else "", "tone": PLAIN if text != "–" else MUTED, "why": ""}
    if sort == "Price change":
        x = r["price_change"]
        tone = GOOD if pd.notna(x) and x >= load.RISE_AT else BAD if pd.notna(x) and x <= load.FALL_AT else PLAIN
        return {"text": percent(x), "unit": unit if pd.notna(x) else "", "tone": tone if pd.notna(x) else MUTED,
                "why": ""}
    return {"text": points(r["next6"]), "unit": unit, "tone": PLAIN, "why": ""}


def tags(r) -> list[tuple[str, str]]:
    """The row's tags, (kind, words): the FPL flag (look here), yours, step 1.9's price mark ("▲ tonight")."""
    out = []
    if r["flag"]:
        out.append(("flag", r["flag"]))
    if r["yours"]:
        out.append(("yours", "yours"))
    mark = PV.PRICE_MARKS.get(r["price_mark"] or "", "")
    if mark:
        out.append(("locked" if r["price_mark"] == "locked" else "price", mark))
    return out


def rows(t: pd.DataFrame, sort: str, shown: int = PAGE_ROWS) -> list[dict]:
    """The lighter list (lean decision 3): one line per player, the first `shown` rows. Each: player_id, name, tags,
    the line ("BOU · £6.9m"; a player FPL hides: "Hidden by FPL" and his news), the sort's number."""
    out = []
    for _, r in t.head(shown).iterrows():
        line = f"{r['club']} · {price_text(r['price'])}"
        if r["hidden"]:
            line = "Hidden by FPL" + (f": {r['news']}" if r["news"] else "")
        out.append({"player_id": int(r["player_id"]), "name": str(r["name"]), "tags": tags(r), "line": line,
                    "hidden": bool(r["hidden"]), "number": number(r, sort)})
    return out


def best(data, position: str, t: pd.DataFrame | None = None) -> pd.DataFrame:
    """The position's best values (lean decision 5; the value map's lime lines), in the value's order."""
    repl = PSV.replacement(data, position)
    t = table(data, position) if t is None else t
    rid = repl["player_id"] if repl is not None else None
    return PSV.best_values(t[~t["hidden"].astype(bool) & (t["player_id"] != rid)], repl)


def cards(data, position: str, sort: str = DEFAULT_SORT, now=None, mine=()) -> dict:
    """BEST VALUE: the position's 4 best values as cards, in the sort's order (picture 05). Each: initials, the chip
    (the flag, else "yours"), the name, "BOU · £6.9m", the sort's number and unit. Fewer than 4: a line says how many
    count. {"cards", "line", "sort"}."""
    t = table(data, position, False, sort, now, mine)
    ids = set(best(data, position, t)["player_id"].astype(int))
    repl = PSV.replacement(data, position)
    out = []
    for _, r in t[t["player_id"].isin(ids)].iterrows():
        chip = (("flag", r["flag"]) if r["flag"] else ("yours", "yours") if r["yours"] else None)
        out.append({"player_id": int(r["player_id"]), "initials": initials(str(r["name"])), "name": str(r["name"]),
                    "line": f"{r['club']} · {price_text(r['price'])}", "chip": chip, "number": number(r, sort)})
    word = PLV.POSITION_WORDS[position if position in POSITIONS else DEFAULT_POSITION]
    line = ""
    if len(out) < CARDS:
        if repl is None:
            line = f"No {word[0]} has a replacement yet, so no value is ranked."
        elif not out:
            line = f"No {word[0]} costs £0.5m or more above {repl['name']} and scores more than him."
        else:
            line = (f"Only {_plural(len(out), word[0], word[1])} {'costs' if len(out) == 1 else 'cost'} £0.5m or more "
                    f"above {repl['name']} and {'scores' if len(out) == 1 else 'score'} more than him.")
    return {"cards": out, "line": line, "sort": sort}


def map_label(data) -> str:
    """"points GW14–38" at the right of VALUE MAP."""
    return f"points GW{data.made_for}–38" if data.made_for is not None else ""


# ---------- 2. Advanced: Points per extra £m ----------

def value_row(r, repl: dict, scale: float, mine=()) -> dict:
    """One row of picture 18: initials, name, "MCI · £5.7m", the chip, the value (step 3d's text) and its bar's share,
    "+24.6 points for +£0.8m" (his points and price above the replacement), "with captain" when step 3d gives it."""
    chip = ("flag", r["flag"]) if r["flag"] else ("yours", "yours") if int(r["player_id"]) in mine else None
    gain = float(r["to_gw38"]) - float(repl["points"])
    gap = float(r["price"]) - float(repl["price"])
    v = r["value"]
    share = max(0.0, min(1.0, float(v) / scale)) if pd.notna(v) and scale > 0 else 0.0
    return {"player_id": int(r["player_id"]), "initials": initials(str(r["name"])), "name": str(r["name"]),
            "line": f"{r['club']} · {price_text(r['price'])}", "chip": chip, "value": r["value_text"],
            "number": None if pd.isna(v) else float(v), "share": share, "tone": BAD if r["value_kind"] == "floor"
            else (PLAIN if r["counted"] else MUTED),
            "gain": f"{signed(gain, 1)} points for {'+' if gap >= 0 else '−'}£{abs(gap):.1f}m",
            "captain": r["captain_text"], "points": float(r["to_gw38"]), "price": float(r["price"]),
            "extra_points": gain, "extra_price": gap}


def nice_top(values, step: float = 5.0) -> float:
    """The bars' scale: the largest value, up to a whole step (at least one step)."""
    v = [float(x) for x in values if x is not None and pd.notna(x) and x > 0]
    return max(step, math.ceil(max(v) / step) * step) if v else step


def value_screen(data, position: str, mine=()) -> dict:
    """Points per extra £m (picture 18) for one position: the frame's line, BEST VALUE (the top 6 counted values: the
    sort "Pts per extra £m"), PREMIUMS (the 3 highest-priced players), one sentence, HOW IT IS WORKED OUT for the
    first row, the small line. A player under £0.5m above the replacement is not ranked (lean decision 5)."""
    position = position if position in POSITIONS else DEFAULT_POSITION
    word = PLV.POSITION_WORDS[position]
    repl = PSV.replacement(data, position)
    out = {"position": position, "best": [], "premiums": [], "sentence": "", "worked": None, "small": "",
           "line": "", "empty": ""}
    if repl is None:
        out["line"] = f"Each {word[0]} against the cheapest good one. How many extra points does each extra £m buy?"
        out["empty"] = f"No {word[0]} has a replacement yet, so no value is worked out."
        return out
    out["line"] = (f"Each {word[0]} against the cheapest good one, {repl['name']}: {price_text(repl['price'])}, "
                   f"{points(repl['points'])} points to GW38. How many extra points does each extra £m buy?")
    mine = {int(x) for x in (mine or ())}
    t = table(data, position, False, "Pts per extra £m", None, mine)
    pick = t[t["player_id"] != repl["player_id"]] if repl["player_id"] is not None else t
    top = PSV.best_values(pick, repl, TOP)
    prem = pick.sort_values(["price", "to_gw38", "player_id"], ascending=[False, False, True]).head(PREMIUMS)
    scale = nice_top(list(top["value"]) + list(prem["value"]))
    out["best"] = [value_row(r, repl, scale, mine) for _, r in top.iterrows()]
    out["premiums"] = [value_row(r, repl, scale, mine) for _, r in prem.iterrows()]
    out["scale"] = scale
    out["sentence"] = value_sentence(out["best"], pick, repl)
    if out["best"]:
        b = out["best"][0]
        out["worked"] = {"name": b["name"], "points": b["points"], "replacement": repl["name"],
                         "replacement_points": float(repl["points"]), "extra_points": b["extra_points"],
                         "price": b["price"], "replacement_price": float(repl["price"]), "extra_price": b["extra_price"],
                         "value": b["value"]}
    else:
        out["empty"] = f"No {word[0]} costs £0.5m or more above {repl['name']} and scores more than him."
    not_ranked = int(((~t["counted"]) & t["value"].notna() & (t["player_id"] != repl["player_id"])).sum())
    out["small"] = ("Points to GW38 from the model's projections, made with the newest data. "
                    f"{repl['name'][:1].upper()}{repl['name'][1:]} is the best regular starter in the cheapest price "
                    "band."
                    + (f" Not ranked: {_plural(not_ranked, word[0], word[1])} {GAP_WORDS} {repl['name']}: a small "
                       "price gap makes the number huge." if not_ranked else ""))
    return out


def value_sentence(best_rows: list[dict], pick: pd.DataFrame, repl: dict) -> str:
    """Who adds the most points of all (the position's players you can pick, against the replacement), and what each
    extra £m buys: "B.Fernandes adds the most points of all (+51.1), but each extra £m buys only 7.6. Ndiaye's extra £m
    buys 30.8." (picture 18). Ties: the lower ID."""
    if not best_rows or pick.empty:
        return ""
    most = pick.sort_values(["to_gw38", "player_id"], ascending=[False, True]).iloc[0]
    gain = signed(float(most["to_gw38"]) - float(repl["points"]), 1)
    first = best_rows[0]
    if int(most["player_id"]) == first["player_id"]:
        return f"{most['name']} adds the most points of all ({gain}) and buys the most per extra £m ({first['value']})."
    buys = (f"each extra £m buys only {most['value_text']}" if most["value_kind"] == "value"
            else f"his value is {most['value_text'].lower()}")
    return f"{most['name']} adds the most points of all ({gain}), but {buys}. {first['name']}'s extra £m buys {first['value']}."


# ---------- 3. Advanced: Hot and cold ----------

def gw_span(a: int, b: int) -> str:
    return f"GW{a}" if a == b else f"GW{a} to GW{b}"


def source_line(so: dict, call: bool) -> str:
    """Risk R4: what expected so far is, in the small line ("Expected so far: the model's back-test for GW1 to GW12,
    plus the forecasts saved from GW13."). Rebuilt and left-out gameweeks are named. Then what scored, buy and sell
    are."""
    s = so["summary"].iloc[0]
    first, live_from = int(s["first_gameweek"]), int(s["live_from"])
    if live_from > first:
        text = (f"Expected so far: the model's back-test for {gw_span(first, live_from - 1)}, plus the forecasts saved "
                f"from GW{live_from}.")
    else:
        text = f"Expected so far: the forecasts saved from GW{live_from}."
    w = so["weeks"]
    rebuilt = sorted({int(g) for g in w.loc[w["source"] == REBUILT, "gameweek"]})
    if rebuilt:
        text += f" {', '.join(f'GW{g}' for g in rebuilt)}: made again after the deadline (rebuilt)."
    left = RL.left_out(s)
    if left:
        text += f" Left out on both sides: {', '.join(f'GW{g}' for g in left)}, with no saved or rebuilt file."
    text += " Scored: FPL's points."
    if call:
        text += " \"Buy\" and \"sell\": this week's call."
    return text


def _gap_row(pid: int, p: pd.DataFrame, info: pd.DataFrame, short: dict, average: float | None,
             tag: str = "") -> dict:
    """One row of a gap list. A player with no row in step 11a's table (no match in the window yet, F53): "no
    matches yet", no gap ("–", no bar), and last in the list; never "0 v 0"."""
    r = p.loc[pid] if pid in p.index else None
    i = info.loc[pid] if pid in info.index else None
    name = str(i["name"]) if i is not None else f"Player {pid}"
    pos = str(i["position"]) if i is not None and pd.notna(i["position"]) else ""
    club = short.get(int(i["team_id"]), "") if i is not None and pd.notna(i["team_id"]) else ""
    if r is None:
        return {"player_id": int(pid), "name": name, "tag": tag, "sub": " · ".join(x for x in (pos, club,
                NO_MATCHES) if x), "gap": None, "gap_text": "–", "scored": None, "expected": None, "tone": MUTED,
                "word": "Info"}
    scored, expected, gap = float(r["scored"]), float(r["expected"]), float(r["vs_model"])
    sub = " · ".join(x for x in (pos, club, f"{whole(scored)} v {whole(expected)}") if x)
    text = PSV.gap_text(gap)  # whole points, half rounds up: step 11e's list and the Player page
    return {"player_id": int(pid), "name": name, "tag": tag, "sub": sub, "gap": gap, "gap_text": text,
            "scored": scored, "expected": expected,
            "tone": GOOD if text.startswith("+") else BAD if text.startswith(PLV.MINUS) else MUTED,
            "word": PL.form_word(gap, average)}


def hot_screen(data, so: dict | None, position: str, look: dict) -> dict:
    """Hot and cold (picture 19). look: this week's call and your team (looking_at). Rows:
    - PLAYERS YOU'RE LOOKING AT: this week's sells (SELL) and buys (BUY), your 15 (YOURS), and the 4 best values of
      the position chosen on Points per extra £m; sorted by the gap. With no team ID: the best values only, and NO_ID.
    - WHOLE LEAGUE: players with 600+ minutes, the 5 furthest ahead and behind; the club sentence (Record's rule).
    The gap is step 11a's vs model; the dashed line its regular starters' average gap. One scale for both cards."""
    position = position if position in POSITIONS else DEFAULT_POSITION
    out = {"loading": so is None, "line": "", "average": None, "average_text": "", "looking": [], "call": "",
           "ahead": [], "behind": [], "clubs": "", "means": "", "small": "", "note": "", "ticks": [], "low": 0.0,
           "high": 1.0}
    if so is None:
        out["line"] = "Points scored so far against what the model expected."
        return out
    s = so["summary"].iloc[0] if len(so["summary"]) else None
    p = so["players"].astype({"player_id": "int64"}).set_index("player_id")
    info = _names(data)
    short = PLV.short_names(data)
    avg = None if s is None or pd.isna(s["starters_gap"]) else float(s["starters_gap"])
    out["average"], out["average_text"] = avg, (signed(avg, 0) if avg is not None else "")
    first, last = (int(s["first_gameweek"]), int(s["last_gameweek"])) if s is not None else (None, None)
    out["line"] = ("Points scored so far against what the model expected"
                   + (f", {gw_span(first, last)}" if first is not None else "") + "."
                   + (f" Regular starters sit about {out['average_text']}, because the model allows for being dropped."
                      if avg is not None else ""))
    tagged: dict[int, str] = {}
    for pid in look.get("sells") or ():
        tagged.setdefault(int(pid), "SELL")
    for pid in look.get("buys") or ():
        tagged.setdefault(int(pid), "BUY")
    for pid in look.get("mine") or ():
        tagged.setdefault(int(pid), "YOURS")
    for pid in best(data, position)["player_id"]:
        tagged.setdefault(int(pid), "")
    rows_ = [_gap_row(pid, p, info, short, avg, tag) for pid, tag in tagged.items()]
    out["looking"] = sorted(rows_, key=lambda r: (r["gap"] is None, -(r["gap"] or 0.0), r["player_id"]))
    out["call"] = call_sentence(out["looking"], look)
    starters = p[p["minutes"] >= STARTER_MINUTES].reset_index()
    ahead = starters.sort_values(["vs_model", "player_id"], ascending=[False, True]).head(LEAGUE)
    behind = starters.sort_values(["vs_model", "player_id"], ascending=[True, True]).head(LEAGUE)
    out["ahead"] = [_gap_row(int(pid), p, info, short, avg) for pid in ahead["player_id"]]
    out["behind"] = [_gap_row(int(pid), p, info, short, avg) for pid in behind["player_id"]]
    out["clubs"] = club_sentence(so, data)
    out["means"] = MEANS.format(avg=out["average_text"] or "the regulars' average")
    out["small"] = source_line(so, bool(look.get("buys") or look.get("sells")))
    out["note"] = NO_ID if not look.get("has_id") else look.get("problem", "")
    gaps = [r["gap"] for r in out["looking"] + out["ahead"] + out["behind"] if r["gap"] is not None] + (
        [avg] if avg is not None else [])
    out["low"], out["high"], out["ticks"] = gap_scale(gaps)
    return out


def gap_scale(gaps: list[float]) -> tuple[float, float, list[float]]:
    """Hot and cold's one scale: at least −20 to +40 (picture 19), widened in steps of 10, with 10 points of room on
    the left and 5 on the right for the numbers' ends; ticks every 20 points."""
    lo = min([-20.0] + [float(g) for g in gaps])
    hi = max([40.0] + [float(g) for g in gaps])
    low = math.floor(lo / 10) * 10 - 10
    high = math.ceil(hi / 10) * 10 + 5
    ticks = [float(v) for v in range(int(math.ceil(low / 20) * 20), int(high) + 1, 20)]
    return float(low), float(high), ticks


def club_sentence(so: dict, data) -> str:
    """Record's rule for Running hot, running cold (lean decision 7): a club with 2 or more players among the 5 regular
    starters furthest ahead (or behind) of the model; GK and DEF: its defence, MID and FWD: its attack."""
    value = RL.running_hot(so, data.players, data.teams).value
    return f"Clubs that move together: {value}." if value != "No club stands out" else "No club stands out."


def call_sentence(looking: list[dict], look: dict) -> str:
    """One sentence about this week's call: "This week's call sells Evanilson (+32, running hot) and buys Haaland
    (+25).". "Running hot" and "running cold" only by lean decision 7's rule (form_word: 10 points from the regular
    starters' average gap)."""
    state = look.get("call")
    if not look.get("has_id"):
        return ""
    if state == "loading":
        return "This week's call is being worked out: its buys and sells come next."
    if state != "ready":
        return "This week's call did not load." if state == "error" else ""
    sells, buys = list(look.get("sells") or ()), list(look.get("buys") or ())
    if not sells and not buys:
        return "This week's call makes no move."
    by = {r["player_id"]: r for r in looking}

    def named(ids):
        parts = []
        for pid in ids:
            r = by.get(int(pid))
            if r is None:
                continue
            word = {"Hot": ", running hot", "Cold": ", running cold"}.get(r["word"], "")
            parts.append(f"{r['name']} ({r['gap_text']}{word})")
        return " and ".join(parts)
    out = ([f"sells {named(sells)}"] if sells else []) + ([f"buys {named(buys)}"] if buys else [])
    return "This week's call " + ", and ".join(out) + "."


# ---------- 4. Advanced: Price tonight ----------

def night_day(next_change, k: int) -> str:
    """The UK evening of the night k after the next change (k = 0: tonight), as a calendar day "2026-12-06"."""
    t = pd.Timestamp(next_change).tz_convert(load.UK) + pd.Timedelta(days=k)
    return (t - pd.Timedelta(hours=12)).date().isoformat()


def when(r, next_change) -> dict:
    """The second line of a price row (picture 20): {"text", "tone", "night", "dir"}. FPL calibrating or no row: "no
    forecast yet". Locked past tonight: "locked". Else the first night of three at +100% or more ("▲ tonight", "▲ Sun
    night", "▲ Mon night") or at −100% or less (▼); else "no change in 3 nights"."""
    if r is None or bool(r.get("calibrating") is True) or r.get("forecast") == "calibrating":
        return {"text": "no forecast yet", "tone": MUTED, "night": None, "dir": None}
    if r.get("forecast") == "locked":
        return {"text": "locked", "tone": MUTED, "night": None, "dir": None}
    for k in range(NIGHTS):
        x = r.get(f"projected_percent_{k}")
        if x is None or pd.isna(x):
            continue
        if x >= load.RISE_AT or x <= load.FALL_AT:
            up = x >= load.RISE_AT
            day = "tonight" if k == 0 else f"{times.weekday(night_day(next_change, k))} night"
            return {"text": f"{'▲' if up else '▼'} {day}", "tone": GOOD if up else BAD, "night": k,
                    "dir": "rise" if up else "fall"}
    return {"text": f"no change in {NIGHTS} nights", "tone": MUTED, "night": None, "dir": None}


def gauge(x) -> float | None:
    """A figure on the gauge, as a % from its left end: −160% at 0, 0 at 50, +160% at 100 (clamped)."""
    if x is None or pd.isna(x):
        return None
    return 50.0 + 50.0 * max(-GAUGE, min(GAUGE, float(x))) / GAUGE


def price_row(pid: int, prices: pd.DataFrame, info: pd.DataFrame, next_change, tag: str = "") -> dict:
    """One gauge row: the name and tag, the second line, tonight's bar and the third night's dim bar, the figure."""
    r = prices.loc[pid].to_dict() if pid in prices.index else None
    i = info.loc[pid] if pid in info.index else None
    w = when(r, next_change)
    numbered = r is not None and w["text"] not in ("no forecast yet", "locked")
    x0 = r.get("projected_percent_0") if numbered else None
    x2 = r.get("projected_percent_2") if numbered else None
    tone = (GOOD if x0 is not None and pd.notna(x0) and x0 >= load.RISE_AT else
            BAD if x0 is not None and pd.notna(x0) and x0 <= load.FALL_AT else PLAIN)
    return {"player_id": int(pid), "name": str(i["name"]) if i is not None else f"Player {pid}", "tag": tag,
            "when": w, "figure": percent(x0) if numbered else "–", "tone": tone if numbered else PLAIN,
            "tonight": gauge(x0) if numbered else None, "later": gauge(x2) if numbered else None,
            "x0": None if x0 is None or pd.isna(x0) else float(x0)}


def buy_sentence(r: dict, next_change, deadline, gameweek: int | None) -> str:
    """One sentence about a buy's price: "Haaland is 79% of the way. At this pace he rises in 3 nights, after the GW14
    deadline." (before or after: the night's change against the deadline)."""
    w, name = r["when"], r["name"]
    if w["text"] == "no forecast yet":
        return f"FPL has no forecast for {name} yet."
    if w["text"] == "locked":
        return f"{name}'s price is locked tonight."
    x = r["x0"]
    if x is None:
        lead = f"{name} has no figure tonight."
    elif abs(x) >= 100:
        lead = f"{name} is at {percent(x)}."
    else:
        lead = f"{name} is {whole(abs(x))}% of the way{' to a fall' if x < 0 else ''}."
    if w["night"] is None:
        return f"{lead} At this pace his price does not change in {NIGHTS} nights."
    nights = w["night"] + 1
    change = pd.Timestamp(next_change) + pd.Timedelta(days=w["night"])
    verb = "rises" if w["dir"] == "rise" else "falls"
    at = "tonight" if nights == 1 else f"in {nights} nights"
    side = ""
    if deadline is not None and gameweek is not None:
        side = f", {'before' if change < pd.Timestamp(deadline) else 'after'} the GW{gameweek} deadline"
    return f"{lead} At this pace he {verb} {at}{side}."


def price_screen(data, now, look: dict, score=None) -> dict:
    """Price tonight (picture 20): the line with the night's time in the reader's zone; R16's amber note when the
    newest file is older than 3 hours, or from before the last price change; THIS WEEK'S MOVES and a sentence per buy;
    YOUR SQUAD (only a change due in 3 nights) and the line of the rest; WHOLE LEAGUE TONIGHT (every rise, the 5
    surest falls; players you can pick); HOW GOOD IS FPL'S FORECAST (step 1.9's score)."""
    now = pd.Timestamp.now(tz="UTC") if now is None else pd.Timestamp(now)
    now = now.tz_localize("UTC") if now.tzinfo is None else now.tz_convert("UTC")
    p = getattr(data, "prices", None)
    out = {"empty": "", "note": "", "rows_hidden": False, "moves": [], "buys_text": [], "squad": [], "squad_line": "",
           "league_rise": [], "league_fall": [], "league_count": "", "score": score_view(score), "small": "",
           "no_id": "" if look.get("has_id") else NO_ID, "moves_note": ""}
    nxt = load.next_price_change(now)
    if p is None or p.empty:
        out["line"] = PRICE_LINE.format(clock=times.clock(nxt))
        out["empty"] = "No price file yet: FPL's forecast comes with the collector's next hour file."
        return out
    current = PV.prices_current(data, now)
    newest = p[p["hour"] == p["hour"].max()]
    saved = newest["saved_at"].max()
    tonight = newest["next_change"].max() if current else nxt
    out["line"] = PRICE_LINE.format(clock=times.clock(tonight))
    if not current:
        out["note"] = (f"FPL's newest price file, saved {times.day_clock(saved)}, is from before the last price "
                       "change. The rows wait for a newer file.")
        out["rows_hidden"] = True
    elif now - saved > OLD_FILE:
        hours = int((now - saved) / pd.Timedelta(hours=1))
        out["note"] = (f"FPL's newest price file was saved {times.day_clock(saved)}, {hours} hours ago. The figures "
                       "are its last ones: some hour files are missing.")
    prices = newest.dropna(subset=["player_id"]).drop_duplicates("player_id", keep="last")
    prices = prices.assign(player_id=prices["player_id"].astype("int64")).set_index("player_id")
    info = _names(data)
    calibrating = int(prices["forecast"].eq("calibrating").sum())
    locked = int(prices["forecast"].eq("locked").sum())
    out["small"] = (f"Forecast saved {times.day_clock(saved)}. {_plural(locked, 'player')} "
                    f"{'is' if locked == 1 else 'are'} locked and {calibrating} "
                    f"{'is' if calibrating == 1 else 'are'} waiting for a new forecast: no number for them.")
    if out["rows_hidden"]:
        return out
    if look.get("has_id"):
        sells, buys = [int(x) for x in look.get("sells") or ()], [int(x) for x in look.get("buys") or ()]
        out["moves"] = ([price_row(i, prices, info, tonight, "BUY") for i in buys]
                        + [price_row(i, prices, info, tonight, "SELL") for i in sells])
        gw, deadline = data.made_for, (data.deadlines or {}).get(data.made_for)
        out["buys_text"] = [buy_sentence(r, tonight, deadline, gw) for r in out["moves"] if r["tag"] == "BUY"]
        state = look.get("call")
        if state == "loading":
            out["moves_note"] = "This week's call is being worked out: its buys and sells come next."
        elif state == "ready" and not out["moves"]:
            out["moves_note"] = "This week's call makes no move."
        elif state == "error":
            out["moves_note"] = "This week's call did not load."
        squad = [price_row(int(i), prices, info, tonight, "YOURS") for i in look.get("mine") or ()]
        out["squad"] = [r for r in squad if r["when"]["night"] is not None]
        rest = {"No change due in 3 nights": [r["name"] for r in squad if r["when"]["text"].startswith("no change")],
                "No forecast yet": [r["name"] for r in squad if r["when"]["text"] == "no forecast yet"],
                "Locked": [r["name"] for r in squad if r["when"]["text"] == "locked"]}
        out["squad_line"] = " ".join(f"{k}: {', '.join(v)}." for k, v in rest.items() if v)
        if squad and not out["squad"]:
            out["squad_line"] = "None of your 15 has a change due in 3 nights. " + out["squad_line"]
    pickable = info[~selectable.hidden(info.reset_index()).to_numpy()]
    league = prices[prices.index.isin(pickable.index)]
    rises = league[league["forecast"] == "rise"].sort_values("projected_percent_0", ascending=False)
    falls = league[league["forecast"] == "fall"].sort_values("projected_percent_0", ascending=True)
    out["league_count"] = f"{len(rises)} rise · {len(falls)} fall"
    short = PLV.short_names(data)

    def plain(pid, r):
        i = info.loc[pid]
        club = short.get(int(i["team_id"]), "") if pd.notna(i["team_id"]) else ""
        price = r["price"] if pd.notna(r["price"]) else i["price"]
        return {"player_id": int(pid), "name": str(i["name"]),
                "sub": " · ".join(x for x in (str(i["position"]), club, price_text(price)) if x),
                "figure": percent(r["projected_percent_0"]),
                "tone": GOOD if r["projected_percent_0"] >= load.RISE_AT else BAD}
    out["league_rise"] = [plain(pid, r) for pid, r in rises.iterrows()]
    out["league_fall"] = [plain(pid, r) for pid, r in falls.head(LEAGUE).iterrows()]
    return out


def count_share(hits, whole_, share) -> str:
    """"1 of 2 (50%)": a count of a whole and its share (step 1.9's card on Record; "–" for no whole)."""
    if whole_ is None or pd.isna(whole_):
        return "–"
    return f"{int(hits)} of {int(whole_)}" + (f" ({RL.pct(share)})" if whole_ else "")


def night_lines(score) -> list[dict]:
    """The newest PRICE_NIGHTS nights, newest first: {"day", "status", "line"} (step 1.9's list on Record's row). A
    night not scored says why (its status)."""
    out = []
    for x in score.nights.tail(PRICE_NIGHTS).iloc[::-1].itertuples(index=False):
        day = times.calendar_day(x.night)
        if x.status != "scored":
            out.append({"day": day, "status": str(x.status), "line": str(x.status)})
            continue
        fc, rc = int(x.forecast_rises) + int(x.forecast_falls), int(x.real_rises) + int(x.real_falls)
        out.append({"day": day, "status": "scored",
                    "line": (f"forecast {fc} (▲{int(x.forecast_rises)} ▼{int(x.forecast_falls)}) · happened "
                             f"{count_share(x.hits, fc, x.happened_share)} · real {rc} (▲{int(x.real_rises)} "
                             f"▼{int(x.real_falls)}) · foreseen {count_share(x.hits, rc, x.forecast_share)}")})
    return out


def score_view(score) -> dict:
    """HOW GOOD IS FPL'S FORECAST: step 1.9's score (src.fpl.record.prices), the numbers of Record's old row (lean
    decision 10 moved it here). {"state": "loading" | "none" | "scored", "sentence", and when scored: "seen" and
    "tipped" (the two tiles), "nights" (the newest PRICE_NIGHTS, newest first), "likelihood" (one row per FPL
    likelihood with a forecast or a real change), "note"}."""
    if score is None:
        return {"state": "loading", "sentence": "Loading the score of FPL's forecast…"}
    t = score.total
    nights = night_lines(score)
    if not t.get("nights"):
        return {"state": "none", "sentence": "No night scored yet. A night needs an hour file before UK midnight and "
                                             "one 3 hours or more after it.", "nights": nights, "likelihood": [],
                "note": PRICE_NOTE}
    span = (times.calendar_day(t["first_night"]) if t["nights"] == 1
            else f"{times.calendar_day(t['first_night'])} to {times.calendar_day(t['last_night'])}")
    sentence = (f"{_plural(t['nights'], 'night')} scored, {span}. FPL tipped {t['forecasts']} "
                f"{'change' if t['forecasts'] == 1 else 'changes'}; {t['real_changes']} "
                f"{'change' if t['real_changes'] == 1 else 'changes'} happened.")
    if t.get("not_scored"):
        sentence += f" {_plural(t['not_scored'], 'night')} not scored: the list says why."
    lk = score.likelihood
    lk = lk[(lk["forecasts"] > 0) | (lk["real_changes"] > 0)] if len(lk) else lk
    return {"state": "scored",
            "seen": f"{t['hits']} of {t['real_changes']}", "seen_good": bool(t["real_changes"]),
            "seen_text": "real changes it saw coming" + (f" ({RL.pct(t['forecast_share'])})" if t["real_changes"]
                                                         else ""),
            "tipped": f"{t['hits']} of {t['forecasts']}",
            "tipped_text": "changes it tipped that happened" + (f" ({RL.pct(t['happened_share'])})"
                                                                if t["forecasts"] else ""),
            "sentence": sentence, "nights": nights,
            "likelihood": [{"likelihood": f"{int(x.likelihood):+d}", "players": f"{int(x.players):,}",
                            "happened": count_share(x.hits, x.forecasts, x.happened_share),
                            "foreseen": count_share(x.hits, x.real_changes, x.forecast_share)}
                           for x in lk.itertuples(index=False)],
            "note": PRICE_NOTE}


# ---------- your team and this week's call (Hot and cold, Price tonight) ----------

def looking_at(has_id: bool, mine=None, plan=None, state: str = "none", problem: str = "") -> dict:
    """What "players you're looking at" needs: has_id (a team ID is set), mine (your 15), buys and sells (this week's
    moves of Week's advice), the call's state ("ready", "loading", "error", "none") and a problem line."""
    moves = list(getattr(plan, "moves", ()) or ()) if plan is not None else []
    return {"has_id": bool(has_id), "mine": [int(x) for x in (mine or ())],
            "buys": [int(i) for _, i in moves], "sells": [int(o) for o, _ in moves],
            "call": state, "problem": problem}
