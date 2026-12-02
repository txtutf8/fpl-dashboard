"""Step 3e: make a live projection file again, from the code and the data of its time (rule 5, CLAUDE.md "Three spheres").

    python -m src.fpl.model.points.rebuild --mode fill|compare [--gameweek N] [--variant NAME]

Run by .github/workflows/rebuild.yml (by hand). It is the only writer to data/rebuilt/.

The live commit of a gameweek: the newest commit on main (first parent) with a committer time before its deadline.
That is the code and the data that a save at the deadline would have used.

fill: every passed deadline, from each variant's start gameweek, with no file in data/projections/<variant>/ and none
    in data/rebuilt/<variant>/. The variants and their settings come from the live commit's config/variants.json.
    The rebuild checks the live commit out in a separate folder (git worktree), and runs that checkout's own code on
    that checkout's own data/, in a separate Python process, with as_of = the deadline. So old code never reads newer
    files, and nothing from after the deadline exists in the checkout. A deadline copy is not needed: without one,
    the model uses the daily files of that commit, and the meta records how old the newest player list was.
    It writes data/rebuilt/<variant>/gwNN.csv.gz and gwNN.meta.json. It never writes to data/projections/, and it
    never overwrites a rebuilt file. If the old code fails: nothing is written, and the report says PROBLEM.
    Step 3e.1: the model's clock is the deadline too, and the meta records it (model_clock).
compare: make a saved file again and compare. The commit is the one in its meta (code_version); for older files, the
    newest main commit before its saved_at. It replays the save as it ran: no as_of (every file in that checkout),
    with the model's clock fixed to the meta's model_clock (step 3e.1). (With as_of = saved_at, step 2 would hide the
    last gameweek's results: they count from the next deadline. The save job reads with no as_of.) It writes nothing.
    - A file with model_clock: every column must match. xpts and the other numbers within 0.000001 points,
      the range columns equal, the labels and the other text equal. Else PROBLEM.
    - A file without model_clock (saved before step 3e.1): the clock is its saved_at, as before. xpts within
      0.000001 points and the labels equal, else PROBLEM. The range columns give INFO, not PROBLEM: the model read
      the clock at other moments than saved_at, and the simulation's draws follow its inputs, so they cannot replay.

The old code runs through step 3d's Outputs only: engine.live_inputs, engine.project, variants.active and (if the
commit has them) save.table_problems, ranges.settings and confidence.settings. The packages are this checkout's.
"""

from __future__ import annotations

import argparse
import gzip
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load
from src.fpl.model import clock as model_clock
from src.fpl.version import SHA, code_version

ROOT = Path(__file__).resolve().parents[4]
XPTS_LIMIT = 1e-6  # compare mode: the largest gap allowed in xpts (with a model clock: in every number column)
EXACT_COLUMNS = ["xpts_sd", "xpts_p10", "xpts_p50", "xpts_p90", "p_6plus"]  # compare mode: must be equal
LABEL_COLUMNS = ["confidence", "confidence_reason"]
KEYS = ["variant", "player_id", "fixture_id"]
REQUIREMENTS = ("requirements.txt", "requirements-collect.txt")
TIMEOUT = 1800  # seconds for one run of the old code


class GitError(RuntimeError):
    """git is missing, or the folder is not a git checkout, or a git command failed."""


class RebuildError(RuntimeError):
    """The old code failed, or gave no usable table. The reason is the message."""


# ---------- git ----------

def git(repo_dir: Path, *args: str) -> str:
    try:
        out = subprocess.run(["git", *args], cwd=repo_dir, capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.SubprocessError) as err:
        raise GitError(f"git {args[0]}: {err}") from err
    if out.returncode != 0:
        raise GitError(f"git {' '.join(args[:2])}: {out.stderr.strip() or out.returncode}")
    return out.stdout


def main_ref(repo_dir: Path = ROOT) -> str:
    """The main branch: origin/main if this checkout knows it (the job's checkout does), else main, else HEAD."""
    for ref in ("origin/main", "main"):
        try:
            git(repo_dir, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
            return ref
        except GitError:
            continue
    return "HEAD"


def _utc(when) -> pd.Timestamp:
    ts = pd.Timestamp(when)
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


def live_commit(deadline, repo_dir: Path = ROOT, ref: str | None = None) -> str | None:
    """The newest commit on main (first parent) with a committer time before the deadline. None: no such commit.
    It walks main's first-parent line from the newest commit back, so a merge counts, its branch's commits do not.
    Raises GitError if git cannot read the history."""
    limit = _utc(deadline).timestamp()
    for line in git(repo_dir, "log", "--first-parent", "--format=%H %ct", ref or main_ref(repo_dir)).splitlines():
        sha, _, ct = line.partition(" ")
        if int(ct) < limit:
            return sha
    return None


def history_checked(repo_dir: Path = ROOT) -> bool:
    """True if git can read this checkout's full history (not a shallow clone), so live_commit() can be trusted."""
    try:
        return git(repo_dir, "rev-parse", "--is-shallow-repository").strip() == "false"
    except GitError:
        return False


def commit_variants(repo_dir: Path, commit: str) -> list[dict]:
    """The variants in config/variants.json at one commit (name, role, start_gameweek, active). [] if none."""
    try:
        data = json.loads(git(repo_dir, "show", f"{commit}:config/variants.json"))
    except (GitError, ValueError):
        return []
    items = data.get("variants") if isinstance(data, dict) else None
    return [v for v in items or [] if isinstance(v, dict) and {"name", "start_gameweek", "active"} <= set(v)]


def requirements_differ(repo_dir: Path, commit: str) -> list[str]:
    """The package files that differ between the commit and this checkout (the rebuild uses this checkout's packages)."""
    out = []
    for name in REQUIREMENTS:
        try:
            old = git(repo_dir, "show", f"{commit}:{name}")
        except GitError:
            old = None
        path = Path(repo_dir) / name
        new = path.read_text(encoding="utf-8") if path.exists() else None
        if old != new:
            out.append(name)
    return out


@contextmanager
def checkout(repo_dir: Path, commit: str):
    """The commit's files (code and data/) in a separate, temporary folder (git worktree). Removed at the end."""
    tmp = Path(tempfile.mkdtemp(prefix="fpl-rebuild-"))
    path = tmp / "checkout"
    git(repo_dir, "worktree", "add", "--detach", "--quiet", str(path), commit)
    try:
        yield path
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(path)], cwd=repo_dir, capture_output=True)
        shutil.rmtree(tmp, ignore_errors=True)
        subprocess.run(["git", "worktree", "prune"], cwd=repo_dir, capture_output=True)


# ---------- the old code, in its own process ----------

# Runs inside the old checkout, with only that checkout on the import path (python -I). It uses step 3d's Outputs.
# clock: the model's "now" for the whole run (compare: the meta's model_clock, or saved_at; fill: the deadline).
# A commit with step 3e.1's src/fpl/model/clock.py: its own fixed() sets it, as in the save job. An older commit read
# pd.Timestamp.now in the model: that is set instead.
DRIVER = r'''
import contextlib, json, sys
from pathlib import Path
args = json.loads(sys.argv[1])
root = Path(args["checkout"])
sys.path.insert(0, str(root))
import pandas as pd
try:
    from src.fpl.model import clock as model_clock
except ImportError:
    model_clock = None
fixed_clock = contextlib.nullcontext()
if args["clock"]:
    fixed = pd.Timestamp(args["clock"])
    fixed = fixed.tz_localize("UTC") if fixed.tzinfo is None else fixed.tz_convert("UTC")
    if model_clock is not None and hasattr(model_clock, "fixed"):
        fixed_clock = model_clock.fixed(fixed)
    else:
        def _now(cls, tz=None):
            return fixed.tz_convert(tz) if tz is not None else fixed.tz_convert("UTC").tz_localize(None)
        pd.Timestamp.now = classmethod(_now)
from src.fpl.model.points import engine, variants
def optional(name):
    try:
        return __import__("src.fpl.model.points." + name, fromlist=[name])
    except ImportError:
        return None
ranges, confidence, save = optional("ranges"), optional("confidence"), optional("save")
by_name = {v.name: v for v in variants.active(root / "config" / "variants.json")}
missing = [n for n in args["variants"] if n not in by_name]
if missing:
    sys.exit("not active in config/variants.json at this commit: " + ", ".join(missing))
with fixed_clock:
    inputs = engine.live_inputs(args["as_of"], root / "data")
    tables = {name: engine.project(inputs, by_name[name].name, by_name[name].settings) for name in args["variants"]}
newest = None
if len(inputs.players) and "saved_at" in inputs.players:
    newest = pd.Timestamp(inputs.players["saved_at"].max()).isoformat()
out = {"made_for": None if inputs.made_for is None else int(inputs.made_for), "newest_input_at": newest, "variants": {}}
for name in args["variants"]:
    v = by_name[name]
    table = tables[name]
    problems = list(save.table_problems(table)) if save is not None and hasattr(save, "table_problems") else []
    if table.empty:
        problems.append("no rows")
    (Path(args["out"]) / (name + ".csv")).write_text(table.to_csv(index=False), encoding="utf-8")
    info = {"role": v.role, "settings": v.settings.to_dict(), "rows": len(table), "problems": problems}
    if ranges is not None:
        info["ranges"] = ranges.settings()
    if confidence is not None:
        info["confidence"] = confidence.settings()
    out["variants"][name] = info
(Path(args["out"]) / "result.json").write_text(json.dumps(out))
'''


@dataclass
class Made:
    """What one run of the old code gave."""
    made_for: int | None
    newest_input_at: pd.Timestamp | None  # the save time of the newest player list it used
    has_deadline_copy: bool  # the checkout holds a complete deadline copy of the gameweek
    tables: dict[str, str] = field(default_factory=dict)  # variant -> the CSV text, as the save job writes it
    info: dict[str, dict] = field(default_factory=dict)  # variant -> role, settings, ranges, confidence, rows, problems
    requirements_differ: list[str] = field(default_factory=list)


def has_deadline_copy(data_dir: Path, gameweek: int) -> bool:
    d = Path(data_dir) / "deadlines" / f"gw{gameweek:02d}"
    return all((d / n).is_file() for n in ("meta.json", "bootstrap.json.gz", "fixtures.json.gz"))


def run_old_code(repo_dir: Path, commit: str, gameweek: int, names: list[str], as_of, clock) -> Made:
    """Run the commit's own code on the commit's own data/, in a separate checkout and process.
    as_of: the deadline (fill) or None (compare). clock: the model's "now" for the whole run (step 3e.1: fill, the
    deadline; compare, the meta's model_clock or saved_at), or None (the real clock). Raises RebuildError."""
    try:
        with checkout(repo_dir, commit) as path:
            return _run_in(path, repo_dir, commit, gameweek, names, as_of, clock)
    except GitError as err:
        raise RebuildError(f"cannot check out {commit[:7]}: {err}") from err


def _run_in(path: Path, repo_dir: Path, commit: str, gameweek: int, names: list[str], as_of, clock) -> Made:
    with tempfile.TemporaryDirectory(prefix="fpl-rebuild-out-") as out:
        args = {"checkout": str(path), "variants": names, "out": out,
                "as_of": None if as_of is None else _utc(as_of).isoformat(),
                "clock": None if clock is None else _utc(clock).isoformat()}
        env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
        try:
            res = subprocess.run([sys.executable, "-I", "-B", "-c", DRIVER, json.dumps(args)], cwd=path, env=env,
                                 capture_output=True, text=True, timeout=TIMEOUT)
        except subprocess.TimeoutExpired as err:
            raise RebuildError(f"the code at {commit[:7]} took more than {TIMEOUT} seconds") from err
        if res.returncode != 0:
            tail = [line for line in res.stderr.strip().splitlines() if line.strip()][-1:] or [str(res.returncode)]
            raise RebuildError(f"the code at {commit[:7]} failed: {tail[0].strip()}")
        result = json.loads((Path(out) / "result.json").read_text(encoding="utf-8"))
        made = Made(made_for=result["made_for"],
                    newest_input_at=_utc(result["newest_input_at"]) if result["newest_input_at"] else None,
                    has_deadline_copy=has_deadline_copy(path / "data", gameweek),
                    requirements_differ=requirements_differ(repo_dir, commit))
        for name in names:
            made.tables[name] = (Path(out) / f"{name}.csv").read_text(encoding="utf-8")
            made.info[name] = result["variants"][name]
        return made


# ---------- files ----------

def rebuilt_dir(data_dir: Path = load.DATA_DIR) -> Path:
    return Path(data_dir) / "rebuilt"


def rebuilt_paths(variant: str, gameweek: int, data_dir: Path = load.DATA_DIR) -> tuple[Path, Path]:
    folder = rebuilt_dir(data_dir) / variant
    return folder / f"gw{gameweek:02d}.csv.gz", folder / f"gw{gameweek:02d}.meta.json"


def saved_paths(variant: str, gameweek: int, data_dir: Path = load.DATA_DIR) -> tuple[Path, Path]:
    folder = Path(data_dir) / "projections" / variant
    return folder / f"gw{gameweek:02d}.csv.gz", folder / f"gw{gameweek:02d}.meta.json"


def _iso(ts: pd.Timestamp) -> str:
    return _utc(ts).isoformat().replace("+00:00", "Z")


def write_rebuilt(csv_text: str, meta: dict, csv_path: Path, meta_path: Path, when: datetime) -> bool:
    """Write one rebuilt file and its meta. False, and nothing written, if either file exists (never overwrite)."""
    if csv_path.exists() or meta_path.exists():
        return False
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode="wb", filename="", mtime=int(when.timestamp())) as gz:
        gz.write(csv_text.encode("utf-8"))
    for path, data in ((csv_path, buffer.getvalue()),
                       (meta_path, (json.dumps(meta, indent=2, sort_keys=True) + "\n").encode("utf-8"))):
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_bytes(data)
        os.replace(tmp, path)
    return True


def meets_rule(meta: dict, deadline, live: str | None) -> str | None:
    """Rule 5 for a rebuilt file: rebuilt is true, as_of is the deadline, and code_version is the gameweek's live
    commit. Returns the reason it fails, or None. live: the live commit, or None when it cannot be checked here."""
    if meta.get("rebuilt") is not True:
        return "its meta does not say rebuilt"
    try:
        as_of = _utc(meta["as_of"])
    except (KeyError, ValueError, TypeError):
        return "its meta has no as_of"
    if pd.isna(deadline) or as_of != _utc(deadline):
        return f"as_of is {meta.get('as_of')}, not the deadline"
    commit = meta.get("code_version")
    if not isinstance(commit, str) or not SHA.match(commit):
        return "its meta has no code version"
    if live is not None and commit != live:
        return f"it was made with {commit[:7]}, not the live commit {live[:7]}"
    return None


def deadlines(data_dir: Path = load.DATA_DIR) -> dict[int, pd.Timestamp]:
    """gameweek -> deadline, from the newest season file (FPL can move a deadline; the newest list has the real one)."""
    gws = load.gameweeks(data_dir=data_dir).dropna(subset=["gameweek", "deadline_time"])
    return {int(g): t for g, t in zip(gws["gameweek"], gws["deadline_time"])}


# ---------- fill ----------

def fill(gameweek: int | None = None, variant: str | None = None, repo_dir: Path = ROOT, data_dir: Path | None = None,
         now: datetime | None = None, runner=run_old_code, deadline_list: dict | None = None) -> list[str]:
    """Rebuild every gap (or only the given gameweek and variant). Returns the report lines."""
    data_dir = Path(data_dir or Path(repo_dir) / "data")
    now = _utc(now or datetime.now(timezone.utc))
    dl = deadline_list if deadline_list is not None else deadlines(data_dir)
    if gameweek is not None and gameweek not in dl:
        return [f"PROBLEM: GW{gameweek} is not in the season file."]
    passed = sorted(g for g, t in dl.items() if t < now and (gameweek is None or g == gameweek))
    if gameweek is not None and not passed:
        return [f"INFO: GW{gameweek}: the deadline ({_iso(dl[gameweek])}) has not passed. Nothing to rebuild."]
    lines, rebuilt, made_by = [], 0, code_version(repo_dir)
    for gw in passed:
        deadline = dl[gw]
        commit = live_commit(deadline, repo_dir)
        if commit is None:
            if gameweek is not None:
                lines.append(f"PROBLEM: GW{gw}: no commit on main before the deadline. It cannot be rebuilt.")
            continue
        found = [v for v in commit_variants(repo_dir, commit)
                 if v["active"] is True and isinstance(v["start_gameweek"], int) and v["start_gameweek"] <= gw
                 and (variant is None or v["name"] == variant)]
        todo = []
        for v in found:
            name = v["name"]
            if saved_paths(name, gw, data_dir)[0].exists():
                if gameweek is not None:
                    lines.append(f"INFO: {name}, GW{gw}: a saved file exists. Nothing to rebuild.")
            elif rebuilt_paths(name, gw, data_dir)[0].exists():
                if gameweek is not None:
                    lines.append(f"INFO: {name}, GW{gw}: a rebuilt file exists. It is never overwritten.")
            else:
                todo.append(name)
        if gameweek is not None and variant is not None and not found:
            lines.append(f"INFO: {variant}, GW{gw}: not an active variant from GW{gw} at the live commit "
                         f"{commit[:7]}. Nothing to rebuild.")
        if not todo:
            continue
        try:
            made = runner(repo_dir, commit, gw, todo, deadline, deadline)  # step 3e.1: the model's clock too
            if made.made_for != gw:
                raise RebuildError(f"the code at {commit[:7]} made projections for GW{made.made_for}, not GW{gw}")
        except RebuildError as err:
            lines += [f"PROBLEM: {name}, GW{gw}: {err}. Nothing written; the gameweek counts as a fail in the bar "
                      "once its results are saved." for name in todo]
            continue
        if made.requirements_differ:
            lines.append(f"INFO: GW{gw}: {', '.join(made.requirements_differ)} differ between {commit[:7]} and this "
                         "checkout. The rebuild used this checkout's packages.")
        age = None if made.newest_input_at is None else round((deadline - made.newest_input_at).total_seconds() / 3600, 2)
        for name in todo:
            info = made.info[name]
            if info.get("problems"):
                lines.append(f"PROBLEM: {name}, GW{gw}: the table breaks the contract: {'; '.join(info['problems'])}. "
                             "Nothing written.")
                continue
            when = datetime.now(timezone.utc)
            meta = {"variant": name, "role": info.get("role"), "gameweek": gw, "deadline_time": _iso(deadline),
                    "settings": info.get("settings"), "rows": info.get("rows"),
                    **{k: info[k] for k in ("ranges", "confidence") if k in info},
                    "rebuilt": True, "as_of": _iso(deadline), "code_version": commit,
                    "model_clock": model_clock.text(deadline),  # step 3e.1: the deadline's clock that the run used
                    "has_deadline_copy": made.has_deadline_copy,
                    "newest_input_at": None if made.newest_input_at is None else _iso(made.newest_input_at),
                    "data_age_hours": age, "rebuilt_at": when.isoformat(timespec="seconds").replace("+00:00", "Z"),
                    "rebuilt_by": made_by}
            csv_path, meta_path = rebuilt_paths(name, gw, data_dir)
            if not write_rebuilt(made.tables[name], meta, csv_path, meta_path, when):
                lines.append(f"INFO: {name}, GW{gw}: a rebuilt file appeared during the run. Not overwritten.")
                continue
            rebuilt += 1
            copy = "with" if made.has_deadline_copy else "without"
            age_text = "unknown" if age is None else f"{age:.1f} h"
            lines.append(f"OK: {name}, GW{gw}: rebuilt rebuilt/{name}/{csv_path.name} from {commit[:7]} "
                         f"({info.get('rows'):,} rows, {copy} a deadline copy, data age {age_text}).")
    if not lines:
        lines.append("OK: no gap. Every passed deadline from each variant's start has a saved or a rebuilt file.")
    elif rebuilt == 0 and not any(line.startswith("PROBLEM") for line in lines):
        lines.append("OK: nothing to rebuild.")
    return lines


# ---------- compare ----------

def saved_list(data_dir: Path, variant: str | None = None) -> list[tuple[str, int]]:
    """(variant, gameweek) of every saved projections file."""
    folder = Path(data_dir) / "projections"
    out = []
    for p in sorted(folder.glob("*/gw*.csv.gz")) if folder.exists() else []:
        if (variant is None or p.parent.name == variant) and p.name[2:4].isdigit():
            out.append((p.parent.name, int(p.name[2:4])))
    return out


def _read_csv(source) -> pd.DataFrame:
    return pd.read_csv(source, keep_default_na=True)


def compare_tables(saved: pd.DataFrame, made: pd.DataFrame, has_model_clock: bool = True) -> tuple[list[str], bool]:
    """The largest gap per column, and whether the rebuilt table equals the saved one within the limits.
    has_model_clock (step 3e.1): the saved file records the model's clock, so the replay used the same clock.
    Then every column must match: the numbers within XPTS_LIMIT, the range columns equal, the text equal.
    Without it (a file saved before step 3e.1): xpts within XPTS_LIMIT and the labels equal; the range columns and the
    other columns are only reported (compare() gives the ranges an INFO line)."""
    lines, ok = [], True
    if list(saved.columns) != list(made.columns):
        return [f"the columns differ: saved {len(saved.columns)}, rebuilt {len(made.columns)}"], False
    joined = saved.merge(made, on=KEYS, how="outer", suffixes=("", "_new"), indicator=True)
    only_saved, only_new = int((joined["_merge"] == "left_only").sum()), int((joined["_merge"] == "right_only").sum())
    if only_saved or only_new:
        lines.append(f"rows: {only_saved} only in the saved file, {only_new} only in the rebuilt one")
        ok = False
    both = joined[joined["_merge"] == "both"]
    gaps = []
    for col in [c for c in saved.columns if c not in KEYS]:
        a, b = both[col], both[f"{col}_new"]
        if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
            diff = (a.astype(float) - b.astype(float)).abs()
            same_empty = a.isna() & b.isna()
            gap = float(np.nanmax(diff.where(~same_empty, 0.0).fillna(np.inf).to_numpy())) if len(diff) else 0.0
            gaps.append((col, gap))
            if col in EXACT_COLUMNS:
                ok = ok and (gap == 0 or not has_model_clock)
            elif col == "xpts" or has_model_clock:
                ok = ok and gap <= XPTS_LIMIT
        else:
            differ = int((a.astype("object").fillna("") != b.astype("object").fillna("")).sum())
            gaps.append((col, f"{differ} rows differ"))
            if differ and (col in LABEL_COLUMNS or has_model_clock):
                ok = False
    lines.append(f"{len(both):,} rows in both. Largest gap per column: "
                 + ", ".join(f"{c} {g if isinstance(g, str) else f'{g:.2g}'}" for c, g in gaps) + ".")
    return lines, ok


def compare(gameweek: int | None = None, variant: str | None = None, repo_dir: Path = ROOT,
            data_dir: Path | None = None, runner=run_old_code) -> list[str]:
    """Make saved files again and compare them. Default: the newest saved file of each variant. Writes nothing."""
    data_dir = Path(data_dir or Path(repo_dir) / "data")
    files = saved_list(data_dir, variant)
    if gameweek is not None:
        files = [f for f in files if f[1] == gameweek]
    else:
        newest = {}
        for v, g in files:
            newest[v] = max(g, newest.get(v, g))
        files = sorted(newest.items())
    if not files:
        return [f"INFO: no saved projections file{'' if gameweek is None else f' for GW{gameweek}'} to compare."]
    lines = []
    for name, gw in files:
        csv_path, meta_path = saved_paths(name, gw, data_dir)
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
        if not meta.get("saved_at"):
            lines.append(f"PROBLEM: {name}, GW{gw}: the meta file has no saved_at. Cannot compare.")
            continue
        saved_at = _utc(meta["saved_at"])
        try:  # step 3e.1: the one clock the model used in the save run
            clock = _utc(meta["model_clock"]) if meta.get("model_clock") else None
        except (ValueError, TypeError):
            lines.append(f"PROBLEM: {name}, GW{gw}: the meta's model_clock is not a time: {meta['model_clock']!r}.")
            continue
        commit = meta.get("code_version")
        source = "its meta"
        if not isinstance(commit, str) or not SHA.match(commit):
            commit, source = live_commit(saved_at, repo_dir), f"the newest main commit before {_iso(saved_at)}"
        if commit is None:
            lines.append(f"PROBLEM: {name}, GW{gw}: no commit on main before its saved_at. Cannot compare.")
            continue
        try:
            made = runner(repo_dir, commit, gw, [name], None, clock if clock is not None else saved_at)
        except RebuildError as err:
            lines.append(f"PROBLEM: {name}, GW{gw}: {err}.")
            continue
        found, ok = compare_tables(_read_csv(csv_path), _read_csv(io.StringIO(made.tables[name])),
                                   has_model_clock=clock is not None)
        if clock is not None:
            head = f"{name}, GW{gw} (commit {commit[:7]} from {source}, model clock {_iso(clock)} from its meta)"
            same = (f"every column matches: the numbers within {XPTS_LIMIT:g} points, the ranges and the text "
                    "equal")
        else:
            head = f"{name}, GW{gw} (commit {commit[:7]} from {source}, clock {_iso(saved_at)}: its saved_at)"
            same = f"xpts within {XPTS_LIMIT:g} points, labels equal"
        if ok:
            lines.append(f"OK: {head}: the rebuilt file equals the saved one ({same}). {' '.join(found)}")
        else:
            lines.append(f"PROBLEM: {head}: the rebuilt file differs. {' '.join(found)}")
        if clock is None:
            lines.append(f"INFO: {name}, GW{gw}: saved before step 3e.1: no model clock, ranges cannot be replayed "
                         f"({', '.join(EXACT_COLUMNS)} are not judged).")
    return lines


# ---------- the command ----------

def rebuild(mode: str, gameweek: int | None = None, variant: str | None = None, repo_dir: Path = ROOT,
            **kwargs) -> list[str]:
    """fill or compare (see the module text). Returns the report lines: each starts with OK, INFO or PROBLEM."""
    if mode == "fill":
        return fill(gameweek, variant, repo_dir, **kwargs)
    if mode == "compare":
        return compare(gameweek, variant, repo_dir, **kwargs)
    raise ValueError(f"mode must be fill or compare, not {mode!r}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m src.fpl.model.points.rebuild",
                                     description="Make live projection files again from the code and data of their time.")
    parser.add_argument("--mode", choices=("fill", "compare"), required=True)
    parser.add_argument("--gameweek", type=int, help="only this gameweek (default: every gap, or the newest saved file)")
    parser.add_argument("--variant", help="only this variant (default: all)")
    args = parser.parse_args(argv)
    try:
        lines = rebuild(args.mode, args.gameweek, args.variant or None)
    except GitError as err:
        lines = [f"PROBLEM: git cannot read this checkout's history: {err}"]
    print(f"Step 3e: rebuild, {args.mode} mode")
    print("\n".join(lines))
    return 1 if any(line.startswith("PROBLEM") for line in lines) else 0


if __name__ == "__main__":
    sys.exit(main())
