"""Step 6a.1, chunk 2: the model team's score (src/fpl/record/model_team.py). Hand-made decisions and results only:
no real team ID and no real manager's data.

The hand-made squad (as in tests/optimizer/fake_optimizer.py): 1-2 GK, 3-7 DEF, 8-12 MID, 13-15 FWD.
Default 11, 4-4-2: GK 1; DEF 3, 4, 5, 6; MID 8, 9, 10, 11; FWD 13, 14. Bench in order: 2 (the keeper), 12, 15, 7.
Captain 13, vice 8."""

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "live"))

import fake_live  # noqa: E402
from src.fpl import live as L  # noqa: E402
from src.fpl import load  # noqa: E402
from src.fpl.optimizer import team as T  # noqa: E402
from src.fpl.record import model_team as RM  # noqa: E402

POSITION = {1: "GK", 2: "GK", **{p: "DEF" for p in range(3, 8)}, **{p: "MID" for p in range(8, 13)},
            **{p: "FWD" for p in range(13, 16)}}
STARTERS = [1, 3, 4, 5, 6, 8, 9, 10, 11, 13, 14]
BENCH = [2, 12, 15, 7]
POINTS = {p: p for p in POSITION}  # player p scores p points (easy sums)
DEADLINE = {g: pd.Timestamp("2026-12-05T11:00Z") + pd.Timedelta(weeks=g - 14) for g in range(13, 20)}


def decision(gameweek=14, starters=STARTERS, bench=BENCH, captain=13, vice=8, move=None, start=14, saved_hours=2,
             squad=None, team=T.MODEL) -> dict:
    ids = squad or sorted(POSITION)
    return {"team": team, "gameweek": gameweek, "start_gameweek": start, "status": T.MOVE if move else T.HOLD_STATUS,
            "deadline_time": f"{DEADLINE[gameweek]:%Y-%m-%dT%H:%M:%SZ}",
            "saved_at": f"{DEADLINE[gameweek] - pd.Timedelta(hours=saved_hours):%Y-%m-%dT%H:%M:%SZ}",
            "squad": [{"player_id": p, "name": f"P{p}", "position": POSITION.get(p, "MID")} for p in ids],
            "starters": list(starters), "bench": list(bench), "captain": captain, "vice": vice, "move": move}


def all_played(**zero) -> dict:
    """Minutes: 90 for every player, 0 for the players named p<ID>."""
    return {p: (0 if f"p{p}" in zero else 90) for p in POSITION}


# ---------- one gameweek ----------

def test_the_captain_counts_twice():
    p = RM.play(decision(), all_played(), POINTS)
    assert p.points == sum(STARTERS) + 13 and p.doubled == 13 and not p.vice_used and p.subs == []
    assert p.bench_points == sum(BENCH)


def test_the_vice_counts_twice_when_the_captain_played_0_minutes():
    p = RM.play(decision(), all_played(p13=1), {**POINTS, 13: 0})
    # 12 (the first outfield player on the bench) replaces 13: 4-5-1 is valid. The vice (8) counts twice.
    assert p.subs == [(13, 12)] and p.doubled == 8 and p.vice_used
    assert p.points == sum(STARTERS) - 13 + 12 + 8


def test_no_one_counts_twice_when_the_captain_and_the_vice_played_0_minutes():
    p = RM.play(decision(), all_played(p13=1, p8=1), POINTS)
    assert p.doubled is None and not p.vice_used
    assert p.subs == [(8, 12), (13, 15)]  # bench order: 12 for the first, then 15
    assert p.points == sum(STARTERS) - 8 - 13 + 12 + 15  # FPL's rule: no captain points


def test_keeper_for_keeper():
    p = RM.play(decision(), all_played(p1=1), POINTS)
    assert p.subs == [(1, 2)]
    p = RM.play(decision(), all_played(p3=1), POINTS)  # a defender out: the bench keeper cannot replace him
    assert p.subs == [(3, 12)]  # 3-5-2 is valid
    p = RM.play(decision(), all_played(p1=1, p2=1), POINTS)  # both keepers out: no keeper comes in
    assert p.subs == [] and len(p.eleven) == 11 and 1 in p.eleven


def test_the_substitutions_keep_a_valid_formation():
    """3-5-2: a defender out. The first outfield player on the bench (a forward) would give 2 defenders: he is
    skipped, and the defender on the bench comes in. Then a midfielder out: the next bench player comes in."""
    d = decision(starters=[1, 3, 4, 5, 8, 9, 10, 11, 12, 13, 14], bench=[2, 15, 6, 7])
    p = RM.play(d, all_played(p3=1), POINTS)
    assert p.subs == [(3, 6)]
    p = RM.play(d, all_played(p3=1, p8=1), POINTS)
    assert p.subs == [(3, 15), (8, 6)] or p.subs == [(8, 15), (3, 6)]
    assert RM.valid(p.eleven, POSITION)


def test_a_bench_player_who_did_not_play_is_skipped():
    p = RM.play(decision(), all_played(p13=1, p12=1), POINTS)
    assert p.subs == [(13, 15)]


def test_a_player_with_no_result_row_played_0_minutes():
    """A blank gameweek, or a player FPL no longer lists (status u): no row, 0 minutes, 0 points."""
    minutes = {p: m for p, m in all_played().items() if p != 14}
    p = RM.play(decision(), minutes, {k: v for k, v in POINTS.items() if k != 14})
    assert p.subs == [(14, 12)]


@pytest.mark.parametrize("eleven, ok", [
    ([1, 3, 4, 5, 8, 9, 10, 11, 12, 13, 14], True),  # 3-5-2
    ([1, 3, 4, 5, 6, 7, 8, 9, 10, 13, 14], True),  # 5-3-2
    ([1, 3, 4, 8, 9, 10, 11, 12, 13, 14, 15], False),  # 2 defenders
    ([1, 2, 3, 4, 5, 8, 9, 10, 11, 13, 14], False),  # 2 keepers
    ([1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13], True),  # 5-4-1
])
def test_fpls_formation_rules(eleven, ok):
    assert RM.valid(eleven, POSITION) is ok


# ---------- the season: saved files, missed deadlines, totals ----------

def write(data_dir: Path, d: dict) -> None:
    path = T.file_path(d["team"], d["gameweek"], data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(d))


@pytest.fixture
def season(tmp_path, monkeypatch):
    """Results for GW14 to GW16 (every player 90 minutes, p points; GW16: 13 played 0 minutes)."""
    rows = [{"player_id": p, "gameweek": g, "minutes": 0 if (g, p) == (16, 13) else 90,
             "total_points": 0 if (g, p) == (16, 13) else p} for g in (14, 15, 16) for p in POSITION]
    monkeypatch.setattr(load, "player_gameweeks", lambda as_of=None, data_dir=None: pd.DataFrame(rows))
    return tmp_path


def test_a_missed_deadline_plays_the_last_decision(season):
    move = {"out": 7, "in": 99, "out_name": "P7", "in_name": "P99", "gain": 2.4}
    write(season, decision(14, move=move))
    write(season, decision(16, captain=14, vice=13))
    s = RM.score(season)
    rows = s.rows.set_index("gameweek")
    assert list(rows.index) == [14, 15, 16] and list(rows["source"]) == [RM.SAVED, RM.MISSED, RM.SAVED]
    assert rows.loc[15, "decided_in"] == 14 and rows.loc[15, "points"] == sum(STARTERS) + 13
    assert rows.loc[15, "move"] == "" and rows.loc[14, "move"] == "P7 → P99"  # a move happens once
    assert rows.loc[16, "points"] == sum(STARTERS) - 13 + 12 + 14  # 13 out: 12 in; captain 14
    assert rows.loc[16, "subs"] == "P13 → P12" and rows.loc[16, "doubled_name"] == "P14"


def test_a_hit_is_taken_off_once_in_the_gameweek_it_was_made(season):
    """Step 6b: two moves with one free transfer cost 4 points in GW14. GW15 (missed) plays GW14's file with no hit."""
    made = [{"out": 7, "in": 98, "out_name": "P7", "in_name": "P98"},
            {"out": 12, "in": 99, "out_name": "P12", "in_name": "P99"}]
    d = {**decision(14), "move": None, "transfers": made, "hit": 4, "status": T.MOVE,
         "plan": {"followed": {"gain": 5.2, "share": 0.9, "better_in": 9, "hits": 4}}}
    del d["move"]
    write(season, d)
    rows = RM.score(season).rows.set_index("gameweek")
    assert rows.loc[14, "points"] == sum(STARTERS) + 13 - 4 and rows.loc[14, "hit"] == 4
    assert rows.loc[14, "move"] == "P7 → P98, P12 → P99 (−4)" and rows.loc[14, "move_gain"] == 5.2
    assert rows.loc[15, "points"] == sum(STARTERS) + 13 and rows.loc[15, "hit"] == 0 and rows.loc[15, "move"] == ""
    assert RM.play(decision(14), all_played(), POINTS, hit=8).points == sum(STARTERS) + 13 - 8


def test_a_file_of_step_6a_1_still_reads(season):
    """A file with one `move`, no `transfers`, no `hit` and no `plan`: its move shows, and no hit is taken off."""
    move = {"out": 7, "in": 99, "out_name": "P7", "in_name": "P99", "gain": 2.4}
    write(season, decision(14, move=move))
    rows = RM.score(season).rows.set_index("gameweek")
    assert rows.loc[14, "move"] == "P7 → P99" and rows.loc[14, "move_gain"] == 2.4 and rows.loc[14, "hit"] == 0
    assert rows.loc[14, "points"] == sum(STARTERS) + 13
    assert T.transfers_of(decision(14, move=move)) == [move] and T.transfers_of(decision(14)) == []


def test_a_file_with_runs_and_one_without_score_the_same(season, tmp_path):
    """Step 11a: a file from this step holds `runs` next to each share; a file of step 6a.1 or 6b has none. The score
    reads neither, so both score the same."""
    made = [{"out": 7, "in": 98, "out_name": "P7", "in_name": "P98"}]
    numbers = {"gain": 5.2, "share": 0.9, "better_in": 9, "hits": 0}
    runs = [-1.0, 0.5, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]
    old = {**decision(14), "transfers": made, "hit": 0, "status": T.MOVE, "plan": {"followed": dict(numbers)}}
    del old["move"]
    new = {**old, "plan": {"followed": {**numbers, "runs": runs, "this_week": {**numbers, "runs": runs}}}}
    write(season, old)
    other = tmp_path / "with_runs"
    write(other, new)
    pd.testing.assert_frame_equal(RM.score(season).rows, RM.score(other).rows)
    assert RM.score(other).rows.set_index("gameweek").loc[14, "move_gain"] == 5.2


def test_a_file_saved_after_its_deadline_is_not_played(season):
    write(season, decision(14))
    write(season, decision(15, captain=14, saved_hours=-1))  # saved after the deadline: does not count
    rows = RM.score(season).rows.set_index("gameweek")
    assert rows.loc[15, "source"] == RM.MISSED and rows.loc[15, "captain"] == 13


def test_scoring_starts_at_the_teams_first_file(season):
    write(season, decision(15, start=15))
    assert list(RM.score(season).rows["gameweek"]) == [15, 16]


def test_totals_and_the_model_team_against_the_others(season):
    write(season, decision(14))
    write(season, decision(14, team=T.HOLD, captain=1))  # the keeper as captain: fewer points
    write(season, decision(15, team=T.FPL, start=15))
    s = RM.score(season)
    t = RM.totals(s.rows)
    base = sum(STARTERS)  # 84
    # GW14 and GW15: captain 13 (model) or 1 (hold). GW16: 13 played 0 minutes, 12 comes in; the model team's vice (8)
    # counts twice, the no-transfers team's captain (1) played. Per gameweek: +12, +12, +7.
    assert t["teams"][T.MODEL] == {"points": 2 * (base + 13) + (base - 13 + 12 + 8), "gameweeks": 3, "since": 14,
                                   "chip_points": 0, "chips": []}  # step 6b.1: no chip played
    assert t["teams"][T.HOLD]["points"] == 2 * (base + 1) + (base - 13 + 12 + 1)
    assert t["vs"][T.HOLD] == {"diff": 31, "since": 14, "gameweeks": 3}
    assert t["vs"][T.FPL] == {"diff": 0, "since": 15, "gameweeks": 2}  # the same 11 and captain, from GW15
    g = RM.by_gameweek(s.rows)
    assert list(g["gameweek"]) == [16, 15, 14] and pd.isna(g.loc[g["gameweek"] == 14, T.FPL]).all()
    assert list(g.columns[:4]) == ["gameweek", *T.TEAMS] and bool(g.loc[0, "vice_used"])


def test_nothing_to_score(tmp_path):
    s = RM.score(tmp_path)
    assert s.rows.empty and s.newest == {} and RM.totals(s.rows) == {"teams": {}, "vs": {}}
    assert RM.by_gameweek(s.rows).empty


# ---------- during a live gameweek (step 4.5) ----------

def test_the_points_so_far_follow_step_4_5(tmp_path):
    """step 4.5's GW14 world (tests/live/fake_live.py): the model team's decision is that world's 11, bench and
    captain, so its points so far are step 4.5's: 30, with 5 of 11 players done."""
    d = decision(14, starters=fake_live.STARTING, bench=fake_live.BENCH, captain=101, vice=401,
                 squad=fake_live.STARTING + fake_live.BENCH)
    write(tmp_path, d)
    live = L.fetch(fake_live.WORLD_GW, get=fake_live.team_world(), now=pd.Timestamp("2026-12-05T18:00Z"))
    out = RM.so_far(live, tmp_path)
    assert set(out) == {T.MODEL}
    s, source = out[T.MODEL]
    assert (s.points, s.done, s.players, source) == (fake_live.EXPECTED_POINTS, fake_live.EXPECTED_DONE, 11, RM.SAVED)
    p = RM.picks(d)
    assert list(p["slot"]) == list(range(1, 16)) and p["starting"].sum() == 11 and p["captain"].sum() == 1


# ---------- step 6b.1: the chips in the score ----------

def test_triple_captain_counts_the_captain_three_times():
    p = RM.play(decision(), all_played(), POINTS, chip="3xc")
    assert p.points == sum(STARTERS) + 2 * 13 and p.doubled == 13 and p.chip == "3xc"


def test_triple_captain_goes_to_the_vice_when_the_captain_played_0_minutes():
    """FPL: "The triple points bonus will be passed to your vice-captain. If your vice-captain doesn't play either then
    the bonus is lost.\""""
    p = RM.play(decision(), all_played(p13=1), {**POINTS, 13: 0}, chip="3xc")
    assert p.doubled == 8 and p.vice_used and p.points == sum(STARTERS) - 13 + 12 + 2 * 8
    lost = RM.play(decision(), all_played(p13=1, p8=1), POINTS, chip="3xc")
    assert lost.doubled is None and lost.points == sum(STARTERS) - 8 - 13 + 12 + 15


def test_bench_boost_counts_all_15_with_no_substitutions():
    """A starter with 0 minutes stays (0 points); his bench cover counts anyway. A bench player with no match: 0."""
    p = RM.play(decision(), all_played(p13=1), {**POINTS, 13: 0}, chip="bboost")
    assert p.subs == [] and sorted(p.eleven) == sorted(STARTERS + BENCH) and p.bench_points == 0
    assert p.points == sum(STARTERS) - 13 + sum(BENCH) + 8  # the vice (8) is doubled
    no_match = {k: v for k, v in all_played().items() if k != 7}
    q = RM.play(decision(), no_match, {k: v for k, v in POINTS.items() if k != 7}, chip="bboost")
    assert q.points == sum(STARTERS) + 13 + sum(BENCH) - 7


BACK = {"gameweek": 15, "squad": [{"player_id": p, "name": f"P{p}", "position": POSITION[p]} for p in POSITION],
        "bank": 0.5, "starters": [2, 3, 4, 5, 7, 8, 9, 10, 12, 13, 15], "bench": [1, 6, 11, 14], "captain": 15,
        "vice": 13, "formation": [4, 4, 2]}


def test_the_free_hit_squad_scores_and_the_squad_returns(season):
    """GW14: a Free Hit (the file's 11 scores). GW15 is missed: the squad that returns plays, with no chip."""
    write(season, {**decision(14), "chip": "freehit", "returns_to": BACK, "hit": 0})
    rows = RM.score(season).rows.set_index("gameweek")
    fh, back = sum(STARTERS) + 13, sum(BACK["starters"]) + 15
    assert rows.loc[14, "points"] == fh and rows.loc[14, "chip"] == "freehit"
    assert rows.loc[14, "chip_points"] == fh - back
    assert rows.loc[15, "source"] == RM.MISSED and rows.loc[15, "points"] == back and pd.isna(rows.loc[15, "chip"])
    assert rows.loc[15, "captain"] == 15


def test_a_wildcard_takes_no_hit_and_chips_add_up(season):
    """A Wildcard file has hit 0, whatever its moves. A Triple Captain the week after: +13 in the chip points."""
    made = [{"out": 7, "in": 98, "out_name": "P7", "in_name": "P98"},
            {"out": 12, "in": 99, "out_name": "P12", "in_name": "P99"}]
    write(season, {**decision(14), "chip": "wildcard", "transfers": made, "hit": 0, "status": T.MOVE})
    write(season, {**decision(15), "chip": "3xc"})
    s = RM.score(season)
    rows = s.rows.set_index("gameweek")
    assert rows.loc[14, "points"] == sum(STARTERS) + 13 and rows.loc[14, "hit"] == 0
    assert pd.isna(rows.loc[14, "chip_points"]) and rows.loc[15, "chip_points"] == 13
    t = RM.totals(s.rows)["teams"][T.MODEL]
    assert t["chip_points"] == 13 and t["chips"] == ["wildcard", "3xc"]
    g = RM.by_gameweek(s.rows).set_index("gameweek")
    assert g.loc[15, "chip"] == "3xc" and pd.isna(g.loc[16, "chip"])


def test_the_points_so_far_pass_the_chip(tmp_path, monkeypatch):
    """Step 4.5's provisional score gets the saved chip (x3 or the bench); a missed deadline passes none."""
    seen = []
    monkeypatch.setattr(RM._live, "team_so_far", lambda picks, chip, live: seen.append(chip) or "s")
    write(tmp_path, {**decision(14), "chip": "bboost"})
    live = type("Live", (), {"gameweek": 14})()
    RM.so_far(live, tmp_path)
    live.gameweek = 15
    RM.so_far(live, tmp_path)
    assert seen == ["bboost", None]


# ---------- step 4.6: each trader's bank (risk R21) ----------

def test_the_bank_equals_the_newest_files_bank(season):
    write(season, {**decision(14), "bank": 2.3})
    write(season, {**decision(16), "bank": 0.4})  # GW15 is missed: the GW14 file plays, with its bank
    write(season, {**decision(14, team=T.FPL), "bank": 12.9})
    s = RM.score(season)
    assert s.banks == {T.MODEL: 0.4, T.FPL: 12.9}
    assert all(s.banks[t] == s.newest[t][1]["bank"] for t in s.banks)  # the newest file's own number
    assert s.rows[s.rows["team"] == T.MODEL].set_index("gameweek")["bank"].to_dict() == {14: 2.3, 15: 2.3, 16: 0.4}
    g = RM.by_gameweek(s.rows).set_index("gameweek")
    assert (g.loc[14, "bank_fpl"], g.loc[16, "bank_fpl"], g.loc[16, "bank_model"]) == (12.9, 12.9, 0.4)


def test_the_bank_counts_a_file_with_no_results_yet(season):
    """The newest file can be for a gameweek with no results yet (saved before its deadline): its bank counts."""
    write(season, {**decision(14), "bank": 1.0})
    write(season, {**decision(17), "bank": 0.2})
    s = RM.score(season)
    assert s.banks[T.MODEL] == 0.2 and int(s.rows["gameweek"].max()) == 16


def test_after_a_free_hit_the_bank_is_the_bank_that_returns(season):
    write(season, {**decision(14), "chip": "freehit", "returns_to": BACK, "hit": 0, "bank": 3.1})
    s = RM.score(season)
    assert s.banks[T.MODEL] == BACK["bank"] == 0.5  # not the Free Hit squad's 3.1
    assert s.rows.set_index("gameweek")["bank"].to_dict() == {14: 0.5, 15: 0.5, 16: 0.5}
    assert RM.bank_after({"bank": 3.1, "chip": "wildcard", "returns_to": None}) == 3.1
    assert RM.bank_after({"squad": []}) is None  # a file with no bank


def test_the_check_prints_one_bank_line_per_team(season):
    from src.fpl.record import check
    write(season, {**decision(14), "bank": 0.0})
    write(season, {**decision(14, team=T.FPL), "bank": 12.6})
    lines = check.check_banks(RM.score(season))
    assert [s for s, _ in lines] == ["INFO", "INFO"]
    assert "Model team (model, Model team): bank £0.0m after its newest file (GW14)" in lines[0][1]
    assert "Model team (fpl, FPL's numbers): bank £12.6m after its newest file (GW14)" in lines[1][1]
    assert check.check_banks(RM.Score(pd.DataFrame(columns=RM.ROW_COLUMNS))) == [
        ("INFO", "Model team banks (step 4.6): no model team file yet.")]
