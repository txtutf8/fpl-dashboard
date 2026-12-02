"""Steps 3b and 3b.1: minutes. For each player and future gameweek, the chance of each minute bucket.

Buckets: 0, 1-59, 60-89 and 90 minutes. FPL's points jump at 60 minutes, so the model gives chances per
bucket, not one number of minutes. The step files are docs/steps/step-3b-minutes.md and step-3b.1-returns.md.

Method:
1. History. Each player's past club matches: this season (step 2) and the saved past seasons (step 2b),
   joined by FPL's stable player code (step 2.1). One observation per player per club match.
   - A match of an earlier season counts LAST_SEASON_WEIGHT (half): players and roles change in the summer.
   - A double gameweek gives two observations when its minutes show each match's bucket (0 minutes, or
     90 in each match). Other double gameweeks are left out: 120 minutes can be 90 + 30 or 60 + 60.
   - A player with no code (this season, before the first player list with codes) uses this season only.
2. Absences (step 3b.1). A run of 0-minute matches is an absence when the player was a regular starter
   before it (60+ minutes in REGULAR_STARTS of his last REGULAR_MATCHES role matches). This season also:
   a run with an FPL flag (injured, suspended, doubtful) in the newest saved list before one of its matches,
   or in the newest list now.
   - Step 3b.2 (SAME_CLUB): the regular-starter test counts only his matches at the club of the run, in his
     current spell there. A 0-minute run at a new club is not an absence, unless FPL flags him. Else a former
     starter elsewhere (Arrizabalaga: 31 starts for Bournemouth) had his bench runs at Arsenal taken as injuries.
   - Matches inside an absence of SKIP_MIN_GAP or more matches, or with a flag, do not count as his role
     (29 Nov 2026). A single missed match still counts: it can be rest or rotation.
   - While he is out, every match counts as his role, as in step 3b: the length of the run says most about
     whether he plays next. When he is back, or when FPL's news gives a return date, the missed matches go.
3. Three rules from the role matches. They give each player's shares of the four buckets:
   - recent form: recent matches count most. A match counts half after SHORT_HALF_LIFE newer matches.
   - long-run role: the same, with LONG_HALF_LIFE matches.
   - last match: the bucket of his most recent role match.
   Each share starts with a few matches of a new player's shares at his price and position (step 3b.1).
   So a player with little history gets sensible chances, and no share is exactly 0.
4. Return inputs (step 3b.1): "out" (he is in an absence now: its length so far, in 4 classes) and "back"
   (he came back from an absence: its length class, fading by BACK_FADE per match since the return).
   For a player who is out with a return date in FPL's news, the gameweeks after that date count as "back",
   with the matches he will miss added to the absence.
   Two more inputs keep what the missed matches said about him: the share and the number of his matches
   (long-run weights) that he missed through absences. A player who is often out is more likely to be out later.
5. The formula. A multinomial logistic regression turns the rules and the return inputs into the four chances.
   - Why a formula: rules alone were too sure about rotation players. Players given 75% for 1-59 minutes
     (regular substitutes) played 1-59 minutes only 56% of the time: they often started instead.
   - Its weights come from past seasons (weights.json, made by tune.py), each prediction made with data
     from before its deadline. It is the same kind of model as step 3a's team ratings: a regression.
   - Horizon: the formula has weights for "far ahead" and extra weights for "near". The extra weights fade
     by NEAR_FADE per gameweek ahead. So the next gameweek follows recent form, and later gameweeks follow
     the long-run role more.
6. FPL's flags. FPL's chance of playing caps the chance to play (see flags.py).
7. Minutes. minutes_1_59 and minutes_60_89: the player's average minutes in that bucket (long-run, pulled
   toward the league average). expected_minutes = sum of chance x minutes.
8. One keeper per match (step 3b.2, see one_keeper). A team's goalkeepers share one place: the first keeps his chance,
   the others share the rest, so their chances to play add up to 1 + the share of matches with a keeper substitution
   (past seasons, weights.json). FPL's caps can make the total lower, never higher.

No look-ahead: the tables come from steps 2 and 2b with as_of. Past seasons count only when they ended
before this season. The player code and the position are fixed labels (step 2.1), so they may come from any
saved list. The price comes from the newest list at as_of.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load, past
from src.fpl.model import clock

from . import flags

# Settings. Chosen with back-tests on past seasons (2023/24 to 2025/26). See the step files.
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
# Step 3b.1: absences and returns.
REGULAR_MATCHES = 5  # a regular starter: 60+ minutes in REGULAR_STARTS of his last 5 role matches
REGULAR_STARTS = 4
MIN_GAP = 1  # a run of 0-minute matches is an absence from this length on (or with an FPL flag)
SKIP_MIN_GAP = 2  # an absence this long (or with an FPL flag) does not count as his role
GAP_CLASSES = ((1, 1, "1"), (2, 3, "2–3"), (4, 7, "4–7"), (8, 10 ** 6, "8+"))  # matches missed
BACK_FADE = 0.7  # the "back" inputs fade by 30% per match after the second match back
BACK_MATCHES = 10  # after 10 matches back, a return no longer counts
# Step 3b.1: new players. A player's shares start from new players at his price band and position.
BASE_PRICE = {"GK": 4.0, "DEF": 4.0, "MID": 4.5, "FWD": 4.5}  # FPL's lowest price per position (£m)
PRICE_BANDS = (0.5, 1.0, 2.5)  # price above the base: below 0.5, 0.5 to 0.9, 1.0 to 2.4, 2.5 or more
PRICE_BAND_NAMES = ("cheapest", "low", "middle", "high")
PRIOR_CELL_MATCHES = 10  # each band's shares start with 10 matches of the position's shares
# Step 3b.2: role at his own club, and one keeper per match.
SAME_CLUB = True  # the regular-starter test before a 0-minute run counts only matches at the club of that run

WEIGHTS_FILE = Path(__file__).with_name("weights.json")
BUCKETS = ("0", "1-59", "60-89", "90")
PROB_COLUMNS = ["p_0", "p_1_59", "p_60_89", "p_90"]
GAP_NAMES = [c[2] for c in GAP_CLASSES]
ROLE_FEATURES = ([f"recent_{b}" for b in BUCKETS] + [f"long_{b}" for b in BUCKETS]
                 + ["last_none"] + [f"last_{b}" for b in BUCKETS])
RETURN_FEATURES = [f"out_{g}" for g in GAP_NAMES] + [f"back_{g}" for g in GAP_NAMES]
MISSED_FEATURES = ["missed_share", "missed_log"]  # how much he missed through absences before (long-run weights)
FEATURES = ROLE_FEATURES + RETURN_FEATURES + MISSED_FEATURES
DESIGN = FEATURES + ["constant"] + [f"near_{f}" for f in FEATURES] + ["near_constant"]
POSITIONS = ("GK", "DEF", "MID", "FWD")
FLAG_STATUSES = {"i", "s", "d", "n"}  # an FPL flag: injured, suspended, doubtful, not eligible ("u" = left the club)

COLUMNS = {
    "minute_probs": {
        "player_id": "Int64", "gameweek": "Int64",
        "p_0": "float64", "p_1_59": "float64", "p_60_89": "float64", "p_90": "float64",
        "expected_minutes": "float64", "minutes_1_59": "float64", "minutes_60_89": "float64",
        "history_matches": "Int64", "absence_len": "Int64", "match_back": "Int64",
    },
}
# Step 3d.1 (30 Nov 2026): what step 3d's confidence label needs to know (see absence_columns). They do not change the chances.
LABEL_COLUMNS = ["history_matches", "absence_len", "match_back"]
COUNT_COLUMNS = [f"recent_c{i}" for i in range(4)] + ["recent_w"] + [f"long_c{i}" for i in range(4)] + ["long_w"]
ROLE_COLUMNS = COUNT_COLUMNS + ["last"]  # the raw role; with prefix "all_": every match counts (as in step 3b)
ABSENCE_COLUMNS = ["out_len", "ret_len", "since"]  # see absence_state
STATE_COLUMNS = ABSENCE_COLUMNS + ["missed_w"]


def settings() -> dict:
    """The settings that the formula's weights depend on. weights.json stores them."""
    return {"SHORT_HALF_LIFE": SHORT_HALF_LIFE, "LONG_HALF_LIFE": LONG_HALF_LIFE,
            "LAST_SEASON_WEIGHT": LAST_SEASON_WEIGHT, "SHORT_PRIOR_MATCHES": SHORT_PRIOR_MATCHES,
            "LONG_PRIOR_MATCHES": LONG_PRIOR_MATCHES, "NEW_PLAYER": list(NEW_PLAYER), "NEAR_FADE": NEAR_FADE,
            "RIDGE": RIDGE, "REGULAR_MATCHES": REGULAR_MATCHES, "REGULAR_STARTS": REGULAR_STARTS,
            "MIN_GAP": MIN_GAP, "SKIP_MIN_GAP": SKIP_MIN_GAP, "GAP_CLASSES": [list(c[:2]) for c in GAP_CLASSES], "BACK_FADE": BACK_FADE,
            "BACK_MATCHES": BACK_MATCHES, "BASE_PRICE": BASE_PRICE, "PRICE_BANDS": list(PRICE_BANDS),
            "PRIOR_CELL_MATCHES": PRIOR_CELL_MATCHES, "SAME_CLUB": SAME_CLUB}


def _as_of(as_of) -> pd.Timestamp:
    """as_of as a UTC time. None means now: the model clock (step 3e.1: the fixed clock during a save run)."""
    if as_of is None:
        return clock.now()
    ts = pd.Timestamp(as_of)
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


def _frame(rows) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=list(COLUMNS["minute_probs"]))
    return df.astype(COLUMNS["minute_probs"]).reset_index(drop=True)


def bucket_of(minutes) -> np.ndarray:
    """The bucket of minutes in one match: 0 (0 minutes), 1 (1-59), 2 (60-89) or 3 (90)."""
    m = np.asarray(minutes, dtype=float)
    return np.select([m <= 0, m < 60, m < 90], [0, 1, 2], 3)


def gap_class(length) -> np.ndarray:
    """The class of an absence length: 0 ("1"), 1 ("2-3"), 2 ("4-7") or 3 ("8+"). -1 for no absence (0)."""
    n = np.asarray(length, dtype=float)
    out = np.full(n.shape, -1, dtype=int)
    for j, (low, high, _) in enumerate(GAP_CLASSES):
        out[(n >= low) & (n <= high)] = j
    return out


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


def is_flagged(status, chance) -> np.ndarray:
    """FPL flags a player: status injured, suspended, doubtful or not eligible, with a chance below 100%
    (or no chance). Status "u" (left the club) is not an absence: his role at the club is over."""
    s = pd.Series(status, dtype="object").fillna("a").astype(str).to_numpy()
    c = pd.to_numeric(pd.Series(chance, dtype="object"), errors="coerce").to_numpy(float)
    return np.isin(s, list(FLAG_STATUSES)) & (np.isnan(c) | (c < 100))


# ---------- 1. history ----------

def player_keys(player_ids: pd.Series, codes: dict[int, int]) -> pd.Series:
    """One key per player across seasons: FPL's player code. A player with no known code gets
    minus his player ID: then only this season's matches count for him."""
    ids = pd.to_numeric(player_ids).astype("Int64")
    code = ids.map(lambda p: codes.get(int(p)) if pd.notna(p) else None)
    return pd.to_numeric(code).fillna(-ids.astype("float64")).astype("Int64")


def observations(pg: pd.DataFrame, season: str) -> pd.DataFrame:
    """One row per player per club match whose bucket is known: key, season, gameweek, bucket, minutes, flagged, club.
    pg: player_gameweeks rows (step 2 or step 2b) with a key column, a flagged column if FPL flagged
    the player before the gameweek (this season only; else False), and a club column (the stable club name,
    see club_names; else empty). A double gameweek gives two rows when both matches have the same bucket for
    sure (0 minutes, or 90 in each). Else it is left out."""
    pg = pg[pg["key"].notna() & pg["minutes"].notna() & (pg["n_fixtures"].fillna(0) >= 1)]
    n = pg["n_fixtures"].astype(int).to_numpy()
    m = pg["minutes"].astype(float).to_numpy()
    known = (n == 1) | (m == 0) | (m == 90 * n)
    flagged = pg["flagged"].fillna(False).astype(bool).to_numpy() if "flagged" in pg else np.zeros(len(pg), bool)
    club = pg["club"].astype("object").to_numpy() if "club" in pg else np.full(len(pg), None, dtype=object)
    pg, n, m, flagged, club = pg[known], n[known], m[known], flagged[known], club[known]
    per_match = m / n
    out = pd.DataFrame({
        "key": np.repeat(pg["key"].astype("int64").to_numpy(), n),
        "season": season,
        "gameweek": np.repeat(pg["gameweek"].astype("int64").to_numpy(), n),
        "bucket": np.repeat(bucket_of(per_match), n),
        "minutes": np.repeat(per_match, n),
        "flagged": np.repeat(flagged, n),
        "club": np.repeat(club, n),
    })
    return out


def club_names(teams: pd.DataFrame | None) -> dict[int, str]:
    """team_id -> a club name that is the same in every season: step 2b's club column (past seasons) or step 2's
    name (this season; step 2b's club names match it for clubs in the league now). A club's team_id changes
    between seasons, so the club test of step 3b.2 compares names."""
    if teams is None or teams.empty:
        return {}
    col = "club" if "club" in teams else "name"
    t = teams.dropna(subset=["team_id", col])
    return dict(zip(t["team_id"].astype(int), t[col].astype(str)))


def with_club(pg: pd.DataFrame, names: dict[int, str]) -> pd.Series:
    """The stable club name of each player_gameweeks row (empty if the club or its name is unknown)."""
    ids = pd.to_numeric(pg["team_id"], errors="coerce")
    return ids.map(lambda t: names.get(int(t)) if pd.notna(t) else None).astype("object")


def filled_clubs(obs: pd.DataFrame) -> np.ndarray:
    """The club of each row of obs (sorted by key, then time). An unknown club takes the club of his match before
    it (else after it). "" if no match of the player has a known club."""
    if not len(obs):
        return np.zeros(0, dtype=object)
    club = obs["club"] if "club" in obs else pd.Series(None, index=obs.index, dtype="object")
    club = club.astype("object").where(club.notna(), None)
    keys = obs["key"].to_numpy()
    return club.groupby(keys).ffill().groupby(keys).bfill().fillna("").to_numpy(object)


def spells(obs: pd.DataFrame) -> np.ndarray:
    """For each row of obs (sorted by key, then time): the number of his club spell, counted over all rows
    (0, 1, 2, ...). A new spell starts with a new player or when his club changes. An unknown club continues the
    spell around it."""
    if not len(obs):
        return np.zeros(0, dtype=int)
    filled = filled_clubs(obs)
    keys = obs["key"].to_numpy()
    new = np.r_[True, (keys[1:] != keys[:-1]) | (filled[1:] != filled[:-1])]
    return np.cumsum(new) - 1


def mark_absences(obs: pd.DataFrame, flagged_now=frozenset(), same_club: bool = SAME_CLUB) -> tuple[np.ndarray, np.ndarray]:
    """For each row of obs (sorted by key, then time): absent (the match is inside an absence) and skip (it does
    not count as his role). A run of 0-minute matches is an absence if
    - the player was a regular starter before it (60+ minutes in REGULAR_STARTS of his last REGULAR_MATCHES
      role matches) and the run has MIN_GAP or more matches, or
    - one of its matches has an FPL flag (the flagged column), or the run is his newest and he is in
      flagged_now (flagged in the newest saved list). A run just before a flag belongs to the same absence.
    skip: an absence with SKIP_MIN_GAP or more matches, or with a flag.
    same_club (step 3b.2): a run stops at a club change, and the regular-starter test counts only his role matches
    in his current spell at the club (see spells). So a 0-minute run at a new club is an absence only with a flag.
    Role matches: the matches that are not inside an absence. Only earlier matches decide about a run,
    so the rows up to a deadline get the same marks with or without the later rows (no look-ahead)."""
    keys = obs["key"].to_numpy()
    spell = spells(obs) if same_club else np.zeros(len(obs), dtype=int)
    zero = (obs["minutes"].to_numpy(float) <= 0).tolist()
    start60 = (obs["minutes"].to_numpy(float) >= 60).tolist()
    flag = obs["flagged"].to_numpy(bool).tolist() if "flagged" in obs else [False] * len(obs)
    absent, skip = np.zeros(len(obs), dtype=bool), np.zeros(len(obs), dtype=bool)
    if not len(obs):
        return absent, skip
    edges = np.flatnonzero(np.r_[True, keys[1:] != keys[:-1], True])
    for a, b in zip(edges[:-1], edges[1:]):
        recent: list[bool] = []  # 60+ minutes in his role matches, newest last
        key_flagged_now = int(keys[a]) in flagged_now
        i = a
        while i < b:
            if i > a and spell[i] != spell[i - 1]:
                recent = []  # a new club: the regular-starter test starts again
            if not zero[i]:
                recent.append(start60[i])
                i += 1
                continue
            j = i
            while j < b and zero[j] and spell[j] == spell[i]:
                j += 1
            last5 = recent[-REGULAR_MATCHES:]
            regular = len(last5) == REGULAR_MATCHES and sum(last5) >= REGULAR_STARTS
            flagged = any(flag[i:j]) or (j == b and key_flagged_now)
            if (regular and j - i >= MIN_GAP) or flagged:
                absent[i:j] = True
                skip[i:j] = flagged or j - i >= SKIP_MIN_GAP
            else:
                recent.extend([False] * (j - i))
            i = j
    return absent, skip


@dataclass
class History:
    """Each player's weighted bucket counts, made from his past role matches, and his absence state (see summarise)."""
    season: str | None  # the season the predictions are for
    table: pd.DataFrame  # indexed by key: ROLE_COLUMNS, all_ROLE_COLUMNS, matches, minutes_1_59, minutes_60_89, STATE_COLUMNS
    newest: dict = field(default_factory=dict)  # season -> newest gameweek in the history (for the look-ahead check)
    league_minutes: tuple = LEAGUE_MINUTES  # league average minutes in 1-59 and in 60-89, from the history


def absence_state(obs: pd.DataFrame, absent: np.ndarray) -> pd.DataFrame:
    """Each key's absence state at the end of obs (sorted by key, then time). Columns (ABSENCE_COLUMNS):
    - out_len: he is in an absence now: the matches missed so far (0 = not out).
    - ret_len: the length of his newest absence that has ended (0 = none, or more than BACK_MATCHES matches ago).
    - since: his matches since that absence ended (1 = the first match back is his newest match)."""
    keys = obs["key"].to_numpy()
    if not len(obs):
        return pd.DataFrame(columns=ABSENCE_COLUMNS, dtype="int64").rename_axis("key")
    edges = np.flatnonzero(np.r_[True, keys[1:] != keys[:-1], True])
    rows = []
    for a, b in zip(edges[:-1], edges[1:]):
        ab = absent[a:b]
        out_len = 0
        while out_len < b - a and ab[b - a - 1 - out_len]:
            out_len += 1
        ret_len, since = 0, 0
        if out_len == 0 and ab.any():
            last_absent = int(np.flatnonzero(ab)[-1])
            since = (b - a) - 1 - last_absent
            if since <= BACK_MATCHES:
                ret_len = 1
                while last_absent - ret_len >= 0 and ab[last_absent - ret_len]:
                    ret_len += 1
            else:
                since = 0
        rows.append((int(keys[a]), out_len, ret_len, since))
    return pd.DataFrame(rows, columns=["key"] + ABSENCE_COLUMNS).set_index("key")


def _role(role: pd.DataFrame, season: str | None, index: pd.Index, prefix: str = "") -> tuple[pd.DataFrame, dict]:
    """The weighted bucket counts and the last match of each key over these role matches (ROLE_COLUMNS, with prefix).
    Also returns the long-run weight of each row (for the minutes per bucket)."""
    newer = role.groupby("key").cumcount(ascending=False).to_numpy(float)  # 0 = his most recent role match
    season_weight = np.where(role["season"].to_numpy() != season, LAST_SEASON_WEIGHT, 1.0)
    onehot = np.eye(4)[role["bucket"].to_numpy(int)]
    keys = role["key"].to_numpy()
    weight = {"recent": 0.5 ** (newer / SHORT_HALF_LIFE) * season_weight,
              "long": 0.5 ** (newer / LONG_HALF_LIFE) * season_weight}
    out = {}
    for name in ("recent", "long"):
        c = pd.DataFrame(onehot * weight[name][:, None], index=keys, columns=range(4)).groupby(level=0).sum()
        for i in range(4):
            out[f"{prefix}{name}_c{i}"] = c[i]
        out[f"{prefix}{name}_w"] = c.sum(axis=1)
    table = pd.DataFrame(out, index=index, columns=[prefix + c for c in COUNT_COLUMNS]).astype("float64").fillna(0.0)
    last = role.loc[newer == 0].set_index("key")["bucket"]
    table[f"{prefix}last"] = last.reindex(index).astype("float64")
    return table, weight


def summarise(obs: pd.DataFrame, season: str | None, flagged_now=frozenset(), same_club: bool = SAME_CLUB) -> History:
    """The rules for each player (key) in obs:
    - recent_c0..3 and recent_w, long_c0..3 and long_w: his weighted bucket counts and their total, over his role
      matches (absences with SKIP_MIN_GAP+ matches or a flag left out). A match counts
      0.5 ** (newer role matches / half-life), and LAST_SEASON_WEIGHT if it is from an earlier season.
      features() adds the prior and turns them into shares.
    - last: the bucket of his most recent role match (empty: none).
    - all_recent_c0..3, ..., all_last: the same with every match (as in step 3b). Used while he is out.
    - matches: all his matches in the history.
    - minutes_1_59, minutes_60_89: his average minutes in these buckets (long-run weights), pulled toward the
      league average with BUCKET_MINUTES_PRIOR matches.
    - out_len, ret_len, since: his absence state (see absence_state).
    - missed_w: the long-run weight of his matches inside absences that do not count as his role.
    same_club: see mark_absences (step 3b.2)."""
    if obs.empty:
        cols = ROLE_COLUMNS + [f"all_{c}" for c in ROLE_COLUMNS] + ["matches", "minutes_1_59", "minutes_60_89"]
        return History(season, pd.DataFrame(columns=cols + STATE_COLUMNS).rename_axis("key"))
    if "flagged" not in obs:
        obs = obs.assign(flagged=False)
    obs = obs.sort_values(["key", "season", "gameweek"], kind="stable").reset_index(drop=True)
    absent, skip = mark_absences(obs, flagged_now, same_club)
    matches = obs.groupby("key").size()
    role = obs[~skip]
    table, weight = _role(role, season, matches.index)
    every, weight_all = _role(obs, season, matches.index, "all_")
    table = table.join(every)
    missed = pd.Series(np.where(skip, weight_all["long"], 0.0), index=obs["key"].to_numpy()).groupby(level=0).sum()
    table["matches"] = matches
    keys = role["key"].to_numpy()
    league_minutes = []
    for b, col, default in ((1, "minutes_1_59", LEAGUE_MINUTES[0]), (2, "minutes_60_89", LEAGUE_MINUTES[1])):
        in_b = role["bucket"].to_numpy() == b
        league = float(role.loc[in_b, "minutes"].mean()) if in_b.any() else default
        w = np.where(in_b, weight["long"], 0.0)
        wb = pd.Series(w, index=keys).groupby(level=0).sum().reindex(table.index).fillna(0.0)
        mb = pd.Series(w * role["minutes"].to_numpy(), index=keys).groupby(level=0).sum().reindex(table.index).fillna(0.0)
        table[col] = (mb + BUCKET_MINUTES_PRIOR * league) / (wb + BUCKET_MINUTES_PRIOR)
        league_minutes.append(league)
    table = table.join(absence_state(obs, absent))
    table["missed_w"] = missed.reindex(table.index).fillna(0.0)
    newest = obs.groupby("season")["gameweek"].max().astype(int).to_dict()
    return History(season, table.rename_axis("key"), newest, tuple(league_minutes))


# ---------- 2. new players: price band and position ----------

def price_band(positions, prices) -> np.ndarray:
    """The price band of each player: 0 (cheapest), 1 (low), 2 (middle) or 3 (high), from his price above his
    position's lowest price (BASE_PRICE) and PRICE_BANDS. -1 if the position or the price is unknown.
    Example: a midfielder at £4.5-4.9m is cheapest, £5.0-5.4m low, £5.5-6.9m middle, £7.0m or more high."""
    pos = pd.Series(positions, dtype="object").to_numpy()
    price = pd.to_numeric(pd.Series(prices, dtype="object"), errors="coerce").to_numpy(float)
    base = np.array([BASE_PRICE.get(p, np.nan) if isinstance(p, str) else np.nan for p in pos], dtype=float)
    above = np.round(price - base, 2)
    band = np.searchsorted(np.asarray(PRICE_BANDS), above, side="right")
    return np.where(np.isnan(above), -1, band)


def new_player_table(position, band, bucket) -> dict:
    """The new-player shares by position and price band, from new players' matches (no history before them).
    Each band starts with PRIOR_CELL_MATCHES matches of its position's shares, except the top band: it has few new
    players, so it starts from the band below it (else a £10m signing would look like an average new player).
    Each position starts with PRIOR_CELL_MATCHES matches of all new players' shares.
    Returns {"all": [4], pos: {"any": [4], band name: [4]}}."""
    pos = np.asarray(pd.Series(position, dtype="object").fillna("").to_numpy(), dtype=object)
    band, bucket = np.asarray(band, dtype=int), np.asarray(bucket, dtype=int)
    onehot = np.eye(4)[bucket]
    m = PRIOR_CELL_MATCHES
    overall = (onehot.sum(axis=0) + m * np.asarray(NEW_PLAYER)) / (len(bucket) + m)
    table = {"all": [round(float(v), 6) for v in overall]}
    for p in POSITIONS:
        sel = pos == p
        p_shares = (onehot[sel].sum(axis=0) + m * overall) / (sel.sum() + m)
        cells = {"any": [round(float(v), 6) for v in p_shares]}
        below = p_shares
        for j, name in enumerate(PRICE_BAND_NAMES):
            s = sel & (band == j)
            start = below if j == len(PRICE_BAND_NAMES) - 1 else p_shares
            shares = (onehot[s].sum(axis=0) + m * start) / (s.sum() + m)
            cells[name] = [round(float(v), 6) for v in shares]
            below = shares
        table[p] = cells
    return table


def prior_shares(table: dict | None, positions, bands) -> np.ndarray:
    """Each player's prior shares (n x 4) from the new-player table. Unknown band: his position's shares.
    Unknown position (or no table): all new players' shares (or NEW_PLAYER)."""
    pos = pd.Series(positions, dtype="object").to_numpy()
    bands = np.asarray(bands, dtype=int)
    if not table:
        return np.tile(np.asarray(NEW_PLAYER, dtype=float), (len(pos), 1))
    out = np.empty((len(pos), 4))
    for i, (p, b) in enumerate(zip(pos, bands)):
        cell = table.get(p) if isinstance(p, str) else None
        if cell is None:
            out[i] = table["all"]
        else:
            out[i] = cell[PRICE_BAND_NAMES[b]] if b >= 0 else cell["any"]
    return out


# ---------- 3. the formula's inputs ----------

def choose_role(c: pd.DataFrame, news=None) -> pd.DataFrame:
    """The role that the formula uses, from a frame with ROLE_COLUMNS, all_ROLE_COLUMNS and out_len:
    every match (all_) while he is out, else the role without absences. news (yes/no per row): FPL's news
    gives a return date before the target, so the row is "back": the role without absences."""
    out = c["out_len"].to_numpy(float) > 0
    if news is not None:
        out &= ~np.asarray(news, dtype=bool)
    return pd.DataFrame({col: np.where(out, c[f"all_{col}"].to_numpy(float), c[col].to_numpy(float))
                         for col in ROLE_COLUMNS})


def counts(history: History, keys, news=None) -> pd.DataFrame:
    """The raw history of each key that the formula uses: ROLE_COLUMNS (see choose_role) and STATE_COLUMNS.
    A key with no history gets 0 counts, no last match (-1) and no absence."""
    t = history.table.reindex(pd.Index(np.asarray(keys, dtype="int64")))
    cols = ROLE_COLUMNS + [f"all_{c}" for c in ROLE_COLUMNS] + STATE_COLUMNS
    t = t[cols].astype("float64").reset_index(drop=True)
    t[["last", "all_last"]] = t[["last", "all_last"]].fillna(-1)
    t = t.fillna(0.0)
    out = choose_role(t, news)
    for col in STATE_COLUMNS + ["all_long_w"]:
        out[col] = t[col].to_numpy()
    return out


def role_features(c: pd.DataFrame, priors: np.ndarray) -> np.ndarray:
    """The 13 role values for each row of counts c, in ROLE_FEATURES order: log recent shares (4), log long-run
    shares (4), and the last match's bucket as 5 yes/no values (none, 0, 1-59, 60-89, 90).
    Each share = (weighted count + prior matches x prior share) / (weighted total + prior matches)."""
    out = []
    for name, m in (("recent", SHORT_PRIOR_MATCHES), ("long", LONG_PRIOR_MATCHES)):
        num = c[[f"{name}_c{i}" for i in range(4)]].to_numpy(float) + m * priors
        out.append(np.log(num / (c[f"{name}_w"].to_numpy(float)[:, None] + m)))
    last = c["last"].to_numpy(float).astype(int)
    out.append(np.eye(5)[last + 1])
    return np.hstack(out)


def return_features(c: pd.DataFrame, horizon, news: pd.DataFrame | None = None) -> np.ndarray:
    """The 8 return values for each row, in RETURN_FEATURES order:
    - out_<class>: 1 if he is in an absence now and its length so far is in the class.
    - back_<class>: if he came back from an absence of this class: BACK_FADE ** (matches back at the target - 2).
      The target is match since + 1 + horizon after the return (1 = the first match back, which is in the history).
    news (optional): ret_len and t for rows where FPL's news gives a return date before the target. Then the row
    is "back" with that absence length, and t (the target's match after the return date, at least 2)."""
    n = len(c)
    h = np.broadcast_to(np.asarray(horizon, dtype=float), (n,))
    out_len, ret_len, since = (c[col].to_numpy(float) for col in ABSENCE_COLUMNS)
    t = since + 1 + h
    if news is not None:
        use = news["ret_len"].notna().to_numpy()
        ret_len = np.where(use, news["ret_len"].to_numpy(float), ret_len)
        t = np.where(use, news["t"].to_numpy(float), t)
        out_len = np.where(use, 0.0, out_len)
    k = len(GAP_CLASSES)
    x = np.zeros((n, 2 * k))
    oc, rc = gap_class(out_len), gap_class(np.where(out_len > 0, 0, ret_len))
    rows = np.arange(n)
    x[rows[oc >= 0], oc[oc >= 0]] = 1.0
    back = (rc >= 0) & (t <= BACK_MATCHES + 1)
    x[rows[back], k + rc[back]] = BACK_FADE ** (np.maximum(t[back], 2) - 2)
    return x


def absence_columns(c: pd.DataFrame, horizon, news: pd.DataFrame | None = None) -> np.ndarray:
    """Step 3d.1: the absence that the formula uses for each row (the same rule as return_features), as two whole
    numbers (rows x 2) for step 3d's confidence label:
    - absence_len: the matches of that absence (missed so far if he is still out). 0 = no absence counts.
    - match_back: the target's match after the absence (1 = the first match back). 0 = he is still out.
      With a return date in FPL's news, the formula counts from 2 (see news_returns), and so does match_back."""
    n = len(c)
    h = np.broadcast_to(np.asarray(horizon, dtype=float), (n,))
    out_len, ret_len, since = (c[col].to_numpy(float) for col in ABSENCE_COLUMNS)
    t = since + 1 + h
    if news is not None:
        use = news["ret_len"].notna().to_numpy()
        ret_len = np.where(use, news["ret_len"].to_numpy(float), ret_len)
        t = np.where(use, news["t"].to_numpy(float), t)
        out_len = np.where(use, 0.0, out_len)
    out = out_len > 0
    back = ~out & (ret_len > 0) & (t <= BACK_MATCHES + 1)
    return np.column_stack([np.where(out, out_len, np.where(back, ret_len, 0.0)), np.where(back, t, 0.0)]).astype(int)


def missed_features(c: pd.DataFrame) -> np.ndarray:
    """The 2 values in MISSED_FEATURES order: the share of his matches (long-run weights) inside absences that do
    not count as his role, and log(1 + their weight). c: missed_w and all_long_w."""
    missed, total = c["missed_w"].to_numpy(float), c["all_long_w"].to_numpy(float)
    share = np.where(total > 0, missed / np.where(total > 0, total, 1.0), 0.0)
    return np.column_stack([share, np.log1p(missed)])


def design(feature_values: np.ndarray, horizon) -> np.ndarray:
    """The formula's inputs: the rule and return values and a constant, then the same times NEAR_FADE ** horizon.
    horizon: gameweeks ahead (0 = the next gameweek). One number, or one per row."""
    n = len(feature_values)
    near = np.broadcast_to(NEAR_FADE ** np.asarray(horizon, dtype=float), (n,))[:, None]
    base = np.hstack([feature_values, np.ones((n, 1))])
    return np.hstack([base, base * near])


def features(history: History, keys, horizon=0, priors: np.ndarray | None = None,
             news: pd.DataFrame | None = None) -> np.ndarray:
    """The 23 values (FEATURES order) for each key. priors: each key's prior shares (default NEW_PLAYER).
    A key with no history gets his prior shares and "none" for the last match."""
    c = counts(history, keys, None if news is None else news["ret_len"].notna().to_numpy())
    if priors is None:
        priors = np.tile(np.asarray(NEW_PLAYER, dtype=float), (len(c), 1))
    return np.hstack([role_features(c, priors), return_features(c, horizon, news), missed_features(c)])


def bucket_minutes(history: History, keys) -> np.ndarray:
    """minutes_1_59 and minutes_60_89 for each key. A key with no history gets the league averages."""
    t = history.table.reindex(pd.Index(keys, dtype="int64"))
    out = np.array(t[["minutes_1_59", "minutes_60_89"]], dtype=float)
    for j in range(2):
        out[np.isnan(out[:, j]), j] = history.league_minutes[j]
    return out


# ---------- 4. the formula ----------

def _softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def apply_formula(weights: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The four chances (0, 1-59, 60-89, 90) for each row of the design x. weights: one column per bucket
    1-59, 60-89 and 90. Bucket 0 is the reference (its weights are 0)."""
    return _softmax(np.hstack([np.zeros((len(x), 1)), x @ weights]))


def fit_formula(x: np.ndarray, outcome: np.ndarray, ridge: float = RIDGE, max_rounds: int = 50,
                start: np.ndarray | None = None) -> np.ndarray:
    """Fit the formula's weights: multinomial logistic regression, Newton's method, with a small ridge
    penalty. outcome: the real bucket (0 to 3) of each row. start: weights to start from (default 0).
    Returns weights (inputs x 3)."""
    n, d = x.shape
    y = np.eye(4)[np.asarray(outcome, dtype=int)][:, 1:]
    w = np.zeros((d, 3)) if start is None else np.array(start, dtype=float)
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
    new_player: dict | None = None  # new-player shares by position and price band (see new_player_table)
    keepers: dict | None = None  # step 3b.2: the keepers' limit from past seasons (see keeper_limit)

    @property
    def keeper_limit(self) -> float | None:
        return None if not self.keepers else float(self.keepers["limit"])


def load_formula(path: Path = WEIGHTS_FILE) -> Formula:
    """Read weights.json. It must be made with the settings in this file and the inputs in DESIGN."""
    if not Path(path).exists():
        raise FileNotFoundError(f"No formula weights at {path}. Run: python -m src.fpl.model.minutes.tune --save")
    raw = json.loads(Path(path).read_text())
    if raw.get("inputs") != DESIGN:
        raise ValueError("weights.json has other inputs than model.py. Run: python -m src.fpl.model.minutes.tune --save")
    if raw.get("settings") != settings():
        raise ValueError("weights.json was made with other settings than model.py. "
                         "Run: python -m src.fpl.model.minutes.tune --save")
    weights = np.array([raw["weights"][c] for c in PROB_COLUMNS[1:]], dtype=float).T
    return Formula(weights=weights, seasons=list(raw["seasons"]), rows=int(raw["rows"]),
                   made_at=str(raw["made_at"]), settings=raw["settings"], new_player=raw.get("new_player"),
                   keepers=raw.get("keepers"))


def save_formula(weights: np.ndarray, seasons: list[str], rows: int, new_player: dict | None = None,
                 keepers: dict | None = None, path: Path = WEIGHTS_FILE) -> None:
    """Write weights.json (tune.py does this)."""
    payload = {
        "about": "Steps 3b, 3b.1 and 3b.2 minutes formula. Made by: python -m src.fpl.model.minutes.tune --save. "
                 "Do not edit by hand.",
        "made_at": pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%MZ"),
        "seasons": seasons, "rows": int(rows), "settings": settings(), "inputs": DESIGN,
        "new_player": new_player, "keepers": keepers,
        "weights": {c: [round(float(v), 6) for v in weights[:, j]] for j, c in enumerate(PROB_COLUMNS[1:])},
    }
    Path(path).write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n")


def chances(formula: Formula, history: History, keys, horizon, priors: np.ndarray | None = None,
            news: pd.DataFrame | None = None) -> np.ndarray:
    """The four chances for each key, before FPL's flags. horizon: gameweeks ahead (one number or one per key)."""
    return apply_formula(formula.weights, design(features(history, keys, horizon, priors, news), horizon))


# ---------- 4b. one keeper per match (step 3b.2) ----------

def keeper_limit(position, minutes, team, match) -> dict:
    """The keepers' limit from real matches: the average number of goalkeepers who play in a team's match (1 + the
    share of matches with a keeper substitution). position, minutes, team, match: one value per player-match.
    Only team-matches with a keeper in the rows count. Returns {"limit", "team_matches", "with_two"}."""
    t = pd.DataFrame({"gk": pd.Series(position, dtype="object").to_numpy() == "GK",
                      "played": pd.to_numeric(pd.Series(minutes), errors="coerce").to_numpy(float) > 0,
                      "team": pd.Series(team, dtype="object").to_numpy(), "match": pd.Series(match, dtype="object").to_numpy()})
    t = t.dropna(subset=["team", "match"])
    g = t.groupby(["team", "match"])
    n = (t["gk"] & t["played"]).groupby([t["team"], t["match"]]).sum()[g["gk"].any()]
    if n.empty:
        return {"limit": 1.0, "team_matches": 0, "with_two": 0}
    return {"limit": round(float(n.mean()), 4), "team_matches": int(len(n)), "with_two": int((n >= 2).sum())}


def one_keeper(p: np.ndarray, keeper, group, order, cap=None, limit: float = 1.0) -> np.ndarray:
    """One keeper per match (step 3b.2). A team's goalkeepers share one place in each match.
    p: chances (n x 4) after FPL's flags. keeper: yes/no per row. group: the team and gameweek of each row
    (one label per row). order: each row's own chance to play from the formula, before the flags: it orders the
    keepers. cap: each row's cap from FPL's flags (default none). limit: the keepers' chances to play add up to
    this (keeper_limit: 1 + the share of matches with a keeper substitution).
    For each team and gameweek with two or more keepers, ordered by their own chance:
    - The first keeps his chance to play (after his flag's cap).
    - The others share the rest (limit minus the first's chance), in proportion to their own chances, each within
      his own cap. So a backup cannot be as likely to play as the starter, and when the first keeper is flagged
      out, the rest goes to the backups.
    Each keeper's split of 1-59, 60-89 and 90 minutes stays in proportion; p_0 takes the rest.
    Other rows (outfield players, a team's only keeper, rows with no team) do not change."""
    p = np.array(p, dtype=float, copy=True)
    n = len(p)
    keeper = np.asarray(keeper, dtype=bool)
    cap = np.ones(n) if cap is None else np.minimum(np.asarray(cap, dtype=float), 1.0)
    order = np.asarray(order, dtype=float)
    labels = pd.Series(group, dtype="object").to_numpy()
    idx = np.flatnonzero(keeper & pd.notna(labels))
    if not len(idx):
        return p
    play = 1 - p[:, 0]
    target = play.copy()
    for rows in pd.Series(idx).groupby(labels[idx].astype(str), sort=False).agg(list):
        if len(rows) < 2:
            continue
        rows = np.array(sorted(rows, key=lambda r: (-order[r], r)))
        first, others = rows[0], rows[1:]
        target[others] = _share(play[others], cap[others], max(limit - play[first], 0.0))
    scale = np.where(play > 0, target / np.where(play > 0, play, 1.0), 0.0)
    p[:, 1:] *= scale[:, None]
    p[:, 0] = 1 - p[:, 1:].sum(axis=1)
    return p


def _share(own: np.ndarray, bound: np.ndarray, total: float) -> np.ndarray:
    """total shared in proportion to own, with no share above its bound (the rest goes to the others)."""
    out = np.zeros(len(own))
    free = (own > 0) & (bound > 0)
    left = min(total, float(bound[free].sum()))
    for _ in range(len(own) + 1):
        if left <= 1e-12 or not free.any():
            break
        share = left * own[free] / own[free].sum()
        room = bound[free] - out[free]
        if (share <= room + 1e-12).all():
            out[free] += share
            break
        full = np.flatnonzero(free)[share > room]
        left -= float(room[share > room].sum())
        out[full] = bound[full]
        free[full] = False
    return out


# ---------- 5. this season's history and the public table ----------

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


def earlier_seasons(season: str | None, data_dir: Path = load.DATA_DIR) -> pd.DataFrame:
    """Observations from the saved past seasons that ended before this season (step 2b), keyed by player code."""
    parts = []
    for s in past.saved_seasons(data_dir):
        if season is not None and s >= season:
            continue
        pg = past.player_gameweeks(s, data_dir=data_dir)
        names = club_names(past.teams(s, data_dir=data_dir))
        parts.append(observations(pg.assign(key=pg["player_code"], club=with_club(pg, names)), s))
    return pd.concat(parts, ignore_index=True) if parts else observations(
        pd.DataFrame(columns=["key", "gameweek", "n_fixtures", "minutes"]), season or "")


def flag_matches(pg: pd.DataFrame, players: pd.DataFrame, gameweeks: pd.DataFrame) -> pd.Series:
    """For each row of this season's player_gameweeks: True if the newest saved player list before the
    gameweek's deadline flags the player (see is_flagged). Lists start on 28 Nov 2026."""
    out = pd.Series(False, index=pg.index)
    if players.empty or pg.empty:
        return out
    lists = players.dropna(subset=["player_id", "saved_at"]).assign(
        flag=lambda d: is_flagged(d["status"], d["chance_next"]))
    lists = lists[["player_id", "saved_at", "flag"]].astype({"player_id": "int64"}).sort_values("saved_at")
    dl = gameweeks.set_index("gameweek")["deadline_time"]
    rows = pd.DataFrame({"i": pg.index, "player_id": pg["player_id"].astype("int64").to_numpy(),
                         "deadline": pg["gameweek"].map(dl).to_numpy()}).dropna(subset=["deadline"])
    if rows.empty:
        return out
    rows["deadline"] = pd.to_datetime(rows["deadline"], utc=True)
    joined = pd.merge_asof(rows.sort_values("deadline"), lists, left_on="deadline", right_on="saved_at",
                           by="player_id", direction="backward")
    out.loc[joined["i"].to_numpy()] = joined["flag"].fillna(False).astype(bool).to_numpy()
    return out


def this_season_observations(tables: dict[str, pd.DataFrame], codes: dict[int, int]) -> pd.DataFrame:
    """This season's observations (step 2, as of the tables' time), with FPL's flags before each match
    (tables["players"]: the saved lists; no lists: no flags) and the club names (tables["teams"])."""
    season = season_of(tables["gameweeks"])
    pg = tables["player_gameweeks"]
    players = tables.get("players", pd.DataFrame())
    pg = pg.assign(key=player_keys(pg["player_id"], codes), flagged=flag_matches(pg, players, tables["gameweeks"]),
                   club=with_club(pg, club_names(tables.get("teams"))))
    return observations(pg, season)


def flagged_now(players: pd.DataFrame, codes: dict[int, int]) -> frozenset:
    """The keys of the players that the newest saved list flags."""
    plist = newest_list(players)
    if plist.empty:
        return frozenset()
    keys = player_keys(plist["player_id"], codes)
    return frozenset(int(k) for k in keys[is_flagged(plist["status"], plist["chance_next"])].dropna())


def this_season_history(tables: dict[str, pd.DataFrame], codes: dict[int, int], earlier: pd.DataFrame) -> History:
    """The history for this season's predictions: this season's finished gameweeks (step 2, as of the
    tables' time), the earlier seasons' observations and FPL's flags in the saved lists."""
    season = season_of(tables["gameweeks"])
    now = this_season_observations(tables, codes)
    return summarise(pd.concat([earlier, now], ignore_index=True), season,
                     flagged_now(tables.get("players", pd.DataFrame()), codes))


def club_gameweeks(fixtures: pd.DataFrame, as_of: pd.Timestamp, first_gameweek: int) -> pd.DataFrame:
    """Each club's future gameweeks: team_id, gameweek, kickoff (the club's first future kickoff in it).
    A match is future if it has not kicked off at as_of. Matches with no gameweek (postponed) are left out."""
    sides = future_matches(fixtures, as_of, first_gameweek)
    out = sides.groupby(["team_id", "gameweek"], as_index=False).agg(kickoff=("kickoff_time", "min"))
    return out.astype({"team_id": "int64", "gameweek": "int64"})


def future_matches(fixtures: pd.DataFrame, as_of: pd.Timestamp, first_gameweek: int) -> pd.DataFrame:
    """One row per club per future match: team_id, gameweek, kickoff_time."""
    fx = fixtures[~fixtures["finished"].fillna(False) & fixtures["gameweek"].notna()]
    fx = fx[fx["kickoff_time"].isna() | (fx["kickoff_time"] > as_of)]
    fx = fx[fx["gameweek"] >= first_gameweek]
    sides = pd.concat([fx[["gameweek", "kickoff_time"]].assign(team_id=fx["home_team_id"]),
                       fx[["gameweek", "kickoff_time"]].assign(team_id=fx["away_team_id"])], ignore_index=True)
    return sides.dropna(subset=["team_id"]).astype({"team_id": "int64", "gameweek": "int64"})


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


def news_returns(rows: pd.DataFrame, plist: pd.DataFrame, history: History, keys: pd.Series,
                 tables: dict[str, pd.DataFrame], as_of: pd.Timestamp) -> pd.DataFrame:
    """For each target row: ret_len and t when FPL's news gives a return date before the target (else empty).
    ret_len = the matches he has missed so far + his club's matches from as_of until the return date.
    t = the target's match after the return date (1 = the first), at least 2: the formula learned "back" from
    players whose first match back was already played. A return shorter than MIN_GAP matches is no absence."""
    out = pd.DataFrame({"ret_len": np.nan, "t": np.nan}, index=rows.index)
    flagged = plist[is_flagged(plist["status"], plist["chance_next"])]
    if flagged.empty or rows.empty:
        return out
    fx = future_matches(tables["fixtures"], as_of, int(rows["gameweek"].min()))
    out_len = history.table["out_len"].reindex(pd.Index(keys.astype("int64"))).fillna(0).to_numpy()
    info = flagged.set_index("player_id")
    for i, (pid, team, kickoff) in enumerate(zip(rows["player_id"], rows["team_id"], rows["kickoff"])):
        if pid not in info.index or pd.isna(kickoff):
            continue
        back = flags.return_date(info.at[pid, "news"], info.at[pid, "saved_at"])
        if back is None or kickoff.tz_convert("UTC").normalize() < back:
            continue
        club = fx.loc[fx["team_id"] == team, "kickoff_time"].dropna().dt.tz_convert("UTC").dt.normalize()
        missed = int(out_len[i]) + int((club < back).sum())
        if missed < MIN_GAP:
            continue
        t = int(((club >= back) & (club <= kickoff.tz_convert("UTC").normalize())).sum())
        out.iloc[i] = (missed, max(t, 2))
    return out


def predict(tables: dict[str, pd.DataFrame], history: History, formula: Formula, as_of,
            codes: dict[int, int], positions: dict[int, str] | None = None) -> pd.DataFrame:
    """minute_probs from step 2 tables (gameweeks, fixtures, players, player_gameweeks, all as of one time).
    One row per player in the newest player list, per future gameweek in which his club plays.
    codes: player_id -> player_code, the same as for the history. positions: player_id -> position
    (default: the newest list's)."""
    when = _as_of(as_of)
    rows = target_rows(tables, when)
    if rows.empty:
        return _frame([])
    plist = newest_list(tables["players"])
    keys = player_keys(rows["player_id"], codes)
    horizon = (rows["gameweek"] - as_of_gameweek(tables["gameweeks"])).to_numpy(float)
    info = plist.drop_duplicates("player_id").set_index("player_id")
    pos = rows["player_id"].map(positions) if positions else rows["player_id"].map(info["position"])
    pos = pos.fillna(rows["player_id"].map(info["position"]))
    band = price_band(pos, rows["player_id"].map(info["price"]))
    priors = prior_shares(formula.new_player, pos, band)
    news = news_returns(rows, plist, history, keys, tables, when)
    own = chances(formula, history, keys.astype("int64"), horizon, priors, news)
    cap = flags.caps(plist, rows, tables["gameweeks"])
    p = flags.apply_caps(own, cap)
    if formula.keeper_limit is not None:  # step 3b.2: one keeper per match
        p = one_keeper(p, (pos == "GK").to_numpy(), rows["team_id"].astype(str) + "|" + rows["gameweek"].astype(str),
                       1 - own[:, 0], cap, formula.keeper_limit)
    minutes = bucket_minutes(history, keys.astype("int64"))
    out = rows[["player_id", "gameweek"]].copy()
    for j, col in enumerate(PROB_COLUMNS):
        out[col] = p[:, j]
    out["minutes_1_59"], out["minutes_60_89"] = minutes[:, 0], minutes[:, 1]
    out["expected_minutes"] = p[:, 1] * minutes[:, 0] + p[:, 2] * minutes[:, 1] + p[:, 3] * 90.0
    # Step 3d.1: the label inputs (they do not change the chances)
    known = history.table["matches"].reindex(pd.Index(keys.astype("int64"))) if len(history.table) else None
    out["history_matches"] = 0 if known is None else known.fillna(0).astype(int).to_numpy()
    use_news = news["ret_len"].notna().to_numpy()
    absence = absence_columns(counts(history, keys.astype("int64"), use_news), horizon, news)
    out["absence_len"], out["match_back"] = absence[:, 0], absence[:, 1]
    return _frame(out)


def load_tables(as_of=None, data_dir: Path = load.DATA_DIR) -> dict[str, pd.DataFrame]:
    """The five step 2 tables that the model uses, as of one time."""
    return {
        "teams": load.teams(as_of, data_dir),
        "gameweeks": load.gameweeks(as_of, data_dir),
        "fixtures": load.fixtures(as_of, data_dir),
        "players": load.players(as_of, data_dir),
        "player_gameweeks": load.player_gameweeks(as_of, data_dir),
    }


def minute_probs(as_of=None, data_dir: Path = load.DATA_DIR) -> pd.DataFrame:
    """One row per player per future gameweek in which his club plays: player_id, gameweek, p_0, p_1_59,
    p_60_89, p_90 (they add up to 1), expected_minutes, minutes_1_59, minutes_60_89, and (step 3d.1) the label
    inputs history_matches (his matches in the history: 0 = a new player), absence_len and match_back (see absence_columns).
    The chances are for each match: in a double gameweek they apply to each of the two matches.
    Uses only data that existed at as_of (None = now). The players are those in the newest player list."""
    when = _as_of(as_of)
    tables = load_tables(as_of, data_dir)
    season = season_of(tables["gameweeks"])
    codes = player_codes(data_dir)
    history = this_season_history(tables, codes, earlier_seasons(season, data_dir))
    return predict(tables, history, load_formula(), when, codes, player_positions(data_dir))
