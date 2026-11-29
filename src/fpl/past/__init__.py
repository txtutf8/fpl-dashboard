"""Step 2b: past seasons 2022/23 to 2025/26 as clean tables, in the same form as step 2.

Use:
    from src.fpl import past
    past.player_gameweeks(season="2024-25")
    past.load_all("2024-25", as_of=past.deadline("2024-25", 10))   # GW1 to GW9 of 2024-25

The save job is src.fpl.past.fetch. It needs only requests, like the collector.
So the table functions (which need pandas) load only when you first use one.
"""

_TABLE_NAMES = {"COLUMNS", "deadline", "fixtures", "gameweeks", "load_all", "player_gameweeks", "players",
                "saved_seasons", "teams"}
_JOB_NAMES = {"DATA_DIR", "SEASONS", "CLUB_LIST_SEASONS"}

__all__ = sorted(_TABLE_NAMES | _JOB_NAMES)


def __getattr__(name):
    if name in _TABLE_NAMES:
        from . import tables
        return getattr(tables, name)
    if name in _JOB_NAMES:
        from . import fetch
        return getattr(fetch, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__():
    return __all__
