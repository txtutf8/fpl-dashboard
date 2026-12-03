"""Step 5.2: the neon space look. Contrast, the heat steps, one place for colours, and the two small visuals.

Contrast (WCAG 2.2): text 4.5:1 or more on its own background, a mark that carries meaning 3:1 or more.
Only the look is tested here: the words and numbers on the page have their own tests, and they did not change.
"""

import re
import tomllib
from dataclasses import replace
from pathlib import Path

import pandas as pd
import pytest

from app import advice_view as AV
from app import model_team_view as MV
from app import record_view as RV
from app import render as R
from app import style as S
from src.fpl.optimizer import plan as PL
from src.fpl.optimizer import team as T
from test_app_advice import world
from test_app_model_team import decision, plan_decision

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "app"
CONFIG = ROOT / ".streamlit" / "config.toml"
HEX = re.compile(r"#[0-9A-Fa-f]{6}(?:[0-9A-Fa-f]{2})?\b")


def luminance(colour: str) -> float:
    """WCAG relative luminance of #RRGGBB."""
    def channel(c: int) -> float:
        x = c / 255
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = (int(colour[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def theme() -> dict:
    return tomllib.loads(CONFIG.read_text())["theme"]


# ---------- contrast ----------

def test_contrast_of_the_hand_checked_values():
    """The step file's numbers, so the formula here is the one it used."""
    assert contrast("#4A3A62", "#07040D") == pytest.approx(2.0, abs=0.05)  # the sketch's faint mark: too faint
    assert contrast("#76EE00", "#FD971F") == pytest.approx(1.45, abs=0.05)
    assert contrast("#66D9EF", "#FD971F") == pytest.approx(1.32, abs=0.05)
    assert contrast(S.LIME, S.PINK) == pytest.approx(2.4, abs=0.1)  # the good-against-bad pair differs in lightness


@pytest.mark.parametrize("fg,bg", S.TEXT_ON)
def test_every_text_colour_on_every_background(fg, bg):
    assert contrast(fg, bg) >= 4.5, f"{fg} on {bg}: {contrast(fg, bg):.2f}"


@pytest.mark.parametrize("mark,bg", S.MARKS_ON)
def test_every_mark_on_every_background(mark, bg):
    assert contrast(mark, bg) >= 3.0, f"{mark} on {bg}: {contrast(mark, bg):.2f}"


def test_the_pairs_cover_every_text_colour_and_every_card():
    pairs = set(S.TEXT_ON)
    for _, bg, title in S.CARDS.values():
        assert (title, bg) in pairs and (S.TEXT, bg) in pairs and (S.MUTED, bg) in pairs
        assert (S.GOOD, bg) in pairs and (S.BAD, bg) in pairs and (S.FAINT, bg) in set(S.MARKS_ON)
    assert (S.DARK_TEXT, S.LIME) in pairs and (S.DARK_TEXT, S.PINK) in pairs  # the tab, C, IN, OUT


def test_the_theme_text_on_its_backgrounds():
    """Streamlit's own controls and boxes (.streamlit/config.toml)."""
    t = theme()
    for bg in (t["backgroundColor"], t["secondaryBackgroundColor"]):
        for fg in (t["textColor"], t["primaryColor"], t["linkColor"]):
            assert contrast(fg, bg) >= 4.5, (fg, bg)
    for c in ("blue", "yellow", "orange", "red", "green"):
        assert contrast(t[f"{c}TextColor"], t[f"{c}BackgroundColor"]) >= 4.5, c
    assert contrast(S.DARK_TEXT, t["primaryColor"]) >= 4.5  # a selected control: dark text on lime


# ---------- one place for the look ----------

def test_the_theme_uses_the_names_of_style_py():
    t = theme()
    assert t["base"] == "dark"
    assert (t["backgroundColor"], t["secondaryBackgroundColor"], t["textColor"], t["primaryColor"],
            t["borderColor"], t["linkColor"]) == (S.PAGE, S.CARD, S.TEXT, S.LIME, S.LINE, S.CYAN)
    palette = {v.upper() for v in vars(S).values() if isinstance(v, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", v)}
    palette |= {bg.upper() for _, bg, _ in S.CARDS.values()}
    used = {v.upper() for v in t.values() if isinstance(v, str) and HEX.fullmatch(v)}
    assert used <= palette, used - palette
    assert t["font"].startswith("Space Grotesk:") and t["headingFont"].startswith("Bungee:")


def test_the_page_css_uses_only_the_palette():
    """Every colour in the page's CSS is a name of style.py (an alpha suffix allowed: a glow or a star)."""
    palette = {v.upper() for v in vars(S).values() if isinstance(v, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", v)}
    palette |= {bg.upper() for _, bg, _ in S.CARDS.values()} | {c.upper() for c in S.HEAT}
    found = {h[:7].upper() for h in HEX.findall(S.PAGE_CSS)}
    assert found and found <= palette, found - palette


def test_no_colour_value_in_app_outside_style_py():
    """Rule 6: every colour is a name in app/style.py (and the theme in .streamlit/config.toml)."""
    value = re.compile(r"(?<![&\w])#[0-9A-Fa-f]{3,8}\b|\b(?:rgba?|hsla?)\(", re.I)
    named = re.compile(r"\b(?:color|background(?:-color)?|border(?:-color)?)\s*:\s*([a-z]+)\b", re.I)
    allowed = {"transparent", "inherit", "none", "currentcolor", "initial", "unset"}
    bad = []
    for path in sorted(APP.rglob("*.py")):
        if path.name == "style.py":
            continue
        for n, line in enumerate(path.read_text().splitlines(), 1):
            if value.search(line) or any(w.lower() not in allowed for w in named.findall(line)):
                bad.append(f"{path.relative_to(ROOT)}:{n}: {line.strip()}")
    assert not bad, "\n".join(bad)


# ---------- the heat cells ----------

def test_the_four_heat_steps_rise_in_lightness():
    lum = [luminance(c) for c in S.HEAT]
    assert lum == sorted(lum) and len(set(lum)) == 4
    for bg, fg in zip(S.HEAT, S.HEAT_TEXT):
        assert contrast(fg, bg) >= 4.5


def test_cell_edges_stay_the_same():
    """The edges of step 5 (below 3.5, 3.5-5, 5-7, 7 and more) with the new steps."""
    assert S.CELL_EDGES == (3.5, 5.0, 7.0)
    for points, step in ((0.0, 0), (3.49, 0), (3.5, 1), (4.99, 1), (5.0, 2), (6.99, 2), (7.0, 3), (12.0, 3)):
        assert S.cell_colours(points) == (S.HEAT[step], S.HEAT_TEXT[step]), points


# ---------- chunk 2: the header ----------

def test_the_header_has_the_name_the_pill_and_a_hidden_planet():
    now = pd.Timestamp("2026-08-12T08:00:00Z")
    html = R.header(12, pd.Timestamp("2026-08-12T05:00:00Z"), now)
    assert "aria-label='FPL·ORBIT'" in html and "<span class='dot'>·</span>" in html
    assert "<span class='pill fresh'>Data saved <b>3 h ago</b></span>" in html
    assert "class='planet' aria-hidden='true'" in html
    assert "pill stale" in R.header(12, pd.Timestamp("2026-08-12T05:00:00Z"), now, stale=True)
    assert "<span class='pill stale'>No data saved yet</span>" in R.header(12, None, now)
    assert "pill" not in R.header(12)


# ---------- chunk 3 and 5: cards and tones ----------

def test_cards_carry_their_kind():
    assert R.card("x").startswith("<div class='card k-plain'>")
    assert "k-why" in R.reasons_bar(pd.DataFrame(columns=["reason", "label", "share"]))
    assert "k-bar" in R.scoreboard_card("", "")
    assert "k-price" in R.price_card(None)
    assert "class='warn flags'" in R.flag_alerts(["a"], "b")
    assert "class='warn'" in R.warning_banner(["a"])  # "Check the data" stays orange (risk R12)
    for kind in S.CARDS:
        assert f".card.k-{kind} " in S.PAGE_CSS


def test_tone_ours_against_fpls():
    assert R.tone(1.8, 2.2, lower_is_better=True) == "good"
    assert R.tone(2.4, 2.2, lower_is_better=True) == "bad"
    assert R.tone(2.2, 2.2, lower_is_better=True) == "bad"  # an error must beat FPL's
    assert R.tone(4.6, 3.0, lower_is_better=False, ties_win=True) == "good"
    assert R.tone(3.0, 3.0, lower_is_better=False, ties_win=True) == "good"  # top 20: at least FPL's
    assert R.tone(2.0, 3.0, lower_is_better=False) == "bad"
    assert R.tone(None, 3.0, lower_is_better=False) == "" and R.tone(float("nan"), 3.0, lower_is_better=True) == ""
    assert "<div class='tile good'><div class='lbl'>a</div><div class='val good'>1</div>" in R.tile("a", "1", "", "good")
    assert "<div class='tile'><div class='lbl'>a</div><div class='val'>1</div>" in R.tile("a", "1")


# ---------- chunk 6: "better in N of 10" as dots ----------

def test_dots_show_the_lines_first_better_in():
    html = R.better_dots("This week: A → B. These moves, then hold, gain +2.0 points, better in 7 of 10. "
                         "The whole plan gains +3.1 points, better in 9 of 10.")
    assert html.count("class='d on'") == 7 and html.count("class='d'") == 3
    assert "role='img' aria-label='Better in 7 of 10'" in html and "<span class='dtxt'>7 of 10</span>" in html
    assert R.better_dots("Hold: no move fits the bank.") == ""
    assert R.better_dots("better in 10 of 10").count("class='d on'") == 10
    assert R.better_dots("better in 0 of 10").count("class='d on'") == 0


def test_the_move_card_is_lime_for_a_move_and_cyan_for_hold():
    mine, data, advice, plan = world()
    assert AV.makes_move(plan)
    html = R.advice_card(13, "", AV.move_line(plan, data), "", "", [], "", moved=AV.makes_move(plan))
    assert "class='card movebox k-move'" in html and "class='dots'" in html
    held = PL.Plan(PL.HOLD, weeks=[replace(plan.weeks[0], moves=())])
    assert not AV.makes_move(held)
    assert "class='card movebox k-hold'" in R.advice_card(13, "", "Hold: no move fits the bank.", "", "", [], "")
    assert MV.makes_move(decision()) and not MV.makes_move(decision(move=False, status=T.HOLD_STATUS))
    assert MV.makes_move(plan_decision()) and not MV.makes_move(plan_decision(now=()))
    first = R.model_team_card("w", "", "First squad: picked fresh for £100m.", "c", "d", moved=False)
    assert "k-hold" in first and "class='dots'" not in first


# ---------- chunk 6: the bar's six gameweeks ----------

BAR = {"season": "2026-27", "first_gameweek": 13, "last_gameweek": 18}


def bar_status(rows) -> dict:
    cols = ["record", "variant", "season", "gameweek", "rule", "result"]
    return {"bar_status": pd.DataFrame(rows, columns=cols)}


def test_bar_gameweeks_come_from_step_4_2s_results():
    t = bar_status([("live", "main", "2026-27", 13, "gameweek", "pass"),
                    ("live", "main", "2026-27", 14, "gameweek", "fail"),
                    ("live", "main", "2026-27", 15, "gameweek", "no data"),
                    ("live", "main", "2026-27", 13, "Typical error below FPL's", "pass"),
                    ("live", "b", "2026-27", 16, "gameweek", "pass"),
                    ("live", "main", "2025-26", 16, "gameweek", "pass"),
                    ("live", "main", "2026-27", None, "bar", "open")])
    assert RV.bar_gameweeks(t, "main", BAR) == {13: "pass", 14: "fail", 15: "no data"}
    assert RV.bar_gameweeks(t, "main", None) == {}
    assert RV.bar_gameweeks(bar_status([]), "main", BAR) == {}


def test_bar_boxes():
    html = R.bar_boxes(BAR, {13: "pass", 14: "fail", 15: "no data"})
    assert html.count("<div class='gwb ") == 6 and "aria-label='Bar GW13–GW18'" in html
    assert "<div class='gwb pass' role='listitem'><b>GW13</b><span>pass</span></div>" in html
    assert "<div class='gwb fail' role='listitem'><b>GW14</b><span>fail</span></div>" in html
    assert "<div class='gwb none' role='listitem'><b>GW15</b><span>no data</span></div>" in html
    assert "<div class='gwb none' role='listitem'><b>GW18</b><span></span></div>" in html  # before the results
    assert R.bar_boxes(None, {}) == ""


# ---------- rules 4 and 5: nothing moves; glow never on table cells ----------

def test_nothing_moves_and_no_glow_on_table_cells():
    css = S.PAGE_CSS
    assert "animation" not in css and "@keyframes" not in css and "transition" not in css
    for rule in re.findall(r"([^{}]+)\{([^{}]*)\}", S.TABLE_CSS):
        assert "box-shadow" not in rule[1] or "inset" in rule[1], rule  # a still edge on the tapped row only


# ---------- step 5.2 fix (3 Dec 2026): a miss's direction is not good or bad; no star behind text ----------

def test_the_bias_chart_and_the_misses_use_the_direction_colours():
    """Too high and too low are both errors: cyan and purple, never lime or pink. The sign stays."""
    assert (S.TOO_HIGH, S.TOO_LOW) == (S.CYAN, S.PURPLE)
    assert not {S.TOO_HIGH, S.TOO_LOW} & {S.LIME, S.PINK, S.GOOD, S.BAD}
    b = pd.DataFrame({"position": ["GK", "DEF", "MID", "FWD"], "bias": [0.4, -0.3, 0.1, None]})
    html = R.bias_chart(b, RV.bias_text)
    assert f"background:{S.TOO_HIGH}" in html and f"background:{S.TOO_LOW}" in html
    assert S.LIME not in html and S.PINK not in html
    assert "Purple to the left = too low. Cyan to the right = too high." in html
    m = pd.DataFrame({"gameweek": [12, 13], "name": ["Over", "Under"], "projected": [7.0, 1.0], "actual": [1, 9],
                      "reason": ["minutes", "luck"], "error": [6.0, -8.0]})
    html = R.misses_list(m, "2026/27")
    assert "<span class='toohigh'>+6.0</span>" in html and "<span class='toolow'>−8.0</span>" in html
    assert "class='good'" not in html and "class='bad'" not in html
    assert "+ cyan = too high, − purple = too low." in html
    for cls, colour in (("toohigh", S.TOO_HIGH), ("toolow", S.TOO_LOW)):
        assert re.search(rf"table\.fpl \.{cls}, \.{cls} \{{ color: {colour};", S.TABLE_CSS), cls


def test_no_star_behind_text():
    """The star field is on the page only; the main column is solid over its content box, so stars show only in
    its padding (the band above the header, the side margins). A star between two words reads like the "·"."""
    css = S.PAGE_CSS
    assert css.count(S.STAR_FIELD) == 1
    assert re.search(rf"\.stApp \{{ background-color: {S.PAGE}; background-image: radial-gradient", css)
    assert re.search(rf'\[data-testid="stMainBlockContainer"\] \{{ background-color: {S.PAGE}; '
                     r"background-clip: content-box; \}", css)
    assert all(r <= 1.2 for _, _, r, _ in S.STARS)  # small, still dots
