"""Step 6a: the optimizer's first part, this week. The step file is docs/steps/step-6a-this-week.md.

For your squad: the best 11, the bench order, the captain and vice, and the best single transfer, or "hold".
Each choice shows its gain and "better in N of 10 simulations" (step 6, rules 1 and 2).

Use:
    from src.fpl import optimizer
    settings = optimizer.load_settings()            # config/optimizer.json
    squad = optimizer.Squad(player_ids, selling, bank, free_transfers, gameweek)
    advice = optimizer.advise(squad, players, rows, made_for, engine_settings, settings, price_marks, not_buyable)
    advice.lineup.starters, advice.lineup.bench, advice.lineup.captain, advice.suggested, advice.moves

Sphere 2 (model and optimizer): it reads the model's rows and changes none of them. It imports nothing from the
tracking or the dashboard, and it never reads FPL: your team comes in as an argument (tests/test_spheres.py).
Not on the hourly jobs' path: only the dashboard uses it.
"""
from .advice import HOLD, MOVE, NO_LINEUP, NO_MOVE, Advice, Squad, advise, horizon
from .lineup import Entry, Lineup, best_eleven
from .moves import Move
from .settings import SETTINGS_FILE, Settings
from .settings import load as load_settings

__all__ = ["Advice", "Entry", "HOLD", "Lineup", "MOVE", "Move", "NO_LINEUP", "NO_MOVE", "SETTINGS_FILE", "Settings",
           "Squad", "advise", "best_eleven", "horizon", "load_settings"]
