"""Step 11d: the two readers Week adds to app/sources.py.

saved_results: a finished gameweek's saved file, in step 4.5's form, so step 4.5's own function scores it.
average_score: FPL's average manager's points, final only when FPL marks the gameweek finished and checked.
A hand-made squad of 15 player IDs (the first 15 in the saved file), never a real manager's team.
"""

import gzip
import json
from pathlib import Path

import pandas as pd
import pytest

from app import sources
from src.fpl import live as L

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"


def newest_saved_gameweek() -> int | None:
    files = sorted((DATA / "gameweeks").glob("gw*.json.gz"))
    return int(files[-1].name[2:4]) if files else None


@pytest.mark.skipif(newest_saved_gameweek() is None, reason="no saved gameweek in data/")
def test_saved_results_score_like_step_4_5():
    gw = newest_saved_gameweek()
    lv = sources.saved_results(gw, data_dir=DATA)
    assert lv.gameweek == gw and bool(lv.fixtures["finished"].all())
    with gzip.open(DATA / "gameweeks" / f"gw{gw:02d}.json.gz", "rt", encoding="utf-8") as f:
        answer = json.load(f)
    elements = answer["elements"] if isinstance(answer, dict) else answer
    points = {int(e["id"]): int(e["stats"]["total_points"]) for e in elements}
    ids = sorted(points)[:15]
    picks = pd.DataFrame({"player_id": ids, "slot": range(1, 16), "starting": [i < 11 for i in range(15)],
                          "captain": [i == 0 for i in range(15)]})
    s = L.team_so_far(picks, None, lv)
    assert s.points == sum(points[i] for i in ids[:11]) + points[ids[0]]  # the captain counts twice
    assert s.bench_points == sum(points[i] for i in ids[11:])
    assert s.done == 11  # every match of a saved gameweek has finished


def test_no_saved_file_gives_no_results(tmp_path):
    assert sources.saved_results(12, data_dir=tmp_path) is None


def season_file(folder: Path, events: list[dict]) -> Path:
    daily = folder / "daily"
    daily.mkdir(parents=True, exist_ok=True)
    path = daily / "2026-12-05-season.json.gz"
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump({"events": events, "teams": []}, f)
    return path


def test_the_average_is_final_only_when_fpl_checked_the_gameweek(tmp_path):
    season_file(tmp_path, [
        {"id": 12, "average_entry_score": 50, "finished": True, "data_checked": True},
        {"id": 13, "average_entry_score": 48, "finished": True, "data_checked": False},
        {"id": 14, "average_entry_score": 0, "finished": False, "data_checked": False}])
    assert sources.average_score(12, data_dir=tmp_path) == (50, True)
    assert sources.average_score(13, data_dir=tmp_path) == (48, False)  # the card says "provisional"
    assert sources.average_score(14, data_dir=tmp_path) == (None, False)  # FPL gives 0 before any result
    assert sources.average_score(15, data_dir=tmp_path) == (None, False)


def test_no_season_file_gives_no_average(tmp_path):
    assert sources.average_score(12, data_dir=tmp_path) == (None, False)
