"""Step 11e: the numbers of the Players screen. Plain tables in, plain dicts and words out (no Streamlit, no HTML here).

The design is docs/design.md, "Screen: Players", with decisions 4, 8, 9 and 11. The step file is
docs/steps/step-11e-players.md. In this order:
1. Filter and search: All · GK · DEF · MID · FWD (the page opens on All). The search looks in every position, also
   when a position is picked (decision 4); the value map keeps the position.
2. The value map (one position): every player you can pick with MAP_MIN or more points to GW38, price against points;
   the replacement (step 3d's rule) as a ring; lines from the ring to the BEST best values and the TOP highest totals.
3. The list: today's table's numbers (projections_view.table: the value, To GW38, owned, the price marks, the value
   rule and the sorts), with "so far" and "vs model" (step 11a's players row), last gameweek's points (step 2's saved
   results) and the forecast of the next 6 gameweeks.
4. The sentence under the list: a fixed rule (SENTENCE_TOP), and "the ranking uses only the forecast from now".

The value rule does not change (step 3d): (his points − the replacement's points) ÷ (his price − the replacement's
price), the replacement from the players you can pick (step 5.1). This module only reads projections_view's numbers.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from . import player_view as PLV
from . import projections_view as PV
from .week_view import flag_tag  # step 11d's amber tag: "75%", or the flag's word. One rule for Week and Players

FILTERS = PV.FILTERS  # All · GK · DEF · MID · FWD
SORTS = PV.SORTS  # Pts per extra £m (default) · To GW38 · Owned · Price change
DEFAULT_SORT = PV.DEFAULT_SORT  # a position opens on it: the value map's measure
ALL_SORT = "To GW38"  # All opens on it (4 Dec 2026): by value, All opened on £4.5m keepers (Leno 281 per £m)
MAP_MIN = 20.0  # points to GW38: a dot on the value map (docs/design.md)
BEST = 4  # lime lines: the players with the most points per extra £m
TOP = 2  # dashed Slate lines: the players with the most points to GW38
SENTENCE_TOP = 10  # the sentence under the list looks at the 10 best values in the list
PAD = 5.0  # % of the plot at each edge, so a dot on the scale's end is drawn whole
LABEL_SIDE = 60.0  # %: a name goes left of its dot from here on, else right
# The plot's size for the names' overlap rule only (the image stretches to its box; 390 px phone, card padding).
PLOT_W, PLOT_H, LABEL_H, CHAR_W = 290.0, 200.0, 14.0, 6.0  # step 11.1f: the plot is 200 px (style.LEAN_MAP_H)
RANKING = "The ranking uses only the forecast from now, not the points already scored."
LOADING = "loading"


# ---------- 3. the list ----------

def default_sort(position: str) -> str:
    """The sort a filter opens on: To GW38 with All, else points per extra £m (decided 4 Dec 2026, review of #72).
    Reason: a player who costs a little more than the replacement gets a huge value (Leno, £0.1m above it: 281 per
    £m), so All opened on cheap keepers. One position still opens on value: that is the value map's measure."""
    return ALL_SORT if position == "All" else DEFAULT_SORT


def season_columns(so: dict | None) -> tuple[pd.DataFrame | None, int | None]:
    """(step 11a's players table by player_id: scored, vs_model, gameweeks ; the season's counted gameweeks). None
    while it loads."""
    if so is None:
        return None, None
    players = so["players"].astype({"player_id": "int64"}).set_index("player_id")
    return players[["scored", "vs_model", "gameweeks"]], len(PLV.counted_gameweeks(so["summary"].iloc[0]))


def list_position(position: str, search: str) -> str:
    """The list's position: a search looks in every position (decision 4: a name must find him in any position).
    The value map keeps the filter's position."""
    return "All" if search.strip() else position


def rows(data, position: str = "All", search: str = "", show_hidden: bool = False, sort: str = DEFAULT_SORT,
         now=None, so: dict | None = None) -> pd.DataFrame:
    """The list: projections_view.table's rows and numbers, in its order (a search looks in every position), with
    - flag: the amber tag (step 11d's rule; none for a player FPL hides: he has his own line);
    - last: FPL's points in the last gameweek with saved results (NaN: his club had no match, or no row);
      last_match: False when his club had no match;
    - so_far, vs_model, so_gameweeks, so_of: step 11a's players row (no row: 0, as the Player page); NaN while
      step 11a's tables load (loading True)."""
    t = PV.table(data, list_position(position, search), search, show_hidden, sort, now)
    info = data.players.dropna(subset=["player_id"]).drop_duplicates("player_id", keep="last")
    info = info.assign(player_id=info["player_id"].astype("int64")).set_index("player_id")
    t["flag"] = ["" if hidden or pid not in info.index else flag_tag(info.loc[pid])
                 for pid, hidden in zip(t["player_id"], t["hidden"])]
    last = getattr(data, "last_points", None) or {}
    t["last"] = [last.get(int(pid)) for pid in t["player_id"]]
    t["last"] = t["last"].astype("float64")
    t["last_match"] = [not (int(pid) in last and last[int(pid)] is None) for pid in t["player_id"]]
    season, of = season_columns(so)
    t["loading"] = season is None
    if season is None:
        for col in ("so_far", "vs_model", "so_gameweeks"):
            t[col] = np.nan
        t["so_of"] = np.nan
    else:
        t["so_far"] = t["player_id"].map(season["scored"]).fillna(0.0).astype("float64")
        t["vs_model"] = t["player_id"].map(season["vs_model"]).fillna(0.0).astype("float64")
        t["so_gameweeks"] = t["player_id"].map(season["gameweeks"]).fillna(0).astype("int64")
        t["so_of"] = of
    return t


def header(data) -> str:
    """The list's header: "GW13 scored · GW14 → GW19" (the outlined cell, then the forecast cells)."""
    gws = PV.shown_gameweeks(data)
    parts = []
    if data.updated_after is not None:
        parts.append(f"GW{data.updated_after} scored")
    if gws:
        parts.append(f"GW{gws[0]} → GW{gws[-1]}" if len(gws) > 1 else f"GW{gws[0]}")
    return " · ".join(parts)


def gap_text(x) -> str:
    """+25, −7, or 0 (whole points, half rounds up: the Player page's rule)."""
    return PLV.signed(PLV.whole(x), 0) if x is not None and pd.notna(x) else "–"


def sentence(t: pd.DataFrame) -> str:
    """The sentence under the list. Among the SENTENCE_TOP players with the most points per extra £m in the list (its
    position and search; players FPL hides have no value), the one furthest ahead of the model and the one furthest
    behind, by "vs model" in whole points. Then: the ranking uses only the forecast from now. While step 11a's tables
    load: the second sentence only."""
    v = t[(~t["hidden"].astype(bool)) & t["value"].notna()]
    if v.empty or bool(t["loading"].any()):
        return RANKING
    v = v.sort_values(["value", "to_gw38", "player_id"], ascending=[False, False, True]).head(SENTENCE_TOP)
    gaps = v["vs_model"].map(PLV.whole)
    ahead = v[gaps > 0].sort_values(["vs_model", "player_id"], ascending=[False, True])
    behind = v[gaps < 0].sort_values(["vs_model", "player_id"], ascending=[True, True])
    if len(v) == 1:
        r = v.iloc[0]
        return f"The one player with a value in this list, {r['name']}, is {gap_text(r['vs_model'])} vs model so far. {RANKING}"
    lead = f"Among the {len(v)} best values in this list"
    if len(ahead) and len(behind):
        a, b = ahead.iloc[0], behind.iloc[0]
        first = (f"{lead}, {a['name']} is furthest ahead of the model ({gap_text(a['vs_model'])} so far) and "
                 f"{b['name']} furthest behind ({gap_text(b['vs_model'])}).")
    elif len(ahead):
        a = ahead.iloc[0]
        first = f"{lead}, {a['name']} is furthest ahead of the model ({gap_text(a['vs_model'])} so far); none is behind it."
    elif len(behind):
        b = behind.iloc[0]
        first = f"{lead}, none is ahead of the model; {b['name']} is furthest behind ({gap_text(b['vs_model'])} so far)."
    else:
        first = f"{lead}, every player is within half a point of the model so far."
    return f"{first} {RANKING}"


def source_line(so: dict | None) -> str:
    """The back-test label for the list's "so far" (risk R4), from step 11c's rule for the whole season."""
    if so is None:
        return ""
    summary = so["summary"].iloc[0]
    left = [int(g) for g in (summary["left_out"] or [])]
    weeks = so["weeks"].drop_duplicates(["gameweek", "source"])  # one row per gameweek and source, for the words
    return PLV.source_label({"weeks": weeks, "left_out_gameweeks": left, "left_out": 0})


def replacement(data, position: str) -> dict | None:
    """Step 3d's replacement at one position (projections_view.replacements): player_id, name, points, price."""
    return next((r for r in PV.replacements(data) if r["position"] == position), None)


# ---------- lean decision 5: which players the value ranking counts (step 11.1f) ----------

GAP_TENTHS = 5  # £0.5m in tenths: a player counts when his price is this much or more above the replacement's


def counted(price, replacement_price) -> bool:
    """Lean decision 5: True when his price is £0.5m or more above the replacement's. Compared in tenths of £m, so
    £5.4m against £4.9m counts (a float difference of 0.4999… must not drop him). No price: False."""
    if price is None or replacement_price is None or pd.isna(price) or pd.isna(replacement_price):
        return False
    return int(round(float(price) * 10)) - int(round(float(replacement_price) * 10)) >= GAP_TENTHS


def best_values(t: pd.DataFrame, repl: dict | None, n: int = BEST) -> pd.DataFrame:
    """The n best values of one position's rows (lean decision 5): only players who count (£0.5m or more above the
    replacement) and score more than him (a value above 0), by points per extra £m, then points to GW38, then ID.
    The value map's lime lines and Players' four cards are these players. Step 3d's number does not change."""
    if repl is None or t.empty:
        return t.iloc[0:0]
    ok = t["value"].notna() & (t["value"] > 0) & t["price"].map(lambda p: counted(p, repl["price"]))
    return t[ok].sort_values(["value", "to_gw38", "player_id"], ascending=[False, False, True]).head(n)


# ---------- 2. the value map ----------

def nice_step(span: float, steps=(0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 25.0, 50.0, 100.0, 200.0), most: int = 6) -> float:
    """The smallest step from the list that gives `most` gaps or fewer over the span."""
    for s in steps:
        if span / s <= most:
            return s
    return steps[-1]


def scale(values, steps, most: int) -> tuple[float, float, float]:
    """(low, high, step): the values' range, widened to whole steps (at least one step wide)."""
    lo, hi = float(min(values)), float(max(values))
    step = nice_step(max(hi - lo, 1e-9), steps, most)
    low, high = math.floor(lo / step + 1e-9) * step, math.ceil(hi / step - 1e-9) * step
    if high - low < step - 1e-9:
        high = low + step
    return low, high, step


def ticks(low: float, high: float, step: float) -> list[float]:
    n = int(round((high - low) / step))
    return [round(low + i * step, 6) for i in range(n + 1)]


def place(v: float, low: float, high: float) -> float:
    """A value as a % of the plot, from its start (x: the left; for y use 100 − this)."""
    return PAD + (100.0 - 2 * PAD) * (float(v) - low) / (high - low)


def price_text(x: float) -> str:
    """£4.5m, £10.0m: FPL's own form."""
    return f"£{float(x):.1f}m"


def label_boxes(marks: list[dict]) -> None:
    """Sets each named mark's side ("left" or "right" of its dot) and a downward shift dy (px), so that names do not
    overlap, on a plot of PLOT_W × PLOT_H px (390 px phone). The marks are taken from the top of the plot down."""
    placed: list[tuple[float, float, float, float]] = []
    for m in sorted(marks, key=lambda m: (m["y"], m["x"])):
        x, y = m["x"] * PLOT_W / 100, m["y"] * PLOT_H / 100
        w = CHAR_W * len(m["label"]) + 6
        side = "left" if m["x"] >= LABEL_SIDE else "right"
        if side == "right" and x + 9 + w > PLOT_W:
            side = "left"
        x0, x1 = (x - 9 - w, x - 9) if side == "left" else (x + 9, x + 9 + w)
        dy = 0.0
        for _ in range(8):
            top, bottom = y + dy - LABEL_H / 2, y + dy + LABEL_H / 2
            if not any(x0 < b[1] and b[0] < x1 and top < b[3] and b[2] < bottom for b in placed):
                break
            dy += LABEL_H
        placed.append((x0, x1, y + dy - LABEL_H / 2, y + dy + LABEL_H / 2))
        m["side"], m["dy"] = side, dy


def value_map(data, position: str) -> dict | None:
    """The value map of one position (None for All: the map needs one position, decision 4).
    Dots: every player you can pick with MAP_MIN or more points to GW38 (x: price, y: points to GW38), and each of
    the BEST players (step 11.1f: lean decision 5, from the whole position). The ring: the replacement. Lines from the ring to the BEST players with the most points per extra £m (kind "best": lime) and to
    the TOP players with the most points (kind "top": dashed Slate). A player in both: a lime dot, both lines.
    Every place is a % of the plot (x from the left, y from the top). Names only on the marked players."""
    if position not in PV.POSITIONS:
        return None
    word = PLV.POSITION_WORDS[position]
    t = PV.table(data, position, "", False, "To GW38")
    repl = replacement(data, position)
    rid = repl["player_id"] if repl is not None else None
    # Step 11.1f: the best values come from the whole position (decision 5), and each one is a dot, so the map's lime
    # lines, Players' cards, the sort and Advanced's list name the same players.
    best = best_values(t[t["player_id"] != rid] if rid is not None else t, repl)
    dots = t[(t["to_gw38"] >= MAP_MIN) | t["player_id"].isin(best["player_id"])]
    out = {"position": position, "word": word[1], "singular": word[0], "first": data.made_for, "count": len(dots),
           "min": MAP_MIN, "dots": [], "lines": [], "ring": None, "x_ticks": [], "y_ticks": [], "best": [], "top": [],
           "alt": "", "caption": ""}
    if dots.empty:
        out["caption"] = f"No {word[0]} you can pick has {MAP_MIN:.0f} or more points to GW38."
        return out
    others = dots[dots["player_id"] != rid] if rid is not None else dots
    top = others.sort_values(["to_gw38", "player_id"], ascending=[False, True]).head(TOP)
    out["best"], out["top"] = [int(p) for p in best["player_id"]], [int(p) for p in top["player_id"]]
    prices = list(dots["price"]) + ([repl["price"]] if repl is not None else [])
    points = list(dots["to_gw38"]) + ([repl["points"]] if repl is not None else [])
    xlo, xhi, xstep = scale(prices, (0.5, 1.0, 2.0, 2.5, 5.0), 6)
    ylo, yhi, ystep = scale(points, (10.0, 20.0, 25.0, 50.0, 100.0), 6)
    out["x_ticks"] = [(f"{v:g}", place(v, xlo, xhi)) for v in ticks(xlo, xhi, xstep)]  # £m: the axis says so
    out["y_ticks"] = [(f"{v:g}", 100.0 - place(v, ylo, yhi)) for v in ticks(ylo, yhi, ystep)]

    def mark(r, kind: str) -> dict:
        return {"player_id": int(r["player_id"]), "name": str(r["name"]), "price": float(r["price"]),
                "points": float(r["to_gw38"]), "value": None if pd.isna(r["value"]) else float(r["value"]),
                "x": place(r["price"], xlo, xhi), "y": 100.0 - place(r["to_gw38"], ylo, yhi), "kind": kind,
                "label": str(r["name"]) if kind in ("best", "top") else "", "side": "right", "dy": 0.0}

    kinds = {pid: "top" for pid in out["top"]} | {pid: "best" for pid in out["best"]}
    marks = [mark(r, kinds.get(int(r["player_id"]), "back")) for _, r in dots.iterrows()
             if int(r["player_id"]) != rid]
    order = {"back": 0, "top": 1, "best": 2}  # the marked players on top
    marks.sort(key=lambda m: (order[m["kind"]], m["player_id"]))
    if repl is not None:
        ring = {"player_id": rid, "name": repl["name"], "price": float(repl["price"]), "points": float(repl["points"]),
                "x": place(repl["price"], xlo, xhi), "y": 100.0 - place(repl["points"], ylo, yhi), "kind": "ring",
                "label": f"{repl['name']} · {price_text(repl['price'])} bench option", "side": "right", "dy": 0.0}
        out["ring"] = ring
        by_id = {m["player_id"]: m for m in marks}
        for pid in out["top"]:  # dashed first, so a lime line on the same path is drawn over it
            out["lines"].append({"x1": ring["x"], "y1": ring["y"], "x2": by_id[pid]["x"], "y2": by_id[pid]["y"],
                                 "kind": "top", "player_id": pid})
        for pid in out["best"]:
            out["lines"].append({"x1": ring["x"], "y1": ring["y"], "x2": by_id[pid]["x"], "y2": by_id[pid]["y"],
                                 "kind": "best", "player_id": pid})
    label_boxes([m for m in marks if m["label"]] + ([out["ring"]] if out["ring"] is not None else []))
    out["dots"] = marks
    out["alt"] = map_words(out, best, top)
    out["caption"] = (f"Each dot is a {word[0]} you can pick with {MAP_MIN:.0f} or more points to GW38. Lines start at "
                      "the cheapest good starter. The steeper the line, the more points each extra £m buys.")
    return out


def map_words(m: dict, best: pd.DataFrame, top: pd.DataFrame) -> str:
    """The map in words: the image's alt text (the image holds no words a screen reader can find)."""
    out = [f"Value map of {m['word']}: {m['count']} {'player' if m['count'] == 1 else 'players'}, price against "
           "points to GW38."]
    r = m["ring"]
    if r is not None:
        out.append(f"Lines start at the replacement, {r['name']}: {price_text(r['price'])}, "
                   f"{PLV.points(r['points'])} points.")
    if len(best):
        out.append("Most points per extra £m: " + ", ".join(
            f"{n} {PLV.points(v)}" for n, v in zip(best["name"], best["value"])) + ".")
    if len(top):
        out.append("Most points: " + ", ".join(f"{n} {PLV.points(v)}" for n, v in zip(top["name"], top["to_gw38"])) + ".")
    return " ".join(out)
