"""Step 3b.1 in the rates model: new signings start from their price band and position."""
import numpy as np
import pandas as pd
import pytest

from fake_rates import build, deadline, install, install_past, past_season
from src.fpl.model import rates
from src.fpl.model.rates import backtest, check, model


def test_price_bands_are_the_same_as_in_the_minutes_model():
    from src.fpl.model.minutes import model as minutes_model
    assert model.PRICE_BANDS == minutes_model.PRICE_BANDS and model.BASE_PRICE == minutes_model.BASE_PRICE
    assert list(model.price_band(["FWD", "FWD", "DEF", "GK", None], [4.5, 7.0, 4.9, np.nan, 5.0])) == [0, 3, 1, -1, -1]


def obs(rows):
    """Minimal observations: position, price, xg, on_pitch_xg (one row per match), the rest 1."""
    df = pd.DataFrame(rows, columns=["key", "position", "price", "xg", "on_pitch_xg"])
    for col in model.OBS_COLUMNS:
        if col not in df:
            df[col] = 1.0
    df["season"], df["gameweek"] = "2026-27", range(1, len(df) + 1)
    return df.astype({"key": "int64", "gameweek": "int64"})


def test_band_factors_compare_a_band_with_its_position():
    o = obs([(1, "FWD", 4.5, 0.1, 1.0)] * 10 + [(2, "FWD", 8.0, 0.3, 1.0)] * 10 + [(3, "FWD", np.nan, 5.0, 1.0)] * 10)
    f = model.band_factors(o)["xg"]
    assert f[("FWD", 0)] == pytest.approx(0.5) and f[("FWD", 3)] == pytest.approx(1.5)  # average 0.2: unknown price left out
    assert "saves" not in model.band_factors(o)  # only the rates in Settings.price_prior


def test_a_new_signing_starts_from_his_price_band():
    o = obs([(1, "FWD", 4.5, 0.1, 1.0)] * 10 + [(2, "FWD", 8.0, 0.3, 1.0)] * 10)
    h = model.summarise(o, "2026-27")
    avg = h.averages["xg"]["FWD"]
    cheap, star, unknown = model.rates(h, [99, 98, 97], ["FWD"] * 3, prices=[4.5, 9.0, np.nan])["xg_share"]
    assert cheap == pytest.approx(avg * h.band_factors["xg"][("FWD", 0)])
    assert star == pytest.approx(avg * h.band_factors["xg"][("FWD", 3)]) and star > cheap
    assert unknown == pytest.approx(avg)
    assert model.rates(h, [99], ["FWD"])["xg_share"].iloc[0] == pytest.approx(avg)  # no prices: the position's average


def test_this_season_takes_the_price_from_the_lists(monkeypatch):
    tables = build()
    install(monkeypatch, tables)
    pg = tables["player_gameweeks"]
    price = model.list_prices(pg, tables["players"], tables["gameweeks"])
    assert price[pg["gameweek"] <= 11].isna().all()  # the list is saved one day after the GW11 deadline
    fwd = (pg["player_id"] == 14) & (pg["gameweek"] >= 12)
    assert (price[fwd] == 8.0).all()


def test_player_rates_use_the_price_in_the_newest_list(monkeypatch):
    install_past(monkeypatch, {"2025-26": past_season("2025-26")})
    tables = build()
    install(monkeypatch, tables)
    mid = tables["players"].iloc[[2]]  # club 1's midfielder: the £6.0m midfielders have most of the midfield xG
    newcomers = pd.concat([mid.assign(player_id=98, player_code=9998, price=6.0),
                           mid.assign(player_id=99, player_code=9999, price=4.5)], ignore_index=True)
    tables["players"] = pd.concat([tables["players"], newcomers], ignore_index=True)
    r = rates.player_rates(as_of=deadline(12)).set_index("player_id")
    h = model.summarise(model.earlier_seasons("2026-27"), "2026-27")
    f = h.band_factors["xg"]
    assert f[("MID", 2)] > 1 > f[("MID", 0)]
    assert r.at[98, "minutes_sample"] == 0 and r.at[98, "xg_share"] > r.at[99, "xg_share"]


def test_new_signings_table_and_check():
    bt = pd.DataFrame({"season": "s", "made_for": 5, "key": [1, 1, 2], "position": "FWD", "minutes_sample": [0, 0, 90],
                       "xg": [0.5, 0.3, 0.2], "on_pitch_xg": 1.0, "xg_share": 0.4, "pos_xg_share": 0.2,
                       "xa": 0.1, "on_pitch_xa": 1.0, "xa_share": 0.1, "pos_xa_share": 0.1,
                       "bonus": 0, "matches": 1.0, "bonus_90": 0.1, "pos_bonus_90": 0.1,
                       "dc": 5, "dc_90": 5.0, "pos_dc_90": 5.0})
    t = backtest.new_signings(bt).set_index("stat")
    assert t.at["xg", "windows"] == 1  # only the deadline with no history; two matches in one window
    assert t.at["xg", "model"] == pytest.approx(0.0) and t.at["xg", "position_average"] == pytest.approx(0.4)
    out = check.check_new_signings(bt, None)
    assert out[0][0] == "PROBLEM"  # xA is not lower: the same start
    better = bt.assign(xa_share=0.2, xa=0.4)
    assert check.check_new_signings(better, None)[0][0] == "OK"
    assert check.check_new_signings(better, better)[1][0] == "INFO"


def test_past_back_test_has_new_signings(monkeypatch):
    install_past(monkeypatch, {s: past_season(s, seed=i) for i, s in enumerate(("2024-25", "2025-26"), start=3)})
    install(monkeypatch, build())
    pb, _ = backtest.backtest_past()
    assert {"price_now", "pos_xg_share", "pos_dc_90"} <= set(pb.columns)
    assert pb.loc[pb["player_id"] % 10 == 4 + 500 % 10, "price_now"].dropna().eq(8.0).all()
    t = backtest.new_signings(pb)
    assert list(t["stat"]) == ["xg", "xa", "bonus", "dc"]
