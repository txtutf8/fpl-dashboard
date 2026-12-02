"""Step 4.5, chunk 2: this gameweek so far. A provisional score of the saved deadline projections, read live.

How (one rule with the official score):
1. The players of the live gameweek whose every match has finished (src.fpl.live.counted). A player whose match has
   not started, or is still on, is left out, never counted as 0. A double gameweek counts when both matches finished.
2. Step 4's own row builder (rows.live_rows) on the saved results plus these players: the same saved file (main's,
   saved before the deadline, or a rebuilt file that meets rule 5), the same schedule rule (edge case D2), the same
   FPL number (ep_next saved before the deadline) and the same season average.
3. Step 4.2's own functions on the gameweek's rows: outcome_bands (the typical and the average error: ours, FPL's and
   the season average's), top_end (the top 20) and captain. Their pool rule and their sort.
So once every match has finished, the provisional score equals the official one on the same data. Only FPL's bonus
points can still change it; the official score uses the results file the collector saves after FPL's check.

Not part of the bar and never written to a record: nothing here is saved. The bar uses only the locked gameweek file.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import live as _live
from src.fpl import load

from . import metrics as _metrics
from . import rows as _rows
from . import scoreboard as _scoreboard

WHO = ("ours", "fpl", "average", "best")


@dataclass
class SoFar:
    gameweek: int
    variant: str
    has_file: bool  # the variant has a saved (or scored rebuilt) file for this gameweek
    progress: dict  # matches, finished, locked, playing, postponed (src.fpl.live.progress)
    players: int  # the players counted: the pool of the numbers below (step 4.2's rule)
    errors: dict = field(default_factory=dict)  # rmse and mae: {"ours", "fpl", "average"}
    top20: dict = field(default_factory=dict)  # average real points of each top 20: WHO
    captain: dict = field(default_factory=dict)  # WHO -> {"name", "points"} (points x 2)
    tables: dict = field(default_factory=dict)  # step 4.2's outcome_bands, top_end and captain of the gameweek
    fetched_at: pd.Timestamp | None = None


def _value(x) -> float:
    return np.nan if x is None or pd.isna(x) else float(x)


def at_deadline(gameweek: int, data_dir: Path = load.DATA_DIR) -> set[int]:
    """The gameweek's matches at its deadline: step 2's fixture list as of the deadline."""
    deadline = load.gameweeks(data_dir=data_dir).set_index("gameweek")["deadline_time"].get(gameweek)
    if deadline is None or pd.isna(deadline):
        return set()
    fx = load.fixtures(as_of=deadline, data_dir=data_dir)
    return {int(f) for f in fx.loc[fx["gameweek"] == gameweek, "fixture_id"].dropna()}


def results(live: _live.Live, data_dir: Path = load.DATA_DIR) -> pd.DataFrame:
    """Step 2's saved results, with the live gameweek's rows replaced by its counted players."""
    saved = load.player_gameweeks(data_dir=data_dir)
    saved = saved[saved["gameweek"] != live.gameweek]
    now = _live.counted(live)
    return pd.concat([saved, now], ignore_index=True) if len(saved) else now


def so_far(live: _live.Live, data_dir: Path = load.DATA_DIR, variants_file: Path | None = None,
           checker="git") -> SoFar:
    """The provisional score of main's saved projection for the live gameweek (see the module text)."""
    gw = live.gameweek
    variant = _rows.main_variant(variants_file)
    rows, notes = _rows.live_rows(data_dir, _rows.active_variants(variants_file), checker, pg=results(live, data_dir))
    has_file = (variant, gw) in set(notes.scored) | set(notes.waiting)
    rows = rows[(rows["gameweek"] == gw) & (rows["variant"] == variant)].reset_index(drop=True)
    err = _metrics.errors(rows)
    t = {"outcome_bands": _scoreboard.outcome_bands(err), "top_end": _scoreboard.top_end(err),
         "captain": _scoreboard.captain(err)}
    t = {k: v[v["gameweek"] == gw].reset_index(drop=True) for k, v in t.items()}
    out = SoFar(gw, variant, has_file, _live.progress(live, at_deadline(gw, data_dir)), 0, tables=t,
                fetched_at=live.fetched_at)
    ob = t["outcome_bands"]
    ob = ob[ob["band"] == "all"]
    if ob.empty:
        return out
    b, te, cap = ob.iloc[0], t["top_end"].iloc[0], t["captain"].iloc[0]
    out.players = int(b["rows"])
    out.errors = {m: {"ours": _value(b[m]), "fpl": _value(b[f"{m}_fpl"]), "average": _value(b[f"{m}_season_average"])}
                  for m in ("rmse", "mae")}
    out.top20 = {w: _value(te[f"{w}_top20"]) for w in WHO}
    out.captain = {w: {"name": None if pd.isna(cap[f"{w}_name"]) else str(cap[f"{w}_name"]),
                       "points": _value(cap[f"{w}_points"])} for w in WHO}
    return out
