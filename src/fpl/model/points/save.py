"""Step 3d: the job that saves the projections before each deadline.

    python -m src.fpl.model.points.save

Run by .github/workflows/projections.yml after each collector run (about every hour).
For the next deadline (the first gameweek whose deadline is after now):
- More than 24 hours before the deadline: nothing to do.
- In the last 24 hours: each active variant saves data/projections/<variant>/gwNN.csv.gz once (a safety copy),
  and again on each run in the last 3 hours (the newest team news). The same rule as the collector's deadline copy.
- After the deadline: never. The file is frozen: the Track record (step 4) compares it with the results.
  The job checks the time again just before it writes, so a slow run cannot write after the deadline.
All variants use the same inputs, made once per run (the same frozen data).
Next to each file, gwNN.meta.json holds the save time, the deadline, the variant's settings and the row count,
(step 3d.1) the settings of the ranges (draws, seed) and of the confidence label, (step 3e) code_version:
the commit of the job's checkout, and (step 3e.1) model_clock: the one clock the model used in the run.
With the code and the data of that commit, and that clock, the file can be made again (ranges included).

Step 3e.1: one model clock per save. The run fixes the model's clock at its start: the job's now, rounded down to
the whole second (UTC). The model reads "now" in four places (teams, rates, minutes, the points engine); each gets
this one value for the whole run, for every variant. The deadline guard still uses the job's real clock at write time.

Step 5b (risk R2): before a refresh overwrites a saved file, the refresh must pass the sanity rule (src.fpl.sanity):
- the player count fell by at most 5% from the saved file;
- all 20 clubs have players;
- no empty xpts, and no field that the model reads is empty in every row of the newest player list;
- the newest input (the newest player list) is less than 6 hours old.
If it fails, the saved file stays and the job prints PROBLEM (exit code 1, the run turns red). The other variants
go on. The first save of a gameweek has no older file to keep: it is not checked.
The workflow saves only after a collector run whose "Collect data" step passed (gate.py).

Dry run (step 3e, the merge check), on a copy of data/ with the clock inside a deadline window:
    python -m src.fpl.model.points.save --now 2026-12-01T17:00Z --data-dir <a copy of data/>
--now sets the job's clock: what to save, the save time and the deadline guard, and (step 3e.1) the model's clock.
The model itself still reads every file in the data folder (no as_of), as in a real run.
"""

from __future__ import annotations

import argparse
import gzip
import io
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from src.fpl import load, sanity
from src.fpl.model import clock as model_clock
from src.fpl.version import code_version

from . import confidence, engine, ranges, variants

WINDOW = timedelta(hours=24)  # the safety copy: up to 24 hours before the deadline
REFRESH = timedelta(hours=3)  # refreshed on each run in the last 3 hours


def projections_dir(data_dir: Path = load.DATA_DIR) -> Path:
    return Path(data_dir) / "projections"


def file_paths(variant: str, gameweek: int, data_dir: Path = load.DATA_DIR) -> tuple[Path, Path]:
    """The projections file and its meta file for one variant and gameweek."""
    folder = projections_dir(data_dir) / variant
    return folder / f"gw{gameweek:02d}.csv.gz", folder / f"gw{gameweek:02d}.meta.json"


def next_deadline(gameweeks: pd.DataFrame, now: datetime) -> tuple[int, pd.Timestamp] | None:
    """The next gameweek and its deadline: the first deadline after now. None after the last one."""
    later = gameweeks[gameweeks["deadline_time"] > pd.Timestamp(now)].sort_values("deadline_time")
    if later.empty:
        return None
    row = later.iloc[0]
    return int(row["gameweek"]), row["deadline_time"]


def decide(now: datetime, deadline: pd.Timestamp, exists: bool) -> str:
    """What to do with one file: "save", "refresh", "keep" (a copy exists; refresh only in the last 3 hours)
    or "wait" (more than 24 hours before the deadline)."""
    left = deadline - pd.Timestamp(now)
    if left <= pd.Timedelta(0):
        return "frozen"
    if left > pd.Timedelta(WINDOW):
        return "wait"
    if not exists:
        return "save"
    return "refresh" if left <= pd.Timedelta(REFRESH) else "keep"


def write(table: pd.DataFrame, meta: dict, csv_path: Path, meta_path: Path, deadline: pd.Timestamp,
          clock=lambda: datetime.now(timezone.utc)) -> bool:
    """Write one variant's file and its meta file. A temporary file is renamed at the end, so a file is
    never half-written. Returns False, and writes nothing, if the deadline has passed (frozen)."""
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode="wb", filename="", mtime=int(clock().timestamp())) as gz:
        gz.write(table.to_csv(index=False).encode("utf-8"))
    saved_at = clock()
    if pd.Timestamp(saved_at) >= deadline:
        return False
    meta = {**meta, "saved_at": saved_at.isoformat(timespec="seconds").replace("+00:00", "Z"), "rows": len(table)}
    for path, data in ((csv_path, buffer.getvalue()),
                       (meta_path, (json.dumps(meta, indent=2, sort_keys=True) + "\n").encode("utf-8"))):
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_bytes(data)
        os.replace(tmp, path)
    return True


# Files saved before step 3d.1 (30 Nov 2026) have no range and label columns. They stay as they are.
OLD_COLUMNS = [c for c in engine.COLUMNS["projections"] if c not in engine.RANGE_COLUMNS + engine.LABEL_COLUMNS]


def has_ranges(table: pd.DataFrame) -> bool:
    """True if the table has step 3d.1's columns (files saved before step 3d.1 do not)."""
    return all(c in table for c in engine.RANGE_COLUMNS + engine.LABEL_COLUMNS)


def table_problems(table: pd.DataFrame, old_ok: bool = False) -> list[str]:
    """Contract checks of one projections table: the columns, the chances, the parts, the ranges and labels.
    old_ok: also accept a file saved before step 3d.1 (no range and label columns).
    confidence_reason is empty for "high" (a saved file reads it back as empty)."""
    out = []
    cols = list(table.columns)
    if cols != list(engine.COLUMNS["projections"]) and not (old_ok and cols == OLD_COLUMNS):
        out.append("the columns differ from the contract")
        return out
    if table.empty:
        return out
    if table[[c for c in cols if c != "confidence_reason"]].isna().any().any():
        out.append("empty values")
    if (table[engine.PROB_COLUMNS].sum(axis=1) - 1).abs().max() > 1e-6:
        out.append("the chances do not add up to 1")
    if (table[engine.PART_COLUMNS].sum(axis=1) - table["xpts"]).abs().max() > 1e-9:
        out.append("the parts do not add up to xpts")
    by_bucket = (table[["p_1_59", "p_60_89", "p_90"]].to_numpy() * table[engine.BUCKET_POINT_COLUMNS].to_numpy()).sum(axis=1)
    if abs(by_bucket - table["xpts"].to_numpy()).max() > 1e-9:
        out.append("chance x points per bucket does not add up to xpts")
    if table.duplicated(["variant", "player_id", "fixture_id"]).any():
        out.append("two rows for one player and match")
    if (table["target_gameweek"] < table["made_for_gameweek"]).any():
        out.append("a row for a gameweek before the deadline's gameweek")
    if not has_ranges(table):
        return out
    p10, p50, p90 = (table[c].to_numpy(float) for c in ("xpts_p10", "xpts_p50", "xpts_p90"))
    if (table["xpts_sd"] < 0).any() or not ((p10 <= p50) & (p50 <= p90)).all():
        out.append("a range is not in order (spread below 0, or p10 > p50 > p90)")
    if ((table["p_6plus"] < 0) | (table["p_6plus"] > 1)).any():
        out.append("p_6plus is not between 0 and 1")
    level = table["confidence"].astype("object")
    reason = table["confidence_reason"].astype("object").fillna("")
    if not level.isin(confidence.LEVELS).all():
        out.append("a confidence is not high, medium or low")
    elif ((level == confidence.HIGH) != (reason == "")).any() or not reason[reason != ""].isin(confidence.REASONS).all():
        out.append("a confidence reason is missing, not known, or given for high")
    return out


def saved_players(csv_path: Path) -> int | None:
    """The number of players in a saved projections file, or None if it cannot be read."""
    try:
        return int(pd.read_csv(csv_path, usecols=["player_id"])["player_id"].nunique())
    except (OSError, ValueError, KeyError):
        return None


def _records(table: pd.DataFrame, columns: list[str]) -> list[dict]:
    """Rows as plain dicts, with None for an empty value (the sanity rule is standard library only)."""
    part = table.reindex(columns=columns).astype("object")
    return part.where(part.notna(), None).to_dict("records")


def refresh_problems(table: pd.DataFrame, players: pd.DataFrame, csv_path: Path, now: datetime
                     ) -> tuple[list[str], list[str]]:
    """Step 5b (R2): the sanity rule for a refresh of the saved file at csv_path. Returns (problems, notes).
    table: the new projections. players: the newest player list that made them (Inputs.players)."""
    fields = list(sanity.MODEL_FIELDS.values())
    empty = sanity.empty_fields(_records(players, fields), some_row=fields)
    empty += sanity.empty_fields(_records(table, ["xpts"]), every_row=["xpts"])
    ids = pd.to_numeric(table["player_id"]).dropna().unique()
    known = players.dropna(subset=["player_id"]).astype({"player_id": "int64"}).drop_duplicates("player_id")
    clubs = known.set_index("player_id")["team_id"].reindex(ids.astype("int64")).dropna().tolist()
    newest = players["saved_at"].max() if "saved_at" in players and len(players) else None
    newest = None if newest is None or pd.isna(newest) else pd.Timestamp(newest).to_pydatetime()
    return sanity.problems(len(ids), clubs, saved_players(csv_path), sanity.REFRESH_MAX_DROP, empty,
                           newest_at=newest, now=now, what="the saved file")


def _saved_at(meta_path: Path) -> str:
    try:
        return json.loads(meta_path.read_text(encoding="utf-8"))["saved_at"]
    except (OSError, ValueError, KeyError, TypeError):
        return "time unknown"


def run(now: datetime | None = None, data_dir: Path = load.DATA_DIR, variants_file: Path | None = None,
        clock=lambda: datetime.now(timezone.utc), make_inputs=engine.live_inputs) -> list[str]:
    """One run of the job. Returns the report lines. Raises ValueError if a table breaks the contract.
    now: the job's clock (default: clock()). clock: the real clock at write time (the deadline guard and saved_at).
    Step 3e.1: the model's clock is fixed to now, rounded down to the whole second, for the whole run."""
    now = now or clock()
    with model_clock.fixed(now) as fixed_at:
        return _run(now, fixed_at, data_dir, variants_file, clock, make_inputs)


def _run(now: datetime, fixed_at: pd.Timestamp, data_dir: Path, variants_file: Path | None, clock, make_inputs
         ) -> list[str]:
    found = next_deadline(load.gameweeks(data_dir=data_dir), now)
    if found is None:
        return ["No deadline left this season. Nothing to save."]
    gameweek, deadline = found
    active = variants.active(variants_file)
    plans = {v.name: decide(now, deadline, file_paths(v.name, gameweek, data_dir)[0].exists()) for v in active}
    lines = [f"Next deadline: GW{gameweek}, {deadline:%a %d %b %Y %H:%M} UTC."]
    todo = [v for v in active if plans[v.name] in ("save", "refresh") and v.start_gameweek <= gameweek]
    for v in active:
        if v.start_gameweek > gameweek:
            lines.append(f"{v.name}: starts at GW{v.start_gameweek}. Nothing to save.")
        elif plans[v.name] == "wait":
            lines.append(f"{v.name}: more than 24 hours to go. Nothing to save.")
        elif plans[v.name] == "keep":
            lines.append(f"{v.name}: a copy exists. It is refreshed in the last 3 hours.")
    if not todo:
        return lines
    inputs = make_inputs(None, data_dir)  # None = now: everything saved so far
    if inputs.made_for != gameweek:
        raise ValueError(f"The inputs are for GW{inputs.made_for}, the next deadline is GW{gameweek}.")
    for v in todo:
        table = engine.project(inputs, v.name, v.settings)
        csv_path, meta_path = file_paths(v.name, gameweek, data_dir)
        if plans[v.name] == "refresh":  # step 5b (R2): check before a refresh overwrites the saved file
            found, notes = refresh_problems(table, inputs.players, csv_path, now)
            lines += [f"INFO: {v.name}: {text}." for text in notes]
            if found:
                lines.append(f"PROBLEM: {v.name}: the refresh fails the sanity check: {'; '.join(found)}. "
                             f"The saved file stays ({csv_path.name}, saved {_saved_at(meta_path)}).")
                continue
        bad = table_problems(table)
        if bad or table.empty:
            raise ValueError(f"{v.name}: the table breaks the contract: {'; '.join(bad) or 'no rows'}.")
        meta = {"variant": v.name, "role": v.role, "gameweek": gameweek,
                "deadline_time": deadline.isoformat().replace("+00:00", "Z"), "settings": v.settings.to_dict(),
                "ranges": ranges.settings(), "confidence": confidence.settings(),  # step 3d.1
                "code_version": code_version(),  # step 3e: the commit of the job's checkout
                "model_clock": model_clock.text(fixed_at)}  # step 3e.1: the one clock of the model in this run
        if not write(table, meta, csv_path, meta_path, deadline, clock):
            lines.append(f"{v.name}: the deadline passed during the run. Nothing written (the file is frozen).")
            continue
        lines.append(f"{v.name}: {'saved' if plans[v.name] == 'save' else 'refreshed'} projections/{v.name}/"
                     f"{csv_path.name} ({len(table):,} rows, {table['player_id'].nunique()} players, "
                     f"GW{table['target_gameweek'].min()} to GW{table['target_gameweek'].max()}).")
    return lines


def parse_now(text: str) -> datetime:
    """A UTC time from the command line, for example 2026-12-01T17:00Z. A time with no zone is UTC."""
    when = pd.Timestamp(text)
    when = when.tz_localize("UTC") if when.tzinfo is None else when.tz_convert("UTC")
    return when.to_pydatetime()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m src.fpl.model.points.save",
                                     description="Save each active variant's projections before the next deadline.")
    # Step 3e: the merge check's dry run. Use both on a copy of data/: the clock inside a deadline window.
    parser.add_argument("--now", type=parse_now, help="act as if it is this UTC time (dry runs only)")
    parser.add_argument("--data-dir", type=Path, default=load.DATA_DIR, help="the data folder (default: data/)")
    args = parser.parse_args(argv)
    kwargs = {}
    if args.now is not None:
        print(f"Dry run: the clock is set to {args.now.isoformat(timespec='seconds')}, the data folder is "
              f"{args.data_dir}.")
        kwargs = {"now": args.now, "clock": lambda: args.now}
    try:
        lines = run(data_dir=args.data_dir, **kwargs)
    except ValueError as exc:
        print(f"PROBLEM: {exc}")
        return 1
    print("\n".join(lines))
    return 1 if any(line.startswith("PROBLEM") for line in lines) else 0  # step 5b: a kept file turns the run red


if __name__ == "__main__":
    sys.exit(main())
