"""Step 3e.1: one model clock per save.

The model reads "now" in four places: teams/model.py, rates/model.py, minutes/model.py and points/engine.py.
Each reads it through its own as_of helper (as_of=None means now), and each helper asks now() here.

- During a save run, the save job fixes one clock for the whole run (fixed()): its own clock, rounded down to the
  whole second (UTC). Every read in the run gets that one value, and the meta file records it (model_clock).
  Compare mode (rebuild.py) fixes the same clock again, so the run can be made again, ranges included (rule 3).
- Outside a save (the checks, the back-tests, the dashboard) nothing is fixed: now() is the real clock.

    with clock.fixed(when) as model_clock:   # the save job
        ...                                  # the model: clock.now() == model_clock everywhere
    clock.now()                              # the real clock again

The fixed value is held in a context variable, so a fixed clock in one thread does not reach another one.
Standard library and pandas only: the job and the rebuild's old checkouts import it.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Iterator

import pandas as pd

_FIXED: ContextVar[pd.Timestamp | None] = ContextVar("fpl_model_clock", default=None)


def whole_second(when) -> pd.Timestamp:
    """when as a UTC time, rounded down to the whole second. A time with no zone is UTC.
    Rounded down, so the model clock is never later than the moment it stands for."""
    ts = pd.Timestamp(when)
    ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")
    return ts.floor("s").as_unit("us")  # "us": the unit of pd.Timestamp.now, so every source gives the same value


def now() -> pd.Timestamp:
    """The model's "now" (UTC): the fixed clock inside fixed(), else the real clock."""
    value = _FIXED.get()
    return value if value is not None else pd.Timestamp.now(tz="UTC")


def fixed_value() -> pd.Timestamp | None:
    """The fixed clock, or None when no clock is fixed (outside a save run)."""
    return _FIXED.get()


@contextmanager
def fixed(when) -> Iterator[pd.Timestamp]:
    """Fix the model's clock to when, rounded down to the whole second, inside the block. Yields that value.
    The clock before the block comes back at its end, also after an error."""
    value = whole_second(when)
    token = _FIXED.set(value)
    try:
        yield value
    finally:
        _FIXED.reset(token)


def text(when) -> str:
    """The model clock as the meta file writes it: ISO time, UTC, to the second (2026-12-01T17:00:00Z)."""
    return whole_second(when).strftime("%Y-%m-%dT%H:%M:%SZ")
