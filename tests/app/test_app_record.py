"""Step 5: the Track record tab (record_view.py and its HTML), from step 4's own tables (fake world)."""

import numpy as np
import pandas as pd
import pytest

import fake_app as fake
from app import record_view as RV
from app import render as R
from app import sources


@pytest.fixture
def two(monkeypatch, tmp_path):
    tables, vf = fake.record_tables(monkeypatch, tmp_path, ("main", "b"))
    return tables, sources.variants(vf)


def test_comparison_card_needs_two_variants(monkeypatch, tmp_path):
    tables, vf = fake.record_tables(monkeypatch, tmp_path, ("main",))
    assert RV.comparison(tables, sources.variants(vf), "2026-27") is None
    assert R.comparison_card(None) == ""


def test_comparison_card_judges_better_by_the_typical_error(two):
    tables, variants = two
    c = RV.comparison(tables, variants, "2026-27")
    assert list(c["variant"]) == ["main", "b"] and list(c["role"]) == ["main", "challenger"]
    vc = tables["variant_comparison"]
    vc = vc[(vc["variant"] == "b") & (vc["season"] == "2026-27")].iloc[0]
    row = c.set_index("variant").loc["b"]
    assert row["better_gameweeks"] == vc["better_gameweeks"] and row["gameweeks"] == vc["gameweeks"]
    assert row["rmse"] == pytest.approx(vc["rmse"])
    # Step 4's count is by the typical error: recount it here from the errors table.
    e = tables["errors"]
    m = e[e["variant"] == "main"].set_index(["gameweek", "player_id"])
    b = e[e["variant"] == "b"].set_index(["gameweek", "player_id"])
    j = b[["projected", "actual"]].join(m[["projected"]], rsuffix="_main", how="inner").reset_index()
    per = j.groupby("gameweek").apply(lambda g: np.sqrt(((g["projected"] - g["actual"]) ** 2).mean())
                                      - np.sqrt(((g["projected_main"] - g["actual"]) ** 2).mean()))
    assert row["better_gameweeks"] == int((per < 0).sum())
    html = R.comparison_card(c)
    assert "Model comparison" in html and f"in {row['better_gameweeks']} of {row['gameweeks']} gameweeks" in html
    assert "typical error" in html and "GW1" in html


def test_comparison_shows_steps_4_count_not_an_average_error_count(two):
    tables, variants = two
    tables = dict(tables)
    vc = tables["variant_comparison"].copy()
    vc["better_gameweeks"] = 3  # what step 4 says (typical error)
    vc["mae_difference"] = -1.0  # a lower average error in every gameweek must not count
    tables["variant_comparison"] = vc
    c = RV.comparison(tables, variants, "2026-27")
    assert c.set_index("variant").loc["b", "better_gameweeks"] == 3


def test_key_numbers_come_from_the_season_summary(two):
    tables, _ = two
    k = RV.key_numbers(tables, "main", "2026-27")
    s = tables["summary"]
    s = s[(s["variant"] == "main") & s["gameweek"].isna()].iloc[0]
    assert k["mae"] == pytest.approx(s["mae"]) and k["bias"] == pytest.approx(s["bias"])
    assert k["fpl"] == pytest.approx(s["fpl_mae"]) and k["ours_on_fpl"] == pytest.approx(s["mae_on_fpl_rows"])
    html = R.kpis(k, "note")
    for text in ("Average error per player", "Overall bias", "Top-10 hit rate", "Our error vs FPL's projection"):
        assert text in html
    assert RV.key_numbers(tables, "main", "1999-00") is None


def test_luck_table_sorts_by_chance_and_hides_small_scores(two):
    tables, _ = two
    lk = RV.luck(tables, "main", "2026-27", n=None)
    assert len(lk) > 3
    assert list(lk["chance"]) == sorted(lk["chance"])
    small = lk[lk["xg"] < 2]
    assert small["goals_score"].isna().all()
    big = lk[lk["xg"] >= 2]
    assert (big["goals_score"] == big["goals_luck"]).all()
    assert lk[lk["expected_assists"] < 2]["assists_score"].isna().all()


def test_luck_score_threshold_with_hand_rows():
    luck = pd.DataFrame([
        {"variant": "main", "season": "2026-27", "player_id": 1, "name": "A", "position": "FWD", "goals": 1,
         "xg": 0.03, "goals_luck": 5.6, "goals_gap": 0.97, "goals_chance": 0.03, "assists": 0, "xa": 0.1,
         "expected_assists": 0.14, "assists_gap": -0.14, "assists_luck": -0.4, "assists_chance": 0.9,
         "points_gap": 5.0, "points_luck": 2.0},
        {"variant": "main", "season": "2026-27", "player_id": 2, "name": "B", "position": "FWD", "goals": 9,
         "xg": 5.0, "goals_luck": 1.8, "goals_gap": 4.0, "goals_chance": 0.07, "assists": 2, "xa": 1.5,
         "expected_assists": 2.1, "assists_gap": -0.1, "assists_luck": -0.07, "assists_chance": 0.6,
         "points_gap": 3.0, "points_luck": 1.0},
    ])
    tables = {"luck": luck, "summary": pd.DataFrame({"season": ["2026-27"]})}
    lk = RV.luck(tables, "main", "2026-27")
    assert list(lk["player_id"]) == [2, 1]  # sorted by chance with 2+ xG; 0.03 xG sorts last
    assert lk.loc[0, "goals_score"] == 1.8 and pd.isna(lk.loc[1, "goals_score"])
    assert lk.loc[0, "assists_score"] == -0.07 and pd.isna(lk.loc[1, "assists_score"])
    html = R.luck_table(lk, "2026/27")
    assert "+5.6" not in html and "+1.8" in html and "Luck · 2026/27" in html
    assert "usually does not last" in html
    # Review, 30 Nov 2026: the column says "How rare", never "Chance of pure luck" (a rare gap is not proof of skill).
    assert "How rare" in html and "pure luck" not in html and "explains the gap" not in html
    assert "not proof of skill" not in html  # no note without the counts
    # The note: 2 gaps with 2+ expected (B's goals, 5.0 xG; B's assists, 2.1), 1 under 10% (B's goals, 7%).
    r = RV.luck_rarity(tables, "main", "2026-27")
    assert (r["gaps"], r["rare"], r["cut"]) == (2, 1, 0.10)
    assert r["expected"] == pytest.approx(_luck_alone_under(5.0) + _luck_alone_under(2.1), abs=1e-9)
    html = R.luck_table(lk, "2026/27", r)
    assert "A rare gap is not proof of skill. Of 2 gaps" in html and "about 0.2 under 10%. Here: 1." in html


def _luck_alone_under(lam: float, cut: float = 0.10) -> float:
    """By hand, for the test: the share of Poisson(lam) results whose one-sided chance is below cut."""
    from math import exp, factorial
    p = [exp(-lam) * lam ** k / factorial(k) for k in range(80)]
    total = 0.0
    for k in range(80):
        chance = sum(p[k:]) if k >= lam else sum(p[:k + 1])
        total += p[k] if chance < cut else 0.0
    return total


def test_luck_rarity_by_hand():
    # One forward with 4.0 xG: luck alone gives 1 goal or fewer in 9.2%, 8 or more in 5.1%: 14.3% in all.
    assert _luck_alone_under(4.0) == pytest.approx(0.0916 + 0.0511, abs=1e-4)
    luck = pd.DataFrame([{"variant": "main", "season": "2026-27", "player_id": 1, "xg": 4.0, "goals_chance": 0.09,
                          "expected_assists": 1.0, "assists_chance": 0.01}])
    r = RV.luck_rarity({"luck": luck}, "main", "2026-27")
    assert (r["gaps"], r["rare"]) == (1, 1)  # the assists chance (1.0 expected) does not count
    assert r["expected"] == pytest.approx(_luck_alone_under(4.0), abs=1e-9)
    assert RV.luck_rarity({"luck": luck.iloc[0:0]}, "main", "2026-27") is None


def test_reasons_misses_bias_and_calibration(two):
    tables, _ = two
    r = RV.reasons(tables, "main", "2026-27")
    from src.fpl.record import REASONS
    assert set(r["label"]) <= set(REASONS.values()) and (r["rows"] > 0).all()  # step 4's reasons, used ones only
    assert list(r["share"]) == sorted(r["share"], reverse=True)  # largest share first
    assert r["share"].sum() == pytest.approx(1.0)
    html = R.reasons_bar(r)
    assert "Why we missed" in html and all(label in html for label in r["label"])
    assert "No scored gameweeks yet." in R.reasons_bar(r.iloc[0:0])
    m = RV.misses(tables, "main", "2026-27")
    assert len(m) == 5 and list(m["size"]) == sorted(m["size"], reverse=True)
    assert set(m["gameweek"]) <= {2, 3, 4}  # the last 3 scored gameweeks
    html = R.misses_list(m, "2026/27")
    assert "projected" in html and "scored" in html
    b = RV.bias(tables, "main", "2026-27")
    assert list(b["position"]) == ["GK", "DEF", "MID", "FWD"]
    assert RV.bias_text(0.6) == "Too high by 0.60" and RV.bias_text(-0.25) == "Too low by 0.25"
    c = RV.calibration(tables, "main", "2026-27")
    assert list(c["group"]) == ["0–2", "2–4", "4–6", "6–8", "8+"]
    assert "Equal bars = well calibrated." in R.calibration_chart(c)
    assert "Too high" in R.bias_chart(b, RV.bias_text) or "Too low" in R.bias_chart(b, RV.bias_text)


def test_live_record_with_no_scored_gameweek_still_has_luck(monkeypatch, tmp_path):
    from src.fpl import record
    fake.fake_record.install(monkeypatch)
    vf = fake.fake_record.variants_file(tmp_path)
    t = record.live_record(tmp_path / "data", vf).tables  # no saved file
    assert not RV.has_rows(t)
    assert RV.newest_season(t) == "2026-27"
    assert len(RV.luck(t, "main", "2026-27")) > 0


def test_seasons_put_all_first_and_label_them():
    s = pd.DataFrame({"season": ["2025-26", "2026-27", "all"]})
    assert RV.seasons({"summary": s}) == ["all", "2026-27", "2025-26"]
    assert RV.season_label("all") == "All seasons" and RV.season_label("2026-27") == "2026/27"


# ---------- step 4.2: the scoreboard ----------

def test_scoreboard_totals_and_gameweeks_come_from_step_4_2s_tables(monkeypatch, tmp_path):
    tables, _ = fake.record_tables(monkeypatch, tmp_path, ("main",), kind="live")
    season = RV.scoreboard_season(tables, "live")
    assert season == "2026-27"
    s = RV.scoreboard_totals(tables, "main", season)
    te = tables["top_end"]
    tot = te[te["gameweek"].isna() & (te["season"] == season)].iloc[0]
    assert s["top20"]["ours"] == pytest.approx(tot["ours_top20"]) and s["gameweeks"] == tot["gameweeks"]
    assert s["range"] is not None and 0 < s["range"]["inside"] <= 1
    g = RV.scoreboard_gameweeks(tables, "main", season)
    assert list(g["gameweek"]) == [4, 3, 2, 1]  # newest first
    html = R.scoreboard_card(R.scoreboard_part("Live · 2026/27", s, "", gameweeks=R.scoreboard_gameweeks(g),
                                               bands=R.bands_table(RV.outcome_bands(tables, "main", season))), "")
    for text in ("Scoreboard", "Our top 20", "Our captain", "Typical error", "Range p10–p90", "GW4", "Did not play",
                 "5+ points", "about 93% is expected"):
        assert text in html, text


def test_scoreboard_back_test_shows_all_seasons_and_in_sample(monkeypatch, tmp_path):
    from src.fpl.record.scoreboard import IN_SAMPLE
    tables, _ = fake.record_tables(monkeypatch, tmp_path, ("main",))
    season = RV.scoreboard_season(tables, "backtest")  # one season in the fake world
    s = RV.scoreboard_totals(tables, "main", season)
    html = R.scoreboard_part("Back-test · in-sample", s, "", note=IN_SAMPLE)
    assert "in-sample" in html.lower() and "clean test" in html


def test_scoreboard_without_a_scored_live_gameweek_says_so():
    html = R.scoreboard_part("Live", None, "No live gameweek is scored yet.")
    assert "No live gameweek is scored yet." in html and "tile" not in html


def test_bar_line():
    bar = {"first_gameweek": 13, "last_gameweek": 18}
    assert "no pass/fail bar yet" in R.bar_line(None, None)
    assert "cannot be used" in R.bar_line(None, None, ["rules must be a list"])
    assert "no scored gameweek of the bar yet" in R.bar_line(bar, None)
    line = R.bar_line(bar, {"result": "open", "gameweeks_passed": 1, "gameweeks_needed": 4, "gameweeks_left": 4})
    assert "GW13–GW18" in line and "OPEN" in line and "1 of 4 needed passes" in line


def test_scoreboard_shows_rebuilt_and_missing_gameweeks(monkeypatch, tmp_path):
    """Step 3e: a rebuilt gameweek says "rebuilt, data N h old"; a gameweek with results and no file fails the bar."""
    import json
    from src.fpl import record
    fr = fake.fake_record
    fr.install(monkeypatch)
    data = tmp_path / "data"
    fr.write_file(data, fr.projections("main", 1), "main", 1)
    folder = data / "rebuilt" / "main"
    folder.mkdir(parents=True)
    fr.projections("main", 2).to_csv(folder / "gw02.csv.gz", index=False, compression="gzip")
    (folder / "gw02.meta.json").write_text(json.dumps({
        "rebuilt": True, "as_of": fr.deadline(2).isoformat(), "code_version": "c" * 40, "data_age_hours": 15.2}))
    bar = tmp_path / "bar.json"
    bar.write_text(json.dumps({"decided_on": "2026-08-01", "season": "2026-27", "first_gameweek": 1,
                               "last_gameweek": 4, "gameweeks_needed": 2, "rules": [
                                   {"name": "r", "measure": "rmse", "against": "season_average",
                                    "test": "matches_or_beats", "margin": 99}]}))
    rec = record.live_record(data, fr.variants_file(tmp_path), bar, checker=lambda deadline: "c" * 40)
    g = RV.scoreboard_gameweeks(rec.tables, "main", "2026-27")
    assert list(g["gameweek"]) == [4, 3, 2, 1]
    assert list(g["source"]) == ["missing", "missing", "rebuilt", "saved"]
    assert list(g["bar"]) == ["fail", "fail", "pass", "pass"]
    html = R.scoreboard_gameweeks(g)
    assert "rebuilt, data 15 h old" in html and html.count("no saved or rebuilt file") == 2
