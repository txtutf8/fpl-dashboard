import gzip
import json

import pytest

from fake_past import CLUB_LISTS, COMMIT, SEASONS, FakeServer, Response, build, files, save
from src.fpl.past import fetch


def test_job_saves_each_season_and_club_list_compressed(tmp_path):
    served = files()
    saved = save(tmp_path, FakeServer(served))
    assert saved == [f"{s} ({k}, commit {COMMIT[:7]})" for s, k in
                     [("2021-22", "club list"), ("2024-25", "club list"), ("2022-23", "season"), ("2023-24", "season")]]
    past = tmp_path / "past"
    assert sorted(p.name for p in (past / "2022-23").iterdir()) == [
        "fixtures.csv.gz", "merged_gw.csv.gz", "meta.json", "players_raw.csv.gz", "teams.csv.gz"]
    assert sorted(p.name for p in (past / "2021-22").iterdir()) == ["meta.json", "teams.csv.gz"]
    url = fetch.RAW_URL.format(commit=COMMIT, season="2022-23", path="gws/merged_gw.csv")
    with gzip.open(past / "2022-23" / "merged_gw.csv.gz", "rb") as fh:
        assert fh.read() == served[url]  # the raw bytes, unchanged


def test_meta_holds_commit_save_time_and_fingerprints(tmp_path):
    build(tmp_path)
    meta = json.loads((tmp_path / "past" / "2023-24" / "meta.json").read_text())
    assert meta["commit"] == COMMIT and meta["kind"] == "season" and meta["source"] == fetch.SOURCE
    assert meta["saved_at"] == "2026-11-29T09:00:00+00:00"
    assert set(meta["files"]) == set(fetch.SEASON_FILES)
    info = meta["files"]["fixtures.csv.gz"]
    assert info["url"].endswith(f"/{COMMIT}/data/2023-24/fixtures.csv") and len(info["sha256"]) == 64
    assert json.loads((tmp_path / "past" / "2024-25" / "meta.json").read_text())["kind"] == "club list"


def test_gzip_header_holds_the_save_time(tmp_path):
    build(tmp_path)
    head = (tmp_path / "past" / "2022-23" / "teams.csv.gz").read_bytes()[:8]
    assert int.from_bytes(head[4:8], "little") == 1795942800  # 2026-11-29 09:00 UTC


def test_second_run_downloads_nothing(tmp_path):
    build(tmp_path)
    before = {p: p.read_bytes() for p in (tmp_path / "past").rglob("*") if p.is_file()}
    server = FakeServer(files())
    asked = []
    assert fetch.run(past_dir=tmp_path / "past", get=server, seasons=SEASONS, club_lists=CLUB_LISTS,
                     newest=lambda: asked.append(1) or COMMIT) == []
    assert server.calls == [] and asked == []  # not even the newest commit is looked up
    assert {p: p.read_bytes() for p in (tmp_path / "past").rglob("*") if p.is_file()} == before


def test_failed_download_writes_nothing_for_that_season(tmp_path):
    served = files()
    del served[fetch.RAW_URL.format(commit=COMMIT, season="2023-24", path="players_raw.csv")]
    with pytest.raises(FileNotFoundError, match="404"):
        save(tmp_path, FakeServer(served))
    assert (tmp_path / "past" / "2022-23" / "meta.json").exists()  # saved before the failure
    assert not (tmp_path / "past" / "2023-24").exists()  # nothing half-saved
    # A second run with a working source saves only the missing season.
    server = FakeServer(files())
    assert save(tmp_path, server) == [f"2023-24 (season, commit {COMMIT[:7]})"]
    assert all("/2023-24/" in u for u in server.calls)


def test_a_page_that_is_not_csv_is_refused(tmp_path):
    served = files()
    served[fetch.RAW_URL.format(commit=COMMIT, season="2021-22", path="teams.csv")] = b"<html>rate limit</html>"
    with pytest.raises(RuntimeError, match="not a CSV"):
        save(tmp_path, FakeServer(served))
    assert not (tmp_path / "past" / "2021-22").exists()


def test_commit_must_be_a_full_commit_id(tmp_path):
    with pytest.raises(ValueError, match="40 characters"):
        fetch.run(past_dir=tmp_path / "past", commit="master", get=FakeServer(files()),
                  seasons=SEASONS, club_lists=CLUB_LISTS)


def test_without_a_commit_the_job_uses_the_newest(tmp_path):
    server = FakeServer(files())
    fetch.run(past_dir=tmp_path / "past", get=server, seasons=SEASONS, club_lists=CLUB_LISTS, newest=lambda: COMMIT)
    assert all(f"/{COMMIT}/" in u for u in server.calls) and len(server.calls) == 10


def test_newest_commit_reads_git_ls_remote():
    class Done:
        stdout = f"{COMMIT}\trefs/heads/master\n"
    seen = []
    assert fetch.newest_commit(run=lambda cmd, **kw: seen.append(cmd) or Done()) == COMMIT
    assert seen[0][:3] == ["git", "ls-remote", fetch.GIT_URL]

    class Empty:
        stdout = ""
    with pytest.raises(RuntimeError):
        fetch.newest_commit(run=lambda cmd, **kw: Empty())


def test_download_tries_again_after_a_server_error(monkeypatch):
    monkeypatch.setattr(fetch.time, "sleep", lambda s: None)
    answers = [Response(503), Response(200, b"a,b\n1,2\n")]
    assert fetch.download("https://example.test/x.csv", get=lambda url, **kw: answers.pop(0)) == b"a,b\n1,2\n"
    with pytest.raises(RuntimeError, match="Failed"):
        fetch.download("https://example.test/x.csv", get=lambda url, **kw: Response(500))
