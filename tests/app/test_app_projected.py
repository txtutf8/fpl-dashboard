"""Step 4.5.1: the projection under the points (docs/steps/step-4.5.1-projected-under-points.md).
Hand-made live answers (tests/live/fake_live.py), a hand-made team (tests/team/fake_fpl.py: a team ID FPL does not
have) and hand-made saved projection files. No real team ID and no real manager's data."""

import json
import sys
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "live"))

import fake_app as fake  # noqa: E402
import fake_live  # noqa: E402
from app import render as R  # noqa: E402
from app import sources  # noqa: E402
from app import team_view as TV  # noqa: E402
from src.fpl import live as L  # noqa: E402
from src.fpl.record import rows as record_rows  # noqa: E402
from test_app_live import READ, REAL_FETCH  # noqa: E402

# ---------- a hand-made saved projection for the GW14 world (fake_live.py) ----------

# (player_id, fixture_id): xpts. 101 (captain) and 401 play twice (1401 and 1405). 901's match 1406 was postponed
# after the deadline: FPL no longer lists it, so his row drops out. 402 is not in the file. 102 is on the bench.
GW14_ROWS = {(101, 1401): 3.0, (101, 1405): 2.5, (201, 1401): 2.4, (301, 1402): 1.1, (401, 1402): 3.2,
             (401, 1405): 2.9, (501, 1403): 4.0, (701, 1404): 3.3, (901, 1406): 2.0, (202, 1401): 2.0,
             (302, 1402): 1.5, (502, 1403): 1.0, (102, 1401): 1.2, (102, 1405): 1.3, (203, 1401): 0.8,
             (303, 1402): 0.7}
# By hand, the players who count whose every match has finished (or who have no match): 201, 301, 901, 202 and 302.
# Their points: 2 + 1 + 0 + 0 + 0 = 3. Their projection: 2.4 + 1.1 + 0 (no match) + 2.0 + 1.5 = 7.0.
# Not in it: 101 (captain, 1 of 2 finished, 11.0), 401, 501 (playing), 701 (not started), 502 (playing), 402.
DONE = {201, 301, 901, 202, 302}
DONE_POINTS, DONE_PROJECTION = 3, 7.0


def gw14_projection(source=sources.SAVED) -> sources.LiveProjection:
    rows = pd.DataFrame([{"player_id": p, "fixture_id": f, "xpts": x} for (p, f), x in GW14_ROWS.items()])
    if source is None:
        rows = sources.no_projection_rows()
    return sources.LiveProjection(14, source, rows.astype(sources.LIVE_PROJECTION_COLUMNS))


def live_world(chip=None, fixtures=None) -> tuple[L.TeamSoFar, L.Live]:
    fpl = fake_live.team_world(chip=chip)
    if fixtures is not None:
        fpl.answers[f"fixtures/?event={fake_live.WORLD_GW}"] = fixtures
    picks, played = L.picks(fake_live.TEAM_ID, 14, get=fpl)
    now = REAL_FETCH(14, get=fpl, now=READ)
    return L.team_so_far(picks, played, now), now


def projected(chip=None, source=sources.SAVED, fixtures=None) -> tuple[TV.Projected, L.TeamSoFar]:
    s, now = live_world(chip, fixtures)
    return TV.projected(s, now.matches, gw14_projection(source)), s


def table(p: TV.Projected, s: L.TeamSoFar) -> pd.DataFrame:
    rows = pd.DataFrame({"player_id": fake_live.STARTING + fake_live.BENCH})
    return TV.with_live(rows, s, p).set_index("player_id")


ALL_FINISHED = [{**f, "started": True, "finished_provisional": True} for f in fake_live.FIXTURES]


# ---------- each player: the projection under his points ----------

def test_the_projection_shows_under_each_players_points():
    p, s = projected()
    r = table(p, s)
    assert (r.loc[201, "live_pts"], r.loc[201, "live_note"], r.loc[201, "live_proj_note"]) == (2.0, "finished",
                                                                                                "proj 2.4")
    assert r.loc[201, "live_proj"] == pytest.approx(2.4)
    assert (r.loc[501, "live_note"], r.loc[501, "live_proj_note"]) == ("playing", "proj 4.0")  # not finished: shown
    assert (r.loc[701, "live_note"], r.loc[701, "live_proj_note"]) == ("not started", "proj 3.3")


def test_the_captain_doubles_and_a_double_gameweek_adds_both_matches():
    p, s = projected()
    r = table(p, s)
    assert r.loc[101, "live_note"] == "×2 · 1 of 2 finished"  # step 4.5's note stays
    assert r.loc[101, "live_proj"] == pytest.approx((3.0 + 2.5) * 2) and r.loc[101, "live_proj_note"] == "proj 11.0"
    assert r.loc[401, "live_proj"] == pytest.approx(3.2 + 2.9)  # not the captain: his own sum
    p3, s3 = projected("3xc")
    assert table(p3, s3).loc[101, "live_proj_note"] == "proj 16.5"  # Triple Captain: x3, as the points


def test_a_bench_player_shows_his_own_projection():
    p, s = projected()
    r = table(p, s)
    assert r.loc[102, "live_note"] == "1 of 2 finished · not added"
    assert r.loc[102, "live_proj"] == pytest.approx(1.2 + 1.3) and r.loc[102, "live_proj_note"] == "proj 2.5"


def test_no_match_shows_no_projection_also_when_the_file_had_his_postponed_match():
    p, s = projected()
    r = table(p, s)
    assert (r.loc[901, "live_note"], r.loc[901, "live_proj_note"]) == ("no match", "")
    assert np.isnan(r.loc[901, "live_proj"])


def test_a_player_missing_from_the_file_and_no_file_show_a_dash():
    p, s = projected()
    assert table(p, s).loc[402, "live_proj_note"] == "proj –"
    p, s = projected(source=None)
    r = table(p, s)
    assert set(r.loc[r["live_note"] != "no match", "live_proj_note"]) == {"proj –"}
    assert r.loc[901, "live_proj_note"] == ""


def test_a_rebuilt_file_is_marked_rebuilt():
    p, s = projected(source=sources.REBUILT)
    r = table(p, s)
    assert r.loc[201, "live_proj_note"] == "proj 2.4 · rebuilt" and r.loc[101, "live_proj_note"] == "proj 11.0 · rebuilt"
    assert TV.live_line(s, p=p).startswith(
        "GW14 so far: 30 points (provisional), 5 of 11 players' matches finished. The 5 finished players: 3 points, "
        "projection 7.0 (rebuilt file).")


def test_without_a_projection_the_table_is_step_4_5s():
    s, _ = live_world()
    rows = pd.DataFrame({"player_id": fake_live.STARTING + fake_live.BENCH})
    assert "live_proj_note" not in TV.with_live(rows, s) and "live_pts" in TV.with_live(rows, s)


# ---------- the line: the two totals use the same finished players ----------

def test_the_lines_two_totals_use_the_same_finished_players():
    p, s = projected()
    rows = s.rows.set_index("player_id")
    proj = p.rows.set_index("player_id")["proj"]
    done = set(rows.index[rows["counts"] & rows["state"].isin([L.FINISHED, L.NO_MATCH])])
    assert done == DONE and p.done == s.done == len(done)  # the same players as step 4.5's "5 of 11"
    assert p.points == rows.loc[sorted(done), "counted_points"].sum() == DONE_POINTS
    assert p.total == pytest.approx(proj.loc[sorted(done)].fillna(0).sum()) and p.total == pytest.approx(DONE_PROJECTION)
    assert TV.live_line(s, p=p) == (
        "GW14 so far: 30 points (provisional), 5 of 11 players' matches finished. The 5 finished players: 3 points, "
        "projection 7.0. Bench: 3 points, not added: FPL makes automatic substitutions only at the end. Read from FPL "
        "at 16:40 UTC.")


def test_when_every_match_has_finished_the_line_compares_its_own_total():
    p, s = projected(fixtures=ALL_FINISHED)
    assert (s.done, s.players, s.points) == (11, 11, 30) and (p.done, p.points) == (11, 30)
    # 101: 11.0, 201: 2.4, 301: 1.1, 401: 6.1, 501: 4.0, 701: 3.3, 901: no match, 202: 2.0, 302: 1.5, 402: not in the
    # file (0), 502: 1.0. The bench (102, 203, 303, 403) is not added, as its points.
    assert p.total == pytest.approx(32.4)
    assert TV.live_line(s, p=p).startswith("GW14 so far: 30 points (provisional), 11 of 11 players' matches finished. "
                                           "Their projection: 32.4. Bench: ")


def test_bench_boost_adds_the_bench_on_both_sides():
    p, s = projected("bboost")
    assert (s.done, s.players) == (7, 15) and p.done == 7 and p.points == 3
    assert p.total == pytest.approx(DONE_PROJECTION + 0.8 + 0.7)  # 203 and 303 finished; 102 and 403 play on
    assert "7 of 15 players' matches finished. The 7 finished players: 3 points, projection 8.5." in \
        TV.live_line(s, p=p)


def test_the_line_before_a_match_ends_without_a_file_and_when_the_file_fails():
    not_started = [{**f, "started": False, "finished_provisional": False, "finished": False}
                   for f in fake_live.FIXTURES]
    p, s = projected(fixtures=not_started)
    assert (s.done, p.played) == (1, 0)  # only 901 (no match) is "finished": nothing to compare yet
    assert TV.live_line(s, p=p).startswith("GW14 so far: 30 points (provisional), 1 of 11 players' matches finished. "
                                           "Bench: ")
    p, s = projected(source=None)
    assert ("5 of 11 players' matches finished. No projection was saved before the GW14 deadline. Bench: "
            in TV.live_line(s, p=p))
    s, now = live_world()
    failed = sources.LiveProjection(14, None, sources.no_projection_rows(), failed=True)
    p = TV.projected(s, now.matches, failed)
    assert "finished. The saved projection did not load. Bench: " in TV.live_line(s, p=p)
    assert set(p.rows.loc[p.rows["note"] != "", "note"]) == {"proj –"}


def test_a_free_hit_line_uses_the_free_hit_squad():
    p, s = projected()
    assert TV.live_line(s, True, p).startswith("GW14 so far: 30 points (provisional, your Free Hit squad), 5 of 11 "
                                               "players' matches finished. The 5 finished players: 3 points")


# ---------- the table: muted, no good or bad colour ----------

def test_the_table_shows_proj_muted_under_the_note():
    p, s = projected()
    rows = table(p, s).reset_index().assign(
        starting=lambda d: d["player_id"].isin(fake_live.STARTING), role="", name="P", position="MID", club="",
        hidden=False, flag="Available", news="", price=5.0, price_mark="", selling_price=5.0, buy_price=5.0,
        bought=None, next_pts=1.0, next_range="", to_gw38=10.0)
    rows.loc[rows["player_id"] == 101, "role"] = "C"
    html = R.team_table(rows[rows["starting"]], 15, 14)
    assert "<b>16</b><span class='sub'>×2 · 1 of 2 finished</span><span class='sub'>proj 11.0</span>" in html
    assert "<span class='sub'>no match</span></td>" in html  # 901: no projection line
    assert "good" not in html and "bad" not in html  # above or below the projection is a miss, not a win
    card = R.team_squad(rows, 15, "Your team at the GW14 deadline.", "", "", "line", 14)
    assert "proj: our projection for GW14, saved before its deadline, with the same multiplier as the points" in card


# ---------- the file: the one the Track record scores (step 4's rule) ----------

LIVE_COMMIT = "c" * 40
GW = 3  # step 2's fake season (fake_app.saved_data): results of GW1 and GW2 saved; GW3's deadline 15 Aug 10:00 UTC


def write_projection(folder: Path, gw: int, meta: dict) -> None:
    """A hand-made file with rows for this gameweek and the next (only this gameweek's rows count)."""
    folder.mkdir(parents=True, exist_ok=True)
    rows = [{"variant": "main", "player_id": pid, "made_for_gameweek": gw, "target_gameweek": t, "fixture_id": 100 * t,
             "xpts": x + t} for pid, x in ((11, 1.0), (21, 2.0)) for t in (gw, gw + 1)]
    pd.DataFrame(rows).to_csv(folder / f"gw{gw:02d}.csv.gz", index=False, compression="gzip")
    (folder / f"gw{gw:02d}.meta.json").write_text(json.dumps(meta))


@pytest.fixture
def data(tmp_path):
    return fake.saved_data(tmp_path / "data", projections=())


def variants(tmp_path) -> Path:
    path = tmp_path / "variants.json"
    path.write_text(json.dumps({"variants": [{"name": "main", "role": "main", "active": True, "start_gameweek": 1}]}))
    return path


def rebuilt_meta(as_of="2026-08-15T10:00:00Z", code=LIVE_COMMIT) -> dict:
    return {"variant": "main", "gameweek": GW, "rebuilt": True, "as_of": as_of, "code_version": code,
            "data_age_hours": 15.0}


def test_the_saved_file_saved_before_the_deadline(data, tmp_path):
    write_projection(data / "projections" / "main", GW, {"saved_at": "2026-08-15T08:00:00Z"})
    p = sources.live_projection(GW, data, variants(tmp_path))
    assert p.source == sources.SAVED == record_rows.SAVED and not p.failed
    assert p.rows.to_dict("records") == [{"player_id": 11, "fixture_id": 300, "xpts": 4.0},
                                         {"player_id": 21, "fixture_id": 300, "xpts": 5.0}]  # GW3's rows only


def test_no_file_gives_no_projection(data, tmp_path):
    p = sources.live_projection(GW, data, variants(tmp_path))
    assert p.source is None and p.rows.empty and list(p.rows) == list(sources.LIVE_PROJECTION_COLUMNS)


def test_a_rebuilt_file_counts_only_without_a_saved_file_and_when_it_meets_rule_5(data, tmp_path):
    vf = variants(tmp_path)
    write_projection(data / "rebuilt" / "main", GW, rebuilt_meta())
    p = sources.live_projection(GW, data, vf, checker=lambda deadline: LIVE_COMMIT)
    assert p.source == sources.REBUILT == record_rows.REBUILT and len(p.rows) == 2
    assert sources.live_projection(GW, data, vf, checker=None).source == sources.REBUILT  # no git history: meta counts
    assert sources.live_projection(GW, data, vf, checker=lambda deadline: "d" * 40).source is None  # other code
    write_projection(data / "rebuilt" / "main", GW, rebuilt_meta(as_of="2026-08-16T10:00:00Z"))
    assert sources.live_projection(GW, data, vf, checker=None).source is None  # as_of is not the deadline


def test_a_file_saved_after_the_deadline_counts_not_and_blocks_a_rebuilt_file(data, tmp_path):
    """Step 4's rule: the Track record does not score it, and a rebuilt file never replaces a saved file."""
    write_projection(data / "projections" / "main", GW, {"saved_at": "2026-08-15T10:30:00Z"})
    write_projection(data / "rebuilt" / "main", GW, rebuilt_meta())
    assert sources.live_projection(GW, data, variants(tmp_path), checker=None).source is None


def test_the_key_changes_with_a_new_file(data, tmp_path):
    vf = variants(tmp_path)
    before = sources.live_projection_key(GW, data, vf)
    write_projection(data / "rebuilt" / "main", GW, rebuilt_meta())
    assert sources.live_projection_key(GW, data, vf) != before


# ---------- the whole page (step 4.5's live page, tests/app/test_app_live.py) ----------

from test_app_live import live_page  # noqa: E402,F401  (the fixture)
from test_app_page import page, run, tap, texts  # noqa: E402,F401
from test_app_team import page_dump, team_page, with_secret  # noqa: E402,F401

# The page world (tests/team/fake_fpl.py, captain 31) during GW12 (test_app_live.py): 11, 12 and 21 finished (1201),
# 31 and 41 play on (1202), 901-906 have no match; the bench: 22 finished, 32 plays on, 907 and 908 no match.
GW12_ROWS = {(11, 1201): 3.5, (12, 1201): 2.0, (21, 1201): 4.4, (22, 1201): 1.6, (31, 1202): 5.0, (41, 1202): 6.0,
             (32, 1202): 1.0}
# The 9 finished players (11, 12, 21 and 901-906): points 6 + 1 + 3 = 10, projection 3.5 + 2.0 + 4.4 = 9.9.


@pytest.fixture
def projection_page(live_page, monkeypatch):
    world = {"projection": sources.LiveProjection(12, sources.SAVED, pd.DataFrame(
        [{"player_id": p, "fixture_id": f, "xpts": x} for (p, f), x in GW12_ROWS.items()]))}

    def load(gameweek, *a, **k):
        if isinstance(world["projection"], Exception):
            raise world["projection"]
        return world["projection"]

    monkeypatch.setattr(sources, "live_projection", load)
    return world


def test_the_page_shows_the_projection_under_the_points_and_never_the_id(projection_page):
    at = run(with_secret())
    page_text = texts(at)
    for text in (escape("GW12 so far: 26 points (provisional), 9 of 11 players' matches finished. The 9 finished "
                        "players: 10 points, projection 9.9. Bench: 2 points"),
                 "<span class='sub'>×2 · playing</span><span class='sub'>proj 10.0</span>",  # captain 31: 5.0 x 2
                 "<span class='sub'>finished · not added</span><span class='sub'>proj 1.6</span>",  # bench 22
                 "proj: our projection for GW12, saved before its deadline"):
        assert text in page_text, text
    assert fake_live.TEAM_ID not in page_dump(at) and not at.exception


def test_a_file_that_does_not_load_says_so_and_the_rest_works(projection_page):
    projection_page["projection"] = OSError("broken file")
    at = run(with_secret())
    page_text = texts(at)
    assert "9 of 11 players&#x27; matches finished. The saved projection did not load. Bench: " in page_text
    assert "broken file" not in page_text and "<span class='sub'>proj –</span>" in page_text
    assert "Starting 11" in page_text
    record = texts(tap(at, "record"))  # step 11.1c: Record lean; its first row is this gameweek so far
    for text in ("GW12 so far", "provisional", "How far off"):
        assert text in record, text
    assert not at.exception
