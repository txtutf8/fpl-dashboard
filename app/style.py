"""Step 11.1b: the electric look. Every colour, font and radius of the page is a name here (docs/design.md, "The look:
electric"). The names stay from step 11b's Forecast look; only their values changed, and three names are new
(SURFACE_HERO, VIOLET, VIOLET_FILL). So the screens of steps 11b to 11f change colour with no other change.

Streamlit's own controls (segmented controls, the toggle, the search box, info boxes) take their colours from the theme
in .streamlit/config.toml. No colour value is written anywhere else in app/ (tests/app/test_app_look.py checks it).
Rules: colour never carries meaning alone (a sign, a word or a shape goes with it); text 4.5:1 or more on its own
background, a mark 3:1 or more (the same test checks every pair below). Bad is text only on Ink, Surface and the main
card (lean decision 9): on Surface 2 and Track it is a mark only. Faint is a mark only, never text. Nothing moves.
One glow: on the main card (SURFACE_HERO). Step 11b's lime glow on "The call" became that glow.
Before (step 11b, 4 Dec to 5 Dec 2026): the Forecast values, in the design's table "The look: Forecast".
"""

from __future__ import annotations

from itertools import product

# ---------- colours (docs/design.md, the table "The look: electric") ----------

INK = "#06050B"  # the page background
INK_GLOW = "#2B0D70"  # the dim violet glow at the top of each screen (the Ink row: a radial gradient to transparent)
SURFACE = "#100C1E"  # cards
SURFACE_HERO = "#0C0918"  # the one main card of a screen: a 2 px Violet line on its top edge and the one glow
SURFACE_2 = "#181233"  # tiles and chips inside a card; plain lane cells
TRACK = "#1F1939"  # the empty track of a bar; grid lines
LINE = "#2C2452"  # card edges, dividers: decoration only
ROW_LINE = "#1B1631"  # lines between rows: decoration only
TEXT = "#FFFFFF"  # body text; the "expected" dot
MUTED = "#BDB4DC"  # labels, second lines, axis labels
FAINT = "#6E5AC4"  # range bars, "scores 1 to 5" tiles, playing points. Marks only, never text
SLATE = "#9B7BFF"  # neutral bars: build-up steps, miss bars, value bars; the marks of Record's error cards
DEEP_SLATE = "#3F3572"  # background dots on the value map only (step 11e): decoration, hidden from screen readers
LIME = "#32FC0A"  # good: a gain, a haul (6+), beat the forecast, a run ahead, an arrival. Ink text on lime
LIME_DIM = "#0E3A0A"  # a planned move in the Plan lanes (step 11f)
LIME_DIM_TEXT = "#9DFF7E"  # text on Lime dim
MAGENTA = "#FC0A32"  # bad: a loss, fell short, a run behind, points lost. Text only on Ink, Surface, Surface hero
AMBER = "#FCDC0A"  # look here: an FPL flag, provisional, the "Check the data" banner, the header dot when it warns
AMBER_BOX = "#1E1A06"  # the amber boxes: the banner, FPL's flags
GREEN_DOT = "#32FC0A"  # the header dot when the data check finds nothing; the dot in FPL·ORBIT
VIOLET = "#9F7AFF"  # the accent: the selected tab's icon, the time left in the header, arrows, the main card's top line
VIOLET_FILL = "#7B2FF7"  # a selected segment or chip, with white text (5.9:1)
DARK_TEXT = INK  # text on a lime, magenta, amber or Text fill

GOOD, BAD = LIME, MAGENTA  # three neon colours with one strength: good, look here (AMBER), bad. They differ in lightness

# Card kinds: (edge, background, title colour). Plain cards carry no meaning in their edge. "call" (step 11d's "The
# call") is Week's main card: it takes the main card's look (SURFACE_HERO, the Violet top line, the one glow).
CARDS = {
    "plain": (LINE, SURFACE, MUTED),
    "live": (AMBER, SURFACE, AMBER),  # this gameweek so far: provisional, so "look here"
    "call": (LINE, SURFACE_HERO, MUTED),  # the main card (lean electric: the call is Week's main card)
}

# Projected points per gameweek (docs/design.md: under 2, 2-3, 3-4, 4-5, 5 and more). The steps rise in lightness.
# Muted text on step 1, white on 2 and 3, Ink on 4 and 5 (the electric table).
CELL_EDGES = (2.0, 3.0, 4.0, 5.0)
HEAT = ("#1C1538", "#33246E", "#5232B8", "#9576FF", "#32FC0A")
HEAT_TEXT = (MUTED, TEXT, TEXT, DARK_TEXT, DARK_TEXT)


def cell_colours(points: float) -> tuple[str, str]:
    """(background, text colour) of a projected-points cell."""
    step = sum(points >= edge for edge in CELL_EDGES)
    return HEAT[step], HEAT_TEXT[step]


def alpha(colour: str, share: float) -> str:
    """#RRGGBB with an alpha: #RRGGBBAA."""
    return f"{colour}{round(255 * share):02X}"


GLOW = f"0 0 28px {alpha(VIOLET_FILL, 0.22)}"  # the one glow: Violet fill, 28 px, 22%. Only on the main card
HERO_SHADOW = f"inset 0 2px 0 {VIOLET}, {GLOW}"  # the main card: a 2 px Violet line on its top edge, then the glow
PAGE_GLOW = (f"radial-gradient(100% 340px at 50% -80px, {INK_GLOW} 0%, {alpha(INK, 0)} 100%)")  # top of each screen

# ---------- the pairs the contrast test checks (tests/app/test_app_look.py) ----------

TEXT_COLOURS = (TEXT, MUTED, SLATE, LIME, AMBER)  # text on every background text sits on
BACKGROUNDS = (INK, SURFACE, SURFACE_HERO, SURFACE_2, AMBER_BOX)  # every background text sits on
BAD_TEXT_ON = (INK, SURFACE, SURFACE_HERO)  # lean decision 9: bad text only here; a mark only on Surface 2 and Track
VIOLET_TEXT_ON = (INK, SURFACE, SURFACE_HERO, SURFACE_2)  # the header pill (Ink) and the three card backgrounds
FILLS = (LIME, MAGENTA, AMBER, TEXT)  # C, IN, OUT and chip tags: Ink text on them
# Every text colour on every background (4.5:1), bad and Violet text on their own backgrounds, white on Violet fill,
# Ink text on the fills, Lime dim's own text and each heat step with its own text colour.
TEXT_ON = ([(fg, bg) for fg, bg in product(TEXT_COLOURS, BACKGROUNDS)]
           + [(BAD, bg) for bg in BAD_TEXT_ON] + [(VIOLET, bg) for bg in VIOLET_TEXT_ON] + [(TEXT, VIOLET_FILL)]
           + [(DARK_TEXT, f) for f in FILLS] + [(LIME_DIM_TEXT, LIME_DIM)] + list(zip(HEAT_TEXT, HEAT)))
# Marks that carry meaning (3:1) on the five backgrounds marks sit on, and the white dot on a Faint range bar.
# Deep slate is decoration only: not here.
MARKS = (TEXT, FAINT, SLATE, LIME, MAGENTA, AMBER, GREEN_DOT, VIOLET)
MARK_BACKGROUNDS = (INK, SURFACE, SURFACE_HERO, SURFACE_2, TRACK)
MARKS_ON = [(m, bg) for m, bg in product(MARKS, MARK_BACKGROUNDS)] + [(TEXT, FAINT)]

# ---------- fonts and radii ----------

FONTS = ("https://fonts.googleapis.com/css2?family=Barlow+Condensed:ital,wght@0,500;0,600;0,700;1,700"
         "&family=Inter:wght@400;500;600&display=swap")  # both under the SIL Open Font License
DISPLAY = "'Barlow Condensed', 'Inter', sans-serif"  # headings, section labels (capitals), big numbers
BODY = "'Inter', system-ui, sans-serif"  # everything else, with tabular numbers
R_CARD, R_TILE, R_CELL, R_PILL = "18px", "14px", "6px", "999px"
R_HERO, R_GROUP, R_ROW = "20px", "16px", "12px"  # step 11.1b (the pictures): the main card, a lean card, a row box
TAP = "44px"  # every tap target is 44 px or more
TABBAR_H = 68  # px: the tab bar at the bottom (lean decision 1); the page leaves this room and Streamlit's margin
HEADER_KEY = "hdr"  # the header's box (a nav component): Streamlit gives it the class st-key-hdr
TABBAR_KEY = "tabbar"  # the tab bar's box: Streamlit gives it the class st-key-tabbar (the one fixed rule)


def _card_kinds() -> str:
    out = []
    for kind, (edge, bg, title) in CARDS.items():
        shadow = HERO_SHADOW if kind == "call" else "none"
        out.append(f".card.k-{kind} {{ background: {bg}; border-color: {edge}; box-shadow: {shadow}; "
                   f"--card-bg: {bg}; }}\n.card.k-{kind} > h3 {{ color: {title}; }}")
    return "\n".join(out)


# ---------- the tables: shared by the page and the tap-able table (which lives in its own style scope) ----------

TABLE_CSS = f"""
.scroll {{ overflow-x: auto; -webkit-overflow-scrolling: touch; max-width: 100%; background: var(--card-bg, {SURFACE});
  border-radius: 12px; }}
table.fpl {{ border-collapse: separate; border-spacing: 0; width: 100%; font-family: {BODY};
  font-size: 13px; color: {TEXT}; font-variant-numeric: tabular-nums; }}
table.fpl th {{ text-align: left; font-weight: 500; color: {MUTED}; font-size: 12px; padding: 6px 6px;
  border-bottom: 1px solid {LINE}; white-space: nowrap; background: var(--card-bg, {SURFACE}); }}
table.fpl td {{ padding: 6px 6px; border-bottom: 1px solid {ROW_LINE}; vertical-align: middle; white-space: nowrap; }}
table.fpl .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
table.fpl .sub {{ display: block; color: {MUTED}; font-size: 11px; font-weight: 400; }}
table.fpl .name {{ font-weight: 600; }}
table.fpl a.name {{ color: inherit; text-decoration: none; }}  /* step 11c: the plain link to his page (decision 8) */
table.fpl .sticky {{ position: sticky; left: 0; background: var(--card-bg, {SURFACE}); z-index: 1; }}
table.fpl tr.off td.sticky, table.fpl tr.off td.plain {{ color: {MUTED}; }}
table.fpl tr.off .name {{ font-weight: 500; }}
table.fpl .news {{ white-space: normal; min-width: 140px; max-width: 190px; }}
table.fpl .floor, .floor {{ color: {BAD}; font-weight: 600; }}
table.fpl .good, .good {{ color: {GOOD}; font-weight: 600; }}
table.fpl .bad, .bad {{ color: {BAD}; font-weight: 600; }}
/* Step 1.9's price marks: "look here" in amber; the arrow and the word say which way (rule: colour never alone). */
table.fpl .sub.good, table.fpl .sub.bad {{ color: {AMBER}; font-weight: 500; }}
table.fpl .muted, .muted {{ color: {MUTED}; }}
table.fpl td.wrap {{ white-space: normal; min-width: 80px; }}
"""

# ---------- shared notes, step 5.2's ten dots and step 6b's plan strip (Week's fold-out) ----------
# Step 11f deleted the pitch view (app/pitch.py) and its rules: Plan's lanes replace it (decision 2).

SHARED_CSS = f"""
.pnote {{ font-size: 13.5px; margin: 8px 0 0 0; line-height: 1.45; }}
.pnote.muted {{ font-size: 12.5px; color: {MUTED}; }}
.pnote.warnnote {{ color: {AMBER}; }}
table.fpl.moves td, table.fpl.moves th {{ white-space: normal; }}
/* Step 5.2: "better in N of 10" as ten dots (role img); the words stay next to them. Lime: a run that comes out ahead. */
.dots {{ display: flex; align-items: center; gap: 5px; margin: 10px 0 2px 0; flex-wrap: wrap; }}
.dots .d {{ width: 11px; height: 11px; border-radius: 50%; border: 1.5px solid {FAINT}; box-sizing: border-box; }}
.dots .d.on {{ background: {LIME}; border-color: {LIME}; }}
.dots .dtxt {{ margin-left: 6px; color: {MUTED}; font-size: 12.5px; }}
/* Step 6b: the plan strip, one row per gameweek. The text wraps, so 390 px never scrolls sideways. This week: a solid
   Slate edge and the word "fixed"; later weeks: "planned, can change". */
.plan {{ margin-top: 12px; padding: 0 2px; }}
.plan .plbl {{ font-family: {DISPLAY}; font-weight: 700; color: {MUTED}; font-size: 13px; letter-spacing: 1.5px;
  text-transform: uppercase; margin: 0 0 6px 4px; }}
.plan .wk {{ display: grid; grid-template-columns: 74px minmax(0, 1fr); gap: 8px; align-items: start;
  padding: 6px 6px; border-top: 1px solid {ROW_LINE}; font-size: 13px; line-height: 1.4; }}
.plan .wk.fixed {{ background: {SURFACE_2}; border: 1px solid {SLATE}; border-radius: 10px; }}
.plan .wk .g {{ font-weight: 600; }}
.plan .wk .st {{ display: block; font-size: 11px; font-weight: 400; color: {MUTED}; }}
.plan .wk.fixed .st {{ color: {TEXT}; font-weight: 600; }}
.plan .wk .mv {{ font-weight: 600; overflow-wrap: anywhere; }}
.plan .wk .mv.save {{ font-weight: 500; color: {MUTED}; }}
.plan .wk .hit {{ color: {BAD}; font-weight: 600; white-space: nowrap; }}
/* Step 11.1b (lean decision 9): bad is a mark only on Surface 2, so this week's hit is white there; the minus sign
   and the word "hit" carry it. */
.plan .wk.fixed .hit {{ color: {TEXT}; }}
.plan .wk .meta {{ display: block; color: {MUTED}; font-size: 12px; overflow-wrap: anywhere; }}
/* Step 6b.1: a chip tag (WC, FH, BB, TC) on a week of the plan: look here (amber), the word goes with it. */
.plan .wk .chip {{ display: inline-block; background: {AMBER}; color: {DARK_TEXT}; font-family: {DISPLAY}; font-weight: 700;
  font-size: 11px; line-height: 16px; padding: 0 7px; border-radius: {R_PILL}; margin-right: 6px; letter-spacing: 0.5px; }}
.pnote.chipnote {{ color: {TEXT}; }}
.sr {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }}
"""

# ---------- step 11c: the Player page (app/player_render.py). Phone first: nothing scrolls sideways at 390 px ----------
# Step 11.1e deleted step 11c's cards (Player lean has PLAYER_LEAN_CSS). Kept: the page frame (.pp), the note and the
# link, the tags, the key (Week, Plan and Record use it) and the factor tiles (the build-up's FIXTURE AND FORM).

PLAYER_CSS = f"""
.pp {{ max-width: 760px; font-family: {BODY}; color: {TEXT}; }}
.pp .pnote {{ font-size: 13.5px; margin: 8px 0 0 0; line-height: 1.45; }}
.pp .pnote.muted {{ color: {MUTED}; }}
.pp a.plink {{ color: {TEXT}; text-decoration: underline; text-underline-offset: 3px; text-decoration-color: {SLATE}; }}
.ptag {{ font-family: {DISPLAY}; font-weight: 700; font-size: 12px; letter-spacing: 0.8px; padding: 2px 9px;
  border-radius: {R_PILL}; border: 1px solid {AMBER}; color: {AMBER}; text-transform: uppercase; }}
.ptag.in {{ background: {LIME}; border-color: {LIME}; color: {DARK_TEXT}; }}
.skey {{ display: flex; flex-wrap: wrap; gap: 4px 12px; font-size: 12px; color: {MUTED}; margin: 0 0 8px 0; }}
.skey span {{ display: inline-flex; align-items: center; gap: 5px; }}
.skey .k {{ display: inline-block; flex: none; }}
.skey .k.solid {{ width: 18px; height: 0; border-top: 2px solid {TEXT}; }}
.skey .k.dash {{ width: 18px; height: 0; border-top: 2px dashed {SLATE}; }}
.skey .k.dot {{ width: 18px; height: 0; border-top: 2px dotted {TEXT}; }}
.skey .k.xdot {{ width: 7px; height: 7px; border-radius: 50%; background: {TEXT}; }}
.skey .k.dia {{ width: 7px; height: 7px; background: {LIME}; transform: rotate(45deg); }}
.skey .k.rng {{ width: 5px; height: 14px; border-radius: 3px; background: {FAINT}; }}
.pfac {{ margin-top: 10px; }}
.pfac .tile {{ flex: 1 1 80px; min-width: 0; }}
"""

# ---------- step 11d: Week (app/week_render.py). Phone first: nothing scrolls sideways at 390 px ----------
# Step 11.1d deleted the old deadline card, the call, the swaps, the captain's tiles, the lineup rows and "After this
# week". Kept: last week's card (the pill opens it), the scale line's marks (the lean rows use them), R18's lines (Plan)
# and the fold-outs.

WEEK_CSS = f"""
.wkp .card {{ margin-bottom: 14px; }}
.wkp .pnote.small {{ font-size: 12px; margin: 4px 2px 18px 2px; }}
/* 2. Last week: the big number, then one scale line (average tick, forecast dot, your diamond). */
.wbig {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 10px; margin: 0 0 8px 0; }}
.wbig b {{ font-family: {DISPLAY}; font-weight: 700; font-size: 48px; line-height: 1; color: {TEXT}; }}
.wbig b.good {{ color: {GOOD}; }}
.wbig b.bad {{ color: {BAD}; }}
.wbig span {{ color: {MUTED}; font-size: 13.5px; }}
.sline, .lb {{ position: relative; height: 16px; }}
.sline::before, .lb::before {{ content: ""; position: absolute; left: 0; right: 0; top: 50%; border-top: 1px solid {TRACK}; }}
.sline {{ margin: 10px 4px 0 4px; }}
.sline i, .lb i {{ position: absolute; top: 50%; display: block; }}
.sline .av {{ width: 0; height: 16px; border-left: 2px solid {MUTED}; transform: translate(-1px, -50%); }}
.sline .xd, .lb .xd {{ width: 8px; height: 8px; border-radius: 50%; background: {TEXT}; transform: translate(-50%, -50%);
  z-index: 3; }}
.sline .sd, .lb .sd {{ width: 8px; height: 8px; background: {TEXT}; transform: translate(-50%, -50%) rotate(45deg); z-index: 4; }}
.sline .sd.h, .lb .sd.h {{ background: {LIME}; }}
.sline .ln, .lb .ln {{ height: 2px; transform: translateY(-50%); z-index: 2; }}
.sline .ln.up, .lb .ln.up {{ background: {LIME}; }}
.sline .ln.dn, .lb .ln.dn {{ background: {MAGENTA}; }}
.lb .rg {{ height: 6px; border-radius: 3px; background: {FAINT}; transform: translateY(-50%); z-index: 1; }}
.slbl {{ display: flex; justify-content: space-between; margin: 2px 4px 0 4px; font-size: 10.5px; color: {MUTED}; }}
.skey .k.avk {{ width: 0; height: 12px; border-left: 2px solid {MUTED}; }}
/* Step 11d's ".cap" rule also reached Plan's captain row and Players' captain line: kept for them only, unchanged. */
.lanes .lv.cap, .vc .cap {{ margin-top: 10px; }}
/* Risk R18's two lines (Plan's summary and message card; Week lean has its own, .wl-r18). */
.r18 {{ margin: 12px 0 0 0; padding-top: 8px; border-top: 1px solid {LINE}; }}
.r18 p {{ margin: 2px 0; font-size: 12.5px; color: {MUTED}; }}
/* 7. The fold-outs: HTML details, closed at first; the summary is a 44 px tap target. */
details.fold {{ background: {SURFACE}; border: 1px solid {LINE}; border-radius: {R_CARD}; padding: 0 16px; margin: 0 0 10px 0;
  --card-bg: {SURFACE}; }}
details.fold > summary {{ min-height: {TAP}; display: flex; align-items: center; cursor: pointer; font-family: {DISPLAY};
  font-weight: 700; font-size: 14px; letter-spacing: 1.5px; text-transform: uppercase; color: {TEXT}; }}
details.fold[open] > summary {{ border-bottom: 1px solid {LINE}; }}
details.fold .fbody {{ padding: 8px 0 14px 0; }}
details.fold .fbody .card {{ margin: 10px 0 0 0; padding: 0; border: 0; box-shadow: none; }}
"""

# ---------- step 11.1d: Week lean and The call: 10 runs (app/week_lean_render.py). Sizes from pictures 01, 02, 03, 14 --

WEEK_LEAN_CSS = f"""
.wl {{ max-width: 760px; }}
/* A link to a player's page: its tap area is 44 px high (padding), with no change to the line's height. */
.wl a.plink {{ padding: 12px 0; margin: -12px 0; }}
.wl-lbl {{ font-family: {DISPLAY}; font-weight: 600; font-size: 13px; letter-spacing: 1.8px; color: {MUTED}; margin: 0; }}
.wl-word {{ display: inline-flex; align-items: center; gap: 6px; font-size: 13px; font-weight: 600; white-space: nowrap; }}
.wl-word.good {{ color: {GOOD}; }}
.wl-word.look {{ color: {AMBER}; }}
.wl-word.bad {{ color: {BAD}; }}
.wl-word.muted {{ color: {MUTED}; }}
.wl-dot {{ width: 8px; height: 8px; border-radius: 50%; background: currentColor; display: inline-block; flex: none; }}
/* 1. The last week pill: a tap opens step 11d's card under it (an HTML details, no script). */
details.wl-pfold > summary {{ list-style: none; }}
details.wl-pfold > summary::-webkit-details-marker {{ display: none; }}
.wl-pill {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; min-height: {TAP};
  padding: 0 14px; border-radius: {R_PILL}; background: {INK}; border: 1px solid {FAINT}; color: {TEXT}; font-size: 13px;
  cursor: pointer; box-sizing: border-box; margin: 0; }}
.wl-pill .chev {{ color: {MUTED}; font-size: 16px; }}
details.wl-pfold[open] > summary .chev {{ transform: rotate(90deg); }}
.wl-pill strong.good {{ color: {GOOD}; }}
.wl-pill strong.bad {{ color: {BAD}; }}
.wl-pmsg {{ cursor: default; padding: 10px 14px; line-height: 1.4; }}
.wl-pbody {{ margin: 10px 0 0 0; }}
.wl-pbody .card {{ margin-bottom: 0; }}
/* 2. The call: the ring (an SVG image) with the gain in its centre, then the words. */
.wl-call {{ display: flex; gap: 16px; align-items: center; margin: 12px 0 0 0; }}
.wl-ring {{ position: relative; width: 128px; height: 128px; flex: none; }}
.wl-ring img {{ display: block; width: 128px; height: 128px; }}
.wl-centre {{ position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center;
  justify-content: center; }}
.wl-gain {{ font-family: {DISPLAY}; font-weight: 700; font-size: 36px; line-height: 1; color: {TEXT}; }}
.wl-gain.good {{ color: {GOOD}; }}
.wl-sub {{ font-size: 11px; color: {MUTED}; margin-top: 2px; }}
.wl-words {{ min-width: 0; }}
.wl-head {{ font-size: 21px; font-weight: 600; line-height: 1.25; margin: 4px 0 0 0; overflow-wrap: anywhere; }}
.wl-ahead {{ font-size: 13px; margin: 8px 0 0 0; }}
.wl-ahead strong.good {{ color: {GOOD}; }}
.wl-below {{ font-size: 13px; color: {MUTED}; margin: 4px 0 0 0; }}
.wl-note {{ font-size: 12.5px; margin: 10px 0 0 0; line-height: 1.4; }}
/* 3. The move cards: two side by side; a Wildcard, Free Hit or chip across both. */
.wl-cards {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; margin: 10px 0 0 0; }}
.wl-card {{ padding: 12px; border-radius: {R_GROUP}; background: {SURFACE}; border: 1px solid {LINE}; display: flex;
  flex-direction: column; gap: 6px; min-width: 0; }}
.wl-card.wide {{ grid-column: 1 / -1; }}
.wl-ctop {{ display: flex; justify-content: space-between; align-items: center; }}
.wl-buy, .wl-chip {{ font-size: 11px; font-weight: 700; color: {DARK_TEXT}; border-radius: 5px; padding: 2px 6px; }}
.wl-buy {{ background: {LIME}; }}
.wl-chip {{ background: {AMBER}; }}
.wl-cgain {{ font-family: {DISPLAY}; font-weight: 700; font-size: 20px; }}
.wl-cgain.good {{ color: {GOOD}; }}
.wl-cgain.bad {{ color: {BAD}; }}
.wl-who {{ display: flex; align-items: center; gap: 8px; min-width: 0; }}
.wl-ini {{ flex: none; width: 36px; height: 36px; border-radius: 50%; background: {SURFACE_2}; border: 1.5px solid {VIOLET_FILL};
  display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 700; color: {TEXT};
  box-sizing: border-box; }}
.wl-nm {{ min-width: 0; }}
.wl-name {{ display: block; font-size: 15px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.wl-pos {{ display: block; font-size: 11px; color: {MUTED}; }}
.wl-big {{ display: flex; align-items: baseline; gap: 6px; margin-top: 2px; }}
.wl-big b {{ font-family: {DISPLAY}; font-weight: 700; font-size: 30px; line-height: 1; }}
.wl-big span {{ font-size: 11px; color: {MUTED}; }}
.wl-for {{ font-size: 12px; color: {MUTED}; margin: 0; }}
.wl-for a.plink {{ color: {MUTED}; }}
.wl-line {{ font-size: 13px; line-height: 1.4; margin: 0; }}
/* 4. The three status rows (and the margin rows of The call: 10 runs). */
.wl-status {{ margin: 16px 0 0 0; }}
.wl-rows {{ margin-top: 6px; }}
.wl-srow {{ display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 10px; align-items: center; min-height: 46px;
  border-bottom: 1px solid {ROW_LINE}; padding: 4px 0; box-sizing: border-box; }}
.wl-stitle {{ display: block; font-size: 15px; font-weight: 600; }}
.wl-stitle .good {{ color: {GOOD}; }}
.wl-sline {{ display: block; font-size: 12px; color: {MUTED}; line-height: 1.35; overflow-wrap: anywhere; }}
/* 5. Your team: the head, the key, 11 rows on one scale (a range, the dot, the diamond, the line), one number each. */
.wl-thead {{ display: flex; justify-content: space-between; align-items: baseline; gap: 10px; margin: 20px 0 0 0; }}
.wl-tsub {{ font-size: 12px; color: {MUTED}; }}
.wl .wl-key {{ font-size: 11px; margin: 0 0 4px 0; }}
.wl .skey .k.rng {{ width: 22px; height: 6px; border-radius: {R_PILL}; }}
.wl .skey .k.xdot {{ width: 9px; height: 9px; }}
.wl .skey .k.dia {{ background: {TEXT}; }}
.wl-tr {{ display: grid; grid-template-columns: 104px minmax(0, 1fr) 38px; gap: 8px; align-items: center; min-height: {TAP};
  border-bottom: 1px solid {ROW_LINE}; }}
.wl-tn {{ min-width: 0; }}
.wl-tname {{ display: flex; align-items: center; gap: 5px; font-size: 14px; font-weight: 600; white-space: nowrap;
  min-width: 0; }}
.wl-tname a.plink {{ min-width: 0; overflow: hidden; text-overflow: ellipsis; }}
.wl-tag {{ flex: none; font-size: 10px; font-weight: 700; }}
.wl-tag.c {{ background: {TEXT}; color: {DARK_TEXT}; border-radius: 4px; padding: 0 4px; }}
.wl-tag.in {{ color: {GOOD}; }}
.wl-tag.fl {{ color: {AMBER}; }}
.wl-tnote {{ display: block; font-size: 11px; color: {MUTED}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.wl .lb {{ height: 12px; }}
.wl .lb::before {{ border-top: 2px solid {TRACK}; transform: translateY(-1px); }}
.wl .lb .xd, .wl .lb .sd {{ width: 10px; height: 10px; }}
.wl .lb .sd.h {{ background: {LIME}; }}  /* no glow: the one glow is the main card's (step 5.2's rule) */
.wl .lb .rg {{ border-radius: {R_PILL}; }}
.wl-tr > b {{ text-align: right; font-family: {DISPLAY}; font-weight: 700; font-size: 18px; font-variant-numeric: tabular-nums; }}
.wl-total {{ display: flex; justify-content: space-between; align-items: baseline; gap: 12px; padding: 10px 0 0 0; }}
.wl-total span {{ font-size: 13px; color: {MUTED}; }}
.wl-tval {{ font-family: {DISPLAY}; font-weight: 700; font-size: 24px; white-space: nowrap; }}
.wl-small {{ font-size: 12px; color: {MUTED}; margin: 6px 0 0 0; line-height: 1.4; }}
/* 6. Risk R18's two lines (under the Advanced metrics row, under WHY IT PASSED, in a message card). */
.wl-r18 {{ margin: 8px 0 0 0; font-size: 11px; line-height: 1.4; }}
.wl-r18 p {{ display: inline; margin: 0; font-size: 11px; color: {MUTED}; line-height: 1.4; }}
.wl-r18 p + p::before {{ content: " "; }}
.wl-r18.in {{ margin: 10px 0 0 0; }}
/* 7. The call: 10 runs (picture 14): the runs card, the margin rows, the split bar, the captain's ten tiles. */
.cr-runs {{ margin: 14px 0 0 0; }}
.cr-title {{ font-size: 13px; color: {MUTED}; margin: 0 0 6px 0; }}
.cr-top {{ display: flex; justify-content: space-between; align-items: baseline; gap: 10px; }}
.cr-n {{ font-family: {DISPLAY}; font-weight: 700; font-size: 40px; line-height: 1; margin: 0; }}
.cr-n.good {{ color: {GOOD}; }}
.cr-sub {{ font-size: 12px; color: {MUTED}; margin: 2px 0 0 0; }}
.cr-right {{ text-align: right; }}
.cr-avgn {{ font-family: {DISPLAY}; font-weight: 700; font-size: 28px; line-height: 1; margin: 0; }}
.cr-plot {{ position: relative; margin-top: 22px; }}
.cr-zero {{ position: absolute; left: 0; right: 0; border-top: 1px solid {FAINT}; display: block; }}
.cr-avg {{ position: absolute; left: 0; right: 0; border-top: 1.5px dashed {TEXT}; opacity: 0.55; display: block; z-index: 2; }}
.cr-avgl {{ position: absolute; left: 0; font-size: 10px; color: {MUTED}; }}
.cr-cols {{ position: relative; display: grid; grid-template-columns: repeat(10, minmax(0, 1fr)); height: 100%; }}
.cr-col {{ position: relative; height: 100%; }}
.cr-bar {{ position: absolute; left: 3px; right: 3px; border-radius: 4px; display: block; }}
.cr-bar.up {{ background: {GOOD}; }}
.cr-bar.dn {{ background: {BAD}; }}
.cr-val {{ position: absolute; left: 0; right: 0; text-align: center; font-size: 11px; font-weight: 700; }}
.cr-val.good {{ color: {GOOD}; }}
.cr-val.bad {{ color: {BAD}; }}
.cr-ends {{ display: flex; justify-content: space-between; font-size: 11px; color: {MUTED}; margin-top: 6px; }}
.cr-sent {{ font-size: 13px; line-height: 1.45; margin: 10px 0 0 0; }}
.cr-sec {{ margin: 18px 0 0 0; }}
.cr-sec .wl-rows {{ margin-top: 4px; }}
.cr-mrow {{ min-height: 52px; }}
.cr-sec .wl-r18, .cr-sec .wl-r18 p {{ font-size: 12px; }}
.cr-split {{ display: flex; height: 16px; border-radius: 6px; overflow: hidden; margin-top: 10px; }}
.cr-seg {{ display: block; height: 100%; border-right: 3px solid {INK}; box-sizing: border-box; }}
.cr-seg:last-child {{ border-right: 0; }}
.cr-seg.up, .cr-key.up {{ background: {GOOD}; }}
.cr-seg.dn, .cr-key.dn {{ background: {BAD}; }}
.cr-seg.rest, .cr-key.rest {{ background: {VIOLET}; }}
.cr-parts {{ margin-top: 8px; }}
.cr-prow {{ display: grid; grid-template-columns: 12px minmax(0, 1fr) auto; gap: 8px; align-items: center; min-height: 30px;
  font-size: 14px; }}
.cr-key {{ width: 10px; height: 10px; border-radius: 3px; display: block; }}
.cr-prow b {{ font-family: {DISPLAY}; font-weight: 700; font-size: 18px; }}
.cr-hot {{ font-size: 12px; color: {MUTED}; margin: 6px 0 0 0; line-height: 1.45; }}
.cr-chead {{ display: flex; justify-content: space-between; align-items: baseline; gap: 10px; margin-top: 6px; }}
.cr-cn {{ font-size: 15px; font-weight: 600; min-width: 0; }}
.cr-cn .muted {{ font-weight: 400; }}
.cr-tiles {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }}
.cr-t {{ width: 26px; height: 26px; border-radius: 7px; font-size: 12px; font-weight: 700; display: flex; align-items: center;
  justify-content: center; box-sizing: border-box; border: 1.5px solid {FAINT}; color: {MUTED}; }}
.cr-t.on {{ background: {TEXT}; border-color: {TEXT}; color: {DARK_TEXT}; }}
.cr-small {{ font-size: 12px; color: {MUTED}; margin: 6px 0 0 0; line-height: 1.45; }}
"""

# ---------- step 11.1e: Player (lean) and its three Advanced screens (app/player_lean_render.py) ----------
# Pictures 04, 15, 16 and 17 (docs/design/lean-electric/). Phone first: nothing scrolls sideways at 390 px, except the
# chips' own row. The page wraps its body in .pp.wl.pl, so step 11c's fonts and Week lean's rows and words apply.

PLOT_H = 96  # px: POINTS VS PREDICTION's plot (player_lean_render.PLOT)
PLAYER_SEARCH_KEY = "player_search"  # the search field's widget key: Streamlit gives its box the class st-key-player_search
PLAYER_LEAN_CSS = f"""
.pl .k {{ display: inline-block; flex: none; box-sizing: border-box; }}
.pl-lh {{ display: flex; justify-content: space-between; align-items: baseline; gap: 10px; }}
.pl-lr {{ font-family: {DISPLAY}; font-weight: 700; font-size: 18px; color: {TEXT}; }}
.pl-lr.sm {{ font-family: {BODY}; font-weight: 400; font-size: 12px; color: {MUTED}; }}
.pl-sec {{ margin: 16px 0 0 0; }}
.pl-small {{ font-size: 12px; color: {MUTED}; margin: 6px 0 0 0; line-height: 1.45; }}
.pl-sent {{ font-size: 13px; line-height: 1.45; margin: 8px 0 0 0; }}
.pl-src {{ font-size: 11.5px; color: {MUTED}; margin: 6px 0 0 0; line-height: 1.45; padding-left: 8px;
  border-left: 2px solid {SLATE}; }}
.pl-news {{ font-size: 13.5px; color: {AMBER}; margin: 12px 0 0 0; line-height: 1.4; }}
.pl .muted {{ color: {MUTED}; }}
.pl .good {{ color: {GOOD}; }}
.pl .bad {{ color: {BAD}; }}
/* 1. Search results and chips (in a nav box: each is a link that sets the address). */
.pl-hits {{ display: flex; flex-direction: column; margin: 0 0 6px 0; border-radius: {R_ROW}; background: {SURFACE};
  border: 1px solid {LINE}; overflow: hidden; }}
a.pl-hit {{ display: flex; flex-direction: column; justify-content: center; min-height: {TAP}; padding: 4px 14px;
  border-bottom: 1px solid {ROW_LINE}; color: {TEXT}; box-sizing: border-box; }}
a.pl-hit:last-child {{ border-bottom: 0; }}
.pl-hn {{ font-size: 14px; font-weight: 600; }}
.pl-hl {{ font-size: 11.5px; color: {MUTED}; }}
.pl-none {{ font-size: 12.5px; color: {MUTED}; margin: 0 0 6px 2px; line-height: 1.4; }}
.pl-chips {{ display: flex; gap: 6px; overflow-x: auto; padding-bottom: 2px; scrollbar-width: none; }}
a.pl-chip {{ flex: none; display: flex; align-items: center; min-height: {TAP}; color: {TEXT}; }}
a.pl-chip span {{ display: flex; align-items: center; height: 36px; padding: 0 12px; border-radius: {R_PILL};
  border: 1px solid {LINE}; font-size: 13px; font-weight: 600; white-space: nowrap; box-sizing: border-box; }}
a.pl-chip.on span {{ background: {VIOLET_FILL}; border-color: {VIOLET_FILL}; color: {TEXT}; }}
/* 2. The player card (Surface hero). */
.pl-card {{ margin: 6px 0 0 0; }}
.pl-who {{ display: flex; align-items: center; gap: 12px; min-width: 0; }}
.pl-ini {{ flex: none; width: 52px; height: 52px; border-radius: 50%; background: {SURFACE_2};
  border: 1.5px solid {VIOLET_FILL}; display: flex; align-items: center; justify-content: center; font-size: 18px;
  font-weight: 700; color: {TEXT}; box-sizing: border-box; }}
.pl-nm {{ min-width: 0; }}
.pl .pl-name {{ font-family: {DISPLAY} !important; font-weight: 700 !important; font-size: 28px; line-height: 1;
  margin: 0; padding: 0; color: {TEXT}; overflow-wrap: anywhere; }}
.pl-line {{ font-size: 12px; color: {MUTED}; margin: 3px 0 0 0; line-height: 1.35; }}
.pl-tags {{ display: flex; flex-wrap: wrap; gap: 6px; margin: 10px 0 0 0; }}
.pl-flag {{ font-size: 12px; font-weight: 700; padding: 2px 9px; border-radius: {R_PILL}; background: {AMBER_BOX};
  border: 1px solid {AMBER}; color: {AMBER}; }}
.pl-xp {{ display: flex; align-items: baseline; gap: 8px; margin: 14px 0 0 0; flex-wrap: wrap; }}
.pl-xp b {{ font-family: {DISPLAY}; font-weight: 700; font-size: 52px; line-height: 0.9; }}
.pl-xp span {{ font-size: 13px; color: {MUTED}; }}
.pl-conf {{ margin: 10px 0 0 0; padding: 6px 10px; border-left: 3px solid {SLATE}; font-size: 12.5px; line-height: 1.4;
  color: {TEXT}; }}
/* The range bars: a Track line, the range (Faint), the white dot at expected. */
.pl-range, .pl-fmc {{ position: relative; height: 30px; margin: 10px 0 0 0; }}
.pl-range.short {{ height: 14px; }}
.pl-track {{ position: absolute; left: 0; right: 0; top: 5px; height: 2px; background: {TRACK}; }}
.pl-rng {{ position: absolute; top: 2px; height: 8px; border-radius: {R_PILL}; background: {FAINT}; }}
.pl-xd {{ position: absolute; top: 1px; width: 10px; height: 10px; margin-left: -5px; border-radius: 50%;
  background: {TEXT}; }}
.pl-rl {{ position: absolute; top: 16px; transform: translateX(-50%); font-size: 11px; color: {MUTED}; white-space: nowrap; }}
.pl-rline {{ font-size: 11px; color: {MUTED}; margin: 2px 0 0 0; }}
/* 3. NEXT 6: six heat cells. */
.pl-heat {{ display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 5px; margin: 6px 0 0 0; }}
.pl-h {{ display: flex; flex-direction: column; align-items: center; gap: 3px; min-width: 0; }}
.pl-hg, .pl-ho {{ font-size: 10px; color: {MUTED}; white-space: nowrap; }}
.pl-ho {{ display: flex; flex-direction: column; align-items: center; line-height: 1.25; }}
.pl-hc {{ position: relative; width: 100%; height: 34px; border-radius: 8px; display: flex; align-items: center;
  justify-content: center; font-family: {DISPLAY}; font-weight: 700; font-size: 17px; }}
.pl-hc i {{ position: absolute; top: 1px; right: 4px; font-style: normal; font-family: {BODY}; font-size: 9px;
  font-weight: 600; }}
.pl-hc.blank {{ background: transparent; border: 1.5px dashed {FAINT}; color: {MUTED}; box-sizing: border-box; }}
/* 4. POINTS VS PREDICTION: one column per gameweek on one 0-15 scale. */
.pl-key {{ display: flex; flex-wrap: wrap; gap: 4px 12px; font-size: 11px; color: {MUTED}; margin: 6px 0; }}
.pl-key span {{ display: inline-flex; align-items: center; gap: 5px; }}
.pl-key .k.pd {{ width: 9px; height: 9px; border-radius: 50%; background: {TEXT}; }}
.pl-key .k.sd {{ width: 7px; height: 7px; transform: rotate(45deg); background: {TEXT}; }}
.pl-key .k.up, .pl-key .k.dn {{ width: 14px; height: 2px; }}
.pl-key .k.up {{ background: {GOOD}; }}
.pl-key .k.dn {{ background: {BAD}; }}
.pl-cols {{ display: grid; gap: 2px; }}
.pl-col {{ display: flex; flex-direction: column; align-items: center; gap: 3px; min-width: 0; }}
.pl-plot {{ position: relative; width: 100%; height: {PLOT_H}px; border-bottom: 1px solid {LINE}; }}
.pl-plot i {{ position: absolute; left: 50%; display: block; }}
.pl-ln {{ width: 2px; margin-left: -1px; }}
.pl-ln.up {{ background: {GOOD}; }}
.pl-ln.dn {{ background: {BAD}; }}
.pl-pd {{ width: 9px; height: 9px; margin: -4.5px 0 0 -4.5px; border-radius: 50%; background: {TEXT}; z-index: 2; }}
.pl-sd {{ width: 9px; height: 9px; margin: -4.5px 0 0 -4.5px; transform: rotate(45deg); background: {TEXT}; z-index: 3; }}
.pl-sd.h {{ background: {GOOD}; }}  /* no glow: the one glow is the main card's (step 5.2's rule) */
.pl-x2 {{ position: absolute; top: -2px; left: 0; right: 0; text-align: center; font-size: 9px; color: {MUTED};
  font-weight: 600; }}
.pl-sc {{ font-family: {DISPLAY}; font-weight: 700; font-size: 15px; line-height: 1.1; }}
.pl-gw {{ font-size: 9px; color: {MUTED}; white-space: nowrap; line-height: 1.2; min-height: 11px; }}
.pl-cols.dense {{ gap: 1px; }}
.pl-cols.dense .pl-pd, .pl-cols.dense .pl-sd {{ width: 7px; height: 7px; margin: -3.5px 0 0 -3.5px; }}
.pl-tot {{ display: flex; justify-content: space-between; align-items: baseline; gap: 10px; margin: 8px 0 0 0;
  font-size: 13px; }}
.pl-tot b {{ font-family: {DISPLAY}; font-weight: 700; font-size: 22px; }}
/* The Advanced screens' cards: "Haaland GW14 at BRE" at the left, a number at the right. */
.pl-ch {{ display: flex; justify-content: space-between; align-items: baseline; gap: 10px; }}
.pl-cn {{ font-size: 15px; font-weight: 600; min-width: 0; overflow-wrap: anywhere; }}
.pl-cn .muted {{ font-weight: 400; }}
.pl-cx {{ font-family: {DISPLAY}; font-weight: 700; font-size: 22px; white-space: nowrap; }}
.pl-cx span {{ font-family: {BODY}; font-weight: 400; font-size: 11px; color: {MUTED}; }}
.pl-cbig {{ font-family: {DISPLAY}; font-weight: 700; font-size: 30px; line-height: 1; }}
.pl .card.pl-card {{ margin-bottom: 0; border-radius: {R_GROUP}; }}
/* 20 matches like this one (picture 15): 20 tiles, the counts, floor, middle and ceiling, this season's tiles. */
.pl-tiles {{ display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 7px; margin: 14px 0 0 0; }}
.pl-t {{ display: block; width: 100%; aspect-ratio: 1; border-radius: 8px; box-sizing: border-box; }}
.pl-t.no, .pl .k.no {{ border: 1.5px dashed {FAINT}; }}
.pl-t.gr, .pl .k.gr {{ background: {FAINT}; }}
.pl-t.hl, .pl .k.hl {{ background: {GOOD}; }}
.pl-cnt {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; margin: 14px 0 0 0; }}
.pl-cnt b {{ display: block; font-family: {DISPLAY}; font-weight: 700; font-size: 26px; line-height: 1; }}
.pl-cnt span {{ display: flex; align-items: center; gap: 5px; font-size: 11px; color: {MUTED}; margin-top: 3px; }}
.pl-cnt .k, .pl-keys .k, .pl-ml .k {{ width: 9px; height: 9px; border-radius: 3px; }}
.pl-fmc {{ height: 64px; margin-top: 12px; }}
.pl-fmc.short {{ height: 34px; }}
.pl-fmc .pl-track {{ top: 20px; }}
.pl-fmc .pl-rng {{ top: 16px; height: 10px; }}
.pl-fmc .pl-xd {{ top: 15px; width: 12px; height: 12px; margin-left: -6px; }}
.pl-tick {{ position: absolute; top: 12px; width: 2px; height: 18px; margin-left: -1px; background: {MUTED}; }}
.pl-xv {{ position: absolute; top: -4px; transform: translateX(-50%); font-size: 11px; font-weight: 600;
  white-space: nowrap; }}
.pl-fl {{ position: absolute; top: 36px; transform: translateX(-50%); text-align: center; font-size: 11px; color: {MUTED};
  line-height: 1.2; }}
.pl-fl strong, .pl-fmc3 strong {{ color: {TEXT}; }}
.pl-fmc3 {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); font-size: 11px; color: {MUTED};
  line-height: 1.2; text-align: center; }}
.pl-stiles {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(20px, 1fr)); gap: 4px; margin: 10px 0 0 0; }}
.pl-stiles > div {{ display: flex; flex-direction: column; align-items: center; gap: 3px; }}
/* How the points build up (picture 16): the waterfall with the season column, IN ONE LINE. */
.pl-wf {{ margin: 14px 0 6px 0; }}
.pl-wr {{ display: grid; grid-template-columns: 96px minmax(0, 1fr) 58px; gap: 8px; align-items: center; height: 34px;
  border-bottom: 1px solid {ROW_LINE}; }}
.pl-wr.pl-wh {{ height: auto; border: 0; padding-bottom: 4px; font-size: 10px; color: {MUTED}; }}
.pl-wt {{ position: relative; height: 12px; display: block; }}
.pl-wt span {{ position: absolute; transform: translateX(-50%); }}
.pl-wt span:first-child {{ transform: none; }}
.pl-wt span:last-child {{ transform: translateX(-100%); }}
.pl-wl {{ font-size: 13px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.pl-wa {{ position: relative; height: 16px; display: block; }}
.pl-g {{ position: absolute; top: 0; bottom: 0; border-left: 1px dashed {TRACK}; }}
.pl-wb {{ position: absolute; top: 2px; height: 12px; border-radius: 4px; }}
.pl-wb.playing, .pl-seg.playing, .pl .k.playing {{ background: {FAINT}; }}
.pl-wb.attack, .pl-seg.attack, .pl .k.attack {{ background: {GOOD}; }}
.pl-wb.defence, .pl-seg.defence, .pl .k.defence {{ background: {VIOLET}; }}
.pl-wb.bonus, .pl-seg.bonus, .pl .k.bonus {{ background: {TEXT}; }}
.pl-wb.lost {{ background: {BAD}; }}
.pl-wb.t {{ top: 1px; height: 14px; background: {TEXT}; }}
.pl-wv {{ position: absolute; top: 0; line-height: 16px; font-size: 12px; font-weight: 600; white-space: nowrap; }}
.pl-bs {{ text-align: right; font-size: 13px; font-weight: 600; white-space: nowrap; }}
.pl-bs.tot {{ font-size: 14px; font-weight: 700; }}
.pl-ar {{ font-size: 9px; }}
.pl-wr.tot {{ height: 40px; border-bottom: 0; }}
.pl-wr.tot .pl-wl {{ font-size: 14px; font-weight: 700; }}
.pl-wtv {{ position: absolute; top: -3px; line-height: 22px; font-family: {DISPLAY}; font-weight: 700; font-size: 20px;
  white-space: nowrap; }}
.pl-wtv.in {{ color: {DARK_TEXT}; }}
.pl-ol {{ display: flex; justify-content: space-between; align-items: baseline; gap: 10px; font-size: 13px;
  margin: 12px 0 0 0; }}
.pl-ol b {{ font-family: {DISPLAY}; font-weight: 700; font-size: 18px; }}
.pl-gl {{ font-size: 11px; color: {MUTED}; }}
.pl-split {{ display: flex; height: 14px; margin: 5px 0 0 0; border-radius: 6px; overflow: hidden; background: {TRACK}; }}
.pl-seg {{ display: block; height: 100%; }}
.pl-keys {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 6px; margin: 12px 0 0 0; }}
.pl-kk {{ display: flex; align-items: center; gap: 5px; margin-bottom: 3px; font-size: 11px; color: {MUTED}; }}
.pl-kv {{ font-size: 13px; color: {TEXT}; white-space: nowrap; }}
/* Minutes (picture 17): the chance of 60+ large, four bucket rows, this season's bars. */
.pl-mc {{ display: flex; flex-direction: column; align-items: flex-end; text-align: right; gap: 2px; }}
.pl-mc b {{ font-family: {DISPLAY}; font-weight: 700; font-size: 30px; line-height: 1; }}
.pl-mc > span:not(.wl-word) {{ font-size: 11px; color: {MUTED}; }}
.pl-mt {{ margin: 12px 0 0 0; }}
.pl-mr {{ display: grid; grid-template-columns: 92px minmax(0, 1fr) 64px; gap: 8px; align-items: center; height: 38px;
  border-bottom: 1px solid {ROW_LINE}; }}
.pl-mr.pl-mh {{ height: auto; border: 0; padding-bottom: 4px; font-size: 10px; color: {MUTED}; }}
.pl-mr.pl-mh span:last-child, .pl-mp {{ text-align: right; }}
.pl-ml {{ display: flex; align-items: center; gap: 7px; font-size: 13px; white-space: nowrap; }}
.pl-ml .k {{ width: 10px; height: 10px; }}
.pl-mb {{ position: relative; height: 16px; display: block; }}
.pl-mbar {{ position: absolute; top: 2px; left: 0; height: 12px; border-radius: 4px; box-sizing: border-box; }}
.pl-mbar.f90, .pl-mn.f90, .pl .k.f90 {{ background: {GOOD}; }}
.pl-mbar.f60, .pl-mn.f60, .pl .k.f60 {{ background: {VIOLET}; }}
.pl-mbar.u60, .pl-mn.u60, .pl .k.u60 {{ background: {FAINT}; }}
.pl-mbar.no, .pl-mn.no, .pl .k.no {{ border: 1.5px dashed {FAINT}; }}
.pl-mv {{ position: absolute; top: 0; line-height: 16px; font-size: 12px; font-weight: 600; white-space: nowrap; }}
.pl-mp {{ font-size: 13px; font-weight: 600; }}
.pl-msum {{ display: flex; justify-content: space-between; align-items: baseline; margin: 10px 0 0 0; }}
.pl-msum span {{ font-size: 13px; color: {MUTED}; }}
.pl-msum b {{ font-family: {DISPLAY}; font-weight: 700; font-size: 20px; }}
.pl-mins {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(14px, 1fr)); gap: 4px; margin: 10px 0 0 0;
  align-items: end; }}
.pl-mins > div {{ display: flex; flex-direction: column; align-items: center; gap: 3px; min-width: 0; }}
.pl-mbox {{ position: relative; width: 100%; height: 64px; }}
.pl-mn {{ position: absolute; left: 0; right: 0; bottom: 0; border-radius: 4px; box-sizing: border-box; }}
.pl-mn.no {{ height: 6px; }}
.pl-mcount {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 6px; margin: 10px 0 0 0; font-size: 11px;
  color: {MUTED}; }}
.pl-mcount b {{ display: block; font-family: {DISPLAY}; font-weight: 700; font-size: 20px; color: {TEXT}; }}
"""
PLAYERS_SEARCH_KEY = "search"  # step 11.1f: Players' search field (step 11e's key) gets the same look and 44 px
PLAYER_SEARCH_CSS = f"""
.st-key-{PLAYER_SEARCH_KEY} [data-baseweb="input"], .st-key-{PLAYERS_SEARCH_KEY} [data-baseweb="input"] {{
  border-radius: {R_ROW}; background: {SURFACE}; border-color: {LINE}; }}
.st-key-{PLAYER_SEARCH_KEY} input, .st-key-{PLAYERS_SEARCH_KEY} input {{ min-height: {TAP}; font-size: 14px; }}
"""

# ---------- step 11f: Plan (app/plan_render.py). Phone first: each lane column is 37 px or more at 390 px ----------

LANE_MIN = 37  # px: the narrowest a gameweek column may be at 390 px (the step file)
LANE_NAME = 56  # px: the narrowest the place's name column may be
LANE_GAP = 2  # px between columns
LANE_PAD = 10  # px: the lanes card's side padding (a plain card has 16)
LANE_COLUMNS = 7  # the played column and 6 gameweeks: plan_view.WEEKS + 1
PLAN_KEY = "plan_team"  # the switch's widget key: Streamlit gives its box the class st-key-plan_team
PLAN_CSS = f"""
/* 1. The summary: the gain large, "ahead in N of 10 runs", the 10 runs as bars from 0 (lime ahead, magenta behind). */
.plp .pnote.ahead {{ margin: 0 0 6px 0; font-size: 14px; }}
.rstrip {{ position: relative; display: grid; grid-template-columns: repeat(10, minmax(0, 1fr)); gap: 4px; height: 64px;
  margin: 4px 0 0 0; }}
.rstrip .rc {{ position: relative; }}
.rstrip .rc i {{ position: absolute; left: 0; right: 0; display: block; border-radius: 2px; }}
.rstrip .rc i.up, .skey .k.rk.up {{ background: {LIME}; }}
.rstrip .rc i.dn, .skey .k.rk.dn {{ background: {MAGENTA}; }}
.rstrip .rz {{ position: absolute; left: -2px; right: -2px; border-top: 1px solid {MUTED}; display: block; z-index: 1; }}
.rstrip .ra {{ position: absolute; left: -2px; right: -2px; border-top: 1.5px dashed {TEXT}; display: block; z-index: 2; }}
.plp .pnote.rsc {{ font-size: 11px; margin: 4px 0 0 0; }}
.skey .k.rk {{ width: 8px; height: 12px; border-radius: 2px; }}
.skey .k.avg {{ width: 18px; height: 0; border-top: 1.5px dashed {TEXT}; }}
/* 2. The lanes: one grid per row, the same columns in every row, so nothing scrolls sideways. */
.card.lanes-card {{ padding-left: {LANE_PAD}px; padding-right: {LANE_PAD}px; }}
.card.lanes-card > h3, .card.lanes-card > .note, .card.lanes-card > .pnote, .card.lanes-card > .skey {{
  padding-left: 4px; padding-right: 4px; }}
.lanes {{ font-family: {BODY}; font-variant-numeric: tabular-nums; margin: 4px 0 6px 0; }}
.lanes .lrw {{ display: grid; gap: {LANE_GAP}px; align-items: stretch; margin: 0 0 {LANE_GAP}px 0;
  grid-template-columns: minmax({LANE_NAME}px, 1.6fr) repeat(var(--n), minmax({LANE_MIN}px, 1fr)); }}
.lanes .lnm {{ min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 12px;
  line-height: 28px; padding: 0 2px; color: {TEXT}; }}
.lanes .lnm.hid {{ color: {MUTED}; }}
.lanes .lgp {{ font-family: {DISPLAY}; font-weight: 700; font-size: 12px; letter-spacing: 1.5px; color: {MUTED};
  margin: 8px 0 3px 2px; }}
.lanes .lh {{ min-width: 0; text-align: center; font-family: {DISPLAY}; font-weight: 700; font-size: 12.5px;
  line-height: 1.15; color: {MUTED}; border-radius: {R_CELL}; padding: 3px 0; border: 1.5px dashed {FAINT}; }}
.lanes .lh span {{ display: block; font-family: {BODY}; font-weight: 500; font-size: 9.5px; }}
.lanes .lh.fx {{ border: 1.5px solid {SLATE}; color: {TEXT}; }}
.lanes .lh.pl {{ border: 0; }}
.lanes .lc {{ min-width: 0; text-align: center; border-radius: {R_CELL}; font-family: {DISPLAY}; font-weight: 700;
  font-size: 13px; line-height: 28px; letter-spacing: 0.3px; overflow: hidden; white-space: nowrap; }}
.lanes .lc.stay {{ background: {SURFACE_2}; color: {TEXT}; }}
.lanes .lc.stay.hid {{ color: {MUTED}; }}
.lanes .lc.arrive {{ background: {LIME}; color: {DARK_TEXT}; }}
.lanes .lc.after {{ background: {LIME_DIM}; color: {LIME_DIM_TEXT}; }}
/* The played column: outlined; a lime edge at 6+; dashed and Muted when he did not count (the bench). */
.lanes .lc.pl {{ background: transparent; color: {TEXT}; border: 1.5px solid {MUTED}; line-height: 25px;
  font-family: {BODY}; font-weight: 600; font-size: 12px; }}
.lanes .lc.pl.h {{ border-color: {LIME}; }}
.lanes .lc.pl.b {{ border-style: dashed; color: {MUTED}; }}
.lanes .lc.pl.b.h {{ border-color: {LIME}; }}
.skey .k.lk {{ width: 14px; height: 12px; border-radius: 3px; box-sizing: border-box; }}
.skey .k.lk.arrive {{ background: {LIME}; }}
.skey .k.lk.after {{ background: {LIME_DIM}; border: 1px solid {LIME}; }}
.skey .k.lk.stay {{ background: {SURFACE_2}; border: 1px solid {FAINT}; }}
.skey .k.lk.pl {{ border: 1.5px solid {MUTED}; }}
/* 3. The rows under the lanes: Captain (codes), Moves, Free, Hit in magenta, the Chip tag. */
.lanes .lrw.lun {{ margin: 0; border-top: 1px solid {ROW_LINE}; }}
.lanes .lrw.lun.first {{ margin-top: 8px; border-top: 1px solid {LINE}; }}
.lanes .lnm.lul {{ color: {MUTED}; font-size: 11.5px; }}
.lanes .lv {{ min-width: 0; text-align: center; font-size: 12px; line-height: 28px; color: {TEXT}; white-space: nowrap;
  overflow: hidden; }}
.lanes .lv.cap {{ font-family: {DISPLAY}; font-weight: 700; font-size: 13px; }}
.lanes .lv .hit {{ color: {BAD}; font-weight: 600; }}
.lanes .lv .chip {{ display: inline-block; background: {AMBER}; color: {DARK_TEXT}; font-family: {DISPLAY}; font-weight: 700;
  font-size: 11px; line-height: 16px; padding: 0 5px; border-radius: {R_PILL}; letter-spacing: 0.4px; }}
.plp .psmall {{ margin: 0 2px 18px 2px; }}
.plp .psmall .pnote.small {{ margin: 4px 0 0 0; }}
"""

# Step 11f: Plan's switch (Your team · Model team): one row, 44 px (decision 1).
PLAN_SWITCH_CSS = f"""
.st-key-{PLAN_KEY} [data-testid="stButtonGroup"], .st-key-{PLAN_KEY} [role="radiogroup"] {{ width: 100%;
  max-width: none; flex-wrap: nowrap; }}
.st-key-{PLAN_KEY} button[role="radio"] {{ flex: 1 1 0; min-width: 0; min-height: {TAP}; padding: 0 4px;
  background: {SURFACE}; border-color: {LINE}; color: {MUTED}; }}
.st-key-{PLAN_KEY} button[role="radio"] p {{ font-family: {BODY}; font-weight: 600; font-size: 14px; color: inherit;
  white-space: nowrap; }}
"""

# ---------- step 11.1g: Plan (lean) and the Advanced screen Squad lanes (app/plan_lean_render.py) ----------
# Pictures 06, 21 and 22 (docs/design/lean-electric/). Plan: the ring (Week lean's), one row per gameweek, a line.
# Squad lanes: the weeks scroll sideways inside their own box; the page stays 390 px wide. A week column is 86 px
# (plan_lean.COLUMN, 64 px or more: the step file); the left column 66 px (plan_lean.LEFT).
SL_COLUMN = 86  # px: one week's column (plan_lean.COLUMN)
SL_LEFT = 66  # px: the left column, "GW13 proj · pts" (plan_lean.LEFT)
SL_WIDE = 700  # px: a screen this wide shows all six weeks, so the swipe hint and the fade go
PLAN_LEAN_CSS = f"""
/* Plan: 1. the ring. Week lean's ring and words (.wl-call), with two lines of words. */
.pn-top {{ font-size: 12px; color: {MUTED}; margin: 0 0 8px 0; line-height: 1.4; }}
.pn .pn-hero {{ margin: 4px 0 0 0; }}
.pn-head {{ font-size: 19px; font-weight: 600; line-height: 1.25; margin: 4px 0 0 0; }}
.pn-head span {{ display: block; }}
.pn-note {{ font-size: 12.5px; color: {MUTED}; margin: 10px 0 0 0; line-height: 1.4; }}
/* Plan: 2. one row per gameweek; the fixed week a box with a Violet edge. */
.pn-rows {{ display: flex; flex-direction: column; gap: 4px; margin: 14px 0 0 0; }}
.pn-row {{ display: grid; grid-template-columns: 52px minmax(0, 1fr) {TAP}; gap: 8px; align-items: center; min-height: 58px;
  padding: 0 10px; border-radius: {R_ROW}; border-bottom: 1px solid {ROW_LINE}; box-sizing: border-box; }}
.pn-row.fx {{ border: 1.5px solid {VIOLET}; background: {SURFACE}; }}
.pn-gw b {{ display: block; font-family: {DISPLAY}; font-weight: 700; font-size: 18px; line-height: 1.1; }}
.pn-gw span {{ display: block; font-size: 10px; color: {MUTED}; white-space: nowrap; }}
.pn-mv {{ display: flex; flex-wrap: wrap; align-items: center; gap: 4px; min-width: 0; }}
.pn-mc {{ font-size: 12px; font-weight: 600; padding: 4px 7px; border-radius: 7px; background: {SURFACE_2}; white-space: nowrap; }}
.pn-mc .o, .pn-mc .ar {{ color: {MUTED}; }}
.pn-mc .ar {{ margin: 0 4px; font-weight: 400; }}
.pn-mc .i {{ color: {TEXT}; }}
.pn-mc .i.fx {{ color: {VIOLET}; }}
.pn-none {{ font-size: 12px; color: {MUTED}; }}
.pn-hit {{ font-size: 12px; font-weight: 600; color: {BAD}; }}
.pn-tag, .sl-chip {{ display: inline-block; background: {AMBER}; color: {DARK_TEXT}; font-family: {DISPLAY}; font-weight: 700;
  font-size: 11px; line-height: 16px; padding: 0 5px; border-radius: {R_PILL}; letter-spacing: 0.4px; }}
.pn-cap {{ display: flex; flex-direction: column; align-items: flex-end; text-align: right; }}
.pn-c {{ font-size: 10px; font-weight: 700; background: {TEXT}; color: {DARK_TEXT}; border-radius: 4px; padding: 0 4px;
  line-height: 14px; }}
.pn-cap b {{ font-size: 12px; font-weight: 600; margin-top: 2px; }}
.pn-fixed {{ font-size: 12px; color: {MUTED}; margin: 8px 0 0 0; line-height: 1.4; }}
/* The lanes screen: the four tiles and the runs' fold-out. */
.sl-tiles {{ display: flex; gap: 6px; margin: 10px 0 0 0; }}
.sl-tile {{ flex: 1 1 0; min-width: 0; padding: 8px 10px; border-radius: {R_ROW}; background: {SURFACE};
  border: 1px solid {LINE}; }}
.sl-tile b {{ display: block; font-family: {DISPLAY}; font-weight: 700; font-size: 22px; line-height: 1; color: {TEXT}; }}
.sl-tile b.good {{ color: {GOOD}; }}
.sl-tile span {{ display: block; font-size: 11px; color: {MUTED}; margin-top: 3px; white-space: nowrap; overflow: hidden;
  text-overflow: ellipsis; }}
.pn details.sl-runs {{ margin: 10px 0 0 0; }}
/* The lanes card: 8 px wider than the page's padding on each side (picture 21). */
.sl-card {{ margin: 12px -8px 0 -8px; padding: 10px 0 12px 10px; border-radius: {R_CARD}; background: {SURFACE};
  border: 1px solid {LINE}; overflow: hidden; font-variant-numeric: tabular-nums; }}
.sl-hint {{ display: flex; justify-content: flex-end; padding: 0 12px 4px 0; margin: 0; font-size: 11px; color: {MUTED}; }}
.sl-hint span {{ color: {VIOLET}; margin-left: 4px; }}
.sl-grid {{ display: grid; grid-template-columns: {SL_LEFT}px minmax(0, 1fr); gap: 6px; }}
.sl-grid.nol {{ grid-template-columns: 40px minmax(0, 1fr); }}
.sl-lh {{ height: 30px; display: flex; flex-direction: column; justify-content: flex-end; align-items: center; font-size: 9px;
  line-height: 1.15; color: {MUTED}; text-align: center; }}
.sl-gl {{ height: 24px; display: flex; align-items: flex-end; font-size: 10px; letter-spacing: 1.2px; color: {MUTED};
  padding: 0 0 3px 2px; box-sizing: border-box; }}
.sl-lp {{ height: 34px; display: grid; grid-template-columns: 24px 8px 28px; gap: 3px; align-items: center;
  align-content: center; }}
.sl-lp .p {{ font-size: 12px; color: {MUTED}; text-align: right; white-space: nowrap; }}
.sl-lp .a {{ font-size: 8px; line-height: 1; text-align: center; }}
.sl-lp .a.up {{ color: {GOOD}; }}
.sl-lp .a.dn {{ color: {BAD}; }}
.sl-bx {{ height: 24px; box-sizing: border-box; border-radius: {R_CELL}; border: 1.5px solid {FAINT}; color: {TEXT};
  font-size: 12px; font-weight: 600; display: flex; align-items: center; justify-content: center; }}
.sl-bx.h {{ border-color: {LIME}; color: {LIME}; font-weight: 700; }}
.sl-bx.b {{ border-style: dashed; color: {MUTED}; font-weight: 400; }}
.sl-bx.b.h {{ color: {LIME}; }}
.sl-fl {{ height: {TAP}; margin-top: 10px; padding-top: 10px; border-top: 1px solid {LINE}; box-sizing: content-box;
  font-size: 9px; line-height: 1.15; color: {MUTED}; text-align: center; }}
/* The weeks: their own sideways box (a tab stop), with snap points on the week headers. */
.sl-wrap {{ position: relative; min-width: 0; }}
.sl-scroll {{ overflow-x: auto; overflow-y: hidden; scroll-snap-type: x mandatory; -webkit-overflow-scrolling: touch;
  scrollbar-width: none; padding-right: 12px; }}
.sl-scroll::-webkit-scrollbar {{ display: none; }}
.sl-scroll:focus-visible {{ outline: 2px solid {VIOLET}; outline-offset: -2px; border-radius: {R_CELL}; }}
.sl-in {{ position: relative; width: max(100%, calc(var(--n) * {SL_COLUMN}px)); }}
.sl-tint {{ position: absolute; top: 0; bottom: 0; left: 0; width: calc(100% / var(--n)); background: {alpha(VIOLET, 0.1)};
  border-radius: 8px; }}
.sl-heads, .sl-free {{ position: relative; display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); }}
.sl-heads {{ height: 30px; align-items: end; }}
.sl-h {{ scroll-snap-align: start; text-align: center; font-size: 12px; font-weight: 500; color: {MUTED}; padding: 5px 0;
  margin: 0 2px; border-radius: {R_CELL}; border: 1px dashed {LINE}; white-space: nowrap; }}
.sl-h.fx {{ background: {VIOLET_FILL}; border-color: {VIOLET_FILL}; color: {TEXT}; font-weight: 700; }}
.sl-gap {{ height: 24px; }}
.sl-lane {{ position: relative; height: 34px; }}
/* A bar: one player's stay. His name sticks to the box's left edge while the weeks move. */
.sl-bar {{ position: absolute; top: 3px; bottom: 3px; border-radius: 7px; font-size: 12px; font-weight: 500; display: flex;
  align-items: center; padding: 0 8px; box-sizing: border-box; white-space: nowrap; overflow: clip; color: {TEXT};
  background: {SURFACE_2}; }}
.sl-bar.ends {{ background: linear-gradient(90deg, {SURFACE_2} 55%, {alpha(SURFACE_2, 0)} 100%); }}
.sl-bar.hid {{ color: {MUTED}; }}
.sl-bar.now {{ background: {LIME}; color: {DARK_TEXT}; font-weight: 700; }}
.sl-bar.now.ends {{ background: linear-gradient(90deg, {LIME} calc(100% - 24px), {alpha(LIME, 0)} 100%); }}
.sl-bar.planned {{ background: {LIME_DIM}; color: {LIME_DIM_TEXT}; font-weight: 700; border-left: 3px solid {LIME}; }}
.sl-bar.planned.ends {{ background: linear-gradient(90deg, {LIME_DIM} 55%, {alpha(LIME_DIM, 0)} 100%); }}
.sl-bar.c {{ padding-bottom: 7px; }}
.sl-nm {{ position: sticky; left: 8px; min-width: 0; overflow: hidden; text-overflow: ellipsis; }}
.sl-nm .for {{ font-weight: 500; opacity: 0.75; }}
.sl-cap {{ position: absolute; bottom: 2px; height: 4px; border-radius: 2px; background: {VIOLET};
  outline: 1px solid {INK}; display: block; }}  /* an Ink ring, so the line shows on a lime bar (one glow: no shadow) */
.sl-free {{ height: {TAP}; margin-top: 10px; padding-top: 10px; border-top: 1px solid {LINE}; box-sizing: content-box; }}
.sl-fc {{ display: flex; flex-direction: column; align-items: center; gap: 5px; min-width: 0; }}
.sl-dots {{ display: flex; align-items: center; gap: 3px; }}
.sl-dots i {{ display: block; width: 6px; height: 6px; border-radius: 50%; box-sizing: border-box;
  border: 1.5px solid {FAINT}; }}
.sl-dots i.on {{ background: {LIME}; border-color: {LIME}; }}
.sl-chip {{ font-size: 9px; line-height: 12px; padding: 0 4px; margin-left: 2px; }}
.sl-fc .t {{ font-size: 10px; color: {MUTED}; white-space: nowrap; }}
.sl-hit {{ color: {BAD}; font-weight: 600; }}
.sl-fade {{ position: absolute; top: 0; right: 0; bottom: 0; width: 28px; pointer-events: none;
  background: linear-gradient(90deg, {alpha(SURFACE, 0)}, {SURFACE}); }}
@media (min-width: {SL_WIDE}px) {{ .sl-hint, .sl-fade {{ display: none; }} }}
/* The key and the lines under the card. */
.sl-key {{ display: flex; flex-wrap: wrap; gap: 8px 14px; margin: 12px 0 0 0; font-size: 12px; color: {MUTED}; }}
.sl-key > span {{ display: flex; align-items: center; gap: 6px; }}
.sl-key .k {{ display: inline-block; flex: none; box-sizing: border-box; }}
.sl-key .sk {{ width: 18px; height: 12px; border-radius: 4px; }}
.sl-key .sk.now {{ background: {LIME}; }}
.sl-key .sk.planned {{ background: {LIME_DIM}; border-left: 3px solid {LIME}; }}
.sl-key .sk.today {{ background: {SURFACE_2}; border: 1px solid {LINE}; }}
.sl-key .sk.ends {{ background: linear-gradient(90deg, {SURFACE_2} 40%, {alpha(SURFACE_2, 0)}); border: 1px solid {LINE}; }}
.sl-key .sk.cap {{ height: 4px; border-radius: 2px; background: {VIOLET}; }}
.sl-key .sd {{ width: 7px; height: 7px; border-radius: 50%; border: 1.5px solid {FAINT}; }}
.sl-key .sd.on {{ background: {LIME}; border-color: {LIME}; }}
.sl-key .sd + .sd {{ margin-left: -3px; }}
.sl-line {{ font-size: 12px; color: {MUTED}; margin: 10px 0 0 0; line-height: 1.45; }}
.sl-small {{ font-size: 12px; color: {MUTED}; margin: 6px 0 0 0; line-height: 1.4; }}
"""

# ---------- step 11.1c: Record (lean), Spot check and Back-test by season (app/record_render.py) ----------
# Sizes from pictures 07 to 12 and 23. The rows sit on Ink; the test on the main card (SURFACE_HERO). Error marks are
# Slate (decision 9); Biggest misses and Running hot use good and bad for scored against expected, with a sign.

RING = "128px"  # the test's ring (picture 07)
RECORD_CSS = f"""
.rc {{ font-family: {BODY}; color: {TEXT}; font-variant-numeric: tabular-nums; }}
.rc p {{ margin: 0; }}
.rc-test {{ display: flex; gap: 16px; align-items: center; }}
.rc-ring {{ position: relative; width: {RING}; height: {RING}; flex: none; }}
.rc-ring img {{ display: block; width: {RING}; height: {RING}; }}
.rc-centre {{ position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center;
  justify-content: center; }}
.rc-num {{ font-family: {DISPLAY}; font-weight: 700; font-size: 34px; line-height: 1; }}
.rc-off {{ font-size: 11px; color: {MUTED}; margin-top: 2px; }}
.rc-words {{ min-width: 0; }}
.rc-lbl {{ font-family: {DISPLAY}; font-weight: 600; font-size: 13px; letter-spacing: 1.8px; color: {MUTED}; }}
.rc-head {{ font-size: 19px; font-weight: 600; line-height: 1.25; margin-top: 4px !important; }}
.rc-vs {{ font-size: 13px; margin-top: 8px !important; }}
.rc-vs .good {{ color: {GOOD}; }}
.rc-vs .bad {{ color: {BAD}; }}
.rc-vs .muted {{ color: {MUTED}; }}
.rc-small {{ font-size: 11px; color: {MUTED}; margin-top: 2px !important; line-height: 1.4; }}
.rc-wait {{ margin: 8px 0 0 0 !important; font-size: 12px; }}
.rc-behind {{ margin: 16px 0 0 0; }}
.rc-hint {{ font-size: 12px; color: {MUTED}; margin-top: 2px !important; }}
.rc-rows {{ margin-top: 4px; }}
.rc-row {{ border-bottom: 1px solid {ROW_LINE}; }}
.rc-rowbtn {{ width: 100%; display: grid; grid-template-columns: minmax(0, 1fr) auto 18px; gap: 10px;
  align-items: center; min-height: 52px; padding: 0; border: 0; background: transparent; color: {TEXT};
  font: inherit; text-align: left; cursor: pointer; }}
.rc-t {{ min-width: 0; }}
.rc-title {{ display: block; font-size: 15px; font-weight: 600; }}
.rc-val {{ display: block; font-size: 12px; color: {MUTED}; white-space: nowrap; overflow: hidden;
  text-overflow: ellipsis; }}
.rc-word {{ display: inline-flex; align-items: center; gap: 6px; font-size: 13px; font-weight: 600; white-space: nowrap; }}
.rc-dot {{ width: 8px; height: 8px; border-radius: 50%; background: currentColor; }}
.rc-word.good {{ color: {GOOD}; }}
.rc-word.bad {{ color: {BAD}; }}
.rc-word.look {{ color: {AMBER}; }}
.rc-word.muted {{ color: {MUTED}; }}
.rc-chev {{ color: {MUTED}; font-size: 16px; text-align: right; }}
.rc-body {{ padding: 2px 0 14px 0; }}
.rc-cap {{ font-size: 12px; color: {MUTED}; margin-bottom: 8px !important; }}
.rc-note {{ font-size: 12px; color: {MUTED}; margin-top: 8px !important; line-height: 1.4; }}
.rc-note.rc-plain {{ color: {TEXT}; }}
.rc-note.prov {{ border-left: 3px solid {AMBER}; padding-left: 8px; color: {TEXT}; margin: 0 0 8px 0 !important; }}
.rc-subhd {{ font-family: {DISPLAY}; font-weight: 600; font-size: 12px; letter-spacing: 1.5px; color: {MUTED};
  text-transform: uppercase; margin: 14px 0 4px 0 !important; }}
.rc-list {{ list-style: none; margin: 0; padding: 0; font-size: 13px; line-height: 1.4; }}
.rc-list li {{ padding: 5px 0; border-bottom: 1px solid {ROW_LINE}; overflow-wrap: anywhere; }}
.rc-list.rc-cols {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); column-gap: 12px; }}
.rc-subl {{ display: block; font-size: 12px; color: {MUTED}; }}
.rc-list .good {{ color: {GOOD}; }}
.rc-list .bad {{ color: {BAD}; }}
.rc-list .muted {{ color: {MUTED}; }}
.rc-table {{ font-size: 13px; }}
.rc-grid {{ display: grid; grid-template-columns: minmax(0, 1fr) 62px 44px 44px 44px; gap: 6px; padding: 5px 0;
  border-bottom: 1px solid {ROW_LINE}; align-items: baseline; }}
.rc-grid span:not(:first-child) {{ text-align: right; }}
.rc-grid.rc-ghead {{ color: {MUTED}; font-size: 11px; }}
/* How far off (picture 07): three bars, 12 px on Track; ours in good, the others in Slate. */
.rc-ebars {{ display: flex; flex-direction: column; gap: 7px; }}
.rc-ebar {{ display: grid; grid-template-columns: 104px minmax(0, 1fr) 36px; gap: 8px; align-items: center;
  font-size: 13px; }}
.rc-ebar.b {{ font-weight: 600; }}
.rc-track {{ display: block; height: 12px; border-radius: 4px; background: {TRACK}; }}
.rc-track > span {{ display: block; height: 100%; border-radius: 4px; }}
.rc-n {{ text-align: right; }}
/* Floor to ceiling (picture 08): 100 squares (in: Slate; out: a bad outline), the share large. */
.rc-floor {{ display: grid; grid-template-columns: 104px minmax(0, 1fr); gap: 14px; align-items: center; }}
.rc-squares {{ display: grid; grid-template-columns: repeat(10, minmax(0, 1fr)); gap: 2px; }}
.rc-squares .sq {{ aspect-ratio: 1; border-radius: 2px; background: {SLATE}; }}
.rc-squares .sq.out {{ background: transparent; box-sizing: border-box; border: 1.5px solid {BAD}; }}
.rc-big {{ font-size: 13px; line-height: 1.4; }}
.rc-big span {{ font-family: {DISPLAY}; font-weight: 700; font-size: 30px; }}
/* Too high or too low (picture 09): a dot on a ±2 scale, the centre line Faint, the arm Slate. */
.rc-dirs {{ display: flex; justify-content: space-between; font-size: 11px; color: {MUTED}; margin: 0 52px 4px 72px; }}
.rc-dotrow {{ display: grid; grid-template-columns: 64px minmax(0, 1fr) 44px; gap: 8px; align-items: center;
  height: 36px; border-bottom: 1px solid {ROW_LINE}; }}
.rc-dotrow b {{ display: block; font-size: 13px; font-weight: 600; }}
.rc-dotrow div > span {{ display: block; font-size: 10px; color: {MUTED}; }}
.rc-axis {{ position: relative; height: 18px; }}
.rc-axis .mid {{ position: absolute; left: 50%; top: 0; bottom: 0; border-left: 1px solid {FAINT}; }}
.rc-axis .arm {{ position: absolute; top: 50%; height: 2px; margin-top: -1px; background: {SLATE}; }}
.rc-axis .dot {{ position: absolute; top: 50%; width: 12px; height: 12px; margin: -6px 0 0 -6px; border-radius: 50%;
  background: {TEXT}; box-sizing: border-box; }}
.rc-axis .dot.thin {{ background: transparent; border: 1.5px dashed {MUTED}; }}
.rc-gap {{ text-align: right; font-size: 13px; font-weight: 600; }}
/* Why we missed (picture 10): one Slate bar per reason, 9 px. */
.rc-rbars {{ display: flex; flex-direction: column; gap: 6px; }}
.rc-rbar {{ display: grid; grid-template-columns: 132px minmax(0, 1fr) 34px; gap: 8px; align-items: center;
  font-size: 13px; }}
.rc-rbar .rc-track {{ height: 9px; border-radius: {R_PILL}; }}
.rc-rbar .rc-track > span {{ border-radius: {R_PILL}; }}
/* Biggest misses, Running hot (pictures 11, 12): dot (expected) to diamond (scored); the gap in good or bad. */
.rc-trow {{ display: grid; grid-template-columns: 96px minmax(0, 1fr) 40px; gap: 8px; align-items: center;
  min-height: 40px; border-bottom: 1px solid {ROW_LINE}; }}
.rc-who {{ min-width: 0; }}
.rc-who b {{ display: block; font-size: 13px; font-weight: 600; white-space: nowrap; overflow: hidden;
  text-overflow: ellipsis; }}
.rc-who span {{ display: block; font-size: 10px; color: {MUTED}; }}
.rc-line {{ position: relative; height: 12px; }}
.rc-line .base {{ position: absolute; left: 0; right: 0; top: 5px; height: 2px; background: {TRACK}; }}
.rc-line .arm {{ position: absolute; top: 5px; height: 2px; }}
.rc-line .e {{ position: absolute; top: 1px; width: 10px; height: 10px; margin-left: -5px; border-radius: 50%;
  background: {TEXT}; }}
.rc-line .s {{ position: absolute; top: 1px; width: 10px; height: 10px; margin-left: -5px; transform: rotate(45deg); }}
.rc-trow .rc-gap {{ font-family: {DISPLAY}; font-weight: 700; font-size: 16px; }}
.rc-gap.good, .rc-way.good {{ color: {GOOD}; }}
.rc-gap.bad, .rc-way.bad {{ color: {BAD}; }}
.rc-gap.muted {{ color: {MUTED}; }}
.rc-way {{ font-size: 12px; font-weight: 600; margin: 10px 0 2px 0 !important; }}
.rc-way:first-child {{ margin-top: 0 !important; }}
/* Luck, the model team: lists that wrap (no sideways scroll at 390 px). */
.rc-lk {{ display: flex; justify-content: space-between; gap: 8px; }}
.rc-rare {{ font-size: 12px; color: {MUTED}; white-space: nowrap; }}
.rc-run {{ position: relative; height: 120px; margin: 4px 0 8px 0; padding-right: 116px; }}
.rc-run img {{ display: block; width: 100%; height: 120px; }}
.rc-ends {{ position: absolute; top: 0; right: 0; width: 110px; height: 120px; }}
.rc-ends span {{ position: absolute; left: 0; font-size: 11px; line-height: 14px; margin-top: -7px; color: {MUTED};
  white-space: nowrap; }}
.rc .adv-row {{ margin-top: 10px; }}
.rc-r4 {{ margin: 8px 0 0 0 !important; font-size: 11px; color: {MUTED}; line-height: 1.4; }}
/* Spot check (picture 23): the count on the main card, three player cards, a 44 px circle per line. */
.sc-count {{ margin: 0; padding: 14px 16px; }}
.sc-top {{ display: flex; justify-content: space-between; align-items: baseline; font-size: 14px; font-weight: 600; }}
.sc-top b {{ font-family: {DISPLAY}; font-weight: 700; font-size: 26px; line-height: 1; }}
.sc-bar {{ height: 8px; border-radius: {R_PILL}; background: {TRACK}; margin-top: 10px; overflow: hidden; }}
.sc-bar span {{ display: block; height: 100%; border-radius: {R_PILL}; background: {GOOD}; }}
.sc-result {{ display: flex; align-items: center; gap: 8px; margin-top: 12px !important; font-size: 12px;
  color: {MUTED}; }}
.sc-mark {{ width: 16px; height: 16px; flex: none; border-radius: 50%; color: {DARK_TEXT}; font-size: 10px;
  font-weight: 800; display: flex; align-items: center; justify-content: center; }}
.sc-mark.good {{ background: {GOOD}; }}
.sc-mark.bad {{ background: {BAD}; }}
.sc-card {{ margin: 12px 0 0 0; padding: 12px 16px 4px 16px; border-radius: {R_CARD}; background: {SURFACE};
  border: 1px solid {LINE}; }}
.sc-who {{ display: flex; align-items: center; gap: 10px; padding-bottom: 4px; }}
.sc-who b {{ display: block; font-size: 16px; font-weight: 700; }}
.sc-who div > span {{ display: block; font-size: 11px; color: {MUTED}; }}
.sc-ini {{ flex: none; width: 34px; height: 34px; border-radius: 50%; background: {SURFACE_2};
  border: 1.5px solid {VIOLET_FILL}; display: flex; align-items: center; justify-content: center; font-size: 12px;
  font-weight: 700; color: {TEXT}; }}
.sc-line {{ display: grid; grid-template-columns: minmax(0, 1fr) auto 44px; gap: 10px; align-items: center;
  min-height: 46px; border-bottom: 1px solid {ROW_LINE}; }}
.sc-line:last-child {{ border-bottom: 0; }}
.sc-lab {{ font-size: 13px; color: {MUTED}; }}
.sc-val {{ font-size: 15px; font-weight: 600; text-align: right; }}
.sc-news {{ display: block; font-size: 11px; font-weight: 400; color: {MUTED}; max-width: 180px; }}
.sc-tick {{ width: {TAP}; height: {TAP}; border: 0; background: transparent; padding: 0; cursor: pointer;
  display: flex; align-items: center; justify-content: center; }}
.sc-tick span {{ width: 28px; height: 28px; border-radius: 50%; box-sizing: border-box; border: 2px solid {FAINT};
  display: flex; align-items: center; justify-content: center; font-size: 15px; font-weight: 800; color: {DARK_TEXT}; }}
.sc-tick.on span {{ border-color: {GOOD}; background: {GOOD}; }}
.sc-acts {{ margin: 14px 0 0 0; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }}
.sc-acts button {{ height: 48px; border-radius: {R_ROW}; font: inherit; font-size: 14px; font-weight: 700;
  cursor: pointer; box-sizing: border-box; }}
.sc-all {{ background: {GOOD}; color: {DARK_TEXT}; border: 0; }}
.sc-diff {{ background: transparent; color: {BAD}; border: 1.5px solid {BAD}; }}
.sc-small {{ padding-top: 10px; }}
"""

# ---------- step 11.1f: Players (lean) and its three Advanced screens (app/players_lean_render.py) ----------
# Sizes from pictures 05, 18, 19 and 20 in docs/design/lean-electric/. Every part sits in a nav box (plain HTML in the
# page), so these are page classes; every link sets the address in the app.
LEAN_MAP_H = 200  # px: the value map's plot (players_view.PLOT_H: the names' overlap rule assumes it)
SORT_KEY = "lean_sort"  # Players' sort (a select box): Streamlit gives its box the class st-key-lean_sort
SORT_W = 220  # px: the sort's box; "Sort: pts per extra £m" fits whole, BEST VALUE still fits at its left at 390 px
BEST_KEY = "best_head"  # the row "BEST VALUE · Sort: next 6 ▾": Streamlit gives its box the class st-key-best_head
SORT_CSS = f"""
.st-key-{BEST_KEY} {{ justify-content: space-between; gap: 8px; flex-wrap: nowrap; }}
.st-key-{BEST_KEY} > div:first-child {{ flex: 1 1 auto; min-width: 0; }}
.st-key-{SORT_KEY} {{ flex: none; }}
/* Streamlit 1.67 draws a select box as a react-aria combo box: one bordered box around the text and the arrow. Picture
   05 shows plain words, "Sort: next 6 ▾": no box, 44 px tall to tap. */
.st-key-{SORT_KEY} .react-aria-ComboBox > div {{ min-height: {TAP}; background: transparent; border-color: transparent;
  box-shadow: none; cursor: pointer; }}
.st-key-{SORT_KEY} .react-aria-ComboBox input {{ min-height: {TAP}; text-align: right; font-size: 14px; font-weight: 600;
  color: {TEXT}; cursor: pointer; }}
"""
PLAYERS_LEAN_CSS = f"""
.pv {{ font-family: {BODY}; color: {TEXT}; font-variant-numeric: tabular-nums; }}
.pv a {{ color: inherit; text-decoration: none; }}
.pv-title {{ font-family: {DISPLAY}; font-weight: 700; font-size: 28px; line-height: 1.1; margin: 0; color: {TEXT}; }}
.pv-lh {{ display: flex; justify-content: space-between; align-items: baseline; gap: 10px; }}
.pv-lbl {{ font-family: {DISPLAY}; font-weight: 600; font-size: 13px; letter-spacing: 1.8px; color: {MUTED}; margin: 0; }}
.pv-lr {{ font-size: 11px; color: {MUTED}; }}
.pv-small {{ font-size: 11.5px; color: {MUTED}; margin: 8px 0 0 0; line-height: 1.45; }}
.pv-sent {{ font-size: 12px; color: {MUTED}; margin: 8px 0 0 0; line-height: 1.45; }}
.pv-text {{ font-size: 13px; line-height: 1.5; margin: 6px 0 0 0; }}
.pv-amber {{ margin: 10px 0 0 0; padding: 6px 10px; border-left: 3px solid {AMBER}; font-size: 12.5px; line-height: 1.4;
  color: {TEXT}; }}
.pv-sec {{ margin: 16px 0 0 0; }}
.pv .good {{ color: {GOOD}; }}
.pv .bad {{ color: {BAD}; }}
.pv .muted {{ color: {MUTED}; }}
/* 2. The value map (picture 05): an SVG image (grid and lines) under HTML dots, each a link to his page. */
.pv-map {{ margin: 0; padding: 12px 10px; border-radius: {R_CARD}; background: {SURFACE}; border: 1px solid {LINE}; }}
.pv-map > .pv-lh {{ padding: 0 4px 6px 4px; }}
.pv-vmap {{ display: grid; grid-template-columns: 26px minmax(0, 1fr); }}
.pv-vy {{ position: relative; font-size: 10px; color: {MUTED}; }}
.pv-vy span {{ position: absolute; right: 5px; transform: translateY(-50%); line-height: 1; }}
.pv-vplot {{ position: relative; height: {LEAN_MAP_H}px; }}
.pv-vplot img {{ position: absolute; inset: 0; display: block; width: 100%; height: 100%; }}
a.pv-d {{ position: absolute; width: 14px; height: 14px; transform: translate(-50%, -50%); display: block; }}
a.pv-d::after {{ content: ""; position: absolute; left: 50%; top: 50%; width: 5px; height: 5px; border-radius: 50%;
  transform: translate(-50%, -50%); background: {DEEP_SLATE}; }}
a.pv-d.top, a.pv-d.best, .pv-d.ring {{ width: 16px; height: 16px; z-index: 2; }}
a.pv-d.top::after {{ width: 9px; height: 9px; background: {TEXT}; }}
a.pv-d.best::after {{ width: 9px; height: 9px; background: {LIME}; }}
.pv-d.ring {{ position: absolute; transform: translate(-50%, -50%); display: block; }}
.pv-d.ring::after {{ content: ""; position: absolute; left: 50%; top: 50%; width: 11px; height: 11px; border-radius: 50%;
  transform: translate(-50%, -50%); background: {INK}; border: 2px solid {TEXT}; box-sizing: border-box; }}
/* The name next to a marked dot: the larger tap target (its link is the dot's). */
.pv-vl {{ position: absolute; top: 50%; transform: translateY(-50%); white-space: nowrap; font-size: 10.5px;
  font-weight: 600; line-height: 14px; color: {TEXT}; padding: 0 2px; }}
.pv-vl.right {{ left: 15px; }}
.pv-vl.left {{ right: 15px; }}
.pv-d.ring .pv-vl {{ font-weight: 600; text-align: center; left: 50%; right: auto; top: 14px; transform: translateX(-50%);
  line-height: 12px; }}
.pv-d.ring .pv-vl small {{ display: block; font-size: 9.5px; font-weight: 400; color: {MUTED}; }}
.pv-d.ring.low .pv-vl {{ left: 15px; top: 50%; transform: translateY(-50%); text-align: left; }}
.pv-vx {{ position: relative; height: 16px; margin: 2px 0 0 26px; font-size: 10px; color: {MUTED}; }}
.pv-vx span {{ position: absolute; top: 0; transform: translateX(-50%); white-space: nowrap; }}
.pv-steep {{ font-size: 12px; font-weight: 600; color: {TEXT}; padding: 6px 4px 0 4px; margin: 0; line-height: 1.45; }}
.pv-mnote {{ font-size: 12px; color: {MUTED}; padding: 4px 4px 0 4px; margin: 0; line-height: 1.45; }}
/* 3. BEST VALUE: four cards, 2 by 2, each a link to his page. */
.pv-cards {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; margin: 0; }}
a.pv-card {{ padding: 12px; border-radius: {R_GROUP}; background: {SURFACE}; border: 1px solid {LINE}; display: flex;
  flex-direction: column; gap: 6px; min-width: 0; min-height: {TAP}; color: {TEXT}; box-sizing: border-box; }}
.pv-ctop {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 6px; }}
.pv-ini {{ flex: none; width: 34px; height: 34px; border-radius: 50%; background: {SURFACE_2};
  border: 1.5px solid {VIOLET_FILL}; display: flex; align-items: center; justify-content: center; font-size: 12px;
  font-weight: 700; color: {TEXT}; box-sizing: border-box; }}
.pv-ini.sm {{ width: 26px; height: 26px; font-size: 9px; }}
.pv-chip {{ font-size: 11px; font-weight: 600; border-radius: 5px; padding: 1px 6px; border: 1px solid currentColor;
  white-space: nowrap; }}
.pv-chip.flag {{ color: {AMBER}; }}
.pv-chip.yours {{ color: {MUTED}; }}
.pv-cname {{ display: block; font-size: 15px; font-weight: 600; overflow-wrap: anywhere; }}
.pv-cline {{ display: block; font-size: 11px; color: {MUTED}; }}
.pv-big {{ display: flex; align-items: baseline; gap: 6px; flex-wrap: wrap; }}
.pv-big b {{ font-family: {DISPLAY}; font-weight: 700; font-size: 30px; line-height: 1; }}
.pv-big b.muted {{ color: {MUTED}; }}
.pv-big b.good {{ color: {GOOD}; }}
.pv-big b.bad {{ color: {BAD}; }}
.pv-big b.floor {{ font-size: 20px; color: {BAD}; }}
.pv-big span {{ font-size: 11px; color: {MUTED}; }}
.pv-why {{ font-size: 11px; color: {MUTED}; line-height: 1.35; }}
.pv-cnote {{ font-size: 12px; color: {MUTED}; margin: 8px 0 0 0; line-height: 1.45; }}
/* 5. The lighter list: one line per player, each a link (44 px or more). */
.pv-list {{ margin: 0; }}
a.pv-row {{ display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 10px; align-items: center; min-height: 52px;
  padding: 6px 0; border-bottom: 1px solid {ROW_LINE}; color: {TEXT}; box-sizing: border-box; }}
.pv-rn {{ display: block; font-size: 14px; font-weight: 600; line-height: 18px; overflow-wrap: anywhere; }}
.pv-rl {{ display: block; font-size: 11.5px; line-height: 15px; color: {MUTED}; overflow-wrap: anywhere; }}
a.pv-row.off .pv-rn {{ color: {MUTED}; font-weight: 500; }}
.pv-tg {{ display: inline-block; margin-left: 5px; font-size: 10px; font-weight: 700; line-height: 13px; padding: 0 5px;
  border-radius: 5px; border: 1px solid currentColor; vertical-align: 1px; white-space: nowrap; }}
.pv-tg.flag, .pv-tg.price {{ color: {AMBER}; }}
.pv-tg.yours, .pv-tg.locked {{ color: {MUTED}; }}
.pv-rv {{ text-align: right; white-space: nowrap; }}
.pv-rv b {{ display: block; font-family: {DISPLAY}; font-weight: 700; font-size: 20px; line-height: 1.1; }}
.pv-rv b.muted {{ color: {MUTED}; }}
.pv-rv b.good {{ color: {GOOD}; }}
.pv-rv b.bad {{ color: {BAD}; }}
.pv-rv b.floor {{ font-family: {BODY}; font-size: 12px; color: {BAD}; }}
.pv-rv span {{ display: block; font-size: 10.5px; color: {MUTED}; }}
.pv-rwhy {{ display: block; font-size: 10.5px; color: {MUTED}; }}
/* The Advanced screens: the main card (.hero) with tighter padding (pictures 18 to 20). */
.pv-hero {{ margin: 10px 0 0 0; padding: 6px 16px 10px 16px; }}
.pv-hero.tight {{ padding: 10px 14px 8px 14px; }}
.pv-hero > .pv-lh {{ padding: 8px 0 2px 0; }}
.pv-key {{ display: flex; flex-wrap: wrap; gap: 4px 12px; font-size: 11px; color: {MUTED}; margin: 8px 0 2px 0; }}
.pv-key span {{ display: flex; align-items: center; gap: 5px; }}
.pv-key i {{ display: inline-block; width: 14px; height: 8px; border-radius: 2px; flex: none; }}
.pv-key i.good {{ background: {GOOD}; }}
.pv-key i.bad {{ background: {BAD}; }}
.pv-key i.dim {{ background: {GOOD}; opacity: 0.3; }}
.pv-key i.dash {{ width: 0; height: 12px; border-radius: 0; border-left: 1.5px dashed {MUTED}; }}
/* 7. Points per extra £m (picture 18): a bar on one scale, the number at the right. */
.pv-vrow {{ display: grid; grid-template-columns: minmax(0, 1fr) 52px; gap: 10px; align-items: center; padding: 9px 0;
  border-bottom: 1px solid {ROW_LINE}; }}
.pv-vwho {{ display: flex; align-items: center; gap: 8px; min-width: 0; flex-wrap: wrap; }}
.pv-vn {{ font-size: 14px; font-weight: 600; overflow-wrap: anywhere; }}
.pv-vc {{ font-size: 11px; color: {MUTED}; }}
.pv-bar {{ position: relative; height: 10px; margin-top: 7px; border-radius: {R_PILL}; background: {TRACK}; }}
.pv-bar i {{ position: absolute; left: 0; top: 0; bottom: 0; border-radius: {R_PILL}; background: {LIME}; }}
.pv-bar i.faint {{ background: {FAINT}; }}
.pv-gain {{ font-size: 11px; color: {MUTED}; margin-top: 4px; }}
.pv-num {{ text-align: right; font-family: {DISPLAY}; font-weight: 700; font-size: 22px; }}
.pv-num.floor {{ font-family: {BODY}; font-size: 11px; color: {BAD}; }}
.pv-num.muted {{ color: {MUTED}; }}
.pv-sum {{ margin: 8px 0 0 0; padding: 12px 14px; border-radius: {R_TILE}; background: {SURFACE}; border: 1px solid {LINE};
  font-size: 13px; line-height: 1.6; }}
.pv-sum > div {{ display: flex; justify-content: space-between; gap: 10px; }}
.pv-sum .m {{ color: {MUTED}; }}
.pv-sum .t {{ border-top: 1px solid {LINE}; margin-top: 4px; padding-top: 4px; }}
.pv-sum .r {{ font-weight: 700; }}
.pv-sum .r span:last-child {{ color: {GOOD}; }}
/* 8. Hot and cold (picture 19) and 9. Price tonight (picture 20): name, bar or gauge, the number. */
.pv-scale, .pv-grow, .pv-prow {{ display: grid; grid-template-columns: 118px minmax(0, 1fr) 38px; gap: 8px; }}
.pv-scale.p, .pv-prow {{ grid-template-columns: 120px minmax(0, 1fr) 46px; }}
.pv-scale {{ font-size: 10px; color: {MUTED}; padding-bottom: 2px; }}
.pv-ticks {{ position: relative; height: 12px; display: block; }}
.pv-ticks span {{ position: absolute; transform: translateX(-50%); white-space: nowrap; }}
.pv-scale .r {{ text-align: right; }}
.pv-grow, .pv-prow {{ align-items: center; min-height: 42px; border-bottom: 1px solid {ROW_LINE}; }}
.pv-prow {{ min-height: 44px; }}
.pv-gn {{ display: flex; align-items: center; gap: 5px; font-size: 13px; font-weight: 600; white-space: nowrap;
  overflow: hidden; }}
.pv-gn .nm {{ overflow: hidden; text-overflow: ellipsis; }}
.pv-gs {{ font-size: 10px; color: {MUTED}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.pv-gs.good, .pv-gs.bad {{ font-weight: 600; }}
.pv-tag {{ flex: none; font-size: 10px; font-weight: 700; border: 1px solid currentColor; border-radius: 5px; padding: 0 5px;
  text-transform: uppercase; letter-spacing: 0.5px; }}
.pv-tag.sell {{ color: {BAD}; }}
.pv-tag.buy {{ color: {GOOD}; }}
.pv-tag.yours {{ color: {MUTED}; }}
.pv-gbar, .pv-gauge {{ position: relative; height: 14px; }}
.pv-gbar .z, .pv-gauge .z {{ position: absolute; top: 0; bottom: 0; border-left: 1px solid {FAINT}; }}
.pv-gbar .avg {{ position: absolute; top: -4px; bottom: -4px; border-left: 1.5px dashed {MUTED}; opacity: 0.5; }}
.pv-gbar .b {{ position: absolute; top: 2px; height: 10px; border-radius: 3px; }}
.pv-gbar .b.good, .pv-gauge .b.good {{ background: {GOOD}; }}
.pv-gbar .b.bad, .pv-gauge .b.bad {{ background: {BAD}; }}
.pv-gbar .b.muted, .pv-gauge .b.plain {{ background: {SLATE}; }}
.pv-gv {{ text-align: right; font-family: {DISPLAY}; font-weight: 700; font-size: 17px; }}
.pv-gauge .tr {{ position: absolute; left: 0; right: 0; top: 6px; height: 2px; background: {TRACK}; }}
.pv-gauge .z {{ top: -3px; bottom: -3px; }}
.pv-gauge .up, .pv-gauge .dn {{ position: absolute; top: -3px; bottom: -3px; opacity: 0.6; }}
.pv-gauge .up {{ border-left: 1.5px dashed {GOOD}; }}
.pv-gauge .dn {{ border-left: 1.5px dashed {BAD}; }}
.pv-gauge .b {{ position: absolute; top: 3px; height: 8px; border-radius: 3px; }}
.pv-gauge .b.dim {{ opacity: 0.3; }}
.pv-pv {{ text-align: right; font-size: 13px; font-weight: 600; }}
.pv-sub {{ font-size: 11px; font-weight: 600; margin: 4px 0 0 0; }}
.pv-lrow {{ display: flex; justify-content: space-between; align-items: baseline; gap: 10px; min-height: 30px;
  border-bottom: 1px solid {ROW_LINE}; font-size: 13px; padding: 5px 0 0 0; box-sizing: border-box; }}
.pv-lrow .s {{ color: {MUTED}; font-size: 11px; }}
.pv-lrow .f {{ font-weight: 600; white-space: nowrap; }}
.pv-tiles {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; margin: 8px 0 0 0; }}
.pv-tile {{ padding: 10px 12px; border-radius: {R_TILE}; background: {SURFACE}; border: 1px solid {LINE}; }}
.pv-tile b {{ display: block; font-family: {DISPLAY}; font-weight: 700; font-size: 26px; line-height: 1; }}
.pv-tile span {{ display: block; font-size: 11px; color: {MUTED}; margin-top: 4px; }}
details.pv-fold {{ margin: 10px 0 0 0; border-radius: {R_ROW}; background: {SURFACE}; border: 1px solid {LINE}; }}
details.pv-fold > summary {{ list-style: none; display: flex; align-items: center; justify-content: space-between;
  min-height: {TAP}; padding: 0 14px; font-size: 14px; font-weight: 600; cursor: pointer; }}
details.pv-fold > summary::-webkit-details-marker {{ display: none; }}
details.pv-fold[open] > summary .chev {{ transform: rotate(90deg); }}
.pv-fbody {{ padding: 0 14px 12px 14px; }}
.pv-nights {{ list-style: none; margin: 0; padding: 0; }}
.pv-nights li {{ padding: 6px 0; border-bottom: 1px solid {ROW_LINE}; font-size: 12.5px; line-height: 1.4; }}
.pv-nights li span {{ display: block; color: {MUTED}; font-size: 11.5px; }}
.pv-lk {{ display: grid; grid-template-columns: 0.8fr 0.8fr 1.2fr 1.2fr; gap: 6px; font-size: 12px; padding: 5px 0;
  border-bottom: 1px solid {ROW_LINE}; }}
.pv-lk.h {{ color: {MUTED}; font-size: 11px; }}
"""

# ---------- step 11.1b: the header, the tab bar and the Advanced parts (app/nav.py, app/advanced.py) ----------
# They sit in the nav component's box (app/streamlit_app.py: plain HTML in the page, no style scope of its own), so
# these classes are page classes. Sizes from the pictures in docs/design/lean-electric/ (01, 07, 13, 14).

ICON = 22  # px: a tab's icon (an SVG image)
NAV_CSS = f"""
.fpl-nav {{ font-family: {BODY}; color: {TEXT}; font-variant-numeric: tabular-nums; }}
.fpl-nav a {{ text-decoration: none; }}
/* The header: the name (or a back link) at the left; the data dot, the data age and the deadline pill at the right.
   Green dot: the data check finds nothing. Amber dot: it warns, and the banner under the header says what. */
.hdr {{ display: flex; align-items: center; justify-content: space-between; gap: 10px; min-height: {TAP};
  margin: 0 0 6px 0; }}
.title {{ font-family: {DISPLAY}; font-weight: 700; font-style: italic; font-size: 22px; line-height: 1.1; color: {TEXT};
  margin: 0; letter-spacing: 0.5px; white-space: nowrap; }}
.title .dot {{ color: {GOOD}; }}
a.back {{ display: inline-flex; align-items: center; min-height: {TAP}; padding-right: 8px; font-size: 14px;
  font-weight: 600; color: {TEXT}; white-space: nowrap; }}
a.back .chev {{ font-size: 20px; margin-right: 4px; line-height: 1; color: inherit; }}
.hright {{ display: flex; align-items: center; gap: 10px; min-width: 0; }}
.age {{ display: inline-flex; align-items: center; gap: 5px; font-family: {BODY}; font-size: 11px; color: {MUTED};
  white-space: nowrap; }}
.age .ddot {{ display: inline-block; width: 7px; height: 7px; border-radius: 50%; background: {GREEN_DOT}; }}
.age .ddot.warn {{ background: {AMBER}; }}
.pill {{ font-size: 12px; font-weight: 600; padding: 6px 10px; border-radius: {R_PILL}; background: {INK};
  border: 1px solid {FAINT}; color: {TEXT}; white-space: nowrap; }}
.pill .left {{ color: {VIOLET}; }}
.pill.none {{ color: {MUTED}; }}
/* The tab bar: five links, an icon (an SVG image) over a word. Selected: a Violet icon, a white word. */
.tabbar {{ height: {TABBAR_H}px; box-sizing: content-box; padding: 0 6px env(safe-area-inset-bottom, 0px) 6px;
  display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); background: {INK}; border-top: 1px solid {LINE}; }}
.tabbar a {{ display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 3px;
  min-height: 52px; margin-bottom: 8px; font-size: 11px; font-weight: 500; color: {MUTED}; }}
.tabbar a img {{ width: {ICON}px; height: {ICON}px; display: block; }}
.tabbar a[aria-current="page"] {{ font-weight: 600; color: {TEXT}; }}
/* The main card of a screen (lean steps use it): Surface hero, a 2 px Violet top line, the one glow. */
.hero {{ background: {SURFACE_HERO}; border: 1px solid {LINE}; border-radius: {R_HERO}; padding: 16px;
  box-shadow: {HERO_SHADOW}; color: {TEXT}; --card-bg: {SURFACE_HERO}; }}
/* The Advanced index (picture 13): a title, its line, one card per screen group with one row per built screen. */
.adv-title {{ font-family: {DISPLAY}; font-weight: 700; font-size: 28px; line-height: 1.1; margin: 4px 0 0 0; }}
.adv-line {{ font-size: 13px; color: {MUTED}; line-height: 1.45; margin: 2px 0 0 0; }}
.adv-note {{ font-size: 13px; color: {TEXT}; line-height: 1.45; margin: 12px 0 0 0; }}
.adv-card {{ margin: 12px 0 0 0; padding: 12px 14px; border-radius: {R_GROUP}; background: {SURFACE};
  border: 1px solid {LINE}; }}
.adv-card .ahead {{ display: flex; justify-content: space-between; align-items: baseline; }}
.adv-card .albl {{ font-family: {DISPLAY}; font-weight: 600; font-size: 13px; letter-spacing: 1.8px; color: {MUTED};
  margin: 0; }}
.adv-card .acount {{ font-size: 12px; color: {MUTED}; }}
.adv-card .aline {{ font-size: 13px; margin: 2px 0 10px 0; }}
.adv-card .arows {{ display: flex; flex-direction: column; gap: 6px; }}
.adv-card a.arow {{ display: flex; align-items: center; justify-content: space-between; min-height: 46px; padding: 0 14px;
  border-radius: {R_ROW}; background: {SURFACE_2}; border: 1px solid {LINE}; color: {TEXT}; font-size: 14px;
  font-weight: 600; box-sizing: border-box; }}
.chev {{ font-size: 18px; color: {VIOLET}; }}
/* The "Advanced metrics" row at the end of a screen: 44 px, it names the screen's own Advanced screens. */
.adv-row {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; min-height: {TAP};
  margin: 10px 0 0 0; padding: 0 14px; border-radius: {R_ROW}; background: {SURFACE}; border: 1px solid {LINE};
  font-size: 14px; font-weight: 600; color: {TEXT}; box-sizing: border-box; }}
.adv-row .anames {{ font-weight: 400; color: {MUTED}; }}
.adv-row .anames a {{ display: inline-flex; align-items: center; min-height: {TAP}; color: {MUTED}; }}
.adv-row .anames .an {{ white-space: nowrap; }}
.adv-row a.aidx {{ display: inline-flex; align-items: center; min-height: {TAP}; color: {TEXT}; }}
.adv-row .chev {{ color: {MUTED}; }}
/* An Advanced screen's frame (picture 14): the label, the title large, one or two lines. */
.adv-frame {{ margin: 2px 0 0 0; }}
.adv-frame .albl {{ font-family: {DISPLAY}; font-weight: 600; font-size: 13px; letter-spacing: 1.8px; color: {MUTED};
  margin: 0; }}
.adv-frame .atitle {{ font-family: {DISPLAY}; font-weight: 700; font-size: 30px; line-height: 1.05; margin: 2px 0 0 0; }}
.adv-frame .aline {{ font-size: 13px; color: {MUTED}; margin: 4px 0 0 0; line-height: 1.4; }}
"""

# ---------- Streamlit's own parts: stable selectors only (data-testid, role, aria, st-key-*), never generated classes --

# Step 11e: Players' position filter (step 11.1f: GK · DEF · MID · FWD, no All): one row, 44 px. Points per extra £m
# draws the same filter.
POSITION_KEY = "position"  # Streamlit gives its box the class st-key-position
POSITION_CSS = f"""
.st-key-{POSITION_KEY} [data-testid="stButtonGroup"], .st-key-{POSITION_KEY} [role="radiogroup"] {{ width: 100%;
  max-width: none; flex-wrap: nowrap; }}
.st-key-{POSITION_KEY} button[role="radio"] {{ flex: 1 1 0; min-width: 0; min-height: {TAP}; padding: 0 4px;
  background: {SURFACE}; border-color: {LINE}; color: {MUTED}; }}
.st-key-{POSITION_KEY} button[role="radio"] p {{ font-family: {BODY}; font-weight: 600; font-size: 14px; color: inherit;
  white-space: nowrap; }}
"""

# Step 11d: Week's lineup switch (forecast, result, season so far): one row, 44 px.
LINEUP_KEY = "lineup_view"  # Streamlit gives its box the class st-key-lineup_view
LINEUP_CSS = f"""
.st-key-{LINEUP_KEY} [data-testid="stButtonGroup"], .st-key-{LINEUP_KEY} [role="radiogroup"] {{ width: 100%;
  max-width: none; flex-wrap: nowrap; }}
.st-key-{LINEUP_KEY} button[role="radio"] {{ flex: 1 1 0; min-width: 0; min-height: {TAP}; padding: 0 4px;
  background: {SURFACE}; border-color: {LINE}; color: {MUTED}; }}
.st-key-{LINEUP_KEY} button[role="radio"] p {{ font-family: {BODY}; font-weight: 600; font-size: 13px; color: inherit;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
"""

# Step 11.1b: every selected segment (the filters, the switches, the sorts): Violet fill with white text (5.9:1).
SEGMENT_CSS = f"""
[data-testid="stButtonGroup"] button[role="radio"] {{ min-height: {TAP}; }}
[data-testid="stButtonGroup"] button[role="radio"][aria-checked="true"],
[data-testid="stButtonGroup"] button[role="radio"][aria-checked="true"]:hover,
[data-testid="stButtonGroup"] button[role="radio"][aria-checked="true"]:focus {{ background: {VIOLET_FILL};
  border-color: {VIOLET_FILL}; color: {TEXT}; }}  /* step 11.1d: also under the pointer, after a tap */
"""

# Step 11.1b: the tab bar at the bottom (lean decision 1). This one rule fixes its box to the bottom. If a Streamlit
# update breaks the rule, the box is the last part of the page and its links still work (edge case F50).
TABBAR_CSS = f"""
.st-key-{TABBAR_KEY} {{ position: fixed; left: 0; right: 0; bottom: 0; z-index: 999991; }}
"""

STREAMLIT_CSS = f"""
.stApp {{ background-color: {INK}; font-variant-numeric: tabular-nums; }}
[data-testid="stMain"] {{ background: {PAGE_GLOW} no-repeat local, {INK}; }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stCaptionContainer"] {{ color: {MUTED}; }}
{SEGMENT_CSS}
{TABBAR_CSS}
{LINEUP_CSS}
{POSITION_CSS}
{PLAN_SWITCH_CSS}
{PLAYER_SEARCH_CSS}
{SORT_CSS}
"""

PAGE_CSS = f"""
@import url('{FONTS}');
{STREAMLIT_CSS}
.block-container {{ padding-top: 2.6rem; padding-left: 1rem; padding-right: 1rem; max-width: 1200px;
  padding-bottom: calc({TABBAR_H}px + 2.5rem + env(safe-area-inset-bottom, 0px)); }}  /* room under the last row */
h1, h2, h3, h4, .hd {{ font-family: {DISPLAY} !important; font-weight: 700 !important; color: {TEXT}; letter-spacing: 0.3px; }}
.card {{ background: {SURFACE}; border: 1px solid {LINE}; border-radius: {R_CARD}; padding: 14px 16px; margin-bottom: 14px;
  color: {TEXT}; font-family: {BODY}; --card-bg: {SURFACE}; }}
.card > h3 {{ font-family: {DISPLAY} !important; font-weight: 700 !important; font-size: 14px; letter-spacing: 1.5px;
  margin: 0 0 8px 0; padding: 0; text-transform: uppercase; }}
{_card_kinds()}
.card .note {{ color: {MUTED}; font-size: 12.5px; margin: 6px 0 0 0; line-height: 1.4; }}
.card .note.prov, .note.prov {{ border-left: 3px solid {AMBER}; padding-left: 8px; color: {TEXT}; }}
.muted {{ color: {MUTED}; }}
{NAV_CSS}
.tiles {{ display: flex; gap: 8px; flex-wrap: wrap; }}
.tile {{ flex: 1 1 90px; background: {SURFACE_2}; border: 1px solid {SURFACE_2}; border-radius: {R_TILE}; padding: 8px 10px; }}
.tile.good {{ border-color: {GOOD}; }}
.tile.bad {{ border-color: {BAD}; }}
.tile .lbl {{ color: {MUTED}; font-size: 12px; }}
.tile .val {{ font-family: {DISPLAY}; font-weight: 700; font-size: 22px; line-height: 1.25; color: {TEXT}; }}
.tile .val.good {{ color: {GOOD}; }}
/* Step 11.1b (lean decision 9): a tile is Surface 2, where bad is a mark only. A bad tile keeps its bad edge (a mark);
   its words stay white, and the minus sign says which way. */
.tile .bad, .tile .floor {{ color: {TEXT}; }}
.tile .sub {{ color: {MUTED}; font-size: 11px; }}
.bar-track {{ background: {TRACK}; border-radius: 4px; height: 10px; width: 100%; position: relative; }}
.total {{ display: flex; justify-content: space-between; align-items: baseline; }}
.total .val {{ font-family: {DISPLAY}; font-weight: 700; font-size: 32px; color: {TEXT}; }}
.compare {{ background: {SURFACE_2}; border-radius: 12px; padding: 10px 12px; font-size: 13px; }}
/* The amber boxes: the data banner under the header (risk R12) and FPL's flags on your players. */
.warn {{ background: {AMBER_BOX}; border: 1px solid {AMBER}; border-radius: {R_CARD}; padding: 12px 16px;
  margin: 4px 0 14px 0; color: {TEXT}; font-family: {BODY}; font-size: 14px; }}
.warn .warn-title {{ font-family: {DISPLAY}; font-weight: 700; color: {AMBER}; font-size: 14px; letter-spacing: 1.5px;
  margin: 0 0 6px 0; text-transform: uppercase; }}
.warn ul {{ margin: 0; padding-left: 18px; }}
.warn li {{ margin: 2px 0; line-height: 1.4; }}
.warn .note {{ color: {MUTED}; font-size: 12.5px; margin: 6px 0 0 0; }}
.vnote {{ margin: 4px 2px 14px 2px; font-size: 13.5px; color: {MUTED}; font-family: {BODY}; }}  /* Players: All, no map */
{TABLE_CSS}
{SHARED_CSS}
{PLAYER_CSS}
{WEEK_CSS}
{WEEK_LEAN_CSS}
{PLAYER_LEAN_CSS}
{PLAYERS_LEAN_CSS}
{PLAN_CSS}
{PLAN_LEAN_CSS}
{RECORD_CSS}
"""
