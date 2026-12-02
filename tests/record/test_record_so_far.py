"""Step 4.5, chunk 2: this gameweek so far (src/fpl/record/live.py).
Step 4's fake world (fake_record.py: GW4 is a double for club 1 and a blank for club 2) and hand-made FPL live
answers (tests/live/fake_live.py), made from the same results the collector would save."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "live"))

import fake_live  # noqa: E402
import fake_record as fake  # noqa: E402
from src.fpl import live as L  # noqa: E402
from src.fpl import record  # noqa: E402
from src.fpl.load.loader import GW_STATS  # noqa: E402
from src.fpl.record import live as RL  # noqa: E402
from src.fpl.record import rows as R  # noqa: E402
from src.fpl.record import scoreboard  # noqa: E402

GW = 4
NOW = pd.Timestamp("2026-09-05T18:00Z")


def answers(pg: pd.DataFrame, states: dict | None = None, postponed=(), gw: int = GW) -> fake_live.FakeFPL:
    """FPL's live answer for one gameweek (default GW4), made from step 2's results rows (the numbers the collector would save later).
    states: fixture_id -> "not started", "playing", "finished" or "locked" (default: finished). postponed: matches
    FPL's list no longer has (and its players' explain no longer lists)."""
    els = []
    for r in pg[pg["gameweek"] == gw].itertuples(index=False):
        fids = [f for f in fake.club_matches(gw, fake.club(r.player_id)) if f not in postponed]
        els.append(fake_live.element(int(r.player_id), fids, **{c: getattr(r, c) for c in GW_STATS}))
    fx = [fake_live.fixture(fid, gw, h, a, (states or {}).get(fid, "finished"))
          for fid, (g, h, a) in fake.FIXTURES.items() if g == gw and fid not in postponed]
    return fake_live.FakeFPL(fake_live.answers(gw, els, fx))


@pytest.fixture
def world(monkeypatch, tmp_path):
    """main's files for GW1 to GW4, each saved 2 hours before its deadline; results for GW1 to GW4."""
    pg = fake.install(monkeypatch)
    data = tmp_path / "data"
    for gw in range(1, 5):
        fake.write_file(data, fake.projections("main", gw), "main", gw)
    return data, pg, fake.variants_file(tmp_path)


def so_far(world, gw: int = GW, **kw) -> RL.SoFar:
    data, pg, vf = world
    return RL.so_far(L.fetch(gw, get=answers(pg, gw=gw, **kw), now=NOW), data, vf, checker=None)


def official(world, table: str, gw: int = GW) -> pd.DataFrame:
    data, _, vf = world
    t = record.live_record(data, vf, bar_file=data / "no_bar.json", checker=None).tables[table]
    return t[(t["gameweek"] == gw) & (t["variant"] == "main")].reset_index(drop=True)


# ---------- one rule with the official score ----------

@pytest.mark.parametrize("gw, players", [(3, 24), (4, 18)])
def test_the_final_provisional_score_equals_the_official_one(world, gw, players):
    """Every match finished: the same saved results, read live, give step 4.2's own numbers. GW3: 24 players, so the
    top 20 counts. GW4: club 1 plays twice; club 2 has no match and is left out of the error."""
    s = so_far(world, gw)
    for table in ("outcome_bands", "top_end", "captain"):
        pd.testing.assert_frame_equal(s.tables[table], official(world, table, gw))
    ob = official(world, "outcome_bands", gw).set_index("band").loc["all"]
    assert s.errors["rmse"] == {"ours": ob["rmse"], "fpl": ob["rmse_fpl"], "average": ob["rmse_season_average"]}
    assert s.errors["mae"]["ours"] == ob["mae"] and s.players == ob["rows"] == players
    cap, te = official(world, "captain", gw).iloc[0], official(world, "top_end", gw).iloc[0]
    for who in RL.WHO:
        assert s.captain[who] == {"name": cap[f"{who}_name"], "points": cap[f"{who}_points"]}
        assert s.top20[who] == pytest.approx(te[f"{who}_top20"], nan_ok=True)
    assert (gw == 4) == pd.isna(s.top20["ours"])  # GW4 has 18 players: no top 20
    assert s.has_file and s.progress == {"matches": 2, "finished": 2, "locked": 0, "playing": 0, "postponed": 0}


def test_the_score_uses_step_4_and_4_2s_own_functions(world, monkeypatch):
    called = []
    for module, name in ((R, "live_rows"), (scoreboard, "outcome_bands"), (scoreboard, "top_end"),
                         (scoreboard, "captain")):
        real = getattr(module, name)
        monkeypatch.setattr(module, name, lambda *a, _real=real, _name=name, **k: called.append(_name) or _real(*a, **k))
    so_far(world)
    assert sorted(called) == ["captain", "live_rows", "outcome_bands", "top_end"]


def errors_of(world, keep) -> float:
    """The typical error of the official GW4 rows of the players keep() accepts."""
    data, _, vf = world
    e = record.live_record(data, vf, bar_file=data / "no_bar.json", checker=None).tables["errors"]
    e = e[(e["gameweek"] == GW) & (e["variant"] == "main") & e["player_id"].map(keep)]
    return float(np.sqrt(((e["projected"] - e["actual"]) ** 2).mean())), len(e)


# ---------- who counts ----------

def test_a_player_whose_match_has_not_started_is_left_out_not_counted_as_0(world):
    s = so_far(world, states={402: "not started"})  # club 1's second match and club 3's match
    rmse, n = errors_of(world, lambda p: fake.club(p) == 4)  # club 4 plays only 401, which has finished
    assert s.players == n == 6 and s.errors["rmse"]["ours"] == pytest.approx(rmse)
    assert s.progress["finished"] == 1


def test_a_match_still_on_is_left_out(world):
    s = so_far(world, states={401: "playing"})
    rmse, n = errors_of(world, lambda p: fake.club(p) == 3)
    assert s.players == n == 6 and s.errors["rmse"]["ours"] == pytest.approx(rmse)
    assert s.progress["playing"] == 1


def test_a_double_gameweek_counts_only_after_both_matches(world):
    half = so_far(world, states={401: "locked", 402: "not started"})
    assert half.players == 6  # club 4 only: club 1 has played one of its two
    both = so_far(world, states={401: "locked", 402: "finished"})
    assert both.players == 18 and both.progress["locked"] == 1


def test_a_postponed_match_is_named_and_its_players_left_out(world):
    s = so_far(world, postponed={402})
    assert s.progress["postponed"] == 1 and s.progress["matches"] == 1
    # club 3: no match now. Club 1: one match where the file projected two (edge case D2). Only club 4 counts.
    assert s.players == 6


def test_before_the_first_match_finishes_nothing_is_scored(world):
    s = so_far(world, states={401: "playing", 402: "not started"})
    assert s.has_file and s.players == 0 and s.errors == {} and s.progress["finished"] == 0


def test_no_saved_file_says_so(world):
    data, _, _ = world
    for p in (data / "projections" / "main").glob("gw04.*"):
        p.unlink()
    s = so_far(world)
    assert not s.has_file and s.players == 0


def test_nothing_is_written(world):
    data, _, _ = world
    before = sorted(p.relative_to(data) for p in data.rglob("*"))
    so_far(world)
    assert sorted(p.relative_to(data) for p in data.rglob("*")) == before
