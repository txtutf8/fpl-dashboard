"""Step 4: the hand-checked example. 10 players in GW20 of 2025/26, from the back-test record (main).

The inputs: step 3d's back-test (the chances of each minute bucket, the projected points and their parts), and the
raw FPL file of the past-season source (data/past/2025-26/merged_gw.csv.gz: total_points, minutes, goals_scored,
expected_goals, assists, expected_assists, and the stats behind the real points of each part). The outputs were
worked out by hand from the rules:
- error = projected - actual.
- chance to play = 1 - chance of 0 minutes. Most likely bucket = the bucket with the highest chance.
- Real bucket: 0, 1-59, 60-89 or 90 minutes.
- Real points per part, by FPL's rules from the raw stats (for example Rice: 90 minutes 2, two goals 10,
  14 defensive actions 2, bonus 3 = 17).
- Reason (step 4.1), the first rule that is true: injury (chance to play 75%+ and 0 minutes), minutes (0 minutes),
  else the part with the largest gap (real - projected points) in the direction of the miss.

The example covers every bucket and every position, the two fact rules and four parts (minutes, goals, assists,
clean sheets). The tests cover the other parts. The step file shows the same table.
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
# player_id -> (projected parts from step 3d's back-test, real parts by hand from the raw file). The parts in the
# order of step 3d's table: appearance, goals, assists, clean sheet, saves, defensive, bonus, deductions.
PARTS = {
    661: ((1.7433, 1.3403, 0.2826, 0.0000, 0.0, 0.0077, 0.6812, -0.0916), (0, 0, 0, 0, 0, 0, 0, 0)),
    354: ((1.7056, 0.3832, 0.2359, 0.1656, 0.0, 0.7784, 0.1600, -0.1849), (0, 0, 0, 0, 0, 0, 0, 0)),
    749: ((1.4574, 0.6305, 0.2862, 0.0000, 0.0, 0.0668, 0.2624, -0.0948), (2, 4, 3, 0, 0, 0, 3, 0)),
    571: ((0.2639, 0.0402, 0.0210, 0.1439, 0.0, 0.0678, 0.0091, -0.0473), (2, 6, 0, 0, 0, 0, 1, 0)),
    336: ((0.3337, 0.0217, 0.0307, 0.0091, 0.0, 0.0130, 0.0069, -0.0304), (1, 5, 0, 0, 0, 0, 2, 0)),
    21: ((1.1500, 0.3598, 0.3946, 0.1804, 0.0, 0.3326, 0.3523, -0.0854), (2, 10, 0, 0, 0, 2, 3, 0)),
    125: ((1.5781, 0.1765, 0.2537, 0.2297, 0.0, 0.6224, 0.1037, -0.1365), (2, 0, 6, 0, 0, 2, 1, 0)),
    684: ((1.8048, 0.4239, 0.1497, 1.0381, 0.0, 0.7593, 0.2531, -0.4763), (2, 6, 0, 4, 0, 2, 3, 0)),
    469: ((1.7882, 0.0009, 0.0012, 1.0454, 0.5751, 0.0000, 0.1709, -0.4040), (2, 0, 0, 4, 0, 0, 0, 0)),
    449: ((0.7957, 0.5758, 0.4015, 0.0809, 0.0, 0.1746, 0.2686, -0.0744), (0, 0, 0, 0, 0, 0, 0, 0)),
}
# player_id -> (error, chance to play, most likely bucket, real bucket, reason): by hand
HAND = {
    661: (3.9636, 0.9513, "60-89", "0", "injury"),  # 95% to play, 0 minutes: injury comes before minutes
    354: (3.2439, 0.8637, "90", "0", "injury"),
    749: (-9.3915, 0.8401, "90", "60-89", "goals"),  # gaps: goals +3.37, bonus +2.74, assists +2.71
    571: (-8.5015, 0.1863, "0", "60-89", "goals"),  # 19% to play, 87 minutes, a goal: goals +5.96, minutes +1.74
    336: (-7.6153, 0.2999, "0", "1-59", "goals"),  # 1 minute, 1 goal: goals +4.98, bonus +1.99
    21: (-14.3157, 0.6335, "90", "90", "goals"),  # 2 goals from 0.53 xG: goals +9.64
    125: (-8.1724, 0.8754, "90", "90", "assists"),  # 2 assists from 0.42 xA: assists +5.75
    684: (-13.0474, 0.9235, "90", "90", "goals"),  # goals +5.58, clean sheet +2.96, bonus +2.75
    469: (-2.8223, 0.8970, "90", "90", "clean_sheet"),  # clean sheet +2.95; saves -0.58 is the other way
    449: (2.2228, 0.4853, "0", "0", "minutes"),  # 0 minutes, but only a 49% chance to play: not "injury"
}
COLUMNS = ["player_id", "name", "position", "p_0", "p_1_59", "p_60_89", "p_90", "projected", "actual", "minutes",
           "goals", "xg", "assists", "xa"]


def scored_rows() -> pd.DataFrame:
    """The 10 inputs as scored rows (rows.py's columns that errors() uses), with the projected and real parts."""
    from .rows import PART_COLUMNS, REAL_PART_COLUMNS, ROW_COLUMNS
    df = pd.DataFrame(INPUTS, columns=COLUMNS)
    df = df.assign(record="backtest", variant="main", season=SEASON, gameweek=GAMEWEEK, n_fixtures=1, fpl=np.nan,
                   season_average=np.nan)
    proj = pd.DataFrame([PARTS[p][0] for p in df["player_id"]], columns=PART_COLUMNS, dtype=float)
    real = pd.DataFrame([PARTS[p][1] for p in df["player_id"]], columns=REAL_PART_COLUMNS, dtype=float)
    return pd.concat([df, proj, real], axis=1).reindex(columns=ROW_COLUMNS)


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
