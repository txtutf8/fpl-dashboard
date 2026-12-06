"""Step 6a.2: the score of each challenger's team (src/fpl/record/model_team.py) and the step 4 check's lines.
Hand-made decisions and results only (as tests/record/test_record_model_team.py): no real team ID and no real
manager's data. The hand-made challenger "c1" lives in a hand-made variants file; config/variants.json is not touched."""

import json
from pathlib import Path

import pandas as pd
import pytest

from src.fpl import load
from src.fpl.optimizer import team as T
from src.fpl.record import check
from src.fpl.record import model_team as RM
from test_record_model_team import POSITION, decision, write

C1 = T.challenger_team("c1")
REAL = Path(__file__).resolve().parents[2] / "config" / "variants.json"


def variants(tmp_path, active: bool = True) -> Path:
    """Today's main and a hand-made challenger c1 (main's settings, one changed)."""
    main = next(v for v in json.loads(REAL.read_text())["variants"] if v["role"] == "main")
    c1 = {**main, "name": "c1", "role": "challenger", "start_gameweek": 15, "active": active,
          "description": "hand-made challenger", "settings": {**main["settings"], "assists_per_goal": 0.85}}
    path = tmp_path / "variants.json"
    path.write_text(json.dumps({"variants": [main, c1]}))
    return path


@pytest.fixture
def season(tmp_path, monkeypatch):
    """Results for GW14 to GW17: every player 90 minutes and p points. Main's model team from GW14 (captain 13),
    the no-transfers team from GW14, c1's team from GW15 with captain 14 (so it scores 1 point more a week)."""
    rows = [{"player_id": p, "gameweek": g, "minutes": 90, "total_points": p} for g in (14, 15, 16, 17)
            for p in POSITION]
    monkeypatch.setattr(load, "player_gameweeks", lambda as_of=None, data_dir=None: pd.DataFrame(rows))
    data = tmp_path / "data"
    write(data, {**decision(14), "bank": 0.0})
    write(data, {**decision(14, team=T.HOLD), "bank": 0.0})
    for g in (15, 16):  # GW17 is missed: the GW16 file plays again
        write(data, {**decision(g, team=C1, start=15, captain=14, vice=13), "variant": "c1", "bank": 0.3 + (g == 16)})
    return data


def test_a_challengers_team_is_scored_from_its_start(season, tmp_path):
    s = RM.score(season, variants(tmp_path))
    mine = s.rows[s.rows["team"] == C1].set_index("gameweek")
    assert list(mine.index) == [15, 16, 17] and list(mine["source"]) == ["saved", "saved", "missed"]
    eleven = sum([1, 3, 4, 5, 6, 8, 9, 10, 11, 13, 14])
    assert list(mine["points"]) == [eleven + 14] * 3  # captain 14 twice; main's captain is 13
    assert s.banks[C1] == 1.3 and s.stopped == {}
    # main's three teams are scored as before
    main = s.rows[s.rows["team"] == T.MODEL].set_index("gameweek")["points"]
    assert list(main) == [eleven + 13] * 4
    assert RM.totals(s.rows)["teams"].keys() == {T.MODEL, T.HOLD}  # main's totals do not mix in the challenger


def test_one_line_per_challenger_against_mains_model_team_over_the_same_gameweeks(season, tmp_path):
    (line,) = RM.challengers(RM.score(season, variants(tmp_path)))
    eleven = sum([1, 3, 4, 5, 6, 8, 9, 10, 11, 13, 14])
    assert line == {"team": C1, "variant": "c1", "start": 15, "points": 3 * (eleven + 14), "gameweeks": 3, "since": 15,
                    "model": 3 * (eleven + 13), "shared": 3, "diff": 3, "bank": 1.3, "newest": 16, "stopped": None}


def test_a_stopped_team_is_scored_up_to_its_newest_file(season, tmp_path):
    """c1's variant is no longer active: its team stopped after GW16, so GW17 is not scored (no missed deadline)."""
    s = RM.score(season, variants(tmp_path, active=False))
    assert sorted(s.rows.loc[s.rows["team"] == C1, "gameweek"]) == [15, 16] and s.stopped == {C1: 16}
    (line,) = RM.challengers(s)
    assert (line["gameweeks"], line["shared"], line["diff"], line["stopped"]) == (2, 2, 2, 16)


def test_by_gameweek_adds_a_column_per_challenger(season, tmp_path):
    g = RM.by_gameweek(RM.score(season, variants(tmp_path)).rows).set_index("gameweek")
    assert pd.isna(g.loc[14, C1]) and g.loc[15, C1] == g.loc[15, T.MODEL] + 1 and g.loc[16, f"bank_{C1}"] == 1.3
    assert {*T.TEAMS, C1, f"bank_{C1}"} <= set(g.columns)


def test_without_challengers_by_gameweek_keeps_its_columns(season, tmp_path):
    import shutil
    shutil.rmtree(season / T.FOLDER / C1)
    s = RM.score(season, variants(tmp_path))
    assert RM.challengers(s) == [] and not any(T.is_challenger(c) for c in RM.by_gameweek(s.rows).columns)


def test_the_step_4_check_prints_a_bank_line_per_challenger(season, tmp_path):
    lines = check.check_banks(RM.score(season, variants(tmp_path)))
    assert lines[-1] == ("INFO", "Model team (model-c1, challenger c1, started GW15): bank £1.3m after its newest file "
                                 "(GW16); 294 points in 3 scored gameweeks since GW15; main's model team 291 in the "
                                 "same 3 gameweeks, gap +3.")
    stopped = check.check_banks(RM.score(season, variants(tmp_path, active=False)))[-1][1]
    assert stopped.endswith("; stopped after GW16.")


def test_a_challengers_team_with_no_scored_gameweek_yet(season, tmp_path):
    write(season, {**decision(18, team="model-c2", start=18), "variant": "c2", "bank": 0.0})
    (c1, c2) = RM.challengers(RM.score(season, variants(tmp_path)))
    assert c2["gameweeks"] == 0 and c2["model"] is None and c2["diff"] is None and c2["newest"] == 18
    assert c2["stopped"] == 18  # c2 is not in the variants file: its team counts as stopped
