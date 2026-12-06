"""Step 6a.2: the save job (src/fpl/model/points/save.py) in a hand-made world that can make a squad.

The save tests' own world (fake_points.py: 4 clubs, 20 players) cannot make a 15-player squad with 3 per club. This
module runs the whole save job on step 6a's engine world instead (tests/optimizer/fake_optimizer.py: 8 clubs, 23
players, GW13 to GW19) with the model team's player list (tests/optimizer/fake_team.py). No real team ID and no real
manager's data: every player, club and number is made up.

What it puts in place of the data folder (a monkeypatch, nothing on disk but the job's own files):
- step 2's gameweeks: GW13 to GW16 with fake_team's deadlines; step 2's chip windows: FPL's 2026/27 sets;
- the model's inputs: the engine world's rows from the deadline's gameweek on, and the player list;
- the code version: a fixed text, so a file's bytes do not depend on the commit.
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "optimizer"))

import fake_optimizer as FO  # noqa: E402
import fake_team as F  # noqa: E402
from src.fpl import load, sanity  # noqa: E402
from src.fpl.model.points import engine, save  # noqa: E402

CODE = "abc1234"  # the code version in every saved file
REAL_VARIANTS = Path(__file__).resolve().parents[3] / "config" / "variants.json"
REAL_OPTIMIZER = Path(__file__).resolve().parents[3] / "config" / "optimizer.json"


def gameweeks() -> pd.DataFrame:
    rows = [{"gameweek": g, "deadline_time": d, "finished": False} for g, d in sorted(F.DEADLINES.items())]
    return pd.DataFrame(rows)


def at(gameweek: int, hours_before: float):
    return (F.DEADLINES[gameweek] - pd.Timedelta(hours=hours_before)).to_pydatetime()


def main_entry() -> dict:
    """Today's main variant, as config/variants.json writes it."""
    return next(v for v in json.loads(REAL_VARIANTS.read_text(encoding="utf-8"))["variants"] if v["role"] == "main")


def challenger(name: str, start: int = 13, active: bool = True, **settings) -> dict:
    """A hand-made challenger: main's settings with these changes (default: assists per goal 0.85)."""
    base = main_entry()
    changed = {**base["settings"], **(settings or {"assists_per_goal": 0.85})}
    return {**base, "name": name, "role": "challenger", "start_gameweek": start, "active": active,
            "description": f"hand-made challenger {name}", "settings": changed}


def variants_file(folder: Path, *extra: dict, main_start: int | None = None) -> Path:
    """Today's main (main_start: another start gameweek) and these hand-made variants."""
    base = main_entry()
    items = [{**base, **({"start_gameweek": main_start} if main_start is not None else {})}, *extra]
    path = Path(folder) / "variants.json"
    path.write_text(json.dumps({"variants": items}), encoding="utf-8")
    return path


def optimizer_file(folder: Path, **changes) -> Path:
    """config/optimizer.json with these changes (default draws 200: the save tests stay fast)."""
    values = {**json.loads(REAL_OPTIMIZER.read_text(encoding="utf-8")), "draws": 200, **changes}
    path = Path(folder) / "optimizer.json"
    path.write_text(json.dumps(values), encoding="utf-8")
    return path


# FPL's chip windows with the first set ending at GW14: the model team must play a chip at the GW14 deadline.
ENDING = [("wildcard", 2, 14), ("freehit", 2, 14), ("bboost", 1, 14), ("3xc", 1, 14),
          ("wildcard", 15, 38), ("freehit", 15, 38), ("bboost", 15, 38), ("3xc", 15, 38)]


def install(monkeypatch, players: pd.DataFrame | None = None, chips=None) -> dict:
    """Put the world in place of the data folder. Returns a dict: set "players" or "rows" in it to change them later.
    chips: FPL's chip windows (rows of name, start, stop); None: the 2026/27 sets."""
    state = {"players": F.players() if players is None else players, "chips": chips}
    monkeypatch.setattr(load, "gameweeks", lambda as_of=None, data_dir=None: gameweeks())
    monkeypatch.setattr(load, "chips", lambda as_of=None, data_dir=None: F.chip_windows(state["chips"]))
    monkeypatch.setattr(save, "code_version", lambda: CODE)
    monkeypatch.setattr(sanity, "CLUBS", 8)
    state["rows"] = FO.engine_rows()
    return state


def inputs_maker(state: dict):
    """make_inputs for save.run: the rows from the deadline's gameweek on, and the current player list."""
    def make(as_of, data_dir):
        g = save.next_deadline(gameweeks(), state["now"])[0]
        rows = state["rows"][state["rows"]["gameweek"] >= g].reset_index(drop=True)
        return engine.Inputs(g, rows, state["players"].copy())
    return make


def run(monkeypatch_state: dict, data_dir: Path, gameweek: int, hours_before: float, variants: Path,
        optimizer: Path) -> list[str]:
    """One save run at hours_before the deadline of gameweek, with the job's clock and the model's clock there."""
    now = at(gameweek, hours_before)
    monkeypatch_state["now"] = now
    return save.run(now=now, data_dir=data_dir, variants_file=variants, clock=lambda: now,
                    make_inputs=inputs_maker(monkeypatch_state), optimizer_file=optimizer)


def fresh_list(state: dict, gameweek: int, hours_before: float = 2) -> None:
    """A player list saved 1 hour before the run (the sanity rule's age limit is 6 hours), with the fields the sanity
    rule wants filled in some row (FPL's player code, news, chance of playing)."""
    p = state["players"]
    news = ["Knock - 75% chance of playing" if i == 112 else "" for i in p["player_id"]]
    chance = [75 if i == 112 else c for i, c in zip(p["player_id"], p["chance_next"])]
    state["players"] = p.assign(saved_at=F.DEADLINES[gameweek] - pd.Timedelta(hours=hours_before + 1),
                                player_code=p["player_id"] + 90000, news=news, chance_next=chance)


def with_settings(**changes):
    return replace(F.SETTINGS, **changes)


def boost(state: dict, player: int, xg: float = 0.5) -> None:
    """From now on the player gets this xG share (and 0.6 of it as xA share): a clear move for the model."""
    rows = state["rows"].copy()
    hit = rows["player_id"] == player
    rows.loc[hit, ["xg_share", "xa_share"]] = [xg, 0.6 * xg]
    state["rows"] = rows


def season(state: dict, data_dir: Path, variants: Path, optimizer: Path) -> list[str]:
    """Three deadlines of the hand-made season, as the save job meets them:
    GW13: the first save (a first squad for each team). GW14: Mid D (111) turns strong, and the first chip set ends
    (the model team must play a chip). GW15: a first save 5 hours before, then a refresh 1 hour before."""
    lines = run(state, data_dir, 13, 2, variants, optimizer)
    boost(state, 111, 0.6)
    lines += run(state, data_dir, 14, 2, variants, optimizer)
    lines += run(state, data_dir, 15, 5, variants, optimizer)
    fresh_list(state, 15, 1)
    lines += run(state, data_dir, 15, 1, variants, optimizer)
    return lines
