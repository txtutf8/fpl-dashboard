# Step 5.2: The neon space look

**Result:** the live dashboard gets the look of the design sketch: a dark star-field page, neon cards, and the name FPL·ORBIT. No number, label order, model or saved file changes.

**Status:** Built (3 Dec 2026). Done after the live app check on a phone (watch list). Eighteen changes to accept: see "Changes to accept" below.
Planned 3 Dec 2026: after 6b, before 6b.1. Dashboard only: `app/`, `.streamlit/config.toml`, the docs and their tests.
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
- [x] Phone screenshots (390 px) of the four tabs, and one of Projections at 1200 px, in `docs/img/step-5.2-*.png`, with a hand-made team and a scratch copy of the data (no real team ID). Side by side with the sketch in the pull request.
- [x] At 390 px no tab scrolls sideways (measure the page width as in steps 6a and 6b). Built: the page width is 390 on all four tabs, and no element passes the right edge (outside the tables' own scroll box).
- [x] A contrast test (`tests/app/`) checks every text colour on every background it is used on in `app/style.py`: 4.5:1 or more; marks that carry meaning: 3:1 or more.
- [x] A test checks that the four heat steps rise in lightness, and that no colour value is written in `app/` outside `app/style.py`.
- [x] All tests pass. Tests about text and numbers do not change. Each changed test is about colour or CSS, and the pull request names it with the reason.
  Built: two changed tests. `test_app_page.py` checks the new page name FPL·ORBIT (rule 1's exception); `test_app_projections.py` checks the four new heat colours.
- [x] `docs/design.md` "Look" holds the new table (dated 3 Dec 2026 or the build date); `docs/how-it-works.md` and the status table are updated.
- [ ] After the merge (watch list): the live app on a phone looks like the sketch. If the old theme stays, reboot the app at share.streamlit.io.

## Changes to accept (built 3 Dec 2026)
The build follows the rules above. These points differ from the plan or add to it. Each has its reason.
1. **The move word is not in Bungee.** The move line is one sentence that tests read. Reason: a split line breaks the text tests (rule 1).
2. **A miss's direction has its own two colours** (review, 3 Dec 2026): too high = cyan, too low = purple (`TOO_HIGH`, `TOO_LOW` in `app/style.py`), in the bias chart and Biggest misses. Their notes name them: "Purple to the left = too low. Cyan to the right = too high." and "+ cyan = too high, − purple = too low."
   Reason: a miss either way is an error, so lime (good) and pink (bad) said something false. The signs stay. Cyan and purple differ in lightness (1.8:1); the side and the sign say the direction too.
   The other good and bad colours stay (luck score, negative points, chips left, the tiles). A test checks both lists (`test_the_bias_chart_and_the_misses_use_the_direction_colours`).
3. **"Provisional" shows as a yellow left edge** on the provisional lines (Your team, Model team), not as a yellow word. The "so far" card is cyan (chunk 3). Reason: the word sits inside a sentence that tests read.
4. **The pill has two colours.** Teal when the data check finds nothing; orange when it warns (the banner shows too). Reason: a teal "fresh" pill above an orange banner says two things.
5. **The data age moved into the pill** ("Data saved 1 min ago"). The subtitle keeps "Data updated after GWnn". Reason: the sketch shows the age in the pill. The words are the same.
6. **The tab CSS uses react-aria names** (`role="tablist"`, `aria-selected`), not `data-baseweb`. Reason: Streamlit 1.67 builds tabs with react-aria; baseweb tabs are gone. Both kinds are stable names, not generated classes.
7. **Tab pills are Space Grotesk 12 px, not Bungee.** Reason: in Bungee the four names need two rows at 390 px. In Space Grotesk they fit one row (right edge 366 of 390). Below 375 px they wrap to two rows, with no sideways scroll.
8. **Card titles are uppercase through CSS.** Plain cards have purple titles (the line colour is too faint for text). Reason: the sketch has uppercase titles; the HTML text stays the same.
9. **The Scoreboard is the pink "bar" card.** Reason: the bar lives in the Scoreboard; it has no card of its own.
10. **Bar colours by chart.** Calibration: projected lime, actual faint. Why we missed: lime bars in a teal card. The panel bars: cyan, negative values pink. Reason: lime and faint follow chunk 5; the panel bars show no good or bad.
11. **Price marks keep their class names** (`sub good`, `sub bad`) and become yellow by CSS. Reason: "▲ tonight" and "▼ tonight" are "look here" (yellow), not good or bad. The arrows and words carry the meaning.
12. **The two row tints are very dark lime** (selected player `#13230B`, fixed plan week `#12220A`), and the fixed week has a lime edge. Reason: pink text and the faint mark need 4.5:1 and 3:1 on them. Lighter lime tints failed the contrast test (4.4:1 and 2.9:1).
13. **The opponent line in a heat cell loses its 0.85 opacity.** Reason: the contrast test checks full colours. With opacity, the text blends into the cell, so its real contrast is lower than the tested value.
14. **Streamlit's own boxes:** info boxes cyan, warning and error boxes orange (theme colours). Reason: one meaning per colour; red is not in the palette.
15. **The model team's tiles get no tone.** Reason: they compare three teams, not ours against FPL's projection.
16. **Ties in the tiles:** an error is lime only when it is strictly lower than FPL's. The top 20 and the captain are lime on a tie. Reason: the bar uses "at least FPL's" for these two.
17. **Bungee has capitals only.** "£14.3m" in a tile shows as "£14.3M". Reason: the font has no small letters. The text is the same.
18. **No star behind text** (review, 3 Dec 2026). The main column has a solid page background over its content box. The stars show only in its padding: the band above the header, the 16 px side margins (four stars sit there on a phone) and the bottom.
   Reason: a star between two words read like the "·" separator ("how the·number", "updated·after"). The header got 6 px of top padding: the line box of FPL·ORBIT reached 4 px into the star band.
   Checked at 390 px on the four tabs: every visible text box lies inside the solid column (0 outside; text in a table's own scroll box counts only where you can see it). A test checks the CSS (`test_no_star_behind_text`).

## Edge cases (built)
- A long name on a player card ends in "…" (as before). Tested at 390 px with "B.Fernandes" and "Gibbs-White".
- Below 375 px the tab pills take two rows. No sideways scroll.
- A star between two words reads like the "·" separator. Fixed: no star behind text (change 18).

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
