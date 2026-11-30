"""Step 5b: one sanity rule for new player data (risks R2 and R14). Shared, like src.fpl.accepted. Standard library only.

Two users, one rule:
- The step 1 check (src.fpl.collect.check, R14): the newest daily players file, against the daily file before it.
- The save job (src.fpl.model.points.save, R2): a refresh, against the saved file it would overwrite.

New data passes when:
1. Players: the number of players did not fall by more than the limit (5% for a refresh, 10% from one day to the
   next). A rise above the limit is a note, not a problem: it means the older data missed players.
2. Clubs: all 20 clubs have players.
3. Fields: no needed field is empty. A field that only some players have (news, a flag) is empty when no row has a
   value: FPL renamed or dropped it. A field that every row must have (xpts) is empty when one row has no value.
4. Age (only where a clock matters: the save): the newest input is less than 6 hours old.

problems() gives the problems and the notes as short sentences. No problem: the data passes.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from datetime import datetime, timedelta

CLUBS = 20  # Premier League clubs
REFRESH_MAX_DROP = 0.05  # rule 2 (R2): a refresh keeps 95%+ of the saved file's players
DAILY_MAX_DROP = 0.10  # rule 4 (R14): a daily file keeps 90%+ of the day before's players
MAX_AGE = timedelta(hours=6)  # rule 2: the newest input of a refresh

# The fields of FPL's player list that the model or the Track record reads: FPL's name -> step 2's players column.
# ep_next is FPL's own projection: the Track record's benchmark (the bar, config/bar.json).
# Not here: web_name and selected_by_percent (shown only), the set-piece orders (no variant uses them yet; INFO in
# step 1's check).
MODEL_FIELDS = {
    "id": "player_id",
    "code": "player_code",
    "team": "team_id",
    "element_type": "position",
    "now_cost": "price",
    "status": "status",
    "chance_of_playing_next_round": "chance_next",
    "news": "news",
    "ep_next": "ep_next",
}


def is_empty(value) -> bool:
    """None, "" (or only spaces) and NaN are empty. 0 is a value."""
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    return isinstance(value, float) and math.isnan(value)


def empty_fields(rows: list[Mapping], some_row: Iterable[str] = (), every_row: Iterable[str] = ()) -> list[str]:
    """The needed fields that are empty, as sentences.
    some_row: a field that only some rows have. Empty when no row has a value (also when no row has the field).
    every_row: a field that every row must have. Empty when one row has no value."""
    out = []
    for name in some_row:
        if not any(not is_empty(r.get(name)) for r in rows):
            out.append(f"{name} is empty in every row (FPL may have renamed or dropped it)")
    for name in every_row:
        n = sum(1 for r in rows if is_empty(r.get(name)))
        if n:
            out.append(f"{name} is empty in {n:,} of {len(rows):,} rows")
    return out


def problems(players: int, clubs: Iterable, before: int | None, max_drop: float, empty: Iterable[str] = (),
             newest_at: datetime | None = None, now: datetime | None = None, what: str = "the older data"
             ) -> tuple[list[str], list[str]]:
    """The sanity rule. Returns (problems, notes).
    players: the number of players in the new data. clubs: the clubs that have players (any ids).
    before: the number of players in the older data (None: nothing to compare, rule 1 is skipped).
    max_drop: the largest allowed fall (0.05 = 5%). empty: the sentences of empty_fields().
    newest_at, now: the save time of the newest input and the job's clock (rule 4 only when both are given).
    what: the older data's name in the sentences."""
    found, notes = [], []
    if before:
        change = (players - before) / before
        text = f"{before:,} players in {what}, {players:,} now"
        if change < -max_drop:
            found.append(f"the player count fell by {-change:.1%} ({text}); the limit is {max_drop:.0%}")
        elif change > max_drop:
            notes.append(f"the player count rose by {change:.1%} ({text}): {what} missed players")
    have = len({c for c in clubs if not is_empty(c)})
    if have < CLUBS:
        found.append(f"{have} of {CLUBS} clubs have players")
    found += list(empty)
    if newest_at is not None and now is not None and now - newest_at >= MAX_AGE:
        hours = (now - newest_at).total_seconds() / 3600
        found.append(f"the newest data is {hours:.1f} hours old (saved {newest_at:%a %d %b %H:%M} UTC); "
                     f"the limit is {MAX_AGE.total_seconds() / 3600:.0f} hours")
    return found, notes
