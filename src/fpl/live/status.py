"""Step 4.5, chunk 1: where the gameweek stands. Pure functions on step 2's saved tables and FPL's live answers.

- live_gameweek(): the gameweek being played, from saved data only. So outside a live gameweek nothing is fetched.
- player_states(): each player's matches this gameweek, and how many have started and finished.
- counted(): the players whose every match has finished (finished_provisional). Only they enter the provisional score:
  a player whose match has not started, or is still on, is left out, never counted as 0. A double gameweek counts
  when both matches have finished. A player with no match (a blank, or a postponed match) is left out too.
- progress(): matches finished and locked, and the matches postponed since the deadline.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

NO_MATCH, NOT_STARTED, PLAYING, FINISHED = "no match", "not started", "playing", "finished"


@dataclass
class Live:
    """FPL's live answers about one gameweek, cleaned (tables.py). Nothing here is saved."""
    gameweek: int
    players: pd.DataFrame  # step 2's player_gameweeks form: one row per player, his stats so far
    matches: pd.DataFrame  # player_id, fixture_id: each player's matches this gameweek
    fixtures: pd.DataFrame  # tables.FIXTURE_COLUMNS: the gameweek's matches now
    fetched_at: pd.Timestamp | None = None


def live_gameweek(gameweeks: pd.DataFrame, newest_saved: int | None, now: pd.Timestamp) -> int | None:
    """The gameweek being played: the newest gameweek whose deadline has passed, while its results are not saved.
    gameweeks: step 2's table (gameweek, deadline_time). newest_saved: the newest gameweek with a saved results file
    (the collector saves it once FPL marks the gameweek finished and checked). None: no live gameweek (before the
    first deadline, or the newest gameweek's results are saved)."""
    if gameweeks is None or gameweeks.empty:
        return None
    passed = gameweeks.dropna(subset=["gameweek", "deadline_time"])
    passed = passed[passed["deadline_time"] <= now]
    if passed.empty:
        return None
    gw = int(passed["gameweek"].max())
    return gw if newest_saved is None or gw > int(newest_saved) else None


def player_states(live: Live) -> pd.DataFrame:
    """One row per player in FPL's live answer: matches (this gameweek), started, finished (finished_provisional),
    locked (finished), and state: "no match", "not started", "playing" (a match started, not all finished) or
    "finished" (every match finished). A match that FPL's fixture list no longer has counts as not started."""
    fx = live.fixtures.dropna(subset=["fixture_id"]).astype({"fixture_id": "int64"}).set_index("fixture_id")
    m = live.matches.assign(
        started=live.matches["fixture_id"].map(fx["started"]).fillna(False).astype(bool),
        finished=live.matches["fixture_id"].map(fx["finished_provisional"]).fillna(False).astype(bool),
        locked=live.matches["fixture_id"].map(fx["finished"]).fillna(False).astype(bool))
    per = m.groupby("player_id").agg(matches=("fixture_id", "size"), started=("started", "sum"),
                                     finished=("finished", "sum"), locked=("locked", "sum"))
    ids = live.players["player_id"].dropna().astype("int64")
    out = per.reindex(ids.to_numpy(), fill_value=0).astype("int64").rename_axis("player_id").reset_index()
    out["state"] = [NO_MATCH if n == 0 else FINISHED if f == n else NOT_STARTED if s == 0 else PLAYING
                    for n, s, f in zip(out["matches"], out["started"], out["finished"])]
    return out


def counted(live: Live) -> pd.DataFrame:
    """The rows of live.players whose every match has finished (1 match or more): the provisional score's players."""
    st = player_states(live)
    done = set(st.loc[st["state"] == FINISHED, "player_id"])
    p = live.players
    return p[p["player_id"].isin(done)].reset_index(drop=True)


def progress(live: Live, at_deadline=()) -> dict:
    """matches (in the gameweek now), finished (finished_provisional), locked (finished), playing (started, not
    finished), and postponed: the matches of the gameweek at the deadline (at_deadline: fixture IDs, step 2's list as
    of the deadline) that FPL's list for the gameweek no longer has."""
    fx = live.fixtures
    now = set(fx["fixture_id"].dropna().astype(int))
    fin = fx["finished_provisional"].fillna(False).astype(bool)
    return {"matches": len(fx), "finished": int(fin.sum()), "locked": int(fx["finished"].fillna(False).astype(bool).sum()),
            "playing": int((fx["started"].fillna(False).astype(bool) & ~fin).sum()),
            "postponed": len({int(f) for f in at_deadline} - now)}
