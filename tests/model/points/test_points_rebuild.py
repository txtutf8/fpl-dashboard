"""Step 3e: the rebuild command (rebuild.py), in a hand-made git repo in a temporary folder.

The repo holds a tiny fake model package with step 3d's Outputs (engine.live_inputs, engine.project, variants.active,
save.table_problems, ranges.settings, confidence.settings). Its numbers show which code and which data ran:
xpts = the newest player list's value x the code's FACTOR x the variant's scale. A later commit changes FACTOR and
adds a list saved after the deadline, so a rebuild that used newer code or newer data would show it.
The clock the model read shows too: clock_seconds is its time in whole seconds, and the range xpts_p10 follows it
(its second), as the real simulation's draws follow tiny input gaps. Code from before step 3e.1 reads
pd.Timestamp.now; code from step 3e.1 on holds a copy of the real src/fpl/model/clock.py and reads clock.now().
The rebuild runs for real: git worktree, a separate Python process, the old checkout's own files.
"""

from __future__ import annotations

import gzip
import json
import os
import subprocess
import textwrap
from pathlib import Path

import pandas as pd
import pytest

from src.fpl.model.points import rebuild as RB

D13 = pd.Timestamp("2026-12-01T18:30:00Z")
D14 = pd.Timestamp("2026-12-05T11:00:00Z")
DEADLINES = {12: pd.Timestamp("2026-11-27T18:30:00Z"), 13: D13, 14: D14, 15: pd.Timestamp("2026-12-12T13:30:00Z")}
H = pd.Timedelta(hours=1)

ENGINE = '''
import json
from dataclasses import dataclass
from pathlib import Path
import pandas as pd
{clock_import}

FACTOR = {factor}
COLUMNS = ["variant", "player_id", "fixture_id", "made_for_gameweek", "target_gameweek", "xpts", "xpts_p10",
           "confidence", "confidence_reason", "clock_seconds"]

@dataclass
class Inputs:
    made_for: object
    players: pd.DataFrame
    value: float

def live_inputs(as_of=None, data_dir=None):
    {fail}
    d = json.loads((Path(data_dir) / "inputs.json").read_text())
    when = {now_inputs} if as_of is None else pd.Timestamp(as_of)
    lists = [x for x in d["lists"] if as_of is None or pd.Timestamp(x["saved_at"]) <= when]
    newest = max(lists, key=lambda x: x["saved_at"])
    later = [int(g) for g, t in d["deadlines"].items() if pd.Timestamp(t) >= when]
    players = pd.DataFrame({{"player_id": [1], "saved_at": [pd.Timestamp(newest["saved_at"])]}})
    return Inputs(min(later) if later else None, players, newest["value"])

def project(inputs, variant, settings):
    now = {now_project}
    row = {{"variant": variant, "player_id": 1, "fixture_id": 100, "made_for_gameweek": inputs.made_for,
           "target_gameweek": inputs.made_for, "xpts": inputs.value * FACTOR * settings.scale,
           "xpts_p10": float(now.second), "confidence": "high", "confidence_reason": None,
           "clock_seconds": int(now.timestamp())}}
    return pd.DataFrame([row], columns=COLUMNS)
'''

VARIANTS = '''
import json
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class Settings:
    scale: float
    def to_dict(self):
        return {"scale": self.scale}

@dataclass(frozen=True)
class Variant:
    name: str
    role: str
    start_gameweek: int
    active: bool
    settings: Settings

def active(path=None):
    data = json.loads(Path(path).read_text())
    return [Variant(v["name"], v["role"], v["start_gameweek"], v["active"], Settings(v["settings"]["scale"]))
            for v in data["variants"] if v["active"]]
'''

SAVE = "def table_problems(table):\n    return ['negative xpts'] if (table['xpts'] < 0).any() else []\n"
RANGES = "def settings():\n    return {'draws': 10, 'seed': 1}\n"
CONFIDENCE = "def settings():\n    return {'low_minutes': 450}\n"


class Repo:
    """A hand-made git repo with commits at chosen committer times."""

    def __init__(self, root: Path):
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        self.git("init", "--quiet", "--initial-branch=main")
        self.git("config", "user.name", "test")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "commit.gpgsign", "false")

    def git(self, *args, when: pd.Timestamp | None = None) -> str:
        env = dict(os.environ)
        if when is not None:
            stamp = f"{int(when.timestamp())} +0000"
            env.update(GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp)
        return subprocess.run(["git", *args], cwd=self.root, env=env, capture_output=True, text=True,
                              check=True).stdout.strip()

    def write(self, rel: str, text: str | bytes) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text) if isinstance(text, bytes) else path.write_text(text)

    def commit(self, when: pd.Timestamp, message: str = "change") -> str:
        self.git("add", "-A")
        self.git("commit", "--quiet", "--allow-empty", "-m", message, when=when)
        return self.git("rev-parse", "HEAD")

    def code(self, factor: float, fail: bool = False, clock: bool = False, stray: bool = False) -> None:
        """The fake model. clock: step 3e.1's model clock (a copy of the real clock.py; the engine reads clock.now()).
        stray: with clock, project() still reads pd.Timestamp.now itself (a clock read that bypasses the model clock)."""
        for rel in ("src/__init__.py", "src/fpl/__init__.py", "src/fpl/model/__init__.py",
                    "src/fpl/model/points/__init__.py"):
            self.write(rel, "")
        fail_line = "raise RuntimeError('a bug at that time')" if fail else "pass"
        real = 'pd.Timestamp.now(tz="UTC")'
        if clock:
            self.write("src/fpl/model/clock.py", (RB.ROOT / "src" / "fpl" / "model" / "clock.py").read_text())
        reads = {"clock_import": "from src.fpl.model import clock as model_clock" if clock else "",
                 "now_inputs": "model_clock.now()" if clock else real,
                 "now_project": real if stray or not clock else "model_clock.now()"}
        self.write("src/fpl/model/points/engine.py",
                   textwrap.dedent(ENGINE.format(factor=factor, fail=fail_line, **reads)))
        self.write("src/fpl/model/points/variants.py", VARIANTS)
        self.write("src/fpl/model/points/save.py", SAVE)
        self.write("src/fpl/model/points/ranges.py", RANGES)
        self.write("src/fpl/model/points/confidence.py", CONFIDENCE)

    def variants(self, *items) -> None:
        self.write("config/variants.json", json.dumps({"variants": [
            {"name": n, "role": r, "start_gameweek": s, "active": True, "description": "x", "settings": {"scale": k}}
            for n, r, s, k in items]}))

    def inputs(self, lists) -> None:
        self.write("data/inputs.json", json.dumps({
            "lists": [{"saved_at": t.isoformat(), "value": v} for t, v in lists],
            "deadlines": {str(g): t.isoformat() for g, t in DEADLINES.items()}}))

    def deadline_copy(self, gw: int) -> None:
        for name in ("bootstrap.json.gz", "fixtures.json.gz"):
            self.write(f"data/deadlines/gw{gw:02d}/{name}", gzip.compress(b"{}"))
        self.write(f"data/deadlines/gw{gw:02d}/meta.json", json.dumps({"gameweek": gw}))


@pytest.fixture
def world(tmp_path):
    """Commit A: the code and data at the GW13 deadline (a deadline copy, a list 6 h old).
    Commit B, after the GW13 deadline: new code (FACTOR 2) and a list saved after the deadline.
    Commit C, 20 h before GW14: a newer list (30 h before), no deadline copy of GW14.
    Commit D, after GW14: a saved file of main for GW14 (the save job's file)."""
    r = Repo(tmp_path / "repo")
    r.code(1.0)
    r.variants(("main", "main", 13, 1.0), ("later", "challenger", 14, 10.0))
    r.inputs([(D13 - 6 * H, 5.0)])
    r.deadline_copy(13)
    r.write("README", "x")
    r.a = r.commit(D13 - 5 * H, "A")
    r.code(2.0)
    r.inputs([(D13 - 6 * H, 5.0), (D13 + 0.5 * H, 9.0)])
    r.b = r.commit(D13 + 1 * H, "B")
    r.inputs([(D13 - 6 * H, 5.0), (D13 + 0.5 * H, 9.0), (D14 - 30 * H, 7.0)])
    r.c = r.commit(D14 - 20 * H, "C")
    r.write("data/projections/main/gw14.csv.gz", gzip.compress(b"saved,by,the,job\n"))
    r.write("data/projections/main/gw14.meta.json", json.dumps({"saved_at": "2026-12-05T10:00:00Z"}))
    r.d = r.commit(D14 + 2 * H, "D")
    return r


def fill(r: Repo, **kw):
    return RB.fill(repo_dir=r.root, now=D14 + 3 * H, deadline_list=DEADLINES, **kw)


def files(folder: Path) -> dict[str, bytes]:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


# ---------- live_commit ----------

def test_live_commit_is_the_newest_first_parent_commit_before_the_deadline(tmp_path):
    r = Repo(tmp_path / "repo")
    r.write("f", "1")
    a = r.commit(D13 - 3 * H, "A")
    r.git("checkout", "--quiet", "-b", "feature")
    r.write("g", "1")
    feature = r.commit(D13 - 1 * H, "a branch commit, newer than B")
    r.git("checkout", "--quiet", "main")
    r.write("f", "2")
    b = r.commit(D13 - 2 * H, "B")
    r.write("f", "3")
    r.commit(D13, "exactly at the deadline: not before it")
    r.write("f", "4")
    r.commit(D13 + pd.Timedelta(seconds=1), "one second after")
    r.git("merge", "--quiet", "--no-ff", "-m", "merge after the deadline", "feature", when=D13 + 2 * H)
    assert RB.live_commit(D13, r.root) == b  # not the branch commit, not the commits at or after the deadline
    assert RB.live_commit(D13 - 2.5 * H, r.root) == a
    assert RB.live_commit(D13 - 3 * H, r.root) is None  # nothing before the first commit
    assert RB.live_commit(D13 + 3 * H, r.root) == r.git("rev-parse", "HEAD")  # the merge itself, once it is first
    assert feature != b


def test_live_commit_uses_main_not_the_branch_checked_out(world):
    world.git("checkout", "--quiet", "-b", "work", world.a)
    world.write("x", "y")
    world.commit(D14 - 1 * H, "work branch")
    assert RB.main_ref(world.root) == "main"
    assert RB.live_commit(D14, world.root) == world.c


def test_history_checked_in_a_full_repo(world, tmp_path):
    assert RB.history_checked(world.root) is True
    assert RB.history_checked(tmp_path) is False  # not a git checkout


# ---------- fill ----------

def test_fill_rebuilds_every_gap_and_only_gaps(world):
    projections_before = files(world.root / "data" / "projections")
    lines = fill(world)
    assert sum(line.startswith("OK: ") and "rebuilt rebuilt/" in line for line in lines) == 2, lines
    assert not any(line.startswith("PROBLEM") for line in lines)
    out = files(world.root / "data" / "rebuilt")
    # GW13: main only ("later" starts at GW14). GW14: "later" only (main has a saved file). GW12: no commit. GW15: open.
    assert sorted(out) == ["later/gw14.csv.gz", "later/gw14.meta.json", "main/gw13.csv.gz", "main/gw13.meta.json"]
    assert files(world.root / "data" / "projections") == projections_before  # never touched


def test_fill_uses_the_live_commits_code_and_data_with_a_deadline_copy(world):
    fill(world)
    csv_path, meta_path = RB.rebuilt_paths("main", 13, world.root / "data")
    table = pd.read_csv(csv_path)
    assert table["xpts"].tolist() == [5.0]  # commit A: value 5 x FACTOR 1; not B's code (x2) nor B's list (9)
    meta = json.loads(meta_path.read_text())
    assert meta["rebuilt"] is True and meta["code_version"] == world.a
    assert pd.Timestamp(meta["as_of"]) == D13 and pd.Timestamp(meta["deadline_time"]) == D13
    assert meta["has_deadline_copy"] is True and meta["data_age_hours"] == 6.0
    assert meta["settings"] == {"scale": 1.0} and meta["rows"] == 1 and meta["role"] == "main"
    assert meta["ranges"] == {"draws": 10, "seed": 1} and meta["confidence"] == {"low_minutes": 450}
    assert RB.meets_rule(meta, D13, RB.live_commit(D13, world.root)) is None
    # Step 3e.1: the model's clock was the deadline (old code: its pd.Timestamp.now), and the meta records it.
    assert meta["model_clock"] == "2026-12-01T18:30:00Z"
    assert table["clock_seconds"].tolist() == [int(D13.timestamp())]


def test_fill_without_a_deadline_copy_records_the_data_age(world):
    fill(world)
    csv_path, meta_path = RB.rebuilt_paths("later", 14, world.root / "data")
    assert pd.read_csv(csv_path)["xpts"].tolist() == [140.0]  # commit C: value 7 x FACTOR 2 x scale 10
    meta = json.loads(meta_path.read_text())
    assert meta["code_version"] == world.c and meta["has_deadline_copy"] is False
    assert meta["data_age_hours"] == 30.0 and pd.Timestamp(meta["newest_input_at"]) == D14 - 30 * H


def test_fill_never_overwrites_a_rebuilt_file(world):
    fill(world)
    before = files(world.root / "data" / "rebuilt")
    lines = fill(world)
    assert lines == ["OK: no gap. Every passed deadline from each variant's start has a saved or a rebuilt file."]
    assert files(world.root / "data" / "rebuilt") == before
    lines = fill(world, gameweek=13, variant="main")
    assert any("a rebuilt file exists" in line for line in lines)
    assert files(world.root / "data" / "rebuilt") == before


def test_fill_one_gameweek_and_one_variant(world):
    lines = fill(world, gameweek=14)
    assert any("main, GW14: a saved file exists" in line for line in lines)
    assert sorted(files(world.root / "data" / "rebuilt")) == ["later/gw14.csv.gz", "later/gw14.meta.json"]
    assert fill(world, gameweek=15)[0].startswith("INFO: GW15: the deadline")
    assert fill(world, gameweek=12) == ["PROBLEM: GW12: no commit on main before the deadline. It cannot be rebuilt."]


def test_fill_writes_nothing_when_the_old_code_fails(world, tmp_path):
    r = Repo(tmp_path / "broken")
    r.code(1.0, fail=True)
    r.variants(("main", "main", 13, 1.0))
    r.inputs([(D13 - 6 * H, 5.0)])
    r.commit(D13 - 5 * H)
    lines = RB.fill(gameweek=13, repo_dir=r.root, now=D13 + H, deadline_list=DEADLINES)
    assert len(lines) == 1 and lines[0].startswith("PROBLEM: main, GW13: the code at ")
    assert "a bug at that time" in lines[0]
    assert not (r.root / "data" / "rebuilt").exists()


def test_fill_writes_nothing_for_a_table_that_breaks_the_contract(tmp_path):
    r = Repo(tmp_path / "neg")
    r.code(-1.0)
    r.variants(("main", "main", 13, 1.0))
    r.inputs([(D13 - 6 * H, 5.0)])
    r.commit(D13 - 5 * H)
    lines = RB.fill(repo_dir=r.root, now=D13 + H, deadline_list=DEADLINES)
    assert any("PROBLEM: main, GW13: the table breaks the contract: negative xpts" in line for line in lines)
    assert not (r.root / "data" / "rebuilt").exists()


def test_the_worktree_is_removed_after_the_run(world):
    fill(world)
    listed = world.git("worktree", "list").splitlines()
    assert len(listed) == 1  # only the repo itself


# ---------- compare ----------

def _iso(ts: pd.Timestamp) -> str:
    return ts.isoformat().replace("+00:00", "Z")


def _saved(r: Repo, gw: int, xpts: float, saved_at: pd.Timestamp, code_version: str | None,
           model_clock: pd.Timestamp | None = None, run_clock: pd.Timestamp | None = None, p10: float | None = None):
    """A saved file as the save job writes it. run_clock: the clock the model read in that save (default: the
    model clock, else saved_at). p10: default the fake's range at that clock. model_clock: written in the meta."""
    run_clock = run_clock or model_clock or saved_at
    row = {"variant": "main", "player_id": 1, "fixture_id": 100, "made_for_gameweek": gw, "target_gameweek": gw,
           "xpts": xpts, "xpts_p10": float(run_clock.second) if p10 is None else p10, "confidence": "high",
           "confidence_reason": None, "clock_seconds": int(run_clock.timestamp())}
    r.write(f"data/projections/main/gw{gw:02d}.csv.gz", gzip.compress(pd.DataFrame([row]).to_csv(index=False).encode()))
    meta = {"saved_at": _iso(saved_at)}
    if code_version:
        meta["code_version"] = code_version
    if model_clock is not None:
        meta["model_clock"] = _iso(model_clock)
    r.write(f"data/projections/main/gw{gw:02d}.meta.json", json.dumps(meta))


def test_compare_replays_the_save_with_its_commit_and_clock(world):
    saved_at = D14 - 1 * H
    _saved(world, 14, 7.0 * 2.0, saved_at, world.c)  # commit C's code and data, as the save job made it
    world.commit(D14 + 2.5 * H)
    lines = RB.compare(gameweek=14, repo_dir=world.root)
    assert lines[0].startswith("OK: main, GW14"), lines
    assert "xpts 0" in lines[0] and "clock_seconds 0" in lines[0]  # the model's clock was set to saved_at
    assert not (world.root / "data" / "rebuilt").exists()  # compare writes nothing


def test_compare_a_file_saved_before_step_3e1_gives_its_ranges_info(world):
    """No model_clock in the meta: the clock is saved_at, as before. The save's model read the clock 23 seconds
    earlier, so the range differs: INFO, not PROBLEM. xpts and the labels are still judged."""
    saved_at = D14 - 1 * H
    _saved(world, 14, 7.0 * 2.0, saved_at, world.c, run_clock=saved_at - pd.Timedelta(seconds=23))
    lines = RB.compare(gameweek=14, repo_dir=world.root)
    assert len(lines) == 2, lines
    assert lines[0].startswith("OK: main, GW14 (commit") and "clock 2026-12-05T10:00:00Z: its saved_at" in lines[0]
    assert "xpts 0," in lines[0] and "xpts_p10 37" in lines[0]  # 23 s before a whole minute: second 37 vs 0
    assert lines[1] == ("INFO: main, GW14: saved before step 3e.1: no model clock, ranges cannot be replayed "
                        "(xpts_sd, xpts_p10, xpts_p50, xpts_p90, p_6plus are not judged).")
    _saved(world, 14, 7.0 * 2.0 + 2e-6, saved_at, world.c, run_clock=saved_at - pd.Timedelta(seconds=23))
    lines = RB.compare(gameweek=14, repo_dir=world.root)
    assert lines[0].startswith("PROBLEM: main, GW14") and lines[1].startswith("INFO: main, GW14: saved before")


@pytest.fixture
def clock_world(world):
    """Commit E, after commit D: step 3e.1's code (the model clock) on the same data.
    The save made from it: model clock 09:59:37, written 28 seconds later (the next hour: 10:00:05)."""
    world.code(2.0, clock=True)
    world.e = world.commit(D14 + 3 * H, "E: step 3e.1")
    world.model_clock = D14 - 1 * H - pd.Timedelta(seconds=23)
    world.saved_at = D14 - 1 * H + pd.Timedelta(seconds=5)
    return world


def test_compare_a_file_with_a_model_clock_replays_every_column(clock_world):
    w = clock_world
    _saved(w, 14, 7.0 * 2.0, w.saved_at, w.e, model_clock=w.model_clock)
    lines = RB.compare(gameweek=14, repo_dir=w.root)
    assert len(lines) == 1, lines  # no INFO line: the ranges are judged
    assert lines[0].startswith(f"OK: main, GW14 (commit {w.e[:7]} from its meta, model clock 2026-12-05T09:59:37Z "
                               "from its meta): the rebuilt file equals the saved one (every column matches")
    assert "xpts_p10 0," in lines[0] and "clock_seconds 0" in lines[0]  # the model clock, not saved_at


def test_compare_a_file_with_a_model_clock_judges_the_ranges(clock_world):
    w = clock_world
    _saved(w, 14, 7.0 * 2.0, w.saved_at, w.e, model_clock=w.model_clock, p10=36.0)
    lines = RB.compare(gameweek=14, repo_dir=w.root)
    assert len(lines) == 1 and lines[0].startswith("PROBLEM: main, GW14") and "xpts_p10 1," in lines[0], lines


def test_compare_finds_a_clock_read_that_bypasses_the_model_clock(clock_world):
    """New code whose project() reads pd.Timestamp.now itself. The save got the real time; the replay gets the real
    time now. Compare fixes only the model clock (the commit's own clock.fixed), so it does not hide the read."""
    w = clock_world
    w.code(2.0, clock=True, stray=True)
    stray = w.commit(D14 + 4 * H, "F: a stray clock read")
    _saved(w, 14, 7.0 * 2.0, w.saved_at, stray, model_clock=w.model_clock)
    lines = RB.compare(gameweek=14, repo_dir=w.root)
    assert lines[0].startswith("PROBLEM: main, GW14") and "clock_seconds 0." not in lines[0], lines


def test_compare_says_problem_for_a_model_clock_that_is_not_a_time(clock_world):
    w = clock_world
    _saved(w, 14, 14.0, w.saved_at, w.e, model_clock=w.model_clock)
    meta_path = w.root / "data" / "projections" / "main" / "gw14.meta.json"
    meta_path.write_text(json.dumps({**json.loads(meta_path.read_text()), "model_clock": "soon"}))
    lines = RB.compare(gameweek=14, repo_dir=w.root)
    assert lines == ["PROBLEM: main, GW14: the meta's model_clock is not a time: 'soon'."]


def test_compare_finds_a_gap(world):
    _saved(world, 14, 14.001, D14 - 1 * H, world.c)
    lines = RB.compare(gameweek=14, repo_dir=world.root)
    assert lines[0].startswith("PROBLEM: main, GW14") and "xpts 0.001" in lines[0]


def test_compare_an_older_file_uses_the_newest_commit_before_its_save(world):
    _saved(world, 14, 14.0, D14 - 1 * H, None)  # no code_version: from git, the newest main commit before saved_at
    lines = RB.compare(repo_dir=world.root)
    assert lines[0].startswith(f"OK: main, GW14 (commit {world.c[:7]} from the newest main commit before")


def test_compare_tables_rules():
    base = pd.DataFrame({"variant": ["main"] * 2, "player_id": [1, 2], "fixture_id": [9, 9], "xpts": [1.0, 2.0],
                         "xpts_p10": [0.0, 1.0], "confidence": ["high", "low"], "confidence_reason": [None, "new"]})
    assert RB.compare_tables(base, base.copy())[1] is True
    near = base.assign(xpts=base["xpts"] + 4e-7)
    assert RB.compare_tables(base, near)[1] is True
    assert RB.compare_tables(base, base.assign(xpts=base["xpts"] + 2e-6))[1] is False
    assert RB.compare_tables(base, base.assign(xpts_p10=[0.0, 2.0]))[1] is False
    assert RB.compare_tables(base, base.assign(confidence=["high", "high"]))[1] is False
    assert RB.compare_tables(base, base.iloc[:1])[1] is False
    # Step 3e.1. With a model clock (the default) every column counts: other numbers within the xpts limit, other
    # text equal. Without one (saved before step 3e.1): the ranges and the other columns are only reported.
    more = base.assign(pts_goals=[0.5, 1.0], name=["a", "b"])
    assert RB.compare_tables(more, more.assign(pts_goals=[0.5, 1.0 + 4e-7]))[1] is True
    assert RB.compare_tables(more, more.assign(pts_goals=[0.5, 1.0 + 2e-6]))[1] is False
    assert RB.compare_tables(more, more.assign(name=["a", "c"]))[1] is False
    old = {"has_model_clock": False}
    assert RB.compare_tables(more, more.assign(pts_goals=[0.5, 1.5], name=["a", "c"]), **old)[1] is True
    assert RB.compare_tables(base, base.assign(xpts_p10=[0.0, 2.0]), **old)[1] is True
    assert RB.compare_tables(base, base.assign(xpts=base["xpts"] + 2e-6), **old)[1] is False
    assert RB.compare_tables(base, base.assign(confidence=["high", "high"]), **old)[1] is False
    assert RB.compare_tables(base, base.iloc[:1], **old)[1] is False


# ---------- the rule ----------

def test_meets_rule():
    good = {"rebuilt": True, "as_of": "2026-12-01T18:30:00Z", "code_version": "a" * 40}
    assert RB.meets_rule(good, D13, "a" * 40) is None
    assert RB.meets_rule(good, D13, None) is None  # the live commit cannot be checked here: the meta counts
    assert "not the live commit" in RB.meets_rule(good, D13, "b" * 40)
    assert "not the deadline" in RB.meets_rule({**good, "as_of": "2026-12-01T18:00:00Z"}, D13, "a" * 40)
    assert "does not say rebuilt" in RB.meets_rule({**good, "rebuilt": False}, D13, "a" * 40)
    assert "no code version" in RB.meets_rule({**good, "code_version": "unknown"}, D13, None)


def test_main_reports_and_exits_with_1_on_a_problem(monkeypatch, capsys):
    monkeypatch.setattr(RB, "rebuild", lambda mode, gw, v: ["OK: fine"])
    assert RB.main(["--mode", "fill"]) == 0
    monkeypatch.setattr(RB, "rebuild", lambda mode, gw, v: ["PROBLEM: bad"])
    assert RB.main(["--mode", "compare", "--gameweek", "13"]) == 1
    assert "PROBLEM: bad" in capsys.readouterr().out


# ---------- the job ----------

def test_the_rebuild_job():
    """Started by hand only, full history, the shared run group, and it commits only data/rebuilt."""
    text = (Path(RB.ROOT) / ".github" / "workflows" / "rebuild.yml").read_text()
    on = text[text.index("\non:"):text.index("\npermissions:")]
    assert "workflow_dispatch:" in on and "schedule:" not in on and "workflow_run:" not in on
    assert "fetch-depth: 0" in text
    assert "group: collect-data" in text and "cancel-in-progress: false" in text
    assert "defaults:\n  run:\n    shell: bash\n" in text  # pipefail: a PROBLEM makes the run red
    commit_step = text[text.index("- name: Commit rebuilt files"):]
    # Step 1.7: the push goes through push.sh (3 tries), with data/rebuilt as its only path.
    assert 'bash .github/scripts/push.sh "data: rebuilt projections' in commit_step
    assert commit_step.rstrip().endswith(" data/rebuilt")
    assert "projections" not in commit_step.replace("rebuilt projections", "")
    assert "${{ inputs.gameweek }}" not in text.split("run: |")[1]  # inputs go through the environment
