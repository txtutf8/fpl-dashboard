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
Step 6b (the transfer plan, src/fpl/optimizer/plan.py; docs/steps/step-6b-transfer-plan.md):
| beam | 20 | Plans kept after each week |
| singles | 30 | Best single moves tried per week and plan |
| pair_pool | 12 | Pairs (and triples) are made from the best 12 singles |
| max_moves | 2 | Moves per week: 1 to 3 (3 later, if the search time allows) |
| hit_min_share | 0.8 | A plan with a hit must be better in 8 of 10 |
| hit_min_gain | 2.0 | ... and gain 2.0 points or more after the hit |
Step 6b.1 (the chips, src/fpl/optimizer/chips.py; docs/steps/step-6b.1-chips.md):
| chip_min_share | 0.7 | Playing a chip now must beat waiting in 7 of 10 |
| chip_min_gain | 2.0 | ... by 2.0 points or more |
| wildcard_min_share | 0.8 | A Wildcard now must beat waiting in 8 of 10 |
| wildcard_min_gain | 6.0 | ... by 6.0 points or more over the horizon |
At a set's last deadline the margin does not apply: a chip left is lost after it.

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
MAX_MOVES = 3  # step 6b: moves per week the search can make (the step file: 3 later, if the time allows)


@dataclass(frozen=True)
class Settings:
    horizon: int
    draws: int
    seed: int
    min_share: float
    min_gain: float
    fpl_min_gain: float  # step 6a.1: the FPL's-numbers team's margin (the gain only: FPL gives one gameweek)
    start_gameweek: int | None  # step 6a.1: None = the first deadline the save job reaches
    beam: int  # step 6b: plans kept after each week
    singles: int  # step 6b: best single moves tried per week and plan
    pair_pool: int  # step 6b: pairs come from the best pair_pool singles
    max_moves: int  # step 6b: moves per week
    hit_min_share: float  # step 6b: a plan with a hit must be better in this share of the draws
    hit_min_gain: float  # step 6b: ... and gain this much after the hit
    chip_min_share: float  # step 6b.1: a chip now must beat waiting in this share of the draws
    chip_min_gain: float  # step 6b.1: ... by this many points or more
    wildcard_min_share: float  # step 6b.1: a Wildcard now must beat waiting in this share of the draws
    wildcard_min_gain: float  # step 6b.1: ... by this many points or more over the horizon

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
                start_gameweek=None if values["start_gameweek"] is None else _whole(values, "start_gameweek"),
                beam=_whole(values, "beam"), singles=_whole(values, "singles"), pair_pool=_whole(values, "pair_pool"),
                max_moves=_whole(values, "max_moves"), hit_min_share=float(values["hit_min_share"]),
                hit_min_gain=float(values["hit_min_gain"]), chip_min_share=float(values["chip_min_share"]),
                chip_min_gain=float(values["chip_min_gain"]), wildcard_min_share=float(values["wildcard_min_share"]),
                wildcard_min_gain=float(values["wildcard_min_gain"]))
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
        if s.beam < 1 or s.singles < 1:
            raise ValueError("config/optimizer.json: beam and singles must be at least 1")
        if not 1 <= s.max_moves <= MAX_MOVES:
            raise ValueError(f"config/optimizer.json: max_moves must be 1 to {MAX_MOVES}")
        if s.pair_pool < s.max_moves:
            raise ValueError("config/optimizer.json: pair_pool must be at least max_moves")
        if not 0.0 <= s.hit_min_share <= 1.0:
            raise ValueError("config/optimizer.json: hit_min_share must be 0 to 1")
        if s.hit_min_gain < 0:
            raise ValueError("config/optimizer.json: hit_min_gain must be 0 or more")
        for name in ("chip_min_share", "wildcard_min_share"):
            if not 0.0 <= getattr(s, name) <= 1.0:
                raise ValueError(f"config/optimizer.json: {name} must be 0 to 1")
        for name in ("chip_min_gain", "wildcard_min_gain"):
            if getattr(s, name) < 0:
                raise ValueError(f"config/optimizer.json: {name} must be 0 or more")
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
