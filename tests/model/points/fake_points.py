"""A small fake world for the step 3d tests: the Outputs of steps 2, 3a, 3b and 3c, as tables.

4 clubs, gameweeks 1 to 6, one week apart. The deadline of GW1 is START.
Each club has 5 players: player_id = club x 10 + role.
- 1 keeper (GK, £4.5m), 2 defender (DEF, £5.0m), 3 midfielder (MID, £8.0m), 4 forward (FWD, £9.0m),
  5 cheap midfielder (MID, £4.5m) who starts about half the time.
Future matches: GW3 to GW6. In GW5, club 1 plays twice (a double gameweek) and club 2 does not play (a blank).
One match has no gameweek (postponed): it gets no projection.

install() puts these tables in place of the real step functions, so no test reads data/.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

START = pd.Timestamp("2026-08-14 17:30", tz="UTC")
CLUBS = [1, 2, 3, 4]
ROLES = {1: ("GK", 4.5), 2: ("DEF", 5.0), 3: ("MID", 8.0), 4: ("FWD", 9.0), 5: ("MID", 4.5)}
# role -> chances (0, 1-59, 60-89, 90)
CHANCES = {1: (0.05, 0.01, 0.02, 0.92), 2: (0.10, 0.05, 0.20, 0.65), 3: (0.05, 0.10, 0.45, 0.40),
           4: (0.05, 0.15, 0.50, 0.30), 5: (0.40, 0.25, 0.20, 0.15)}
RATES = {
    1: dict(xg_share=0.0, xa_share=0.01, dc_prob_90=0.0, dc_prob_60_89=0.0, bonus_90=0.25, saves_90=2.8, cards_90=0.05),
    2: dict(xg_share=0.05, xa_share=0.06, dc_prob_90=0.30, dc_prob_60_89=0.18, bonus_90=0.30, saves_90=0.0, cards_90=0.15),
    3: dict(xg_share=0.20, xa_share=0.25, dc_prob_90=0.10, dc_prob_60_89=0.06, bonus_90=0.45, saves_90=0.0, cards_90=0.12),
    4: dict(xg_share=0.35, xa_share=0.12, dc_prob_90=0.02, dc_prob_60_89=0.01, bonus_90=0.50, saves_90=0.0, cards_90=0.10),
    5: dict(xg_share=0.08, xa_share=0.10, dc_prob_90=0.08, dc_prob_60_89=0.05, bonus_90=0.15, saves_90=0.0, cards_90=0.20),
}
# Step 3d.1's label inputs: player -> (history_matches, absence_len, match_back in the first future gameweek).
# 14 (club 1's forward) is a new player; 22 (club 2's defender) came back from a 3-match absence (his 1st match back).
LABELS = {14: (0, 0, 0), 22: (30, 3, 1)}
# gameweek -> matches (home, away). GW5: club 1 twice, club 2 blank.
MATCHES = {3: [(1, 2), (3, 4)], 4: [(2, 3), (4, 1)], 5: [(1, 3), (4, 1)], 6: [(3, 1), (2, 4)]}


def deadline(gw: int) -> pd.Timestamp:
    return START + pd.Timedelta(days=7 * (gw - 1))


def gameweeks(finished_before: int = 3) -> pd.DataFrame:
    """Step 2's gameweeks: GW1 to GW6; the gameweeks before finished_before are finished."""
    gws = list(range(1, 7))
    return pd.DataFrame({"gameweek": pd.array(gws, dtype="Int64"),
                         "deadline_time": pd.Series([deadline(g) for g in gws], dtype="datetime64[ns, UTC]"),
                         "finished": pd.array([g < finished_before for g in gws], dtype="boolean")})


def player_list(saved_at: pd.Timestamp | None = None) -> pd.DataFrame:
    """Step 2's players: one saved list."""
    saved_at = saved_at or deadline(3) - pd.Timedelta(hours=5)
    rows = []
    for club in CLUBS:
        for role, (pos, price) in ROLES.items():
            rows.append({"date": saved_at.tz_convert(None).normalize(), "player_id": club * 10 + role,
                         "player_code": 1000 + club * 10 + role, "name": f"P{club * 10 + role}", "team_id": club,
                         "position": pos, "price": price, "status": "a", "chance_next": pd.NA, "news": "",
                         "selected_pct": 1.0, "ep_next": 2.0, "saved_at": saved_at, "source": "daily"})
    df = pd.DataFrame(rows)
    return df.astype({"player_id": "Int64", "player_code": "Int64", "team_id": "Int64", "chance_next": "Int64",
                      "saved_at": "datetime64[ns, UTC]"})


def match_predictions(first_gameweek: int = 3) -> pd.DataFrame:
    """Step 3a's match_predictions for the future matches (plain Poisson clean sheets), and one postponed match."""
    rows, fid = [], 200
    for gw, pairs in MATCHES.items():
        if gw < first_gameweek:
            continue
        for home, away in pairs:
            hg, ag = 1.2 + 0.1 * home, 1.0 + 0.05 * away
            rows.append({"fixture_id": fid, "gameweek": gw, "home_team_id": home, "away_team_id": away,
                         "home_goals_pred": hg, "away_goals_pred": ag,
                         "home_cs_prob": float(np.exp(-ag)), "away_cs_prob": float(np.exp(-hg))})
            fid += 1
    rows.append({"fixture_id": 299, "gameweek": None, "home_team_id": 2, "away_team_id": 3, "home_goals_pred": 1.3,
                 "away_goals_pred": 1.1, "home_cs_prob": float(np.exp(-1.1)), "away_cs_prob": float(np.exp(-1.3))})
    return pd.DataFrame(rows).astype({"fixture_id": "Int64", "gameweek": "Int64", "home_team_id": "Int64",
                                      "away_team_id": "Int64"})


def club_gameweeks(first_gameweek: int = 3) -> dict[int, list[int]]:
    """club -> the future gameweeks in which it plays (each gameweek once)."""
    out: dict[int, list[int]] = {c: [] for c in CLUBS}
    for gw, pairs in MATCHES.items():
        if gw < first_gameweek:
            continue
        for club in {c for pair in pairs for c in pair}:
            out[club].append(gw)
    return out


def minute_probs(first_gameweek: int = 3) -> pd.DataFrame:
    """Step 3b's minute_probs: one row per player per gameweek in which his club plays."""
    rows = []
    for club, gws in club_gameweeks(first_gameweek).items():
        for role in ROLES:
            p = CHANCES[role]
            matches, gap, back = LABELS.get(club * 10 + role, (30, 0, 0))
            for i, gw in enumerate(sorted(gws)):
                rows.append({"player_id": club * 10 + role, "gameweek": gw, "p_0": p[0], "p_1_59": p[1],
                             "p_60_89": p[2], "p_90": p[3], "expected_minutes": p[1] * 25 + p[2] * 75 + p[3] * 90,
                             "minutes_1_59": 25.0, "minutes_60_89": 75.0, "history_matches": matches,
                             "absence_len": gap if back + i <= 11 else 0, "match_back": back + i if gap else 0})
    return pd.DataFrame(rows).astype({"player_id": "Int64", "gameweek": "Int64", "history_matches": "Int64",
                                      "absence_len": "Int64", "match_back": "Int64"})


def player_rates(as_of_gameweek: int = 3) -> pd.DataFrame:
    """Step 3c's player_rates: one row per player."""
    rows = []
    for club in CLUBS:
        for role, (pos, _) in ROLES.items():
            rows.append({"player_id": club * 10 + role, "as_of_gameweek": as_of_gameweek, "position": pos,
                         "finishing_factor": 1.0, "minutes_sample": 900.0, **RATES[role]})
    return pd.DataFrame(rows).astype({"player_id": "Int64", "as_of_gameweek": "Int64"})


def install(monkeypatch, finished_before: int = 3, first_gameweek: int = 3, players: pd.DataFrame | None = None):
    """Put the fake tables in place of steps 2, 3a, 3b and 3c (whatever as_of and data_dir they get)."""
    from src.fpl import load
    from src.fpl.model import minutes, rates, teams
    plist = player_list() if players is None else players
    monkeypatch.setattr(load, "players", lambda as_of=None, data_dir=None: plist.copy())
    monkeypatch.setattr(load, "gameweeks", lambda as_of=None, data_dir=None: gameweeks(finished_before))
    monkeypatch.setattr(teams, "match_predictions", lambda as_of=None, data_dir=None: match_predictions(first_gameweek))
    monkeypatch.setattr(minutes, "minute_probs", lambda as_of=None, data_dir=None: minute_probs(first_gameweek))
    monkeypatch.setattr(rates, "player_rates", lambda as_of=None, data_dir=None: player_rates(first_gameweek))


def optimizer_file(tmp_path, **changes) -> Path:
    """Step 6a.1: config/optimizer.json's values with these changes (for example start_gameweek=38)."""
    values = {**json.loads((Path(__file__).resolve().parents[3] / "config" / "optimizer.json").read_text()), **changes}
    path = tmp_path / "optimizer.json"
    path.write_text(json.dumps(values))
    return path


def variants_file(tmp_path, names=("main",), **extra) -> Path:
    """A variants file with these active variants (the first is main), main's settings, and extra fields."""
    from src.fpl.model.points.engine import Settings
    items = []
    for i, name in enumerate(names):
        settings = Settings().to_dict()
        if i:
            settings["assists_per_goal"] = 0.85  # one different setting
        items.append({"name": name, "role": "main" if i == 0 else "challenger", "start_gameweek": 1,
                      "description": f"variant {name}", "active": True, "settings": settings, **extra})
    path = tmp_path / "variants.json"
    path.write_text(json.dumps({"variants": items}))
    return path
