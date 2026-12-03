"""Step 6a.1, chunk 3: the "Model team" tab (app/model_team_view.py, render.py, the page). Hand-made decisions only:
no real team ID and no real manager's data."""

import json
import time
from html import escape

import pandas as pd
from streamlit.testing.v1 import AppTest

from app import model_team_view as MV
from app import pitch as P
from app import render as R
from app import selectable, sources
from src.fpl.optimizer import team as T
from src.fpl.record import model_team as RM
from test_app_page import APP, page, run, texts  # noqa: F401  (page: the step 5 fixture)

POSITION = {1: "GK", 2: "GK", **{p: "DEF" for p in range(3, 8)}, **{p: "MID" for p in range(8, 13)},
            **{p: "FWD" for p in range(13, 16)}}


def decision(gameweek=3, status=T.MOVE, move=True, team=T.MODEL, deadline="2026-08-15T10:00:00Z",
             saved_at="2026-08-15T08:00:00Z", start=2) -> dict:
    squad = [{"player_id": p, "name": f"Player <{p}>" if p == 8 else f"Player {p}", "position": POSITION[p],
              "club": p % 8, "buy_price": 5.0, "price": 5.0, "selling_price": 5.0, "points": float(p) / 2,
              "playing": True, "status": "d" if p == 4 else "a", "chance": 75 if p == 4 else None}
             for p in POSITION]
    m = {"out": 16, "in": 13, "out_name": "Old Forward", "in_name": "Player 13", "gain": 2.4, "share": 0.8,
         "better_in": 8, "bank_after": 0.5, "suggested": True}
    return {"team": team, "gameweek": gameweek, "deadline_time": deadline, "saved_at": saved_at, "start_gameweek": start,
            "status": status, "problem": "", "numbers": "xpts", "horizon": [3, 4, 5, 6, 7, 8], "missed": [],
            "free_transfers": 1, "transfers_made": 1 if move else 0, "move": m if move else None,
            "moves": [m] if move else [], "bank": 0.5, "squad": squad,
            "starters": [1, 3, 4, 5, 6, 8, 9, 10, 11, 13, 14], "bench": [2, 12, 15, 7], "captain": 13, "vice": 8,
            "formation": [4, 4, 2], "settings": {"horizon": 6, "draws": 2000, "seed": 1, "min_share": 0.7,
                                                 "min_gain": 1.0}, "players_saved_at": "2026-08-12T05:00:00Z"}


def test_the_hidden_rule_is_the_dashboards_rule():
    """team.py repeats the dashboard's rule (sphere 2 must not import app): both hide FPL's status u."""
    assert T.HIDDEN_STATUS == selectable.HIDDEN_STATUS


def test_cards_and_the_new_player_marked_in():
    d = decision()
    starters, bench = MV.cards(d)
    assert [c.player_id for c in starters] == d["starters"] and [c.player_id for c in bench] == d["bench"]
    assert next(c for c in starters if c.player_id == 4).flagged and not starters[0].flagged
    assert MV.incoming(d) == 13 and MV.incoming(decision(move=False)) is None
    html = P.pitch(starters, bench, 13, 8, incoming=13)
    assert html.count("class='tag in'>IN</span>") == 1 and "bought this gameweek" in html
    assert "Player &lt;8&gt;" in html and "Player <8>" not in html  # escaped


def test_the_lines():
    d = decision()
    before, after = pd.Timestamp("2026-08-15T09:00Z"), pd.Timestamp("2026-08-15T10:00Z")
    assert MV.when_line(d, before) == "Plan for GW3, fixed at the deadline (Sat 15 Aug 10:00 UTC)."
    assert MV.when_line(d, after) == "Played in GW3."
    assert MV.move_line(d) == "Move: Old Forward → Player 13, +2.4 points over 6 gameweeks, better in 8 of 10."
    assert MV.captain_line(d) == "Captain Player 13, vice Player <8>."
    hold = {**decision(status=T.HOLD_STATUS, move=False), "moves": [{**d["move"], "gain": 0.4, "better_in": 6}]}
    assert MV.move_line(hold) == ("Hold: save the transfer. The best move (Old Forward → Player 13) gains 0.4 points "
                                  "over 6 gameweeks, better in 6 of 10.")
    none = {**decision(status=T.NO_MOVE, move=False), "problem": "No move fits the bank."}
    assert MV.move_line(none) == "Hold: no move fits the bank."
    first = {**decision(status=T.FIRST_SQUAD, move=False), "bank": 1.5}
    assert MV.move_line(first) == "First squad: picked fresh for £100m. £1.5m left in the bank."
    assert MV.move_line(decision(status=T.NO_TRANSFERS, move=False)).startswith("No transfers")
    fpl = {**d, "numbers": "ep_next", "move": {**d["move"], "better_in": None, "share": None}}
    assert MV.move_line(fpl) == "Move: Old Forward → Player 13, +2.4 points over next gameweek."
    text = MV.detail_line({**d, "missed": [2]})
    assert "Free transfers: 1. Bank: £0.5m." in text and "horizon 6, 7 of 10, 1.0 point" in text
    assert "Missed deadlines before it: GW2" in text


def test_the_totals_and_the_table():
    rows = pd.DataFrame([
        {"team": T.MODEL, "gameweek": 2, "points": 60, "move": "A → B", "doubled_name": "B", "vice_used": False,
         "source": RM.SAVED},
        {"team": T.MODEL, "gameweek": 3, "points": 50, "move": "", "doubled_name": "C", "vice_used": True,
         "source": RM.MISSED},
        {"team": T.HOLD, "gameweek": 2, "points": 48, "move": "", "doubled_name": "B", "vice_used": False,
         "source": RM.SAVED},
        {"team": T.HOLD, "gameweek": 3, "points": 50, "move": "", "doubled_name": "B", "vice_used": False,
         "source": RM.SAVED},
        {"team": T.FPL, "gameweek": 3, "points": 55, "move": "", "doubled_name": "D", "vice_used": False,
         "source": RM.SAVED}])
    tiles = MV.tiles(RM.totals(rows))
    assert tiles == [("Model team", "110", "since GW2"), ("No transfers", "98", "Model team +12 since GW2"),
                     ("FPL's numbers", "55", "Model team −5 since GW3")]
    table = MV.table_rows(RM.by_gameweek(rows))
    assert table == [{"gameweek": 3, "model": 50, "hold": 50, "fpl": 55, "move": "missed deadline",
                      "captain": "C (vice)"},
                     {"gameweek": 2, "model": 60, "hold": 48, "fpl": None, "move": "A → B", "captain": "B"}]
    html = R.model_team_record(tiles, table, MV.TEAM_NAMES, note=MV.SCORE_NOTE)
    assert "+12 since GW2" in html and "<td class='num'>–</td>" in html and "missed deadline" in html
    assert R.model_team_record([], [], MV.TEAM_NAMES, empty=MV.NO_SCORE).count(escape(MV.NO_SCORE)) == 1


def test_the_live_line():
    class S:
        def __init__(self, points, done=7, players=11):
            self.points, self.done, self.players = points, done, players

    line = MV.live_line({T.MODEL: (S(38), RM.SAVED), T.HOLD: (S(35), RM.SAVED), T.FPL: (S(40), RM.SAVED)}, 15)
    assert line == ("GW15 so far (provisional): Model team 38, No transfers 35, FPL's numbers 40. 7 of 11 of the "
                    "model team's players' matches finished.")
    assert MV.live_line({}, 15) == ""


# ---------- the page ----------

def write(data_dir, d) -> None:
    path = T.file_path(d["team"], d["gameweek"], data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(d))


def model_tab(at: AppTest) -> str:
    tab = next(t for t in at.tabs if t.label == "Model team")
    return "\n".join(str(e.proto.body) for e in tab.get("html"))


def test_the_tab_without_a_decision(page):
    at = run(AppTest.from_file(APP, default_timeout=30))
    assert [t.label for t in at.tabs] == ["Projections", "Your team", "Model team", "Track record"]
    assert MV.NO_FILE in model_tab(at)


def test_the_tab_shows_the_plan_and_the_points(page):
    """GW2's decision is played (the fake world has GW2's results); GW3's is the plan before its deadline."""
    data = sources.DATA_DIR
    write(data, decision(2, deadline="2026-08-08T10:00:00Z", saved_at="2026-08-08T08:00:00Z", start=2))
    write(data, decision(2, team=T.HOLD, status=T.NO_TRANSFERS, move=False, deadline="2026-08-08T10:00:00Z",
                         saved_at="2026-08-08T08:00:00Z", start=2))
    write(data, decision(3, move=False, status=T.HOLD_STATUS))
    at = run(AppTest.from_file(APP, default_timeout=30))
    time.sleep(0.2)
    html = model_tab(run(at))
    for text in ("Plan for GW3, fixed at the deadline (Sat 15 Aug 10:00 UTC).", "class='pitch'",
                 "Captain Player 13, vice Player &lt;8&gt;.", "Model team: points", "GW2",
                 "No transfers", "Model team +0 since GW2", "Old Forward → Player 13"):
        assert text in html, text
    assert "class='tag in'" not in html  # GW3 holds: no new player
