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


def test_player_list_rules_are_ok_and_ownership_is_proven(tmp_path):
    blocks, results = run(build(tmp_path))
    oks = [t for s, t in results if s == "OK"]
    assert any(t.startswith("2022-23 player list: one row per player-gameweek") for t in oks)
    assert any(t.startswith("2022-23 ownership: at GW3 it matches FPL's season-end ownership") for t in oks)
    assert any("2023-24 ownership: empty in GW3" in t for t in infos(results))
    assert any("2023-24 ownership: the last gameweek has no ownership values" in t for t in infos(results))
    assert "Player list: 50 rows. Prices £5.0m to £10.2m. Managers: 1,000 at GW1, 1,000 at GW3. Ownership empty: none." \
        in "\n".join(blocks["2022-23"])


def test_ownership_far_from_fpl_is_a_problem(tmp_path):
    build(tmp_path, ownership={"2022-23": {10: 60.0, 20: 40.0, 30: 20.0}})
    assert any(t.startswith("2022-23 ownership:") and "average gap" in t for t in problems(run(tmp_path)[1]))


def test_a_wrong_position_is_a_problem(tmp_path):
    rows = dict(ROWS)
    rows["2023-24"] = [(p, f, {**s, "position": "GKP"} if (p, f) == (60, 2) else s) for p, f, s in ROWS["2023-24"]]
    build(tmp_path, rows=rows)
    found = [t for t in problems(run(tmp_path)[1]) if t.startswith("2023-24 player list:")]
    assert found and "positions other than GK, DEF, MID and FWD: GKP" in found[0] and "two positions" in found[0]


def test_a_price_out_of_range_is_a_problem(tmp_path):
    rows = dict(ROWS)
    rows["2022-23"] = [(p, f, {**s, "value": 250} if (p, f) == (40, 2) else s) for p, f, s in ROWS["2022-23"]]
    build(tmp_path, rows=rows)
    assert any("a price is empty, or not between" in t for t in problems(run(tmp_path)[1]))


def test_a_player_list_that_shows_later_gameweeks_is_a_problem(tmp_path, monkeypatch):
    build(tmp_path)
    real = tables.players
    monkeypatch.setattr(tables, "players", lambda season=None, as_of=None, data_dir=None: real(season, None, data_dir))
    at_gw2 = check.Expect(**{**EXPECT.__dict__, "as_of_gameweek": 2})  # the fake seasons end at GW3
    assert any(t.startswith("As-of:") and "2023-24: players" in t for t in problems(run(tmp_path, at_gw2)[1]))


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
