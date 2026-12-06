"""Step 6a.1, chunk 2: the model team's score. The step file is docs/steps/step-6a.1-model-team.md.

For each team (the model team, no transfers, FPL's numbers; src/fpl/optimizer/team.py) and each gameweek with a locked
results file (data/gameweeks/gwNN.json.gz, step 2's player_gameweeks):
1. The decision: the team's file for that gameweek, saved before its deadline. With none (a missed deadline): the newest
   earlier file. The team keeps its last squad, best 11 and captain, as in FPL when you do nothing.
2. FPL's automatic substitutions (FPL's rules page): a starter with 0 minutes is replaced by the first bench player, in
   bench order, who played and keeps a valid formation (1 goalkeeper, 3 to 5 defenders, 2 to 5 midfielders, 1 to 3
   forwards). Keeper for keeper: only the bench keeper replaces the keeper.
3. The points: the final 11's FPL points. The captain's count twice. If the captain played 0 minutes, the vice's count
   twice instead; if both played 0 minutes, no one's count twice.
4. Step 6b: minus the decision's hit (4 points per move beyond the free ones), in the gameweek it was made. A missed
   deadline plays the earlier file again, with no new hit. A file of step 6a.1 has no hit (0).
5. Step 6b.1, the chips (the file's `chip`, in the gameweek it was saved for): Triple Captain: the doubled player's
   points count three times (the captain's, else the vice's if the captain played 0 minutes; FPL: "The triple points
   bonus will be passed to your vice-captain"). Bench Boost: all 15 count, with no automatic substitutions. Free Hit:
   the Free Hit squad scores (the file's squad); a missed deadline after it plays the squad that returns
   (`returns_to`). Wildcard: no hit that week (the file's hit is 0). A chip's points: the points with the chip minus
   the same file without it (a Free Hit: minus the squad that returns). Files without chips still read.
Per gameweek and in total. The model team against the other two, over the gameweeks both have.
Step 4.6 (risk R21): each team's bank, so a lead that comes from money left unspent shows. Per gameweek: the bank after
the decision that played it (bank_after). Score.banks: the bank after each team's newest file (a file not scored yet
counts too). After a Free Hit: the bank of the squad that returns (`returns_to`), not the Free Hit squad's.
During a live gameweek: step 4.5's points so far (src.fpl.live.team_so_far): the 11, the captain twice, no automatic
substitutions until the end. Provisional.

Step 6a.2: each challenger's team (model-<variant>, src/fpl/optimizer/team.py) is scored as the model team, from its
start. A team whose variant is no longer an active challenger stopped: it is scored up to its newest file, no further
(Score.stopped). challengers() gives one line per challenger's team: its points since its start, main's model team's
points over the same gameweeks, the gap, and its bank. by_gameweek() adds a column per challenger's team.

Written nowhere: computed from the saved decisions and the results, like the Track record.
Sphere 3 (tracking): it reads the data and the model team's files; it changes neither.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from src.fpl import live as _live
from src.fpl import load
from src.fpl.optimizer import chips as C
from src.fpl.optimizer import team as T
from src.fpl.optimizer.lineup import PLAY_LIMITS

TEAMS = T.TEAMS
NAMES = T.TEAM_NAMES
SAVED, MISSED = "saved", "missed"
ROW_COLUMNS = ["team", "gameweek", "source", "decided_in", "points", "bench_points", "captain", "captain_name",
               "doubled", "doubled_name", "vice_used", "subs", "move", "move_gain", "status", "hit", "chip",
               "chip_points", "bank"]


@dataclass
class Played:
    """One team's gameweek, scored."""
    points: int
    eleven: list[int]  # the final 11, after the automatic substitutions
    subs: list[tuple[int, int]]  # (out, in), in the order made
    doubled: int | None  # whose points count twice: the captain, else the vice, else None
    vice_used: bool
    bench_points: int  # the points of the bench after the substitutions (not added)
    hit: int = 0  # step 6b: taken off `points`
    chip: str | None = None  # step 6b.1: the chip that played (Triple Captain, Bench Boost; a Free Hit's squad scores)


def valid(eleven: list[int], pos: dict[int, str]) -> bool:
    """FPL's formation rules for the 11: 1 GK, 3-5 DEF, 2-5 MID, 1-3 FWD."""
    counts = {q: 0 for q in PLAY_LIMITS}
    for p in eleven:
        if pos.get(p) not in counts:
            return False
        counts[pos[p]] += 1
    return all(lo <= counts[q] <= hi for q, (lo, hi) in PLAY_LIMITS.items())


def auto_subs(starters: list[int], bench: list[int], pos: dict[int, str], played) -> tuple[list[int], list[tuple]]:
    """FPL's automatic substitutions. played(pid) -> True when he played (1+ minutes).
    Each bench player in bench order who played replaces the first starter (in team-sheet order) with 0 minutes whom he
    can replace: keeper for keeper, and the 11 keeps a valid formation. A bench player who did not play is skipped."""
    eleven = list(starters)
    subs = []
    for b in bench:
        if not played(b):
            continue
        for s in [p for p in eleven if p in starters and not played(p)]:
            if (pos.get(s) == "GK") != (pos.get(b) == "GK"):
                continue
            trial = [b if p == s else p for p in eleven]
            if valid(trial, pos):
                eleven = trial
                subs.append((s, b))
                break
    return eleven, subs


def play(decision: dict, minutes: dict[int, int], points: dict[int, int], hit: int = 0, chip: str | None = None
         ) -> Played:
    """One decision against one gameweek's results. minutes and points: player_id -> his gameweek's total (a double
    gameweek: both matches; no row: 0). hit: the points the decision's moves cost (step 6b), taken off.
    chip (step 6b.1): Triple Captain (the doubled player three times) or Bench Boost (all 15, no substitutions)."""
    pos = {int(p["player_id"]): p["position"] for p in decision["squad"]}
    starters = [int(p) for p in decision["starters"]]
    bench = [int(p) for p in decision["bench"]]

    def did(p):
        return minutes.get(p, 0) > 0

    if chip == C.BENCH_BOOST:  # FPL: "The points scored by your benched players ... will be added to your total."
        eleven, subs = starters + bench, []
    else:
        eleven, subs = auto_subs(starters, bench, pos, did)
    captain, vice = int(decision["captain"]), int(decision["vice"])
    doubled = captain if did(captain) else (vice if did(vice) else None)
    times = 2 if chip == C.TRIPLE_CAPTAIN else 1  # the doubled player's extra counts
    total = sum(points.get(p, 0) for p in eleven) + (times * points.get(doubled, 0) if doubled is not None else 0) - hit
    left = [p for p in starters + bench if p not in eleven]
    return Played(int(total), eleven, subs, doubled, doubled is not None and doubled != captain,
                  int(sum(points.get(p, 0) for p in left)), int(hit), chip)


def decision_for(files: dict[int, dict], gameweek: int) -> tuple[dict | None, str]:
    """(the decision that played the gameweek, SAVED or MISSED). A missed deadline plays the newest earlier file.
    Step 6b.1: after a Free Hit, a missed deadline plays the squad that returns (`returns_to`), not the Free Hit squad."""
    if gameweek in files:
        return files[gameweek], SAVED
    earlier = [g for g in files if g < gameweek]
    if not earlier:
        return None, ""
    last = files[max(earlier)]
    back = last.get("returns_to") if last.get("chip") == C.FREE_HIT else None
    return (returned(last) if back else last), MISSED


def returned(decision: dict) -> dict:
    """A Free Hit's file as the squad that returns after it: its squad, bank and 11 (`returns_to`), with no chip."""
    back = decision["returns_to"]
    return {**decision, **{k: back[k] for k in ("squad", "bank", "starters", "bench", "captain", "vice", "formation")},
            "chip": None, "hit": 0}


def bank_after(decision: dict) -> float | None:
    """Step 4.6: the team's bank (£m) after a decision: its `bank` (after this week's moves); after a Free Hit, the
    bank of the squad that returns (`returns_to`). None: the file has no bank."""
    back = decision.get("returns_to") if decision.get("chip") == C.FREE_HIT else None
    value = (back or decision).get("bank")
    return None if value is None else round(float(value), 1)


def chip_of(decision: dict, source: str) -> str | None:
    """The chip a saved decision plays in its own gameweek (step 6b.1); a missed deadline plays none."""
    return decision.get("chip") if source == SAVED else None


def chip_points(decision: dict, source: str, minutes: dict, points: dict, played: Played) -> int | None:
    """The points the chip added: with the chip minus the same file without it (a Free Hit: minus the squad that
    returns). A Wildcard: None (its squad stays, so the gain cannot be split from the week). No chip: None."""
    chip = chip_of(decision, source)
    if chip in (C.TRIPLE_CAPTAIN, C.BENCH_BOOST):
        return played.points - play(decision, minutes, points, played.hit).points
    if chip == C.FREE_HIT and decision.get("returns_to"):
        return played.points - play(returned(decision), minutes, points, played.hit).points
    return None


def _results(data_dir: Path) -> dict[int, tuple[dict, dict]]:
    """gameweek -> (minutes, points) per player, from step 2's player_gameweeks (locked results files only)."""
    pg = load.player_gameweeks(data_dir=data_dir).dropna(subset=["player_id", "gameweek"])
    out = {}
    for g, rows in pg.groupby("gameweek"):
        ids = rows["player_id"].astype("int64")
        out[int(g)] = (dict(zip(ids, rows["minutes"].fillna(0).astype("int64"))),
                       dict(zip(ids, rows["total_points"].fillna(0).astype("int64"))))
    return out


def _name(decision: dict, pid) -> str | None:
    if pid is None:
        return None
    return next((p["name"] for p in decision["squad"] if int(p["player_id"]) == int(pid)), f"Player {pid}")


def hit_of(decision: dict, source: str) -> int:
    """The hit of a saved decision (step 6b); 0 for a missed deadline (the move was made, and paid, once)."""
    return int(decision.get("hit") or 0) if source == SAVED else 0


def _move(decision: dict, source: str) -> tuple[str, float | None]:
    made = T.transfers_of(decision) if source == SAVED else []
    if not made:
        return "", None
    text = ", ".join(f"{m['out_name']} → {m['in_name']}" for m in made)
    hit = hit_of(decision, source)
    return text + (f" (−{hit})" if hit else ""), T.plan_gain(decision)


@dataclass
class Score:
    rows: pd.DataFrame  # ROW_COLUMNS: one row per team per scored gameweek
    files: dict = field(default_factory=dict)  # team -> {gameweek: decision} (proven files only)
    newest: dict = field(default_factory=dict)  # team -> (gameweek, decision): the newest file
    banks: dict = field(default_factory=dict)  # step 4.6: team -> its bank (£m) after its newest file (bank_after)
    stopped: dict = field(default_factory=dict)  # step 6a.2: a challenger's team that stopped -> its newest file's GW


def stopped_teams(data_dir: Path, variants_file: Path | None = None) -> dict[str, int | None]:
    """Step 6a.2: each challenger's team whose variant is no longer an active challenger -> the gameweek of its newest
    file (None: no file counts). A config/variants.json that cannot be read stops no team."""
    try:
        active = set(T.active_challengers(variants_file))
    except (OSError, ValueError):
        return {}
    out = {}
    for team in T.challenger_folders(data_dir):
        if team not in active:
            files = T.decisions(team, data_dir)
            out[team] = max(files) if files else None
    return out


def score(data_dir: Path = load.DATA_DIR, variants_file: Path | None = None) -> Score:
    """Every team's points in every gameweek with a locked results file, from its start.
    Step 6a.2: each challenger's team too; a team that stopped is scored up to its newest file."""
    files = {t: T.decisions(t, data_dir) for t in [*TEAMS, *T.challenger_folders(data_dir)]}
    stopped = stopped_teams(data_dir, variants_file) if len(files) > len(TEAMS) else {}
    results = _results(data_dir) if any(files.values()) else {}
    rows = []
    for team, saved in files.items():
        if not saved:
            continue
        start = min(int(d["start_gameweek"]) for d in saved.values())
        end = stopped.get(team) or T.LAST_GAMEWEEK
        for g in sorted(x for x in results if start <= x <= end):
            decision, source = decision_for(saved, g)
            if decision is None:
                continue
            minutes, points = results[g]
            chip = chip_of(decision, source)
            p = play(decision, minutes, points, hit_of(decision, source), chip)
            move, gain = _move(decision, source)
            rows.append({"team": team, "gameweek": g, "source": source, "decided_in": int(decision["gameweek"]),
                         "points": p.points, "bench_points": p.bench_points, "captain": int(decision["captain"]),
                         "captain_name": _name(decision, decision["captain"]), "doubled": p.doubled,
                         "doubled_name": _name(decision, p.doubled), "vice_used": p.vice_used,
                         "subs": "; ".join(f"{_name(decision, a)} → {_name(decision, b)}" for a, b in p.subs),
                         "move": move, "move_gain": gain, "status": decision.get("status", "") if source == SAVED
                         else MISSED, "hit": p.hit, "chip": chip,
                         "chip_points": chip_points(decision, source, minutes, points, p),
                         "bank": bank_after(decision)})
    table = pd.DataFrame(rows, columns=ROW_COLUMNS)
    newest = {t: (max(f), f[max(f)]) for t, f in files.items() if f}
    return Score(table, files, newest, {t: bank_after(d) for t, (_, d) in newest.items()},
                 {t: g for t, g in stopped.items() if g is not None})


def challengers(sc: Score) -> list[dict]:
    """Step 6a.2: one line per challenger's team with a file, by name: team, variant, start (its first file's
    start_gameweek), points and gameweeks (its scored gameweeks), model (main's model team's points over the same
    gameweeks; None when they share none), shared (how many), diff (its points minus main's, over the shared
    gameweeks), bank (after its newest file), newest (that file's gameweek) and stopped (the gameweek of its last file,
    or None while it runs)."""
    rows = sc.rows
    main = rows[rows["team"] == T.MODEL].set_index("gameweek")["points"]
    out = []
    for team in sorted(t for t, f in sc.files.items() if T.is_challenger(t) and f):
        own = rows[rows["team"] == team].set_index("gameweek")["points"]
        both = own.index.intersection(main.index)
        out.append({"team": team, "variant": T.variant_of(team),
                    "start": min(int(d["start_gameweek"]) for d in sc.files[team].values()),
                    "points": int(own.sum()), "gameweeks": len(own), "since": int(own.index.min()) if len(own) else None,
                    "model": int(main[both].sum()) if len(both) else None, "shared": len(both),
                    "diff": int(own[both].sum() - main[both].sum()) if len(both) else None,
                    "bank": sc.banks.get(team), "newest": sc.newest[team][0] if team in sc.newest else None,
                    "stopped": sc.stopped.get(team)})
    return out


def totals(rows: pd.DataFrame) -> dict:
    """Per team: total points, gameweeks scored and the first one. And the model team against each other team, over
    the gameweeks both have: {"vs": {team: {"diff", "since", "gameweeks"}}}."""
    out = {"teams": {}, "vs": {}}
    for team in TEAMS:
        r = rows[rows["team"] == team]
        if len(r):
            chips = pd.to_numeric(r["chip_points"], errors="coerce") if "chip_points" in r else pd.Series(dtype=float)
            out["teams"][team] = {"points": int(r["points"].sum()), "gameweeks": len(r), "since": int(r["gameweek"].min()),
                                  "chip_points": int(chips.fillna(0).sum()),
                                  "chips": [str(c) for c in r["chip"].dropna()] if "chip" in r else []}
    model = rows[rows["team"] == T.MODEL].set_index("gameweek")["points"]
    for other in TEAMS[1:]:
        o = rows[rows["team"] == other].set_index("gameweek")["points"]
        both = model.index.intersection(o.index)
        if len(both):
            out["vs"][other] = {"diff": int(model[both].sum() - o[both].sum()), "since": int(min(both)),
                                "gameweeks": len(both)}
    return out


BANK_COLUMNS = [f"bank_{t}" for t in TEAMS]  # step 4.6: by_gameweek's bank per team


def by_gameweek(rows: pd.DataFrame) -> pd.DataFrame:
    """One row per gameweek, newest first: each team's points, and the model team's move, chip (step 6b.1) and
    captain. Step 4.6: each team's bank after the decision that played the gameweek (bank_<team>)."""
    if rows.empty:
        return pd.DataFrame(columns=["gameweek", *TEAMS, "move", "chip", "captain", "source", *BANK_COLUMNS])
    rivals = sorted(t for t in rows["team"].unique() if T.is_challenger(t))  # step 6a.2: a column per challenger
    pts = rows.pivot(index="gameweek", columns="team", values="points").reindex(columns=list(TEAMS))
    if "bank" in rows:
        banks = rows.pivot(index="gameweek", columns="team", values="bank").reindex(columns=list(TEAMS))
        pts = pts.join(banks.add_prefix("bank_"))
    if rivals:
        more = rows[rows["team"].isin(rivals)]
        pts = pts.join(more.pivot(index="gameweek", columns="team", values="points").reindex(columns=rivals))
        if "bank" in rows:
            pts = pts.join(more.pivot(index="gameweek", columns="team", values="bank").reindex(columns=rivals)
                           .add_prefix("bank_"))
    model = rows[rows["team"] == T.MODEL].set_index("gameweek")
    chip = model["chip"].reindex(pts.index) if "chip" in model else pd.Series(None, index=pts.index, dtype=object)
    out = pts.assign(move=model["move"].reindex(pts.index).fillna(""), chip=chip,
                     captain=model["doubled_name"].reindex(pts.index),
                     vice_used=model["vice_used"].reindex(pts.index).fillna(False).astype(bool),
                     source=model["source"].reindex(pts.index).fillna(""))
    return out.reset_index().sort_values("gameweek", ascending=False).reset_index(drop=True)


# ---------- step 4.5: during a live gameweek ----------

def picks(decision: dict) -> pd.DataFrame:
    """A decision as step 1.8's picks (player_id, slot, starting, captain), for step 4.5's team_so_far."""
    ids = [int(p) for p in decision["starters"]] + [int(p) for p in decision["bench"]]
    return pd.DataFrame({"player_id": ids, "slot": range(1, len(ids) + 1),
                         "starting": [i < len(decision["starters"]) for i in range(len(ids))],
                         "captain": [p == int(decision["captain"]) for p in ids]})


def so_far(live: _live.Live, data_dir: Path = load.DATA_DIR) -> dict:
    """team -> (step 4.5's TeamSoFar, SAVED or MISSED) for the live gameweek. A team with no decision is left out."""
    out = {}
    for team in TEAMS:
        decision, source = decision_for(T.decisions(team, data_dir), live.gameweek)
        if decision is not None:
            out[team] = (_live.team_so_far(picks(decision), chip_of(decision, source), live), source)
    return out


# ---------- step 4.6: your team in a finished gameweek, as FPL counts it ----------

FPL_SUBS, RULE_SUBS = "fpl", "rule"  # where the substitutions came from


@dataclass
class Final:
    """Your team's finished gameweek (step 4.6): step 4.5's TeamSoFar with FPL's own count, and what changed."""
    team: _live.TeamSoFar  # rows: the final 11 count (15 with Bench Boost); the doubled player x2 (x3)
    subs: list[tuple[int, int]]  # (out, in), in the order made
    source: str  # FPL_SUBS (FPL's automatic_subs), RULE_SUBS (auto_subs on the saved results) or "" (none made)
    captain: int | None  # the captain at the deadline
    doubled: int | None  # whose points count twice (three times): the captain, else the vice, else None
    vice_used: bool


def final_team(picks: pd.DataFrame, chip: str | None, results: _live.Live, fpl_subs: pd.DataFrame | None,
               positions: dict[int, str]) -> Final:
    """Step 4.6: your points in a finished gameweek (FPL has checked it), as the FPL app counts them.
    picks: step 1.8's picks at the deadline (player_id, slot, starting, captain, vice_captain). results: the gameweek's
    saved results in step 4.5's form (app/sources.saved_results). fpl_subs: FPL's automatic_subs (player_out,
    player_in; step 1.8's cut). positions: player_id -> GK, DEF, MID or FWD (for the fallback's formation rule).
    1. The 11: FPL's own substitutions. A pair is made when its starter is still in the 11 and its bench player is not
       (so a picks answer that already shows the swap is not swapped back). FPL gives none and a starter played 0
       minutes: auto_subs (FPL's rule: bench order, keeper for keeper, a valid formation) on the saved results.
       Bench Boost: all 15 count, with no substitutions.
    2. The multipliers: the captain twice (three times with Triple Captain) if he played; else the vice, if he is in
       the final 11 and played; else no one.
    Step 4.5.1's projection follows the same rows: a substitute's projection replaces the starter's."""
    base = _live.team_so_far(picks, chip, results)
    mins = results.players.dropna(subset=["player_id"])
    mins = dict(zip(mins["player_id"].astype("int64"), mins["minutes"].fillna(0).astype("int64")))

    def did(p):
        return mins.get(int(p), 0) > 0

    order = picks.sort_values("slot")
    starters = [int(p) for p in order.loc[order["starting"].astype(bool), "player_id"]]
    bench = [int(p) for p in order.loc[~order["starting"].astype(bool), "player_id"]]
    subs, source = [], ""
    if chip == _live.BENCH_BOOST:
        eleven = starters + bench
    else:
        eleven = list(starters)
        given = [] if fpl_subs is None else [(int(o), int(i)) for o, i in
                                             zip(fpl_subs["player_out"], fpl_subs["player_in"])]
        if given:
            source = FPL_SUBS
            for out, came in given:
                if out in eleven and came in bench and came not in eleven:
                    eleven = [came if p == out else p for p in eleven]
                    subs.append((out, came))
        elif any(not did(p) for p in starters):
            eleven, subs = auto_subs(starters, bench, positions, did)
            source = RULE_SUBS if subs else ""
    def marked(column: str) -> int | None:
        if column not in order:
            return None
        return next((int(p) for p, c in zip(order["player_id"], order[column]) if bool(c)), None)

    captain, vice = marked("captain"), marked("vice_captain")
    doubled = next((p for p in (captain, vice) if p is not None and p in eleven and did(p)), None)
    times = 3 if chip == _live.TRIPLE_CAPTAIN else 2
    rows = base.rows.copy()
    counts = rows["player_id"].astype("int64").isin(eleven)
    mult = [times if int(p) == doubled else (1 if c else 0) for p, c in zip(rows["player_id"], counts)]
    rows = rows.assign(counts=counts.to_numpy(), multiplier=mult)
    rows["counted_points"] = rows["points"].astype("int64") * rows["multiplier"].astype("int64")
    counting = rows[rows["counts"]]
    team = _live.TeamSoFar(
        gameweek=base.gameweek, chip=chip, points=int(counting["counted_points"].sum()),
        bench_points=int(rows.loc[~rows["counts"], "points"].sum()), players=len(counting),
        done=int(counting["state"].isin([_live.FINISHED, _live.NO_MATCH]).sum()), rows=rows,
        fetched_at=base.fetched_at)
    return Final(team, subs, source, captain, doubled, doubled is not None and doubled != captain)
