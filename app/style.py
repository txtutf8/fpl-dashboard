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

DOT = "11px"  # outcome dots and minutes squares: 20 in a row fit 390 px
PLAYER_CSS = f"""
.pp {{ max-width: 760px; font-family: {BODY}; color: {TEXT}; }}
.pp .pnote {{ font-size: 13.5px; margin: 8px 0 0 0; line-height: 1.45; }}
.pp .pnote.muted {{ color: {MUTED}; }}
.pp a.plink {{ color: {TEXT}; text-decoration: underline; text-underline-offset: 3px; text-decoration-color: {SLATE}; }}
.phead {{ margin: 0 0 12px 2px; }}
.phead .pres {{ float: right; margin: 4px 0 0 8px; font-size: 12px; color: {MUTED}; }}
.phead .pname {{ font-family: {DISPLAY} !important; font-weight: 700 !important; font-size: 34px; line-height: 1.05;
  margin: 0; padding: 0; color: {TEXT}; overflow-wrap: anywhere; }}
.phead .ptags {{ display: flex; flex-wrap: wrap; gap: 6px; margin: 8px 0 2px 0; }}
.ptag {{ font-family: {DISPLAY}; font-weight: 700; font-size: 12px; letter-spacing: 0.8px; padding: 2px 9px;
  border-radius: {R_PILL}; border: 1px solid {AMBER}; color: {AMBER}; text-transform: uppercase; }}
.ptag.in {{ background: {LIME}; border-color: {LIME}; color: {DARK_TEXT}; }}
.ptag.flag {{ background: {AMBER}; color: {DARK_TEXT}; }}
.phead .pline {{ margin: 6px 0 0 0; font-size: 14px; color: {MUTED}; }}
.phead .pnews {{ margin: 6px 0 0 0; font-size: 13.5px; color: {AMBER}; line-height: 1.4; }}
.ptiles {{ margin-bottom: 8px; }}
.ptiles .tile {{ flex: 1 1 96px; min-width: 0; }}
.ptiles .tile .lbl {{ overflow-wrap: anywhere; }}
.ptiles .tile .sub {{ font-size: 12px; line-height: 1.35; }}
.pconf {{ margin: 0 0 14px 0; padding: 8px 10px; border-left: 3px solid {SLATE}; background: {SURFACE};
  border-radius: 0 10px 10px 0; font-size: 13px; color: {TEXT}; }}
.skey {{ display: flex; flex-wrap: wrap; gap: 4px 12px; font-size: 12px; color: {MUTED}; margin: 0 0 8px 0; }}
.skey span {{ display: inline-flex; align-items: center; gap: 5px; }}
.skey .k {{ display: inline-block; flex: none; }}
.skey .k.solid {{ width: 18px; height: 0; border-top: 2px solid {TEXT}; }}
.skey .k.dash {{ width: 18px; height: 0; border-top: 2px dashed {SLATE}; }}
.skey .k.dot {{ width: 18px; height: 0; border-top: 2px dotted {TEXT}; }}
.skey .k.xdot {{ width: 7px; height: 7px; border-radius: 50%; background: {TEXT}; }}
.skey .k.dia {{ width: 7px; height: 7px; background: {LIME}; transform: rotate(45deg); }}
.skey .k.rng {{ width: 5px; height: 14px; border-radius: 3px; background: {FAINT}; }}
.skey .k.nowk {{ width: 0; height: 14px; border-left: 1.5px dashed {MUTED}; }}
.skey .k.oh, .skey .k.og, .skey .k.ol {{ width: 10px; height: 10px; border-radius: 50%; box-sizing: border-box; }}
.skey .k.oh {{ border: 1.5px solid {FAINT}; }}
.skey .k.og {{ background: {FAINT}; }}
.skey .k.ol {{ background: {LIME}; }}
.skey .k.qf90, .skey .k.qf60, .skey .k.qu60, .skey .k.qno {{ width: 10px; height: 10px; border-radius: 2px;
  box-sizing: border-box; }}
.skey .k.qf90 {{ background: {TEXT}; }}
.skey .k.qf60 {{ background: {SLATE}; }}
.skey .k.qu60 {{ background: {FAINT}; }}
.skey .k.qno {{ border: 1.5px solid {FAINT}; }}
/* His season: an SVG image (st.html keeps no inline svg) with the scale in HTML around it. */
.schart {{ display: grid; grid-template-columns: 30px minmax(0, 1fr); }}
.schart .sy, .wb .wy {{ position: relative; font-size: 10.5px; color: {MUTED}; }}
.schart .sy span, .wb .wy span {{ position: absolute; right: 5px; transform: translateY(50%); line-height: 1; }}
.schart .splot img {{ display: block; width: 100%; height: 150px; }}
.sx {{ position: relative; height: 16px; margin: 3px 0 0 30px; font-size: 10.5px; color: {MUTED}; }}
.sx span {{ position: absolute; top: 0; transform: translateX(-50%); white-space: nowrap; }}
.sx span:first-child {{ transform: none; }}
.sx span:last-child {{ transform: translateX(-100%); }}
/* Week by week: one column per gameweek, one scale; marks sit on the scale with bottom: N%. */
.wb {{ display: grid; grid-template-columns: 24px minmax(0, 1fr); }}
.wplot {{ position: relative; height: 150px; }}
.wplot .g {{ position: absolute; left: 0; right: 0; height: 0; border-top: 1px solid {TRACK}; }}
.wcols {{ position: absolute; inset: 0; display: flex; }}
.wcols .c {{ position: relative; flex: 1 1 0; min-width: 0; }}
.wcols .c.nw {{ border-left: 1.5px dashed {MUTED}; }}
.wcols .c i {{ position: absolute; left: 50%; display: block; }}
.wcols .c .x {{ width: 7px; height: 7px; border-radius: 50%; background: {TEXT}; transform: translate(-50%, 50%);
  z-index: 3; }}
.wcols .c .s {{ width: 6px; height: 6px; background: {TEXT}; transform: translate(-50%, 50%) rotate(45deg); z-index: 4; }}
.wcols .c .s.h {{ background: {LIME}; }}
.wcols .c .l {{ width: 2px; transform: translateX(-50%); z-index: 2; }}
.wcols .c .l.up {{ background: {LIME}; }}
.wcols .c .l.dn {{ background: {MAGENTA}; }}
.wcols .c .r {{ width: 5px; border-radius: 3px; background: {FAINT}; transform: translateX(-50%); z-index: 1; }}
.wcols .c .x2 {{ position: absolute; top: -2px; left: 0; right: 0; text-align: center; font-size: 9.5px; color: {MUTED};
  font-weight: 600; }}
.wx {{ display: grid; grid-template-columns: 24px minmax(0, 1fr); margin-top: 3px; }}
.wx > div {{ display: flex; }}
.wx > div span {{ flex: 1 1 0; min-width: 0; text-align: center; font-size: 10px; color: {MUTED}; overflow: visible;
  white-space: nowrap; }}
/* 20 matches like this one: outcome dots, then floor, middle outcome and ceiling. */
.psub {{ font-size: 15px !important; margin: 10px 0 6px 0 !important; }}
.od, .mq {{ display: flex; flex-wrap: wrap; gap: 4px; margin: 4px 0 2px 0; }}
.od .o {{ width: {DOT}; height: {DOT}; border-radius: 50%; box-sizing: border-box; display: block; }}
.od .o.h {{ border: 1.5px solid {FAINT}; }}
.od .o.g {{ background: {FAINT}; }}
.od .o.l {{ background: {LIME}; }}
.pout, .pfac {{ margin-top: 10px; }}
.pout .tile, .pfac .tile {{ flex: 1 1 80px; min-width: 0; }}
.pout .tile .lbl {{ min-height: 2.7em; }}  /* "Middle outcome" takes 2 lines at 390 px: the numbers stay in one row */
/* How the number builds up: a waterfall, each bar starting where the last ended. */
.wf {{ display: grid; grid-template-columns: minmax(0, 9.5em) minmax(0, 1fr) 3.4em; gap: 8px; align-items: center;
  font-size: 13px; margin: 5px 0; }}
.wf span {{ overflow-wrap: anywhere; }}
.wf b {{ text-align: right; font-variant-numeric: tabular-nums; font-weight: 600; }}
.wf .bar-track i {{ position: absolute; top: 0; height: 10px; border-radius: 4px; display: block; }}
.wf .bar-track i.p {{ background: {SLATE}; }}
.wf .bar-track i.n {{ background: {MAGENTA}; }}
.wf .bar-track i.t {{ background: {TEXT}; }}
.wf.tot {{ border-top: 1px solid {LINE}; padding-top: 7px; margin-top: 8px; }}
.wf.tot b {{ font-family: {DISPLAY}; font-weight: 700; font-size: 22px; }}
/* Minutes: 20 squares. */
.mbig {{ display: flex; align-items: baseline; gap: 8px; margin: 2px 0 6px 0; }}
.mbig b {{ font-family: {DISPLAY}; font-weight: 700; font-size: 30px; line-height: 1; }}
.mbig span {{ color: {MUTED}; font-size: 13px; }}
.mq .q {{ width: {DOT}; height: {DOT}; border-radius: 2px; box-sizing: border-box; display: block; }}
.mq .q.f90 {{ background: {TEXT}; }}
.mq .q.f60 {{ background: {SLATE}; }}
.mq .q.u60 {{ background: {FAINT}; }}
.mq .q.no {{ border: 1.5px solid {FAINT}; }}
/* Top at his position: rows of 44 px; every name is a plain link (decision 8). */
.trow {{ display: grid; grid-template-columns: 1.6em minmax(0, 1fr) 3.4em minmax(0, 7.5em); gap: 8px; align-items: center;
  min-height: {TAP}; border-bottom: 1px solid {ROW_LINE}; font-size: 13.5px; }}
.trow.th {{ min-height: 0; padding-bottom: 4px; color: {MUTED}; font-size: 12px; }}
.trow.gap {{ display: block; min-height: 0; text-align: center; color: {MUTED}; border: 0; }}
.trow.me {{ background: {SURFACE_2}; border-radius: 8px; }}
.trow .rk {{ color: {MUTED}; text-align: right; }}
.trow .nm {{ overflow-wrap: anywhere; }}
.trow .nm a {{ display: inline-block; padding: 12px 0; }}
.trow .sf {{ text-align: right; font-variant-numeric: tabular-nums; }}
.trow .tb {{ display: grid; grid-template-columns: minmax(0, 1fr) 3.2em; gap: 6px; align-items: center; }}
.trow.th .tb {{ display: block; text-align: right; }}
.trow .tb b {{ text-align: right; font-weight: 600; font-variant-numeric: tabular-nums; }}
.trow .tb .bar-track i {{ position: absolute; left: 0; top: 0; height: 10px; border-radius: 4px; display: block;
  background: {SLATE}; }}
"""

# ---------- step 11d: Week (app/week_render.py). Phone first: nothing scrolls sideways at 390 px ----------

WEEK_CSS = f"""
.wkp .card {{ margin-bottom: 14px; }}
.wkp .pnote.small {{ font-size: 12px; margin: 4px 2px 18px 2px; }}
/* 1. The deadline: the time left in lime, a thin bar of the time gone since the last deadline. */
.wdl .dl {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 10px; }}
.wdl .dl .left {{ font-family: {DISPLAY}; font-weight: 700; font-size: 34px; line-height: 1; color: {LIME}; }}
.wdl .dl span {{ color: {MUTED}; font-size: 13px; }}
.wdl .dlbar {{ height: 4px; margin-top: 10px; }}
.wdl .dlbar i {{ position: absolute; left: 0; top: 0; height: 4px; border-radius: 4px; display: block; background: {SLATE}; }}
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
.skey .k.rng.h {{ width: 16px; height: 6px; }}
.skey .k.dia.w {{ background: {TEXT}; }}
/* 3. The call: the line, the runs (one bar per run from 0), each swap, the captain's ten tiles, R18's lines. */
.callh {{ font-family: {DISPLAY}; font-weight: 700; font-size: 25px; line-height: 1.15; color: {TEXT}; margin: 0 0 6px 0; }}
.runs {{ margin: 12px 0 4px 0; }}
.runs .rhead {{ font-size: 12.5px; color: {MUTED}; margin: 0 0 4px 0; }}
.runs .rnums {{ display: flex; flex-wrap: wrap; justify-content: space-between; gap: 2px 10px; font-size: 13.5px;
  margin: 0 0 6px 0; }}
.runs .rnums span {{ color: {MUTED}; }}
.rplot {{ position: relative; padding: 2px 0; }}
.rplot .rr {{ position: relative; height: 9px; margin: 3px 0; }}
.rplot .rb {{ position: absolute; top: 0; height: 9px; border-radius: 3px; display: block; }}
.rplot .rb.up {{ background: {LIME}; }}
.rplot .rb.dn {{ background: {MAGENTA}; }}
.rplot .rzero {{ position: absolute; top: 0; bottom: 0; border-left: 1px solid {MUTED}; display: block; }}
.rplot .ravg {{ position: absolute; top: -2px; bottom: -2px; border-left: 1.5px dashed {TEXT}; display: block; z-index: 2; }}
.rscale {{ position: relative; height: 14px; font-size: 10.5px; color: {MUTED}; margin-top: 2px; }}
.rscale span {{ position: absolute; top: 0; white-space: nowrap; }}
.rscale span:first-child {{ left: 0; }}
.rscale span:nth-child(2) {{ transform: translateX(-50%); }}
.rscale span:last-child {{ right: 0; }}
.swaps {{ margin: 10px 0 4px 0; }}
.swap {{ padding: 6px 0; border-top: 1px solid {ROW_LINE}; }}
.swap .sw {{ display: grid; grid-template-columns: minmax(0, 9em) minmax(0, 1fr) 2.8em; gap: 8px; align-items: center;
  font-size: 13px; min-height: 28px; }}
.swap .who {{ overflow-wrap: anywhere; color: {MUTED}; }}
.swap .who a {{ color: {TEXT}; }}
.swap .sw b {{ text-align: right; font-variant-numeric: tabular-nums; font-weight: 600; }}
.swap .bar-track i {{ position: absolute; left: 0; top: 0; height: 10px; border-radius: 4px; display: block; }}
.swap .bar-track i.o {{ background: {FAINT}; }}
.swap .bar-track i.n {{ background: {LIME}; }}
.swap .sgain {{ margin: 2px 0 0 0; font-size: 12.5px; color: {MUTED}; }}
.cap {{ margin-top: 10px; }}
.ctiles {{ display: flex; flex-wrap: wrap; gap: 5px; margin: 8px 0 0 0; }}
.ctiles .ct {{ width: 24px; height: 24px; border-radius: 6px; box-sizing: border-box; border: 1.5px solid {FAINT};
  color: {MUTED}; font-family: {DISPLAY}; font-weight: 700; font-size: 13px; line-height: 21px; text-align: center; }}
.ctiles .ct.on {{ background: {TEXT}; border-color: {TEXT}; color: {DARK_TEXT}; }}
.r18 {{ margin: 12px 0 0 0; padding-top: 8px; border-top: 1px solid {LINE}; }}
.r18 p {{ margin: 2px 0; font-size: 12.5px; color: {MUTED}; }}
/* 5. Your lineup: one row per starter, 44 px high; a name, his tags and a second line, then his marks and a number. */
.lrows {{ margin-top: 2px; }}
.lr {{ display: grid; grid-template-columns: minmax(0, 9.5em) minmax(0, 1fr) 2.8em; gap: 8px; align-items: center;
  min-height: {TAP}; border-bottom: 1px solid {ROW_LINE}; font-size: 13.5px; }}
.lr .nm {{ overflow-wrap: anywhere; line-height: 1.25; padding: 4px 0; }}
.lr .nm .sub {{ display: block; color: {MUTED}; font-size: 11.5px; }}
.lr > b {{ text-align: right; font-variant-numeric: tabular-nums; font-weight: 600; }}
.lr.lx {{ min-height: 0; border: 0; }}
.lr.lx .lxs {{ display: flex; justify-content: space-between; font-size: 10.5px; color: {MUTED}; }}
.lt {{ display: inline-block; margin-left: 5px; font-family: {DISPLAY}; font-weight: 700; font-size: 10.5px;
  line-height: 15px; padding: 0 5px; border-radius: {R_PILL}; letter-spacing: 0.4px; vertical-align: 1px; }}
.lt.c {{ background: {TEXT}; color: {DARK_TEXT}; }}
.lt.v {{ border: 1px solid {TEXT}; color: {TEXT}; line-height: 13px; }}
.lt.in {{ background: {LIME}; color: {DARK_TEXT}; }}
.lt.fl {{ background: {AMBER}; color: {DARK_TEXT}; }}
/* 6. After this week: one tile per later week of the plan. */
.atiles {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(58px, 1fr)); gap: 6px; margin: 0 0 6px 0; }}
.atiles .at {{ background: {SURFACE_2}; border-radius: 10px; padding: 6px 6px; min-width: 0; font-size: 12px; }}
.atiles .at b {{ display: block; font-family: {DISPLAY}; font-weight: 700; font-size: 15px; }}
.atiles .at span {{ display: block; overflow-wrap: anywhere; }}
.atiles .at .sub {{ color: {MUTED}; font-size: 11px; }}
.atiles .at .hit {{ display: inline; color: {TEXT}; font-weight: 600; }}  /* on Surface 2: white, the minus sign says it */
.atiles .at .chip {{ display: inline-block; background: {AMBER}; color: {DARK_TEXT}; font-family: {DISPLAY}; font-weight: 700;
  font-size: 11px; line-height: 15px; padding: 0 6px; border-radius: {R_PILL}; margin-right: 4px; }}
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
.rc-grid.rc-g4 {{ grid-template-columns: 76px 62px minmax(0, 1fr) minmax(0, 1fr); }}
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

# ---------- step 11e: Players (app/players_render.py). It lives in the tap component's own style scope (a shadow root),
# so it carries its own card, note and colour classes. Phone first: nothing scrolls sideways at 390 px ----------

MAP_H = "240px"  # the value map's plot (players_view.PLOT_H: the names' overlap rule assumes it)
CELL_W = "20px"  # one cell of the list's strip: 7 cells and a name fit 390 px
PLAYERS_CSS = f"""
.fpl-root {{ font-family: {BODY}; color: {TEXT}; font-variant-numeric: tabular-nums; }}
.fpl-root a {{ color: inherit; }}
.card {{ background: {SURFACE}; border: 1px solid {LINE}; border-radius: {R_CARD}; padding: 14px 16px; margin: 0 0 14px 0; }}
.card > h3 {{ font-family: {DISPLAY}; font-weight: 700; font-size: 14px; letter-spacing: 1.5px; margin: 0; padding: 0;
  text-transform: uppercase; color: {MUTED}; }}
.vsub {{ margin: 2px 0 8px 0; font-size: 12.5px; color: {MUTED}; }}
.vnote {{ margin: 4px 2px 14px 2px; font-size: 13.5px; color: {MUTED}; }}
.note {{ color: {MUTED}; font-size: 12.5px; margin: 8px 0 0 0; line-height: 1.45; }}
.muted {{ color: {MUTED}; }}
.good {{ color: {GOOD}; font-weight: 600; }}
.bad, .floor {{ color: {BAD}; font-weight: 600; }}
/* The key above the map, then the plot: an SVG image (grid, lines) under HTML dots placed in % of the plot. */
.vkey {{ display: flex; flex-wrap: wrap; gap: 4px 12px; font-size: 12px; color: {MUTED}; margin: 0 0 8px 0; }}
.vkey span {{ display: inline-flex; align-items: center; gap: 5px; }}
.vkey .k {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%; box-sizing: border-box; flex: none; }}
.vkey .k.best {{ background: {LIME}; }}
.vkey .k.top {{ background: {TEXT}; }}
.vkey .k.ring {{ border: 2px solid {TEXT}; width: 11px; height: 11px; }}
.vkey .k.back {{ background: {DEEP_SLATE}; }}
.vmap {{ display: grid; grid-template-columns: 28px minmax(0, 1fr); }}
.vy {{ position: relative; font-size: 10.5px; color: {MUTED}; }}
.vy span {{ position: absolute; right: 5px; transform: translateY(-50%); line-height: 1; }}
.vplot {{ position: relative; height: {MAP_H}; }}
.vplot img {{ position: absolute; inset: 0; display: block; width: 100%; height: 100%; }}
.vd {{ position: absolute; width: 14px; height: 14px; transform: translate(-50%, -50%); cursor: pointer; display: block;
  text-decoration: none; }}
.vd::after {{ content: ""; position: absolute; left: 50%; top: 50%; width: 7px; height: 7px; border-radius: 50%;
  transform: translate(-50%, -50%); background: {DEEP_SLATE}; }}
.vd.top, .vd.best, .vd.ring {{ width: 16px; height: 16px; z-index: 2; }}  /* the name next to it is the larger target */
.vd.top::after {{ width: 9px; height: 9px; background: {TEXT}; }}
.vd.best::after {{ width: 9px; height: 9px; background: {LIME}; }}
.vd.ring::after {{ width: 11px; height: 11px; background: {SURFACE}; border: 2px solid {TEXT}; }}
.vl {{ position: absolute; top: 50%; transform: translateY(-50%); white-space: nowrap; font-size: 11px; font-weight: 600;
  line-height: 14px; color: {TEXT}; padding: 0 2px; background: {alpha(SURFACE, 0.8)}; border-radius: 3px; }}
.vl.right {{ left: 16px; }}
.vl.left {{ right: 16px; }}
.vd.ring .vl {{ color: {MUTED}; font-weight: 500; }}
.vx {{ position: relative; height: 15px; margin: 3px 0 0 28px; font-size: 10.5px; color: {MUTED}; }}
.vx span {{ position: absolute; top: 0; transform: translateX(-50%); white-space: nowrap; }}
.vxl {{ margin: 0 0 0 28px; font-size: 10.5px; color: {MUTED}; text-align: center; }}
/* The list: one row per player, 64 px; the name and the value on top, so far and the strip of 7 cells below. */
.lh {{ font-size: 10.5px; color: {MUTED}; border-bottom: 1px solid {LINE}; padding: 0 0 4px 0; }}
.top, .bot {{ display: flex; justify-content: space-between; gap: 8px; }}
.top {{ align-items: flex-start; }}
.bot {{ align-items: center; margin-top: 3px; }}
.pr {{ min-height: 64px; box-sizing: border-box; padding: 6px 0; border-bottom: 1px solid {ROW_LINE}; cursor: pointer; }}
.pr:hover {{ background: {INK}; }}  /* step 11.1b: Ink, so bad text keeps 4.5:1 */
.who {{ min-width: 0; flex: 1 1 auto; }}
.nm {{ font-size: 14px; line-height: 18px; overflow-wrap: anywhere; }}
.nm a.name {{ font-weight: 600; text-decoration: none; }}
.mt {{ font-size: 11.5px; line-height: 15px; color: {MUTED}; overflow-wrap: anywhere; }}
.tg {{ display: inline-block; margin-left: 5px; font-family: {DISPLAY}; font-weight: 700; font-size: 10.5px; line-height: 15px;
  padding: 0 5px; border-radius: {R_PILL}; letter-spacing: 0.4px; vertical-align: 1px; white-space: nowrap; }}
.tg.fl {{ background: {AMBER}; color: {DARK_TEXT}; }}
.tg.pm {{ border: 1px solid {AMBER}; color: {AMBER}; line-height: 13px; }}
.tg.pm.lk {{ border-color: {MUTED}; color: {MUTED}; }}
.vc {{ flex: none; text-align: right; }}
.vc .v {{ display: block; font-family: {DISPLAY}; font-weight: 700; font-size: 22px; line-height: 21px; color: {LIME}; }}
.vc .v.floor {{ font-family: {BODY}; font-size: 12px; line-height: 18px; color: {BAD}; }}
.vc .v.none {{ color: {MUTED}; }}
.vc .cap, .vc .own {{ display: block; font-size: 10.5px; line-height: 13px; color: {MUTED}; white-space: nowrap; }}
.sf {{ min-width: 0; flex: 1 1 auto; font-size: 11.5px; line-height: 15px; color: {MUTED}; overflow-wrap: anywhere; }}
.st {{ display: flex; gap: 2px; flex: none; }}
.c {{ display: inline-block; width: {CELL_W}; height: 18px; line-height: 18px; border-radius: 4px; font-style: normal;
  font-size: 10px; font-weight: 600; text-align: center; box-sizing: border-box; color: {TEXT}; }}
.c.ls {{ border: 1.5px solid {MUTED}; line-height: 15px; margin-right: 3px; }}
.c.ls.h {{ border-color: {LIME}; }}
.c.bl {{ background: {INK}; color: {MUTED}; }}
.pr.off .nm, .pr.off .mt {{ color: {MUTED}; }}
.pr.off .nm a.name {{ font-weight: 500; }}
.sf.news {{ color: {MUTED}; }}
.lkey {{ display: flex; flex-wrap: wrap; gap: 6px 14px; margin: 10px 0 0 0; font-size: 11.5px; color: {MUTED}; }}
.lkey span {{ display: inline-flex; align-items: center; gap: 2px; }}
.lkey .c {{ margin-right: 2px; }}
.lkey .c.ls {{ margin-right: 4px; }}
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

# Step 11e: Players' position filter (All · GK · DEF · MID · FWD): one row, 44 px.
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
{PLAN_CSS}
{RECORD_CSS}
"""
