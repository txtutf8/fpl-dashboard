"""Step 3d.1: a confidence label for every projection: high, medium or low, and one short reason.

The label says how much data the projection stands on (the step file is docs/steps/step-3d.1-ranges.md).
Rules, in this order (the first that applies gives the reason):
- low, "new player": no match in the history (this season and the saved past seasons): a new signing or a new
  young player. His minutes and rates start from the averages of his price band and position (step 3b.1).
- low, "absence": he is out now, or the match is one of his first MATCHES_BACK matches back from an absence
  (step 3b.1's absence: a regular starter's run of 0-minute matches, or an FPL flag).
- low, "few minutes": fewer than FEW_MINUTES minutes in the history, and at least a FEW_MINUTES_PLAY chance to play.
  His rates stand on few minutes. A player who will hardly play is not low: his projection is near 0 either way.
- medium, "rotation": his chance of 60+ minutes is between ROTATION[0] and ROTATION[1].
- high: everything else. The reason is empty.

The limits come from the plan. One change, from the back-test (30 Nov 2026): "few minutes" needs a 20%+ chance to play.
Without it, 40% of all rows were "few minutes", mostly bench players whose small projections had small errors, and
the low label had less error than the high label (1.25 against 2.40 points). See the step file.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

HIGH, MEDIUM, LOW = "high", "medium", "low"
LEVELS = (HIGH, MEDIUM, LOW)
NEW_PLAYER, ABSENCE, FEW, ROTATION_REASON = "new player", "absence", "few minutes", "rotation"
REASONS = (NEW_PLAYER, ABSENCE, FEW, ROTATION_REASON)
MATCHES_BACK = 3  # low in the first 3 matches after an absence
FEW_MINUTES = 450  # low with fewer minutes than this in the history ...
FEW_MINUTES_PLAY = 0.2  # ... and at least this chance to play
ROTATION = (0.3, 0.7)  # medium: a chance of 60+ minutes in this range
INPUTS = ["history_matches", "absence_len", "match_back", "minutes_sample", "p_0", "p_60_89", "p_90"]


def settings() -> dict:
    """The label's limits. The save job writes them into each meta file."""
    return {"matches_back": MATCHES_BACK, "few_minutes": FEW_MINUTES, "few_minutes_play": FEW_MINUTES_PLAY,
            "rotation": list(ROTATION)}


def label(rows: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """The confidence (high, medium, low) and its reason ("" for high) for each row.
    rows: INPUTS (step 3b's minute_probs columns and step 3c's minutes_sample)."""
    n = len(rows)
    conf = np.full(n, HIGH, dtype=object)
    reason = np.full(n, "", dtype=object)
    if n == 0:
        return conf, reason

    def num(name):
        return pd.to_numeric(rows[name], errors="coerce").to_numpy(float)

    start = num("p_60_89") + num("p_90")
    rotation = (start >= ROTATION[0]) & (start <= ROTATION[1])
    few = (num("minutes_sample") < FEW_MINUTES) & (1 - num("p_0") >= FEW_MINUTES_PLAY)
    back = num("match_back")
    absence = (num("absence_len") > 0) & (back <= MATCHES_BACK)  # match_back 0 = he is still out
    new = num("history_matches") == 0
    for mask, level, why in ((rotation, MEDIUM, ROTATION_REASON), (few, LOW, FEW), (absence, LOW, ABSENCE),
                             (new, LOW, NEW_PLAYER)):  # later rules win: the reason is the first rule in the list
        conf[mask], reason[mask] = level, why
    return conf, reason
