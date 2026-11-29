"""A small fake season in step 2's table format, for the step 3c tests.

4 clubs. Each club plays once per gameweek, one week apart. Each club has 5 players with a known role (ROLES).
player_id = club x 10 + role number; player_code = 1000 + player_id.
- keeper (GK): 90 minutes, about 3 saves.
- defender (DEF): 90 minutes, about 11 defensive actions (CBIT): he reaches the threshold of 10 about half the time.
  The club 4 defender misses GW8 and GW9 (0 minutes): a return from absence in GW10.
- midfielder (MID): 90 minutes, xG about 0.15, xA about 0.25.
- forward (FWD): 80 minutes, xG about 0.45, a goal in every third match. A missed penalty in GW3 (xG 0.95).
- sub (MID): 20 minutes in 3 of 4 matches, else 0.
A club's xG is multiplied by 0.8 + 0.1 x club, so the clubs differ. The numbers vary from match to match
(a fixed random seed).

FakeLoad and FakePast give the tables as steps 2 and 2b do, with as_of. install() and install_past() put them
in place of steps 2 and 2b.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

CLUBS = [1, 2, 3, 4]
ROLES = {1: ("keeper", "GK"), 2: ("defender", "DEF"), 3: ("midfielder", "MID"), 4: ("forward", "FWD"),
         5: ("sub", "MID")}
START = pd.Timestamp("2026-08-14 17:30", tz="UTC")  # the GW1 deadline
PAIRS = [((1, 2), (3, 4)), ((1, 3), (2, 4)), ((1, 4), (2, 3))]
N_GAMEWEEKS = 16
LIST_SAVED = START + pd.Timedelta(days=7 * 10 + 1)  # the player list: 1 day after the GW11 deadline
ABSENT = {(42, 8), (42, 9)}  # (player_id, gameweek): the club 4 defender misses GW8 and GW9
PRICES = {1: 4.5, 2: 5.0, 3: 6.0, 4: 8.0, 5: 4.5}  # role number -> price (£m), in past seasons and in the lists

STAT_COLUMNS = ["minutes", "starts", "goals", "assists", "own_goals", "xg", "xa", "xgc", "clean_sheets",
                "goals_conceded", "cbit", "recoveries", "tackles", "defensive_contribution", "saves",
                "penalties_saved", "penalties_missed", "yellow_cards", "red_cards", "bonus", "bps", "total_points"]
FLOATS = {"xg", "xa", "xgc"}
DTYPES = {
    "gameweeks": {"gameweek": "Int64", "deadline_time": "datetime64[ns, UTC]", "finished": "boolean"},
    "fixtures": {"fixture_id": "Int64", "gameweek": "Int64", "kickoff_time": "datetime64[ns, UTC]",
                 "home_team_id": "Int64", "away_team_id": "Int64", "home_goals": "Int64", "away_goals": "Int64",
                 "finished": "boolean"},
    "player_gameweeks": {"player_id": "Int64", "gameweek": "Int64", "team_id": "Int64", "n_fixtures": "Int64",
                         **{c: ("float64" if c in FLOATS else "Int64") for c in STAT_COLUMNS}},
    "players": {"date": "datetime64[ns]", "player_id": "Int64", "player_code": "Int64", "name": "string",
                "team_id": "Int64", "position": "string", "price": "float64", "status": "string",
                "chance_next": "Int64", "news": "string", "selected_pct": "float64", "ep_next": "float64",
                "saved_at": "datetime64[ns, UTC]", "source": "string"},
}


def deadline(gw: int, start: pd.Timestamp = START) -> pd.Timestamp:
    return start + pd.Timedelta(days=7 * (gw - 1))


def role_stats(role: str, club: int, gw: int, rng: np.random.Generator) -> dict:
    """One match of a player with this role."""
    strength = 0.8 + 0.1 * club
    s = {c: 0 for c in STAT_COLUMNS}
    s.update({"xg": 0.0, "xa": 0.0, "xgc": 0.0})

    def noisy(mean, spread=0.3):
        return round(max(0.0, mean * (1 + spread * rng.standard_normal())), 2)

    if role == "keeper":
        s.update(minutes=90, saves=int(rng.integers(1, 6)), xa=noisy(0.01), cbit=2, recoveries=5)
    elif role == "defender":
        s.update(minutes=90, xg=noisy(0.05 * strength), xa=noisy(0.05 * strength), cbit=int(rng.integers(7, 12)),
                 tackles=int(rng.integers(1, 4)), recoveries=4, yellow_cards=int(gw % 5 == 0))
    elif role == "midfielder":
        s.update(minutes=90, xg=noisy(0.15 * strength), xa=noisy(0.25 * strength), cbit=3,
                 tackles=int(rng.integers(1, 4)), recoveries=int(rng.integers(5, 9)), bonus=int(gw % 4 == 0),
                 red_cards=int(gw == 9))
    elif role == "forward":
        goal = int(gw % 3 == 0)
        s.update(minutes=80, xg=noisy(0.45 * strength), xa=noisy(0.10 * strength), goals=goal, bonus=2 * goal,
                 cbit=1, tackles=1, recoveries=2)
        if gw == 3:
            s.update(penalties_missed=1, xg=0.95)
    elif role == "sub":
        if gw % 4:
            s.update(minutes=20, xg=noisy(0.03 * strength), xa=noisy(0.03 * strength), recoveries=1)
    return s


def build(n_gameweeks: int = N_GAMEWEEKS, start: pd.Timestamp = START, id_offset: int = 0, seed: int = 1,
          extra_matches=()) -> dict[str, pd.DataFrame]:
    """The full season (no time limit). id_offset: added to player IDs (past seasons use other IDs, the same codes).
    extra_matches: more (gameweek, home, away) rows, for a double gameweek."""
    rng = np.random.default_rng(seed)
    matches = [(gw, h, a) for gw in range(1, n_gameweeks + 1) for h, a in PAIRS[(gw - 1) % 3]] + list(extra_matches)
    fixtures, n = [], {}
    for i, (gw, home, away) in enumerate(sorted(matches), start=1):
        order = sum(1 for f in fixtures if f["gameweek"] == gw)
        fixtures.append({"fixture_id": i, "gameweek": gw, "kickoff_time": deadline(gw, start) + pd.Timedelta(hours=2 + 3 * order),
                         "home_team_id": home, "away_team_id": away, "home_goals": 1, "away_goals": 0, "finished": True})
        for club in (home, away):
            n[(club, gw)] = n.get((club, gw), 0) + 1
    pg = []
    for gw in range(1, n_gameweeks + 1):
        for club in CLUBS:
            for r, (role, _) in ROLES.items():
                pid = club * 10 + r
                k = n.get((club, gw), 0)
                s = role_stats(role, club, gw, rng) if k and (pid, gw) not in ABSENT else \
                    {**{c: 0 for c in STAT_COLUMNS}, "xg": 0.0, "xa": 0.0, "xgc": 0.0}
                s = {c: (v * k if c not in ("penalties_missed",) else v) for c, v in s.items()}
                s["defensive_contribution"] = s["cbit"] + s["tackles"] + (s["recoveries"] if r != 2 else 0)
                pg.append({"player_id": pid + id_offset, "gameweek": gw, "team_id": club, "n_fixtures": k, **s})
    gameweeks = pd.DataFrame({"gameweek": range(1, n_gameweeks + 1),
                              "deadline_time": [deadline(g, start) for g in range(1, n_gameweeks + 1)],
                              "finished": True})
    tables = {"gameweeks": gameweeks, "fixtures": pd.DataFrame(fixtures), "player_gameweeks": pd.DataFrame(pg)}
    tables = {name: df.astype(DTYPES[name]) for name, df in tables.items()}
    tables["players"] = player_list(LIST_SAVED, id_offset)
    return tables


def player_list(saved_at: pd.Timestamp, id_offset: int = 0, codes: bool = True) -> pd.DataFrame:
    """One saved player list (step 2's players columns). codes False: no player codes (before step 2.1)."""
    rows = []
    for club in CLUBS:
        for r, (role, position) in ROLES.items():
            pid = club * 10 + r + id_offset
            rows.append({"date": saved_at.tz_localize(None).normalize(), "player_id": pid,
                         "player_code": 1000 + club * 10 + r if codes else None, "name": f"{role} {club}",
                         "team_id": club, "position": position, "price": PRICES[r], "status": "a", "chance_next": None,
                         "news": "", "selected_pct": 1.0, "ep_next": 2.0, "saved_at": saved_at, "source": "daily"})
    return pd.DataFrame(rows).astype(DTYPES["players"])


class FakeLoad:
    """Stands in for step 2's load functions, with its as_of rules. Use install()."""

    def __init__(self, tables):
        self.tables = tables

    @staticmethod
    def _ts(as_of):
        if as_of is None:
            return None
        ts = pd.Timestamp(as_of)
        return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")

    def gameweeks(self, as_of=None, data_dir=None):
        as_of = self._ts(as_of)
        gws = self.tables["gameweeks"].copy()
        if as_of is not None:
            known = gws["deadline_time"].shift(-1) <= as_of
            gws["finished"] = (gws["finished"] & known.fillna(False)).astype("boolean")
        return gws

    def players(self, as_of=None, data_dir=None):
        as_of = self._ts(as_of)
        p = self.tables["players"].copy()
        return p if as_of is None else p[p["saved_at"] <= as_of].reset_index(drop=True)

    def player_gameweeks(self, as_of=None, data_dir=None):
        as_of = self._ts(as_of)
        pg = self.tables["player_gameweeks"].copy()
        if as_of is not None:
            gws = self.gameweeks(as_of)
            pg = pg[pg["gameweek"].isin(gws.loc[gws["finished"], "gameweek"])]
        return pg.reset_index(drop=True)

    def deadline(self, gameweek, data_dir=None):
        gws = self.tables["gameweeks"].set_index("gameweek")
        if gameweek not in gws.index:
            raise KeyError(gameweek)
        return gws.at[gameweek, "deadline_time"]


def install(monkeypatch, tables):
    """Replace step 2's load functions with FakeLoad. Returns the FakeLoad."""
    from src.fpl import load
    fake = FakeLoad(tables)
    for name in ("gameweeks", "players", "player_gameweeks", "deadline"):
        monkeypatch.setattr(load, name, getattr(fake, name))
    return fake


def past_season(season: str, seed: int = 2) -> dict[str, pd.DataFrame]:
    """A finished past season in step 2b's format: other player IDs (+500), the same codes, a season column,
    no row for a club with no match, and past_players (position and price per gameweek)."""
    start = pd.Timestamp(f"{season[:4]}-08-14 17:30", tz="UTC")
    tables = build(start=start, id_offset=500, seed=seed)
    pg = tables["player_gameweeks"]
    pg = pg[pg["n_fixtures"] > 0].copy()
    pg["player_code"] = (1000 + pg["player_id"] - 500).astype("Int64")
    tables["player_gameweeks"] = pg
    positions = {club * 10 + r + 500: pos for club in CLUBS for r, (_, pos) in ROLES.items()}
    prices = {club * 10 + r + 500: PRICES[r] for club in CLUBS for r in ROLES}
    tables["players"] = pd.DataFrame({"gameweek": pg["gameweek"], "player_id": pg["player_id"],
                                      "player_code": pg["player_code"], "position": pg["player_id"].map(positions),
                                      "price": pg["player_id"].map(prices).astype("float64")})
    return {name: df.assign(season=season) for name, df in tables.items()}


class FakePast:
    """Stands in for step 2b's table functions (season, as_of, data_dir), with its as_of rules."""

    def __init__(self, seasons):
        self.seasons = seasons

    def saved_seasons(self, data_dir=None):
        return sorted(self.seasons)

    def _tables(self, season):
        if season not in self.seasons:
            raise FileNotFoundError(f"Season {season} is not saved.")
        return self.seasons[season]

    def gameweeks(self, season=None, as_of=None, data_dir=None):
        as_of = FakeLoad._ts(as_of)
        gws = self._tables(season)["gameweeks"].copy()
        if as_of is not None:
            last = self._tables(season)["fixtures"]["kickoff_time"].max() + pd.Timedelta(days=1)
            known = gws["deadline_time"].shift(-1).fillna(last) <= as_of
            gws["finished"] = (gws["finished"] & known).astype("boolean")
        return gws

    def player_gameweeks(self, season=None, as_of=None, data_dir=None):
        as_of = FakeLoad._ts(as_of)
        pg = self._tables(season)["player_gameweeks"].copy()
        if as_of is not None:
            gws = self.gameweeks(season, as_of)
            pg = pg[pg["gameweek"].isin(gws.loc[gws["finished"], "gameweek"])]
        return pg.reset_index(drop=True)

    def players(self, season=None, as_of=None, data_dir=None):
        """past_players: a gameweek's rows show from its deadline."""
        p = self._tables(season)["players"].copy()
        as_of = FakeLoad._ts(as_of)
        if as_of is not None:
            dl = self._tables(season)["gameweeks"].set_index("gameweek")["deadline_time"]
            p = p[p["gameweek"].map(dl) <= as_of]
        return p.reset_index(drop=True)

    def deadline(self, season, gameweek, data_dir=None):
        gws = self._tables(season)["gameweeks"].set_index("gameweek")
        if gameweek not in gws.index:
            raise KeyError(f"No gameweek {gameweek} in season {season}.")
        return gws.at[gameweek, "deadline_time"]


def install_past(monkeypatch, seasons):
    """Replace step 2b's table functions with FakePast. seasons: season -> tables (from past_season)."""
    from src.fpl import past
    fake = FakePast(seasons)
    for name in ("saved_seasons", "gameweeks", "player_gameweeks", "players", "deadline"):
        monkeypatch.setattr(past, name, getattr(fake, name))
    return fake
