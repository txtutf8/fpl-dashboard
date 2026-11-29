"""Step 3b: FPL's flags cap the chance to play.

FPL gives each player a status, a "chance of playing next round" (0, 25, 50, 75 or 100%) and news.
Step 2's players table has them for each saved player list. The model uses the newest list at as_of.

Rules (docs/steps/step-3b-minutes.md):
1. Status "u" (left the club, or on loan at another club): 0% in every gameweek.
2. A chance below 100%:
   - The next gameweek (the first gameweek whose deadline is after the list was saved): the chance to play
     is at most FPL's chance. "Next round" in FPL means this gameweek.
   - Later gameweeks: the same cap, until the return date in the news ("Expected back 20 Dec",
     "Suspended until 5 Dec"). A match on or after that date has no cap.
   - No return date in the news: injured ("i") and suspended ("s") players keep the cap in every gameweek
     (FPL's news says "Unknown return date"). Others ("d" doubtful, "n" not eligible) have the cap only
     in the next gameweek.
3. No chance from FPL (empty): FPL leaves it empty for fit players. Then status "a" or "d": no cap.
   Status "i", "s", "u" or "n": 0%.
The cap scales the three playing buckets down together, so their shares among themselves stay the same.
The model's chance is kept when it is already below the cap.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}
RETURN_DATE = re.compile(r"\b(?:expected back|suspended until)\s+(\d{1,2})\s+([a-z]{3})", re.IGNORECASE)
OUT_UNTIL_NEWS = {"i", "s"}  # with no return date, the cap stays in every gameweek
ZERO_WITHOUT_CHANCE = {"i", "s", "u", "n"}  # no chance from FPL: 0%
LEFT = "u"  # left the club or on loan elsewhere: 0% in every gameweek
PAST_DATE_DAYS = 60  # a return date up to 60 days before the list counts as this year's date


def return_date(news, saved_at: pd.Timestamp) -> pd.Timestamp | None:
    """The return date in FPL's news, as a UTC day, or None if the news has none.
    The news has no year: the date is the first one from PAST_DATE_DAYS before the list's save time on."""
    if not isinstance(news, str):
        return None
    m = RETURN_DATE.search(news)
    if not m or m.group(2).lower() not in MONTHS:
        return None
    day, month = int(m.group(1)), MONTHS[m.group(2).lower()]
    ref = pd.Timestamp(saved_at).tz_convert("UTC").normalize()
    for year in (ref.year - 1, ref.year, ref.year + 1):
        try:
            date = pd.Timestamp(year=year, month=month, day=day, tz="UTC")
        except ValueError:  # for example 30 Feb
            return None
        if date >= ref - pd.Timedelta(days=PAST_DATE_DAYS):
            return date
    return None


def next_gameweek(gameweeks: pd.DataFrame, saved_at: pd.Timestamp) -> int | None:
    """The gameweek that FPL's "next round" means for a list saved at saved_at: the first deadline after it."""
    later = gameweeks.loc[gameweeks["deadline_time"] > saved_at, "gameweek"]
    return None if later.empty else int(later.min())


def caps(player_list: pd.DataFrame, rows: pd.DataFrame, gameweeks: pd.DataFrame) -> np.ndarray:
    """The cap on the chance to play for each row (1.0 = no cap).
    player_list: one saved list (step 2's players columns: player_id, status, chance_next, news, saved_at).
    rows: player_id, gameweek, kickoff (the club's first future kickoff in that gameweek; empty if unknown)."""
    out = np.ones(len(rows))
    if player_list.empty or rows.empty:
        return out
    info = player_list.drop_duplicates("player_id", keep="last").set_index("player_id")
    deadline = gameweeks.set_index("gameweek")["deadline_time"]
    for i, (pid, gw, kickoff) in enumerate(zip(rows["player_id"], rows["gameweek"], rows["kickoff"])):
        if pid not in info.index:
            continue
        p = info.loc[pid]
        status = str(p["status"]) if pd.notna(p["status"]) else "a"
        if status == LEFT:
            out[i] = 0.0
            continue
        if pd.notna(p["chance_next"]):
            chance = float(p["chance_next"]) / 100
        else:
            chance = 0.0 if status in ZERO_WITHOUT_CHANCE else 1.0
        if chance >= 1:
            continue
        nxt = next_gameweek(gameweeks, p["saved_at"])
        if nxt is None or gw <= nxt:
            out[i] = chance
            continue
        back = return_date(p["news"], p["saved_at"])
        if back is not None:
            when = kickoff if pd.notna(kickoff) else deadline.get(gw, pd.NaT)
            if pd.notna(when) and when.tz_convert("UTC").normalize() < back:
                out[i] = chance
        elif status in OUT_UNTIL_NEWS:
            out[i] = chance
    return out


def apply_caps(p: np.ndarray, cap: np.ndarray) -> np.ndarray:
    """Chances with the cap: if the chance to play (1 - p_0) is above the cap, the three playing buckets
    are scaled down to the cap together, and p_0 takes the rest."""
    p = np.array(p, dtype=float, copy=True)
    play = 1 - p[:, 0]
    over = play > cap
    scale = np.where(over, cap / np.where(play > 0, play, 1), 1.0)
    p[:, 1:] *= scale[:, None]
    p[:, 0] = 1 - p[:, 1:].sum(axis=1)
    return p
