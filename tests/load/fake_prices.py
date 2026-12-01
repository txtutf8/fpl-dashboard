"""Step 1.9: fake hour files of FPL's price forecast, written by the collector itself (collector.save_prices).

Used by the loader tests, the score tests (tests/record) and the dashboard tests (tests/app).
An element is a player as FPL's bootstrap-static gives him, with only the fields the hour file saves.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from src.fpl.collect import collector


def element(pid: int, cost: int, tonight: float, likelihood: int = 0, locked: str | None = None,
            calibrating: bool = False, later: float | None = None) -> dict:
    """One player. tonight: FPL's projected percent for tonight (offset 0). later: for the next two nights."""
    later = tonight if later is None else later
    return {
        "id": pid, "code": 9000 + pid, "now_cost": cost, "price_change_percent": f"{tonight * 0.9:.1f}",
        "price_change_hourly_rate": 100, "price_change_locked_until": locked, "price_change_calibrating": calibrating,
        "price_change_projections": [
            {"offset": 0, "projected_percent": f"{tonight:.1f}", "likelihood": likelihood},
            {"offset": 1, "projected_percent": f"{later:.1f}", "likelihood": likelihood},
            {"offset": 2, "projected_percent": f"{later:.1f}", "likelihood": likelihood},
        ],
        "transfers_in_event": 1000 + pid, "transfers_out_event": 500, "selected_by_percent": "12.5",
    }


def at(year: int, month: int, day: int, hour: int, minute: int = 7) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=timezone.utc)


def write(data_dir: Path, when: datetime, elements: list[dict]) -> Path:
    """The hour file of a collector run at this time. Returns its path."""
    lines = collector.save_prices({"elements": elements}, when, Path(data_dir))
    assert lines and lines[0].startswith("price forecast"), lines
    return collector.price_path(Path(data_dir), when)
