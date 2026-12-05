"""Step 11c: the numbers of the Player page. Plain tables in, plain dicts and words out (no Streamlit, no HTML here).

Step 11.1e (5 Dec 2026) replaced step 11c's cards with Player lean: app/player_lean.py turns these numbers into the
lean page and its three Advanced screens, and app/player_lean_render.py draws them. Step 11c's tiles, His season, Week
by week, its three cards and "Top at his position" are gone (docs/steps/step-11.1e-player-lean.md). What is left:
1. The address: ?player=<id> opens the page; ?section=<s> says where the back link returns (Players by default).
2. Name and tags: "IN THIS WEEK" (your advice buys him), FPL's flag, the price mark; position · club · price · owned.
3. His season: step 11a's players row and weeks (season_part), the counted gameweeks and the back-test label (R4).
4. The forecast by gameweek and the week columns: played weeks (expected, scored) and the next 6 forecast weeks.
5. The next match: the outcome dots, floor, middle outcome and ceiling (step 3d.1).
6. How the number builds up: the parts as a waterfall, the fixture and form factors and the two-method sentence (step 5).
Players (step 11e) and Week (steps 11d and 11.1d) use the small rules and the season part too.

Sources: step 3d's projections made now (sources.ProjectionData) and step 11a's expected so far (so_far.tables).
"""

from __future__ import annotations

import math

import pandas as pd

from src.fpl.model.points import confidence as conf
from src.fpl.record.so_far import BACKTEST, REBUILT, SAVED, STARTER_MINUTES

from . import sections, selectable
from .projections_view import PRICE_MARKS, price_columns
from .spot_check import flag

PARAM = "player"  # the page address: ?player=411
DOTS = 20  # outcome dots: 20 matches like this one
HAUL = 6  # a haul: 6 points or more (step 3d.1's p_6plus)
AHEAD = 6  # forecast weeks in "Week by week"
WEEK_SCALE = 15  # "Week by week": one 0-15 scale, raised in steps of 5 when a value is higher (docs/design.md)
SCALE_STEP = 5
AGREE = 0.05  # points: below this, the two methods agree (step 5)
SAME = 0.05  # points: "expected" and the middle outcome are the same below this
LAST_GAMEWEEK = 38

POSITION_WORDS = {"GK": ("goalkeeper", "goalkeepers"), "DEF": ("defender", "defenders"),
                  "MID": ("midfielder", "midfielders"), "FWD": ("forward", "forwards")}
# Step 3d's part columns, in the waterfall's order (docs/design.md: appearance, goals, assists, clean sheet, saves,
# defensive points, bonus, then cards and goals conceded).
PARTS = [("pts_appearance", "Appearance"), ("pts_goals", "Goals"), ("pts_assists", "Assists"),
         ("pts_clean_sheet", "Clean sheet"), ("pts_saves", "Saves"), ("pts_defensive", "Defensive points"),
         ("pts_bonus", "Bonus"), ("pts_deductions", "Cards and goals conceded")]
CONFIDENCE_TEXT = {  # step 3d.1's reasons, with the label's own limits (src/fpl/model/points/confidence.py)
    conf.NEW_PLAYER: "Low confidence: new player, with no match in his history. These numbers stand on little data.",
    conf.ABSENCE: (f"Low confidence: he is out, or in his first {conf.MATCHES_BACK} matches back from an absence. "
                   "These numbers stand on little data."),
    conf.FEW: (f"Low confidence: fewer than {conf.FEW_MINUTES} minutes in his history. "
               "These numbers stand on little data."),
}
LOADING = "Expected so far is loading (about 30 seconds after new data). This part fills in by itself."
MINUS = "−"


# ---------- small rules ----------

def player_id(value) -> int | None:
    """The player a value of the address asks for ("411", ["411"]: the last one counts). None: not a player number."""
    if isinstance(value, (list, tuple)):
        value = value[-1] if value else None
    word = str(value).strip() if value is not None else ""
    return int(word) if word.isdigit() and len(word) <= 9 else None


def back_to(value) -> str:
    """The section the back link returns to: the address's section, if it names one; else Players."""
    if isinstance(value, (list, tuple)):
        value = value[-1] if value else None
    word = str(value).strip().lower() if value is not None else ""
    return word if word in sections.NAMES else "players"


def whole(x: float) -> int:
    """Round half up: 2.5 -> 3 (Python's round() gives 2)."""
    return int(math.floor(float(x) + 0.5))


def points(x, d: int = 1) -> str:
    """4.8, −1.2; a whole number with d=0. "–" for no number."""
    if x is None or pd.isna(x):
        return "–"
    return f"{float(x):.{d}f}".replace("-", MINUS)


def signed(x, d: int = 0) -> str:
    """+25, −7, or 0 when it rounds to 0."""
    if x is None or pd.isna(x):
        return "–"
    r = round(float(x), d)
    if r == 0:
        return f"{0:.{d}f}"
    return ("+" if r > 0 else MINUS) + f"{abs(r):.{d}f}"


def outcome(x) -> str:
    """A floor, middle outcome or ceiling: points are whole numbers, so 3 (not 3.0); 2.5 stays 2.5."""
    if x is None or pd.isna(x):
        return "–"
    x = float(x)
    return points(x, 0) if abs(x - round(x)) < 1e-9 else points(x, 1)


def span(gameweeks) -> str:
    """"GW1–12", "GW13", "GW1–5, GW7"."""
    gws = sorted({int(g) for g in gameweeks})
    runs, start = [], None
    for i, g in enumerate(gws):
        if start is None:
            start = g
        if i == len(gws) - 1 or gws[i + 1] != g + 1:
            runs.append(f"GW{start}" if start == g else f"GW{start}–{g}")
            start = None
    return ", ".join(runs)


def dots(p_0, p_6plus, n: int = DOTS) -> dict | None:
    """The outcome dots (docs/design.md): hollow = round(n x p_0); lime = round(n x p_6plus), cut so that
    hollow + lime is n at most; grey = the rest. None without a range (a file before step 3d.1)."""
    if p_0 is None or p_6plus is None or pd.isna(p_0) or pd.isna(p_6plus):
        return None
    hollow = min(n, max(0, whole(n * float(p_0))))
    lime = min(n - hollow, max(0, whole(n * float(p_6plus))))
    return {"hollow": hollow, "grey": n - hollow - lime, "lime": lime}


def scale_top(values, least: float, step: float) -> float:
    """The scale's top: least, raised to the next step above the highest value."""
    vals = [float(v) for v in values if v is not None and not pd.isna(v)]
    top = max(vals + [least])
    return float(max(least, math.ceil(top / step) * step))


def scale_bottom(values, step: float) -> float:
    """0, or the next step below the lowest value when one is below 0 (cards, goals conceded)."""
    vals = [float(v) for v in values if v is not None and not pd.isna(v)]
    low = min(vals + [0.0])
    return float(min(0.0, math.floor(low / step) * step))


# ---------- the player and his rows ----------

def info(data, pid: int) -> pd.Series | None:
    """His row in the newest player list (step 2). None: the list does not know him."""
    p = data.players[data.players["player_id"] == pid]
    return p.iloc[-1] if len(p) else None


def short_names(data) -> dict[int, str]:
    t = data.teams.dropna(subset=["team_id"])
    return {int(a): str(b) for a, b in zip(t["team_id"], t["short_name"])}


def fixtures_text(rows: pd.DataFrame, short: dict[int, str]) -> str:
    """"BRE (A)"; a double gameweek "BRE (A), CHE (H)"; no match "no match"."""
    if rows.empty:
        return "no match"
    rows = rows.sort_values("fixture_id")
    return ", ".join(f"{short.get(int(o), '?')} ({'H' if int(h) == 1 else 'A'})"
                     for o, h in zip(rows["opponent_team_id"], rows["home"]))


def gameweek_rows(data, pid: int, gameweek: int | None) -> pd.DataFrame:
    proj = data.projections
    if gameweek is None:
        return proj.iloc[0:0]
    return proj[(proj["player_id"] == pid) & (proj["target_gameweek"] == gameweek)].sort_values("fixture_id")


# ---------- 2. name and tags ----------

def head(data, pid: int, p: pd.Series, incoming=(), now=None, last_gameweek: int | None = None) -> dict:
    """Name, tags and the second line. incoming: the players your advice buys this week (step 6a's plan, made on
    Week with the same projections); the page never runs the optimizer for this tag."""
    short = short_names(data)
    word, news = flag(p.get("status"), p.get("chance_next"), p.get("news"))
    hidden = bool(selectable.hidden(pd.DataFrame([p])).iloc[0])
    marks = price_columns(data, now).set_index("player_id")["price_mark"]
    mark = str(marks.get(pid, "") or "")
    team = p.get("team_id")
    return {"name": str(p.get("name", pid)), "position": str(p.get("position") or ""),
            "club": short.get(int(team), "") if team is not None and pd.notna(team) else "",
            "price": float(p["price"]) if pd.notna(p.get("price")) else None,
            "owned": selectable.owned_text(p.get("selected_pct")),
            "hidden": hidden, "news": news,
            "flag": "" if hidden or word == "No flag" else word,  # a hidden player has his own line
            "price_mark": PRICE_MARKS.get(mark, "") if not hidden else "", "price_kind": mark,
            "in_this_week": int(pid) in {int(i) for i in incoming} and not hidden,
            "results_to": last_gameweek}


# ---------- 3. his season (step 11a) and the confidence line (step 3d.1) ----------

def counted_gameweeks(summary) -> list[int]:
    """The season's counted gameweeks (step 11a's summary row): the first to the last played, without the gameweeks
    left out on both sides (edge case F40). Step 11e's list uses the same count for "in 5 of 11 gameweeks"."""
    first, last = summary["first_gameweek"], summary["last_gameweek"]
    left = {int(g) for g in (summary["left_out"] or [])}
    if first is None or pd.isna(first):
        return []
    return [g for g in range(int(first), int(last) + 1) if g not in left]


def season_part(so: dict | None, pid: int) -> dict | None:
    """His row of step 11a's players table and his weeks; the season's summary. None while it loads."""
    if so is None:
        return None
    players, weeks, summary = so["players"], so["weeks"], so["summary"].iloc[0]
    row = players[players["player_id"] == pid]
    mine = weeks[weeks["player_id"] == pid].sort_values("gameweek")
    first, last = summary["first_gameweek"], summary["last_gameweek"]
    left = [int(g) for g in (summary["left_out"] or [])]
    played = counted_gameweeks(summary)
    r = row.iloc[0] if len(row) else None

    def value(col, default=0.0):
        return float(r[col]) if r is not None and pd.notna(r[col]) else default

    starters = players[players["minutes"] >= STARTER_MINUTES]
    return {"scored": value("scored"), "expected": value("expected"), "vs_model": value("vs_model"),
            "gameweeks": int(value("gameweeks", 0)), "minutes": value("minutes"), "left_out": int(value("left_out", 0)),
            "backtest_gameweeks": int(value("backtest_gameweeks", 0)), "weeks": mine,
            "first_gameweek": None if first is None or pd.isna(first) else int(first),
            "last_gameweek": None if last is None or pd.isna(last) else int(last),
            "season_gameweeks": len(played), "left_out_gameweeks": left,
            "starters_gap": float(summary["starters_gap"]) if pd.notna(summary["starters_gap"]) else None,
            "starters": [float(x) for x in starters["vs_model"]], "starter": value("minutes") >= STARTER_MINUTES}


def confidence_line(data, pid: int) -> dict | None:
    """Step 3d.1's label of his next match (the first with a projection). None when it is high or unknown."""
    proj = data.projections
    rows = proj[proj["player_id"] == pid].sort_values(["target_gameweek", "fixture_id"])
    if rows.empty or "confidence" not in rows:
        return None
    r = rows.iloc[0]
    level = str(r["confidence"]) if pd.notna(r["confidence"]) else conf.HIGH
    reason = str(r["confidence_reason"]) if pd.notna(r.get("confidence_reason")) else ""
    if level == conf.HIGH:
        return None
    if level == conf.MEDIUM:
        start = float(r["p_60_89"]) + float(r["p_90"])
        text = (f"Medium confidence: rotation. His chance of 60+ minutes is {100 * start:.0f}%, between "
                f"{100 * conf.ROTATION[0]:.0f}% and {100 * conf.ROTATION[1]:.0f}%.")
    else:
        text = CONFIDENCE_TEXT.get(reason, "Low confidence. These numbers stand on little data.")
    return {"level": level, "reason": reason, "gameweek": int(r["target_gameweek"]), "text": text}


# ---------- 4. the forecast by gameweek, the back-test label and the week columns ----------

def forecast_by_gameweek(data, pid: int) -> pd.DataFrame:
    """One row per remaining gameweek with a match: gameweek, xpts (a double: the sum), matches, low and high
    (step 3d.1's floor and ceiling; none for a double, or a file before step 3d.1), fixtures."""
    proj = data.projections
    rows = proj[proj["player_id"] == pid]
    if rows.empty:
        return pd.DataFrame(columns=["gameweek", "xpts", "matches", "low", "high", "fixtures"])
    short = short_names(data)
    out = []
    for gw, g in rows.groupby("target_gameweek", sort=True):
        single = len(g) == 1
        low = float(g["xpts_p10"].iloc[0]) if single and "xpts_p10" in g and pd.notna(g["xpts_p10"].iloc[0]) else None
        high = float(g["xpts_p90"].iloc[0]) if single and "xpts_p90" in g and pd.notna(g["xpts_p90"].iloc[0]) else None
        out.append({"gameweek": int(gw), "xpts": float(g["xpts"].sum()), "matches": len(g),
                    "low": low if high is not None else None, "high": high if low is not None else None,
                    "fixtures": fixtures_text(g, short)})
    return pd.DataFrame(out)


def source_label(season: dict) -> str:
    """The back-test label (risk R4): "Expected so far: the back-test (in-sample) for GW1–12 plus the forecast saved
    for GW13." With the gameweeks left out (edge case F40) and his own gameweeks with points and no forecast."""
    w = season["weeks"]
    by = {k: sorted(int(g) for g in w.loc[w["source"] == k, "gameweek"]) for k in (BACKTEST, SAVED, REBUILT)}
    parts = []
    if by[BACKTEST]:
        parts.append(f"the back-test (in-sample) for {span(by[BACKTEST])}")
    if by[SAVED]:
        parts.append(f"the forecast{'s' if len(by[SAVED]) > 1 else ''} saved for {span(by[SAVED])}")
    if by[REBUILT]:
        parts.append(f"the forecast{'s' if len(by[REBUILT]) > 1 else ''} made again after the deadline for "
                     f"{span(by[REBUILT])}")
    text = ("Expected so far: " + " plus ".join(parts) + ".") if parts else "Expected so far: no counted gameweek."
    left = season["left_out_gameweeks"]
    if left:
        text += (f" {span(left)} {'is' if len(left) == 1 else 'are'} not counted, on either side: no forecast was "
                 "saved or made again.")
    if season["left_out"]:
        n = season["left_out"]
        text += (f" {n} of his gameweeks with points {'has' if n == 1 else 'have'} no forecast, so "
                 f"{'it is' if n == 1 else 'they are'} not counted on either side.")
    return text


def week_columns(season: dict | None, forecast: pd.DataFrame | None, made_for: int | None,
                 last_played: int | None) -> dict:
    """One column per gameweek: the played weeks (GW1 to the last played: expected, scored), the weeks between (a
    gameweek being played: nothing yet), and the next AHEAD forecast weeks (expected, floor, ceiling). A gameweek
    with no counted row, or with no match: no marks, the number only. A double gameweek: the sum, no range."""
    cols = []
    last = (season["last_gameweek"] if season is not None else last_played) or 0
    weeks = season["weeks"].set_index("gameweek") if season is not None and len(season["weeks"]) else None
    for g in range(1, last + 1):
        if weeks is not None and g in weeks.index:
            w = weeks.loc[g]
            cols.append({"gameweek": g, "kind": "played", "expected": float(w["expected"]), "scored": float(w["scored"]),
                         "matches": int(w["matches"])})
        else:
            cols.append({"gameweek": g, "kind": "empty"})
    if forecast is not None and made_for is not None:
        for g in range(last + 1, made_for):
            cols.append({"gameweek": g, "kind": "empty"})
        by = forecast.set_index("gameweek") if len(forecast) else None
        for g in range(made_for, min(LAST_GAMEWEEK, made_for + AHEAD - 1) + 1):
            if by is None or g not in by.index:
                cols.append({"gameweek": g, "kind": "blank"})
                continue
            f = by.loc[g]
            cols.append({"gameweek": g, "kind": "forecast", "expected": float(f["xpts"]), "matches": int(f["matches"]),
                         "low": f["low"] if pd.notna(f["low"]) else None,
                         "high": f["high"] if pd.notna(f["high"]) else None})
    values = [c.get(k) for c in cols for k in ("expected", "scored", "low", "high")]
    return {"columns": cols, "now": last, "top": scale_top(values, WEEK_SCALE, SCALE_STEP),
            "bottom": scale_bottom(values, SCALE_STEP)}


# ---------- 5. the next match: 20 matches like this one ----------

def matches_like_this(data, pid: int) -> dict:
    """The next gameweek's matches: the outcome dots, floor, middle outcome and ceiling. A double gameweek: one set
    per match. Step 11.1e's 20 matches like this one draws them, with its own sentences."""
    rows = gameweek_rows(data, pid, data.made_for)
    short = short_names(data)
    matches = []
    for _, r in rows.iterrows():
        d = dots(r.get("p_0"), r.get("p_6plus"))
        has_range = d is not None and pd.notna(r.get("xpts_p10")) and pd.notna(r.get("xpts_p90"))
        matches.append({"fixture": fixtures_text(rows[rows["fixture_id"] == r["fixture_id"]], short),
                        "xpts": float(r["xpts"]), "dots": d,
                        "low": r.get("xpts_p10") if has_range else None,
                        "middle": r.get("xpts_p50") if has_range else None,
                        "high": r.get("xpts_p90") if has_range else None})
    return {"gameweek": data.made_for, "matches": matches}


# ---------- 6. how the number builds up ----------

def form_factor(pid: int, proj: pd.DataFrame, reference: pd.DataFrame | None) -> float | None:
    """Step 5: his points in a full match now / in the saved file of an earlier deadline, on the same matches.
    The fixtures are the same, so the change comes from the matches played since: his rates, and his team's and
    the opponents' strength. None without an earlier saved file or with no shared match."""
    if reference is None or reference.empty:
        return None
    now = proj[proj["player_id"] == pid][["fixture_id", "pts_90"]]
    then = reference[reference["player_id"] == pid][["fixture_id", "pts_90"]]
    both = now.merge(then, on="fixture_id", suffixes=("_now", "_then"))
    if both.empty or both["pts_90_then"].mean() <= 0:
        return None
    return float(both["pts_90_now"].mean() / both["pts_90_then"].mean())


def compare_sentence(diff: float) -> str:
    """Step 5: one sentence on why the bucket method and the points-per-minute method differ."""
    if abs(diff) < AGREE:
        return "The two methods agree: he mostly plays the full match or not at all."
    if diff < 0:
        return ("Ours is lower: clean sheets and the 2nd appearance point need 60+ minutes, "
                "but a straight line gives him part of them in short games.")
    return ("Ours is higher: a short game still gives 1 appearance point, and substitutes get more chances "
            "per minute. A straight line misses both.")


def waterfall(rows: pd.DataFrame) -> list[dict]:
    """One step per part (step 3d's pts_* columns, a double gameweek: summed), each starting where the last ended.
    Parts that round to 0.00 are left out. Negative parts (cards, goals conceded) come last."""
    out, at = [], 0.0
    for col, label in PARTS:
        v = float(rows[col].sum()) if col in rows else 0.0
        if round(v, 2) == 0:
            continue
        out.append({"part": label, "points": v, "start": at, "end": at + v})
        at += v
    return out


def build_up(data, pid: int) -> dict | None:
    """The waterfall of the next gameweek, then step 5's factors and the two-method sentence. None: no match."""
    rows = gameweek_rows(data, pid, data.made_for)
    if rows.empty:
        return None
    proj = data.projections
    mine = proj[proj["player_id"] == pid]
    total = float(rows["xpts"].sum())
    m = data.minutes[(data.minutes["player_id"] == pid) & (data.minutes["gameweek"] == data.made_for)]
    exp_min = float(m["expected_minutes"].iloc[0]) if len(m) else float("nan")
    avg90 = float(mine["pts_90"].mean())
    fixture = float(rows["pts_90"].mean() / avg90) if avg90 > 0 else float("nan")
    per_minute = float(rows["pts_90"].sum() * exp_min / 90) if not math.isnan(exp_min) else float("nan")
    diff = total - per_minute
    steps = waterfall(rows)
    return {"gameweek": data.made_for, "steps": steps, "total": total, "matches": len(rows),
            "top": max([0.0] + [max(s["start"], s["end"]) for s in steps]),
            "fixture_factor": fixture, "fixtures": fixtures_text(rows, short_names(data)),
            "form_factor": form_factor(pid, proj, data.reference), "form_since": data.reference_gameweek,
            "expected_minutes": exp_min, "per_minute": per_minute, "difference": diff,
            "sentence": compare_sentence(diff) if not math.isnan(diff) else ""}


def method_sentence(b: dict) -> str:
    """"A second method, points per minute, gives 4.82, a difference of +0.05. The two methods agree: …" """
    if math.isnan(b["per_minute"]):
        return ""
    return (f"A second method, points per minute, gives {points(b['per_minute'], 2)}, a difference of "
            f"{signed(b['difference'], 2)}. {b['sentence']}")
