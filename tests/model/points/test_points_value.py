"""Step 3d: the value table (points per extra £m)."""

import numpy as np
import pandas as pd
import pytest

import fake_points as fake
from src.fpl.model.points import engine


def proj(rows):
    """A projections table from (player_id, gameweek, xpts, chance of 60+)."""
    out = []
    for pid, gw, xpts, start in rows:
        out.append({"variant": "main", "player_id": pid, "made_for_gameweek": 10, "target_gameweek": gw,
                    "fixture_id": gw * 100 + pid, "opponent_team_id": 1, "home": 1, "p_0": 1 - start, "p_1_59": 0.0,
                    "p_60_89": start, "p_90": 0.0, **{c: 0.0 for c in engine.PART_COLUMNS},
                    **{c: 0.0 for c in engine.BUCKET_POINT_COLUMNS}, "xpts": xpts})
    return engine._frame("projections", out)


PLAYERS = pd.DataFrame({"player_id": [1, 2, 3, 4, 5], "position": ["MID"] * 5,
                        "price": [4.5, 4.6, 4.9, 8.0, 12.0]})


def test_replacement_is_the_best_cheap_regular_starter():
    p = proj([(1, 10, 3.0, 0.9), (1, 11, 3.0, 0.9),   # cheap starter: 6 points
              (2, 10, 5.0, 0.2), (2, 11, 5.0, 0.2),   # cheap, more points, but not a regular starter
              (3, 10, 2.0, 0.8), (3, 11, 2.0, 0.8),   # cheap starter, fewer points
              (4, 10, 4.0, 0.9), (4, 11, 4.0, 0.9),   # £8.0m: 8 points
              (5, 10, 7.0, 0.9), (5, 11, 2.0, 0.9)])  # £12.0m: 9 points, top in GW10
    v = engine.value_table(p, PLAYERS).set_index("player_id")
    assert v.loc[4, "replacement_xpts"] == 6.0 and v.loc[4, "replacement_price"] == 4.5
    assert v.loc[4, "pts_per_extra_m"] == pytest.approx((8 - 6) / (8.0 - 4.5))
    assert np.isnan(v.loc[1, "pts_per_extra_m"])  # the replacement itself costs no more than the replacement
    assert v.loc[5, "captain_share"] == pytest.approx(0.5)  # top projection in 1 of 2 gameweeks
    assert v.loc[5, "pts_per_extra_m_with_captain"] == pytest.approx((9 - 6 + 7) / (12.0 - 4.5))
    assert v.loc[4, "captain_share"] == 0 and v.loc[4, "pts_per_extra_m_with_captain"] == v.loc[4, "pts_per_extra_m"]


def test_below_floor_is_negative():
    p = proj([(1, 10, 3.0, 0.9), (4, 10, 1.0, 0.9)])
    v = engine.value_table(p, PLAYERS).set_index("player_id")
    assert v.loc[4, "pts_per_extra_m"] < 0


def test_with_no_cheap_starter_the_next_price_band_gives_the_replacement():
    players = pd.DataFrame({"player_id": [1, 2], "position": ["FWD", "FWD"], "price": [5.3, 9.0]})
    p = proj([(1, 10, 3.0, 0.9), (2, 10, 5.0, 0.9)])
    v = engine.value_table(p, players).set_index("player_id")
    assert v.loc[2, "replacement_price"] == 5.3  # £0.8m above the lowest forward price: the second band


def test_value_from_the_fake_world(monkeypatch, tmp_path):
    fake.install(monkeypatch)
    v = engine.value(as_of=fake.deadline(3) - pd.Timedelta(hours=2), variants_file=fake.variants_file(tmp_path))
    assert list(v.columns) == list(engine.COLUMNS["value"])
    assert len(v) == 20 and set(v["made_for_gameweek"]) == {3}
    assert v["captain_share"].sum() == pytest.approx(1.0)
