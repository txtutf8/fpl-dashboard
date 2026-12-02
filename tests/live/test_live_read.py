"""Step 4.5, chunk 1: read the gameweek live (src/fpl/live/read.py and tables.py). Hand-made FPL answers only."""

import gzip
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "load"))

import fake_data  # noqa: E402
import fake_live as fake  # noqa: E402
from src.fpl import live as L  # noqa: E402
from src.fpl import load  # noqa: E402
from src.fpl.live import tables  # noqa: E402

NOW = pd.Timestamp("2026-12-05T16:40Z")


def test_the_live_answer_gives_step_2s_table_on_the_same_answer(tmp_path):
    """The collector saves FPL's live answer as the results file. Read live, it gives step 2's own table (team_id
    aside: step 4 does not use it, and only the saved files can prove a club)."""
    data = fake_data.build(tmp_path / "data")
    saved = load.player_gameweeks(data_dir=data)
    for gw in (1, 2):  # GW2: a double gameweek for clubs 1 and 3
        with gzip.open(data / "gameweeks" / f"gw{gw:02d}.json.gz", "rt") as fh:
            answer = json.load(fh)
        got = tables.players(answer, gw)
        want = saved[saved["gameweek"] == gw].reset_index(drop=True)
        assert list(got.columns) == list(want.columns) and (got.dtypes == want.dtypes).all()
        pd.testing.assert_frame_equal(got.drop(columns="team_id"), want.drop(columns="team_id"))
        assert got["team_id"].isna().all()


def test_each_players_matches_come_from_explain_also_a_match_not_started():
    lv = L.fetch(fake.WORLD_GW, get=fake.world(), now=NOW)
    m = lv.matches.groupby("player_id")["fixture_id"].apply(sorted).to_dict()
    assert m[101] == [1401, 1405] and m[701] == [1404] and 901 not in m
    p = lv.players.set_index("player_id")
    assert p.loc[101, "n_fixtures"] == 2 and p.loc[901, "n_fixtures"] == 0
    assert p.loc[501, "minutes"] == 45 and p.loc[501, "total_points"] == 5 and p.loc[501, "assists"] == 1


def test_fixtures_keep_fpls_three_flags():
    lv = L.fetch(fake.WORLD_GW, get=fake.world(), now=NOW)
    f = lv.fixtures.set_index("fixture_id")
    assert list(lv.fixtures.columns) == list(L.FIXTURE_COLUMNS)
    assert f.loc[1401, ["started", "finished_provisional", "finished"]].tolist() == [True, True, True]
    assert f.loc[1402, ["started", "finished_provisional", "finished"]].tolist() == [True, True, False]
    assert f.loc[1403, ["started", "finished_provisional", "finished"]].tolist() == [True, False, False]
    assert f.loc[1404, ["started", "finished_provisional", "finished"]].tolist() == [False, False, False]
    assert f.loc[1405, "home_team_id"] == 1 and f.loc[1405, "away_team_id"] == 4


def test_fetch_asks_two_endpoints_only_and_keeps_the_read_time():
    fpl = fake.world()
    lv = L.fetch(fake.WORLD_GW, get=fpl, now=NOW)
    assert fpl.calls == ["event/14/live/", "fixtures/?event=14"]
    assert lv.gameweek == 14 and lv.fetched_at == NOW


@pytest.mark.parametrize("failing", ["event/14/live/", "fixtures/?event=14"])
def test_fpl_not_answering_gives_one_fixed_message(failing):
    with pytest.raises(L.LiveError) as err:
        L.fetch(14, get=fake.world(fail={failing}))
    assert err.value.message == "FPL did not answer. Try again later."
    assert "event/" not in str(err.value) and "fixtures" not in str(err.value)


@pytest.mark.parametrize("path, bad", [("event/14/live/", {"elements": "not a list"}), ("event/14/live/", []),
                                       ("fixtures/?event=14", {"not": "a list"})])
def test_an_answer_not_in_fpls_form_gives_a_fixed_message(path, bad):
    fpl = fake.world()
    fpl.answers[path] = bad
    with pytest.raises(L.LiveError) as err:
        L.fetch(14, get=fpl)
    assert err.value.message == L.UNEXPECTED


def test_free_hit_picks_are_step_1_8s_cleaned_picks_and_errors_hold_no_id():
    fpl = fake.team_world(chip="freehit")
    picks, chip = L.picks(fake.TEAM_ID, 14, get=fpl)
    assert chip == "freehit" and picks["player_id"].tolist() == fake.STARTING + fake.BENCH
    assert list(picks.columns) == ["player_id", "slot", "starting", "captain", "vice_captain"]  # no points, no rank
    assert fpl.calls == [fake.ENTRY + "event/14/picks/"]
    with pytest.raises(L.LiveError) as err:
        L.picks(fake.TEAM_ID, 13, get=fpl)  # no answer for GW13
    assert fake.TEAM_ID not in str(err.value) and fake.TEAM_ID not in repr(err.value)
    with pytest.raises(L.LiveError):
        L.picks("12ab", 14, get=fpl)
