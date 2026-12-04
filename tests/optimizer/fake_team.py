"""Step 6a.1: hand-made worlds for the model team (src/fpl/optimizer/team.py). No real team ID and no real manager's
data: every player, club and number is made up.

The world is step 6a's engine world (fake_optimizer.py: 8 clubs, 23 players, GW13 to GW19 with a double in GW14 and a
blank in GW15), with the columns of step 2's player list that the model team reads: FPL's ep_next (a made-up number
per player), the flag (status, chance), the list's save time and source.
"""

from __future__ import annotations

from dataclasses import replace

import pandas as pd

import fake_optimizer as fake
from src.fpl.model.points import engine
from src.fpl.optimizer import Settings
from src.fpl.optimizer import team as T

SETTINGS = Settings(horizon=6, draws=200, seed=20261130, min_share=0.7, min_gain=1.0, fpl_min_gain=1.0,
                    start_gameweek=None,
                    beam=20, singles=30, pair_pool=12, max_moves=2, hit_min_share=0.8, hit_min_gain=2.0,
                    chip_min_share=0.7, chip_min_gain=2.0, wildcard_min_share=0.8, wildcard_min_gain=6.0)
DEADLINES = {g: pd.Timestamp(f"2026-12-{d:02d}T11:00Z") for g, d in ((13, 5), (14, 12), (15, 19), (16, 26))}
LIST_SAVED = pd.Timestamp("2026-12-01T05:00Z")
# FPL's made-up ep_next: the strong cheap midfielder is FPL's top pick too.
EP_NEXT = {pid: round(2.0 + 10 * xg, 1) for pid, (_, _, _, _, xg, _) in fake.WORLD.items()}


def players(world: dict | None = None, hidden=fake.HIDDEN, scale: float = 1.0, ep: dict | None = None,
            flags: dict | None = None, prices: dict | None = None, drop=()) -> pd.DataFrame:
    """Step 2's newest player list. scale: every price times this (rounded to £0.1m). prices: player_id -> £m (after
    the scale). flags: player_id -> (status, chance). drop: players not in the list."""
    p = fake.players(world, hidden)
    p["price"] = (p["price"] * scale).round(1)
    if prices:
        p["price"] = [prices.get(i, x) for i, x in zip(p["player_id"], p["price"])]
    p = p[~p["player_id"].isin(drop)].reset_index(drop=True)
    ep = EP_NEXT if ep is None else ep
    flags = flags or {}
    p["ep_next"] = p["player_id"].map(ep)
    p["status"] = [flags.get(i, (s, None))[0] for i, s in zip(p["player_id"], p["status"])]
    p["chance_next"] = [flags.get(i, (None, None))[1] for i in p["player_id"]]
    return p.assign(saved_at=LIST_SAVED, source="daily")


def chip_windows(rows=None) -> pd.DataFrame:
    """Step 6b.1: FPL's chip windows as step 2's load.chips gives them (name, start, stop). Default: the 2026/27 sets."""
    rows = FPL_CHIPS if rows is None else rows
    return pd.DataFrame(rows, columns=["name", "start", "stop"]).astype({"name": "string", "start": "Int64",
                                                                         "stop": "Int64"})


# The 2026/27 windows (FPL's chips list, checked 3 Dec 2026): set 1 to GW19, set 2 from GW20.
FPL_CHIPS = [("wildcard", 2, 19), ("freehit", 2, 19), ("bboost", 1, 19), ("3xc", 1, 19),
             ("wildcard", 20, 38), ("freehit", 20, 38), ("bboost", 20, 38), ("3xc", 20, 38)]


def world(gameweek: int = 13, settings: Settings = SETTINGS, drop_rows=(), chips=None, **kw) -> T.World:
    """The model team's world at one deadline. drop_rows: players with no match rows (no projection).
    chips (step 6b.1): FPL's chip windows (chip_windows()); None: no chips."""
    rows = fake.engine_rows()
    rows = rows[~rows["player_id"].isin(drop_rows)].reset_index(drop=True)
    return T.World(gameweek, DEADLINES[gameweek], players(**kw), rows, engine.SETTINGS, settings, chip_windows=chips)


def state(squad=fake.WORLD_SQUAD, bank: int = 5, free: int = 1, buy: dict | None = None, start: int = 12,
          state_from: int | None = 12) -> T.State:
    """A team at a deadline: the world squad bought at today's prices (or `buy`, £0.1m), with this bank (£0.1m)."""
    prices = {p: int(round(fake.WORLD[p][3] * 10)) for p in squad}
    prices.update(buy or {})
    return T.State(list(squad), prices, bank, free, start, state_from, [], None)


def with_settings(**changes) -> Settings:
    return replace(SETTINGS, **changes)
