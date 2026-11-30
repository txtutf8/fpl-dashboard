"""Step 5b: the one sanity rule for new player data (src/fpl/sanity.py; risks R2 and R14)."""

from datetime import datetime, timedelta, timezone

from src.fpl import sanity

NOW = datetime(2026, 12, 1, 17, 0, tzinfo=timezone.utc)
CLUBS = list(range(1, 21))


def test_empty_values():
    assert all(sanity.is_empty(v) for v in (None, "", "  ", float("nan")))
    assert not any(sanity.is_empty(v) for v in (0, 0.0, "0", "a", 75))


def test_a_field_used_by_some_rows_is_empty_only_when_no_row_has_it():
    rows = [{"news": ""}, {"news": "Knock"}, {}]
    assert sanity.empty_fields(rows, some_row=["news"]) == []
    assert sanity.empty_fields([{"news": ""}, {}], some_row=["news"]) == [
        "news is empty in every row (FPL may have renamed or dropped it)"]
    assert sanity.empty_fields([{"chance": 1}], some_row=["news"])  # a missing field is empty


def test_a_field_every_row_needs_is_empty_when_one_row_lacks_it():
    rows = [{"xpts": 1.2}, {"xpts": float("nan")}, {"xpts": 0.0}]
    assert sanity.empty_fields(rows, every_row=["xpts"]) == ["xpts is empty in 1 of 3 rows"]


def test_passes():
    assert sanity.problems(700, CLUBS, 690, 0.05, newest_at=NOW - timedelta(hours=5), now=NOW) == ([], [])


def test_the_limit_is_a_fall_not_a_rise():
    found, notes = sanity.problems(664, CLUBS, 700, 0.05)  # -5.1%
    assert found == ["the player count fell by 5.1% (700 players in the older data, 664 now); the limit is 5%"]
    assert sanity.problems(665, CLUBS, 700, 0.05) == ([], [])  # -5.0%: inside the limit
    found, notes = sanity.problems(740, CLUBS, 700, 0.05)
    assert found == [] and notes == ["the player count rose by 5.7% (700 players in the older data, 740 now): "
                                     "the older data missed players"]
    assert sanity.problems(631, CLUBS, 700, 0.10)[0] == []  # -9.9% is fine for the daily rule
    assert sanity.problems(629, CLUBS, 700, 0.10)[0]  # -10.1% is not


def test_no_older_data_skips_the_count():
    assert sanity.problems(10, CLUBS, None, 0.05) == ([], [])


def test_clubs():
    assert sanity.problems(700, CLUBS[:19] + ["", None], None, 0.05)[0] == ["19 of 20 clubs have players"]
    assert sanity.problems(700, CLUBS * 30, None, 0.05)[0] == []  # one club, many players


def test_age_only_with_a_clock():
    old = NOW - timedelta(hours=6)
    found, _ = sanity.problems(700, CLUBS, None, 0.05, newest_at=old, now=NOW)
    assert found == ["the newest data is 6.0 hours old (saved Tue 01 Dec 11:00 UTC); the limit is 6 hours"]
    assert sanity.problems(700, CLUBS, None, 0.05, newest_at=old)[0] == []


def test_empty_sentences_are_problems():
    assert sanity.problems(700, CLUBS, None, 0.05, ["x is empty"])[0] == ["x is empty"]


def test_the_model_fields_are_fpl_fields_and_step_2_columns():
    """The keys are FPL's names (the daily file), the values step 2's players columns (the save job)."""
    from src.fpl.collect.collector import DAILY_FIELDS
    from src.fpl.load.loader import COLUMNS
    assert set(sanity.MODEL_FIELDS) <= set(DAILY_FIELDS)
    assert set(sanity.MODEL_FIELDS.values()) <= set(COLUMNS["players"])
