"""Step 6a: the advice from the engine's rows to the best 11 and one move (src/fpl/optimizer/advice.py).
Hand-made rows, players and squads only (fake_optimizer.py). No real team ID, no real manager's data."""

from dataclasses import replace

import pandas as pd
import pytest

import fake_optimizer as fake
from src.fpl import optimizer as O
from src.fpl.optimizer import moves as M
from src.fpl.model.points import engine

SETTINGS = O.Settings(horizon=6, draws=400, seed=20261130, min_share=0.7, min_gain=1.0, fpl_min_gain=1.0,
                      start_gameweek=None,
                      beam=20, singles=30, pair_pool=12, max_moves=2, hit_min_share=0.8, hit_min_gain=2.0,
                    chip_min_share=0.7, chip_min_gain=2.0, wildcard_min_share=0.8, wildcard_min_gain=6.0)


def advise(squad=None, settings=SETTINGS, made_for=13, marks=None, rows=None, players=None, hidden=fake.HIDDEN):
    return O.advise(squad or fake.world_squad(), fake.players() if players is None else players,
                    fake.engine_rows() if rows is None else rows, made_for, engine.SETTINGS, settings,
                    marks or {}, hidden)


def test_the_advice_by_rows_follows_fpls_rules():
    a = advise()
    assert a.gameweek == 13 and a.horizon == [13, 14, 15, 16, 17, 18]
    lineup = a.lineup
    pos = {p: fake.WORLD[p][2] for p in fake.WORLD}
    n = {k: sum(pos[p] == k for p in lineup.starters) for k in ("GK", "DEF", "MID", "FWD")}
    assert len(lineup.starters) == 11 and n["GK"] == 1 and 3 <= n["DEF"] <= 5 and 2 <= n["MID"] <= 5
    assert 1 <= n["FWD"] <= 3 and pos[lineup.bench[0]] == "GK" and len(lineup.bench) == 4
    top = sorted(lineup.starters, key=lambda p: -a.xpts[p])
    assert (lineup.captain, lineup.vice) == tuple(top[:2])
    assert 0.0 <= a.captain_share <= 1.0 and a.captain_better_in == int(10 * a.captain_share + 1e-9)
    assert a.settings == SETTINGS.to_dict() and a.squad_gameweek == 12


def test_the_clear_move_and_its_numbers():
    a = advise()
    assert a.status == O.MOVE and a.suggested == a.moves[0] and len(a.moves) == 3
    m = a.suggested
    assert m.in_id == 201 and fake.WORLD[m.out_id][2] == "MID"  # the strong cheap midfielder comes in
    assert m.gain >= 1.0 and m.share >= 0.7
    sell = fake.WORLD[m.out_id][3]
    assert m.bank_after == pytest.approx(0.5 + sell - fake.WORLD[201][3])  # it fits the bank
    for mv in a.moves:  # every shown move keeps 3 players per club at most, and never buys a hidden player
        new = [p for p in fake.WORLD_SQUAD if p != mv.out_id] + [mv.in_id]
        clubs = pd.Series([fake.WORLD[p][1] for p in new]).value_counts()
        assert clubs.max() <= 3 and mv.in_id not in fake.HIDDEN and mv.in_id != 202  # 202 is too dear


def test_hold_when_the_margin_is_not_met():
    a = advise(settings=replace(SETTINGS, min_gain=1000.0))
    assert a.status == O.HOLD and a.suggested is None and a.moves  # the best three still show
    b = advise(settings=replace(SETTINGS, min_share=1.0))
    assert b.status == O.HOLD or b.suggested.share == 1.0


def test_the_advice_suggests_the_best_move_that_passes_the_margin(monkeypatch):
    """Decided 2 Dec 2026: a move with a higher gain that fails the margin never hides a smaller move that passes.
    The moves' numbers are set by hand here; test_optimizer_moves.py works them out from hand-made draws."""
    big = M.Move(112, 201, 9.0, 0.6, 0.0)  # the highest gain, better in 6 of 10: fails the margin
    small = M.Move(107, 205, 2.0, 0.9, 0.5)  # a smaller gain, better in 9 of 10: passes
    monkeypatch.setattr(M, "gains", lambda *a, **k: [big, small])
    a = advise()
    assert a.status == O.MOVE and a.suggested == small and a.moves == [small, big]
    monkeypatch.setattr(M, "gains", lambda *a, **k: [big])
    hold = advise()
    assert hold.status == O.HOLD and hold.suggested is None and hold.moves == [big]


def test_the_same_seed_gives_the_same_advice():
    one, two = advise(), advise(rows=fake.engine_rows().sample(frac=1, random_state=3))
    assert one.lineup == two.lineup and one.moves == two.moves and one.captain_share == two.captain_share
    other = advise(settings=replace(SETTINGS, seed=7))
    assert other.lineup == one.lineup  # the 11 comes from expected points, not from the draws


def test_no_move_fits_the_bank():
    a = advise(fake.world_squad(bank=0.0, selling={p: 3.0 for p in fake.WORLD_SQUAD}))
    assert a.status == O.NO_MOVE and a.problem == "No move fits the bank." and a.lineup is not None


def test_an_unknown_bank_or_no_free_transfer_gives_no_move():
    assert advise(fake.world_squad(bank=None)).problem == O.advice.NO_BANK
    assert advise(fake.world_squad(free=0)).problem == O.advice.NO_FREE


def test_a_hidden_squad_player_can_be_sold_never_bought():
    players = fake.players(hidden=fake.HIDDEN | {112})  # FPL now hides 112, who is in the squad
    a = advise(players=players, hidden=fake.HIDDEN | {112}, settings=replace(SETTINGS, min_gain=0.0, min_share=0.0))
    assert a.suggested.out_id == 112  # a 70% non-player out, the star in
    assert all(m.in_id not in fake.HIDDEN for m in a.moves)


def test_players_the_list_does_not_know_give_no_lineup():
    players = fake.players()
    players = players[~players["player_id"].isin([103, 104, 105])]  # three defenders are not in the list
    a = advise(players=players)
    assert a.status == O.NO_LINEUP and a.lineup is None and "3 of your players are not in it" in a.problem


def test_a_double_gameweek_adds_both_matches():
    rows = engine.points(fake.engine_rows(), engine.SETTINGS)
    a = advise(made_for=14)
    assert a.xpts[103] == pytest.approx(rows[(rows["player_id"] == 103) & (rows["gameweek"] == 14)]["xpts"].sum())


def test_the_horizon_stops_at_gw38_and_no_gameweek_left():
    assert O.horizon(36, SETTINGS) == [36, 37, 38]
    a = advise(made_for=None)
    assert a.status == O.NO_LINEUP and a.problem == O.advice.NO_GAMEWEEK


def test_the_advice_changes_no_row():
    rows = fake.engine_rows()
    before = rows.copy()
    advise(rows=rows)
    pd.testing.assert_frame_equal(rows, before)
