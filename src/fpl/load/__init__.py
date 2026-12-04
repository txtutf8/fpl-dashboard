"""Step 2: data loader. Clean tables from the files in data/.

Use:
    from src.fpl import load
    load.player_gameweeks(as_of=load.deadline(9))   # GW1 to GW8 only
    load.prices(hours=load.price_files()["hour"].max())   # step 1.9: FPL's newest price forecast
"""
from .loader import (
    DATA_DIR,
    FALL_AT,
    RISE_AT,
    UK,
    chips,
    deadline,
    deadline_snapshots,
    fixtures,
    gameweeks,
    load_all,
    next_price_change,
    player_gameweeks,
    players,
    price_files,
    prices,
    teams,
)

__all__ = [
    "DATA_DIR", "FALL_AT", "RISE_AT", "UK", "chips", "deadline", "deadline_snapshots", "fixtures", "gameweeks",
    "load_all", "next_price_change", "player_gameweeks", "players", "price_files", "prices", "teams",
]
