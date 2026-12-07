"""Step 4.3: what explains the misses. The step file is docs/steps/step-4.3-what-explains-the-misses.md.

One ranked list of challenger ideas. Each row is a driver that the model does not use (docs/drivers.md), or a group of
players that the model misses. Each row gives its size, its chance of pure luck and its sign this season.
Sphere 3 (tracking): it reads step 4's record, step 4.4's stats and step 3a's back-test. Nothing is saved.

Use:
    from src.fpl.record import drivers
    inputs = drivers.read()               # about 2 to 3 minutes: step 3d's back-test, then each deadline's stats
    drivers.table(inputs=inputs)          # the list: one row per idea and end, with its verdict
    drivers.groups(inputs=inputs)         # one row per player-match and group
    drivers.clubs(inputs=inputs)          # this season's 20 clubs: points miss and xG gap (driver B9)
    drivers.bar_losses(inputs=inputs)     # the bar's lost gameweeks, GW13 to GW18
Each function also takes as_of (None = now): only the gameweeks with results at as_of count.

1. The misses (chunk 1). Main's rows of step 4's two records: the back-test (step 3d's back-test: the past seasons in
   the record, and this season before main's first live gameweek) and the live record (from that gameweek).
   Miss = real points - projected points (+ = he scored more). Step 4's luck split gives the parts: minutes,
   finishing, assists, bonus (gap_minutes and so on). Step 4.1's part gaps give the defensive part.
   The record has no 2022/23 rows: step 3d's back-test starts at 2023/24 (2022/23 gives history only). Its column is
   empty, and the season rule below counts 3 seasons with rows.
2. The groups (chunk 2). Each group's rule uses only what was known at the deadline (as_of = the deadline): the row's
   own projection (made at the deadline), step 3a's expected goals for the match (made at the deadline), step 4.4's
   stats read at the deadline, the newest player list at the deadline, and the misses of earlier gameweeks.
   One exception: set-piece orders before the first player list with orders (past seasons: FPL's order at the
   season's end; this season before 1 Dec 2026: the first list with orders). Those rows are marked "with hindsight".
   A group that needs one match per row (SINGLE_MATCH) uses gameweeks with one match only; the notes count the rest.
   Readings of the step file's group rules (written 7 Dec 2026, before the first run):
   - "Not flagged out": FPL's chance of playing next round is 0%, or empty with status i, s, u or n (step 3b's 0%).
     Past seasons have no flags: nobody is flagged out there. Two players with the same first order: both count.
   - A6 is one group: the win chance AND the early-substitution share (in matches won by 2+) in its top 10% of the
     players at the deadline. The win chance alone would hold every keeper and centre-back of a big club.
   - B3 has two ends by the sign of his shift (his xG share + xA share without the teammate, step 4.4): top = he takes
     more without him, bottom = less. Every one of his matches without the teammate needs 30+ minutes (edge case B8).
   - B7: his last 6 single matches with minutes before the deadline (all 6 needed), deserved minus real points (both
     without bonus), with his xG and his xG conceded times step 3a's goal scale at the deadline. Top and bottom 10%
     of the players with a value at the deadline.
   - D1: the chance of a goal or an assist (Poisson on his expected goals and assists) or, for a keeper or defender,
     a clean sheet: 1 - (1 - p) x (1 - clean sheet). Top 10% of the gameweek's rows.
   - B9: per club, its last 6 single matches before the deadline (all 6 needed). Top: the points miss and the xG gap
     per match are both above 0 (rising); bottom: both below 0 (falling). xG gap = (real xG for - expected xG for)
     - (real xG against - expected xG against); expected xG = step 3a's expected goals / step 3a's goal scale.
   - K5: a club's first keeper in a gameweek is its keeper with the highest chance to play (a tie: the lower ID).
3. The test (chunk 3), with the rules fixed in the step file before the first run. Per group and end:
   the mean miss in the idea's part and in total; the standard error clustered by player and season; the chance of
   pure luck (two-sided, normal); the mean per past season and this season apart (back-test and live each alone); the
   size (matches per season = 38 x matches / the gameweeks of the seasons where the group has rows; points per season
   = mean miss x matches per season); the gain in typical error when the group's total mean miss is removed (an upper
   limit); the top end (the group's share of each gameweek's top 20 projected, and its mean miss there).
   The verdict uses the idea's part. Past seasons and this season are pooled for the list (the step's "all seasons
   together"); every per-season number keeps the two records apart.
4. Clubs (chunk 4): this season's 20 clubs, their miss and xG gap per match, over the season and their last 6.
5. The bar's lost gameweeks (chunk 5): for each failed gameweek, the 20 players where FPL's projection beat ours by
   the most, and for a failed top-20 rule our top 20 who scored 2 or less; each with step 4.1's reason.

The back-test rows are in-sample (risk R4): main's settings were chosen on them. The check and the screen say so.
The check: python -m src.fpl.record.drivers
"""

from __future__ import annotations

import dataclasses
import math
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load, past, stats
from src.fpl.model.minutes import flags
from src.fpl.model.points import confidence, scoring
from src.fpl.model.teams import backtest as team_backtest
from src.fpl.model.teams import model as team_model
from src.fpl.stats import rules as stat_rules
from src.fpl.stats import tables as stat_tables

from . import metrics
from . import rows as _rows
from . import scoreboard

DATA_DIR = load.DATA_DIR
BACKTEST, LIVE = "backtest", "live"
TOP, BOTTOM, NONE = "top", "bottom", "none"
WORTH, NOT_SHOWN, TOO_FEW, NEEDS_DATA = "worth a challenger", "not shown", "too few", "needs data"
VERDICTS = (WORTH, NOT_SHOWN, TOO_FEW, NEEDS_DATA)
R4_LINE = "Past seasons: tuned on these, so flattering."  # chunk 6: the screen's top line (risk R4)

# ---------- the test rules (chunk 3): fixed in the step file on 6 Dec 2026, before the first run ----------
LUCK_LIMIT = 0.01  # the chance of pure luck must be under 1%
SAME_SIGN_SEASONS = 3  # the same sign in at least 3 of the past seasons
MIN_MATCHES = 200  # under 200 matches in all seasons together: too few
MIN_THIS_SEASON = 100  # this season's sign counts from 100 matches
SEASON_GAMEWEEKS = 38
TOP_N = 20  # the top end: each gameweek's top 20 projected

# ---------- the groups' limits (chunk 2) ----------
WIN_CHANCE = 0.70  # A6
SHARE_TOP = 0.10  # A6, B7, D1: the top (and bottom) 10%
TREND_UP, TREND_DOWN = 1.5, 0.67  # B6
TEAMMATE_MATCHES, TEAMMATE_MINUTES = 3, 30  # B3 (edge case B8)
CLUBS_AT_END = 5  # C2: the top 5 and the bottom 5
DESERVED_MATCHES = 6  # B7: his last 6 matches
CLUB_MATCHES = 6  # B9: the club's last 6 matches
TOP_END_POINTS = 5.0  # K1
MINUTES_BAND = (0.40, 0.50)  # K3: a chance of 60+ minutes from 40% to under 50%
YELLOW_WINDOWS = ((19, 4), (32, 9))  # A7: (last gameweek of the window, yellow cards one from a ban)
LOW_SCORE = 2  # chunk 5: "scored low" = 2 points or less (step 4.2's band "played, 2 or less", and 0 minutes)
GOALS_MAX = 20  # the Poisson sums of the win chance stop here

PARTS = {"minutes": "gap_minutes", "finishing": "gap_finishing", "assists": "gap_assists", "bonus": "gap_bonus",
         "defensive": "gap_defensive", "total": "miss"}
ORDER_COLUMNS = ("penalties_order", "corners_and_indirect_freekicks_order", "direct_freekicks_order")


@dataclass(frozen=True)
class Idea:
    """One idea of chunk 2: its ID, name, the parts it acts on, its rule in one line, its ends, and whether it needs
    one match per row (single). needs: the data it waits for ("" = it has data)."""
    id: str
    idea: str
    part: tuple[str, ...]
    rule: str
    ends: tuple[str, ...] = (NONE,)
    single: bool = False
    needs: str = ""
    names: dict = field(default_factory=dict)  # end -> the row's name, when the ends need their own


IDEAS = (
    Idea("B4", "Penalty taker", ("finishing",),
         "The first player in FPL's penalty order at his club who is not flagged out at the deadline. "
         "Past seasons: the order at the season's end (with hindsight)."),
    Idea("B5", "Corners and free kicks", ("assists",),
         "The first player in FPL's corner or free-kick order at his club who is not flagged out at the deadline. "
         "Past seasons: the order at the season's end (with hindsight)."),
    Idea("A6", "Game state", ("minutes",),
         "His club's win chance is 70% or more (step 3a's expected goals, Poisson), and his early-substitution share "
         "in matches won by 2+ is in the top 10% (step 4.4). The share uses the final score, not the score when he "
         "came off (edge case B9).", single=True),
    Idea("A7", "One yellow card from a ban", ("minutes",),
         "4 yellow cards before the match, in GW1 to GW19; or 9, in GW20 to GW32.", single=True),
    Idea("B6", "A new role", ("finishing", "assists"),
         "His threat or creativity per 90 in his last 5 matches is 1.5 times his season rate or more (top), or 0.67 "
         "times or less (bottom). Step 4.4.", ends=(TOP, BOTTOM),
         names={TOP: "A new role: more threat or creativity", BOTTOM: "A new role: less threat or creativity"}),
    Idea("B3", "A key teammate is out", ("finishing", "assists"),
         "A key teammate (his club's top 3 by xG) is flagged out at the deadline, and his share of the team's xG and "
         "xA moves up (top) or down (bottom) without him: 3+ matches without, 30+ minutes in each (edge case B8).",
         ends=(TOP, BOTTOM), names={TOP: "A key teammate is out: he takes more",
                                    BOTTOM: "A key teammate is out: he takes less"}),
    Idea("C2", "The opponent forces defence", ("defensive",),
         "The opponent is one of the 5 clubs whose opponents make the most (top) or the fewest (bottom) defensive "
         "actions (step 4.4). Outfield players; 2025/26 on.", ends=(TOP, BOTTOM), single=True,
         names={TOP: "The opponent forces defence: most", BOTTOM: "The opponent forces defence: least"}),
    Idea("B7", "Deserved points", ("total",),
         "Deserved minus real points over his last 6 matches (step 4.4; xG scaled to goals with step 3a's goal "
         "scale): the top 10% deserved more (top), the bottom 10% less (bottom).", ends=(TOP, BOTTOM),
         names={TOP: "Deserved points: unlucky lately", BOTTOM: "Deserved points: lucky lately"}),
    Idea("D1", "Bonus", ("bonus",),
         "The model's chance of a goal, an assist or a keeper's or defender's clean sheet is in the top 10% of the "
         "gameweek's rows.", single=True),
    Idea("B9", "A club's level moves fast", ("total",),
         "Over his club's last 6 matches, the points miss and the xG gap per match are both above 0 (top: rising) "
         "or both below 0 (bottom: falling).", ends=(TOP, BOTTOM), single=True,
         names={TOP: "A club's level moves fast: rising", BOTTOM: "A club's level moves fast: falling"}),
    Idea("K1", "The top end", ("total",), "Projected 5 points or more."),
    Idea("K2", "Rotation forwards", ("total",), "A forward with the confidence label medium."),
    Idea("K3", "The minutes group 40–50%", ("minutes",), "His chance of 60+ minutes is 40% to under 50%.",
         single=True),
    Idea("K4", "Low-confidence defenders", ("total",), "A defender with the confidence label low."),
    Idea("K5", "Backup keepers", ("minutes",),
         "A keeper who is not his club's first keeper (the keeper with the highest chance to play).", single=True),
    Idea("A3", "Cup and European matches", (), "Needs data: cup and European matches (step 9).", needs="step 9"),
    Idea("A4", "Team news", (), "Needs data: team news and predicted line-ups (step 12).", needs="step 12"),
    Idea("A5", "A new manager", (), "Needs data: the dates of manager changes are not saved.",
         needs="manager changes"),
    Idea("D3", "Noise off the pitch", (), "Not an input (decided 5 Dec 2026).", needs="not an input"),
)
SINGLE_MATCH = tuple(i.id for i in IDEAS if i.single)

GROUP_COLUMNS = {"season": "string", "gameweek": "int64", "player_id": "int64", "record": "string",
                 "group_id": "string", "end": "string", "hindsight": "bool"}
CLUB_COLUMNS = {"club": "string", "matches": "int64", "miss_per_match": "float64", "xg_gap_per_match": "float64",
                "miss_last6": "float64", "xg_gap_last6": "float64", "xg_for_gap_per_match": "float64",
                "xg_against_gap_per_match": "float64"}
LOSS_COLUMNS = {"gameweek": "int64", "rule": "string", "player_id": "Int64", "name": "string", "our_miss": "float64",
                "fpl_miss": "float64", "reason": "string", "projected": "float64", "fpl_projected": "float64",
                "actual": "float64"}


def season_column(season: str) -> str:
    """The column of one past season's mean miss, for example mean_miss_2023_24."""
    return "mean_miss_" + str(season).replace("-", "_")


# ---------- the inputs: the misses and what each deadline knew ----------

@dataclass
class Inputs:
    """What the list is made from. read() makes it; every function below can take it, so the work runs once."""
    as_of: pd.Timestamp | None
    data_dir: Path
    this_season: str
    past_seasons: list[str]
    rows: pd.DataFrame  # main's rows of both records, with the misses, the club and the match's expected goals
    live: object | None = None  # step 4's live record (its bar_status and errors give chunk 5)
    bar: dict | None = None
    notes: dict = field(default_factory=dict)
    contexts: dict = field(default_factory=dict)  # (season, gameweek) -> Context
    club_matches: pd.DataFrame | None = None  # chunk 4's table: one row per club per single match
    cache: dict = field(default_factory=dict)
    seconds: dict = field(default_factory=dict)  # the time of each part


def _ts(as_of) -> pd.Timestamp | None:
    if as_of is None:
        return None
    t = pd.Timestamp(as_of)
    return t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")


def _known(season: str, this: str, as_of, data_dir: Path) -> set[int]:
    """The gameweeks of a season with results at as_of (step 2's and step 2b's time rule)."""
    pg = load.player_gameweeks(as_of, data_dir) if season == this else past.player_gameweeks(season, as_of, data_dir)
    return set(pg["gameweek"].dropna().astype(int))


def deadline_of(season: str, gameweek: int, this: str, data_dir: Path) -> pd.Timestamp:
    return load.deadline(gameweek, data_dir) if season == this else past.deadline(season, gameweek, data_dir)


def win_chance(goals_for, goals_against, k_max: int = GOALS_MAX) -> np.ndarray:
    """The chance that a club with these expected goals wins: P(X > Y) with X, Y independent Poisson. Empty in, empty
    out."""
    gf = np.asarray(goals_for, dtype=float)
    ga = np.asarray(goals_against, dtype=float)
    k = np.arange(k_max + 1)
    logf = np.array([math.lgamma(x + 1) for x in k])

    def pmf(mu):
        mu = np.clip(np.nan_to_num(mu), 1e-12, None)[:, None]
        return np.exp(k[None, :] * np.log(mu) - mu - logf[None, :])
    px, py = pmf(gf), pmf(ga)
    above = 1.0 - np.cumsum(px, axis=1)  # P(X > y) for y = 0, 1, ...
    out = (py * above).sum(axis=1)
    return np.where(np.isnan(gf) | np.isnan(ga), np.nan, out)


def _team_names(season: str, this: str, data_dir: Path) -> dict[int, str]:
    """team_id -> the club name that step 4.4's tables use (step 2's name; step 2b's club)."""
    if season == this:
        t = load.teams(data_dir=data_dir)
        return {int(a): str(b) for a, b in zip(t["team_id"], t["name"]) if pd.notna(a) and pd.notna(b)}
    t = past.teams(season, data_dir=data_dir)
    return {int(a): str(b) for a, b in zip(t["team_id"], t["club"]) if pd.notna(a) and pd.notna(b)}


def _team_xg(season: str, this: str, data_dir: Path) -> pd.Series:
    """Real team xG per (team_id, gameweek), for gameweeks where the club played one match (step 3a's rule)."""
    pg = load.player_gameweeks(data_dir=data_dir) if season == this else past.player_gameweeks(season, data_dir=data_dir)
    pg = pg.dropna(subset=["team_id"])
    g = pg.groupby(["team_id", "gameweek"])
    t = pd.DataFrame({"xg": g["xg"].sum(min_count=1), "n": g["n_fixtures"].max()})
    t = t[t["n"] == 1]["xg"]
    t.index = pd.MultiIndex.from_arrays([t.index.get_level_values(0).astype(int), t.index.get_level_values(1).astype(int)],
                                        names=["team_id", "gameweek"])
    return t


def _main(variants_file: Path | None):
    return [v for v in _rows.active_variants(variants_file) if v.role == "main"][0]


def record_rows(bt: pd.DataFrame, live_rows: pd.DataFrame, main, this: str, data_dir: Path) -> tuple[pd.DataFrame, dict]:
    """Main's rows of the two records in one table, with the misses and each row's club and match.
    bt: step 3d's back-test rows (backtest.backtest()). live_rows: step 4's live rows (rows.live_rows).
    The back-test: every season in bt, this season only before main's first live gameweek (start_gameweek).
    The live record: main's rows from start_gameweek."""
    notes = {}
    live_from = int(main.start_gameweek)
    parts = []
    if bt is not None and len(bt):
        b = bt[(bt["season"].astype(str) != this) | (bt["gameweek"].astype(int) < live_from)].reset_index(drop=True)
        side = pd.DataFrame({
            "season": b["season"].astype(str).to_numpy(), "gameweek": b["gameweek"].astype("int64").to_numpy(),
            "player_id": b["player_id"].astype("int64").to_numpy(), "club_id": b["team_id"].astype("int64").to_numpy(),
            "opponent_id": b["opponent_team_id"].astype("int64").to_numpy(), "home": b["home"].to_numpy(),
            "goals_pred": b["goals_pred"].astype(float).to_numpy(),
            "conceded_pred": b["conceded_pred"].astype(float).to_numpy()})
        side["confidence"] = confidence.label(b)[0]  # step 3d.1's label, from the back-test's own inputs
        side = side.drop_duplicates(["season", "gameweek", "player_id"])
        r = _rows.backtest_rows(b, [main], None, ranges=False).drop(columns=["confidence"])
        r = r.assign(season=r["season"].astype(str)).merge(side, on=["season", "gameweek", "player_id"], how="left")
        parts.append(r)
        notes["backtest_rows"] = len(r)
    else:
        notes["backtest_rows"] = 0
    lv = live_rows[(live_rows["variant"] == main.name) & (live_rows["gameweek"] >= live_from)] \
        if live_rows is not None and len(live_rows) else pd.DataFrame()
    notes["live_rows"] = len(lv)
    if len(lv):
        lv = lv.assign(season=lv["season"].astype(str)).reset_index(drop=True)
        lists = load.players(data_dir=data_dir)
        clubs = np.full(len(lv), np.nan)
        for gw, g in lv.groupby("gameweek"):
            at = _rows._lists_at(lists, load.deadline(int(gw), data_dir))  # the list the projection used (step 4)
            clubs[g.index] = g["player_id"].map(at["team_id"]).to_numpy(float)
        lv["club_id"] = clubs
        fx = load.fixtures(data_dir=data_dir).dropna(subset=["home_team_id", "away_team_id", "gameweek"])
        sides = pd.concat([
            pd.DataFrame({"gameweek": fx["gameweek"], "club_id": fx["home_team_id"], "opponent_id": fx["away_team_id"],
                          "home": 1}),
            pd.DataFrame({"gameweek": fx["gameweek"], "club_id": fx["away_team_id"], "opponent_id": fx["home_team_id"],
                          "home": 0})]).astype({"gameweek": "int64", "club_id": "float64", "opponent_id": "int64"})
        sides = sides[~sides.duplicated(["gameweek", "club_id"], keep=False)]  # single matches only
        lv = lv.merge(sides, on=["gameweek", "club_id"], how="left")
        lv.loc[lv["n_fixtures"] != 1, ["opponent_id", "home"]] = np.nan
        if bt is not None and len(bt):
            tp = bt[bt["season"].astype(str) == this][["gameweek", "team_id", "goals_pred", "conceded_pred"]]
            tp = tp.drop_duplicates(["gameweek", "team_id"]).rename(columns={"team_id": "club_id"})
            tp = tp.astype({"gameweek": "int64", "club_id": "float64"})
            lv = lv.merge(tp, on=["gameweek", "club_id"], how="left")
        parts.append(lv)
    if not parts:
        return pd.DataFrame(), notes
    rows = pd.concat(parts, ignore_index=True)
    rows = rows.dropna(subset=["position"])
    notes["no_club"] = int(rows["club_id"].isna().sum())
    notes["double"] = int((rows["n_fixtures"] != 1).sum())
    err = metrics.errors(rows)
    for c in metrics.GAP_COLUMNS:
        rows[c] = err[c].to_numpy(float)
    rows["reason"] = err["reason"].to_numpy(object)
    rows["gap_defensive"] = metrics.part_gaps(rows)["defensive"].to_numpy(float)
    rows["miss"] = rows["actual"].astype(float) - rows["projected"].astype(float)
    rows["club_id"] = pd.to_numeric(rows["club_id"], errors="coerce").astype("Int64")
    rows["opponent_id"] = pd.to_numeric(rows["opponent_id"], errors="coerce").astype("Int64")
    rows["win_chance"] = win_chance(rows["goals_pred"], rows["conceded_pred"])
    rows = rows.sort_values(["season", "gameweek", "player_id"], kind="stable").reset_index(drop=True)
    rows["top20"] = top20(rows)
    return rows, notes


def top20(rows: pd.DataFrame, n: int = TOP_N) -> np.ndarray:
    """Each gameweek's top n by projection (ties: the lower player ID; step 4's sort): True for those rows."""
    out = np.zeros(len(rows), dtype=bool)
    for _, g in rows.groupby(["record", "season", "gameweek"], sort=False):
        pick = g.sort_values(["projected", "player_id"], ascending=[False, True]).head(n).index
        out[rows.index.get_indexer(pick)] = True
    return out


def club_match_table(rows: pd.DataFrame, team_xg: dict, scales: dict) -> pd.DataFrame:
    """Chunk 4: one row per club per single match in the record. miss: the total miss of its players' rows;
    xg_for_gap and xg_against_gap: real xG - step 3a's expected xG (expected goals / the goal scale at that deadline);
    xg_gap = xg_for_gap - xg_against_gap (+ = better than expected)."""
    r = rows[(rows["n_fixtures"] == 1) & rows["club_id"].notna() & rows["opponent_id"].notna()]
    if r.empty:
        return pd.DataFrame(columns=["season", "gameweek", "club_id", "opponent_id", "players", "miss", "xg_for_gap",
                                     "xg_against_gap", "xg_gap"])
    g = r.groupby(["season", "gameweek", "club_id"], sort=True)
    out = g.agg(opponent_id=("opponent_id", "first"), players=("player_id", "size"), miss=("miss", "sum"),
                goals_pred=("goals_pred", "first"), conceded_pred=("conceded_pred", "first")).reset_index()
    scale = np.array([scales.get((s, int(w)), np.nan) for s, w in zip(out["season"], out["gameweek"])])
    real_for = np.array([team_xg.get(s, pd.Series(dtype=float)).get((int(c), int(w)), np.nan)
                         for s, c, w in zip(out["season"], out["club_id"], out["gameweek"])])
    real_against = np.array([team_xg.get(s, pd.Series(dtype=float)).get((int(c), int(w)), np.nan)
                             for s, c, w in zip(out["season"], out["opponent_id"], out["gameweek"])])
    out["xg_for_gap"] = real_for - out["goals_pred"].to_numpy(float) / scale
    out["xg_against_gap"] = real_against - out["conceded_pred"].to_numpy(float) / scale
    out["xg_gap"] = out["xg_for_gap"] - out["xg_against_gap"]
    return out.drop(columns=["goals_pred", "conceded_pred"])


# ---------- what one deadline knew ----------

@dataclass
class Context:
    """What was known at one deadline of one season (as_of = the deadline)."""
    season: str
    gameweek: int
    deadline: pd.Timestamp
    src: object | None  # step 4.4's read at the deadline
    goal_scale: float = 1.0
    players: pd.DataFrame | None = None  # this season: the newest list at the deadline, one row per player
    orders: pd.DataFrame | None = None  # player_id, club_id, the three orders, flagged
    orders_hindsight: bool = False
    names: dict = field(default_factory=dict)  # team_id -> club name (step 4.4's names)
    tables: dict = field(default_factory=dict)  # step 4.4's tables, made when a rule asks


def flagged_out(players: pd.DataFrame) -> pd.Series:
    """FPL's chance of playing next round is 0%, or empty with status i, s, u or n (step 3b's 0% rule)."""
    if players is None or players.empty:
        return pd.Series(dtype=bool)
    chance = pd.to_numeric(players["chance_next"].astype("object"), errors="coerce").astype(float)
    status = players["status"].astype("object").fillna("")
    out = (chance == 0) | (chance.isna() & status.isin(sorted(flags.ZERO_WITHOUT_CHANCE)))
    return out.astype(bool)


def list_at(lists: pd.DataFrame, as_of) -> pd.DataFrame:
    """The newest row per player saved at as_of (empty with none)."""
    at = lists[lists["saved_at"] <= as_of] if as_of is not None else lists
    at = at.dropna(subset=["player_id"]).sort_values("saved_at", kind="stable")
    return at.drop_duplicates("player_id", keep="last").astype({"player_id": "int64"}).reset_index(drop=True)


def orders_this_season(lists: pd.DataFrame, deadline, as_of=None) -> tuple[pd.DataFrame | None, bool]:
    """This season's set-piece orders at the deadline: the newest list at the deadline that has orders, with each
    player's club and flag from that list. With none: the oldest list with orders saved at as_of (with hindsight; no
    flags, since that list's flags are of a later day). (None, False) with no list with orders at all."""
    has = lists.dropna(subset=["player_id"])
    has = has[has[list(ORDER_COLUMNS)].notna().any(axis=1)]
    before = has[has["saved_at"] <= deadline]
    if len(before):
        when = before["saved_at"].max()
        lst = lists[lists["saved_at"] == when].dropna(subset=["player_id"]).drop_duplicates("player_id", keep="last")
        hindsight = False
    else:
        later = has if as_of is None else has[has["saved_at"] <= as_of]
        if later.empty:
            return None, False
        when = later["saved_at"].min()
        lst = lists[lists["saved_at"] == when].dropna(subset=["player_id"]).drop_duplicates("player_id", keep="last")
        hindsight = True
    out = pd.DataFrame({"player_id": lst["player_id"].astype("int64").to_numpy(),
                        "club_id": pd.to_numeric(lst["team_id"], errors="coerce").to_numpy(float),
                        **{c: pd.to_numeric(lst[c], errors="coerce").to_numpy(float) for c in ORDER_COLUMNS}})
    out["flagged"] = False if hindsight else flagged_out(lst).to_numpy(bool)
    return out, hindsight


def orders_past(season: str, data_dir: Path) -> pd.DataFrame | None:
    """A past season's set-piece orders: step 2b's saved players file (FPL's list at the season's end), with
    hindsight. No flags in past seasons: nobody is flagged out."""
    path = Path(data_dir) / "past" / season / "players_raw.csv.gz"
    if not path.exists():
        return None
    raw = pd.read_csv(path, usecols=lambda c: c in {"id", "team", *ORDER_COLUMNS})
    if not set(ORDER_COLUMNS) <= set(raw.columns):
        return None
    out = pd.DataFrame({"player_id": pd.to_numeric(raw["id"]).astype("int64"),
                        "club_id": pd.to_numeric(raw["team"], errors="coerce").astype(float),
                        **{c: pd.to_numeric(raw[c], errors="coerce").astype(float) for c in ORDER_COLUMNS}})
    out["flagged"] = False
    return out


def takers(orders: pd.DataFrame | None, columns) -> set[tuple[int, int]]:
    """(player_id, club_id) of each club's first taker in any of the order columns: the lowest order among the players
    who are not flagged out (two with the same order: both)."""
    out: set[tuple[int, int]] = set()
    if orders is None or orders.empty:
        return out
    ok = orders[~orders["flagged"].astype(bool) & orders["club_id"].notna()]
    for col in columns:
        o = ok.dropna(subset=[col])
        if o.empty:
            continue
        first = o.groupby("club_id")[col].transform("min")
        out |= {(int(p), int(c)) for p, c in zip(o.loc[o[col] == first, "player_id"], o.loc[o[col] == first, "club_id"])}
    return out


def goal_scale(tables: dict, as_of) -> float:
    """Step 3a's goal scale at as_of (goals / xG in the known matches, shrunk toward 1). 1.0 before the first match."""
    try:
        return float(team_model.fit(tables, as_of).goal_scale)
    except ValueError:  # no finished match yet: (0 + prior) / (0 + prior)
        return 1.0


# ---------- the group rules: each reads what its deadline knew ----------

def known_src(ctx: Context):
    """Step 4.4's read at the deadline, with a second guard: only rows that kicked off before the deadline.
    Step 4.4's read already cuts at as_of (step 2's rule), so on real data the guard removes nothing (the check's
    look-ahead line). It makes each group's no-look-ahead test work on hand-made rows."""
    if ctx.src is None:
        return None
    if "_src" not in ctx.tables:
        rows = ctx.src.rows
        late = (rows["kickoff_time"] >= ctx.deadline).fillna(False).to_numpy(bool) if len(rows) else np.zeros(0, bool)
        ctx.tables["_src"] = ctx.src if not late.any() else \
            dataclasses.replace(ctx.src, rows=rows[~late].reset_index(drop=True), cache={})
    return ctx.tables["_src"]


def _table(ctx: Context, name: str) -> pd.DataFrame:
    if name not in ctx.tables:
        fn = {"early_subs": stats.early_subs, "player_trends": stats.player_trends, "with_without": stats.with_without,
              "club_defence_factor": stats.club_defence_factor, "match_stats": stats.match_stats}[name]
        ctx.tables[name] = fn(src=known_src(ctx))
    return ctx.tables[name]


def rule_a6(ctx: Context, g: pd.DataFrame) -> dict:
    """A6: the win chance 70%+ and the early-substitution share (won by 2+) in the top 10% of players at the deadline."""
    es = _table(ctx, "early_subs").dropna(subset=["early_off_share_won_by_2"])
    if es.empty:
        return {}
    cut = es["early_off_share_won_by_2"].quantile(1 - SHARE_TOP)
    often = set(es.loc[es["early_off_share_won_by_2"] >= cut, "player_id"].astype(int))
    hit = g[(g["win_chance"] >= WIN_CHANCE) & g["player_id"].isin(often)]
    return {NONE: set(hit["player_id"].astype(int))}


def rule_a7(ctx: Context, g: pd.DataFrame) -> dict:
    """A7: his yellow cards before the match (step 4.4's rows at the deadline): 4 in GW1 to GW19, 9 in GW20 to GW32."""
    need = next((n for last, n in YELLOW_WINDOWS if ctx.gameweek <= last), None)
    if need is None or ctx.src is None:
        return {}
    y = known_src(ctx).rows.groupby("player_id")["yellow_cards"].sum(min_count=1)
    return {NONE: set(y[y == need].index.astype(int)) & set(g["player_id"].astype(int))}


def rule_b6(ctx: Context, g: pd.DataFrame) -> dict:
    """B6: the threat or creativity ratio (last 5 / season, step 4.4) 1.5+ (top) or 0.67 or less (bottom)."""
    t = _table(ctx, "player_trends")
    if t.empty:
        return {}
    up = (t["threat_ratio"] >= TREND_UP) | (t["creativity_ratio"] >= TREND_UP)
    down = (t["threat_ratio"] <= TREND_DOWN) | (t["creativity_ratio"] <= TREND_DOWN)
    return {TOP: set(t.loc[up, "player_id"].astype(int)), BOTTOM: set(t.loc[down, "player_id"].astype(int))}


def teammate_minutes_ok(rows: pd.DataFrame, player: int, teammate: int, club: str) -> bool:
    """Edge case B8: every match he played at his current club without the teammate (0 minutes or not at the club)
    has 30+ minutes, and there are 3 or more of them."""
    x = rows[(rows["n_fixtures"] == 1) & rows["fixture_id"].notna() & (rows["club"] == club)]
    mine = x[(x["player_id"] == player) & (x["minutes"] > 0) & (x["current_club"] == club)]
    theirs = set(x.loc[(x["player_id"] == teammate) & (x["minutes"] > 0), "fixture_id"].astype(int))
    without = mine[~mine["fixture_id"].astype(int).isin(theirs)]
    return len(without) >= TEAMMATE_MATCHES and bool((without["minutes"] >= TEAMMATE_MINUTES).all())


def rule_b3(ctx: Context, g: pd.DataFrame) -> dict:
    """B3: a key teammate is flagged out at the deadline (this season's lists); his shift (xG share + xA share without
    the teammate, step 4.4) with 3+ matches without and 30+ minutes in each. Top: the shift is above 0; bottom: below."""
    if ctx.players is None or ctx.players.empty or ctx.src is None:
        return {}
    out_ids = set(ctx.players.loc[flagged_out(ctx.players).to_numpy(bool), "player_id"].astype(int))
    src = known_src(ctx)
    keys = stat_tables.key_teammates(src.rows)
    key_out = {t for ts in keys.values() for t in ts} & out_ids
    if not key_out:
        return {}
    ww = _table(ctx, "with_without")
    ww = ww[ww["teammate_id"].isin(key_out) & (ww["matches_without"] >= TEAMMATE_MATCHES)]
    ww = ww[ww["player_id"].isin(set(g["player_id"].astype(int)))]
    shift: dict[int, float] = {}
    for r in ww.itertuples(index=False):
        if teammate_minutes_ok(src.rows, int(r.player_id), int(r.teammate_id), str(r.club)):
            value = np.nansum([r.shift_xg, r.shift_xa])
            shift[int(r.player_id)] = shift.get(int(r.player_id), 0.0) + float(value)
    return {TOP: {p for p, s in shift.items() if s > 0}, BOTTOM: {p for p, s in shift.items() if s < 0}}


def rule_c2(ctx: Context, g: pd.DataFrame) -> dict:
    """C2: outfield players whose opponent is in the top 5 or the bottom 5 of step 4.4's club defence factor."""
    f = _table(ctx, "club_defence_factor").dropna(subset=["defensive_actions_forced_factor"])
    if len(f) < 2 * CLUBS_AT_END:
        return {}
    f = f.sort_values(["defensive_actions_forced_factor", "club"], ascending=[False, True])
    most, least = set(f["club"].head(CLUBS_AT_END)), set(f["club"].tail(CLUBS_AT_END))
    x = g[g["position"].isin(["DEF", "MID", "FWD"]) & g["opponent_id"].notna()]
    opp = x["opponent_id"].astype(int).map(ctx.names)
    return {TOP: set(x.loc[opp.isin(most).to_numpy(), "player_id"].astype(int)),
            BOTTOM: set(x.loc[opp.isin(least).to_numpy(), "player_id"].astype(int))}


def deserved_scaled(ctx: Context) -> pd.DataFrame:
    """Step 4.4's deserved points at the deadline, with xG and xG conceded times step 3a's goal scale (the review of
    #92): player_id, kickoff_time, gameweek, minutes, deserved, real (both without bonus). Single matches only."""
    if "deserved" in ctx.tables:
        return ctx.tables["deserved"]
    src = known_src(ctx)
    stats.match_stats(src=src)  # makes and keeps FPL's scoring rules at the deadline
    rules = src.cache.get("scoring")
    rows = src.rows.copy()
    rows["xg"] = rows["xg"] * ctx.goal_scale
    rows["xgc"] = rows["xgc"] * ctx.goal_scale
    d = stat_rules.deserved(rows, rules, stat_rules.assists_per_xa(src.rows))
    out = pd.DataFrame({"player_id": rows["player_id"], "gameweek": rows["gameweek"], "kickoff_time": rows["kickoff_time"],
                        "minutes": rows["minutes"], "n_fixtures": rows["n_fixtures"],
                        "deserved": d["deserved_points"], "real": d["real_points_no_bonus"]})
    out = out[(out["n_fixtures"] == 1) & (out["minutes"] > 0) & out["deserved"].notna() & out["real"].notna()]
    ctx.tables["deserved"] = out
    return out


def rule_b7(ctx: Context, g: pd.DataFrame) -> dict:
    """B7: deserved minus real over his last 6 matches; the top and the bottom 10% of the players with 6."""
    if ctx.src is None:
        return {}
    d = deserved_scaled(ctx).sort_values(["player_id", "kickoff_time", "gameweek"], kind="stable")
    last = d.groupby("player_id").tail(DESERVED_MATCHES)
    n = last.groupby("player_id").size()
    gap = (last["deserved"] - last["real"]).groupby(last["player_id"]).sum()[n == DESERVED_MATCHES]
    if gap.empty:
        return {}
    hi, lo = gap.quantile(1 - SHARE_TOP), gap.quantile(SHARE_TOP)
    return {TOP: set(gap[gap >= hi].index.astype(int)), BOTTOM: set(gap[gap <= lo].index.astype(int))}


def chance_of_returns(g: pd.DataFrame) -> np.ndarray:
    """D1: the model's chance of a goal or an assist (Poisson on the expected goals and assists of his row), or of a
    keeper's or defender's clean sheet: 1 - (1 - p) x (1 - clean sheet)."""
    pos = g["position"].astype("object")
    goal = np.array([scoring.RULES["goals_scored"].get(p, np.nan) for p in pos], dtype=float)
    cs_pts = np.array([scoring.RULES["clean_sheets"].get(p, 0) if p in ("GK", "DEF") else 0 for p in pos], dtype=float)
    lam = g["pts_goals"].to_numpy(float) / goal + g["pts_assists"].to_numpy(float) / scoring.RULES["assists"]
    p_gi = 1 - np.exp(-np.clip(np.nan_to_num(lam), 0, None))
    p_cs = np.where(cs_pts > 0, g["pts_clean_sheet"].to_numpy(float) / np.where(cs_pts > 0, cs_pts, 1), 0.0)
    return 1 - (1 - p_gi) * (1 - np.clip(np.nan_to_num(p_cs), 0, 1))


def rule_d1(ctx: Context, g: pd.DataFrame) -> dict:
    """D1: the top 10% of the gameweek's rows by chance_of_returns (the row's own projection)."""
    x = g[g["n_fixtures"] == 1]
    if x.empty:
        return {}
    c = pd.Series(chance_of_returns(x), index=x.index)
    return {NONE: set(x.loc[c >= c.quantile(1 - SHARE_TOP), "player_id"].astype(int))}


def club_trend(history: pd.DataFrame, gameweek: int) -> dict:
    """B9 at a deadline: per club, its last 6 single matches before the gameweek (all 6 needed). Rising: the mean
    miss and the mean xG gap both above 0; falling: both below 0. {TOP: clubs, BOTTOM: clubs}."""
    h = history[history["gameweek"] < gameweek].sort_values(["club_id", "gameweek"])
    last = h.groupby("club_id").tail(CLUB_MATCHES)
    n = last.groupby("club_id").size()
    m = last.groupby("club_id")[["miss", "xg_gap"]].mean()[n == CLUB_MATCHES]
    rising = m[(m["miss"] > 0) & (m["xg_gap"] > 0)].index
    falling = m[(m["miss"] < 0) & (m["xg_gap"] < 0)].index
    return {TOP: {int(c) for c in rising}, BOTTOM: {int(c) for c in falling}}


def first_keepers(g: pd.DataFrame) -> set[int]:
    """K5: each club's first keeper in the gameweek's rows: the highest chance to play (a tie: the lower player ID)."""
    k = g[(g["position"] == "GK") & g["club_id"].notna()]
    k = k.assign(play=1 - k["p_0"].astype(float))
    k = k.sort_values(["club_id", "play", "player_id"], ascending=[True, False, True])
    return set(k.drop_duplicates("club_id")["player_id"].astype(int))


def row_rules(g: pd.DataFrame) -> dict:
    """The groups that read only the gameweek's own rows (each a projection made at its deadline):
    D1, K1 to K5. {group_id: {end: player IDs}}."""
    p60 = g["p_60_89"].astype(float) + g["p_90"].astype(float)
    first = first_keepers(g[g["n_fixtures"] == 1])
    gk = g[(g["position"] == "GK") & (g["n_fixtures"] == 1) & g["club_id"].notna()]
    return {
        "D1": rule_d1(None, g),
        "K1": {NONE: set(g.loc[g["projected"] >= TOP_END_POINTS, "player_id"].astype(int))},
        "K2": {NONE: set(g.loc[(g["position"] == "FWD") & (g["confidence"] == confidence.MEDIUM), "player_id"].astype(int))},
        "K3": {NONE: set(g.loc[(p60 >= MINUTES_BAND[0]) & (p60 < MINUTES_BAND[1]), "player_id"].astype(int))},
        "K4": {NONE: set(g.loc[(g["position"] == "DEF") & (g["confidence"] == confidence.LOW), "player_id"].astype(int))},
        "K5": {NONE: set(gk["player_id"].astype(int)) - first},
    }


def members(ctx: Context | None, g: pd.DataFrame, history: pd.DataFrame | None, orders_past_season=None) -> list[dict]:
    """Every group's members in one gameweek's rows g (one season, one record or both): dicts with player_id,
    group_id, end, hindsight. ctx: what the deadline knew (None: only the groups that read the rows).
    history: the club-match table of the season (B9 uses the matches before this gameweek)."""
    out = []

    def add(gid: str, found: dict, hindsight: bool = False, by_club=None):
        for end, ids in found.items():
            for pid in sorted(ids):
                out.append({"player_id": int(pid), "group_id": gid, "end": end, "hindsight": hindsight})

    for gid, found in row_rules(g).items():
        add(gid, found)
    if history is not None and len(history):
        clubs = club_trend(history, int(g["gameweek"].iloc[0]))
        single = g[g["n_fixtures"] == 1]
        add("B9", {end: set(single.loc[single["club_id"].isin(list(cs)), "player_id"].astype(int))
                   for end, cs in clubs.items()})
    if ctx is None:
        return out
    # B4 and B5: the takers at the row's club.
    orders, hindsight = (ctx.orders, ctx.orders_hindsight)
    pairs = set(zip(g["player_id"].astype(int), g["club_id"].fillna(-1).astype(int)))
    for gid, cols in (("B4", ("penalties_order",)),
                      ("B5", ("corners_and_indirect_freekicks_order", "direct_freekicks_order"))):
        t = takers(orders, cols) & pairs
        add(gid, {NONE: {p for p, _ in t}}, hindsight)
    if ctx.src is not None:
        add("A6", rule_a6(ctx, g))
        add("A7", rule_a7(ctx, g))
        add("B6", rule_b6(ctx, g))
        add("B3", rule_b3(ctx, g))
        add("C2", rule_c2(ctx, g))
        add("B7", rule_b7(ctx, g))
    return out


# ---------- reading it all ----------

def read(as_of=None, data_dir: Path = DATA_DIR, variants_file: Path | None = None, bar_file: Path | None = None,
         bt: pd.DataFrame | None = None, seasons: list[str] | None = None, live=None) -> Inputs:
    """The inputs of the list at as_of (None = now). bt: step 3d's back-test rows, if already made (about 1 minute).
    seasons: only these seasons (the check's look-ahead test). live: step 4's live record, if already made."""
    from src.fpl import record
    t0 = time.perf_counter()
    data_dir = Path(data_dir)
    as_of = _ts(as_of)
    secs = {}
    this = _rows.season_name(load.gameweeks(data_dir=data_dir))
    main = _main(variants_file)
    if bt is None:
        from src.fpl.model.points import backtest
        bt = backtest.backtest(data_dir)
    secs["back-test"] = time.perf_counter() - t0
    t = time.perf_counter()
    if live is None:
        live = record.live_record(data_dir, variants_file, bar_file)
    rows, notes = record_rows(bt, live.rows, main, this, data_dir)
    if seasons is not None:
        rows = rows[rows["season"].isin(seasons)].reset_index(drop=True)
    known = {s: _known(s, this, as_of, data_dir) for s in sorted(set(rows["season"]))} if len(rows) else {}
    if as_of is not None and len(rows):
        keep = np.array([g in known[s] for s, g in zip(rows["season"], rows["gameweek"])], dtype=bool)
        notes["after_as_of"] = int((~keep).sum())
        rows = rows[keep].reset_index(drop=True)
        rows["top20"] = top20(rows)
    saved = list(past.saved_seasons(data_dir))
    past_seasons = sorted((set(saved) | set(rows["season"]) if len(rows) else set(saved)) - {this})
    secs["record"] = time.perf_counter() - t
    inputs = Inputs(as_of=as_of, data_dir=data_dir, this_season=this, past_seasons=past_seasons, rows=rows, live=live,
                    bar=live.bar if live is not None else None, notes=notes, seconds=secs)
    _read_deadlines(inputs)
    return inputs


def _read_deadlines(inputs: Inputs) -> None:
    """Each deadline's context (step 4.4's read, the goal scale, this season's list and orders) and the club-match
    table. Fills inputs.contexts and inputs.club_matches."""
    t = time.perf_counter()
    rows, this, data_dir = inputs.rows, inputs.this_season, inputs.data_dir
    scales, team_xg = {}, {}
    lists = load.players(inputs.as_of, data_dir) if this in set(rows["season"]) else None
    for season in sorted(set(rows["season"])):
        is_this = season == this
        tb_season = team_backtest.this_season(data_dir) if is_this else team_backtest.past_season(season, data_dir)
        team_xg[season] = _team_xg(season, this, data_dir)
        names = _team_names(season, this, data_dir)
        orders_p = None if is_this else orders_past(season, data_dir)
        for gw in sorted(set(rows.loc[rows["season"] == season, "gameweek"].astype(int))):
            d = deadline_of(season, gw, this, data_dir)
            scales[(season, gw)] = goal_scale(tb_season.tables_at(d), d)
            src = stats.read(d, None if is_this else season, data_dir)
            ctx = Context(season=season, gameweek=gw, deadline=d, src=src, goal_scale=scales[(season, gw)], names=names)
            if is_this:
                ctx.players = list_at(lists, d) if lists is not None and len(lists) else None
                ctx.orders, ctx.orders_hindsight = orders_this_season(lists, d, inputs.as_of) \
                    if lists is not None and len(lists) else (None, False)
            else:
                ctx.orders, ctx.orders_hindsight = orders_p, orders_p is not None
            inputs.contexts[(season, gw)] = ctx
    inputs.seconds["each deadline"] = time.perf_counter() - t  # not the folder: it reads step 2's tables
    inputs.club_matches = club_match_table(rows, team_xg, scales)
    inputs.cache["scales"] = scales


def _inputs(as_of, data_dir, inputs) -> Inputs:
    return inputs if inputs is not None else read(as_of, data_dir)


# ---------- 2. the groups ----------

def groups(as_of=None, data_dir: Path = DATA_DIR, inputs: Inputs | None = None) -> pd.DataFrame:
    """One row per player-match and group: season, gameweek, player_id, record, group_id, end, hindsight.
    A group in SINGLE_MATCH keeps single-match rows only (inputs.notes["left_out"] counts the rest per group)."""
    inputs = _inputs(as_of, data_dir, inputs)
    if "groups" in inputs.cache:
        return inputs.cache["groups"].copy()
    t = time.perf_counter()
    rows = inputs.rows
    out = []
    for (season, gw), g in rows.groupby(["season", "gameweek"], sort=True):
        history = inputs.club_matches[inputs.club_matches["season"] == season] \
            if inputs.club_matches is not None else None
        found = members(inputs.contexts.get((season, int(gw))), g, history)
        if not found:
            continue
        f = pd.DataFrame(found).assign(season=season, gameweek=int(gw))
        f = f.merge(g[["player_id", "record", "n_fixtures"]], on="player_id", how="inner")
        out.append(f)
    cols = list(GROUP_COLUMNS)
    if not out:
        res = pd.DataFrame({c: pd.Series(dtype=t_) for c, t_ in GROUP_COLUMNS.items()})
    else:
        res = pd.concat(out, ignore_index=True)
        single = res["group_id"].isin(SINGLE_MATCH)
        left = res[single & (res["n_fixtures"] != 1)]
        inputs.notes["left_out"] = left.groupby("group_id").size().to_dict()
        res = res[~(single & (res["n_fixtures"] != 1))]
        res = res[cols].drop_duplicates().astype(GROUP_COLUMNS)
        res = res.sort_values(["group_id", "end", "season", "gameweek", "player_id"]).reset_index(drop=True)
    inputs.cache["groups"] = res
    inputs.seconds["groups"] = time.perf_counter() - t
    return res.copy()


# ---------- 3. the test ----------

def clustered_se(values, clusters) -> tuple[float, int]:
    """The standard error of the mean, clustered (here: by player and season), and the number of clusters.
    var = G / (G - 1) x sum over clusters of (sum of residuals)^2 / n^2. NaN with fewer than 2 clusters."""
    v = np.asarray(values, dtype=float)
    n = len(v)
    if n == 0:
        return np.nan, 0
    u = v - v.mean()
    sums = pd.Series(u).groupby(pd.Series(list(clusters))).sum().to_numpy()
    g = len(sums)
    if g < 2:
        return np.nan, g
    return float(np.sqrt(g / (g - 1) * (sums ** 2).sum() / n ** 2)), g


def luck_chance(mean: float, se: float) -> float:
    """The chance of pure luck: two-sided, from the mean and its standard error (normal). NaN without a SE."""
    if se is None or not np.isfinite(se) or not np.isfinite(mean):
        return np.nan
    if se == 0:
        return 0.0 if mean != 0 else 1.0
    return float(math.erfc(abs(mean) / se / math.sqrt(2)))


def _rmse(x) -> float:
    x = np.asarray(x, dtype=float)
    return float(np.sqrt((x ** 2).mean())) if len(x) else np.nan


def verdict(matches: int, luck: float, mean: float, same_sign: int, this_matches: int, this_mean: float,
            hindsight: bool = False, clean_mean: float = np.nan, needs: str = "") -> str:
    """The verdict (chunk 3, fixed in the step file before the first run)."""
    if needs:
        return NEEDS_DATA
    if matches < MIN_MATCHES:
        return TOO_FEW
    ok = bool(np.isfinite(luck) and luck < LUCK_LIMIT and same_sign >= SAME_SIGN_SEASONS)
    if ok and this_matches >= MIN_THIS_SEASON and np.isfinite(this_mean) and np.sign(this_mean) == -np.sign(mean) != 0:
        ok = False
    if ok and hindsight:
        ok = bool(np.isfinite(clean_mean) and np.sign(clean_mean) == np.sign(mean) != 0)
    return WORTH if ok else NOT_SHOWN


def evaluate(rows: pd.DataFrame, member: pd.Series, part: str, this_season: str, past_seasons: list[str],
             hindsight: pd.Series | None = None, needs: str = "") -> dict:
    """Chunk 3's numbers for one group. rows: the misses (record, season, gameweek, player_id, miss, the part column,
    top20); member: True for the group's rows (same index); part: the column the idea acts on (PARTS).
    hindsight: True for the group's rows with hindsight."""
    out = {"matches": 0, "clusters": 0, "matches_per_season": 0.0, "mean_miss": np.nan, "se": np.nan,
           "luck_chance": np.nan, "mean_miss_total": np.nan, "se_total": np.nan, "luck_chance_total": np.nan,
           "past_seasons_same_sign": 0, **{season_column(s): np.nan for s in past_seasons},
           "this_season_backtest_mean": np.nan, "this_season_live_mean": np.nan, "this_season_matches": 0,
           "this_season_mean": np.nan, "points_per_season": np.nan, "rmse_gain_all": np.nan,
           "rmse_gain_group": np.nan, "top20_share": np.nan, "top20_mean_miss": np.nan, "hindsight": False}
    g = rows[member.to_numpy(bool)] if len(rows) else rows
    if needs or g.empty:
        out["verdict"] = verdict(0, np.nan, np.nan, 0, 0, np.nan, needs=needs)
        return out
    values = g[part].to_numpy(float)
    total = g["miss"].to_numpy(float)
    clusters = list(zip(g["season"], g["player_id"]))
    mean = float(values.mean())
    se, n_clusters = clustered_se(values, clusters)
    se_t, _ = clustered_se(total, clusters)
    seasons_with = sorted(set(g["season"]))
    gws = rows[rows["season"].isin(seasons_with)][["season", "gameweek"]].drop_duplicates()
    per_season = SEASON_GAMEWEEKS * len(g) / len(gws) if len(gws) else np.nan
    past_means = {s: float(g.loc[g["season"] == s, part].mean()) if (g["season"] == s).any() else np.nan
                  for s in past_seasons}
    same = sum(1 for v in past_means.values() if np.isfinite(v) and np.sign(v) == np.sign(mean) != 0)
    this = g[g["season"] == this_season]
    bt_this, live_this = this[this["record"] == BACKTEST], this[this["record"] == LIVE]
    mean_total = float(total.mean())
    e_all = rows["miss"].to_numpy(float)
    e_new = np.where(member.to_numpy(bool), e_all - mean_total, e_all)
    top = g[g["top20"].astype(bool)]
    top_all = rows[rows["season"].isin(seasons_with) & rows["top20"].astype(bool)]
    hs = bool(hindsight[member.to_numpy(bool)].any()) if hindsight is not None else False
    clean = this[~hindsight.loc[this.index].astype(bool)] if hindsight is not None and len(this) else this
    out.update({
        "matches": len(g), "clusters": n_clusters, "matches_per_season": per_season, "mean_miss": mean, "se": se,
        "luck_chance": luck_chance(mean, se), "mean_miss_total": mean_total, "se_total": se_t,
        "luck_chance_total": luck_chance(mean_total, se_t), "past_seasons_same_sign": same,
        **{season_column(s): v for s, v in past_means.items()},
        "this_season_backtest_mean": float(bt_this[part].mean()) if len(bt_this) else np.nan,
        "this_season_live_mean": float(live_this[part].mean()) if len(live_this) else np.nan,
        "this_season_matches": len(this), "points_per_season": mean * per_season,
        "rmse_gain_all": _rmse(e_all) - _rmse(e_new), "rmse_gain_group": _rmse(total) - _rmse(total - mean_total),
        "top20_share": len(top) / len(top_all) if len(top_all) else np.nan,
        "top20_mean_miss": float(top[part].mean()) if len(top) else np.nan, "hindsight": hs,
    })
    this_mean = float(this[part].mean()) if len(this) else np.nan
    clean_mean = float(clean[part].mean()) if len(clean) else np.nan
    out["this_season_mean"] = this_mean  # both records together: the sign the verdict reads (the screen's sign)
    out["verdict"] = verdict(len(g), out["luck_chance"], mean, same, len(this), this_mean, hs, clean_mean)
    return out


def part_column(idea: Idea) -> str:
    """The column of the idea's part: one part's gap, or "part" (the sum of two parts' gaps, made by add_parts)."""
    return PARTS[idea.part[0]] if len(idea.part) == 1 else "part_" + "_".join(idea.part)


def add_parts(rows: pd.DataFrame) -> pd.DataFrame:
    """The rows with one column per two-part idea: the sum of its parts' gaps."""
    out = rows
    for idea in IDEAS:
        if len(idea.part) > 1:
            col = part_column(idea)
            if col not in out:
                out = out.assign(**{col: sum(out[PARTS[p]].astype(float) for p in idea.part)})
    return out


def list_table(rows: pd.DataFrame, grp: pd.DataFrame, this_season: str, past_seasons: list[str]) -> pd.DataFrame:
    """The list (chunk 3): one row per idea and end with its numbers and verdict; worth a challenger first, then the
    gain on all rows, largest first; the ideas that need data last."""
    rows = add_parts(rows.reset_index(drop=True))
    key = pd.MultiIndex.from_arrays([rows["season"], rows["gameweek"].astype(int), rows["player_id"].astype(int)])
    out = []
    for idea in IDEAS:
        for end in idea.ends:
            sel = grp[(grp["group_id"] == idea.id) & (grp["end"] == end)] if len(grp) else grp
            gk = pd.MultiIndex.from_arrays([sel["season"], sel["gameweek"].astype(int), sel["player_id"].astype(int)]) \
                if len(sel) else pd.MultiIndex.from_arrays([[], [], []])
            member = pd.Series(key.isin(gk), index=rows.index)
            hs = pd.Series(False, index=rows.index)
            if len(sel) and sel["hindsight"].any():
                hk = pd.MultiIndex.from_arrays([sel.loc[sel["hindsight"], "season"],
                                                sel.loc[sel["hindsight"], "gameweek"].astype(int),
                                                sel.loc[sel["hindsight"], "player_id"].astype(int)])
                hs = pd.Series(key.isin(hk), index=rows.index)
            part = part_column(idea) if idea.part else "miss"
            e = evaluate(rows, member, part, this_season, past_seasons, hs, idea.needs)
            out.append({"id": idea.id, "idea": idea.names.get(end, idea.idea), "end": end, "rule": idea.rule,
                        "part": ", ".join(idea.part) if idea.part else "—", **e})
    t = pd.DataFrame(out)
    rank = {WORTH: 0, NOT_SHOWN: 1, TOO_FEW: 1, NEEDS_DATA: 2}
    t["_r"] = t["verdict"].map(rank)
    t["_g"] = -t["rmse_gain_all"].fillna(-np.inf)
    t = t.sort_values(["_r", "_g", "id", "end"], kind="stable").drop(columns=["_r", "_g"]).reset_index(drop=True)
    return t


def table(as_of=None, data_dir: Path = DATA_DIR, inputs: Inputs | None = None) -> pd.DataFrame:
    """The list: one row per idea and end. Columns: id, idea, end, rule, part, matches, clusters, matches_per_season,
    mean_miss, se, luck_chance (the idea's part), mean_miss_total, se_total, luck_chance_total, past_seasons_same_sign,
    one mean_miss_<season> per past season, this_season_backtest_mean, this_season_live_mean, this_season_matches,
    this_season_mean (both records: the sign the verdict reads), points_per_season, rmse_gain_all, rmse_gain_group,
    top20_share, top20_mean_miss, hindsight, verdict."""
    inputs = _inputs(as_of, data_dir, inputs)
    if "table" in inputs.cache:
        return inputs.cache["table"].copy()
    t = list_table(inputs.rows, groups(inputs=inputs), inputs.this_season, inputs.past_seasons)
    inputs.cache["table"] = t
    return t.copy()


# ---------- 4. clubs ----------

def club_rows(club_matches: pd.DataFrame, names: dict[int, str], season: str) -> pd.DataFrame:
    """One row per club of the season (names: team_id -> name; every club, also one with no match yet)."""
    cm = club_matches[club_matches["season"] == season] if len(club_matches) else club_matches
    out = []
    for team_id, name in sorted(names.items(), key=lambda kv: kv[1]):
        c = cm[cm["club_id"] == team_id].sort_values("gameweek") if len(cm) else cm
        last = c.tail(CLUB_MATCHES)
        out.append({"club": name, "matches": len(c),
                    "miss_per_match": c["miss"].mean() if len(c) else np.nan,
                    "xg_gap_per_match": c["xg_gap"].mean() if len(c) else np.nan,
                    "miss_last6": last["miss"].mean() if len(last) else np.nan,
                    "xg_gap_last6": last["xg_gap"].mean() if len(last) else np.nan,
                    "xg_for_gap_per_match": c["xg_for_gap"].mean() if len(c) else np.nan,
                    "xg_against_gap_per_match": c["xg_against_gap"].mean() if len(c) else np.nan})
    t = pd.DataFrame(out, columns=list(CLUB_COLUMNS))
    return t.astype(CLUB_COLUMNS).reset_index(drop=True)


def clubs(as_of=None, data_dir: Path = DATA_DIR, inputs: Inputs | None = None) -> pd.DataFrame:
    """Chunk 4: one row per club this season: club, matches, miss_per_match, xg_gap_per_match, miss_last6,
    xg_gap_last6 (and the xG gap for and against apart). Miss = real - projected points of its players in a match."""
    inputs = _inputs(as_of, data_dir, inputs)
    names = _team_names(inputs.this_season, inputs.this_season, inputs.data_dir)
    return club_rows(inputs.club_matches if inputs.club_matches is not None else pd.DataFrame(), names,
                     inputs.this_season)


# ---------- 5. the bar's lost gameweeks ----------

def losses_from(errors: pd.DataFrame, bar_status: pd.DataFrame, bar: dict | None, variant: str = "main",
                n: int = TOP_N) -> pd.DataFrame:
    """Chunk 5 from step 4's live errors and step 4.2's bar_status (one variant, the bar's season and gameweeks).
    Per failed gameweek: rule = the failed error rules' names: the n players where FPL's projection beat ours by the
    most (our absolute miss - FPL's), in step 4's pool (FPL's number where it counts); rule = a failed top-20 rule's
    name: our top 20 (step 4's sort) who scored LOW_SCORE or less, lowest first; rule = MISSING_RULE: one row, no
    player. Misses: real - projected."""
    if bar is None or bar_status is None or bar_status.empty:
        return pd.DataFrame({c: pd.Series(dtype=t) for c, t in LOSS_COLUMNS.items()})
    bs = bar_status[(bar_status["variant"] == variant) & (bar_status["season"] == bar["season"])
                    & bar_status["gameweek"].notna()]
    bs = bs[(bs["gameweek"] >= bar["first_gameweek"]) & (bs["gameweek"] <= bar["last_gameweek"])]
    failed = bs[(bs["result"] == scoreboard.FAIL) & (bs["rule"] != "gameweek")]
    out = []
    err = errors[(errors["variant"] == variant) & (errors["season"] == bar["season"])] if len(errors) else errors
    for gw, f in failed.groupby("gameweek", sort=True):
        gw = int(gw)
        e = err[err["gameweek"] == gw]
        pool, with_fpl = scoreboard.pool(e) if len(e) else (e, False)
        pool = pool.assign(our_miss=pool["actual"] - pool["projected"], fpl_miss=pool["actual"] - pool["fpl_projected"])
        error_rules = f[f["measure"].isin(["rmse", "mae"])]["rule"].tolist()
        if error_rules and with_fpl:
            p = pool.assign(gap=pool["our_miss"].abs() - pool["fpl_miss"].abs())
            p = p.sort_values(["gap", "player_id"], ascending=[False, True]).head(n)
            out += [{"gameweek": gw, "rule": "; ".join(error_rules), "player_id": r.player_id, "name": r.name,
                     "our_miss": r.our_miss, "fpl_miss": r.fpl_miss, "reason": r.reason, "projected": r.projected,
                     "fpl_projected": r.fpl_projected, "actual": r.actual} for r in p.itertuples(index=False)]
        for rule in f[f["measure"] == "top20"]["rule"]:
            top = scoreboard.ranked(pool, "projected").head(n)
            low = top[top["actual"] <= LOW_SCORE].sort_values(["actual", "player_id"])
            out += [{"gameweek": gw, "rule": rule, "player_id": r.player_id, "name": r.name, "our_miss": r.our_miss,
                     "fpl_miss": r.fpl_miss, "reason": r.reason, "projected": r.projected,
                     "fpl_projected": r.fpl_projected, "actual": r.actual} for r in low.itertuples(index=False)]
        if (f["rule"] == scoreboard.MISSING_RULE).any():
            out.append({"gameweek": gw, "rule": scoreboard.MISSING_RULE})
    t = pd.DataFrame(out, columns=list(LOSS_COLUMNS))
    for c, typ in LOSS_COLUMNS.items():
        t[c] = pd.to_numeric(t[c], errors="coerce").astype(typ) if typ in ("int64", "Int64", "float64") \
            else t[c].astype("object").where(t[c].notna(), None).astype(typ)
    return t.reset_index(drop=True)


def reason_counts(losses: pd.DataFrame) -> pd.DataFrame:
    """Per gameweek and rule: each reason's count, the largest first (the first place to look)."""
    x = losses.dropna(subset=["player_id"])
    if x.empty:
        return pd.DataFrame(columns=["gameweek", "rule", "reason", "label", "count"])
    c = x.groupby(["gameweek", "rule", "reason"]).size().rename("count").reset_index()
    c["label"] = c["reason"].map(metrics.REASONS).fillna(c["reason"])
    return c.sort_values(["gameweek", "rule", "count", "reason"], ascending=[True, True, False, True]).reset_index(
        drop=True)[["gameweek", "rule", "reason", "label", "count"]]


def bar_losses(as_of=None, data_dir: Path = DATA_DIR, inputs: Inputs | None = None) -> pd.DataFrame:
    """Chunk 5: one row per lost gameweek and player: gameweek, rule, player_id, name, our_miss, fpl_miss, reason
    (and projected, fpl_projected, actual). Empty: no gameweek lost so far."""
    inputs = _inputs(as_of, data_dir, inputs)
    live = inputs.live
    if live is None:
        return losses_from(pd.DataFrame(), pd.DataFrame(), None)
    bs = live.tables.get("bar_status", pd.DataFrame())
    if inputs.as_of is not None and len(bs):
        known = _known(inputs.this_season, inputs.this_season, inputs.as_of, inputs.data_dir)
        bs = bs[bs["gameweek"].isna() | bs["gameweek"].isin(sorted(known))]
    return losses_from(live.tables["errors"], bs, live.bar, live.main)


NO_LOSS = "No gameweek lost so far."


# ---------- the check ----------

def _p(x: float) -> str:
    if x is None or not np.isfinite(x):
        return "–"
    return "<0.0001" if x < 0.0001 else f"{x:.4f}"


def _f(x: float, d: int = 3) -> str:
    return "–" if x is None or not np.isfinite(x) else f"{x:+.{d}f}"


def look_ahead(inputs: Inputs, cut: tuple[str, int], data_dir: Path, bt: pd.DataFrame) -> tuple[int, int]:
    """The groups of one season's gameweeks before `cut` (season, gameweek): from the full data, and from a read at
    that gameweek's deadline (the loaders then hide every later match, as step 2 and step 2b do). Hindsight rows are
    left out (they come from a later list by design). Returns (rows compared, rows that differ)."""
    season, gw = cut
    d = deadline_of(season, gw, inputs.this_season, data_dir)
    early = read(d, data_dir, bt=bt, seasons=[season], live=inputs.live)
    a = groups(inputs=inputs)
    b = groups(inputs=early)
    a = a[(a["season"] == season) & (a["gameweek"] < gw) & ~a["hindsight"]]
    b = b[(b["season"] == season) & (b["gameweek"] < gw) & ~b["hindsight"]]
    keys = ["season", "gameweek", "player_id", "record", "group_id", "end"]
    m = a[keys].merge(b[keys], how="outer", indicator=True)
    return len(m), int((m["_merge"] != "both").sum())


def run_check(data_dir: Path = DATA_DIR) -> tuple[list[tuple[str, str]], dict]:
    """The check's lines (status, text) and its report."""
    from src.fpl.model.points import backtest
    t0 = time.perf_counter()
    res: list[tuple[str, str]] = []
    bt = backtest.backtest(data_dir)
    bt_seconds = time.perf_counter() - t0
    inputs = read(None, data_dir, bt=bt)
    inputs.seconds["back-test"] = bt_seconds
    rows, notes = inputs.rows, inputs.notes
    grp = groups(inputs=inputs)
    tab = table(inputs=inputs)
    cl = clubs(inputs=inputs)
    losses = bar_losses(inputs=inputs)
    rep = {"inputs": inputs, "groups": grp, "table": tab, "clubs": cl, "losses": losses}
    # Rows
    by = rows.groupby(["record", "season"]).size()
    res.append(("INFO", "Rows: " + "; ".join(f"{r} {s} {n:,}" for (r, s), n in by.items())
                + f". Left out: {notes.get('double', 0)} double-gameweek rows in the one-match groups, "
                f"{notes.get('no_club', 0)} rows with no club. 2022-23 has no rows: step 3d's back-test starts at "
                "2023-24 (2022-23 gives history only)."))
    left = notes.get("left_out", {})
    if left:
        res.append(("INFO", "One-match groups: rows left out (double gameweeks): "
                    + ", ".join(f"{k} {v}" for k, v in sorted(left.items())) + "."))
    # Groups
    ids = [(i.id, e) for i in IDEAS for e in i.ends if not i.needs]
    have = {(g, e) for g, e in zip(grp["group_id"], grp["end"])}
    missing = [f"{g} {e}" for g, e in ids if (g, e) not in have]
    res.append(("OK" if not missing else "INFO", f"Groups: {len(ids) - len(missing)} of {len(ids)} groups with data "
                f"have rows" + (f"; none: {', '.join(missing)}" if missing else "") + "."))
    hs = grp[grp["hindsight"]]
    res.append(("INFO", f"Hindsight rows (set-piece orders from a later list): {len(hs):,}, in "
                + ", ".join(f"{g} {s}" for (g, s) in sorted(set(zip(hs["group_id"], hs["season"])))) + "."))
    # The list
    every = all(v in VERDICTS for v in tab["verdict"]) and len(tab) == sum(len(i.ends) for i in IDEAS)
    res.append(("OK" if every else "PROBLEM", f"The list: {len(tab)} rows, each with a verdict: "
                + ", ".join(f"{(tab['verdict'] == v).sum()} {v}" for v in VERDICTS) + "."))
    # Clubs
    res.append(("OK" if len(cl) == 20 else "PROBLEM", f"Clubs: {len(cl)} clubs this season."))
    # The bar
    res.append(("INFO", NO_LOSS if losses.empty else
                f"The bar: lost gameweeks {', '.join(f'GW{g}' for g in sorted(set(losses['gameweek'])))}."))
    # Look-ahead
    t = time.perf_counter()
    cuts = []
    this_gws = sorted(set(rows.loc[rows["season"] == inputs.this_season, "gameweek"].astype(int)))
    if len(this_gws) >= 2:
        cuts.append((inputs.this_season, this_gws[-1]))
    if "2025-26" in set(rows["season"]):
        cuts.append(("2025-26", 20))
    for cut in cuts:
        n, differ = look_ahead(inputs, cut, data_dir, bt)
        res.append(("OK" if differ == 0 else "PROBLEM", f"Look-ahead: {cut[0]} GW1 to GW{cut[1] - 1}: the groups from "
                    f"the full data and from a read at the GW{cut[1]} deadline: {differ} of {n:,} rows differ."))
    inputs.seconds["look-ahead"] = time.perf_counter() - t
    total = time.perf_counter() - t0
    rep["seconds"] = total
    res.append(("OK" if total < 300 else "PROBLEM", f"Run time: {total:.0f} s (limit 300 s): "
                + ", ".join(f"{k} {v:.0f} s" for k, v in inputs.seconds.items()) + "."))
    return res, rep


def _print(rep: dict) -> None:
    inputs, grp, tab, cl, losses = rep["inputs"], rep["groups"], rep["table"], rep["clubs"], rep["losses"]
    print("Step 4.3 check: what explains the misses\n")
    print(f"  {scoreboard.IN_SAMPLE}")
    print(f"  {R4_LINE}\n")
    print("Groups (matches per season; h = with hindsight)")
    seasons = sorted(set(inputs.rows["season"]))
    print("  " + "group".ljust(12) + "".join(s.rjust(9) for s in seasons))
    for idea in IDEAS:
        for end in idea.ends:
            if idea.needs:
                continue
            g = grp[(grp["group_id"] == idea.id) & (grp["end"] == end)]
            cells = []
            for s in seasons:
                x = g[g["season"] == s]
                cells.append((f"{len(x):,}" + ("h" if x["hindsight"].any() else "")).rjust(9))
            print("  " + f"{idea.id} {end if end != NONE else ''}".ljust(12) + "".join(cells))
    print("\nThe list (verdict on the idea's part; miss = real - projected, points per match)")
    for r in tab.itertuples(index=False):
        print(f"  {r.id:3} {r.idea[:44]:44} {r.verdict:18} matches {r.matches:>6,} mean {_f(r.mean_miss)} "
              f"luck {_p(r.luck_chance)} same sign {r.past_seasons_same_sign} gain {_f(r.rmse_gain_all, 4)}")
    print("\nThe top 5")
    past_cols = [season_column(s) for s in inputs.past_seasons]
    for r in tab.head(5).to_dict("records"):
        seasons_txt = ", ".join(f"{c[10:].replace('_', '-')} {_f(r[c])}" for c in past_cols)
        print(f"  {r['id']} {r['idea']}: {r['verdict']}. Part: {r['part']}. {r['matches']:,} matches "
              f"({r['matches_per_season']:.0f} a season, {r['clusters']:,} player-seasons). Mean miss {_f(r['mean_miss'])} "
              f"± {r['se']:.3f} (total {_f(r['mean_miss_total'])}), luck {_p(r['luck_chance'])}. "
              f"Seasons: {seasons_txt}; this season back-test {_f(r['this_season_backtest_mean'])}, live "
              f"{_f(r['this_season_live_mean'])} ({r['this_season_matches']} matches). Points a season "
              f"{_f(r['points_per_season'], 1)}. Gain in typical error: all {_f(r['rmse_gain_all'], 4)}, group "
              f"{_f(r['rmse_gain_group'], 4)}. Top 20: share {r['top20_share']:.1%}, mean miss "
              f"{_f(r['top20_mean_miss'])}." + (" With hindsight." if r["hindsight"] else ""))
    print("\nClubs this season (miss and xG gap per match; + = better than expected)")
    for r in cl.itertuples(index=False):
        print(f"  {r.club:20} {r.matches:>3} matches  miss {_f(r.miss_per_match, 2)}  xG gap {_f(r.xg_gap_per_match, 2)}"
              f"  last 6: miss {_f(r.miss_last6, 2)}, xG gap {_f(r.xg_gap_last6, 2)}")
    mu = cl[cl["club"] == "Man Utd"]
    if len(mu):
        r = mu.iloc[0]
        print(f"  Man Utd (the live case of 5 Dec 2026): {r['matches']} matches, miss {_f(r['miss_per_match'], 2)} a "
              f"match, xG gap {_f(r['xg_gap_per_match'], 2)}; last 6: miss {_f(r['miss_last6'], 2)}, xG gap "
              f"{_f(r['xg_gap_last6'], 2)}.")
    print("\nThe bar")
    if losses.empty:
        print(f"  {NO_LOSS}")
    else:
        for (gw, rule), g in losses.groupby(["gameweek", "rule"]):
            print(f"  GW{gw}, {rule}: {len(g)} players")
        for r in reason_counts(losses).itertuples(index=False):
            print(f"    GW{r.gameweek} {r.label}: {r.count}")
    print()


def main() -> int:
    from src.fpl import accepted
    results, rep = run_check()
    _print(rep)
    return accepted.finish(results, "src.fpl.record.drivers")


if __name__ == "__main__":
    sys.exit(main())
