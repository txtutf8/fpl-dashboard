"""Step 4.2: the expected share of each range (measure 1, ranges).

Step 3d.1 saves each match's range (xpts_p10 to xpts_p90) in the projection files, but not the share of the
simulation's draws inside it. Points are whole numbers, so that share is not 80%: it is 82% to 97%, and it depends on
the range. The back-test has the exact share for each row (step 3d.1's inside_share). The live record does not.

So this module keeps one small table, made once from step 3d.1's back-test (main's settings):
the simulation's average share inside the range, per position and range (p10, p90).
- A cell with fewer than MIN_CELL rows uses the cell of all positions with the same range.
- A range with no cell uses the share of all rows.
The table describes the simulation, not the real results, so it is not a model of the real world.
Back-test (30 Nov 2026): it gives each position and label within 1.0 point of the exact share (leave one season out:
within 1.4 points; groups of 200+ rows within 1.3 points). The record check compares it with the exact share.

Make it again (after a change of step 3d.1's simulation): python -m src.fpl.record.shares
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load

SHARES_FILE = Path(__file__).with_name("range_shares.json")
MIN_CELL = 30  # a position's cell needs 30 rows; else the cell of all positions
ALL_POSITIONS = "all"
KEYS = ["position", "xpts_p10", "xpts_p90"]


def make(bt: pd.DataFrame, seasons: list[str] | None = None) -> dict:
    """The table from back-test rows with step 3d.1's ranges (backtest.add_ranges: xpts_p10, xpts_p90, inside_share)."""
    rows = bt.dropna(subset=["xpts_p10", "xpts_p90", "inside_share"])
    cells = []
    for pos, g in [(p, rows[rows["position"] == p]) for p in sorted(rows["position"].dropna().unique())] + \
                  [(ALL_POSITIONS, rows)]:
        t = g.groupby(["xpts_p10", "xpts_p90"])["inside_share"].agg(["mean", "size"]).reset_index()
        cells += [{"position": pos, "p10": int(r.xpts_p10), "p90": int(r.xpts_p90), "share": round(float(r.mean), 6),
                   "rows": int(r.size)} for r in t.itertuples()]
    return {"_about": "Step 4.2: the simulation's share of draws inside the range (p10 to p90), per position and "
                      "range, from step 3d.1's back-test (main). The live record uses it as the expected share. "
                      "Make it again: python -m src.fpl.record.shares",
            "made_on": date.today().isoformat(), "seasons": sorted(seasons or rows["season"].dropna().unique()),
            "rows": int(len(rows)), "min_cell": MIN_CELL, "overall": round(float(rows["inside_share"].mean()), 6),
            "cells": cells}


def save(payload: dict, path: Path = SHARES_FILE) -> None:
    """One line per cell, so a change of the table reads well in a diff."""
    head = {k: v for k, v in payload.items() if k != "cells"}
    text = json.dumps(head, indent=1)[:-2] + ',\n "cells": [\n'
    text += ",\n".join("  " + json.dumps(c) for c in payload["cells"]) + "\n ]\n}\n"
    Path(path).write_text(text, encoding="utf-8")


def load_table(path: Path = SHARES_FILE) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def expected(rows: pd.DataFrame, table: dict | None = None) -> np.ndarray:
    """The expected share inside the range for each row (columns position, xpts_p10, xpts_p90).
    Empty (NaN) for a row with no range (a file saved before step 3d.1, or a double gameweek)."""
    table = load_table() if table is None else table
    if rows.empty:
        return np.array([], dtype=float)
    cells = pd.DataFrame(table["cells"])
    by_pos = cells[(cells["position"] != ALL_POSITIONS) & (cells["rows"] >= table.get("min_cell", MIN_CELL))]
    by_pos = by_pos.set_index(["position", "p10", "p90"])["share"]
    by_range = cells[cells["position"] == ALL_POSITIONS].set_index(["p10", "p90"])["share"]
    has = rows["xpts_p10"].notna() & rows["xpts_p90"].notna()
    out = np.full(len(rows), np.nan)
    if not has.any():
        return out
    r = rows[has]
    p10, p90 = r["xpts_p10"].round().astype("int64"), r["xpts_p90"].round().astype("int64")
    a = by_pos.reindex(pd.MultiIndex.from_arrays([r["position"].astype(str), p10, p90])).to_numpy(float)
    b = by_range.reindex(pd.MultiIndex.from_arrays([p10, p90])).to_numpy(float)
    out[has.to_numpy()] = np.where(np.isnan(a), np.where(np.isnan(b), float(table["overall"]), b), a)
    return out


def compare(bt: pd.DataFrame, table: dict | None = None) -> pd.DataFrame:
    """The table against the exact share of back-test rows (add_ranges' inside_share), per position and label, and
    over all rows (position "all"): rows, exact, table, gap (table - exact)."""
    rows = bt.dropna(subset=["xpts_p10", "xpts_p90", "inside_share"]).copy()
    rows["table"] = expected(rows, table)
    out = [{"position": p, "confidence": c, "rows": len(g), "exact": float(g["inside_share"].mean()),
            "table": float(g["table"].mean())} for (p, c), g in rows.groupby(["position", "confidence"], sort=True)]
    out.append({"position": ALL_POSITIONS, "confidence": ALL_POSITIONS, "rows": len(rows),
                "exact": float(rows["inside_share"].mean()) if len(rows) else np.nan,
                "table": float(rows["table"].mean()) if len(rows) else np.nan})
    t = pd.DataFrame(out, columns=["position", "confidence", "rows", "exact", "table"])
    t["gap"] = t["table"] - t["exact"]
    return t


def main(data_dir: Path = load.DATA_DIR) -> int:
    """Make the table from step 3d.1's back-test with main's settings (about 2.5 minutes) and save it."""
    from src.fpl.model.points import backtest, variants
    main_variant = [v for v in variants.active() if v.role == "main"][0]
    bt = backtest.add_ranges(backtest.add_projection(backtest.backtest(data_dir), main_variant.settings),
                             main_variant.settings)
    payload = make(bt)
    save(payload)
    cmp = compare(bt, payload)
    print(f"Saved {SHARES_FILE.name}: {len(payload['cells'])} cells from {payload['rows']:,} back-test rows "
          f"({', '.join(payload['seasons'])}). Overall share {payload['overall']:.1%}.")
    print(f"Largest gap against the exact share (position and label): {cmp['gap'].abs().max():.2%}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
