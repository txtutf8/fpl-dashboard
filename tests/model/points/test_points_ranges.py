"""Step 3d.1: the range of each projection (ranges.py) and the confidence label (confidence.py)."""

import numpy as np
import pandas as pd
import pytest

import fake_points as fake
from src.fpl.model.points import confidence, engine, examples, ranges, save


def example_rows(name: str) -> pd.DataFrame:
    matches, mins, rates, clubs = examples.inputs(name)
    return engine.points(engine.combine(engine.match_sides(matches), mins, rates, clubs))


def one_row(position="MID", p=(0.1, 0.2, 0.3, 0.4), team_goals=1.6, opp_goals=1.2, fixture=1, team=1, player=1,
            **rates):
    base = dict(xg_share=0.2, xa_share=0.2, finishing_factor=1.0, dc_prob_90=0.1, dc_prob_60_89=0.06, bonus_90=0.4,
                saves_90=3.0 if position == "GK" else 0.0, cards_90=0.12)
    base.update(rates)
    return {"player_id": player, "gameweek": 5, "fixture_id": fixture, "team_id": team, "opponent_team_id": team + 50,
            "p_0": p[0], "p_1_59": p[1], "p_60_89": p[2], "p_90": p[3], "minutes_1_59": 30.0, "minutes_60_89": 75.0,
            "position": position, "goals_pred": team_goals, "conceded_pred": opp_goals, **base}


@pytest.mark.parametrize("name", [n for n in examples.EXAMPLES if "Double" not in n])
def test_the_mean_of_many_draws_is_xpts(name):
    rows = example_rows(name)
    sim = ranges.simulate(rows, engine.SETTINGS, draws=200_000, extra=True)
    assert sim["sim_mean"].iloc[0] == pytest.approx(rows["xpts"].iloc[0], abs=0.02)


def test_each_part_of_the_draws_has_the_engines_mean():
    rows = engine.points(pd.DataFrame([one_row("DEF", p=(0.1, 0.1, 0.2, 0.6), bonus_90=0.9)]))
    rng = np.random.default_rng(3)
    sides, own, opp = ranges.team_goals(rows, 200_000, rng)
    pts = ranges.draw_points(rows, sides[own], sides[opp], engine.SETTINGS, rng)
    assert pts.mean() == pytest.approx(rows["xpts"].iloc[0], abs=0.02)
    goals, other = rng.poisson(0.2, size=pts.shape), rng.poisson(0.3, size=pts.shape)
    bonus = ranges.draw_bonus(rows, goals, other, np.ones(pts.shape, dtype=bool), engine.SETTINGS, rng)
    assert bonus.mean() == pytest.approx(ranges.expected_bonus(rows, engine.SETTINGS)[0], abs=0.01)
    assert ranges.expected_bonus(rows, engine.SETTINGS)[0] == pytest.approx(rows["pts_bonus"].iloc[0], abs=1e-12)


def test_bonus_follows_returns_and_goals_count_most():
    rows = engine.points(pd.DataFrame([one_row("FWD", p=(0, 0, 0, 1), xg_share=0.4, bonus_90=0.5)]))
    rng = np.random.default_rng(4)
    shape = (1, 200_000)
    goals, other = rng.poisson(0.6, size=shape), rng.poisson(0.4, size=shape)  # more bonus than the engine: scaled down
    bonus = ranges.draw_bonus(rows, goals, other, np.ones(shape, dtype=bool), engine.SETTINGS, rng)
    none, goal, assist = (goals == 0) & (other == 0), (goals == 1) & (other == 0), (goals == 0) & (other == 1)
    assert bonus[goals >= 2].mean() > bonus[goal].mean() > 3 * bonus[assist].mean() > bonus[none].mean()
    assert set(np.unique(bonus)) <= {0, 1, 2, 3}
    table = ranges.load_bonus()
    fwd = list(ranges.scoring.POSITIONS).index("FWD")
    assert table["chance"][fwd, 3] > 0.5 > table["chance"][fwd, 1]  # a forward's goal, against his assist


def test_bonus_above_what_returns_give_comes_without_a_return():
    rows = engine.points(pd.DataFrame([one_row("GK", p=(0, 0, 0, 1), xg_share=0.0, xa_share=0.0, bonus_90=0.6)]))
    rng = np.random.default_rng(5)
    none = np.zeros((1, 50_000), dtype=int)
    bonus = ranges.draw_bonus(rows, none, none, np.ones(none.shape, dtype=bool), engine.SETTINGS, rng)
    assert bonus.mean() == pytest.approx(rows["pts_bonus"].iloc[0], abs=0.015)  # 0.6 x 1.05 (90-minute factor)


def test_the_bonus_table_is_fitted_per_cell(tmp_path):
    stats = pd.DataFrame({"position": ["FWD"] * 400 + ["DEF"] * 400, "goals": [1] * 200 + [0] * 600,
                          "assists": 0, "clean_sheets": [0] * 400 + [1] * 200 + [0] * 200, "minutes": 90,
                          "bonus": ([3] * 150 + [0] * 50) + [0] * 200 + ([1] * 50 + [0] * 150) + [0] * 200})
    payload = ranges.fit_bonus(stats, ["2025-26"])
    fwd_goal = payload["table"]["FWD"]["chance"][1][0]
    assert fwd_goal == pytest.approx((150 + 50 * 150 / 200) / 250)  # pulled toward all positions' cell (the same here)
    assert payload["table"]["DEF"]["chance"][0][1] == pytest.approx(0.25)  # a defender's clean sheet
    assert payload["table"]["FWD"]["value"][1][0][2] > 0.9  # bonus with a goal: 3 points
    path = tmp_path / "bonus.json"
    ranges.save_bonus(payload, path)
    assert ranges.load_bonus(path)["chance"].shape == (4, 9)


def test_teammates_share_the_team_draws():
    """Team first: two defenders of one club in one match who both play 90 minutes keep the same clean sheets."""
    rows = engine.points(pd.DataFrame([one_row("DEF", p=(0, 0, 0, 1), player=1, xg_share=0, xa_share=0,
                                               bonus_90=0, cards_90=0, dc_prob_90=0),
                                       one_row("DEF", p=(0, 0, 0, 1), player=2, xg_share=0, xa_share=0,
                                               bonus_90=0, cards_90=0, dc_prob_90=0)]))
    rng = np.random.default_rng(6)
    sides, own, opp = ranges.team_goals(rows, 5000, rng)
    assert own[0] == own[1] and opp[0] == opp[1] and own[0] != opp[0]
    pts = ranges.draw_points(rows, sides[own], sides[opp], engine.SETTINGS, rng)
    assert (pts[0] == pts[1]).all()  # 2 + clean sheet 4 or minus conceded: the same in every draw
    assert set(np.unique(pts[0])) >= {6, 2}
    other = rows.assign(goals_pred=[1.5, 2.5])  # another mean for the same club and match: its own draws
    assert len(set(ranges.team_goals(other, 10, rng)[1])) == 2


def test_a_player_scores_and_assists_only_his_teams_goals():
    rows = engine.points(pd.DataFrame([one_row("FWD", p=(0, 0, 0, 1), xg_share=0.9, xa_share=0.9)]))
    tables = ranges.bucket_tables(rows, engine.SETTINGS)
    assert (tables["q"] <= 1).all() and (tables["assist_left"] <= 1).all()
    rng = np.random.default_rng(7)
    goals = rng.poisson(1.6, size=(1, 20_000))
    pts = ranges.draw_points(rows, goals, np.zeros_like(goals), engine.SETTINGS, rng)
    # goals and assists together are at most the team's goals: at most 2 + 4 x goals + 3 bonus + 2 defensive
    assert (pts <= 2 + 4 * goals + 3 + 2).all()
    assert (pts > 2 + 3 + 2).any()  # he does score


def test_a_player_who_does_not_play_has_a_range_of_zero():
    rows = engine.points(pd.DataFrame([one_row(p=(1, 0, 0, 0))]))
    sim = ranges.simulate(rows, engine.SETTINGS, extra=True)
    assert sim[ranges.RANGE_COLUMNS].iloc[0].tolist() == [0, 0, 0, 0, 0]
    assert sim["inside_share"].iloc[0] == 1


def test_ranges_are_whole_points_in_order_and_repeatable():
    rows = engine.points(pd.DataFrame([one_row(fixture=f, team=f, player=f, team_goals=0.8 + 0.2 * f) for f in range(1, 9)]))
    a = ranges.simulate(rows, engine.SETTINGS)
    b = ranges.simulate(rows, engine.SETTINGS)
    pd.testing.assert_frame_equal(a, b)
    for c in ("xpts_p10", "xpts_p50", "xpts_p90"):
        assert (a[c] == a[c].round()).all()
    assert ((a["xpts_p10"] <= a["xpts_p50"]) & (a["xpts_p50"] <= a["xpts_p90"])).all()
    assert a["p_6plus"].between(0, 1).all() and (a["xpts_sd"] > 0).all()
    assert ranges.simulate(rows.iloc[0:0], engine.SETTINGS).empty


def test_more_chances_give_a_wider_range():
    rows = engine.points(pd.DataFrame([one_row("FWD", p=(0, 0, 0, 1), xg_share=0.1, player=1),
                                       one_row("FWD", p=(0, 0, 0, 1), xg_share=0.45, player=2)]))
    sim = ranges.simulate(rows, engine.SETTINGS)
    assert sim["p_6plus"].iloc[1] > sim["p_6plus"].iloc[0]
    assert sim["xpts_p90"].iloc[1] >= sim["xpts_p90"].iloc[0]


# ---------- the confidence label ----------

def label_rows(**over):
    row = {"history_matches": 40, "absence_len": 0, "match_back": 0, "minutes_sample": 3000.0, "p_0": 0.05,
           "p_60_89": 0.2, "p_90": 0.7}
    row.update(over)
    return pd.DataFrame([row])


@pytest.mark.parametrize("over, want", [
    ({}, ("high", "")),
    ({"p_60_89": 0.2, "p_90": 0.3}, ("medium", "rotation")),
    ({"minutes_sample": 300.0}, ("low", "few minutes")),
    ({"minutes_sample": 300.0, "p_0": 0.9, "p_60_89": 0.05, "p_90": 0.02}, ("high", "")),  # will hardly play
    ({"absence_len": 4, "match_back": 0, "p_0": 1.0, "p_60_89": 0.0, "p_90": 0.0}, ("low", "absence")),  # still out
    ({"absence_len": 4, "match_back": 3}, ("low", "absence")),
    ({"absence_len": 4, "match_back": 4}, ("high", "")),
    ({"history_matches": 0, "minutes_sample": 0.0, "p_0": 0.7, "p_60_89": 0.1, "p_90": 0.1}, ("low", "new player")),
    ({"history_matches": 0, "absence_len": 0, "minutes_sample": 0.0, "p_60_89": 0.2, "p_90": 0.3}, ("low", "new player")),
])
def test_confidence_rules(over, want):
    conf, reason = confidence.label(label_rows(**over))
    assert (conf[0], reason[0]) == want


def test_projections_have_ranges_and_labels_and_xpts_is_unchanged(monkeypatch, tmp_path):
    fake.install(monkeypatch)
    inputs = engine.live_inputs(fake.deadline(3) - pd.Timedelta(hours=2))
    table = engine.project(inputs)
    plain = engine.points(inputs.rows)
    assert np.allclose(table["xpts"].to_numpy(), plain["xpts"].to_numpy(), atol=0, rtol=0)
    assert save.table_problems(table) == []
    assert table[engine.RANGE_COLUMNS].notna().all().all()
    by_player = table[table["target_gameweek"] == 3].set_index("player_id")
    assert by_player.loc[14, "confidence_reason"] == "new player"
    assert by_player.loc[22, "confidence_reason"] == "absence"
    assert by_player.loc[25, "confidence"] == "medium"  # the cheap midfielder: 35% chance of 60+ minutes
    assert by_player.loc[13, "confidence"] == "high"
    later = table[(table["player_id"] == 22) & (table["target_gameweek"] == 6)]
    assert later["confidence_reason"].iloc[0] == "absence"  # club 2 has a blank in GW5: GW6 is his 3rd match back
    fast = engine.project(inputs, ranges=False)
    assert fast["xpts"].equals(table["xpts"]) and fast["xpts_sd"].isna().all()


def test_table_problems_check_ranges_and_labels(monkeypatch):
    fake.install(monkeypatch)
    table = engine.project(engine.live_inputs(fake.deadline(3) - pd.Timedelta(hours=2)))
    bad = table.copy()
    bad.loc[0, "xpts_p10"] = bad.loc[0, "xpts_p90"] + 1
    assert any("not in order" in p for p in save.table_problems(bad))
    bad = table.copy()
    bad.loc[bad["confidence"] == "high", "confidence_reason"] = "rotation"
    assert any("reason" in p for p in save.table_problems(bad))
    bad = table.copy()
    bad.loc[0, "confidence"] = "maybe"
    assert any("not high, medium or low" in p for p in save.table_problems(bad))
    old = table[save.OLD_COLUMNS]
    assert save.table_problems(old) == ["the columns differ from the contract"]
    assert save.table_problems(old, old_ok=True) == []
    assert not save.has_ranges(old) and save.has_ranges(table)
