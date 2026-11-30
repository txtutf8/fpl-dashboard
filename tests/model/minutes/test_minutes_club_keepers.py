"""Step 3b.2 in the minutes model: the role at his own club, and one keeper per match."""
import numpy as np
import pandas as pd
import pytest

from fake_minutes import LIST_SAVED, ROLES, build, deadline, install, player_list
from src.fpl.model import minutes
from src.fpl.model.minutes import backtest, check, model

AT_GW12 = deadline(12)


def pid(club, role):
    return club * 10 + {v: k for k, v in ROLES.items()}[role]


def obs_of(seqs: dict, flagged: dict | None = None) -> pd.DataFrame:
    """Observations from key -> list of (season, club, minutes). flagged: key -> set of match numbers (1 = first)."""
    rows = []
    for key, matches in seqs.items():
        gw = {}
        for i, (season, club, m) in enumerate(matches, start=1):
            gw[season] = gw.get(season, 0) + 1
            rows.append({"key": key, "season": season, "gameweek": gw[season], "bucket": int(model.bucket_of([m])[0]),
                         "minutes": float(m), "flagged": i in (flagged or {}).get(key, set()), "club": club})
    return pd.DataFrame(rows).sort_values(["key", "season", "gameweek"], kind="stable").reset_index(drop=True)


def marks(seqs, flagged=None, same_club=True):
    obs = obs_of(seqs, flagged)
    absent, skip = model.mark_absences(obs, frozenset(), same_club)
    return obs.assign(absent=absent, skip=skip)


S1, S2, S3 = "2024-25", "2025-26", "2026-27"
SEQS = {
    1: [(S1, "X", 90)] * 5 + [(S1, "Y", 0)] * 4,  # a starter at X moves to Y and sits on the bench: no absence
    2: [(S1, "X", 90)] * 5 + [(S1, "X", 0)] * 3,  # the same zeros at his own club: an absence
    3: [(S1, "X", 90)] * 5 + [(S1, "Y", 90)] * 5 + [(S1, "Y", 0)] * 3,  # a regular starter at Y: an absence at Y
    4: [(S1, "X", 90)] * 5 + [(S1, "Y", 0)] * 2,  # a mover, flagged in his first match at Y: an absence
    5: [(S1, "X", 90)] * 5 + [(S1, None, 0)] * 2,  # an unknown club continues his spell at X: an absence
    # Arrizabalaga: 31 starts for one club, then a season on another club's bench (one start), then 10 zeros
    # and a 20-minute substitute appearance.
    6: [(S1, "BOU", 90)] * 31 + [(S2, "ARS", 0)] * 36 + [(S2, "ARS", 90)] + [(S3, "ARS", 0)] * 10 + [(S3, "ARS", 20)],
}


def test_a_run_at_a_new_club_is_no_absence():
    m = marks(SEQS, flagged={4: {6}})
    by = {k: list(g["absent"]) for k, g in m.groupby("key")}
    assert not any(by[1])
    assert by[2] == [False] * 5 + [True] * 3
    assert by[3] == [False] * 10 + [True] * 3
    assert by[4] == [False] * 5 + [True] * 2  # FPL's flag still makes it an absence
    assert by[5] == [False] * 5 + [True] * 2
    assert not any(by[6])  # his bench runs at the new club are his role, not injuries


def test_without_the_club_rule_the_old_club_counts():
    by = {k: list(g["absent"]) for k, g in marks(SEQS, same_club=False).groupby("key")}
    assert by[1] == [False] * 5 + [True] * 4  # step 3b.1: the starts at X made it an absence at Y
    assert any(by[6])  # step 3b.1: Arrizabalaga's bench runs were injuries


def test_the_club_rule_has_no_look_ahead():
    rng = np.random.default_rng(3)
    seqs = {k: [(S3, "X" if i < 12 else "Y", int(rng.choice([0, 0, 30, 90, 90]))) for i in range(25)] for k in range(1, 30)}
    full = marks(seqs)
    for cut in (8, 13, 20):
        part = marks({k: v[:cut] for k, v in seqs.items()})
        same = full[full["gameweek"] <= cut].reset_index(drop=True)
        # A run cut at the end can only be longer later (see step 3b.1's test): compare the absences.
        assert (part["absent"].to_numpy() == same["absent"].to_numpy()).all()


def test_spells_and_club_names():
    obs = obs_of(SEQS)
    s = model.spells(obs)
    k1 = obs["key"] == 1
    assert len(set(s[k1])) == 2 and len(set(s[(obs["key"] == 5).to_numpy()])) == 1
    assert len(set(s)) == len(set(s[k1])) + 1 + 2 + 2 + 1 + 2  # one new spell per player and per club change
    assert model.club_names(pd.DataFrame({"team_id": [1], "name": ["Ipswich"], "club": ["Ipswich Town"]})) == {1: "Ipswich Town"}
    assert model.club_names(pd.DataFrame({"team_id": [1], "name": ["Arsenal"]})) == {1: "Arsenal"}
    assert model.club_names(None) == {}
    pg = pd.DataFrame({"team_id": [1, None, 3]})
    got = model.with_club(pg, {1: "A"})
    assert got.iloc[0] == "A" and got.iloc[1:].isna().all()


def test_observations_carry_the_club():
    pg = pd.DataFrame({"key": [1, 1], "gameweek": [1, 2], "n_fixtures": [1, 2], "minutes": [90, 0],
                       "club": ["A", "A"]})
    obs = model.observations(pg, S3)
    assert list(obs["club"]) == ["A", "A", "A"]
    assert model.observations(pg.drop(columns="club"), S3)["club"].isna().all()


# ---------- one keeper per match ----------

LIMIT = 1.015


def probs(play, split=(0.1, 0.2, 0.7)):
    """Chances with this chance to play, split over 1-59, 60-89 and 90 minutes."""
    play = np.asarray(play, dtype=float)
    return np.column_stack([1 - play] + [play * s for s in split])


def test_the_first_keeper_keeps_his_chance_and_the_others_share_the_rest():
    p = probs([0.86, 0.75, 0.05, 0.9])  # Raya, Arrizabalaga, a third keeper, an outfield player
    out = model.one_keeper(p, [True, True, True, False], ["ARS"] * 4, 1 - p[:, 0], None, LIMIT)
    play = 1 - out[:, 0]
    assert play[0] == pytest.approx(0.86) and play[3] == pytest.approx(0.9)
    assert play[:3].sum() == pytest.approx(LIMIT)
    assert play[1] == pytest.approx((LIMIT - 0.86) * 0.75 / 0.80) and play[1] < 0.15
    assert out[:, 1:] / play[:, None] == pytest.approx(np.tile([0.1, 0.2, 0.7], (4, 1)))  # the split stays
    assert out.sum(axis=1) == pytest.approx(np.ones(4))


def test_backups_share_the_rest_when_the_first_is_sure():
    p = probs([0.95, 0.01, 0.01])
    play = 1 - model.one_keeper(p, [True] * 3, ["A"] * 3, 1 - p[:, 0], None, LIMIT)[:, 0]
    assert play[0] == pytest.approx(0.95) and play[1:] == pytest.approx([(LIMIT - 0.95) / 2] * 2)


def test_when_the_first_keeper_is_flagged_out_the_backups_play():
    own = probs([0.92, 0.05, 0.03])
    cap = np.array([0.0, 1.0, 1.0])
    p = minutes.model.flags.apply_caps(own, cap)
    play = 1 - model.one_keeper(p, [True] * 3, ["A"] * 3, 1 - own[:, 0], cap, LIMIT)[:, 0]
    assert play[0] == 0 and play[1:].sum() == pytest.approx(LIMIT)
    assert play[1] == pytest.approx(LIMIT * 5 / 8)


def test_caps_stay_and_the_rest_goes_to_the_others():
    own = probs([0.92, 0.05, 0.03])
    cap = np.array([0.0, 0.25, 1.0])  # the second keeper is doubtful (25%)
    p = minutes.model.flags.apply_caps(own, cap)
    play = 1 - model.one_keeper(p, [True] * 3, ["A"] * 3, 1 - own[:, 0], cap, LIMIT)[:, 0]
    assert play[1] == pytest.approx(0.25) and play[2] == pytest.approx(LIMIT - 0.25)


def test_one_keeper_rows_that_do_not_change():
    p = probs([0.8, 0.7, 0.6, 0.5])
    keeper = [True, False, True, True]
    group = ["A", "A", "B", None]  # B has one keeper; the last row has no team
    assert model.one_keeper(p, keeper, group, 1 - p[:, 0], None, LIMIT) == pytest.approx(p)


def test_teams_and_gameweeks_are_separate():
    p = probs([0.9, 0.8, 0.9, 0.8])
    play = 1 - model.one_keeper(p, [True] * 4, ["A|13", "A|13", "A|14", "B|13"], 1 - p[:, 0], None, LIMIT)[:, 0]
    assert play == pytest.approx([0.9, LIMIT - 0.9, 0.9, 0.8])


def test_keeper_limit():
    k = model.keeper_limit(["GK", "GK", "GK", "GK", "MID"], [90, 0, 70, 20, 90], ["A", "A", "B", "B", "A"], [1, 1, 1, 1, 1])
    assert k == {"limit": 1.5, "team_matches": 2, "with_two": 1}
    assert model.keeper_limit([], [], [], [])["team_matches"] == 0
    assert model.keeper_limit(["MID"], [90], ["A"], [1]) == {"limit": 1.0, "team_matches": 0, "with_two": 0}


def keepers_world():
    """The fake season with two keepers per club: the starter and the reserve. Both start as keepers."""
    tables = build()
    gk = tables["players"]["player_id"] % 10 == 1
    gk |= tables["players"]["player_id"] % 10 == 4
    tables["players"].loc[gk, "position"] = "GK"
    return tables


def test_minute_probs_has_one_keeper_per_match(monkeypatch):
    install(monkeypatch, keepers_world())
    probs_table = minutes.minute_probs(as_of=AT_GW12)
    assert list(probs_table.columns) == list(model.COLUMNS["minute_probs"])
    limit = model.load_formula().keeper_limit
    assert limit is not None and 1 < limit < 1.05
    t = probs_table.assign(club=probs_table["player_id"] // 10)
    gk = t[t["player_id"] % 10 == 1].set_index(["club", "gameweek"])
    res = t[t["player_id"] % 10 == 4].set_index(["club", "gameweek"])
    total = (1 - gk["p_0"]) + (1 - res["p_0"])
    assert (total <= limit + 1e-9).all()
    assert ((1 - gk["p_0"]) > 0.8).all() and ((1 - res["p_0"]) < 0.2).all()


def test_the_check_rules_for_keepers(monkeypatch):
    tables = keepers_world()
    install(monkeypatch, tables)
    formula = model.load_formula()
    t = model.load_tables(AT_GW12)
    history = model.this_season_history(t, {}, model.earlier_seasons("2026-27"))
    positions = pd.Series(model.player_positions(), dtype="object")
    table = model.predict(t, history, formula, AT_GW12, {}, positions.to_dict())
    rows = model.target_rows(t, AT_GW12)
    out = check.check_keepers(table, rows, positions, formula)
    assert out[0][0] == "OK" and "Keepers: in each of" in out[0][1]
    over = table.copy()
    over.loc[over["player_id"] % 10 == 4, model.PROB_COLUMNS] = [0.1, 0.0, 0.0, 0.9]
    assert check.check_keepers(over, rows, positions, formula)[0][0] == "PROBLEM"
    no_limit = model.Formula(formula.weights, formula.seasons, formula.rows, formula.made_at, formula.settings)
    assert check.check_keepers(table, rows, positions, no_limit)[0][0] == "PROBLEM"
    report = check.keeper_report(table, rows, positions, model.newest_list(t["players"]), t["teams"])
    assert len(report) == 4 and report.iloc[0]["club"] == "C1" and report.iloc[0]["keepers"].startswith("starter 1 ")


# ---------- back-test labels ----------

def test_club_state_and_mover_labels():
    obs = obs_of({1: [(S2, "X", 90)] * 3 + [(S3, "Y", 90)] * 4, 2: [(S3, "Y", 90)] * 2, 3: [(S3, "X", 0)] * 12})
    st = backtest.club_state(obs)
    assert st.loc[1].tolist() == ["Y", 4, 1] and st.loc[2].tolist() == ["Y", 2, 0]
    t = backtest.club_labels(["Y", "Y", "Z", "Z", "Y"], st, [1, 2, 2, 9, 3])
    assert list(t) == [5, 0, 1, 0, 1]  # his 5th match at Y; no move; a move to Z; a new player; a move after 12 at X
    long = obs_of({1: [(S2, "X", 90)] + [(S3, "Y", 90)] * 10})
    assert list(backtest.club_labels(["Y"], backtest.club_state(long), [1])) == [0]  # after 10 matches: no label


def test_backtest_rows_have_clubs_and_keepers(monkeypatch):
    install(monkeypatch, keepers_world())
    bt = backtest.backtest()
    assert {"club", "club_t"} <= set(bt.columns) and set(bt["club"]) == {"Club 1", "Club 2", "Club 3", "Club 4"}
    assert (bt["club_t"] == 0).all()  # nobody moves in the fake season
    bt["position"] = np.where(bt["player_id"] % 10 == 1, "GK", np.where(bt["player_id"] % 10 == 4, "GK", "MID"))
    p = backtest.keeper_chances(bt, bt[model.PROB_COLUMNS].to_numpy(float), 1.015)
    sums = backtest.keeper_sums(backtest.add_chances(bt.copy(), p))
    assert (sums <= 1.015 + 1e-9).all() and len(sums) == 4 * bt["made_for"].nunique()
    assert backtest.keeper_limit(bt)["team_matches"] == 4 * bt["made_for"].nunique()


# ---------- few minutes, high chance ----------

def test_low_minutes_lists_fit_players_with_few_minutes(monkeypatch):
    tables = build()
    install(monkeypatch, tables)
    t = model.load_tables(AT_GW12)
    history = model.this_season_history(t, {}, model.earlier_seasons("2026-27"))
    table = model.predict(t, history, model.load_formula(), AT_GW12, {})
    plist = model.newest_list(t["players"])
    low = check.low_minutes(plist, t["player_gameweeks"], table, history, {}, t["teams"])
    assert set(low["reason"]) <= {"new player", "back from an absence", "substitute role", "role before this season"}
    assert (low["minutes_share"] <= check.LOW_SHARE).all() and (low["play"] >= check.LOW_PLAY).all()
    subs = low[low["name"].str.startswith("sub ")]
    assert len(subs) == 4 and (subs["reason"] == "substitute role").all() and set(subs["club"]) == {"C1", "C2", "C3", "C4"}
    assert not low["name"].str.startswith("injured").any()  # flagged players are not listed
    assert not low["name"].str.startswith("starter").any()  # starters have many minutes
    text = check.check_low_minutes(low)[0]
    assert text[0] == "INFO" and "4 substitute role" in text[1]
    assert "no fit player" in check.check_low_minutes(low.iloc[:0])[0][1]
