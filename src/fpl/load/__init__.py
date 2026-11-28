"""Step 2: data loader. Clean tables from the files in data/.

Use:
    from src.fpl import load
    load.player_gameweeks(as_of=load.deadline(9))   # GW1 to GW8 only
"""
from .loader import (
    DATA_DIR,
    deadline,
    deadline_snapshots,
    fixtures,
    gameweeks,
    load_all,
    player_gameweeks,
    players,
    teams,
)

__all__ = [
    "DATA_DIR", "deadline", "deadline_snapshots", "fixtures", "gameweeks",
    "load_all", "player_gameweeks", "players", "teams",
]
