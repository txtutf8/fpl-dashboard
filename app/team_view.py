"""Step 1.8: the numbers of the "Your team" tab. Plain tables in, plain rows and dicts out (no Streamlit here).

Your team comes live from FPL (src.fpl.team): the 15 players at the last passed deadline, the bank, the buy prices,
free transfers and chips. This module adds, from the page's other data (sources.ProjectionData):
- step 2's newest player list: name, position, club, price now, FPL's flag and news, hidden by FPL (step 5.1);
- step 3d's projections made now: next gameweek's points with the range and the label (step 3d.1), and To GW38;
- step 1.9's price forecast: "▲ tonight", "▼ tonight" or "locked" under the price;
- step 4.5: during a live gameweek, your points so far (src.fpl.live.team_so_far): a line, and a column per player;
- step 4.5.1: under each player's points so far, his projection saved before that deadline (sources.live_projection),
  and in the line the points and the projection of the same finished players.
Never your name, team name, rank or ID: FPL's answers here hold none of them.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.fpl import live as L

from . import projections_view as PV
from . import selectable, sources, times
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
        text += f" Read from FPL at {times.clock(team.fetched_at)}."
    return text


# ---------- step 4.5: this gameweek so far ----------

def _points(n: int) -> str:
    return f"{n} point" if n == 1 else f"{n} points"


def live_line(s: L.TeamSoFar, free_hit: bool = False, p: Projected | None = None) -> str:
    """The line above the squad: "GW14 so far: 38 points (provisional), 7 of 11 players' matches finished."
    A player with no match counts as finished: he has nothing left to play.
    Step 4.5.1 (with p): the projection of the same finished players (projection_text)."""
    whose = "provisional, your Free Hit squad" if free_hit else "provisional"
    text = (f"GW{s.gameweek} so far: {_points(s.points)} ({whose}), {s.done} of {s.players} players' matches "
            "finished.")
    if p is not None:
        text += projection_text(p, s.gameweek)
    if s.chip == L.TRIPLE_CAPTAIN:
        text += " Triple Captain: the captain counts three times."
    if s.chip == L.BENCH_BOOST:
        text += " Bench Boost: the bench counts."
    else:
        text += (f" Bench: {_points(s.bench_points)}, not added: FPL makes automatic substitutions only at the end.")
    if s.fetched_at is not None:
        text += f" Read from FPL at {times.clock(s.fetched_at)}."
    return text


def live_note(state: str, matches: int, finished: int, multiplier: int, counts: bool) -> str:
    """Under a player's points so far: "×2 · finished", "1 of 2 finished", "not started · not added", "no match"."""
    if state == L.NO_MATCH:
        text = "no match"
    elif matches > 1 and state != L.FINISHED:
        text = f"{finished} of {matches} finished"
    else:
        text = state
    if multiplier > 1:
        text = f"×{multiplier} · {text}"
    if not counts:
        text += " · not added"
    return text


def with_live(rows: pd.DataFrame, s: L.TeamSoFar | None, p: Projected | None = None) -> pd.DataFrame:
    """The squad's rows with live_pts (the points that count: x2 for the captain; a bench player's own points) and
    live_note. Without s (no live gameweek, or a Free Hit: the table shows another squad): the rows as they are.
    Step 4.5.1 (with p): live_proj (the projection with the same multiplier) and live_proj_note ("proj 5.2")."""
    if s is None or rows.empty:
        return rows
    r = s.rows.set_index("player_id")
    pts, notes = [], []
    for pid in rows["player_id"]:
        if pid not in r.index:
            pts.append(float("nan"))
            notes.append("")
            continue
        x = r.loc[pid]
        pts.append(float(x["counted_points"] if x["counts"] else x["points"]))
        notes.append(live_note(x["state"], int(x["matches"]), int(x["finished"]), int(x["multiplier"]), bool(x["counts"])))
    out = rows.assign(live_pts=pts, live_note=notes)
    if p is None:
        return out
    q = p.rows.set_index("player_id")
    return out.assign(live_proj=[float(q.at[i, "proj"]) if i in q.index else np.nan for i in out["player_id"]],
                      live_proj_note=[str(q.at[i, "note"]) if i in q.index else "" for i in out["player_id"]])


# ---------- step 4.5.1: the projection under the points ----------

@dataclass
class Projected:
    """The saved projection next to your points so far (one live read, one squad)."""
    gameweek: int
    source: str | None  # sources.SAVED, sources.REBUILT, or None: no file the Track record scores
    rows: pd.DataFrame  # player_id, own (his projection), proj (with the multiplier of his points), note
    done: int  # the players who count whose every match has finished, or who have no match (TeamSoFar.done)
    played: int  # of those, the players with a match (a player with no match adds 0 on both sides)
    points: int  # their points that count (captain x2, x3 with Triple Captain)
    total: float  # their projection, with the same multipliers
    players: int  # the players who count (TeamSoFar.players)
    failed: bool = False  # the saved file did not load


def own_projection(proj: sources.LiveProjection | None, matches: pd.DataFrame) -> pd.Series:
    """player_id -> his saved projection for the gameweek: the sum of the file's rows for the matches FPL lists for
    him now (a double gameweek: both rows). A match postponed after the deadline drops out with its row.
    Empty without a file."""
    if proj is None or proj.source is None or proj.rows.empty or matches.empty:
        return pd.Series(dtype="float64")
    now = matches[["player_id", "fixture_id"]].astype("int64").drop_duplicates()
    rows = proj.rows.astype({"player_id": "int64", "fixture_id": "int64"}).merge(now, on=["player_id", "fixture_id"])
    return rows.groupby("player_id")["xpts"].sum()


def projected(s: L.TeamSoFar, matches: pd.DataFrame, proj: sources.LiveProjection | None) -> Projected:
    """Each pick's projection with the same multiplier as his points (step 4.5's rows): the captain's x2 (x3 with
    Triple Captain), a bench player's own. A player with no match has none. The totals: the players who count whose
    every match has finished (or who have no match), on both sides. A finished player missing from the file adds 0
    to the projection; his cell shows "proj –"."""
    source = proj.source if proj is not None else None
    own = own_projection(proj, matches)
    out = []
    for r in s.rows.itertuples(index=False):
        x = float(own.get(int(r.player_id), np.nan)) if source is not None else np.nan
        value = x * (int(r.multiplier) if r.counts else 1)
        if r.state == L.NO_MATCH:
            value, note = np.nan, ""  # step 4.5's note already says "no match"
        elif np.isnan(value):
            note = "proj –"
        else:
            note = f"proj {value:.1f}" + (" · rebuilt" if source == sources.REBUILT else "")
        out.append({"player_id": int(r.player_id), "own": x, "proj": value, "note": note})
    rows = pd.DataFrame(out, columns=["player_id", "own", "proj", "note"])
    done = (s.rows["counts"] & s.rows["state"].isin([L.FINISHED, L.NO_MATCH])).to_numpy()
    played = (s.rows["counts"] & (s.rows["state"] == L.FINISHED)).to_numpy()
    return Projected(gameweek=s.gameweek, source=source, rows=rows, done=int(done.sum()), played=int(played.sum()),
                     points=int(s.rows.loc[done, "counted_points"].sum()),
                     total=float(rows.loc[done, "proj"].fillna(0.0).sum()), players=s.players,
                     failed=bool(proj is not None and proj.failed))


def projection_text(p: Projected, gameweek: int) -> str:
    """The line's part. Every match finished: " Their projection: 33.5." (the line's points are then the same players).
    Matches left: " The 7 finished players: 30 points, projection 33.5." (the finished players only, on both sides).
    Nothing before the first of your players' matches has finished. No file: says so."""
    if p.failed:
        return " The saved projection did not load."
    if p.source is None:
        return f" No projection was saved before the GW{gameweek} deadline."
    if p.played == 0:
        return ""
    rebuilt = " (rebuilt file)" if p.source == sources.REBUILT else ""
    if p.done == p.players:
        return f" Their projection: {p.total:.1f}{rebuilt}."
    who = "player" if p.done == 1 else "players"
    return f" The {p.done} finished {who}: {_points(p.points)}, projection {p.total:.1f}{rebuilt}."
