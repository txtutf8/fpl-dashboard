"""Step 1.9: FPL's price forecast on the page (docs/steps/step-1.9-price-changes.md, chunks 2 and 3).
The Players list (step 11.1f; step 11e and before it the Projections table): "▲ tonight", "▼ tonight" or "locked"
next to the name, a sort by price change, a line with the hour. The score: Advanced › Price tonight (step 11.1f, lean
decision 10; before it Record's row and the Track record's card). Fake world: fake_app.py (7 players, prices at 10:07
UTC)."""

from html import escape

import pandas as pd
import pytest

import fake_app as fake
import fake_prices as fp
from app import projections_view as PV
from app import players_lean as PYL
from app import players_lean_render as PYLR
from app import sources
from src.fpl.record import prices

NOW = pd.Timestamp("2026-08-12T12:00Z")  # fake.FRESH: the forecast is for the night to 13 Aug


@pytest.fixture
def data(tmp_path):
    return fake.with_prices(fake.projection_data(), tmp_path)


def players_list(data) -> str:
    """Step 11.1f: the Players list's HTML at NOW, every position (the list shows one position at a time)."""
    return "".join(PYLR.players_list(PYL.rows(PYL.table(data, pos, now=NOW), PYL.DEFAULT_SORT))
                   for pos in PYL.POSITIONS)


def marks(rows: pd.DataFrame) -> dict:
    return dict(zip(rows["player_id"], rows["price_mark"]))


def test_the_marks_follow_fpls_forecast(data):
    """Striker 130%: rise. Mid One -120%: fall. Wall 110% but locked past tonight: locked. Sub 150% but calibrating:
    no mark. Keeper 50%: no mark."""
    rows = PV.table(data, now=NOW)
    assert marks(rows) == {11: "", 12: "", 21: "fall", 22: "", 31: "rise", 32: "", 41: "locked"}
    html = players_list(data)
    assert "<span class='pv-tg price'>▲ tonight</span>" in html  # step 11.1f: a tag next to the name
    assert "<span class='pv-tg price'>▼ tonight</span>" in html
    assert "<span class='pv-tg locked'>locked</span>" in html  # grey, as before
    assert html.count("tonight") == 2


def test_sort_by_price_change_highest_first(data):
    """By FPL's forecast for tonight: Sub 150 (calibrating, still sorted by FPL's number), Striker 130, Wall 110,
    Keeper 50, Back 0, Cheap Mid -30, Mid One -120."""
    assert "Price change" in PV.SORTS
    rows = PV.table(data, sort="Price change", now=NOW)
    assert rows["player_id"].tolist() == [32, 31, 41, 11, 12, 22, 21]
    assert rows["price_change"].tolist() == [150.0, 130.0, 110.0, 50.0, 0.0, -30.0, -120.0]


def test_a_player_with_no_forecast_sorts_last_and_has_no_mark(data):
    data.prices = data.prices[data.prices["player_id"] != 31]  # Striker is not in FPL's file
    rows = PV.table(data, sort="Price change", now=NOW)
    assert rows["player_id"].iloc[-1] == 31 and marks(rows)[31] == ""


def test_the_line_names_the_source_and_the_hour(data):
    assert PV.price_line(data, NOW) == "FPL's price forecast, 10:00 UTC."
    # Summer: UK midnight is 23:00 UTC. At 22:59 UTC the forecast is still for tonight; at 23:00 it has passed.
    assert PV.price_line(data, pd.Timestamp("2026-08-12T22:59Z")) == "FPL's price forecast, 10:00 UTC."
    assert "no marks" in PV.price_line(data, pd.Timestamp("2026-08-12T23:00Z"))


def test_a_file_from_before_the_last_change_shows_no_marks(data):
    """The collector stopped: at 01:00 on 13 Aug the newest file still forecasts the night that has passed."""
    later = pd.Timestamp("2026-08-13T01:00Z")
    assert set(PV.table(data, now=later)["price_mark"]) == {""}
    assert PV.price_line(data, later) == ("FPL's price forecast, Wed 12 Aug, 10:00 UTC: it is from before the last price "
                                          "change (00:00 UK time), so the list shows no marks.")


def test_no_price_file_gives_no_marks_and_says_so():
    data = fake.projection_data()
    assert data.prices is None
    rows = PV.table(data, now=NOW)
    assert set(rows["price_mark"]) == {""} and rows["price_change"].isna().all()
    assert PV.price_line(data, NOW) == "FPL's price forecast: no hour file saved yet."
    assert "tonight" not in players_list(data)


def test_sources_reads_only_the_newest_file(tmp_path):
    assert sources.newest_prices(tmp_path) is None
    fake.write_prices(tmp_path, (2026, 8, 12, 9, 7))
    fake.write_prices(tmp_path, (2026, 8, 12, 10, 7))
    p = sources.newest_prices(tmp_path)
    assert set(p["hour"]) == {pd.Timestamp("2026-08-12T10:00Z")} and len(p) == 7


def test_a_new_hour_file_changes_the_projection_key(tmp_path):
    """The page makes its tables again when a new price file arrives (and every hour anyway)."""
    now = pd.Timestamp("2026-08-12T10:30Z")
    before = sources.projection_key(tmp_path, now)
    fake.write_prices(tmp_path)
    assert sources.projection_key(tmp_path, now) != before


# ---------- the score: Advanced › Price tonight (step 11.1f; step 11.1c: Record's row; before: the Track record card) --

def row_html(score) -> str:
    return PYLR.score(PYL.score_view(score))


def nights(tmp_path):
    """Night of 12 Aug (summer: UK midnight = 23:00 UTC): Striker rose as forecast, Mid One did not fall."""
    E = fp.element
    fp.write(tmp_path, fp.at(2026, 8, 12, 22), [E(31, 90, 130, 5), E(21, 80, -120, -5), E(11, 50, 10, 1)])
    fp.write(tmp_path, fp.at(2026, 8, 13, 3), [E(31, 91, 0), E(21, 80, 0), E(11, 51, 0)])
    return prices.score(tmp_path)


def test_the_score_shows_the_nights_and_the_likelihood_table(tmp_path):
    html = row_html(nights(tmp_path))
    assert escape("HOW GOOD IS FPL'S FORECAST") in html
    # Striker rose as forecast; Mid One did not fall; Keeper rose with no forecast: 2 real changes, 1 seen
    assert escape("1 night scored, Wed 12 Aug. FPL tipped 2 changes; 2 changes happened.") in html
    assert ">1 of 2</b><span>real changes it saw coming (50%)" in html
    assert ">1 of 2</b><span>changes it tipped that happened (50%)" in html
    assert "Wed 12 Aug" in html and "Happened" in html and "Foreseen" in html
    assert "1 of 2 (50%)" in html  # happened: 1 of the 2 forecast changes
    assert "Per likelihood" in html and "+5" in html and "−5" not in html.split("Per likelihood")[0][-10:]
    assert "Locked players have no forecast change" in html


def test_the_score_before_any_night_and_while_loading(tmp_path):
    assert "Loading" in row_html(None)
    html = row_html(prices.score(tmp_path))
    assert "No night scored yet" in html and "The newest nights" not in html


def test_a_night_that_is_not_scored_says_why(tmp_path):
    fp.write(tmp_path, fp.at(2026, 8, 12, 22), [fp.element(31, 90, 130, 5)])
    fp.write(tmp_path, fp.at(2026, 8, 13, 1), [fp.element(31, 91, 0)])  # before 03:00 UK: waiting
    html = row_html(prices.score(tmp_path))
    assert "waiting for a file 3 hours or more after midnight" in html
