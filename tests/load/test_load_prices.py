"""Step 1.9: step 2's prices table (docs/steps/step-1.9-price-changes.md, chunk 2): FPL's hourly price forecast,
with as_of (no look-ahead). The hour files are written by the collector itself (fake_prices.py)."""

import gzip

import pandas as pd
import pytest

import fake_prices as fp
from src.fpl import load
from src.fpl.collect import collector

UTC = "UTC"


def ts(text: str) -> pd.Timestamp:
    return pd.Timestamp(text, tz=UTC)


@pytest.fixture
def data(tmp_path):
    """Two hour files on 1 Dec 2026: 17:07 and 22:41 UTC. Player 3 is new in the second file."""
    fp.write(tmp_path, fp.at(2026, 12, 1, 17, 7), [fp.element(1, 50, 120.0, 5), fp.element(2, 62, -105.5, -5)])
    fp.write(tmp_path, fp.at(2026, 12, 1, 22, 41), [fp.element(1, 50, 130.0, 5), fp.element(2, 62, -99.9, -4),
                                                    fp.element(3, 45, 0.0)])
    return tmp_path


def test_the_table_has_the_contract_columns_and_types(data):
    t = load.prices(data_dir=data)
    assert list(t.columns) == list(load.loader.COLUMNS["prices"])
    assert {c: str(t[c].dtype) for c in t.columns} == load.loader.COLUMNS["prices"]
    assert len(t) == 5 and list(t["hour"].unique()) == [ts("2026-12-01 17:00"), ts("2026-12-01 22:00")]
    first = t.iloc[0]
    assert first["price"] == 5.0 and first["player_code"] == 9001
    assert first["projected_percent_0"] == 120.0 and first["likelihood_0"] == 5
    assert first["price_change_percent"] == 108.0 and first["price_change_hourly_rate"] == 100.0
    assert first["transfers_in_event"] == 1001 and first["selected_pct"] == 12.5
    assert first["calibrating"] is False or first["calibrating"] == False  # noqa: E712 (pandas BooleanDtype)
    assert first["saved_at"] == ts("2026-12-01 17:07") and first["next_change"] == ts("2026-12-02 00:00")


def test_as_of_hides_a_file_saved_later(data):
    """No look-ahead: at 22:00 the 22:41 file does not exist yet."""
    assert set(load.prices(as_of="2026-12-01T22:00Z", data_dir=data)["hour"]) == {ts("2026-12-01 17:00")}
    assert len(load.prices(as_of="2026-12-01T22:41Z", data_dir=data)) == 5  # from its save time on
    assert load.prices(as_of="2026-12-01T17:06Z", data_dir=data).empty
    assert len(load.price_files(as_of="2026-12-01T22:00Z", data_dir=data)) == 1


def test_hours_reads_only_those_files(data):
    newest = load.price_files(data_dir=data)["hour"].max()
    t = load.prices(data_dir=data, hours=newest)
    assert set(t["hour"]) == {newest} and sorted(t["player_id"]) == [1, 2, 3]
    assert load.prices(data_dir=data, hours=[ts("2026-12-01 03:00")]).empty


def test_a_header_with_no_time_in_its_hour_counts_from_the_end_of_the_hour(tmp_path):
    """The safe side: a file with a wrong header time counts as known only when its hour is over."""
    path = tmp_path / "prices" / "2026-12-01" / "09.csv.gz"
    path.parent.mkdir(parents=True)
    text = collector.price_rows([fp.element(1, 50, 0.0)], fp.at(2026, 12, 1, 9, 7))
    path.write_bytes(gzip.compress(text.encode("utf-8"), mtime=0))  # no time in the header
    f = load.price_files(data_dir=tmp_path)
    assert f["saved_at"].tolist() == [ts("2026-12-01 10:00")]
    assert load.prices(as_of="2026-12-01T09:30Z", data_dir=tmp_path).empty


def test_other_files_in_the_folder_are_ignored(data):
    (data / "prices" / "2026-12-01" / "notes.txt").write_text("x")
    (data / "prices" / "2026-12-01" / "25.csv.gz").write_bytes(b"x")
    (data / "prices" / "old").mkdir()
    assert len(load.price_files(data_dir=data)) == 2


def test_no_price_folder_gives_empty_tables(tmp_path):
    assert load.price_files(data_dir=tmp_path).empty
    t = load.prices(data_dir=tmp_path)
    assert t.empty and list(t.columns) == list(load.loader.COLUMNS["prices"])


@pytest.mark.parametrize("when,midnight", [
    ("2026-12-01T17:00Z", "2026-12-02T00:00Z"),  # winter: 00:00 UTC
    ("2026-12-01T00:00Z", "2026-12-02T00:00Z"),  # at midnight itself: the next night
    ("2026-11-30T23:59:59Z", "2026-12-01T00:00Z"),
    ("2027-04-10T12:00Z", "2027-04-10T23:00Z"),  # summer: 23:00 UTC
    ("2027-04-10T23:00Z", "2027-04-11T23:00Z"),
    ("2027-03-28T00:30Z", "2027-03-28T23:00Z"),  # the clocks go forward that night (28 Mar 2027)
    ("2027-03-27T23:30Z", "2027-03-28T00:00Z"),  # before it: still winter
    ("2027-10-30T23:30Z", "2027-11-01T00:00Z"),  # the clocks go back on 31 Oct 2027
])
def test_the_next_price_change_is_uk_midnight(when, midnight):
    assert load.next_price_change(when) == pd.Timestamp(midnight)


def test_the_forecast_rule(tmp_path):
    """One rule for the page and the score: 100% or more = rise, -100% or less = fall; locked until after tonight =
    locked; calibrating = not ready; else none."""
    els = [fp.element(1, 50, 100.0, 4), fp.element(2, 50, 99.9, 4), fp.element(3, 50, -100.0, -4),
           fp.element(4, 50, -99.9, -4), fp.element(5, 50, 150.0, 5, locked="2026-12-04T19:30:05.06Z"),
           fp.element(6, 50, 150.0, 5, locked="2026-12-01T19:30:05Z"),  # the lock ends before tonight
           fp.element(7, 50, 150.0, 5, calibrating=True),
           fp.element(8, 50, 150.0, 5, locked="2026-12-05T10:00:00Z", calibrating=True), {"id": 9, "now_cost": 50}]
    fp.write(tmp_path, fp.at(2026, 12, 1, 18, 7), els)
    t = load.prices(data_dir=tmp_path).set_index("player_id")
    assert t["forecast"].to_dict() == {1: "rise", 2: "none", 3: "fall", 4: "none", 5: "locked", 6: "rise",
                                       7: "calibrating", 8: "locked", 9: "none"}
    assert t.loc[5, "locked_until"] == pd.Timestamp("2026-12-04T19:30:05.06Z")
    assert bool(t.loc[7, "calibrating"]) is True and pd.isna(t.loc[9, "calibrating"])


def test_a_field_fpl_dropped_stays_empty(tmp_path):
    """A dropped field is empty in the file: the table keeps it empty and never guesses."""
    el = fp.element(1, 50, 120.0, 5)
    el.pop("price_change_hourly_rate")
    el.pop("price_change_projections")
    fp.write(tmp_path, fp.at(2026, 12, 1, 18, 7), [el])
    r = load.prices(data_dir=tmp_path).iloc[0]
    assert pd.isna(r["price_change_hourly_rate"]) and pd.isna(r["projected_percent_0"]) and pd.isna(r["likelihood_1"])
    assert r["forecast"] == "none" and r["price"] == 5.0


def test_load_all_keeps_its_six_tables(data):
    """The prices table is not in load_all: by the season's end it holds about 7,000 hour files."""
    assert "prices" not in load.load_all.__code__.co_names
