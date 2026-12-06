"""Step 6a.2: the save job with a model team for each challenger (save.py calls team.run_challengers).
The step file is docs/steps/step-6a.2-model-team-per-variant.md. The whole save job runs on step 6a's engine world
(fake_save_world.py), which can make a squad. Hand-made challengers only: config/variants.json is not touched, and no
real team ID or manager's data is used.

golden_main_teams/: main's three teams' files and the job's report lines in fake_save_world.season(), written by the
code before step 6a.2 (commit 0161792, 6 Dec 2026). With only main active the job must write the same bytes."""

import json
import re
from pathlib import Path

import pandas as pd
import pytest

import fake_save_world as W
from src.fpl.model.points import save
from src.fpl.optimizer import team as T

GOLDEN = Path(__file__).resolve().parent / "golden_main_teams"
C1, C2 = T.challenger_team("c1"), T.challenger_team("c2")


@pytest.fixture
def world(monkeypatch, tmp_path):
    state = W.install(monkeypatch, chips=W.ENDING)
    state["data"] = tmp_path / "data"
    state["optimizer"] = W.optimizer_file(tmp_path)
    return state


def go(state, gameweek, hours, variants) -> list[str]:
    return W.run(state, state["data"], gameweek, hours, variants, state["optimizer"])


def files(data: Path, teams=T.TEAMS) -> dict[str, bytes]:
    return {f"{t}/{p.name}": p.read_bytes() for t in teams for p in sorted((data / T.FOLDER / t).glob("gw*.json"))}


def golden() -> dict[str, bytes]:
    return {f"{p.parent.name}/{p.name}": p.read_bytes() for p in sorted(GOLDEN.glob("*/gw*.json"))}


def plain(lines: list[str]) -> list[str]:
    return [re.sub(r"decided in \d+ s", "decided in N s", x) for x in lines]


# ---------- main alone: the same files as before ----------

def test_with_only_main_active_the_job_writes_the_same_files_as_before(world, tmp_path):
    """Today's config (main only): main's three teams' files are byte for byte the files of the code before step 6a.2,
    over three deadlines (first squads, a move, two chips, a refresh), and the report lines are the same."""
    lines = W.season(world, world["data"], W.variants_file(tmp_path), world["optimizer"])
    assert files(world["data"]) == golden() and len(golden()) == 9
    assert plain(lines) == (GOLDEN / "report.txt").read_text(encoding="utf-8").splitlines()
    assert T.challenger_folders(world["data"]) == []


def test_a_challenger_does_not_change_mains_files(world, tmp_path):
    """The same season with two challengers: main's three teams still write the same bytes."""
    v = W.variants_file(tmp_path, W.challenger("c1", start=14), W.challenger("c2", start=13, assists_per_goal=0.7))
    W.season(world, world["data"], v, world["optimizer"])
    assert files(world["data"]) == golden()
    assert T.challenger_folders(world["data"]) == [C1, C2]


# ---------- a challenger's team ----------

def test_the_team_starts_at_its_variants_start_from_mains_state(world, tmp_path):
    v = W.variants_file(tmp_path, W.challenger("c1", start=14))
    lines = go(world, 13, 2, v)
    assert "Model team (model-c1): starts later (the start_gameweek of c1 in config/variants.json). Nothing to " \
           "save." in lines and not (world["data"] / T.FOLDER / C1).exists()
    lines = go(world, 14, 2, v)
    said = next(x for x in lines if x.startswith("Model team (model-c1): saved model_team/model-c1/gw14.json"))
    assert "started from main's GW13 state; on c1's projections; decided in" in said
    d = json.loads(T.file_path(C1, 14, world["data"]).read_text())
    main13 = json.loads(T.file_path(T.MODEL, 13, world["data"]).read_text())
    assert d["variant"] == "c1" and d["team"] == C1 and d["start_gameweek"] == 14 and d["state_from"] == 13
    assert d["start_from"] == {"team": T.MODEL, "gameweek": 13, "chips_played": [[main13["chip"], 13]]}
    assert (d["code_version"], d["model_clock"], d["saved_at"]) == (W.CODE, "2026-12-12T09:00:00Z",
                                                                    "2026-12-12T09:00:00Z")


def test_the_team_decides_on_its_variants_own_projections(world, tmp_path):
    """Each squad player's points in c1's file are c1's saved projections for the gameweek, not main's."""
    v = W.variants_file(tmp_path, W.challenger("c1", start=13, player_goals_per_goal=1.3))
    go(world, 13, 2, v)
    d = json.loads(T.file_path(C1, 13, world["data"]).read_text())
    proj = {name: pd.read_csv(save.file_paths(name, 13, world["data"])[0]) for name in ("main", "c1")}
    per = {name: t[t["target_gameweek"] == 13].groupby("player_id")["xpts"].sum() for name, t in proj.items()}
    pts = {int(p["player_id"]): p["points"] for p in d["squad"]}
    assert all(pts[p] == pytest.approx(per["c1"].get(p, 0.0), abs=1e-4) for p in pts)
    assert any(abs(pts[p] - per["main"].get(p, 0.0)) > 0.01 for p in pts)


def test_refreshed_in_the_window_and_frozen_after_the_deadline(world, tmp_path):
    v = W.variants_file(tmp_path, W.challenger("c1", start=13))
    go(world, 13, 5, v)
    first = T.file_path(C1, 13, world["data"]).read_bytes()
    assert "Model team (model-c1): a decision exists. It is refreshed in the last 3 hours." in go(world, 13, 4, v)
    assert T.file_path(C1, 13, world["data"]).read_bytes() == first
    W.fresh_list(world, 13, 1)
    lines = go(world, 13, 1, v)
    assert any(x.startswith("Model team (model-c1): refreshed model_team/model-c1/gw13.json") for x in lines)
    refreshed = T.file_path(C1, 13, world["data"]).read_bytes()
    assert json.loads(refreshed)["saved_at"] == "2026-12-05T10:00:00Z"
    go(world, 13, -1 / 60, v)  # one minute after the deadline: GW14's window has not opened
    assert T.file_path(C1, 13, world["data"]).read_bytes() == refreshed
    assert not T.file_path(C1, 14, world["data"]).exists()


def test_a_missed_deadline_adds_a_free_transfer(world, tmp_path):
    v = W.variants_file(tmp_path, W.challenger("c1", start=13))
    go(world, 13, 2, v)
    go(world, 15, 2, v)  # no run in GW14's window
    d = json.loads(T.file_path(C1, 15, world["data"]).read_text())
    assert d["missed"] == [14] and d["state_from"] == 13 and d["free_transfers"] == 2  # a first squad: 1, then 2


def test_an_inactive_variants_team_stops_and_keeps_its_files(world, tmp_path):
    go(world, 13, 2, W.variants_file(tmp_path, W.challenger("c1", start=13)))
    kept = files(world["data"], [C1])
    lines = go(world, 14, 2, W.variants_file(tmp_path, W.challenger("c1", start=13, active=False)))
    assert "Model team (model-c1): c1 is not an active challenger. The team stopped; its files stay." in lines
    assert files(world["data"], [C1]) == kept and not T.file_path(C1, 14, world["data"]).exists()
    assert T.file_path(T.MODEL, 14, world["data"]).exists()  # main goes on


def test_a_promoted_challenger_stops_and_mains_teams_go_on(world, tmp_path):
    """The challenger becomes main (its role changes): its own team stops; main's three teams continue from their
    own state."""
    go(world, 13, 2, W.variants_file(tmp_path, W.challenger("c1", start=13)))
    promoted = {**W.challenger("c1", start=13), "role": "main"}
    path = tmp_path / "promoted.json"
    path.write_text(json.dumps({"variants": [{**W.main_entry(), "active": False}, promoted]}))
    lines = go(world, 14, 2, path)
    assert "Model team (model-c1): c1 is not an active challenger. The team stopped; its files stay." in lines
    d = json.loads(T.file_path(T.MODEL, 14, world["data"]).read_text())
    assert d["variant"] == "c1" and d["state_from"] == 13 and not T.file_path(C1, 14, world["data"]).exists()


# ---------- the sanity rule, per variant (R2) ----------

def refuse(monkeypatch, variant: str):
    """Step 5b's sanity rule refuses one variant's refresh (the others pass)."""
    real = save.refresh_problems

    def check(table, players, csv_path, now):
        found, notes = real(table, players, csv_path, now)
        return (found + ["made-up problem"] if Path(csv_path).parent.name == variant else found), notes

    monkeypatch.setattr(save, "refresh_problems", check)


def test_a_refused_refresh_of_the_challenger_holds_only_its_team(world, tmp_path, monkeypatch):
    v = W.variants_file(tmp_path, W.challenger("c1", start=13))
    go(world, 13, 5, v)
    kept = files(world["data"], [C1])
    W.fresh_list(world, 13, 1)
    refuse(monkeypatch, "c1")
    lines = go(world, 13, 1, v)
    assert any(x.startswith("PROBLEM: c1: the refresh fails the sanity check") for x in lines)
    assert "Model team (model-c1): c1's refresh failed the sanity check, so the saved decision stays." in lines
    assert files(world["data"], [C1]) == kept
    assert all(any(x.startswith(f"Model team ({t}): refreshed") for x in lines) for t in T.TEAMS)


def test_a_refused_refresh_of_main_holds_mains_teams_only(world, tmp_path, monkeypatch):
    v = W.variants_file(tmp_path, W.challenger("c1", start=13))
    go(world, 13, 5, v)
    kept = files(world["data"])
    W.fresh_list(world, 13, 1)
    refuse(monkeypatch, "main")
    lines = go(world, 13, 1, v)
    assert sum("main's refresh failed the sanity check, so the saved decision stays" in x for x in lines) == 3
    assert files(world["data"]) == kept
    assert any(x.startswith("Model team (model-c1): refreshed") for x in lines)


# ---------- the inputs ----------

def test_every_challengers_world_has_mains_inputs_and_its_own_settings(world, tmp_path, monkeypatch):
    """One model run: each challenger's world holds the same player list and rows as main's, its own engine settings,
    and the run's model clock and code version. Two challengers that start together start from the same state."""
    seen = {}
    real = T.run_challengers

    def record(plans, worlds, data_dir, meta, clock):
        seen.update(plans=dict(plans), worlds=dict(worlds), meta=dict(meta))
        return real(plans, worlds, data_dir, meta, clock)

    monkeypatch.setattr(save.model_team, "run_challengers", record)
    v = W.variants_file(tmp_path, W.challenger("c1", start=14), W.challenger("c2", start=14, assists_per_goal=0.7))
    go(world, 13, 2, v)
    go(world, 14, 2, v)
    assert seen["plans"] == {C1: "save", C2: "save"}
    assert seen["meta"] == {"code_version": W.CODE, "model_clock": "2026-12-12T09:00:00Z"}
    a, b = seen["worlds"][C1], seen["worlds"][C2]
    assert a.players is b.players and a.rows is b.rows and (a.variant, b.variant) == ("c1", "c2")
    assert a.engine_settings.assists_per_goal == 0.85 and b.engine_settings.assists_per_goal == 0.7
    main13 = json.loads(T.file_path(T.MODEL, 13, world["data"]).read_text())
    assert {int(p["player_id"]) for p in main13["squad"]} <= set(a.info)  # every player of main's team is there
    d1, d2 = (json.loads(T.file_path(t, 14, world["data"]).read_text()) for t in (C1, C2))
    assert d1["start_from"] == d2["start_from"] and d1["state_from"] == d2["state_from"] == 13


def test_outside_the_window_the_challengers_lines_come_with_mains(world, tmp_path):
    lines = go(world, 13, 30, W.variants_file(tmp_path, W.challenger("c1", start=13)))
    assert lines[-1] == "Model team (model-c1): more than 24 hours to go. Nothing to save."
