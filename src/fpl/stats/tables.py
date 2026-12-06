"""Step 4.4: our own stats, five tables. The step file is docs/steps/step-4.4-own-stats.md.

Each function takes as_of and season (None = this season, from step 2; a past season's name = step 2b), and uses only
the matches known at as_of (step 2's rule: a gameweek's stats from the next gameweek's deadline). A function can take
a read already made (src=source.read(...)) so a caller reads the files once.

1. match_stats: one row per player per match (a double gameweek: one row, n_fixtures 2, no fixture; see source.py).
   Deserved points (rules.py), FPL's points without bonus, the bonus, and the defensive actions (CBIT or CBIRT).
2. club_defence_factor: per club, how many defensive actions its opponents make, against the league's rate per
   90 minutes at each position. Time decay and shrinkage toward 1.0, with the weights chosen in the back-test
   (defence_weights.json, made by `python -m src.fpl.stats.tune`).
3. player_trends: threat and creativity per 90 in his last 5 matches with 30+ minutes, against the same matches all
   season. Matches at his current club only. Empty rates with fewer than 5 such matches.
4. with_without: his share of the team's xG and xA while on the pitch, in matches with and without each key teammate
   (his club's top 3 by xG). The difference is shrunk toward 0 by the matches without. Current club only.
   A match where the teammate played 0 minutes (or was not at the club) counts as "without".
5. early_subs: of the matches he started, the share where he played under 60 minutes, split by the final margin (won
   by 2+, other), shrunk toward his position's share. A match with his red card is left out (a red card is not a
   substitution; edge case A13). Weakness: FPL gives no substitution minute and no score at that minute, so the final
   margin stands in for the score when he came off. An injury substitution counts as an early substitution too.

Stats 2 to 5 use single-match gameweeks only. Nothing is saved. Sphere 3 (tracking).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import rules, source

DATA_DIR = source.DATA_DIR
WEIGHTS_FILE = Path(__file__).with_name("defence_weights.json")
OUTFIELD = source.OUTFIELD
TREND_MIN_MINUTES = 30  # step file: matches with 30+ minutes
TREND_MATCHES = 5  # step file: his last 5 such matches
KEY_TEAMMATES = 3  # step file: the club's top 3 by xG share
K_WITH_WITHOUT = 5.0  # shrinkage of the with-or-without shift, in matches without (a guess, 6 Dec 2026; step 4.3 tests it)
EARLY_MINUTES = 60  # step file: off before 60 minutes
WON_BY = 2  # step file: won by 2+ goals
K_EARLY = 5.0  # shrinkage of the early-off share toward the position's share, in starts (a guess, 6 Dec 2026)

MATCH_COLUMNS = {
    "player_id": "int64", "player_code": "Int64", "season": "string", "gameweek": "int64", "fixture_id": "Int64",
    "club": "string", "position": "string", "n_fixtures": "int64", "opponent": "string", "minutes": "float64",
    "starts": "float64", "goals": "float64", "xg": "float64", "assists": "float64", "xa": "float64",
    "xgc": "float64", "threat": "float64", "creativity": "float64",
    "deserved_points": "float64", "real_points_no_bonus": "float64", "bonus": "float64",
    "defensive_actions": "float64",
}
FACTOR_COLUMNS = {"season": "string", "club": "string", "defensive_actions_forced_factor": "float64",
                  "matches": "int64"}
TREND_COLUMNS = {"season": "string", "player_id": "int64", "club": "string", "position": "string", "matches": "int64",
                 "matches_last5": "int64", "threat_90_last5": "float64", "threat_90_season": "float64",
                 "threat_ratio": "float64", "creativity_90_last5": "float64", "creativity_90_season": "float64",
                 "creativity_ratio": "float64"}
WITH_COLUMNS = {"season": "string", "club": "string", "player_id": "int64", "teammate_id": "int64",
                "matches_with": "int64", "matches_without": "int64", "xg_share_with": "float64",
                "xg_share_without": "float64", "xa_share_with": "float64", "xa_share_without": "float64",
                "shift_xg": "float64", "shift_xa": "float64"}
EARLY_COLUMNS = {"season": "string", "player_id": "int64", "position": "string", "starts": "int64",
                 "starts_won_by_2": "int64", "early_off_won_by_2": "int64", "early_off_other": "int64",
                 "early_off_share_won_by_2": "float64", "early_off_share_other": "float64"}


def _typed(df: pd.DataFrame, columns: dict) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    for col, dtype in columns.items():
        values = df[col] if col in df else pd.Series(np.nan, index=df.index)
        out[col] = values.astype(dtype) if dtype != "string" else values.astype("object").where(
            values.notna(), None).astype("string")
    return out.reset_index(drop=True)


def _src(src: source.Source | None, as_of, season, data_dir) -> source.Source:
    return src if src is not None else source.read(as_of, season, data_dir)


# ---------- 1. match stats and deserved points ----------

def match_stats(as_of=None, season: str | None = None, data_dir: Path = DATA_DIR,
                src: source.Source | None = None) -> pd.DataFrame:
    """One row per player per match (a double gameweek: one row with n_fixtures 2). See rules.py for deserved points.
    The extra columns (position, n_fixtures, opponent, starts, goals, xG, assists, xA, xGC, threat, creativity) are
    the inputs of the five stats, for step 4.3."""
    src = _src(src, as_of, season, data_dir)
    if "match_stats" in src.cache:
        return src.cache["match_stats"].copy()
    rows = src.rows
    scoring = rules.scoring(src.as_of, src.data_dir)
    d = rules.deserved(rows, scoring, rules.assists_per_xa(rows))
    out = _typed(rows.assign(**{c: d[c] for c in ("deserved_points", "real_points_no_bonus")}), MATCH_COLUMNS)
    src.cache["match_stats"] = out
    src.cache["scoring"] = scoring
    src.cache["deserved"] = d
    return out.copy()


def _single(rows: pd.DataFrame) -> pd.DataFrame:
    """Single-match rows with a known match."""
    return rows[(rows["n_fixtures"] == 1) & rows["fixture_id"].notna()]


# ---------- 2. club defence factor ----------

def read_weights(path: Path | None = None) -> dict:
    """The weights chosen in the back-test: {"half_life": matches or null (no decay), "k": matches}.
    path: None = WEIGHTS_FILE, read when called (a test can point WEIGHTS_FILE elsewhere)."""
    raw = json.loads(Path(path if path is not None else WEIGHTS_FILE).read_text())
    chosen = raw["chosen"]
    half_life = chosen["half_life"]
    return {"half_life": None if half_life is None else float(half_life), "k": float(chosen["k"])}


def club_matches(rows: pd.DataFrame) -> pd.DataFrame:
    """One row per match and forced club: the club whose opponents acted, the match's gameweek and kickoff, and the
    opponents' defensive actions and minutes per position (DEF, MID, FWD). Outfield players with minutes only."""
    x = _single(rows)
    x = x[(x["minutes"] > 0) & x["position"].isin(OUTFIELD) & x["defensive_actions"].notna() & x["opponent"].notna()]
    cols = ["fixture_id", "opponent", "gameweek", "kickoff_time"]
    if x.empty:
        return pd.DataFrame(columns=["club", "fixture_id", "gameweek", "kickoff_time",
                                     *[f"actions_{p}" for p in OUTFIELD], *[f"minutes_{p}" for p in OUTFIELD]])
    parts = {}
    for p in OUTFIELD:
        at = x["position"].eq(p).to_numpy()
        parts[f"actions_{p}"] = np.where(at, x["defensive_actions"].to_numpy(dtype=float), 0.0)
        parts[f"minutes_{p}"] = np.where(at, x["minutes"].to_numpy(dtype=float), 0.0)
    flat = pd.concat([x[cols].reset_index(drop=True), pd.DataFrame(parts)], axis=1)
    out = flat.groupby(cols, dropna=False, sort=False).sum().reset_index().rename(columns={"opponent": "club"})
    out = out[out[[f"minutes_{p}" for p in OUTFIELD]].sum(axis=1) > 0]
    return out.sort_values(["club", "kickoff_time", "gameweek", "fixture_id"], kind="stable").reset_index(drop=True)


def league_rates(cm: pd.DataFrame) -> np.ndarray:
    """The league's defensive actions per minute at each position (DEF, MID, FWD), from these club-matches."""
    acts = np.array([cm[f"actions_{p}"].sum() for p in OUTFIELD], dtype=float)
    mins = np.array([cm[f"minutes_{p}"].sum() for p in OUTFIELD], dtype=float)
    return np.divide(acts, mins, out=np.zeros(3), where=mins > 0)


def expected_actions(cm: pd.DataFrame, rates: np.ndarray) -> np.ndarray:
    """Per club-match: the actions the opponents would make at the league's rate for their positions and minutes."""
    return cm[[f"minutes_{p}" for p in OUTFIELD]].to_numpy(dtype=float) @ rates


def factors(cm: pd.DataFrame, rates: np.ndarray, half_life: float | None, k: float) -> pd.DataFrame:
    """Per club: the forced factor, its raw value and its matches. A match counts 0.5 ** (newer matches of the club /
    half_life) (None: every match counts 1). factor = (n x raw + k) / (n + k), n = the summed weights,
    raw = weighted actions / weighted expected actions."""
    if cm.empty:
        return pd.DataFrame(columns=["club", "factor", "raw", "weight", "matches"])
    cm = cm.sort_values(["club", "kickoff_time", "gameweek", "fixture_id"], kind="stable")
    newer = cm.groupby("club").cumcount(ascending=False).to_numpy(dtype=float)
    w = np.ones(len(cm)) if half_life is None else 0.5 ** (newer / half_life)
    actual = cm[[f"actions_{p}" for p in OUTFIELD]].sum(axis=1).to_numpy(dtype=float)
    g = pd.DataFrame({"club": cm["club"].to_numpy(), "wa": w * actual, "we": w * expected_actions(cm, rates),
                      "w": w}).groupby("club", sort=True).agg(wa=("wa", "sum"), we=("we", "sum"), w=("w", "sum"),
                                                                matches=("w", "size"))
    raw = np.divide(g["wa"], g["we"], out=np.full(len(g), np.nan), where=g["we"].to_numpy() > 0)
    n = g["w"].to_numpy()
    factor = np.where(np.isnan(raw), 1.0, (n * np.nan_to_num(raw) + k) / (n + k)) if k > 0 else raw
    return pd.DataFrame({"club": g.index, "factor": factor, "raw": raw, "weight": n,
                         "matches": g["matches"].to_numpy()}).reset_index(drop=True)


def club_defence_factor(as_of=None, season: str | None = None, data_dir: Path = DATA_DIR,
                        src: source.Source | None = None, weights: dict | None = None) -> pd.DataFrame:
    """One row per club with matches: season, club, defensive_actions_forced_factor, matches. Empty for a season
    whose data has no CBIT, recoveries or tackles (2022/23 to 2024/25): the check says so."""
    src = _src(src, as_of, season, data_dir)
    w = weights or read_weights()
    cm = club_matches(src.rows)
    f = factors(cm, league_rates(cm), w["half_life"], w["k"])
    out = pd.DataFrame({"season": src.season, "club": f["club"], "defensive_actions_forced_factor": f["factor"],
                        "matches": f["matches"]})
    return _typed(out, FACTOR_COLUMNS)


# ---------- 3. threat and creativity trend ----------

def player_trends(as_of=None, season: str | None = None, data_dir: Path = DATA_DIR,
                  src: source.Source | None = None) -> pd.DataFrame:
    """One row per player with a match of 30+ minutes at his current club: the rates per 90 in his last 5 such
    matches and in all of them this season, and the ratios (last 5 / season). Rates empty with fewer than 5 matches;
    a ratio is empty when the season rate is 0."""
    src = _src(src, as_of, season, data_dir)
    x = _single(src.rows)
    x = x[(x["minutes"] >= TREND_MIN_MINUTES) & x["club"].notna() & (x["club"] == x["current_club"])
          & x["threat"].notna() & x["creativity"].notna()]
    x = x.sort_values(["player_id", "kickoff_time", "gameweek"], kind="stable")
    if x.empty:
        return _typed(pd.DataFrame(), TREND_COLUMNS)
    g = x.groupby("player_id", sort=True)
    last = x.groupby("player_id", sort=True).tail(TREND_MATCHES).groupby("player_id", sort=True)
    season_sum = g[["threat", "creativity", "minutes"]].sum()
    last_sum = last[["threat", "creativity", "minutes"]].sum()
    n = g.size()
    out = pd.DataFrame({"season": src.season, "player_id": n.index, "club": g["current_club"].last().to_numpy(),
                        "position": g["position"].last().to_numpy(), "matches": n.to_numpy(),
                        "matches_last5": np.minimum(n.to_numpy(), TREND_MATCHES)})
    enough = n.to_numpy() >= TREND_MATCHES
    for stat in ("threat", "creativity"):
        season_rate = (season_sum[stat] / season_sum["minutes"] * 90).to_numpy()
        last_rate = (last_sum[stat] / last_sum["minutes"] * 90).to_numpy()
        out[f"{stat}_90_last5"] = np.where(enough, last_rate, np.nan)
        out[f"{stat}_90_season"] = np.where(enough, season_rate, np.nan)
        out[f"{stat}_ratio"] = np.where(enough & (season_rate > 0), last_rate / np.where(season_rate > 0, season_rate, 1),
                                        np.nan)
    return _typed(out, TREND_COLUMNS)


# ---------- 4. with or without a teammate ----------

def key_teammates(rows: pd.DataFrame) -> dict[str, list[int]]:
    """club -> its top 3 players by xG at the club this season, among the players whose current club it is.
    Players with no xG at the club are not key. A tie goes to the lower player ID."""
    x = _single(rows)
    x = x[x["club"].notna() & (x["club"] == x["current_club"]) & x["xg"].notna()]
    xg = x.groupby(["club", "player_id"])["xg"].sum().round(6).reset_index()  # FPL's xG has 2 decimals: no float noise
    xg = xg[xg["xg"] > 0].sort_values(["club", "xg", "player_id"], ascending=[True, False, True], kind="stable")
    return {club: list(g["player_id"].head(KEY_TEAMMATES).astype(int)) for club, g in xg.groupby("club", sort=True)}


def _shrink_shift(without, with_, n_without, k) -> np.ndarray:
    """(without - with) x n / (n + k). With no match without the teammate the shift is 0 (fully shrunk)."""
    n = np.asarray(n_without, dtype=float)
    raw = np.asarray(without, dtype=float) - np.asarray(with_, dtype=float)
    return np.where(n == 0, 0.0, raw * n / (n + k))


def with_without(as_of=None, season: str | None = None, data_dir: Path = DATA_DIR,
                 src: source.Source | None = None, k: float = K_WITH_WITHOUT) -> pd.DataFrame:
    """One row per player and key teammate of his current club (not himself), for players with a match at that club.
    A share = his xG (xA) / the team's xG (xA) while he was on the pitch; the team's xG while on the pitch = the
    team's xG in the match x his minutes / 90 (step 3c's rule). A share is empty with no match in its group."""
    src = _src(src, as_of, season, data_dir)
    x = _single(src.rows)
    x = x[x["club"].notna() & x["xg"].notna() & x["xa"].notna()]
    if x.empty:
        return _typed(pd.DataFrame(), WITH_COLUMNS)
    team = x.groupby(["fixture_id", "club"])[["xg", "xa"]].sum().rename(columns={"xg": "team_xg", "xa": "team_xa"})
    played = x[x["minutes"] > 0].join(team, on=["fixture_id", "club"])
    mine = played[played["club"] == played["current_club"]]
    keys = key_teammates(src.rows)
    pairs = pd.DataFrame([(c, t) for c, ts in keys.items() for t in ts], columns=["club", "teammate_id"])
    if mine.empty or pairs.empty:
        return _typed(pd.DataFrame(), WITH_COLUMNS)
    m = mine[["player_id", "club", "fixture_id", "minutes", "xg", "xa", "team_xg", "team_xa"]].merge(pairs, on="club")
    m = m[m["player_id"] != m["teammate_id"]]
    their = played[["player_id", "club", "fixture_id"]].rename(columns={"player_id": "teammate_id"}).assign(t_played=True)
    m = m.merge(their, how="left", on=["teammate_id", "club", "fixture_id"])
    m["with"] = m["t_played"].fillna(False).astype(bool)
    m["on_xg"] = m["team_xg"] * m["minutes"] / 90
    m["on_xa"] = m["team_xa"] * m["minutes"] / 90
    g = m.groupby(["club", "player_id", "teammate_id", "with"])[["xg", "xa", "on_xg", "on_xa"]].sum()
    g["n"] = m.groupby(["club", "player_id", "teammate_id", "with"]).size()
    g = g.unstack("with")
    out = pd.DataFrame(index=g.index)

    def part(col, flag):
        return g[(col, flag)] if (col, flag) in g.columns else pd.Series(np.nan, index=g.index)
    for flag, name in ((True, "with"), (False, "without")):
        out[f"matches_{name}"] = part("n", flag).fillna(0).astype("int64")
        for stat in ("xg", "xa"):
            num, den = part(stat, flag), part(f"on_{stat}", flag)
            out[f"{stat}_share_{name}"] = np.where(den.fillna(0) > 0, num / den.where(den > 0), np.nan)
    for stat in ("xg", "xa"):
        out[f"shift_{stat}"] = _shrink_shift(out[f"{stat}_share_without"], out[f"{stat}_share_with"],
                                             out["matches_without"], k)
    out = out.reset_index().assign(season=src.season)
    return _typed(out.sort_values(["club", "player_id", "teammate_id"], kind="stable"), WITH_COLUMNS)


# ---------- 5. early substitutions by score ----------

def early_subs(as_of=None, season: str | None = None, data_dir: Path = DATA_DIR,
               src: source.Source | None = None, k: float = K_EARLY) -> pd.DataFrame:
    """One row per player with a start: starts (matches he started with a known final score and no red card),
    starts_won_by_2, the early-off counts, and the early-off shares shrunk toward his position's share:
    (early + k x position share) / (starts + k). With no start in a split, the share is the position's share."""
    src = _src(src, as_of, season, data_dir)
    x = _single(src.rows)
    x = x[(x["starts"] == 1) & (x["red_cards"].fillna(0) == 0) & x["team_goals"].notna() & x["opponent_goals"].notna()]
    if x.empty:
        return _typed(pd.DataFrame(), EARLY_COLUMNS)
    x = x.assign(early=(x["minutes"] < EARLY_MINUTES).astype(int),
                 won=((x["team_goals"].astype(float) - x["opponent_goals"].astype(float)) >= WON_BY))
    pos_share = x.groupby(["position", "won"])["early"].mean()
    g = x.groupby("player_id", sort=True)
    out = pd.DataFrame({"season": src.season, "player_id": g.size().index, "position": g["position"].last().to_numpy(),
                        "starts": g.size().to_numpy()})
    for flag, name in ((True, "won_by_2"), (False, "other")):
        part = x[x["won"] == flag].groupby("player_id")
        n = part.size().reindex(out["player_id"]).fillna(0).to_numpy()
        e = part["early"].sum().reindex(out["player_id"]).fillna(0).to_numpy()
        avg = np.array([pos_share.get((p, flag), np.nan) if isinstance(p, str) else np.nan
                        for p in out["position"].astype("object")], dtype=float)
        shrunk = np.where(np.isnan(avg), np.where(n > 0, e / np.where(n > 0, n, 1), np.nan), (e + k * np.nan_to_num(avg))
                          / (n + k))
        if name == "won_by_2":
            out["starts_won_by_2"] = n.astype("int64")
        out[f"early_off_{name}"] = e.astype("int64")
        out[f"early_off_share_{name}"] = shrunk
    return _typed(out, EARLY_COLUMNS)


# ---------- all five at once ----------

def all_tables(as_of=None, season: str | None = None, data_dir: Path = DATA_DIR,
               src: source.Source | None = None, weights: dict | None = None) -> dict[str, pd.DataFrame]:
    """The five tables from one read."""
    src = _src(src, as_of, season, data_dir)
    return {"match_stats": match_stats(src=src), "club_defence_factor": club_defence_factor(src=src, weights=weights),
            "player_trends": player_trends(src=src), "with_without": with_without(src=src),
            "early_subs": early_subs(src=src)}
