"""Step 11.1c: Record (lean), Spot check and Back-test by season (app/record_lean.py, app/record_render.py, the page).
Hand-made data only: step 4's fake world (tests/record/fake_record.py), hand-made bars, scores and live numbers. No
real team ID anywhere.

The same-numbers tests give the new screens step 4's, step 4.2's, step 4.5's, step 1.9's, step 5's and step 6a.1's
tables and check that every number the old Track record card showed is on the new screen, in the same format (the step
file, "Same numbers"). The first commit of step 11.1c ran them against the old cards too, with the same tables; they
passed, and then the old cards were deleted. The texts each test checks are the old cards' texts."""

import json
import time
from html import escape
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import fake_app as fake
from app import advanced as ADV
from app import model_team_view as MV
from app import record_lean as L
from app import record_render as RR
from app import record_view as RV
from app import render as R
from app import sources
from app import style as S
from src.fpl import record
from src.fpl.optimizer import team as T
from src.fpl.record import model_team as RM
from test_app_live import so_far as hand_so_far
from test_app_model_team import decision, write
from test_app_page import at_section, component_html, page, run, texts  # noqa: F401  (page: the step 5 fixture)

num, pct, signed = R.num, R.pct, R.signed
BAR = {"decided_on": "2026-08-01", "season": "2026-27", "first_gameweek": 1, "last_gameweek": 6,
       "gameweeks_needed": 4, "rules": [
           {"name": "Typical error below FPL's", "measure": "rmse", "against": "fpl", "test": "beats"},
           {"name": "Top 20 at least FPL's", "measure": "top20", "against": "fpl", "test": "matches_or_beats"}]}


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """Step 4's fake world: GW1 to GW4 scored live (two variants), a hand-made bar GW1-6 (4 needed), the back-test."""
    tmp = tmp_path_factory.mktemp("world")
    with pytest.MonkeyPatch.context() as mp:
        fr = fake.fake_record
        fr.install(mp)
        vf = fr.variants_file(tmp, ("main", "b"))
        data = tmp / "data"
        for gw in range(1, 5):
            for name in ("main", "b"):
                fr.write_file(data, fr.projections(name, gw), name, gw)
        bar = tmp / "bar.json"
        bar.write_text(json.dumps(BAR))
        live = record.live_record(data, vf, bar)
        bt = record.backtest_record(data, vf, bt=fr.backtest_frame(), bar_file=bar)
    return SimpleNamespace(t=live.tables, bar=live.bar, problems=live.bar_problems, bt=bt.tables,
                           variants=sources.variants(vf))


def check(texts_: list[str], new: str):
    """Every text shows on the new screen."""
    for text in texts_:
        assert text in new, f"new screen: {text!r}"


def _ok(x) -> bool:
    return x is not None and not (isinstance(x, float) and np.isnan(x)) and not pd.isna(x)


def body(row: L.Row) -> str:
    """The open row's HTML."""
    return RR.row(row, True, RR.BODIES[row.key](row))


# ---------- same numbers: the scoreboard (step 4.2), the bar, the key numbers ----------

def scoreboard_texts(s: dict) -> list[str]:
    t, c, e, r = s["top20"], s["captain"], s["rmse"], s["range"]
    out = [num(t[k], 2) for k in ("ours", "fpl", "average", "best") if _ok(t[k])]
    out += [num(c[k], 1) for k in ("ours", "fpl", "average", "best") if _ok(c[k])]
    out += [num(e[k], 2) for k in ("ours", "fpl", "average") if _ok(e[k])]
    out += [f"{pct(s['share_of_best'])} of best"] if _ok(s["share_of_best"]) else []
    return out + ([pct(r["inside"], 1), f"expected {pct(r['expected'], 1)}"] if r else [])


def gameweek_texts(g: pd.DataFrame) -> list[str]:
    out = []
    for r in g.itertuples(index=False):
        out.append(f"GW{int(r.gameweek)}")
        out += [num(v, 2) for v in (r.ours_top20, r.fpl_top20, r.best_top20, r.rmse, r.rmse_fpl) if _ok(v)]
        out += [num(v, 0) for v in (r.fpl_points, r.best_points) if _ok(v)]
        out += [f"{escape(str(r.ours_name))} {num(r.ours_points, 0)}"] if _ok(r.ours_points) else []
        out += [escape(str(r.best_name))] if _ok(r.best_name) else []
        out += [pct(r.inside), pct(r.expected)] if _ok(r.inside) else []
        out += [str(r.bar)] if _ok(r.bar) else []
    return out


def bands_texts(b: pd.DataFrame) -> list[str]:
    return [t for r in b.itertuples(index=False)
            for t in (escape(str(r.label)), f"{int(r.rows):,}", num(r.rmse, 2), num(r.rmse_fpl, 2),
                      num(r.rmse_season_average, 2))]


def key_texts(k: dict) -> list[str]:
    out = [f"±{k['mae']:.2f}", f"{k['gameweeks']} gameweeks", f"{k['rows']:,} player-gameweeks", signed(k["bias"])]
    out += [f"{10 * k['top10']:.1f} of 10"] if k["top10"] is not None else []
    return out + ([f"±{k['ours_on_fpl']:.2f}", f"±{k['fpl']:.2f}", f"{k['fpl_rows']:,} player-gameweeks"]
                  if k["fpl"] is not None else [])


def test_same_numbers_scoreboard_bar_and_key_numbers_live(world):
    t, variant = world.t, "main"
    season = RV.scoreboard_season(t, "live")
    s = RV.scoreboard_totals(t, variant, season)
    g = RV.scoreboard_gameweeks(t, variant, season)
    b = RV.outcome_bands(t, variant, season)
    k = RV.key_numbers(t, variant, season)
    new = body(L.how_far_off(t, variant, world.bt))
    check(scoreboard_texts(s) + gameweek_texts(g) + bands_texts(b) + key_texts(k), new)
    # The bar: its verdict and its six gameweeks now draw the ring (same results, same counts).
    total = RV.bar_total(t, variant)
    ring = L.ring(t, variant, world.bar, world.problems)
    states = {p["gameweek"]: p["state"] for p in ring["parts"]}
    results = RV.bar_gameweeks(t, variant, world.bar)
    assert {g_: states[g_] for g_ in results} == results
    assert sum(1 for x in states.values() if x == "pass") == int(total["gameweeks_passed"])
    assert sum(1 for x in states.values() if x == "not yet") == int(total["gameweeks_left"])
    assert ring["headline"] == f"Needs {int(total['gameweeks_needed'])} of 6 weeks. {int(total['gameweeks_passed'])} passed so far."
    html = RR.test_card(ring)
    for g_, r in results.items():
        assert f"GW{g_} {r}" in html  # the ring's words for screen readers


def test_same_numbers_scoreboard_and_key_numbers_back_test_every_season(world):
    bt, variant = world.bt, "main"
    for season in RV.seasons(bt):
        rows = {r.key: r for r in L.backtest_rows(bt, variant, season, world.variants)}
        new = body(rows[L.HOW_FAR])
        k = RV.key_numbers(bt, variant, season)
        texts_ = key_texts(k)
        if season in L._scoreboard_seasons(bt):
            s = RV.scoreboard_totals(bt, variant, season)
            b = RV.outcome_bands(bt, variant, season)
            texts_ += scoreboard_texts(s) + bands_texts(b)
        check(texts_, new)
        assert "Back-test" in new and "Tuned on it, so flattering." in new  # R4


# ---------- same numbers: calibration, bias, reasons, luck, misses, comparison ----------

def calibration_texts(c: pd.DataFrame) -> list[str]:
    return [t for r in c.itertuples(index=False) if r.rows
            for t in (signed(r.difference), f"{int(r.rows):,}", f"{r.projected:.2f}", f"{r.actual:.2f}")]


def bias_texts(b: pd.DataFrame) -> list[str]:
    return [RV.bias_text(x) for x in b["bias"] if _ok(x)]


@pytest.mark.parametrize("kind", ["live", "backtest"])
def test_same_numbers_calibration_and_bias(world, kind):
    t = world.t if kind == "live" else world.bt
    for season in ([RV.newest_season(t)] if kind == "live" else RV.seasons(t)):
        c, b = RV.calibration(t, "main", season), RV.bias(t, "main", season)
        if kind == "live":
            new = body(L.too_high_or_low(world.bt, "main", t))
            assert new.index("Live, 2026/27") > new.index("Back-test")  # the live block follows, labelled
            new = new[new.index("Live, 2026/27"):]
        else:
            new = body({r.key: r for r in L.backtest_rows(t, "main", season, world.variants)}[L.BIAS])
        check(calibration_texts(c) + bias_texts(b), new)


@pytest.mark.parametrize("kind", ["live", "backtest"])
def test_same_numbers_reasons_luck_misses(world, kind):
    t = world.t if kind == "live" else world.bt
    for season in ([RV.newest_season(t)] if kind == "live" else RV.seasons(t)):
        rows = ({r.key: r for r in L.backtest_rows(t, "main", season, world.variants)} if kind == "backtest" else
                {L.WHY: L.why_we_missed(t, "main", season), L.LUCK: L.luck(t, "main", season),
                 L.MISSES: L.biggest_misses(t, "main", season)})
        r = RV.reasons(t, "main", season)
        check([escape(x) for x in r["label"]] + [pct(x) for x in r["share"]], body(rows[L.WHY]))
        lk, rarity = RV.luck(t, "main", season), RV.luck_rarity(t, "main", season)
        lt = []
        for x in lk.itertuples(index=False):
            lt += [escape(str(x.name)), f"{int(x.goals)} goals from {x.xg:.1f} xG",
                   f"{int(x.assists)} assists from {x.expected_assists:.1f}", signed(x.goals_gap, 1),
                   signed(x.assists_gap, 1), signed(x.points_gap, 1), x.chance_of,
                   f"{100 * x.chance:.1f}%" if x.chance >= 0.001 else "&lt;0.1%"]
            lt += [signed(v, 1) for v in (x.goals_score, x.assists_score, x.points_luck) if _ok(v)]
        if rarity and rarity["gaps"]:
            lt += [f"Of {rarity['gaps']} gaps", f"Here: {rarity['rare']}."]
        check(lt, body(rows[L.LUCK]))
        m = RV.misses(t, "main", season)
        mt = [t_ for x in m.itertuples(index=False)
              for t_ in (escape(str(x.name)), f"GW{int(x.gameweek)}", f"{x.projected:.1f}", f"{int(x.actual)}",
                         f"{abs(x.error):.1f}")]
        check(mt, body(rows[L.MISSES]))


def test_same_numbers_model_comparison(world):
    for t, seasons_ in ((world.t, [RV.newest_season(world.t)]), (world.bt, RV.seasons(world.bt))):
        for season in seasons_:
            c = RV.comparison(t, world.variants, season)
            row = L.comparison(t, world.variants, season)
            texts_ = []
            for x in c.itertuples(index=False):
                texts_ += [escape(str(x.variant)), f"GW{x.start_gameweek}", num(x.rmse, 3), num(x.mae, 3),
                           signed(x.bias), num(x.top5, 2)]
                texts_ += [signed(x.rmse_difference, 3)] if _ok(x.rmse_difference) else []
                if x.role != "main" and _ok(x.gameweeks) and x.gameweeks:
                    # The same counts. The old card printed the table's numbers as they were ("4.0" when the column
                    # holds a gap, "nan" for no shared gameweek); the new row prints whole numbers.
                    texts_.append(f"in {int(x.better_gameweeks)} of {int(x.gameweeks)} gameweeks")
            check(texts_, body(row))
    one = [v for v in world.variants if v["role"] == "main"]
    assert L.comparison(world.t, one) is None  # one variant: no row


# ---------- same numbers: this gameweek so far, the price forecast, the spot check, the model team ----------

def test_same_numbers_this_gameweek_so_far():
    s = hand_so_far()
    new = body(L.so_far(s))
    check(["6 of 10 matches finished, 312 players counted. 1 match postponed.", "16:40 UTC", "1.82", "FPL 2.21",
           "season avg 2.05", "0.97", "FPL 1.15", "season avg 1.17", "4.55", "FPL 2.95", "avg 4.30", "best 9.70",
           "Striker 16", "Wall 30", "Mid &lt;b&gt;One&lt;/b&gt; 4", "Bonus points can still change"], new)
    assert L.so_far(s).value == "ours 1.82, FPL 2.21 · provisional" and L.so_far(s).word == "Info"
    none_yet = L.so_far(hand_so_far(players=0, errors={}))
    assert "The numbers show when the first match has finished." in body(none_yet)
    assert "No saved projection for GW14" in body(L.so_far(hand_so_far(has_file=False, players=0)))
    failed = L.so_far(None, 14, "FPL did not answer. Try again later.")
    assert failed.title == "GW14 so far" and "FPL did not answer. Try again later." in body(failed)


def test_same_numbers_spot_check():
    rows = [{"player_id": 1, "name": "Mid <b>One</b>", "position": "MID", "club": "CHE", "club_name": "Chelsea",
             "price": 8.0, "flag": "Doubtful, 75%", "news": "Knock <i>x</i>", "next": "ARS (H)", "points": 6},
            {"player_id": 2, "name": "New", "position": "DEF", "club": "FUL", "club_name": "Fulham", "price": None,
             "flag": "No flag", "news": "", "next": "No match", "points": None}]
    saved = pd.Timestamp("2026-11-30T04:30:00Z")
    new = RR.spot(rows, set(), None, 12, saved, 13)
    check(["Next match · GW13", "GW12 points", "£8.0m", "Doubtful, 75%", "ARS (H)", "Mid &lt;b&gt;One&lt;/b&gt;",
           "Knock &lt;i&gt;x&lt;/i&gt;", "Mon 30 Nov, 04:30 UTC", "No flag", "No match", "MID · CHE", "DEF · FUL"], new)
    assert "<b>One</b>" not in new and "Chelsea" in new  # the club's full name (picture 23)


def score_rows() -> pd.DataFrame:
    """Step 6a.1's hand-made rows (tests/app/test_app_model_team.py, test_the_totals_and_the_table)."""
    return pd.DataFrame([
        {"team": T.MODEL, "gameweek": 2, "points": 60, "move": "A → B", "doubled_name": "B", "vice_used": False,
         "source": RM.SAVED},
        {"team": T.MODEL, "gameweek": 3, "points": 50, "move": "", "doubled_name": "C", "vice_used": True,
         "source": RM.MISSED},
        {"team": T.HOLD, "gameweek": 2, "points": 48, "move": "", "doubled_name": "B", "vice_used": False,
         "source": RM.SAVED},
        {"team": T.HOLD, "gameweek": 3, "points": 50, "move": "", "doubled_name": "B", "vice_used": False,
         "source": RM.SAVED},
        {"team": T.FPL, "gameweek": 3, "points": 55, "move": "", "doubled_name": "D", "vice_used": False,
         "source": RM.SAVED}])


def test_same_numbers_model_team():
    rows = score_rows()
    score = RM.Score(rows, {T.MODEL: {2: {}, 3: {}}}, {})
    tiles = MV.tiles(RM.totals(rows))
    table = MV.table_rows(RM.by_gameweek(rows))
    row = L.model_team(score, "GW4 so far (provisional): Model team 38.", MV.LIVE_NOTE)
    new = body(row)
    check(["110", "98", "55", "since GW2", "Model team +12 since GW2", "Model team −5 since GW3", "GW3", "GW2",
           "missed deadline", "C (vice)", "A → B", "GW4 so far (provisional): Model team 38."], new)
    # Forecast decision 1: the value line, and the word against FPL's numbers over the gameweeks both have (GW3).
    assert row.value == "Model team 110 · FPL's numbers 55 · No transfers 98"
    assert row.word == "Behind" and row.tone == L.BAD
    assert row.body["tiles"] == tiles and row.body["table"] == table
    # Three running totals: from 0 before the first scored gameweek, ending at each team's total.
    assert row.body["lines"][T.MODEL] == [(1, 0), (2, 60), (3, 110)]
    assert row.body["lines"][T.FPL] == [(2, 0), (3, 55)]
    assert "Model team 110" in new and "No transfers 98" in new and "FPL&#x27;s numbers 55" in new
    empty = L.model_team(RM.Score(rows.iloc[0:0], {}, {}))
    assert empty.value == "No gameweek is scored yet" and escape(MV.NO_FILE) in body(empty)


def test_step_46_each_teams_bank_next_to_its_total_and_per_gameweek():
    """Risk R21: the bank after each team's newest file next to its total; the open row gives the bank per gameweek."""
    rows = score_rows().assign(bank=[0.5, 0.0, 0.0, 0.0, 12.6])
    score = RM.Score(rows, {T.MODEL: {2: {}, 3: {}}}, {}, {T.MODEL: 0.0, T.HOLD: 0.0, T.FPL: 12.6})
    row = L.model_team(score)
    assert row.body["tiles"][0][:2] == ("Model team", "110 · Bank £0.0m")
    assert row.body["tiles"][2][:2] == ("FPL's numbers", "55 · Bank £12.6m")
    new = body(row)
    assert "Model team</b> 110 · Bank £0.0m" in new and "FPL&#x27;s numbers</b> 55 · Bank £12.6m" in new
    assert "Bank after: Model team £0.0m · No transfers £0.0m · FPL&#x27;s numbers £12.6m" in new  # GW3
    assert "Bank after: Model team £0.5m · No transfers £0.0m<" in new  # GW2: FPL's numbers had no file yet
    assert row.value == "Model team 110 · FPL's numbers 55 · No transfers 98"  # the value line is unchanged


def test_step_46_the_bank_on_the_row_is_the_newest_files(tmp_path, monkeypatch):
    """The bank on the row is the newest file's own `bank`, read by step 6a.1's score."""
    from src.fpl import load
    from test_app_model_team import decision as made
    rows = [{"player_id": p, "gameweek": 3, "minutes": 90, "total_points": 2} for p in range(1, 17)]
    monkeypatch.setattr(load, "player_gameweeks", lambda as_of=None, data_dir=None: pd.DataFrame(rows))
    write(tmp_path, {**made(3, start=3), "bank": 1.7})
    write(tmp_path, {**made(4, deadline="2026-08-22T10:00:00Z", saved_at="2026-08-22T08:00:00Z", start=3),
                     "bank": 0.9})
    score = RM.score(tmp_path)
    tiles = L.model_team(score).body["tiles"]
    assert tiles[0][1].endswith("Bank £0.9m") and score.newest[T.MODEL][1]["bank"] == 0.9


def test_step_46_the_banks_show_before_any_gameweek_is_scored():
    """Before the first scored gameweek (GW14 on 6 Dec 2026), the open row still names each team's bank."""
    score = RM.Score(score_rows().iloc[0:0], {T.MODEL: {14: {}}}, {t: (14, {}) for t in T.TEAMS},
                     {T.MODEL: 0.0, T.HOLD: 0.0, T.FPL: 12.6})
    row = L.model_team(score)
    assert row.value == "No gameweek is scored yet"
    line = "Bank after the newest file: Model team £0.0m (GW14) · FPL's numbers £12.6m (GW14) · No transfers £0.0m (GW14)."
    assert row.body["banks"] == line and escape(line) in body(row) and escape(MV.NO_SCORE) in body(row)
    assert "Bank after" not in body(L.model_team(RM.Score(score_rows().iloc[0:0], {}, {})))  # no file: no bank


# ---------- step 6a.2: a line per challenger's team, under main's teams ----------

def challenger_world(tmp_path, monkeypatch, results=(3, 4)):
    """Main's model team from GW3 (captain 13), a hand-made challenger c1's team from GW4 (captain 14, bank £0.3m),
    and a hand-made variants file with c1 active. Player p scores p points in each gameweek of results."""
    from pathlib import Path

    from src.fpl import load
    from test_app_model_team import decision as made
    rows = [{"player_id": p, "gameweek": g, "minutes": 90, "total_points": p} for g in results for p in range(1, 17)]
    rows = pd.DataFrame(rows, columns=["player_id", "gameweek", "minutes", "total_points"])
    monkeypatch.setattr(load, "player_gameweeks", lambda as_of=None, data_dir=None: rows)
    gw4 = {"deadline": "2026-08-22T10:00:00Z", "saved_at": "2026-08-22T08:00:00Z"}
    write(tmp_path, {**made(3, start=3), "bank": 0.0})
    write(tmp_path, {**made(4, start=3, **gw4), "bank": 0.0})
    write(tmp_path, {**made(4, team="model-c1", start=4, **gw4), "captain": 14, "vice": 13, "variant": "c1",
                     "bank": 0.3})
    real = json.loads((Path(__file__).resolve().parents[2] / "config" / "variants.json").read_text())
    main = next(v for v in real["variants"] if v["role"] == "main")
    c1 = {**main, "name": "c1", "role": "challenger", "start_gameweek": 4, "description": "hand-made challenger",
          "settings": {**main["settings"], "assists_per_goal": 0.85}}
    path = tmp_path / "variants.json"
    path.write_text(json.dumps({"variants": [main, c1]}))
    return RM.score(tmp_path, path)


def test_step_6a2_a_challengers_line_from_a_hand_made_file(tmp_path, monkeypatch):
    """c1's team scores 98 in GW4 (the 11's 84 points, captain 14 twice); main's model team 97 (captain 13). The open
    row: a tile under main's, and c1's points in GW4's line. The closed row's value line is unchanged."""
    row = L.model_team(challenger_world(tmp_path, monkeypatch))
    assert row.body["challengers"] == [("Challenger c1", "98 · Bank £0.3m",
                                        "Model team 97 in the same 1 gameweek · gap +1 · since GW4")]
    assert row.value == "Model team 194" and row.body["tiles"][0][1] == "194 · Bank £0.0m"
    new = body(row)
    assert "<b>Challenger c1</b> 98 · Bank £0.3m" in new
    assert new.index("<b>Model team</b>") < new.index("<b>Challenger c1</b>") < new.index("By gameweek")
    gw4 = new[new.index("<b>GW4</b>"):new.index("<b>GW3</b>")]
    gw3 = new[new.index("<b>GW3</b>"):]
    assert "Model team 97 · No transfers – · FPL&#x27;s numbers – · Challenger c1 98" in gw4
    assert "Bank after: Model team £0.0m · Challenger c1 £0.3m" in gw4
    assert "Challenger c1" not in gw3.split("</li>")[0]  # before its start: no line for it


def test_step_6a2_a_challengers_line_before_any_gameweek_is_scored(tmp_path, monkeypatch):
    row = L.model_team(challenger_world(tmp_path, monkeypatch, results=()))
    assert row.value == "No gameweek is scored yet"
    assert row.body["challengers"] == [("Challenger c1", "– · Bank £0.3m", "started GW4, no gameweek scored yet")]
    assert row.body["banks"] == "Bank after the newest file: Model team £0.0m (GW4) · Challenger c1 £0.3m (GW4)."
    assert "<b>Challenger c1</b> – · Bank £0.3m" in body(row)


# ---------- the status words (lean decision 7): a test per row and per word ----------

def test_the_words_and_their_tones():
    assert L.WORDS == {"Better": L.GOOD, "Worse": L.BAD, "Same": L.MUTED, "On target": L.GOOD, "Off": L.LOOK,
                       "Watch": L.LOOK, "Fine": L.GOOD, "As expected": L.MUTED, "Info": L.MUTED, "Ahead": L.GOOD,
                       "Behind": L.BAD, "Level": L.MUTED}
    for w, tone in L.WORDS.items():
        html = RR.word(w)
        assert f"class='rc-word {RR.TONE_CLASS[tone]}'" in html and escape(w) in html  # a dot and the word


def test_how_far_off_better_worse_same():
    assert L.word_how_far(1.83, 2.21) == "Better"
    assert L.word_how_far(2.30, 2.21) == "Worse"
    assert L.word_how_far(2.214, 2.206) == "Same"  # equal at 2 decimals
    assert L.word_how_far(1.83, None) == "Info"


def test_floor_to_ceiling_on_target_or_off():
    assert L.word_range(0.932, 0.93) == "On target"
    assert L.word_range(0.95, 0.93) == "On target"  # 2 percentage points: still on target
    assert L.word_range(0.951, 0.93) == "Off" and L.word_range(0.90, 0.93) == "Off"
    assert L.word_range(None, 0.93) == "Info"


def bands(rows, diffs) -> pd.DataFrame:
    return pd.DataFrame({"group": ["0–2", "2–4", "4–6", "6–8", "8+"][:len(rows)], "rows": rows,
                         "projected": [1.0] * len(rows), "actual": [1.0] * len(rows), "difference": diffs})


def test_too_high_or_low_watch_or_fine():
    assert L.word_bands(bands([600, 300, 50], [0.03, -0.01, -0.5])) == "Watch"  # 50+ rows, 0.5 off
    assert L.word_bands(bands([600, 300, 49], [0.03, -0.01, 1.44])) == "Fine"  # under 50 rows: too few to read
    assert L.word_bands(bands([600, 300], [0.49, -0.49])) == "Fine"
    assert L.word_bands(bands([0], [np.nan])) == "Info"
    assert L.bands_line(bands([600, 300, 84], [0.03, -0.01, -0.57])) == "Middle forecasts run a little low"
    assert L.bands_line(bands([600, 300, 84, 60], [0.03, -0.01, -0.2, 1.2])) == "Big forecasts run high"
    assert L.bands_line(bands([600, 300], [0.1, -0.2])) == "Every forecast level within 0.5 points"


def test_why_we_missed_watch_or_as_expected():
    r = pd.DataFrame({"label": ["Goals", "Minutes and rotation", "Clean sheets"], "share": [0.40, 0.35, 0.25]})
    assert L.word_reasons(r) == "Watch"
    r = pd.DataFrame({"label": ["Goals", "Minutes and rotation", "Clean sheets"], "share": [0.39, 0.36, 0.25]})
    assert L.word_reasons(r) == "As expected"
    assert L.word_reasons(r.iloc[0:0]) == "Info"


def test_why_we_missed_value_line_uses_short_words(world):
    """Picture 07: "Goals, minutes, clean sheets: 72%" fits one line; the open row keeps step 4's labels."""
    from src.fpl.record import REASONS
    assert set(L.SHORT_REASONS) == set(REASONS)  # a word for every reason of step 4
    row = L.why_we_missed(world.t, "main")
    r = RV.reasons(world.t, "main", RV.newest_season(world.t))
    words = [L.SHORT_REASONS[c] for c in r["reason"].head(3)]
    text = ", ".join(words)
    assert row.value == f"{text[:1].upper()}{text[1:]}: {pct(r['share'].head(3).sum())}"
    assert all(escape(x) in body(row) for x in r["label"])  # the bars keep step 4's labels


def test_misses_hot_luck_comparison_and_so_far_say_info(world):
    """Step 11.1f: the price forecast's row left Record (Advanced › Price tonight, lean decision 10)."""
    rows = [L.biggest_misses(world.t, "main"), L.luck(world.t, "main"), L.comparison(world.t, world.variants),
            L.so_far(hand_so_far()), L.running_hot(None, None, None)]
    assert {r.key: r.word for r in rows} == {L.MISSES: "Info", L.LUCK: "Info", L.COMPARE: "Info",
                                            L.SO_FAR: "Info", L.HOT: "Info"}


def test_model_team_ahead_behind_level():
    assert (L.word_model_team(3), L.word_model_team(-1), L.word_model_team(0), L.word_model_team(None)) == \
        ("Ahead", "Behind", "Level", "Info")


# ---------- the test: the ring ----------

def bar_rows(results: dict, missing=()) -> dict:
    rows = [("live", "main", "2026-27", g, "gameweek", r) for g, r in results.items()]
    rows += [("live", "main", "2026-27", g, record.scoreboard.MISSING_RULE, "fail") for g in missing]
    cols = ["record", "variant", "season", "gameweek", "rule", "result"]
    empty = pd.DataFrame(columns=["record", "variant", "season", "gameweek"])
    return {"bar_status": pd.DataFrame(rows, columns=cols), "top_end": empty}


def test_the_ring_follows_the_bars_own_result_per_gameweek():
    bar = dict(BAR, first_gameweek=13, last_gameweek=18)
    t = bar_rows({13: "pass", 14: "fail"}, missing=())
    r = L.ring(t, "main", bar)
    assert [p["state"] for p in r["parts"]] == ["pass", "fail", "not yet", "not yet", "not yet", "not yet"]
    assert r["label"] == "THE TEST · GW13–18" and r["headline"] == "Needs 4 of 6 weeks. 1 passed so far."
    # After GW18: passed or failed, with the count.
    done = L.ring(bar_rows({13: "pass", 14: "pass", 15: "pass", 16: "fail", 17: "pass", 18: "no data"}), "main", bar)
    assert done["headline"] == "Passed in 4 of 6 weeks."
    failed = L.ring(bar_rows({13: "pass", 14: "fail", 15: "fail", 16: "fail", 17: "pass", 18: "pass"}), "main", bar)
    assert failed["headline"] == "Failed: 3 of 6 weeks passed."
    # Colours: good for a pass, bad for a fail, Faint for no data, Track for not yet.
    assert RR.part_colour("pass") == (S.GOOD, 1) and RR.part_colour("fail") == (S.BAD, 1)
    assert RR.part_colour("no data") == (S.FAINT, 1) and RR.part_colour("not yet") == (S.TRACK, 1)
    assert RR.part_colour("provisional pass") == (S.GOOD, 0.55) and RR.part_colour("provisional fail") == (S.BAD, 0.55)


def total_rows(results: dict, ours: float, fpl: float, verdict: str, total: str = "open", missing=()) -> dict:
    """bar_rows plus step 4.6's two rows: the captain total rule and the bar's verdict."""
    t = bar_rows(results, missing)
    left = 6 - len(results) - len(missing)
    extra = pd.DataFrame([
        {"record": "live", "variant": "main", "season": "2026-27", "gameweek": None, "rule": "Captain total at least "
         "FPL's", "measure": "captain", "against": "fpl", "ours": ours, "benchmark": fpl, "result": total,
         "gameweeks_scored": len(results) + len(missing), "gameweeks_left": left},
        {"record": "live", "variant": "main", "season": "2026-27", "gameweek": None, "rule": "bar", "result": verdict,
         "gameweeks_scored": len(results), "gameweeks_passed": sum(r == "pass" for r in results.values()),
         "gameweeks_needed": 4, "gameweeks_left": left}])
    t["bar_status"] = pd.concat([t["bar_status"], extra], ignore_index=True)
    return t


def test_step_46_the_captain_total_and_the_verdict_under_the_ring():
    bar = dict(BAR, first_gameweek=13, last_gameweek=18)
    r = L.ring(total_rows({13: "pass"}, 16.0, 20.0, "open"), "main", bar)  # GW13's real numbers
    assert r["totals"] == [{"label": "Captain total", "word": "behind", "ours": 16.0, "against": "FPL's",
                            "benchmark": 20.0, "weeks": 1, "of": 6, "verdict": "open", "verdict_tone": L.MUTED}]
    html = RR.test_card(r)
    assert ("Captain total: <strong class='bad'>behind</strong>, 16 vs FPL&#x27;s 20 after 1 of 6 weeks. "
            "The test: <strong class='muted'>open</strong>.") in html
    six = {g: "pass" for g in range(13, 17)} | {17: "fail", 18: "fail"}
    ok = L.ring(total_rows(six, 98.0, 98.0, "pass", "pass"), "main", bar)
    assert ok["headline"] == "Passed in 4 of 6 weeks." and ok["totals"][0]["word"] == "level"  # a tie passes
    assert "The test: <strong class='good'>passed</strong>." in RR.test_card(ok)
    low = L.ring(total_rows(six, 90.0, 98.0, "fail", "fail"), "main", bar)
    assert low["headline"] == "Failed on the captain total: 4 of 6 weeks passed."
    assert "<strong class='bad'>behind</strong>, 90 vs FPL&#x27;s 98" in RR.test_card(low)
    assert "The test: <strong class='bad'>failed</strong>." in RR.test_card(low)
    # Without a total rule (a bar file before step 4.6): no line.
    assert L.ring(bar_rows({13: "pass"}), "main", bar)["totals"] == []


def test_step_46_the_ring_line_on_a_real_scoreboard():
    """Step 4.2's tables with a bar that has the total rule: the ring's line gives the scoreboard's own sums."""
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1] / "record"))
    from test_record_scoreboard import BAR_46, week
    from src.fpl.record import scoreboard as SB
    err = pd.concat([week(13, True, ours=8, fpl=10)], ignore_index=True)
    t = SB.build(pd.DataFrame(), err, BAR_46)
    r = L.ring({**t, "top_end": t["top_end"], "outcome_bands": t["outcome_bands"]}, "main", BAR_46)
    x = r["totals"][0]
    assert (x["ours"], x["benchmark"], x["weeks"], x["word"], x["verdict"]) == (16, 20, 1, "behind", "open")


def test_a_gameweek_with_no_saved_or_rebuilt_file_fails_in_the_ring():
    """Rule 5: step 4.2 writes a fail for a gameweek with results and no file; the ring shows it bad."""
    bar = dict(BAR, first_gameweek=13, last_gameweek=18)
    r = L.ring(bar_rows({13: "pass", 14: "fail"}, missing=(14,)), "main", bar)
    assert r["parts"][1]["state"] == "fail" and "GW14 fail" in r["alt"]


def test_the_provisional_part_uses_the_bars_rules_on_step_45s_numbers():
    bar = dict(BAR, first_gameweek=13, last_gameweek=18)
    t = bar_rows({13: "pass"})
    s = hand_so_far()  # GW14: ours 1.82 against FPL's 2.21, top 20 4.55 against 2.95: a pass on both rules
    r = L.ring(t, "main", bar, so=s)
    assert r["parts"][1]["state"] == "provisional pass" and "GW14 is provisional until FPL locks it." in r["lines"]
    worse = hand_so_far(errors={"rmse": {"ours": 2.5, "fpl": 2.21, "average": 2.0}, "mae": {}})
    assert L.ring(t, "main", bar, so=worse)["parts"][1]["state"] == "provisional fail"
    assert L.ring(t, "main", bar, so=hand_so_far(players=0))["parts"][1]["state"] == "not yet"
    import base64
    svg = base64.b64decode(RR.ring_svg(r["parts"]).split(",", 1)[1]).decode()
    assert svg.count("<circle") == 6 and svg.count("stroke-opacity='0.55'") == 1  # the provisional part at 55%


def test_the_ring_without_a_bar_or_with_a_broken_bar(world):
    assert L.ring(world.t, "main", None)["headline"] == "No pass or fail bar yet."
    r = L.ring(world.t, "main", world.bar, ["rules must be a list"])
    assert r["headline"] == "The bar cannot be used." and "rules must be a list" in r["lines"][0]


def test_the_ring_centre_and_the_newest_gameweek(world):
    r = L.ring(world.t, "main", world.bar)
    g = RV.scoreboard_gameweeks(world.t, "main", "2026-27").iloc[0]
    assert r["centre"] == pytest.approx(g["rmse"]) and r["versus"]["gameweek"] == int(g["gameweek"])
    html = RR.test_card(r)
    assert num(g["rmse"], 2) in html and "off per player" in html
    assert f"GW{int(g['gameweek'])}: <strong class='good'>ahead</strong>" in html  # ours below FPL's in the fake


# ---------- R4: the back-test's labels on this screen (a test for each one) ----------

def test_r4_how_far_offs_back_test_line(world):
    row = L.how_far_off(world.t, "main", world.bt)
    s = RV.scoreboard_totals(world.bt, "main", RV.scoreboard_season(world.bt, "backtest"))
    e = s["rmse"]
    line = (f"Back-test, {s['gameweeks']} gameweeks: {num(e['ours'], 2)} · {num(e['average'], 2)} · "
            f"{num(e['fpl'], 2)}. Tuned on these, so flattering.")
    assert row.body["backtest"] == line and escape(line) in body(row)
    assert L.how_far_off(world.t, "main", None).body["backtest"] == "Back-test: loading (about 3 minutes)."


def test_r4_floor_to_ceilings_back_test_line(world):
    row = L.floor_to_ceiling(world.t, "main", world.bt)
    s = RV.scoreboard_totals(world.bt, "main", RV.scoreboard_season(world.bt, "backtest"))
    line = f"Back-test, {s['range']['rows']:,} player-gameweeks: {pct(s['range']['inside'], 1)}. Tuned on it, so flattering."
    assert row.body["backtest"] == line and escape(line) in body(row)
    # The value line and the word use the live record (lean decision 7).
    live = RV.scoreboard_totals(world.t, "main", "2026-27")["range"]
    assert row.value == f"{pct(live['inside'], 1)} of {live['rows']:,} inside; {pct(live['expected'])} promised"


def test_r4_too_high_or_low_is_the_back_test_labelled(world):
    row = L.too_high_or_low(world.bt, "main", world.t)
    assert row.body["label"].startswith("Back-test, ") and row.body["label"].endswith("Tuned on it, so flattering.")
    assert escape(row.body["label"]) in body(row)
    loading = L.too_high_or_low(None, "main", world.t)
    assert loading.value == "Back-test loading" and "loading" in body(loading)


def test_r4_the_line_under_the_advanced_metrics_row(world):
    rows = [L.how_far_off(world.t, "main", world.bt)]
    html = RR.record(L.ring(world.t, "main", world.bar), rows, L.HOW_FAR, ADV.row("record"))
    line = "Too high or too low and the back-test lines: tuned on the back-test, so flattering."
    assert L.R4_UNDER_ROW == line
    assert html.index("Advanced metrics") < html.index(line)  # under the row
    assert "spot check</a>" in html and "back-test by season</a>" in html


def advanced_screen(name: str):
    """?section=advanced&screen=<name>: one Advanced screen (step 11.1b's address)."""
    at = at_section("advanced")
    at.query_params["screen"] = name
    return run(at)


def test_r4_the_top_line_of_back_test_by_season(page):
    at = advanced_screen("back-test")
    time.sleep(0.3)
    run(at)
    assert escape(L.R4_BACKTEST_TOP) in texts(at)
    assert L.R4_BACKTEST_TOP == ("Projections made afterwards for past gameweeks, with only the data from before each "
                                 "deadline. Main's settings were tuned on them, so these numbers flatter the model.")


# ---------- the drawn rows' rules ----------

def test_biggest_misses_show_scored_against_expected_with_a_sign(world):
    row = L.biggest_misses(world.t, "main")
    m = RV.misses(world.t, "main", "2026-27")
    assert [x["gap"] for x in row.body["rows"]] == pytest.approx(list(m["actual"] - m["projected"]))
    html = body(row)
    for x in row.body["rows"]:
        tone = "good" if x["gap"] > 0 else "bad"
        sign = "+" if x["gap"] > 0 else "−"
        assert f"<b class='rc-gap {tone}'>{sign}{abs(x['gap']):.1f}</b>" in html


def so_far_tables(players: list[tuple]) -> dict:
    p = pd.DataFrame(players, columns=["player_id", "expected", "scored", "minutes"])
    p["vs_model"] = p["scored"] - p["expected"]
    summary = pd.DataFrame([{"first_gameweek": 1, "last_gameweek": 13, "live_from": 13, "left_out": [],
                             "starters_gap": 6.0, "starters": len(p)}])
    return {"players": p, "summary": summary}


def names(rows: list[tuple]) -> tuple[pd.DataFrame, pd.DataFrame]:
    players = pd.DataFrame(rows, columns=["player_id", "name", "position", "team_id"])
    teams = pd.DataFrame({"team_id": [1, 2, 3], "name": ["Brighton", "Man Utd", "Leeds"],
                          "short_name": ["BHA", "MUN", "LEE"]})
    return players, teams


def test_running_hot_names_a_clubs_defence_or_attack():
    so = so_far_tables([(1, 30, 70, 1100), (2, 40, 78, 1000), (3, 30, 62, 900), (4, 50, 30, 1100),
                        (5, 60, 40, 1000), (6, 40, 21, 800), (7, 10, 60, 500)])
    players, teams = names([(1, "Vuskovic", "DEF", 1), (2, "De Cuyper", "DEF", 1), (3, "Bogle", "DEF", 3),
                            (4, "Maguire", "DEF", 2), (5, "Martinez", "DEF", 2), (6, "Thiago", "FWD", 3),
                            (7, "Sub", "MID", 3)])
    row = L.running_hot(so, players, teams)
    assert row.value == "Brighton's defence hot, Man Utd's defence cold" and row.word == "Info"
    assert [x["name"] for x in row.body["ahead"]] == ["Vuskovic", "De Cuyper", "Bogle"]  # 600+ minutes only
    assert [x["name"] for x in row.body["behind"]] == ["Maguire", "Martinez", "Thiago"]
    assert row.body["scale"] == (0, 90)
    html = body(row)
    assert "Furthest ahead" in html and "Furthest behind" in html and "<b class='rc-gap good'>+40</b>" in html
    assert "Regular starters average about +6" in html


def test_running_hot_names_the_gameweeks_left_out():
    """Edge case F40: a gameweek with results and no saved or rebuilt file is left out on both sides (step 11a's
    summary.left_out, a list of gameweeks); the row's source line names it."""
    so = so_far_tables([(1, 30, 70, 1100), (2, 40, 20, 1000)])
    so["summary"] = pd.DataFrame([{"first_gameweek": 1, "last_gameweek": 13, "live_from": 13, "left_out": [5, 7],
                                   "starters_gap": 6.0, "starters": 2}])
    players, teams = names([(1, "A", "MID", 1), (2, "B", "FWD", 2)])
    row = L.running_hot(so, players, teams)
    assert "Left out on both sides: GW5, GW7, with no saved or rebuilt file." in row.body["source"]
    assert "Left out" not in L.running_hot(so_far_tables([(1, 30, 70, 1100)]), players, teams).body["source"]
    assert L.left_out({"left_out": np.float64(0)}) == [] and L.left_out({"left_out": np.array([4])}) == [4]


def test_running_hot_attack_club_alone_and_no_club():
    players, teams = names([(1, "A", "MID", 1), (2, "B", "FWD", 1), (3, "C", "GK", 2), (4, "D", "DEF", 3),
                            (5, "E", "MID", 3), (6, "F", "FWD", 2)])
    so = so_far_tables([(1, 30, 70, 900), (2, 30, 60, 900), (3, 30, 20, 900), (4, 30, 10, 900), (5, 30, 5, 900),
                        (6, 30, 31, 900)])
    row = L.running_hot(so, players, teams)
    assert row.value.startswith("Brighton's attack hot")
    assert row.value.endswith("Leeds cold")  # one defender and one midfielder: the club's name alone
    lone = so_far_tables([(1, 30, 70, 900), (3, 30, 20, 900)])
    assert L.running_hot(lone, players, teams).value == "No club stands out"
    assert L.running_hot(None, players, teams).value == "Loading (about 30 seconds)"
    assert L.running_hot(None, None, None, "KeyError: 'x'").value == "Did not load"
    # Players not in the player list: "Player 7", no "?" in the sub line, and no club named "?".
    gone = L.running_hot(so_far_tables([(7, 30, 0, 900), (8, 30, 1, 900)]), players, teams)
    assert gone.value == "No club stands out" and [x["sub"] for x in gone.body["behind"]] == ["", ""]
    assert [x["name"] for x in gone.body["behind"]] == ["Player 7", "Player 8"]


def test_floor_to_ceiling_draws_100_squares(world):
    html = body(L.floor_to_ceiling(world.t, "main", world.bt))
    n = round(100 * RV.scoreboard_totals(world.t, "main", "2026-27")["range"]["inside"])
    assert html.count("<span class='sq'></span>") == n and html.count("<span class='sq out'></span>") == 100 - n


def test_too_high_or_low_dashes_a_thin_band():
    html = RR.bands_chart(bands([600, 300, 5], [0.03, -0.01, 1.44]))
    assert html.count("class='dot thin'") == 1 and "The 4–6 row has only 5 cases, too few to read." in html
    assert "Scale ±2 points." in html


# ---------- one row open at a time; the spot check's taps ----------

def test_a_tap_opens_one_row_and_closes_the_open_one():
    state = {}
    assert L.open_row(state) == L.HOW_FAR  # How far off is open at first
    L.apply_tap(state, "open:floor-to-ceiling")
    assert state["record_open"] == L.FLOOR
    L.apply_tap(state, "open:floor-to-ceiling")  # a tap on the open row closes it
    assert state["record_open"] is None and L.open_row(state) is None
    L.apply_tap(state, "open:no-such-row")
    assert state["record_open"] is None
    L.apply_tap(state, "bt:luck")
    assert state["backtest_open"] == L.LUCK and state["record_open"] is None  # each screen its own open row


def test_rows_draw_only_the_open_rows_chart(world):
    rows = [L.how_far_off(world.t, "main", world.bt), L.floor_to_ceiling(world.t, "main", world.bt),
            L.why_we_missed(world.t, "main")]
    html = RR.rows_block(rows, L.FLOOR)
    assert html.count("aria-expanded='true'") == 1 and html.count("class='rc-body'") == 1
    assert "rc-squares" in html and "rc-ebars" not in html
    assert html.count("⌃") == 1 and html.count("⌄") == 2
    assert RR.rows_block(rows, None).count("class='rc-body'") == 0


def test_the_spot_check_ticks_all_match_and_something_different():
    rows = [{"player_id": 1, "name": "Donnarumma", "position": "GK", "club": "MCI", "club_name": "Man City",
             "price": 5.4, "flag": "No flag", "news": "", "next": "BRE (A)", "points": 6}]
    state = {L.SPOT_ALLOWED: sorted(L.all_ticks(rows))}
    L.apply_tap(state, "tick:1:club")
    L.apply_tap(state, "tick:1:price")
    L.apply_tap(state, "tick:9:club")  # not on the screen: ignored
    assert state[L.SPOT_TICKS] == ["1:club", "1:price"]
    L.apply_tap(state, "tick:1:price")  # a second tap empties the circle
    assert state[L.SPOT_TICKS] == ["1:club"]
    html = RR.spot(rows, set(state[L.SPOT_TICKS]), None, 13, None, 14)
    assert "<b>1 of 5</b>" in html and html.count("aria-pressed='true'") == 1 and html.count("data-tap='tick:") == 5
    assert "aria-label='Donnarumma: Club matches the FPL app'" in html and "Man City" in html and ">DO<" in html
    L.apply_tap(state, "act:diff", "Sat 5 Dec, 10:12 UTC")
    assert state[L.SPOT_RESULT]["text"] == ("This check: 1 of 5 matched, Sat 5 Dec, 10:12 UTC. Tell the chat which "
                                            "player and line.")
    L.apply_tap(state, "act:all", "Sat 5 Dec, 10:14 UTC")
    assert state[L.SPOT_TICKS] == sorted(L.all_ticks(rows))
    assert state[L.SPOT_RESULT] == {"text": "This check: 5 of 5 matched, Sat 5 Dec, 10:14 UTC.", "different": False}
    html = RR.spot(rows, set(state[L.SPOT_TICKS]), state[L.SPOT_RESULT], 13, None, 14)
    assert "<b>5 of 5</b>" in html and "This check: 5 of 5 matched" in html
    L.reset_spot(state)
    assert L.SPOT_TICKS not in state and L.SPOT_RESULT not in state


def test_initials():
    assert L.initials("Gianluigi Donnarumma") == "GD" and L.initials("Donnarumma") == "DO"
    assert L.initials("Mac Allister") == "MA" and L.initials("") == "?"


# ---------- the page ----------

def record_html(at) -> str:
    return component_html(at, "record")


def test_record_opens_on_the_test_and_how_far_off_and_the_open_row_survives_a_rerun(page):
    at = run(at_section("record"))
    time.sleep(0.3)
    run(at)
    html = record_html(at)
    for text in ("THE TEST", "off per player", "WHAT&#x27;S BEHIND IT", "Tap a row. One opens at a time.",
                 "How far off", "Floor to ceiling", "Too high or too low", "Why we missed", "Biggest misses",
                 "Running hot, running cold", "Luck: goals against xG", "Model team", "Model comparison",
                 "Advanced metrics", escape(L.R4_UNDER_ROW)):
        assert text in html, text
    assert "Price forecast" not in html  # step 11.1f: Advanced › Price tonight (lean decision 10)
    assert html.count("aria-expanded='true'") == 1 and "data-tap='open:how-far-off' aria-expanded='true'" in html
    at.session_state["record_open"] = L.MISSES  # what a tap on Biggest misses sets (record_lean.apply_tap)
    run(at)
    assert "data-tap='open:biggest-misses' aria-expanded='true'" in record_html(at)
    run(at)  # another run (new data, a fragment): the same row stays open
    html = record_html(at)
    assert "data-tap='open:biggest-misses' aria-expanded='true'" in html and html.count("aria-expanded='true'") == 1


def test_record_without_the_back_test_says_loading_first(page, monkeypatch):
    import threading
    gate = threading.Event()
    real = sources.record_data

    def slow(kind, *a, **k):
        if kind == "backtest":
            gate.wait(10)
        return real(kind, *a, **k)

    monkeypatch.setattr(sources, "record_data", slow)
    at = run(at_section("record"))
    html = record_html(at)
    assert "THE TEST" in html and escape(L.LOADING) in html  # the live lines show first
    assert "Back-test loading" in html  # Too high or too low's value line
    gate.set()


def test_the_model_team_row_equals_step_6a1s_score_on_hand_made_files(page):
    """GW2's decisions of the model team and the no-transfers team are scored (the fake world has GW2's results)."""
    data = sources.DATA_DIR
    write(data, decision(2, deadline="2026-08-08T10:00:00Z", saved_at="2026-08-08T08:00:00Z", start=2))
    write(data, decision(2, team=T.HOLD, status=T.NO_TRANSFERS, move=False, deadline="2026-08-08T10:00:00Z",
                         saved_at="2026-08-08T08:00:00Z", start=2))
    score = RM.score(data)
    totals = RM.totals(score.rows)
    at = run(at_section("record"))
    at.session_state["record_open"] = L.MODEL
    time.sleep(0.3)
    run(at)
    html = record_html(at)
    value = " · ".join(f"{MV.TEAM_NAMES[t]} {totals['teams'][t]['points']}" for t in (T.MODEL, T.FPL, T.HOLD)
                       if t in totals["teams"])
    assert escape(value) in html
    for label, v, sub in MV.tiles(totals):
        assert f"<b>{escape(label)}</b> {escape(v)}" in html and escape(sub) in html
    for r in MV.table_rows(RM.by_gameweek(score.rows)):
        assert f"<b>GW{r['gameweek']}</b>" in html and escape(r["captain"]) in html
    # The points card is gone from Plan (step 11.1g: Plan lean shows the ring and the rows).
    at = run(at_section("plan"))
    time.sleep(0.2)
    plan = "\n".join(str(e.proto.body) for e in run(at).get("html"))
    assert "Model team: points" not in plan and "THE NEXT 6 WEEKS" in plan


def files(folder) -> dict:
    return {str(p): (p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(folder.rglob("*")) if p.is_file()}


def test_the_spot_check_screen_writes_nothing(page):
    from pathlib import Path
    repo_data = Path(__file__).resolve().parents[2] / "data"
    before = (files(sources.DATA_DIR), files(repo_data))
    at = advanced_screen("spot-check")
    html = component_html(at, "spot")
    assert html.count("<section class='sc-card'") == 3 and html.count("data-tap='tick:") == 15
    assert "<b>0 of 15</b>" in html and "All match" in html and "Something&#x27;s different" in html
    assert "Next match · GW3" in html and "GW2 points" in html and "Wed 12 Aug, 05:00 UTC" in html
    assert escape(L.SPOT_LINE) in texts(at)
    ticks = sorted(at.session_state[L.SPOT_ALLOWED])[:4]
    at.session_state[L.SPOT_TICKS] = ticks  # four taps
    run(at)
    assert "<b>4 of 15</b>" in component_html(at, "spot")
    seed = at.session_state["spot_seed"]
    at.button(key="spot_new").click()
    run(at)
    assert at.session_state["spot_seed"] != seed and "<b>0 of 15</b>" in component_html(at, "spot")
    assert (files(sources.DATA_DIR), files(repo_data)) == before  # lean decision 6: nothing is stored


def test_back_test_by_season_opens_every_season(page):
    at = advanced_screen("back-test")
    time.sleep(0.3)
    run(at)
    seasons = RV.seasons(sources.record_data("backtest").tables)
    # The choice lists step 5's seasons in step 5's order ("All seasons" first when step 4 gives it).
    assert at.selectbox(key="backtest_season").options == [RV.season_label(x) for x in seasons] and seasons
    for season in seasons:
        at.selectbox(key="backtest_season").set_value(season)
        run(at)
        html = component_html(at, "backtest")
        assert f"Back-test, {RV.season_label(season)}" in html, season
        assert "data-tap='bt:how-far-off' aria-expanded='true'" in html and "Average error" in html


def test_the_advanced_index_shows_the_record_card_with_three_rows(page):
    at = run(at_section("advanced"))
    html = component_html(at, "advanced")
    assert "<p class='albl'>RECORD</p><span class='acount'>3 screens</span>" in html  # step 4.3 added one
    assert "href='?section=advanced&screen=spot-check'>Spot check" in html
    assert "href='?section=advanced&screen=back-test'>Back-test by season" in html
    assert "href='?section=advanced&screen=misses'>What explains the misses" in html
