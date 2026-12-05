"""Step 11c: the HTML pieces of the Player page that other screens still use. Pure functions, every text from the
data escaped.

Step 11.1e (5 Dec 2026) replaced step 11c's cards with Player lean (app/player_lean_render.py draws it). What is left:
the plain link to a player's page (Week, Players, Record), a card and a paragraph, the scale helper, a tile and the
factor format (the build-up's FIXTURE AND FORM), and the message for an unknown player (edge case F44).
"""

from __future__ import annotations

from html import escape

from .sections import NAMES

ADDRESS = "?section={section}&player={pid}"  # a plain link to a player's page (decision 8)


def link(pid: int, name: str, section: str = "players") -> str:
    """A plain link to a player's page: it works without a script and with a screen reader (decision 8)."""
    return f"<a class='plink' href='{ADDRESS.format(section=section, pid=int(pid))}'>{escape(name)}</a>"


def card(body: str, title: str, note: str = "") -> str:
    foot = f"<p class='note'>{note}</p>" if note else ""
    return f"<div class='card k-plain'><h3>{escape(title)}</h3>{body}{foot}</div>"


def para(text: str, cls: str = "pnote") -> str:
    return f"<p class='{cls}'>{escape(text)}</p>" if text else ""


def pct(x: float, lo: float, hi: float) -> float:
    """x on a scale from lo to hi, as a share of 100 (kept inside 0 to 100)."""
    if hi <= lo:
        return 0.0
    return max(0.0, min(100.0, 100.0 * (float(x) - lo) / (hi - lo)))


# ---------- tiles: the build-up's FIXTURE AND FORM (step 11.1e) ----------

def tile(label: str, value: str, sub: str = "") -> str:
    under = f"<div class='sub'>{sub}</div>" if sub else ""
    return f"<div class='tile'><div class='lbl'>{label}</div><div class='val'>{value}</div>{under}</div>"


def factor(x) -> str:
    return "–" if x is None or x != x else f"×{x:.2f}"


# ---------- an unknown player ----------

def unknown(section: str = "players") -> str:
    """Edge case F44: a link names a player the newest list does not know."""
    section = section if section in NAMES else "players"
    go = f"<p class='pnote'><a class='plink' href='?section={section}'>Go to {escape(NAMES[section])}</a></p>"
    return f"<div class='pp'>{card(para('No player with this link.') + go, 'Player')}</div>"
