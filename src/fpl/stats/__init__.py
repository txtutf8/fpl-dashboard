"""Step 4.4: our own stats, made from the match data we already save. Sphere 3 (tracking). Nothing is saved.

Use:
    from src.fpl import stats
    stats.match_stats(as_of=load.deadline(10))                 # this season, GW1 to GW9
    stats.club_defence_factor(season="2025-26")                # a past season (step 2b)
    src = stats.read(as_of, season)                            # read the files once ...
    stats.all_tables(src=src)                                  # ... and make all five tables from it

The five tables: match_stats (deserved points), club_defence_factor, player_trends, with_without, early_subs.
The step file is docs/steps/step-4.4-own-stats.md. Check: python -m src.fpl.stats.check.
"""

from .source import read, seasons, this_season
from .tables import all_tables, club_defence_factor, early_subs, match_stats, player_trends, with_without

__all__ = ["all_tables", "club_defence_factor", "early_subs", "match_stats", "player_trends", "read", "seasons",
           "this_season", "with_without"]
