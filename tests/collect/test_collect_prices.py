"""Step 1.9: the collector saves FPL's price forecast every hour (docs/steps/step-1.9-price-changes.md, chunk 1).

The first run in each UTC hour writes data/prices/YYYY-MM-DD/HH.csv.gz. A later run in the same hour writes nothing.
The step 1 check reads the newest file: a field that FPL drops is empty in every row, and that is a PROBLEM.
"""

import csv
import gzip
import io
import json
import random
from datetime import datetime, timezone
from pathlib import Path

import pytest

from src.fpl.collect import check
from src.fpl.collect import collector as collect

REAL_DATA = Path(collect.DATA_DIR)
COLUMNS = ["player_id", "code", "now_cost", "price_change_percent", "price_change_hourly_rate",
           "price_change_locked_until", "price_change_calibrating", "projected_percent_0", "likelihood_0",
           "projected_percent_1", "likelihood_1", "projected_percent_2", "likelihood_2", "transfers_in_event",
           "transfers_out_event", "selected_by_percent", "fetched_at"]  # the step file's list, in its order


def saved_answer() -> dict:
    """FPL's real answer: bootstrap-static from the newest deadline copy in data/ (frozen files)."""
    copies = sorted((REAL_DATA / "deadlines").glob("gw*/bootstrap.json.gz"))
    assert copies, "no deadline copy in data/deadlines: the test needs one saved FPL answer"
    with gzip.open(copies[-1], "rt", encoding="utf-8") as fh:
        return json.load(fh)


def rows(path: Path) -> list[dict]:
    with gzip.open(path, "rt", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def at(hour: int, minute: int) -> datetime:
    return datetime(2026, 12, 3, hour, minute, tzinfo=timezone.utc)


def fake_fpl(monkeypatch, boot: dict) -> list[str]:
    """FPL answers with boot; no deadline in the window, no finished gameweek to save, no daily files."""
    calls = []

    def fetch(path, retries=3):
        calls.append(path)
        return [] if path == "fixtures" else boot

    monkeypatch.setattr(collect, "fetch_json", fetch)
    monkeypatch.setattr(collect, "DAILY_HOUR_UTC", 25)
    return calls


def test_first_run_of_the_hour_writes_the_file_and_a_second_run_writes_nothing(tmp_path, monkeypatch):
    """Done when, line 1: with a saved FPL answer (every player of the newest deadline copy)."""
    boot = saved_answer()
    boot["events"] = []  # no deadline copy, no results: only the price file
    fake_fpl(monkeypatch, boot)
    n = len(boot["elements"])
    assert collect.run(now=at(17, 7), data_dir=tmp_path) == [f"price forecast 2026-12-03 17:00 UTC ({n:,} players)"]
    path = tmp_path / "prices" / "2026-12-03" / "17.csv.gz"
    before = path.read_bytes()
    assert collect.run(now=at(17, 53), data_dir=tmp_path) == []  # the same hour: nothing
    assert path.read_bytes() == before  # never changed
    assert collect.run(now=at(18, 7), data_dir=tmp_path) == [f"price forecast 2026-12-03 18:00 UTC ({n:,} players)"]
    assert sorted(p.name for p in path.parent.iterdir()) == ["17.csv.gz", "18.csv.gz"]
    saved = rows(path)
    assert len(saved) == n and len({r["player_id"] for r in saved}) == n  # one row per player
    assert list(saved[0]) == COLUMNS
    assert {r["fetched_at"] for r in saved} == {"2026-12-03T17:07:00Z"}
    # The values are FPL's own, offset by offset.
    first = boot["elements"][0]
    proj = {p["offset"]: p for p in first["price_change_projections"]}
    assert saved[0]["player_id"] == str(first["id"]) and saved[0]["now_cost"] == str(first["now_cost"])
    assert saved[0]["projected_percent_2"] == str(proj[2]["projected_percent"])
    assert saved[0]["likelihood_0"] == str(proj[0]["likelihood"])
    # Every field has values in the real answer: the step 1 check is OK.
    assert [s for s, _ in check.check_prices(tmp_path)] == ["OK"]


def test_the_gzip_header_holds_the_save_time(tmp_path, monkeypatch):
    """Step 2 reads the save time from the header, as for the daily files."""
    fake_fpl(monkeypatch, {"events": [], "elements": [{"id": 1, "now_cost": 50}]})
    collect.run(now=at(9, 41), data_dir=tmp_path)
    path = tmp_path / "prices" / "2026-12-03" / "09.csv.gz"
    assert int.from_bytes(path.read_bytes()[4:8], "little") == int(at(9, 41).timestamp())


def test_the_hour_is_utc(tmp_path):
    """A clock in another zone saves under its UTC hour."""
    from datetime import timedelta
    oslo = datetime(2026, 12, 3, 19, 50, tzinfo=timezone(timedelta(hours=1)))
    assert collect.price_path(tmp_path, oslo) == tmp_path / "prices" / "2026-12-03" / "18.csv.gz"


def test_projections_are_matched_by_offset_and_a_missing_one_is_empty(tmp_path):
    el = {"id": 7, "now_cost": 60, "price_change_projections": [
        {"offset": 2, "projected_percent": "-3.0", "likelihood": -1},
        {"offset": 0, "projected_percent": "101.5", "likelihood": 5}]}  # no offset 1, and not in order
    collect.save_prices({"elements": [el]}, at(10, 0), tmp_path)
    (r,) = rows(collect.price_path(tmp_path, at(10, 0)))
    assert (r["projected_percent_0"], r["likelihood_0"]) == ("101.5", "5")
    assert (r["projected_percent_1"], r["likelihood_1"]) == ("", "")
    assert (r["projected_percent_2"], r["likelihood_2"]) == ("-3.0", "-1")


def test_a_dropped_field_is_empty_and_the_check_says_problem(tmp_path, monkeypatch):
    """FPL drops price_change_hourly_rate. The collector saves it empty and does not stop. The step 1 check: PROBLEM."""
    boot = saved_answer()
    boot["events"] = []
    for el in boot["elements"]:
        el.pop("price_change_hourly_rate", None)
    fake_fpl(monkeypatch, boot)
    assert collect.run(now=at(11, 7), data_dir=tmp_path)[0].startswith("price forecast")
    assert {r["price_change_hourly_rate"] for r in rows(collect.price_path(tmp_path, at(11, 7)))} == {""}
    res = check.check_prices(tmp_path)
    assert [s for s, _ in res] == ["PROBLEM"]
    assert "price_change_hourly_rate is empty in every row (FPL may have renamed or dropped it)" in res[0][1]


def test_a_renamed_projection_list_is_a_problem_too(tmp_path):
    """FPL renames price_change_projections: the six projection columns are empty in every row."""
    boot = saved_answer()
    for el in boot["elements"]:
        el["price_change_forecasts"] = el.pop("price_change_projections")
    collect.save_prices(boot, at(12, 7), tmp_path)
    text = " ".join(t for _, t in check.check_prices(tmp_path))
    assert "PROBLEM" in [s for s, _ in check.check_prices(tmp_path)]
    for col in ("projected_percent_0", "likelihood_2"):
        assert f"{col} is empty in every row" in text


def test_no_locked_player_is_not_a_problem(tmp_path):
    """price_change_locked_until is empty for every player who is not locked. All can be unlocked."""
    boot = saved_answer()
    for el in boot["elements"]:
        el["price_change_locked_until"] = None
    collect.save_prices(boot, at(13, 7), tmp_path)
    assert [s for s, _ in check.check_prices(tmp_path)] == ["OK"]


def test_fpl_down_leaves_the_hour_missing(tmp_path, monkeypatch, capsys):
    """Edge case: around a deadline FPL may not answer ("The game is being updated"). No file; the run fails."""
    def down(path, retries=3):
        raise RuntimeError("Failed to fetch bootstrap-static: 503")

    monkeypatch.setattr(collect, "fetch_json", down)
    assert collect.main(["--now", "2026-12-03T14:07Z", "--data-dir", str(tmp_path)]) == 1
    assert not (tmp_path / "prices").exists()


def test_an_answer_with_no_players_writes_nothing(tmp_path):
    """The next run in the same hour can still write the file."""
    out = collect.save_prices({"elements": []}, at(15, 7), tmp_path)
    assert out[0].startswith("INFO: price forecast 2026-12-03 15:00 UTC: FPL's answer has no players")
    assert not collect.price_path(tmp_path, at(15, 7)).exists()
    assert collect.save_prices({"elements": [{"id": 1}]}, at(15, 23), tmp_path) == [
        "price forecast 2026-12-03 15:00 UTC (1 player)"]


def test_a_new_player_starts_his_history_in_his_first_file(tmp_path):
    collect.save_prices({"elements": [{"id": 1}]}, at(16, 7), tmp_path)
    collect.save_prices({"elements": [{"id": 1}, {"id": 900}]}, at(17, 7), tmp_path)
    assert [r["player_id"] for r in rows(collect.price_path(tmp_path, at(16, 7)))] == ["1"]
    assert [r["player_id"] for r in rows(collect.price_path(tmp_path, at(17, 7)))] == ["1", "900"]


# ---------- the step 1 check ----------

def test_check_says_info_before_the_first_file(tmp_path):
    assert check.check_prices(tmp_path) == [("INFO", "Price forecast: no hour file yet. From step 1.9 the first "
                                                      "collector run in each UTC hour saves one.")]


def test_check_counts_missing_hours_as_info(tmp_path):
    """GitHub skips timed runs: 2 of 5 hours have no file. INFO, not PROBLEM."""
    boot = saved_answer()
    for h in (8, 9, 12):
        collect.save_prices(boot, at(h, 7), tmp_path)
    res = check.check_prices(tmp_path)
    assert [s for s, _ in res] == ["OK", "INFO"]
    assert "3 hour files on 1 day" in res[0][1]
    assert "2 of 5 hours from 2026-12-03 08:00 to 2026-12-03 12:00 UTC have no file" in res[1][1]


def test_check_reads_only_the_newest_file(tmp_path):
    """An old broken file is frozen: only the newest counts, or the check would stay red for ever."""
    boot = saved_answer()
    broken = json.loads(json.dumps(boot))
    for el in broken["elements"]:
        el.pop("now_cost")
    collect.save_prices(broken, at(8, 7), tmp_path)
    assert "PROBLEM" in [s for s, _ in check.check_prices(tmp_path)]
    collect.save_prices(boot, at(9, 7), tmp_path)
    assert [s for s, _ in check.check_prices(tmp_path)] == ["OK"]


def test_check_finds_a_file_in_the_wrong_hour_and_a_missing_column(tmp_path):
    path = tmp_path / "prices" / "2026-12-03" / "10.csv.gz"
    collect.write_text_gz(path, "player_id,now_cost,fetched_at\n1,50,2026-12-03T11:07:00Z\n")
    text = " ".join(t for _, t in check.check_prices(tmp_path))
    assert "it has no column code" in text
    assert "fetched_at is not in the file's hour in 1 of 1 rows" in text


def test_run_checks_includes_the_price_check(tmp_path):
    assert any(t.startswith("Price forecast:") for _, t in check.run_checks(tmp_path))


def test_one_hour_file_stays_about_16_kb():
    """The step's size rule: under 100 MB per season. One hour file of FPL's real answer is about 16 KB: 0.39 MB a
    day, about 114 MB for a full season of 24 files a day (over the limit: the chat decides how often to save; step
    file, "Size"). This test catches a file that grows by surprise."""
    boot = saved_answer()
    text = collect.price_rows(boot["elements"], at(17, 7))
    size = len(gzip.compress(text.encode("utf-8"), 9))
    assert size < 25_000, f"one hour file is {size:,} bytes"


def test_rows_survive_any_order_of_fpls_list():
    """The file follows FPL's order; the loader sorts. Shuffling FPL's list gives the same rows."""
    els = saved_answer()["elements"][:30]
    shuffled = random.Random(1).sample(els, len(els))
    a = list(csv.DictReader(io.StringIO(collect.price_rows(els, at(17, 7)))))
    b = list(csv.DictReader(io.StringIO(collect.price_rows(shuffled, at(17, 7)))))
    assert sorted(a, key=lambda r: int(r["player_id"])) == sorted(b, key=lambda r: int(r["player_id"]))


@pytest.mark.parametrize("calibrating", [True, False])
def test_calibrating_is_saved_as_fpl_gives_it(tmp_path, calibrating):
    collect.save_prices({"elements": [{"id": 1, "price_change_calibrating": calibrating}]}, at(18, 7), tmp_path)
    assert rows(collect.price_path(tmp_path, at(18, 7)))[0]["price_change_calibrating"] == str(calibrating)
