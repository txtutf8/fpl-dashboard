# Step 5.2: The neon space look

**Result:** the live dashboard gets the look of the design sketch: a dark star-field page, neon cards, and the name FPL·ORBIT. No number, label order, model or saved file changes.

**Status:** Planned (3 Dec 2026). After 6b, before 6b.1 (decided 3 Dec 2026). Dashboard only: `app/`, `.streamlit/config.toml`, the docs and their tests.
Not on the hourly jobs' path, so the dry run does not change. It merges when the tests pass.

**Depends on:** step 5 (the dashboard), 5.1, 6a, 6a.1, 6b (the pitch, the plan strip, the model team tab). Only their Outputs: the HTML they make and the numbers in it.

**The sketch:** `docs/img/step-5.2-sketch.png` (three phone boards: Your team, Model team, Track record; 390 px wide each).
The squads and some numbers in it are examples. Build the look, not the example data.

## Why
- Decided 3 Dec 2026: the dashboard gets a look of its own, after 6b. The sketch was approved the same day.
- The tool is used every week, mostly on a phone. A clear dark look with strong colours makes the key numbers quick to find.

## Rules (read these first)
1. **Only the look changes.** Every number, label and order on every tab stays the same. Two exceptions: the page name (FPL·ORBIT) and two small visuals that show numbers the page already has (chunk 6).
2. **Colour never carries meaning alone.** A good or bad value always has a sign, an arrow or a word too (it has them now: keep them).
3. **Contrast:** text 4.5:1 or more against its own background; a mark that carries meaning (an empty dot, a flag edge) 3:1 or more. A test checks it (Done when).
4. **No animation.** Glows and stars are still. Nothing blinks or moves.
5. **Phone first:** at 390 px the page never scrolls sideways. Wide tables scroll inside their own box, as now.
6. **One place for the look:** every colour, font and radius is a name in `app/style.py` (and the theme in `.streamlit/config.toml`). No colour value elsewhere in `app/` (true today: keep it).

## The look (from the sketch)

### Colours
| Name | Value | Use |
|---|---|---|
| Page | `#07040D` | Page background, under a still star field |
| Card | `#120826` (pitch), `#140A22` (player cards, tiles), `#0F0A1E` to `#1A1408` (tinted per card kind) | Card backgrounds |
| Text | `#F0F0F0` | Body text |
| Muted | `#CBC3FF` | Notes, labels, second lines |
| Line | `#3A2A52` | Borders of plain rows and tabs (decoration only) |
| Faint mark | about `#7B6B95` | Empty dots, "not yet" boxes (3:1 or more: the sketch's `#4A3A62` fails, 2.0:1) |
| Lime `#76EE00` | Good | Good values (+ signs, "better in" dots, our error when it beats FPL's), points on player cards, the selected tab, the IN tag |
| Pink `#FF00AA` | Bad, and the name | Bad values (−4, worse than FPL's), the C badge, the FPL·ORBIT name |
| Yellow `#FFFF00` | Look here | FPL flags (card edge), "▲ tonight" and "▼ tonight", "provisional" |
| Orange `#FD971F` | Problem | The "Check the data" banner (R12), error messages |
| Cyan `#66D9EF` | Neutral highlight | Player-card edges, links, the V badge, names in a move line |
| Purple `#BB77FF` | Frame | The pitch frame, section labels (Bench, Plan) |
| Teal `#33CC99` | Fresh | The data-age pill when the data is fresh |

Lime against pink is the good-against-bad pair. Reason: green against magenta stays apart for colour-blind readers, and the two differ in lightness (2.4:1).
Lime against orange (1.45:1) and cyan against orange (1.32:1) do not. The old rule ("blue against orange, never red against green; colours that must differ also differ in lightness") stays, with these colours.

### Projected-points cells (Projections table)
Four steps that rise in lightness (the same edges as now: below 3.5, 3.5–5, 5–7, 7 and more):
`#0E2A33` (light text), `#145A6B` (light text), `#1F9DB8` (dark text), `#66D9EF` (dark text). Each text colour passes 4.5:1 on its cell (13.2, 6.8, 6.4, 12.3).
The Code session may tune the values. The steps must rise in lightness, and the contrast test must pass.

### Type
- **Bungee** (display): the name, tab and card titles (small, 13 px), big numbers (KPI tiles, points on player cards, the move word "Move", "Save" or "Hold").
- **Space Grotesk** (400, 500, 700): everything else, tables included, with tabular numbers. Inter goes.
- Both from Google Fonts, as the fonts load now. Both are under the SIL Open Font License. No font files in the repo.

### Shapes
- Cards: radius 18 to 24 px, a 1.5 to 2 px neon edge, a soft glow of the same colour (about 20 px, 35 to 45% strength). Glow on cards and the pitch only, never on table cells (slow on phones).
- Player cards: radius 14 px, cyan edge with a small glow; a flagged player's edge is yellow.
- Pills (data age, chips such as "Minutes"): radius 999 px, a 1 px edge, no fill.
- Stars: small still dots of text colour, muted, cyan and purple, in a 390 × 200 px pattern behind the page (CSS only, no image).
- Decor: one planet with a ring at the top right of the header (CSS only, `aria-hidden`). It never covers text or a control. Leave it out if it cannot meet this on a phone.

## Chunks

### 1. Theme and names (`.streamlit/config.toml`, `app/style.py`)
- The theme turns dark: base `dark`, background `#07040D`, secondary background `#140A22`, text `#F0F0F0`, primary lime, border `#3A2A52`, body font Space Grotesk, heading font Bungee.
- Why: Streamlit's own controls (the segmented controls, the toggle, the search box, the season list, the spinner) then match the page without extra CSS.
- `app/style.py` holds the names of the table above. The old light names go.

### 2. Header and tabs
- The header: "FPL·ORBIT" in Bungee, pink, the dot lime, a soft pink glow. The browser tab title is "FPL·ORBIT".
- The data age stays in the header as a pill: teal edge when fresh; the "Check the data" banner stays at the top, with an orange edge (R12: it must stay easy to see).
- The tabs keep their names (Projections, Your team, Model team, Track record). They become pills: the selected one lime with dark text and a glow; the others with a line edge and muted text.
- Why the names stay: the sketch's short names are a separate decision. Change one thing at a time.

### 3. Cards
- Every card is dark with a neon edge. One edge colour per card kind:
  pitch: purple; flag alerts: yellow; the move card: lime when it makes or suggests a move, cyan when it saves or holds; this gameweek so far: cyan; the bar: pink; the price forecast: yellow; why we missed: teal; other cards: line colour.
- Card titles in Bungee, 13 px, in the edge colour.
- Why cyan for "Hold" (the sketch has pink): pink now means "bad", and holding is not bad.

### 4. Pitch, bench and plan strip (`app/pitch.py`, the plan strip)
- The pitch: dark (`#120826`), purple frame, a faint halfway line and centre circle (decor), as the sketch.
- Player cards: dark, cyan edge; FPL's short name in Space Grotesk bold; the points in Bungee, lime. A flagged player: yellow edge.
- Badges: C filled pink with dark text; V dark with a cyan edge. Tags: IN lime with dark text; OUT pink with dark text.
- The bench: the label "Bench" in purple Bungee; its cards as the pitch's, with the order number.
- The plan strip: the fixed week on a lime-tinted row; later weeks plain; a hit (−4) in pink.

### 5. Tables, tiles and bars
- Tables: dark, line-coloured rows, muted headers, the sticky name column on the card colour. The heat cells as above. No glow.
- KPI tiles and totals: the number in Bungee. Ours against FPL's: ours lime when it beats FPL's, pink when it does not; FPL's in text colour.
- The HTML bars of the Track record: ours lime, FPL's faint mark colour.

### 6. Two small visuals from the sketch (numbers the page already has)
- **"Better in N of 10" dots** in the move card: ten dots, N filled lime, the rest empty (faint edge). The text "N of 10" stays next to them. One `role="img"` label with the same words.
- **The bar's six gameweeks** (Track record, GW13 to GW18): six boxes, from step 4.2's result per gameweek (pass, fail or no data). Pass: lime edge; fail: pink edge; no data or not yet scored: dashed faint edge.
  Each box holds its gameweek and the word ("pass", "fail", "no data", or nothing before the results).

## Not in this step
- No new tab, card, number or label. No change to `src/`, `config/` or `data/`.
- No light version and no switch between looks. Reason: a guess about a problem we do not have; `app/style.py` keeps a way back in one file.
- The tab names and the tab order.

## Done when
- [ ] Phone screenshots (390 px) of the four tabs, and one of Projections at 1200 px, in `docs/img/step-5.2-*.png`, with a hand-made team and a scratch copy of the data (no real team ID). Side by side with the sketch in the pull request.
- [ ] At 390 px no tab scrolls sideways (measure the page width as in steps 6a and 6b).
- [ ] A contrast test (`tests/app/`) checks every text colour on every background it is used on in `app/style.py`: 4.5:1 or more; marks that carry meaning: 3:1 or more.
- [ ] A test checks that the four heat steps rise in lightness, and that no colour value is written in `app/` outside `app/style.py`.
- [ ] All tests pass. Tests about text and numbers do not change. Each changed test is about colour or CSS, and the pull request names it with the reason.
- [ ] `docs/design.md` "Look" holds the new table (dated 3 Dec 2026 or the build date); `docs/how-it-works.md` and the status table are updated.
- [ ] After the merge (watch list): the live app on a phone looks like the sketch. If the old theme stays, reboot the app at share.streamlit.io.

## What can go wrong, and how it shows
- **Streamlit renames its inner CSS names** in an update: the tab pills or card styles stop matching. The page falls back to the dark theme of chunk 1, so it stays readable. Use stable selectors (`data-testid`, `data-baseweb`), not generated class names.
- **The fonts do not load:** the page falls back to a plain sans-serif. Names already end in "…", so nothing overflows.
- **Glow slows an old phone:** glow only on cards and the pitch (rule above).
- **A dark page in bright sunlight** is harder to read. Accepted; the contrast rule keeps the text strong.

## Risks
- R7 (spot check): the price, flag, fixture and points of a player must stay as easy to read as now. The screenshots show it.
- R12 (stale data): the "Check the data" banner must stay at the top and easy to see (orange edge).
- No item closes with this step.

## Edge cases
- No group of `docs/edge-cases.md` covers the look. Add a case only if the build finds one (for example a very long name on a player card).
