"""Step 3d: the points engine. Projected FPL points for every player in every remaining gameweek.

Use:
    from src.fpl.model import points
    points.projections()                 # main, now: one row per player per future match
    points.projections(variant="main", as_of=load.deadline(14))
    points.value()                       # points per extra £m, for main

The job that saves the projections before each deadline: python -m src.fpl.model.points.save
The check: python -m src.fpl.model.points.check
"""
from .engine import COLUMNS, PART_COLUMNS, PROB_COLUMNS, Settings, projections, value

__all__ = ["COLUMNS", "PART_COLUMNS", "PROB_COLUMNS", "Settings", "projections", "value"]
