"""Step 4.5, chunk 3 (the numbers of the "Your team" line): your points so far this gameweek. Pure functions.

FPL's rules (FPL's rules page; the multiplier in FPL's own picks answer):
- The starting 11 count. The captain counts twice; with the Triple Captain chip ("3xc") three times.
- The bench is not added: FPL makes automatic substitutions only at the end of the gameweek. With the Bench Boost
  chip ("bboost") the bench counts too.
- If the captain does not play, FPL gives the vice-captain the captain's points at the end. Not here: the end decides.
- A player's points so far are FPL's live points, also from a match still on. A player with no match scores 0.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .status import FINISHED, NO_MATCH, Live, player_states

TRIPLE_CAPTAIN, BENCH_BOOST = "3xc", "bboost"
ROW_COLUMNS = ["player_id", "slot", "starting", "captain", "counts", "multiplier", "points", "counted_points",
               "matches", "finished", "state"]


@dataclass
class TeamSoFar:
    gameweek: int
    chip: str | None
    points: int  # the players who count: captain x2 (x3), the bench only with Bench Boost
    bench_points: int  # the bench's points so far, not added (0 with Bench Boost: they are in points)
    players: int  # the players who count: 11, or 15 with Bench Boost
    done: int  # of those: every match finished, or no match (nothing left to play)
    rows: pd.DataFrame  # ROW_COLUMNS, in FPL's order
    fetched_at: pd.Timestamp | None = None


def multiplier(starting: bool, captain: bool, chip: str | None) -> int:
    """FPL's multiplier of one pick: 0 on the bench (1 with Bench Boost), 2 for the captain (3 with Triple Captain)."""
    if not starting and chip != BENCH_BOOST:
        return 0
    if captain:
        return 3 if chip == TRIPLE_CAPTAIN else 2
    return 1


def team_so_far(picks: pd.DataFrame, chip: str | None, live: Live) -> TeamSoFar:
    """Your points so far. picks: step 1.8's picks (player_id, slot, starting, captain) at the live deadline."""
    st = player_states(live).set_index("player_id")
    pts = live.players.dropna(subset=["player_id"]).set_index("player_id")["total_points"]
    rows = []
    for p in picks.sort_values("slot").itertuples(index=False):
        pid = int(p.player_id)
        m = multiplier(bool(p.starting), bool(p.captain), chip)
        own = pts.get(pid)
        own = 0 if own is None or pd.isna(own) else int(own)
        s = st.loc[pid] if pid in st.index else None
        rows.append({"player_id": pid, "slot": int(p.slot), "starting": bool(p.starting), "captain": bool(p.captain),
                     "counts": m > 0, "multiplier": m, "points": own, "counted_points": own * m,
                     "matches": int(s["matches"]) if s is not None else 0,
                     "finished": int(s["finished"]) if s is not None else 0,
                     "state": str(s["state"]) if s is not None else NO_MATCH})
    r = pd.DataFrame(rows, columns=ROW_COLUMNS)
    counting = r[r["counts"]]
    return TeamSoFar(
        gameweek=live.gameweek, chip=chip, points=int(counting["counted_points"].sum()),
        bench_points=int(r.loc[~r["counts"], "points"].sum()), players=len(counting),
        done=int(counting["state"].isin([FINISHED, NO_MATCH]).sum()), rows=r, fetched_at=live.fetched_at)
