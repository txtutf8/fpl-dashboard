import gzip
import shutil

import pytest

from fake_past import CLUB_LISTS, ROWS, SEASONS, build
from src.fpl.past import check, tables

EXPECT = check.Expect(seasons=SEASONS, club_lists=CLUB_LISTS, matches=5, gameweeks=3, clubs=4, changes=1,
                      as_of_gameweek=3)


def problems(results):
    return [t for s, t in results if s == "PROBLEM"]


def infos(results):
    return [t for s, t in results if s == "INFO"]


def run(data_dir, expect=EXPECT):
    return check.run_checks(data_dir, expect)


def test_fake_seasons_are_all_ok(tmp_path):
    blocks, results = run(build(tmp_path))
    assert problems(results) == []
    assert any(t.startswith("Files:") for s, t in results if s == "OK")
    assert any("2022-23: GW2 has no matches" in t for t in infos(results))
    assert any("2022-23: 1 exact copies of rows removed; 1 assistant-manager rows removed" in t for t in infos(results))
    assert any("Bravo → Bravo Town" in t for t in infos(results))
    assert any(t.startswith("As-of:") for s, t in results if s == "OK")


def test_blocks_list_matches_goals_and_columns_per_season(tmp_path):
    blocks, _ = run(build(tmp_path))
    first = "\n".join(blocks["2022-23"])
    assert "Matches: 5, in 2 gameweeks" in first and "No matches: GW2" in first
    assert "Goals: 8 in the matches. Player goals + own goals: 8." in first
    assert "from GW3: starts, xg, xa, xgc; not in this season: cbit, recoveries, tackles, defensive_contribution" in first
    assert "Promoted: Delta. Relegated: Charlie." in first
    assert "from GW1: starts, xg, cbit, recoveries, tackles, defensive_contribution" in "\n".join(blocks["2023-24"])


def test_a_changed_file_is_a_problem(tmp_path):
    build(tmp_path)
    path = tmp_path / "past" / "2023-24" / "fixtures.csv.gz"
    with gzip.open(path, "rb") as fh:
        content = fh.read()
    with gzip.open(path, "wb") as fh:
        fh.write(content.replace(b",2,", b",3,", 1))
    assert any("changed after the job saved them: 2023-24/fixtures.csv.gz" in t for t in problems(run(tmp_path)[1]))


def test_a_missing_season_is_a_problem(tmp_path):
    build(tmp_path)
    shutil.rmtree(tmp_path / "past" / "2023-24")
    assert any("not saved: 2023-24" in t for t in problems(run(tmp_path)[1]))


def test_a_missing_club_list_is_a_problem(tmp_path):
    build(tmp_path)
    shutil.rmtree(tmp_path / "past" / "2024-25")
    found = problems(run(tmp_path)[1])
    assert any("not saved: 2024-25" in t for t in found)
    assert any(t.startswith("2023-24 clubs:") and "missing" in t for t in found)


def test_goals_that_do_not_match_are_a_problem(tmp_path):
    rows = dict(ROWS)
    rows["2023-24"] = [(p, f, {**s, "goals_scored": 0} if (p, f) == (60, 2) else s) for p, f, s in ROWS["2023-24"]]
    build(tmp_path, rows=rows)
    assert any(t.startswith("2023-24 goals:") and "GW1: players 3, matches 5" in t for t in problems(run(tmp_path)[1]))


def test_two_versions_of_one_row_are_a_problem(tmp_path):
    rows = dict(ROWS)
    rows["2022-23"] = ROWS["2022-23"] + [(40, 4, {"minutes": 45, "starts": 1})]
    build(tmp_path, rows=rows)
    assert any("two different versions" in t for t in problems(run(tmp_path)[1]))


def test_too_many_minutes_is_a_problem(tmp_path):
    rows = dict(ROWS)
    rows["2023-24"] = [(p, f, {**s, "minutes": 95} if (p, f) == (15, 1) else s) for p, f, s in ROWS["2023-24"]]
    build(tmp_path, rows=rows)
    assert any("minutes below 0 or above 90" in t for t in problems(run(tmp_path)[1]))


def test_a_season_with_too_few_matches_is_a_problem(tmp_path):
    build(tmp_path)
    found = problems(run(tmp_path, check.Expect(**{**EXPECT.__dict__, "matches": 380, "gameweeks": 38}))[1])
    assert any(t.startswith("2022-23: 5 matches") and "Expected 380 and 38" in t for t in found)


def test_an_as_of_leak_is_a_problem(tmp_path, monkeypatch):
    build(tmp_path)
    real = tables.player_gameweeks
    monkeypatch.setattr(tables, "player_gameweeks", lambda season=None, as_of=None, data_dir=None: real(season, None, data_dir))
    assert any(t.startswith("As-of:") and "player_gameweeks" in t for t in problems(run(tmp_path)[1]))


def test_no_files_is_a_problem_not_a_crash(tmp_path):
    blocks, results = run(tmp_path)
    assert blocks == {}
    assert any("not saved" in t for t in problems(results))
    assert any("do not load" in t and "Save past seasons" in t for t in problems(results))


@pytest.mark.parametrize("status, code, last_line", [("OK", 0, "all checks OK"), ("PROBLEM", 1, "1 problem(s) found")])
def test_main_prints_the_result_and_sets_the_exit_code(monkeypatch, capsys, status, code, last_line):
    monkeypatch.setattr(check, "run_checks", lambda: ({"2022-23": ["2022-23 (block)"]}, [(status, "A rule.")]))
    assert check.main() == code
    out = capsys.readouterr().out
    assert "2022-23 (block)" in out and f"- {status}: A rule." in out and out.strip().endswith(last_line + ".")
