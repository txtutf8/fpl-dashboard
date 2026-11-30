"""Step 4.1: accepted check lines (src/fpl/accepted.py and config/accepted.json)."""

import importlib
import inspect
import json
from datetime import date

import pytest

from src.fpl import accepted

MINUTES = "src.fpl.model.minutes.check"
# The real line of the minutes check (30 Nov 2026), and the rule accepted on 29 Nov 2026.
LINE = ("Calibration (this season): players given 80–90% for 0 minutes got it 91% of the time (601 player-matches). "
        "The range is 80% to 90%.")
RULE = "Calibration (this season): players given 80–90% for 0 minutes"
OTHER_RULES = [("OK", "Formula: fitted on ..."), ("INFO", "Absences now: 108 players are in an absence.")]


def entry(**kw):
    base = dict(check=MINUTES, rule=RULE, accepted_on=date(2026, 11, 29), reason="Almost no points.",
                until=date(2026, 12, 20))
    base.update(kw)
    return accepted.Entry(**base)


def statuses(lines):
    return [s for s, _ in lines]


def run(results, entries, today=date(2026, 12, 1), data_dir=None, problems=None):
    return accepted.apply(results, MINUTES, entries=entries, problems=problems or [], today=today,
                          data_dir=data_dir or accepted.DATA_DIR)


def test_an_accepted_line_is_info_until_its_date_and_a_problem_after():
    results = OTHER_RULES + [("PROBLEM", LINE)]
    before = run(results, [entry()], today=date(2026, 12, 20))  # the last day counts
    assert statuses(before) == ["OK", "INFO", "INFO"]
    assert before[-1][1].startswith("Accepted until 20 Dec 2026 (accepted on 29 Nov 2026): Almost no points.")
    assert LINE in before[-1][1]  # the numbers stay visible
    after = run(results, [entry()], today=date(2026, 12, 21))
    assert statuses(after) == ["OK", "INFO", "PROBLEM"]
    assert after[-1][1].startswith(LINE) and "that time has passed" in after[-1][1]


def test_an_accepted_line_by_gameweek_ends_when_its_results_are_saved(tmp_path):
    e = entry(until=None, until_gameweek=15)
    assert statuses(run([("PROBLEM", LINE)], [e], data_dir=tmp_path)) == ["INFO"]
    assert "until GW15's results are saved" in run([("PROBLEM", LINE)], [e], data_dir=tmp_path)[0][1]
    (tmp_path / "gameweeks").mkdir()
    (tmp_path / "gameweeks" / "gw14.json.gz").write_bytes(b"")
    assert statuses(run([("PROBLEM", LINE)], [e], data_dir=tmp_path)) == ["INFO"]
    (tmp_path / "gameweeks" / "gw15.json.gz").write_bytes(b"")
    assert statuses(run([("PROBLEM", LINE)], [e], data_dir=tmp_path)) == ["PROBLEM"]


def test_a_new_problem_in_the_same_check_still_shows():
    new = ("PROBLEM", "Calibration (this season): players given 70–80% for 0 minutes got it 85% of the time.")
    past = ("PROBLEM", "Calibration (past seasons, next gameweek): players given 80–90% for 0 minutes got it 95%.")
    lines = run([("PROBLEM", LINE), new, past], [entry()])
    assert statuses(lines) == ["INFO", "PROBLEM", "PROBLEM"]  # only the exact accepted rule turns INFO
    assert lines[1] == new and lines[2] == past


def test_an_entry_hides_nothing_in_another_check_and_touches_only_problem_lines():
    other = entry(check="src.fpl.model.rates.check")
    assert statuses(run([("PROBLEM", LINE)], [other])) == ["PROBLEM"]
    assert run([("OK", LINE)], [entry()])[0] == ("OK", LINE)


def test_an_entry_whose_line_no_longer_shows_gives_an_info_line():
    lines = run(OTHER_RULES, [entry()])
    assert statuses(lines) == ["OK", "INFO", "INFO"]
    assert lines[-1][1].startswith(f'Accepted line not seen: "{RULE}"')


@pytest.mark.parametrize("raw, problem", [
    ({"accepted": [{"check": MINUTES, "rule": RULE, "accepted_on": "2026-11-29", "reason": "x", "until": "2026-12-20"}]},
     None),
    ([], 'a list "accepted"'),
    ({"accepted": [{"check": MINUTES, "rule": RULE, "accepted_on": "2026-11-29", "until_gameweek": 15}]}, "no reason"),
    ({"accepted": [{"check": "src.fpl.nothing.check", "rule": RULE, "accepted_on": "2026-11-29", "reason": "x",
                    "until_gameweek": 15}]}, "unknown check"),
    ({"accepted": [{"check": MINUTES, "rule": RULE, "accepted_on": "2026-11-29", "reason": "x"}]}, "one re-test time"),
    ({"accepted": [{"check": MINUTES, "rule": RULE, "accepted_on": "2026-11-29", "reason": "x", "until": "2026-12-20",
                    "until_gameweek": 15}]}, "one re-test time"),
    ({"accepted": [{"check": MINUTES, "rule": RULE, "accepted_on": "29 Nov", "reason": "x", "until_gameweek": 15}]},
     "YYYY-MM-DD"),
    ({"accepted": [{"check": MINUTES, "rule": RULE, "accepted_on": "2026-11-29", "reason": "x", "until_gameweek": 40}]},
     "from 1 to 38"),
])
def test_the_file_rules(raw, problem):
    entries, problems = accepted.parse(raw)
    if problem is None:
        assert problems == [] and len(entries) == 1 and entries[0].until == date(2026, 12, 20)
    else:
        assert entries == [] and len(problems) == 1 and problem in problems[0]


def test_a_bad_file_is_a_problem_line_in_every_check(tmp_path):
    path = tmp_path / "accepted.json"
    path.write_text("{not json")
    entries, problems = accepted.read(path)
    assert entries == [] and "cannot be read" in problems[0]
    lines = accepted.apply([("OK", "fine")], "src.fpl.record.check", entries=entries, problems=problems)
    assert statuses(lines) == ["OK", "PROBLEM"] and "config/accepted.json" in lines[1][1]
    assert accepted.read(tmp_path / "missing.json") == ([], [])  # no file: nothing is accepted


def test_finish_prints_the_lines_and_gives_the_exit_code(capsys):
    assert accepted.finish(OTHER_RULES + [("PROBLEM", LINE)], MINUTES, entries=[entry()], problems=[],
                           today=date(2026, 12, 1)) == 0
    out = capsys.readouterr().out
    assert "- INFO: Accepted until 20 Dec 2026" in out and out.rstrip().endswith("Result: all checks OK.")
    assert accepted.finish([("PROBLEM", "new")], MINUTES, entries=[], problems=[]) == 1
    assert "Result: 1 problem(s) found." in capsys.readouterr().out


POINTS = "src.fpl.model.points.check"
FWD_RULE = "Ranges (back-test), FWD medium"
FWD_LINE = "Ranges (back-test), FWD medium: real points inside the range in 87.6% of 1,342 rows; expected 88.1% to 92.9%."


def test_the_repos_file_is_valid_and_holds_the_accepted_lines(tmp_path):
    entries, problems = accepted.read()
    assert problems == []
    assert [(e.check, e.rule, e.until_gameweek) for e in entries] == [(MINUTES, RULE, 15), (POINTS, FWD_RULE, 20)]
    raw = json.loads(accepted.ACCEPTED_FILE.read_text(encoding="utf-8"))
    assert [e["accepted_on"] for e in raw["accepted"]] == ["2026-11-29", "2026-11-30"]
    # Before GW15's results: the minutes check's line is INFO. After them: PROBLEM again.
    assert statuses(accepted.apply([("PROBLEM", LINE)], MINUTES, entries=entries, problems=[],
                                   data_dir=tmp_path)) == ["INFO"]
    # Step 3d.1 (accepted 30 Nov 2026): rotation forwards' range line is INFO until GW20's results, in its own check only.
    assert statuses(accepted.apply([("PROBLEM", FWD_LINE)], POINTS, entries=entries, problems=[],
                                   data_dir=tmp_path)) == ["INFO"]
    assert statuses(accepted.apply([("PROBLEM", FWD_LINE)], MINUTES, entries=entries, problems=[],
                                   data_dir=tmp_path))[0] == "PROBLEM"


@pytest.mark.parametrize("name", accepted.CHECKS)
def test_every_check_ends_with_the_helper_under_its_own_name(name):
    module = importlib.import_module(name)
    assert f'accepted.finish(results, "{name}")' in inspect.getsource(module.main)
