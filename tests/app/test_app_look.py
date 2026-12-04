"""Step 11b: the Forecast look. The design's values, contrast, the heat steps, one place for colours, the header, the
section bar's CSS, the one glow, and Record's error cards in Slate.

Contrast (WCAG 2.2): text 4.5:1 or more on its own background; a mark 3:1 or more on Ink, Surface, Surface 2 and Track.
Only the look is tested here: the words and numbers on the page have their own tests.
Before (step 5.2, 3 Dec 2026): this file tested the neon space look (a star field, cyan and purple for the direction of
a miss). Step 11b replaced it.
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
DESIGN = ROOT / "docs" / "design.md"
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


def palette() -> set[str]:
    """Every colour value of style.py, upper case."""
    found = {v.upper() for v in vars(S).values() if isinstance(v, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", v)}
    return found | {c.upper() for c in S.HEAT}


# ---------- chunk 1: the design's values, in one place ----------

# The look table's names (docs/design.md, "The look: Forecast") and their names in style.py, in the table's order.
DESIGN_NAMES = {"Ink": ["INK"], "Surface": ["SURFACE"], "Surface 2": ["SURFACE_2"], "Track": ["TRACK"],
                "Line": ["LINE"], "Row line": ["ROW_LINE"], "Text": ["TEXT"], "Muted": ["MUTED"],
                "Faint mark": ["FAINT"], "Slate": ["SLATE"], "Deep slate": ["DEEP_SLATE"], "Lime": ["LIME"],
                "Lime dim": ["LIME_DIM", "LIME_DIM_TEXT"], "Magenta": ["MAGENTA"], "Amber": ["AMBER", "AMBER_BOX"],
                "Green dot": ["GREEN_DOT"]}


def design_table() -> dict[str, list[str]]:
    """The look table's rows: name -> the colour values in its Value cell, in order (the first value of a row; the
    values after it are the text or the box)."""
    text = DESIGN.read_text(encoding="utf-8")
    part = text[text.index("## The look: Forecast"):text.index("## The visual grammar")]
    rows = {}
    for line in part.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and HEX.search(cells[1]):
            rows[cells[0]] = [h.upper() for h in HEX.findall(cells[1])]
    return rows


def test_style_py_holds_the_design_tables_values():
    rows = design_table()
    for name, names in DESIGN_NAMES.items():
        assert [getattr(S, n).upper() for n in names] == rows[name][:len(names)], name
    assert [c.upper() for c in S.HEAT] == rows["Heat 1–5"]
    assert set(rows) == set(DESIGN_NAMES) | {"Heat 1–5"}  # no colour of the table is missing here


def test_decision_11s_fixes_and_the_measured_numbers():
    """The design's measured numbers (4 Dec 2026), so the formula here is the one it used."""
    assert S.FAINT == "#62738B" and S.HEAT[2] == "#2B719C"
    assert contrast("#56657A", S.SURFACE_2) == pytest.approx(2.76, abs=0.01)  # the old Faint mark: too faint
    assert contrast("#56657A", S.TRACK) == pytest.approx(2.60, abs=0.01)
    for bg, n in ((S.INK, 3.98), (S.SURFACE, 3.69), (S.SURFACE_2, 3.39), (S.TRACK, 3.20)):
        assert contrast(S.FAINT, bg) == pytest.approx(n, abs=0.01), bg
    assert contrast(S.TEXT, S.FAINT) == pytest.approx(4.26, abs=0.01)  # the white dot on a range bar
    assert contrast(S.TEXT, "#2E78A6") == pytest.approx(4.25, abs=0.01)  # the old Heat 3: white text too faint
    assert contrast(S.TEXT, S.HEAT[2]) == pytest.approx(4.69, abs=0.01)
    assert contrast(S.DEEP_SLATE, S.SURFACE) == pytest.approx(1.97, abs=0.01)  # decoration only: not a mark


def test_the_fonts_shapes_and_the_one_glow():
    assert "family=Barlow+Condensed:ital,wght@0,600;0,700;1,700" in S.FONTS and "family=Inter:wght@400;500;600" in S.FONTS
    assert S.DISPLAY.startswith("'Barlow Condensed'") and S.BODY.startswith("'Inter'")
    assert (S.R_CARD, S.R_TILE, S.R_PILL, S.TAP) == ("18px", "14px", "999px", "44px")
    assert f".card {{ background: {S.SURFACE}; border: 1px solid {S.LINE}; border-radius: {S.R_CARD};" in S.PAGE_CSS
    assert ".title { font-family: 'Barlow Condensed'" in S.PAGE_CSS and "font-style: italic" in S.PAGE_CSS
    assert S.GLOW == f"0 0 24px {S.LIME}38"  # lime, 24 px, 22% (0x38 = 56 = 22% of 255)
    assert S.PAGE_CSS.count(S.GLOW) == 1  # one glow ...
    assert f".card.k-call {{ background: {S.SURFACE}; border-color: {S.LIME}; box-shadow: {S.GLOW};" in S.PAGE_CSS
    for rule in re.findall(r"([^{}]+)\{([^{}]*)\}", S.PAGE_CSS):  # ... and no other: every other shadow is inset or none
        shadow = re.search(r"box-shadow:\s*([^;]+);", rule[1])
        if shadow and "k-call" not in rule[0]:
            assert shadow.group(1).strip() == "none" or "inset" in shadow.group(1), rule


def test_no_font_files_in_the_repo():
    """Google Fonts, SIL Open Font License: the page loads them; the repo holds no font file."""
    found = [p for ext in ("*.ttf", "*.otf", "*.woff", "*.woff2")
             for p in ROOT.rglob(ext) if ".git" not in p.parts and "node_modules" not in p.parts]
    assert not found, found


# ---------- chunk 2: the neon parts are out ----------

def test_no_star_planet_bungee_cyan_or_purple_is_left():
    words = re.compile(r"\bstars?\b|star field|star_field|planet|bungee|cyan|purple|space grotesk", re.I)
    bad = []
    for path in sorted(APP.rglob("*.py")) + [CONFIG]:
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if words.search(line):
                bad.append(f"{path.relative_to(ROOT)}:{n}: {line.strip()}")
    assert not bad, "\n".join(bad)
    assert not hasattr(S, "CYAN") and not hasattr(S, "PURPLE") and not hasattr(S, "STARS")


# ---------- chunk 3: contrast ----------

@pytest.mark.parametrize("fg,bg", S.TEXT_ON)
def test_every_text_colour_on_every_background(fg, bg):
    assert contrast(fg, bg) >= 4.5, f"{fg} on {bg}: {contrast(fg, bg):.2f}"


@pytest.mark.parametrize("mark,bg", S.MARKS_ON)
def test_every_mark_on_every_background(mark, bg):
    assert contrast(mark, bg) >= 3.0, f"{mark} on {bg}: {contrast(mark, bg):.2f}"


def test_the_pairs_cover_the_step_files_list():
    """Text on its background; a mark on Ink, Surface, Surface 2 and Track; the white dot on Faint mark."""
    text, marks = set(S.TEXT_ON), set(S.MARKS_ON)
    for bg in (S.INK, S.SURFACE, S.SURFACE_2, S.AMBER_BOX):
        for fg in (S.TEXT, S.MUTED, S.SLATE, S.LIME, S.MAGENTA, S.AMBER):
            assert (fg, bg) in text, (fg, bg)
    for bg in (S.INK, S.SURFACE, S.SURFACE_2, S.TRACK):
        for mark in (S.TEXT, S.FAINT, S.SLATE, S.LIME, S.MAGENTA, S.AMBER, S.GREEN_DOT):
            assert (mark, bg) in marks, (mark, bg)
    assert (S.TEXT, S.FAINT) in marks
    for fill in (S.LIME, S.MAGENTA, S.AMBER, S.TEXT):  # the selected section, C, IN, OUT, the chip tags
        assert (S.DARK_TEXT, fill) in text
    assert (S.LIME_DIM_TEXT, S.LIME_DIM) in text
    for _, bg, title in S.CARDS.values():
        assert (title, bg) in text and (S.TEXT, bg) in text


def test_lime_and_magenta_differ_in_lightness():
    """The gain-against-loss pair: colour-blind readers tell them apart by lightness; never red against green."""
    assert contrast(S.LIME, S.MAGENTA) >= 2.0
    assert (S.GOOD, S.BAD) == (S.LIME, S.MAGENTA)


def test_the_theme_text_on_its_backgrounds():
    """Streamlit's own controls and boxes (.streamlit/config.toml)."""
    t = theme()
    for bg in (t["backgroundColor"], t["secondaryBackgroundColor"]):
        for fg in (t["textColor"], t["primaryColor"], t["linkColor"]):
            assert contrast(fg, bg) >= 4.5, (fg, bg)
    for c in ("blue", "yellow", "orange", "red", "green"):
        assert contrast(t[f"{c}TextColor"], t[f"{c}BackgroundColor"]) >= 4.5, c
    assert contrast(S.DARK_TEXT, t["primaryColor"]) >= 4.5  # a selected control: Ink text on the Text fill


# ---------- one place for the look ----------

def test_the_theme_uses_the_names_of_style_py():
    t = theme()
    assert t["base"] == "dark"
    assert (t["backgroundColor"], t["secondaryBackgroundColor"], t["textColor"], t["primaryColor"],
            t["borderColor"], t["linkColor"]) == (S.INK, S.SURFACE, S.TEXT, S.TEXT, S.LINE, S.TEXT)
    used = {v.upper() for v in t.values() if isinstance(v, str) and HEX.fullmatch(v)}
    assert used <= palette(), used - palette()
    assert t["font"].startswith("Inter:") and t["headingFont"].startswith("Barlow Condensed:")


def test_the_page_css_uses_only_the_palette():
    """Every colour in the page's CSS is a name of style.py (an alpha suffix allowed: the one glow)."""
    found = {h[:7].upper() for h in HEX.findall(S.PAGE_CSS)}
    assert found and found <= palette(), found - palette()


def test_no_colour_value_in_app_outside_style_py():
    """Every colour is a name in app/style.py (and the theme in .streamlit/config.toml)."""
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

def test_the_five_heat_steps_rise_in_lightness():
    lum = [luminance(c) for c in S.HEAT]
    assert lum == sorted(lum) and len(set(lum)) == 5
    for bg, fg in zip(S.HEAT, S.HEAT_TEXT):
        assert contrast(fg, bg) >= 4.5
    assert S.HEAT_TEXT == (S.TEXT, S.TEXT, S.TEXT, S.INK, S.INK)  # Ink text from step 4


def test_the_heat_edges_follow_the_design():
    """Under 2, 2-3, 3-4, 4-5, 5 and more (docs/design.md, Heat 1-5)."""
    assert S.CELL_EDGES == (2.0, 3.0, 4.0, 5.0)
    for points, step in ((0.0, 0), (1.99, 0), (2.0, 1), (2.99, 1), (3.0, 2), (3.99, 2), (4.0, 3), (4.99, 3),
                         (5.0, 4), (12.0, 4)):
        assert S.cell_colours(points) == (S.HEAT[step], S.HEAT_TEXT[step]), points


# ---------- chunk 4: the header ----------

def test_the_header_has_the_name_a_dot_and_the_data_age():
    now = pd.Timestamp("2026-08-12T21:00:00Z")
    html = R.header(pd.Timestamp("2026-08-12T05:00:00Z"), now)
    assert "aria-label='FPL·ORBIT'" in html and "FPL<span class='dot'>·</span>ORBIT" in html
    assert ("<span class='age'><span class='ddot' aria-hidden='true'></span>Data 16 h old"
            "<span class='sr'> The data check finds nothing.</span></span>") in html
    stale = R.header(pd.Timestamp("2026-08-12T05:00:00Z"), now, stale=True)
    assert "<span class='ddot warn' aria-hidden='true'></span>Data 16 h old" in stale
    assert "The data check warns: see Check the data." in stale  # the dot's colour never stands alone
    assert "planet" not in html and "subtitle" not in html and "pill" not in html  # dropped
    assert f".age .ddot {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%; background: {S.GREEN_DOT}; }}" \
        in S.PAGE_CSS
    assert f".age .ddot.warn {{ background: {S.AMBER}; }}" in S.PAGE_CSS


def test_the_banner_is_amber():
    html = R.warning_banner(["a"])
    assert "class='warn' role='alert'" in html and "Check the data" in html
    assert f".warn {{ background: {S.AMBER_BOX}; border: 1px solid {S.AMBER};" in S.PAGE_CSS
    assert f"color: {S.AMBER}; font-size: 14px; letter-spacing: 1.5px;" in S.PAGE_CSS  # its title


# ---------- chunk 5: the section bar's CSS ----------

def test_the_section_bar_stays_at_the_top_with_one_rule():
    css = S.PAGE_CSS
    rule = f".st-key-{S.SECTION_KEY} {{ position: sticky; top: 0;"
    assert css.count(rule) == 1 and css.count("position: sticky; top: 0") == 1
    assert f'.st-key-{S.SECTION_KEY} button[role="radio"] {{ flex: 1 1 0; min-width: 0; min-height: {S.TAP};' in css
    assert (f'.st-key-{S.SECTION_KEY} button[role="radio"][aria-checked="true"] {{ background: {S.TEXT}; '
            f'border-color: {S.TEXT};\n  color: {S.DARK_TEXT}; }}') in css  # the selected one: Text fill, Ink text
    for selector in re.findall(r"\[data-testid=\"(\w+)\"\]", css):  # stable selectors only
        assert selector.startswith("st"), selector
    assert "st-emotion-cache" not in css


# ---------- cards and tones ----------

def test_cards_carry_their_kind():
    assert R.card("x").startswith("<div class='card k-plain'>")
    for html in (R.reasons_bar(pd.DataFrame(columns=["reason", "label", "share"])), R.scoreboard_card("", ""),
                 R.price_card(None)):
        assert "k-plain" in html  # step 11b: no edge colour per card kind
    assert "k-live" in R.so_far_card(gameweek=14, message="x")  # provisional: an amber edge
    assert "class='warn flags'" in R.flag_alerts(["a"], "b")
    assert set(S.CARDS) == {"plain", "move", "hold", "live", "call"}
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


# ---------- "better in N of 10" as dots ----------

def test_dots_show_the_lines_first_better_in():
    html = R.better_dots("This week: A → B. These moves, then hold, gain +2.0 points, better in 7 of 10. "
                         "The whole plan gains +3.1 points, better in 9 of 10.")
    assert html.count("class='d on'") == 7 and html.count("class='d'") == 3
    assert "role='img' aria-label='Better in 7 of 10'" in html and "<span class='dtxt'>7 of 10</span>" in html
    assert R.better_dots("Hold: no move fits the bank.") == ""
    assert R.better_dots("better in 10 of 10").count("class='d on'") == 10
    assert R.better_dots("better in 0 of 10").count("class='d on'") == 0
    assert f".dots .d.on {{ background: {S.LIME};" in S.PAGE_CSS  # lime: a run that comes out ahead


def test_the_move_card_is_lime_for_a_move_and_plain_for_hold():
    """Step 11d: Week's call has its own card (k-call, the one glow); the move card stays on Plan (the model team)."""
    mine, data, advice, plan = world()
    assert AV.makes_move(plan)
    html = R.model_team_card("w", "", AV.move_line(plan, data), "c", "d", moved=AV.makes_move(plan))
    assert "class='card movebox k-move'" in html and "class='dots'" in html
    held = PL.Plan(PL.HOLD, weeks=[replace(plan.weeks[0], moves=())])
    assert not AV.makes_move(held)
    assert "class='card movebox k-hold'" in R.model_team_card("w", "", "Hold: no move fits the bank.", "c", "d")
    assert MV.makes_move(decision()) and not MV.makes_move(decision(move=False, status=T.HOLD_STATUS))
    assert MV.makes_move(plan_decision()) and not MV.makes_move(plan_decision(now=()))
    first = R.model_team_card("w", "", "First squad: picked fresh for £100m.", "c", "d", moved=False)
    assert "k-hold" in first and "class='dots'" not in first
    assert S.CARDS["move"][0] == S.LIME and S.CARDS["hold"][0] == S.LINE  # holding is not a loss: no magenta


# ---------- the bar's six gameweeks ----------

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


def test_nothing_moves_and_no_glow_on_table_cells():
    css = S.PAGE_CSS
    assert "animation" not in css and "@keyframes" not in css and "transition" not in css
    for rule in re.findall(r"([^{}]+)\{([^{}]*)\}", S.TABLE_CSS):
        assert "box-shadow" not in rule[1] or "inset" in rule[1], rule  # a still edge on the tapped row only


# ---------- chunk 8: Record's error cards in Slate (decision 9) ----------

def test_the_bias_chart_and_the_misses_are_slate_with_the_sign_the_side_and_a_word():
    """A miss either way is an error: Slate marks, never lime or magenta. The sign, the side and a word say the way."""
    b = pd.DataFrame({"position": ["GK", "DEF", "MID", "FWD"], "bias": [0.4, -0.3, 0.1, None]})
    html = R.bias_chart(b, RV.bias_text)
    assert html.count(f"background:{S.SLATE}") == 3
    assert S.LIME not in html and S.MAGENTA not in html
    assert "left:50.0%" in html and "left:12.5%" in html  # too high: right of the line; too low: left of it
    assert "Too high by 0.40" in html and "Too low by 0.30" in html
    assert "◀ Left of the line = too low. Right of the line = too high ▶." in html
    m = pd.DataFrame({"gameweek": [12, 13], "name": ["Over", "Under"], "projected": [7.0, 1.0], "actual": [1, 9],
                      "reason": ["minutes", "luck"], "error": [6.0, -8.0]})
    html = R.misses_list(m, "2026/27")
    assert "<span class='slate'>+6.0</span><span class='sub'>too high</span>" in html
    assert "<span class='slate'>−8.0</span><span class='sub'>too low</span>" in html
    assert "class='good'" not in html and "class='bad'" not in html
    assert "+ = too high, − = too low." in html
    assert re.search(rf"table\.fpl \.slate, \.slate \{{ color: {S.SLATE};", S.TABLE_CSS)


def test_calibration_and_why_we_missed_are_neutral():
    """Neither is a gain or a loss: Slate (and Faint mark for the second bar), never lime or magenta."""
    c = pd.DataFrame({"group": ["0–2", "2–4"], "rows": [10, 0], "projected": [1.0, None], "actual": [1.2, None],
                      "difference": [-0.2, None]})
    html = R.calibration_chart(c)
    assert f"background:{S.SLATE}" in html and f"background:{S.FAINT}" in html and S.LIME not in html
    r = pd.DataFrame({"reason": ["minutes"], "label": ["Minutes and rotation"], "share": [0.4]})
    html = R.reasons_bar(r)
    assert f"background:{S.SLATE}" in html and S.LIME not in html
