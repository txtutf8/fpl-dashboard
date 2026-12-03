"""Step 6a, chunk 1: the draws are step 3d.1's team-first simulation (src/fpl/optimizer/draws.py).
Hand-made engine rows only (fake_optimizer.py)."""

import numpy as np
import pandas as pd
import pytest

import fake_optimizer as fake
from src.fpl.model.points import engine, ranges
from src.fpl.optimizer import draws as D


def scored(rows: pd.DataFrame) -> pd.DataFrame:
    return engine.points(rows.reset_index(drop=True), engine.SETTINGS)


def test_the_draws_give_exactly_step_3d1s_ranges():
    """The same rows and seed: ranges.summarise of the optimizer's draws equals ranges.simulate, column by column.
    1,200 rows: two blocks of ranges.CHUNK, so the block order is tested too. ranges.py itself does not change."""
    base = fake.engine_rows()
    rows = pd.concat([base.assign(player_id=base["player_id"] + 1000 * k) for k in range(8)], ignore_index=True)
    rows = scored(rows.sort_values(D.ROW_ORDER).reset_index(drop=True).head(1200))
    assert len(rows) == 1200 > ranges.CHUNK
    mine = ranges.summarise(D.simulate(rows, engine.SETTINGS, 300, 77))
    theirs = ranges.simulate(rows, engine.SETTINGS, draws=300, seed=77)
    pd.testing.assert_frame_equal(mine, theirs)


def test_teammates_move_together_and_other_clubs_do_not():
    """Team first: two defenders of club 1 share their club's goals conceded, so their clean sheets come together."""
    rows = scored(pd.DataFrame([
        fake.engine_row(1, 13, 1301, 1, 2, "DEF", p=(0, 0, 0, 1), xg=0.0, xa=0.0, dc=0.0),
        fake.engine_row(2, 13, 1301, 1, 2, "DEF", p=(0, 0, 0, 1), xg=0.0, xa=0.0, dc=0.0),
        fake.engine_row(3, 13, 1302, 3, 4, "DEF", p=(0, 0, 0, 1), xg=0.0, xa=0.0, dc=0.0),
    ]))
    sims = D.simulate(rows, engine.SETTINGS, 4000, 5)
    same = np.corrcoef(sims[0], sims[1])[0, 1]
    other = np.corrcoef(sims[0], sims[2])[0, 1]
    assert same > 0.5 and abs(other) < 0.1


def test_points_add_a_double_and_give_a_blank_zero():
    rows = scored(fake.engine_rows())
    pts = D.points(rows, [103, 114], [13, 14, 15], engine.SETTINGS, 3000, 9)
    a, s = pts.row(103), pts.row(114)  # club 1 (double in GW14), club 8 (one match in GW14, none in GW15)
    gw14 = rows[(rows["player_id"] == 103) & (rows["gameweek"] == 14)]
    assert len(gw14) == 2 and pts.xpts[a, 1] == pytest.approx(gw14["xpts"].sum())
    assert pts.draws[a, 1].mean() == pytest.approx(gw14["xpts"].sum(), abs=0.15)  # both matches in the draws
    assert pts.playing[s, 1] and not pts.playing[s, 2]
    assert pts.xpts[s, 2] == 0 and not pts.draws[s, 2].any()


def test_a_player_with_no_rows_has_zero_points():
    pts = D.points(scored(fake.engine_rows()), [103, 999], [13], engine.SETTINGS, 50, 1)
    assert pts.xpts[pts.row(999), 0] == 0 and not pts.playing[pts.row(999), 0] and not pts.draws[pts.row(999)].any()


def test_the_same_seed_gives_the_same_draws():
    rows = scored(fake.engine_rows())
    one = D.points(rows, fake.WORLD_SQUAD, [13, 14], engine.SETTINGS, 200, 20261130)
    two = D.points(rows.sample(frac=1, random_state=1), fake.WORLD_SQUAD, [13, 14], engine.SETTINGS, 200, 20261130)
    assert np.array_equal(one.draws, two.draws)  # the rows are put in the engine's order first
    other = D.points(rows, fake.WORLD_SQUAD, [13, 14], engine.SETTINGS, 200, 1)
    assert not np.array_equal(one.draws, other.draws)


def test_the_draws_are_whole_points_and_no_row_changes():
    rows = scored(fake.engine_rows())
    before = rows.copy()
    sims = D.simulate(rows, engine.SETTINGS, 100, 3)
    assert sims.dtype == np.int32 and sims.shape == (len(rows), 100)
    pd.testing.assert_frame_equal(rows, before)
    assert D.simulate(rows.iloc[0:0], engine.SETTINGS, 100, 3).shape == (0, 100)
