"""A small fake season in step 2's table format, for the step 3b tests.

4 clubs. Each club plays once per gameweek, one week apart (the same schedule as the step 3a tests).
Each club has 5 players with a known role (ROLES). player_id = club x 10 + role number; player_code = 1000 + player_id.
Step 3b.1: the starter and the rotation player are regular starters at times; the injured player's zeros from GW7
are an absence (he was a regular starter before it).
- starter: 90 minutes in every match.
- sub: comes on for 25 minutes in 4 of 5 matches, else 0.
- rotation: 90 minutes in odd gameweeks, 0 in even gameweeks.
- reserve: 0 minutes.
- injured: 90 minutes until GW6, then 0. The saved player list flags him: injured, 0%, back on BACK_DAY.
All players are midfielders at £5.0m (the "low" price band), except the reserve: £4.5m ("cheapest").

Step 3b.2: the clubs have names ("Club 1" to "Club 4", short "C1" to "C4"), in step 2's teams table and in step 2b's
club column, so the club rule can compare clubs across seasons.

FakeLoad gives the tables as step 2 does, with as_of:
- A score shows from kickoff + 3 hours. A gameweek is finished, and its player stats show, from the next deadline.
- A player list shows from its save time.
FakePast gives past seasons as step 2b does: a season column, player_code in player_gameweeks, and no row for a
player whose club has no match. install() and install_past() replace steps 2 and 2b with them.
"""

from __future__ import annotations

import pandas as pd

CLUBS = [1, 2, 3, 4]
ROLES = {1: "starter", 2: "sub", 3: "rotation", 4: "reserve", 5: "injured"}
START = pd.Timestamp("2026-08-14 17:30", tz="UTC")  # the GW1 deadline
PAIRS = [((1, 2), (3, 4)), ((1, 3), (2, 4)), ((1, 4), (2, 3))]
N_GAMEWEEKS = 16
INJURED_FROM = 7  # the injured player plays 0 minutes from this gameweek on
LIST_SAVED = START + pd.Timedelta(days=7 * 10 + 1)  # the player list: 1 day after the GW11 deadline
BACK_DAY = START + pd.Timedelta(days=7 * 13)  # the injured player's return day: the GW14 deadline day

DTYPES = {
    "gameweeks": {"gameweek": "Int64", "deadline_time": "datetime64[ns, UTC]", "finished": "boolean"},
    "fixtures": {"fixture_id": "Int64", "gameweek": "Int64", "kickoff_time": "datetime64[ns, UTC]",
                 "home_team_id": "Int64", "away_team_id": "Int64", "home_goals": "Int64", "away_goals": "Int64",
                 "finished": "boolean"},
    "player_gameweeks": {"player_id": "Int64", "gameweek": "Int64", "team_id": "Int64", "n_fixtures": "Int64",
                         "minutes": "Int64"},
    "teams": {"team_id": "Int64", "name": "string", "short_name": "string"},
    "players": {"date": "datetime64[ns]", "player_id": "Int64", "player_code": "Int64", "name": "string",
                "team_id": "Int64", "position": "string", "price": "float64", "status": "string",
                "chance_next": "Int64", "news": "string", "selected_pct": "float64", "ep_next": "float64",
                "saved_at": "datetime64[ns, UTC]", "source": "string"},
}


def deadline(gw: int, start: pd.Timestamp = START) -> pd.Timestamp:
    return start + pd.Timedelta(days=7 * (gw - 1))


def role_minutes(role: str, gw: int) -> int:
    """The minutes of a player with this role in one match of gameweek gw."""
    if role == "starter":
        return 90
    if role == "sub":
        return 0 if gw % 5 == 0 else 25
    if role == "rotation":
        return 90 if gw % 2 == 1 else 0
    if role == "injured":
        return 90 if gw < INJURED_FROM else 0
    return 0


def build(n_gameweeks: int = N_GAMEWEEKS, start: pd.Timestamp = START, extra_matches=(), id_offset: int = 0,
          skip=()) -> dict[str, pd.DataFrame]:
    """The full season (no time limit). extra_matches: more (gameweek, home, away) rows, for a double gameweek.
    skip: (gameweek, club) pairs whose match is left out (a blank gameweek for that club and its opponent).
    id_offset: added to player IDs (past seasons use other IDs; the codes stay the same)."""
    matches = []
    for gw in range(1, n_gameweeks + 1):
        for home, away in PAIRS[(gw - 1) % 3]:
            if (gw, home) not in skip and (gw, away) not in skip:
                matches.append((gw, home, away))
    matches += list(extra_matches)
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
            for r, role in ROLES.items():
                k = n.get((club, gw), 0)
                pg.append({"player_id": club * 10 + r + id_offset, "gameweek": gw, "team_id": club, "n_fixtures": k,
                           "minutes": role_minutes(role, gw) * k})
    gameweeks = pd.DataFrame({"gameweek": range(1, n_gameweeks + 1),
                              "deadline_time": [deadline(g, start) for g in range(1, n_gameweeks + 1)],
                              "finished": True})
    tables = {"gameweeks": gameweeks, "fixtures": pd.DataFrame(fixtures), "player_gameweeks": pd.DataFrame(pg),
              "teams": teams()}
    tables = {name: df.astype(DTYPES[name]) for name, df in tables.items()}
    tables["players"] = player_list(LIST_SAVED, id_offset)
    return tables


def teams() -> pd.DataFrame:
    """Step 2's teams table for the 4 clubs."""
    return pd.DataFrame({"team_id": CLUBS, "name": [f"Club {c}" for c in CLUBS],
                         "short_name": [f"C{c}" for c in CLUBS]}).astype(DTYPES["teams"])


def price_of(role: str) -> float:
    return 4.5 if role == "reserve" else 5.0


def player_list(saved_at: pd.Timestamp, id_offset: int = 0, flags: dict | None = None) -> pd.DataFrame:
    """One saved player list (step 2's players columns). flags: role -> (status, chance, news).
    Default: the injured player is "i", 0%, "Knee injury - Expected back <BACK_DAY>"; the rest are fit."""
    back = f"Knee injury - Expected back {BACK_DAY.day} {BACK_DAY.strftime('%b')}"
    flags = {"injured": ("i", 0, back)} if flags is None else flags
    rows = []
    for club in CLUBS:
        for r, role in ROLES.items():
            status, chance, news = flags.get(role, ("a", None, ""))
            pid = club * 10 + r + id_offset
            rows.append({"date": saved_at.tz_localize(None).normalize(), "player_id": pid, "player_code": 1000 + club * 10 + r,
                         "name": f"{role} {club}", "team_id": club, "position": "MID", "price": price_of(role),
                         "status": status,
                         "chance_next": chance, "news": news, "selected_pct": 1.0, "ep_next": 2.0,
                         "saved_at": saved_at, "source": "daily"})
    return pd.DataFrame(rows).astype(DTYPES["players"])


class FakeLoad:
    """Stands in for step 2's load functions, with its as_of rules. Use install()."""

    def __init__(self, tables):
        self.tables = tables
        self.calls = []

    @staticmethod
    def _ts(as_of):
        if as_of is None:
            return None
        ts = pd.Timestamp(as_of)
        return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")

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
        fx = self.tables["fixtures"].copy()
        if as_of is not None:
            known = fx["finished"] & (fx["kickoff_time"] + pd.Timedelta(hours=3) <= as_of)
            fx.loc[~known, ["home_goals", "away_goals"]] = pd.NA
            fx["finished"] = known.astype("boolean")
        return fx

    def players(self, as_of=None, data_dir=None):
        as_of = self._ts(as_of)
        p = self.tables["players"].copy()
        return p if as_of is None else p[p["saved_at"] <= as_of].reset_index(drop=True)

    def teams(self, as_of=None, data_dir=None):
        return self.tables.get("teams", teams()).copy()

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
        if gameweek not in gws.index:
            raise KeyError(gameweek)
        return gws.at[gameweek, "deadline_time"]


def install(monkeypatch, tables):
    """Replace step 2's load functions with FakeLoad. Returns the FakeLoad."""
    from src.fpl import load
    fake = FakeLoad(tables)
    for name in ("gameweeks", "fixtures", "players", "player_gameweeks", "deadline", "teams"):
        monkeypatch.setattr(load, name, getattr(fake, name))
    return fake


def past_season(season: str) -> dict[str, pd.DataFrame]:
    """A finished past season in step 2b's format: 16 gameweeks, the GW1 deadline in mid-August of the season's
    first year, other player IDs (+500), the same codes, and no row for a club with no match."""
    start = pd.Timestamp(f"{season[:4]}-08-14 17:30", tz="UTC")
    tables = build(start=start, id_offset=500)
    pg = tables["player_gameweeks"]
    pg = pg[pg["n_fixtures"] > 0].copy()
    pg["player_code"] = (1000 + pg["player_id"] - 500).astype("Int64")
    tables["player_gameweeks"] = pg
    tables.pop("players")
    roles = {club * 10 + r + 500: role for club in CLUBS for r, role in ROLES.items()}
    tables["players"] = pd.DataFrame({"gameweek": pg["gameweek"], "player_id": pg["player_id"],
                                      "player_code": pg["player_code"], "position": "MID",
                                      "price": pg["player_id"].map(lambda p: price_of(roles[int(p)])).astype("float64")})
    tables["teams"] = tables["teams"].assign(club=tables["teams"]["name"])  # step 2b: the stable club name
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
            fx = self._tables(season)["fixtures"]
            last = fx["kickoff_time"].max() + pd.Timedelta(days=1)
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

    def deadline(self, season, gameweek, data_dir=None):
        gws = self._tables(season)["gameweeks"].set_index("gameweek")
        if gameweek not in gws.index:
            raise KeyError(f"No gameweek {gameweek} in season {season}.")
        return gws.at[gameweek, "deadline_time"]

    def teams(self, season=None, as_of=None, data_dir=None):
        """past_teams: one row per club, with the stable club name."""
        return self._tables(season)["teams"].copy()

    def players(self, season=None, as_of=None, data_dir=None):
        """past_players: a gameweek's rows show from its deadline."""
        p = self._tables(season)["players"].copy()
        as_of = FakeLoad._ts(as_of)
        if as_of is not None:
            dl = self._tables(season)["gameweeks"].set_index("gameweek")["deadline_time"]
            p = p[p["gameweek"].map(dl) <= as_of]
        return p.reset_index(drop=True)


def install_past(monkeypatch, seasons):
    """Replace step 2b's table functions with FakePast. seasons: season -> tables (from past_season)."""
    from src.fpl import past
    fake = FakePast(seasons)
    for name in ("saved_seasons", "gameweeks", "player_gameweeks", "players", "deadline", "teams"):
        monkeypatch.setattr(past, name, getattr(fake, name))
    return fake
