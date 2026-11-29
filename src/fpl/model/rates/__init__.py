"""Step 3c: player rates. For each player, his shares of his team's xG and xA, his finishing factor, his chance
to reach FPL's defensive-contribution threshold, and his bonus, saves and card points per 90 minutes.

Use:
    from src.fpl import load
    from src.fpl.model import rates
    rates.player_rates(as_of=load.deadline(13))   # every player in the newest list, with data up to GW12
"""
from .model import COLUMNS, RATE_COLUMNS, dc_chance, player_rates

__all__ = ["COLUMNS", "RATE_COLUMNS", "dc_chance", "player_rates"]
