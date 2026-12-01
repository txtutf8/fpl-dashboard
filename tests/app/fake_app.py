"""A small fake world for the step 5 tests. No test reads the real data/ folder.

Projections: 7 players at 4 clubs, made for GW13, matches GW13 to GW20.
- Clubs 1 and 4 play twice in GW14 (a double gameweek). Clubs 2 and 3 have no match in GW15 (a blank).
- Player 41 (DEF) has the top projection in most gameweeks: the largest captain share, but not a MID or FWD.
Record tables: step 4's own fake world (tests/record/fake_record.py), with one or two variants.
Saved files (the data age, the warnings and the spot check): step 2's own fake season (tests/load/fake_data.py).
"""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "record"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "load"))

import fake_data  # noqa: E402
import fake_prices  # noqa: E402
import fake_record  # noqa: E402

from app import sources  # noqa: E402

MADE_FOR = 13
GAMEWEEKS = list(range(13, 21))
TEAMS = {1: ("Arsenal", "ARS"), 2: ("Chelsea", "CHE"), 3: ("Fulham", "FUL"), 4: ("Liverpool", "LIV")}
# player_id: (name, club, position, price, pts_90 level, chances p_0, p_1_59, p_60_89, p_90)
PLAYERS = {
    11: ("Keeper", 1, "GK", 5.0, 4.0, (0.05, 0.0, 0.05, 0.90)),
    12: ("Back", 1, "DEF", 4.0, 3.5, (0.10, 0.10, 0.20, 0.60)),
    21: ("Mid <b>One</b>", 2, "MID", 8.0, 5.5, (0.05, 0.10, 0.25, 0.60)),
    22: ("Cheap Mid", 2, "MID", 4.5, 3.0, (0.20, 0.30, 0.20, 0.30)),
    31: ("Striker", 3, "FWD", 9.0, 6.0, (0.05, 0.05, 0.30, 0.60)),
    32: ("Sub", 3, "FWD", 5.0, 3.0, (0.30, 0.50, 0.10, 0.10)),
    41: ("Wall", 4, "DEF", 6.0, 9.0, (0.02, 0.0, 0.08, 0.90)),
}
# gameweek: list of (fixture_id, home, away)
SCHEDULE = {
    13: [(1301, 1, 2), (1302, 3, 4)],
    14: [(1401, 1, 3), (1402, 2, 4), (1403, 4, 1)],  # clubs 1 and 4 twice
    15: [(1501, 1, 4)],  # clubs 2 and 3: blank
    16: [(1601, 2, 1), (1602, 4, 3)],
    17: [(1701, 3, 1), (1702, 4, 2)],
    18: [(1801, 1, 2), (1802, 3, 4)],
    19: [(1901, 2, 3), (1902, 1, 4)],
    20: [(2001, 4, 1), (2002, 2, 3)],
}
# Step 5.1: the share of managers who own each player (%). All 7 can be picked in FPL (status "a").
OWNED = {11: 12.0, 12: 0.3, 21: 61.3, 22: 4.5, 31: 30.0, 32: 0.0, 41: 20.0}
SHARES = {"pts_appearance": 0.40, "pts_goals": 0.25, "pts_assists": 0.10, "pts_clean_sheet": 0.10, "pts_saves": 0.05,
          "pts_defensive": 0.05, "pts_bonus": 0.10, "pts_deductions": -0.05}
EXPECTED_MINUTES = 70.0


def opponent_strength(opp: int, home: int) -> float:
    """A fixture's multiplier on his points in a full match: harder opponents give less."""
    return {1: 0.85, 2: 0.95, 3: 1.10, 4: 1.00}[opp] * (1.05 if home else 0.95)


def projections() -> pd.DataFrame:
    rows = []
    for gw, matches in SCHEDULE.items():
        for fid, home, away in matches:
            for pid, (_, club, pos, _, level, p) in PLAYERS.items():
                if club not in (home, away):
                    continue
                is_home = int(club == home)
                opp = away if is_home else home
                pts90 = level * opponent_strength(opp, is_home)
                b = {"pts_1_59": 0.35 * pts90, "pts_60_89": 0.85 * pts90, "pts_90": pts90}
                xpts = p[1] * b["pts_1_59"] + p[2] * b["pts_60_89"] + p[3] * b["pts_90"]
                shares = dict(SHARES) if pos == "GK" else {**SHARES, "pts_saves": 0.0,
                                                           "pts_appearance": SHARES["pts_appearance"] + 0.05}
                rows.append({"variant": "main", "player_id": pid, "made_for_gameweek": MADE_FOR, "target_gameweek": gw,
                             "fixture_id": fid, "opponent_team_id": opp, "home": is_home,
                             "p_0": p[0], "p_1_59": p[1], "p_60_89": p[2], "p_90": p[3],
                             **{k: v * xpts for k, v in shares.items()}, **b, "xpts": xpts})
    return pd.DataFrame(rows)


def players() -> pd.DataFrame:
    saved = pd.Timestamp("2026-11-29 03:12", tz="UTC")
    return pd.DataFrame([{"player_id": pid, "name": n, "team_id": c, "position": pos, "price": price,
                          "status": "a", "news": "", "selected_pct": OWNED[pid], "saved_at": saved}
                         for pid, (n, c, pos, price, _, _) in PLAYERS.items()])


def teams() -> pd.DataFrame:
    return pd.DataFrame([{"team_id": t, "name": n, "short_name": s} for t, (n, s) in TEAMS.items()])


def minutes() -> pd.DataFrame:
    return pd.DataFrame([{"player_id": pid, "gameweek": gw, "expected_minutes": EXPECTED_MINUTES}
                         for pid in PLAYERS for gw in GAMEWEEKS])


def value(proj: pd.DataFrame | None = None) -> pd.DataFrame:
    """Step 3d's value table, by hand. Replacements: DEF = Back (12), MID = Cheap Mid (22), FWD = Sub (32),
    GK = Keeper (11). Captain shares: Wall (DEF) 0.6, Striker 0.25, Mid One 0.125, Sub 0."""
    proj = projections() if proj is None else proj
    tot = proj.groupby("player_id")["xpts"].sum()
    repl = {"GK": 11, "DEF": 12, "MID": 22, "FWD": 32}
    share = {41: 0.6, 31: 0.25, 21: 0.125}
    rows = []
    for pid, (_, _, pos, price, _, _) in PLAYERS.items():
        r = repl[pos]
        rx, rp = float(tot[r]), PLAYERS[r][3]
        extra, gain = price - rp, float(tot[pid]) - rx
        cap = share.get(pid, 0.0) * len(GAMEWEEKS) * 6.0  # the captain gameweeks' points (made up)
        rows.append({"player_id": pid, "made_for_gameweek": MADE_FOR, "xpts_to_gw38": float(tot[pid]),
                     "replacement_xpts": rx, "replacement_price": rp,
                     "pts_per_extra_m": gain / extra if extra > 1e-9 else np.nan,
                     "captain_share": share.get(pid, 0.0),
                     "pts_per_extra_m_with_captain": (gain + cap) / extra if extra > 1e-9 else np.nan})
    return pd.DataFrame(rows)


def projection_data(reference: pd.DataFrame | None = None, reference_gameweek: int | None = None,
                    hidden: dict | None = None) -> sources.ProjectionData:
    """hidden: player_id -> FPL's news, for players FPL hides (status "u", step 5.1). Their value rows go, as in
    sources.selectable_value; the hand value table above keeps the other players' numbers."""
    proj = projections()
    plist = players()
    val = value(proj)
    for pid, news in (hidden or {}).items():
        plist.loc[plist["player_id"] == pid, ["status", "news"]] = ["u", news]
        val = val[val["player_id"] != pid]
    return sources.ProjectionData(
        projections=proj, value=val, minutes=minutes(), players=plist, teams=teams(), made_for=MADE_FOR,
        updated_after=11, list_saved_at=plist["saved_at"].max(), reference=reference,
        reference_gameweek=reference_gameweek)


# ---------- step 4's tables ----------

def record_tables(monkeypatch, tmp_path, names=("main",), kind: str = "backtest") -> tuple[dict, Path]:
    """Step 4's eight tables from its own fake world (tests/record/fake_record.py)."""
    from src.fpl import record
    fake_record.install(monkeypatch)
    Path(tmp_path).mkdir(parents=True, exist_ok=True)
    vf = fake_record.variants_file(tmp_path, names)
    data = tmp_path / "data"
    if kind == "live":
        for gw in range(1, 5):
            for name in names:
                fake_record.write_file(data, fake_record.projections(name, gw), name, gw)
        return record.live_record(data, vf).tables, vf
    return record.backtest_record(data, vf, bt=fake_record.backtest_frame()).tables, vf


# ---------- step 1's saved files: the data age, the warnings (R12) and the spot check (R7) ----------

DAILY_SAVED = "2026-08-12T05:00:00Z"
RESULTS_SAVED = "2026-08-09T06:00:00Z"
FRESH = pd.Timestamp("2026-08-12T12:00:00Z")  # 7 h after the daily files: nothing is wrong
OLD = pd.Timestamp("2026-08-14T12:00:00Z")  # the daily files are 55 h old; GW3's deadline is 22 h away, no copy


def saved_data(data_dir: Path, projections=(1, 2)) -> Path:
    """Step 2's fake season (clubs 1-4; deadlines GW1 1 Aug, GW2 8 Aug, GW3 15 Aug, all 10:00 UTC) with fixed save
    times: daily files 12 Aug 05:00 UTC, results of GW1 and GW2 9 Aug 06:00 UTC, no deadline copy.
    main's projection files for the given gameweeks, each saved 2 hours before its deadline."""
    data_dir = Path(data_dir)
    fake_data.daily_files(data_dir, "2026-08-12", DAILY_SAVED)
    fake_data.gameweek_files(data_dir)
    for path in (data_dir / "gameweeks").glob("gw*.json.gz"):  # the same files, with a fixed save time
        fake_data.write_gz(path, gzip.decompress(path.read_bytes()).decode("utf-8"), RESULTS_SAVED)
    for gw in projections:
        projection_file(data_dir, gw, pd.Timestamp(fake_data.DEADLINES[gw]) - pd.Timedelta(hours=2))
    return data_dir


def projection_file(data_dir: Path, gw: int, saved_at: pd.Timestamp, variant: str = "main") -> None:
    """A saved projection file of main (the content does not matter here) and its meta file with the save time."""
    folder = Path(data_dir) / "projections" / variant
    folder.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"player_id": [10], "xpts": [4.0]}).to_csv(folder / f"gw{gw:02d}.csv.gz", index=False)
    (folder / f"gw{gw:02d}.meta.json").write_text(json.dumps({"saved_at": f"{saved_at:%Y-%m-%dT%H:%M:%SZ}"}))


def deadline_copy(data_dir: Path, gw: int, saved_at: pd.Timestamp) -> None:
    """A complete deadline copy, as the collector saves it (meta.json with "+00:00", as the collector writes it)."""
    folder = Path(data_dir) / "deadlines" / f"gw{gw:02d}"
    boot = fake_data.season("New Name")
    boot["elements"] = fake_data.snapshot_elements()
    fake_data.gz(folder / "bootstrap.json.gz", boot, f"{saved_at:%Y-%m-%dT%H:%M:%SZ}")
    fake_data.gz(folder / "fixtures.json.gz", fake_data.fixtures_json(), f"{saved_at:%Y-%m-%dT%H:%M:%SZ}")
    (folder / "meta.json").write_text(json.dumps({"gameweek": gw, "deadline_time": fake_data.DEADLINES[gw],
                                                  "saved_at": saved_at.isoformat(timespec="seconds")}))


# ---------- step 1.9: FPL's price forecast ----------

# player_id: (FPL's forecast for tonight, %, likelihood, extra). Striker rises, Mid One falls, Wall is locked past
# tonight, Sub is calibrating (no mark), the rest have no change.
PRICE_FORECAST = {11: (50.0, 3, {}), 12: (0.0, 0, {}), 21: (-120.0, -5, {}), 22: (-30.0, -1, {}),
                  31: (130.0, 5, {}), 32: (150.0, 5, {"calibrating": True}),
                  41: (110.0, 5, {"locked": "2026-08-14T15:00:05.123456Z"})}
PRICES_SAVED = (2026, 8, 12, 10, 7)  # 10:07 UTC on 12 Aug, before FRESH (12:00): tonight is 13 Aug 00:00 UTC


def price_elements() -> list[dict]:
    return [fake_prices.element(pid, int(round(PLAYERS[pid][3] * 10)), pct, lik, **extra)
            for pid, (pct, lik, extra) in PRICE_FORECAST.items()]


def write_prices(data_dir: Path, when=PRICES_SAVED) -> Path:
    """One hour file of FPL's price forecast for the 7 fake players, written by the collector."""
    return fake_prices.write(Path(data_dir), fake_prices.at(*when), price_elements())


def with_prices(data: sources.ProjectionData, data_dir: Path, when=PRICES_SAVED) -> sources.ProjectionData:
    """The fake projection data with step 2's newest prices (sources.newest_prices) from one fake hour file."""
    write_prices(data_dir, when)
    data.prices = sources.newest_prices(Path(data_dir))
    return data
