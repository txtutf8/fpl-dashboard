"""Step 3a.1: start ratings from last season, the goals curve, and club-gameweeks with no xG."""

import numpy as np
import pandas as pd
import pytest

from fake_tables import START, TEAMS, TRUTH, build, install, install_past, known, past_season
from src.fpl.model import teams
from src.fpl.model.teams import model, start

AFTER_ALL = START + pd.Timedelta(days=7 * 12)  # the GW13 deadline: GW1 to GW12 are known
NO_SHRINK = {"prior_matches": 1e-6, "half_life_days": 1e9, "scale_prior_goals": 1e12}


def past_seasons(**renamed):
    """Two fake past seasons, 2024-25 and 2025-26. renamed: season -> {team_id: name} for clubs that differ."""
    return {s: past_season(s, names=renamed.get(s), seed=seed) for s, seed in (("2024-25", 2), ("2025-26", 3))}


def a_model(attack, defence, level=0.3, home=0.2, team_ids=TEAMS):
    return model.TeamModel(
        as_of=START, as_of_gameweek=None, team_ids=list(team_ids), level=level, home=home,
        attack=np.array(attack, float), defence=np.array(defence, float), goal_scale=1.0, n_matches=0,
        last_gameweek=0, last_kickoff=pd.NaT, n_dropped=0)


def test_season_names():
    assert start.season_of(build()) == "2026-27"  # step 2: from the GW1 deadline (1 Aug 2026)
    january = build(start=pd.Timestamp("2027-01-05 10:00", tz="UTC"))
    assert start.season_of(january) == "2026-27"  # a deadline before July belongs to the season that began before
    assert start.season_of(past_season("2023-24")) == "2023-24"  # step 2b: the season column
    assert start.previous_season("2026-27") == "2025-26" and start.previous_season("2000-01") == "1999-00"
    assert start.clubs(past_season("2023-24", names={4: "Club 9"})["teams"])[4] == "Club 9"
    assert start.clubs(build()["teams"]) == {t: f"Club {t}" for t in TEAMS}  # step 2: the name column


def test_make_start_centres_and_moves_toward_average():
    last = a_model(attack=[0.5, 0.3, 0.1, -0.1], defence=[0.0, 0.2, 0.2, 0.4])  # means 0.2 and 0.2
    names = {1: "A", 2: "B", 3: "C", 4: "D"}
    st = start.make_start(last, names, names, to_average=0.5, from_season="2025-26")
    assert st.attack == pytest.approx({1: 0.15, 2: 0.05, 3: -0.05, 4: -0.15})  # centred, then halved
    assert st.defence == pytest.approx({1: -0.1, 2: 0.0, 3: 0.0, 4: 0.1})
    assert st.level == pytest.approx(0.3 + 0.2 + 0.2)  # the level takes the means: the predictions do not change
    assert st.home == 0.2 and st.promoted == [] and st.relegated == [] and st.from_season == "2025-26"
    kept = start.make_start(last, names, names, to_average=0.0, from_season="2025-26")
    assert kept.attack == pytest.approx({1: 0.3, 2: 0.1, 3: -0.1, 4: -0.3})


def test_promoted_clubs_start_at_the_relegated_average():
    last = a_model(attack=[0.4, 0.2, -0.2, -0.4], defence=[-0.3, -0.1, 0.1, 0.3])
    last_names = {1: "A", 2: "B", 3: "C", 4: "D"}
    new_names = {1: "A", 2: "B", 5: "E", 6: "F"}  # C and D went down, E and F came up
    st = start.make_start(last, last_names, new_names, to_average=0.0, from_season="2025-26")
    assert st.promoted == [5, 6] and st.relegated == ["C", "D"]
    assert st.attack[5] == st.attack[6] == pytest.approx(-0.3)  # the average of C and D
    assert st.defence[5] == st.defence[6] == pytest.approx(0.2)
    assert st.attack[1] == pytest.approx(0.4) and set(st.attack) == {1, 2, 5, 6}


def test_gw1_prediction_from_the_start_ratings_only():
    st = model.Start(from_season="2025-26", level=np.log(1.3), home=0.25,
                     attack={t: TRUTH["attack"][t] for t in TEAMS}, defence={t: TRUTH["defence"][t] for t in TEAMS},
                     promoted=[], relegated=[])
    tables = known(build(), START)  # the GW1 deadline: no match has been played
    fitted = model.fit(tables, START, start=st)
    assert fitted.n_matches == 0 and fitted.last_gameweek == 0 and pd.isna(fitted.last_kickoff)
    assert fitted.level == pytest.approx(st.level) and fitted.home == pytest.approx(st.home)
    for i, t in enumerate(fitted.team_ids):
        assert fitted.attack[i] == pytest.approx(TRUTH["attack"][t])
        assert fitted.defence[i] == pytest.approx(TRUTH["defence"][t])
    pred = model.predictions_table(fitted, model.future_matches(tables["fixtures"], START))
    assert len(pred) == 24 and pred[["home_goals_pred", "home_cs_prob"]].notna().all().all()
    first = pred.iloc[0]
    assert first["home_goals_pred"] == pytest.approx(  # club 1 at home to club 2, exactly the truth
        np.exp(TRUTH["level"] + TRUTH["attack"][1] + TRUTH["defence"][2] + TRUTH["home"] / 2))
    with pytest.raises(ValueError, match="no start ratings"):
        model.fit(tables, START)  # without a start, GW1 still gives a clear error


def test_start_ratings_pull_the_fit_toward_them():
    one_gw = START + pd.Timedelta(days=7)
    tables = known(build(), one_gw)
    truth = model.Start(from_season="2025-26", level=TRUTH["level"], home=TRUTH["home"],
                        attack=dict(TRUTH["attack"]), defence=dict(TRUTH["defence"]), promoted=[], relegated=[])
    with_start = model.fit(tables, one_gw, start=truth, start_matches=10)
    average = model.fit(tables, one_gw, prior_matches=10)
    true_attack = np.array([TRUTH["attack"][t] for t in with_start.team_ids])
    assert np.abs(with_start.attack - true_attack).sum() < np.abs(average.attack - true_attack).sum()
    assert with_start.start_from == "2025-26" and average.start_from is None
    fixed = model.fit(tables, one_gw, start=truth, start_matches=1e9, start_league_matches=1e9)
    np.testing.assert_allclose(fixed.attack, true_attack, atol=1e-6)  # a huge weight keeps the start
    assert fixed.home == pytest.approx(TRUTH["home"], abs=1e-6)


def test_last_season_chain(monkeypatch):
    fake = install_past(monkeypatch, past_seasons())
    final = start.final_model("2025-26")
    assert final.start_from == "2024-25" and final.last_gameweek == 12 and final.n_matches == 24
    assert start.final_model("2024-25").start_from is None  # 2023-24 is not saved: it starts from average
    assert start.final_model("2023-24") is None
    st = start.season_start(build())  # this season (2026-27)
    assert st.from_season == "2025-26" and st.promoted == [] and st.relegated == []
    # No look-ahead: the start reads only finished past seasons, never this season's data.
    assert {season for _, season, _ in fake.calls} == {"2024-25", "2025-26"}
    changed = build()
    changed["player_gameweeks"]["xg"] = 9.0
    assert start.season_start(changed) == st
    assert start.season_start(build(), to_average=1.0).attack == {t: 0.0 for t in TEAMS}


def test_start_matches_clubs_by_name(monkeypatch):
    install_past(monkeypatch, past_seasons(**{"2025-26": {4: "Club 9"}}))  # last season's club 4 was another club
    st = start.season_start(build(), to_average=0.0)
    assert st.promoted == [4] and st.relegated == ["Club 9"]
    final = start.final_model("2025-26", to_average=0.0)
    club_9 = final.attack[3] - final.attack.mean()
    assert st.attack[4] == pytest.approx(club_9)  # the only relegated club gives the promoted club's start


def test_public_tables_use_last_season(monkeypatch):
    install(monkeypatch, build())
    install_past(monkeypatch, past_seasons())
    preds = teams.match_predictions(as_of=START)  # the GW1 deadline: no match played yet
    ratings = teams.team_ratings(as_of=START)
    assert len(preds) == 24 and preds["home_cs_prob"].between(0, 1, inclusive="neither").all()
    assert (ratings.as_of_gameweek == 1).all() and list(ratings.columns) == list(model.COLUMNS["team_ratings"])
    later = teams.match_predictions(as_of=START + pd.Timedelta(days=7 * 6))  # works later in the season too
    assert sorted(later.gameweek.unique()) == list(range(7, 13))


def test_no_past_season_means_step_3a_start(monkeypatch):
    install(monkeypatch, build())  # conftest installs no past season
    with pytest.raises(ValueError, match="No finished matches"):
        teams.match_predictions(as_of=START)
    assert start.season_start(build()) is None


def test_club_gameweeks_with_no_xg_are_left_out():
    tables = known(build(), AFTER_ALL)
    pg = tables["player_gameweeks"]
    pg.loc[pg.gameweek <= 3, "xg"] = np.nan  # like 2022/23 before GW16: FPL had no xG yet
    obs, sides, n_dropped, n_no_xg = model.team_gameweeks(tables, AFTER_ALL)
    assert n_no_xg == 12 and n_dropped == 0  # 4 clubs x 3 gameweeks
    assert obs.gameweek.min() == 4 and sides.gameweek.min() == 4
    fitted = model.fit(tables, AFTER_ALL, **NO_SHRINK)
    assert fitted.n_no_xg == 12
    assert fitted.level == pytest.approx(TRUTH["level"], abs=1e-6)  # not pulled down by 0 xG


def test_zero_goals_chance():
    mu = np.array([0.5, 1.0, 2.0])
    np.testing.assert_allclose(model.zero_goals_chance(mu, np.inf), np.exp(-mu))
    np.testing.assert_allclose(model.zero_goals_chance(mu, 2.0), (1 + mu / 2) ** -2)
    assert (model.zero_goals_chance(mu, 2.0) > np.exp(-mu)).all()  # a wider curve: more 0-goal matches
    np.testing.assert_allclose(model.zero_goals_chance(mu, 1e9), np.exp(-mu), rtol=1e-6)


def test_predictions_use_the_model_goals_curve():
    fitted = model.fit(known(build(), AFTER_ALL), AFTER_ALL, goals_k=3.0)
    fx = pd.DataFrame({"fixture_id": [1], "gameweek": [13], "home_team_id": [1], "away_team_id": [4]})
    p = model.predictions_table(fitted, fx).iloc[0]
    assert p["home_cs_prob"] == pytest.approx((1 + p["away_goals_pred"] / 3) ** -3)
    assert model.GOALS_K == np.inf  # past seasons give no extra spread: the setting is plain Poisson
