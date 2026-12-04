"""Step 5: the numbers of the Projections tab. Plain tables in, plain tables and dicts out (no Streamlit here).

The table (docs/design.md, "Projected points table"):
- one row per player, sorted by "To GW38", highest first; filters All, GK, DEF, MID, FWD;
- the next 6 gameweeks: projected points (double gameweeks summed) and the opponent below,
  lower-case when the match is easier for him (see EASIER);
- "Pts per extra £m" from step 3d's value table; "Below floor" when he scores less than the replacement;
  "with captain: X" for the 3 midfielders or forwards most likely to be captain;
- step 5.1: only players you can pick in FPL (selectable.py). A switch adds the players FPL hides, greyed, with
  FPL's news. "Owned": the share of managers who own him (the newest player list). Sort by To GW38 or by Owned.
- step 1.9: a mark next to the price from FPL's newest price forecast (step 2's prices, its forecast rule):
  "▲ tonight" (FPL's forecast for tonight 100% or more), "▼ tonight" (-100% or less), "locked" (no change tonight).
  No mark while FPL's forecast is calibrating, or when the newest file is from before the last price change.
  A sort choice "Price change" (FPL's forecast for tonight, highest first). A line under the table names the hour.

The panel "How the number is built" (next gameweek, one player):
- Expected minutes (step 3b), Fixture factor, Form factor;
- the minute buckets: chance, points if he plays that long, weighted points (they add up to the total);
- the parts (step 3d's pts_* columns, which add up to the total);
- the points-per-minute method: his points in a full match x expected minutes / 90.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from . import selectable, times

POSITIONS = ("GK", "DEF", "MID", "FWD")
FILTERS = ("All",) + POSITIONS
SHOWN_GAMEWEEKS = 6
CAPTAINS = 3  # "with captain" for the 3 midfielders or forwards most likely to be captain
CAPTAIN_POSITIONS = ("MID", "FWD")
SORTS = {"To GW38": "to_gw38", "Owned": "owned",  # step 5.1: the sort choices, highest first
         "Price change": "price_change"}  # step 1.9: FPL's forecast for tonight (projected_percent_0)
PRICE_MARKS = {"rise": "▲ tonight", "fall": "▼ tonight", "locked": "locked"}  # step 1.9: step 2's forecast rule

BUCKETS = [("0 min", "p_0", None), ("1–59 min", "p_1_59", "pts_1_59"), ("60–89 min", "p_60_89", "pts_60_89"),
           ("90 min", "p_90", "pts_90")]
PARTS = [  # step 3d's part columns -> label; Saves only for goalkeepers
    ("pts_appearance", "Appearance"), ("pts_goals", "Goals"), ("pts_assists", "Assists"),
    ("pts_clean_sheet", "Clean sheet"), ("pts_saves", "Saves"), ("pts_defensive", "Defensive contributions"),
    ("pts_bonus", "Bonus"), ("pts_deductions", "Cards and goals conceded"),
]
BUCKET_NOTE = ("Clean sheets and 2 appearance points count only at 60+ minutes. Goals conceded cost points at any "
               "minutes. Bonus and defensive points need most of the match.")
AGREE = 0.05  # points: below this, the two methods agree


# ---------- the table ----------

def fixture_strength(proj: pd.DataFrame) -> pd.DataFrame:
    """Per row (player, match): fixture_factor = his points in a full match in this match / his average over all
    his remaining matches. Step 3d's pts_90 changes from match to match only with the fixture (his rates are the
    same), so this is the fixture's effect on him. EASIER: above 1."""
    avg = proj.groupby("player_id")["pts_90"].transform("mean")
    return proj.assign(fixture_factor=np.where(avg > 0, proj["pts_90"] / avg.where(avg > 0), np.nan))


def gameweek_cells(proj: pd.DataFrame, teams: pd.DataFrame, gameweeks: list[int]) -> pd.DataFrame:
    """One row per player and shown gameweek: points (summed in a double gameweek) and the fixtures as text,
    for example "ful H" (lower-case = easier for him) or "ARS A". A blank gameweek has no row."""
    short = teams.dropna(subset=["team_id"]).astype({"team_id": "int64"}).set_index("team_id")["short_name"]
    p = fixture_strength(proj)  # against all his remaining matches, as the panel's fixture factor
    p = p[p["target_gameweek"].isin(gameweeks)]
    if p.empty:
        return pd.DataFrame(columns=["player_id", "target_gameweek", "xpts", "fixtures"])
    name = p["opponent_team_id"].astype("int64").map(short).fillna("?").astype(str)
    easier = p["fixture_factor"] > 1.0
    text = np.where(easier, name.str.lower(), name.str.upper()) + np.where(p["home"] == 1, " H", " A")
    p = p.assign(fixture=text).sort_values(["player_id", "target_gameweek", "fixture_id"])
    return p.groupby(["player_id", "target_gameweek"], as_index=False).agg(
        xpts=("xpts", "sum"), fixtures=("fixture", lambda s: ", ".join(s)))


def captains(value: pd.DataFrame, players: pd.DataFrame, n: int = CAPTAINS) -> list[int]:
    """The n midfielders or forwards with the largest captain share (step 3d's value table). Share 0 = never."""
    v = value.merge(players[["player_id", "position"]], on="player_id", how="left")
    v = v[v["position"].isin(CAPTAIN_POSITIONS) & (v["captain_share"] > 0)]
    v = v.sort_values(["captain_share", "xpts_to_gw38", "player_id"], ascending=[False, False, True])
    return [int(x) for x in v["player_id"].head(n)]


def value_label(row) -> tuple[str, str]:
    """("text", "kind") for the "Pts per extra £m" cell. kind: "floor" (magenta), "none" or "value"."""
    if pd.notna(row["replacement_xpts"]) and row["xpts_to_gw38"] < row["replacement_xpts"]:
        return "Below floor", "floor"
    if pd.isna(row["pts_per_extra_m"]):
        return "–", "none"
    return f"{row['pts_per_extra_m']:.1f}", "value"


def player_info(players: pd.DataFrame) -> pd.DataFrame:
    """One row per player from the newest player list: player_id, name, position, team_id, price, and (step 5.1)
    owned (% of managers), news (FPL's text) and hidden (True if FPL hides him)."""
    info = players[["player_id", "name", "position", "team_id", "price"]].copy()
    info["owned"] = players["selected_pct"] if "selected_pct" in players.columns else np.nan
    info["news"] = players["news"].fillna("").astype(str) if "news" in players.columns else ""
    info["hidden"] = selectable.hidden(players)
    return info.dropna(subset=["player_id"]).astype({"player_id": "int64"})


def matching(rows: pd.DataFrame, position: str = "All", search: str = "") -> pd.DataFrame:
    """The rows of one position (or All) whose name contains the search text."""
    if position in POSITIONS:
        rows = rows[rows["position"] == position]
    if search.strip():
        rows = rows[rows["name"].str.contains(search.strip(), case=False, regex=False, na=False)]
    return rows


def hidden_count(data, position: str = "All", search: str = "") -> int:
    """Step 5.1: how many players FPL hides have a projection (for one position and search)."""
    info = player_info(data.players)
    ids = set(data.projections["player_id"].astype("int64"))
    return len(matching(info[info["hidden"] & info["player_id"].isin(ids)], position, search))


def table(data, position: str = "All", search: str = "", show_hidden: bool = False, sort: str = "To GW38",
          now=None) -> pd.DataFrame:
    """The projected points table: one row per player you can pick in FPL, sorted by To GW38, Owned or Price change
    (highest first). show_hidden adds the players FPL hides (step 5.1), with no value: you cannot pick them.
    data: sources.ProjectionData. now: the page's clock (step 1.9: no marks from a file before the last change).
    Columns: player_id, name, position, club, price, owned, owned_text, hidden, news, price_change, price_mark,
    to_gw38, value_text, value_kind, captain_text, and gw_<N>_pts / gw_<N>_fix for each shown gameweek."""
    proj, val = data.projections, data.value.astype({"player_id": "int64"})
    gws = shown_gameweeks(data)
    info = player_info(data.players)
    short = data.teams.dropna(subset=["team_id"]).astype({"team_id": "int64"}).set_index("team_id")["short_name"]
    out = val.merge(info[~info["hidden"]], on="player_id", how="inner")
    if show_hidden:  # no value row: the step 3d value table counts only players you can pick
        totals = proj.astype({"player_id": "int64"}).groupby("player_id")["xpts"].sum()
        gone = info[info["hidden"] & info["player_id"].isin(totals.index)]
        if len(gone):
            out = pd.concat([out, gone.assign(xpts_to_gw38=gone["player_id"].map(totals))], ignore_index=True)
    out["club"] = out["team_id"].astype("Int64").map(short).fillna("").astype(str)
    out = matching(out, position, search).copy()
    labels = out.apply(value_label, axis=1, result_type="expand") if len(out) else pd.DataFrame(columns=[0, 1])
    out["value_text"], out["value_kind"] = labels[0], labels[1]
    caps = set(captains(val, info[~info["hidden"]]))
    out["captain_text"] = [f"with captain: {x:.1f}" if pid in caps and pd.notna(x) else ""
                           for pid, x in zip(out["player_id"], out["pts_per_extra_m_with_captain"])]
    out["to_gw38"] = out["xpts_to_gw38"]
    out["owned_text"] = [selectable.owned_text(x) for x in out["owned"]]
    pc = price_columns(data, now).set_index("player_id")  # step 1.9
    out["price_change"] = out["player_id"].map(pc["price_change"]).astype("float64")
    marks = dict(zip(pc.index, pc["price_mark"]))
    out["price_mark"] = [marks.get(int(pid), "") or "" for pid in out["player_id"]]
    cells = gameweek_cells(proj, data.teams, gws)
    for gw in gws:
        c = cells[cells["target_gameweek"] == gw].set_index("player_id")
        out[f"gw_{gw}_pts"] = out["player_id"].map(c["xpts"])
        out[f"gw_{gw}_fix"] = out["player_id"].map(c["fixtures"]).fillna("")
    key = SORTS.get(sort, "to_gw38")
    by = [key] + (["to_gw38"] if key != "to_gw38" else []) + ["player_id"]
    out = out.sort_values(by, ascending=[False] * (len(by) - 1) + [True], na_position="last").reset_index(drop=True)
    keep = ["player_id", "name", "position", "club", "price", "owned", "owned_text", "hidden", "news", "price_change",
            "price_mark", "to_gw38", "value_text", "value_kind", "captain_text"]
    return out[keep + [c for gw in gws for c in (f"gw_{gw}_pts", f"gw_{gw}_fix")]]


# ---------- step 1.9: FPL's price forecast ----------

def _now(now) -> pd.Timestamp:
    now = pd.Timestamp.now(tz="UTC") if now is None else pd.Timestamp(now)
    return now.tz_localize("UTC") if now.tzinfo is None else now.tz_convert("UTC")


def prices_current(data, now=None) -> bool:
    """True when the newest price file forecasts a night that is still ahead. A file from before the last price change
    (the collector stopped) would show last night's forecast as "tonight": then no marks."""
    p = getattr(data, "prices", None)
    if p is None or p.empty:
        return False
    return bool(p["next_change"].max() > _now(now))


def price_columns(data, now=None) -> pd.DataFrame:
    """player_id, price_change (FPL's forecast for tonight, %) and price_mark ("rise", "fall", "locked" or "")."""
    p = getattr(data, "prices", None)
    if p is None or p.empty:
        return pd.DataFrame({"player_id": pd.Series(dtype="int64"), "price_change": pd.Series(dtype="float64"),
                             "price_mark": pd.Series(dtype="object")})
    p = p.dropna(subset=["player_id"]).drop_duplicates("player_id", keep="last")
    marks = p["forecast"].astype("object").where(p["forecast"].isin(list(PRICE_MARKS)), "")
    return pd.DataFrame({"player_id": p["player_id"].astype("int64"),
                         "price_change": p["projected_percent_0"].astype("float64"),
                         "price_mark": marks.fillna("") if prices_current(data, now) else ""})


def price_line(data, now=None) -> str:
    """The line under the table: the source and the hour of FPL's price forecast."""
    p = getattr(data, "prices", None)
    if p is None or p.empty:
        return "FPL's price forecast: no hour file saved yet."
    now, hour = _now(now), p["hour"].max()
    when = times.clock_or_day(hour, now)  # step 11b: the reader's zone ("10:00 UTC", "Wed 12 Aug, 10:00 UTC")
    if not prices_current(data, now):
        return (f"FPL's price forecast, {when}: it is from before the last price change (00:00 UK time), "
                "so the table shows no marks.")
    return f"FPL's price forecast, {when}."


def shown_gameweeks(data, n: int = SHOWN_GAMEWEEKS) -> list[int]:
    if data.made_for is None:
        return []
    return list(range(data.made_for, min(38, data.made_for + n - 1) + 1))


def replacements(data) -> list[dict]:
    """The replacement player per position, for the note under the table: position, name, points, price.
    Only players you can pick in FPL (step 5.1)."""
    info = player_info(data.players)
    val = data.value.astype({"player_id": "int64"}).merge(
        info.loc[~info["hidden"], ["player_id", "name", "position", "price"]], on="player_id", how="inner")
    out = []
    for pos in POSITIONS:
        v = val[val["position"] == pos].dropna(subset=["replacement_xpts"])
        if v.empty:
            continue
        rx, rp = float(v["replacement_xpts"].iloc[0]), float(v["replacement_price"].iloc[0])
        who = v[(np.isclose(v["xpts_to_gw38"], rx)) & (np.isclose(v["price"], rp))]
        out.append({"position": pos, "name": str(who["name"].iloc[0]) if len(who) else "–",
                    "points": rx, "price": rp})
    return out


# ---------- the panel ----------

def form_factor(pid: int, proj: pd.DataFrame, reference: pd.DataFrame | None) -> float | None:
    """His points in a full match now / in the saved file of an earlier deadline, on the same matches.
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
    """One sentence on why the bucket method and the points-per-minute method differ."""
    if abs(diff) < AGREE:
        return "The two methods agree: he mostly plays the full match or not at all."
    if diff < 0:
        return ("Ours is lower: clean sheets and the 2nd appearance point need 60+ minutes, "
                "but a straight line gives him part of them in short games.")
    return ("Ours is higher: a short game still gives 1 appearance point, and substitutes get more chances "
            "per minute. A straight line misses both.")


def panel(data, pid: int) -> dict | None:
    """The numbers of "How the number is built" for one player in the next gameweek.
    None if the player has no projection. {"blank": True, ...} if he has no match in the next gameweek."""
    proj = data.projections
    mine = proj[proj["player_id"] == pid]
    if mine.empty or data.made_for is None:
        return None
    info = data.players[data.players["player_id"] == pid]
    head = {"player_id": pid, "gameweek": data.made_for,
            "name": str(info["name"].iloc[0]) if len(info) else str(pid),
            "position": str(info["position"].iloc[0]) if len(info) else ""}
    rows = mine[mine["target_gameweek"] == data.made_for]
    if rows.empty:
        return {**head, "blank": True}
    p = rows.iloc[0]  # step 3b's chances are the same for each match of a gameweek
    buckets = []
    for label, pcol, ptscol in BUCKETS:
        pts = float(rows[ptscol].sum()) if ptscol else 0.0
        buckets.append({"bucket": label, "chance": float(p[pcol]), "points": pts, "weighted": float(p[pcol]) * pts})
    parts = [{"part": label, "points": float(rows[col].sum())} for col, label in PARTS
             if col != "pts_saves" or head["position"] == "GK"]
    total = float(rows["xpts"].sum())
    m = data.minutes[(data.minutes["player_id"] == pid) & (data.minutes["gameweek"] == data.made_for)]
    exp_min = float(m["expected_minutes"].iloc[0]) if len(m) else float("nan")
    avg90 = float(mine["pts_90"].mean())
    fixture = float(rows["pts_90"].mean() / avg90) if avg90 > 0 else float("nan")
    per_minute = float(rows["pts_90"].sum() * exp_min / 90) if not math.isnan(exp_min) else float("nan")
    diff = total - per_minute
    return {**head, "blank": False, "matches": len(rows), "expected_minutes": exp_min, "fixture_factor": fixture,
            "form_factor": form_factor(pid, proj, data.reference), "form_since": data.reference_gameweek,
            "buckets": buckets, "parts": parts, "total": total, "per_minute": per_minute, "difference": diff,
            "sentence": compare_sentence(diff) if not math.isnan(diff) else ""}
