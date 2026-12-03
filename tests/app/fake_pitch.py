"""A fake world for step 6a's page tests: a full squad of 15 that step 2's list knows, so the pitch shows.

It is the engine world of the optimizer's tests (tests/optimizer/fake_optimizer.py: 8 clubs, 23 made-up players,
GW13 to GW19 with a double and a blank), run through the real engine (step 3d) and its ranges and labels (step 3d.1).
So the page runs the real optimizer on real-shaped rows, and the projections table matches the rows.
- FPL flags defender 105: doubtful, 75%, with news.
- Midfielder 201 (Star Mid) is strong and cheap: the clear move.
- Midfielder 203 is hidden by FPL: never bought.
FPL's answers (tests/team/fake_fpl.py's helpers): a team from GW1 with this squad at the GW12 deadline, no transfers.
No real team ID and no real manager's data.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "optimizer"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "team"))

import fake_fpl  # noqa: E402
import fake_optimizer as world  # noqa: E402

from app import sources  # noqa: E402
from src.fpl.model.points import engine  # noqa: E402

MADE_FOR = 13
SAVED = pd.Timestamp("2026-08-12 05:00", tz="UTC")
SHORT = {1: "ARS", 2: "CHE", 3: "FUL", 4: "LIV", 5: "MCI", 6: "NEW", 7: "TOT", 8: "WHU"}
FLAGGED = {105: ("d", 75, "Knee injury - 75% chance of playing")}
SLOTS = list(world.WORLD_SQUAD)  # FPL's order: the 11 FPL starts, then the bench (only the tab's table uses it)
CAPTAIN, VICE = 113, 108


def players(flags: dict | None = None) -> pd.DataFrame:
    p = world.players()
    p = p.assign(news="", chance_next=pd.array([pd.NA] * len(p), dtype="Int64"), selected_pct=5.0, saved_at=SAVED)
    for pid, (status, chance, news) in (FLAGGED if flags is None else flags).items():
        p.loc[p["player_id"] == pid, ["status", "news"]] = [status, news]
        p.loc[p["player_id"] == pid, "chance_next"] = chance
    return p


def teams() -> pd.DataFrame:
    return pd.DataFrame([{"team_id": t, "name": s, "short_name": s} for t, s in SHORT.items()])


def projection_data(rows: pd.DataFrame | None = None, flags: dict | None = None,
                    engine_rows: bool = True) -> sources.ProjectionData:
    """sources.ProjectionData as the page makes it: the engine's projections with ranges and labels, its value
    table, and (step 6a) the engine's rows. engine_rows=False: a page without them."""
    rows = world.engine_rows() if rows is None else rows
    plist = players(flags)
    inputs = engine.Inputs(MADE_FOR, rows, plist)
    proj = engine.project(inputs, "main", engine.SETTINGS)
    mins = rows[["player_id", "gameweek"]].drop_duplicates().assign(expected_minutes=70.0)
    return sources.ProjectionData(
        projections=proj, value=engine.value_table(proj, plist), minutes=mins, players=plist, teams=teams(),
        made_for=MADE_FOR, updated_after=MADE_FOR - 1, list_saved_at=SAVED,
        engine_rows=rows if engine_rows else None, engine_settings=engine.SETTINGS if engine_rows else None)


def fpl() -> fake_fpl.FakeFPL:
    """FPL's answers for the team: GW1 to GW12, bank £0.5m, the same 15 all season, bought at today's price."""
    first = {pid: int(round(world.WORLD[pid][3] * 10)) for pid in SLOTS}
    answers = {
        "bootstrap-static/": fake_fpl.bootstrap(),
        fake_fpl.ENTRY + "history/": fake_fpl.history([(gw, 5, 0, 0) for gw in range(1, 13)], []),
        fake_fpl.ENTRY + "event/12/picks/": fake_fpl.picks(SLOTS, CAPTAIN, VICE, 12),
        fake_fpl.ENTRY + "transfers/": [],
        **{f"element-summary/{pid}/": fake_fpl.summary(pid, {1: v}) for pid, v in first.items()},
    }
    return fake_fpl.FakeFPL(answers)
