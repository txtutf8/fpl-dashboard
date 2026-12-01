"""Step 3e.1: one model clock per save (src/fpl/model/clock.py).

The model reads "now" through four as_of helpers (teams, rates, minutes, the points engine). Inside clock.fixed()
each gets the one fixed value; outside it, the real clock. A scan keeps every other clock read out of the model.
The save job's use of it: tests/model/points/test_points_save.py. The time decay: tests/model/teams/.
"""

from __future__ import annotations

import ast
import threading
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pytest

from src.fpl.model import clock
from src.fpl.model.minutes import model as minutes_model
from src.fpl.model.points import engine
from src.fpl.model.rates import model as rates_model
from src.fpl.model.teams import model as teams_model

SRC = Path(__file__).resolve().parents[2] / "src" / "fpl"
FOUR = {"teams": teams_model, "rates": rates_model, "minutes": minutes_model, "points engine": engine}
WHEN = pd.Timestamp("2026-12-01T17:00:00Z")


def test_outside_a_save_the_model_clock_is_the_real_clock():
    before = pd.Timestamp.now(tz="UTC")
    got = clock.now()
    assert before <= got <= pd.Timestamp.now(tz="UTC") and str(got.tz) == "UTC"
    assert clock.fixed_value() is None


def test_inside_fixed_every_read_gets_the_one_value_and_the_real_clock_comes_back():
    with clock.fixed(WHEN) as value:
        assert value == WHEN and clock.fixed_value() == WHEN
        assert clock.now() == WHEN and clock.now() == WHEN  # two reads, one value
    assert clock.fixed_value() is None


def test_the_clock_comes_back_after_an_error_and_after_a_nested_block():
    with pytest.raises(RuntimeError):
        with clock.fixed(WHEN):
            raise RuntimeError("a model error")
    assert clock.fixed_value() is None
    with clock.fixed(WHEN):
        with clock.fixed(WHEN + pd.Timedelta(hours=1)):
            assert clock.now() == WHEN + pd.Timedelta(hours=1)
        assert clock.now() == WHEN
    assert clock.fixed_value() is None


@pytest.mark.parametrize("when, want", [
    (datetime(2026, 12, 1, 16, 59, 59, 999999, tzinfo=timezone.utc), "2026-12-01T16:59:59Z"),  # just before a second
    (datetime(2026, 12, 1, 17, 0, 0, tzinfo=timezone.utc), "2026-12-01T17:00:00Z"),
    (pd.Timestamp("2026-12-01 17:00:00.5"), "2026-12-01T17:00:00Z"),  # no zone: UTC
    (pd.Timestamp("2026-12-01 18:00:00.25", tz="Europe/Oslo"), "2026-12-01T17:00:00Z"),  # another zone: to UTC
    ("2026-12-01T17:00:00Z", "2026-12-01T17:00:00Z"),  # the meta's own text gives the same value back
])
def test_the_clock_is_rounded_down_to_the_whole_second_in_utc(when, want):
    with clock.fixed(when) as value:
        given = pd.Timestamp(when)
        given = given.tz_localize("UTC") if given.tzinfo is None else given
        assert clock.text(value) == want
        assert value <= given  # never later than the run it stands for
        assert value == pd.Timestamp(want) and value.unit == pd.Timestamp.now(tz="UTC").unit


def test_a_fixed_clock_does_not_reach_another_thread():
    seen = []
    with clock.fixed(WHEN):
        worker = threading.Thread(target=lambda: seen.append(clock.fixed_value()))
        worker.start()
        worker.join()
    assert seen == [None]


@pytest.mark.parametrize("name", FOUR)
def test_each_of_the_four_model_modules_reads_the_fixed_clock(name):
    module = FOUR[name]
    with clock.fixed(WHEN + pd.Timedelta(milliseconds=700)):
        assert module._as_of(None) == WHEN  # as_of=None: the fixed model clock
        assert module._as_of(WHEN - pd.Timedelta(days=3)) == WHEN - pd.Timedelta(days=3)  # a given as_of wins
    real = module._as_of(None)
    assert abs(real - pd.Timestamp.now(tz="UTC")) < pd.Timedelta(minutes=1)  # outside a save: the real clock


# ---------- no other clock read in the model ----------

CLOCK_CALLS = {"now", "today", "utcnow"}  # pd.Timestamp.now, datetime.now, date.today, pd.Timestamp.utcnow ...
MODEL_CLOCK = {"clock", "model_clock"}  # clock.now() is the one allowed read: the names the model imports it as
# Places that may read the real clock. Each is outside the projections a save writes.
ALLOWED = {
    "model/clock.py": "the model clock itself",
    "model/points/save.py": "the job's clock: what to save, saved_at and the deadline guard",
    "model/points/rebuild.py": "the rebuild's own clock: which deadlines passed, rebuilt_at",
    "model/minutes/model.py:save_formula": "made_at of weights.json (the tune step, not a save)",
    "past/fetch.py": "saved_at of the past-season files (a one-off fetch)",
}


def clock_reads(path: Path, root: Path = SRC) -> list[str]:
    """Each call of .now(), .today() or .utcnow() in a file, and each "now"/"today" text given to pd.Timestamp or
    pd.to_datetime, as "<file>:<function>" (the file alone at module level). root: the folder the names start at."""
    rel = path.relative_to(root).as_posix()
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = []

    def visit(node, where):
        for child in ast.iter_child_nodes(node):
            inner = f"{rel}:{child.name}" if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) else where
            if isinstance(child, ast.Call):
                func = child.func
                name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
                owner = getattr(func.value, "id", "") if isinstance(func, ast.Attribute) else ""
                text_now = name in ("Timestamp", "to_datetime") and any(
                    isinstance(a, ast.Constant) and a.value in ("now", "today") for a in child.args)
                if (name in CLOCK_CALLS and owner not in MODEL_CLOCK) or text_now:
                    out.append(where)
            visit(child, inner)

    visit(tree, rel)
    return out


def test_the_model_reads_the_clock_only_through_the_model_clock():
    """Every clock read in the model, the loader and the past-season tables goes through clock.now().
    The checks (*/check.py) keep the real clock: they run outside a save."""
    found = []
    for folder in ("model", "load", "past"):
        for path in sorted((SRC / folder).rglob("*.py")):
            if path.name == "check.py":
                continue
            for where in clock_reads(path):
                if where not in ALLOWED and where.split(":")[0] not in ALLOWED:
                    found.append(where)
    assert found == [], f"A clock read outside src/fpl/model/clock.py (use clock.now() or as_of): {found}"


def test_the_scan_finds_a_clock_read(tmp_path):
    """The scan is not blind: a hand-made model file with three direct clock reads gives all three."""
    bad = tmp_path / "model" / "bad.py"
    bad.parent.mkdir()
    bad.write_text("import pandas as pd\nfrom datetime import datetime\n"
                   "def decay(as_of=None):\n    return pd.Timestamp.now(tz='UTC')\n"
                   "def other():\n    return datetime.now()\n"
                   "WHEN = pd.Timestamp('now')\n"
                   "def fine(as_of=None):\n    return clock.now() if as_of is None else pd.Timestamp(as_of)\n")
    assert clock_reads(bad, root=tmp_path) == ["model/bad.py:decay", "model/bad.py:other", "model/bad.py"]
