"""Step 4.2: the scoreboard (scoreboard.py, shares.py and the check's new rules), with hand-made gameweeks."""

import json

import numpy as np
import pandas as pd
import pytest

import fake_record as fake
from src.fpl import record
from src.fpl.record import check, metrics, scoreboard as SB, shares


def gameweek(n=25, gw=1, season="2026-27", variant="main", record_="live", **cols):
    """n rows of the errors table for one gameweek: player i has projected = n - i (1 is our number 1)."""
    base = {"record": record_, "variant": variant, "season": season, "gameweek": gw, "player_id": range(1, n + 1),
            "name": [f"P{i}" for i in range(1, n + 1)], "position": "MID", "minutes": 90.0,
            "projected": [float(n - i) for i in range(n)], "actual": 2.0,
            "fpl_projected": [float(i) for i in range(n)], "season_average": 1.0}
    base.update(cols)
    return pd.DataFrame({k: (list(v) if not np.isscalar(v) and not isinstance(v, str) else [v] * n)
                         for k, v in base.items()})


# ---------- 3. top end and 4. captain ----------

def test_top_20_of_each_ranking_and_the_real_best():
    actual = [float(i) for i in range(25, 0, -1)]  # player 1 scores 25, player 25 scores 1
    err = gameweek(actual=actual)  # ours ranks 1..25: the real order. FPL ranks 25..1: the reverse.
    te = SB.top_end(err)
    r = te[te["gameweek"] == 1].iloc[0]
    assert r["ours_top20"] == pytest.approx(np.mean(range(25, 5, -1)))  # 25 down to 6: 15.5
    assert r["best_top20"] == pytest.approx(15.5) and r["ours_share_of_best"] == pytest.approx(1.0)
    assert r["fpl_top20"] == pytest.approx(np.mean(range(1, 21)))  # FPL picks the 20 worst: 10.5
    assert r["fpl_share_of_best"] == pytest.approx(10.5 / 15.5)
    assert r["average_top20"] == pytest.approx(15.5)  # all equal: the lower player IDs first, as step 4
    assert r["players"] == 25


def test_captain_is_each_rankings_number_1_times_2_and_ties_take_the_lower_id():
    actual = [3.0, 0.0, 12.0] + [1.0] * 22
    err = gameweek(actual=actual, projected=[9.0, 9.0] + [1.0] * 23,  # players 1 and 2 tie: player 1
                   fpl_projected=[0.0, 0.0, 5.0] + [0.0] * 22, season_average=[0.0, 4.0] + [0.0] * 23,
                   minutes=[90.0, 0.0] + [90.0] * 23)
    c = SB.captain(err)
    r = c[c["gameweek"] == 1].iloc[0]
    assert (r["ours_player_id"], r["ours_points"]) == (1, 6.0)
    assert (r["fpl_player_id"], r["fpl_points"]) == (3, 24.0)
    assert (r["average_player_id"], r["average_points"]) == (2, 0.0)  # he did not play: 0 (no vice-captain)
    assert (r["best_player_id"], r["best_name"], r["best_points"]) == (3, "P3", 24.0)


def test_one_pool_per_gameweek_and_no_fpl_where_it_does_not_count():
    # GW1: 24 of 25 rows have FPL's number, so player 1 (our number 1, no FPL number) is left out of every ranking.
    gw1 = gameweek(gw=1, fpl_projected=[np.nan] + [float(i) for i in range(1, 25)], actual=[20.0] + [1.0] * 24)
    # GW2: only 2 of 25 have it: all rows count, and FPL's columns are empty.
    gw2 = gameweek(gw=2, fpl_projected=[1.0, 2.0] + [np.nan] * 23, actual=[20.0] + [1.0] * 24)
    err = pd.concat([gw1, gw2], ignore_index=True)
    c = SB.captain(err).set_index("gameweek")
    assert c.loc[1, "ours_player_id"] == 2 and c.loc[1, "best_points"] == 2.0 and c.loc[1, "players"] == 24
    assert c.loc[2, "ours_player_id"] == 1 and c.loc[2, "ours_points"] == 40.0 and pd.isna(c.loc[2, "fpl_player_id"])
    te = SB.top_end(err).set_index("gameweek")
    assert pd.isna(te.loc[2, "fpl_top20"]) and te.loc[1, "fpl_top20"] == pytest.approx(1.0)
    pq = metrics.pick_quality(err)  # step 4's pick quality uses the same pool
    assert set(pq.loc[pq["gameweek"] == 2, "ranked_by"]) == {"variant", "season_average"}


def test_totals_use_the_gameweeks_with_fpls_number_if_the_season_has_any():
    a = gameweek(gw=1, actual=10.0)  # with FPL's number
    b = gameweek(gw=2, actual=4.0, fpl_projected=np.nan)  # without
    te = SB.top_end(pd.concat([a, b], ignore_index=True))
    tot = te[te["gameweek"].isna()].iloc[0]
    assert tot["gameweeks"] == 1 and tot["ours_top20"] == pytest.approx(10.0)  # GW2 is left out of the total
    only_b = SB.top_end(b.assign(gameweek=3))
    tot = only_b[only_b["gameweek"].isna()].iloc[0]
    assert tot["gameweeks"] == 1 and tot["ours_top20"] == pytest.approx(4.0) and pd.isna(tot["fpl_top20"])


def test_totals_of_a_multi_season_record_add_season_all():
    err = pd.concat([gameweek(season="2024-25", actual=6.0), gameweek(season="2025-26", actual=2.0)])
    c = SB.captain(err)
    tot = c[c["gameweek"].isna()].set_index("season")
    assert list(tot.index) == ["2024-25", "2025-26", "all"]
    assert tot.loc["all", "ours_points"] == pytest.approx(8.0) and tot.loc["all", "gameweeks"] == 2
    assert tot.loc["all", "ours_name"] is pd.NA or pd.isna(tot.loc["all", "ours_name"])  # no names in a total


# ---------- 2. outcome bands ----------

def test_outcome_bands_follow_openfpls_groups():
    rows = gameweek(n=6, minutes=[0.0, 30.0, 90.0, 90.0, 90.0, 90.0], actual=[0.0, -1.0, 2.0, 3.0, 4.0, 5.0])
    assert list(SB.band(rows)) == ["did_not_play", "up_to_2", "up_to_2", "3_to_4", "3_to_4", "5_plus"]


def test_outcome_band_errors_by_hand():
    rows = gameweek(n=4, minutes=[0.0, 0.0, 90.0, 90.0], actual=[0.0, 0.0, 3.0, 8.0], projected=[1.0, 3.0, 2.0, 4.0],
                    fpl_projected=[0.0, 1.0, 3.0, 2.0], season_average=2.0)
    ob = SB.outcome_bands(rows)
    ob = ob[ob["gameweek"] == 1].set_index("band")
    assert ob.loc["did_not_play", "rows"] == 2
    assert ob.loc["did_not_play", "rmse"] == pytest.approx(np.sqrt((1 + 9) / 2))
    assert ob.loc["did_not_play", "mae"] == pytest.approx(2.0)
    assert ob.loc["did_not_play", "rmse_fpl"] == pytest.approx(np.sqrt(0.5))
    assert ob.loc["3_to_4", "rmse"] == pytest.approx(1.0) and ob.loc["3_to_4", "rmse_fpl"] == pytest.approx(0.0)
    assert ob.loc["5_plus", "rmse_season_average"] == pytest.approx(6.0)
    assert ob.loc["up_to_2", "rows"] == 0 and pd.isna(ob.loc["up_to_2", "rmse"])
    assert ob.loc["all", "rows"] == 4 and ob.loc["all", "rmse"] == pytest.approx(np.sqrt((1 + 9 + 1 + 16) / 4))


# ---------- 1. ranges ----------

def range_rows(n=60, inside=45, position="MID", label="high", expected=0.93, **cols):
    """n rows with the range 0 to 4; the first `inside` rows score 2 (inside), the rest 7 (above)."""
    base = {"record": "live", "variant": "main", "season": "2026-27", "gameweek": 13,
            "player_id": range(1, n + 1), "position": position, "n_fixtures": 1, "projected": 2.0,
            "actual": [2.0] * inside + [7.0] * (n - inside), "xpts_p10": 0.0, "xpts_p90": 4.0,
            "confidence": label, "expected_share": expected}
    base.update(cols)
    return pd.DataFrame({k: (list(v) if not np.isscalar(v) and not isinstance(v, str) else [v] * n)
                         for k, v in base.items()})


def test_range_share_against_the_expected_share():
    r = SB.ranges(range_rows())
    x = r[(r["gameweek"] == 13) & (r["position"] == "MID") & (r["label"] == "high")].iloc[0]
    assert x["rows"] == 60 and x["inside"] == pytest.approx(0.75) and x["expected"] == pytest.approx(0.93)
    wide = max(0.02, 3 * np.sqrt(60 * 0.93 * 0.07) / 60)  # step 3d.1's rule
    assert x["low"] == pytest.approx(0.93 - wide) and x["high"] == pytest.approx(0.93 + wide)
    assert x["ok"] is np.False_ or x["ok"] == False  # noqa: E712 - 75% is far below
    good = SB.ranges(range_rows(inside=56))
    assert good.loc[(good["position"] == "MID") & (good["label"] == "high"), "ok"].iloc[0] == True  # noqa: E712
    small = SB.ranges(range_rows(n=40, inside=20))
    assert small["ok"].isna().all()  # fewer than 50 rows: not judged


def test_rows_without_a_range_are_left_out():
    rows = pd.concat([range_rows(n=50), range_rows(n=10, inside=10, xpts_p10=np.nan, xpts_p90=np.nan, expected_share=np.nan)
                      .assign(player_id=range(100, 110))], ignore_index=True)
    r = SB.ranges(rows)
    assert r.loc[(r["position"] == "all") & (r["label"] == "all") & r["gameweek"].notna(), "rows"].iloc[0] == 50
    assert SB.ranges(rows.iloc[50:]).empty


def test_low_label_error_against_high_at_the_same_projected_points():
    # Two projection bands: 1.0 (0.5-1.5) and 4.0 (3-4.5). High: squared error 1 at 1.0 and 9 at 4.0.
    high = range_rows(n=4, projected=[1.0, 1.0, 4.0, 4.0], actual=[0.0, 2.0, 1.0, 7.0])
    low = range_rows(n=4, label="low", projected=[1.0, 1.0, 1.0, 4.0], actual=[3.0, 3.0, 3.0, 4.0]
                     ).assign(player_id=range(10, 14))
    r = SB.ranges(pd.concat([high, low], ignore_index=True))
    x = r[(r["gameweek"] == 13) & (r["position"] == "MID")].set_index("label")
    assert x.loc["high", "rmse"] == pytest.approx(np.sqrt(5.0)) and x.loc["high", "rmse_high_same"] == pytest.approx(np.sqrt(5.0))
    assert x.loc["low", "rmse"] == pytest.approx(np.sqrt(3 * 4 / 4))
    assert x.loc["low", "rmse_high_same"] == pytest.approx(np.sqrt(0.75 * 1 + 0.25 * 9))  # low's rows: 3 at 1.0, 1 at 4.0


# ---------- the expected-share table ----------

TABLE = {"overall": 0.93, "min_cell": 30, "cells": [
    {"position": "MID", "p10": 0, "p90": 4, "share": 0.91, "rows": 100},
    {"position": "GK", "p10": 0, "p90": 4, "share": 0.99, "rows": 5},  # too few rows: the all-positions cell
    {"position": "all", "p10": 0, "p90": 4, "share": 0.92, "rows": 105}]}


def test_expected_share_lookup():
    rows = pd.DataFrame({"position": ["MID", "GK", "DEF", "MID", "MID"], "xpts_p10": [0, 0, 0, 1, np.nan],
                         "xpts_p90": [4, 4, 4, 9, np.nan]})
    got = shares.expected(rows, TABLE)
    assert got[:4] == pytest.approx([0.91, 0.92, 0.92, 0.93]) and np.isnan(got[4])


def test_the_saved_table_covers_the_common_ranges():
    t = shares.load_table()
    assert t["rows"] > 80_000 and 0.9 < t["overall"] < 0.96
    rows = pd.DataFrame({"position": ["MID", "FWD", "GK"], "xpts_p10": [0, 1, 0], "xpts_p90": [0, 8, 1]})
    assert np.all((shares.expected(rows, t) > 0.8) & (shares.expected(rows, t) < 1.0))


def test_make_and_compare_with_the_exact_share():
    bt = pd.DataFrame({"season": "2025-26", "position": ["MID"] * 40 + ["GK"] * 40, "confidence": "high",
                       "xpts_p10": 0.0, "xpts_p90": [4.0] * 40 + [1.0] * 40,
                       "inside_share": [0.90] * 20 + [0.92] * 20 + [0.97] * 40})
    t = shares.make(bt)
    c = shares.compare(bt, t).set_index("position")
    assert c.loc["MID", "table"] == pytest.approx(0.91) and c["gap"].abs().max() < 1e-12
    assert t["seasons"] == ["2025-26"] and t["rows"] == 80


# ---------- 5. the bar ----------

BAR = {"decided_on": "2026-12-01", "season": "2026-27", "first_gameweek": 13, "last_gameweek": 18,
       "gameweeks_needed": 4, "on_fail": "No new features.",
       "rules": [{"name": "Typical error below FPL's", "measure": "rmse", "against": "fpl", "test": "beats"},
                 {"name": "Top 20 at least FPL's", "measure": "top20", "against": "fpl", "test": "matches_or_beats",
                  "margin": 0.1}]}


def test_load_bar(tmp_path):
    assert SB.load_bar(tmp_path / "none.json") == (None, [])
    path = tmp_path / "bar.json"
    path.write_text(json.dumps(BAR))
    assert SB.load_bar(path) == (BAR, [])
    path.write_text("{not json")
    bar, problems = SB.load_bar(path)
    assert bar is None and "not valid JSON" in problems[0]


@pytest.mark.parametrize("change, words", [
    ({"decided_on": "soon"}, "decided_on"),
    ({"first_gameweek": 19}, "in order"),
    ({"gameweeks_needed": 7}, "in order"),
    ({"rules": []}, "at least one rule"),
    ({"rules": [{"name": "x", "measure": "luck", "against": "fpl", "test": "beats"}]}, "measure"),
    ({"rules": [{"name": "x", "measure": "rmse", "against": "best", "test": "beats"}]}, "against"),
    ({"rules": [{"name": "x", "measure": "top20", "against": "best", "test": "wins"}]}, "test"),
    ({"rules": [{"name": "x", "measure": "top20", "against": "fpl", "test": "beats", "margin": -1}]}, "margin"),
    ({"rules": [BAR["rules"][0], BAR["rules"][0]]}, "own name"),
])
def test_a_broken_bar_names_the_problem(change, words):
    problems = SB.bar_problems({**BAR, **change})
    assert problems and any(words in p for p in problems)


@pytest.mark.parametrize("rule, ours, bench, want", [
    ({"measure": "rmse", "test": "beats"}, 1.9, 2.0, "pass"),  # lower error is better
    ({"measure": "rmse", "test": "beats"}, 2.0, 2.0, "fail"),  # a tie does not beat
    ({"measure": "rmse", "test": "matches_or_beats"}, 2.0, 2.0, "pass"),
    ({"measure": "top20", "test": "beats"}, 4.1, 4.0, "pass"),  # higher points are better
    ({"measure": "top20", "test": "matches_or_beats", "margin": 0.1}, 3.9, 4.0, "pass"),
    ({"measure": "top20", "test": "matches_or_beats", "margin": 0.1}, 3.8, 4.0, "fail"),
    ({"measure": "captain", "test": "beats", "margin": 2}, 12.0, 10.0, "fail"),  # better by 2, not by more
    ({"measure": "captain", "test": "beats"}, 12.0, np.nan, "no data"),
])
def test_rule_results(rule, ours, bench, want):
    assert SB.rule_result(rule, ours, bench) == want


def test_gameweek_and_total_results():
    assert SB.gameweek_result(["pass", "pass"]) == "pass"
    assert SB.gameweek_result(["pass", "no data"]) == "no data"
    assert SB.gameweek_result(["no data", "fail"]) == "fail"
    gw = lambda results: pd.DataFrame({"gameweek": range(13, 13 + len(results)), "result": results})  # noqa: E731
    total = lambda results: SB.bar_total(BAR, gw(results), "live", "main", "2026-27")  # noqa: E731
    assert total(["pass"] * 4)["result"] == "pass"
    assert total(["pass", "fail"])["result"] == "open" and total(["pass", "fail"])["gameweeks_left"] == 4
    assert total(["fail", "fail", "fail"])["result"] == "fail"  # 3 left can give 3 passes, 4 are needed
    assert total(["pass", "no data", "fail", "fail", "pass"])["result"] == "fail"  # no data is not a pass
    assert total(["pass", "no data", "fail", "pass", "pass"])["result"] == "open"  # GW18 can still give the 4th


def test_bar_status_from_the_tables():
    err = pd.concat([gameweek(gw=13, actual=[10.0] * 20 + [0.0] * 5),  # ours ranks best: every rule passes
                     gameweek(gw=14, projected=[float(i) for i in range(25)], actual=[10.0] * 20 + [0.0] * 5)],
                    ignore_index=True)
    t = SB.build(pd.DataFrame(), err, BAR)
    bs = t["bar_status"]
    per = bs[bs["rule"] == "gameweek"].set_index("gameweek")["result"]
    assert per.to_dict() == {13: "pass", 14: "fail"}
    rule = bs[(bs["gameweek"] == 13) & (bs["rule"] == "Top 20 at least FPL's")].iloc[0]
    # FPL ranks players 25 down to 6: 15 of its top 20 score 10, 5 score 0.
    assert rule["ours"] == pytest.approx(10.0) and rule["benchmark"] == pytest.approx(7.5) and rule["result"] == "pass"
    total = bs[bs["rule"] == "bar"].iloc[0]
    assert (total["result"], total["gameweeks_passed"], total["gameweeks_left"]) == ("open", 1, 4)
    season = bs[bs["rule"] == "season"].iloc[0]
    assert (season["gameweeks_scored"], season["gameweeks_passed"]) == (2, 1)
    assert SB.build(pd.DataFrame(), err, None)["bar_status"].empty


# ---------- step 4.6: the bar's total rule (the captain total) and the verdict ----------

TOTAL = {"name": "Captain total at least FPL's", "measure": "captain", "against": "fpl", "test": "matches_or_beats",
         "over": "first_gameweek to last_gameweek"}
BAR_46 = {**BAR, "total_rules": [TOTAL]}


def week(gw, passes=True, ours=6.0, fpl=6.0):
    """One gameweek of the bar. passes: every per-gameweek rule passes (else the typical-error rule fails).
    Our captain scores ours (player 1), FPL's scores fpl (player 25). A failing week ranks like FPL: both captains are
    player 25 (fpl)."""
    actual = [ours] + [10.0] * 19 + [0.0] * 4 + [fpl]
    return gameweek(gw=gw, actual=actual, **({} if passes else {"projected": [float(i) for i in range(25)]}))


def verdict(weeks, bar=BAR_46, missing=(), captains=None):
    """(the total rule's row, the bar's row) of hand-made gameweeks."""
    err = pd.concat(weeks, ignore_index=True)
    miss = [("live", "main", "2026-27", g) for g in missing]
    bs = SB.build(pd.DataFrame(), err, bar, miss, captains)["bar_status"]
    totals = SB.totals_of(bs, "main")
    return (totals.iloc[0] if len(totals) else None), bs[bs["rule"] == "bar"].iloc[0]


def test_the_real_bar_file_holds_the_total_rule_as_the_step_file_gives_it():
    bar, problems = SB.load_bar()
    assert problems == [] and bar["total_rules"] == [TOTAL]
    assert "_total_rule_checked_by_hand" not in bar and bar["changed_on"] == "2026-12-06"
    assert bar["decided_on"] == "2026-11-30"  # the rule's meaning is the rule of 30 Nov 2026
    assert "6 Dec 2026 (step 4.6): the captain total rule is read from total_rules" in bar["_about"]


def test_an_open_bar_shows_the_captain_totals_so_far():
    total, bar = verdict([week(13, True, ours=8, fpl=10)])  # 16 against 20: GW13's real numbers
    assert (total["ours"], total["benchmark"], total["result"]) == (16, 20, "open")
    assert (total["gameweeks_scored"], total["gameweeks_left"]) == (1, 5)
    assert bar["result"] == "open"


def test_the_bar_passes_with_4_weeks_and_the_captain_total():
    weeks = [week(13, True, 10, 4), week(14, True), week(15, False, fpl=3), week(16, True), week(17, False),
             week(18, True)]
    total, bar = verdict(weeks)
    assert total["ours"] == 20 + 12 + 6 + 12 + 12 + 12 and total["benchmark"] == 8 + 12 + 6 + 12 + 12 + 12
    assert (total["result"], bar["result"], bar["gameweeks_passed"]) == ("pass", "pass", 4)


def test_the_bar_fails_on_the_captain_total_even_when_every_week_passes():
    total, bar = verdict([week(g, True, ours=4, fpl=5) for g in range(13, 19)])
    assert (total["ours"], total["benchmark"]) == (48, 60)
    assert (total["result"], bar["gameweeks_passed"], bar["result"]) == ("fail", 6, "fail")


def test_four_passed_weeks_alone_keep_the_bar_open_until_the_captain_total_is_known():
    total, bar = verdict([week(g, True) for g in range(13, 17)])  # 4 of 4 needed: before step 4.6 a pass
    assert (total["result"], bar["gameweeks_passed"], bar["result"]) == ("open", 4, "open")


def test_the_bar_fails_once_too_few_weeks_can_pass_while_the_captain_total_is_open():
    total, bar = verdict([week(13, False), week(14, False), week(15, False, ours=9)])
    assert (total["result"], bar["result"]) == ("open", "fail")


def test_a_tie_on_the_captain_total_passes():
    total, bar = verdict([week(g, True, ours=5, fpl=5) for g in range(13, 19)])
    assert total["ours"] == total["benchmark"] == 60
    assert (total["result"], bar["result"]) == ("pass", "pass")  # "at least": a tie passes


def test_a_gameweek_with_no_file_counts_our_captain_0_and_fpls_real_captain():
    weeks = [week(g, True, ours=7, fpl=5) for g in (13, 14, 16, 17, 18)]  # GW15: results, no saved or rebuilt file
    total, bar = verdict(weeks, missing=[15], captains={("2026-27", 15): {"fpl": 18.0}})
    assert (total["ours"], total["benchmark"]) == (5 * 14, 5 * 10 + 18)  # 70 against 68: ours 0 in GW15
    assert (total["gameweeks_scored"], total["gameweeks_left"], total["result"]) == (6, 0, "pass")
    assert (bar["gameweeks_passed"], bar["result"]) == (5, "pass")
    total, bar = verdict(weeks, missing=[15], captains={("2026-27", 15): {"fpl": 22.0}})
    assert (total["benchmark"], total["result"], bar["result"]) == (72, "fail", "fail")  # the gap does not help


def test_a_week_with_no_fpl_captain_gives_no_data_and_the_bar_fails_at_the_end():
    weeks = [week(g, True, ours=7, fpl=5) for g in (13, 14, 16, 17, 18)]
    total, bar = verdict(weeks, missing=[15], captains={})  # FPL's number for GW15 not saved
    assert pd.isna(total["benchmark"]) and (total["result"], bar["result"]) == ("no data", "fail")


def test_a_bar_without_total_rules_keeps_step_4_2s_verdict():
    total, bar = verdict([week(g, True) for g in range(13, 17)], bar=BAR)
    assert total is None and bar["result"] == "pass"


@pytest.mark.parametrize("change, words", [
    ({"total_rules": {"name": "x"}}, "total_rules must be a list"),
    ({"total_rules": [{**TOTAL, "measure": "rmse"}]}, "total rule 1: measure must be one of captain"),
    ({"total_rules": [{**TOTAL, "against": "ours"}]}, "total rule 1: against"),
    ({"total_rules": [{**TOTAL, "test": "wins"}]}, "total rule 1: test"),
    ({"total_rules": [{**TOTAL, "over": "GW13 to GW18"}]}, "total rule 1: over"),
    ({"total_rules": [{**TOTAL, "name": BAR["rules"][0]["name"]}]}, "own name"),
    ({"total_rules": [TOTAL], "changed_on": "today"}, "changed_on"),
])
def test_a_broken_total_rule_names_the_problem(change, words):
    problems = SB.bar_problems({**BAR, **change})
    assert problems and any(words in p for p in problems), problems


def test_the_captain_total_line_and_the_verdict_line():
    row = pd.Series({"measure": "captain", "against": "fpl", "ours": 16.0, "benchmark": 20.0, "gameweeks_scored": 1,
                     "rule": TOTAL["name"], "result": "open"})
    line = check.total_line(row, BAR_46, "main", set())
    assert line.startswith("Captain total, GW13 to GW18 (live, main): ours 16, FPL's 20 after 1 of 6 gameweeks.")
    assert "OPEN" in line
    line = check.total_line(row, BAR_46, "main", {15, 3})
    assert "No saved or rebuilt file in GW15: our captain counts 0 there." in line


def test_fpls_captain_in_a_gameweek_with_no_file(monkeypatch):
    from src.fpl.model.points import backtest
    from src.fpl.record import rows as R
    pg = pd.DataFrame({"player_id": [1, 2, 3, 4], "gameweek": [15, 15, 15, 16], "total_points": [3, 9, 6, 2]})
    ep = {1: 7.0, 2: 7.0, 3: 2.0, 4: 1.0}  # players 1 and 2 tie: the lower ID (step 4's sort)
    monkeypatch.setattr(backtest, "fpl_projection", lambda season, rows, data_dir: pd.DataFrame(
        {"fpl": rows["player_id"].map(ep).to_numpy(float)}, index=rows.index))
    assert R.fpl_captains([15], pg=pg) == {15: {"fpl": 6.0}}
    ep.update({1: np.nan, 2: np.nan, 3: np.nan})  # fewer than half have FPL's number: no data
    assert np.isnan(R.fpl_captains([15], pg=pg)[15]["fpl"])


# ---------- the records and the check (fake world) ----------

@pytest.fixture
def live_world(monkeypatch, tmp_path):
    """Live files for GW1 to GW4 of main; GW2's file was saved before step 3d.1 (no ranges)."""
    fake.install(monkeypatch)
    data = tmp_path / "data"
    for gw in range(1, 5):
        fake.write_file(data, fake.projections("main", gw, ranges=gw != 2), "main", gw)
    return data, fake.variants_file(tmp_path)


def test_live_record_scores_ranges_only_for_files_with_ranges(live_world):
    data, vf = live_world
    rec = record.live_record(data, vf)
    r = rec.tables["ranges"]
    assert set(r["gameweek"].dropna()) == {1, 3, 4}  # GW2's file has no ranges (edge case F13)
    gw4 = rec.rows[rec.rows["gameweek"] == 4]
    double = gw4["n_fixtures"] == 2  # club 1 plays twice in GW4: the sum has no range
    assert double.any() and gw4.loc[double, "expected_share"].isna().all() and gw4.loc[~double, "expected_share"].notna().all()
    all_rows = r[(r["gameweek"] == 1) & (r["position"] == "all") & (r["label"] == "all")].iloc[0]
    assert all_rows["rows"] == 24 and set(r["label"]) == {"high", "medium", "low", "all"}
    for name in record.SCOREBOARD:
        assert list(rec.tables[name].columns) == list(record.SCOREBOARD_COLUMNS[name]), name


def test_backtest_record_has_exact_shares_and_the_check_marks_it_in_sample(monkeypatch, tmp_path):
    fake.install(monkeypatch)
    bt = record.backtest_record(tmp_path / "data", fake.variants_file(tmp_path), bt=fake.backtest_frame())
    assert bt.rows["expected_share"].between(0.5, 1.0).all() and bt.rows["confidence"].notna().all()
    for name in ("ranges", "outcome_bands", "top_end", "captain"):
        assert len(bt.tables[name]) and set(bt.tables[name]["record"]) == {"backtest"}, name
    lines = check.check_scoreboard(bt)
    assert statuses(lines) == ["OK"] and "in-sample" in lines[0][1]
    assert statuses(check.check_top_end(bt)) == ["OK"]
    assert "in-sample" in record.IN_SAMPLE.lower()


def statuses(lines):
    return [s for s, _ in lines]


def test_check_rules_find_gaps(live_world):
    data, vf = live_world
    rec = record.live_record(data, vf)
    assert statuses(check.check_scoreboard(rec)) == ["OK"]
    assert statuses(check.check_top_end(rec)) == ["OK"]
    rec.tables["captain"] = rec.tables["captain"][rec.tables["captain"]["gameweek"] != 3]
    assert statuses(check.check_scoreboard(rec)) == ["PROBLEM"]
    te = rec.tables["top_end"]
    rec.tables["top_end"] = te.assign(ours_top20=te["ours_top20"] + 0.5)
    assert statuses(check.check_top_end(rec)) == ["PROBLEM"]


def test_live_range_rule(live_world):
    data, vf = live_world
    rec = record.live_record(data, vf)
    lines = check.check_ranges_live(rec)
    assert statuses(lines) in (["INFO"], ["OK"]) and "have no range" in lines[0][1]  # GW2 and the double gameweek
    rec.tables["ranges"] = SB.ranges(range_rows())  # 75% inside, 93% expected, 60 rows
    lines = check.check_ranges_live(rec)
    assert "PROBLEM" in statuses(lines) and any("MID high" in t for _, t in lines)


def test_bar_rule_lines(live_world, tmp_path):
    data, vf = live_world
    rec = record.live_record(data, vf, bar_file=tmp_path / "none.json")
    assert statuses(check.check_bar(rec, rec)) == ["INFO"] and "no bar yet" in check.check_bar(rec, rec)[0][1]
    broken = tmp_path / "broken.json"
    broken.write_text(json.dumps({**BAR, "rules": []}))
    rec = record.live_record(data, vf, bar_file=broken)
    assert statuses(check.check_bar(rec, rec)) == ["PROBLEM"]
    good = tmp_path / "bar.json"
    good.write_text(json.dumps({**BAR, "first_gameweek": 1, "last_gameweek": 4, "gameweeks_needed": 3}))
    rec = record.live_record(data, vf, bar_file=good)
    lines = check.check_bar(rec, rec)
    assert set(statuses(lines)) == {"INFO"}  # pass or fail is a decision for the chat, not a fault
    assert sum(t.startswith("Bar, GW") for _, t in lines) == 4 + 1  # one line per gameweek and the total
    assert any(("PASS" in t or "FAIL" in t or "OPEN" in t) and "GW1 to GW4" in t for _, t in lines)


def test_shares_rule(monkeypatch, tmp_path):
    fake.install(monkeypatch)
    bt = record.backtest_record(tmp_path / "data", fake.variants_file(tmp_path), bt=fake.backtest_frame())
    exact = shares.make(bt.rows.rename(columns={"expected_share": "inside_share"}))
    monkeypatch.setattr(shares, "load_table", lambda path=None: exact)
    assert statuses(check.check_shares(bt)) == ["OK"]
    shifted = {**exact, "overall": exact["overall"] - 0.05,
               "cells": [{**c, "share": c["share"] - 0.05} for c in exact["cells"]]}
    monkeypatch.setattr(shares, "load_table", lambda path=None: shifted)
    assert statuses(check.check_shares(bt)) == ["PROBLEM"]
