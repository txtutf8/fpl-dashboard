"""Step 5.2: the look. Every colour, font and radius of the page is a name here (docs/design.md, "Look").

The neon space look of 3 Dec 2026 (docs/steps/step-5.2-neon-look.md): a dark star-field page, neon cards, the name
FPL·ORBIT. Step 5's light look went with it; this file keeps a way back in one place.
Streamlit's own controls (segmented controls, the toggle, the search box, info boxes) take their colours from the theme
in .streamlit/config.toml. No colour value is written anywhere else in app/ (tests/app/test_app_look.py checks it).
Rules: colour never carries meaning alone (a sign, an arrow or a word goes with it); text 4.5:1 or more on its own
background, a mark that carries meaning 3:1 or more (the same test checks every pair below); nothing moves.
"""

from __future__ import annotations

from itertools import product

# ---------- colours ----------

PAGE = "#07040D"  # the page, under a still star field
CARD = "#140A22"  # player cards, tiles, plain cards
PITCH_BG = "#120826"  # the pitch
TEXT = "#F0F0F0"
MUTED = "#CBC3FF"  # notes, labels, second lines
LINE = "#3A2A52"  # borders of plain rows, cards and tabs: decoration only
FAINT = "#7B6B95"  # empty dots, "not yet" boxes, the other bar of a pair: a mark, 3:1 or more (never text)
DARK_TEXT = PAGE  # text on a lime, pink or light fill

LIME = "#76EE00"  # good: + values, "better in" dots, ours when it beats FPL's, points on player cards, the tab, IN
PINK = "#FF00AA"  # bad (−4, worse than FPL's), the C badge, the name
YELLOW = "#FFFF00"  # look here: FPL flags, "▲ tonight" and "▼ tonight", provisional lines
ORANGE = "#FD971F"  # problem: the "Check the data" banner (risk R12), error notes
CYAN = "#66D9EF"  # neutral highlight: player-card edges, the V badge, "hold"
PURPLE = "#BB77FF"  # frame: the pitch, section labels (Bench, Plan)
TEAL = "#33CC99"  # fresh: the data-age pill

GOOD, BAD = LIME, PINK  # the pair that must stay apart: green against magenta, 2.4:1 in lightness
# The direction of a miss (step 5.2 fix, 3 Dec 2026): too high and too low are both errors, so neither colour means
# good or bad. The bias chart and the biggest misses use them; the sign (+, −) and the side say the direction too.
TOO_HIGH, TOO_LOW = CYAN, PURPLE
SELECTED_ROW = "#13230B"  # a tapped row of the projections table (a lime tint, dark enough for pink text)
FIXED_ROW = "#12220A"  # this week's row of the plan strip (a lime tint, dark enough for the pink −4)
COMPARE_BG = "#1E1036"  # the "points per minute" box (a purple tint)

# Card kinds: (edge, background, title colour). One edge colour per kind (step 5.2, chunk 3).
CARDS = {
    "plain": (LINE, CARD, PURPLE),
    "pitch": (PURPLE, PITCH_BG, PURPLE),
    "flag": (YELLOW, "#1A1408", YELLOW),  # FPL flags your players
    "move": (LIME, "#0F1A0A", LIME),  # the move card when it makes or suggests a move
    "hold": (CYAN, "#0A1420", CYAN),  # the move card when it saves or holds: not bad, so not pink
    "live": (CYAN, "#0A1420", CYAN),  # this gameweek so far
    "bar": (PINK, "#1A0A1E", PINK),  # the scoreboard, with the bar
    "price": (YELLOW, "#1A1408", YELLOW),  # FPL's price forecast
    "why": (TEAL, "#0A1A16", TEAL),  # why we missed
    "warn": (ORANGE, "#1A1006", ORANGE),  # "Check the data" (risk R12)
}

# Projected points per cell: below 3.5, 3.5-5, 5-7, 7 and more. The steps rise in lightness.
CELL_EDGES = (3.5, 5.0, 7.0)
HEAT = ("#0E2A33", "#145A6B", "#1F9DB8", "#66D9EF")
HEAT_TEXT = (TEXT, TEXT, DARK_TEXT, DARK_TEXT)


def cell_colours(points: float) -> tuple[str, str]:
    """(background, text colour) of a projected-points cell."""
    step = sum(points >= edge for edge in CELL_EDGES)
    return HEAT[step], HEAT_TEXT[step]


def alpha(colour: str, share: float) -> str:
    """#RRGGBB with an alpha: #RRGGBBAA."""
    return f"{colour}{round(255 * share):02X}"


def glow(colour: str, share: float = 0.4, size: int = 20) -> str:
    """A soft, still glow (box-shadow) of the same colour. Cards and the pitch only, never table cells."""
    return f"0 0 {size}px {alpha(colour, share)}"


# ---------- the pairs the contrast test checks (tests/app/test_app_look.py) ----------

TEXT_COLOURS = (TEXT, MUTED, LIME, PINK, YELLOW, ORANGE, CYAN, PURPLE, TEAL)
BACKGROUNDS = (PAGE, CARD, PITCH_BG, SELECTED_ROW, FIXED_ROW, COMPARE_BG) + tuple(bg for _, bg, _ in CARDS.values())
FILLS = (LIME, PINK, YELLOW)  # the selected tab, the C badge, the IN and OUT tags, the chip tags: dark text on them
# Every text colour on every background (4.5:1), dark text on the fills and each heat step with its own text colour.
TEXT_ON = ([(fg, bg) for fg, bg in product(TEXT_COLOURS, BACKGROUNDS)]
           + [(DARK_TEXT, f) for f in FILLS] + list(zip(HEAT_TEXT, HEAT)))
# Marks that carry meaning (3:1): empty dots and "not yet" boxes, filled dots, pass and fail boxes, player-card edges,
# flag edges and the pitch frame, on each background they sit on.
MARKS = (FAINT, LIME, PINK, CYAN, YELLOW, PURPLE)
MARKS_ON = ([(m, bg) for m, bg in product(MARKS, BACKGROUNDS)]
            + [(TOO_HIGH, LINE), (TOO_LOW, LINE)])  # the bias bars sit on a line-coloured track

# ---------- fonts and radii ----------

FONTS = ("https://fonts.googleapis.com/css2?family=Bungee"
         "&family=Space+Grotesk:wght@400;500;700&display=swap")  # both under the SIL Open Font License
DISPLAY = "'Bungee', 'Space Grotesk', sans-serif"  # the name, card titles, big numbers, points on player cards
BODY = "'Space Grotesk', system-ui, sans-serif"  # everything else, tables included, with tabular numbers
R_CARD, R_TILE, R_PLAYER, R_CELL, R_PILL = "20px", "14px", "14px", "6px", "999px"

# ---------- still stars: a 390 x 200 px pattern behind the page (CSS only, no image) ----------
# No star sits behind text (step 5.2 fix, 3 Dec 2026): a star between two words reads like the "·" separator.
# The main column has a solid page background over its content box, so the stars show only in its padding
# (the band above the header, the side margins, the bottom) and outside it. Text never sits there.
# The last four stars fall in the 16 px side margins of a phone.

STARS = [(18, 22, 1.0, TEXT), (74, 140, 0.8, MUTED), (121, 58, 1.2, CYAN), (168, 176, 0.8, TEXT),
         (214, 12, 0.9, PURPLE), (262, 96, 1.0, MUTED), (305, 160, 1.2, TEXT), (352, 44, 0.8, CYAN),
         (40, 92, 0.7, PURPLE), (192, 120, 0.7, TEXT), (378, 120, 0.9, MUTED), (98, 194, 0.7, CYAN),
         (6, 64, 0.9, CYAN), (11, 168, 0.8, TEXT), (384, 36, 0.9, PURPLE), (381, 186, 0.8, MUTED)]
STAR_FIELD = ", ".join(f"radial-gradient(circle at {x}px {y}px, {alpha(c, 0.7)} 0 {r}px, transparent {r + 0.7}px)"
                       for x, y, r, c in STARS)


def _card_kinds() -> str:
    out = []
    for kind, (edge, bg, title) in CARDS.items():
        shadow = "none" if kind == "plain" else glow(edge)
        out.append(f".card.k-{kind} {{ background: {bg}; border-color: {edge}; box-shadow: {shadow}; "
                   f"--card-bg: {bg}; }}\n.card.k-{kind} > h3 {{ color: {title}; }}")
    return "\n".join(out)


# ---------- the tables: shared by the page and the tap-able table (which lives in its own style scope) ----------

TABLE_CSS = f"""
.scroll {{ overflow-x: auto; -webkit-overflow-scrolling: touch; max-width: 100%; background: var(--card-bg, {CARD});
  border-radius: 12px; }}
table.fpl {{ border-collapse: separate; border-spacing: 0; width: 100%; font-family: {BODY};
  font-size: 13px; color: {TEXT}; font-variant-numeric: tabular-nums; }}
table.fpl th {{ text-align: left; font-weight: 500; color: {MUTED}; font-size: 12px; padding: 6px 6px;
  border-bottom: 1px solid {LINE}; white-space: nowrap; background: var(--card-bg, {CARD}); }}
table.fpl td {{ padding: 6px 6px; border-bottom: 1px solid {LINE}; vertical-align: middle; white-space: nowrap; }}
table.fpl .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
table.fpl .sub {{ display: block; color: {MUTED}; font-size: 11px; font-weight: 400; }}
table.fpl .name {{ font-weight: 700; }}
table.fpl .sticky {{ position: sticky; left: 0; background: var(--card-bg, {CARD}); z-index: 1; }}
table.fpl td.gw {{ text-align: center; min-width: 44px; border-radius: {R_CELL}; border-bottom: 2px solid var(--card-bg, {CARD});
  border-left: 2px solid var(--card-bg, {CARD}); }}
table.fpl td.gw .pts {{ display: block; font-weight: 700; font-variant-numeric: tabular-nums; }}
table.fpl td.gw .opp {{ display: block; font-size: 11px; }}
table.fpl td.blank {{ background: {PAGE}; color: {MUTED}; }}
table.fpl tr.pick {{ cursor: pointer; }}
table.fpl tr.pick:hover td.sticky, table.fpl tr.pick:hover td.plain {{ background: {SELECTED_ROW}; }}
table.fpl tr.selected td.sticky, table.fpl tr.selected td.plain {{ background: {SELECTED_ROW}; }}
table.fpl tr.selected td.sticky {{ box-shadow: inset 3px 0 0 {LIME}; }}
table.fpl tr.off td.sticky, table.fpl tr.off td.plain {{ color: {MUTED}; }}
table.fpl tr.off .name {{ font-weight: 500; }}
table.fpl .news {{ white-space: normal; min-width: 140px; max-width: 190px; }}
table.fpl .floor, .floor {{ color: {BAD}; font-weight: 700; }}
table.fpl .good, .good {{ color: {GOOD}; font-weight: 700; }}
table.fpl .bad, .bad {{ color: {BAD}; font-weight: 700; }}
/* Step 1.9's price marks: "look here" in yellow, the arrow and the word say which way (rule: colour never alone). */
table.fpl .sub.good, table.fpl .sub.bad {{ color: {YELLOW}; font-weight: 500; }}
/* The direction of a miss: not good or bad, so cyan (too high) and purple (too low). The sign says it too. */
table.fpl .toohigh, .toohigh {{ color: {TOO_HIGH}; font-weight: 700; }}
table.fpl .toolow, .toolow {{ color: {TOO_LOW}; font-weight: 700; }}
table.fpl .muted, .muted {{ color: {MUTED}; }}
table.fpl td.wrap {{ white-space: normal; min-width: 80px; }}
table.fpl.spot th {{ white-space: normal; vertical-align: bottom; }}
"""

# ---------- step 6a: the pitch view (app/pitch.py). A row of 5 cards fits 390 px: the cards shrink, never the page ----

PITCH_CSS = f"""
.card.pitch-card {{ background: transparent; border: 0; box-shadow: none; padding: 0; }}
.card.pitch-card > h3 {{ font-size: 22px; color: {TEXT}; margin: 2px 0 8px 2px; line-height: 1.1; }}
.card.pitch-card > .pnote {{ padding: 0 2px; margin: 0 0 10px 0; color: {MUTED}; }}
.pitch {{ position: relative; background: {PITCH_BG}; border: 2px solid {PURPLE}; border-radius: 22px;
  box-shadow: {glow(PURPLE)}; padding: 14px 4px; display: flex; flex-direction: column; gap: 12px; overflow: hidden; }}
.pitch::before {{ content: ""; position: absolute; left: 10px; right: 10px; top: 50%; height: 1px; background: {LINE}; }}
.pitch::after {{ content: ""; position: absolute; left: 50%; top: 50%; width: 84px; height: 84px; margin: -42px 0 0 -42px;
  border: 1px solid {LINE}; border-radius: 50%; }}
.prow {{ position: relative; z-index: 1; display: flex; justify-content: center; gap: 5px; min-width: 0; }}
.pc {{ position: relative; flex: 0 1 72px; min-width: 0; background: {CARD}; border: 1.5px solid {CYAN};
  border-radius: {R_PLAYER}; box-shadow: {glow(CYAN, 0.35, 8)}; padding: 6px 3px 5px 3px; text-align: center;
  font-family: {BODY}; color: {TEXT}; }}
.pc.flag {{ border-color: {YELLOW}; box-shadow: {glow(YELLOW, 0.35, 8)}; }}
.pc.out {{ background: {PAGE}; color: {MUTED}; border-color: {FAINT}; box-shadow: none; }}
.pc .nm {{ font-size: 11.5px; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.pc .pt {{ font-family: {DISPLAY}; font-weight: 400; font-size: 16px; line-height: 1.25; color: {LIME}; }}
.pc.out .pt {{ color: {MUTED}; }}
.pc .badge {{ position: absolute; top: -8px; right: -5px; width: 18px; height: 18px; border-radius: 50%;
  font-family: {DISPLAY}; font-size: 10px; line-height: 16px; border: 1px solid {PINK}; z-index: 2; }}
.pc .badge.c {{ background: {PINK}; color: {DARK_TEXT}; }}
.pc .badge.v {{ background: {CARD}; color: {CYAN}; border-color: {CYAN}; }}
.pc .tag {{ position: absolute; top: -9px; left: 50%; transform: translateX(-50%); background: {PINK}; color: {DARK_TEXT};
  font-family: {DISPLAY}; font-size: 9px; padding: 1px 5px; border-radius: {R_PILL}; letter-spacing: 0.3px; z-index: 2; }}
.pc .tag.in {{ background: {LIME}; }}  /* step 6a.1: the new player */
.pc .ord {{ position: absolute; top: 2px; left: 6px; line-height: 12px; font-size: 9.5px; color: {MUTED}; }}
.bench .pc {{ padding-top: 13px; }}  /* room for the order number above a long name */
.bench {{ padding: 4px 4px 2px 4px; margin-top: 12px; }}
.bench .blbl {{ font-family: {DISPLAY}; color: {PURPLE}; font-size: 13px; margin: 0 0 10px 2px; }}
.pnote {{ font-size: 13.5px; margin: 8px 0 0 0; line-height: 1.45; }}
.pnote.muted {{ font-size: 12.5px; color: {MUTED}; }}
.pnote.warnnote {{ color: {ORANGE}; }}
.card.movebox {{ margin: 14px 0 12px 0; }}
.card.movebox > .pnote.mv {{ margin-top: 0; font-size: 14.5px; }}
table.fpl.moves td, table.fpl.moves th {{ white-space: normal; }}
/* Step 5.2: "better in N of 10" as ten dots (role img); the words stay next to them. */
.dots {{ display: flex; align-items: center; gap: 5px; margin: 10px 0 2px 0; flex-wrap: wrap; }}
.dots .d {{ width: 11px; height: 11px; border-radius: 50%; border: 1.5px solid {FAINT}; box-sizing: border-box; }}
.dots .d.on {{ background: {LIME}; border-color: {LIME}; }}
.dots .dtxt {{ margin-left: 6px; color: {MUTED}; font-size: 12.5px; }}
/* Step 6b: the plan strip, one row per gameweek. The text wraps, so 390 px never scrolls sideways. */
.plan {{ margin-top: 12px; padding: 0 2px; }}
.plan .plbl {{ font-family: {DISPLAY}; color: {PURPLE}; font-size: 13px; margin: 0 0 6px 4px; }}
.plan .wk {{ display: grid; grid-template-columns: 74px minmax(0, 1fr); gap: 8px; align-items: start;
  padding: 6px 6px; border-top: 1px solid {LINE}; font-size: 13px; line-height: 1.4; }}
.plan .wk.fixed {{ background: {FIXED_ROW}; border: 1px solid {alpha(LIME, 0.5)}; border-radius: 10px; }}
.plan .wk .g {{ font-weight: 700; }}
.plan .wk .st {{ display: block; font-size: 11px; font-weight: 400; color: {MUTED}; }}
.plan .wk.fixed .st {{ color: {LIME}; font-weight: 700; }}
.plan .wk .mv {{ font-weight: 700; overflow-wrap: anywhere; }}
.plan .wk .mv.save {{ font-weight: 500; color: {MUTED}; }}
.plan .wk .hit {{ color: {BAD}; font-weight: 700; white-space: nowrap; }}
.plan .wk .meta {{ display: block; color: {MUTED}; font-size: 12px; overflow-wrap: anywhere; }}
/* Step 6b.1: a chip tag (WC, FH, BB, TC) on a week of the plan: look here (yellow), the word goes with it. */
.plan .wk .chip {{ display: inline-block; background: {YELLOW}; color: {DARK_TEXT}; font-family: {DISPLAY};
  font-size: 10px; line-height: 15px; padding: 0 6px; border-radius: {R_PILL}; margin-right: 6px; }}
.pnote.chipnote {{ color: {TEXT}; }}
.sr {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }}
"""

# ---------- Streamlit's own parts: stable selectors only (data-testid, role, aria), never generated class names ----

STREAMLIT_CSS = f"""
.stApp {{ background-color: {PAGE}; background-image: {STAR_FIELD}; background-size: 390px 200px; }}
[data-testid="stHeader"] {{ background: transparent; }}
/* No star behind text: the main column is solid over its content box; stars show only in its padding. */
[data-testid="stMainBlockContainer"] {{ background-color: {PAGE}; background-clip: content-box; }}
[data-testid="stCaptionContainer"] {{ color: {MUTED}; }}
/* The tabs as pills. Four fit one row at 390 px; on a narrower phone they wrap to a second row, never sideways. */
[data-testid="stTabs"] [role="tablist"] {{ gap: 4px; flex-wrap: wrap; border: 0; padding: 4px 1px 10px 1px;
  overflow: visible; }}
[data-testid="stTabs"] [role="tablist"]::after {{ display: none; }}
[data-testid="stTab"] {{ border: 1px solid {LINE}; border-radius: {R_PILL}; padding: 6px 8px; height: auto;
  color: {MUTED}; background: transparent; margin: 0; }}
[data-testid="stTab"] p {{ font-family: {BODY}; font-weight: 500; font-size: 12px; color: inherit; margin: 0;
  white-space: nowrap; }}
[data-testid="stTab"][aria-selected="true"] {{ background: {LIME}; border-color: {LIME}; color: {DARK_TEXT};
  box-shadow: {glow(LIME, 0.45, 16)}; }}
[data-testid="stTab"][aria-selected="true"] p {{ font-weight: 700; }}
[data-testid="stTab"] .react-aria-SelectionIndicator {{ display: none; }}
"""

PAGE_CSS = f"""
@import url('{FONTS}');
{STREAMLIT_CSS}
.block-container {{ padding-top: 3.2rem; padding-left: 1rem; padding-right: 1rem; max-width: 1200px; }}
h1, h2, h3, h4, .hd {{ font-family: {BODY} !important; font-weight: 700 !important; color: {TEXT}; }}
.card {{ background: {CARD}; border: 1.5px solid {LINE}; border-radius: {R_CARD}; padding: 14px 16px; margin-bottom: 14px;
  color: {TEXT}; font-family: {BODY}; --card-bg: {CARD}; }}
.card > h3 {{ font-family: {DISPLAY} !important; font-weight: 400 !important; font-size: 13px; letter-spacing: 0.4px;
  margin: 0 0 8px 0; padding: 0; text-transform: uppercase; }}
{_card_kinds()}
.card .note {{ color: {MUTED}; font-size: 12.5px; margin: 6px 0 0 0; line-height: 1.4; }}
.card .note.prov, .note.prov {{ border-left: 3px solid {YELLOW}; padding-left: 8px; color: {TEXT}; }}
.muted {{ color: {MUTED}; }}
/* The header: the name, the data-age pill, the line under it and one still planet (aria-hidden, in its own cell, so it
   never covers text or a control). */
.hdr {{ display: grid; grid-template-columns: minmax(0, 1fr) auto; grid-template-areas: "title pill" "sub planet";
  column-gap: 10px; align-items: center; margin-bottom: 4px; padding-top: 6px; }}
.title {{ grid-area: title; font-family: {DISPLAY}; font-size: 30px; line-height: 1.1; color: {PINK}; margin: 0;
  text-shadow: 0 0 14px {alpha(PINK, 0.55)}; white-space: nowrap; }}
.title .dot {{ color: {LIME}; text-shadow: 0 0 10px {alpha(LIME, 0.6)}; }}
.pill {{ display: inline-block; border: 1px solid {LINE}; border-radius: {R_PILL}; padding: 4px 10px; font-family: {BODY};
  font-size: 12px; color: {TEXT}; white-space: nowrap; }}
.hdr .pill {{ grid-area: pill; justify-self: end; }}
.pill.fresh {{ border-color: {TEAL}; color: {TEAL}; }}
.pill.stale {{ border-color: {ORANGE}; color: {ORANGE}; }}
.subtitle {{ grid-area: sub; color: {MUTED}; font-size: 13.5px; margin: 6px 0 6px 0; font-family: {BODY}; }}
.planet {{ grid-area: planet; position: relative; width: 64px; height: 44px; }}
.planet::before {{ content: ""; position: absolute; left: 14px; top: 4px; width: 36px; height: 36px; border-radius: 50%;
  background: radial-gradient(circle at 35% 35%, {alpha(PINK, 0.95)}, {alpha(PURPLE, 0.85)} 75%);
  box-shadow: {glow(PINK, 0.4, 14)}; }}
.planet::after {{ content: ""; position: absolute; left: 2px; top: 17px; width: 58px; height: 10px; border-radius: 50%;
  border: 2px solid {YELLOW}; transform: rotate(-14deg); }}
.tiles {{ display: flex; gap: 8px; flex-wrap: wrap; }}
.tile {{ flex: 1 1 90px; background: transparent; border: 1px solid {LINE}; border-radius: {R_TILE}; padding: 8px 10px; }}
.tile.good {{ border-color: {GOOD}; }}
.tile.bad {{ border-color: {BAD}; }}
.tile .lbl {{ color: {MUTED}; font-size: 12px; }}
.tile .val {{ font-family: {DISPLAY}; font-size: 19px; line-height: 1.3; color: {TEXT}; }}
.tile .val.good {{ color: {GOOD}; font-weight: 400; }}
.tile .val.bad {{ color: {BAD}; font-weight: 400; }}
.tile .sub {{ color: {MUTED}; font-size: 11px; }}
.kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 8px; margin-bottom: 14px; }}
.kpi {{ background: {CARD}; border: 1.5px solid {LINE}; border-radius: {R_TILE}; padding: 12px 14px; }}
.kpi .lbl {{ color: {MUTED}; font-size: 12.5px; }}
.kpi .val {{ font-family: {DISPLAY}; font-size: 24px; line-height: 1.3; color: {TEXT}; }}
.kpi .val .good, .kpi .val .bad {{ font-weight: 400; }}
.kpi .sub {{ color: {MUTED}; font-size: 12px; }}
.bar-track {{ background: {LINE}; border-radius: 4px; height: 10px; width: 100%; position: relative; }}
.bar-fill {{ height: 10px; border-radius: 4px; }}
.legend {{ display: flex; align-items: center; gap: 6px; font-size: 12px; color: {MUTED}; flex-wrap: wrap;
  font-family: {BODY}; }}
.legend .sw {{ width: 22px; height: 12px; border-radius: 3px; display: inline-block; }}
.total {{ display: flex; justify-content: space-between; align-items: baseline; }}
.total .val {{ font-family: {DISPLAY}; font-size: 30px; color: {LIME}; }}
.compare {{ background: {COMPARE_BG}; border-radius: 12px; padding: 10px 12px; font-size: 13px; }}
.cal {{ display: flex; gap: 10px; align-items: flex-end; height: 170px; padding-top: 20px; }}
.cal .grp {{ flex: 1; display: flex; flex-direction: column; align-items: center; height: 100%; justify-content: flex-end; }}
.cal .pair {{ display: flex; gap: 3px; align-items: flex-end; width: 100%; justify-content: center; flex: 1; }}
.cal .b {{ width: 40%; max-width: 26px; border-radius: 3px 3px 0 0; }}
.cal .diff {{ font-size: 11px; color: {MUTED}; height: 16px; }}
.cal .lbl {{ font-size: 12px; color: {MUTED}; margin-top: 4px; }}
.diverge {{ display: grid; grid-template-columns: 40px 1fr 116px; gap: 6px; align-items: center; font-size: 13px;
  margin: 4px 0; }}
.diverge .axis {{ position: relative; height: 14px; background: {LINE}; border-radius: 4px; }}
.diverge .mid {{ position: absolute; left: 50%; top: -3px; bottom: -3px; width: 2px; background: {MUTED}; }}
.reason {{ display: grid; grid-template-columns: minmax(0, 11.5em) 1fr 3em; gap: 8px; align-items: center;
  font-size: 13px; margin: 5px 0; }}
.reason span {{ overflow-wrap: anywhere; }}
.reason b {{ text-align: right; font-variant-numeric: tabular-nums; }}
/* Step 5.2: the bar's six gameweeks. Pass: lime edge; fail: pink edge; no data or not scored yet: a dashed faint edge.
   The word in each box says which (rule: colour never alone). */
.gwbar {{ display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 6px; margin: 8px 0 4px 0; }}
.gwbar .gwb {{ border: 1.5px dashed {FAINT}; border-radius: 10px; padding: 5px 2px; text-align: center; min-width: 0; }}
.gwbar .gwb b {{ display: block; font-family: {DISPLAY}; font-weight: 400; font-size: 11px; color: {MUTED}; }}
.gwbar .gwb span {{ display: block; font-size: 11.5px; min-height: 16px; color: {MUTED}; }}
.gwbar .gwb.pass {{ border: 1.5px solid {GOOD}; }}
.gwbar .gwb.pass span {{ color: {GOOD}; font-weight: 700; }}
.gwbar .gwb.fail {{ border: 1.5px solid {BAD}; }}
.gwbar .gwb.fail span {{ color: {BAD}; font-weight: 700; }}
/* The stale-data banner (risk R12): orange, at the top. FPL's flags on your players: yellow. */
.warn {{ background: {CARDS["warn"][1]}; border: 2px solid {ORANGE}; border-radius: {R_CARD}; padding: 12px 16px;
  margin: 4px 0 14px 0; color: {TEXT}; font-family: {BODY}; font-size: 14px; box-shadow: {glow(ORANGE)}; }}
.warn .warn-title {{ font-family: {DISPLAY}; color: {ORANGE}; font-size: 13px; letter-spacing: 0.4px; margin: 0 0 6px 0;
  text-transform: uppercase; }}
.warn.flags {{ background: {CARDS["flag"][1]}; border-color: {YELLOW}; box-shadow: {glow(YELLOW, 0.35)}; }}
.warn.flags .warn-title {{ color: {YELLOW}; }}
.warn ul {{ margin: 0; padding-left: 18px; }}
.warn li {{ margin: 2px 0; line-height: 1.4; }}
.warn .note {{ color: {MUTED}; font-size: 12.5px; margin: 6px 0 0 0; }}
{TABLE_CSS}
{PITCH_CSS}
"""
