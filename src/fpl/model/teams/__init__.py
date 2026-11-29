"""Step 3a: team strength. Each club's goals and clean-sheet chance in every future match.
Step 3a.1 adds start ratings from last season (so GW1 works) and a goals curve with a spread setting.

Use:
    from src.fpl import load
    from src.fpl.model import teams
    teams.match_predictions(as_of=load.deadline(13))   # every match from GW13 on, with data up to GW12
    teams.team_ratings(as_of=load.deadline(13))
"""
from .model import COLUMNS, Start, TeamModel, fit, match_predictions, team_ratings

__all__ = ["COLUMNS", "Start", "TeamModel", "fit", "match_predictions", "team_ratings"]
