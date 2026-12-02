"""Step 1.8: the numbers of the "Your team" tab. Plain tables in, plain rows and dicts out (no Streamlit here).

Your team comes live from FPL (src.fpl.team): the 15 players at the last passed deadline, the bank, the buy prices,
free transfers and chips. This module adds, from the page's other data (sources.ProjectionData):
- step 2's newest player list: name, position, club, price now, FPL's flag and news, hidden by FPL (step 5.1);
- step 3d's projections made now: next gameweek's points with the range and the label (step 3d.1), and To GW38;
- step 1.9's price forecast: "▲ tonight", "▼ tonight" or "locked" under the price.
Never your name, team name, rank or ID: FPL's answers here hold none of them.
"""

from __future__ import annotations

import pandas as pd

from . import projections_view as PV
from . import selectable
from .spot_check import flag

SETUP = [  # how to add your team ID (the step file, "How you add your team ID")
    "In FPL, open the Points page. Your team ID is the number after /entry/ in the address.",
    "At share.streamlit.io, open the app's settings, then Secrets. Add the line FPL_TEAM_ID = \"<your ID>\", "
    "and save.",
]
NO_GAMEWEEK = "Your team has no gameweek yet. It shows here after its first deadline."
NO_PROJECTIONS = "The projections did not load, so your team cannot show. The other tabs say why."


def _range(rows: pd.DataFrame) -> str:
    """"range 2–11 · high" for one match; "2 matches" in a double gameweek (the sum has no range yet, step 3d.1);
    "no match" in a blank gameweek. Files without step 3d.1's columns show no range."""
    if rows.empty:
        return "no match"
    if len(rows) > 1:
        return f"{len(rows)} matches"
    r = rows.iloc[0]
    parts = []
    if pd.notna(r.get("xpts_p10")) and pd.notna(r.get("xpts_p90")):
        parts.append(f"range {r['xpts_p10']:.0f}–{r['xpts_p90']:.0f}")
    if isinstance(r.get("confidence"), str) and r.get("confidence"):
        parts.append(r["confidence"])
    return " · ".join(parts)


def prices_now(data) -> dict[int, float]:
    """player_id -> price now in £m, from step 2's newest player list (the price the table shows)."""
    p = data.players.dropna(subset=["player_id", "price"])
    return {int(pid): float(x) for pid, x in zip(p["player_id"], p["price"])}


def rows(team, data, now=None) -> pd.DataFrame:
    """One row per player of your squad, in FPL's order (starting 11, then the bench in order).
    Columns: player_id, slot, starting, role ("C", "V" or ""), name, position, club, hidden, flag, news, price,
    price_mark, selling_price, buy_price, bought, next_pts, next_range, to_gw38."""
    squad = team.squad
    if squad.empty:
        return pd.DataFrame()
    info = data.players.dropna(subset=["player_id"]).drop_duplicates("player_id", keep="last")
    info = info.assign(player_id=info["player_id"].astype("int64"), hidden=selectable.hidden(info)).set_index("player_id")
    short = dict(zip(data.teams["team_id"].dropna().astype(int), data.teams["short_name"].astype(str)))
    proj = data.projections.astype({"player_id": "int64"})
    totals = proj.groupby("player_id")["xpts"].sum()
    marks = PV.price_columns(data, now).set_index("player_id")["price_mark"]
    out = []
    for r in squad.itertuples(index=False):
        pid = int(r.player_id)
        p = info.loc[pid] if pid in info.index else None
        word, news = flag(p.get("status"), p.get("chance_next"), p.get("news")) if p is not None else ("–", "")
        mine = proj[(proj["player_id"] == pid) & (proj["target_gameweek"] == data.made_for)]
        out.append({
            "player_id": pid, "slot": int(r.slot), "starting": bool(r.starting),
            "role": "C" if r.captain else ("V" if r.vice_captain else ""),
            "name": str(p["name"]) if p is not None else f"Player {pid}",
            "position": str(p["position"]) if p is not None else "",
            "club": short.get(int(p["team_id"]), "") if p is not None and pd.notna(p["team_id"]) else "",
            "hidden": bool(p["hidden"]) if p is not None else False,
            "flag": word, "news": news,
            "price": r.price_now, "price_mark": marks.get(pid, "") or "",
            "selling_price": r.selling_price, "buy_price": r.buy_price, "bought": r.bought,
            "next_pts": float(mine["xpts"].sum()) if len(mine) else (0.0 if pid in totals.index else float("nan")),
            "next_range": _range(mine) if pid in totals.index else "",
            "to_gw38": float(totals.get(pid, float("nan"))),
        })
    return pd.DataFrame(out)


def summary(team) -> dict:
    """The tiles above the squad: bank, squad value if sold, free transfers, chips left, and the line."""
    ft = team.free_transfers
    return {"bank": team.bank, "squad_value": team.squad_value, "free_transfers": ft.count,
            "free_for": ft.for_gameweek, "differs": list(ft.differs), "chips_left": team.chips_left,
            "line": line(team)}


def line(team) -> str:
    """The line above the squad: which deadline it shows, and what it cannot show."""
    if team.squad_gameweek is None:
        return NO_GAMEWEEK
    text = (f"Your team at the GW{team.squad_gameweek} deadline. Moves you made since show after the next "
            "deadline.")
    if team.free_hit is not None:
        text = (f"GW{team.free_hit} was your Free Hit. This is your squad from the GW{team.squad_gameweek} deadline: "
                f"it comes back for GW{team.free_hit + 1}. Moves you made since show after the next deadline.")
    if team.fetched_at is not None:
        text += f" Read from FPL at {team.fetched_at:%H:%M} UTC."
    return text
