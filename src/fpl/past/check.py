"""Step 2b check: are the four past seasons saved, complete and correct?

Run: python -m src.fpl.past.check

Reads only the files in data/past/. Needs no internet.
Prints one block per season (matches, gameweeks, goals, columns, clubs), then one line per rule:
OK, PROBLEM or INFO. Exits with code 1 if any rule is a PROBLEM.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from . import tables
from .fetch import CLUB_LIST_SEASONS, DATA_DIR, SEASONS, files_for

# Stats that every season has in every gameweek. An empty value here is a problem.
CORE_STATS = ("minutes", "goals", "assists", "own_goals", "clean_sheets", "goals_conceded", "saves",
              "penalties_saved", "penalties_missed", "yellow_cards", "red_cards", "bonus", "bps", "total_points")
PRICE_RANGE = (3.0, 20.0)  # £m. FPL prices are about £3.5m to £15.5m. Outside this range, a value is wrong.
MAX_OWNERSHIP_DIFF = 0.2  # points: largest allowed average gap to FPL's own season-end ownership


@dataclass(frozen=True)
class Expect:
    """What a complete season looks like. Tests pass smaller numbers for their small fake seasons."""
    seasons: tuple = SEASONS
    club_lists: tuple = CLUB_LIST_SEASONS
    matches: int = 380
    gameweeks: int = 38
    clubs: int = 20
    changes: int = 3  # promoted clubs and relegated clubs per season
    as_of_gameweek: int = 10


def _names(values) -> str:
    values = sorted(values)
    return ", ".join(values) if values else "none"


def _gws(values) -> str:
    values = sorted(int(v) for v in values)
    text = ", ".join(f"GW{v}" for v in values[:6])
    return text + (f" and {len(values) - 6} more" if len(values) > 6 else "")


def check_files(data_dir: Path, expect: Expect) -> list[tuple[str, str]]:
    """Every season and club list is saved, and each file still has the fingerprint that the job saved."""
    out, missing, changed = [], [], []
    for season in (*expect.club_lists, *expect.seasons):
        folder = data_dir / "past" / season
        files = files_for(season, expect.seasons)
        meta_path = folder / "meta.json"
        if not meta_path.exists():
            missing.append(season)
            continue
        listed = json.loads(meta_path.read_text()).get("files", {})
        for name in files:
            path = folder / name
            if name not in listed or not path.exists():
                missing.append(f"{season}/{name}")
                continue
            with gzip.open(path, "rb") as fh:
                digest = hashlib.sha256(fh.read()).hexdigest()
            if digest != listed[name].get("sha256"):
                changed.append(f"{season}/{name}")
    if missing:
        out.append(("PROBLEM", f"Files: not saved: {', '.join(missing)}. "
                               f"Start the 'Save past seasons' job on GitHub (Actions page)."))
    if changed:
        out.append(("PROBLEM", f"Files: changed after the job saved them: {', '.join(changed)}. "
                               f"Only the job may write to data/past."))
    if not missing and not changed:
        out.append(("OK", f"Files: {len(expect.seasons)} seasons and {len(expect.club_lists)} club lists are saved. "
                          f"No file changed since the job saved it."))
    return out


def _league_bottom(fx: pd.DataFrame, n: int) -> set[int]:
    """The n clubs at the bottom of the final table: points, then goal difference, then goals."""
    home = pd.DataFrame({"team": fx["home_team_id"], "gf": fx["home_goals"], "ga": fx["away_goals"]})
    away = pd.DataFrame({"team": fx["away_team_id"], "gf": fx["away_goals"], "ga": fx["home_goals"]})
    rows = pd.concat([home, away]).astype("int64")
    rows["pts"] = (rows["gf"] > rows["ga"]) * 3 + (rows["gf"] == rows["ga"])
    table = rows.groupby("team").sum().assign(gd=lambda d: d["gf"] - d["ga"])
    return set(table.sort_values(["pts", "gd", "gf"]).index[:n].astype(int))


def check_season(season: str, t: dict[str, pd.DataFrame], notes: dict, expect: Expect):
    """Returns (block lines to print, results) for one season."""
    tm, gw, fx, pg = (t[k][t[k]["season"] == season] for k in ("teams", "gameweeks", "fixtures", "player_gameweeks"))
    block, out = [], []
    meta = notes.get("meta") or {}
    saved = pd.Timestamp(meta["saved_at"]).strftime("%Y-%m-%d %H:%M UTC") if meta.get("saved_at") else "?"
    block.append(f"{season} (source commit {str(meta.get('commit', '?'))[:7]}, saved {saved})")

    # Matches and gameweeks.
    done = fx["finished"].fillna(False) & fx["home_goals"].notna() & fx["away_goals"].notna()
    gws_with_matches = set(fx["gameweek"].dropna().astype(int))
    no_matches = set(gw["gameweek"].astype(int)) - gws_with_matches
    block.append(f"- Matches: {len(fx)}, in {len(gws_with_matches)} gameweeks. Finished with a score: {int(done.sum())}.")
    block.append(f"- Gameweeks: {len(gw)} (GW{int(gw['gameweek'].min())} to GW{int(gw['gameweek'].max())}). "
                 f"No matches: {_gws(no_matches) if no_matches else 'none'}.")
    if len(fx) == expect.matches and done.all() and len(gw) == expect.gameweeks \
            and set(gw["gameweek"].astype(int)) == set(range(1, expect.gameweeks + 1)):
        out.append(("OK", f"{season}: {len(fx)} matches, all finished, and {len(gw)} gameweeks."))
    else:
        out.append(("PROBLEM", f"{season}: {len(fx)} matches ({int(done.sum())} finished with a score) and "
                               f"{len(gw)} gameweeks. Expected {expect.matches} and {expect.gameweeks}."))
    if no_matches:
        out.append(("INFO", f"{season}: {_gws(no_matches)} has no matches, so it has no deadline. "
                            f"FPL moved its matches to other gameweeks."))

    # Goals: player goals + own goals = match goals, per gameweek.
    player_goals = (pg["goals"] + pg["own_goals"]).groupby(pg["gameweek"]).sum()
    match_goals = (fx["home_goals"] + fx["away_goals"]).groupby(fx["gameweek"]).sum()
    wrong = [g for g in sorted(gws_with_matches) if player_goals.get(g, 0) != match_goals.get(g, 0)]
    block.append(f"- Goals: {int(match_goals.sum())} in the matches. Player goals + own goals: {int(player_goals.sum())}.")
    if wrong:
        details = "; ".join(f"GW{g}: players {player_goals.get(g, 0)}, matches {match_goals.get(g, 0)}" for g in wrong[:3])
        out.append(("PROBLEM", f"{season} goals: player goals do not match match goals in {len(wrong)} gameweek(s). {details}."))
    else:
        out.append(("OK", f"{season} goals: player goals + own goals = match goals in all {len(gws_with_matches)} "
                          f"gameweeks with matches."))

    # Players and IDs.
    double = int((pg["n_fixtures"] > 1).sum())
    block.append(f"- Players: {pg['player_id'].nunique()}, in {len(pg)} player-gameweek rows "
                 f"({double} rows with 2 or more matches).")
    problems = []
    if pg["player_code"].isna().any():
        problems.append(f"{int(pg['player_code'].isna().sum())} rows have no player_code")
    pairs = pg[["player_id", "player_code"]].dropna().drop_duplicates()
    if pairs["player_id"].duplicated().any() or pairs["player_code"].duplicated().any():
        problems.append("a player_id has two player codes, or a code has two player_ids")
    if pg["team_id"].isna().any() or not set(pg["team_id"].dropna().astype(int)) <= set(tm["team_id"].astype(int)):
        problems.append("a row has no club, or a club that is not in the club list")
    if notes.get("conflicting_copies"):
        problems.append(f"{notes['conflicting_copies']} rows are two different versions of one player in one match")
    if notes.get("two_clubs_in_a_gameweek"):
        problems.append(f"{notes['two_clubs_in_a_gameweek']} players play for two clubs in one gameweek")
    bad_minutes = pg["minutes"].isna() | (pg["minutes"] < 0) | (pg["minutes"] > 90 * pg["n_fixtures"])
    if bad_minutes.any():
        problems.append(f"{int(bad_minutes.sum())} rows have empty minutes, or minutes below 0 or above 90 per match")
    empty_core = [c for c in CORE_STATS if pg[c].isna().any()]
    if empty_core:
        problems.append(f"stats that every season has are empty in some rows: {', '.join(empty_core)}")
    if problems:
        out.append(("PROBLEM", f"{season} players: {'; '.join(problems)}."))
    else:
        out.append(("OK", f"{season} players: every row has a player_code and a club. Minutes are between 0 and 90 "
                          f"per match. The basic stats have no empty values."))

    # Columns: when each later stat starts.
    first = notes.get("first_gameweek", {})
    starts: dict[int | None, list[str]] = {}
    for col, gw_no in first.items():
        starts.setdefault(gw_no, []).append(col)
    parts = [f"from GW{g}: {', '.join(c)}" for g, c in sorted((g, c) for g, c in starts.items() if g is not None)]
    if None in starts:
        parts.append(f"not in this season: {', '.join(starts[None])}")
    block.append(f"- Columns: {'; '.join(parts)}. All other stats: every gameweek.")

    # Clubs, promoted and relegated.
    promoted = set(tm.loc[tm["promoted"].fillna(False), "name"])
    relegated = set(tm.loc[tm["relegated"].fillna(False), "name"])
    block.append(f"- Clubs: {len(tm)}. Promoted: {_names(promoted)}. Relegated: {_names(relegated)}.")
    unknown = tm["promoted"].isna().any() or tm["relegated"].isna().any()
    if len(tm) != expect.clubs or unknown or len(promoted) != expect.changes or len(relegated) != expect.changes:
        out.append(("PROBLEM", f"{season} clubs: {len(tm)} clubs, {len(promoted)} promoted, {len(relegated)} relegated"
                               f"{' (a club list next to this season is missing)' if unknown else ''}. "
                               f"Expected {expect.clubs}, {expect.changes} and {expect.changes}."))
    else:
        out.append(("OK", f"{season} clubs: {len(tm)} clubs. {len(promoted)} promoted and {len(relegated)} "
                          f"relegated are marked."))
        if done.all() and len(fx):
            bottom = set(tm.set_index("team_id").loc[sorted(_league_bottom(fx, expect.changes)), "name"])
            if bottom != relegated:
                out.append(("INFO", f"{season} clubs: the bottom {expect.changes} of the table ({_names(bottom)}) are not "
                                    f"the relegated clubs. Points deductions can cause this. Look at the club lists."))

    # Player list (past_players): same rows as player_gameweeks, valid values, ownership proven against FPL.
    pl = t["players"][t["players"]["season"] == season]
    keys = ["gameweek", "player_id"]
    managers = notes.get("managers", {})
    empty_gws = notes.get("ownership_empty_gameweeks", [])
    if len(pl):
        first_gw, last_gw = min(managers, default=None), max(managers, default=None)
        crowd = (f"Managers: {managers[first_gw]:,.0f} at GW{first_gw}, {managers[last_gw]:,.0f} at GW{last_gw}."
                 if managers else "Managers: unknown.")
        block.append(f"- Player list: {len(pl)} rows. Prices £{pl['price'].min():.1f}m to £{pl['price'].max():.1f}m. "
                     f"{crowd} Ownership empty: {_gws(empty_gws) if empty_gws else 'none'}.")
    problems = []
    if not pl[keys].reset_index(drop=True).equals(pg[keys].reset_index(drop=True)):
        problems.append("its rows are not the same player-gameweeks as player_gameweeks")
    if not pl["position"].isin(tables.POSITIONS).all():
        problems.append(f"positions other than GK, DEF, MID and FWD: {_names(set(pl['position'].dropna()) - set(tables.POSITIONS))}")
    if (pl.groupby("player_id")["position"].nunique() > 1).any():
        problems.append("a player has two positions in the season")
    low, high = PRICE_RANGE
    if pl["price"].isna().any() or (pl["price"] < low).any() or (pl["price"] > high).any():
        problems.append(f"a price is empty, or not between £{low:.1f}m and £{high:.1f}m")
    pct = pl["selected_pct"]
    if (pct < 0).any() or (pct > 100).any():
        problems.append("an ownership value is below 0% or above 100%")
    if pct[~pl["gameweek"].isin(empty_gws)].isna().any():
        problems.append("ownership is empty in a gameweek where every club has a match")
    if pl["player_code"].isna().any() or pl["club"].isna().any() or pl["name"].isna().any():
        problems.append("a row has no player_code, club or name")
    if problems:
        out.append(("PROBLEM", f"{season} player list: {'; '.join(problems)}."))
    elif len(pl):
        out.append(("OK", f"{season} player list: one row per player-gameweek. Positions are GK, DEF, MID or FWD, "
                          f"one per player. Prices are £{pl['price'].min():.1f}m to £{pl['price'].max():.1f}m. "
                          f"Ownership is between 0% and 100%."))
    proof = notes.get("ownership_vs_fpl")
    if proof is None:
        out.append(("INFO", f"{season} ownership: the last gameweek has no ownership values, "
                            f"so the comparison with FPL's season-end ownership cannot run."))
    elif proof["mean"] <= MAX_OWNERSHIP_DIFF:
        out.append(("OK", f"{season} ownership: at GW{proof['gameweek']} it matches FPL's season-end ownership. "
                          f"Average gap {proof['mean']:.2f} points, largest {proof['max']:.2f} ({proof['players']} players)."))
    else:
        out.append(("PROBLEM", f"{season} ownership: at GW{proof['gameweek']} the average gap to FPL's season-end "
                               f"ownership is {proof['mean']:.2f} points. Allowed: {MAX_OWNERSHIP_DIFF:.2f}."))
    prices = notes.get("price_vs_fpl")
    if prices is not None and prices["share"] < 0.95:
        out.append(("INFO", f"{season} prices: only {prices['share']:.0%} of GW{prices['gameweek']} prices equal "
                            f"FPL's season-end prices."))
    if empty_gws:
        out.append(("INFO", f"{season} ownership: empty in {_gws(empty_gws)}. In these gameweeks a club has no match, "
                            f"so its players have no row and the number of managers is unknown."))

    # Fixes made to the source rows.
    fixes = []
    if notes.get("copies_removed"):
        fixes.append(f"{notes['copies_removed']} exact copies of rows removed")
    if notes.get("not_players_removed"):
        fixes.append(f"{notes['not_players_removed']} assistant-manager rows removed (not players)")
    block.append(f"- Fixes to the source: {'; '.join(fixes) if fixes else 'none'}.")
    if fixes:
        out.append(("INFO", f"{season}: {'; '.join(fixes)}."))
    return block, out


def check_clubs(t: dict[str, pd.DataFrame], notes: dict) -> list[tuple[str, str]]:
    """Each club has one stable name across seasons, and no two clubs share a name."""
    names_by_code = notes.get("_club_names", {})
    tm = t["teams"]
    codes_per_club = {}
    for code, names in names_by_code.items():
        codes_per_club.setdefault(names[-1], set()).add(code)
    shared = sorted(c for c, codes in codes_per_club.items() if len(codes) > 1)
    out = []
    if tm["club"].isna().any() or shared:
        out.append(("PROBLEM", f"Clubs: {'some clubs have no stable name' if tm['club'].isna().any() else ''}"
                               f"{'; ' if tm['club'].isna().any() and shared else ''}"
                               f"{'two clubs share a name: ' + ', '.join(shared) if shared else ''}."))
    else:
        out.append(("OK", f"Clubs: {tm['club'].nunique()} clubs in the seasons, each with one stable name "
                          f"(FPL's club code ties a club's rows together)."))
    renamed = [f"{' → '.join(names)}" for code, names in sorted(names_by_code.items()) if len(names) > 1]
    if renamed:
        out.append(("INFO", f"Clubs: FPL renamed {len(renamed)} club(s): {'; '.join(renamed)}. "
                            f"The club column uses the newest name, so it matches step 2's club names."))
    return out


def check_as_of(data_dir: Path, seasons: list[str], n: int) -> list[tuple[str, str]]:
    """Load each season at its GW n deadline. Nothing may come from GW n or later."""
    leaks, checked = [], []
    for season in seasons:
        try:
            as_of = tables.deadline(season, n, data_dir)
        except KeyError:
            continue
        t = tables.load_all(season, as_of, data_dir)
        bad = []
        if (t["player_gameweeks"]["gameweek"] >= n).any():
            bad.append("player_gameweeks")
        if (t["gameweeks"].loc[t["gameweeks"]["finished"].fillna(False), "gameweek"] >= n).any():
            bad.append("gameweeks")
        fx = t["fixtures"]
        done = fx[fx["finished"].fillna(False)]
        if (done["kickoff_time"] >= as_of).any() or fx.loc[~fx["finished"].fillna(False), "home_goals"].notna().any():
            bad.append("fixtures")
        if t["teams"]["relegated"].notna().any():
            bad.append("teams (relegated)")
        if (t["players"]["gameweek"] > n).any():
            bad.append("players")
        if bad:
            leaks.append(f"{season}: {', '.join(bad)}")
        checked.append(season)
    if leaks:
        return [("PROBLEM", f"As-of: tables loaded at the GW{n} deadline hold later data. {'; '.join(leaks)}.")]
    if not checked:
        return [("INFO", f"As-of: no season has a GW{n} deadline, so the as-of test cannot run.")]
    return [("OK", f"As-of: tables loaded at the GW{n} deadline of each season ({', '.join(checked)}) hold no results "
                   f"from GW{n} or later, and do not show which clubs go down. The player list stops at GW{n}: "
                   f"its prices and ownership are known at the deadline.")]


def run_checks(data_dir: Path = DATA_DIR, expect: Expect = Expect()):
    """Returns (blocks, results). blocks: the lines to print for each season."""
    results = check_files(data_dir, expect)
    try:
        t = tables.load_all(data_dir=data_dir)
        notes = tables._notes(data_dir)
    except Exception as err:  # the check must report, not crash
        return {}, results + [("PROBLEM", f"The tables do not load: {type(err).__name__}: {err}")]
    blocks = {}
    for season in expect.seasons:
        if season not in notes:
            continue
        blocks[season], season_results = check_season(season, t, notes[season], expect)
        results += season_results
    results += check_clubs(t, notes)
    results += check_as_of(data_dir, [s for s in expect.seasons if s in notes], expect.as_of_gameweek)
    commits = {str((notes[s].get("meta") or {}).get("commit")) for s in expect.seasons if s in notes}
    if len(commits) > 1:
        results.append(("INFO", f"Source: the seasons come from {len(commits)} different source commits."))
    results.append(("INFO", "Deadlines: the source has none. Each deadline is the gameweek's first kickoff minus "
                            "90 minutes. This is FPL's rule: all 38 deadlines of 2026/27 follow it."))
    return blocks, results


def main() -> int:
    blocks, results = run_checks()
    print("Step 2b check: past seasons\n")
    for lines in blocks.values():
        print("\n".join(lines) + "\n")
    for status, text in results:
        print(f"- {status}: {text}")
    problems = sum(1 for s, _ in results if s == "PROBLEM")
    print(f"\nResult: {'all checks OK' if not problems else f'{problems} problem(s) found'}.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
