"""Step 4.5, chunk 1: where the gameweek stands, and your points so far (src/fpl/live/status.py and score.py).
Hand-made FPL answers only (fake_live.py)."""

import pandas as pd
import pytest

import fake_live as fake
from src.fpl import live as L

NOW = pd.Timestamp("2026-12-05T16:40Z")


def world_live(**kw) -> L.Live:
    return L.fetch(fake.WORLD_GW, get=fake.world(**kw), now=NOW)


# ---------- the live gameweek: from saved data only ----------

def gameweeks():
    return pd.DataFrame({"gameweek": [13, 14, 15],
                         "deadline_time": pd.to_datetime(["2026-12-01T18:30Z", "2026-12-05T11:00Z",
                                                          "2026-12-12T13:30Z"], utc=True)})


@pytest.mark.parametrize("now, newest_saved, want", [
    ("2026-12-05T10:59Z", 12, 13),  # GW13 is played, its results are not saved yet
    ("2026-12-05T10:59Z", 13, None),  # GW13's results are saved, GW14's deadline is not here yet
    ("2026-12-05T11:00Z", 13, 14),  # from the deadline
    ("2026-12-08T09:00Z", 13, 14),  # all matches over, FPL has not checked the gameweek: still live
    ("2026-12-08T10:00Z", 14, None),  # the collector saved GW14's results: the official score takes over
    ("2026-12-01T18:29Z", None, None),  # before the first deadline in the list
])
def test_live_gameweek_from_the_deadline_until_the_results_are_saved(now, newest_saved, want):
    assert L.live_gameweek(gameweeks(), newest_saved, pd.Timestamp(now)) == want


def test_no_season_file_means_no_live_gameweek():
    assert L.live_gameweek(gameweeks().iloc[0:0], None, NOW) is None


# ---------- each player's state, and who counts ----------

def test_player_states():
    st = L.player_states(world_live()).set_index("player_id")
    assert st.loc[101, ["matches", "started", "finished", "state"]].tolist() == [2, 1, 1, L.PLAYING]  # double, half
    assert st.loc[201, "state"] == L.FINISHED and st.loc[201, "locked"] == 1  # FPL locked 1401
    assert st.loc[301, "state"] == L.FINISHED and st.loc[301, "locked"] == 0  # finished, bonus can change
    assert st.loc[501, "state"] == L.PLAYING
    assert st.loc[701, "state"] == L.NOT_STARTED
    assert st.loc[901, "state"] == L.NO_MATCH  # postponed: FPL's answer lists no match for him


def test_only_players_whose_every_match_finished_count():
    c = L.counted(world_live())
    assert sorted(c["player_id"]) == [201, 301]  # 301 played 1 minute: his match finished, so he counts
    assert c["n_fixtures"].tolist() == [1, 1]


def test_a_double_gameweek_counts_when_both_matches_have_finished():
    fpl = fake.world()
    fx = fpl.answers["fixtures/?event=14"]
    fpl.answers["fixtures/?event=14"] = [fake.fixture(1405, 14, 1, 4, "finished") if f["id"] == 1405 else f for f in fx]
    c = L.counted(L.fetch(14, get=fpl, now=NOW))
    assert sorted(c["player_id"]) == [101, 201, 301, 401]
    assert c.set_index("player_id").loc[101, "n_fixtures"] == 2


def test_a_match_fpl_no_longer_lists_counts_as_not_finished():
    fpl = fake.world()
    fpl.answers["fixtures/?event=14"] = [f for f in fpl.answers["fixtures/?event=14"] if f["id"] != 1401]
    st = L.player_states(L.fetch(14, get=fpl, now=NOW)).set_index("player_id")
    assert st.loc[201, "state"] == L.NOT_STARTED and 201 not in set(L.counted(L.fetch(14, get=fpl))["player_id"])


def test_progress_counts_matches_and_names_the_postponed_one():
    p = L.progress(world_live(), fake.AT_DEADLINE)
    assert p == {"matches": 5, "finished": 2, "locked": 1, "playing": 1, "postponed": 1}
    assert L.progress(world_live())["postponed"] == 0  # no list from the deadline: nothing to compare


# ---------- your points so far ----------

def team(chip=None, **kw):
    fpl = fake.team_world(chip=chip, **kw)
    lv = L.fetch(fake.WORLD_GW, get=fpl, now=NOW)
    picks, played = L.picks(fake.TEAM_ID, fake.WORLD_GW, get=fpl)
    return L.team_so_far(picks, played, lv)


def test_the_captain_counts_twice_and_the_bench_is_not_added():
    s = team()
    assert (s.points, s.players, s.done, s.bench_points) == (fake.EXPECTED_POINTS, 11, fake.EXPECTED_DONE,
                                                             fake.EXPECTED_BENCH)
    r = s.rows.set_index("player_id")
    assert r.loc[101, ["multiplier", "points", "counted_points"]].tolist() == [2, 8, 16]
    assert r.loc[102, ["counts", "multiplier", "points", "counted_points"]].tolist() == [False, 0, 3, 0]
    assert r.loc[901, ["state", "points"]].tolist() == [L.NO_MATCH, 0]  # a blank: 0, and nothing left to play
    assert r.loc[501, "state"] == L.PLAYING and r.loc[501, "counted_points"] == 5  # FPL's points so far count
    assert s.rows["player_id"].tolist() == fake.STARTING + fake.BENCH and s.fetched_at == NOW


def test_another_captain_moves_the_double():
    s = team(captain=401, vice=101)
    assert s.points == fake.EXPECTED_POINTS - 8 + 6


def test_triple_captain_counts_three_times():
    s = team(chip="3xc")
    assert s.points == fake.EXPECTED_POINTS + 8 and s.rows.set_index("player_id").loc[101, "multiplier"] == 3


def test_bench_boost_adds_the_bench():
    s = team(chip="bboost")
    assert (s.points, s.players, s.bench_points) == (fake.EXPECTED_POINTS + fake.EXPECTED_BENCH, 15, 0)
    assert s.done == fake.EXPECTED_DONE + 2  # 203 and 303 finished; 102 and 403 have a second match to play
