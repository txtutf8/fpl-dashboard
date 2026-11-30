"""Step 4: the tables from scored rows (metrics.py), on hand-made rows."""

import numpy as np
import pandas as pd
import pytest

from src.fpl.record import examples, metrics, rows as R


def scored(n=1, **cols):
    """n scored rows with simple defaults; cols override columns (scalars or lists)."""
    base = {"record": "backtest", "variant": "main", "season": "2025-26", "gameweek": 5, "player_id": range(1, n + 1),
            "name": "P", "position": "MID", "n_fixtures": 1, "p_0": 0.1, "p_1_59": 0.1, "p_60_89": 0.2, "p_90": 0.6,
            "projected": 2.0, "minutes": 90, "goals": 0, "xg": 0.1, "assists": 0, "xa": 0.1, "actual": 2.0,
            "fpl": np.nan, "season_average": 1.0, **{c: 0.0 for c in R.PART_COLUMNS + R.REAL_PART_COLUMNS}}
    base.update(cols)
    return pd.DataFrame({k: (list(v) if not np.isscalar(v) and not isinstance(v, str) else [v] * n)
                         for k, v in base.items()}).reindex(columns=R.ROW_COLUMNS)


def errs(rows):
    return metrics.errors(rows)


# ---------- errors ----------

def test_buckets_of_real_minutes():
    assert list(metrics.buckets(pd.Series([0, 1, 59, 60, 89, 90]))) == ["0", "1-59", "1-59", "60-89", "60-89", "90"]


def test_most_likely_bucket_takes_the_first_of_equal_chances():
    rows = scored(2, p_0=[0.4, 0.1], p_1_59=[0.4, 0.2], p_60_89=[0.1, 0.35], p_90=[0.1, 0.35])
    assert list(metrics.likely_buckets(rows)) == ["0", "60-89"]


def parts(projected: dict | None = None, real: dict | None = None, **cols) -> dict:
    """Columns for one scored row with these projected and real points per part (reason name -> points).
    projected and actual are the sums of the parts, as in step 3d's table and FPL's points."""
    projected, real = projected or {}, real or {}
    out = {**cols}
    for name, part in metrics.REASON_PARTS.items():
        out[part] = projected.get(name, 0.0)
        out[f"real_{part}"] = real.get(name, 0.0)
    out["projected"] = sum(projected.values())
    out["actual"] = sum(real.values())
    return out


@pytest.mark.parametrize("cols, want", [
    # The two fact rules come first.
    (parts({"minutes": 1.8, "goals": 1.5}, {}, p_0=0.10, minutes=0), "injury"),  # 90% to play, 0 minutes
    (parts({"minutes": 0.6, "goals": 1.5}, {}, p_0=0.30, minutes=0), "minutes"),  # 70%: not injury; goals gap larger
    # Else the part with the largest gap in the direction of the miss.
    (parts({"minutes": 1.8, "goals": 0.5}, {"minutes": 2, "goals": 5}, minutes=90), "goals"),
    (parts({"minutes": 1.8, "goals": 0.5}, {"minutes": 1}, minutes=30), "minutes"),  # a sub: -0.8 beats -0.5
    (parts({"minutes": 1.8, "clean_sheet": 1.6, "goals": 0.2}, {"minutes": 2}, minutes=90), "clean_sheet"),
    (parts({"minutes": 1.8, "clean_sheet": 1.6}, {"minutes": 1}, minutes=40), "clean_sheet"),  # no clean sheet <60
    (parts({"minutes": 1.8, "assists": 0.3}, {"minutes": 2, "assists": 3}, minutes=90), "assists"),
    (parts({"minutes": 1.8, "deductions": -0.4}, {"minutes": 2, "deductions": -3}, minutes=90), "deductions"),  # red
    (parts({"minutes": 1.8, "defensive": 0.4}, {"minutes": 2, "defensive": 2}, minutes=90), "defensive"),
    (parts({"minutes": 1.8, "bonus": 0.3}, {"minutes": 2, "bonus": 3}, minutes=90), "bonus"),
    (parts({"minutes": 1.8, "saves": 0.5}, {"minutes": 2, "saves": 3}, minutes=90), "saves"),
    # The direction: goals +4, clean sheet -4.5, bonus +1.5 -> scored 1 more than projected: goals, not clean sheet.
    (parts({"minutes": 2, "clean_sheet": 4.5}, {"minutes": 2, "goals": 4, "bonus": 1.5}, minutes=90), "goals"),
    # Equal gaps: the first part in the order (goals before bonus).
    (parts({"minutes": 2}, {"minutes": 2, "goals": 3, "bonus": 3}, minutes=90), "goals"),
    (parts({"minutes": 2}, {"minutes": 2}, minutes=90), "other"),  # no error
])
def test_miss_reasons_follow_the_rules_in_order(cols, want):
    assert errs(scored(**cols))["reason"].iloc[0] == want


def test_every_reason_has_a_label_and_every_part_a_reason():
    assert set(metrics.REASON_PARTS) | {"injury", "other"} == set(metrics.REASONS)
    assert sorted(metrics.REASON_PARTS.values()) == sorted(R.PART_COLUMNS)  # every part of step 3d's table


def test_part_gaps_add_up_and_a_double_gameweek_keeps_only_exact_parts():
    rows = scored(2, **{k: [v, v] for k, v in parts({"minutes": 1.8, "goals": 1.0, "saves": 0.5},
                                                     {"minutes": 4, "goals": 4, "saves": 1}).items()},
                  n_fixtures=[1, 2], minutes=[90, 150])
    g = metrics.part_gaps(rows)
    total = rows["actual"] - rows["projected"]
    assert np.allclose(g.sum(axis=1), total)
    assert g.loc[0, "minutes"] == pytest.approx(2.2) and g.loc[0, "other"] == 0.0
    # A double gameweek: the appearance and saves points cannot be split by match, so their gap is "other".
    assert g.loc[1, "minutes"] == 0.0 and g.loc[1, "saves"] == 0.0 and g.loc[1, "other"] == pytest.approx(2.7)
    assert g.loc[1, "goals"] == pytest.approx(3.0)
    assert list(errs(rows)["reason"]) == ["goals", "goals"]


def test_double_gameweek_with_0_minutes_is_minutes():
    e = errs(scored(**parts({"minutes": 3.0, "goals": 1.0}, {}, n_fixtures=2, minutes=0, p_0=0.3)))
    assert e["reason"].iloc[0] == "minutes"


def test_double_gameweek_has_no_buckets_and_no_minutes_rule():
    e = errs(scored(n_fixtures=2, minutes=100))
    assert pd.isna(e["bucket_projected"].iloc[0]) and pd.isna(e["bucket_actual"].iloc[0])
    assert e["reason"].iloc[0] == "other"


def test_error_sign_and_the_chance_to_play():
    e = errs(scored(projected=3.0, actual=1.0, p_0=0.2, p_1_59=0.1, p_60_89=0.1, p_90=0.6))
    assert e["error"].iloc[0] == pytest.approx(2.0)  # + = too high
    assert e["chance_to_play"].iloc[0] == pytest.approx(0.8)


def test_gaps_add_up_to_actual_minus_projected():
    rows = scored(2, n_fixtures=[1, 2], projected=[3.0, 6.0], actual=[7.0, 2.0], pts_appearance=[1.8, 3.6],
                  real_pts_appearance=[2.0, 4.0], pts_goals=[0.5, 1.0], real_pts_goals=[5.0, 0.0],
                  pts_bonus=[0.2, 0.4], real_pts_bonus=[0.0, 0.0])
    e = errs(rows)
    total = e[metrics.GAP_COLUMNS].sum(axis=1)
    assert np.allclose(total, e["actual"] - e["projected"])
    assert e["gap_finishing"].iloc[0] == pytest.approx(4.5) and e["gap_minutes"].iloc[0] == pytest.approx(0.2)
    assert e["gap_minutes"].iloc[1] == 0.0  # a double gameweek: the appearance gap goes to "other"


def test_errors_table_has_the_contract_columns():
    assert list(errs(scored(3)).columns) == list(metrics.COLUMNS["errors"])
    assert list(errs(scored(0)).columns) == list(metrics.COLUMNS["errors"])


def test_hand_example_matches_the_errors_function():
    res = examples.compare(errs(examples.scored_rows()))
    assert res["ok"].all() and len(res) == 10
    reasons = set(r[4] for r in examples.HAND.values())
    assert {"injury", "minutes", "goals", "assists", "clean_sheet"} <= reasons  # the two facts and three parts
    rows = examples.scored_rows()  # the hand parts add up to the projected points and to FPL's real points
    assert np.allclose(rows[R.PART_COLUMNS].sum(axis=1), rows["projected"], atol=0.001)
    assert np.allclose(rows[R.REAL_PART_COLUMNS].sum(axis=1), rows["actual"])


# ---------- summary and the top-10 hit rate ----------

def test_top_hit_rate_counts_ties_in_the_real_top():
    g = pd.DataFrame({"player_id": range(12), "projected": np.arange(12, 0, -1.0),
                      "actual": [9, 9, 0, 0, 0, 0, 0, 0, 0, 2, 9, 9]})
    # our top 10: players 0-9. Real top 10: the 10th best real score is 0, so every player counts.
    assert metrics.top_hit_rate(g) == 1.0
    g["actual"] = [9, 9, 1, 1, 1, 1, 1, 1, 0, 0, 9, 9]  # 10th best = 1: players 8 and 9 miss
    assert metrics.top_hit_rate(g) == 0.8
    assert np.isnan(metrics.top_hit_rate(g.head(5)))


def test_summary_rows_per_gameweek_season_and_all():
    a = scored(20, gameweek=1, projected=2.0, actual=1.0, fpl=3.0)
    b = scored(20, gameweek=2, projected=1.0, actual=1.0, fpl=np.nan)
    c = scored(20, gameweek=1, season="2024-25", projected=1.0, actual=2.0, fpl=1.0)
    s = metrics.summary(errs(pd.concat([a, b, c], ignore_index=True)))
    gw1 = s[(s["season"] == "2025-26") & (s["gameweek"] == 1)].iloc[0]
    assert gw1["mae"] == 1.0 and gw1["bias"] == 1.0 and gw1["fpl_mae"] == 2.0 and gw1["fpl_rows"] == 20
    season = s[(s["season"] == "2025-26") & s["gameweek"].isna()].iloc[0]
    assert season["rows"] == 40 and season["gameweeks"] == 2 and season["mae"] == 0.5
    assert season["fpl_rows"] == 20 and season["mae_on_fpl_rows"] == 1.0  # ours on FPL's rows only
    every = s[s["season"] == metrics.ALL].iloc[0]
    assert every["rows"] == 60 and every["gameweeks"] == 3 and pd.isna(every["gameweek"])
    assert list(s.columns) == list(metrics.COLUMNS["summary"])


# ---------- calibration ----------

def test_calibration_groups():
    rows = scored(6, projected=[-0.1, 1.0, 3.5, 4.2, 5.5, 9.0], actual=[0, 1, 3, 5, 6, 8])
    cal = metrics.calibration(errs(rows))
    two = cal[cal["groups"] == "2-point"].set_index("group")
    assert two.loc["0–2", "rows"] == 2  # a negative projection counts in 0-2
    assert two.loc["8+", "rows"] == 1 and two.loc["6–8", "rows"] == 0
    one = cal[cal["groups"] == "1-point above 3"].set_index("group")
    assert list(one.index) == ["3–4", "4–5", "5–6", "6+"]
    assert one.loc["4–5", "projected"] == 4.2 and one.loc["4–5", "actual"] == 5.0
    assert one.loc["4–5", "difference"] == pytest.approx(-0.8)


# ---------- variant comparison ----------

def test_variant_comparison_uses_only_the_shared_rows():
    main = pd.concat([scored(10, gameweek=g, projected=2.0, actual=1.0) for g in (1, 2)], ignore_index=True)
    ch = pd.concat([scored(10, gameweek=1, variant="b", projected=1.5, actual=1.0),
                    scored(10, gameweek=2, variant="b", projected=3.0, actual=1.0),
                    scored(5, gameweek=3, variant="b", projected=1.0, actual=1.0)], ignore_index=True)
    vc = metrics.variant_comparison(errs(pd.concat([main, ch], ignore_index=True)), "main")
    r = vc.iloc[0]
    assert len(vc) == 1 and r["variant"] == "b" and r["main"] == "main"
    assert r["rows"] == 20 and r["gameweeks"] == 2  # GW3 is not in main: left out
    assert r["mae"] == pytest.approx(1.25) and r["main_mae"] == 1.0 and r["mae_difference"] == pytest.approx(0.25)
    assert r["better_gameweeks"] == 1 and r["share_better"] == 0.5
    assert r["main_calibration_error"] == pytest.approx(1.0)


def test_no_comparison_with_one_variant():
    assert metrics.variant_comparison(errs(scored(3)), "main").empty


# ---------- pick quality, position, misses ----------

def test_pick_quality_ranks_the_same_players_by_each_method():
    n = 25
    rows = scored(n, projected=np.arange(n, 0, -1.0), actual=np.arange(n, 0, -1.0),
                  fpl=np.arange(1.0, n + 1), season_average=np.r_[np.full(5, 9.0), np.zeros(n - 5)])
    pq = metrics.pick_quality(errs(rows)).set_index("ranked_by")
    assert set(pq.index) == {"variant", "fpl", "season_average"}
    assert pq.loc["variant", "top_5"] == np.mean([25, 24, 23, 22, 21])
    assert pq.loc["fpl", "top_5"] == np.mean([1, 2, 3, 4, 5])  # FPL ranked them the wrong way round
    assert pq.loc["season_average", "top_5"] == np.mean([25, 24, 23, 22, 21])
    assert pq.loc["variant", "players"] == n


def test_pick_quality_without_fpl_numbers_has_no_fpl_row():
    rows = scored(25, projected=np.arange(25.0), actual=np.arange(25.0), fpl=[1.0] * 5 + [np.nan] * 20)
    pq = metrics.pick_quality(errs(rows))
    assert set(pq["ranked_by"]) == {"variant", "season_average"} and (pq["players"] == 25).all()
    assert pq["top_20"].notna().all()


def test_bias_by_position():
    rows = scored(4, position=["GK", "DEF", "DEF", "FWD"], projected=[1, 2, 4, 1], actual=[1, 1, 1, 3])
    b = metrics.bias_by_position(errs(rows)).set_index("position")
    assert b.loc["DEF", "bias"] == 2.0 and b.loc["DEF", "mae"] == 2.0 and b.loc["FWD", "bias"] == -2.0
    assert b.loc["MID", "rows"] == 0


def test_biggest_misses_are_the_largest_errors_per_gameweek():
    rows = scored(15, projected=2.0, actual=list(range(15)))
    bm = metrics.biggest_misses(errs(rows), n=3)
    assert list(bm["actual"]) == [14, 13, 12] and list(bm["rank"]) == [1, 2, 3]


def test_reason_shares_add_up_to_one():
    rows = pd.concat([scored(**parts({"minutes": 2.0, "goals": 1.0}, {}, minutes=0, p_0=0.1)),
                      scored(**parts({"minutes": 1.0, "goals": 1.0}, {}, minutes=0, p_0=0.5)),
                      scored(**parts({"minutes": 2.0, "goals": 1.0}, {"minutes": 2, "goals": 10}, minutes=90)),
                      scored(**parts({"minutes": 2.0, "goals": 1.0}, {"minutes": 2, "goals": 1}, minutes=90))],
                     ignore_index=True).assign(player_id=[1, 2, 3, 4])
    rs = metrics.reason_shares(errs(rows))
    assert rs["error_share"].sum() == pytest.approx(1.0)
    assert list(rs["reason"]) == list(metrics.REASONS)
    assert {k: v for k, v in zip(rs["reason"], rs["rows"]) if v} == {"injury": 1, "minutes": 1, "goals": 1, "other": 1}
    assert rs.set_index("reason").loc["goals", "error_share"] == pytest.approx(9 / 14)  # errors 3, 2, 9, 0
