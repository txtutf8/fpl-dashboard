"""Step 6a: the optimizer's settings (config/optimizer.json). The step file is docs/steps/step-6a-this-week.md.

| Setting | Start value | Meaning |
| horizon | 6 | Gameweeks counted for a transfer's gain (this one and the next 5) |
| draws | 2000 | Simulated runs per row (step 3d.1's number) |
| seed | 20261130 | Step 3d.1's seed: the same advice for the same data |
| min_share | 0.7 | Suggest a move only if it is better in at least 7 of 10 simulations |
| min_gain | 1.0 | ... and its expected gain over the horizon is at least 1.0 point |
Step 6a.1 (the model team, src/fpl/optimizer/team.py):
| fpl_min_gain | 1.0 | The FPL's-numbers team moves only if the move gains at least 1.0 point next gameweek on FPL's ep_next |
| start_gameweek | null | null: the teams start at the first deadline the save job reaches (each team's first file records it). |
|                |      | A number: no team file before that gameweek |

The start values are a guess, written down. The season replay (step 6, rule 7) tunes them later.
Every setting must be in the file: a missing one would take a default, and a later change of the default would change
the advice without a trace. From step 6a.1 the save job reads this file (the model team): it is on the hourly jobs' path.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

SETTINGS_FILE = Path(__file__).resolve().parents[3] / "config" / "optimizer.json"
LAST_GAMEWEEK = 38  # a season has 38 gameweeks


@dataclass(frozen=True)
class Settings:
    horizon: int
    draws: int
    seed: int
    min_share: float
    min_gain: float
    fpl_min_gain: float  # step 6a.1: the FPL's-numbers team's margin (the gain only: FPL gives one gameweek)
    start_gameweek: int | None  # step 6a.1: None = the first deadline the save job reaches

    @classmethod
    def from_dict(cls, values: dict) -> "Settings":
        """Settings from the file's values. Raises ValueError for a missing, unknown or out-of-range setting."""
        names = set(cls.__dataclass_fields__)
        given = set(values) - {"about"}
        missing, unknown = names - given, given - names
        if missing or unknown:
            raise ValueError(f"config/optimizer.json: missing {sorted(missing)}, unknown {sorted(unknown)}")
        s = cls(horizon=_whole(values, "horizon"), draws=_whole(values, "draws"), seed=_whole(values, "seed"),
                min_share=float(values["min_share"]), min_gain=float(values["min_gain"]),
                fpl_min_gain=float(values["fpl_min_gain"]),
                start_gameweek=None if values["start_gameweek"] is None else _whole(values, "start_gameweek"))
        if not 1 <= s.horizon <= LAST_GAMEWEEK:
            raise ValueError(f"config/optimizer.json: horizon must be 1 to {LAST_GAMEWEEK} gameweeks")
        if s.draws < 10:
            raise ValueError("config/optimizer.json: draws must be at least 10")
        if not 0.0 <= s.min_share <= 1.0:
            raise ValueError("config/optimizer.json: min_share must be 0 to 1")
        if s.min_gain < 0:
            raise ValueError("config/optimizer.json: min_gain must be 0 or more")
        if s.fpl_min_gain < 0:
            raise ValueError("config/optimizer.json: fpl_min_gain must be 0 or more")
        if s.start_gameweek is not None and not 1 <= s.start_gameweek <= LAST_GAMEWEEK:
            raise ValueError(f"config/optimizer.json: start_gameweek must be null or 1 to {LAST_GAMEWEEK}")
        return s

    def to_dict(self) -> dict:
        return asdict(self)


def _whole(values: dict, name: str) -> int:
    v = values[name]
    if isinstance(v, bool) or not isinstance(v, int):
        raise ValueError(f"config/optimizer.json: {name} must be a whole number")
    return v


def load(path: Path = SETTINGS_FILE) -> Settings:
    """The settings in config/optimizer.json (or another file, for the tests)."""
    return Settings.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
