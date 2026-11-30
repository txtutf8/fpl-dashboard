"""Step 2 check: do the tables load, and do they follow the rules?

Run: python -m src.fpl.load.check

Reads only the files in data/. Needs no internet.
Prints the row count of each table, then one line per rule: OK, PROBLEM or INFO.
Exits with code 1 if any rule is a PROBLEM.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from src.fpl import accepted
from . import loader

AS_OF_GAMEWEEK = 8
SET_PIECE_COLUMNS = ["penalties_order", "corners_and_indirect_freekicks_order", "direct_freekicks_order"]  # step 1.6


def _ids(series: pd.Series) -> set[int]:
    return set(series.dropna().astype(int))


def _short(values) -> str:
    values = sorted(values)
    text = ", ".join(map(str, values[:5]))
    return text + (f" and {len(values) - 5} more" if len(values) > 5 else "")


def check_tables(t: dict[str, pd.DataFrame]) -> list[tuple[str, str]]:
    out = []
    pg, pl, tm, fx, gw = (t["player_gameweeks"], t["players"], t["teams"], t["fixtures"], t["gameweeks"])

    # Every table loads. Empty deadline snapshots are normal before the first deadline.
    for name, df in t.items():
        if df.empty and name != "deadline_snapshots":
            out.append(("PROBLEM", f"Table {name}: no rows."))
    if t["deadline_snapshots"].empty:
        out.append(("INFO", "Table deadline_snapshots: no rows yet. The collector saves one before each deadline."))
    if not any(s == "PROBLEM" for s, _ in out):
        out.append(("OK", "Every table loads from data/."))

    # Every player_id in player_gameweeks exists in players.
    missing = _ids(pg["player_id"]) - _ids(pl["player_id"])
    if missing:
        out.append(("PROBLEM", f"Player IDs: {len(missing)} in player_gameweeks are not in players ({_short(missing)})."))
    else:
        out.append(("OK", "Player IDs: every player in player_gameweeks is in players."))

    # Every team_id exists in teams.
    known = _ids(tm["team_id"])
    used = (_ids(pl["team_id"]) | _ids(pg["team_id"]) | _ids(fx["home_team_id"]) | _ids(fx["away_team_id"]))
    if used - known:
        out.append(("PROBLEM", f"Team IDs: {_short(used - known)} are not in teams."))
    else:
        out.append(("OK", f"Team IDs: every team ID in players, fixtures and player_gameweeks is in teams ({len(known)} clubs)."))
    empty_team = pg[pg["team_id"].isna()]
    if len(empty_team):
        out.append(("INFO", f"Team IDs: {len(empty_team)} player-gameweek rows have no club. These players did not play, "
                            f"and no saved player list shows their club then (for example a summer transfer). "
                            f"Gameweeks: {_short(_ids(empty_team['gameweek']))}."))

    # For each finished gameweek: goals + own goals in player_gameweeks = goals in fixtures.
    finished = _ids(gw.loc[gw["finished"].fillna(False), "gameweek"])
    saved = _ids(pg["gameweek"])
    player_goals = (pg["goals"] + pg["own_goals"]).groupby(pg["gameweek"]).sum()
    match_goals = (fx["home_goals"] + fx["away_goals"]).groupby(fx["gameweek"]).sum()
    wrong = [g for g in sorted(finished & saved) if player_goals.get(g, 0) != match_goals.get(g, 0)]
    if wrong:
        details = "; ".join(f"GW{g}: players {player_goals.get(g, 0)}, matches {match_goals.get(g, 0)}" for g in wrong[:3])
        out.append(("PROBLEM", f"Goals: player goals do not match match goals in {len(wrong)} gameweek(s). {details}."))
    elif finished & saved:
        out.append(("OK", f"Goals: player goals + own goals = match goals in all {len(finished & saved)} finished gameweeks."))
    else:
        out.append(("INFO", "Goals: no finished gameweek has player stats yet."))
    if finished - saved:
        out.append(("INFO", f"Goals: GW {_short(finished - saved)} are finished but have no player stats yet. "
                            f"The collector saves them when FPL marks them as checked."))

    # Step 2.1: every players row has a player code, and IDs and codes match one to one.
    out += check_codes(pl)

    # Step 1.6: the three set-piece order columns exist, and each value is empty or a whole number from 1.
    out += check_set_pieces(pl)

    # Minutes are between 0 and 90 x n_fixtures.
    bad = pg[pg["minutes"].isna() | (pg["minutes"] < 0) | (pg["minutes"] > 90 * pg["n_fixtures"])]
    if len(bad):
        out.append(("PROBLEM", f"Minutes: {len(bad)} rows are empty, below 0 or above 90 per fixture."))
    else:
        out.append(("OK", f"Minutes: all {len(pg)} rows are between 0 and 90 per fixture."))
    return out


def check_codes(pl: pd.DataFrame) -> list[tuple[str, str]]:
    """Every row in players has a player_code. Each player_id has one code, and each code one player_id."""
    if pl.empty:
        return []
    no_code = pl[pl["player_code"].isna()]
    if len(no_code) == len(pl):
        return [("INFO", "Player codes: no saved player list has codes yet. "
                         "The first daily file after step 2.1 adds them, for every row.")]
    out = []
    if len(no_code):
        out.append(("PROBLEM", f"Player codes: {len(no_code)} rows in players have no code. "
                               f"No saved list gives a code for player IDs {_short(_ids(no_code['player_id']))}."))
    else:
        out.append(("OK", f"Player codes: all {len(pl)} rows in players have a code "
                          f"({len(_ids(pl['player_id']))} players)."))
    pairs = pl.dropna(subset=["player_id", "player_code"])[["player_id", "player_code"]].drop_duplicates()
    two_codes = _ids(pairs.loc[pairs["player_id"].duplicated(), "player_id"])
    two_ids = _ids(pairs.loc[pairs["player_code"].duplicated(), "player_code"])
    if two_codes or two_ids:
        out.append(("PROBLEM", f"Player codes: {len(two_codes)} player IDs have more than one code"
                               f"{f' ({_short(two_codes)})' if two_codes else ''}, and {len(two_ids)} codes "
                               f"belong to more than one player ID{f' ({_short(two_ids)})' if two_ids else ''}."))
    else:
        out.append(("OK", "Player codes: each player ID has one code, and each code belongs to one player ID."))
    return out


def check_set_pieces(pl: pd.DataFrame) -> list[tuple[str, str]]:
    """Step 1.6: the players table has the three set-piece order columns. Each value is empty or a whole number
    from 1. Lists from before step 1.6 have no orders: their rows stay empty."""
    if pl.empty:
        return []
    absent = [c for c in SET_PIECE_COLUMNS if c not in pl]
    if absent:
        return [("PROBLEM", f"Set-piece orders: the players table has no column {', '.join(absent)}.")]
    orders = pl[SET_PIECE_COLUMNS]
    values = orders.stack().dropna().astype("float64")  # the filled values only (pandas 3's stack keeps empty ones)
    wrong = int(((values < 1) | (values != values.round())).sum())
    lists = pl.assign(filled=orders.notna().any(axis=1)).groupby(["saved_at", "source"])["filled"].any()
    if not lists.any():
        return [("INFO", "Set-piece orders: no saved player list has set-piece orders yet. "
                         "The first daily file after step 1.6, or the next deadline copy, adds them.")]
    out = []
    if wrong:
        out.append(("PROBLEM", f"Set-piece orders: {wrong} {'value is' if wrong == 1 else 'values are'} "
                               "not a whole number from 1."))
    else:
        out.append(("OK", f"Set-piece orders: {int(lists.sum())} of {len(lists)} saved player lists have orders. "
                          "Every value is empty or a whole number from 1."))
    empty = lists[~lists]
    if len(empty):
        days = sorted(empty.index.get_level_values("saved_at").strftime("%Y-%m-%d"))
        text = (f"1 older player list ({days[0]}) has no orders. It is from before step 1.6. Its rows stay empty."
                if len(empty) == 1 else f"{len(empty)} older player lists ({days[0]} to {days[-1]}) have no orders. "
                "They are from before step 1.6. Their rows stay empty.")
        out.append(("INFO", f"Set-piece orders: {text}"))
    return out


def check_as_of(data_dir: Path, gw_table: pd.DataFrame, n: int = AS_OF_GAMEWEEK) -> list[tuple[str, str]]:
    """Load every table at the deadline of GW n+1. Nothing may come from GW n+1 or later."""
    if n + 1 not in set(gw_table["gameweek"].astype(int)):
        return [("INFO", f"As-of: no GW{n + 1} in the season file, so the as-of test cannot run.")]
    as_of = loader.deadline(n + 1, data_dir)
    t = loader.load_all(as_of, data_dir)
    leaks = []
    if (t["player_gameweeks"]["gameweek"] > n).any():
        leaks.append("player_gameweeks")
    if (t["gameweeks"].loc[t["gameweeks"]["finished"].fillna(False), "gameweek"] > n).any():
        leaks.append("gameweeks")
    done = t["fixtures"][t["fixtures"]["finished"].fillna(False)]
    if (done["gameweek"] > n).any() or (done["kickoff_time"] > as_of).any():
        leaks.append("fixtures")
    if (t["players"]["saved_at"] > as_of).any():
        leaks.append("players")
    if (t["deadline_snapshots"]["saved_at"] > as_of).any():
        leaks.append("deadline_snapshots")
    if leaks:
        return [("PROBLEM", f"As-of: tables loaded as of GW{n} hold data from GW{n + 1} or later: {', '.join(leaks)}.")]
    newest = t["player_gameweeks"]["gameweek"].max()
    return [("OK", f"As-of: tables loaded as of GW{n} (deadline of GW{n + 1}, {as_of:%Y-%m-%d %H:%M} UTC) "
                   f"hold no data from GW{n + 1} or later. Newest player stats: "
                   f"{'none' if pd.isna(newest) else f'GW{newest}'}.")]


def run_checks(data_dir: Path = loader.DATA_DIR) -> tuple[dict[str, int], list[tuple[str, str]]]:
    try:
        tables = loader.load_all(data_dir=data_dir)
    except Exception as err:  # the check must report, not crash
        return {}, [("PROBLEM", f"The tables do not load: {type(err).__name__}: {err}")]
    counts = {name: len(df) for name, df in tables.items()}
    return counts, check_tables(tables) + check_as_of(data_dir, tables["gameweeks"])


def main() -> int:
    counts, results = run_checks()
    print("Step 2 check: data loader\n")
    for name, n in counts.items():
        print(f"- {name}: {n} rows")
    print()
    return accepted.finish(results, "src.fpl.load.check")  # step 4.1: config/accepted.json


if __name__ == "__main__":
    sys.exit(main())
