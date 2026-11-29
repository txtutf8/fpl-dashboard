import math
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from fake_rates import LIST_SAVED, build, deadline, install, install_past, past_season, player_list
from src.fpl.model.rates import model


@pytest.fixture
def season(monkeypatch):
    return install(monkeypatch, build())


def obs_rows(rows, season="2026-27"):
    """Observations from a few hand-made player_gameweeks rows (missing stats are 0)."""
    base = {"n_fixtures": 1, "team_id": 1, "position": "MID", "xg": 0.0, "xa": 0.0, "goals": 0, "bonus": 0, "saves": 0,
            "yellow_cards": 0, "red_cards": 0, "cbit": 0, "tackles": 0, "recoveries": 0}
    pg = pd.DataFrame([{**base, **r} for r in rows])
    pg["key"] = pg["player_id"]
    return model.observations(pg, season)


# ---------- observations ----------

def test_observations_use_team_xg_while_on_the_pitch():
    obs = obs_rows([{"player_id": 1, "gameweek": 1, "minutes": 90, "xg": 0.3, "xa": 0.1},
                    {"player_id": 2, "gameweek": 1, "minutes": 45, "xg": 0.2, "xa": 0.4},
                    {"player_id": 3, "gameweek": 1, "minutes": 0, "xg": 0.0},
                    {"player_id": 4, "gameweek": 1, "minutes": 90, "xg": 1.0, "team_id": 2}])
    assert list(obs["key"]) == [1, 2, 4]  # the 0-minute row is not an observation
    one, two = obs.set_index("key").loc[1], obs.set_index("key").loc[2]
    assert one["on_pitch_xg"] == pytest.approx(0.5) and two["on_pitch_xg"] == pytest.approx(0.25)
    assert one["on_pitch_xa"] == pytest.approx(0.5) and two["matches"] == pytest.approx(0.5)
    assert obs.set_index("key").loc[4, "on_pitch_xg"] == pytest.approx(1.0)


def test_observations_count_cards_and_defensive_actions():
    obs = obs_rows([{"player_id": 1, "gameweek": 1, "minutes": 90, "yellow_cards": 1, "red_cards": 1, "cbit": 6,
                     "tackles": 3, "recoveries": 4}]).iloc[0]
    assert obs["cards"] == 4  # a yellow is 1 point, a red 3
    assert obs["dc_def"] == 9 and obs["dc_att"] == 13  # CBIT for defenders, CBIRT for midfielders and forwards


def test_observations_split_a_double_gameweek():
    obs = obs_rows([{"player_id": 1, "gameweek": 1, "minutes": 90, "n_fixtures": 2, "xg": 0.4},
                    {"player_id": 2, "gameweek": 1, "minutes": 180, "n_fixtures": 2, "xg": 1.6}]).set_index("key")
    assert obs.loc[1, "on_pitch_xg"] == pytest.approx(2.0 * 90 / 180)  # half of the two matches
    assert obs.loc[2, "on_pitch_xg"] == pytest.approx(2.0)


def test_observations_without_xg_stay_empty():
    obs = obs_rows([{"player_id": 1, "gameweek": 1, "minutes": 90, "xg": None, "xa": None}])
    assert obs["xg"].isna().all() and obs["on_pitch_xg"].isna().all()


# ---------- weights and rates ----------

def test_a_match_counts_half_after_the_half_life():
    obs = obs_rows([{"player_id": 1, "gameweek": gw, "minutes": 90, "bonus": b} for gw, b in ((1, 3), (2, 0), (3, 0))])
    h = model.summarise(obs, "2026-27", replace(model.SETTINGS, half_life=2))
    assert h.table.loc[1, "bonus_num"] == pytest.approx(3 * 0.5)  # 2 newer matches: half
    assert h.table.loc[1, "bonus_den"] == pytest.approx(0.5 + 0.5 ** 0.5 + 1)
    assert h.table.loc[1, "bonus_now_num"] == 3 and h.table.loc[1, "bonus_now_den"] == 3  # the plain season sums


def test_earlier_seasons_get_their_weight():
    obs = pd.concat([obs_rows([{"player_id": 1, "gameweek": 1, "minutes": 90, "bonus": 2}], "2025-26"),
                     obs_rows([{"player_id": 1, "gameweek": 1, "minutes": 90, "bonus": 0}], "2026-27")])
    s = replace(model.SETTINGS, half_life=np.inf, earlier_season_weight=0.5)
    h = model.summarise(obs, "2026-27", s)
    assert h.table.loc[1, "bonus_num"] == pytest.approx(1.0) and h.table.loc[1, "bonus_den"] == pytest.approx(1.5)
    assert h.table.loc[1, "bonus_now_num"] == 0  # the season average uses this season only


def test_position_averages_and_a_player_with_no_history():
    obs = obs_rows([{"player_id": 1, "gameweek": 1, "minutes": 90, "xg": 0.3, "position": "FWD", "bonus": 3},
                    {"player_id": 2, "gameweek": 1, "minutes": 90, "xg": 0.1, "position": "MID"}])
    h = model.summarise(obs, "2026-27")
    assert h.averages["xg"]["FWD"] == pytest.approx(0.75) and h.averages["xg"]["MID"] == pytest.approx(0.25)
    r = model.rates(h, [99], ["FWD"]).iloc[0]
    assert r["xg_share"] == pytest.approx(0.75) and r["bonus_90"] == pytest.approx(3.0)
    assert r["finishing_factor"] == 1.0 and r["minutes_sample"] == 0


def test_shrinkage_90_minutes_stay_close_to_the_position_average():
    """The step's rule: a player with 90 minutes in total gets a rate close to his position's average."""
    rows = [{"player_id": p, "gameweek": gw, "minutes": 90, "xg": 0.1, "position": "MID"}
            for p in range(1, 10) for gw in range(1, 11)]
    rows += [{"player_id": 50, "gameweek": 10, "minutes": 90, "xg": 0.9, "position": "MID", "team_id": 2},
             {"player_id": 51, "gameweek": 10, "minutes": 90, "xg": 0.1, "position": "MID", "team_id": 2}]
    h = model.summarise(obs_rows(rows), "2026-27")
    avg, own = h.averages["xg"]["MID"], 0.9  # his share in his one match: 0.9 of the team's 1.0 xG
    moved = (model.rates(h, [50], ["MID"]).iloc[0]["xg_share"] - avg) / (own - avg)
    assert moved <= 1 / 3
    prior = model.SETTINGS.prior_matches["xg"] * h.on_pitch_per_match["xg"]  # in team xG on the pitch
    assert moved == pytest.approx(1.0 / (1.0 + prior))


def test_a_player_with_a_long_history_keeps_his_own_rate():
    rows = [{"player_id": p, "gameweek": gw, "minutes": 90, "xg": 0.1, "position": "MID"}
            for p in range(1, 10) for gw in range(1, 39)]
    rows += [{"player_id": 50, "gameweek": gw, "minutes": 90, "xg": 0.5, "position": "MID"} for gw in range(1, 39)]
    h = model.summarise(obs_rows(rows), "2026-27")
    own = 0.5 / 1.4  # all players are in club 1: the team's xG is 9 x 0.1 + 0.5 = 1.4
    share = model.rates(h, [50], ["MID"]).iloc[0]["xg_share"]
    assert h.averages["xg"]["MID"] < share < own and share == pytest.approx(own, rel=0.15)


def test_finishing_factor_when_switched_on():
    rows = [{"player_id": 1, "gameweek": gw, "minutes": 90, "xg": 0.5, "goals": 1} for gw in range(1, 11)]
    h = model.summarise(obs_rows(rows), "2026-27", replace(model.SETTINGS, finishing_prior_xg=40.0))
    assert model.rates(h, [1], ["FWD"]).iloc[0]["finishing_factor"] == pytest.approx((10 + 40) / (5 + 40))
    h_off = model.summarise(obs_rows(rows), "2026-27")
    assert model.rates(h_off, [1], ["FWD"]).iloc[0]["finishing_factor"] == 1.0


def test_goalkeepers_have_saves_and_no_defensive_contributions():
    rows = [{"player_id": 1, "gameweek": gw, "minutes": 90, "saves": 4, "position": "GK", "cbit": 12}
            for gw in range(1, 6)]
    rows += [{"player_id": 2, "gameweek": gw, "minutes": 90, "saves": 1, "position": "DEF", "cbit": 12}
             for gw in range(1, 6)]
    h = model.summarise(obs_rows(rows), "2026-27")
    r = model.rates(h, [1, 2], ["GK", "DEF"])
    assert r.loc[0, "saves_90"] > 3 and r.loc[0, "dc_prob_90"] == 0 and r.loc[0, "dc_prob_60_89"] == 0
    assert r.loc[1, "saves_90"] == 0 and r.loc[1, "dc_prob_90"] > 0.5


# ---------- defensive-contribution chance ----------

def nb_tail(mean, size, threshold):
    q = size / (size + mean)
    pmf = [math.exp(math.lgamma(k + size) - math.lgamma(size) - math.lgamma(k + 1) + size * math.log(q)
                    + k * math.log(1 - q)) for k in range(threshold)]
    return 1 - sum(pmf)


def test_dc_chance_matches_the_negative_binomial():
    p = model.dc_chance([8.0, 12.0], 90.0, ["DEF", "MID"])
    assert p[0] == pytest.approx(nb_tail(8.0, model.SETTINGS.dc_spread, 10), abs=1e-9)
    assert p[1] == pytest.approx(nb_tail(12.0, model.SETTINGS.dc_spread, 12), abs=1e-9)


def test_dc_chance_by_minutes_and_position():
    full, part = model.dc_chance([10.0] * 4, 90.0, ["DEF", "MID", "FWD", "GK"]), model.dc_chance([10.0], 65.0, ["DEF"])
    assert full[0] > full[1] == pytest.approx(full[2])  # 10 for defenders, 12 for midfielders and forwards
    assert full[3] == 0 and part[0] < full[0]
    poisson = model.dc_chance([10.0], 90.0, ["DEF"], replace(model.SETTINGS, dc_spread=np.inf))[0]
    assert poisson == pytest.approx(1 - sum(math.exp(-10) * 10 ** k / math.factorial(k) for k in range(10)))


# ---------- the public table ----------

def test_player_rates_follow_the_contract(season):
    t = model.player_rates(as_of=deadline(12))
    assert list(t.columns) == list(model.COLUMNS["player_rates"])
    assert len(t) == 20 and t["player_id"].is_unique and (t["as_of_gameweek"] == 12).all()
    assert not t[model.RATE_COLUMNS].isna().any().any()
    by = t.set_index("player_id")
    assert by.loc[14, "xg_share"] > by.loc[13, "xg_share"] > by.loc[12, "xg_share"]  # forward > midfielder > defender
    assert by.loc[11, "saves_90"] > 0 and by.loc[11, "dc_prob_90"] == 0
    assert by.loc[12, "dc_prob_90"] > by.loc[12, "dc_prob_60_89"] > 0
    assert by.loc[14, "minutes_sample"] == 80 * 11  # 11 finished gameweeks


def test_player_rates_use_no_future_data(season):
    before = model.player_rates(as_of=deadline(12))
    season.tables["player_gameweeks"].loc[season.tables["player_gameweeks"]["gameweek"] >= 12, "xg"] = 5.0
    assert before.equals(model.player_rates(as_of=deadline(12)))


def test_no_player_list_gives_an_empty_table(season):
    t = model.player_rates(as_of=deadline(5))  # the player list is saved after GW11
    assert t.empty and list(t.columns) == list(model.COLUMNS["player_rates"])


def test_past_seasons_join_by_player_code(monkeypatch, season):
    install_past(monkeypatch, {"2025-26": past_season("2025-26")})
    t = model.player_rates(as_of=deadline(12)).set_index("player_id")
    assert t.loc[14, "minutes_sample"] == 80 * (11 + 16)  # this season and the past season


def test_without_codes_only_this_season_counts(monkeypatch):
    tables = build()
    tables["players"] = player_list(LIST_SAVED, codes=False)
    install(monkeypatch, tables)
    install_past(monkeypatch, {"2025-26": past_season("2025-26")})
    t = model.player_rates(as_of=deadline(12)).set_index("player_id")
    assert t.loc[14, "minutes_sample"] == 80 * 11


def test_player_keys():
    keys = model.player_keys(pd.Series([1, 2]), {1: 501})
    assert list(keys) == [501, -2]
