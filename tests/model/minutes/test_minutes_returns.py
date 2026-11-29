"""Step 3b.1 in the minutes model: absences, returns, FPL's news return dates and new players' price bands."""
import numpy as np
import pandas as pd
import pytest

from fake_minutes import BACK_DAY, LIST_SAVED, ROLES, build, deadline, install, player_list
from src.fpl.model import minutes
from src.fpl.model.minutes import backtest, check, model

AT_GW12 = deadline(12)


def pid(club, role):
    return club * 10 + {v: k for k, v in ROLES.items()}[role]


def obs_of(seqs: dict, flagged: dict | None = None, season: str = "2026-27") -> pd.DataFrame:
    """Observations from key -> list of minutes (one match per gameweek). flagged: key -> set of gameweeks."""
    rows = []
    for key, mins in seqs.items():
        for gw, m in enumerate(mins, start=1):
            rows.append({"key": key, "season": season, "gameweek": gw, "bucket": int(model.bucket_of([m])[0]),
                         "minutes": float(m), "flagged": gw in (flagged or {}).get(key, set())})
    return pd.DataFrame(rows)


SEQS = {
    1: [90] * 5 + [0, 90],  # a regular starter misses one match: an absence, still his role
    2: [90] * 5 + [0, 0, 0, 90],  # misses three: an absence, not his role
    3: [90, 0, 90, 0, 90, 0, 0],  # rotation (3 of 5 starts): his zeros are his role
    4: [20] * 5 + [0, 0],  # a substitute with an FPL flag in his second zero: an absence
    5: [90] * 5 + [0],  # a regular starter, flagged in the newest list: an absence now
    6: [90, 90, 0],  # too few matches to be a regular starter
}


def marks(seqs=SEQS, flagged=None, now=frozenset()):
    obs = obs_of(seqs, flagged).sort_values(["key", "season", "gameweek"], kind="stable").reset_index(drop=True)
    absent, skip = model.mark_absences(obs, now)
    return obs.assign(absent=absent, skip=skip)


def test_absences_follow_the_rules():
    m = marks(flagged={4: {7}}, now=frozenset({5}))
    by = {k: (list(g["absent"]), list(g["skip"])) for k, g in m.groupby("key")}
    assert by[1] == ([False] * 5 + [True, False], [False] * 7)  # one match: an absence, but still his role
    assert by[2][0] == [False] * 5 + [True] * 3 + [False] and by[2][1] == by[2][0]
    assert not any(by[3][0]) and not any(by[6][0])
    assert by[4][0] == [False] * 5 + [True, True] and by[4][1] == by[4][0]  # the run before the flag belongs to it
    assert by[5] == ([False] * 5 + [True], [False] * 5 + [True])  # flagged now: not his role, even for one match
    assert not marks(now=frozenset())[lambda d: d.key == 5]["skip"].any()


def test_marks_use_only_earlier_matches():
    rng = np.random.default_rng(5)
    seqs = {k: list(rng.choice([0, 0, 30, 70, 90, 90, 90], size=30)) for k in range(1, 40)}
    full = marks(seqs)
    for cut in (8, 15, 22):
        part = marks({k: v[:cut] for k, v in seqs.items()})
        same = full[full["gameweek"] <= cut].reset_index(drop=True)
        # A run cut at the end can only be longer later: an absence stays an absence, and 1-match runs may grow.
        assert (part["absent"] == same["absent"]).all()


def test_absence_state_and_missed_matches():
    h = model.summarise(obs_of(SEQS), "2026-27", frozenset({5}))
    t = h.table
    assert (t.at[2, "ret_len"], t.at[2, "since"], t.at[2, "out_len"]) == (3, 1, 0)
    assert (t.at[1, "ret_len"], t.at[1, "since"]) == (1, 1) and t.at[1, "missed_w"] == 0  # 1 match: still his role
    assert t.at[5, "out_len"] == 1 and t.at[5, "missed_w"] > 0
    assert t.at[3, "out_len"] == 0 and t.at[3, "ret_len"] == 0
    old = model.summarise(obs_of({2: [90] * 5 + [0, 0, 0] + [90] * 12}), "2026-27").table
    assert old.at[2, "ret_len"] == 0 and old.at[2, "since"] == 0  # 12 matches ago: no longer a return
    assert old.at[2, "missed_w"] > 0  # but the missed matches still say he was out


def test_return_features():
    c = pd.DataFrame({"out_len": [5, 0, 0, 0], "ret_len": [0, 2, 9, 0], "since": [0, 1, 3, 0]})
    x = model.return_features(c, 0)
    k = len(model.GAP_CLASSES)
    assert list(x[0]) == [0, 0, 1, 0] + [0] * k  # out 5 matches: class 4-7
    assert x[1, k + 1] == pytest.approx(1.0)  # back after 2: the next match is his 2nd match back
    assert x[2, k + 3] == pytest.approx(model.BACK_FADE ** 2)  # 4th match back: faded twice
    assert not x[3].any()
    far = model.return_features(c, 3)
    assert far[1, k + 1] == pytest.approx(model.BACK_FADE ** 3)
    news = pd.DataFrame({"ret_len": [7, np.nan, np.nan, 1], "t": [1, np.nan, np.nan, 3]})
    x = model.return_features(c, 0, news)
    assert not x[0, :k].any() and x[0, k + 2] == pytest.approx(1.0)  # back after 7 (class 4-7), first match: as the 2nd
    assert x[3, k] == pytest.approx(model.BACK_FADE)


def test_missed_features():
    c = pd.DataFrame({"missed_w": [0.0, 2.0], "all_long_w": [0.0, 8.0]})
    assert np.allclose(model.missed_features(c), [[0, 0], [0.25, np.log(3)]])


def test_price_bands():
    pos = ["MID", "MID", "MID", "MID", "DEF", "GK", "FWD", None, "MID"]
    price = [4.5, 5.0, 5.5, 7.0, 4.4, 6.5, 6.9, 5.0, np.nan]
    assert list(model.price_band(pos, price)) == [0, 1, 2, 3, 0, 3, 2, -1, -1]


def test_new_player_table_and_priors():
    pos = ["MID"] * 30 + ["GK"] * 10
    band = [3] * 30 + [0] * 10
    bucket = [3] * 30 + [0] * 10  # expensive midfielders play 90, cheap keepers 0
    t = model.new_player_table(pos, band, bucket)
    assert t["MID"]["high"][3] > 0.6 and t["GK"]["cheapest"][0] > 0.8
    assert t["MID"]["cheapest"] == pytest.approx(t["MID"]["any"])  # no new player in the band: the position's shares
    assert t["GK"]["high"] == pytest.approx(t["GK"]["middle"])  # the top band starts from the band below it
    assert t["MID"]["middle"][0] > t["MID"]["high"][0]  # 30 expensive midfielders who all played
    assert np.allclose([sum(t[p][b]) for p in model.POSITIONS for b in model.PRICE_BAND_NAMES], 1)
    p = model.prior_shares(t, ["MID", "MID", "FWD", None], [3, -1, 2, 1])
    assert np.allclose(p[0], t["MID"]["high"]) and np.allclose(p[1], t["MID"]["any"])
    assert np.allclose(p[2], t["FWD"]["middle"]) and np.allclose(p[3], t["all"])
    assert np.allclose(model.prior_shares(None, ["MID"], [3]), [model.NEW_PLAYER])


def test_weights_hold_the_new_player_table():
    f = model.load_formula()
    assert set(f.new_player) == {"all", *model.POSITIONS}
    assert f.new_player["GK"]["cheapest"][0] > 0.9  # a cheap new goalkeeper rarely plays
    assert f.new_player["MID"]["high"][0] < f.new_player["MID"]["cheapest"][0]


# ---------- this season: flags and news ----------

@pytest.fixture
def season(monkeypatch):
    return install(monkeypatch, build())


def test_a_flag_before_a_match_marks_it(season):
    tables = build()
    gws = tables["gameweeks"]
    flagged_list = player_list(deadline(9) - pd.Timedelta(days=1), flags={"sub": ("d", 50, "Knock")})
    pg = tables["player_gameweeks"]
    f = model.flag_matches(pg, flagged_list, gws)
    sub = pg["player_id"] % 10 == 2  # every club's sub
    assert f[sub & (pg["gameweek"] >= 9)].all() and not f[sub & (pg["gameweek"] < 9)].any()
    assert not f[~sub].any()


def test_news_return_date_makes_him_back(season):
    mp = minutes.minute_probs(as_of=AT_GW12).set_index(["player_id", "gameweek"])
    injured = pid(3, "injured")  # 90 minutes to GW6, 0 since; injured, 0%, expected back on the GW14 deadline day
    assert mp.loc[(injured, 13), "p_0"] == pytest.approx(1)
    with_news = 1 - mp.loc[(injured, 14), "p_0"]
    season.tables["players"] = player_list(LIST_SAVED, flags={"injured": ("i", 0, "Knee injury - Unknown return date")})
    no_date = minutes.minute_probs(as_of=AT_GW12).set_index(["player_id", "gameweek"])
    assert no_date.loc[(injured, 14), "p_0"] == pytest.approx(1)  # no date: the cap stays
    season.tables["players"] = player_list(LIST_SAVED, flags={})
    fit = minutes.minute_probs(as_of=AT_GW12).set_index(["player_id", "gameweek"])
    assert with_news > 1 - fit.loc[(injured, 14), "p_0"]  # back by the news: more likely to play than "out, no flag"
    assert with_news > 0.5


def test_news_counts_the_matches_he_will_miss(season):
    tables = model.load_tables(AT_GW12)
    rows = model.target_rows(tables, AT_GW12)
    plist = model.newest_list(tables["players"])
    history = model.this_season_history(tables, {}, model.earlier_seasons("2026-27"))
    news = model.news_returns(rows, plist, history, model.player_keys(rows["player_id"], {}), tables, AT_GW12)
    injured = rows["player_id"] == pid(3, "injured")
    got = news[injured].assign(gw=rows.loc[injured, "gameweek"]).set_index("gw")
    flagged = rows["player_id"] % 10 == 5  # every club's injured player
    assert got.loc[[12, 13], "ret_len"].isna().all()  # before the return day: the cap applies
    assert list(got.loc[[14, 15, 16], "ret_len"]) == [7, 7, 7]  # 5 missed (GW7 to GW11) + GW12 and GW13
    assert list(got.loc[[14, 15, 16], "t"]) == [2, 2, 3]  # the first match after the date counts as the 2nd back
    assert news[~flagged]["ret_len"].isna().all()
    assert BACK_DAY == deadline(14)


# ---------- back-test labels and tables ----------

def test_after_absence_labels():
    truth = pd.DataFrame({"key": 7, "team_id": 1, "n_fixtures": 1, "gameweek": range(1, 16),
                          "minutes": [90] * 5 + [0, 0] + [30, 0, 90, 90, 90, 90, 90, 90]})
    lab = backtest.after_absences(truth).set_index("gameweek")
    assert list(lab.loc[8:13, "after_t"]) == [1, 2, 3, 4, 5, 0] and (lab.loc[8:12, "after_gap"] == 2).all()
    assert (lab.loc[1:7, "after_t"] == 0).all()


def test_returns_table_and_given_play():
    bt = pd.DataFrame({"after_gap": [5, 5, 5, 0], "after_t": [1, 2, 3, 0], "bucket": [1, 3, 0, 3],
                       "p_0": [0.5, 0.2, 0.2, 0.1], "p_1_59": [0.25, 0.1, 0.1, 0.1], "p_60_89": [0.25, 0.3, 0.3, 0.4],
                       "p_90": [0.0, 0.4, 0.4, 0.4]})
    g = backtest.given_play(bt.iloc[:1])
    assert g.iloc[0][model.PROB_COLUMNS].tolist() == pytest.approx([0, 0.5, 0.5, 0])
    t = backtest.returns_table(bt).set_index("group")
    assert t.at["4–7", "cases"] == 1 and t.at["4–7", "real_1"] == 0 and t.at["4–7", "model_1"] == pytest.approx(0.5)
    assert t.at["4–7", "real_sub"] == 1 and t.at["4–7", "real_2"] == 1 and t.at["4–7", "model_3"] == pytest.approx(0.7)
    assert t.at["1", "cases"] == 0
    assert len(backtest.return_rows(bt)) == 3


def test_new_player_rows():
    bt = pd.DataFrame({"earlier": [0, 0, 0, 1], "matches": [0, 2, 3, 0]})
    assert list(backtest.new_player_rows(bt).index) == [0, 1]


# ---------- check ----------

def perfect_rows(n=6000, seed=2):
    rng = np.random.default_rng(seed)
    p = rng.dirichlet([1, 1, 1, 1], size=n)
    bucket = (rng.random(n)[:, None] > np.cumsum(p, axis=1)).sum(axis=1)
    df = pd.DataFrame(p, columns=model.PROB_COLUMNS).assign(bucket=bucket, horizon=0,
                                                            after_gap=rng.choice([1, 3, 5, 9], size=n),
                                                            after_t=rng.choice([2, 3, 4, 5], size=n))
    return df


def test_check_returns():
    good = perfect_rows()
    assert check.check_returns(good, None)[0][0] == "OK"
    bad = good.copy()
    bad["bucket"] = 3
    out = check.check_returns(bad, None)
    assert any(s == "PROBLEM" and t.startswith("Returns (past seasons, back after") for s, t in out)
    this = check.check_returns(None, bad.iloc[:40])
    assert this[0][0] == "INFO"


def test_check_new_players():
    assert check.check_new_players({"n": 10, "model": 0.08, "average": 0.09})[0][0] == "OK"
    assert check.check_new_players({"n": 10, "model": 0.10, "average": 0.09})[0][0] == "PROBLEM"
    assert check.check_new_players({"n": 0, "model": np.nan, "average": np.nan})[0][0] == "INFO"
