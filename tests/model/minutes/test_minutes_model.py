import json

import numpy as np
import pandas as pd
import pytest

from fake_minutes import CLUBS, LIST_SAVED, ROLES, START, build, deadline, install, install_past, past_season
from src.fpl.model import minutes
from src.fpl.model.minutes import model

AT_GW12 = deadline(12)  # the GW12 deadline: GW1 to GW11 are known


def pid(club, role):
    return club * 10 + {v: k for k, v in ROLES.items()}[role]


def history_at(tables, as_of, codes=None, earlier=None):
    from fake_minutes import FakeLoad
    f = FakeLoad(tables)
    t = {"gameweeks": f.gameweeks(as_of), "player_gameweeks": f.player_gameweeks(as_of)}
    earlier = model.earlier_seasons("2026-27") if earlier is None else earlier
    return model.this_season_history(t, codes or {}, earlier)


def shares(h, key, role="skip"):
    """A key's recent and long-run shares (2 x 4) with the new-player prior, from the history's counts.
    role "skip": without absences; "all": every match (as in step 3b)."""
    t = h.table.loc[key]
    prefix = "" if role == "skip" else "all_"
    out = []
    for name, m in (("recent", model.SHORT_PRIOR_MATCHES), ("long", model.LONG_PRIOR_MATCHES)):
        c = np.array([t[f"{prefix}{name}_c{i}"] for i in range(4)])
        out.append((c + m * np.asarray(model.NEW_PLAYER)) / (t[f"{prefix}{name}_w"] + m))
    return np.array(out)


# ---------- history ----------

def test_bucket_edges():
    assert list(model.bucket_of([0, 1, 59, 60, 89, 90])) == [0, 1, 1, 2, 2, 3]


def test_observations_split_a_double_gameweek_only_when_the_buckets_are_sure():
    pg = pd.DataFrame({"key": [1, 2, 3, 4, 5], "gameweek": [7] * 5, "n_fixtures": [2, 2, 2, 1, 0],
                       "minutes": [0, 180, 120, 75, 0]})
    obs = model.observations(pg, "2026-27")
    assert sorted(obs["key"]) == [1, 1, 2, 2, 4]  # 120 minutes in two matches: left out; no match: left out
    assert list(obs.loc[obs.key == 2, "bucket"]) == [3, 3] and list(obs.loc[obs.key == 1, "bucket"]) == [0, 0]
    assert obs.loc[obs.key == 4, "bucket"].item() == 2


def test_shares_follow_each_role():
    h = history_at(build(), AT_GW12)
    t = h.table
    starter, reserve, sub = -pid(1, "starter"), -pid(1, "reserve"), -pid(1, "sub")  # no codes: keys are -player_id
    assert shares(h, starter)[0, 3] > 0.9 and shares(h, starter)[1, 3] > 0.7
    assert shares(h, reserve)[0, 0] > 0.9 and shares(h, reserve)[1, 0] > 0.7
    assert shares(h, sub)[1, 1] > 0.5
    assert t.at[starter, "last"] == 3 and t.at[sub, "last"] == 1 and t.at[starter, "matches"] == 11
    assert np.allclose(shares(h, sub).sum(axis=1), 1)
    assert t.at[sub, "minutes_1_59"] == pytest.approx(25, abs=1) and t.at[starter, "minutes_60_89"] == pytest.approx(75)


def test_an_absence_does_not_count_as_his_role_but_counts_while_he_is_out():
    # The injured player played 90 minutes in GW1 to GW6 and 0 since GW7: a regular starter in an absence.
    h = history_at(build(), AT_GW12)
    injured = -pid(2, "injured")
    t = h.table.loc[injured]
    assert t["out_len"] == 5 and t["ret_len"] == 0 and t["missed_w"] > 0
    assert shares(h, injured)[0, 3] > 0.9 and t["last"] == 3  # without the absence: a starter
    every = shares(h, injured, "all")
    assert every[0, 0] > 0.85 and 0.4 < every[1, 0] < 0.8 and t["all_last"] == 0  # every match: recent 0s
    c = model.counts(h, [injured])
    assert c.at[0, "last"] == 0 and c.at[0, "recent_c0"] == t["all_recent_c0"]  # while he is out: every match counts
    back = model.counts(h, [injured], news=[True])  # FPL's news gives a return date: he counts as back
    assert back.at[0, "last"] == 3 and back.at[0, "recent_c0"] == t["recent_c0"]


def test_a_player_with_no_history_gets_his_prior_shares():
    h = history_at(build(), AT_GW12)
    f = model.features(h, [999999])
    assert np.allclose(np.exp(f[0, :4]), model.NEW_PLAYER) and np.allclose(np.exp(f[0, 4:8]), model.NEW_PLAYER)
    assert list(f[0, 8:13]) == [1, 0, 0, 0, 0]  # last match: none
    assert not f[0, 13:].any()  # no absence
    prior = np.array([[0.4, 0.3, 0.2, 0.1]])
    assert np.allclose(np.exp(model.features(h, [999999], priors=prior)[0, :8]), np.tile(prior[0], 2))
    assert model.bucket_minutes(h, [999999])[0] == pytest.approx(h.league_minutes)


def test_earlier_seasons_count_less_and_join_by_code(monkeypatch):
    install_past(monkeypatch, {"2025-26": past_season("2025-26"), "2026-27": past_season("2026-27")})
    earlier = model.earlier_seasons("2026-27")
    assert set(earlier["season"]) == {"2025-26"}  # never this season or later
    codes = {pid(c, r): 1000 + pid(c, r) for c in CLUBS for r in ROLES.values()}
    h = history_at(build(), deadline(1), codes=codes, earlier=earlier)  # before GW1: only last season
    starter = 1000 + pid(1, "starter")
    assert h.table.at[starter, "matches"] == 16 and shares(h, starter)[0, 3] > 0.8
    assert h.newest == {"2025-26": 16}  # nothing from this season before GW1


def test_a_match_from_an_earlier_season_counts_half():
    obs = pd.DataFrame({"key": [7] * 4, "season": ["2026-27"] * 4, "gameweek": [1, 2, 3, 4], "bucket": [3] * 4,
                        "minutes": [90.0] * 4})
    this = model.summarise(obs, "2026-27")
    last = model.summarise(obs, "2027-28")
    # Shares = (weighted 90s + prior x NEW) / (weight + prior). Last season's matches weigh half.
    w = sum(0.5 ** (k / model.LONG_HALF_LIFE) for k in range(4))
    m, new = model.LONG_PRIOR_MATCHES, model.NEW_PLAYER[3]
    assert shares(this, 7)[1, 3] == pytest.approx((w + m * new) / (w + m))
    assert shares(last, 7)[1, 3] == pytest.approx((w / 2 + m * new) / (w / 2 + m))


def test_player_keys_use_codes_and_fall_back_to_minus_id():
    keys = model.player_keys(pd.Series([11, 12, None]), {11: 5011})
    assert list(keys[:2]) == [5011, -12] and pd.isna(keys[2])


def test_season_name_and_next_gameweek():
    gws = build()["gameweeks"]
    assert model.season_of(gws) == "2026-27"
    assert model.season_of(gws.assign(season="2024-25")) == "2024-25"
    from fake_minutes import FakeLoad
    assert model.as_of_gameweek(FakeLoad(build()).gameweeks(AT_GW12)) == 12


# ---------- the formula ----------

def test_design_fades_the_near_inputs():
    f = np.ones((2, len(model.FEATURES)))
    x0, x9 = model.design(f, 0), model.design(f, 9)
    n = len(model.FEATURES) + 1
    assert x0.shape == (2, len(model.DESIGN)) and np.allclose(x0[:, n:], x0[:, :n])
    assert np.allclose(x9[:, n:], model.NEAR_FADE ** 9)
    assert np.allclose(model.design(f, np.array([0, 9]))[1], x9[1])


def test_fit_finds_known_weights():
    rng = np.random.default_rng(3)
    x = np.hstack([rng.normal(size=(20000, 2)), np.ones((20000, 1))])
    true = np.array([[1.0, -0.5, 0.3], [0.0, 0.8, -1.0], [0.2, -0.3, 0.5]])
    p = model.apply_formula(true, x)
    outcome = (rng.random(len(x))[:, None] > np.cumsum(p, axis=1)).sum(axis=1)
    w = model.fit_formula(x, outcome, ridge=1e-6)
    assert np.allclose(w, true, atol=0.1)
    assert np.allclose(model.apply_formula(w, x).sum(axis=1), 1)


def test_weights_file_loads_and_matches_the_settings():
    formula = model.load_formula()
    assert formula.weights.shape == (len(model.DESIGN), 3)
    assert formula.seasons == ["2023-24", "2024-25", "2025-26"]


def test_weights_with_other_settings_are_refused(monkeypatch, tmp_path):
    model.save_formula(np.zeros((len(model.DESIGN), 3)), ["2025-26"], 10, path=tmp_path / "w.json")
    assert model.load_formula(tmp_path / "w.json").rows == 10
    monkeypatch.setattr(model, "LONG_HALF_LIFE", 20)
    with pytest.raises(ValueError, match="other settings"):
        model.load_formula(tmp_path / "w.json")
    raw = json.loads((tmp_path / "w.json").read_text())
    raw["inputs"] = raw["inputs"][:-1]
    (tmp_path / "w.json").write_text(json.dumps(raw))
    with pytest.raises(ValueError, match="other inputs"):
        model.load_formula(tmp_path / "w.json")
    with pytest.raises(FileNotFoundError, match="tune"):
        model.load_formula(tmp_path / "missing.json")


# ---------- the public table ----------

@pytest.fixture
def season(monkeypatch):
    return install(monkeypatch, build())


def test_minute_probs_follows_the_contract(season):
    mp = minutes.minute_probs(as_of=AT_GW12)
    assert list(mp.columns) == list(minutes.COLUMNS["minute_probs"])
    assert len(mp) == 20 * 5 and set(mp["gameweek"]) == {12, 13, 14, 15, 16}  # 20 players, GW12 to GW16
    assert np.allclose(mp[minutes.PROB_COLUMNS].sum(axis=1), 1)
    assert ((mp[minutes.PROB_COLUMNS] >= 0) & (mp[minutes.PROB_COLUMNS] <= 1)).all().all()
    expected = mp["p_1_59"] * mp["minutes_1_59"] + mp["p_60_89"] * mp["minutes_60_89"] + mp["p_90"] * 90
    assert np.allclose(mp["expected_minutes"], expected)


def test_roles_get_sensible_chances(season):
    mp = minutes.minute_probs(as_of=AT_GW12).set_index(["player_id", "gameweek"])
    starter, reserve, sub = mp.loc[(pid(1, "starter"), 12)], mp.loc[(pid(1, "reserve"), 12)], mp.loc[(pid(1, "sub"), 12)]
    assert starter["p_90"] > 0.6 and starter["expected_minutes"] > 60
    assert reserve["p_0"] > 0.7 and reserve["expected_minutes"] < 15
    assert sub["p_1_59"] == max(sub[minutes.PROB_COLUMNS])


def test_flags_cap_the_chance_to_play(season):
    mp = minutes.minute_probs(as_of=AT_GW12).set_index(["player_id", "gameweek"])
    injured = pid(3, "injured")  # injured, 0%, expected back on the GW14 deadline day
    assert mp.loc[(injured, 12), "p_0"] == pytest.approx(1) and mp.loc[(injured, 13), "p_0"] == pytest.approx(1)
    assert mp.loc[(injured, 14), "p_0"] < 1  # his GW14 match is after the return day: no cap


def test_a_double_gameweek_gives_one_row_and_a_blank_gameweek_none(monkeypatch):
    tables = build(extra_matches=[(14, 1, 2)], skip={(15, 1)})  # club 1: two matches in GW14, none in GW15
    install(monkeypatch, tables)
    mp = minutes.minute_probs(as_of=AT_GW12)
    club1 = mp[mp.player_id == pid(1, "starter")]
    assert list(club1["gameweek"]) == [12, 13, 14, 16]


def test_future_data_does_not_change_the_chances(monkeypatch):
    tables = build()
    install(monkeypatch, tables)
    before = minutes.minute_probs(as_of=AT_GW12)
    changed = build()
    pg = changed["player_gameweeks"]
    changed["player_gameweeks"].loc[pg.gameweek >= 12, "minutes"] = 0  # GW12 on is not known at the GW12 deadline
    install(monkeypatch, changed)
    after = minutes.minute_probs(as_of=AT_GW12)
    pd.testing.assert_frame_equal(before, after)


def test_no_player_list_gives_no_rows(monkeypatch):
    install(monkeypatch, build())
    assert minutes.minute_probs(as_of=LIST_SAVED - pd.Timedelta(days=1)).empty
    assert minutes.minute_probs(as_of=START - pd.Timedelta(days=1)).empty


# ---------- step 3d.1: the label inputs ----------

def test_absence_columns_follow_the_formulas_return_rule():
    c = pd.DataFrame({"out_len": [0, 3, 0, 0, 0, 2], "ret_len": [0, 0, 4, 4, 1, 0], "since": [0, 0, 1, 9, 2, 0]})
    got = model.absence_columns(c, horizon=[0, 0, 0, 2, 1, 0])
    # none; out now (3 missed, still out); back: the target is match 2; match 9 + 1 + 2 = 12 > 11: no longer counts;
    # back from 1 missed match, target 2 + 1 + 1 = 4; out now (2 missed)
    assert got.tolist() == [[0, 0], [3, 0], [4, 2], [0, 0], [1, 4], [2, 0]]


def test_a_news_return_date_makes_the_row_back():
    c = pd.DataFrame({"out_len": [4, 4], "ret_len": [0, 0], "since": [0, 0]})
    news = pd.DataFrame({"ret_len": [6.0, np.nan], "t": [2.0, np.nan]})
    assert model.absence_columns(c, 3, news).tolist() == [[6, 2], [4, 0]]


def test_minute_probs_gives_the_label_inputs(season):
    mp = minutes.minute_probs(as_of=AT_GW12)
    assert list(mp.columns[-3:]) == model.LABEL_COLUMNS
    assert mp[model.LABEL_COLUMNS].notna().all().all() and (mp[model.LABEL_COLUMNS] >= 0).all().all()
    assert (mp["history_matches"] > 0).any()
    out = mp[mp["absence_len"] > 0]
    assert ((out["match_back"] == 0) | (out["match_back"] <= model.BACK_MATCHES + 1)).all()
