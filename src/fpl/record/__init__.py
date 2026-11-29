"""Step 4: the Track record. How good the projections were, and where they were wrong.

Use:
    from src.fpl import record
    t = record.tables("live")         # the frozen projections saved at real deadlines (from GW13)
    t = record.tables("backtest")     # step 3d's back-test: past gameweeks, made afterwards (about 1 minute)
    t["summary"], t["errors"], t["calibration"], ...

Each call gives one dict with the tables errors, summary, variant_comparison, calibration, pick_quality,
bias_by_position, biggest_misses and luck. Every table has the columns record ("live" or "backtest"),
variant and season. Live and back-test rows never mix: each record is built alone.

The check: python -m src.fpl.record.check
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from src.fpl import load

from . import luck as _luck
from . import rows as _rows
from . import metrics as _metrics
from .luck import COLUMNS as LUCK_COLUMNS
from .metrics import COLUMNS, REASONS, TABLES

__all__ = ["COLUMNS", "LUCK_COLUMNS", "REASONS", "TABLES", "Record", "backtest_record", "build", "live_record",
           "tables"]


@dataclass
class Record:
    """One record: its kind, the scored rows, the tables, and (live only) the notes on what was left out."""
    kind: str
    rows: pd.DataFrame
    tables: dict = field(default_factory=dict)
    notes: _rows.Notes | None = None
    main: str = "main"
    stats: dict = field(default_factory=dict)  # season -> player stats (for the luck table and the repeat test)


def build(rows: pd.DataFrame, kind: str, main: str, stats: dict, variant_names: list[str],
          info: dict | None = None) -> dict[str, pd.DataFrame]:
    """The eight tables of one record from its scored rows."""
    if len(rows) and set(rows["record"]) != {kind}:
        raise ValueError(f"The {kind} record got rows of another record: {sorted(set(rows['record']))}.")
    err = _metrics.errors(rows)
    return {
        "errors": err,
        "summary": _metrics.summary(err),
        "variant_comparison": _metrics.variant_comparison(err, main),
        "calibration": _metrics.calibration(err),
        "pick_quality": _metrics.pick_quality(err),
        "bias_by_position": _metrics.bias_by_position(err),
        "biggest_misses": _metrics.biggest_misses(err),
        "luck": _luck.table(err, stats, kind, variant_names, info),
    }


def live_record(data_dir: Path = load.DATA_DIR, variants_file: Path | None = None) -> Record:
    """The live record: the projections saved before real deadlines, against the results."""
    rows, notes = _rows.live_rows(data_dir)
    main = _rows.main_variant(variants_file)
    names = sorted(set(rows["variant"]) | {v.name for v in _rows.active_variants(variants_file)})
    season = _rows.season_name(load.gameweeks(data_dir=data_dir))
    pg = load.player_gameweeks(data_dir=data_dir)
    stats = {season: pg} if len(pg) else {}
    info = {k: v for k, v in _rows.player_info(data_dir, past_seasons=False).items() if k == season}
    return Record("live", rows, build(rows, "live", main, stats, names, info), notes, main, stats)


def backtest_record(data_dir: Path = load.DATA_DIR, variants_file: Path | None = None,
                    bt: pd.DataFrame | None = None) -> Record:
    """The back-test record: step 3d's back-test, one set of rows per active variant.
    bt: step 3d's back-test rows, if already made (src.fpl.model.points.backtest.backtest()); it takes about 1 minute."""
    if bt is None:
        from src.fpl.model.points import backtest
        bt = backtest.backtest(data_dir)
    active = _rows.active_variants(variants_file)
    info = _rows.player_info(data_dir)
    rows = _rows.backtest_rows(bt, active, info)
    seasons = set(rows["season"]) if len(rows) else set()
    stats = {s: t for s, t in _rows.stats_by_season(data_dir).items() if s in seasons}
    main = _rows.main_variant(variants_file)
    return Record("backtest", rows, build(rows, "backtest", main, stats, [v.name for v in active], info), None,
                  main, stats)


def tables(kind: str = "live", data_dir: Path = load.DATA_DIR, variants_file: Path | None = None,
           bt: pd.DataFrame | None = None) -> dict[str, pd.DataFrame]:
    """The eight tables of one record: kind "live" or "backtest"."""
    if kind == "live":
        return live_record(data_dir, variants_file).tables
    if kind == "backtest":
        return backtest_record(data_dir, variants_file, bt).tables
    raise ValueError(f"kind must be one of {_rows.RECORDS}, not {kind!r}.")
