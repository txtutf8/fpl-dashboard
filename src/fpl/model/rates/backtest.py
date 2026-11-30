"""Step 3c back-test: make the rates with only the data from before each deadline, then compare with what happened.

For this season (step 2) and for each past season (step 2b), for each gameweek N:
1. Load the player stats as of the GW N deadline. The loaders hide GW N and later.
2. Make the history (this season's finished gameweeks and the seasons before it) and the rates.
3. Targets: each match that a player played in GW N to GW N + HORIZON - 1 (the next 4 gameweeks).
4. Predicted xG = his xG share x his team's xG while he was on the pitch (the real team xG and his real minutes).
   So the test judges the rates only. Team strength (step 3a) and minutes (step 3b) are tested in their own steps.
   Per-90 rates: predicted = rate x real minutes / 90.
5. Baseline "the season average": his own plain rate this season so far, with no shrinkage and no past seasons.
   Players with no minutes this season have no baseline: they are left out of the comparison.

Errors (lower is better): the typical error (RMSE) of each player's total over the next 4 gameweeks.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load, past

from . import model

FIRST_GAMEWEEK = 5  # the comparison starts at GW5, as in steps 3a and 3b
HORIZON = 4  # the next 4 gameweeks
MARGIN_SE = 3  # calibration: chance can move a group's real rate this many standard errors
CAL_EDGES = np.linspace(0, 1, 11)
REPEAT_MIN_XG = 2.0  # repeat test: players with at least 2 xG in each half of the season
GAP_CLASSES = ((1, 1, "1"), (2, 3, "2–3"), (4, 7, "4–7"), (8, 99, "8+"))  # matches missed
MATCHES_BACK = 3  # the return test looks at the first 3 matches after an absence

# stat -> (real value, model rate, baseline rate, what the rate multiplies, positions it applies to)
STATS = {
    "xg": ("xg", "xg_share", "base_xg_share", "on_pitch_xg", None),
    "xa": ("xa", "xa_share", "base_xa_share", "on_pitch_xa", None),
    "bonus": ("bonus", "bonus_90", "base_bonus_90", "matches", None),
    "saves": ("saves", "saves_90", "base_saves_90", "matches", ("GK",)),
    "cards": ("cards", "cards_90", "base_cards_90", "matches", None),
    "dc": ("dc", "dc_90", "base_dc_90", "matches", ("DEF", "MID", "FWD")),
}
NEW_SIGNING_RATES = {"xg": "xg_share", "xa": "xa_share", "bonus": "bonus_90", "dc": "dc_90"}  # step 3b.1
STAT_NAMES = {"xg": "xG", "xa": "xA", "bonus": "Bonus", "saves": "Saves", "cards": "Card points",
              "dc": "Defensive actions"}


@dataclass
class Season:
    """Where one season's data comes from. this_season() uses step 2, past_season() uses step 2b."""
    name: str
    stats_at: Callable  # as_of -> observations of this season, as known at that time
    deadline: Callable  # gameweek -> its deadline (KeyError if it has none)
    truth: pd.DataFrame  # observations with no time limit: what happened
    club_matches: pd.DataFrame  # each player's club matches (0 minutes too): key, team_id, gameweek, minutes
    gameweeks: list[int]
    earlier: pd.DataFrame  # observations from the seasons before this one
    prices_at: Callable = lambda as_of: pd.Series(dtype="float64")  # as_of -> player_id -> price known then


def _club_matches(pg: pd.DataFrame, keys: pd.Series) -> pd.DataFrame:
    """Single-match gameweeks of each player at his club, 0 minutes included (the return test needs them).
    Double gameweeks are left out, as in step 3b.1's first look."""
    pg = pg.assign(key=keys)
    pg = pg[(pg["n_fixtures"] == 1) & pg["key"].notna() & pg["team_id"].notna() & pg["minutes"].notna()]
    return pd.DataFrame({"key": pg["key"].astype("int64"), "team_id": pg["team_id"].astype("int64"),
                         "gameweek": pg["gameweek"].astype("int64"), "minutes": pg["minutes"].astype(float)})


def this_season(data_dir: Path = load.DATA_DIR) -> Season:
    """This season, from step 2. Past seasons join by player code."""
    gws = load.gameweeks(data_dir=data_dir)
    name = model.season_of(gws) or "this season"
    codes, positions = model.player_codes(data_dir), model.player_positions(data_dir)
    pg = load.player_gameweeks(data_dir=data_dir)

    first = load.players(data_dir=data_dir).dropna(subset=["player_id", "price"]).sort_values("saved_at", kind="stable")
    first = first.drop_duplicates("player_id", keep="first").set_index("player_id")["price"]

    def prices_at(as_of):
        """The price in the newest list at as_of. Before the first list (28 Nov 2026): the first saved price."""
        lists = load.players(as_of, data_dir).dropna(subset=["player_id"]).sort_values("saved_at", kind="stable")
        return lists.drop_duplicates("player_id", keep="last").set_index("player_id")["price"].combine_first(first)

    return Season(name=name,
                  stats_at=lambda as_of: model.this_season_observations(
                      load.player_gameweeks(as_of, data_dir), name, codes, positions, load.players(as_of, data_dir),
                      load.gameweeks(as_of, data_dir)),
                  deadline=lambda gw: load.deadline(gw, data_dir),
                  truth=model.this_season_observations(pg, name, codes, positions),
                  club_matches=_club_matches(pg, model.player_keys(pg["player_id"], codes)),
                  gameweeks=sorted(gws["gameweek"].astype(int)), earlier=model.earlier_seasons(name, data_dir),
                  prices_at=prices_at)


def past_season(season: str, data_dir: Path = load.DATA_DIR) -> Season:
    """A past season, from step 2b. Every row has a player code."""
    gws = past.gameweeks(season, data_dir=data_dir)
    positions = model.past_positions(season, data_dir)
    prices = model.past_prices(season, data_dir)
    pg = past.player_gameweeks(season, data_dir=data_dir)

    def with_info(rows):
        rows = rows.assign(key=rows["player_code"], position=rows["player_id"].map(positions))
        return rows.merge(prices, on=["player_id", "gameweek"], how="left")

    def stats_at(as_of):
        return model.observations(with_info(past.player_gameweeks(season, as_of, data_dir)), season)

    def prices_at(as_of):
        known = prices[prices["gameweek"] <= _gameweek_at(gws, as_of)].sort_values("gameweek", kind="stable")
        return known.drop_duplicates("player_id", keep="last").set_index("player_id")["price"]

    return Season(name=season, stats_at=stats_at, deadline=lambda gw: past.deadline(season, gw, data_dir),
                  truth=model.observations(with_info(pg), season),
                  club_matches=_club_matches(pg, pg["player_code"]), gameweeks=sorted(gws["gameweek"].astype(int)),
                  earlier=model.earlier_seasons(season, data_dir), prices_at=prices_at)


def _gameweek_at(gameweeks: pd.DataFrame, as_of) -> int:
    """The newest gameweek whose deadline is at or before as_of (its prices are known then); 0 if none."""
    known = gameweeks.loc[gameweeks["deadline_time"] <= pd.Timestamp(as_of), "gameweek"]
    return int(known.max()) if len(known) else 0


def run(season: Season, first_gameweek: int = FIRST_GAMEWEEK, horizon: int = HORIZON,
        settings: model.Settings = model.SETTINGS) -> pd.DataFrame:
    """The back-test of one season. One row per player per match he played in GW N to GW N + horizon - 1.

    Columns: season, made_for (the deadline's gameweek N), gameweek, newest (the newest gameweek of this season in
    the history: must be below made_for), key, player_id, position, n_fixtures, minutes, matches, on_pitch_xg,
    on_pitch_xa, the real xg, xa, goals, bonus, saves, cards, dc (defensive actions, counted for his position);
    the model's RATE_COLUMNS and dc_90; price_now (his price at the deadline) and pos_xg_share, pos_xa_share,
    pos_bonus_90, pos_dc_90 (the rates that start from the position's average, for step 3b.1's test); the baseline's base_xg_share, base_xa_share, base_bonus_90, base_saves_90,
    base_cards_90, base_dc_90."""
    parts = []
    truth = season.truth
    pos = truth["position"].astype("object").fillna("").to_numpy()
    truth = truth.assign(dc=np.where(pos == "DEF", truth["dc_def"], np.where(pos == "GK", np.nan, truth["dc_att"])))
    for gw in season.gameweeks:
        if gw < first_gameweek:
            continue
        try:
            as_of = season.deadline(gw)
        except KeyError:  # a gameweek with no matches has no deadline
            continue
        target = truth[(truth["gameweek"] >= gw) & (truth["gameweek"] < gw + horizon)]
        if target.empty:
            continue
        now = season.stats_at(as_of)
        obs = pd.concat([season.earlier, now], ignore_index=True) if len(season.earlier) else now
        history = model.summarise(obs, season.name, settings)
        prices = target["player_id"].map(season.prices_at(as_of)).to_numpy(float)
        r = model.rates(history, target["key"].to_numpy(), target["position"].astype("object").to_numpy(), baseline=True,
                        prices=prices)
        start = model.rates(history, target["key"].to_numpy(), target["position"].astype("object").to_numpy(),
                            baseline=True)  # step 3b.1's comparison: the start at the position's average
        rows = target.drop(columns=["season", "team_id", "dc_def", "dc_att", "price"]).reset_index(drop=True)
        rows["price_now"] = prices
        for col in NEW_SIGNING_RATES.values():
            rows[f"pos_{col}"] = start[col].to_numpy()
        rows.insert(0, "newest", history.newest.get(season.name, 0))
        rows.insert(0, "made_for", gw)
        rows.insert(0, "season", season.name)
        parts.append(pd.concat([rows, r], axis=1))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def backtest(data_dir: Path = load.DATA_DIR, first_gameweek: int = FIRST_GAMEWEEK,
             settings: model.Settings = model.SETTINGS) -> pd.DataFrame:
    """The back-test of this season (step 2). See run() for the columns."""
    return run(this_season(data_dir), first_gameweek, HORIZON, settings)


def training_seasons(data_dir: Path = load.DATA_DIR) -> list[str]:
    """The past seasons that are back-tested: every saved season with a saved season before it.
    The oldest saved season (2022/23, xG from GW16 only) gives history only."""
    saved = past.saved_seasons(data_dir)
    return [s for s in saved if any(t < s for t in saved)]


def backtest_past(seasons: list[str] | None = None, data_dir: Path = load.DATA_DIR, first_gameweek: int = 1,
                  settings: model.Settings = model.SETTINGS) -> tuple[pd.DataFrame, dict[str, Season]]:
    """The back-test of past seasons (step 2b), from GW1, in one table. Also the seasons (for the return and
    repeat tests). seasons: None = training_seasons()."""
    seasons = training_seasons(data_dir) if seasons is None else seasons
    loaded = {s: past_season(s, data_dir) for s in seasons}
    parts = [run(loaded[s], first_gameweek, HORIZON, settings) for s in seasons]
    parts = [p for p in parts if not p.empty]
    return (pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()), loaded


# ---------- errors ----------

def windows(bt: pd.DataFrame, stat: str, finishing_xg: float = model.FINISHING_TEST_XG) -> pd.DataFrame:
    """Each player's total over the next 4 gameweeks, per deadline: real, model, baseline (empty if he has none).
    For xG also goals (real) and goals_model (projected goals with a finishing factor that starts with
    finishing_xg xG of average finishing; "model" is then the projected goals without a factor)."""
    real, rate, base, exposure, positions = STATS[stat]
    b = bt.dropna(subset=[real, exposure])
    if stat == "xg":
        b = b.assign(finishing_test=(b["goals_hist"] + finishing_xg) / (b["xg_hist"] + finishing_xg))
    if positions is not None:
        b = b[b["position"].isin(positions)]
    t = pd.DataFrame({"season": b["season"], "made_for": b["made_for"], "key": b["key"], "real": b[real],
                      "model": b[rate] * b[exposure], "base": b[base] * b[exposure]})
    if stat == "xg":
        t["goals"], t["goals_model"] = b["goals"], b[rate] * b[exposure] * b["finishing_test"]
    g = t.groupby(["season", "made_for", "key"])
    out = g[[c for c in t.columns if c not in ("season", "made_for", "key", "base")]].sum()
    out["base"] = g["base"].sum(min_count=1).where(g["base"].count() == g.size())
    return out.reset_index()


def compare(bt: pd.DataFrame, stat: str) -> dict:
    """The errors of one stat: n (player-deadlines), model (all of them), and on the player-deadlines with a
    baseline: n_base, model_base, base."""
    if bt.empty:
        return {"n": 0, "model": np.nan, "n_base": 0, "model_base": np.nan, "base": np.nan}
    w = windows(bt, stat)
    wb = w.dropna(subset=["base"])

    def rmse(pred, real):
        return float(np.sqrt(((pred - real) ** 2).mean())) if len(real) else np.nan

    return {"n": len(w), "model": rmse(w["model"], w["real"]), "n_base": len(wb),
            "model_base": rmse(wb["model"], wb["real"]), "base": rmse(wb["base"], wb["real"])}


def finishing(bt: pd.DataFrame, finishing_xg: float = model.FINISHING_TEST_XG) -> dict:
    """Projected goals over the next 4 gameweeks, with and without the finishing factor (the factor starts with
    finishing_xg xG of average finishing). Returns n, with, without (RMSE), and z: the gain (mean squared error
    without - with) in standard errors. The standard error treats each player's windows as one group,
    because his windows overlap. z >= 2: the factor lowers the error by more than chance."""
    if bt.empty:
        return {"n": 0, "with": np.nan, "without": np.nan, "z": np.nan}
    w = windows(bt, "xg", finishing_xg).dropna(subset=["goals"])
    gain = (w["model"] - w["goals"]) ** 2 - (w["goals_model"] - w["goals"]) ** 2
    by_player = gain.groupby(w["key"]).sum()
    se = float(np.sqrt(len(by_player)) * by_player.std() / len(w)) if len(by_player) > 1 else np.nan
    return {"n": len(w), "with": float(np.sqrt(((w["goals_model"] - w["goals"]) ** 2).mean())),
            "without": float(np.sqrt(((w["model"] - w["goals"]) ** 2).mean())),
            "z": float(gain.mean() / se) if se and se > 0 else np.nan}


def repeat_test(truth: pd.DataFrame, min_xg: float = REPEAT_MIN_XG, split: int = 19) -> dict:
    """How much of the gap between goals and xG repeats from the first half of a season (GW1 to GW19) to the
    second half (GW20 on). Players with at least min_xg xG in each half.
    share = the slope b in: second-half goals - xG = b x (first-half goals / xG - 1) x second-half xG.
    b = 1: the whole gap repeats (skill). b = 0: none of it repeats (luck)."""
    t = truth.dropna(subset=["xg"])
    h1 = t[t["gameweek"] <= split].groupby("key")[["goals", "xg"]].sum()
    h2 = t[t["gameweek"] > split].groupby("key")[["goals", "xg"]].sum()
    j = h1.join(h2, lsuffix="_1", rsuffix="_2", how="inner")
    j = j[(j["xg_1"] >= min_xg) & (j["xg_2"] >= min_xg)]
    if j.empty:
        return {"players": 0, "share": np.nan, "y": np.array([]), "z": np.array([])}
    y = (j["goals_2"] - j["xg_2"]).to_numpy()
    z = ((j["goals_1"] / j["xg_1"] - 1) * j["xg_2"]).to_numpy()
    return {"players": len(j), "share": float((y * z).sum() / (z ** 2).sum()), "y": y, "z": z}


def pooled_share(results: list[dict]) -> float:
    y = np.concatenate([r["y"] for r in results]) if results else np.array([])
    z = np.concatenate([r["z"] for r in results]) if results else np.array([])
    return float((y * z).sum() / (z ** 2).sum()) if len(z) and (z ** 2).sum() > 0 else np.nan


# ---------- players back from absence ----------

def absences(club_matches: pd.DataFrame) -> pd.DataFrame:
    """For each match a player played at his club: gap (the 0-minute club matches just before it, for a player
    who played 60+ minutes in 4 of the 5 club matches before the gap) and back (1 = his first match back,
    2, 3; 0 = not a return). control: a regular starter (60+ minutes in 4 of his last 5 club matches) who played
    the match before, and is not in his first matches back. Columns: key, gameweek, gap, back, control."""
    rows = []
    cm = club_matches.sort_values(["key", "team_id", "gameweek"], kind="stable")
    for (key, _), g in cm.groupby(["key", "team_id"], sort=False):
        m, gws = g["minutes"].to_numpy(), g["gameweek"].to_numpy()
        gap, back, gap_len = 0, 0, 0
        for i in range(len(m)):
            if m[i] <= 0:
                gap += 1
                continue
            if gap > 0:
                before = m[max(0, i - gap - 5):i - gap]
                regular = len(before) == 5 and (before >= 60).sum() >= 4
                back, gap_len = (1, gap) if regular else (0, 0)
            elif back:
                back += 1
            if back > MATCHES_BACK:
                back, gap_len = 0, 0
            last5 = m[max(0, i - 5):i]
            control = back == 0 and gap == 0 and len(last5) == 5 and (last5 >= 60).sum() >= 4
            rows.append((key, gws[i], gap_len if back else 0, back, control))
            gap = 0
    return pd.DataFrame(rows, columns=["key", "gameweek", "gap", "back", "control"])


def gap_class(gap: pd.Series) -> pd.Series:
    out = pd.Series(pd.NA, index=gap.index, dtype="object")
    for low, high, label in GAP_CLASSES:
        out[(gap >= low) & (gap <= high)] = label
    return out


def return_rows(bt: pd.DataFrame, seasons: dict[str, Season]) -> pd.DataFrame:
    """The next-gameweek rows of the back-test (made_for = gameweek) with single matches, joined to absences.
    Columns of bt, plus gap, back, control, gap_class, real (xG + xA) and model (predicted xG + xA)."""
    if bt.empty:
        return pd.DataFrame()
    parts = []
    for name, s in seasons.items():
        a = absences(s.club_matches).assign(season=name)
        parts.append(a)
    a = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["season", "key", "gameweek"])
    b = bt[(bt["gameweek"] == bt["made_for"]) & (bt["n_fixtures"] == 1)].dropna(subset=["xg", "xa", "on_pitch_xg",
                                                                                         "on_pitch_xa"])
    b = b.merge(a, on=["season", "key", "gameweek"], how="inner")
    b["gap_class"] = gap_class(b["gap"])
    b["real"] = b["xg"] + b["xa"]
    b["model"] = b["xg_share"] * b["on_pitch_xg"] + b["xa_share"] * b["on_pitch_xa"]
    return b


def return_table(rr: pd.DataFrame) -> pd.DataFrame:
    """Real xG + xA against the model, for the first 3 matches back by absence length, and for the control group.
    ratio = real / model: 1.0 = the model's rate (made without a return effect) was right. se: its standard error."""
    rows = []
    groups = [("No absence (regular starters)", rr[rr["control"]])]
    groups += [(f"{label} missed", rr[(rr["back"] >= 1) & (rr["gap_class"] == label)]) for _, _, label in GAP_CLASSES]
    for label, g in groups:
        if g.empty:
            rows.append({"group": label, "cases": 0, "matches": 0, "real": np.nan, "model": np.nan, "ratio": np.nan,
                         "se": np.nan})
            continue
        model_sum = g["model"].sum()
        rows.append({"group": label, "cases": int((g["back"] == 1).sum()) if "missed" in label else len(g),
                     "matches": len(g), "real": g["real"].sum(), "model": model_sum,
                     "ratio": g["real"].sum() / model_sum if model_sum > 0 else np.nan,
                     "se": float(np.sqrt(((g["real"] - g["model"]) ** 2).sum()) / model_sum) if model_sum > 0 else np.nan})
    return pd.DataFrame(rows)


def return_effect_test(rr: pd.DataFrame) -> dict:
    """Would a return effect lower the error? Each season is predicted with factors (real / model per absence
    length) learned on the other seasons. Error: RMSE of xG + xA per match, on the first 3 matches back.
    Returns: matches, without, with, seasons_better (seasons where the error is lower), seasons."""
    ret = rr[rr["back"] >= 1].dropna(subset=["gap_class"])
    seasons = sorted(ret["season"].unique())
    if len(seasons) < 2:
        return {"matches": len(ret), "without": np.nan, "with": np.nan, "seasons_better": 0, "seasons": len(seasons)}
    adjusted, better = [], 0
    for s in seasons:
        train, test = ret[ret["season"] != s], ret[ret["season"] == s]
        sums = train.groupby("gap_class")[["real", "model"]].sum()
        factor = (sums["real"] / sums["model"]).to_dict()
        adj = test["model"] * test["gap_class"].map(factor).fillna(1.0).astype(float)
        adjusted.append(adj)
        if ((adj - test["real"]) ** 2).mean() < ((test["model"] - test["real"]) ** 2).mean():
            better += 1
    adj = pd.concat(adjusted).reindex(ret.index)
    return {"matches": len(ret), "without": float(np.sqrt(((ret["model"] - ret["real"]) ** 2).mean())),
            "with": float(np.sqrt(((adj - ret["real"]) ** 2).mean())), "seasons_better": better,
            "seasons": len(seasons)}


# ---------- defensive contributions ----------

def dc_calibration(bt: pd.DataFrame, bucket: str) -> pd.DataFrame:
    """Calibration of the defensive-contribution chance: "90" (90-minute matches, dc_prob_90) or "60-89"
    (dc_prob_60_89). Next-gameweek rows with one match and the stats. Groups by predicted chance (10% wide).
    Columns: group, matches, predicted, real, low, high (the group's range, widened by chance for small groups)."""
    b = bt[(bt["gameweek"] == bt["made_for"]) & (bt["n_fixtures"] == 1) & bt["position"].isin(list(model.DC_THRESHOLD))]
    b = b.dropna(subset=["dc"])
    if bucket == "90":
        b, chance = b[b["minutes"] >= 90], "dc_prob_90"
    else:
        b, chance = b[(b["minutes"] >= 60) & (b["minutes"] < 90)], "dc_prob_60_89"
    # astype(float): with no rows, map() keeps the text type, and pandas 3.1 with pyarrow cannot compare it.
    hit = (b["dc"] >= b["position"].map(model.DC_THRESHOLD).astype(float)).astype(float)
    p = b[chance].astype(float)
    t = pd.DataFrame({"g": pd.cut(p.clip(upper=0.999999), CAL_EDGES, right=False), "chance": p, "hit": hit})
    t = t.groupby("g", observed=False).agg(matches=("chance", "size"), predicted=("chance", "mean"),
                                           real=("hit", "mean"))
    se = MARGIN_SE * np.sqrt(t["predicted"] * (1 - t["predicted"]) / t["matches"].where(t["matches"] > 0))
    t["low"] = np.minimum([i.left for i in t.index], t["predicted"] - se).clip(lower=0)
    t["high"] = np.maximum([i.right for i in t.index], t["predicted"] + se).clip(upper=1)
    t.index = [f"{round(i.left * 100)}–{round(i.right * 100)}%" for i in t.index]
    return t.rename_axis("group").reset_index()


# ---------- step 3b.1: new signings ----------

def new_signings(bt: pd.DataFrame) -> pd.DataFrame:
    """New signings' first 4 gameweeks: windows (each player's total over the next 4 gameweeks) at a deadline when
    he had no match in the history (minutes_sample 0). For xG, xA, bonus and defensive actions: the error (RMSE)
    when the rates start from his price band and position (the model), and from his position's average.
    Columns: stat, windows, model, position_average."""
    rows = []
    if bt.empty:
        return pd.DataFrame(columns=["stat", "windows", "model", "position_average"])
    for stat, col in NEW_SIGNING_RATES.items():
        real, _, _, exposure, positions = STATS[stat]
        b = bt[bt["minutes_sample"] == 0].dropna(subset=[real, exposure])
        if positions is not None:
            b = b[b["position"].isin(positions)]
        t = pd.DataFrame({"season": b["season"], "made_for": b["made_for"], "key": b["key"], "real": b[real],
                          "model": b[col] * b[exposure], "start": b[f"pos_{col}"] * b[exposure]})
        w = t.groupby(["season", "made_for", "key"])[["real", "model", "start"]].sum()
        rmse = lambda pred: float(np.sqrt(((w[pred] - w["real"]) ** 2).mean())) if len(w) else np.nan
        rows.append({"stat": stat, "windows": len(w), "model": rmse("model"), "position_average": rmse("start")})
    return pd.DataFrame(rows)
