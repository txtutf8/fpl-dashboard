"""Step 1.9: score FPL's price forecast against the real price changes. Sphere 3 (tracking): it reads step 2's price
tables only, and it changes nothing.

FPL changes prices once a night, at 00:00 UK time (load.next_price_change). For each night:
- the forecast: FPL's last hour file before that midnight (a file saved after the night before). Its forecast column
  (load.forecast, the page's own rule) says "rise" (tonight's projection 100% or more) or "fall" (-100% or less).
  A locked player, or one whose forecast is calibrating, has no forecast change.
- the real change: the price in the first hour file saved 3 hours or more after midnight (and before the next
  midnight), against the price in the forecast file. Players in only one of the two files are left out.
  Why 3 hours, not the first file after midnight: FPL's change deadline is 00:00, but the new prices may show later
  (in past seasons about 01:30 UK time). A file from before the change would score every forecast as a miss. The price
  does not change again before the next night, so a later file costs nothing. first_seen shows when the new prices
  first showed in the files, so the chat can check this rule.

Two numbers per night, in total and per likelihood value (FPL's likelihood for tonight, -5 to +5):
- happened_share: the share of FPL's forecast changes that happened (in the same direction);
- forecast_share: the share of the real changes that FPL forecast.

Use: from src.fpl.record import prices; s = prices.score(); s.nights, s.likelihood, s.total
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from src.fpl import load

SETTLE = pd.Timedelta(hours=3)  # the real change: the first file 3 hours or more after midnight
CHANGES = ("rise", "fall")

NIGHT_COLUMNS = {
    "night": "string",  # the UK date of the evening, for example "2026-11-30" for the night to 1 Dec
    "midnight": "datetime64[ns, UTC]",  # UK midnight in UTC: 00:00 in winter, 23:00 in summer
    "before_hour": "datetime64[ns, UTC]",  # the hour of the forecast file
    "after_hour": "datetime64[ns, UTC]",  # the hour of the file with the real change
    "first_seen": "datetime64[ns, UTC]",  # the hour of the first file after midnight with a new price, if any
    "players": "Int64",
    "forecast_rises": "Int64", "forecast_falls": "Int64", "real_rises": "Int64", "real_falls": "Int64",
    "hits": "Int64",  # forecast and happened, in the same direction
    "happened_share": "float64", "forecast_share": "float64",
    "status": "string",  # "scored", or why not
}
LIKELIHOOD_COLUMNS = {
    "likelihood": "Int64", "players": "Int64", "forecasts": "Int64", "real_changes": "Int64", "hits": "Int64",
    "happened_share": "float64", "forecast_share": "float64",
}
NOT_SCORED = {
    "no_before": "no hour file between the night before and midnight",
    "waiting": "waiting for a file 3 hours or more after midnight",
    "no_after": "no hour file between 3 hours after midnight and the next midnight",
}


@dataclass
class Score:
    nights: pd.DataFrame  # NIGHT_COLUMNS: one row per night with any hour file, oldest first
    likelihood: pd.DataFrame  # LIKELIHOOD_COLUMNS: one row per likelihood value, over the scored nights
    total: dict = field(default_factory=dict)  # the totals over the scored nights
    newest: pd.Timestamp | None = None  # the newest hour file's save time


def _share(part: int, whole: int) -> float:
    return part / whole if whole else float("nan")


def _frame(columns: dict, rows: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=list(columns))
    out = pd.DataFrame(index=df.index)
    for col, dtype in columns.items():
        if dtype.startswith("datetime64"):  # a column with only empty times has no zone of its own
            out[col] = pd.to_datetime(df[col].astype("object").where(df[col].notna(), None), utc=True).astype(dtype)
        else:
            out[col] = df[col].astype(dtype)
    return out


def _utc(when) -> pd.Timestamp:
    """A time as UTC; a time with no zone is UTC (step 2's as_of rule)."""
    t = pd.Timestamp(when)
    return t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")


def previous_change(when: pd.Timestamp) -> pd.Timestamp:
    """The UK midnight at or before a time, in UTC (the night whose change a file saved at this time can show)."""
    day = pd.Timestamp(when).tz_convert(load.UK).date()
    return pd.Timestamp(day, tz=load.UK).tz_convert("UTC")


def pick_files(files: pd.DataFrame, midnight: pd.Timestamp, now: pd.Timestamp) -> dict:
    """The files of one night: before (the forecast), after (the real change), the files in between, and the status."""
    before = files[files["next_change"] == midnight]
    nxt = load.next_price_change(midnight)
    day = files[(files["saved_at"] >= midnight) & (files["saved_at"] < nxt)]
    after = day[day["saved_at"] >= midnight + SETTLE]
    out = {"before": before.iloc[-1] if len(before) else None, "after": after.iloc[0] if len(after) else None}
    out["between"] = day[day["saved_at"] <= out["after"]["saved_at"]] if out["after"] is not None else day.iloc[0:0]
    if out["before"] is None:
        out["status"] = "no_before"
    elif out["after"] is None:
        out["status"] = "waiting" if now < nxt else "no_after"
    else:
        out["status"] = "scored"
    return out


def score_night(before: pd.DataFrame, after: pd.DataFrame) -> pd.DataFrame:
    """One row per player in both files: likelihood (tonight), forecast ("rise", "fall" or no change) and real
    ("rise", "fall" or "none")."""
    b = before.dropna(subset=["player_id"]).drop_duplicates("player_id").set_index("player_id")
    a = after.dropna(subset=["player_id"]).drop_duplicates("player_id").set_index("player_id")
    both = b.index.intersection(a.index)
    tenths = ((a.loc[both, "price"] - b.loc[both, "price"]) * 10).round()
    real = pd.Series("none", index=both, dtype="object")
    real[(tenths > 0).fillna(False).astype(bool)] = "rise"
    real[(tenths < 0).fillna(False).astype(bool)] = "fall"
    return pd.DataFrame({"player_id": both, "likelihood": b.loc[both, "likelihood_0"].to_numpy(),
                         "forecast": b.loc[both, "forecast"].astype("object").to_numpy(),
                         "real": real.to_numpy()})


def _counts(rows: pd.DataFrame) -> dict:
    fc = rows["forecast"].isin(CHANGES)
    rc = rows["real"].isin(CHANGES)
    hits = int((fc & (rows["forecast"] == rows["real"])).sum())
    return {"players": len(rows), "forecasts": int(fc.sum()), "real_changes": int(rc.sum()), "hits": hits,
            "happened_share": _share(hits, int(fc.sum())), "forecast_share": _share(hits, int(rc.sum()))}


def score(data_dir: Path = load.DATA_DIR, as_of=None) -> Score:
    """Step 1.9's score from the saved hour files (step 2's price_files and prices, with as_of)."""
    files = load.price_files(as_of, data_dir)
    if files.empty:
        return Score(_frame(NIGHT_COLUMNS, []), _frame(LIKELIHOOD_COLUMNS, []), _total([], []), None)
    newest = files["saved_at"].max()
    now = newest if as_of is None else max(newest, _utc(as_of))
    # Every night with a file before or after its midnight, from the first file on (no night before the record), up
    # to the last midnight that has passed (tonight is not a night yet).
    nights = sorted(m for m in set(files["next_change"]) | {previous_change(t) for t in files["saved_at"]}
                    if files["saved_at"].min() < m <= now)
    picked = {m: pick_files(files, m, now) for m in nights}
    hours = set()
    for p in picked.values():
        if p["status"] == "scored":
            hours.add(p["before"]["hour"])
            hours.update(p["between"]["hour"])
    table = load.prices(as_of, data_dir, hours=sorted(hours)) if hours else None
    rows, scored = [], []
    for m, p in picked.items():
        row = {"night": (m.tz_convert(load.UK) - pd.Timedelta(hours=12)).strftime("%Y-%m-%d"),
               "midnight": m, "status": p["status"] if p["status"] == "scored" else NOT_SCORED[p["status"]],
               "before_hour": p["before"]["hour"] if p["before"] is not None else pd.NaT,
               "after_hour": p["after"]["hour"] if p["after"] is not None else pd.NaT, "first_seen": pd.NaT}
        if p["status"] == "scored":
            before = table[table["hour"] == p["before"]["hour"]]
            night = score_night(before, table[table["hour"] == p["after"]["hour"]])
            for h in p["between"]["hour"]:  # the first file after midnight that shows a new price
                if score_night(before, table[table["hour"] == h])["real"].isin(CHANGES).any():
                    row["first_seen"] = h
                    break
            c = _counts(night)
            row.update(players=c["players"], hits=c["hits"], happened_share=c["happened_share"],
                       forecast_share=c["forecast_share"],
                       forecast_rises=int((night["forecast"] == "rise").sum()),
                       forecast_falls=int((night["forecast"] == "fall").sum()),
                       real_rises=int((night["real"] == "rise").sum()), real_falls=int((night["real"] == "fall").sum()))
            scored.append(night)
        rows.append(row)
    nights_df = _frame(NIGHT_COLUMNS, rows)
    return Score(nights_df, _likelihood(scored), _total(rows, scored), newest)


def _likelihood(scored: list[pd.DataFrame]) -> pd.DataFrame:
    if not scored:
        return _frame(LIKELIHOOD_COLUMNS, [])
    allrows = pd.concat(scored, ignore_index=True).dropna(subset=["likelihood"])
    allrows["likelihood"] = allrows["likelihood"].astype(int)
    out = [{"likelihood": k, **_counts(g)} for k, g in allrows.groupby("likelihood")]
    return _frame(LIKELIHOOD_COLUMNS, out)


def _total(rows: list[dict], scored: list[pd.DataFrame]) -> dict:
    done = [r for r in rows if r["status"] == "scored"]
    allrows = pd.concat(scored, ignore_index=True) if scored else pd.DataFrame(columns=["forecast", "real"])
    c = _counts(allrows)
    return {"nights": len(done), "not_scored": len(rows) - len(done),
            "first_night": done[0]["night"] if done else None, "last_night": done[-1]["night"] if done else None,
            "player_nights": c["players"], "forecasts": c["forecasts"], "real_changes": c["real_changes"],
            "hits": c["hits"], "happened_share": c["happened_share"], "forecast_share": c["forecast_share"],
            "forecast_rises": int((allrows["forecast"] == "rise").sum()),
            "forecast_falls": int((allrows["forecast"] == "fall").sum()),
            "real_rises": int((allrows["real"] == "rise").sum()), "real_falls": int((allrows["real"] == "fall").sum())}


def summary(s: Score) -> str:
    """The totals in one plain sentence (the step 4 check's INFO line and the Track record's note)."""
    t = s.total
    if not t.get("nights"):
        return ("no night scored yet. A night needs an hour file before UK midnight and one 3 hours or more after "
                "it.")
    span = t["first_night"] if t["nights"] == 1 else f"{t['first_night']} to {t['last_night']}"
    happened = f"{t['happened_share']:.0%}" if t["forecasts"] else "–"
    forecast = f"{t['forecast_share']:.0%}" if t["real_changes"] else "–"
    return (f"{t['nights']} {'night' if t['nights'] == 1 else 'nights'} scored ({span}). "
            f"{t['hits']} of FPL's {t['forecasts']} forecast changes happened ({happened}). "
            f"FPL forecast {t['hits']} of the {t['real_changes']} real changes ({forecast}).")
