"""Step 3d: the points engine. Projected FPL points for each player in each remaining gameweek.

Method (the step file is docs/steps/step-3d-points.md):
1. Rows. One row per player per future match (a double gameweek gives two rows). Each player in the newest
   player list (step 2) gets his club's matches (step 3a) in the gameweeks that step 3b gives him.
2. For each minute bucket (1-59, 60-89, 90 minutes), the points he scores if he plays that long:
   - Minutes in the bucket: 1-59 and 60-89 from step 3b (his average when he plays that long), 90 for 90.
   - Goals = his team's expected goals (step 3a) x PLAYER_GOALS_PER_GOAL (own goals are not his) x xg_share (step 3c)
     x minutes / 90 x finishing_factor x the bucket's factor for xG.
   - Assists = his team's expected goals x ASSISTS_PER_GOAL (FPL assists per team goal) x xa_share x minutes / 90
     x the bucket's factor for xA. Step 3c: xa_share is a share of team xA, and FPL gives more assists than xA.
   - Clean sheet (60+ minutes): the chance that the opponent scores 0 while he is on the pitch, Poisson with the
     opponent's expected goals x minutes / 90. At 90 minutes it is step 3a's clean-sheet chance.
   - Goals conceded (GK, DEF, any minutes): -1 per 2 goals conceded while on the pitch. The expected value
     of floor(goals / 2) on the same Poisson curve. FPL deducts at any minutes (the data shows it: see scoring.py).
   - Saves (GK): 1 point per 3 saves. Saves while on the pitch: Poisson with saves_90 x minutes / 90 x the factor.
   - Defensive contributions: 2 points x dc_prob_90 (90 minutes) or dc_prob_60_89 (60-89 minutes). 0 in 1-59.
   - Bonus: bonus_90 x minutes / 90 x the factor. Cards: -cards_90 x minutes / 90 x the factor.
   - Appearance: 1 point in 1-59 minutes, 2 points at 60+.
3. Weight each bucket's points by its chance (step 3b). The parts add up to xpts.
4. Step 3d.1: a range for each match (ranges.py: a simulation, team first) and a confidence label (confidence.py).
   They do not change xpts.

The bucket factors (step 3c, "Notes for step 3d"): players who play 1-59 minutes get more xG and cards per
minute, and half the bonus per minute; real / predicted by bucket in past seasons.

Not in the engine (small, or no data): penalties saved and missed, own goals, red-card bans after the match.
Market prices (step 8). The optimizer (step 6). A variant changes the settings (see variants.py).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load
from src.fpl.model import clock

from . import scoring

BUCKETS = ("1_59", "60_89", "90")  # the playing buckets; 0 minutes scores 0
PROB_COLUMNS = ["p_0", "p_1_59", "p_60_89", "p_90"]
PART_COLUMNS = ["pts_appearance", "pts_goals", "pts_assists", "pts_clean_sheet", "pts_saves", "pts_defensive",
                "pts_bonus", "pts_deductions"]
BUCKET_POINT_COLUMNS = ["pts_1_59", "pts_60_89", "pts_90"]  # points if he plays that long
# Step 3d.1: the range of his points in the match (ranges.py) and the confidence label (confidence.py)
RANGE_COLUMNS = ["xpts_sd", "xpts_p10", "xpts_p50", "xpts_p90", "p_6plus"]
LABEL_COLUMNS = ["confidence", "confidence_reason"]

COLUMNS = {
    "projections": {
        "variant": "string", "player_id": "Int64", "made_for_gameweek": "Int64", "target_gameweek": "Int64",
        "fixture_id": "Int64", "opponent_team_id": "Int64", "home": "Int64",
        **{c: "float64" for c in PROB_COLUMNS},
        **{c: "float64" for c in PART_COLUMNS},
        **{c: "float64" for c in BUCKET_POINT_COLUMNS},
        "xpts": "float64",
        **{c: "float64" for c in RANGE_COLUMNS},
        "confidence": "string", "confidence_reason": "string",
    },
    "value": {
        "player_id": "Int64", "made_for_gameweek": "Int64", "xpts_to_gw38": "float64",
        "replacement_xpts": "float64", "replacement_price": "float64", "pts_per_extra_m": "float64",
        "captain_share": "float64", "pts_per_extra_m_with_captain": "float64",
    },
}

# Step 3c's "Notes for step 3d": real / predicted per minute bucket (1-59, 60-89, 90), past seasons.
BUCKET_FACTORS = {
    "xg": [1.21, 0.95, 0.97],
    "xa": [1.20, 0.93, 1.00],
    "bonus": [0.46, 0.98, 1.05],
    "saves": [1.25, 0.69, 0.99],
    "cards": [2.01, 0.99, 0.87],
}
NO_BUCKET_FACTORS = {rate: [1.0, 1.0, 1.0] for rate in BUCKET_FACTORS}


@dataclass(frozen=True)
class Settings:
    """The engine's settings. A variant is a full set of settings (see variants.py and config/variants.json).
    The defaults are main's settings when this step was built (29 Nov 2026). Change config/variants.json, not
    these defaults: a running variant must not change."""
    player_goals_per_goal: float = 0.96  # goals by players per team goal: 4% are own goals (2022/23 to 2026/27)
    assists_per_goal: float = 0.90  # FPL assists per team goal: 0.90 in 2025/26, 0.89 in 2026/27 (GW1 to GW11)
    bucket_factors: dict = field(default_factory=lambda: {k: list(v) for k, v in BUCKET_FACTORS.items()})

    @classmethod
    def from_dict(cls, values: dict) -> "Settings":
        """Settings from a variant's "settings" in config/variants.json. Every setting must be there: a missing
        setting would take the code's default, and a later change of the default would change the variant."""
        names = set(cls.__dataclass_fields__)
        missing, unknown = names - set(values), set(values) - names
        if missing or unknown:
            raise ValueError(f"settings: missing {sorted(missing)}, unknown {sorted(unknown)}")
        factors = values["bucket_factors"]
        if set(factors) != set(BUCKET_FACTORS) or any(len(v) != 3 for v in factors.values()):
            raise ValueError(f"bucket_factors needs 3 numbers (1-59, 60-89, 90) for {sorted(BUCKET_FACTORS)}")
        return cls(player_goals_per_goal=float(values["player_goals_per_goal"]),
                   assists_per_goal=float(values["assists_per_goal"]),
                   bucket_factors={k: [float(x) for x in v] for k, v in factors.items()})

    def to_dict(self) -> dict:
        return asdict(self)


SETTINGS = Settings()


def _frame(table: str, df) -> pd.DataFrame:
    df = pd.DataFrame(df, columns=list(COLUMNS[table]))
    return df.astype(COLUMNS[table]).reset_index(drop=True)


def _as_of(as_of) -> pd.Timestamp:
    """as_of as a UTC time. None means now: the model clock (step 3e.1: the fixed clock during a save run)."""
    if as_of is None:
        return clock.now()
    ts = pd.Timestamp(as_of)
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


# ---------- 1. the rows ----------

def match_sides(match_predictions: pd.DataFrame) -> pd.DataFrame:
    """Two rows per match (step 3a), one per club: fixture_id, gameweek, team_id, opponent_team_id, home,
    goals_pred (the club's expected goals), conceded_pred (the opponent's), cs_prob (step 3a's clean-sheet chance).
    Matches with no gameweek (postponed, no new date) are left out: no gameweek can hold their points yet."""
    mp = match_predictions.dropna(subset=["gameweek", "home_team_id", "away_team_id"])
    home = pd.DataFrame({"fixture_id": mp["fixture_id"], "gameweek": mp["gameweek"], "team_id": mp["home_team_id"],
                         "opponent_team_id": mp["away_team_id"], "home": 1, "goals_pred": mp["home_goals_pred"],
                         "conceded_pred": mp["away_goals_pred"], "cs_prob": mp["home_cs_prob"]})
    away = pd.DataFrame({"fixture_id": mp["fixture_id"], "gameweek": mp["gameweek"], "team_id": mp["away_team_id"],
                         "opponent_team_id": mp["home_team_id"], "home": 0, "goals_pred": mp["away_goals_pred"],
                         "conceded_pred": mp["home_goals_pred"], "cs_prob": mp["away_cs_prob"]})
    sides = pd.concat([home, away], ignore_index=True)
    return sides.astype({"fixture_id": "int64", "gameweek": "int64", "team_id": "int64",
                         "opponent_team_id": "int64", "home": "int64"})


RATE_INPUTS = ["position", "xg_share", "xa_share", "finishing_factor", "dc_prob_90", "dc_prob_60_89", "bonus_90",
               "saves_90", "cards_90"]
MINUTE_INPUTS = PROB_COLUMNS + ["minutes_1_59", "minutes_60_89"]
# Step 3d.1: the inputs of the confidence label. They do not change xpts.
MINUTE_LABEL_INPUTS = ["history_matches", "absence_len", "match_back"]  # step 3b
RATE_LABEL_INPUTS = ["minutes_sample"]  # step 3c


def combine(sides: pd.DataFrame, minute_probs: pd.DataFrame, player_rates: pd.DataFrame,
            clubs: pd.Series) -> pd.DataFrame:
    """One row per player per match: the inputs of the engine.
    sides: match_sides(). minute_probs: step 3b (player_id, gameweek, chances, minutes per bucket).
    player_rates: step 3c (one row per player). clubs: player_id -> team_id (the newest player list).
    A player gets his club's matches in each gameweek that minute_probs gives him. In a double gameweek
    step 3b's chances apply to each match, so both rows get the same chances."""
    mins = minute_probs[["player_id", "gameweek"] + MINUTE_INPUTS + MINUTE_LABEL_INPUTS]
    mins = mins.dropna(subset=["player_id", "gameweek"])
    mins = mins.astype({"player_id": "int64", "gameweek": "int64"})
    mins = mins.assign(team_id=mins["player_id"].map(clubs)).dropna(subset=["team_id"])
    mins = mins.astype({"team_id": "int64"})
    rows = mins.merge(sides, on=["team_id", "gameweek"], how="inner")
    rt = player_rates.dropna(subset=["player_id"]).drop_duplicates("player_id", keep="last")
    rt = rt.astype({"player_id": "int64"}).set_index("player_id")[RATE_INPUTS + RATE_LABEL_INPUTS]
    rows = rows.join(rt, on="player_id", how="inner")
    return rows.sort_values(["player_id", "gameweek", "fixture_id"]).reset_index(drop=True)


# ---------- 2. the points ----------

def bucket_minutes(rows: pd.DataFrame) -> np.ndarray:
    """Minutes in each playing bucket (rows x 3): his average in 1-59 and in 60-89 (step 3b), and 90."""
    return np.column_stack([rows["minutes_1_59"].to_numpy(float), rows["minutes_60_89"].to_numpy(float),
                            np.full(len(rows), 90.0)])


def bucket_parts(rows: pd.DataFrame, settings: Settings = SETTINGS) -> dict[str, np.ndarray]:
    """The points of each part if he plays each bucket: part -> array (rows x 3 buckets: 1-59, 60-89, 90)."""
    n = len(rows)
    pos = rows["position"].astype("object").fillna("").to_numpy()
    frac = bucket_minutes(rows) / 90.0  # share of a full match on the pitch
    f = {k: np.asarray(v, dtype=float)[None, :] for k, v in settings.bucket_factors.items()}

    def col(name):
        return rows[name].to_numpy(float)[:, None]

    def per_pos(rule):
        return np.array([scoring.RULES[rule].get(p, 0) for p in pos], dtype=float)[:, None]

    team_goals, opp_goals = col("goals_pred"), col("conceded_pred")
    goals = team_goals * settings.player_goals_per_goal * col("xg_share") * frac * col("finishing_factor") * f["xg"]
    assists = team_goals * settings.assists_per_goal * col("xa_share") * frac * f["xa"]
    conceded = opp_goals * frac  # expected goals conceded while on the pitch
    long_play = np.array([[0.0, 1.0, 1.0]])  # 60+ minutes
    is_gk = (pos == "GK")[:, None]
    saves = np.where(is_gk, col("saves_90") * frac * f["saves"], 0.0)
    dc = np.column_stack([np.zeros(n), rows["dc_prob_60_89"].to_numpy(float), rows["dc_prob_90"].to_numpy(float)])
    return {
        "pts_appearance": np.where(long_play > 0, scoring.RULES["long_play"], scoring.RULES["short_play"]) * np.ones((n, 1)),
        "pts_goals": per_pos("goals_scored") * goals,
        "pts_assists": scoring.RULES["assists"] * assists,
        "pts_clean_sheet": per_pos("clean_sheets") * long_play * np.exp(-conceded),
        "pts_saves": scoring.RULES["saves"] * scoring.poisson_floor_mean(saves, scoring.SAVES_PER),
        "pts_defensive": per_pos("defensive_contribution") * dc,
        "pts_bonus": scoring.RULES["bonus"] * col("bonus_90") * frac * f["bonus"],
        "pts_deductions": (per_pos("goals_conceded") * scoring.poisson_floor_mean(conceded, scoring.GOALS_CONCEDED_PER)
                           + scoring.RULES["yellow_cards"] * col("cards_90") * frac * f["cards"]),
    }


def points(rows: pd.DataFrame, settings: Settings = SETTINGS) -> pd.DataFrame:
    """rows with the parts (PART_COLUMNS), the points per bucket (BUCKET_POINT_COLUMNS) and xpts added.
    Each part = sum over the buckets of chance x points in the bucket. xpts = the sum of the parts.
    cards_90 counts card points (yellow = 1, red = 3), so it takes the yellow card's -1 per point."""
    out = rows.copy()
    p = rows[["p_1_59", "p_60_89", "p_90"]].to_numpy(float)
    parts = bucket_parts(rows, settings)
    for name, values in parts.items():
        out[name] = (p * values).sum(axis=1)
    per_bucket = sum(parts.values())
    for j, name in enumerate(BUCKET_POINT_COLUMNS):
        out[name] = per_bucket[:, j]
    out["xpts"] = out[PART_COLUMNS].sum(axis=1)
    return out


# ---------- 3. the public tables ----------

def made_for_gameweek(gameweeks: pd.DataFrame, as_of) -> int | None:
    """The gameweek that a projection made at as_of is for: the first gameweek whose deadline is at or after
    as_of. At as_of = the GW N deadline (a back-test) it is N. None after the last deadline."""
    when = _as_of(as_of)
    later = gameweeks.loc[gameweeks["deadline_time"] >= when, "gameweek"].dropna()
    return int(later.min()) if len(later) else None


def newest_list(players: pd.DataFrame) -> pd.DataFrame:
    """The newest saved player list in step 2's players table (one row per player)."""
    if players.empty:
        return players
    newest = players[players["saved_at"] == players["saved_at"].max()]
    return newest.drop_duplicates("player_id", keep="last").reset_index(drop=True)


@dataclass
class Inputs:
    """Everything the engine needs, made once and shared by all variants (they use the same frozen data)."""
    made_for: int | None
    rows: pd.DataFrame  # combine(): one row per player per match, gameweek >= made_for
    players: pd.DataFrame  # the newest player list: player_id, team_id, position, price, ...


def live_inputs(as_of=None, data_dir: Path = load.DATA_DIR) -> Inputs:
    """The inputs from the Outputs of steps 2, 3a, 3b and 3c, as of one time (None = now: everything saved)."""
    from src.fpl.model import minutes, rates, teams  # the Outputs of steps 3a, 3b and 3c
    when = _as_of(as_of)
    plist = newest_list(load.players(as_of, data_dir))
    made_for = made_for_gameweek(load.gameweeks(as_of, data_dir), when)
    if made_for is None or plist.empty:
        return Inputs(made_for, pd.DataFrame(), plist)
    sides = match_sides(teams.match_predictions(as_of, data_dir))
    clubs = plist.dropna(subset=["player_id", "team_id"]).astype({"player_id": "int64", "team_id": "int64"})
    clubs = clubs.set_index("player_id")["team_id"]
    rows = combine(sides, minutes.minute_probs(as_of, data_dir), rates.player_rates(as_of, data_dir), clubs)
    rows = rows[rows["gameweek"] >= made_for].reset_index(drop=True)
    return Inputs(made_for, rows, plist)


def with_ranges(rows: pd.DataFrame, settings: Settings = SETTINGS, extra: bool = False) -> pd.DataFrame:
    """Step 3d.1: points() rows with the range (RANGE_COLUMNS, ranges.py) and the label (LABEL_COLUMNS,
    confidence.py) added. xpts does not change. extra: also ranges.EXTRA_COLUMNS (for the check)."""
    from . import confidence, ranges
    out = rows.reset_index(drop=True)
    sim = ranges.simulate(out, settings, extra=extra)
    for col in ranges.EXTRA_COLUMNS if extra else []:
        out[col] = sim[col].to_numpy()
    for col in RANGE_COLUMNS:
        out[col] = sim[col].to_numpy()
    out["confidence"], out["confidence_reason"] = confidence.label(out)
    return out


def project(inputs: Inputs, variant: str = "main", settings: Settings = SETTINGS, ranges: bool = True
            ) -> pd.DataFrame:
    """The projections table of one variant from the shared inputs.
    ranges=False leaves the range and label columns empty (about 7 seconds faster): only for value(), which
    does not use them. A table without them breaks the contract (save.table_problems)."""
    if inputs.rows.empty:
        return _frame("projections", [])
    out = points(inputs.rows, settings)
    out = with_ranges(out, settings) if ranges else out
    out = out.assign(variant=variant, made_for_gameweek=inputs.made_for, target_gameweek=out["gameweek"])
    return _frame("projections", out)


def projections(as_of=None, variant: str = "main", data_dir: Path = load.DATA_DIR, variants_file: Path | None = None
                ) -> pd.DataFrame:
    """One row per player per future match: COLUMNS["projections"]. Uses only data that existed at as_of
    (None = now). variant: a name in config/variants.json (its settings)."""
    from . import variants
    settings = variants.get(variant, variants_file).settings
    return project(live_inputs(as_of, data_dir), variant, settings)


# ---------- 4. value: points per extra £m ----------

BASE_PRICE = {"GK": 4.0, "DEF": 4.0, "MID": 4.5, "FWD": 4.5}  # FPL's lowest price per position (£m), as in step 3b.1
CHEAP_BANDS = (0.5, 1.0, 2.5)  # step 3b.1's price bands: a replacement comes from the cheapest band that has one
REGULAR_STARTER = 0.5  # a regular starter: on average a 50%+ chance of 60+ minutes in his remaining matches


def replacements(totals: pd.DataFrame) -> pd.DataFrame:
    """The replacement player per position: the best cheap regular starter.
    totals: one row per player: player_id, position, price, xpts_to_gw38, start_chance (his average chance
    of 60+ minutes in his remaining matches). Cheap: in the cheapest price band (below the position's lowest
    price + £0.5m). If that band has no regular starter, the next band, and so on.
    Returns one row per position: position, player_id, replacement_xpts, replacement_price."""
    rows = []
    for pos, group in totals.dropna(subset=["position", "price"]).groupby("position"):
        above = (group["price"] - BASE_PRICE.get(pos, group["price"].min())).round(2)
        starters = group[group["start_chance"] >= REGULAR_STARTER]
        pick = None
        for limit in CHEAP_BANDS + (np.inf,):
            cand = starters[above.reindex(starters.index) < limit]
            if len(cand):
                pick = cand.sort_values(["xpts_to_gw38", "price"], ascending=[False, True]).iloc[0]
                break
        if pick is not None:
            rows.append({"position": pos, "player_id": int(pick["player_id"]),
                         "replacement_xpts": float(pick["xpts_to_gw38"]), "replacement_price": float(pick["price"])})
    return pd.DataFrame(rows, columns=["position", "player_id", "replacement_xpts", "replacement_price"])


def value_table(proj: pd.DataFrame, plist: pd.DataFrame) -> pd.DataFrame:
    """The value table from one variant's projections and the player list (price, position).
    - xpts_to_gw38: the sum of his projected points to the end of the season.
    - pts_per_extra_m = (xpts_to_gw38 - replacement_xpts) / (price - replacement_price). Empty when he does not
      cost more than the replacement. Negative = he scores less than the replacement ("below floor").
    - captain_share: the share of the remaining gameweeks in which he has the most projected points of all
      players (the likely captain). The captain scores double, so those gameweeks' points count twice in
      pts_per_extra_m_with_captain."""
    if proj.empty:
        return _frame("value", [])
    proj = proj.assign(start=proj["p_60_89"] + proj["p_90"])
    per_gw = proj.groupby(["player_id", "target_gameweek"], as_index=False).agg(xpts=("xpts", "sum"))
    totals = proj.groupby("player_id", as_index=False).agg(xpts_to_gw38=("xpts", "sum"), start_chance=("start", "mean"))
    info = plist.dropna(subset=["player_id"]).astype({"player_id": "int64"}).drop_duplicates("player_id", keep="last")
    totals = totals.astype({"player_id": "int64"}).merge(info[["player_id", "position", "price"]], on="player_id",
                                                         how="left")
    repl = replacements(totals).set_index("position")
    totals = totals.join(repl[["replacement_xpts", "replacement_price"]], on="position")

    top = per_gw.sort_values(["target_gameweek", "xpts", "player_id"], ascending=[True, False, True])
    top = top.drop_duplicates("target_gameweek")
    n_gws = proj["target_gameweek"].nunique()
    captain = top.groupby("player_id").agg(captain_gws=("xpts", "size"), captain_pts=("xpts", "sum"))
    totals = totals.join(captain, on="player_id")
    totals["captain_share"] = totals["captain_gws"].fillna(0) / n_gws
    extra = totals["price"] - totals["replacement_price"]
    gain = totals["xpts_to_gw38"] - totals["replacement_xpts"]
    ok = extra > 1e-9
    totals["pts_per_extra_m"] = np.where(ok, gain / extra.where(ok), np.nan)
    totals["pts_per_extra_m_with_captain"] = np.where(
        ok, (gain + totals["captain_pts"].fillna(0)) / extra.where(ok), np.nan)
    totals["made_for_gameweek"] = int(proj["made_for_gameweek"].iloc[0])
    return _frame("value", totals.sort_values("player_id"))


def value(as_of=None, variant: str = "main", data_dir: Path = load.DATA_DIR, variants_file: Path | None = None
          ) -> pd.DataFrame:
    """One row per player with projections: COLUMNS["value"], for one variant (default main)."""
    from . import variants
    inputs = live_inputs(as_of, data_dir)
    proj = project(inputs, variant, variants.get(variant, variants_file).settings, ranges=False)
    return value_table(proj, inputs.players)
