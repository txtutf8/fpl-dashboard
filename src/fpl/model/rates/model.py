"""Step 3c: player rates. For each player, his rates per 90 minutes and his shares of his team's xG and xA.

The step file is docs/steps/step-3c-rates.md.

Method:
1. History. Each player's past matches in which he played (minutes > 0): this season (step 2) and the saved
   past seasons (step 2b), joined by FPL's stable player code (step 2.1). Matches he missed do not count:
   they say nothing about his rates (owner, 29 Nov 2026).
2. Weights. A match counts half after HALF_LIFE newer matches that he played. An earlier season counts
   EARLIER_SEASON_WEIGHT (1.0: the back-test found no gain from a lower weight; the half-life already fades it).
3. Rates. Each rate is a weighted sum divided by a weighted sum, started with PRIOR_MATCHES[...] matches at the
   average of his position (shrinkage). So a player with little data gets a rate close to his position's average.
   - xg_share, xa_share: his xG (xA) divided by his team's xG (xA) while he was on the pitch.
     "Team xG while on the pitch" = the team's xG in the match x his minutes / 90.
   - bonus_90, saves_90, cards_90: per 90 minutes. cards_90 = card points lost: yellow cards + 3 x red cards.
   - Defensive actions per 90, counted as FPL counts them for his position now: defenders clearances, blocks,
     interceptions and tackles (CBIT); midfielders and forwards also recoveries (CBIRT). Goalkeepers get none.
4. Finishing factor: 1.0 for all players (Settings.finishing_prior_xg is None). The check tests a factor
   (goals + FINISHING_TEST_XG) / (xG + FINISHING_TEST_XG), over all his saved matches with xG, with no time weights.
   It is pulled hard toward 1.0, because most of the gap between goals and xG is luck. Its gain in the back-test
   is within chance, and it is worse this season, so it is not used (29 Nov 2026). The column stays.
   FPL's xG includes penalties (every missed penalty has xG 0.79 or more), and the data has no penalty goals,
   so goals and xG both include penalties.
5. Defensive-contribution chance: the count in a match follows a negative binomial curve with mean
   (defensive actions per 90 x minutes / 90) and spread DC_SPREAD. dc_prob_90 is the chance to reach FPL's
   threshold (DC_THRESHOLD) in 90 minutes. dc_prob_60_89 uses DC_MINUTES_60_89 minutes: players taken off
   between 60 and 89 minutes reach the threshold less often than their minutes suggest (2025/26 data).

No look-ahead: the tables come from steps 2 and 2b with as_of. Past seasons count only when they ended before
this season. The player code and the position are fixed labels within a season, so they may come from any
saved player list.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load, past


@dataclass
class Settings:
    """The model's settings. Chosen with back-tests on past seasons (2023/24 to 2025/26): see the step file.
    `python -m src.fpl.model.rates.tune` repeats the tests."""
    half_life: float = 20  # a match counts half after 20 newer matches that he played
    earlier_season_weight: float = 1.0  # a match of an earlier season counts fully (0.5 was worse)
    prior_matches: dict = field(default_factory=lambda: {  # each rate starts with this many matches at the position average
        "xg": 5.0, "xa": 5.0, "bonus": 20.0, "saves": 10.0, "cards": 20.0, "dc": 2.0})
    finishing_prior_xg: float | None = None  # None: finishing factor 1.0 for all (the test found no clear gain)
    dc_spread: float = 8.0  # negative binomial size of the defensive actions count (lower = more spread)
    dc_minutes_60_89: float = 65.0  # the minutes that give the chance in a 60-89-minute match (2025/26 data)


SETTINGS = Settings()
DC_THRESHOLD = {"DEF": 10, "MID": 12, "FWD": 12}  # FPL: 2 points at 10 CBIT (defenders) or 12 CBIRT (MID, FWD)
POSITIONS = ("GK", "DEF", "MID", "FWD")
RETURN_EFFECT = False  # tested in the check (players back from absence): it does not lower the error
FINISHING_TEST_XG = 40.0  # the finishing factor that the check tests: it starts with 40 xG of average finishing

# rate name -> (numerator column, denominator column) in the observations
RATES = {
    "xg": ("xg", "on_pitch_xg"), "xa": ("xa", "on_pitch_xa"),
    "bonus": ("bonus", "matches"), "saves": ("saves", "matches"), "cards": ("cards", "matches"),
    "dc_def": ("dc_def", "matches"), "dc_att": ("dc_att", "matches"),
}
PRIOR_OF = {"xg": "xg", "xa": "xa", "bonus": "bonus", "saves": "saves", "cards": "cards", "dc_def": "dc", "dc_att": "dc"}

COLUMNS = {
    "player_rates": {
        "player_id": "Int64", "as_of_gameweek": "Int64", "position": "string",
        "xg_share": "float64", "xa_share": "float64", "finishing_factor": "float64",
        "dc_prob_90": "float64", "dc_prob_60_89": "float64",
        "bonus_90": "float64", "saves_90": "float64", "cards_90": "float64", "minutes_sample": "float64",
    },
}
RATE_COLUMNS = list(COLUMNS["player_rates"])[3:]
OBS_COLUMNS = ["key", "season", "gameweek", "player_id", "team_id", "position", "n_fixtures", "minutes", "matches",
               "on_pitch_xg", "on_pitch_xa", "xg", "xa", "goals", "bonus", "saves", "cards", "dc_def", "dc_att"]


def _as_of(as_of) -> pd.Timestamp:
    """as_of as a UTC time. None means now."""
    if as_of is None:
        return pd.Timestamp.now(tz="UTC")
    ts = pd.Timestamp(as_of)
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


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


def player_keys(player_ids: pd.Series, codes: dict[int, int]) -> pd.Series:
    """One key per player across seasons: FPL's player code. A player with no known code gets
    minus his player ID: then only this season's matches count for him."""
    ids = pd.to_numeric(player_ids).astype("Int64")
    code = ids.map(lambda p: codes.get(int(p)) if pd.notna(p) else None)
    return pd.to_numeric(code).fillna(-ids.astype("float64")).astype("Int64")


# ---------- 1. history ----------

def observations(pg: pd.DataFrame, season: str) -> pd.DataFrame:
    """One row per player per gameweek in which he played (minutes > 0), with OBS_COLUMNS.
    pg: player_gameweeks rows of ONE season (step 2 or step 2b) with a key and a position column.
    The team's xG and xA come from all its players' rows in that gameweek. In a double gameweek the stats are
    summed, and the team's xG while he was on the pitch is the team's xG x minutes / (90 x matches)."""
    pg = pg[pg["n_fixtures"].fillna(0) >= 1]
    stats = pd.DataFrame({c: pd.to_numeric(pg[c], errors="coerce").astype("float64")
                          for c in ("xg", "xa", "goals", "bonus", "saves", "yellow_cards", "red_cards",
                                    "cbit", "tackles", "recoveries", "minutes", "n_fixtures")}, index=pg.index)
    team = pd.DataFrame({"gameweek": pd.to_numeric(pg["gameweek"]).astype("float64"),
                         "team_id": pd.to_numeric(pg["team_id"]).astype("float64"),
                         "xg": stats["xg"], "xa": stats["xa"]}, index=pg.index)
    sums = team.groupby(["gameweek", "team_id"])[["xg", "xa"]].sum(min_count=1)
    joined = team[["gameweek", "team_id"]].join(sums, on=["gameweek", "team_id"])
    team_xg, team_xa = joined["xg"], joined["xa"]  # empty when the player has no club for the gameweek
    on = stats["minutes"] / (90.0 * stats["n_fixtures"])
    position = pg["position"].astype("string") if "position" in pg else pd.Series(pd.NA, index=pg.index, dtype="string")
    out = pd.DataFrame({
        "key": pg["key"], "season": season, "gameweek": pg["gameweek"], "player_id": pg["player_id"],
        "team_id": pg["team_id"], "position": position, "n_fixtures": stats["n_fixtures"],
        "minutes": stats["minutes"], "matches": stats["minutes"] / 90.0,
        "on_pitch_xg": team_xg * on, "on_pitch_xa": team_xa * on,
        "xg": stats["xg"], "xa": stats["xa"], "goals": stats["goals"], "bonus": stats["bonus"], "saves": stats["saves"],
        "cards": stats["yellow_cards"] + 3 * stats["red_cards"],
        "dc_def": stats["cbit"] + stats["tackles"], "dc_att": stats["cbit"] + stats["tackles"] + stats["recoveries"],
    })
    out = out[out["key"].notna() & (out["minutes"] > 0)]
    out = out.astype({"key": "int64", "gameweek": "int64"})
    return out.reset_index(drop=True)[OBS_COLUMNS]


def empty_observations() -> pd.DataFrame:
    return pd.DataFrame({c: pd.Series(dtype="float64") for c in OBS_COLUMNS}).astype(
        {"key": "int64", "gameweek": "int64", "season": "object", "position": "string"})


@dataclass
class History:
    """Each player's weighted sums (see summarise) and the position averages."""
    season: str | None  # the season the rates are for
    table: pd.DataFrame  # indexed by key: <rate>_num, <rate>_den, <rate>_now_num, <rate>_now_den, goals, xg, minutes
    averages: dict  # rate -> position -> average rate (sum of numerators / sum of denominators)
    on_pitch_per_match: dict  # "xg", "xa": the league's team xG (xA) per 90 minutes on the pitch
    newest: dict = field(default_factory=dict)  # season -> newest gameweek in the history (for the look-ahead check)
    settings: Settings = field(default_factory=Settings)


def summarise(obs: pd.DataFrame, season: str | None, settings: Settings = SETTINGS) -> History:
    """The weighted sums for each player (key) in obs, the position averages and the league values.
    - <rate>_num, <rate>_den: sums with weights 0.5 ** (newer matches / half-life), and the earlier-season weight.
    - <rate>_now_num, <rate>_now_den: plain sums over this season (the baseline "season average").
    - goals, xg: plain sums over all matches with xG (the finishing factor). minutes: all minutes in the history."""
    if obs.empty:
        cols = [f"{r}_{p}" for r in RATES for p in ("num", "den", "now_num", "now_den")] + ["goals", "xg", "minutes"]
        return History(season, pd.DataFrame(columns=cols, dtype="float64").rename_axis("key"),
                       {r: {} for r in RATES}, {"xg": np.nan, "xa": np.nan}, {}, settings)
    obs = obs.sort_values(["season", "gameweek"], kind="stable").reset_index(drop=True)
    keys = obs["key"].to_numpy()
    newer = obs.groupby("key").cumcount(ascending=False).to_numpy(float)  # 0 = his most recent match
    is_now = obs["season"].to_numpy() == season
    w = 0.5 ** (newer / settings.half_life) * np.where(is_now, 1.0, settings.earlier_season_weight)
    pos = obs["position"].astype("object").fillna("").to_numpy()
    cols, averages = {}, {}
    for rate, (num, den) in RATES.items():
        x, e = obs[num].to_numpy(float), obs[den].to_numpy(float)
        ok = ~(np.isnan(x) | np.isnan(e))
        x0, e0 = np.where(ok, x, 0.0), np.where(ok, e, 0.0)
        cols[f"{rate}_num"], cols[f"{rate}_den"] = w * x0, w * e0
        cols[f"{rate}_now_num"], cols[f"{rate}_now_den"] = np.where(is_now, x0, 0.0), np.where(is_now, e0, 0.0)
        averages[rate] = {}
        for p in POSITIONS:
            sel = ok & (pos == p)
            if e0[sel].sum() > 0:
                averages[rate][p] = float(x0[sel].sum() / e0[sel].sum())
        if e0.sum() > 0:
            averages[rate]["all"] = float(x0.sum() / e0.sum())
    with_xg = ~obs["xg"].isna().to_numpy()
    cols["goals"] = np.where(with_xg, obs["goals"].to_numpy(float), 0.0)
    cols["xg"] = np.where(with_xg, obs["xg"].to_numpy(float), 0.0)
    cols["minutes"] = obs["minutes"].to_numpy(float)
    table = pd.DataFrame(cols, index=keys).groupby(level=0).sum().rename_axis("key")
    on_pitch = {}
    for r in ("xg", "xa"):
        e = obs[RATES[r][1]].to_numpy(float)
        ok = ~np.isnan(e) & ~obs[r].isna().to_numpy()
        m = obs["matches"].to_numpy(float)[ok].sum()
        on_pitch[r] = float(e[ok].sum() / m) if m > 0 else np.nan
    newest = obs.groupby("season")["gameweek"].max().astype(int).to_dict()
    return History(season, table, averages, on_pitch, newest, settings)


# ---------- 2. rates ----------

def _nb_tail(mean: np.ndarray, size: float, threshold: np.ndarray) -> np.ndarray:
    """P(count >= threshold) for a negative binomial count with this mean and size (size inf: Poisson)."""
    mean = np.asarray(mean, dtype=float)
    threshold = np.broadcast_to(np.asarray(threshold, dtype=int), mean.shape)
    if mean.size == 0:
        return mean.copy()
    if np.isinf(size):
        p, q = np.exp(-mean), None
    else:
        q = size / (size + mean)
        p = q ** size
    below = np.zeros_like(mean)
    for k in range(int(threshold.max(initial=0))):
        below += np.where(k < threshold, p, 0.0)
        p = p * mean / (k + 1) if np.isinf(size) else p * (k + size) / (k + 1) * (1 - q)
    return np.clip(1 - below, 0.0, 1.0)


def dc_chance(dc_90, minutes, position, settings: Settings = SETTINGS) -> np.ndarray:
    """The chance to reach FPL's defensive-contribution threshold in a match of this many minutes.
    dc_90: defensive actions per 90 minutes, counted for the position. Goalkeepers: 0."""
    dc_90 = np.asarray(dc_90, dtype=float)
    pos = np.broadcast_to(np.asarray(position, dtype=object), dc_90.shape)
    threshold = np.array([DC_THRESHOLD.get(p, 0) for p in pos.ravel()], dtype=int).reshape(dc_90.shape)
    mean = np.nan_to_num(dc_90) * np.asarray(minutes, dtype=float) / 90.0
    p = _nb_tail(mean, settings.dc_spread, np.maximum(threshold, 1))
    return np.where(threshold > 0, p, 0.0)


def _average(history: History, rate: str, positions: np.ndarray) -> np.ndarray:
    avg = history.averages.get(rate, {})
    fallback = avg.get("all", 0.0)
    return np.array([avg.get(p, fallback) for p in positions], dtype=float)


def rates(history: History, keys, positions, baseline: bool = False) -> pd.DataFrame:
    """The rates for each key (RATE_COLUMNS, in order), for players in these positions (GK, DEF, MID, FWD).
    A key with no history gets his position's averages, a finishing factor of 1.0 and minutes_sample 0.
    baseline: also dc_90 (defensive actions per 90), goals_hist and xg_hist (his goals and xG in the history, for the
    finishing test), and base_xg_share, base_xa_share, base_bonus_90, base_saves_90, base_cards_90, base_dc_90:
    the plain season average of this season (empty if he has no minutes this season)."""
    s = history.settings
    keys = pd.Index(np.asarray(keys, dtype="int64"))
    pos = np.asarray(pd.Series(positions, dtype="object").fillna("").to_numpy(), dtype=object)
    t = history.table.reindex(keys).fillna(0.0)
    out = pd.DataFrame(index=range(len(keys)))
    raw = {}
    for rate in RATES:
        prior = s.prior_matches[PRIOR_OF[rate]]
        if rate in ("xg", "xa"):  # the prior is in team xG (xA) on the pitch: matches x the league's per match
            per_match = history.on_pitch_per_match.get(rate, np.nan)
            prior = prior * (per_match if per_match > 0 else 1.0)
        num, den = t[f"{rate}_num"].to_numpy(float), t[f"{rate}_den"].to_numpy(float)
        raw[rate] = (num + prior * _average(history, rate, pos)) / (den + prior)
        if baseline:
            now_den = t[f"{rate}_now_den"].to_numpy(float)
            with np.errstate(invalid="ignore", divide="ignore"):
                raw[f"base_{rate}"] = np.where(now_den > 0, t[f"{rate}_now_num"].to_numpy(float) / now_den, np.nan)
    is_gk, is_def = pos == "GK", pos == "DEF"
    dc_90 = np.where(is_gk, 0.0, np.where(is_def, raw["dc_def"], raw["dc_att"]))
    out["xg_share"], out["xa_share"] = raw["xg"], raw["xa"]
    if s.finishing_prior_xg is None:
        out["finishing_factor"] = 1.0
    else:
        k = s.finishing_prior_xg
        out["finishing_factor"] = (t["goals"].to_numpy(float) + k) / (t["xg"].to_numpy(float) + k)
    out["dc_prob_90"] = dc_chance(dc_90, 90.0, pos, s)
    out["dc_prob_60_89"] = dc_chance(dc_90, s.dc_minutes_60_89, pos, s)
    out["bonus_90"] = raw["bonus"]
    out["saves_90"] = np.where(is_gk, raw["saves"], 0.0)
    out["cards_90"] = raw["cards"]
    out["minutes_sample"] = t["minutes"].to_numpy(float)
    if baseline:
        out["dc_90"] = dc_90
        out["goals_hist"], out["xg_hist"] = t["goals"].to_numpy(float), t["xg"].to_numpy(float)
        for r in ("xg", "xa", "bonus", "cards"):
            out[f"base_{r}_share" if r in ("xg", "xa") else f"base_{r}_90"] = raw[f"base_{r}"]
        out["base_saves_90"] = np.where(is_gk, raw["base_saves"], 0.0)
        out["base_dc_90"] = np.where(is_gk, 0.0, np.where(is_def, raw["base_dc_def"], raw["base_dc_att"]))
    return out


# ---------- 3. this season and the public table ----------

def player_codes(data_dir: Path = load.DATA_DIR) -> dict[int, int]:
    """player_id -> player_code for this season, from every saved player list (step 2.1).
    The code is a fixed label, so the time limit does not apply."""
    p = load.players(data_dir=data_dir).dropna(subset=["player_id", "player_code"])
    return dict(zip(p["player_id"].astype(int), p["player_code"].astype(int)))


def player_positions(data_dir: Path = load.DATA_DIR) -> dict[int, str]:
    """player_id -> position for this season, from the newest saved list that has the player.
    FPL does not change a position within a season, so the time limit does not apply."""
    p = load.players(data_dir=data_dir).dropna(subset=["player_id", "position"])
    p = p.sort_values("saved_at", kind="stable")
    return dict(zip(p["player_id"].astype(int), p["position"].astype(str)))


def past_positions(season: str, data_dir: Path = load.DATA_DIR) -> dict[int, str]:
    """player_id -> position in a past season (step 2b's past_players)."""
    p = past.players(season, data_dir=data_dir).dropna(subset=["player_id", "position"])
    return dict(zip(p["player_id"].astype(int), p["position"].astype(str)))


def past_observations(season: str, data_dir: Path = load.DATA_DIR, as_of=None) -> pd.DataFrame:
    """Observations of one past season (step 2b), keyed by player code."""
    pg = past.player_gameweeks(season, as_of=as_of, data_dir=data_dir)
    positions = past_positions(season, data_dir)
    pg = pg.assign(key=pg["player_code"], position=pg["player_id"].map(positions))
    return observations(pg, season)


def earlier_seasons(season: str | None, data_dir: Path = load.DATA_DIR) -> pd.DataFrame:
    """Observations from the saved past seasons that ended before this season (step 2b)."""
    parts = [past_observations(s, data_dir) for s in past.saved_seasons(data_dir) if season is None or s < season]
    parts = [p for p in parts if not p.empty]
    return pd.concat(parts, ignore_index=True) if parts else empty_observations()


def this_season_observations(pg: pd.DataFrame, season: str | None, codes: dict[int, int],
                             positions: dict[int, str]) -> pd.DataFrame:
    """Observations of this season (step 2's player_gameweeks), keyed by player code where it is known."""
    pg = pg.assign(key=player_keys(pg["player_id"], codes), position=pg["player_id"].map(positions))
    return observations(pg, season or "")


def newest_list(players: pd.DataFrame) -> pd.DataFrame:
    """The newest saved player list in step 2's players table (one row per player)."""
    if players.empty:
        return players
    newest = players[players["saved_at"] == players["saved_at"].max()]
    return newest.drop_duplicates("player_id", keep="last").reset_index(drop=True)


def _frame(df: pd.DataFrame) -> pd.DataFrame:
    df = pd.DataFrame(df, columns=list(COLUMNS["player_rates"]))
    return df.astype(COLUMNS["player_rates"]).reset_index(drop=True)


def predict(plist: pd.DataFrame, history: History, codes: dict[int, int], next_gameweek: int | None) -> pd.DataFrame:
    """player_rates for each player in a player list (step 2's players rows, one per player)."""
    plist = plist.dropna(subset=["player_id"])
    if plist.empty:
        return _frame(pd.DataFrame())
    keys = player_keys(plist["player_id"], codes).astype("int64")
    r = rates(history, keys, plist["position"].astype("object").to_numpy())
    out = pd.DataFrame({"player_id": plist["player_id"].to_numpy(), "as_of_gameweek": next_gameweek,
                        "position": plist["position"].to_numpy()})
    out = pd.concat([out, r[RATE_COLUMNS]], axis=1)
    return _frame(out.sort_values("player_id"))


def load_tables(as_of=None, data_dir: Path = load.DATA_DIR) -> dict[str, pd.DataFrame]:
    """The three step 2 tables that the model uses, as of one time."""
    return {"gameweeks": load.gameweeks(as_of, data_dir), "players": load.players(as_of, data_dir),
            "player_gameweeks": load.player_gameweeks(as_of, data_dir)}


def history_at(tables: dict[str, pd.DataFrame], codes: dict[int, int], positions: dict[int, str],
               earlier: pd.DataFrame, settings: Settings = SETTINGS) -> History:
    """The history for this season's rates: this season's finished gameweeks (as of the tables' time) and the
    earlier seasons' observations."""
    season = season_of(tables["gameweeks"])
    now = this_season_observations(tables["player_gameweeks"], season, codes, positions)
    return summarise(pd.concat([earlier, now], ignore_index=True) if len(earlier) else now, season, settings)


def player_rates(as_of=None, data_dir: Path = load.DATA_DIR) -> pd.DataFrame:
    """One row per player in the newest player list at as_of (None = now), with COLUMNS["player_rates"].
    Uses only data that existed at as_of."""
    tables = load_tables(_as_of(as_of), data_dir)
    season = season_of(tables["gameweeks"])
    codes = player_codes(data_dir)
    history = history_at(tables, codes, player_positions(data_dir), earlier_seasons(season, data_dir))
    return predict(newest_list(tables["players"]), history, codes, as_of_gameweek(tables["gameweeks"]))
