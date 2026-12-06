"""Step 4.4: the check (python -m src.fpl.stats.check) on a hand-made data folder. Each rule can say OK and PROBLEM.
No test reads the real data/ folder; the weights file is a copy the tune made on the hand-made folder."""

import ast
import json
from pathlib import Path

import pandas as pd
import pytest

import fake_stats as fake
from src.fpl.stats import check, rules, source, tables, tune


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    d = fake.build(tmp_path_factory.mktemp("check") / "data")
    w = tmp_path_factory.mktemp("weights") / "defence_weights.json"
    tune.run(d, w, today="2026-12-06")
    return d, w


@pytest.fixture
def weights(world, monkeypatch):
    monkeypatch.setattr(tables, "WEIGHTS_FILE", world[1])
    return world[1]


def status(lines, start: str) -> str:
    found = [s for s, text in lines if text.startswith(start)]
    assert len(found) == 1, (start, lines)
    return found[0]


def test_the_check_is_clean_on_the_hand_made_folder(world, weights):
    results, report = check.run_checks(world[0])
    assert not [r for r in results if r[0] == "PROBLEM"], results
    for start in ("Scoring rules", "Source rows", "Deserved points (goals)", "Deserved points (next match)",
                  "Look-ahead", "Run time"):
        assert any(text.startswith(start) for _, text in results), start
    assert report["rows"]["2026-27"]["match_stats"] == 150
    assert set(report["tables"]) == {"2025-26", "2026-27"}


def test_scoring_problem_when_the_settings_do_not_give_fpl_points(world):
    reads = {s: source.read(None, s, world[0]) for s in source.seasons(world[0])}
    good = rules.scoring(None, world[0])
    assert status(check.check_scoring(reads, good), "Scoring rules") == "OK"
    wrong = rules.Scoring(values={**good.values, "assists": 4}, source="hand-made, assists 4")
    lines = check.check_scoring(reads, wrong)
    assert status(lines, "Scoring rules") == "PROBLEM" and "2026-27" in lines[0][1]
    assert status(check.check_scoring(reads, None), "Scoring rules") == "PROBLEM"


def test_source_problem_when_the_join_fails():
    src = fake.source_of([{"minutes": 90}])
    src.notes.update(rows=1, double=0, no_fixture=0, minutes_differ=0, raw_missing=0)
    assert status(check.check_source({"x": src}), "Source rows") == "OK"
    src.notes["minutes_differ"] = 1
    assert status(check.check_source({"x": src}), "Source rows") == "PROBLEM"


def test_fields_name_what_a_season_lacks(tmp_path):
    d = fake.build_past(tmp_path / "data", defence=False)
    fake.build_this(d)
    lines = check.check_fields({s: source.read(None, s, d) for s in source.seasons(d)})
    assert len(lines) == 1 and lines[0][0] == "INFO"
    assert lines[0][1].startswith("Fields (2025-26): no CBIT") and "Not filled in" in lines[0][1]
    late = fake.source_of([{"gameweek": g} for g in range(1, 20)])
    late.notes.update(fields={"cbit": True}, first_gameweek={"xg": 16, "xa": 16, "xgc": 16, "starts": 16})
    lines = check.check_fields({"2022-23": late})
    assert "start at GW16" in lines[0][1] and "the 15 rows before" in lines[0][1]


def test_goals_problem_beyond_3_standard_errors():
    rows = [{"gameweek": g, "player_id": p, "xg": 0.5, "goals": 1 if p < 5 else 0} for g in range(1, 5)
            for p in range(10)]
    ok = fake.source_of(rows)  # 16 goals from 20 xG: -0.9 SE
    assert status(check.check_goals({"x": ok}), "Deserved points (goals)") == "OK"
    high = fake.source_of([{**r, "xg": 1.5} for r in rows])  # 16 goals from 60 xG: -5.7 SE
    lines = check.check_goals({"x": ok, "y": high})
    assert status(lines, "Deserved points (goals)") == "PROBLEM" and "in y:" in lines[0][1]
    assert status(check.check_goals({"x": fake.source_of([{"xg": None}])}), "Deserved points (goals)") == "PROBLEM"


def _summary(real: float, deserved: float) -> pd.DataFrame:
    row = {"rows": 10, "real_rmse": real, "deserved_rmse": deserved, "real_mae": 1.0, "deserved_mae": 1.0,
           "real_bias": 0.0, "deserved_bias": 0.0}
    return pd.DataFrame([{"season": "2025-26", **row}, {"season": "all", **row}])


def test_next_match_problem_when_deserved_points_predict_worse():
    assert status(check.check_next_match(_summary(2.0, 1.9)), "Deserved points (next match)") == "OK"
    assert status(check.check_next_match(_summary(2.0, 2.1)), "Deserved points (next match)") == "PROBLEM"
    assert check.check_next_match(pd.DataFrame(columns=["season", "rows"]))[0][0] == "PROBLEM"


def _defence_inputs(d):
    from src.fpl.stats import backtest
    reads = {s: source.read(None, s, d) for s in source.seasons(d)}
    grids = {s: backtest.defence_grid(src) for s, src in reads.items()}
    return reads, grids


def test_defence_ok_with_the_recorded_pair(world, weights):
    reads, grids = _defence_inputs(world[0])
    lines = check.check_defence(reads, {}, grids)
    assert status(lines, "Club defence factor: weights") == "OK"
    assert status(lines, "Club defence factor (2026-27, now)") == "INFO"


def test_defence_problem_when_the_grid_picks_another_pair(world, monkeypatch, tmp_path):
    rec = json.loads(world[1].read_text())
    rec["chosen"] = {"half_life": 32.0, "k": 0.0} if rec["chosen"] != {"half_life": 32.0, "k": 0.0} else \
        {"half_life": None, "k": 1.0}
    path = tmp_path / "w.json"
    path.write_text(json.dumps(rec))
    monkeypatch.setattr(tables, "WEIGHTS_FILE", path)
    reads, grids = _defence_inputs(world[0])
    lines = check.check_defence(reads, {}, grids)
    assert status(lines, "Club defence factor: weights") == "PROBLEM"
    assert "run python -m src.fpl.stats.tune" in lines[0][1]


def test_defence_problem_without_the_weights_file(world, monkeypatch, tmp_path):
    monkeypatch.setattr(tables, "WEIGHTS_FILE", tmp_path / "missing.json")
    reads, grids = _defence_inputs(world[0])
    assert status(check.check_defence(reads, {}, grids), "Club defence factor") == "PROBLEM"


def test_look_ahead_ok_and_its_copy_leaves_data_alone(world, weights):
    d = world[0]
    before = sorted(str(p.relative_to(d)) for p in d.rglob("*"))
    lines = check.check_look_ahead(d)
    assert status(lines, "Look-ahead") == "OK"
    assert "2026-27 at the GW4 deadline" in lines[0][1] and "2025-26 at the GW5 deadline" in lines[0][1]
    assert sorted(str(p.relative_to(d)) for p in d.rglob("*")) == before


def test_look_ahead_problem_when_a_table_ignores_as_of(world, weights, monkeypatch):
    real = tables.all_tables
    monkeypatch.setattr(tables, "all_tables", lambda as_of, season, data_dir: real(None, season, data_dir))
    lines = check.check_look_ahead(world[0])
    assert status(lines, "Look-ahead") == "PROBLEM" and "A later match changes an earlier stat" in lines[0][1]


def test_look_ahead_cut_keeps_the_list_of_the_test_gameweek(world, tmp_path):
    """The past season's file: rows after the test gameweek go; its own rows keep the player list only."""
    import gzip
    cut = check._cut_folder(world[0], tmp_path, 4, fake.PAST, 5)
    assert sorted(p.name for p in (cut / "gameweeks").iterdir()) == ["gw01.json.gz", "gw02.json.gz", "gw03.json.gz"]
    with gzip.open(cut / "past" / fake.PAST / "merged_gw.csv.gz", "rt") as fh:
        raw = pd.read_csv(fh)
    assert raw["round"].max() == 5
    gw5 = raw[raw["round"] == 5]
    assert gw5["team"].notna().all() and gw5["minutes"].isna().all() and gw5["total_points"].isna().all()
    assert raw.loc[raw["round"] < 5, "minutes"].notna().all()


def test_main_ends_with_the_accepted_lines(monkeypatch, capsys):
    seen = {}
    monkeypatch.setattr(check, "run_checks", lambda: ([("OK", "hand-made")], {"rows": {}}))
    monkeypatch.setattr(check.accepted, "finish", lambda results, name: seen.update(name=name, results=results) or 0)
    assert check.main() == 0
    assert seen == {"name": "src.fpl.stats.check", "results": [("OK", "hand-made")]}


def test_no_real_team_id_and_no_network():
    """The stats read saved files only: no FPL address, no team ID, no requests."""
    root = Path(__file__).resolve().parents[2] / "src" / "fpl" / "stats"
    for path in root.glob("*.py"):
        text = path.read_text()
        assert "FPL_TEAM_ID" not in text and "fantasy.premierleague.com" not in text, path.name
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [a.name for a in node.names] + [getattr(node, "module", None) or ""]
                assert not any(n.startswith(("requests", "urllib", "src.fpl.team", "src.fpl.live")) for n in names)
