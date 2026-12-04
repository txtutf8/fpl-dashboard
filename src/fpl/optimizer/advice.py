"""Step 6a: the advice for this week: the best 11, the bench order, the captain and vice, and one move or hold.

advise() joins the three chunks:
1. draws.py: step 3d.1's team-first draws for your 15 and the candidates, `horizon` gameweeks.
2. lineup.py: the best 11, bench, captain and vice for the next gameweek, and "better in N of 10" for the captain
   against the vice (the share of draws where the captain's points >= the vice's).
3. moves.py: every move that fits FPL's rules and its gain over the horizon on the same draws. The suggestion is the
   best move that passes the margin; if none passes, "hold". Three moves show either way.
Your team comes in as an argument (Squad): the optimizer never reads FPL. It reads the model's rows and changes none
of them. The settings it used go into the advice, so the decision journal (step 6c) can score them.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from src.fpl.model.points import engine

from . import draws as D
from . import moves as M
from .lineup import Lineup
from .settings import LAST_GAMEWEEK, Settings

MOVE, HOLD, NO_MOVE, NO_LINEUP = "move", "hold", "no move", "no lineup"
NO_GAMEWEEK = "No gameweek is left this season."
NO_ELEVEN = ("The best 11 needs 1 goalkeeper, 3 defenders, 2 midfielders and 1 forward that the player list knows. "
             "{n} of your players are not in it.")
NO_BANK = "The bank is not known, so no move is worked out."
NO_FREE = "You have no free transfer, so no move is worked out."
NO_FIT = "No move fits the bank."


@dataclass(frozen=True)
class Squad:
    """Your team, as plain inputs (step 1.8 gives them)."""
    player_ids: tuple[int, ...]  # the 15
    selling: dict  # player_id -> selling price in £m; None or NaN: unknown (he cannot be sold here)
    bank: float | None  # £m
    free_transfers: int | None
    gameweek: int | None = None  # the deadline of this squad (for the page's line)


@dataclass
class Advice:
    gameweek: int | None  # the next gameweek: the best 11 and the captain are for it
    horizon: list[int]  # the gameweeks a move's gain counts
    status: str  # MOVE, HOLD, NO_MOVE or NO_LINEUP
    lineup: Lineup | None = None
    xpts: dict = field(default_factory=dict)  # player_id -> next gameweek's expected points (your 15)
    captain_share: float | None = None  # the share of draws where the captain's points >= the vice's
    moves: list = field(default_factory=list)  # the moves shown (moves.Move): the suggestion first, else by gain
    suggested: M.Move | None = None
    problem: str = ""  # why there is no lineup or no move, in words
    settings: dict = field(default_factory=dict)
    squad_gameweek: int | None = None

    @property
    def captain_better_in(self) -> int | None:
        return None if self.captain_share is None else int(np.floor(10 * self.captain_share + 1e-9))


def horizon(made_for: int, settings: Settings) -> list[int]:
    """This gameweek and the next horizon - 1, up to the last gameweek of the season."""
    return [g for g in range(made_for, made_for + settings.horizon) if g <= LAST_GAMEWEEK]


def player_info(players: pd.DataFrame) -> dict[int, M.Player]:
    """player_id -> position, club and price now (£0.1m), from step 2's newest player list."""
    p = players.dropna(subset=["player_id"]).drop_duplicates("player_id", keep="last")
    out = {}
    for pid, pos, club, price in zip(p["player_id"], p["position"], p["team_id"], p["price"]):
        out[int(pid)] = M.Player(str(pos) if pd.notna(pos) else "", int(club) if pd.notna(club) else None,
                                 M.tenths(price) if pd.notna(price) else None)
    return out


@dataclass
class Prepared:
    """What the advice works on, kept for the plan (step 6b): the same draws, so the same numbers."""
    made_for: int
    gameweeks: list[int]
    ids: list[int]  # the 15
    positions: dict  # player_id -> position (your 15 and the candidates' in players)
    selling: dict  # player_id -> selling price, £0.1m (None: unknown)
    bank: int | None  # £0.1m
    info: dict  # player_id -> moves.Player
    buyable: set
    candidates: list  # (out, in, bank after) for every single move that fits FPL's rules now
    points: D.Points  # the draws of your 15 and the candidates' in players


def prepare(squad: Squad, players: pd.DataFrame, rows: pd.DataFrame, made_for: int, engine_settings,
            settings: Settings, not_buyable=frozenset(), every_player: bool = False) -> Prepared:
    """The candidates and the draws of the advice (chunks 1 and 3's inputs). made_for: the next gameweek.
    every_player (step 6b.1): draw every player you can buy too, so a Free Hit or Wildcard squad is scored on the
    same draws. More rows give other random numbers: the same seed, the same data, the same advice."""
    gws = horizon(made_for, settings)
    info = player_info(players)
    ids = [int(p) for p in squad.player_ids]
    positions = {p: info[p].position for p in ids if p in info}
    selling = {int(p): M.tenths(v) for p, v in squad.selling.items()}
    bank = M.tenths(squad.bank)
    buyable = set(info) - {int(p) for p in not_buyable}
    if bank is None or not squad.free_transfers or squad.free_transfers < 1:
        cands = []
    else:
        cands = M.candidates(ids, selling, bank, info, buyable)
    positions.update({i: info[i].position for _, i, _ in cands})

    wanted = set(ids) | {i for _, i, _ in cands}
    if every_player:
        wanted |= {p for p in buyable if info[p].position and info[p].club is not None and info[p].price is not None}
        positions.update({p: info[p].position for p in wanted if p in info})
    mine = rows[rows["player_id"].astype("int64").isin(wanted) & rows["gameweek"].astype("int64").isin(gws)]
    scored = engine.points(mine.reset_index(drop=True), engine_settings) if len(mine) else mine.assign(xpts=[])
    pts = D.points(scored, wanted, gws, engine_settings, settings.draws, settings.seed)
    return Prepared(made_for, gws, ids, positions, selling, bank, info, buyable, cands, pts)


def advise(squad: Squad, players: pd.DataFrame, rows: pd.DataFrame, made_for: int | None, engine_settings,
           settings: Settings, price_marks: dict[int, str] | None = None, not_buyable=frozenset()) -> Advice:
    """The advice for your squad.
    players: step 2's newest player list (player_id, team_id, position, price). rows: the engine's rows
    (engine.live_inputs().rows: one per player per future match). made_for: the next gameweek. engine_settings: the
    variant's engine.Settings. price_marks: player_id -> step 1.9's mark ("rise", "fall", "locked", "").
    not_buyable: the players you cannot pick in FPL (step 5.1: FPL hides them)."""
    if made_for is None:
        return no_gameweek(squad, settings)
    prep = prepare(squad, players, rows, made_for, engine_settings, settings, not_buyable)
    return advise_prepared(prep, squad, settings, price_marks)[0]


def no_gameweek(squad: Squad, settings: Settings) -> Advice:
    return Advice(None, [], NO_LINEUP, problem=NO_GAMEWEEK, settings=settings.to_dict(), squad_gameweek=squad.gameweek)


def advise_prepared(prep: Prepared, squad: Squad, settings: Settings, price_marks: dict[int, str] | None = None
                    ) -> tuple[Advice, list[M.Move]]:
    """(the advice, every single move it scored). Step 6b's plan takes the moves as plans of one move."""
    ids, positions, pts = prep.ids, prep.positions, prep.points
    base = M.lineups(ids, positions, pts)
    out = Advice(prep.made_for, prep.gameweeks, NO_LINEUP, settings=settings.to_dict(), squad_gameweek=squad.gameweek,
                 xpts={p: float(pts.xpts[pts.row(p), 0]) for p in ids})
    if base[0] is None:
        out.problem = NO_ELEVEN.format(n=sum(p not in prep.info for p in ids))
        return out, []
    out.lineup = base[0]
    c, v = pts.draws[pts.row(base[0].captain), 0], pts.draws[pts.row(base[0].vice), 0]
    out.captain_share = float((c >= v).mean())
    if prep.bank is None:
        out.status, out.problem = NO_MOVE, NO_BANK
        return out, []
    if not squad.free_transfers or squad.free_transfers < 1:
        out.status, out.problem = NO_MOVE, NO_FREE
        return out, []
    found = M.gains(ids, positions, pts, prep.candidates, price_marks)
    if not found:
        out.status, out.problem = NO_MOVE, NO_FIT
        return out, []
    out.suggested, out.moves = M.choose(found, settings.min_share, settings.min_gain)
    out.status = MOVE if out.suggested is not None else HOLD
    return out, found
