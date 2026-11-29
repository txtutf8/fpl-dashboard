import numpy as np
import pandas as pd
import pytest

from src.fpl.model.minutes import flags

SAVED = pd.Timestamp("2026-11-29 03:10", tz="UTC")
GWS = pd.DataFrame({"gameweek": [13, 14, 15, 16],
                    "deadline_time": pd.to_datetime(["2026-12-01 18:30", "2026-12-05 11:00", "2026-12-12 11:00",
                                                     "2026-12-19 11:00"], utc=True)})


def day(text):
    return pd.Timestamp(text, tz="UTC")


@pytest.mark.parametrize("news, expected", [
    ("Thigh injury - Expected back 20 Dec", "2026-12-20"),
    ("Suspended until 5 Dec", "2026-12-05"),
    ("Hamstring injury - Expected back 2 Jan", "2027-01-02"),
    ("Groin injury - Expected back 27 Nov", "2026-11-27"),  # a date that has passed stays this year
    ("Knee injury - Unknown return date", None),
    ("Illness - 75% chance of playing", None),
    ("Has joined Getafe on loan for the rest of the season", None),
    (None, None),
])
def test_return_date(news, expected):
    got = flags.return_date(news, SAVED)
    assert (got is None and expected is None) or got == day(expected)


def test_next_gameweek_is_the_first_deadline_after_the_list():
    assert flags.next_gameweek(GWS, SAVED) == 13
    assert flags.next_gameweek(GWS, day("2026-12-02")) == 14
    assert flags.next_gameweek(GWS, day("2027-01-01")) is None


def player(status, chance, news=""):
    return pd.DataFrame({"player_id": [1], "status": [status], "chance_next": pd.array([chance], dtype="Int64"),
                         "news": [news], "saved_at": [SAVED]})


ROWS = pd.DataFrame({"player_id": [1, 1, 1, 1], "gameweek": [13, 14, 15, 16],
                     "kickoff": pd.to_datetime(["2026-12-02 19:30", "2026-12-06 14:00", "2026-12-13 16:30", pd.NaT], utc=True)})


@pytest.mark.parametrize("status, chance, news, expected", [
    ("a", None, "", [1, 1, 1, 1]),  # fit: FPL gives no chance
    ("a", 100, "", [1, 1, 1, 1]),
    ("d", 75, "Knock - 75% chance of playing", [0.75, 1, 1, 1]),  # doubtful: next gameweek only
    ("i", 0, "Knee injury - Expected back 12 Dec", [0, 0, 1, 1]),  # back for the 13 Dec match
    ("i", 0, "Knee injury - Expected back 13 Dec", [0, 0, 1, 1]),  # a match on the return day has no cap
    ("i", 0, "Knee injury - Expected back 14 Dec", [0, 0, 0, 1]),  # GW16 has no kickoff: its deadline (19 Dec) counts
    ("i", 0, "Knee injury - Unknown return date", [0, 0, 0, 0]),  # no date: out until FPL changes the news
    ("s", 0, "Suspended until 5 Dec", [0, 1, 1, 1]),
    ("u", 0, "Has joined Al Hilal permanently", [0, 0, 0, 0]),
    ("u", None, "", [0, 0, 0, 0]),
    ("i", None, "", [0, 0, 0, 0]),  # no chance from FPL: injured means 0%
    ("d", None, "", [1, 1, 1, 1]),
    ("n", 0, "Not eligible against his parent club", [0, 1, 1, 1]),
])
def test_caps(status, chance, news, expected):
    assert list(flags.caps(player(status, chance, news), ROWS, GWS)) == expected


def test_a_gameweek_before_the_next_one_gets_the_cap_too():
    # Saved after the GW13 deadline: "next round" is GW14. GW13 is still going on and gets the cap as well.
    p = player("d", 50).assign(saved_at=day("2026-12-02 03:00"))
    assert list(flags.caps(p, ROWS, GWS)) == [0.5, 0.5, 1, 1]


def test_a_player_not_in_the_list_has_no_cap():
    assert list(flags.caps(player("i", 0).assign(player_id=2), ROWS, GWS)) == [1, 1, 1, 1]


def test_apply_caps_scales_the_playing_buckets_together():
    p = np.array([[0.1, 0.1, 0.2, 0.6], [0.6, 0.2, 0.1, 0.1], [0.1, 0.1, 0.2, 0.6]])
    out = flags.apply_caps(p, np.array([0.45, 0.75, 1.0]))
    assert out[0] == pytest.approx([0.55, 0.05, 0.1, 0.3])  # 90% to play, capped at 45%: halved
    assert out[1] == pytest.approx(p[1])  # 40% to play is below the 75% cap: kept
    assert out[2] == pytest.approx(p[2])
    assert np.allclose(out.sum(axis=1), 1)
    assert flags.apply_caps(p[:1], np.array([0.0]))[0] == pytest.approx([1, 0, 0, 0])
