"""Step 11a, chunk 5: the 10 runs of a decision. The rule is decision 10 of docs/design.md ("Decisions on the open
points"). The step file is docs/steps/step-11a-forecast-data.md.

A decision's gain is known per draw (its points in each draw minus the points of the choice it is judged against).
The page draws it as 10 runs, so the words, the colours and the margin give one count:
- N = the margin's own count, rounded down: floor(10 x the share of draws with a gain above 0). This is step 6a's
  "better in N of 10".
- N runs from the draws that come out ahead (a gain above 0): the middles of N equal slices of those draws.
- 10 - N runs from the draws that come out behind (a gain of 0 or less): the middles of 10 - N equal slices of those.
- The runs go low to high. So exactly N runs are above 0, and the others are at 0 or below.
A middle: the quantile at (k + 0.5) / n of that side's draws, k = 0 to n - 1, by the "hazen" rule: with one draw per
slice, the middle is that draw; with two, the point halfway between them. A point between two draws on one side of 0
is on the same side, so each run stays on its side.
Why not the 5%, 15% ... 95% points of all draws: at a share of 0.69 they can put 7 runs ahead when the margin says
6 of 10 (edge case E45). Rounding down leans to the cautious side by less than one run.
No draws (FPL's numbers team): no runs.

Sphere 2 (model and optimizer): numbers only. It imports nothing from the tracking or the dashboard.
"""

from __future__ import annotations

import math

import numpy as np

RUNS = 10
DECIMALS = 2  # the model team's files save each run with 2 decimals
STEP = 10 ** -DECIMALS  # a run above 0 never saves as 0: at least this


def count(share: float) -> int:
    """N: "better in N of 10", the share rounded down (step 6a's rule, the same 1e-9 as moves.Move.better_in)."""
    return math.floor(RUNS * share + 1e-9)


def _middles(values: np.ndarray, n: int) -> list[float]:
    if n <= 0:
        return []
    if not len(values):  # cannot happen when n comes from count(); kept so a run is never invented
        raise ValueError("no draws on this side of 0 for the runs")
    return [float(x) for x in np.quantile(values, (np.arange(n) + 0.5) / n, method="hazen")]


def runs(gain) -> tuple[float, ...] | None:
    """The 10 runs of a gain per draw, low to high (decision 10). None: no draws (a single number, or None)."""
    if gain is None:
        return None
    g = np.asarray(gain, dtype=float)
    if g.ndim == 0 or g.size == 0:  # one number (FPL's numbers team): no draws
        return None
    g = g.ravel()
    ahead = g > 0
    n = count(float(ahead.mean()))
    out = _middles(g[~ahead], RUNS - n) + _middles(g[ahead], n)
    return tuple(sorted(out))


def above(values) -> int:
    """How many runs are above 0 (the lime runs)."""
    return int(sum(v > 0 for v in values or ()))


def saved(values) -> list[float] | None:
    """The runs as the model team's file saves them: 2 decimals. A run above 0 saves as 0.01 at least, so the file
    keeps N runs above 0; a run at 0 or below saves at 0 or below."""
    if values is None:
        return None
    out = []
    for v in values:
        r = round(float(v), DECIMALS)
        if v > 0:
            r = max(r, STEP)
        out.append(r + 0.0)  # + 0.0: -0.0 saves as 0.0
    return out
