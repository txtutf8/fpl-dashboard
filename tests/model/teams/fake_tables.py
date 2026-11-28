"""A small fake season in step 2's table format, for the step 3a tests.

4 clubs with known strengths (TRUTH). 12 gameweeks, one week apart. Each club plays once per gameweek.
Team xG in each match is the model's exact expected xG, so a fit with no shrinkage gets TRUTH back.
Goals come from a Poisson draw with a fixed seed.

FakeLoad gives the tables as step 2 does, with as_of:
- A score shows from kickoff + 3 hours.
- A gameweek is finished, and its player stats show, from the next gameweek's deadline.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TEAMS = [1, 2, 3, 4]
TRUTH = {
    "level": np.log(1.3),
    "home": 0.25,
    "attack": {1: 0.3, 2: 0.1, 3: -0.1, 4: -0.3},
    "defence": {1: -0.2, 2: 0.0, 3: 0.1, 4: 0.1},
}
START = pd.Timestamp("2026-08-01 10:00", tz="UTC")
PAIRS = [((1, 2), (3, 4)), ((1, 3), (2, 4)), ((1, 4), (2, 3))]
DTYPES = {
    "teams": {"team_id": "Int64", "name": "string", "short_name": "string"},
    "gameweeks": {"gameweek": "Int64", "deadline_time": "datetime64[ns, UTC]", "finished": "boolean"},
    "fixtures": {"fixture_id": "Int64", "gameweek": "Int64", "kickoff_time": "datetime64[ns, UTC]",
                 "home_team_id": "Int64", "away_team_id": "Int64", "home_goals": "Int64", "away_goals": "Int64",
                 "finished": "boolean"},
    "player_gameweeks": {"player_id": "Int64", "gameweek": "Int64", "team_id": "Int64", "n_fixtures": "Int64",
                         "minutes": "Int64", "xg": "float64", "goals": "Int64"},
}


def expected_xg(team, opponent, home, truth=TRUTH):
    sign = 0.5 if home else -0.5
    return float(np.exp(truth["level"] + truth["attack"][team] + truth["defence"][opponent] + sign * truth["home"]))


def schedule(n_gameweeks=12):
    """(gameweek, home, away) rows: each club plays once per gameweek. Home and away swap every 3 gameweeks."""
    rows = []
    for gw in range(1, n_gameweeks + 1):
        swap = (gw - 1) // 3 % 2 == 1
        for home, away in PAIRS[(gw - 1) % 3]:
            rows.append((gw, away, home) if swap else (gw, home, away))
    return rows


def build(n_gameweeks=12, matches=None, truth=TRUTH, seed=1, attack_by_gw=None):
    """The full season (no time limit). matches: (gameweek, home, away) rows; default schedule().
    attack_by_gw(gw) -> attack dict, to change strengths over time."""
    rng = np.random.default_rng(seed)
    matches = schedule(n_gameweeks) if matches is None else matches
    n_gws = max(gw for gw, _, _ in matches)
    deadlines = {gw: START + pd.Timedelta(days=7 * (gw - 1)) for gw in range(1, n_gws + 2)}
    fixtures, xg = [], {}
    for i, (gw, home, away) in enumerate(matches, start=1):
        t = dict(truth, attack=attack_by_gw(gw)) if attack_by_gw else truth
        order = sum(1 for g, _, _ in matches[:i - 1] if g == gw)  # earlier matches in this gameweek
        kickoff = deadlines[gw] + pd.Timedelta(hours=2 + 3 * order)
        lam_h, lam_a = expected_xg(home, away, True, t), expected_xg(away, home, False, t)
        fixtures.append({"fixture_id": i, "gameweek": gw, "kickoff_time": kickoff, "home_team_id": home,
                         "away_team_id": away, "home_goals": int(rng.poisson(lam_h)),
                         "away_goals": int(rng.poisson(lam_a)), "finished": True})
        for team, lam in ((home, lam_h), (away, lam_a)):
            n, total = xg.get((team, gw), (0, 0.0))
            xg[(team, gw)] = (n + 1, total + lam)
    pg = [{"player_id": team * 100, "gameweek": gw, "team_id": team, "n_fixtures": n, "minutes": 90 * n,
           "xg": total, "goals": 0} for (team, gw), (n, total) in sorted(xg.items())]
    pg += [{"player_id": team * 100 + 1, "gameweek": gw, "team_id": team, "n_fixtures": n, "minutes": 0,
            "xg": 0.0, "goals": 0} for (team, gw), (n, _) in sorted(xg.items())]  # a bench player
    tables = {
        "teams": pd.DataFrame({"team_id": TEAMS, "name": [f"Club {t}" for t in TEAMS],
                               "short_name": [f"C{t}" for t in TEAMS]}),
        "gameweeks": pd.DataFrame({"gameweek": list(range(1, n_gws + 2)),
                                   "deadline_time": [deadlines[g] for g in range(1, n_gws + 2)],
                                   "finished": [g <= n_gws for g in range(1, n_gws + 2)]}),
        "fixtures": pd.DataFrame(fixtures),
        "player_gameweeks": pd.DataFrame(pg),
    }
    return {name: df.astype(DTYPES[name]) for name, df in tables.items()}


class FakeLoad:
    """Stands in for step 2's load functions, with its as_of rules. Use with monkeypatch."""

    def __init__(self, tables):
        self.tables = tables
        self.calls = []

    @staticmethod
    def _ts(as_of):
        if as_of is None:
            return None
        ts = pd.Timestamp(as_of)
        return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")

    def teams(self, as_of=None, data_dir=None):
        self.calls.append(("teams", self._ts(as_of)))
        return self.tables["teams"].copy()

    def gameweeks(self, as_of=None, data_dir=None):
        as_of = self._ts(as_of)
        self.calls.append(("gameweeks", as_of))
        gws = self.tables["gameweeks"].copy()
        if as_of is not None:
            known = gws["deadline_time"].shift(-1) <= as_of
            gws["finished"] = (gws["finished"] & known.fillna(False)).astype("boolean")
        return gws

    def fixtures(self, as_of=None, data_dir=None):
        as_of = self._ts(as_of)
        self.calls.append(("fixtures", as_of))
        fx = self.tables["fixtures"].copy()
        if as_of is not None:
            known = fx["finished"] & (fx["kickoff_time"] + pd.Timedelta(hours=3) <= as_of)
            fx.loc[~known, ["home_goals", "away_goals"]] = pd.NA
            fx["finished"] = known.astype("boolean")
        return fx

    def player_gameweeks(self, as_of=None, data_dir=None):
        as_of = self._ts(as_of)
        self.calls.append(("player_gameweeks", as_of))
        pg = self.tables["player_gameweeks"].copy()
        if as_of is not None:
            gws = self.gameweeks(as_of)
            pg = pg[pg["gameweek"].isin(gws.loc[gws["finished"], "gameweek"])]
        return pg.reset_index(drop=True)

    def deadline(self, gameweek, data_dir=None):
        gws = self.tables["gameweeks"].set_index("gameweek")
        return gws.at[gameweek, "deadline_time"]


def install(monkeypatch, tables):
    """Replace step 2's load functions with FakeLoad. Returns the FakeLoad (its calls list records each as_of)."""
    from src.fpl import load
    fake = FakeLoad(tables)
    for name in ("teams", "gameweeks", "fixtures", "player_gameweeks", "deadline"):
        monkeypatch.setattr(load, name, getattr(fake, name))
    return fake
