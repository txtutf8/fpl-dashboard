"""Step 3d: the engine (engine.py) and the hand examples (examples.py)."""

import numpy as np
import pandas as pd
import pytest

import fake_points as fake
from src.fpl.model.points import engine, examples, save


@pytest.mark.parametrize("name", list(examples.EXAMPLES))
def test_hand_examples_match_to_one_hundredth(name):
    got, want = examples.engine_result(name), examples.HAND[name]
    for col, value in want.items():
        assert got[col] == pytest.approx(value, abs=examples.TOLERANCE), col
    assert got["rows"] == len(examples.EXAMPLES[name]["matches"])


def test_double_gameweek_example_is_two_rows_with_the_same_chances():
    matches, mins, rates, clubs = examples.inputs("Double gameweek (MID)")
    rows = engine.combine(engine.match_sides(matches), mins, rates, clubs)
    assert len(rows) == 2 and rows["fixture_id"].nunique() == 2
    assert (rows[engine.PROB_COLUMNS].nunique() == 1).all()
    assert sorted(rows["home"]) == [0, 1]


def one_row(position="DEF", p=(0.0, 0.0, 0.0, 1.0), team_goals=1.5, opp_goals=1.0, **rates):
    base = dict(xg_share=0.1, xa_share=0.1, finishing_factor=1.0, dc_prob_90=0.3, dc_prob_60_89=0.2, bonus_90=0.3,
                saves_90=2.0, cards_90=0.1)
    base.update(rates)
    return pd.DataFrame([{"player_id": 1, "gameweek": 5, "p_0": p[0], "p_1_59": p[1], "p_60_89": p[2], "p_90": p[3],
                          "minutes_1_59": 30.0, "minutes_60_89": 75.0, "position": position, "goals_pred": team_goals,
                          "conceded_pred": opp_goals, **base}])


def test_a_player_who_does_not_play_scores_nothing():
    out = engine.points(one_row(p=(1.0, 0.0, 0.0, 0.0)))
    assert out["xpts"].iloc[0] == 0.0
    assert (out[engine.PART_COLUMNS].iloc[0] == 0).all()


def test_clean_sheet_and_second_appearance_point_need_60_minutes():
    sub = engine.points(one_row(p=(0.0, 1.0, 0.0, 0.0)))
    assert sub["pts_clean_sheet"].iloc[0] == 0.0 and sub["pts_appearance"].iloc[0] == 1.0
    assert sub["pts_defensive"].iloc[0] == 0.0
    full = engine.points(one_row(p=(0.0, 0.0, 0.0, 1.0), opp_goals=1.0))
    assert full["pts_clean_sheet"].iloc[0] == pytest.approx(4 * np.exp(-1.0))
    assert full["pts_appearance"].iloc[0] == 2.0


def test_goals_conceded_deduction_in_every_playing_bucket():
    sub = engine.points(one_row(p=(0.0, 1.0, 0.0, 0.0), cards_90=0.0, opp_goals=3.0))
    lam = 3.0 * 30 / 90
    assert sub["pts_deductions"].iloc[0] == pytest.approx(-(lam - (1 - np.exp(-2 * lam)) / 2) / 2)
    mid = engine.points(one_row("MID", p=(0.0, 1.0, 0.0, 0.0), cards_90=0.0, opp_goals=3.0))
    assert mid["pts_deductions"].iloc[0] == 0.0


def test_only_goalkeepers_get_saves_and_no_defensive_points():
    gk = engine.points(one_row("GK"))
    assert gk["pts_saves"].iloc[0] > 0 and gk["pts_defensive"].iloc[0] == 0
    assert engine.points(one_row("DEF"))["pts_saves"].iloc[0] == 0


def test_parts_and_buckets_add_up_to_xpts():
    out = engine.points(one_row("MID", p=(0.1, 0.2, 0.3, 0.4)))
    assert out[engine.PART_COLUMNS].sum(axis=1).iloc[0] == pytest.approx(out["xpts"].iloc[0], abs=1e-12)
    by_bucket = (out[["p_1_59", "p_60_89", "p_90"]].to_numpy() * out[engine.BUCKET_POINT_COLUMNS].to_numpy()).sum()
    assert by_bucket == pytest.approx(out["xpts"].iloc[0], abs=1e-12)


def test_settings_change_the_points():
    row = one_row("FWD", p=(0.0, 0.0, 0.0, 1.0))
    a = engine.points(row)["pts_assists"].iloc[0]
    b = engine.points(row, engine.Settings(assists_per_goal=0.45))["pts_assists"].iloc[0]
    assert b == pytest.approx(a / 2)


def test_settings_from_a_variant_must_be_complete():
    full = engine.Settings().to_dict()
    assert engine.Settings.from_dict(full) == engine.Settings()
    with pytest.raises(ValueError, match="missing"):
        engine.Settings.from_dict({k: v for k, v in full.items() if k != "assists_per_goal"})
    with pytest.raises(ValueError, match="unknown"):
        engine.Settings.from_dict({**full, "extra": 1})
    with pytest.raises(ValueError, match="3 numbers"):
        engine.Settings.from_dict({**full, "bucket_factors": {**full["bucket_factors"], "xg": [1.0, 1.0]}})


def test_match_sides_leave_out_postponed_matches():
    sides = engine.match_sides(fake.match_predictions())
    assert 299 not in set(sides["fixture_id"])
    assert len(sides) == 2 * (len(fake.match_predictions()) - 1)
    home = sides[(sides["fixture_id"] == 200) & (sides["home"] == 1)].iloc[0]
    assert home["team_id"] == 1 and home["opponent_team_id"] == 2


def test_made_for_gameweek_is_the_next_deadline():
    gws = fake.gameweeks()
    assert engine.made_for_gameweek(gws, fake.deadline(3)) == 3  # at the deadline (a back-test)
    assert engine.made_for_gameweek(gws, fake.deadline(3) - pd.Timedelta(hours=1)) == 3
    assert engine.made_for_gameweek(gws, fake.deadline(3) + pd.Timedelta(hours=1)) == 4
    assert engine.made_for_gameweek(gws, fake.deadline(6) + pd.Timedelta(days=1)) is None


def test_projections_from_the_outputs_of_earlier_steps(monkeypatch, tmp_path):
    fake.install(monkeypatch)
    table = engine.projections(as_of=fake.deadline(3) - pd.Timedelta(hours=2),
                               variants_file=fake.variants_file(tmp_path))
    assert list(table.columns) == list(engine.COLUMNS["projections"])
    assert save.table_problems(table) == []
    assert set(table["made_for_gameweek"]) == {3} and set(table["variant"]) == {"main"}
    assert set(table["target_gameweek"]) == {3, 4, 5, 6}
    gw5 = table[table["target_gameweek"] == 5]
    assert (gw5[gw5["player_id"] == 13]["fixture_id"].nunique()) == 2  # club 1: double gameweek
    assert gw5[gw5["player_id"] // 10 == 2].empty  # club 2: blank gameweek
    assert 299 not in set(table["fixture_id"])  # postponed: no gameweek


def test_rows_before_the_deadlines_gameweek_are_left_out(monkeypatch, tmp_path):
    # After the GW3 deadline, step 3b may still give GW3 rows (matches that have not kicked off).
    fake.install(monkeypatch)
    table = engine.projections(as_of=fake.deadline(3) + pd.Timedelta(hours=2),
                               variants_file=fake.variants_file(tmp_path))
    assert set(table["made_for_gameweek"]) == {4}
    assert table["target_gameweek"].min() == 4


def test_no_rows_after_the_last_deadline(monkeypatch, tmp_path):
    fake.install(monkeypatch)
    table = engine.projections(as_of=fake.deadline(6) + pd.Timedelta(days=2), variants_file=fake.variants_file(tmp_path))
    assert table.empty and list(table.columns) == list(engine.COLUMNS["projections"])


def test_future_data_does_not_change_a_projection(monkeypatch, tmp_path):
    # The engine passes as_of to every earlier step: what they return at as_of is all it uses.
    seen = []
    fake.install(monkeypatch)
    from src.fpl.model import minutes
    monkeypatch.setattr(minutes, "minute_probs", lambda as_of=None, data_dir=None: seen.append(as_of) or fake.minute_probs())
    when = fake.deadline(3) - pd.Timedelta(hours=2)
    engine.projections(as_of=when, variants_file=fake.variants_file(tmp_path))
    assert seen == [when]
