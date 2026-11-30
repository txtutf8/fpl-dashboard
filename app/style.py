"""Step 5: colours and CSS. The values come from docs/design.md, "Look"."""

BACKGROUND = "#F4F5F7"
CARD = "#FFFFFF"
TEXT = "#15171B"
MUTED = "#5B616B"
LINE = "#E3E5E9"
ACCENT = "#0F766E"
ACCENT_LIGHT = "#DCEFEC"
BLUE = ["#EFF4FF", "#BFDBFE", "#60A5FA", "#1E40AF"]  # good / high, light to dark
ORANGE = "#FDBA74"
ORANGE_DARK = "#9A3412"

# Projected points per cell: below 3.5, 3.5-5, 5-7, 7 and more (design: "Cell colours").
CELL_EDGES = (3.5, 5.0, 7.0)


def cell_colours(points: float) -> tuple[str, str]:
    """(background, text colour) of a projected-points cell."""
    if points >= CELL_EDGES[2]:
        return BLUE[3], "#FFFFFF"
    if points >= CELL_EDGES[1]:
        return BLUE[2], TEXT
    if points >= CELL_EDGES[0]:
        return BLUE[1], TEXT
    return BLUE[0], TEXT


FONTS = ("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700"
         "&family=Space+Grotesk:wght@500;700&display=swap")

# Shared by the page and the tap-able table (which lives in its own style scope).
TABLE_CSS = f"""
.scroll {{ overflow-x: auto; -webkit-overflow-scrolling: touch; max-width: 100%; background: {CARD}; border-radius: 12px; }}
table.fpl {{ border-collapse: separate; border-spacing: 0; width: 100%; font-family: Inter, sans-serif;
  font-size: 13px; color: {TEXT}; }}
table.fpl th {{ text-align: left; font-weight: 600; color: {MUTED}; font-size: 12px; padding: 6px 6px;
  border-bottom: 1px solid {LINE}; white-space: nowrap; background: {CARD}; }}
table.fpl td {{ padding: 6px 6px; border-bottom: 1px solid {LINE}; vertical-align: middle; white-space: nowrap; }}
table.fpl .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
table.fpl .sub {{ display: block; color: {MUTED}; font-size: 11px; font-weight: 400; }}
table.fpl .name {{ font-weight: 600; }}
table.fpl .sticky {{ position: sticky; left: 0; background: {CARD}; z-index: 1; }}
table.fpl td.gw {{ text-align: center; min-width: 44px; border-radius: 6px; border-bottom: 2px solid {CARD};
  border-left: 2px solid {CARD}; }}
table.fpl td.gw .pts {{ display: block; font-weight: 600; font-variant-numeric: tabular-nums; }}
table.fpl td.gw .opp {{ display: block; font-size: 11px; opacity: 0.85; }}
table.fpl td.blank {{ background: {BACKGROUND}; color: {MUTED}; }}
table.fpl tr.pick {{ cursor: pointer; }}
table.fpl tr.pick:hover td.sticky, table.fpl tr.pick:hover td.plain {{ background: {ACCENT_LIGHT}; }}
table.fpl tr.selected td.sticky, table.fpl tr.selected td.plain {{ background: {ACCENT_LIGHT}; }}
table.fpl tr.off td.sticky, table.fpl tr.off td.plain {{ color: {MUTED}; }}
table.fpl tr.off .name {{ font-weight: 500; }}
table.fpl .news {{ white-space: normal; min-width: 140px; max-width: 190px; }}
table.fpl .floor {{ color: {ORANGE_DARK}; font-weight: 600; }}
table.fpl .good {{ color: {BLUE[3]}; font-weight: 600; }}
table.fpl .bad {{ color: {ORANGE_DARK}; font-weight: 600; }}
table.fpl td.wrap {{ white-space: normal; min-width: 80px; }}
table.fpl.spot th {{ white-space: normal; vertical-align: bottom; }}
"""

PAGE_CSS = f"""
@import url('{FONTS}');
.stApp {{ background: {BACKGROUND}; }}
.block-container {{ padding-top: 3.2rem; padding-left: 1rem; padding-right: 1rem; max-width: 1200px; }}
h1, h2, h3, h4, .hd {{ font-family: 'Space Grotesk', sans-serif !important; font-weight: 700 !important; color: {TEXT}; }}
.card {{ background: {CARD}; border-radius: 12px; padding: 14px 16px; margin-bottom: 12px; color: {TEXT};
  font-family: Inter, sans-serif; box-shadow: none; }}
.card h3 {{ font-size: 17px; margin: 0 0 4px 0; padding: 0; }}
.card .note {{ color: {MUTED}; font-size: 12.5px; margin: 6px 0 0 0; line-height: 1.4; }}
.muted {{ color: {MUTED}; }}
.title {{ font-family: 'Space Grotesk', sans-serif; font-weight: 700; font-size: 28px; color: {TEXT}; margin: 0; }}
.subtitle {{ color: {MUTED}; font-size: 14px; margin: 2px 0 6px 0; font-family: Inter, sans-serif; }}
.tiles {{ display: flex; gap: 8px; flex-wrap: wrap; }}
.tile {{ flex: 1 1 90px; background: {BACKGROUND}; border-radius: 10px; padding: 8px 10px; }}
.tile .lbl {{ color: {MUTED}; font-size: 12px; }}
.tile .val {{ font-family: 'Space Grotesk', sans-serif; font-weight: 700; font-size: 20px; }}
.tile .sub {{ color: {MUTED}; font-size: 11px; }}
.kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 8px; }}
.kpi {{ background: {CARD}; border-radius: 12px; padding: 12px 14px; }}
.kpi .lbl {{ color: {MUTED}; font-size: 12.5px; }}
.kpi .val {{ font-family: 'Space Grotesk', sans-serif; font-weight: 700; font-size: 26px; color: {TEXT}; }}
.kpi .sub {{ color: {MUTED}; font-size: 12px; }}
.bar-track {{ background: {BACKGROUND}; border-radius: 4px; height: 10px; width: 100%; position: relative; }}
.bar-fill {{ height: 10px; border-radius: 4px; }}
.legend {{ display: flex; align-items: center; gap: 6px; font-size: 12px; color: {MUTED}; flex-wrap: wrap; }}
.legend .sw {{ width: 22px; height: 12px; border-radius: 3px; display: inline-block; }}
.total {{ display: flex; justify-content: space-between; align-items: baseline; }}
.total .val {{ font-family: 'Space Grotesk', sans-serif; font-weight: 700; font-size: 34px; color: {ACCENT}; }}
.compare {{ background: {ACCENT_LIGHT}; border-radius: 10px; padding: 10px 12px; font-size: 13px; }}
.cal {{ display: flex; gap: 10px; align-items: flex-end; height: 170px; padding-top: 20px; }}
.cal .grp {{ flex: 1; display: flex; flex-direction: column; align-items: center; height: 100%; justify-content: flex-end; }}
.cal .pair {{ display: flex; gap: 3px; align-items: flex-end; width: 100%; justify-content: center; flex: 1; }}
.cal .b {{ width: 40%; max-width: 26px; border-radius: 3px 3px 0 0; }}
.cal .diff {{ font-size: 11px; color: {MUTED}; height: 16px; }}
.cal .lbl {{ font-size: 12px; color: {MUTED}; margin-top: 4px; }}
.diverge {{ display: grid; grid-template-columns: 40px 1fr 116px; gap: 6px; align-items: center; font-size: 13px;
  margin: 4px 0; }}
.diverge .axis {{ position: relative; height: 14px; background: {BACKGROUND}; border-radius: 4px; }}
.diverge .mid {{ position: absolute; left: 50%; top: -3px; bottom: -3px; width: 2px; background: {MUTED}; }}
.reason {{ display: grid; grid-template-columns: minmax(0, 11.5em) 1fr 3em; gap: 8px; align-items: center;
  font-size: 13px; margin: 5px 0; }}
.reason span {{ overflow-wrap: anywhere; }}
.reason b {{ text-align: right; font-variant-numeric: tabular-nums; }}
.warn {{ background: {CARD}; border-left: 4px solid {ORANGE}; border-radius: 12px; padding: 10px 14px;
  margin: 4px 0 12px 0; color: {TEXT}; font-family: Inter, sans-serif; font-size: 14px; }}
.warn .warn-title {{ color: {ORANGE_DARK}; font-weight: 700; margin: 0 0 4px 0; }}
.warn ul {{ margin: 0; padding-left: 18px; }}
.warn li {{ margin: 2px 0; line-height: 1.4; }}
.warn .note {{ color: {MUTED}; font-size: 12.5px; margin: 6px 0 0 0; }}
{TABLE_CSS}
"""
