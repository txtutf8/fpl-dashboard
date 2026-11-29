"""Step 3a.1: start ratings for a season, from last season's final ratings.

How a season's start ratings are made (docs/steps/step-3a.1-teams.md):
1. Last season's final ratings: the fit at the end of last season. That fit has its own start ratings
   when the season before it is saved too, so the seasons form a chain: 2022/23 -> 2023/24 -> ... -> now.
   The oldest saved season starts from average (step 3a's method).
2. Centre them: the average club gets 0 in attack and in defence. The league level takes the rest.
   The predictions do not change.
3. Move each club part of the way to average: start = (1 - START_TO_AVERAGE) x last season's rating.
   A club's form does not carry over in full: players and managers change in the summer, and part of a
   rating is luck.
4. Promoted clubs (in this season's league, not in last season's) start at the average start rating of
   last season's relegated clubs (in last season's league, not in this season's).

Clubs are matched across seasons by name: step 2b's `club` column (one stable name per club), which is
step 2's `name` for the clubs in the league now.

Where last season comes from: step 2b's tables in data/past. For 2026/27, last season is 2025/26.
For 2027/28, last season is 2026/27, which is in step 2's files, not in data/past.
Step 1.4 (season folders) adds a `season` argument to step 2. Then _season_tables must read 2026/27 from
step 2. Until then, a season whose last season is not in data/past gets no start (step 3a's method).

No look-ahead: a season's start uses only seasons that ended before it began.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.fpl import load, past

from . import model

TABLES = ("teams", "gameweeks", "fixtures", "player_gameweeks")
SEASON_END_DELAY = pd.Timedelta(days=1)  # a season's last results count as known 1 day after its last kickoff


def season_of(tables: dict[str, pd.DataFrame]) -> str | None:
    """The season of a set of tables, for example "2026-27". Step 2b's tables have a season column.
    For step 2's tables: the season starts in the year of the GW1 deadline (August)."""
    gws = tables["gameweeks"]
    if "season" in gws and gws["season"].notna().any():
        return str(gws["season"].dropna().iloc[0])
    first = gws["deadline_time"].dropna().min() if len(gws) else pd.NaT
    if pd.isna(first):
        return None
    year = first.year if first.month >= 7 else first.year - 1
    return f"{year}-{str(year + 1)[2:]}"


def previous_season(season: str) -> str:
    """The season before, for example "2025-26" for "2026-27"."""
    year = int(season[:4]) - 1
    return f"{year}-{str(year + 1)[2:]}"


def clubs(teams: pd.DataFrame) -> dict[int, str]:
    """team_id -> the club's stable name. Step 2b has a club column. Step 2's name is the same name."""
    names = teams["club"] if "club" in teams else teams["name"]
    return {int(t): str(n) for t, n in zip(teams["team_id"], names) if pd.notna(t) and pd.notna(n)}


def _season_tables(season: str, data_dir: Path) -> dict[str, pd.DataFrame] | None:
    """A finished past season's four tables (step 2b), with no time limit. None if it is not saved."""
    if season not in past.saved_seasons(data_dir):
        return None
    return {name: getattr(past, name)(season, data_dir=data_dir) for name in TABLES}


def final_model(season: str, data_dir: Path = load.DATA_DIR, to_average: float = model.START_TO_AVERAGE,
                **fit_options) -> model.TeamModel | None:
    """The fit at the end of a past season, with that season's own start ratings.
    None if the season is not saved. fit_options go to model.fit (for example start_matches)."""
    tables = _season_tables(season, data_dir)
    if tables is None:
        return None
    end = tables["fixtures"]["kickoff_time"].max() + SEASON_END_DELAY
    start = season_start(tables, data_dir, to_average, **fit_options)
    return model.fit(tables, end, start=start, **fit_options)


def make_start(last: model.TeamModel, last_clubs: dict[int, str], new_clubs: dict[int, str],
               to_average: float, from_season: str) -> model.Start:
    """Start ratings for the clubs in new_clubs (team_id -> name), from last season's final fit."""
    attack_mean, defence_mean = float(last.attack.mean()), float(last.defence.mean())
    keep = 1 - to_average
    attack, defence = {}, {}
    for i, team in enumerate(last.team_ids):
        if team in last_clubs:
            attack[last_clubs[team]] = keep * (last.attack[i] - attack_mean)
            defence[last_clubs[team]] = keep * (last.defence[i] - defence_mean)
    staying = set(new_clubs.values())
    relegated = [name for name in attack if name not in staying]
    promoted = sorted(t for t, name in new_clubs.items() if name not in attack)
    promoted_attack = float(np.mean([attack[n] for n in relegated])) if relegated else 0.0
    promoted_defence = float(np.mean([defence[n] for n in relegated])) if relegated else 0.0
    return model.Start(
        from_season=from_season, level=last.level + attack_mean + defence_mean, home=last.home,
        attack={t: attack.get(name, promoted_attack) for t, name in new_clubs.items()},
        defence={t: defence.get(name, promoted_defence) for t, name in new_clubs.items()},
        promoted=promoted, relegated=sorted(relegated),
    )


def season_start(tables: dict[str, pd.DataFrame], data_dir: Path = load.DATA_DIR,
                 to_average: float = model.START_TO_AVERAGE, **fit_options) -> model.Start | None:
    """Start ratings for the season of these tables (step 2's tables for this season, or step 2b's for a
    past season). None if last season is not saved: then the fit starts from average, as in step 3a."""
    season = season_of(tables)
    if season is None:
        return None
    last_season = previous_season(season)
    last = final_model(last_season, data_dir, to_average, **fit_options)
    if last is None:
        return None
    last_clubs = clubs(past.teams(last_season, data_dir=data_dir))
    return make_start(last, last_clubs, clubs(tables["teams"]), to_average, last_season)
