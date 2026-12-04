"""Step 6a.1: the model team's decisions (src/fpl/optimizer/team.py). Hand-made worlds only (fake_team.py,
fake_optimizer.py): no real team ID and no real manager's data."""

import json
from collections import Counter

import pandas as pd
import pytest

import fake_optimizer as fake
import fake_team as F
from src.fpl.optimizer import chips as C
from src.fpl.optimizer import team as T
from src.fpl.optimizer.lineup import PLAY_LIMITS


def ids(d: dict) -> list[int]:
    return [int(p["player_id"]) for p in d["squad"]]


def fpl_rules(d: dict, world: T.World) -> list[str]:
    """FPL's rules for one decision: what is wrong (empty: nothing)."""
    out = []
    squad = ids(d)
    pos = Counter(world.info[p].position for p in squad)
    clubs = Counter(world.info[p].club for p in squad)
    if len(set(squad)) != 15 or dict(pos) != T.QUOTA:
        out.append(f"squad {dict(pos)}")
    if max(clubs.values()) > 3:
        out.append(f"clubs {clubs.most_common(1)}")
    if round(sum(p["buy_price"] for p in d["squad"]) + d["bank"], 1) > 100.0 or d["bank"] < 0:
        out.append("budget")
    if set(squad) & world.hidden:
        out.append("a hidden player")
    eleven = Counter(world.info[p].position for p in d["starters"])
    if len(d["starters"]) != 11 or sorted(d["starters"] + d["bench"]) != sorted(squad) or not all(
            lo <= eleven[q] <= hi for q, (lo, hi) in PLAY_LIMITS.items()):
        out.append("the 11")
    if world.info[d["bench"][0]].position != "GK" or d["captain"] == d["vice"] or not {
            d["captain"], d["vice"]} <= set(d["starters"]):
        out.append("bench keeper, captain or vice")
    return out


# ---------- the first squad ----------

@pytest.mark.parametrize("team", T.TEAMS)
def test_the_first_squad_keeps_fpls_rules(team):
    w = F.world()
    first = (ids(T.decide(T.MODEL, None, w)), 7) if team == T.HOLD else None
    d = T.decide(team, None, w, first)
    assert fpl_rules(d, w) == []
    assert d["status"] == T.FIRST_SQUAD and d["free_transfers"] is None and d["transfers_made"] == 0
    assert d["start_gameweek"] == 13 and d["state_from"] is None and d["missed"] == [] and d["transfers"] == []
    assert d["hit"] == 0 and T.transfers_of(d) == []
    if team == T.HOLD:
        assert d["plan"] is None  # it never transfers
    else:  # step 6b: the plan of the weeks after; no move this week, one free transfer next week
        weeks = d["plan"]["weeks"]
        assert weeks[0]["gameweek"] == 13 and weeks[0]["fixed"] and weeks[0]["moves"] == []
        assert weeks[0]["free_transfers"] is None and (len(weeks) == 1 or weeks[1]["free_transfers"] == 1)
        assert len(weeks) == (6 if team == T.MODEL else 1)  # FPL's numbers: one gameweek
    assert round(sum(p["buy_price"] for p in d["squad"]) + d["bank"], 1) == 100.0  # every pound is spent or banked
    assert all(p["buy_price"] == p["price"] == p["selling_price"] for p in d["squad"])  # bought at today's price
    assert d["numbers"] == T.NUMBERS[team] and d["players_saved_at"] == "2026-12-01T05:00:00Z"
    if team == T.HOLD:
        assert ids(d) == first[0] and d["first_squad_swaps"] == 7  # the model team's first squad


def test_the_budget_binds_and_is_kept():
    """Prices x1.3: the squad of the plain world now costs more than £100m. The fresh squad still fits."""
    plain = ids(T.decide(T.MODEL, None, F.world()))
    w = F.world(scale=1.3)
    d = T.decide(T.MODEL, None, w)
    assert fpl_rules(d, w) == [] and ids(d) != plain
    assert sum(w.price(p) for p in plain) > T.BUDGET


def test_no_valid_squad_is_refused():
    with pytest.raises(ValueError, match="no valid £100m squad"):
        T.decide(T.MODEL, None, F.world(scale=2.0))  # the cheapest valid squad costs £146m
    with pytest.raises(ValueError, match="starts from the model team's first squad"):
        T.decide(T.HOLD, None, F.world())


@pytest.mark.parametrize("numbers", ["xpts", "ep_next"])
def test_no_single_swap_improves_the_fresh_squad(numbers):
    """The search stops only when no swap of one player (same position, within the budget and 3 per club) gains."""
    w = F.world(scale=1.3)
    squad, _ = T.fresh_squad(w, numbers)
    all_ids, matrix = w.values(numbers)
    values = {p: matrix[i] for i, p in enumerate(all_ids)}
    pos = {p: w.info[p].position for p in all_ids}
    now = T.squad_value(squad, pos, values)
    spent = sum(w.price(p) for p in squad)
    for o in squad:
        for i in w.buyable() - set(squad):
            new = [i if p == o else p for p in squad]
            if pos[i] != pos[o] or spent - w.price(o) + w.price(i) > T.BUDGET:
                continue
            if max(Counter(w.info[p].club for p in new).values()) > 3:
                continue
            assert T.squad_value(new, pos, values) <= now + 1e-9, (o, i)


def test_squad_value_counts_the_captain_twice_and_the_bench_at_a_tenth():
    pos = fake.positions()
    values = {p: [float(x)] for p, x in fake.SQUAD_XPTS.items()}
    # Best 11: 53 points (fake_optimizer.py), the captain's 8 again, the bench (3 + 2 + 2 + 1) at 0.1.
    assert T.squad_value(fake.SQUAD, pos, values) == pytest.approx(53 + 8 + 0.8)


# ---------- a move ----------

def test_a_move_updates_the_bank_the_buy_prices_and_the_free_transfers(tmp_path):
    """Each player was bought £0.4m below today's price: he sells for £0.2m below it (the fee keeps half the rise)."""
    w = F.world()
    buy = {p: int(round(fake.WORLD[p][3] * 10)) - 4 for p in fake.WORLD_SQUAD}
    d = T.decide(T.MODEL, F.state(bank=5, buy=buy), F.world(settings=F.with_settings(max_moves=1)))
    m = d["transfers"][0]
    plan = d["plan"]["followed"]
    assert d["status"] == T.MOVE and plan["better_in"] >= 7 and plan["gain"] >= 1.0 and m["in"] == 201
    now = plan["this_week"]  # rule (b)'s numbers: this week's move, then hold; they pass step 6a's margin too
    assert set(now) == {"gain", "share", "runs", "better_in", "hits"} and now["better_in"] >= 7 and now["gain"] >= 1.0
    assert len(now["runs"]) == 10 and sum(r > 0 for r in now["runs"]) == now["better_in"]  # step 11a: the runs
    assert now["hits"] == 0 and (plan["later"] or now == {k: plan[k] for k in now})
    out_now = w.price(m["out"])
    assert m["selling_price"] == (out_now - 2) / 10 and m["price"] == w.price(201) / 10
    assert d["bank"] == pytest.approx((5 + (out_now - 2) - w.price(201)) / 10) == d["plan"]["weeks"][0]["bank"]
    rows = {p["player_id"]: p for p in d["squad"]}
    assert m["out"] not in rows and rows[201]["buy_price"] == w.price(201) / 10  # bought at today's price
    assert rows[101]["buy_price"] == (w.price(101) - 4) / 10  # the others keep their buy price
    assert d["free_transfers"] == 1 and d["transfers_made"] == 1 and d["hit"] == 0 and fpl_rules(d, w) == []
    # The next deadline: the state comes from this file. One free transfer used, one gained.
    T.write({**d, "code_version": "x", "model_clock": "y"}, T.file_path(T.MODEL, 13, tmp_path), w.deadline,
            lambda: w.deadline - pd.Timedelta(hours=2))
    nxt = T.state_at(T.decisions(T.MODEL, tmp_path), 14)
    assert (nxt.free_transfers, nxt.bank, nxt.buy[201], nxt.state_from, nxt.missed) == (1, round(d["bank"] * 10),
                                                                                         w.price(201), 13, [])
    assert sorted(nxt.squad) == sorted(ids(d))


@pytest.mark.parametrize("free", [1, 2, 5])
def test_free_transfers_and_hits_after_the_plans_moves(free):
    """Step 6b: 1 or 2 moves; a move beyond the free ones costs 4 points and leaves no free transfer."""
    d = T.decide(T.MODEL, F.state(free=free), F.world())
    n = d["transfers_made"]
    assert 1 <= n <= 2 and n == len(d["transfers"]) and d["hit"] == 4 * max(0, n - free)
    assert T.next_free(d["free_transfers"], n) == min(5, max(0, free - n) + 1)
    assert d["plan"]["weeks"][0]["hit"] == d["hit"] and d["plan"]["weeks"][1]["free_transfers"] == T.next_free(free, n)


def test_a_hit_leaves_no_free_transfer_for_the_next_deadline(tmp_path):
    d = T.decide(T.MODEL, F.state(), F.world())
    saved(tmp_path, T.MODEL, 13, {**d, "transfers_made": 2, "hit": 4})
    assert T.state_at(T.decisions(T.MODEL, tmp_path), 14).free_transfers == 1


@pytest.mark.parametrize("buy, now, sell", [(50, 55, 52), (50, 51, 50), (50, 50, 50), (50, 47, 47), (43, 48, 45),
                                            (100, 113, 106)])
def test_selling_prices_use_fpls_fee(buy, now, sell):
    """Above the buy price FPL keeps half the rise, rounded down to £0.1m; a fall counts in full."""
    assert T.selling_price(buy, now) == sell


def test_the_file_shows_each_players_selling_price():
    w = F.world()
    d = T.decide(T.HOLD, F.state(buy={101: 44, 113: 95}), w)  # 101 rose £0.6m (sells +0.3); 113 fell £0.5m
    rows = {p["player_id"]: p for p in d["squad"]}
    assert (rows[101]["selling_price"], rows[113]["selling_price"]) == (4.7, 9.0)


def test_hold_when_the_bank_cannot_afford_any_move():
    dear = {p: 15.0 for p in fake.WORLD if p not in fake.WORLD_SQUAD}
    w = F.world(prices=dear)
    for team in (T.MODEL, T.FPL):
        d = T.decide(team, F.state(bank=0), w)
        assert d["status"] == T.NO_MOVE and d["transfers"] == [] and d["transfers_made"] == 0, team
        assert d["hit"] == 0 and all(w["moves"] == [] for w in d["plan"]["weeks"])
        assert d["bank"] == 0.0 and sorted(ids(d)) == sorted(fake.WORLD_SQUAD) and "bank" in d["problem"]


def test_hold_when_no_move_passes_the_margin():
    d = T.decide(T.MODEL, F.state(), F.world(settings=F.with_settings(min_gain=1000.0, hit_min_gain=1000.0)))
    assert d["status"] == T.HOLD_STATUS and d["transfers"] == [] and d["moves"] and d["transfers_made"] == 0
    assert d["plan"]["passes"] is False and d["plan"]["best"]["gain"] > 0  # the best plan's numbers are kept


# ---------- a missed deadline ----------

def saved(tmp_path, team, gameweek, d) -> None:
    w_deadline = F.DEADLINES[gameweek]
    assert T.write({**d, "code_version": "x", "model_clock": "y"}, T.file_path(team, gameweek, tmp_path), w_deadline,
                   lambda: w_deadline - pd.Timedelta(hours=1))


def test_a_missed_deadline_carries_the_team_over_with_one_more_free_transfer(tmp_path):
    d13 = T.decide(T.MODEL, F.state(), F.world(13))  # a move: 1 free transfer used
    saved(tmp_path, T.MODEL, 13, d13)
    state = T.state_at(T.decisions(T.MODEL, tmp_path), 15)  # no file for GW14
    assert state.state_from == 13 and state.missed == [14] and state.free_transfers == 2
    assert sorted(state.squad) == sorted(ids(d13)) and state.bank == round(d13["bank"] * 10)
    d15 = T.decide(T.MODEL, state, F.world(15))
    assert d15["missed"] == [14] and d15["state_from"] == 13 and d15["free_transfers"] == 2


@pytest.mark.parametrize("free, used, deadlines, want", [
    (1, 0, 1, 2), (1, 0, 3, 4), (1, 0, 10, 5), (5, 0, 1, 5), (2, 1, 1, 2), (1, 1, 1, 1), (None, 0, 1, 1),
    (None, 0, 3, 3)])
def test_each_deadline_adds_one_free_transfer_up_to_5(free, used, deadlines, want):
    assert T.next_free(free, used, deadlines) == want


def test_the_no_transfers_team_starts_from_the_model_teams_first_squad(tmp_path):
    first = T.decide(T.MODEL, None, F.world(13))
    saved(tmp_path, T.MODEL, 13, first)
    state = T.first_squad_state(T.decisions(T.MODEL, tmp_path), 15)  # its own file is missing for GW13 and GW14
    assert sorted(state.squad) == sorted(ids(first)) and state.missed == [13, 14] and state.free_transfers == 2
    d = T.decide(T.HOLD, state, F.world(15))
    assert d["status"] == T.NO_TRANSFERS and d["transfers_made"] == 0 and sorted(ids(d)) == sorted(ids(first))
    assert d["start_gameweek"] == 13 and d["horizon"] == [15]


# ---------- the other two teams ----------

def test_the_no_transfers_team_never_moves_and_picks_its_11_each_week():
    for g in (13, 14, 15):
        w = F.world(g)
        d = T.decide(T.HOLD, F.state(), w)
        assert d["status"] == T.NO_TRANSFERS and d["transfers"] == [] and d["moves"] == [] and d["plan"] is None
        assert sorted(ids(d)) == sorted(fake.WORLD_SQUAD) and fpl_rules(d, w) == []
        top = sorted(d["starters"], key=lambda p: -w.xpts_next.get(p, 0.0))
        assert d["captain"] == top[0]


def test_the_fpl_team_moves_on_ep_next_with_its_own_margin():
    one = F.with_settings(max_moves=1)
    w = F.world(settings=one)
    d = T.decide(T.FPL, F.state(), w)
    m, plan = d["transfers"][0], d["plan"]["followed"]
    base, new = T.lineup_of(list(fake.WORLD_SQUAD), w, "ep_next"), T.lineup_of(
        [m["in"] if p == m["out"] else p for p in fake.WORLD_SQUAD], w, "ep_next")
    assert plan["gain"] == pytest.approx(new.expected - base.expected) and plan["gain"] >= 1.0
    assert plan["share"] is None and plan["better_in"] is None and d["horizon"] == [13]
    assert d["settings"] == {"horizon": 1, "fpl_min_gain": 1.0, "beam": 20, "singles": 30, "pair_pool": 12,
                             "max_moves": 1, "hit_min_gain": 2.0} and d["numbers"] == "ep_next"
    assert [x["gameweek"] for x in d["plan"]["weeks"]] == [13]  # FPL publishes one gameweek: horizon 1
    assert d["moves"][0]["suggested"] and d["moves"][0]["gain"] == pytest.approx(plan["gain"])
    held = T.decide(T.FPL, F.state(), F.world(settings=F.with_settings(max_moves=1, fpl_min_gain=plan["gain"] + 0.1)))
    assert held["status"] == T.HOLD_STATUS and held["transfers"] == [] and held["moves"][0]["gain"] == pytest.approx(
        plan["gain"])


def test_the_fpl_team_can_take_a_hit_when_it_gains_hit_min_gain():
    """Step 6b: FPL's numbers make two moves when the pair gains at least hit_min_gain after the hit; else one."""
    pair = T.decide(T.FPL, F.state(), F.world(settings=F.with_settings(hit_min_gain=0.0)))
    single = T.decide(T.FPL, F.state(), F.world(settings=F.with_settings(hit_min_gain=1000.0)))
    assert single["transfers_made"] == 1 and single["hit"] == 0
    if pair["transfers_made"] == 2:
        assert pair["hit"] == 4 and pair["plan"]["followed"]["gain"] >= single["plan"]["followed"]["gain"]
    two = T.decide(T.FPL, F.state(free=2), F.world(settings=F.with_settings(hit_min_gain=1000.0)))
    assert two["hit"] == 0  # two free transfers: no hit


# ---------- edge cases (docs/edge-cases.md) ----------

def test_a_player_fpl_hides_stays_scores_0_and_is_sold_first():
    """110 leaves the league (status u, no projection). He stays in the squad, with 0 points, until a move sells
    him. Selling him gains at least as much as selling any other bench player: here he goes first."""
    w = F.world(drop_rows=(110,), hidden=fake.HIDDEN | {110})
    kept = T.decide(T.MODEL, F.state(), F.world(drop_rows=(110,), hidden=fake.HIDDEN | {110},
                                                settings=F.with_settings(min_gain=1000.0, hit_min_gain=1000.0)))
    row = next(p for p in kept["squad"] if p["player_id"] == 110)
    assert (row["points"], row["playing"], row["status"]) == (0.0, False, "u") and 110 not in kept["starters"]
    d = T.decide(T.MODEL, F.state(), w)
    assert 110 in {m["out"] for m in d["transfers"]} and 110 not in ids(d)
    assert all(m["gain"] <= d["plan"]["followed"]["gain"] + 1e-9 for m in d["moves"])  # 6b: never below 6a


def test_a_blank_and_a_double_gameweek():
    """GW14: club 1 plays twice (both matches count). GW15: clubs 7 and 8 have no match (0 points, on the bench)."""
    w14 = F.world(14)
    d = T.decide(T.HOLD, F.state(), w14)
    two = w14.scored[(w14.scored["player_id"] == 101) & (w14.scored["gameweek"] == 14)]["xpts"]
    assert len(two) == 2 and next(p for p in d["squad"] if p["player_id"] == 101)["points"] == pytest.approx(
        round(two.sum(), 4))
    w15 = F.world(15)
    d = T.decide(T.HOLD, F.state(), w15)
    blank = {p["player_id"] for p in d["squad"] if not p["playing"]}
    assert blank == {112, 114} and not blank & set(d["starters"])
    assert all(p["points"] == 0.0 for p in d["squad"] if p["player_id"] in blank)


def test_a_player_missing_from_the_list_stays_but_does_not_start():
    d = T.decide(T.HOLD, F.state(), F.world(drop=(113,)))
    assert 113 in ids(d) and 113 not in d["starters"]


# ---------- the save job's part: files, plans, the report ----------

def test_the_same_data_commit_and_clock_give_the_same_files(tmp_path):
    """Seeded: two runs on the same world, with the same meta and clock, write the same bytes."""
    w = F.world()
    when = w.deadline - pd.Timedelta(hours=2)
    meta = {"code_version": "abc1234", "model_clock": "2026-12-05T09:00:00Z"}
    for folder in ("a", "b"):
        lines = T.run({t: "save" for t in T.TEAMS}, F.world(), tmp_path / folder, meta, lambda: when)
        assert len(lines) == 3 and all("saved model_team/" in x for x in lines)
    for team in T.TEAMS:
        a, b = (T.file_path(team, 13, tmp_path / f).read_bytes() for f in ("a", "b"))
        assert a == b, team
        d = json.loads(a)
        assert (d["code_version"], d["model_clock"], d["saved_at"]) == ("abc1234", "2026-12-05T09:00:00Z",
                                                                        "2026-12-05T09:00:00Z")


def test_a_refresh_of_the_first_squad_starts_fresh_again(tmp_path):
    """The first deadline's refresh: no earlier file, so a fresh squad again (on the newer data)."""
    w = F.world()
    when = lambda: w.deadline - pd.Timedelta(hours=2)  # noqa: E731
    T.run({t: "save" for t in T.TEAMS}, F.world(), tmp_path, {}, when)
    lines = T.run({t: "refresh" for t in T.TEAMS}, F.world(), tmp_path, {}, when)
    assert all("refreshed" in x and "first squad" in x for x in lines)
    hold, model = (json.loads(T.file_path(t, 13, tmp_path).read_text()) for t in (T.HOLD, T.MODEL))
    assert ids(hold) == ids(model)  # the no-transfers team takes the model team's squad of the same deadline


def test_the_no_transfers_team_uses_the_model_teams_file_of_the_same_deadline(tmp_path):
    """The model team saved its first squad in an earlier run; the no-transfers team has no file yet."""
    w = F.world()
    when = lambda: w.deadline - pd.Timedelta(hours=5)  # noqa: E731
    T.run({T.MODEL: "save"}, w, tmp_path, {}, when)
    T.run({T.HOLD: "save"}, F.world(), tmp_path, {}, when)
    hold, model = (json.loads(T.file_path(t, 13, tmp_path).read_text()) for t in (T.HOLD, T.MODEL))
    assert ids(hold) == ids(model) and hold["status"] == T.FIRST_SQUAD


def test_a_failed_team_is_a_problem_line_and_the_others_save(tmp_path, monkeypatch):
    real = T.fresh_squad
    monkeypatch.setattr(T, "fresh_squad", lambda w, n: None if n == "ep_next" else real(w, n))
    w = F.world()
    lines = T.run({t: "save" for t in T.TEAMS}, w, tmp_path, {}, lambda: w.deadline - pd.Timedelta(hours=2))
    assert lines[2].startswith("PROBLEM: model team (fpl): no decision for GW13: ValueError")
    assert T.file_path(T.MODEL, 13, tmp_path).exists() and T.file_path(T.HOLD, 13, tmp_path).exists()
    assert not T.file_path(T.FPL, 13, tmp_path).exists()


def test_nothing_is_written_after_the_deadline(tmp_path):
    w = F.world()
    lines = T.run({T.MODEL: "save"}, w, tmp_path, {}, lambda: w.deadline)
    assert "Nothing written (frozen)" in lines[0] and not T.file_path(T.MODEL, 13, tmp_path).exists()


def test_the_plan_follows_the_window_and_the_start_gameweek(tmp_path):
    s = F.with_settings(start_gameweek=15)
    assert T.plan(T.MODEL, 14, s, tmp_path, lambda exists: "save") == "starts"
    assert T.plan(T.MODEL, 15, s, tmp_path, lambda exists: "refresh" if exists else "save") == "save"
    lines = T.run({T.MODEL: "starts", T.HOLD: "wait", T.FPL: "keep"}, None, tmp_path, {}, None)
    assert [x.split(": ")[1].split(" ")[0] for x in lines] == ["starts", "more", "a"]


def test_a_file_saved_after_its_deadline_does_not_count(tmp_path):
    w = F.world()
    d = T.decide(T.MODEL, None, w)
    path = T.file_path(T.MODEL, 13, tmp_path)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({**d, "saved_at": "2026-12-05T11:00:00Z"}))  # at the deadline: not before it
    assert T.read_files(T.MODEL, tmp_path) and T.decisions(T.MODEL, tmp_path) == {}
    gws = pd.DataFrame({"gameweek": [13, 14], "deadline_time": [F.DEADLINES[13], F.DEADLINES[14]]})
    c = T.coverage(tmp_path, gws, F.DEADLINES[14] + pd.Timedelta(hours=1))
    assert c[T.MODEL]["not_proven"] == [13] and c[T.MODEL]["missed"] == [13, 14]
    (tmp_path / T.FOLDER / T.FPL).mkdir()
    (tmp_path / T.FOLDER / T.FPL / "gw13.json").write_text("{not json")
    assert "cannot be read" in T.coverage(tmp_path, gws, F.DEADLINES[14])[T.FPL]["error"]
    with pytest.raises(ValueError, match="fpl/gw13.json cannot be read"):
        T.read_files(T.FPL, tmp_path)


# ---------- step 6b.1: the chips ----------

def chips_world(gameweek=13, rows=None, **kw) -> T.World:
    """The engine world with FPL's chip windows (fake_team.chip_windows; default: the 2026/27 sets)."""
    return F.world(gameweek, chips=F.chip_windows(rows), **kw)


def test_a_file_records_the_chips():
    """The model team's file: this week's chip (or null), each chip's state per set, the decision against waiting, and
    a chip in each plan week. Files of step 6b (no chip windows) have none of these fields."""
    w = chips_world()
    d = T.decide(T.MODEL, F.state(), w)
    assert {"chip", "chips", "chip_decision", "returns_to"} <= set(d)
    assert len(d["chips"]) == 8 and {c["status"] for c in d["chips"]} <= {"left", "used"}
    cd = d["chip_decision"]
    assert cd["status"] in ("play", "no chip") and len(cd["planned"]) == 8
    assert cd["settings"] == {"chip_min_share": 0.7, "chip_min_gain": 2.0, "wildcard_min_share": 0.8,
                              "wildcard_min_gain": 6.0} and {k: d["settings"][k] for k in cd["settings"]} == cd["settings"]
    assert all("chip" in wk for wk in d["plan"]["weeks"]) and d["plan"]["weeks"][0]["chip"] == d["chip"]
    assert fpl_rules(d, w) == []
    plain = T.decide(T.MODEL, F.state(), F.world())
    assert not {"chip", "chips", "chip_decision", "returns_to"} & set(plain)


def test_the_sets_last_deadline_plays_a_chip_and_fpls_numbers_team_plays_the_same(tmp_path):
    """Every chip ends at GW13 (a made-up list): the model team plays its best chip at its first deadline (a first
    squad: Triple Captain or Bench Boost, never a Free Hit or Wildcard). FPL's numbers team plays the same chip in the
    same week; the no-transfers team plays none."""
    ending = [(n, 1, 13) for n in (C.WILDCARD, C.FREE_HIT, C.BENCH_BOOST, C.TRIPLE_CAPTAIN)]
    w = chips_world(rows=ending)

    T.run({t: "save" for t in T.TEAMS}, w, tmp_path, {}, lambda: w.deadline - pd.Timedelta(hours=2))
    files = {t: json.loads(T.file_path(t, 13, tmp_path).read_text()) for t in T.TEAMS}
    model, hold, fpl = files[T.MODEL], files[T.HOLD], files[T.FPL]
    assert model["chip"] in (C.TRIPLE_CAPTAIN, C.BENCH_BOOST) and model["chip_decision"]["played"]["last"]
    assert fpl["chip"] == model["chip"] and fpl["chip_decision"] == {"follows": T.MODEL, "model_chip": model["chip"]}
    assert hold["chip"] is None and hold["chips"] == [] and hold["chip_decision"] is None
    assert fpl["plan"]["weeks"][0]["chip"] == model["chip"]
    used = {c["name"]: c["status"] for c in model["chips"]}
    assert used[model["chip"]] == "used" and list(used.values()).count("used") == 1


def test_fpls_numbers_team_plays_the_model_teams_free_hit_with_its_own_squad():
    """FPL's numbers team mirrors a Free Hit: its own fresh squad on ep_next for one gameweek, no hit, the saved free
    transfers kept, and the squad that returns."""
    w = chips_world()
    st = F.state(free=2)
    d = T.decide(T.FPL, st, w, model_chip=C.FREE_HIT)
    assert d["chip"] == C.FREE_HIT and d["hit"] == 0 and d["transfers_made"] == len(d["transfers"]) >= 1
    assert d["returns_to"]["gameweek"] == 14 and sorted(int(p["player_id"]) for p in d["returns_to"]["squad"]) == \
        sorted(st.squad)
    assert fpl_rules(d, w) == [] and fpl_rules({**d, **d["returns_to"]}, w) == []
    hold = T.decide(T.HOLD, st, w)
    assert hold["chip"] is None and hold["chips"] == []
    assert T.decide(T.FPL, st, w, model_chip=None)["chip"] is None
    # A chip it no longer has: not played.
    used = T.State(st.squad, st.buy, st.bank, 2, 12, 12, [], None, [(C.TRIPLE_CAPTAIN, 5)])
    assert T.decide(T.FPL, used, w, model_chip=C.TRIPLE_CAPTAIN)["chip"] is None


def test_after_a_wildcard_or_free_hit_the_free_transfers_are_kept_and_the_squad_returns(tmp_path):
    """Step 1.8's rule: the saved free transfers are kept, with no new one; each missed deadline adds one. After a Free
    Hit the squad, buy prices and bank of `returns_to` come back."""
    w = chips_world()
    st = F.state(free=2)
    fh = T.decide(T.FPL, st, w, model_chip=C.FREE_HIT)
    saved(tmp_path, T.FPL, 13, fh)
    nxt = T.state_at(T.decisions(T.FPL, tmp_path), 14)
    assert nxt.free_transfers == 2 and sorted(nxt.squad) == sorted(st.squad) and nxt.bank == st.bank
    assert nxt.buy == st.buy and nxt.played == [(C.FREE_HIT, 13)]
    later = T.state_at(T.decisions(T.FPL, tmp_path), 16)  # two missed deadlines: one more each
    assert later.free_transfers == 4 and sorted(later.squad) == sorted(st.squad)
    wc = {**T.decide(T.MODEL, F.state(free=2), w), "chip": C.WILDCARD, "transfers_made": 9, "hit": 0}
    saved(tmp_path, T.MODEL, 13, wc)
    assert T.state_at(T.decisions(T.MODEL, tmp_path), 14).free_transfers == 2


def test_no_free_hit_the_week_after_a_free_hit():
    w14 = chips_world(14)
    st = T.State(list(fake.WORLD_SQUAD), F.state().buy, 5, 1, 12, 13, [], None, [(C.FREE_HIT, 13)])
    assert T.decide(T.FPL, st, w14, model_chip=C.FREE_HIT)["chip"] is None
    assert not T.can_play(C.left_of(w14.chips, st.played, 14), C.FREE_HIT, 14)
    assert T.can_play(C.left_of(w14.chips, st.played, 14), C.BENCH_BOOST, 14)
