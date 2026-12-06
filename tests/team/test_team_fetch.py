"""Step 1.8, chunk 1: what is read from FPL, and that the team ID never leaves the request's address.
No network: hand-made answers (fake_fpl.py), and a fake web library for the error tests."""

import logging

import pytest
import requests

import fake_fpl as fake
from src.fpl import team
from src.fpl.team import read as F


# ---------- the team ID ----------

def test_the_id_comes_from_the_secret_else_the_environment():
    assert team.read_id("123", environ={}) == "123"
    assert team.read_id(None, environ={"FPL_TEAM_ID": "456"}) == "456"
    assert team.read_id("", environ={"FPL_TEAM_ID": "456"}) == "456"
    assert team.read_id("123", environ={"FPL_TEAM_ID": "456"}) == "123"  # the secret first
    assert team.read_id(None, environ={}) is None
    assert team.read_id("  ", environ={"FPL_TEAM_ID": " "}) is None


def test_the_id_may_have_spaces_quotes_or_be_a_number():
    assert team.read_id(' "0042" ', environ={}) == "42"
    assert team.read_id(42, environ={}) == "42"


@pytest.mark.parametrize("bad", ["12a", "-5", "1.5", "0", "١٢٣", "1234567890123", "https://fantasy.premierleague.com/entry/7/"])
def test_a_bad_id_gives_a_message_without_the_value(bad):
    with pytest.raises(team.TeamError) as err:
        team.read_id(bad, environ={})
    assert err.value.message == team.BAD_ID and bad not in str(err.value)


# ---------- what is read ----------

def test_fetch_reads_the_squad_before_a_free_hit_and_only_the_first_squads_prices():
    fpl = fake.season()
    a = team.fetch(fake.TEAM_ID, get=fpl)
    assert (a.last_gameweek, a.active_chip, a.squad_gameweek) == (12, "freehit", 11)
    assert a.picks["player_id"].tolist() == fake.SQUAD
    assert sorted(a.price_history) == sorted(fake.FIRST_SQUAD)
    assert fpl.calls[:4] == ["bootstrap-static/", fake.ENTRY + "history/", fake.ENTRY + "event/12/picks/",
                             fake.ENTRY + "event/11/picks/"]
    assert fake.ENTRY + "transfers/" in fpl.calls
    assert sorted(c for c in fpl.calls if c.startswith("element-summary/")) == sorted(
        f"element-summary/{p}/" for p in fake.FIRST_SQUAD)


def test_fetch_keeps_the_last_gameweeks_automatic_subs_also_after_a_free_hit():
    """Step 4.6: FPL's automatic substitutions of the last gameweek. After a Free Hit they are the Free Hit squad's
    (that squad played), not the ones of the squad that comes back (GW11's answer has another)."""
    a = team.fetch(fake.TEAM_ID, get=fake.season())
    assert a.automatic_subs.values.tolist() == [list(x) for x in fake.FREE_HIT_SUBS]
    plain = team.fetch(fake.TEAM_ID, get=fake.page_world())
    assert plain.automatic_subs.empty and list(plain.automatic_subs.columns) == team.SUB_COLUMNS
    start = fake.season()
    start.answers[fake.ENTRY + "history/"] = fake.history([], [])
    assert team.fetch(fake.TEAM_ID, get=start).automatic_subs.empty  # no gameweek yet


def test_fetch_never_asks_for_your_name_rank_or_password():
    """entry/{id}/ holds your name, team name, region and rank; my-team/{id}/ needs your password."""
    fpl = fake.page_world()
    team.fetch(fake.TEAM_ID, get=fpl)
    assert fake.ENTRY not in fpl.calls
    assert not [c for c in fpl.calls if c.startswith("my-team/") or c.startswith("me/")]
    assert "element-summary/31/" not in fpl.calls  # bought in GW2: his transfer gives the buy price


def test_the_start_of_a_season_reads_no_squad():
    fpl = fake.season()
    fpl.answers[fake.ENTRY + "history/"] = fake.history([], [])
    a = team.fetch(fake.TEAM_ID, get=fpl)
    assert a.last_gameweek is None and a.picks.empty
    assert fpl.calls == ["bootstrap-static/", fake.ENTRY + "history/"]


def test_fpl_not_answering_just_after_a_deadline_gives_the_message():
    fpl = fake.season()
    fpl.fail.add(fake.ENTRY + "event/12/picks/")  # "The game is being updated"
    with pytest.raises(team.TeamError) as err:
        team.fetch(fake.TEAM_ID, get=fpl)
    assert err.value.message == "FPL did not answer. Try again later."


def test_an_unknown_team_gives_its_own_message():
    fpl = fake.season()
    del fpl.answers[fake.ENTRY + "history/"]
    with pytest.raises(team.TeamError) as err:
        team.fetch(fake.TEAM_ID, get=fpl)
    assert err.value.message == team.NO_TEAM


# ---------- the web library's errors hold the address: they never come out ----------

class Response:
    def __init__(self, status, body=None):
        self.status_code, self.body = status, body

    def json(self):
        if self.body is None:
            raise ValueError("not JSON")
        return self.body


def _raises(exc):
    def get(url, **kw):
        raise exc(f"HTTPSConnectionPool: Max retries exceeded with url: {url}")
    return get


@pytest.mark.parametrize("make, message", [
    (_raises(requests.ConnectionError), team.NO_ANSWER),
    (_raises(requests.Timeout), team.NO_ANSWER),
    (lambda url, **kw: Response(503, {"detail": f"The game is being updated. {url}"}), team.NO_ANSWER),
    (lambda url, **kw: Response(404, {"detail": "No Entry matches the given query."}), team.NO_TEAM),
    (lambda url, **kw: Response(200, None), team.NO_ANSWER),
])
def test_a_failed_request_gives_a_fixed_message_with_no_address(monkeypatch, make, message, caplog):
    monkeypatch.setattr(F.requests, "get", make)
    with caplog.at_level(logging.DEBUG):
        with pytest.raises(team.TeamError) as err:
            F.get_json(f"entry/{fake.TEAM_ID}/history/", missing=team.NO_TEAM)
    assert err.value.message == message and str(err.value) == message
    assert err.value.__cause__ is None and err.value.__suppress_context__  # the library's error is not shown
    assert fake.TEAM_ID not in repr(err.value) and fake.TEAM_ID not in caplog.text


def test_a_good_answer_is_its_json(monkeypatch):
    seen = {}

    def get(url, **kw):
        seen.update(url=url, **kw)
        return Response(200, {"ok": 1})
    monkeypatch.setattr(F.requests, "get", get)
    assert F.get_json("bootstrap-static/") == {"ok": 1}
    assert seen["url"] == "https://fantasy.premierleague.com/api/bootstrap-static/" and seen["timeout"] == F.TIMEOUT
