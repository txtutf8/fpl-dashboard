"""Step 1.8: your team, read live from FPL. Nothing is saved: not in data/, not in any file.

Use:
    from src.fpl import team
    team_id = team.read_id()              # the FPL_TEAM_ID environment variable (the app passes its secret)
    answers = team.fetch(team_id)         # FPL's answers, cleaned: no ID, no name, no rank
    mine = team.build(answers, prices_now)   # prices_now: player_id -> price now in £m (step 2's newest list)
    mine.squad, mine.bank, mine.squad_value, mine.free_transfers, mine.chips
    answers.automatic_subs                # step 4.6: FPL's automatic substitutions in the last gameweek

Sphere 1 (data): it imports nothing from the model, the tracking or the dashboard (tests/test_spheres.py).
Not on the hourly jobs' path: only the dashboard uses it.
"""
from .compute import CHIP_NAMES, FreeTransfers, Team, build, chip_name, chips, free_transfers, selling_price
from .read import BAD_ID, ENV, NO_ANSWER, NO_TEAM, TeamError, fetch, read_id
from .tables import SUB_COLUMNS, Answers, Settings

__all__ = [
    "Answers", "BAD_ID", "CHIP_NAMES", "ENV", "FreeTransfers", "NO_ANSWER", "NO_TEAM", "SUB_COLUMNS", "Settings", "Team",
    "TeamError", "build", "chip_name", "chips", "fetch", "free_transfers", "read_id", "selling_price",
]
