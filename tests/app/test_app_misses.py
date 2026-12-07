"""Step 4.3: Advanced › What explains the misses (app/misses_view.py and the page), on hand-made tables
(tests/record/fake_drivers.py). No real data, no team ID."""

import re
import sys
import time
from html import escape
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "record"))

import fake_drivers as FD  # noqa: E402
from app import advanced as ADV  # noqa: E402
from app import misses_view as MX  # noqa: E402
from app import sources  # noqa: E402
from src.fpl.record import drivers as D  # noqa: E402
from test_app_page import at_section, page, run, texts  # noqa: E402,F401  (page: the step 5 fixture)


def data(losses: pd.DataFrame | None = None) -> dict:
    return {"table": FD.table(), "clubs": FD.club_table(), "losses": FD.losses() if losses is None else losses,
            "seconds": {}}


def rows(html: str) -> list[str]:
    return re.findall(r"<details class='rc-row mx-row'>.*?</details>", html)


# ---------- the words ----------

def test_r4_line_is_the_step_files():
    assert MX.R4_LINE == "Past seasons: tuned on these, so flattering."


def test_numbers_to_words():
    assert MX.signed(0.173) == "+0.17" and MX.signed(-13.7, 1) == "−13.7" and MX.signed(float("nan")) == "–"
    assert MX.signed(-0.001) == "0.00"
    assert MX.percent(0.0018) == "0.18%" and MX.percent(0.0881) == "8.8%" and MX.percent(0.6007) == "60%"
    assert MX.percent(0.00001) == "under 0.01%" and MX.percent(1.0) == "100%" and MX.percent(None) == "–"
    assert MX.per_season(127.0) == "+127 points a season" and MX.per_season(float("nan")) == "no data"


# ---------- the screen ----------

def test_one_row_per_idea_with_its_verdict_and_numbers():
    html = MX.screen(data(), 152.4)
    r = rows(html)
    assert len(r) == 4  # one per row of the list, in its order
    assert "B4 · Penalty taker" in r[0] and "Worth a challenger" in r[0] and "rc-word look" in r[0]
    assert "+127 points a season · luck 0.18% · this season +0.31 (259)" in r[0]
    assert "Not shown" in r[1] and "rc-word muted" in r[1] and "this season −0.20 (32)" in r[1]
    assert "Too few" in r[2] and "Needs data" in r[3] and "no data yet" in r[3]
    assert MX.headline(FD.table()) == "1 of 4 ideas are worth a challenger."
    assert "Built in 152 s." in html


def test_a_tap_opens_the_per_season_numbers_and_the_rule():
    r = rows(MX.screen(data(), 1.0))
    assert "<summary class='rc-rowbtn mx-sum'>" in r[0]  # a tap on the summary opens the details: no reload
    assert "The first player in FPL&#x27;s penalty order." in r[0]
    for label, value in (("2023/24", "+0.30"), ("2024/25", "+0.10"), ("2025/26", "+0.07"),
                         ("This season, back-test", "+0.30"), ("This season, live", "+0.34")):
        assert f"<li>{label} <b>{value}</b></li>" in r[0], label
    assert "<li>2022/23 <b>–</b></li>" in r[0]  # the record has no 2022/23 rows
    assert "2,448 matches (732 a season, 82 player-seasons)" in r[0] and "Luck 0.18%." in r[0]
    assert escape(MX.HINDSIGHT, quote=True) in r[0]
    assert "Needs data: team news (step 12)." in r[3] and "Mean miss per match" not in r[3]


def test_one_cluster_says_the_spread_cannot_be_measured():
    t = FD.table().iloc[[2]].assign(se=float("nan"), clusters=1)
    html = MX.idea_row(t.iloc[0].to_dict(), MX.past_columns(t))
    assert "1 player-season: too few to measure the spread." in html


def test_the_clubs_fold_out():
    html = MX.clubs_fold(FD.club_table())
    assert html.startswith("<details class='fold mx-fold'><summary>Clubs this season</summary>")
    lines = re.findall(r"<div class='rc-grid mx-cgrid'><span>([^<]+) <span", html)
    assert len(lines) == 20 and lines[0] == "Man Utd"  # the furthest below their projection first
    assert "<span>−13.7</span><span>−0.55</span>" in html


def test_the_bar_fold_out():
    html = MX.losses_fold(FD.losses())
    assert "<summary>The bar&#x27;s lost gameweeks</summary>" in html
    assert "GW14 · rmse vs fpl · 3 players" in html
    assert "Minutes and rotation 2 · Goals 1" in html  # the largest count first
    assert "P1 <span class='rc-subl'>ours −6.0, FPL's −2.0 · Minutes and rotation" in html
    none = MX.losses_fold(FD.losses().iloc[0:0])
    assert "No gameweek lost so far." in none


def test_the_small_print_gives_the_fixed_rules():
    html = MX.screen(data(), 1.0)
    assert escape(MX.RULES, quote=True) in html and "3 past seasons count, not 4" in html


# ---------- the registry and the page ----------

def test_the_screen_is_in_the_registry_under_record():
    s = ADV.find("misses")
    assert (s.title, s.card, s.step, s.built) == ("What explains the misses", "record", "4.3", True)
    assert "href='?section=advanced&screen=misses'>what explains the misses</a>" in ADV.row("record")


@pytest.fixture
def misses(page, monkeypatch):
    calls = []

    def made(*a, **k):
        calls.append(1)
        return data()
    monkeypatch.setattr(sources, "misses_data", made)
    monkeypatch.setattr(sources, "misses_key", lambda *a, **k: "misses-test")
    return calls


def open_screen() -> object:
    at = at_section("advanced")
    at.query_params["screen"] = "misses"
    run(at)
    for _ in range(50):  # the list is made in the background
        if rows(texts(at)):
            break
        time.sleep(0.1)
        run(at)
    return at


def test_the_page_shows_the_screen_with_r4s_line_on_top(misses):
    at = open_screen()
    text = texts(at)
    assert len(rows(text)) == 4
    frame = text.index("What explains the misses")
    assert text.index(escape(MX.R4_LINE, quote=True)) > frame
    assert text.index(escape(MX.R4_LINE, quote=True)) < text.index("THE LIST")  # R4's line on top
    assert "Built in" in text
    run(at)
    assert len(misses) == 1  # made once, then kept


def test_the_page_says_when_the_list_failed(page, monkeypatch):
    def broken(*a, **k):
        raise ValueError("no record")
    monkeypatch.setattr(sources, "misses_data", broken)
    monkeypatch.setattr(sources, "misses_key", lambda *a, **k: "misses-broken")
    at = at_section("advanced")
    at.query_params["screen"] = "misses"
    run(at)
    for _ in range(50):
        if at.error:
            break
        time.sleep(0.1)
        run(at)
    assert "What explains the misses did not load" in at.error[0].value and "ValueError: no record" in at.error[0].value
