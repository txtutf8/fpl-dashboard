"""Step 4: the hand-checked example. 10 players in GW20 of 2025/26, from the back-test record (main).

The inputs: step 3d's back-test (the chances of each minute bucket, and the projected points), and the raw FPL file
of the past-season source (data/past/2025-26/merged_gw.csv.gz: total_points, minutes, goals_scored,
expected_goals, assists, expected_assists). The outputs were worked out by hand from the rules:
- error = projected - actual.
- chance to play = 1 - chance of 0 minutes. Most likely bucket = the bucket with the highest chance.
- Real bucket: 0, 1-59, 60-89 or 90 minutes.
- Reason, the first rule that is true: injury (chance to play 75%+ and 0 minutes), minutes (the real bucket is not the
  most likely bucket), finishing (goals and xG, or assists and xA, differ by 1 or more), other.

The example covers every reason, every bucket and every position. The step file shows the same table.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

SEASON, GAMEWEEK = "2025-26", 20
TOLERANCE = 0.01  # points

# player_id, name, position, p_0, p_1_59, p_60_89, p_90, projected, actual, minutes, goals, xg, assists, xa
INPUTS = [
    (661, "Hugo Ekitiké", "FWD", 0.0487, 0.1592, 0.4448, 0.3472, 3.9636, 0, 0, 0, 0.00, 0, 0.00),
    (354, "Ethan Ampadu", "MID", 0.1363, 0.0217, 0.0955, 0.7465, 3.2439, 0, 0, 0, 0.00, 0, 0.00),
    (749, "Mateus Mané", "FWD", 0.1599, 0.2228, 0.0583, 0.5590, 2.6085, 12, 85, 1, 0.04, 1, 0.03),
    (571, "Ben Davies", "DEF", 0.8137, 0.1087, 0.0161, 0.0615, 0.4985, 9, 87, 1, 0.49, 0, 0.07),
    (336, "Harrison Reed", "MID", 0.7001, 0.2662, 0.0241, 0.0097, 0.3847, 8, 1, 1, 0.04, 0, 0.00),
    (21, "Declan Rice", "MID", 0.3665, 0.1169, 0.1302, 0.3863, 2.6843, 17, 90, 2, 0.53, 0, 0.06),
    (125, "Vitaly Janelt", "MID", 0.1246, 0.1728, 0.2830, 0.4196, 2.8276, 11, 90, 0, 0.01, 2, 0.42),
    (684, "Malick Thiaw", "DEF", 0.0765, 0.0421, 0.0601, 0.8212, 3.9526, 17, 90, 1, 0.46, 0, 0.01),
    (469, "Nick Pope", "GK", 0.1030, 0.0057, 0.0389, 0.8524, 3.1777, 6, 90, 0, 0.00, 0, 0.00),
    (449, "Bruno Borges Fernandes", "MID", 0.5147, 0.1748, 0.0737, 0.2368, 2.2228, 0, 0, 0, 0.00, 0, 0.00),
]
# player_id -> (error, chance to play, most likely bucket, real bucket, reason): by hand
HAND = {
    661: (3.9636, 0.9513, "60-89", "0", "injury"),  # 95% to play, 0 minutes: injury comes before minutes
    354: (3.2439, 0.8637, "90", "0", "injury"),
    749: (-9.3915, 0.8401, "90", "60-89", "minutes"),  # also 1 goal and 1 assist from 0.07: minutes comes first
    571: (-8.5015, 0.1863, "0", "60-89", "minutes"),
    336: (-7.6153, 0.2999, "0", "1-59", "minutes"),  # 1 minute, 1 goal
    21: (-14.3157, 0.6335, "90", "90", "finishing"),  # 2 goals from 0.53 xG
    125: (-8.1724, 0.8754, "90", "90", "finishing"),  # 2 assists from 0.42 xA
    684: (-13.0474, 0.9235, "90", "90", "other"),  # 1 goal from 0.46 xG: the gap is below 1; a clean sheet and bonus
    469: (-2.8223, 0.8970, "90", "90", "other"),
    449: (2.2228, 0.4853, "0", "0", "other"),  # 0 minutes, but only a 49% chance to play: not "injury"
}
COLUMNS = ["player_id", "name", "position", "p_0", "p_1_59", "p_60_89", "p_90", "projected", "actual", "minutes",
           "goals", "xg", "assists", "xa"]


def scored_rows() -> pd.DataFrame:
    """The 10 inputs as scored rows (rows.py's columns that errors() uses). The parts are not part of the example."""
    from .rows import PART_COLUMNS, REAL_PART_COLUMNS, ROW_COLUMNS
    df = pd.DataFrame(INPUTS, columns=COLUMNS)
    df = df.assign(record="backtest", variant="main", season=SEASON, gameweek=GAMEWEEK, n_fixtures=1, fpl=np.nan,
                   season_average=np.nan, **{c: 0.0 for c in PART_COLUMNS + REAL_PART_COLUMNS})
    return df.reindex(columns=ROW_COLUMNS)


def compare(err: pd.DataFrame) -> pd.DataFrame:
    """The errors table's rows for the 10 players against the hand values. One row per player: found, the
    differences, and ok (every value matches)."""
    e = err[(err["season"] == SEASON) & (err["gameweek"] == GAMEWEEK)].drop_duplicates("player_id")
    e = e.assign(player_id=e["player_id"].astype("int64")).set_index("player_id")
    inputs = pd.DataFrame(INPUTS, columns=COLUMNS).set_index("player_id")
    out = []
    for pid, (error, chance, likely, real, reason) in HAND.items():
        if pid not in e.index:
            out.append({"player_id": pid, "found": False, "projected_gap": np.nan, "same_result": False,
                        "same_rules": False, "ok": False})
            continue
        r, i = e.loc[pid], inputs.loc[pid]
        same_result = (float(r["actual"]) == float(i["actual"]) and float(r["minutes"]) == float(i["minutes"])
                       and float(r["goals"]) == float(i["goals"]) and abs(float(r["xg"]) - i["xg"]) < 1e-9
                       and float(r["assists"]) == float(i["assists"]) and abs(float(r["xa"]) - i["xa"]) < 1e-9)
        same_rules = (abs(float(r["error"]) - error) <= TOLERANCE and abs(float(r["chance_to_play"]) - chance) <= TOLERANCE
                      and r["bucket_projected"] == likely and r["bucket_actual"] == real and r["reason"] == reason)
        gap = abs(float(r["projected"]) - i["projected"])
        out.append({"player_id": pid, "found": True, "projected_gap": gap, "same_result": same_result,
                    "same_rules": same_rules, "ok": bool(same_result and same_rules and gap <= TOLERANCE)})
    return pd.DataFrame(out)
