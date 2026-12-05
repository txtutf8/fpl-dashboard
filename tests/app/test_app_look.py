"""Step 11.1b: the electric look. The design's values, contrast, the bad-text rule, the heat steps, one place for
colours, the one glow, the selected segment, and Record's error cards in Slate.

Contrast (WCAG 2.2): text 4.5:1 or more on its own background; a mark 3:1 or more on Ink, Surface, Surface hero,
Surface 2 and Track. Bad (Magenta) is text only on Ink, Surface and Surface hero; on Surface 2 and Track a mark only.
Only the look is tested here: the words and numbers on the page have their own tests. The header and the tab bar:
tests/app/test_app_nav.py and tests/app/test_app_sections.py.
Before: step 5.2 (3 Dec 2026) tested the neon space look; step 11b (4 Dec 2026) the Forecast look ("The look:
Forecast"). Step 11.1b moved this test to the table "The look: electric".
"""

import re
import tomllib
from pathlib import Path

import pandas as pd
import pytest

from app import record_lean as L
from app import record_render as RR
from app import record_view as RV
from app import render as R
from app import style as S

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

def design_rows() -> dict[str, tuple[list[str], list[str], str]]:
    """The rows of the table in docs/design.md, "The look: electric": first name -> (the names in style.py, the
    electric values in order, the Use cell)."""
    text = DESIGN.read_text(encoding="utf-8")
    part = text[text.index("### The look: electric"):text.index("### Navigation (5 Dec 2026)")]
    rows = {}
    for line in part.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 4 or not cells[0].startswith("`"):
            continue
        names = re.findall(r"`([A-Z][A-Z0-9_]*)`", cells[0])
        rows[names[0]] = (names, [h.upper() for h in HEX.findall(cells[2])], cells[3])
    return rows


def test_style_py_holds_the_electric_tables_values():
    rows = design_rows()
    assert len(rows) == 21  # every row of the table
    for first, (names, values, _) in rows.items():
        if first == "HEAT":
            assert [c.upper() for c in S.HEAT] == values
            continue
        assert [getattr(S, n).upper() for n in names] == values[:len(names)], first
    # The extra values in a row: the page glow's colour (the Ink row) and the main card's glow colour.
    assert S.INK_GLOW.upper() in [h.upper() for h in HEX.findall(rows["INK"][2])]
    assert rows["SURFACE_HERO"][1][1] == S.VIOLET_FILL.upper()
    assert (S.GOOD, S.BAD, S.DARK_TEXT) == (S.LIME, S.MAGENTA, S.INK)


def test_every_colour_of_style_py_is_in_the_table():
    rows = design_rows()
    table = {h for _, values, _ in rows.values() for h in values} | {S.INK_GLOW.upper()}
    assert palette() <= table, palette() - table


def test_the_design_texts_measured_numbers():
    """The design's measured numbers (5 Dec 2026), so the formula here is the one it used. The ranges run over Ink,
    Surface, Surface hero, Surface 2 and Track."""
    backgrounds = (S.INK, S.SURFACE, S.SURFACE_HERO, S.SURFACE_2, S.TRACK)

    def span(fg):
        values = [contrast(fg, bg) for bg in backgrounds]
        return round(min(values), 1), round(max(values), 1)
    assert span(S.TEXT) == (16.7, 20.3)
    assert span(S.MUTED) == (8.5, 10.4)
    assert span(S.LIME) == (12.0, 14.6)
    assert span(S.AMBER) == (12.2, 14.9)
    assert span(S.VIOLET) == (5.3, 6.5)
    assert contrast(S.MAGENTA, S.SURFACE) == pytest.approx(4.8, abs=0.05)
    for bg, n in ((S.SURFACE, 3.6), (S.SURFACE_2, 3.3), (S.TRACK, 3.1)):
        assert contrast(S.FAINT, bg) == pytest.approx(n, abs=0.05), bg
    assert contrast(S.TEXT, S.FAINT) == pytest.approx(5.4, abs=0.05)  # the white dot on a range bar
    assert round(contrast(S.TEXT, S.VIOLET_FILL), 2) == 5.85  # a selected segment (the design rounds it up: 5.9)
    assert contrast(S.MAGENTA, S.SURFACE_2) < 4.5 and contrast(S.MAGENTA, S.TRACK) < 4.5  # so: a mark only there


def test_the_fonts_shapes_and_the_one_glow():
    assert ("family=Barlow+Condensed:ital,wght@0,500;0,600;0,700;1,700" in S.FONTS
            and "family=Inter:wght@400;500;600" in S.FONTS)  # Barlow Condensed 500: new in step 11.1b
    assert S.DISPLAY.startswith("'Barlow Condensed'") and S.BODY.startswith("'Inter'")
    assert (S.R_CARD, S.R_TILE, S.R_PILL, S.TAP) == ("18px", "14px", "999px", "44px")
    assert (S.R_HERO, S.R_GROUP, S.R_ROW) == ("20px", "16px", "12px")
    assert f".card {{ background: {S.SURFACE}; border: 1px solid {S.LINE}; border-radius: {S.R_CARD};" in S.PAGE_CSS
    assert ".title { font-family: 'Barlow Condensed'" in S.PAGE_CSS and "font-style: italic" in S.PAGE_CSS
    assert S.GLOW == f"0 0 28px {S.VIOLET_FILL}38"  # Violet fill, 28 px, 22% (0x38 = 56 = 22% of 255)
    assert S.HERO_SHADOW == f"inset 0 2px 0 {S.VIOLET}, {S.GLOW}"  # the 2 px Violet top line, then the glow
    css = S.PAGE_CSS + S.PLAYERS_CSS
    glowing = []
    for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):  # one glow: the main card's, and no other
        shadow = re.search(r"box-shadow:\s*([^;]+);", body)
        if shadow and shadow.group(1).strip() != "none":
            value = shadow.group(1).strip()
            if value == S.HERO_SHADOW:
                glowing.append(selector.strip().split("\n")[-1].strip())
            else:
                assert all(part.strip().startswith("inset") for part in value.split(",")), (selector, value)
    assert sorted(glowing) == [".card.k-call", ".hero"]
    assert f".card.k-call {{ background: {S.SURFACE_HERO}; border-color: {S.LINE}; box-shadow: {S.HERO_SHADOW};" in css
    assert f".hero {{ background: {S.SURFACE_HERO}; border: 1px solid {S.LINE}; border-radius: {S.R_HERO};" in css


def test_the_page_glow_at_the_top_of_each_screen():
    """One dim violet glow at the top of each screen: a radial gradient from INK_GLOW to transparent, 340 px high.
    It sits on Streamlit's scroll box, so it scrolls away with the page."""
    assert S.PAGE_GLOW == f"radial-gradient(100% 340px at 50% -80px, {S.INK_GLOW} 0%, {S.INK}00 100%)"
    assert f'[data-testid="stMain"] {{ background: {S.PAGE_GLOW} no-repeat local, {S.INK}; }}' in S.PAGE_CSS
    assert S.PAGE_CSS.count(S.PAGE_GLOW) == 1


def test_no_font_files_in_the_repo():
    """Google Fonts, SIL Open Font License: the page loads them; the repo holds no font file."""
    found = [p for ext in ("*.ttf", "*.otf", "*.woff", "*.woff2")
             for p in ROOT.rglob(ext) if ".git" not in p.parts and "node_modules" not in p.parts]
    assert not found, found


# ---------- the neon parts stay out ----------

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
    """Text on its background; bad text on Ink, Surface and Surface hero only; white on Violet fill; Violet text on
    Ink (the pill) and the three card backgrounds; a mark on the five mark backgrounds; the white dot on Faint mark."""
    text, marks = set(S.TEXT_ON), set(S.MARKS_ON)
    for bg in (S.INK, S.SURFACE, S.SURFACE_HERO, S.SURFACE_2, S.AMBER_BOX):
        for fg in (S.TEXT, S.MUTED, S.SLATE, S.LIME, S.AMBER):
            assert (fg, bg) in text, (fg, bg)
    assert {bg for fg, bg in text if fg == S.BAD} == {S.INK, S.SURFACE, S.SURFACE_HERO}  # the bad-text rule
    assert (S.TEXT, S.VIOLET_FILL) in text
    assert {bg for fg, bg in text if fg == S.VIOLET} == {S.INK, S.SURFACE, S.SURFACE_HERO, S.SURFACE_2}
    for bg in (S.INK, S.SURFACE, S.SURFACE_HERO, S.SURFACE_2, S.TRACK):
        for mark in (S.TEXT, S.FAINT, S.SLATE, S.LIME, S.MAGENTA, S.AMBER, S.GREEN_DOT, S.VIOLET):
            assert (mark, bg) in marks, (mark, bg)
    assert (S.TEXT, S.FAINT) in marks
    for fill in (S.LIME, S.MAGENTA, S.AMBER, S.TEXT):  # C, IN, OUT, the chip tags
        assert (S.DARK_TEXT, fill) in text
    assert (S.LIME_DIM_TEXT, S.LIME_DIM) in text
    for _, bg, title in S.CARDS.values():
        assert (title, bg) in text and (S.TEXT, bg) in text


def test_lime_and_magenta_differ_in_lightness():
    """The gain-against-loss pair: colour-blind readers tell them apart by lightness (14:1 against 4.8:1 on a card)."""
    assert contrast(S.LIME, S.MAGENTA) >= 2.5
    assert contrast(S.LIME, S.SURFACE) > 2.5 * contrast(S.MAGENTA, S.SURFACE)
    assert (S.GOOD, S.BAD) == (S.LIME, S.MAGENTA)


# ---------- the bad-text rule (lean decision 9: bad text only on Ink, Surface and Surface hero) ----------

LOW = (S.SURFACE_2, S.TRACK, S.AMBER_BOX, S.LIME_DIM)  # backgrounds where bad text falls under 4.5:1 (or is wrong)


def css_rules(css: str):
    """(selector, body) for each one selector of each rule; comments out."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    for selectors, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        for one in selectors.split(","):
            one = one.strip()
            if one and not one.startswith("@"):
                yield one, body


def prop(body: str, name: str) -> str | None:
    m = re.search(rf"(?:^|;)\s*{name}\s*:\s*([^;]+)", body)
    return m.group(1).strip() if m else None


def compounds(selector: str) -> list[set[str]]:
    """The class names of each part of a selector (".plan .wk.fixed .hit" -> [{plan}, {wk, fixed}, {hit}])."""
    return [set(re.findall(r"\.([\w-]+)", part)) for part in re.split(r"\s*[>+~]\s*|\s+", selector)]


def bad_text_on_low_boxes(css: str) -> list[tuple[str, str]]:
    """Each rule that colours text bad inside a box with a low background (a box: a rule whose background is in LOW,
    matched by its last part's classes), unless a later rule for the same text inside that box colours it otherwise."""
    rules = list(css_rules(css))
    boxes = [sel for sel, body in rules
             if any(c.upper() in (prop(body, "background") or prop(body, "background-color") or "").upper() for c in LOW)]
    found = []
    for sel, body in rules:
        colour = prop(body, "color") or ""
        if S.BAD.upper() not in colour.upper():
            continue
        own = prop(body, "background") or prop(body, "background-color") or ""
        if any(c.upper() in own.upper() for c in LOW):
            found.append((sel, sel))
            continue
        parts = compounds(sel)
        for box in boxes:
            box_cls = compounds(box)[-1]
            if not box_cls or not any(box_cls <= p or (p and p <= box_cls) for p in parts):
                continue
            overridden = any(compounds(s)[-1] >= parts[-1] and any(box_cls <= p for p in compounds(s)[:-1])
                             and S.BAD.upper() not in (prop(b, "color") or S.BAD).upper() for s, b in rules)
            if not overridden:
                found.append((sel, box))
    return found


def test_no_bad_text_on_surface_2_track_or_the_boxes():
    """Every CSS rule of the page and of the tap components: no bad-coloured text on Surface 2, Track, an amber box or
    Lime dim. Step 11.1b turned four such texts white (the tiles' "bad" values and floors, the hit in Plan's fixed week,
    the hit in a plan tile); the minus sign or the word still says it is a loss, and the tile keeps its bad edge."""
    found = bad_text_on_low_boxes(S.PAGE_CSS + S.PLAYERS_CSS)
    assert not found, found
    assert not any(S.FAINT.upper() == (prop(b, "color") or "").upper() for _, b in css_rules(S.PAGE_CSS + S.PLAYERS_CSS))
    assert f".plan .wk.fixed .hit {{ color: {S.TEXT}; }}" in S.PAGE_CSS
    assert f".tile .bad, .tile .floor {{ color: {S.TEXT}; }}" in S.PAGE_CSS


def test_the_bad_text_check_finds_a_planted_case():
    """The check itself: it finds bad text in a Surface 2 box, and accepts a rule that turns it white there."""
    planted = f".box {{ background: {S.SURFACE_2}; }}\n.box .x {{ color: {S.BAD}; }}"
    assert bad_text_on_low_boxes(planted) == [(".box .x", ".box")]
    own = f".y {{ background: {S.TRACK}; color: {S.BAD}; }}"
    assert bad_text_on_low_boxes(own) == [(".y", ".y")]
    fixed = planted + f"\n.box.on .x {{ color: {S.TEXT}; }}\n.wrap .box .x {{ color: {S.TEXT}; }}"
    assert bad_text_on_low_boxes(fixed) == []
    assert bad_text_on_low_boxes(f".card .x {{ color: {S.BAD}; }}") == []  # on Surface: fine


def test_the_theme_text_on_its_backgrounds():
    """Streamlit's own controls and boxes (.streamlit/config.toml)."""
    t = theme()
    for bg in (t["backgroundColor"], t["secondaryBackgroundColor"]):
        for fg in (t["textColor"], t["primaryColor"], t["linkColor"]):
            assert contrast(fg, bg) >= 4.5, (fg, bg)
    for c in ("blue", "yellow", "orange", "red", "green"):
        assert contrast(t[f"{c}TextColor"], t[f"{c}BackgroundColor"]) >= 4.5, c
    assert contrast(S.DARK_TEXT, t["primaryColor"]) >= 4.5  # Streamlit's own text on its accent: Ink on Violet


# ---------- one place for the look ----------

def test_the_theme_uses_the_names_of_style_py():
    t = theme()
    assert t["base"] == "dark"
    assert (t["backgroundColor"], t["secondaryBackgroundColor"], t["textColor"], t["primaryColor"],
            t["borderColor"], t["linkColor"]) == (S.INK, S.SURFACE, S.TEXT, S.VIOLET, S.LINE, S.TEXT)
    used = {v.upper() for v in t.values() if isinstance(v, str) and HEX.fullmatch(v)}
    assert used <= palette(), used - palette()
    assert t["font"].startswith("Inter:") and t["headingFont"].startswith("Barlow Condensed:")
    assert "wght@0,500;0,600;0,700;1,700" in t["headingFont"]


def test_the_page_css_uses_only_the_palette():
    """Every colour in the page's CSS is a name of style.py (an alpha suffix allowed: the glows)."""
    found = {h[:7].upper() for h in HEX.findall(S.PAGE_CSS + S.PLAYERS_CSS)}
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
    assert S.HEAT_TEXT == (S.MUTED, S.TEXT, S.TEXT, S.INK, S.INK)  # Muted on 1, white on 2 and 3, Ink on 4 and 5
    assert S.HEAT[4] == S.LIME  # the top step is good


def test_the_heat_edges_follow_the_design():
    """Under 2, 2-3, 3-4, 4-5, 5 and more (the same steps as before)."""
    assert S.CELL_EDGES == (2.0, 3.0, 4.0, 5.0)
    for points, step in ((0.0, 0), (1.99, 0), (2.0, 1), (2.99, 1), (3.0, 2), (3.99, 2), (4.0, 3), (4.99, 3),
                         (5.0, 4), (12.0, 4)):
        assert S.cell_colours(points) == (S.HEAT[step], S.HEAT_TEXT[step]), points


# ---------- the banner and the selected segment ----------

def test_the_banner_is_amber():
    html = R.warning_banner(["a"])
    assert "class='warn' role='alert'" in html and "Check the data" in html
    assert f".warn {{ background: {S.AMBER_BOX}; border: 1px solid {S.AMBER};" in S.PAGE_CSS
    assert f"color: {S.AMBER}; font-size: 14px; letter-spacing: 1.5px;" in S.PAGE_CSS  # its title


def test_a_selected_segment_is_violet_fill_with_white_text():
    """Every segmented control (the filters, the switches, the sorts): the selected one in Violet fill, white text."""
    css = S.PAGE_CSS
    selected = '[data-testid="stButtonGroup"] button[role="radio"][aria-checked="true"]'
    assert (f'{selected},\n{selected}:hover,\n{selected}:focus {{ background: {S.VIOLET_FILL};\n'
            f'  border-color: {S.VIOLET_FILL}; color: {S.TEXT}; }}') in css  # step 11.1d: also under the pointer
    assert f'[data-testid="stButtonGroup"] button[role="radio"] {{ min-height: {S.TAP}; }}' in css
    for selector in re.findall(r"\[data-testid=\"(\w+)\"\]", css):  # stable selectors only
        assert selector.startswith("st"), selector
    assert "st-emotion-cache" not in css


# ---------- cards and tones ----------

def test_cards_carry_their_kind():
    assert R.card("x").startswith("<div class='card k-plain'>")  # step 11b: no edge colour per card kind
    # Step 11.1c: Record has no cards; this gameweek so far is a row with an amber note (provisional).
    assert "Provisional. Bonus points can still change." in RR.body_so_far(L.so_far(None, 14, "x"))
    assert "class='warn flags'" in R.flag_alerts(["a"], "b")
    assert set(S.CARDS) == {"plain", "live", "call"}  # step 11f: the move card went with the pitch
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


def test_the_rings_six_parts():
    """Step 11.1c: the bar's six gameweeks are the ring's six parts (step 5.2's boxes are gone). The words for screen
    readers say each part's result (rule: colour never alone)."""
    parts = [{"gameweek": g, "state": s} for g, s in
             zip(range(13, 19), ["pass", "fail", "no data", "provisional pass", "not yet", "not yet"])]
    html = RR.ring_svg(parts)
    assert html.startswith("data:image/svg+xml;base64,")  # an <img> data URL (st.html removes inline SVG)
    ring = {"label": "THE TEST · GW13–18", "parts": parts, "centre": 1.9, "versus": None,
            "headline": "Needs 4 of 6 weeks. 1 passed so far.", "lines": [], "alt": "GW13 pass, GW14 fail"}
    card = RR.test_card(ring)
    assert "aria-label='GW13 pass, GW14 fail'" in card and "Needs 4 of 6 weeks. 1 passed so far." in card


def test_nothing_moves_and_no_glow_on_table_cells():
    css = S.PAGE_CSS
    assert "animation" not in css and "@keyframes" not in css and "transition" not in css
    for rule in re.findall(r"([^{}]+)\{([^{}]*)\}", S.TABLE_CSS):
        assert "box-shadow" not in rule[1] or "inset" in rule[1], rule  # a still edge on the tapped row only


# ---------- step 11.1c: Record's error rows in Slate (Forecast decision 9, the step file) ----------

def test_too_high_or_low_is_slate_with_the_sign_the_side_and_a_word():
    """A miss either way is an error: a Slate arm (CSS), a white dot, never lime or magenta. The sign, the side and a
    word say the way."""
    c = pd.DataFrame({"group": ["0–2", "2–4", "4–6"], "rows": [100, 100, 0], "projected": [1.0, 3.0, None],
                      "actual": [0.6, 4.0, None], "difference": [0.4, -1.0, None]})
    html = RR.bands_chart(c)
    assert S.LIME not in html and S.MAGENTA not in html and "background:" not in html  # colours from the CSS only
    assert "left:50.0%;width:10.0%" in html and "left:25.0%;width:25.0%" in html  # too high: right; too low: left
    assert "+0.40" in html and "−1.00" in html and "Plus means too high." in html
    assert re.search(rf"\.rc-axis \.arm \{{[^}}]*background: {S.SLATE};", S.PAGE_CSS)
    b = pd.DataFrame({"position": ["GK", "DEF"], "bias": [0.4, -0.3], "rows": [10, 20]})
    html = RR.position_lines(b)
    assert "Too high by 0.40" in html and "Too low by 0.30" in html


def test_why_we_missed_is_slate_and_misses_are_good_or_bad_with_a_sign():
    """Why we missed is neither a gain nor a loss: Slate bars. Biggest misses and Running hot compare scored with
    expected: good (ahead) or bad (behind), always with a sign (the step file)."""
    r = pd.DataFrame({"reason": ["minutes"], "label": ["Minutes and rotation"], "share": [0.4]})
    html = RR.body_why(L.Row(L.WHY, "", "", L.INFO, {"reasons": r, "top": ["Minutes and rotation"], "top_share": 0.4}))
    assert f"background:{S.SLATE}" in html and S.LIME not in html and S.MAGENTA not in html
    up = RR.track_row({"name": "Up", "sub": "MID", "expected": 2.0, "scored": 14, "gap": 12.0}, 0, 20, True, 1)
    down = RR.track_row({"name": "Down", "sub": "FWD", "expected": 8.0, "scored": 1, "gap": -7.0}, 0, 20, True, 1)
    assert "<b class='rc-gap good'>+12.0</b>" in up and f"background:{S.GOOD}" in up
    assert "<b class='rc-gap bad'>−7.0</b>" in down and f"background:{S.BAD}" in down
