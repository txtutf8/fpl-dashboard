import numpy as np
import pandas as pd
import pytest

from fake_rates import build, install, install_past, past_season
from src.fpl.model.rates import backtest, model


@pytest.fixture
def season(monkeypatch):
    return install(monkeypatch, build())


@pytest.fixture
def bt(season):
    return backtest.backtest()


def test_rows_are_the_matches_played_in_the_next_4_gameweeks(bt):
    assert set(bt["made_for"]) == set(range(5, 17))
    assert ((bt["gameweek"] >= bt["made_for"]) & (bt["gameweek"] < bt["made_for"] + 4)).all()
    assert (bt["minutes"] > 0).all()
    assert (bt["newest"] < bt["made_for"]).all()  # no look-ahead
    gw5 = bt[bt["made_for"] == 5]
    # 4 clubs x 4 starters x 4 gameweeks, the sub in 3 of them, less the club 4 defender in GW8 (absent)
    assert len(gw5) == 4 * 4 * 4 + 4 * 3 - 1


def test_the_baseline_is_the_plain_season_average(season, bt):
    pg = season.tables["player_gameweeks"]
    fwd = pg[(pg["player_id"] == 14) & (pg["gameweek"] < 7)]
    expected = fwd["bonus"].sum() / (fwd["minutes"].sum() / 90)
    row = bt[(bt["made_for"] == 7) & (bt["player_id"] == 14)].iloc[0]
    assert row["base_bonus_90"] == pytest.approx(expected)
    mid = bt[(bt["made_for"] == 7) & (bt["player_id"] == 13)]
    raw = pg[(pg["player_id"] == 13) & pg["gameweek"].isin(mid["gameweek"])].set_index("gameweek")
    assert list(mid["dc"]) == list(raw.loc[mid["gameweek"], ["cbit", "tackles", "recoveries"]].sum(axis=1))


def test_the_rates_equal_the_public_table(season, bt):
    table = model.player_rates(as_of=season.deadline(12)).set_index("player_id")
    rows = bt[(bt["made_for"] == 12) & (bt["gameweek"] == 12)].set_index("player_id")
    for col in ("xg_share", "xa_share", "bonus_90", "cards_90", "dc_prob_90", "saves_90"):
        assert rows[col].to_numpy() == pytest.approx(table.loc[rows.index, col].to_numpy())


def test_compare_on_hand_made_rows():
    bt = pd.DataFrame({"season": "s", "made_for": [5, 5, 5], "key": [1, 1, 2], "position": "MID",
                       "xg": [0.5, 0.3, 0.2], "on_pitch_xg": [1.0, 1.0, 1.0], "xg_share": [0.4, 0.4, 0.1],
                       "base_xg_share": [0.8, 0.8, np.nan], "goals": [1, 0, 0], "goals_hist": 0.0, "xg_hist": 0.0})
    e = backtest.compare(bt, "xg")
    assert e["n"] == 2 and e["n_base"] == 1  # player 2 has no baseline
    assert e["model_base"] == pytest.approx(0.0) and e["base"] == pytest.approx(0.8)
    assert e["model"] == pytest.approx(np.sqrt(0.1 ** 2 / 2))


def test_finishing_test_on_hand_made_rows():
    rows = []
    for key in range(1, 31):  # good finishers keep scoring above their xG
        good = key <= 15
        rows.append({"season": "s", "made_for": 5, "key": key, "position": "FWD", "xg": 0.5, "on_pitch_xg": 1.0,
                     "xg_share": 0.5, "base_xg_share": 0.5, "goals": 1 if good else 0,
                     "goals_hist": 40.0 if good else 0.0, "xg_hist": 20.0})
    f = backtest.finishing(pd.DataFrame(rows), 40.0)
    assert f["n"] == 30 and f["with"] < f["without"] and f["z"] > 2


def test_repeat_test_finds_skill_and_luck():
    def truth(second_half_goals):
        rows = []
        for key in range(1, 11):
            ratio = 2.0 if key <= 5 else 0.5  # first half: half the players double their xG
            for gw in (1, 25):
                goals = 4 * ratio if gw == 1 else second_half_goals(ratio)
                rows.append({"key": key, "gameweek": gw, "xg": 4.0, "goals": goals})
        return pd.DataFrame(rows)

    skill = backtest.repeat_test(truth(lambda r: 4 * r))
    luck = backtest.repeat_test(truth(lambda r: 4.0))
    assert skill["players"] == 10 and skill["share"] == pytest.approx(1.0)
    assert luck["share"] == pytest.approx(0.0)
    assert backtest.pooled_share([skill, luck]) == pytest.approx(0.5)


def test_absences_find_returns_and_controls():
    minutes = [90, 90, 90, 90, 90, 0, 0, 70, 90, 90, 90, 90]
    cm = pd.DataFrame({"key": 1, "team_id": 1, "gameweek": range(1, 13), "minutes": minutes})
    a = backtest.absences(cm).set_index("gameweek")
    assert list(a.loc[[8, 9, 10], "back"]) == [1, 2, 3] and (a.loc[[8, 9, 10], "gap"] == 2).all()
    assert a.loc[11, "back"] == 0 and not a.loc[11, "control"]  # GW6 to GW10: only 3 matches with 60+ minutes
    assert a.loc[12, "control"] and not a.loc[8, "control"]
    assert not a.loc[3, "control"]  # fewer than 5 earlier matches
    sub = pd.DataFrame({"key": 2, "team_id": 1, "gameweek": range(1, 9), "minutes": [20, 0, 20, 0, 0, 20, 0, 20]})
    assert (backtest.absences(sub)["back"] == 0).all()  # not a regular starter: no return


def test_the_return_test_on_hand_made_rows():
    rows = []
    for season in ("a", "b", "c"):
        for i in range(20):
            rows.append({"season": season, "back": 1, "gap_class": "4–7", "control": False, "real": 0.3,
                         "model": 0.5})
        rows.append({"season": season, "back": 0, "gap_class": None, "control": True, "real": 0.5, "model": 0.5})
    rr = pd.DataFrame(rows)
    t = backtest.return_table(rr).set_index("group")
    assert t.loc["4–7 missed", "ratio"] == pytest.approx(0.6) and t.loc["No absence (regular starters)", "ratio"] == 1
    test = backtest.return_effect_test(rr)
    assert test["with"] < test["without"] and test["seasons_better"] == 3


def test_dc_calibration_groups():
    bt = pd.DataFrame({"made_for": 5, "gameweek": 5, "n_fixtures": 1, "position": "DEF", "minutes": 90,
                       "dc": [12] * 30 + [5] * 70, "dc_prob_90": 0.35, "dc_prob_60_89": 0.1})
    cal = backtest.dc_calibration(bt, "90").set_index("group")
    assert cal.loc["30–40%", "matches"] == 100 and cal.loc["30–40%", "real"] == pytest.approx(0.3)
    assert backtest.dc_calibration(bt, "60-89")["matches"].sum() == 0


def test_past_seasons_are_back_tested(monkeypatch, season):
    install_past(monkeypatch, {"2024-25": past_season("2024-25", 3), "2025-26": past_season("2025-26")})
    pb, seasons = backtest.backtest_past()
    assert list(seasons) == ["2025-26"]  # the oldest saved season gives history only
    assert set(pb["season"]) == {"2025-26"} and pb["made_for"].min() == 1
    rr = backtest.return_rows(pb, seasons)
    assert (rr.loc[(rr["player_id"] == 542) & (rr["gameweek"] == 10), "back"] == 1).all()
