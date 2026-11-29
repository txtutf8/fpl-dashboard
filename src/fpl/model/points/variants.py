"""Step 3d: the variants. Each variant is the same engine with its own settings.

The list is config/variants.json (see "Testing a change" in docs/steps/README.md):
- Max 4 active variants: 1 main and up to 3 challengers.
- Each variant has a name, a role (main or challenger), a start gameweek, a one-line description and its
  full settings. Every setting is written out, so a later change of the code's defaults cannot change a
  running variant. Never change a running variant: a change gets a new name.
- A variant that stops ("active": false) stays in the file, so its saved projections keep their meaning.
- A name is used as a folder name (data/projections/<name>/): lower-case letters, digits and hyphens.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from .engine import Settings

VARIANTS_FILE = Path(__file__).resolve().parents[4] / "config" / "variants.json"
MAX_ACTIVE = 4
ROLES = ("main", "challenger")
NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
FIELDS = ("name", "role", "start_gameweek", "description", "active", "settings")


@dataclass(frozen=True)
class Variant:
    name: str
    role: str  # main or challenger
    start_gameweek: int  # the first gameweek it saves projections for
    description: str  # one line: the one change against main
    active: bool
    settings: Settings


def problems(data: dict) -> list[str]:
    """What is wrong with the content of config/variants.json. Empty = valid."""
    out = []
    items = data.get("variants") if isinstance(data, dict) else None
    if not isinstance(items, list) or not items:
        return ['the file needs a list "variants" with at least one variant']
    names = []
    for i, v in enumerate(items):
        label = v.get("name", f"variant {i + 1}") if isinstance(v, dict) else f"variant {i + 1}"
        if not isinstance(v, dict):
            out.append(f"{label}: not an object")
            continue
        missing = [f for f in FIELDS if f not in v]
        if missing:
            out.append(f"{label}: missing {', '.join(missing)}")
            continue
        names.append(v["name"])
        if not isinstance(v["name"], str) or not NAME.match(v["name"]):
            out.append(f"{label}: the name must be lower-case letters, digits and hyphens")
        if v["role"] not in ROLES:
            out.append(f"{label}: role must be main or challenger")
        if not isinstance(v["start_gameweek"], int) or not 1 <= v["start_gameweek"] <= 38:
            out.append(f"{label}: start_gameweek must be 1 to 38")
        if not isinstance(v["active"], bool):
            out.append(f"{label}: active must be true or false")
        if not isinstance(v["description"], str) or not v["description"].strip():
            out.append(f"{label}: the description is empty")
        try:
            Settings.from_dict(v["settings"])
        except (ValueError, TypeError, AttributeError, KeyError) as exc:
            out.append(f"{label}: {exc}")
    if len(set(names)) != len(names):
        out.append("two variants have the same name")
    active = [v for v in items if isinstance(v, dict) and v.get("active") is True]
    if len(active) > MAX_ACTIVE:
        out.append(f"{len(active)} active variants: the maximum is {MAX_ACTIVE} (1 main, 3 challengers)")
    mains = [v for v in active if v.get("role") == "main"]
    if len(mains) != 1:
        out.append(f"{len(mains)} active main variants: there must be exactly 1")
    return out


def read(path: Path | None = None) -> dict:
    return json.loads(Path(path or VARIANTS_FILE).read_text(encoding="utf-8"))


def load_all(path: Path | None = None) -> list[Variant]:
    """Every variant in the file, active or not. Raises ValueError if the file is not valid."""
    data = read(path)
    found = problems(data)
    if found:
        raise ValueError("config/variants.json: " + "; ".join(found))
    return [Variant(v["name"], v["role"], v["start_gameweek"], v["description"], v["active"],
                    Settings.from_dict(v["settings"])) for v in data["variants"]]


def active(path: Path | None = None) -> list[Variant]:
    """The active variants, main first."""
    return sorted((v for v in load_all(path) if v.active), key=lambda v: (v.role != "main", v.name))


def get(name: str, path: Path | None = None) -> Variant:
    """One variant by name (active or not)."""
    for v in load_all(path):
        if v.name == name:
            return v
    raise KeyError(f"No variant {name!r} in config/variants.json.")
