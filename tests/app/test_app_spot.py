"""Risk R7: the spot check (3 random players: price, flag, next opponent, last gameweek's points)."""

import pandas as pd

import fake_app as fake
from app import record_lean as RL
from app import record_render as RR
from app import sources
from app import spot_check as SC

T = pd.Timestamp


def test_pick_is_random_but_stable_for_a_seed():
    ids = list(range(1, 101))
    a = SC.pick(ids, seed=1)
    assert len(a) == 3 and len(set(a)) == 3 and set(a) <= set(ids)
    assert SC.pick(ids, seed=1) == a  # a page reload keeps the players
    assert SC.pick(list(reversed(ids)), seed=1) == a  # the order of the list does not matter
    assert any(SC.pick(ids, seed=s) != a for s in range(2, 6))
    assert sorted(SC.pick([5, 6], seed=1)) == [5, 6]  # fewer than 3: all of them
    assert SC.pick([], seed=1) == []


def test_flag_in_words():
    assert SC.flag("a", None, "") == ("No flag", "")
    assert SC.flag("d", 75, "Knock - 75% chance of playing") == ("Doubtful, 75%", "Knock - 75% chance of playing")
    assert SC.flag("i", 0, "Knee injury") == ("Injured, 0%", "Knee injury")
    assert SC.flag("s", pd.NA, "Suspended until 20 Dec") == ("Suspended", "Suspended until 20 Dec")
    assert SC.flag("u", None, "Joined another club") == ("Unavailable", "Joined another club")
    assert SC.flag(None, None, None) == ("No flag", "")


def test_next_opponent_home_away_double_and_blank():
    fx = pd.DataFrame({"fixture_id": [1, 2, 3, 4], "gameweek": [5, 5, 5, 6],
                       "kickoff_time": pd.to_datetime(["2026-09-01T12:00Z", "2026-09-01T15:00Z",
                                                       "2026-09-03T19:00Z", "2026-09-08T12:00Z"]),
                       "home_team_id": [1, 3, 4, 1], "away_team_id": [2, 4, 1, 3]})
    short = {1: "ARS", 2: "CHE", 3: "FUL", 4: "LIV"}
    assert SC.opponents(2, 5, fx, short) == "ARS (A)"
    assert SC.opponents(1, 5, fx, short) == "CHE (H), LIV (A)"  # a double gameweek, in kickoff order
    assert SC.opponents(2, 6, fx, short) == "No match"  # a blank
    assert SC.opponents(2, None, fx, short) == "Season over"


def test_next_gameweek_is_the_first_deadline_after_now():
    gws = pd.DataFrame({"gameweek": [1, 2, 3], "deadline_time": pd.to_datetime(
        ["2026-08-01T10:00Z", "2026-08-08T10:00Z", "2026-08-15T10:00Z"])})
    assert SC.next_gameweek(gws, T("2026-08-08T09:59Z")) == 2
    assert SC.next_gameweek(gws, T("2026-08-08T10:00Z")) == 3
    assert SC.next_gameweek(gws, T("2026-08-16T00:00Z")) is None


def test_rows_from_step_2s_tables(tmp_path):
    """The loader's fake season: the newest player list is GW3's deadline copy (keeper 11 has a knock there)."""
    data = fake.fake_data.build(tmp_path)
    d = sources.spot_data(data)
    assert d.last_gameweek == 2 and d.list_saved_at == T("2026-08-15T08:00:00Z")
    gw = SC.next_gameweek(d.gameweeks, T("2026-08-14T12:00:00Z"))
    rows = {r["player_id"]: r for r in SC.rows(d.players, d.teams, d.fixtures, gw, d.last_points, [10, 11, 20, 999])}
    assert gw == 3 and set(rows) == {10, 11, 20}  # an unknown player is left out
    assert rows[10] == {"player_id": 10, "name": "Striker", "position": "FWD", "club": "NEW1",
                        "club_name": "New Name", "price": 10.6, "flag": "No flag", "news": "", "next": "CLU4 (H)", "points": 0}
    assert rows[11]["flag"] == "Doubtful, 50%" and rows[11]["news"] == "Knock - 50% chance of playing"
    assert rows[20]["next"] == "CLU3 (H)"
    d1 = SC.rows(d.players, d.teams, d.fixtures, gw, {10: 10}, [10])[0]
    assert d1["points"] == 10


def test_spot_check_card():
    """Step 11.1c: the spot check is an Advanced screen (record_render.spot); the old card is gone."""
    rows = [{"player_id": 1, "name": "Mid <b>One</b>", "position": "MID", "club": "CHE", "club_name": "Chelsea",
             "price": 8.0, "flag": "Doubtful, 75%", "news": "Knock <i>x</i>", "next": "ARS (H)", "points": 6},
            {"player_id": 2, "name": "New", "position": "DEF", "club": "FUL", "club_name": "Fulham", "price": None,
             "flag": "No flag", "news": "", "next": "No match", "points": None}]
    html = RR.spot(rows, set(), None, 12, T("2026-11-30T04:30:00Z"), 13)
    for text in ("This week", "Next match · GW13", "GW12 points", "£8.0m", "Doubtful, 75%", "ARS (H)",
                 "Mid &lt;b&gt;One&lt;/b&gt;", "Knock &lt;i&gt;x&lt;/i&gt;", "the player list saved Mon 30 Nov, 04:30 UTC"):
        assert text in html, text
    assert "<b>One</b>" not in html
    assert "Once a week" in RL.SPOT_LINE
    assert "No player list is saved." in RR.spot([], set(), None, None, None, None)
