"""Step 3d: the points engine. Projected FPL points for every player in every remaining gameweek.

Use:
    from src.fpl.model import points
    points.projections()                 # main, now: one row per player per future match
    points.projections(variant="main", as_of=load.deadline(14))
    points.value()                       # points per extra £m, for main
Step 3d.1: each row also has a range (xpts_sd, xpts_p10, xpts_p50, xpts_p90, p_6plus) and a confidence label
(confidence, confidence_reason). They do not change xpts.

The job that saves the projections before each deadline: python -m src.fpl.model.points.save
The check: python -m src.fpl.model.points.check
"""
from .engine import COLUMNS, LABEL_COLUMNS, PART_COLUMNS, PROB_COLUMNS, RANGE_COLUMNS, Settings, projections, value

__all__ = ["COLUMNS", "LABEL_COLUMNS", "PART_COLUMNS", "PROB_COLUMNS", "RANGE_COLUMNS", "Settings", "projections",
           "value"]
