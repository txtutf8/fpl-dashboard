"""Accepted check lines (step 4.1): one file, config/accepted.json, and one helper that every check uses.

A check that is always red cannot show a new problem. So when a PROBLEM line is understood and accepted, it goes
into config/accepted.json with:
- check: the check's module, as you run it (for example "src.fpl.model.minutes.check").
- rule: the exact start of the PROBLEM line, word for word. The numbers after it can change.
- accepted_on: the date it was accepted (YYYY-MM-DD).
- reason: why it is accepted, in one or two plain sentences.
- until (YYYY-MM-DD, accepted up to and including that day, UTC) or until_gameweek (accepted until that
  gameweek's results are saved by step 1: data/gameweeks/gwNN.json.gz). One of the two.

Until then the line prints as INFO "Accepted until ...: <reason>", with the original line. After it, the line is a
PROBLEM again, with a note to re-test it. A PROBLEM line that does not start with an accepted rule is never hidden.
An entry whose line no longer shows gives an INFO line: remove it after the re-test.

Use in a check's main():  return accepted.finish(results, "src.fpl.model.minutes.check")
Standard library only: the collector's check uses it too, and the collector job installs only requests.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ACCEPTED_FILE = ROOT / "config" / "accepted.json"
DATA_DIR = ROOT / "data"
CHECKS = ("src.fpl.collect.check", "src.fpl.load.check", "src.fpl.past.check", "src.fpl.model.teams.check",
          "src.fpl.model.minutes.check", "src.fpl.model.rates.check", "src.fpl.model.points.check",
          "src.fpl.record.check")
REQUIRED = ("check", "rule", "accepted_on", "reason")


@dataclass(frozen=True)
class Entry:
    """One accepted line."""
    check: str
    rule: str
    accepted_on: date
    reason: str
    until: date | None = None
    until_gameweek: int | None = None

    def ended(self, today: date, data_dir: Path = DATA_DIR) -> bool:
        """True after the re-test date, or once the re-test gameweek's results are saved."""
        if self.until is not None:
            return today > self.until
        return results_saved(self.until_gameweek, data_dir)

    def until_text(self) -> str:
        if self.until is not None:
            return _day(self.until)
        return f"GW{self.until_gameweek}'s results are saved"


def _day(d: date) -> str:
    return f"{d.day} {d:%b %Y}"


def results_saved(gameweek: int, data_dir: Path = DATA_DIR) -> bool:
    """Step 1's Output: the gameweek's results file exists."""
    return (Path(data_dir) / "gameweeks" / f"gw{gameweek:02d}.json.gz").exists()


def parse(raw) -> tuple[list[Entry], list[str]]:
    """The entries of the file's content, and the problems (one text per bad entry or a bad file)."""
    if not isinstance(raw, dict) or not isinstance(raw.get("accepted"), list):
        return [], ['the file must hold an object with a list "accepted"']
    entries, problems = [], []
    for i, e in enumerate(raw["accepted"], start=1):
        where = f"entry {i}"
        if not isinstance(e, dict):
            problems.append(f"{where} is not an object")
            continue
        missing = [k for k in REQUIRED if not isinstance(e.get(k), str) or not e[k].strip()]
        if missing:
            problems.append(f"{where} has no {', '.join(missing)}")
            continue
        if e["check"] not in CHECKS:
            problems.append(f"{where}: unknown check {e['check']!r} (one of {', '.join(CHECKS)})")
            continue
        has_date, has_gw = e.get("until") is not None, e.get("until_gameweek") is not None
        if has_date == has_gw:
            problems.append(f"{where}: give one re-test time, until (a date) or until_gameweek")
            continue
        try:
            accepted_on = date.fromisoformat(e["accepted_on"])
            until = date.fromisoformat(e["until"]) if has_date else None
        except (TypeError, ValueError):
            problems.append(f"{where}: dates must be YYYY-MM-DD")
            continue
        gw = e.get("until_gameweek")
        if has_gw and (not isinstance(gw, int) or isinstance(gw, bool) or not 1 <= gw <= 38):
            problems.append(f"{where}: until_gameweek must be a gameweek from 1 to 38")
            continue
        entries.append(Entry(e["check"], e["rule"], accepted_on, e["reason"].strip(), until, gw if has_gw else None))
    return entries, problems


def read(path: Path = ACCEPTED_FILE) -> tuple[list[Entry], list[str]]:
    """The entries of config/accepted.json, and its problems. No file = no entries."""
    path = Path(path)
    if not path.exists():
        return [], []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        return [], [f"it cannot be read: {err}"]
    return parse(raw)


def apply(results: list[tuple[str, str]], check: str, entries: list[Entry] | None = None,
          problems: list[str] | None = None, today: date | None = None,
          data_dir: Path = DATA_DIR) -> list[tuple[str, str]]:
    """The check's rule lines with the accepted lines applied. entries and problems: read() by default."""
    if entries is None and problems is None:
        entries, problems = read()
    entries, problems = entries or [], problems or []
    today = today or datetime.now(timezone.utc).date()
    mine = [e for e in entries if e.check == check]
    seen: set[int] = set()
    out = []
    for status, text in results:
        hit = next((i for i, e in enumerate(mine) if status == "PROBLEM" and text.startswith(e.rule)), None)
        if hit is None:
            out.append((status, text))
            continue
        e = mine[hit]
        seen.add(hit)
        if e.ended(today, data_dir):
            out.append(("PROBLEM", f"{text} Accepted on {_day(e.accepted_on)} until {e.until_text()}: that time has "
                                   "passed. Re-test it, then fix it or accept it again in config/accepted.json."))
        else:
            out.append(("INFO", f"Accepted until {e.until_text()} (accepted on {_day(e.accepted_on)}): {e.reason} "
                                f"The line: {text}"))
    for i, e in enumerate(mine):
        if i not in seen:
            out.append(("INFO", f"Accepted line not seen: \"{e.rule}\". It is OK now, or its text changed. "
                                "Remove its entry from config/accepted.json after the re-test."))
    for p in problems:
        out.append(("PROBLEM", f"Accepted lines: config/accepted.json: {p}."))
    return out


def finish(results: list[tuple[str, str]], check: str, **kwargs) -> int:
    """The end of every check: apply the accepted lines, print one line per rule and the result.
    Returns the exit code: 1 if any line is a PROBLEM, else 0."""
    lines = apply(results, check, **kwargs)
    for status, text in lines:
        print(f"- {status}: {text}")
    problems = sum(1 for s, _ in lines if s == "PROBLEM")
    print(f"\nResult: {'all checks OK' if not problems else f'{problems} problem(s) found'}.")
    return 1 if problems else 0
