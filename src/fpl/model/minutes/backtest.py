"""Steps 3b and 3b.1 back-test: predict each gameweek with only the data from before its deadline.

For this season (step 2) and for each past season (step 2b), for each gameweek N from first_gameweek on:
1. Load the player stats as of the GW N deadline. The loaders hide GW N and later.
2. Make the history: this season's finished gameweeks and the seasons before it, with the absences.
3. For each horizon h (0 = the next gameweek): predict the players with one match in GW N + h.
   A player's chances are made at the GW N deadline, so h gameweeks ahead. His position and price are
   those at the deadline (a player who joins later: his first known values). This season's saved lists start
   on 28 Nov 2026: earlier deadlines use the first saved price (a small look-ahead in the price only).
   FPL's flags are not in the back-test of past seasons: they have none. This season's lists start on
   28 Nov 2026; from then on, they mark absences as in the live model, but they do not cap the chances.
4. The baseline: "the same minutes as his last match". It gives his last match's bucket 100%.
5. Compare with the real minutes (loaded with no time limit).

Step 3b.2: the keepers of each team share one place (model.one_keeper, with the formula's keeper limit). And a label:
- club_t: the target is his match club_t (1 to CLUB_MATCHES) at a club he moved to: his newest match in the
  history was at another club, or his current spell at the club follows a spell at another club. 0 otherwise.

Step 3b.1 adds two labels from the real minutes (hindsight, for the tests only, never for predictions):
- after_gap, after_t: the target is match after_t (1 to 5) after an absence of after_gap matches. The rule is
  step 3b.1's first look: a regular starter (60+ minutes in 4 of his 5 club matches before the gap) misses
  matches, then plays again at the same club. Double gameweeks are left out. The first match back is the
  first match he plays, so after_t = 1 always has minutes; matches 2 to 5 can have 0 minutes.
- matches: his matches in the history. 0, 1 or 2 with no earlier season = a new player's first 3 matches.

The errors (lower is better):
- rps (ranked probability score): the buckets are in order, so a 60-89 forecast is less wrong for a
  90-minute match than a 0 forecast. 0 = perfect. The baseline can score it too.
- minutes_rmse: the typical error of expected minutes, in minutes.
- log_loss: punishes sure misses. The baseline cannot be scored (a sure miss is infinite).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load, past

from . import model

FIRST_GAMEWEEK = 5  # the step's back-test starts at GW5
HORIZONS = (0,)  # the check judges the next gameweek
MARGIN_SE = 3  # calibration: chance can move a group's real rate this many standard errors
CAL_EDGES = np.linspace(0, 1, 11)  # calibration groups: 0-10%, 10-20%, ..., 90-100%
CAL_BUCKETS = ("0", "1-59", "60-89", "90", "60+")
AFTER_MATCHES = 5  # step 3b.1: the 5 matches after an absence
NEW_MATCHES = 3  # step 3b.1: a new player's first 3 matches
CLUB_MATCHES = 10  # step 3b.2: a mover's first 10 matches at his new club


@dataclass
class Season:
    """Where one season's data comes from. this_season() uses step 2, past_season() uses step 2b."""
    name: str
    history_at: Callable  # as_of -> (this season's observations as known then, keys flagged in the newest list)
    deadline: Callable  # gameweek -> its deadline (KeyError if it has none)
    truth: pd.DataFrame  # player_gameweeks with no time limit: the real minutes
    gameweeks: list[int]
    earlier: pd.DataFrame  # observations from the seasons before this one
    key_of: Callable  # player_gameweeks rows -> player keys (see model.player_keys)
    info_at: Callable  # as_of -> player_id, position, price as known then (first known values for later players)
    club_of: Callable = lambda pg: pd.Series(None, index=pg.index, dtype="object")  # player_gameweeks rows -> club names


def _info(known: pd.DataFrame, first: pd.DataFrame) -> pd.DataFrame:
    """player_id -> position, price: the values known at the deadline, else the first known values."""
    cols = ["position", "price"]
    known = known.dropna(subset=["player_id"]).drop_duplicates("player_id", keep="last").set_index("player_id")[cols]
    first = first.dropna(subset=["player_id"]).drop_duplicates("player_id", keep="first").set_index("player_id")[cols]
    return known.combine_first(first)


def this_season(data_dir: Path = load.DATA_DIR) -> Season:
    """This season, from step 2. Past seasons join by player code."""
    gws = load.gameweeks(data_dir=data_dir)
    name = model.season_of(gws) or "this season"
    codes = model.player_codes(data_dir)
    positions = model.player_positions(data_dir)
    all_lists = load.players(data_dir=data_dir).sort_values("saved_at", kind="stable")

    def history_at(as_of):
        tables = {"gameweeks": load.gameweeks(as_of, data_dir), "players": load.players(as_of, data_dir),
                  "player_gameweeks": load.player_gameweeks(as_of, data_dir), "teams": load.teams(as_of, data_dir)}
        return model.this_season_observations(tables, codes), model.flagged_now(tables["players"], codes)

    def info_at(as_of):
        lists = load.players(as_of, data_dir).sort_values("saved_at", kind="stable")
        out = _info(lists[["player_id", "position", "price"]], all_lists[["player_id", "position", "price"]])
        fixed = pd.Series(positions, dtype="object")
        out["position"] = fixed.reindex(out.index).fillna(out["position"])
        return out

    names = model.club_names(load.teams(data_dir=data_dir))
    return Season(name=name, history_at=history_at, deadline=lambda gw: load.deadline(gw, data_dir),
                  truth=load.player_gameweeks(data_dir=data_dir), gameweeks=sorted(gws["gameweek"].astype(int)),
                  earlier=model.earlier_seasons(name, data_dir),
                  key_of=lambda pg: model.player_keys(pg["player_id"], codes), info_at=info_at,
                  club_of=lambda pg: model.with_club(pg, names))


def past_season(season: str, data_dir: Path = load.DATA_DIR) -> Season:
    """A past season, from step 2b. Every row has a player code. No FPL flags."""
    gws = past.gameweeks(season, data_dir=data_dir)
    every = past.players(season, data_dir=data_dir).sort_values("gameweek", kind="stable")
    names = model.club_names(past.teams(season, data_dir=data_dir))

    def history_at(as_of):
        pg = past.player_gameweeks(season, as_of, data_dir)
        return model.observations(pg.assign(key=pg["player_code"], club=model.with_club(pg, names)), season), frozenset()

    def info_at(as_of):
        known = past.players(season, as_of=as_of, data_dir=data_dir).sort_values("gameweek", kind="stable")
        return _info(known, every)

    return Season(name=season, history_at=history_at, deadline=lambda gw: past.deadline(season, gw, data_dir),
                  truth=past.player_gameweeks(season, data_dir=data_dir), gameweeks=sorted(gws["gameweek"].astype(int)),
                  earlier=model.earlier_seasons(season, data_dir),
                  key_of=lambda pg: pg["player_code"].astype("Int64"), info_at=info_at,
                  club_of=lambda pg: model.with_club(pg, names))


def after_absences(truth: pd.DataFrame) -> pd.DataFrame:
    """Hindsight labels (step 3b.1's first look): for each single-match gameweek of a player at his club,
    after_gap and after_t if it is one of the AFTER_MATCHES club matches after an absence (else 0).
    truth: player_gameweeks with key. Columns: key, gameweek, after_gap, after_t."""
    pg = truth[(truth["n_fixtures"] == 1) & truth["key"].notna() & truth["team_id"].notna() & truth["minutes"].notna()]
    pg = pg.sort_values(["key", "team_id", "gameweek"], kind="stable")
    keys, gws = pg["key"].astype("int64").to_numpy(), pg["gameweek"].astype("int64").to_numpy()
    m = pg["minutes"].astype(float).to_numpy()
    gap_out, t_out = np.zeros(len(pg), dtype=int), np.zeros(len(pg), dtype=int)
    team = pg["team_id"].astype("int64").to_numpy()
    edges = np.flatnonzero(np.r_[True, (keys[1:] != keys[:-1]) | (team[1:] != team[:-1]), True])
    for a, b in zip(edges[:-1], edges[1:]):
        i = a
        while i < b:
            if m[i] > 0:
                i += 1
                continue
            j = i
            while j < b and m[j] <= 0:
                j += 1
            before = m[max(a, i - 5):i]
            if j < b and len(before) == 5 and (before >= 60).sum() >= 4:
                for t in range(min(AFTER_MATCHES, b - j)):
                    gap_out[j + t], t_out[j + t] = j - i, t + 1
            i = j
    return pd.DataFrame({"key": keys, "gameweek": gws, "after_gap": gap_out, "after_t": t_out})


def club_state(obs: pd.DataFrame) -> pd.DataFrame:
    """Each key's club at the end of obs: club (of his newest match), spell (his matches in his current spell at
    that club) and moved (1 if a spell at another club comes before it). Indexed by key."""
    if not len(obs):
        return pd.DataFrame(columns=["club", "spell", "moved"]).rename_axis("key")
    o = obs.sort_values(["key", "season", "gameweek"], kind="stable").reset_index(drop=True)
    t = pd.DataFrame({"key": o["key"].to_numpy(), "club": model.filled_clubs(o), "spell": model.spells(o)})
    size = t.groupby("spell").size()
    g = t.groupby("key")
    last, first = g["spell"].last(), g["spell"].first()
    return pd.DataFrame({"club": g["club"].last(), "spell": last.map(size).astype(int),
                         "moved": (last > first).astype(int)}).rename_axis("key")


def club_labels(target_club, state: pd.DataFrame, keys) -> np.ndarray:
    """club_t for each target row (see the module text): his match number at a club he moved to, 1 to CLUB_MATCHES.
    target_club: the club of the target match. state: club_state of the history at the deadline."""
    st = state.reindex(pd.Index(np.asarray(keys, dtype="int64")))
    tc = pd.Series(target_club, dtype="object").fillna("").to_numpy(object)
    hc = st["club"].fillna("").to_numpy(object)
    known = (tc != "") & (hc != "")
    same = known & (tc == hc)
    t = np.where(same & (st["moved"].fillna(0).to_numpy() > 0), st["spell"].fillna(0).to_numpy() + 1, 0)
    t = np.where(known & ~same, 1, t)
    return np.where(t <= CLUB_MATCHES, t, 0).astype(int)


def keepers(rows: pd.DataFrame, formula: model.Formula | None) -> np.ndarray:
    """The four chances of back-test rows after step 3b.2's keeper rule (one keeper per team and match).
    The rows' own chances order the keepers. No caps: the back-test has no FPL flags."""
    p = rows[model.PROB_COLUMNS].to_numpy(float)
    if formula is None or formula.keeper_limit is None or "club" not in rows:
        return p
    return keeper_chances(rows, p, formula.keeper_limit)


def keeper_chances(rows: pd.DataFrame, p: np.ndarray, limit: float) -> np.ndarray:
    """p (the chances of back-test rows) after the keeper rule with this limit. Teams: club, made_for and gameweek."""
    club = rows["club"].astype("object")
    label = rows["made_for"].astype(str) + "|" + rows["gameweek"].astype(str) + "|" + club.fillna("").astype(str)
    group = np.where(club.notna().to_numpy(), label.to_numpy(object), None)
    return model.one_keeper(p, (rows["position"] == "GK").to_numpy(), group, 1 - p[:, 0], None, limit)


def run(season: Season, formula: model.Formula | None, first_gameweek: int = FIRST_GAMEWEEK,
        horizons=HORIZONS, with_features: bool = False, same_club: bool = model.SAME_CLUB,
        one_keeper: bool = True) -> pd.DataFrame:
    """The back-test of one season. One row per player per predicted match.

    Columns: season, made_for (the deadline's gameweek N), gameweek (the predicted gameweek N + h), horizon,
    as_of, newest (the newest gameweek of this season in the history: must be below made_for), player_id, key,
    position, price and band (price band, -1 if unknown) at the deadline, matches (his matches in the history), earlier (1 if he has a match
    in an earlier season), out_len, ret_len, since (his absence state at the deadline), minutes_1_59, minutes_60_89,
    p_0, p_1_59, p_60_89, p_90, expected_minutes (no chances if formula is None), base_bucket and
    base_minutes (the baseline: his last match; empty with no history), bucket and minutes (the real ones),
    after_gap and after_t (hindsight labels, see after_absences), club (the club of the target match) and club_t
    (step 3b.2: his match number at a club he moved to, see club_labels).
    with_features: also the raw history for tune.py: model.ROLE_COLUMNS (the role without absences) and the same
    with prefix "all_" (every match counts as his role, as in step 3b).
    same_club: step 3b.2's absence rule (see model.mark_absences). one_keeper: apply step 3b.2's keeper rule."""
    truth = season.truth[season.truth["n_fixtures"] == 1].dropna(subset=["minutes"])
    truth = truth.assign(key=season.key_of(truth), club=season.club_of(truth)).dropna(subset=["key"])
    labels = after_absences(season.truth.assign(key=season.key_of(season.truth)))
    truth = truth.merge(labels, on=["key", "gameweek"], how="left")
    truth[["after_gap", "after_t"]] = truth[["after_gap", "after_t"]].fillna(0).astype(int)
    earlier_keys = set(season.earlier["key"].astype("int64")) if len(season.earlier) else set()
    with_rows = set(truth["gameweek"].dropna().astype(int))
    parts = []
    for gw in season.gameweeks:
        if gw < first_gameweek:
            continue
        if not any(gw + h in with_rows for h in horizons):
            continue  # step 11a: no target row (a gameweek not played yet), so skip the slow history (same rows out)
        try:
            as_of = season.deadline(gw)
        except KeyError:  # a gameweek with no matches has no deadline
            continue
        now, flagged = season.history_at(as_of)
        obs = pd.concat([season.earlier, now], ignore_index=True)
        history = model.summarise(obs, season.name, flagged, same_club)
        clubs = club_state(obs)
        info = season.info_at(as_of)
        last_minutes = obs.sort_values(["season", "gameweek"], kind="stable").groupby("key")["minutes"].last()
        for h in horizons:
            target = truth[truth["gameweek"] == gw + h]
            if target.empty:
                continue
            keys = target["key"].astype("int64").to_numpy()
            position = target["player_id"].map(info["position"]).to_numpy(object)
            band = model.price_band(position, target["player_id"].map(info["price"]).to_numpy(float))
            raw = model.counts(history, keys)
            known = history.table.reindex(pd.Index(keys, dtype="int64"))
            row = pd.DataFrame({
                "season": season.name, "made_for": gw, "gameweek": gw + h, "horizon": h, "as_of": as_of,
                "newest": history.newest.get(season.name, 0), "player_id": target["player_id"].to_numpy(),
                "key": keys, "position": position, "price": target["player_id"].map(info["price"]).to_numpy(float),
                "band": band,
                "matches": known["matches"].fillna(0).to_numpy(int),
                "earlier": np.isin(keys, list(earlier_keys)).astype(int),
                "base_minutes": last_minutes.reindex(pd.Index(keys, dtype="int64")).to_numpy(float),
                "minutes": target["minutes"].astype(float).to_numpy(),
                "after_gap": target["after_gap"].to_numpy(int), "after_t": target["after_t"].to_numpy(int),
                "club": target["club"].to_numpy(object),
                "club_t": club_labels(target["club"].to_numpy(object), clubs, keys),
            })
            for col in model.STATE_COLUMNS:
                row[col] = raw[col].to_numpy()
            row["base_bucket"] = np.where(row["base_minutes"].isna(), np.nan, model.bucket_of(row["base_minutes"]))
            row["bucket"] = model.bucket_of(row["minutes"])
            mins = model.bucket_minutes(history, keys)
            row["minutes_1_59"], row["minutes_60_89"] = mins[:, 0], mins[:, 1]
            if formula is not None:
                priors = model.prior_shares(formula.new_player, position, band)
                f = model.features(history, keys, h, priors)
                add_chances(row, model.apply_formula(formula.weights, model.design(f, h)))
                if one_keeper:
                    add_chances(row, keepers(row, formula))
            if with_features:
                for col in model.ROLE_COLUMNS + [f"all_{c}" for c in model.ROLE_COLUMNS]:
                    row[col] = known[col].astype("float64").fillna(-1 if col.endswith("last") else 0).to_numpy()
            parts.append(row)
    if not parts:
        return pd.DataFrame()
    return pd.concat(parts, ignore_index=True)


def add_chances(rows: pd.DataFrame, p: np.ndarray) -> pd.DataFrame:
    """Put the four chances and expected_minutes into back-test rows (in place). Returns rows."""
    for j, col in enumerate(model.PROB_COLUMNS):
        rows[col] = p[:, j]
    rows["expected_minutes"] = p[:, 1] * rows["minutes_1_59"] + p[:, 2] * rows["minutes_60_89"] + p[:, 3] * 90.0
    return rows


def backtest(first_gameweek: int = FIRST_GAMEWEEK, horizons=HORIZONS, data_dir: Path = load.DATA_DIR,
             formula: model.Formula | None = None) -> pd.DataFrame:
    """The back-test of this season (step 2). See run() for the columns."""
    formula = formula or model.load_formula()
    return run(this_season(data_dir), formula, first_gameweek, horizons)


def training_seasons(data_dir: Path = load.DATA_DIR) -> list[str]:
    """The past seasons that the formula learns from: every saved season with a saved season before it.
    The oldest saved season (2022/23) gives history only: its early gameweeks have no history at all."""
    saved = past.saved_seasons(data_dir)
    return [s for s in saved if any(t < s for t in saved)]


def backtest_past(seasons: list[str] | None = None, horizons=HORIZONS, data_dir: Path = load.DATA_DIR,
                  formula: model.Formula | None = None, first_gameweek: int = 1, with_features: bool = False,
                  use_formula: bool = True, same_club: bool = model.SAME_CLUB, one_keeper: bool = True) -> pd.DataFrame:
    """The back-test of past seasons (step 2b), GW1 to GW38, in one table. See run() for the columns.
    seasons: None = training_seasons()."""
    seasons = training_seasons(data_dir) if seasons is None else seasons
    formula = (formula or model.load_formula()) if use_formula else None
    parts = [run(past_season(s, data_dir), formula, first_gameweek, horizons, with_features, same_club, one_keeper)
             for s in seasons]
    parts = [p for p in parts if not p.empty]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


# ---------- errors and calibration ----------

def rps(p: np.ndarray, bucket: np.ndarray) -> np.ndarray:
    """Ranked probability score per row: the squared gaps between the predicted and the real
    "at most this bucket" chances, averaged over the 3 cut points. 0 = perfect, 1 = sure and wrong."""
    cdf = np.cumsum(p, axis=1)[:, :3]
    real = np.cumsum(np.eye(4)[np.asarray(bucket, dtype=int)], axis=1)[:, :3]
    return ((cdf - real) ** 2).sum(axis=1) / 3


def _probs(bt: pd.DataFrame) -> np.ndarray:
    return bt[model.PROB_COLUMNS].to_numpy(float)


def errors(bt: pd.DataFrame) -> pd.DataFrame:
    """Errors of the model and the baseline (lower is better), on the rows where the baseline exists
    (players with at least one earlier match). Columns: n, rps, minutes_rmse, log_loss."""
    b = bt.dropna(subset=["base_bucket"])
    rows = {}
    if len(b):
        p = _probs(b)
        real = b["bucket"].to_numpy(int)
        rows["model"] = {"n": len(b), "rps": float(rps(p, real).mean()),
                         "minutes_rmse": float(np.sqrt(((b["expected_minutes"] - b["minutes"]) ** 2).mean())),
                         "log_loss": float(-np.log(np.clip(p[np.arange(len(b)), real], 1e-9, 1)).mean())}
        base = np.eye(4)[b["base_bucket"].to_numpy(int)]
        rows["baseline"] = {"n": len(b), "rps": float(rps(base, real).mean()),
                            "minutes_rmse": float(np.sqrt(((b["base_minutes"] - b["minutes"]) ** 2).mean())),
                            "log_loss": np.inf}
    return pd.DataFrame(rows).T


def calibration(bt: pd.DataFrame, bucket: str) -> pd.DataFrame:
    """Calibration of one bucket ("0", "1-59", "60-89", "90" or "60+"): rows grouped by predicted chance.
    Columns: group, matches, predicted (average chance), real (share that happened), low and high.
    A group is calibrated when its real rate is between low and high: the group's range (for example 70-80%),
    widened by chance (MARGIN_SE standard errors around the average prediction) for small groups."""
    if bucket == "60+":
        chance, happened = bt["p_60_89"] + bt["p_90"], bt["bucket"] >= 2
    else:
        j = CAL_BUCKETS.index(bucket)
        chance, happened = bt[model.PROB_COLUMNS[j]], bt["bucket"] == j
    t = pd.DataFrame({"g": pd.cut(chance.clip(upper=0.999999), CAL_EDGES, right=False), "chance": chance,
                      "happened": happened.astype(float)})
    t = t.groupby("g", observed=False).agg(matches=("chance", "size"), predicted=("chance", "mean"),
                                           real=("happened", "mean"))
    se = MARGIN_SE * np.sqrt(t["predicted"] * (1 - t["predicted"]) / t["matches"].where(t["matches"] > 0))
    t["low"] = np.minimum([i.left for i in t.index], t["predicted"] - se).clip(lower=0)
    t["high"] = np.maximum([i.right for i in t.index], t["predicted"] + se).clip(upper=1)
    t.index = [f"{round(i.left * 100)}–{round(i.right * 100)}%" for i in t.index]
    return t.rename_axis("group").reset_index()


# ---------- step 3b.1: players back from absence, and new players ----------

def given_play(bt: pd.DataFrame) -> pd.DataFrame:
    """The chances given that he plays: p_0 = 0, the three playing buckets scaled to add up to 1.
    For the first match back: it is the first match he plays, so only the split of his minutes is a fair test."""
    out = bt.copy()
    play = (1 - out["p_0"]).where(lambda s: s > 0, np.nan)
    for col in model.PROB_COLUMNS[1:]:
        out[col] = out[col] / play
    out["p_0"] = 0.0
    return out


def returns_table(bt: pd.DataFrame) -> pd.DataFrame:
    """Step 3b.1's first-look table with the model beside the real shares, one row per absence length.
    bt: next-gameweek back-test rows with after_gap and after_t. Columns: group, cases (first matches back),
    real_1, model_1 (60+ in the first match back, given he plays), real_2, model_2, real_3, model_3 (60+ in the
    2nd and 3rd match after the return), real_sub, model_sub (1-59 in the first match back, given he plays)."""
    rows = []
    cls = model.gap_class(bt["after_gap"])
    for j, (_, _, name) in enumerate(model.GAP_CLASSES):
        g = bt[(cls == j) & (bt["after_t"] >= 1)]
        first = given_play(g[g["after_t"] == 1])
        row = {"group": name, "cases": len(first)}
        row["real_1"] = float((first["bucket"] >= 2).mean()) if len(first) else np.nan
        row["model_1"] = float((first["p_60_89"] + first["p_90"]).mean()) if len(first) else np.nan
        for t in (2, 3):
            s = g[g["after_t"] == t]
            row[f"real_{t}"] = float((s["bucket"] >= 2).mean()) if len(s) else np.nan
            row[f"model_{t}"] = float((s["p_60_89"] + s["p_90"]).mean()) if len(s) else np.nan
        row["real_sub"] = float((first["bucket"] == 1).mean()) if len(first) else np.nan
        row["model_sub"] = float(first["p_1_59"].mean()) if len(first) else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def return_rows(bt: pd.DataFrame) -> pd.DataFrame:
    """The rows of the 5 matches after an absence, for calibration: matches 2 to 5 as they are, and the first
    match back given that he plays (see given_play)."""
    after = bt[bt["after_t"] >= 1]
    return pd.concat([given_play(after[after["after_t"] == 1]), after[after["after_t"] >= 2]], ignore_index=True)


def new_player_rows(bt: pd.DataFrame) -> pd.DataFrame:
    """A new player's first NEW_MATCHES matches: no match in an earlier season and fewer than 3 in this one."""
    return bt[(bt["earlier"] == 0) & (bt["matches"] < NEW_MATCHES)]


# ---------- step 3b.2: players after a club move, and keepers ----------

def mover_rows(bt: pd.DataFrame) -> pd.DataFrame:
    """A mover's first CLUB_MATCHES matches at his new club (club_t 1 to 10)."""
    return bt[bt["club_t"] >= 1] if "club_t" in bt else bt.iloc[:0]


def keeper_rows(bt: pd.DataFrame) -> pd.DataFrame:
    """The goalkeepers' rows."""
    return bt[bt["position"] == "GK"]


def keeper_limit(bt: pd.DataFrame) -> dict:
    """The keepers' limit (model.keeper_limit) from the real minutes of back-test rows at horizon 0."""
    b = bt[bt["horizon"] == 0] if "horizon" in bt else bt
    match = b["season"].astype(str) + "|" + b["gameweek"].astype(str)
    return model.keeper_limit(b["position"], b["minutes"], b["club"], match)


def keeper_sums(bt: pd.DataFrame) -> pd.Series:
    """The keepers' chances to play added up per team and match (one value per season, made_for, gameweek and club)."""
    k = keeper_rows(bt).dropna(subset=["club"])
    return (1 - k["p_0"]).groupby([k["season"], k["made_for"], k["gameweek"], k["club"]]).sum()
