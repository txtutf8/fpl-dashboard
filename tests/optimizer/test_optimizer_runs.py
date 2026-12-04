"""Step 11a, chunk 5 and 6: the 10 runs of a decision (src/fpl/optimizer/runs.py; decision 10 of docs/design.md).
Hand-made draws and the hand-made squad of fake_optimizer.py only: no real team ID and no real manager's data.

The rule: N = floor(10 x the share of draws with a gain above 0) ("better in N of 10"); N runs from the draws that
come out ahead, 10 - N from the draws that come out behind, each the middle of an equal slice; low to high.
"""

from dataclasses import replace

import numpy as np
import pytest

import fake_optimizer as fake
import fake_team as F
from src.fpl.optimizer import chips as C
from src.fpl.optimizer import moves as M
from src.fpl.optimizer import plan as PL
from src.fpl.optimizer import runs as R
from src.fpl.optimizer import team as T

SETTINGS = replace(F.SETTINGS, horizon=2, draws=10)
EXTRA = {31: ("FWD", 6, 50), 32: ("FWD", 7, 50), 33: ("MID", 8, 50), 34: ("FWD", 9, 55)}


def gains(share: float, n: int = 200, seed: int = 1) -> np.ndarray:
    """n hand-made gains in whole points: round(share x n) of them above 0 (1 to 9), the others at -6 to 0 (some 0)."""
    rng = np.random.default_rng(seed)
    k = round(share * n)
    ahead = rng.integers(1, 10, size=k)
    behind = rng.integers(-6, 1, size=n - k)
    behind[: min(len(behind), 3)] = 0  # a gain of 0 comes out behind (not ahead)
    g = np.concatenate([ahead, behind]).astype(float)
    rng.shuffle(g)
    return g


# ---------- the rule, on hand-made draws (the step file's seven shares) ----------

@pytest.mark.parametrize("share, n", [(0.0, 0), (0.09, 0), (0.10, 1), (0.69, 6), (0.70, 7), (0.95, 9), (1.0, 10)])
def test_exactly_n_lime_runs_at_each_share(share, n):
    """Each time exactly N runs above 0, N = better_in; the rest at 0 or below; low to high (edge case E45)."""
    g = gains(share)
    got = R.runs(g)
    assert len(got) == R.RUNS and list(got) == sorted(got)
    assert R.count(float((g > 0).mean())) == n == R.above(got)
    assert all(r > 0 for r in got[R.RUNS - n:]) and all(r <= 0 for r in got[:R.RUNS - n])
    c = PL.Candidate(((),), float(g.mean()), float((g > 0).mean()), 0, runs=got)
    assert c.better_in == n == R.above(c.runs)  # the words, the colours and the margin give one count


def test_the_old_way_puts_7_runs_ahead_at_a_share_of_0_69():
    """Why decision 10: the 5%, 15% ... 95% points of all draws give 7 above 0 at a share of 0.69. The margin says 6."""
    g = gains(0.69)
    old = np.quantile(g, (np.arange(10) + 0.5) / 10)
    assert (old > 0).sum() == 7 and R.above(R.runs(g)) == 6


def test_each_run_is_the_middle_of_an_equal_slice_of_its_side():
    """10 draws: 1 to 7 ahead (7 of 10), and -3, -2, 0 behind. Each draw is its own slice: the runs are the draws."""
    g = np.array([5, -3, 1, 7, 0, 2, 6, -2, 3, 4], dtype=float)
    assert R.runs(g) == (-3.0, -2.0, 0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0)
    # 20 draws, 10 of 10 ahead: two draws per slice, the middle is between them (linear)
    assert R.runs(np.arange(1, 21, dtype=float)) == tuple(1.5 + 2 * k for k in range(10))
    # every draw at 0: hold every week against itself, 0 of 10, ten runs at 0
    assert R.runs(np.zeros(2000)) == (0.0,) * 10


def test_no_draws_no_runs():
    """FPL's numbers team has one number, no draws: no runs."""
    assert R.runs(None) is None and R.runs(3.5) is None and R.runs(np.float64(2.0)) is None


def test_the_file_keeps_2_decimals_and_the_count():
    """A run just above 0 saves as 0.01 (never as 0); a run just below 0 saves as 0.0 (never as -0.0)."""
    got = R.saved((-1.234, -0.004, 0.0, 0.004, 0.006, 2.345, 3.0, 4.0, 5.0, 6.0))
    assert got == [-1.23, 0.0, 0.0, 0.01, 0.01, 2.35, 3.0, 4.0, 5.0, 6.0] and R.above(got) == 7
    assert str(got[1]) == "0.0" and R.saved(None) is None


# ---------- the optimizer keeps the runs: plans, step 6a's moves, chips ----------

def info(extra=EXTRA) -> dict:
    out = {p: M.Player(fake.POSITION[p], fake.CLUB[p], 50) for p in fake.SQUAD}
    out.update({p: M.Player(pos, club, price) for p, (pos, club, price) in extra.items()})
    return out


def plan_on(spec: dict, gameweeks=(13, 14), settings=SETTINGS, extra=EXTRA) -> PL.Plan:
    board = PL.Board.of_points(fake.hand_points(spec, gameweeks))
    inf = info(extra)
    pos = {p: x.position for p, x in inf.items()}
    return PL.search(board, list(fake.SQUAD), pos, {p: 50 for p in fake.SQUAD}, 5, 1, inf, set(extra), settings,
                     PL.margin(settings))


def ride_world() -> dict:
    """GW13: 31 and 33 for bench players 15 and 12 (draws 8 to 10 lose); GW14: 34 adds points in every draw."""
    d31, d33 = [12, 12, 12, 12, 12, 12, 12, 9, 4, 4], [11, 11, 11, 11, 11, 11, 11, 1, 6, 1]
    out = fake.squad_spec(2)
    out.update({31: [(sum(d31) / 10, d31), None], 33: [(sum(d33) / 10, d33), None], 34: [None, (7, 7)]})
    return out


def test_every_plan_with_draws_has_its_runs():
    """The chosen, best and followed plans, and each plan's `this week` (rule b): N of 10 runs above 0."""
    p = plan_on(ride_world())
    shown = [c for c in (p.chosen, p.best, p.followed) if c is not None]
    shown += [c.this_week for c in shown if c.this_week is not None]
    assert shown and p.status == PL.MOVE
    for c in shown:
        assert len(c.runs) == 10 and R.above(c.runs) == c.better_in and list(c.runs) == sorted(c.runs)


def test_hold_every_week_has_ten_runs_at_0():
    """No plan passes: the plan shown holds every week, a gain of 0 in every draw: 0 of 10, ten runs at 0."""
    p = plan_on(fake.squad_spec(2), extra={})
    assert p.followed.runs == (0.0,) * 10 and p.followed.better_in == 0


def test_fpls_numbers_have_no_runs():
    """The plan on one number per player (FPL's ep_next) has no draws, so no runs."""
    values = {p: float(fake.squad_spec(1)[p][0][0]) for p in fake.SQUAD} | {31: 9.0}
    inf = info({31: ("FWD", 6, 50)})
    p = PL.on_numbers(list(fake.SQUAD), {s: 50 for s in fake.SQUAD}, 5, 1, inf, set(inf), values,
                      set(values), 13, SETTINGS)
    assert p.chosen is not None and p.chosen.share is None and p.chosen.runs is None


def test_step_6as_single_moves_keep_their_runs():
    """moves.gains gives each move its runs; step 6b's plan keeps them for its single moves (the same numbers)."""
    pts = fake.hand_points(ride_world(), (13, 14))
    inf = info()
    pos = {p: x.position for p, x in inf.items()}
    found = M.gains(list(fake.SQUAD), pos, pts, M.candidates(list(fake.SQUAD), {p: 50 for p in fake.SQUAD}, 5, inf,
                                                              set(EXTRA)))
    assert found
    for m in found:
        assert len(m.runs) == 10 and R.above(m.runs) == m.better_in


def test_a_chip_option_has_its_runs():
    """Triple Captain on a captain who scores in 6 of 10 draws: better in 6 of 10, so 6 runs above 0."""
    spec = fake.squad_spec(1)
    spec[13] = [(7, [0, 0, 0, 0, 10, 10, 10, 10, 10, 10])]
    settings = replace(SETTINGS, horizon=1)
    board = PL.Board.of_points(fake.hand_points(spec, (13,)))
    inf = info({})
    pos = {p: x.position for p, x in inf.items()}
    sell = {p: 50 for p in fake.SQUAD}
    plan = PL.search(board, list(fake.SQUAD), pos, sell, 5, 1, inf, set(), settings, PL.margin(settings))
    left = C.Left((C.Chip(C.TRIPLE_CAPTAIN, 1, 19),))
    out = C.Chooser(board, plan, list(fake.SQUAD), pos, inf, set(), sell, 5, 1, left, settings, None, False, set(),
                    None).run()
    assert out.best.better_in == 6 and R.above(out.best.runs) == 6 and len(out.best.runs) == 10
    saved = T.chip_dict(out)["best"]
    assert saved["better_in"] == 6 and R.above(saved["runs"]) == 6 and len(saved["runs"]) == 10


# ---------- the model team's files ----------

def all_shares(node, path=""):
    """Every dict in a saved file that holds a share, with its path."""
    if isinstance(node, dict):
        if "share" in node:
            yield path, node
        for k, v in node.items():
            yield from all_shares(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from all_shares(v, f"{path}[{i}]")


def test_the_model_teams_file_saves_runs_next_to_each_share():
    """Each saved share has its runs: 10 numbers, 2 decimals, better_in of them above 0. FPL's numbers: none."""
    buy = {p: int(round(fake.WORLD[p][3] * 10)) - 4 for p in fake.WORLD_SQUAD}
    d = T.decide(T.MODEL, F.state(bank=5, buy=buy), F.world(settings=F.with_settings(max_moves=1)))
    found = list(all_shares(d))
    assert found and any(".plan.followed" == p for p, _ in found)
    for path, node in found:
        assert "runs" in node, path
        if node["share"] is None:
            assert node["runs"] is None, path
            continue
        runs = node["runs"]
        assert len(runs) == 10 and runs == sorted(runs), path
        assert all(round(r, 2) == r for r in runs), path
        assert R.above(runs) == node["better_in"], path
    fpl = T.decide(T.FPL, F.state(bank=5, buy=buy), F.world())
    assert all(node["runs"] is None for _, node in all_shares(fpl))
