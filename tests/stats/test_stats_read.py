"""Step 4.4: the reader (step 2's and step 2b's tables with as_of), the no-look-ahead rule and the back-tests, on a
hand-made data folder (fake_stats.py: 4 clubs, GW1 to GW6 played, a double gameweek in GW4, a player who moves).
No test reads the real data/ folder."""

import json

import numpy as np
import pandas as pd
import pytest

import fake_stats as fake
from src.fpl import past
from src.fpl.stats import backtest, source, tables, tune

NO_DECAY = {"half_life": None, "k": 0.0}
WEIGHTS = {"half_life": 4.0, "k": 2.0}


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    return fake.build(tmp_path_factory.mktemp("full") / "data")


def row(src, pid, gw) -> pd.Series:
    r = src.rows[(src.rows["player_id"] == pid) & (src.rows["gameweek"] == gw)]
    assert len(r) == 1
    return r.iloc[0]


# ---------- the reader ----------

def test_seasons_and_this_season(world):
    assert source.seasons(world) == ["2025-26", "2026-27"]
    assert source.this_season(world) == "2026-27"


def test_an_unknown_season_raises(world):
    with pytest.raises(FileNotFoundError, match="2019-20"):
        source.read(None, "2019-20", world)


@pytest.mark.parametrize("season", [fake.THIS, fake.PAST])
def test_a_match_row_joins_its_fixture_score_and_threat(world, season):
    src = source.read(None, season, world)
    r, s = row(src, 41, 1), fake.DRAWS[(41, 2)]  # club 4 plays away at club 3 in fixture 2
    assert (r["club"], r["opponent"], bool(r["home"]), int(r["fixture_id"])) == ("Club 4", "Club 3", False, 2)
    assert (int(r["team_goals"]), int(r["opponent_goals"])) == fake.team_goals(2)[::-1]
    assert r["kickoff_time"] == fake.kickoff(2, season)
    assert r["minutes"] == s["minutes"] and r["xg"] == pytest.approx(s["expected_goals"])
    assert r["threat"] == pytest.approx(s["threat"]) and r["creativity"] == pytest.approx(s["creativity"])
    assert pd.isna(r["defensive_actions"])  # a keeper: the step file counts outfield players only
    assert src.notes["raw_missing"] == 0 and src.notes["minutes_differ"] == 0


def test_defensive_actions_by_position(world):
    src = source.read(None, None, world)
    s = fake.DRAWS[(12, 1)]  # a defender: CBIT
    assert row(src, 12, 1)["defensive_actions"] == s["clearances_blocks_interceptions"] + s["tackles"]
    s = fake.DRAWS[(14, 1)]  # a midfielder: CBIRT
    assert row(src, 14, 1)["defensive_actions"] == (s["clearances_blocks_interceptions"] + s["tackles"]
                                                    + s["recoveries"])


@pytest.mark.parametrize("season", [fake.THIS, fake.PAST])
def test_a_double_gameweek_is_one_row_with_no_single_match(world, season):
    src = source.read(None, season, world)
    r = row(src, 11, 4)
    assert int(r["n_fixtures"]) == 2 and pd.isna(r["fixture_id"]) and pd.isna(r["opponent"])
    assert r["minutes"] == fake.DRAWS[(11, 7)]["minutes"] + fake.DRAWS[(11, 9)]["minutes"]
    assert src.notes["double"] == 12  # 12 players of clubs 1 and 2 (the mover is at club 3 by then)


def test_the_current_club_comes_from_the_newest_player_list_at_as_of(world):
    before = source.read(fake.deadline(2), None, world)  # the list of 27 Aug is not saved yet
    after = source.read(fake.deadline(4), None, world)
    assert row(before, fake.MOVER, 1)["current_club"] == "Club 2"
    assert row(after, fake.MOVER, 1)["current_club"] == "Club 3"
    assert row(after, fake.MOVER, 1)["club"] == "Club 2"  # the match itself stays at his club then
    assert row(after, fake.MOVER, 3)["club"] == "Club 3"


def test_no_player_list_at_as_of_gives_the_club_of_his_newest_match(tmp_path):
    """Real data: the daily lists start on 28 Nov 2026, after GW11's deadline. The current club is then the club of
    his newest match with minutes (it once crashed: an all-empty column was typed as a number)."""
    d = fake.build_this(tmp_path / "data")
    (d / "daily" / "2026-08-14.csv.gz").unlink()  # the first list goes: none is saved before GW2's deadline
    src = source.read(fake.deadline(2), None, d)
    r = row(src, fake.MOVER, 1)
    assert r["current_club"] == ("Club 2" if r["minutes"] > 0 else None)
    assert row(src, 11, 1)["current_club"] == "Club 1"
    assert len(tables.all_tables(src=src, weights=NO_DECAY)["match_stats"]) == len(src.rows)


def test_a_0_minute_row_between_his_two_clubs_keeps_no_club(world):
    """GW6: the mover sits out club 2 v club 3. Step 2 cannot prove his club, and step 4.4 does not guess one."""
    src = source.read(None, None, world)
    r = row(src, fake.MOVER, 6)
    assert r["minutes"] == 0 and pd.isna(r["club"]) and pd.isna(r["fixture_id"])
    assert src.notes["no_fixture"] == 1


def test_as_of_hides_later_gameweeks(world):
    for season, as_of in ((fake.THIS, fake.deadline(4)), (fake.PAST, past.deadline(fake.PAST, 4, world))):
        src = source.read(as_of, season, world)
        assert sorted(src.rows["gameweek"].unique()) == [1, 2, 3]
        src = source.read(as_of - pd.Timedelta(seconds=1), season, world)
        assert sorted(src.rows["gameweek"].unique()) == [1, 2]


def test_a_past_season_reads_like_this_season(world):
    """Both seasons are made from the same matches, in step 1's and step 2b's file formats."""
    a = source.read(None, fake.THIS, world).rows.set_index(["player_id", "gameweek"]).sort_index()
    b = source.read(None, fake.PAST, world).rows.set_index(["player_id", "gameweek"]).sort_index()
    known = a["club"].notna()
    cols = [*source.STATS, *source.RAW, "defensive_actions", "club", "opponent", "position", "team_goals",
            "opponent_goals", "n_fixtures", "current_club"]
    for c in cols:
        x, y = a.loc[known, c], b.loc[known, c]
        if pd.api.types.is_float_dtype(x):
            np.testing.assert_allclose(x.to_numpy(dtype=float), y.to_numpy(dtype=float), err_msg=c)
        else:
            assert list(x.astype("object").where(x.notna(), None)) == list(y.astype("object").where(y.notna(), None)), c


def test_a_past_season_without_defensive_fields(tmp_path):
    d = fake.build_past(tmp_path / "data", defence=False)
    fake.build_this(d)
    src = source.read(None, fake.PAST, d)
    assert not src.notes["fields"]["cbit"] and src.rows["defensive_actions"].isna().all()
    assert tables.club_defence_factor(src=src, weights=NO_DECAY).empty
    assert backtest.defence_grid(src).empty


# ---------- no look-ahead: later matches do not change a stat for an earlier deadline ----------

def _assert_tables_equal(a: dict, b: dict) -> None:
    assert set(a) == set(b)
    for name in a:
        pd.testing.assert_frame_equal(a[name].reset_index(drop=True), b[name].reset_index(drop=True), obj=name)


def test_this_season_later_matches_change_nothing(world, tmp_path):
    cut = fake.build_this(tmp_path / "data", gameweeks=(1, 2, 3))
    as_of = fake.deadline(4)
    full = tables.all_tables(as_of, fake.THIS, world, weights=WEIGHTS)
    less = tables.all_tables(as_of, fake.THIS, cut, weights=WEIGHTS)
    assert len(full["match_stats"]) == 75 and len(full["club_defence_factor"]) == 4
    _assert_tables_equal(full, less)


def test_a_past_season_later_matches_change_nothing(world, tmp_path):
    cut = fake.build_past(tmp_path / "data", upto=3)
    fake.build_this(cut)
    as_of = past.deadline(fake.PAST, 4, world)  # step 2b: 90 minutes before the first kickoff
    full = tables.all_tables(as_of, fake.PAST, world, weights=WEIGHTS)
    less = tables.all_tables(as_of, fake.PAST, cut, weights=WEIGHTS)
    assert len(full["match_stats"]) == 75
    _assert_tables_equal(full, less)


def test_the_full_read_does_differ_from_the_early_read(world):
    """The test above can fail: without as_of, the later matches are in."""
    early = tables.match_stats(fake.deadline(4), None, world)
    late = tables.match_stats(None, None, world)
    assert len(late) > len(early)


# ---------- the back-tests use only what was known at each deadline ----------

def test_next_match_predictions_are_the_average_of_what_each_deadline_knew(world):
    src = source.read(None, None, world)
    pred = backtest.next_match(src, min_earlier=1)
    assert len(pred) > 50
    for gw in range(2, 7):
        seen = tables.match_stats(fake.deadline(gw), None, world)
        seen = seen[(seen["n_fixtures"] == 1) & (seen["minutes"] > 0) & seen["deserved_points"].notna()]
        now = tables.match_stats(fake.deadline(gw + 1), None, world)
        p = pred[pred["gameweek"] == gw].set_index("player_id")
        assert len(p)
        for pid, r in p.iterrows():
            mine = seen[seen["player_id"] == pid]
            assert r["earlier"] == len(mine)
            assert r["pred_real"] == pytest.approx(mine["real_points_no_bonus"].mean())
            assert r["pred_deserved"] == pytest.approx(mine["deserved_points"].mean())
            target = now[(now["player_id"] == pid) & (now["gameweek"] == gw)]
            assert r["target"] == target["real_points_no_bonus"].iloc[0]


def test_next_match_needs_min_earlier_matches(world):
    src = source.read(None, None, world)
    assert backtest.next_match(src, min_earlier=3)["earlier"].min() == 3


def test_next_match_summary_errors(world):
    pred = pd.DataFrame({"season": ["x", "x", "y"], "target": [2.0, 4.0, 0.0], "pred_real": [3.0, 3.0, 1.0],
                         "pred_deserved": [2.0, 2.0, 0.0]})
    s = backtest.next_match_summary(pred).set_index("season")
    assert s.loc["x", "real_rmse"] == pytest.approx(1.0) and s.loc["x", "deserved_rmse"] == pytest.approx(np.sqrt(2))
    assert s.loc["all", "rows"] == 3 and s.loc["all", "real_bias"] == pytest.approx(1 / 3)
    assert s.loc["all", "deserved_mae"] == pytest.approx(2 / 3)


@pytest.mark.parametrize("weights", [NO_DECAY, WEIGHTS])
def test_the_defence_grid_scores_the_factor_each_deadline_knew(world, weights):
    """Recount by hand: for each gameweek, the factors at its deadline (club_defence_factor with as_of) and the league
    rates of the earlier matches predict the actions of each club's opponents."""
    src = source.read(None, None, world)
    grid = backtest.defence_grid(src, half_lives=(weights["half_life"],), ks=(weights["k"],))
    rows = src.rows
    out = rows[(rows["n_fixtures"] == 1) & (rows["minutes"] > 0) & rows["position"].isin(["DEF", "MID", "FWD"])
               & rows["opponent"].notna()]
    errors, plain = [], []
    for gw in range(2, 7):
        before = out[out["gameweek"] < gw]
        rate = {p: before.loc[before["position"] == p, "defensive_actions"].sum()
                / before.loc[before["position"] == p, "minutes"].sum() for p in ("DEF", "MID", "FWD")}
        f = tables.club_defence_factor(fake.deadline(gw), None, world, weights=weights).set_index("club")
        now = out[out["gameweek"] == gw]
        for (club, _), g in now.groupby(["opponent", "fixture_id"]):
            expected = sum(m * rate[p] for m, p in zip(g["minutes"], g["position"]))
            real = g["defensive_actions"].sum()
            factor = f["defensive_actions_forced_factor"].get(club, 1.0)
            errors.append(real - factor * expected)
            plain.append(real - expected)
    grid_row = grid[~grid["no_factor"]].iloc[0]
    assert grid_row["club_matches"] == len(errors)
    assert grid_row["rmse"] == pytest.approx(np.sqrt(np.mean(np.square(errors))))
    assert grid[grid["no_factor"]].iloc[0]["rmse"] == pytest.approx(np.sqrt(np.mean(np.square(plain))))


def test_best_takes_the_lowest_typical_error_and_the_earlier_row_on_a_tie():
    grid = pd.DataFrame({"half_life": [np.nan, 4.0, 8.0, np.nan], "k": [0.0, 2.0, 2.0, np.nan],
                         "no_factor": [False, False, False, True], "rmse": [3.0, 2.0, 2.0, 1.0]})
    b = backtest.best(grid)
    assert (b["half_life"], b["k"]) == (4.0, 2.0)


def test_tune_records_the_weights_and_the_back_test(world, tmp_path):
    path = tmp_path / "weights.json"
    out = tune.run(world, path, today="2026-12-06")
    saved = json.loads(path.read_text())
    assert saved == json.loads(json.dumps(out))
    assert saved["tuning_season"] == fake.PAST and saved["test"]["season"] == fake.THIS
    assert saved["made_on"] == "2026-12-06"
    grid = backtest.defence_grid(source.read(None, fake.PAST, world))
    b = backtest.best(grid)
    assert saved["tuning"]["rmse"] == pytest.approx(b["rmse"], abs=1e-4)
    assert len(saved["results"]) == len(backtest.HALF_LIVES) * len(backtest.KS)
    assert tables.read_weights(path)["k"] == saved["chosen"]["k"]
