"""Step 3b: minutes. For each player and future gameweek, the chance of each minute bucket.

Buckets: 0, 1-59, 60-89 and 90 minutes. FPL's points jump at 60 minutes, so the model gives chances per
bucket, not one number of minutes. The step file is docs/steps/step-3b-minutes.md.

Method:
1. History. Each player's past club matches: this season (step 2) and the saved past seasons (step 2b),
   joined by FPL's stable player code (step 2.1). One observation per player per club match.
   - A match of an earlier season counts LAST_SEASON_WEIGHT (half): players and roles change in the summer.
   - A double gameweek gives two observations when its minutes show each match's bucket (0 minutes, or
     90 in each match). Other double gameweeks are left out: 120 minutes can be 90 + 30 or 60 + 60.
   - A player with no code (this season, before the first player list with codes) uses this season only.
2. Three rules from the history. They give each player's shares of the four buckets:
   - recent form: recent matches count most. A match counts half after SHORT_HALF_LIFE newer matches.
   - long-run role: the same, with LONG_HALF_LIFE matches.
   - last match: the bucket of his most recent match.
   Each share starts with a few matches of a new player's shares (NEW_PLAYER). So a player with little
   history gets sensible chances, and no share is exactly 0.
3. The formula. A multinomial logistic regression turns the three rules into the four chances.
   - Why a formula: rules alone were too sure about rotation players. Players given 75% for 1-59 minutes
     (regular substitutes) played 1-59 minutes only 56% of the time: they often started instead.
   - Its weights come from past seasons (weights.json, made by tune.py), each prediction made with data
     from before its deadline. It is the same kind of model as step 3a's team ratings: a regression.
   - Horizon: the formula has weights for "far ahead" and extra weights for "near". The extra weights fade
     by NEAR_FADE per gameweek ahead. So the next gameweek follows recent form, and later gameweeks follow
     the long-run role more.
4. FPL's flags. FPL's chance of playing caps the chance to play (see flags.py).
5. Minutes. minutes_1_59 and minutes_60_89: the player's average minutes in that bucket (long-run, pulled
   toward the league average). expected_minutes = sum of chance x minutes.

No look-ahead: the tables come from steps 2 and 2b with as_of. Past seasons count only when they ended
before this season. The player code is a fixed label (step 2.1), so the code fill may use any saved list.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load, past

from . import flags

# Settings. Chosen with back-tests on past seasons (2023/24 to 2025/26). See docs/steps/step-3b-minutes.md.
# `python -m src.fpl.model.minutes.tune` repeats the test and makes weights.json. A change here needs new weights.
SHORT_HALF_LIFE = 1.5  # recent form: a match counts half after 1.5 newer matches
LONG_HALF_LIFE = 15  # long-run role: a match counts half after 15 newer matches
LAST_SEASON_WEIGHT = 0.5  # a match from an earlier season counts half
SHORT_PRIOR_MATCHES = 0.3  # recent form starts with 0.3 matches of a new player's shares
LONG_PRIOR_MATCHES = 4  # long-run role starts with 4 matches of a new player's shares
NEW_PLAYER = (0.69, 0.16, 0.06, 0.09)  # shares of 0, 1-59, 60-89, 90 for players with no history (past seasons)
NEAR_FADE = 0.7  # the formula's "near" weights fade by 30% per gameweek ahead
RIDGE = 1e-3  # keeps the formula's weights small when the data says little
BUCKET_MINUTES_PRIOR = 2  # a player's minutes in a bucket start with 2 matches of the league average
LEAGUE_MINUTES = (22.0, 75.0)  # league average minutes in 1-59 and 60-89 (used only with no history at all)

WEIGHTS_FILE = Path(__file__).with_name("weights.json")
BUCKETS = ("0", "1-59", "60-89", "90")
PROB_COLUMNS = ["p_0", "p_1_59", "p_60_89", "p_90"]
FEATURES = ([f"recent_{b}" for b in BUCKETS] + [f"long_{b}" for b in BUCKETS]
            + ["last_none"] + [f"last_{b}" for b in BUCKETS])
DESIGN = FEATURES + ["constant"] + [f"near_{f}" for f in FEATURES] + ["near_constant"]

COLUMNS = {
    "minute_probs": {
        "player_id": "Int64", "gameweek": "Int64",
        "p_0": "float64", "p_1_59": "float64", "p_60_89": "float64", "p_90": "float64",
        "expected_minutes": "float64", "minutes_1_59": "float64", "minutes_60_89": "float64",
    },
}


def settings() -> dict:
    """The settings that the formula's weights depend on. weights.json stores them."""
    return {"SHORT_HALF_LIFE": SHORT_HALF_LIFE, "LONG_HALF_LIFE": LONG_HALF_LIFE,
            "LAST_SEASON_WEIGHT": LAST_SEASON_WEIGHT, "SHORT_PRIOR_MATCHES": SHORT_PRIOR_MATCHES,
            "LONG_PRIOR_MATCHES": LONG_PRIOR_MATCHES, "NEW_PLAYER": list(NEW_PLAYER), "NEAR_FADE": NEAR_FADE,
            "RIDGE": RIDGE}


def _as_of(as_of) -> pd.Timestamp:
    """as_of as a UTC time. None means now."""
    if as_of is None:
        return pd.Timestamp.now(tz="UTC")
    ts = pd.Timestamp(as_of)
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


def _frame(rows) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=list(COLUMNS["minute_probs"]))
    return df.astype(COLUMNS["minute_probs"]).reset_index(drop=True)


def bucket_of(minutes) -> np.ndarray:
    """The bucket of minutes in one match: 0 (0 minutes), 1 (1-59), 2 (60-89) or 3 (90)."""
    m = np.asarray(minutes, dtype=float)
    return np.select([m <= 0, m < 60, m < 90], [0, 1, 2], 3)


def season_of(gameweeks: pd.DataFrame) -> str | None:
    """The season of a gameweeks table, for example "2026-27". Step 2b's tables have a season column.
    For step 2's tables: the season starts in the year of the GW1 deadline (August)."""
    if "season" in gameweeks and gameweeks["season"].notna().any():
        return str(gameweeks["season"].dropna().iloc[0])
    first = gameweeks["deadline_time"].dropna().min() if len(gameweeks) else pd.NaT
    if pd.isna(first):
        return None
    year = first.year if first.month >= 7 else first.year - 1
    return f"{year}-{str(year + 1)[2:]}"


def as_of_gameweek(gameweeks: pd.DataFrame) -> int | None:
    """The first gameweek that is not finished: the next gameweek. None after the last gameweek."""
    open_gws = gameweeks.loc[~gameweeks["finished"].fillna(False), "gameweek"]
    return None if open_gws.empty else int(open_gws.min())


# ---------- 1. history ----------

def player_keys(player_ids: pd.Series, codes: dict[int, int]) -> pd.Series:
    """One key per player across seasons: FPL's player code. A player with no known code gets
    minus his player ID: then only this season's matches count for him."""
    ids = pd.to_numeric(player_ids).astype("Int64")
    code = ids.map(lambda p: codes.get(int(p)) if pd.notna(p) else None)
    return pd.to_numeric(code).fillna(-ids.astype("float64")).astype("Int64")


def observations(pg: pd.DataFrame, season: str) -> pd.DataFrame:
    """One row per player per club match whose bucket is known: key, season, gameweek, bucket, minutes.
    pg: player_gameweeks rows (step 2 or step 2b) with a key column. A double gameweek gives two rows
    when both matches have the same bucket for sure (0 minutes, or 90 in each). Else it is left out."""
    pg = pg[pg["key"].notna() & pg["minutes"].notna() & (pg["n_fixtures"].fillna(0) >= 1)]
    n = pg["n_fixtures"].astype(int).to_numpy()
    m = pg["minutes"].astype(float).to_numpy()
    known = (n == 1) | (m == 0) | (m == 90 * n)
    pg, n, m = pg[known], n[known], m[known]
    per_match = m / n
    out = pd.DataFrame({
        "key": np.repeat(pg["key"].astype("int64").to_numpy(), n),
        "season": season,
        "gameweek": np.repeat(pg["gameweek"].astype("int64").to_numpy(), n),
        "bucket": np.repeat(bucket_of(per_match), n),
        "minutes": np.repeat(per_match, n),
    })
    return out


@dataclass
class History:
    """Each player's shares of the four buckets, made from his past matches (see summarise)."""
    season: str | None  # the season the predictions are for
    table: pd.DataFrame  # indexed by key: recent_0..3, long_0..3, last, last_minutes, matches, minutes_1_59, minutes_60_89
    newest: dict = field(default_factory=dict)  # season -> newest gameweek in the history (for the look-ahead check)
    league_minutes: tuple = LEAGUE_MINUTES  # league average minutes in 1-59 and in 60-89, from the history


def summarise(obs: pd.DataFrame, season: str | None) -> History:
    """The three rules for each player (key) in obs:
    - recent_0..3 and long_0..3: his shares of the buckets. A match counts 0.5 ** (newer matches / half-life),
      and LAST_SEASON_WEIGHT if it is from an earlier season. Each share starts with a few matches of NEW_PLAYER.
    - last and last_minutes: the bucket and minutes of his most recent match. matches: his matches in the history.
    - minutes_1_59, minutes_60_89: his average minutes in these buckets (long-run weights), pulled toward the
      league average with BUCKET_MINUTES_PRIOR matches."""
    cols = [f"recent_{i}" for i in range(4)] + [f"long_{i}" for i in range(4)]
    if obs.empty:
        empty = pd.DataFrame(columns=cols + ["last", "last_minutes", "matches", "minutes_1_59", "minutes_60_89"])
        return History(season, empty.rename_axis("key"))
    obs = obs.sort_values(["season", "gameweek"], kind="stable").reset_index(drop=True)
    newer = obs.groupby("key").cumcount(ascending=False).to_numpy(float)  # 0 = his most recent match
    season_weight = np.where(obs["season"].to_numpy() != season, LAST_SEASON_WEIGHT, 1.0)
    onehot = np.eye(4)[obs["bucket"].to_numpy(int)]
    keys = obs["key"].to_numpy()
    prior = np.asarray(NEW_PLAYER, dtype=float)
    weight = {"recent": 0.5 ** (newer / SHORT_HALF_LIFE) * season_weight,
              "long": 0.5 ** (newer / LONG_HALF_LIFE) * season_weight}
    out = {}
    for name, prior_matches in (("recent", SHORT_PRIOR_MATCHES), ("long", LONG_PRIOR_MATCHES)):
        counts = pd.DataFrame(onehot * weight[name][:, None], index=keys).groupby(level=0).sum()
        shares = (counts.to_numpy() + prior_matches * prior) / (counts.sum(axis=1).to_numpy()[:, None] + prior_matches)
        for i in range(4):
            out[f"{name}_{i}"] = pd.Series(shares[:, i], index=counts.index)
    table = pd.DataFrame(out)
    last = obs.loc[newer == 0].set_index("key")
    table["last"] = last["bucket"].reindex(table.index).astype(int)
    table["last_minutes"] = last["minutes"].reindex(table.index)
    table["matches"] = obs.groupby("key").size().reindex(table.index)
    league_minutes = []
    for b, col, default in ((1, "minutes_1_59", LEAGUE_MINUTES[0]), (2, "minutes_60_89", LEAGUE_MINUTES[1])):
        in_b = obs["bucket"].to_numpy() == b
        league = float(obs.loc[in_b, "minutes"].mean()) if in_b.any() else default
        w = np.where(in_b, weight["long"], 0.0)
        wb = pd.Series(w, index=keys).groupby(level=0).sum()
        mb = pd.Series(w * obs["minutes"].to_numpy(), index=keys).groupby(level=0).sum()
        table[col] = ((mb + BUCKET_MINUTES_PRIOR * league) / (wb + BUCKET_MINUTES_PRIOR)).reindex(table.index)
        league_minutes.append(league)
    newest = obs.groupby("season")["gameweek"].max().astype(int).to_dict()
    return History(season, table.rename_axis("key"), newest, tuple(league_minutes))


def features(history: History, keys) -> np.ndarray:
    """The 13 rule values for each key, in FEATURES order: log recent shares (4), log long-run shares (4),
    and the last match's bucket as 5 yes/no values (none, 0, 1-59, 60-89, 90).
    A key with no history gets a new player's shares and "none"."""
    t = history.table.reindex(pd.Index(keys, dtype="int64"))
    prior = np.asarray(NEW_PLAYER, dtype=float)
    recent = np.array(t[[f"recent_{i}" for i in range(4)]], dtype=float)  # a copy: pandas gives read-only views
    long = np.array(t[[f"long_{i}" for i in range(4)]], dtype=float)
    missing = np.isnan(recent[:, 0])
    recent[missing], long[missing] = prior, prior
    last = t["last"].to_numpy(float)
    last = np.where(np.isnan(last), -1, last).astype(int)
    return np.hstack([np.log(recent), np.log(long), np.eye(5)[last + 1]])


def bucket_minutes(history: History, keys) -> np.ndarray:
    """minutes_1_59 and minutes_60_89 for each key. A key with no history gets the league averages."""
    t = history.table.reindex(pd.Index(keys, dtype="int64"))
    out = np.array(t[["minutes_1_59", "minutes_60_89"]], dtype=float)
    for j in range(2):
        out[np.isnan(out[:, j]), j] = history.league_minutes[j]
    return out


# ---------- 2. the formula ----------

def design(feature_values: np.ndarray, horizon) -> np.ndarray:
    """The formula's inputs: the 13 rule values and a constant, then the same 14 times NEAR_FADE ** horizon.
    horizon: gameweeks ahead (0 = the next gameweek). One number, or one per row."""
    n = len(feature_values)
    near = np.broadcast_to(NEAR_FADE ** np.asarray(horizon, dtype=float), (n,))[:, None]
    base = np.hstack([feature_values, np.ones((n, 1))])
    return np.hstack([base, base * near])


def _softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def apply_formula(weights: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The four chances (0, 1-59, 60-89, 90) for each row of the design x. weights: one column per bucket
    1-59, 60-89 and 90. Bucket 0 is the reference (its weights are 0)."""
    return _softmax(np.hstack([np.zeros((len(x), 1)), x @ weights]))


def fit_formula(x: np.ndarray, outcome: np.ndarray, ridge: float = RIDGE, max_rounds: int = 50) -> np.ndarray:
    """Fit the formula's weights: multinomial logistic regression, Newton's method, with a small ridge
    penalty. outcome: the real bucket (0 to 3) of each row. Returns weights (inputs x 3)."""
    n, d = x.shape
    y = np.eye(4)[np.asarray(outcome, dtype=int)][:, 1:]
    w = np.zeros((d, 3))
    for _ in range(max_rounds):
        p = apply_formula(w, x)[:, 1:]
        grad = x.T @ (p - y) / n + ridge * w
        hess = np.empty((3 * d, 3 * d))
        for a in range(3):
            for b in range(a, 3):
                s = p[:, a] * ((a == b) - p[:, b])
                block = (x * s[:, None]).T @ x / n
                hess[a * d:(a + 1) * d, b * d:(b + 1) * d] = block
                hess[b * d:(b + 1) * d, a * d:(a + 1) * d] = block
        hess += ridge * np.eye(3 * d)
        step = np.linalg.solve(hess, grad.T.reshape(-1)).reshape(3, d).T
        w -= step
        if np.max(np.abs(step)) < 1e-9:
            return w
    raise RuntimeError(f"The minutes formula did not settle after {max_rounds} rounds.")


@dataclass
class Formula:
    """The formula's weights and where they come from (weights.json)."""
    weights: np.ndarray  # len(DESIGN) x 3
    seasons: list[str]  # the past seasons it was fitted on
    rows: int  # player-matches used for the fit
    made_at: str
    settings: dict


def load_formula(path: Path = WEIGHTS_FILE) -> Formula:
    """Read weights.json. It must be made with the settings in this file and the inputs in DESIGN."""
    if not Path(path).exists():
        raise FileNotFoundError(f"No formula weights at {path}. Run: python -m src.fpl.model.minutes.tune")
    raw = json.loads(Path(path).read_text())
    if raw.get("inputs") != DESIGN:
        raise ValueError("weights.json has other inputs than model.py. Run: python -m src.fpl.model.minutes.tune")
    if raw.get("settings") != settings():
        raise ValueError("weights.json was made with other settings than model.py. "
                         "Run: python -m src.fpl.model.minutes.tune")
    weights = np.array([raw["weights"][c] for c in PROB_COLUMNS[1:]], dtype=float).T
    return Formula(weights=weights, seasons=list(raw["seasons"]), rows=int(raw["rows"]),
                   made_at=str(raw["made_at"]), settings=raw["settings"])


def save_formula(weights: np.ndarray, seasons: list[str], rows: int, path: Path = WEIGHTS_FILE) -> None:
    """Write weights.json (tune.py does this)."""
    payload = {
        "about": "Step 3b minutes formula. Made by: python -m src.fpl.model.minutes.tune. Do not edit by hand.",
        "made_at": pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%MZ"),
        "seasons": seasons, "rows": int(rows), "settings": settings(), "inputs": DESIGN,
        "weights": {c: [round(float(v), 6) for v in weights[:, j]] for j, c in enumerate(PROB_COLUMNS[1:])},
    }
    Path(path).write_text(json.dumps(payload, indent=1) + "\n")


def chances(formula: Formula, history: History, keys, horizon) -> np.ndarray:
    """The four chances for each key, before FPL's flags. horizon: gameweeks ahead (one number or one per key)."""
    return apply_formula(formula.weights, design(features(history, keys), horizon))


# ---------- 3. this season's history and the public table ----------

def player_codes(data_dir: Path = load.DATA_DIR) -> dict[int, int]:
    """player_id -> player_code for this season, from every saved player list (step 2.1).
    The code is a fixed label, so the time limit does not apply."""
    p = load.players(data_dir=data_dir).dropna(subset=["player_id", "player_code"])
    return dict(zip(p["player_id"].astype(int), p["player_code"].astype(int)))


def earlier_seasons(season: str | None, data_dir: Path = load.DATA_DIR) -> pd.DataFrame:
    """Observations from the saved past seasons that ended before this season (step 2b), keyed by player code."""
    parts = []
    for s in past.saved_seasons(data_dir):
        if season is not None and s >= season:
            continue
        pg = past.player_gameweeks(s, data_dir=data_dir)
        parts.append(observations(pg.assign(key=pg["player_code"]), s))
    return pd.concat(parts, ignore_index=True) if parts else observations(
        pd.DataFrame(columns=["key", "gameweek", "n_fixtures", "minutes"]), season or "")


def this_season_history(tables: dict[str, pd.DataFrame], codes: dict[int, int], earlier: pd.DataFrame) -> History:
    """The history for this season's predictions: this season's finished gameweeks (step 2, as of the
    tables' time) and the earlier seasons' observations."""
    season = season_of(tables["gameweeks"])
    pg = tables["player_gameweeks"]
    now = observations(pg.assign(key=player_keys(pg["player_id"], codes)), season)
    return summarise(pd.concat([earlier, now], ignore_index=True), season)


def club_gameweeks(fixtures: pd.DataFrame, as_of: pd.Timestamp, first_gameweek: int) -> pd.DataFrame:
    """Each club's future gameweeks: team_id, gameweek, kickoff (the club's first future kickoff in it).
    A match is future if it has not kicked off at as_of. Matches with no gameweek (postponed) are left out."""
    fx = fixtures[~fixtures["finished"].fillna(False) & fixtures["gameweek"].notna()]
    fx = fx[fx["kickoff_time"].isna() | (fx["kickoff_time"] > as_of)]
    fx = fx[fx["gameweek"] >= first_gameweek]
    sides = pd.concat([fx[["gameweek", "kickoff_time"]].assign(team_id=fx["home_team_id"]),
                       fx[["gameweek", "kickoff_time"]].assign(team_id=fx["away_team_id"])], ignore_index=True)
    sides = sides.dropna(subset=["team_id"])
    out = sides.groupby(["team_id", "gameweek"], as_index=False).agg(kickoff=("kickoff_time", "min"))
    return out.astype({"team_id": "int64", "gameweek": "int64"})


def newest_list(players: pd.DataFrame) -> pd.DataFrame:
    """The newest saved player list in step 2's players table (one row per player)."""
    if players.empty:
        return players
    newest = players[players["saved_at"] == players["saved_at"].max()]
    return newest.drop_duplicates("player_id", keep="last").reset_index(drop=True)


def target_rows(tables: dict[str, pd.DataFrame], as_of) -> pd.DataFrame:
    """The rows of minute_probs: each player in the newest player list, with each future gameweek in which
    his club plays. Columns: player_id, team_id, gameweek, kickoff (the club's first future kickoff in it)."""
    when = _as_of(as_of)
    next_gw = as_of_gameweek(tables["gameweeks"])
    plist = newest_list(tables["players"])
    cols = ["player_id", "team_id", "gameweek", "kickoff"]
    if next_gw is None or plist.empty:
        return pd.DataFrame(columns=cols)
    clubs = club_gameweeks(tables["fixtures"], when, next_gw)
    rows = plist[["player_id", "team_id"]].dropna().astype("int64").merge(clubs, on="team_id")
    return rows.sort_values(["player_id", "gameweek"]).reset_index(drop=True)[cols]


def predict(tables: dict[str, pd.DataFrame], history: History, formula: Formula, as_of,
            codes: dict[int, int]) -> pd.DataFrame:
    """minute_probs from step 2 tables (gameweeks, fixtures, players, player_gameweeks, all as of one time).
    One row per player in the newest player list, per future gameweek in which his club plays.
    codes: player_id -> player_code, the same as for the history."""
    rows = target_rows(tables, as_of)
    if rows.empty:
        return _frame([])
    plist = newest_list(tables["players"])
    keys = player_keys(rows["player_id"], codes)
    horizon = (rows["gameweek"] - as_of_gameweek(tables["gameweeks"])).to_numpy(float)
    p = chances(formula, history, keys.astype("int64"), horizon)
    cap = flags.caps(plist, rows, tables["gameweeks"])
    p = flags.apply_caps(p, cap)
    minutes = bucket_minutes(history, keys.astype("int64"))
    out = rows[["player_id", "gameweek"]].copy()
    for j, col in enumerate(PROB_COLUMNS):
        out[col] = p[:, j]
    out["minutes_1_59"], out["minutes_60_89"] = minutes[:, 0], minutes[:, 1]
    out["expected_minutes"] = p[:, 1] * minutes[:, 0] + p[:, 2] * minutes[:, 1] + p[:, 3] * 90.0
    return _frame(out)


def load_tables(as_of=None, data_dir: Path = load.DATA_DIR) -> dict[str, pd.DataFrame]:
    """The four step 2 tables that the model uses, as of one time."""
    return {
        "gameweeks": load.gameweeks(as_of, data_dir),
        "fixtures": load.fixtures(as_of, data_dir),
        "players": load.players(as_of, data_dir),
        "player_gameweeks": load.player_gameweeks(as_of, data_dir),
    }


def minute_probs(as_of=None, data_dir: Path = load.DATA_DIR) -> pd.DataFrame:
    """One row per player per future gameweek in which his club plays: player_id, gameweek, p_0, p_1_59,
    p_60_89, p_90 (they add up to 1), expected_minutes, minutes_1_59, minutes_60_89.
    The chances are for each match: in a double gameweek they apply to each of the two matches.
    Uses only data that existed at as_of (None = now). The players are those in the newest player list."""
    when = _as_of(as_of)
    tables = load_tables(as_of, data_dir)
    season = season_of(tables["gameweeks"])
    codes = player_codes(data_dir)
    history = this_season_history(tables, codes, earlier_seasons(season, data_dir))
    return predict(tables, history, load_formula(), when, codes)
