"""Step 4.4: the rules of stats 2 to 5 (src/fpl/stats/tables.py), on hand-made matches with numbers worked out by
hand. No test reads the real data/ folder."""

import numpy as np
import pandas as pd
import pytest

import fake_stats as fake
from src.fpl.stats import tables

NO_DECAY = {"half_life": None, "k": 0.0}


def by(df: pd.DataFrame, **keys) -> pd.Series:
    m = np.ones(len(df), dtype=bool)
    for k, v in keys.items():
        m &= (df[k] == v).to_numpy()
    assert m.sum() == 1, (keys, df)
    return df[m].iloc[0]


# ---------- 2. club defence factor ----------

def defence_rows(extra=()):
    """f1 (GW1) A v B, f2 (GW2) A v C. Rates: DEF 38 actions in 360 minutes, MID 32 in 180."""
    def r(pid, club, opp, gw, pos, acts, minutes=90, **kw):
        return {"player_id": pid, "club": club, "opponent": opp, "gameweek": gw, "fixture_id": gw, "position": pos,
                "defensive_actions": acts, "minutes": minutes, **kw}
    return [r(1, "A", "B", 1, "DEF", 10), r(2, "A", "B", 1, "MID", 20), r(3, "B", "A", 1, "DEF", 6),
            r(4, "B", "A", 1, "MID", 12), r(1, "A", "C", 2, "DEF", 8), r(5, "C", "A", 2, "DEF", 14), *extra]


def factor_of(rows, weights=NO_DECAY):
    return tables.club_defence_factor(src=fake.source_of(rows), weights=weights).set_index("club")


def test_the_factor_is_forced_actions_against_the_league_rate():
    f = factor_of(defence_rows())
    e1 = 90 * 38 / 360 + 90 * 32 / 180  # the expected actions of one DEF and one MID in 90 minutes
    e2 = 90 * 38 / 360
    assert f.loc["A", "defensive_actions_forced_factor"] == pytest.approx((18 + 14) / (e1 + e2))
    assert f.loc["B", "defensive_actions_forced_factor"] == pytest.approx(30 / e1)
    assert f.loc["C", "defensive_actions_forced_factor"] == pytest.approx(8 / e2)
    assert dict(f["matches"]) == {"A": 2, "B": 1, "C": 1}


def test_shrinkage_pulls_toward_one_by_matches():
    f = factor_of(defence_rows(), {"half_life": None, "k": 2.0})
    e1, e2 = 25.5, 9.5
    assert f.loc["A", "defensive_actions_forced_factor"] == pytest.approx((2 * 32 / 35 + 2) / 4)
    assert f.loc["B", "defensive_actions_forced_factor"] == pytest.approx((30 / e1 + 2) / 3)
    assert f.loc["C", "defensive_actions_forced_factor"] == pytest.approx((8 / e2 + 2) / 3)


def test_time_decay_halves_a_match_per_half_life():
    f = factor_of(defence_rows(), {"half_life": 1.0, "k": 0.0})  # A's GW1 match counts 0.5
    assert f.loc["A", "defensive_actions_forced_factor"] == pytest.approx((0.5 * 18 + 14) / (0.5 * 25.5 + 9.5))


def test_keepers_benched_players_and_double_gameweeks_do_not_count():
    extra = [{"player_id": 9, "club": "A", "opponent": "B", "gameweek": 1, "fixture_id": 1, "position": "GK",
              "defensive_actions": 30, "minutes": 90},
             {"player_id": 7, "club": "A", "opponent": "B", "gameweek": 1, "fixture_id": 1, "position": "DEF",
              "defensive_actions": 0, "minutes": 0},
             {"player_id": 8, "club": "C", "opponent": None, "gameweek": 3, "fixture_id": None, "n_fixtures": 2,
              "position": "DEF", "defensive_actions": 40, "minutes": 180}]
    pd.testing.assert_frame_equal(factor_of(defence_rows(extra)), factor_of(defence_rows()))


def test_a_season_with_no_defensive_actions_gives_an_empty_table():
    rows = [{**r, "defensive_actions": None} for r in defence_rows()]
    assert tables.club_defence_factor(src=fake.source_of(rows), weights=NO_DECAY).empty


def test_the_recorded_weights_file_reads():
    w = tables.read_weights()
    assert set(w) == {"half_life", "k"} and w["k"] >= 0


# ---------- 3. threat and creativity trend ----------

def trend_rows():
    rows = []
    for gw, (threat, minutes) in enumerate([(10, 90), (20, 90), (30, 90), (40, 90), (50, 90), (60, 90)], start=1):
        rows.append({"player_id": 1, "gameweek": gw, "threat": threat, "creativity": 9, "minutes": minutes})
    rows.append({"player_id": 1, "gameweek": 7, "threat": 99, "creativity": 99, "minutes": 20})  # under 30 minutes
    rows.append({"player_id": 1, "gameweek": 8, "threat": 99, "creativity": 99, "minutes": 90, "club": "Old",
                 "current_club": "A"})  # another club
    for gw in range(1, 5):
        rows.append({"player_id": 2, "gameweek": gw, "threat": 5, "creativity": 5, "minutes": 90})
    for gw in range(1, 6):
        rows.append({"player_id": 3, "gameweek": gw, "threat": 0, "creativity": 3, "minutes": 45})
    return rows


def test_last_5_against_the_season():
    t = tables.player_trends(src=fake.source_of(trend_rows())).set_index("player_id")
    p = t.loc[1]
    assert p["matches"] == 6 and p["matches_last5"] == 5
    assert p["threat_90_last5"] == pytest.approx((20 + 30 + 40 + 50 + 60) / 450 * 90)
    assert p["threat_90_season"] == pytest.approx(210 / 540 * 90)
    assert p["threat_ratio"] == pytest.approx(40 / 35)
    assert p["creativity_ratio"] == pytest.approx(1.0)


def test_fewer_than_5_matches_gives_empty_rates():
    p = tables.player_trends(src=fake.source_of(trend_rows())).set_index("player_id").loc[2]
    assert p["matches"] == 4 and p["matches_last5"] == 4
    assert p[["threat_90_last5", "threat_90_season", "threat_ratio", "creativity_ratio"]].isna().all()


def test_a_season_rate_of_0_gives_no_ratio():
    p = tables.player_trends(src=fake.source_of(trend_rows())).set_index("player_id").loc[3]
    assert p["threat_90_season"] == 0 and np.isnan(p["threat_ratio"])
    assert p["creativity_ratio"] == pytest.approx(1.0)


# ---------- 4. with or without a teammate ----------

def with_rows():
    """Club A, 4 matches, team xG 1.0 in each. Player 1 plays GW1 and GW2, 0 minutes in GW3, gone in GW4."""
    rows = []
    xg = {1: [0.6, 0.6, 0.0, None], 2: [0.2, 0.2, 0.4, 0.4], 3: [0.1, 0.1, 0.3, 0.3], 4: [0.1, 0.1, 0.3, 0.3]}
    xa = {1: [0.2, 0.2, 0.0, None], 2: [0.1, 0.1, 0.2, 0.2], 3: [0.1, 0.1, 0.1, 0.1], 4: [0.1, 0.1, 0.2, 0.2]}
    for pid in xg:
        for i, gw in enumerate(range(1, 5)):
            if xg[pid][i] is None:
                continue
            minutes = 0 if (pid == 1 and gw == 3) else 90
            rows.append({"player_id": pid, "gameweek": gw, "xg": xg[pid][i], "xa": xa[pid][i], "minutes": minutes})
    return rows


def test_key_teammates_are_the_top_3_by_xg_ties_to_the_lower_id():
    assert tables.key_teammates(fake.source_of(with_rows()).rows) == {"A": [1, 2, 3]}


def test_shares_with_and_without_and_the_shrunk_shift():
    w = tables.with_without(src=fake.source_of(with_rows()))
    r = by(w, player_id=4, teammate_id=1)
    assert (r["matches_with"], r["matches_without"]) == (2, 2)  # GW3 (0 minutes) and GW4 (not at the club): without
    assert r["xg_share_with"] == pytest.approx(0.2 / 2.0)
    assert r["xg_share_without"] == pytest.approx(0.6 / 2.0)
    assert r["shift_xg"] == pytest.approx((0.3 - 0.1) * 2 / (2 + tables.K_WITH_WITHOUT))
    team_xa = {1: 0.5, 2: 0.5, 3: 0.5, 4: 0.5}
    assert r["xa_share_with"] == pytest.approx(0.2 / (team_xa[1] + team_xa[2]))
    assert r["xa_share_without"] == pytest.approx(0.4 / (team_xa[3] + team_xa[4]))


def test_no_match_without_the_teammate_gives_a_shift_of_0():
    r = by(tables.with_without(src=fake.source_of(with_rows())), player_id=4, teammate_id=3)
    assert r["matches_without"] == 0 and np.isnan(r["xg_share_without"]) and r["shift_xg"] == 0


def test_no_row_for_himself_and_one_per_key_teammate():
    w = tables.with_without(src=fake.source_of(with_rows()))
    assert set(map(tuple, w[["player_id", "teammate_id"]].to_numpy())) == {
        (1, 2), (1, 3), (2, 1), (2, 3), (3, 1), (3, 2), (4, 1), (4, 2), (4, 3)}


def test_the_on_pitch_share_uses_his_minutes():
    rows = [{"player_id": 1, "gameweek": 1, "xg": 0.5, "xa": 0.0, "minutes": 90},
            {"player_id": 2, "gameweek": 1, "xg": 0.25, "xa": 0.0, "minutes": 45}]
    w = tables.with_without(src=fake.source_of(rows))
    assert by(w, player_id=2, teammate_id=1)["xg_share_with"] == pytest.approx(0.25 / (0.75 * 45 / 90))


def test_only_matches_at_his_current_club():
    rows = with_rows() + [{"player_id": 4, "gameweek": 5, "fixture_id": 5, "club": "Old", "current_club": "A",
                           "xg": 0.9, "xa": 0.0, "minutes": 90}]
    r = by(tables.with_without(src=fake.source_of(rows)), player_id=4, teammate_id=1)
    assert r["matches_without"] == 2 and r["xg_share_without"] == pytest.approx(0.3)


# ---------- 5. early substitutions ----------

def early_rows():
    def r(pid, gw, minutes, tg, og, starts=1, **kw):
        return {"player_id": pid, "gameweek": gw, "minutes": minutes, "starts": starts, "team_goals": tg,
                "opponent_goals": og, **kw}
    return [r(1, 1, 55, 3, 0), r(1, 2, 90, 2, 0), r(1, 3, 58, 1, 1), r(1, 4, 90, 0, 1),
            r(1, 5, 40, 2, 0, red_cards=1),  # a red card: left out
            r(1, 6, 20, 4, 0, starts=0),  # came off the bench: not a start
            r(1, 7, 30, None, None),  # no known score: left out
            r(1, 8, 100, 3, 0, n_fixtures=2, fixture_id=None),  # a double gameweek: left out
            r(2, 1, 90, 1, 2), r(2, 2, 90, 0, 0)]


def test_early_off_shares_by_margin_shrunk_to_the_position():
    e = tables.early_subs(src=fake.source_of(early_rows())).set_index("player_id")
    k = tables.K_EARLY
    won_share, other_share = 1 / 2, 1 / 4  # MID: 1 of 2 starts won by 2+, 1 of 4 other starts
    p = e.loc[1]
    assert (p["starts"], p["starts_won_by_2"], p["early_off_won_by_2"], p["early_off_other"]) == (4, 2, 1, 1)
    assert p["early_off_share_won_by_2"] == pytest.approx((1 + k * won_share) / (2 + k))
    assert p["early_off_share_other"] == pytest.approx((1 + k * other_share) / (2 + k))
    q = e.loc[2]
    assert (q["starts"], q["starts_won_by_2"]) == (2, 0)
    assert q["early_off_share_won_by_2"] == pytest.approx(won_share)  # no such start: the position's share
    assert q["early_off_share_other"] == pytest.approx((0 + k * other_share) / (2 + k))


def test_no_starts_gives_an_empty_table():
    assert tables.early_subs(src=fake.source_of([{"starts": 0, "minutes": 20}])).empty


def test_empty_tables_keep_their_columns():
    src = fake.source_of([{"minutes": 0, "xg": None, "xa": None, "threat": None, "starts": None}])
    assert list(tables.player_trends(src=src).columns) == list(tables.TREND_COLUMNS)
    assert list(tables.with_without(src=src).columns) == list(tables.WITH_COLUMNS)
    assert list(tables.early_subs(src=src).columns) == list(tables.EARLY_COLUMNS)
