"""Step 3a: team strength. Predicts each team's goals and clean-sheet chance in every future match.

Method (the step file is docs/steps/step-3a-teams.md):
1. Team xG per match. A club's xG in a gameweek = the sum of its players' xG (step 2's player_gameweeks).
   Each club in each finished gameweek gives one observation. In a double gameweek it covers both matches.
2. Ratings. A Poisson model of team xG. When club i plays club j:
       expected xG of i = exp(level + attack_i + defence_j + home / 2)   (i at home)
       expected xG of i = exp(level + attack_i + defence_j - home / 2)   (i away)
   - Ratings come from xG, not goals. xG is a more stable measure of how good a team is.
   - Time decay: a match counts 0.5 ** (age in days / HALF_LIFE_DAYS).
   - Shrinkage: each club starts with PRIOR_MATCHES matches of average play.
     So four games of luck do not give a club an extreme rating.
   - A club's xG against is in the model too: it is the xG for of each of its opponents.
3. Goals and clean sheets.
   - Expected goals = expected xG x GOAL_SCALE. GOAL_SCALE turns xG into goals: own goals are not in xG,
     and xG can be a little high or low in a season. It comes from goals ÷ xG in all known matches,
     shrunk toward 1 with SCALE_PRIOR_GOALS goals.
   - Clean-sheet chance = the chance that the opponent scores 0 goals, on a gamma-Poisson curve (step 3a.1):
     (1 + expected goals / GOALS_K) ** -GOALS_K. A small GOALS_K gives more 0-goal matches than plain Poisson.
     An infinite GOALS_K gives the plain Poisson chance, exp(-expected goals).
     GOALS_K comes from past seasons. They show no extra spread, so GOALS_K is infinite: plain Poisson.
   - Dixon-Coles moves chance between the 0-0, 1-0, 0-1 and 1-1 scores only. It does not change the chance of
     0 goals for one side, so it gives the same clean-sheet chance.
4. Season start (step 3a.1). With a Start (see start.py), each club's ratings are pulled toward its start
   ratings (last season's final ratings, moved part of the way to average) with the weight of START_MATCHES
   matches. This replaces the PRIOR_MATCHES matches of average play. The league level and the home advantage
   start at last season's values, with the weight of START_LEAGUE_MATCHES matches.
   So the model gives predictions before GW1, and early-season ratings are not all close to average.

No look-ahead: the tables come from step 2 with as_of. As a second guard, fit() uses only gameweeks that
are finished at as_of and matches that kicked off before as_of. A Start uses only finished past seasons.

A club-gameweek with no xG at all (2022/23 GW1 to GW15: FPL had no xG yet) is left out, not counted as 0 xG.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load
from src.fpl.model import clock

HALF_LIFE_DAYS = 120  # a match 120 days old counts half
PRIOR_MATCHES = 6  # each club starts with 6 matches of average play
SCALE_PRIOR_GOALS = 300  # goals ÷ xG starts at 1, with the weight of 300 goals (about one gameweek in ten)
MAX_ITERATIONS = 100

# Step 3a.1 settings. Chosen with back-tests on whole past seasons (2023/24 to 2025/26, 2,280 club-matches).
# The results are in docs/steps/step-3a.1-teams.md. `python -m src.fpl.model.teams.tune` repeats the test.
START_TO_AVERAGE = 0.0  # start ratings = last season's final ratings, moved this share of the way to average
START_MATCHES = 10  # the start ratings count as 10 matches (they replace PRIOR_MATCHES)
START_LEAGUE_MATCHES = 38  # the league level and home advantage start at last season's, with 38 matches of weight
GOALS_K = math.inf  # spread of the goals curve. Lower = more 0-goal matches. Infinite = plain Poisson.
#                     Past seasons give no extra spread (their goals vary a little less than Poisson), so: Poisson.

COLUMNS = {
    "team_ratings": {
        "team_id": "Int64", "as_of_gameweek": "Int64",
        "attack": "float64", "defence": "float64", "home_advantage": "float64",
    },
    "match_predictions": {
        "fixture_id": "Int64", "gameweek": "Int64", "home_team_id": "Int64", "away_team_id": "Int64",
        "home_goals_pred": "float64", "away_goals_pred": "float64",
        "home_cs_prob": "float64", "away_cs_prob": "float64",
    },
}


def _frame(table: str, rows) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=list(COLUMNS[table]))
    return df.astype(COLUMNS[table]).reset_index(drop=True)


def _as_of(as_of) -> pd.Timestamp:
    """as_of as a UTC time. None means now: the model clock (step 3e.1: the fixed clock during a save run)."""
    if as_of is None:
        return clock.now()
    ts = pd.Timestamp(as_of)
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


def as_of_gameweek(gameweeks: pd.DataFrame) -> int | None:
    """The gameweek that the ratings are made for: the first gameweek that is not finished.
    At the GW N deadline this is N, and the ratings use GW1 to GW N-1. None after the last gameweek."""
    open_gws = gameweeks.loc[~gameweeks["finished"].fillna(False), "gameweek"]
    return None if open_gws.empty else int(open_gws.min())


def match_sides(fixtures: pd.DataFrame) -> pd.DataFrame:
    """Two rows per match, one per club: fixture_id, gameweek, kickoff_time, team_id, opponent_id,
    home (1 or 0), goals_for, goals_against."""
    cols = ["fixture_id", "gameweek", "kickoff_time"]
    home = fixtures[cols].assign(
        team_id=fixtures["home_team_id"], opponent_id=fixtures["away_team_id"], home=1,
        goals_for=fixtures["home_goals"], goals_against=fixtures["away_goals"])
    away = fixtures[cols].assign(
        team_id=fixtures["away_team_id"], opponent_id=fixtures["home_team_id"], home=0,
        goals_for=fixtures["away_goals"], goals_against=fixtures["home_goals"])
    return pd.concat([home, away], ignore_index=True)


def team_gameweeks(tables: dict[str, pd.DataFrame], as_of) -> tuple[pd.DataFrame, pd.DataFrame, int, int]:
    """The data for the fit: what each club did in each finished gameweek.

    Returns (obs, sides, n_dropped, n_no_xg):
    - obs: one row per club per finished gameweek: team_id, gameweek, xg, n_matches, goals_for, kickoff_time.
    - sides: one row per club per match in obs, with obs_index linking it to its row in obs.
    - n_dropped: club-gameweeks left out because the player stats and the fixture list disagree
      on the number of matches (for example a match moved to another gameweek). Normally 0.
    - n_no_xg: club-gameweeks left out because no player of the club has an xG value
      (2022/23 GW1 to GW15: FPL had no xG yet). An empty sum is not 0 xG. 0 in 2026/27.
    """
    as_of = _as_of(as_of)
    gws, fx, pg = tables["gameweeks"], tables["fixtures"], tables["player_gameweeks"]
    finished_gws = set(gws.loc[gws["finished"].fillna(False), "gameweek"].astype(int))
    played = fx[fx["finished"].fillna(False) & (fx["kickoff_time"] < as_of) & fx["gameweek"].isin(finished_gws)]
    sides = match_sides(played)

    pg = pg[pg["gameweek"].isin(finished_gws) & pg["team_id"].notna()]
    grouped = pg.groupby(["team_id", "gameweek"])
    xg = pd.DataFrame({"xg": grouped["xg"].sum(min_count=1), "stat_matches": grouped["n_fixtures"].max()})
    per_side = sides.groupby(["team_id", "gameweek"]).agg(
        n_matches=("fixture_id", "size"), goals_for=("goals_for", "sum"), kickoff_time=("kickoff_time", "max"))
    obs = per_side.join(xg, how="inner")
    agree = obs["n_matches"] == obs["stat_matches"]
    has_xg = obs["xg"].notna()
    n_dropped = int((~agree).sum()) + (len(per_side) - len(obs))
    n_no_xg = int((agree & ~has_xg).sum())
    obs = obs[agree & has_xg].drop(columns="stat_matches").reset_index()
    obs = obs.astype({"team_id": "int64", "gameweek": "int64", "xg": "float64", "n_matches": "int64"})

    index = {(t, g): i for i, (t, g) in enumerate(zip(obs["team_id"], obs["gameweek"]))}
    keys = zip(sides["team_id"].astype(int), sides["gameweek"].astype(int))
    sides = sides.assign(obs_index=[index.get(k, -1) for k in keys])
    sides = sides[sides["obs_index"] >= 0].reset_index(drop=True)
    return obs, sides, n_dropped, n_no_xg


@dataclass
class Start:
    """Start ratings for a season (step 3a.1). Made by start.py from last season's final ratings.
    All values are on the model's log scale. A club that is not in attack or defence starts at average (0)."""
    from_season: str  # the season the ratings come from
    level: float  # last season's league level
    home: float  # last season's home advantage
    attack: dict[int, float]  # team_id (this season) -> start attack
    defence: dict[int, float]  # team_id (this season) -> start defence
    promoted: list[int]  # team_ids of clubs that were not in the league last season
    relegated: list[str]  # names of last season's clubs that are not in the league this season


def zero_goals_chance(expected_goals, k: float = GOALS_K) -> np.ndarray:
    """The chance of 0 goals for a side with these expected goals (gamma-Poisson curve).
    (1 + expected goals / k) ** -k. With k = infinity it is the plain Poisson chance, exp(-expected goals)."""
    mu = np.asarray(expected_goals, dtype=float)
    if np.isinf(k):
        return np.exp(-mu)
    return (1 + mu / k) ** (-k)


@dataclass
class TeamModel:
    """A fitted team-strength model, made at as_of."""
    as_of: pd.Timestamp
    as_of_gameweek: int | None
    team_ids: list[int]
    level: float  # log of a club's xG per match against an average club at a neutral ground
    home: float  # log of (xG at home ÷ xG away) for the same match-up
    attack: np.ndarray  # per club, log scale, 0 = average. Higher = creates more xG.
    defence: np.ndarray  # per club, log scale, 0 = average. Higher = allows more xG.
    goal_scale: float  # expected goals ÷ expected xG
    n_matches: int  # matches used for the fit
    last_gameweek: int  # the newest gameweek used for the fit (0: none, the fit uses only the start ratings)
    last_kickoff: pd.Timestamp  # the newest kickoff used for the fit (NaT: none)
    n_dropped: int  # club-gameweeks left out (see team_gameweeks)
    n_no_xg: int = 0  # club-gameweeks left out because they have no xG (see team_gameweeks)
    goals_k: float = GOALS_K  # spread of the goals curve, for clean-sheet chances
    start_from: str | None = None  # the season of the start ratings; None = no start (step 3a's average start)

    def expected_goals(self, home_ids, away_ids) -> tuple[np.ndarray, np.ndarray]:
        """Expected goals of the home club and of the away club, for arrays of club IDs."""
        pos = {t: i for i, t in enumerate(self.team_ids)}
        h = np.array([pos[int(t)] for t in home_ids], dtype=int)
        a = np.array([pos[int(t)] for t in away_ids], dtype=int)
        base = self.level + np.log(self.goal_scale)
        home_goals = np.exp(base + self.attack[h] + self.defence[a] + self.home / 2)
        away_goals = np.exp(base + self.attack[a] + self.defence[h] - self.home / 2)
        return home_goals, away_goals


def fit(tables: dict[str, pd.DataFrame], as_of=None, half_life_days: float = HALF_LIFE_DAYS,
        prior_matches: float = PRIOR_MATCHES, scale_prior_goals: float = SCALE_PRIOR_GOALS,
        start: Start | None = None, start_matches: float = START_MATCHES,
        start_league_matches: float = START_LEAGUE_MATCHES, goals_k: float = GOALS_K) -> TeamModel:
    """Fit the team ratings from step 2 tables (teams, gameweeks, fixtures, player_gameweeks).
    Load the tables with the same as_of, for example load.load_all(as_of).

    start: start ratings (step 3a.1, see start.py). With a start, each club is pulled toward its start ratings
    with the weight of start_matches matches, and the league level and home advantage toward last season's,
    with the weight of start_league_matches matches. Then the fit works before the first match too.
    Without a start (None), each club is pulled toward average with prior_matches matches (step 3a)."""
    as_of = _as_of(as_of)
    obs, sides, n_dropped, n_no_xg = team_gameweeks(tables, as_of)
    if obs.empty and start is None:
        raise ValueError(f"No finished matches before {as_of:%Y-%m-%d %H:%M} UTC, and no start ratings. "
                         "Team strength needs at least one finished gameweek or last season's ratings.")
    fx = tables["fixtures"]
    team_ids = sorted(set(tables["teams"]["team_id"].dropna().astype(int))
                      | set(fx["home_team_id"].dropna().astype(int)) | set(fx["away_team_id"].dropna().astype(int)))
    pos = {t: i for i, t in enumerate(team_ids)}
    n = len(team_ids)

    # Design: one row per club per match. Parameters: level, home, attack (n), defence (n).
    X = np.zeros((len(sides), 2 + 2 * n))
    X[:, 0] = 1.0
    X[:, 1] = sides["home"].to_numpy(float) - 0.5
    rows = np.arange(len(sides))
    X[rows, 2 + sides["team_id"].map(pos).to_numpy(int)] = 1.0
    X[rows, 2 + n + sides["opponent_id"].map(pos).to_numpy(int)] = 1.0
    link = sides["obs_index"].to_numpy(int)

    y = obs["xg"].to_numpy(float)
    age_days = (as_of - obs["kickoff_time"]).dt.total_seconds().to_numpy(float) / 86400
    w = 0.5 ** (np.clip(age_days, 0, None) / half_life_days)
    if obs.empty:  # before GW1: only the start ratings
        per_match_xg = float(np.exp(start.level))
    else:
        per_match_xg = (w * y).sum() / (w * obs["n_matches"].to_numpy(float)).sum()

    # Shrinkage: a match gives a rating about per_match_xg units of information (Poisson).
    # m prior matches give m x per_match_xg. The prior is the centre that the shrinkage pulls toward.
    centre = np.zeros(X.shape[1])
    if start is None:
        penalty = np.r_[0.0, 0.0, np.full(2 * n, prior_matches * per_match_xg)]
        theta = np.zeros(X.shape[1])
        theta[0] = np.log(max(per_match_xg, 1e-6))
    else:
        # League values: each match gives the level 2 club-matches of information, and the home
        # advantage 2 x 0.25 (its column is +-0.5).
        league = 2 * start_league_matches * per_match_xg
        penalty = np.r_[league, 0.25 * league, np.full(2 * n, start_matches * per_match_xg)]
        centre[0], centre[1] = start.level, start.home
        centre[2:2 + n] = [start.attack.get(t, 0.0) for t in team_ids]
        centre[2 + n:] = [start.defence.get(t, 0.0) for t in team_ids]
        theta = centre.copy()

    # Fisher scoring. For one observation, mu = the sum of exp(X theta) over its matches.
    for _ in range(MAX_ITERATIONS):
        mu_side = np.exp(X @ theta)
        mu = np.bincount(link, weights=mu_side, minlength=len(obs))
        share = mu_side / mu[link]
        grad_rows = np.zeros((len(obs), X.shape[1]))  # d log(mu) / d theta, per observation
        np.add.at(grad_rows, link, share[:, None] * X)
        score = grad_rows.T @ (w * (y - mu)) - penalty * (theta - centre)
        info = (grad_rows * (w * mu)[:, None]).T @ grad_rows + np.diag(penalty)
        step = np.linalg.lstsq(info, score, rcond=None)[0]
        theta += step
        if np.max(np.abs(step)) < 1e-10:
            break
    else:
        raise RuntimeError(f"The team ratings did not settle after {MAX_ITERATIONS} rounds.")

    goals = obs["goals_for"].astype("float64").to_numpy()
    scale = ((w * goals).sum() + scale_prior_goals) / ((w * y).sum() + scale_prior_goals)
    return TeamModel(
        as_of=as_of, as_of_gameweek=as_of_gameweek(tables["gameweeks"]), team_ids=team_ids,
        level=float(theta[0]), home=float(theta[1]), attack=theta[2:2 + n].copy(), defence=theta[2 + n:].copy(),
        goal_scale=float(scale), n_matches=int(sides["fixture_id"].nunique()),
        last_gameweek=int(obs["gameweek"].max()) if len(obs) else 0,
        last_kickoff=sides["kickoff_time"].max() if len(sides) else pd.NaT, n_dropped=n_dropped,
        n_no_xg=n_no_xg, goals_k=float(goals_k), start_from=None if start is None else start.from_season,
    )


def ratings_table(model: TeamModel) -> pd.DataFrame:
    """team_ratings: attack and defence in goals per match against an average club at a neutral ground.
    attack: goals the club scores (higher = better). defence: goals the club concedes (lower = better).
    home_advantage: goals at home ÷ goals away, for the same match-up. The same for every club."""
    base = model.level + np.log(model.goal_scale)
    return _frame("team_ratings", {
        "team_id": model.team_ids,
        "as_of_gameweek": [model.as_of_gameweek] * len(model.team_ids),
        "attack": np.exp(base + model.attack),
        "defence": np.exp(base + model.defence),
        "home_advantage": [float(np.exp(model.home))] * len(model.team_ids),
    })


def predictions_table(model: TeamModel, fixtures: pd.DataFrame) -> pd.DataFrame:
    """match_predictions for the given matches (one row per match)."""
    fx = fixtures.dropna(subset=["home_team_id", "away_team_id"])
    home_goals, away_goals = model.expected_goals(fx["home_team_id"], fx["away_team_id"])
    return _frame("match_predictions", {
        "fixture_id": fx["fixture_id"].to_numpy(), "gameweek": fx["gameweek"].to_numpy(),
        "home_team_id": fx["home_team_id"].to_numpy(), "away_team_id": fx["away_team_id"].to_numpy(),
        "home_goals_pred": home_goals, "away_goals_pred": away_goals,
        "home_cs_prob": zero_goals_chance(away_goals, model.goals_k),
        "away_cs_prob": zero_goals_chance(home_goals, model.goals_k),
    })


def future_matches(fixtures: pd.DataFrame, as_of) -> pd.DataFrame:
    """Matches that have not kicked off at as_of. A match with no date yet (postponed) counts as future."""
    as_of = _as_of(as_of)
    future = fixtures["kickoff_time"].isna() | (fixtures["kickoff_time"] > as_of)
    return fixtures[future & ~fixtures["finished"].fillna(False)]


def load_tables(as_of=None, data_dir: Path = load.DATA_DIR) -> dict[str, pd.DataFrame]:
    """The four step 2 tables that the model uses, as of one time."""
    return {
        "teams": load.teams(as_of, data_dir),
        "gameweeks": load.gameweeks(as_of, data_dir),
        "fixtures": load.fixtures(as_of, data_dir),
        "player_gameweeks": load.player_gameweeks(as_of, data_dir),
    }


def fit_now(tables: dict[str, pd.DataFrame], as_of=None, data_dir: Path = load.DATA_DIR) -> TeamModel:
    """The fit that the public tables use: this season's tables, with start ratings from last season
    (step 3a.1) when last season is saved in data/past. Without it, the fit starts from average (step 3a)."""
    from .start import season_start  # start.py uses this module, so import it here
    return fit(tables, as_of, start=season_start(tables, data_dir))


def team_ratings(as_of=None, data_dir: Path = load.DATA_DIR) -> pd.DataFrame:
    """One row per club: team_id, as_of_gameweek, attack, defence, home_advantage.
    Uses only data that existed at as_of (None = now)."""
    when = _as_of(as_of)
    return ratings_table(fit_now(load_tables(as_of, data_dir), when, data_dir))


def match_predictions(as_of=None, data_dir: Path = load.DATA_DIR) -> pd.DataFrame:
    """One row per future match (not kicked off at as_of): fixture_id, gameweek, home_team_id, away_team_id,
    home_goals_pred, away_goals_pred, home_cs_prob, away_cs_prob. Uses only data that existed at as_of."""
    when = _as_of(as_of)
    tables = load_tables(as_of, data_dir)
    return predictions_table(fit_now(tables, when, data_dir), future_matches(tables["fixtures"], when))
