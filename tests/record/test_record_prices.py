"""Step 1.9: the score of FPL's price forecast (docs/steps/step-1.9-price-changes.md, chunk 3).
Fake hours with known changes, written by the collector itself (tests/load/fake_prices.py)."""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "load"))

import fake_prices as fp  # noqa: E402
from src.fpl.record import check, prices  # noqa: E402

E = fp.element


def ts(text: str) -> pd.Timestamp:
    return pd.Timestamp(text, tz="UTC")


@pytest.fixture
def three_nights(tmp_path):
    """Nights of 1, 2 and 3 Dec 2026 (winter: UK midnight = 00:00 UTC).
    Night 1: FPL forecasts 1 (rise, lik 5), 2 (fall, lik -5) and 4 (rise, lik 5). Real: 1 rose, 2 fell, 3 rose (lik 2),
             4 stayed. Player 5 is locked past midnight with 150%: no forecast change. Player 6 is calibrating.
             Player 7 is new after midnight. An earlier file (14:07) forecast player 3 to rise: only the last counts.
             The new prices first show in the 01:41 file. The 00:07 file still has the old prices.
    Night 2: its forecast file is the 03:07 file of 2 Dec. No file on 3 Dec: no file for the real change.
    Night 3: no file between 3 Dec 00:00 and 4 Dec 00:00, so no forecast file. The 4 Dec 05:07 file is after it.
    The 4 Dec 22:07 file forecasts the night of 4 Dec: its midnight is still ahead, so it is not a night yet."""
    d = tmp_path
    fp.write(d, fp.at(2026, 12, 1, 14), [E(1, 50, 90, 3), E(2, 60, -50, -2), E(3, 70, 140, 5), E(4, 80, 20, 1)])
    fp.write(d, fp.at(2026, 12, 1, 23), [E(1, 50, 120, 5), E(2, 60, -110, -5), E(3, 70, 60, 2), E(4, 80, 150, 5),
                                         E(5, 90, 150, 5, locked="2026-12-03T15:00:00Z"),
                                         E(6, 55, 150, 5, calibrating=True)])
    old = [E(1, 50, 0), E(2, 60, 0), E(3, 70, 0), E(4, 80, 0), E(5, 90, 0), E(6, 55, 0)]
    new = [E(1, 51, 0), E(2, 59, 0), E(3, 71, 0), E(4, 80, 0), E(5, 90, 0), E(6, 56, 0), E(7, 45, 0)]
    fp.write(d, fp.at(2026, 12, 2, 0), old)  # 00:07: the change deadline has passed, the prices have not moved
    fp.write(d, fp.at(2026, 12, 2, 1, 41), new)  # the new prices show
    fp.write(d, fp.at(2026, 12, 2, 3), new)  # 03:07: the score's file for the real change of night 1
    fp.write(d, fp.at(2026, 12, 4, 5), [E(1, 52, 0)])
    fp.write(d, fp.at(2026, 12, 4, 22), [E(1, 52, 130, 5)])
    return d


def test_each_night_is_scored_against_the_real_change(three_nights):
    s = prices.score(three_nights)
    n = s.nights.set_index("night")
    assert list(n.index) == ["2026-12-01", "2026-12-02", "2026-12-03"]  # not 4 Dec: its midnight is ahead
    one = n.loc["2026-12-01"]
    assert one["status"] == "scored" and one["midnight"] == ts("2026-12-02 00:00")
    assert one["before_hour"] == ts("2026-12-01 23:00") and one["after_hour"] == ts("2026-12-02 03:00")
    assert one["first_seen"] == ts("2026-12-02 01:00")  # the 00:07 file still had the old prices
    assert one["players"] == 6  # player 7 is only in the after file
    assert (one["forecast_rises"], one["forecast_falls"], one["real_rises"], one["real_falls"]) == (2, 1, 3, 1)
    assert one["hits"] == 2  # 1 rose and 2 fell as forecast; 4 did not rise; 3 and 6 rose without a forecast
    assert one["happened_share"] == pytest.approx(2 / 3) and one["forecast_share"] == pytest.approx(2 / 4)
    assert n.loc["2026-12-02", "status"] == prices.NOT_SCORED["no_after"]
    assert n.loc["2026-12-02", "before_hour"] == ts("2026-12-02 03:00") and pd.isna(n.loc["2026-12-02", "after_hour"])
    assert n.loc["2026-12-03", "status"] == prices.NOT_SCORED["no_before"]
    assert n.loc["2026-12-03", "after_hour"] == ts("2026-12-04 05:00")


def test_totals_and_the_share_per_likelihood(three_nights):
    s = prices.score(three_nights)
    t = s.total
    assert (t["nights"], t["not_scored"], t["forecasts"], t["real_changes"], t["hits"]) == (1, 2, 3, 4, 2)
    assert t["first_night"] == t["last_night"] == "2026-12-01"
    lk = s.likelihood.set_index("likelihood")
    assert list(lk.index) == [-5, 2, 5]  # tonight's likelihood in the 23:07 file
    assert (lk.loc[5, "forecasts"], lk.loc[5, "hits"], lk.loc[5, "real_changes"]) == (2, 1, 2)  # 1 hit, 4 missed, 6 rose
    assert lk.loc[5, "happened_share"] == 0.5 and lk.loc[5, "forecast_share"] == 0.5
    assert (lk.loc[-5, "forecasts"], lk.loc[-5, "hits"]) == (1, 1)
    assert lk.loc[2, "real_changes"] == 1 and lk.loc[2, "forecast_share"] == 0.0 and pd.isna(lk.loc[2, "happened_share"])
    assert prices.summary(s) == ("1 night scored (2026-12-01). 2 of FPL's 3 forecast changes happened (67%). "
                                 "FPL forecast 2 of the 4 real changes (50%).")


def test_a_locked_or_calibrating_player_has_no_forecast_change(three_nights):
    """Player 5 (locked past midnight, 150%) stayed: no miss. Player 6 (calibrating, 150%) rose: not forecast."""
    s = prices.score(three_nights)
    assert s.total["forecast_rises"] == 2  # players 1 and 4, not 5 or 6


def test_as_of_hides_later_files(three_nights):
    """At 02:00 on 2 Dec the night of 1 Dec waits for a file 3 hours or more after midnight."""
    s = prices.score(three_nights, as_of="2026-12-02T02:00Z")
    assert s.nights["night"].tolist() == ["2026-12-01"]
    assert s.nights["status"].iloc[0] == prices.NOT_SCORED["waiting"] and s.total["nights"] == 0


def test_a_night_with_no_file_after_it_is_named(tmp_path):
    """The collector stopped after midnight until the next evening: no file between 03:00 and the next midnight."""
    fp.write(tmp_path, fp.at(2026, 12, 1, 23), [E(1, 50, 120, 5)])
    fp.write(tmp_path, fp.at(2026, 12, 2, 1), [E(1, 51, 0)])
    fp.write(tmp_path, fp.at(2026, 12, 3, 4), [E(1, 51, 0)])
    n = prices.score(tmp_path).nights.set_index("night")
    assert n.loc["2026-12-01", "status"] == prices.NOT_SCORED["no_after"]


def test_summer_midnight_is_23_utc(tmp_path):
    """UK midnight in summer is 23:00 UTC. A file at 22:30 UTC is before it; one at 23:30 UTC is after it."""
    fp.write(tmp_path, fp.at(2027, 4, 10, 22, 30), [E(1, 50, 120, 5)])
    fp.write(tmp_path, fp.at(2027, 4, 10, 23, 30), [E(1, 50, 0)])  # after midnight, before the 3 hours
    fp.write(tmp_path, fp.at(2027, 4, 11, 2, 7), [E(1, 51, 0)])  # 03:07 UK time
    n = prices.score(tmp_path).nights
    r = n[n["status"] == "scored"].iloc[0]
    assert r["night"] == "2027-04-10" and r["midnight"] == ts("2027-04-10 23:00")
    assert r["after_hour"] == ts("2027-04-11 02:00") and r["hits"] == 1


def test_no_files_gives_an_empty_score(tmp_path):
    s = prices.score(tmp_path)
    assert s.nights.empty and s.likelihood.empty and s.total["nights"] == 0 and s.newest is None
    assert list(s.nights.columns) == list(prices.NIGHT_COLUMNS)
    assert prices.summary(s).startswith("no night scored yet")


def test_no_night_before_the_first_file_and_none_ahead(tmp_path):
    """The record starts with the first file: the night before it is not listed as 'not scored'.
    Tonight is not a night yet: its midnight is ahead."""
    fp.write(tmp_path, fp.at(2026, 12, 1, 17), [E(1, 50, 0)])
    assert prices.score(tmp_path).nights.empty
    fp.write(tmp_path, fp.at(2026, 12, 2, 1), [E(1, 50, 0)])
    assert prices.score(tmp_path).nights["night"].tolist() == ["2026-12-01"]


def test_the_step_4_check_prints_the_totals_as_info(three_nights):
    s = prices.score(three_nights)
    lines = check.check_prices(s)
    assert [k for k, _ in lines] == ["INFO", "INFO", "INFO"]
    assert lines[0][1].startswith("FPL's price forecast (step 1.9): 1 night scored")
    assert "the new prices first showed in the 01:00 UTC file" in lines[1][1]
    assert ("2 nights are not scored: 2026-12-02: no hour file between 3 hours after midnight and the next "
            "midnight; 2026-12-03: no hour file between the night before and midnight.") in lines[2][1]
    empty = check.check_prices(prices.score(three_nights / "none"))
    assert [k for k, _ in empty] == ["INFO"] and "no night scored yet" in empty[0][1]
