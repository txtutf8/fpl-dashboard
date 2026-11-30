"""Step 3b: minutes. For each player and future gameweek, the chance of each minute bucket
(0, 1-59, 60-89, 90 minutes).

Use:
    from src.fpl import load
    from src.fpl.model import minutes
    minutes.minute_probs(as_of=load.deadline(13))   # every player, GW13 on, with data up to GW12
"""
from .model import COLUMNS, LABEL_COLUMNS, PROB_COLUMNS, minute_probs

__all__ = ["COLUMNS", "LABEL_COLUMNS", "PROB_COLUMNS", "minute_probs"]
