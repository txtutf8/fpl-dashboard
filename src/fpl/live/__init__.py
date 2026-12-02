"""Step 4.5: this gameweek so far, read live from FPL. Nothing is saved: not in data/, not in any file.

Use:
    from src.fpl import live
    gw = live.live_gameweek(load.gameweeks(), newest_saved, now)   # None outside a live gameweek: fetch nothing
    now = live.fetch(gw)                  # event/{gw}/live/ and fixtures/?event={gw}, cleaned
    live.counted(now)                     # the players whose every match has finished (step 2's player_gameweeks form)
    live.progress(now, at_deadline)       # matches finished, locked and postponed
    live.team_so_far(picks, chip, now)    # your points so far (step 1.8's picks)

The model never uses these numbers. Tracking scores them (src.fpl.record.live), the dashboard shows them.
Sphere 1 (data): it imports nothing from the model, the tracking or the dashboard (tests/test_spheres.py).
Not on the hourly jobs' path: only the dashboard uses it.
"""
from .read import NO_ANSWER, UNEXPECTED, LiveError, fetch, picks
from .score import BENCH_BOOST, TRIPLE_CAPTAIN, TeamSoFar, multiplier, team_so_far
from .status import FINISHED, NO_MATCH, NOT_STARTED, PLAYING, Live, counted, live_gameweek, player_states, progress
from .tables import FIXTURE_COLUMNS

__all__ = [
    "BENCH_BOOST", "FINISHED", "FIXTURE_COLUMNS", "Live", "LiveError", "NO_ANSWER", "NO_MATCH", "NOT_STARTED",
    "PLAYING", "TRIPLE_CAPTAIN", "TeamSoFar", "UNEXPECTED", "counted", "fetch", "live_gameweek", "multiplier", "picks",
    "player_states", "progress", "team_so_far",
]
