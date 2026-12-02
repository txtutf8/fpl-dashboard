import numpy as np
import pandas as pd
import pytest

from fake_tables import START, TEAMS, TRUTH, build, expected_xg, install, schedule
from src.fpl.model import teams
from src.fpl.model.teams import model

AFTER_ALL = START + pd.Timedelta(days=7 * 12)  # the GW13 deadline: GW1 to GW12 are known
NO_SHRINK = {"prior_matches": 1e-6, "half_life_days": 1e9, "scale_prior_goals": 1e12}


def known(tables, as_of):
    """The tables as step 2 gives them at as_of."""
    from fake_tables import FakeLoad
    f = FakeLoad(tables)
    return {"teams": f.teams(as_of), "gameweeks": f.gameweeks(as_of), "fixtures": f.fixtures(as_of),
            "player_gameweeks": f.player_gameweeks(as_of)}


def test_fit_recovers_the_true_strengths():
    fitted = model.fit(known(build(), AFTER_ALL), AFTER_ALL, **NO_SHRINK)
    assert fitted.level == pytest.approx(TRUTH["level"], abs=1e-6)
    assert fitted.home == pytest.approx(TRUTH["home"], abs=1e-6)
    for i, t in enumerate(fitted.team_ids):
        assert fitted.attack[i] == pytest.approx(TRUTH["attack"][t], abs=1e-6)
        assert fitted.defence[i] == pytest.approx(TRUTH["defence"][t], abs=1e-6)
    assert fitted.n_matches == 24 and fitted.last_gameweek == 12


def test_double_gameweek_counts_both_matches():
    # GW13: club 1 plays club 2 at home and club 3 away. Club 4 has no match (a blank gameweek).
    matches = schedule(12) + [(13, 1, 2), (13, 3, 1)]
    tables = build(matches=matches)
    as_of = START + pd.Timedelta(days=7 * 13)
    pg = tables["player_gameweeks"]
    club_1 = pg[(pg.team_id == 1) & (pg.gameweek == 13) & (pg.minutes > 0)].iloc[0]
    assert club_1["n_fixtures"] == 2
    assert club_1["xg"] == pytest.approx(expected_xg(1, 2, True) + expected_xg(1, 3, False))
    fitted = model.fit(known(tables, as_of), as_of, **NO_SHRINK)
    assert fitted.n_dropped == 0 and fitted.n_matches == 26
    for i, t in enumerate(fitted.team_ids):  # the summed observation still fits the truth exactly
        assert fitted.attack[i] == pytest.approx(TRUTH["attack"][t], abs=1e-6)


def test_shrinkage_pulls_few_matches_toward_average():
    one_gw = START + pd.Timedelta(days=7)
    few = model.fit(known(build(), one_gw), one_gw, prior_matches=6)
    many = model.fit(known(build(), AFTER_ALL), AFTER_ALL, prior_matches=6)
    truth = np.array([TRUTH["attack"][t] for t in few.team_ids])
    assert np.abs(few.attack).sum() < np.abs(many.attack).sum() < np.abs(truth).sum()
    assert np.corrcoef(many.attack, truth)[0, 1] > 0.99  # the order of the clubs stays right
    assert few.attack.sum() == pytest.approx(0, abs=1e-9)  # 0 = an average club
    assert few.defence.sum() == pytest.approx(0, abs=1e-9)


def test_recent_matches_count_more():
    # Club 1 was weak in GW1-6 and is strong in GW7-12.
    def attack(gw):
        return {**TRUTH["attack"], 1: -0.3 if gw <= 6 else 0.5}
    tables = known(build(attack_by_gw=attack), AFTER_ALL)
    slow = model.fit(tables, AFTER_ALL, half_life_days=1e9, prior_matches=1e-6)
    fast = model.fit(tables, AFTER_ALL, half_life_days=14, prior_matches=1e-6)
    assert slow.attack[0] < fast.attack[0] < 0.5


def test_fit_uses_nothing_after_as_of():
    # Tables that hold later data by mistake: the fit still ignores it.
    as_of = START + pd.Timedelta(days=7 * 6)  # the GW7 deadline
    honest = known(build(), as_of)
    leaky = dict(honest, gameweeks=build()["gameweeks"], player_gameweeks=build()["player_gameweeks"].copy(),
                 fixtures=build()["fixtures"])
    leaky["gameweeks"]["finished"] = leaky["gameweeks"]["gameweek"] <= 6  # GW6 is not finished at the GW7 deadline
    leaky["player_gameweeks"].loc[leaky["player_gameweeks"].gameweek >= 7, "xg"] = 50.0
    a = model.fit(honest, as_of)
    b = model.fit(leaky, as_of)
    assert a.last_gameweek == b.last_gameweek == 6
    assert b.last_kickoff < as_of
    np.testing.assert_allclose(a.attack, b.attack)


def test_clean_sheet_is_poisson_chance_of_zero_goals():
    fitted = model.fit(known(build(), AFTER_ALL), AFTER_ALL)
    fx = pd.DataFrame({"fixture_id": [1], "gameweek": [13], "home_team_id": [1], "away_team_id": [4]})
    p = model.predictions_table(fitted, fx).iloc[0]
    assert p["home_goals_pred"] > p["away_goals_pred"]  # club 1 is the best, and at home
    assert p["home_cs_prob"] == pytest.approx(np.exp(-p["away_goals_pred"]))
    assert p["away_cs_prob"] == pytest.approx(np.exp(-p["home_goals_pred"]))


def test_goal_scale_turns_xg_into_goals():
    tables = known(build(), AFTER_ALL)
    xg_total = tables["player_gameweeks"]["xg"].sum()
    goals_total = tables["fixtures"][["home_goals", "away_goals"]].sum().sum()
    no_decay = model.fit(tables, AFTER_ALL, scale_prior_goals=0, half_life_days=1e9)
    assert no_decay.goal_scale == pytest.approx(goals_total / xg_total)
    assert model.fit(tables, AFTER_ALL, scale_prior_goals=1e12).goal_scale == pytest.approx(1)


def test_contract_columns_and_ranges(monkeypatch):
    install(monkeypatch, build())
    ratings = teams.team_ratings(as_of=AFTER_ALL)
    preds = teams.match_predictions(as_of=START + pd.Timedelta(days=7 * 9))  # GW10 deadline
    assert list(ratings.columns) == list(model.COLUMNS["team_ratings"])
    assert list(preds.columns) == list(model.COLUMNS["match_predictions"])
    assert sorted(ratings.team_id) == TEAMS and (ratings.as_of_gameweek == 13).all()
    assert ratings.home_advantage.nunique() == 1 and ratings.home_advantage.iloc[0] > 1
    best, worst = ratings.set_index("team_id").loc[1], ratings.set_index("team_id").loc[4]
    assert best.attack > worst.attack and best.defence < worst.defence  # defence: lower is better
    assert sorted(preds.gameweek.unique()) == [10, 11, 12]
    assert preds[["home_cs_prob", "away_cs_prob"]].gt(0).all().all()
    assert preds[["home_cs_prob", "away_cs_prob"]].lt(1).all().all()


def test_predictions_use_only_data_from_before_as_of(monkeypatch):
    as_of = START + pd.Timedelta(days=7 * 9)  # GW10 deadline
    fake = install(monkeypatch, build())
    before = teams.match_predictions(as_of=as_of)
    assert all(t == as_of for _, t in fake.calls)  # every table is loaded with the same as_of
    changed = build()
    changed["player_gameweeks"].loc[changed["player_gameweeks"].gameweek >= 10, "xg"] = 9.0  # the future
    changed["fixtures"].loc[changed["fixtures"].gameweek >= 10, ["home_goals", "away_goals"]] = 7
    install(monkeypatch, changed)
    pd.testing.assert_frame_equal(before, teams.match_predictions(as_of=as_of))


def test_future_matches_are_the_ones_not_kicked_off():
    fx = build()["fixtures"].copy()
    as_of = fx.loc[3, "kickoff_time"]
    fx.loc[5, "kickoff_time"] = pd.NaT  # a postponed match with no new date
    fx.loc[5, "finished"] = False
    future = model.future_matches(fx, as_of)
    assert (future["kickoff_time"].dropna() > as_of).all()
    assert 6 in set(future["fixture_id"])  # the postponed match counts as future
    assert 4 not in set(future["fixture_id"])  # kicked off exactly at as_of


def test_as_of_gameweek_is_the_first_open_gameweek():
    gws = pd.DataFrame({"gameweek": [1, 2, 3], "finished": pd.array([True, False, False], dtype="boolean")})
    assert model.as_of_gameweek(gws) == 2
    gws["finished"] = pd.array([True, True, True], dtype="boolean")
    assert model.as_of_gameweek(gws) is None


def test_club_gameweek_is_left_out_if_stats_and_fixtures_disagree():
    tables = known(build(), AFTER_ALL)
    pg = tables["player_gameweeks"]
    pg.loc[(pg.team_id == 1) & (pg.gameweek == 3), "n_fixtures"] = 2  # stats say 2 matches, the fixture list 1
    _, _, n_dropped, n_no_xg = model.team_gameweeks(tables, AFTER_ALL)
    assert n_dropped == 1 and n_no_xg == 0
    assert model.fit(tables, AFTER_ALL).n_dropped == 1


def test_no_finished_match_gives_a_clear_error():
    as_of = START - pd.Timedelta(days=1)
    with pytest.raises(ValueError, match="No finished matches"):
        model.fit(known(build(), as_of), as_of)


def test_a_fixed_model_clock_sets_the_time_decay(monkeypatch):
    """Step 3e.1: with as_of=None the model reads the model clock. A save fixes it for the whole run.
    The fixed clock gives the same ratings as that time given as as_of. A clock 120 days later makes every match
    older: each weighs less against the pull toward average, so the clubs move closer together (time decay).
    A clock in mid-season counts only the matches before it."""
    from src.fpl.model import clock

    install(monkeypatch, build())
    later = AFTER_ALL + pd.Timedelta(days=120)
    mid = START + pd.Timedelta(days=7 * 6)  # the GW7 deadline: GW1 to GW6 are known
    with clock.fixed(AFTER_ALL):
        at_save = teams.team_ratings()
    with clock.fixed(later):
        at_later = teams.team_ratings()
    with clock.fixed(mid):
        at_mid = model.fit(known(build(), None), None)
    pd.testing.assert_frame_equal(at_save, teams.team_ratings(AFTER_ALL))
    pd.testing.assert_frame_equal(at_later, teams.team_ratings(later))
    spread = {name: float(t["attack"].std() + t["defence"].std()) for name, t in (("save", at_save), ("later", at_later))}
    assert spread["later"] < spread["save"] - 1e-3, spread
    assert at_mid.last_gameweek == 6 and at_mid.n_matches == 12  # 2 matches per gameweek before the GW7 deadline
