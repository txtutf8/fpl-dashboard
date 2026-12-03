"""Step 6a.1: the save job's part for the model team (save.py calls src/fpl/optimizer/team.py).
The fake world of the save tests (4 clubs, 20 players): a 15-player squad with 3 per club cannot be made in it. The
decisions themselves are tested in tests/optimizer/test_optimizer_team.py, on a world that can make one; here only the
job's plumbing: the same inputs and model clock, the window, a failure and a refused refresh."""

import json

import pandas as pd
import pytest

import fake_points as fake
from src.fpl import sanity, version
from src.fpl.model.points import engine, save
from src.fpl.optimizer import team as T

DL = fake.deadline(3)


def at(hours_before: float):
    return (DL - pd.Timedelta(hours=hours_before)).to_pydatetime()


def players(saved_hours_before: float = 5, drop: tuple = ()) -> pd.DataFrame:
    plist = fake.player_list(DL - pd.Timedelta(hours=saved_hours_before))
    hit = plist["player_id"] == 15
    plist.loc[hit, ["status", "news"]] = ["d", "Knock - 75% chance of playing"]
    plist["chance_next"] = plist["chance_next"].mask(hit, 75)
    return plist[~plist["player_id"].isin(drop)].reset_index(drop=True)


def run(monkeypatch, tmp_path, hours_before, plist=None, **opt):
    fake.install(monkeypatch, players=players() if plist is None else plist)
    monkeypatch.setattr(sanity, "CLUBS", len(fake.CLUBS))
    now = at(hours_before)
    return save.run(now=now, data_dir=tmp_path / "data", variants_file=fake.variants_file(tmp_path),
                    clock=lambda: now, make_inputs=lambda a, d: engine.live_inputs(now, d),
                    optimizer_file=fake.optimizer_file(tmp_path, **opt))


@pytest.fixture
def captured(monkeypatch):
    """Replace the teams' decisions with a recorder: what the save job hands to team.run."""
    calls = []

    def record(plans, world, data_dir, meta, clock):
        calls.append({"plans": dict(plans), "world": world, "meta": dict(meta)})
        return [f"Model team ({t}): recorded" for t, w in plans.items() if w in ("save", "refresh")]

    monkeypatch.setattr(save.model_team, "run", record)
    return calls


def test_the_teams_get_mains_inputs_and_the_model_clock(monkeypatch, tmp_path, captured):
    run(monkeypatch, tmp_path, 10)
    (call,) = captured
    assert call["plans"] == {t: "save" for t in T.TEAMS}
    w = call["world"]
    assert w.gameweek == 3 and w.deadline == DL and w.variant == "main"
    assert len(w.players) == len(players()) and len(w.rows)  # the run's own inputs, not a second model run
    assert call["meta"] == {"code_version": version.code_version(), "model_clock": "2026-08-28T07:30:00Z"}


def test_the_window_is_the_projections_window(monkeypatch, tmp_path, captured):
    lines = run(monkeypatch, tmp_path, 30)  # more than 24 hours before: nothing
    assert captured[0]["plans"] == {t: "wait" for t in T.TEAMS} and captured[0]["world"] is None
    for team in T.TEAMS:  # a decision exists for each team: kept until the last 3 hours, then refreshed
        path = T.file_path(team, 3, tmp_path / "data")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}")
    run(monkeypatch, tmp_path, 8)
    assert captured[1]["plans"] == {t: "keep" for t in T.TEAMS}
    run(monkeypatch, tmp_path, 1)
    assert captured[2]["plans"] == {t: "refresh" for t in T.TEAMS} and captured[2]["world"] is not None
    assert any("more than 24 hours" in x for x in lines)


def test_a_team_that_starts_later_saves_nothing(monkeypatch, tmp_path):
    lines = run(monkeypatch, tmp_path, 10, start_gameweek=4)
    assert not (tmp_path / "data" / T.FOLDER).exists()
    assert sum("starts later" in x for x in lines) == 3 and not any(x.startswith("PROBLEM") for x in lines)
    assert save.file_paths("main", 3, tmp_path / "data")[0].exists()  # the projections are saved as before


def test_a_failed_decision_is_a_problem_and_the_projections_are_still_saved(monkeypatch, tmp_path):
    """The fake world cannot make a valid squad (4 clubs, 3 per club): each team says why, in a PROBLEM line."""
    lines = run(monkeypatch, tmp_path, 10)
    problems = [x for x in lines if x.startswith("PROBLEM: model team")]
    assert len(problems) == 3 and "no valid £100m squad" in problems[0]
    assert save.file_paths("main", 3, tmp_path / "data")[0].exists()
    assert not (tmp_path / "data" / T.FOLDER).exists()


def test_unreadable_settings_save_no_decision(monkeypatch, tmp_path):
    lines = run(monkeypatch, tmp_path, 10, min_share=2.0)
    assert any(x.startswith("PROBLEM: model team: the optimizer's settings cannot be read") for x in lines)
    assert save.file_paths("main", 3, tmp_path / "data")[0].exists()


def test_a_refused_refresh_of_main_holds_the_decisions(monkeypatch, tmp_path):
    """Step 5b's sanity rule refuses main's refresh: the teams keep their saved decisions (the same data)."""
    run(monkeypatch, tmp_path, 10, start_gameweek=4)  # main's first save; no team file
    saved = {}
    for team in T.TEAMS:
        path = T.file_path(team, 3, tmp_path / "data")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"team": team}))
        saved[team] = path.read_bytes()
    lines = run(monkeypatch, tmp_path, 1, plist=players(drop=(14, 25)))  # 10% fewer players: refused
    assert any(x.startswith("PROBLEM: main: the refresh fails the sanity check") for x in lines)
    assert sum("main's refresh failed the sanity check, so the saved decision stays" in x for x in lines) == 3
    assert {t: T.file_path(t, 3, tmp_path / "data").read_bytes() for t in T.TEAMS} == saved
