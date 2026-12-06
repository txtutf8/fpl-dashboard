"""Step 6a.2: a model team for each challenger (src/fpl/optimizer/team.py: run_challengers, start_state, coverage).
The step file is docs/steps/step-6a.2-model-team-per-variant.md. Hand-made worlds only (fake_team.py,
fake_optimizer.py): no real team ID and no real manager's data. The hand-made challenger "c1" is main's engine with
one changed setting; config/variants.json is not touched."""

import json
from dataclasses import replace

import pandas as pd
import pytest

import fake_optimizer as fake
import fake_team as F
from src.fpl.model.points import engine
from src.fpl.optimizer import chips as C
from src.fpl.optimizer import team as T

C1, C2 = T.challenger_team("c1"), T.challenger_team("c2")
# c1's engine: a goal is worth more to a player (player_goals_per_goal 1.3, main 0.96): its numbers differ from main's.
C1_SETTINGS = replace(engine.SETTINGS, player_goals_per_goal=1.3)


def ids(d: dict) -> list[int]:
    return sorted(int(p["player_id"]) for p in d["squad"])


def world(gameweek: int = 14, engine_settings=engine.SETTINGS, variant: str = "main", chips: bool = True,
          **kw) -> T.World:
    """The model team's world at one deadline (fake_team.world) on one variant's engine settings."""
    w = F.world(gameweek, chips=F.chip_windows() if chips else None, **kw)
    return T.World(w.gameweek, w.deadline, w.players, w.rows, engine_settings, w.settings, variant, w.chip_windows)


def saved(data, team: str, gameweek: int, d: dict, hours: float = 1) -> dict:
    """Write a decision as the save job does, `hours` before its deadline."""
    dl = F.DEADLINES[gameweek]
    assert T.write({**d, "code_version": "x", "model_clock": "y"}, T.file_path(team, gameweek, data), dl,
                   lambda: dl - pd.Timedelta(hours=hours))
    return json.loads(T.file_path(team, gameweek, data).read_text())


def main_at_13(data, **state) -> dict:
    """Main's model team at GW13: the world squad with this state (default: bank £0.5m, 1 free transfer), decided."""
    return saved(data, T.MODEL, 13, T.decide(T.MODEL, F.state(**state), world(13)))


def challengers(data, plans: dict, gameweek: int = 14, hours: float = 2, worlds: dict | None = None) -> list[str]:
    """The save job's step for challengers' teams at one deadline, `hours` before it."""
    dl = F.DEADLINES[gameweek]
    worlds = worlds or {t: world(gameweek, C1_SETTINGS, T.variant_of(t)) for t, w in plans.items()
                        if w in ("save", "refresh")}
    return T.run_challengers(plans, worlds, data, {"code_version": "x", "model_clock": "y"},
                             lambda: dl - pd.Timedelta(hours=hours))


def read(data, team: str, gameweek: int) -> dict:
    return json.loads(T.file_path(team, gameweek, data).read_text())


# ---------- names ----------

def test_a_challengers_team_is_named_after_its_variant():
    assert C1 == "model-c1" and T.is_challenger(C1) and T.variant_of(C1) == "c1" and T.kind(C1) == T.MODEL
    assert T.team_name(C1) == "Challenger c1" and T.team_name(T.FPL) == "FPL's numbers"
    for team in T.TEAMS:  # main's three teams keep their names and their folders
        assert not T.is_challenger(team) and T.variant_of(team) is None and T.kind(team) == team
    assert T.file_path(C1, 14, "data").as_posix() == "data/model_team/model-c1/gw14.json"


def test_challenger_folders_lists_only_the_challengers_teams(tmp_path):
    assert T.challenger_folders(tmp_path) == []
    for name in ("model", "hold", "fpl", "model-c2", "model-c1"):
        (tmp_path / T.FOLDER / name).mkdir(parents=True)
    (tmp_path / T.FOLDER / "model-note.txt").write_text("not a folder")
    assert T.challenger_folders(tmp_path) == ["model-c1", "model-c2"]


# ---------- the start ----------

def test_the_team_starts_from_main_model_teams_state_at_its_start_deadline(tmp_path):
    """c1 starts at GW14 from main's state there: its GW13 file's squad, buy prices, bank and free transfers."""
    main13 = main_at_13(tmp_path)
    lines = challengers(tmp_path, {C1: "save"})
    d = read(tmp_path, C1, 14)
    main = T.state_at(T.decisions(T.MODEL, tmp_path), 14)
    assert lines[0].startswith("Model team (model-c1): saved model_team/model-c1/gw14.json") and \
        "started from main's GW13 state; on c1's projections" in lines[0]
    assert d["team"] == C1 and d["variant"] == "c1" and d["start_gameweek"] == 14 and d["state_from"] == 13
    assert d["start_from"] == {"team": T.MODEL, "gameweek": 13, "chips_played": []}
    assert d["free_transfers"] == main.free_transfers == 1 and d["missed"] == []
    kept = {int(p["player_id"]): p["buy_price"] for p in d["squad"]}  # the players it did not sell keep main's buy price
    assert all(kept[p] == main.buy[p] / 10 for p in kept if p in main.buy)
    moved_in = {m["in"] for m in d["transfers"]}
    assert set(kept) - moved_in <= set(ids(main13))
    assert round(sum(p["buy_price"] for p in d["squad"]) + d["bank"], 1) <= 100.0


def test_mains_decision_at_the_same_deadline_does_not_count(tmp_path):
    """Main decides at GW14 before c1 (a move). c1 still starts from main's state at GW14: the GW13 file."""
    main_at_13(tmp_path)
    m14 = saved(tmp_path, T.MODEL, 14, T.decide(T.MODEL, T.state_at(T.decisions(T.MODEL, tmp_path), 14), world(14)))
    assert m14["transfers"]  # main moved at GW14
    challengers(tmp_path, {C1: "save"})
    d = read(tmp_path, C1, 14)
    assert d["state_from"] == 13 and d["start_from"]["gameweek"] == 13


def test_the_team_decides_on_its_own_projections(tmp_path):
    """The squad's points are c1's numbers (its engine settings), not main's; main's world gives other numbers."""
    main_at_13(tmp_path)
    w_c1, w_main = world(14, C1_SETTINGS, "c1"), world(14)
    challengers(tmp_path, {C1: "save"}, worlds={C1: w_c1})
    d = read(tmp_path, C1, 14)
    pts = {int(p["player_id"]): p["points"] for p in d["squad"]}
    assert pts == {p: round(w_c1.xpts_next.get(p, 0.0), 4) for p in pts}
    assert any(abs(pts[p] - w_main.xpts_next.get(p, 0.0)) > 0.01 for p in pts)
    assert d["settings"] == T.decide(C1, T.state_at(T.decisions(T.MODEL, tmp_path), 14), w_c1,
                                     start_from=d["start_from"])["settings"]  # the same optimizer settings as main's


def test_a_fresh_squad_when_main_has_no_state_there(tmp_path):
    """No main file before the deadline (also when main starts at this same deadline): a fresh £100m squad on c1's
    numbers, as main's first squad."""
    lines = challengers(tmp_path, {C1: "save"}, gameweek=13)
    d = read(tmp_path, C1, 13)
    assert "started fresh" in lines[0] and d["status"] == T.FIRST_SQUAD and d["start_gameweek"] == 13
    assert d["start_from"] == {"team": T.MODEL, "gameweek": None, "chips_played": []}
    assert ids(d) == sorted(T.fresh_squad(world(13, C1_SETTINGS, "c1"), "xpts")[0])
    main_at_13(tmp_path)  # main's own GW13 file: it is not before GW13, so a refresh starts fresh again
    challengers(tmp_path, {C1: "refresh"}, gameweek=13, hours=1)
    assert read(tmp_path, C1, 13)["status"] == T.FIRST_SQUAD


def test_after_mains_free_hit_the_team_starts_from_the_squad_that_returns(tmp_path):
    """Main played a Free Hit at GW13 (a hand-made file: FPL's numbers team's Free Hit decision, saved as main's).
    c1 starts at GW14 from the squad that returns, its bank and buy prices; the Free Hit counts as used (no Free Hit at
    GW14, the week after one), and the saved free transfers are kept."""
    st = F.state(free=2)
    fh = T.decide(T.FPL, st, world(13), model_chip=C.FREE_HIT)
    assert fh["chip"] == C.FREE_HIT and ids(fh) != sorted(st.squad)
    saved(tmp_path, T.MODEL, 13, {**fh, "team": T.MODEL})
    state, start = T.start_state(T.decisions(T.MODEL, tmp_path), 14)
    assert sorted(state.squad) == sorted(st.squad) and state.bank == st.bank and state.buy == st.buy
    assert state.free_transfers == 2 and state.played == [(C.FREE_HIT, 13)] and state.start_gameweek == 14
    assert start == {"team": T.MODEL, "gameweek": 13, "chips_played": [[C.FREE_HIT, 13]]}
    assert not T.can_play(C.left_of(world(14).chips, state.played, 14), C.FREE_HIT, 14)
    challengers(tmp_path, {C1: "save"})
    d = read(tmp_path, C1, 14)
    assert d["chip"] != C.FREE_HIT and d["start_from"]["chips_played"] == [[C.FREE_HIT, 13]]
    used = [c for c in d["chips"] if c["name"] == C.FREE_HIT and c["set"] == 1]
    assert used[0]["status"] == "used" and used[0]["used_in"] == 13
    assert set(ids(d)) - {m["in"] for m in d["transfers"]} <= set(st.squad)


def test_a_chip_main_used_before_the_start_stays_used(tmp_path):
    """Main played a Bench Boost at GW13. c1 starts at GW14 with the chips main has left; at GW15 the Bench Boost is
    still used (start_from carries it to every later file)."""
    main_at_13(tmp_path)
    m13 = read(tmp_path, T.MODEL, 13)
    saved(tmp_path, T.MODEL, 13, {**{k: v for k, v in m13.items() if k not in ("saved_at", "code_version",
                                                                            "model_clock")}, "chip": C.BENCH_BOOST})
    challengers(tmp_path, {C1: "save"})
    challengers(tmp_path, {C1: "save"}, gameweek=15)
    d15 = read(tmp_path, C1, 15)
    assert d15["start_from"]["chips_played"] == [[C.BENCH_BOOST, 13]] and d15["state_from"] == 14
    assert T.state_at(T.decisions(C1, tmp_path), 16).played[0] == (C.BENCH_BOOST, 13)
    bb = next(c for c in d15["chips"] if c["name"] == C.BENCH_BOOST and c["set"] == 1)
    assert bb["status"] == "used" and bb["used_in"] == 13
    assert d15["chip"] != C.BENCH_BOOST


def test_two_challengers_starting_at_the_same_deadline_start_from_the_same_state(tmp_path):
    m13 = main_at_13(tmp_path, bank=12, free=2)
    challengers(tmp_path, {C1: "save", C2: "save"}, worlds={C1: world(14, C1_SETTINGS, "c1"), C2: world(14,
                                                            replace(engine.SETTINGS, assists_per_goal=0.7), "c2")})
    a, b = read(tmp_path, C1, 14), read(tmp_path, C2, 14)
    assert a["start_from"] == b["start_from"] == {"team": T.MODEL, "gameweek": 13, "chips_played": []}
    start, _ = T.start_state(T.decisions(T.MODEL, tmp_path), 14)
    assert start.bank == round(m13["bank"] * 10) and start.free_transfers == T.next_free(2, m13["transfers_made"])
    assert a["free_transfers"] == b["free_transfers"] == start.free_transfers
    assert a["variant"] == "c1" and b["variant"] == "c2" and a["state_from"] == b["state_from"] == 13


# ---------- each deadline after the start ----------

def test_a_missed_deadline_keeps_the_squad_and_adds_a_free_transfer(tmp_path):
    main_at_13(tmp_path)
    challengers(tmp_path, {C1: "save"})
    d14 = read(tmp_path, C1, 14)
    challengers(tmp_path, {C1: "save"}, gameweek=16)  # no file for GW15
    d16 = read(tmp_path, C1, 16)
    assert d16["missed"] == [15] and d16["state_from"] == 14 and d16["start_gameweek"] == 14
    assert d16["free_transfers"] == T.next_free(d14["free_transfers"], d14["transfers_made"], 2)
    assert d16["start_from"] == d14["start_from"]  # its own files give the state now, not main's


def test_refreshed_in_the_window_and_frozen_after_the_deadline(tmp_path):
    main_at_13(tmp_path)
    challengers(tmp_path, {C1: "save"}, hours=5)
    first = read(tmp_path, C1, 14)
    lines = challengers(tmp_path, {C1: "refresh"}, hours=1)
    again = read(tmp_path, C1, 14)
    assert "refreshed model_team/model-c1/gw14.json" in lines[0] and again["saved_at"] > first["saved_at"]
    assert again["start_from"] == first["start_from"]  # a refresh of its first deadline starts from main again
    before = T.file_path(C1, 14, tmp_path).read_bytes()
    lines = challengers(tmp_path, {C1: "refresh"}, hours=0)  # the clock at the deadline
    assert lines == ["Model team (model-c1): the deadline passed during the run. Nothing written (frozen)."]
    assert T.file_path(C1, 14, tmp_path).read_bytes() == before


def test_the_other_plans_give_one_line_each(tmp_path):
    lines = challengers(tmp_path, {C1: "starts", C2: "wait", "model-c3": "keep", "model-c4": "held",
                                   "model-c5": "stopped"})
    assert lines == [
        "Model team (model-c1): starts later (the start_gameweek of c1 in config/variants.json). Nothing to save.",
        "Model team (model-c2): more than 24 hours to go. Nothing to save.",
        "Model team (model-c3): a decision exists. It is refreshed in the last 3 hours.",
        "Model team (model-c4): c4's refresh failed the sanity check, so the saved decision stays.",
        "Model team (model-c5): c5 is not an active challenger. The team stopped; its files stay."]
    assert not (tmp_path / T.FOLDER).exists()


def test_a_failed_team_is_a_problem_line_and_the_other_saves(tmp_path, monkeypatch):
    main_at_13(tmp_path)
    real = T.decide

    def broken(team, *a, **k):
        if team == C2:
            raise ValueError("made up")
        return real(team, *a, **k)

    monkeypatch.setattr(T, "decide", broken)
    lines = challengers(tmp_path, {C1: "save", C2: "save"})
    assert lines[1] == "PROBLEM: model team (model-c2): no decision for GW14: ValueError: made up."
    assert T.file_path(C1, 14, tmp_path).exists() and not T.file_path(C2, 14, tmp_path).exists()


def test_mains_teams_write_no_start_from(tmp_path):
    """Main's files keep step 6a.1's format: start_from is only in a challenger's file."""
    w = world(13)
    T.run({t: "save" for t in T.TEAMS}, w, tmp_path, {}, lambda: w.deadline - pd.Timedelta(hours=2))
    assert all("start_from" not in read(tmp_path, t, 13) for t in T.TEAMS)
    assert read(tmp_path, T.MODEL, 13)["variant"] == "main" and read(tmp_path, T.FPL, 13)["variant"] is None


# ---------- the check's coverage ----------

def test_coverage_counts_an_active_challenger_from_its_variants_start(tmp_path):
    main_at_13(tmp_path)
    challengers(tmp_path, {C1: "save"}, gameweek=15)  # c1's variant starts at GW14; its first file is GW15
    gws = pd.DataFrame({"gameweek": list(F.DEADLINES), "deadline_time": list(F.DEADLINES.values())})
    c = T.coverage(tmp_path, gws, F.DEADLINES[16] + pd.Timedelta(hours=1), {C1: 14, C2: 16})
    assert c[C1] == {"start": 14, "files": [15], "missed": [14, 16], "not_proven": [], "error": None,
                     "stopped": None}
    assert c[C2]["files"] == [] and c[C2]["missed"] == [16] and c[C2]["stopped"] is None
    assert set(c) == {*T.TEAMS, C1, C2} and "stopped" not in c[T.MODEL]


def test_coverage_stops_an_inactive_challengers_team_at_its_newest_file(tmp_path):
    main_at_13(tmp_path)
    challengers(tmp_path, {C1: "save"})
    gws = pd.DataFrame({"gameweek": list(F.DEADLINES), "deadline_time": list(F.DEADLINES.values())})
    c = T.coverage(tmp_path, gws, F.DEADLINES[16] + pd.Timedelta(hours=1), {})  # c1 is no longer active
    assert c[C1]["missed"] == [] and c[C1]["stopped"] == 14 and c[C1]["files"] == [14]


# ---------- the same player list (edge case) ----------

def test_a_challengers_world_holds_every_player_of_mains_team():
    """Today a variant changes only the engine's settings, so every variant reads the same player list and rows: each
    player of main's squad is in the challenger's world, with the same price, position and club."""
    main_w, c1_w = world(14), world(14, C1_SETTINGS, "c1")
    assert set(c1_w.info) == set(main_w.info) and c1_w.hidden == main_w.hidden
    assert all(c1_w.info[p] == main_w.info[p] for p in fake.WORLD_SQUAD)
    assert set(c1_w.playing) == set(main_w.playing)


# ---------- the step 3d check (python -m src.fpl.model.points.check) ----------

def variants_file(folder, **challengers) -> "Path":
    """Today's main and hand-made challengers: name -> (start_gameweek, active)."""
    from pathlib import Path
    real = json.loads((Path(__file__).resolve().parents[2] / "config" / "variants.json").read_text())
    main = next(v for v in real["variants"] if v["role"] == "main")
    items = [main] + [{**main, "name": n, "role": "challenger", "start_gameweek": start, "active": active,
                       "description": f"hand-made {n}", "settings": {**main["settings"], "assists_per_goal": 0.85}}
                      for n, (start, active) in challengers.items()]
    path = Path(folder) / "variants.json"
    path.write_text(json.dumps({"variants": items}))
    return path


def test_the_step_3d_check_names_each_challengers_team(tmp_path, monkeypatch):
    from src.fpl import load
    from src.fpl.model.points import check
    gws = pd.DataFrame({"gameweek": list(F.DEADLINES), "deadline_time": list(F.DEADLINES.values())})
    monkeypatch.setattr(load, "gameweeks", lambda as_of=None, data_dir=None: gws)
    data = tmp_path / "data"
    main_at_13(data)
    saved(data, T.MODEL, 14, T.decide(T.MODEL, T.state_at(T.decisions(T.MODEL, data), 14), world(14)))
    challengers(data, {C1: "save"})
    after_14 = F.DEADLINES[14] + pd.Timedelta(hours=1)
    lines = check.check_model_team(data, after_14, variants_file(tmp_path, c1=(14, True), c2=(15, True)))
    assert lines == [
        ("OK", "Model team: 3 files (model, model-c1; from GW12), one per passed deadline since the start, each saved "
               "before its deadline."),
        ("INFO", "Model team (model-c2): no file yet. Its first is saved before the GW15 deadline (its variant's "
                 "start_gameweek).")]
    after_15 = F.DEADLINES[15] + pd.Timedelta(hours=1)
    lines = check.check_model_team(data, after_15, variants_file(tmp_path, c1=(14, True)))
    assert ("INFO", "Model team (model-c1): missed GW15. The team kept its last squad, 11 and captain, and gained a "
                    "free transfer.") in lines
    lines = check.check_model_team(data, after_15, variants_file(tmp_path, c1=(14, False)))  # c1 stopped
    assert lines[-1] == ("INFO", "Model team (model-c1): c1 is not an active challenger. The team stopped after "
                                 "GW14; its files stay.")
    assert not any("model-c1): missed" in text for _, text in lines)
