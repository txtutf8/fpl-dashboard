"""Step 4: the Track record. How good the projections were, and where they were wrong.

Use:
    from src.fpl import record
    t = record.tables("live")         # the frozen projections saved at real deadlines (from GW13)
    t = record.tables("backtest")     # step 3d's back-test: past gameweeks, made afterwards (about 1 minute)
    t["summary"], t["errors"], t["calibration"], ...

Each call gives one dict with step 4's eight tables (TABLES): errors, summary, variant_comparison, calibration,
pick_quality, bias_by_position, biggest_misses and luck. And step 4.2's five scoreboard tables (SCOREBOARD): ranges,
outcome_bands, top_end, captain and bar_status (scoreboard.py). Every table has the columns record ("live" or
"backtest"), variant and season. Live and back-test rows never mix: each record is built alone.
The back-test is in-sample: main's settings were chosen on its rows (risk R4). The live record is the clean test.

Step 1.9: prices.score() scores FPL's own price forecast against the real price changes (prices.py). It reads step 2's
price tables only; it is not part of the thirteen tables.

Step 11.1a: parts.table() and parts.season() split each player's FPL points per gameweek into eight parts, from FPL's
own breakdown in the results files (parts.py). Not part of the thirteen tables either.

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
from . import scoreboard as _scoreboard
from .luck import COLUMNS as LUCK_COLUMNS
from .metrics import COLUMNS, REASONS, TABLES
from .scoreboard import BAR_FILE, IN_SAMPLE
from .scoreboard import COLUMNS as SCOREBOARD_COLUMNS
from .scoreboard import TABLES as SCOREBOARD

__all__ = ["BAR_FILE", "COLUMNS", "IN_SAMPLE", "LUCK_COLUMNS", "REASONS", "SCOREBOARD", "SCOREBOARD_COLUMNS", "TABLES",
           "Record", "backtest_record", "build", "live_record", "tables"]


@dataclass
class Record:
    """One record: its kind, the scored rows, the tables, and (live only) the notes on what was left out."""
    kind: str
    rows: pd.DataFrame
    tables: dict = field(default_factory=dict)
    notes: _rows.Notes | None = None
    main: str = "main"
    stats: dict = field(default_factory=dict)  # season -> player stats (for the luck table and the repeat test)
    bar: dict | None = None  # step 4.2: config/bar.json, if it exists and is valid
    bar_problems: list = field(default_factory=list)  # step 4.2: what is wrong with config/bar.json


def build(rows: pd.DataFrame, kind: str, main: str, stats: dict, variant_names: list[str],
          info: dict | None = None, bar: dict | None = None, missing=(),
          missing_captains: dict | None = None) -> dict[str, pd.DataFrame]:
    """The thirteen tables of one record from its scored rows: step 4's eight and step 4.2's five.
    missing (step 3e, live only): (record, variant, season, gameweek) with results but no file: a fail in the bar.
    missing_captains (step 4.6, live only): (season, gameweek) -> FPL's captain there, for the captain total rule."""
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
        **_scoreboard.build(rows, err, bar, missing, missing_captains),
    }


def live_record(data_dir: Path = load.DATA_DIR, variants_file: Path | None = None, bar_file: Path | None = None,
                checker="git") -> Record:
    """The live record: the projections saved before real deadlines (and step 3e's rebuilt files for gameweeks with
    no saved file), against the results.
    bar_file: the bar (step 4.2); default config/bar.json. No file: no bar_status rows.
    checker: how to find a gameweek's live commit for rebuilt files (rows.rebuilt_files); default: git."""
    bar, problems = _scoreboard.load_bar(bar_file)
    active = _rows.active_variants(variants_file)
    rows, notes = _rows.live_rows(data_dir, active, checker)
    main = _rows.main_variant(variants_file)
    names = sorted(set(rows["variant"]) | {v.name for v in active})
    season = _rows.season_name(load.gameweeks(data_dir=data_dir))
    pg = load.player_gameweeks(data_dir=data_dir)
    stats = {season: pg} if len(pg) else {}
    info = {k: v for k, v in _rows.player_info(data_dir, past_seasons=False).items() if k == season}
    missing = [("live", v, season, g) for v, g in notes.missing]
    captains = {}  # step 4.6: FPL's captain where we have no file (our captain counts 0 there)
    if bar is not None and bar.get("total_rules") and missing:
        captains = {(season, g): c for g, c in _rows.fpl_captains({g for _, g in notes.missing}, data_dir, pg).items()}
    return Record("live", rows, build(rows, "live", main, stats, names, info, bar, missing, captains), notes, main,
                  stats, bar, problems)


def backtest_record(data_dir: Path = load.DATA_DIR, variants_file: Path | None = None,
                    bt: pd.DataFrame | None = None, bar_file: Path | None = None, ranges: bool = True) -> Record:
    """The back-test record: step 3d's back-test, one set of rows per active variant.
    bt: step 3d's back-test rows, if already made (src.fpl.model.points.backtest.backtest()); it takes about 1 minute.
    ranges: step 3d.1's ranges for the scoreboard (about 40 seconds more per variant). bar_file: as live_record."""
    if bt is None:
        from src.fpl.model.points import backtest
        bt = backtest.backtest(data_dir)
    bar, problems = _scoreboard.load_bar(bar_file)
    active = _rows.active_variants(variants_file)
    info = _rows.player_info(data_dir)
    rows = _rows.backtest_rows(bt, active, info, ranges)
    seasons = set(rows["season"]) if len(rows) else set()
    stats = {s: t for s, t in _rows.stats_by_season(data_dir).items() if s in seasons}
    main = _rows.main_variant(variants_file)
    return Record("backtest", rows, build(rows, "backtest", main, stats, [v.name for v in active], info, bar), None,
                  main, stats, bar, problems)


def tables(kind: str = "live", data_dir: Path = load.DATA_DIR, variants_file: Path | None = None,
           bt: pd.DataFrame | None = None, bar_file: Path | None = None) -> dict[str, pd.DataFrame]:
    """The thirteen tables of one record (TABLES and SCOREBOARD): kind "live" or "backtest"."""
    if kind == "live":
        return live_record(data_dir, variants_file, bar_file).tables
    if kind == "backtest":
        return backtest_record(data_dir, variants_file, bt, bar_file).tables
    raise ValueError(f"kind must be one of {_rows.RECORDS}, not {kind!r}.")
