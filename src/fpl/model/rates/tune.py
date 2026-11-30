"""Step 3c tuning: repeat the tests that chose the settings in model.py. It saves nothing.

Run: python -m src.fpl.model.rates.tune   (about 4 minutes)

Past seasons (2023/24 to 2025/26), each deadline from GW5, the next 4 gameweeks. Lower is better.
1. Half-life and the weight of earlier seasons: the error of each rate.
2. Prior matches (shrinkage): three levels for each rate.
3. Defensive contributions (2025/26 and this season, next gameweek): log loss of the chance to reach the threshold,
   for the spread and the minutes of a 60-89-minute match.
4. Finishing factor (past seasons and this season): the gain for each prior, in standard errors.
"""

from __future__ import annotations

import sys
from dataclasses import replace

import numpy as np
import pandas as pd

from . import backtest, model

HALF_LIVES = (10, 20, 40, np.inf)
EARLIER_WEIGHTS = (0.5, 1.0)
PRIOR_LEVELS = {"xg": (3.5, 5, 7), "xa": (3.5, 5, 7), "bonus": (10, 20, 40), "saves": (5, 10, 20),
                "cards": (10, 20, 40), "dc": (1, 2, 3)}
STAT_PRIOR = {"xg": "xg", "xa": "xa", "bonus": "bonus", "saves": "saves", "cards": "cards", "dc": "dc"}
DC_SPREADS = (6.0, 8.0, 12.0)
DC_MINUTES = (60.0, 65.0, 70.0)
FINISHING_PRIORS = (20.0, 40.0, 80.0, 160.0)


def _past(settings: model.Settings, seasons: dict) -> pd.DataFrame:
    parts = [backtest.run(s, backtest.FIRST_GAMEWEEK, backtest.HORIZON, settings) for s in seasons.values()]
    return pd.concat([p for p in parts if not p.empty], ignore_index=True)


def _log_loss(hit: np.ndarray, p: np.ndarray) -> float:
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return float(-(hit * np.log(p) + (1 - hit) * np.log(1 - p)).mean())


def main() -> int:
    seasons = {s: backtest.past_season(s) for s in backtest.training_seasons()}
    if not seasons:
        print("No past seasons are saved. Nothing to tune.")
        return 1
    base = model.SETTINGS
    print("Step 3c tuning: player rates\n")
    print(f"Past seasons: {', '.join(seasons)}. Each deadline from GW{backtest.FIRST_GAMEWEEK}, the next "
          f"{backtest.HORIZON} gameweeks. Typical error (RMSE) of each player's total. Lower is better.\n")

    print("1. Half-life (matches he played) and the weight of earlier seasons.\n")
    print("| Half-life | Earlier seasons | " + " | ".join(backtest.STAT_NAMES[s] for s in backtest.STATS) + " |")
    print("|---|---|" + "---|" * len(backtest.STATS))
    for h in HALF_LIVES:
        for w in EARLIER_WEIGHTS:
            bt = _past(replace(base, half_life=h, earlier_season_weight=w), seasons)
            cells = [f"{backtest.compare(bt, s)['model']:.4f}" for s in backtest.STATS]
            mark = " (used)" if h == base.half_life and w == base.earlier_season_weight else ""
            print(f"| {h:g}{mark} | {w:.0%} | " + " | ".join(cells) + " |")
    print()

    print("2. Prior matches: each rate starts with this many matches at the position average.\n")
    print("| Rate | " + " | ".join(f"Level {i + 1}" for i in range(3)) + " |\n|---|---|---|---|")
    results = {s: [] for s in backtest.STATS}
    for i in range(3):
        priors = dict(base.prior_matches)
        priors.update({k: v[i] for k, v in PRIOR_LEVELS.items()})
        bt = _past(replace(base, prior_matches=priors), seasons)
        for s in backtest.STATS:
            results[s].append((PRIOR_LEVELS[STAT_PRIOR[s]][i], backtest.compare(bt, s)["model"]))
    for s, cells in results.items():
        used = base.prior_matches[STAT_PRIOR[s]]
        print(f"| {backtest.STAT_NAMES[s]} | " + " | ".join(
            f"{v:g}{' (used)' if v == used else ''}: {e:.4f}" for v, e in cells) + " |")
    print()

    this = backtest.this_season()
    now = backtest.run(this, 1, backtest.HORIZON, base)
    with_dc = [name for name, s in seasons.items() if s.truth["dc_def"].notna().any()]
    dc_bt = pd.concat([_past(base, {n: seasons[n] for n in with_dc}) if with_dc else pd.DataFrame(), now],
                      ignore_index=True)
    rows = dc_bt[(dc_bt["gameweek"] == dc_bt["made_for"]) & (dc_bt["n_fixtures"] == 1)
                 & dc_bt["position"].isin(list(model.DC_THRESHOLD))].dropna(subset=["dc"])
    print(f"3. Defensive contributions ({', '.join(with_dc + [this.name])}, next gameweek): log loss of the chance "
          f"to reach the threshold. Lower is better.\n")
    hit = (rows["dc"] >= rows["position"].map(model.DC_THRESHOLD).astype(float)).to_numpy(float)
    full, part = rows["minutes"].to_numpy() >= 90, (rows["minutes"].to_numpy() >= 60) & (rows["minutes"].to_numpy() < 90)
    print("| Spread | 90 minutes | " + " | ".join(f"60–89 as {m:g} minutes" for m in DC_MINUTES) + " |")
    print("|---|---|" + "---|" * len(DC_MINUTES))
    for r in DC_SPREADS:
        st = replace(base, dc_spread=r)
        p90 = model.dc_chance(rows["dc_90"].to_numpy(), 90.0, rows["position"].to_numpy(), st)
        cells = [f"{_log_loss(hit[full], p90[full]):.4f}"]
        for m in DC_MINUTES:
            p = model.dc_chance(rows["dc_90"].to_numpy(), m, rows["position"].to_numpy(), st)
            cells.append(f"{_log_loss(hit[part], p[part]):.4f}")
        print(f"| {r:g}{' (used)' if r == base.dc_spread else ''} | " + " | ".join(cells) + " |")
    print()

    print("4. Finishing factor (past seasons and this season): projected goals over the next 4 gameweeks. "
          "Gain = how much lower the error is with the factor, in standard errors. Used only from 2.\n")
    both = pd.concat([_past(base, seasons), now[now["made_for"] >= backtest.FIRST_GAMEWEEK]], ignore_index=True)
    print("| Prior (xG) | With | Without | Gain |\n|---|---|---|---|")
    for k in FINISHING_PRIORS:
        f = backtest.finishing(both, k)
        print(f"| {k:g} | {f['with']:.4f} | {f['without']:.4f} | {f['z']:.1f} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
