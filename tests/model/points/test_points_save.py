"""Step 3d: the job that saves the projections before each deadline (save.py)."""

import gzip
import io
import json
from datetime import timedelta

import pandas as pd
import pytest

import fake_points as fake
from src.fpl import sanity
from src.fpl.model.points import confidence, engine, ranges, save

DL = fake.deadline(3)


@pytest.fixture(autouse=True)
def model_team_starts_later(monkeypatch, tmp_path):
    """Step 6a.1: these tests are about the projections. The fake world (4 clubs) cannot make a 15-player squad with
    3 per club, so the model team starts after its last gameweek here. Its own tests: test_points_save_model_team.py."""
    path = fake.optimizer_file(tmp_path, start_gameweek=38)
    monkeypatch.setattr(save.optimizer_settings, "SETTINGS_FILE", path)


def at(hours_before: float):
    return (DL - pd.Timedelta(hours=hours_before)).to_pydatetime()


@pytest.mark.parametrize("hours, exists, want", [
    (30, False, "wait"), (20, False, "save"), (20, True, "keep"), (2, True, "refresh"), (2, False, "save"),
    (0, True, "frozen"), (-1, False, "frozen"),
])
def test_decide(hours, exists, want):
    assert save.decide(at(hours), DL, exists) == want


def test_next_deadline():
    assert save.next_deadline(fake.gameweeks(), at(1)) == (3, DL)
    assert save.next_deadline(fake.gameweeks(), at(-1))[0] == 4
    assert save.next_deadline(fake.gameweeks(), fake.deadline(6) + timedelta(hours=1)) is None


def players(saved_hours_before: float = 5, drop: tuple = ()) -> pd.DataFrame:
    """The fake player list, with one doubtful player (step 5b: news and the chance are never empty in every row of
    a real list), saved this many hours before the deadline, without the players in drop."""
    plist = fake.player_list(DL - pd.Timedelta(hours=saved_hours_before))
    hit = plist["player_id"] == 15
    plist.loc[hit, ["status", "news"]] = ["d", "Knock - 75% chance of playing"]
    plist["chance_next"] = plist["chance_next"].mask(hit, 75)
    return plist[~plist["player_id"].isin(drop)].reset_index(drop=True)


def run(monkeypatch, tmp_path, hours_before, names=("main",), clock_hours=None, plist=None):
    """One run of the job at a fake time, with the fake world. clock_hours: the time at the write (default: now).
    plist: the player list (default: players()). The fake world has 4 clubs, not 20."""
    fake.install(monkeypatch, players=players() if plist is None else plist)
    monkeypatch.setattr(sanity, "CLUBS", len(fake.CLUBS))
    now = at(hours_before)
    write_time = at(clock_hours if clock_hours is not None else hours_before)

    def inputs(as_of, data_dir):
        return engine.live_inputs(now, data_dir)

    return save.run(now=now, data_dir=tmp_path / "data", variants_file=fake.variants_file(tmp_path, names),
                    clock=lambda: write_time, make_inputs=inputs)


def test_two_variants_save_separate_files_in_one_run(monkeypatch, tmp_path):
    lines = run(monkeypatch, tmp_path, 10, ("main", "assists-085"))
    files = {}
    for name in ("main", "assists-085"):
        csv_path, meta_path = save.file_paths(name, 3, tmp_path / "data")
        assert csv_path.exists() and meta_path.exists()
        files[name] = pd.read_csv(csv_path)
        meta = json.loads(meta_path.read_text())
        assert meta["variant"] == name and meta["gameweek"] == 3
        assert pd.Timestamp(meta["saved_at"]) < DL
        assert meta["rows"] == len(files[name])
        assert meta["ranges"] == ranges.settings() and meta["confidence"] == confidence.settings()  # step 3d.1
    assert set(files["main"]["variant"]) == {"main"} and set(files["assists-085"]["variant"]) == {"assists-085"}
    assert files["main"]["pts_assists"].sum() > files["assists-085"]["pts_assists"].sum()  # the one setting differs
    assert (files["main"]["pts_goals"] == files["assists-085"]["pts_goals"]).all()  # the same inputs
    assert sum("saved" in line for line in lines) == 2


def test_the_file_header_holds_the_save_time(monkeypatch, tmp_path):
    run(monkeypatch, tmp_path, 10)
    csv_path, _ = save.file_paths("main", 3, tmp_path / "data")
    with open(csv_path, "rb") as fh:
        head = fh.read(8)
    assert pd.Timestamp(int.from_bytes(head[4:8], "little"), unit="s", tz="UTC") == pd.Timestamp(at(10))
    with gzip.open(csv_path, "rt") as fh:
        assert fh.readline().strip().split(",") == list(engine.COLUMNS["projections"])


def test_nothing_is_saved_more_than_24_hours_before(monkeypatch, tmp_path):
    lines = run(monkeypatch, tmp_path, 30)
    assert not (tmp_path / "data" / "projections").exists()
    assert any("more than 24 hours" in line for line in lines)


def test_a_copy_is_kept_until_the_last_3_hours_then_refreshed(monkeypatch, tmp_path):
    run(monkeypatch, tmp_path, 10)
    csv_path, meta_path = save.file_paths("main", 3, tmp_path / "data")
    first = json.loads(meta_path.read_text())["saved_at"]
    lines = run(monkeypatch, tmp_path, 8)
    assert json.loads(meta_path.read_text())["saved_at"] == first and any("copy exists" in x for x in lines)
    lines = run(monkeypatch, tmp_path, 1)
    assert json.loads(meta_path.read_text())["saved_at"] != first and any("refreshed" in x for x in lines)


def test_nothing_is_written_once_the_deadline_has_passed(monkeypatch, tmp_path):
    run(monkeypatch, tmp_path, 1)
    csv_path, meta_path = save.file_paths("main", 3, tmp_path / "data")
    before = csv_path.read_bytes(), meta_path.read_text()
    # The run started before the deadline, the write comes after. Step 3e.1: the model clock is the run's start
    # (before the deadline); the guard reads the real clock at the write.
    lines = run(monkeypatch, tmp_path, 0.5, clock_hours=-0.01)
    assert (csv_path.read_bytes(), meta_path.read_text()) == before
    assert any("frozen" in line for line in lines)


def test_a_run_after_the_deadline_works_on_the_next_gameweek(monkeypatch, tmp_path):
    run(monkeypatch, tmp_path, 1)
    csv_path, _ = save.file_paths("main", 3, tmp_path / "data")
    before = csv_path.read_bytes()
    lines = run(monkeypatch, tmp_path, -2)  # 2 hours after the GW3 deadline: GW4 is 166 hours away
    assert csv_path.read_bytes() == before
    assert lines[0].startswith("Next deadline: GW4")


def test_a_variant_that_starts_later_saves_nothing(monkeypatch, tmp_path):
    fake.install(monkeypatch)
    path = fake.variants_file(tmp_path, ("main", "later"))
    data = json.loads(path.read_text())
    data["variants"][1]["start_gameweek"] = 5
    path.write_text(json.dumps(data))
    lines = save.run(now=at(10), data_dir=tmp_path / "data", variants_file=path, clock=lambda: at(10),
                     make_inputs=lambda a, d: engine.live_inputs(at(10), d))
    assert not save.file_paths("later", 3, tmp_path / "data")[0].exists()
    assert any("starts at GW5" in line for line in lines)


def test_table_problems_find_a_broken_table():
    good = engine._frame("projections", [])
    assert save.table_problems(good) == []
    row = {c: 0.0 for c in engine.COLUMNS["projections"]}
    row.update(variant="main", player_id=1, made_for_gameweek=3, target_gameweek=3, fixture_id=1,
               opponent_team_id=2, home=1, p_0=0.5, p_90=0.5, xpts=1.0)  # parts add up to 0, not 1
    bad = engine._frame("projections", [row])
    assert "the parts do not add up to xpts" in save.table_problems(bad)
    assert save.table_problems(bad.drop(columns="xpts")) == ["the columns differ from the contract"]


# ---------- step 3e: the code version and the dry-run flags ----------

def test_meta_holds_the_checkouts_commit(monkeypatch, tmp_path):
    import subprocess
    run(monkeypatch, tmp_path, 10)
    _, meta_path = save.file_paths("main", 3, tmp_path / "data")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=save.load.DATA_DIR.parent, capture_output=True,
                          text=True).stdout.strip()
    assert len(head) == 40 and json.loads(meta_path.read_text())["code_version"] == head


def test_main_takes_the_clock_and_the_data_folder(monkeypatch, tmp_path, capsys):
    """--now sets both the job's time and its write clock; --data-dir the folder. Without them: now and data/."""
    seen = {}

    def fake_run(**kwargs):
        seen.update(kwargs, clock_value=kwargs["clock"]() if "clock" in kwargs else None)
        return ["done"]

    monkeypatch.setattr(save, "run", fake_run)
    assert save.main(["--now", "2026-12-01T17:00Z", "--data-dir", str(tmp_path)]) == 0
    want = pd.Timestamp("2026-12-01T17:00Z").to_pydatetime()
    assert seen["now"] == want and seen["clock_value"] == want and seen["data_dir"] == tmp_path
    assert "Dry run" in capsys.readouterr().out
    seen.clear()
    assert save.main([]) == 0
    assert "now" not in seen and "clock" not in seen and seen["data_dir"] == save.load.DATA_DIR


def test_parse_now_reads_utc():
    assert save.parse_now("2026-12-01T17:00") == pd.Timestamp("2026-12-01T17:00Z").to_pydatetime()


# ---------- step 3e.1: one model clock per save ----------

EPOCH = pd.Timestamp("2026-01-01", tz="UTC")


def clock_world(monkeypatch, real_start: pd.Timestamp) -> dict[str, list]:
    """The fake world, but each model step asks its own module for "now" (as_of=None), as the real steps do.
    Team goals drift by 0.000001 per hour of that clock, like step 3a's time decay. The real clock (pd.Timestamp.now)
    moves one second at each read, from real_start, as in a real run. Returns the clocks each module read."""
    from src.fpl.model import minutes, rates, teams
    from src.fpl.model.minutes import model as minutes_model
    from src.fpl.model.rates import model as rates_model
    from src.fpl.model.teams import model as teams_model

    fake.install(monkeypatch, players=players())
    monkeypatch.setattr(sanity, "CLUBS", len(fake.CLUBS))
    seen = {"teams": [], "rates": [], "minutes": [], "points engine": []}

    def spy(name, helper):
        def read(as_of):
            when = helper(as_of)
            if as_of is None:
                seen[name].append(when)
            return when
        return read

    def predictions(as_of=None, data_dir=None):
        when = spy("teams", teams_model._as_of)(as_of)
        table = fake.match_predictions()
        drift = (when - EPOCH).total_seconds() / 3600 * 1e-6
        table["home_goals_pred"] += drift
        table["away_goals_pred"] += drift
        return table

    def minute_probs(as_of=None, data_dir=None):
        spy("minutes", minutes_model._as_of)(as_of)
        return fake.minute_probs()

    def player_rates(as_of=None, data_dir=None):
        spy("rates", rates_model._as_of)(as_of)
        return fake.player_rates()

    monkeypatch.setattr(engine, "_as_of", spy("points engine", engine._as_of))
    monkeypatch.setattr(teams, "match_predictions", predictions)
    monkeypatch.setattr(minutes, "minute_probs", minute_probs)
    monkeypatch.setattr(rates, "player_rates", player_rates)
    ticks = []

    def real_now(cls, tz=None):
        value = real_start + pd.Timedelta(seconds=len(ticks))
        ticks.append(value)
        return value.tz_convert(tz) if tz is not None else value.tz_convert("UTC").tz_localize(None)

    monkeypatch.setattr(pd.Timestamp, "now", classmethod(real_now))
    return seen


def save_text(folder, name="main", gameweek=3) -> tuple[str, dict]:
    """The saved CSV as text (the gzip header holds the write time, so the bytes differ) and the meta."""
    csv_path, meta_path = save.file_paths(name, gameweek, folder)
    with gzip.open(csv_path, "rt", encoding="utf-8") as fh:
        return fh.read(), json.loads(meta_path.read_text())


def test_two_save_runs_with_the_same_model_clock_write_the_same_file(monkeypatch, tmp_path):
    """Two runs on the same data with the same model clock write the same CSV (every column) and the same
    model_clock, although the real clock ticks during each run and the second run is 10 minutes later.
    A run one second later writes another CSV: the test sees a gap of one second in the clock."""
    now = at(2)
    variants_file = fake.variants_file(tmp_path)
    runs = {"first": (now, 3, 30), "later": (now, 600, 660), "one second on": (now + timedelta(seconds=1), 3, 30)}
    out = {}
    for name, (job_now, real_from, write_after) in runs.items():
        clock_world(monkeypatch, pd.Timestamp(now) + pd.Timedelta(seconds=real_from))
        folder = tmp_path / name
        save.run(now=job_now, data_dir=folder, variants_file=variants_file,
                 clock=lambda w=write_after: now + timedelta(seconds=w))
        out[name] = save_text(folder)
    (first, meta), (later, later_meta), (other, other_meta) = out.values()
    assert first == later  # every column, every row
    assert meta["model_clock"] == later_meta["model_clock"] == "2026-08-28T15:30:00Z"  # the GW3 deadline - 2 h
    assert meta["saved_at"] != later_meta["saved_at"]  # the write times differ
    assert other != first and other_meta["model_clock"] == "2026-08-28T15:30:01Z"
    columns = pd.read_csv(io.StringIO(first)).columns
    differ = [c for c in columns if not pd.read_csv(io.StringIO(first))[c].equals(pd.read_csv(io.StringIO(other))[c])]
    assert "xpts" in differ  # one second of clock moves xpts: why the clock must be fixed and recorded


def test_each_model_module_reads_the_one_fixed_clock_during_a_save(monkeypatch, tmp_path):
    """Every clock read of the four model modules in a save run gets the one model clock, for both variants.
    The run starts just before a whole second: the clock is rounded down, so it is never later than the run.
    The real clock ticks during the run; saved_at is the write time, not the model clock."""
    from src.fpl.model import clock

    now = at(2) + timedelta(microseconds=999_999)
    seen = clock_world(monkeypatch, pd.Timestamp(now) + pd.Timedelta(seconds=5))
    names = ("main", "assists-085")
    lines = save.run(now=now, data_dir=tmp_path / "data", variants_file=fake.variants_file(tmp_path, names),
                     clock=lambda: now + timedelta(seconds=40))
    assert sum("saved" in line for line in lines) == 2, lines
    want = pd.Timestamp(at(2))
    assert {name: set(times) for name, times in seen.items()} == {name: {want} for name in seen}
    metas = [save_text(tmp_path / "data", name)[1] for name in names]
    assert [m["model_clock"] for m in metas] == [clock.text(want)] * 2  # two variants, one clock
    assert metas[0]["saved_at"] == "2026-08-28T15:30:40Z"
    assert clock.fixed_value() is None  # after the run: the real clock again
    assert save.parse_now("2026-12-01T18:00+01:00") == pd.Timestamp("2026-12-01T17:00Z").to_pydatetime()


# ---------- step 5b: the sanity check before a refresh (risk R2) ----------

def first_save_then_refresh(monkeypatch, tmp_path, plist, hours_before=1):
    """A good first save 10 hours before the deadline, then a refresh with this player list.
    Returns the report lines of the refresh, the saved file's bytes before and after, and the meta before."""
    run(monkeypatch, tmp_path, 10)
    csv_path, meta_path = save.file_paths("main", 3, tmp_path / "data")
    before = csv_path.read_bytes(), meta_path.read_text()
    lines = run(monkeypatch, tmp_path, hours_before, plist=plist)
    return lines, before, (csv_path.read_bytes(), meta_path.read_text())


def kept(lines, before, after, *words):
    problem = [x for x in lines if x.startswith("PROBLEM: main: the refresh fails the sanity check")]
    return after == before and len(problem) == 1 and all(w in problem[0] for w in words) and "saved file stays" in problem[0]


def test_a_good_refresh_passes_the_sanity_check(monkeypatch, tmp_path):
    lines, before, after = first_save_then_refresh(monkeypatch, tmp_path, players(saved_hours_before=2))
    assert after != before and any("refreshed" in x for x in lines)
    assert not any(x.startswith(("PROBLEM", "INFO")) for x in lines)


def test_a_refresh_with_more_than_5_percent_fewer_players_keeps_the_saved_file(monkeypatch, tmp_path):
    lines, before, after = first_save_then_refresh(monkeypatch, tmp_path, players(drop=(14, 25)))  # 20 -> 18: -10%
    assert kept(lines, before, after, "the player count fell by 10.0%", "20 players in the saved file, 18 now",
                "the limit is 5%")


def test_a_refresh_with_more_players_is_saved_with_a_note(monkeypatch, tmp_path):
    """A rise means the saved file missed players: the refresh is better, so it is saved (step 5b, change 1)."""
    run(monkeypatch, tmp_path, 10, plist=players(drop=(14, 25)))
    lines = run(monkeypatch, tmp_path, 1)
    assert any("refreshed" in x for x in lines)
    assert any(x.startswith("INFO: main: the player count rose by 11.1% (18 players in the saved file, 20 now)")
               for x in lines)


def test_a_refresh_with_a_missing_club_keeps_the_saved_file(monkeypatch, tmp_path):
    lines, before, after = first_save_then_refresh(monkeypatch, tmp_path, players(drop=(41, 42, 43, 44, 45)))
    assert kept(lines, before, after, "3 of 4 clubs have players")


def test_a_refresh_from_data_6_hours_old_keeps_the_saved_file(monkeypatch, tmp_path):
    lines, before, after = first_save_then_refresh(monkeypatch, tmp_path, players(saved_hours_before=7.5))
    assert kept(lines, before, after, "the newest data is 6.5 hours old", "the limit is 6 hours")


def test_a_refresh_with_an_empty_xpts_keeps_the_saved_file(monkeypatch, tmp_path):
    run(monkeypatch, tmp_path, 10)
    csv_path, meta_path = save.file_paths("main", 3, tmp_path / "data")
    before = csv_path.read_bytes(), meta_path.read_text()
    project = engine.project

    def one_empty(*args, **kwargs):
        table = project(*args, **kwargs)
        table.loc[0, "xpts"] = float("nan")
        return table

    monkeypatch.setattr(engine, "project", one_empty)
    lines = save.run(now=at(1), data_dir=tmp_path / "data", variants_file=fake.variants_file(tmp_path),
                     clock=lambda: at(1), make_inputs=lambda a, d: engine.live_inputs(at(1), d))
    assert kept(lines, before, (csv_path.read_bytes(), meta_path.read_text()), "xpts is empty in 1 of")


def test_a_refresh_after_fpl_renamed_a_field_keeps_the_saved_file(monkeypatch, tmp_path):
    """FPL renames chance_of_playing_next_round: step 2 then gives an empty chance for every player."""
    plist = players(saved_hours_before=2)
    plist["chance_next"] = pd.array([pd.NA] * len(plist), dtype="Int64")
    lines, before, after = first_save_then_refresh(monkeypatch, tmp_path, plist)
    assert kept(lines, before, after, "chance_next is empty in every row")


def test_the_first_save_is_not_checked(monkeypatch, tmp_path):
    """No older file to keep: a safety copy from old data is better than none (step 3e can only fill a gap)."""
    lines = run(monkeypatch, tmp_path, 10, plist=players(saved_hours_before=20))
    assert save.file_paths("main", 3, tmp_path / "data")[0].exists() and any("saved" in x for x in lines)
    assert not any(x.startswith("PROBLEM") for x in lines)


def test_one_variant_keeps_its_file_the_other_refreshes(monkeypatch, tmp_path):
    run(monkeypatch, tmp_path, 10, ("main", "assists-085"))
    main_csv, _ = save.file_paths("main", 3, tmp_path / "data")
    other_csv, _ = save.file_paths("assists-085", 3, tmp_path / "data")
    before = main_csv.read_bytes(), other_csv.read_bytes()
    project = engine.project

    def main_breaks(inputs, variant="main", *args, **kwargs):
        table = project(inputs, variant, *args, **kwargs)
        return table.iloc[:0] if variant == "main" else table

    monkeypatch.setattr(engine, "project", main_breaks)
    lines = save.run(now=at(1), data_dir=tmp_path / "data", variants_file=fake.variants_file(tmp_path, ("main", "assists-085")),
                     clock=lambda: at(1), make_inputs=lambda a, d: engine.live_inputs(at(1), d))
    assert main_csv.read_bytes() == before[0] and other_csv.read_bytes() != before[1]
    assert any(x.startswith("PROBLEM: main:") for x in lines) and any("assists-085: refreshed" in x for x in lines)


def test_main_turns_red_when_a_file_is_kept(monkeypatch, capsys):
    monkeypatch.setattr(save, "run", lambda **kw: ["Next deadline: GW3.", "PROBLEM: main: the refresh fails ..."])
    assert save.main([]) == 1
    monkeypatch.setattr(save, "run", lambda **kw: ["Next deadline: GW3.", "main: refreshed ...", "INFO: main: ..."])
    assert save.main([]) == 0
