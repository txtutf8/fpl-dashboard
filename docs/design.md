# Dashboard design

This file describes what the dashboard must look like and show. Build the dashboard to match it.
It comes from the design canvas "FPL·ORBIT layout options" in claude.ai, page "Rethink · Forecast" (decided 4 Dec 2026).
Code sessions cannot open the canvas. Use this file instead.

**Status (5 Dec 2026):** the lean electric design is decided: one answer per screen, a fifth tab Advanced, and electric colours. See "Lean electric", below, and its pictures in `docs/design/lean-electric/`.
It wins where it differs from the Forecast sections. Steps 11a to 11f are built in the Forecast look; step 11g (Record) is never built.
The PM decided its 10 open points and split it into seven steps, 11.1a to 11.1g (5 Dec 2026): see "Lean electric: decisions on the open points", below, and `docs/steps/README.md`.
Step 11.1c (5 Dec 2026) built Record lean, Spot check and Back-test by season. The appendix's parts "Tab 2: Track record" and the card "Model team: points" are deleted: Record's rows hold their numbers.
Step 11.1d (5 Dec 2026) built Week lean and The call: 10 runs. "As built in step 11d" now names the parts that are gone; what is built is under "Screen: Week (lean)" and in `docs/how-it-works.md`, "Step 11.1d".
Step 11.1e (5 Dec 2026) built Player lean and its three Advanced screens: 20 matches like this one, How the points build up and Minutes. "Screen: Player" (step 11c) now names the parts that are gone; what is built is under "Screen: Player (lean)" and in `docs/how-it-works.md`, "Step 11.1e".
Step 11.1f (5 Dec 2026) built Players lean and its three Advanced screens: Points per extra £m, Hot and cold and Price tonight. Record's row "Price forecast" moved into Price tonight (lean decision 10). "Screen: Players" (step 11e) now names the parts that are gone; what is built is under "Screen: Players (lean)" and in `docs/how-it-works.md`, "Step 11.1f".
Step 11.1g (5 Dec 2026) built Plan lean and Squad lanes. **The lean build is done:** the five tabs are lean and all ten Advanced screens are built. "Screen: Plan" (step 11f) now names the parts that are gone; what is built is under "Screen: Plan (lean)", "Advanced: Squad lanes" and in `docs/how-it-works.md`, "Step 11.1g".
The appendix is gone. Its last part, the words that Week's fold-outs and Plan's small print still use, is now the section "Words kept from Version 1".
**Status (6 Dec 2026):** the finished version: every desk in place before the quant work. See "The finished version (decided 6 Dec 2026)", below.

**Status (4 Dec 2026):** the Forecast design is decided. Steps 11a to 11f are built: the new data, the look, the header and the four sections, the Player page, Week, Players and Plan.
Record still showed today's tab, and Plan kept the model team's points card until Record was rebuilt (decision 7; step 11.1c did it, 5 Dec 2026). An appendix described what was left of today's app.
Each build step deleted the part of the appendix it replaced, in the same pull request. Step 11.1g (5 Dec 2026) deleted the last part and moved the words still in use to "Words kept from Version 1".
The build is seven steps, 11a to 11g, after step 6b.1 (decided 4 Dec 2026). See "Decisions on the open points" and `docs/steps/README.md`.

## Lean electric (decided 5 Dec 2026)
This section wins where it differs from the Forecast sections below. The Forecast rules it does not change still hold: general rules, visual grammar, words, data rules, decisions 1 to 11.

### Pictures, 1:1
The folder `docs/design/lean-electric/` holds every lean screen as it must look. Build each screen to match its picture.
- `NN-name.png`: the screen at 390 px wide, taken at 2× (780 px). Halve every distance you measure.
- `NN-name.html`: the same screen as plain HTML and CSS. Read it for exact sizes, spacing, fonts and radii.
  It holds colour values, so never copy it into `app/`: use the names in `app/style.py` (the colour test fails otherwise).
  Its rings and icons are inline `<svg>`. In the app they are SVG images (`<img>` with an SVG data address), because `st.html` removes inline `<svg>` (general rules).
- The pictures come from the design canvas "FPL·ORBIT layout options", page 4 "Lean · electric, legible" (5 Dec 2026). Code sessions cannot open the canvas: use the pictures.
- The fonts are the app's: Barlow Condensed 500, 600, 700 and 700 italic; Inter 400, 500, 600.
- The numbers are examples from 4 and 5 Dec 2026. Build from real data. Small gaps between screens are rounding (Haaland's next 6: 28.7 on Week, 28.6 on Player).
- The squads are made from public data: FPL's numbers team (`data/model_team/fpl/`) and the GW13 test squads. Never a real manager's team.
- Where a rule below and a picture differ, the rule wins for data and words, and the picture wins for look and spacing. Report each difference in the pull request.

### Why (5 Dec 2026)
- The Forecast screens show too much at once. On the canvas, Record is 2,600 px high: about four phone screens for one question ("is the model any good?").
- **The rule: one answer per screen.** Each screen opens with one answer. A few rows explain it. The detail is one tap away, on a fifth tab: Advanced.
- Ideas from other apps (5 Dec 2026):
  - PrizePicks: one big number per player card, and a "Last 5 games" chart on each card. The colours: near-black and violet, with neon green, yellow and red.
  - Sleeper: each player's projected points next to the points he scored; a tap on a score shows how he earned it.
  - Oura and Withings: one score on top, made of a few parts, each part a row you can open.
  - Withings also shows the risk: users complained that measurements got "hidden in various places" after a redesign. So each screen names its Advanced screens in one row.
- Kept from the Forecast design: the call, last week, your team's three views, the value map, the plan, every part of Record, and the marks for expected and scored.

### The look: electric (5 Dec 2026)
Only the values in `app/style.py` change. The names stay, so the screens of steps 11b to 11f change colour with no other change.
Three names are new: `SURFACE_HERO`, `VIOLET` and `VIOLET_FILL`. Keep the test that no colour value is written anywhere else in `app/`.
`tests/app/test_app_look.py` reads the table of the section "The look: Forecast". The step that builds this look moves that test to the table below.

| Name in `app/style.py` | Forecast value | Electric value | Use |
|---|---|---|---|
| `INK` | `#0B0F14` | `#06050B` | Page background. One dim violet glow at the top of each screen: a radial gradient from `#2B0D70` to transparent, 340 px high |
| `SURFACE` | `#121820` | `#100C1E` | Cards |
| `SURFACE_HERO` (new) | — | `#0C0918`, a 2 px `VIOLET` line on its top edge, a glow `0 0 28px` of `#7B2FF7` at 22% | The one main card of a screen: the call (Week), the player card (Player), the next 6 weeks (Plan), the test (Record) |
| `SURFACE_2` | `#18202B` | `#181233` | Tiles and chips inside a card; plain lane cells |
| `TRACK` | `#1C2531` | `#1F1939` | The empty track of a bar; grid lines |
| `LINE` | `#243042` | `#2C2452` | Card edges, dividers. Decoration only |
| `ROW_LINE` | `#182029` | `#1B1631` | Lines between rows. Decoration only |
| `TEXT` | `#ECF1F7` | `#FFFFFF` | Body text; the "expected" dot |
| `MUTED` | `#9AA8B8` | `#BDB4DC` | Labels, second lines, axis labels |
| `FAINT` | `#62738B` | `#6E5AC4` | Range bars, "scores 1 to 5" tiles, playing points, premiums. Marks only, never text |
| `SLATE` | `#8EA0B5` | `#9B7BFF` | Neutral bars: "Season average" and "FPL's own" in How far off, Why we missed |
| `DEEP_SLATE` | `#3A4A5C` | `#3F3572` | Value map background dots only: decoration, hidden from screen readers |
| `LIME` (good) | `#B4F03C` | `#32FC0A` | Good: a gain, a haul (6+), beat the forecast, a run ahead, the BUY tag, "All match". `INK` text on it |
| `LIME_DIM`, `LIME_DIM_TEXT` | `#24331A`, `#D3F98A` | `#0E3A0A`, `#9DFF7E` | A planned move in Squad lanes |
| `MAGENTA` (bad) | `#FF5AAE` | `#FC0A32` | Bad: a loss, fell short, a run behind, points lost, a fall. As text only on `INK`, `SURFACE` and `SURFACE_HERO` (4.8:1 or more). On `SURFACE_2` and `TRACK` a mark only |
| `AMBER` (look here) | `#FFC83D` | `#FCDC0A` | An FPL flag, provisional, "Watch", "Coin flip", the "Check the data" banner |
| `AMBER_BOX` | `#1E1A0C` | `#1E1A06` | The amber boxes |
| `GREEN_DOT` | `#3DD68C` | `#32FC0A` | The header dot when the data check finds nothing; the dot in FPL·ORBIT |
| `VIOLET` (new) | — | `#9F7AFF` | The accent: the selected tab's icon, the time left in the header, arrows, the arrival in the fixed week (Plan), the captain line (Squad lanes), defence parts (build-up) |
| `VIOLET_FILL` (new) | — | `#7B2FF7` | A selected segment or chip, with `#FFFFFF` text (5.9:1); the fixed week's header in Squad lanes |
| `HEAT` 1 to 5 | `#16324A` … `#A8DBF7` | `#1C1538`, `#33246E`, `#5232B8`, `#9576FF`, `#32FC0A` | Projected points per gameweek (same steps). `MUTED` text on 1, white on 2 and 3, `INK` on 4 and 5 |

- **Three neon colours with one strength** (saturation 96%, brightness 99%): good `#32FC0A`, look here `#FCDC0A`, bad `#FC0A32`.
  Good and bad differ in lightness (14:1 and 4.8:1 on a card), so colour-blind readers can tell them apart. A sign, an arrow (▲ ▼) or a word always goes with the colour.
- **Glow:** only on the rings (Week, Plan) and on scored diamonds of 6+. No glow on text.
- **Numbers:** upright Barlow Condensed 700. Only the name FPL·ORBIT is italic.
- **Contrast** (measured 5 Dec 2026; text 4.5:1, marks 3:1): white text 16.7 to 20.3; `MUTED` 8.5 to 10.4; good 12.0 to 14.6; look here 12.2 to 14.9; `VIOLET` 5.3 to 6.5; bad 4.8 on `SURFACE`;
  `FAINT` 3.6 on `SURFACE`, 3.3 on `SURFACE_2`, 3.1 on `TRACK`; the white dot on `FAINT` 5.4.
- Decision 9 holds: good and bad on Week, Players and Player; `SLATE` with a sign and a word on Record's error bars.

### Navigation (5 Dec 2026)
```mermaid
flowchart LR
    H[Header: FPL·ORBIT, data dot, GW pill] --> T{Tab bar at the bottom}
    T --> W[Week]
    T --> PL[Players]
    T --> P[Plan]
    T --> R[Record]
    T --> A[Advanced]
    W -- tap a name --> PP[Player]
    PL -- tap a card or a dot --> PP
    A -- tap a row --> AS[One Advanced screen]
    W & PP & PL & P & R -- Advanced metrics row --> AS
    AS -- back --> A
```
- **Header, every screen:** FPL·ORBIT at the left (its dot in good). At the right: the data dot and "Data 16 h", then a pill "GW14 · 1d 3h" (the time left in `VIOLET`).
  Player and the Advanced screens put a back link ("‹ Players", "‹ Advanced") in place of the name.
- **Tab bar at the bottom, five tabs:** Week · Players · Plan · Record · Advanced. An icon over a word, 68 px high, each tap target 44 px or more. Selected: `VIOLET` icon, white word. Others: `MUTED`.
  It replaces the section bar at the top (step 11b). Streamlit: one CSS rule fixes it to the bottom; five links set `?section=` (step 11b's address).
  If a Streamlit update breaks the fixed position, the bar sits at the end of the page and still works. Leave room under the last row, so no text sits under the bar.
- **"Advanced metrics" row** at the end of Week, Player, Players, Plan and Record: one row, 44 px or more, with the screen's own Advanced screens named in it.
- **Two things scroll sideways, each inside its own box** (general rules): the row of player chips, and the weeks in Squad lanes.

### Screen: Week (lean)
<img src="design/lean-electric/01-week.png" width="260" alt="Week: last week pill, the call ring, two BUY cards, three status rows, your team for GW14"> <img src="design/lean-electric/02-week-gw13-result.png" width="260" alt="Week, your team, view GW13 result"> <img src="design/lean-electric/03-week-season.png" width="260" alt="Week, your team, view Season">

`01-week`, `02-week-gw13-result`, `03-week-season` (the three views of your team).
1. **Last week pill:** "GW13 · 78 pts · 31 above the forecast ›" (the points in good when above, bad when below). During a live gameweek: "GW14 so far · 23 pts · 4 above the forecast" (step 4.5.1's rule).
   A tap opens step 11d's full last week card under it (a fold-out).
2. **The call** (`SURFACE_HERO`): a ring and the words.
   - The ring fills to the share of runs ahead (decision 10's N of 10). Its centre: the gain ("+22") and "pts · 6 GWs". Ring and gain in good when the call passes the margin.
   - Beside it: "THE CALL", then step 11d's line large ("2 moves. Captain Haaland."), then "7 of 10 runs come out ahead" (the count in good).
3. **Transfer cards:** one card per move this week, two side by side. Each card: a BUY tag (good fill, `INK` text), the gain at the right ("+8.4", good), initials in a circle, the name, "FWD · at BRE",
   his points GW14–19 large ("28.7 pts GW14–19"), and "for Evanilson 20.3". A Wildcard or Free Hit: step 11d's move line in one card.
4. **What's behind it:** three rows. Each row: a title, a second line, and a status word at the right (a dot and a word).
   - Transfers: "2 of 5 free, no hit · +18.0 over 6 GWs". "Good" when the call passes the margin; "Hold" (`MUTED`) when no move passes (lean decision 7).
   - Captain: "Haaland or Silva: 5 of 10 runs each". N = the runs in which the captain outscores the next choice. "Clear" (good) at 7 or more; "Coin flip" (look here) at 4, 5 or 6;
     "Check" (look here) at 3 or fewer, with "Silva wins more runs; Haaland has more expected" (lean decision 7).
   - Flags: "Anderson 75%, on your bench". "Covered" (good) when every flagged player is on the bench; "Check" (look here) when a flagged player starts; "None" when nobody is flagged.
5. **Your team:** "YOUR TEAM" with "after the moves" at the right; the three views as one segment control (GW14 · GW13 result · Season; selected in `VIOLET_FILL`); the key; 11 rows:
   the name with the C and IN tags, the marks of step 11d, one number. The line under the rows, per view:
   "Expected, captain counted twice 51.0" · "Inside the range given before the match 10 of 11" · "This XI so far: 701 scored, 552 expected +149".
6. **Advanced metrics · the call: 10 runs**, then risk R18's two lines (always): "Settings not yet tested. Moves made since the GW13 deadline are not counted."
- Not drawn, keep: step 11d's three fold-outs ("How this was worked out" and the others), closed, under R18's lines (lean decision 2). The bench line moves into the first fold-out.
  The deadline's day and time in the reader's zone (step 11b), as the first line of the small print. With no team ID: step 11d's two steps to add it. On the Season view: "Expected: back-test to GW12 (in-sample), saved forecasts after." (R4).
- Moves to Advanced: the 10 runs, the swap bars and the captain tiles ("The call: 10 runs"). Leaves Week: "After this week" (Plan shows the same weeks, lean decision 2).
- **As built in step 11.1d (5 Dec 2026)** (`app/week_lean.py`, `app/week_lean_render.py`; `docs/img/step-11.1d-*-390.png`): the order above, then the three fold-outs and the small print.
  The pill is an HTML `details`: a tap opens step 11d's last week card under it. The ring is an SVG image. The words follow lean decision 7 (`WORDS` in `app/week_lean.py`).
  The line under the call is step 11d's ("Make 2 transfers. Captain X."). "No chip this week." moved into the fold-out "How this was worked out"; a chip that plays has its own card.
  Every difference from pictures 01 to 03, with its reason: `docs/how-it-works.md`, "Step 11.1d".

### Screen: Player (lean)
<img src="design/lean-electric/04-player.png" width="300" alt="Player: search, chips, player card with 4.8 expected, next 6 heat cells, points vs prediction GW1 to 13, two status rows">

`04-player`.
1. Back link "‹ Players". A search field ("Search any player"). A row of chips: the players you opened last, at most 8; the selected chip in `VIOLET_FILL`. A tap swaps the player in place. The row scrolls sideways.
2. **Player card** (`SURFACE_HERO`): initials in a circle, the name large, "FWD · Man City · £15.7m · owned by 76%". His expected points next match large ("4.8"), "expected · GW14 at BRE".
   Under it the range bar with "floor 1" and "ceiling 11" (step 3d.1).
3. **NEXT 6** with the sum at the right ("28.6"): six heat cells, the gameweek over each, the opponent under it ("BRE A").
4. **POINTS VS PREDICTION**, "GW1–13" at the right, and a key (predicted, scored, 6+, beat it, fell short).
   One column per played gameweek on a 0–15 scale: the dot (predicted), the diamond (scored; good at 6+), the line between them (good when he beat it, bad when he fell short). Hauls over 15 sit at the top.
   The scored number under each column, the gameweek under that. Then "89 scored · 64.4 predicted" and the gap large at the right ("+25", good); "Beat the prediction in 9 of 13 weeks. Scale 0–15; bigger hauls sit at the top."
   Predicted = expected so far, week by week (step 11a): back-test for the weeks before the first live file, saved forecasts after. Say which (R4).
5. **What's behind it:** two rows with a status word.
   - Minutes: "88% chance of 60+ minutes in GW14". "Nailed" (good) at 80% or more; "Likely" (good) at 60 to 79%; "Rotation risk" (look here) under 60%;
     "Out" (bad) when his chance to play at all is 0, for example an FPL flag at 0% (lean decision 7).
   - Form: "25 more points than predicted. Regulars average about +6." "Hot" (good) when his gap is 10 or more points above the regular starters' average gap;
     "Cold" (bad) when it is 10 or more points below it; else "Normal". One rule with step 11d's "running hot" (`HOT` = 10; lean decision 7).
6. **Advanced metrics · 20 matches, build-up, minutes.**
- Replaced: "His season" and "Week by week" (point 4 shows both). "Top at his position" goes: Players gives the same list (lean decision 4).
- Not drawn, keep: step 11c's hidden-player rule ("Hidden by FPL: <news>", no forecast cards) and its double and blank gameweek rules.
- **As built in step 11.1e (5 Dec 2026)** (`app/player_lean.py`, `app/player_lean_render.py`; `docs/img/step-11.1e-*-390.png`): the order above.
  The search lists up to 8 players of any position, hidden players last. The chips live in the session: at most 8, the newest first; each is a 36 px pill in a 44 px tap area.
  The card keeps step 11c's tags (IN THIS WEEK, the flag chip, the price mark) and step 3d.1's confidence line. POINTS VS PREDICTION is HTML (no slanted line); R4's line sits under it.
  Every difference from picture 04, with its reason: `docs/how-it-works.md`, "Step 11.1e".

### Screen: Players (lean)
<img src="design/lean-electric/05-players.png" width="300" alt="Players: position filter, value map, four best-value cards">

`05-players`.
1. The title "Players", then the position filter (GK · DEF · MID · FWD; the selected one in `VIOLET_FILL`). No "All"; it opens on MID (lean decision 3).
2. **Value map** (step 11e's), with "points GW14–38" at the right and one line under it: "The steeper the line, the more points each extra £m buys."
3. **BEST VALUE** with the sort at the right ("Sort: next 6 ▾"). The position's 4 best values (lean decision 5; the map's lime lines) as cards, 2 by 2, in the sort's order: initials, a flag chip ("75%", look here) or a "yours" chip at the right,
   the name, "BOU · £6.9m", the sort's number large and its unit ("25.5 pts next 6").
4. **Advanced metrics · value per £m, hot and cold, price tonight.**
- Not drawn, keep: the search, and step 11e's full list under the cards in a lighter form: one line per player (name and tags; club · price; the sort's number) (lean decision 3).
  The sorts: Next 6 (new, the default), Pts per extra £m, To GW38, Owned, Price change. Step 5.1's switch for the players FPL hides. Step 1.9's "▲ tonight" tag.
  The "so far" line and the 7 cells per player move to the Player page.
- **As built in step 11.1f (5 Dec 2026)** (`app/players_lean.py`, `app/players_lean_render.py`; `docs/img/step-11.1f-*-390.png`): the order above, with the search between the map and BEST VALUE, and the list and its switch under the cards.
  The value map's ring puts its name right of it when it sits in the plot's lowest quarter (else the name would cover the price axis). The sort is plain words, 44 px tall. Each row and card is a link to the Player page (no script).
  A position with fewer than 4 counted players says so in one line ("Only 2 midfielders cost £0.5m or more above Starter and score more than him."). Every difference from picture 05, with its reason: `docs/how-it-works.md`, "Step 11.1f".

### Screen: Plan (lean)
<img src="design/lean-electric/06-plan.png" width="300" alt="Plan: ring with +32.9 vs holding, one row per gameweek GW14 to 19 with moves and captain">

`06-plan`.
1. **THE NEXT 6 WEEKS** (`SURFACE_HERO`): a ring (the share of runs ahead) with the gain in its centre ("+32.9", "pts vs holding"); beside it "10 moves. No hits." and "8 of 10 runs come out ahead" (the count in good).
2. **One row per gameweek,** GW14 to GW19: the gameweek large and "5 free" under it; the moves as chips ("EVA → HAA", three letters each; in the fixed week the player who comes in is in `VIOLET`);
   the captain at the right (a C badge over "HAA"). The fixed week's row is a box with a `VIOLET` edge. A hit: "−4" in bad on its row. A chip: its pill on its row (step 6b.1).
3. One line: "Only GW14 is fixed. The rest is redrawn after every update."
4. **Advanced metrics · squad lanes.**
- Not drawn, keep: the switch Your team · Model team at the top (decision 1, step 11f; the picture of Squad lanes shows it), and R18's two lines on your team.
- Moves to Advanced: the squad lanes and the whole plan's 10 runs (a fold-out under Squad lanes' tiles). The model team's points card leaves Plan with step 11.1c: a row on Record (lean decision 10).
- **As built in step 11.1g (5 Dec 2026)** (`app/plan_lean.py`, `app/plan_lean_render.py`; `docs/img/step-11.1g-06-plan-390.png`, `-model-plan-390.png`, `-free-hit-plan-390.png`): the switch, then the order above.
  The ring fills to N of 10 in good when the plan passes the margin, else in `FAINT`. Under the ring: step 11f's status lines (a first squad, a hold with its margin, a Free Hit or Wildcard this week: "the chip line below gives its own gain").
  A week with no move says "no moves"; a first squad says "first squad" in place of "5 free". The model team: "Plan for GW14, fixed at the deadline (…)." above the ring, and step 11f's missed-deadline line under it.
  Under the Advanced metrics row: R18's two lines (your team), then the small print (your team: the chip line and the settings line; the model team: its move, chip, detail and rule lines). Every difference from picture 06, with its reason: `docs/how-it-works.md`, "Step 11.1g".

### Screen: Record (lean)
<img src="design/lean-electric/07-record.png" width="300" alt="Record: the test ring with 1.83 off per player, six rows, How far off open">

<img src="design/lean-electric/08-record-floor-to-ceiling-open.png" width="190" alt="Record, Floor to ceiling open"> <img src="design/lean-electric/09-record-too-high-or-low-open.png" width="190" alt="Record, Too high or too low open"> <img src="design/lean-electric/10-record-why-we-missed-open.png" width="190" alt="Record, Why we missed open"> <img src="design/lean-electric/11-record-biggest-misses-open.png" width="190" alt="Record, Biggest misses open"> <img src="design/lean-electric/12-record-running-hot-open.png" width="190" alt="Record, Running hot open">

`07-record` (How far off open, the first state), then `08` to `12`: each other row open.
1. **The test** (`SURFACE_HERO`): a ring in six parts, one per gameweek of the bar (GW13 to GW18): good for a pass, at 55% while provisional; bad for a fail; empty (`TRACK`) for not yet.
   Its centre: our typical error in the newest gameweek ("1.83", "off per player"). Beside it: "THE TEST · GW13–18", "Needs 4 of 6 weeks. 1 passed so far." (lean decision 7), "GW13: ahead, 1.83 vs FPL's 2.21" ("ahead" in good), and "provisional until FPL locks it" while it is.
   After GW18: "Passed in N of 6 weeks." or "Failed: N of 6 weeks passed." A week passes on every rule of `config/bar.json`, not only FPL's numbers.
   Step 4.6 (6 Dec 2026): one more line under the ring for the bar's total rule: "Captain total: behind, 16 vs FPL's 20 after 1 of 6 weeks. The test: open." ("ahead" in good, "behind" in bad, "level" in `MUTED`; the verdict word in good, bad or `MUTED`).
   The headline reads "Failed on the captain total: N of 6 weeks passed." when the weeks pass and the total fails. The bar cannot pass before GW18 is scored: the total is open until then.
2. **What's behind it**, "Tap a row. One opens at a time." Each row: a title, a value line, a status word, a chevron. **A tap opens the row's chart under it and closes the open one.** "How far off" is open at first.

   | Row | Value line | Status word (rule) | Open (picture) |
   |---|---|---|---|
   | How far off | "GW13: ours 1.83, FPL 2.21" | "Better" (good) when ours is lower than FPL's; "Worse" (bad) when higher; "Same" (`MUTED`) when equal at 2 decimals | `07`: "GW13 · provisional · 605 players · shorter is better", three bars (ours in good, "Season average" and "FPL's own" in `SLATE`), then "Back-test, 126 gameweeks: 1.91 · 2.06 · 2.18. Tuned on these, so flattering." (R4) |
   | Floor to ceiling | "93.2% inside; 93% promised" from the **live** record, every scored live gameweek, with its row count (lean decision 7) | "On target" (good) within 2 percentage points of the promise; else "Off" (look here) | `08`: 100 squares (in `FAINT`, out in bad outline), the live share large, one line; then "Back-test, 55,897 player-gameweeks: 93.4%. Tuned on it, so flattering." (R4) |
   | Too high or too low | "Big forecasts run a little low" | "Watch" (look here) when a band with 50+ rows is 0.5 points or more off; else "Fine" (good) | `09`: one row per forecast band (0–2 … 8+, its row count under it), a dot on a ±2 scale, the gap at the right; a band under 50 rows dashed; "Scale ±2 points. The 8+ row has only 5 cases, too few to read." |
   | Why we missed | "Goals, minutes, clean sheets: 72%" | "Watch" (look here) when one reason holds 40% or more of the error; else "As expected" (`MUTED` dot) (lean decision 7) | `10`: one `SLATE` bar per reason with its share; "Share of all the error. Goals, minutes and clean sheets make up 72%." |
   | Biggest misses | "Low forecasts that hauled" | "Info" (`MUTED` dot): no rule judges a miss (lean decision 7) | `11`: four rows: the name, "GW12 · goals", dot to diamond in good, the gap; "Low forecasts that turned into hauls. The range allows for that; an average can't." |
   | Running hot, running cold | "Brighton's defence hot, Man Utd's cold": a club with 2 or more players among the 5 furthest ahead (or behind) gives "<club>'s defence" (GK, DEF) or "<club>'s attack" (MID, FWD); else "No club stands out" | "Info" (`MUTED` dot) | `12`: "Furthest ahead" (good) and "Furthest behind" (bad), 3 rows each, dot (expected) to diamond (scored) on 0–90; "GW1–13, 600+ minutes, scale 0–90. Regular starters average about +6." |

3. **Advanced metrics · spot check, back-test by season**, then one line: "Too high or too low and the back-test lines: tuned on the back-test, so flattering." (R4)
- Not drawn, keep: a row for the model team (decision 1: "Model team 49 · FPL's numbers 50 · No transfers 47", "Ahead" or "Behind" against FPL's numbers) and a row for luck (decision 5's card).
  Step 4.6 (risk R21): the open Model team row shows each team's bank after its newest file next to its total ("110 · Bank £0.0m"), and each gameweek's banks ("Bank after: Model team £0.0m · …").
  Before the first scored gameweek: one line, "Bank after the newest file: Model team £0.0m (GW14) · FPL's numbers £12.6m (GW14) · No transfers £0.0m (GW14)." The closed value line does not change: it is one line at 390 px.
  Step 6a.2 (6 Dec 2026): the open row adds one line per challenger's team under main's teams: "Challenger c1 98 · Bank £0.3m", then "Model team 97 in the same 1 gameweek · gap +1 · since GW4".
  Each gameweek's line adds its points from its start ("Challenger c1 98") and its bank. The closed value line and the running chart stay main's three teams.
  Model comparison (more than one variant) and this gameweek so far (live, first) add a row each. Same row shape.
  In How far off, open: the average error as a line (the easy number to read, 30 Nov 2026); our top 20 and captain against FPL's and the best (R5); the error by real points (step 4.2's four bands); one line per scored live gameweek.
  The price forecast's score was a row ("Price forecast") until step 11.1f moved it into "Price tonight" (lean decision 10; built 5 Dec 2026).
- Moves to Advanced: the spot check (R7), the back-test of past seasons ("Back-test by season", below), and from step 11.1f the price forecast's score (inside "Price tonight").

### The Advanced tab (5 Dec 2026)
<img src="design/lean-electric/13-advanced.png" width="300" alt="Advanced: five group cards with one to three rows each">

`13-advanced`. The title "Advanced metrics", then "The detail behind each screen. Same numbers, more charts."
One card per screen. Each card: the screen's name (capitals), the count at the right ("3 screens"), a line, then one row per Advanced screen (a box, 46 px, the name and ›).

| Card | Line | Screens |
|---|---|---|
| WEEK | Why the call, and how sure | The call: 10 runs |
| PLAYER | Everything about one player | 20 matches like this one · How the points build up · Minutes |
| PLAYERS | Value, form and price | Points per extra £m · Hot and cold · Price tonight |
| PLAN | Every squad place, week by week | Squad lanes |
| RECORD | Is our data right? How did past seasons go? | Spot check · Back-test by season (lean decision 10; not drawn) · What explains the misses (step 4.3, 7 Dec 2026; not drawn) |

Each Advanced screen opens with "‹ Advanced", a label ("ADVANCED · PLAYER"), the title large, and one or two lines that say what it shows.

### Advanced: The call: 10 runs
<img src="design/lean-electric/14-advanced-the-call-10-runs.png" width="300" alt="The call: 10 runs, why it passed, where the +22 comes from, captain">

`14-advanced-the-call-10-runs`. "We play GW14 to GW19 ten times, with the moves and without them. Each bar is one run: the points the moves win or lose."
1. A card: "7 of 10" large in good, "runs come out ahead"; "+22.0", "points on average" at the right. The 10 runs as bars from the worst to the best (decision 10), good above 0, bad below, the value over each bar,
   the average as a dashed line ("average +22.0"), "worst run" and "best run" under the ends. One sentence: "The worst run loses 9 points, the best wins 56. 3 runs lose points; the other 7 win 12 or more."
2. **WHY IT PASSED:** one row per margin rule of `config/optimizer.json`, with "Passed" (good) or "Not used" (`MUTED`): "Ahead in 7 of 10 · The margin needs 7 of 10";
   "Gain +22.0 · The margin needs +1.0 over 6 gameweeks"; "No hit · A −4 would need 8 of 10 and +2.0 after the hit". Then R18's two lines.
3. **WHERE THE +22 COMES FROM:** one split bar: each swap's gain (good) and "the armband, and the rest" (the gain minus the swaps, `VIOLET`), then a row each ("Gabriel for Ajer +9.6").
   One sentence from step 11d: "Both players going out are running hot: Evanilson 32 and Ajer 25 points above the model so far."
4. **CAPTAIN:** "Haaland 4.9 or Silva 4.8" and the status word ("Coin flip" at 4 to 6 of 10); the ten tiles (H filled white, S outlined); "Haaland outscores Silva in 5 of 10 runs. Either is fine."
- **As built in step 11.1d (5 Dec 2026):** the screen opens from Week's Advanced row and from the Advanced tab (`?section=advanced&screen=call-runs`). The same plan as Week (made once per squad).
  A hold says WHY IT HOLDS; a hit adds its rows; a chip that plays adds its own runs and row. Without a team ID: step 11d's two steps. Differences from picture 14: `docs/how-it-works.md`, "Step 11.1d".

### Advanced: 20 matches like this one
<img src="design/lean-electric/15-advanced-20-matches.png" width="300" alt="20 matches like this one: 20 tiles, floor middle ceiling, this season so far">

`15-advanced-20-matches`. "If his next match were played 20 times, this is how his points would land." Any player: the chips as on Player.
1. A card: "Haaland GW14 at BRE", "4.8 expected" at the right; 20 tiles, 5 by 4: dashed for "doesn't play", `FAINT` for "scores 1 to 5", good for "hauls, 6 or more". The three counts under them, large.
2. **FLOOR, MIDDLE, CEILING:** the range bar, a tick at the middle outcome, the white dot at expected (its value over it), the three numbers under it.
   One sentence: "The expected 4.8 sits above the middle outcome: the hauls pull it up." (above when expected is 0.3 or more over the middle; "below …: the blanks pull it down" when 0.3 or more under; else "close to the middle outcome").
   Then "1 match in 10 lands below the floor, 1 in 10 above the ceiling."
3. **THIS SEASON SO FAR:** one tile per played gameweek (good for a haul, `FAINT` for 1 to 5, dashed for no minutes), the gameweek under it. "Hauled in 9 of 13 weeks", "= 14 in 20" at the right,
   and "More often than the 7 in 20 the forecast gives now." (or "Less often", "The same as").
- **As built in step 11.1e (5 Dec 2026):** the sentence keeps step 11c's rule (`SAME` = 0.05 points, the step file), not 0.3. The grey count says "plays, under 6": a match with 0 or fewer points is grey too.
  The search and the chips as on Player; `&player=<id>` in the address, else the newest chip. A double gameweek: one card per match. Differences from picture 15: `docs/how-it-works.md`, "Step 11.1e".

### Advanced: How the points build up
<img src="design/lean-electric/16-advanced-build-up.png" width="300" alt="How the points build up: waterfall by part with the season figure at the right, then two bars in one line">

`16-advanced-build-up`. "His expected points for the next match, split into what scores them. Each bar starts where the one above ends; the scale on top is points." Any player.
1. A card: "Haaland GW14 at BRE" and the total large ("4.83"). A waterfall on a 0–8 scale ("points" in the left header cell; 0, 2, 4, 6, 8 over the bars).
   One bar per part, each starting where the last ended: Playing, Goals, Assists, Clean sheet, Saves, Defensive actions, Bonus, Points lost (a step back, bad). Parts at 0 are left out. The total row "Expected" is a white bar.
   Colours: playing `FAINT`; goals and assists good; clean sheet, saves and defensive actions `VIOLET`; bonus white; points lost bad.
   Each part's number sits right of its bar; left of its start when the bar ends past 75% of the scale.
2. **At the right of each row,** no header: what he really scored a week this season for that part, with ▲ (good) when more than next match's figure, ▼ (bad) when less.
   One line under the card: "Right: what he really scored a week this season. ▲ more than expected next match, ▼ less. Points lost: cards and goals conceded. Parts are rounded."
3. **IN ONE LINE:** "Next match against a real week this season, in points gained. Both bars use the same scale; points lost are left out."
   Two bars: "Next match" ("gained 4.91") and "A week this season · 89 in 13" ("gained 6.85"), each split into playing, attack (goals and assists), defence (clean sheets, saves, defending) and bonus.
   Under them the four parts with both numbers ("2.23 · 3.38"; the season figure good when higher, bad when lower), then "Next match · a week this season. Green: he scored more this season. Red: less."
   One sentence: the biggest gap ("Biggest gap: attack, 3.38 a week this season against 2.23 expected next match."). One small line: points lost both ways, and what attack, defence and season mean.
- **As built in step 11.1e (5 Dec 2026):** the season figure is step 11.1a's sum per part ÷ the weeks with a match. "Defensive actions" is called "Defending" (step 11.1a's word; it fits at 390 px). `other` is its own row when it is not 0 (F47).
  Under IN ONE LINE: FIXTURE AND FORM, step 5's two tiles and the two-method sentence (step 11c's card had them). Differences from picture 16: `docs/how-it-works.md`, "Step 11.1e".

### Advanced: Minutes
<img src="design/lean-electric/17-advanced-minutes.png" width="300" alt="Minutes: 88% chance of 60+, four buckets with chance and points, this season's minutes">

`17-advanced-minutes`. "How long he plays decides his points. At 60 minutes he gets 2 points for playing, and a defender or keeper can keep a clean sheet." Any player.
1. A card: "Haaland GW14 at BRE"; the chance of 60+ minutes large in good ("88%", "chance of 60+ minutes"). Four rows under "chance" and "points if so":
   Full 90 (good), 60 to 89 (`VIOLET`), 1 to 59 (`FAINT`), Doesn't play (dashed). Each: a colour square, the chance as a bar with its percentage, the points if so (step 3d's points per bucket; 0 for doesn't play).
   Then "Chance × points, added up" and the expected points ("4.83").
2. **THIS SEASON:** one bar per gameweek, its height the minutes (0–90), its colour the bucket, the minutes over it, the gameweek under it. The four counts large ("12 full 90").
   One sentence: "Played 60+ in 13 of 13 weeks (100%). The model gives 88% for the next match." One small line: "Minutes in Premier League gameweeks, GW1 to GW13. A flag from FPL caps his chance to play."
- **As built in step 11.1e (5 Dec 2026):** the page's Minutes word under the chance; "Expected minutes: N." under the card (step 11c's minutes card); a double gameweek: one card per match.
  The season's minutes come from step 11.1a's read. Differences from picture 17: `docs/how-it-works.md`, "Step 11.1e".

### Advanced: Points per extra £m
<img src="design/lean-electric/18-advanced-points-per-extra-m.png" width="300" alt="Points per extra £m: best value six, premiums three, how it is worked out">

`18-advanced-points-per-extra-m`. "Each midfielder against the cheapest good one, Schlager: £4.9m, 60.3 points to GW38. How many extra points does each extra £m buy?" The position filter as on Players.
1. **BEST VALUE**, "points per £m" at the right: the list's top 6 for the position. Each row: initials, the name, club · price, a chip (a flag "75%" or "back 13 Dec" in look here; "yours" outlined),
   a good bar on one scale, the number large at the right, and "+24.6 points for +£0.8m".
2. **PREMIUMS, FOR COMPARISON:** the 3 highest-priced players of the position, the same row with a `FAINT` bar. One sentence: who adds the most points, and what each extra £m buys ("B.Fernandes adds the most points of all (+51.1), but each extra £m buys only 7.6. Ndiaye's extra £m buys 30.8.").
3. **HOW IT IS WORKED OUT:** a small sum for one row of the list: his points to GW38, minus the replacement's; the price gap; the result in good.
   One small line: "Points to GW38 from the model's projections. Best value: the app's list, 4 Dec. Schlager is the best regular starter in the cheapest price band."
- Which players the list counts: lean decision 5 (a price gap of £0.5m or more). A player under it is not ranked here.
- **As built in step 11.1f (5 Dec 2026):** HOW IT IS WORKED OUT shows the first row of BEST VALUE. A midfielder or forward who may captain adds "· with captain: 33.3" (step 3d's captain share, as on step 11e's list).
  The small line names the players left out by decision 5 ("Not ranked: 1 midfielder less than £0.5m above Starter: a small price gap makes the number huge."). Differences from picture 18: `docs/how-it-works.md`, "Step 11.1f".

### Advanced: Hot and cold
<img src="design/lean-electric/19-advanced-hot-and-cold.png" width="300" alt="Hot and cold: players you're looking at, whole league top five and bottom five, what it means">

`19-advanced-hot-and-cold`. "Points scored so far against what the model expected, GW1 to GW13. Regular starters sit about +6, because the model allows for being dropped." A key: good bar = scored more than expected, bad bar = less, dashed line = +6.
1. **PLAYERS YOU'RE LOOKING AT:** this week's buys and sells, your players, and the best-value players of the position chosen on Points per extra £m. Sorted by the gap.
   One row each: the name with a tag (SELL in bad outline, BUY in good outline, YOURS in white outline), "MID · NEW · 75 v 47" (scored v expected so far), a bar from 0 (good to the right, bad to the left) on one scale (−20, 0, +20, +40 marked), the dashed line at +6, the gap.
   One sentence about this week's call ("This week's call sells Evanilson, the hottest of these (+32), and buys Haaland (+25).").
   The picture shows MID only: it leaves out Gabriel and Ajer (DEF). Build the rule.
2. **WHOLE LEAGUE**, "600+ minutes" at the right: "Furthest ahead" (5) and "Furthest behind" (5) on the same scale. Step 11g's sentence ("Whole defences move together: Brighton's is running hot, Man Utd's cold.").
3. **WHAT IT MEANS:** "A gap far past +6 is either something the model misses, or luck. Goals above their xG are mostly luck: in past seasons only about 1% of a first-half gap carried on into the second half." (step 3c).
   One small line: what expected so far is (back-test before the first live file, R4), what scored is, and what BUY and SELL mean.
- **As built in step 11.1f (5 Dec 2026):** your 15 all show (YOURS), with this week's buys (BUY) and sells (SELL) and the 4 best values of the position. The call's sentence names every buy and sell, with "running hot" or "running cold" only by lean decision 7's rule.
  The club sentence is Record's own ("Clubs that move together: FUL's attack hot, LIV cold."). A player with no row in step 11a's table says "no matches yet" and has no bar (F53). Differences from picture 19: `docs/how-it-works.md`, "Step 11.1f".

### Advanced: Price tonight
<img src="design/lean-electric/20-advanced-price-tonight.png" width="300" alt="Price tonight: this week's moves, your squad, whole league tonight, how good is FPL's forecast">

`20-advanced-price-tonight`. FPL's own forecast (step 1.9). "FPL's own forecast. A player's price changes when he reaches 100%. Prices change once a night, at 01:00 Oslo time." (the time from `load.next_price_change`, in the reader's time zone).
A key: solid good bar = tonight; dim bar = in 3 nights, if the trend holds; dashed lines = ±100%, the price changes.
1. Each row: the name and tag, the second line, a gauge from fall to rise ("fall", "0", "rise" over it; −160 to +160, dashed at ±100), and tonight's figure at the right ("+79%"; good when it reaches +100, bad at −100).
   The second line says when: "▲ tonight", "▲ Sun night", "▲ Mon night" (the first night at +100% or more; ▼ for −100% or less); "no change in 3 nights"; "locked"; "no forecast yet" (FPL is calibrating; "–" at the right).
2. **THIS WEEK'S MOVES** (BUY and SELL tags), then one sentence about the buy ("Haaland is 79% of the way. At this pace he rises in 3 nights, after the GW14 deadline.").
3. **YOUR SQUAD**, "change due in 3 nights" at the right: only players with a change due. Then one line: "No change due in 3 nights: … No forecast yet: …".
4. **WHOLE LEAGUE TONIGHT**, "4 rise · 12 fall" at the right: "Rise" (every one) and "Fall, the 5 surest". Name, position · club · price, the figure.
5. **HOW GOOD IS FPL'S FORECAST:** two tiles from step 1.9's score: "39 of 42" (good) "real changes it saw coming (93%)"; "39 of 62" "changes it tipped that happened (63%)".
   One sentence on the nights scored. One small line: when the forecast was saved, and how many players are locked or waiting.
- Not drawn, keep: a forecast file older than 3 hours gets an amber note (risk R16: the hour files have holes).
- **As built in step 11.1f (5 Dec 2026):** HOW GOOD IS FPL'S FORECAST holds Record's old row (step 1.9's score): the two tiles, one sentence, and a fold-out "Each night" with the newest 7 nights and the table per likelihood.
  A file from before the last price change hides the rows and says so. With no team ID: one line in place of THIS WEEK'S MOVES and YOUR SQUAD. Differences from picture 20: `docs/how-it-works.md`, "Step 11.1f".

### Advanced: Squad lanes
<img src="design/lean-electric/21-advanced-squad-lanes.png" width="260" alt="Squad lanes, first weeks"> <img src="design/lean-electric/22-advanced-squad-lanes-swiped.png" width="260" alt="Squad lanes, swiped to GW17 to 19">

`21-advanced-squad-lanes`, `22-advanced-squad-lanes-swiped`. "Each bar is one player's time in your squad. A break in a lane is a transfer. Bright green is this week's move; the rest is the plan. Swipe the weeks sideways."
1. The switch Your team · Model team (decision 1). Four tiles: "+32.9" (good) "vs holding", "10" "moves", "0" "hits", "8/10" "runs ahead".
2. **The lanes,** in one card: one lane per squad place, grouped GK, DEF, MID, FWD. **Each player's time in the squad is one bar with his name written once.**
   - Bright good bar, `INK` text: a player who comes in this week (fixed), with "for Ajer" after the name. `LIME_DIM` bar with a good left edge: a planned move. `SURFACE_2` bar: a player in today's squad. A bar that ends fades out.
   - Captain: a `VIOLET` line along the bottom of the bar in each week he is captain.
   - Headers: "GW14 · fixed" filled `VIOLET_FILL`, its column tinted `VIOLET` at 10%; later weeks dashed.
3. **Left column, fixed:** "GW13 proj · pts": the place's projection for the last played gameweek, ▲ (good) or ▼ (bad), and the points he scored in a box (good edge at 6+; dashed when on the bench).
4. **The weeks swipe** inside the card: about 3½ weeks show, the columns snap, the right edge fades, "Swipe for GW17–19 ›" above. The left column and the group labels stay.
   The names stick to the left edge while the weeks move (`position: sticky` on the name, `overflow: clip` on the bar).
5. **free moves** under the lanes: one dot per free transfer each week (good filled = used, hollow = saved) and "2 of 5". A hit: "−4" in bad.
6. A key for the bars, then: "Left: what the model projected for each place in GW13, and what it scored (▲ beat it, ▼ fell short; dashed: on the bench). Only GW14 is fixed; the rest is redrawn after every update."
- **As built in step 11.1g (5 Dec 2026)** (`app/plan_lean.py`, `app/plan_lean_render.py`; `docs/img/step-11.1g-21-*`, `-22-*`, `-model-squad-lanes-390.png`, `-free-hit-squad-lanes-390.png`):
  each week column is 86 px; at 390 px 3 whole weeks show beside the 66 px left column, then "Swipe for GW17–19 ›". The columns snap to the headers; from 700 px the hint and the fade go.
  One bar per player per stay (step 11f's holders): a Free Hit squad's arrivals hold one week, then today's player gets a second bar; a player bought back gets a second, planned bar.
  The captain line sits in each week he is captain. A one-week bar cuts a long name with "…"; the full name is in the bar's label and in the moves line under the key, which names a Wildcard's or Free Hit's moves too.
  The left column's arrow shows only once all his matches have finished (step 4.5.1's rule); "–" for no projection or no points. No played results (the model team's first squad): no left column, and step 11f's line says why.
  Under the key: the left column's line, step 11f's hits sentence, the moves in full names, the chip lines (step 6b.1) and R18's two lines (your team). Every difference from pictures 21 and 22: `docs/how-it-works.md`, "Step 11.1g".

### Advanced: Spot check
<img src="design/lean-electric/23-advanced-spot-check.png" width="300" alt="Spot check: this week 4 of 15, three player cards with five lines each, All match and Something's different">

`23-advanced-spot-check` (four lines ticked). Risk R7. "Once a week, check 3 players against the FPL app. If our data goes wrong, this is where you see it first. Tap each line that matches."
1. A card: "This week" and "4 of 15" large; a good bar that fills. The line "✓ Last check …" is not built: the result is not stored (lean decision 6).
   After "All match" or "Something's different" the card says "This check: 15 of 15 matched, Sat 5 Dec 10:12" until the page reloads.
2. Three player cards (step 5's pick: players you can pick, at random each week): initials, the name, "GK · MCI"; five lines: Club, Price, Flag, Next match, GW13 points.
   A 44 px circle per line: tap when it matches the FPL app; it fills good with a tick.
3. Two buttons: "All match" (good fill, `INK` text) and "Something's different" (bad edge and text; it adds "Tell the chat which player and line."). One small line: "Three players you can pick, chosen at random each week. Our data: the daily file of 4 Dec and the GW13 results."
- Not drawn, keep: step 5's button "Pick 3 other players".

### Advanced: Back-test by season (decided 5 Dec 2026; no picture)
The back-test of today's Track record tab, moved here so Record stays one answer (lean decision 10). Built with Record, in step 11.1c.
1. The label "ADVANCED · RECORD", the title "Back-test by season", and one line at the top: "Projections made afterwards for past gameweeks, with only the data from before each deadline. Main's settings were tuned on them, so these numbers flatter the model." (R4)
2. The season choice (2022/23 to 2026/27, and all seasons), then today's cards for that season in the lean row shape: key numbers, floor to ceiling, too high or too low, why we missed, luck, biggest misses. The model comparison when more than one variant runs.
3. Every number keeps its source (step 4's tables). No new chart: the open rows reuse Record's.

### Advanced: What explains the misses (step 4.3, 7 Dec 2026; no picture)
Step 4.3's ranked list of challenger ideas (`docs/steps/step-4.3-what-explains-the-misses.md`, chunk 6). Under Record. Screenshots and differences: `docs/how-it-works.md`, "Step 4.3".
1. The label "ADVANCED · RECORD", the title, and R4's line: "Past seasons: tuned on these, so flattering." Then "Built in N s" and the headline ("3 of 24 ideas are worth a challenger.").
2. THE LIST: one row per idea and end, Record's row shape. The name, the verdict word (Worth a challenger: `AMBER`, "look here"; the others muted), points a season, the chance of luck, this season's mean. A tap opens the per-season numbers and the rule.
3. Two fold-outs: "Clubs this season" (miss and xG gap, over the season and the last 6) and "The bar's lost gameweeks" (the reason counts, then the players).
4. The small print: the fixed rules. No new colour, no new chart.

### Data the lean screens need
| Data | Where it comes from | Status |
|---|---|---|
| Season points by part, per player (playing, goals, assists, clean sheets, saves, defending, bonus, points lost) | FPL's own breakdown per match (`explain` in `data/gameweeks/gwNN.json.gz`): the points per stat, summed per player and part. Points lost: goals conceded, cards, own goals, missed penalties. Saves include saved penalties | **Built** (step 11.1a, 5 Dec 2026): `src/fpl/record/parts.py`, `parts.table` and `parts.season`. Real data: 8,588 rows (GW1 to GW13), every row's parts equal FPL's points, every season equals FPL's total. In tracking, not in the loader: the loader is on the hourly jobs' path |
| Minutes per player per gameweek | `stats.minutes` in the same files (step 2's tables) | Exists |
| Expected so far, week by week | Step 11a's tables | Exists |
| The last played gameweek's projection per squad place | The saved projection file of that gameweek | Exists |
| Price forecast for 3 nights | `projected_percent_0/1/2`, `price_change_locked_until`, `price_change_calibrating` in `data/prices/` (step 1.9) | Exists |
| The margin's rules | `config/optimizer.json` | Exists |
| Points per bucket (90, 60–89, 1–59) | Step 3d's `pts_90`, `pts_60_89`, `pts_1_59` | Exists |
| Spot check's last result | — | Not stored (lean decision 6). The watch list keeps each check |

### From the built screens to lean electric
| Built (steps 11b to 11f) | Lean electric |
|---|---|
| Forecast colours in `app/style.py` | Electric values, same names; three new names |
| Section bar at the top (11b) | Tab bar at the bottom, five tabs; Advanced is new |
| Week (11d): deadline, last week card, the call with runs, swaps and captain tiles, flag strip, lineup, after this week, fold-outs | Last week pill (the card as a fold-out), the call as a ring, transfer cards, three status rows (the flag strip becomes the Flags row), the lineup, fold-outs. Runs, swaps and captain tiles to Advanced; after this week to Plan |
| Player (11c): tiles, his season, week by week, 20 matches, build-up, minutes, top at position | Player card, next 6, points vs prediction, two status rows. 20 matches, build-up and minutes to Advanced |
| Players (11e): value map, the list with so far and 7 cells | Value map; 4 cards; a lighter list |
| Plan (11f): summary with runs, squad lanes, rows under them | Ring and one row per gameweek; squad lanes to Advanced, as bars that swipe |
| Track record tab (11g not built) | Record built lean from the start: the test ring and one open row at a time |

### Lean electric: decisions on the open points (PM, 5 Dec 2026)
Decided 5 Dec 2026, before any lean step is built. Each decision gives its reason. The open points of the canvas are kept, in short, in front of each decision.
Elsewhere these are "lean decision N"; "decision N" alone is a Forecast decision ("Decisions on the open points (PM, 4 Dec 2026)").
The build is seven steps, 11.1a to 11.1g (decision 10, `docs/steps/README.md`).

1. **The tab bar** (bottom, or step 11b's bar at the top with a fifth segment): **at the bottom, five tabs**, as the pictures show.
   Reasons: on a phone the thumb reaches the bottom; five tabs of 78 px fit 390 px; the pictures are the target.
   The addresses stay: `?section=week|players|plan|record|advanced`. An Advanced screen adds `&screen=<name>` (the names are in step 11.1b's file), a player screen adds `&player=<id>`.
   Back and Forward work as in step 11b; an unknown address opens Week. If a Streamlit update breaks the fixed position, the bar sits at the end of the page and still works (a test checks the links, not the position).
2. **Week's fold-outs and the last week card** (fold-outs on Week, or Advanced): **they stay on Week, closed.** The last week card opens under the pill; the three fold-outs sit under R18's lines.
   Reasons: they hold the check against the FPL app (squad, bank, chips, selling prices: steps 1.8 and 6a, risk R7) and the settings line (R18). Closed, each costs one row.
   "After this week" leaves Week: Plan shows the same weeks (step 11f now, step 11.1g later), so nothing is lost.
3. **Players' list** (a lighter list, or only the 4 cards): **a lighter list under the 4 cards, and no "All".**
   - The filter is GK · DEF · MID · FWD, as the picture shows. Players opens on MID, the largest group. The search still finds every position (step 11e).
   - The 4 cards are the position's 4 best values (decision 5's rule; the value map's lime lines), in the order of the sort. The sort also orders the list and names the number on cards and rows.
   - Sorts: Next 6 (new, the default: the sum of the 6 heat cells), Pts per extra £m, To GW38, Owned, Price change.
   - The list: one line per player (name and tags; club · price; the sort's number), 20 rows, then "Show 20 more". A tap opens the Player page. The "so far" line and the 6 cells leave the list: the Player page shows both.
   Reasons: the 4 cards answer "who is worth the money"; the list keeps every player on the screen. The value map, the cards and the value use one position's replacement, so "All" mixed four scales (the cause of #73).
   This replaces Forecast decision 4 ("All" on Players) and the rule of #73 (All opens on To GW38).
4. **"Top at his position"** (drop it, or an Advanced screen): **it goes.**
   Reason: Players gives the same list in two taps (his position, then the sort "To GW38"). A tenth Advanced screen would repeat it.
5. **Points per extra £m, which players count:** **a player counts only when he costs £0.5m or more above the replacement.**
   - Step 3d's number does not change. Under £0.5m the number shows in `MUTED`, ranks after every counted player, and the row says why ("less than £0.5m above Schlager").
   - The rule holds everywhere the value ranks: the value map's lime lines, the 4 cards, the sort "Pts per extra £m", and the Advanced screen.
   - Reasons: the ratio divides by the price gap. At £0.1m it multiplies the points gap by 10: Leno 281 per £m (4 Dec), Gomez 59.8 (£0.2m above). £0.5m is the width of step 3b.1's cheapest price band, the band the replacement comes from.
     On the GW14 file (5 Dec 2026) the midfield top three by the plain formula (Gomez, Rudoni, Janelt: £0.1m to £0.2m above) leave the ranking; Le Fée, Ndiaye and Mac Allister lead it.
   - This is a dashboard rule. It changes no saved number and no model setting.
6. **Spot check's last result** (keep it in the browser, or drop the line): **not stored; the line goes.**
   The ticks live for the session (Streamlit's session state). After "All match" or "Something's different" the card says "This check: 15 of 15 matched, Sat 5 Dec 10:12" until the page reloads. "Something's different" adds "Tell the chat which player and line."
   Reasons: the app writes nothing (only the jobs write `data/`; the repo is public). Browser storage needs a new component for one line, and the watch list already keeps each check (R7's evidence). Build-later rule 3.
7. **The status words' rules:** confirmed, with these changes. One word has one meaning; a word that no rule sets is "Info".

   | Screen · row | Rule | Change from the picture, and why |
   |---|---|---|
   | Week · Transfers | "Good" when this week's moves pass the margin; "Hold" (`MUTED`) when no move passes | "Hold" is new: a hold week needs a word |
   | Week · Captain | N = the runs in which the captain outscores the next choice. "Clear" at 7 or more; "Coin flip" at 4 to 6; "Check" (look here) at 3 or fewer, with "Silva wins more runs; Haaland has more expected" | "Check" is new: at 3 of 10 it is not a coin flip |
   | Week · Flags | "Covered", "Check", "None" (`MUTED`), as drawn. Flagged = FPL status other than available, or FPL's chance under 100% | None |
   | Player · Minutes | "Nailed" 80%+, "Likely" 60 to 79%, "Rotation risk" under 60%; "Out" (bad) when his chance to play at all is 0 | "Out" is new: an injured player is not a rotation risk |
   | Player · Form | "Hot" when his gap is 10 or more points above the regular starters' average gap; "Cold" when 10 or more below it; else "Normal" | The picture said +12 and 0. Step 11d's "running hot" already uses 10 points (`HOT`): one word, one rule |
   | Record · How far off | "Better" or "Worse" against FPL's typical error in the newest scored gameweek; "Same" (`MUTED`) when equal at 2 decimals | "Same" is new |
   | Record · Floor to ceiling | The value line and the word use the **live** record (every scored live gameweek, with its row count): "On target" within 2 percentage points of the promise; else "Off" (look here). The back-test follows in the open row, labelled | The picture used the back-test. The live record is the clean test (R4) |
   | Record · Too high or too low | Back-test, labelled: "Watch" when a band with 50+ rows is 0.5 points or more off; else "Fine" | None. Live bands are too thin until about GW20 |
   | Record · Why we missed | "Watch" when one reason holds 40% or more of the error; else "As expected" (`MUTED`) | The picture had a word with no rule |
   | Record · Biggest misses | "Info" (`MUTED`) | The picture said "As expected" with no rule |
   | Record · Running hot, running cold | "Info" (`MUTED`). The value line: a club with 2 or more players among the 5 furthest ahead (or behind) gives "<club>'s defence" (GK, DEF) or "<club>'s attack" (MID, FWD) with "hot" or "cold"; else "No club stands out" | The rule is new (step 11g asked for one) |
   | Record · the test | "Needs 4 of 6 weeks. N passed so far." After GW18: "Passed in N of 6 weeks." or "Failed: N of 6 weeks passed." A week passes on every rule of `config/bar.json` | The picture's "Beat FPL's numbers in 4 of 6 weeks." reads as a result after one week |
8. **Step 11g:** **not built.** Record is built lean from the start, as step 11.1c. `docs/steps/step-11g-record.md` says so and points to 11.1c.
   Its rules that still hold move to 11.1c: every number keeps its source; the back-test label (R4); the model team's lines and table; Slate on the error rows (decision 9).
9. **The colour test:** **yes, with the bad-text rule.** Bad (`MAGENTA`, `#FC0A32`) is text only on `INK`, `SURFACE` and `SURFACE_HERO` (4.8:1 or more); on `SURFACE_2` and `TRACK` it is a mark only.
   The test checks the contrast pairs, and that no rule in `app/style.py` puts bad text on a `SURFACE_2` or `TRACK` background. It also checks white text on `VIOLET_FILL` (5.9:1) and `VIOLET` text on the three card backgrounds.
10. **Build order:** **seven steps, one Code session at a time** (Forecast decision 7: every step changes `app/streamlit_app.py`).
    11.1a season points by part → 11.1b the electric look, the tab bar and the Advanced tab → 11.1c Record lean, with Spot check and Back-test by season → 11.1d Week lean, with The call: 10 runs →
    11.1e Player lean, with 20 matches, How the points build up and Minutes → 11.1f Players lean, with Points per extra £m, Hot and cold and Price tonight → 11.1g Plan lean, with Squad lanes. Then 6c.
    - Each step moves a part to Advanced in the same pull request that removes it from its screen, so no feature disappears.
    - Two parts wait for their new home: the price forecast's score stays a row on Record from 11.1c until 11.1f moves it into Price tonight; Week's "After this week" goes in 11.1d because Plan already shows those weeks.
    - The model team's points card moves from Plan to a Record row in 11.1c. The back-test of past seasons moves to a new Advanced screen, "Back-test by season" (no picture), in 11.1c.
    - None of the seven steps is on the hourly jobs' path. 11.1a adds code in `src/fpl/record/` (tracking; the hourly jobs do not run it); the others change `app/` and the docs.
    - Reasons for the order: 11.1a is small, has no screen, and 11.1e needs it. 11.1b gives every later step the look, the tab bar and the Advanced row. Record (11.1c) was next (11g) and needs no team ID.
      Week (11.1d) is used every gameweek. Player (11.1e) needs 11.1a. Players (11.1f) comes after Player: its cards open the lean Player page. Plan (11.1g) is last: Squad lanes is the largest drawing.

## General rules
- The dashboard must work on a phone (390 px wide). Nothing scrolls sideways, except a wide table inside its own box.
- Every number comes from real data. Show "sample data" only in tests.
- Show the age of the data in the header of every screen.
- Show no code and no technical words. Use the words in this file ("Words", below).
- **Every forecast shows its spread, not only its average.** A floor and a ceiling, counted outcomes, or simulated runs.
- **The past and the future use one drawing.** What the model expected, what happened, and what it expects next sit on the same marks (see "The visual grammar").
- **A back-test number says so.** Numbers from the back-test carry the label "back-test" or "in-sample" (risk R4).
- Tool: Streamlit. Draw the charts as HTML and CSS through `show()`. No new chart package.
  `st.html` removes inline `<svg>` (found in step 11c, 4 Dec 2026). So a drawing with slanted lines or curves is an SVG image: an `<img>` with an SVG data address, its words in the alt text and in the text beside it (step 11c's season chart). Bars, dots, squares and tiles stay HTML and CSS.

## Why this design (4 Dec 2026)
- **The decision comes first.** The weekly job is "what do I do before the deadline". The first screen answers it: the deadline, the moves, the captain.
- **Count, do not estimate.** People judge chance better from counted outcomes (dots) than from bars or percentages. Research: quantile dotplots for phone screens (Kay et al., 2016),
  better decisions with them (Fernandes et al., 2018), FiveThirtyEight's 100 dots from 40,000 simulations (2020).
- **Use fantasy words.** Fantasy tools say floor and ceiling (Yahoo, Draft Sharks). The app says floor and ceiling, not p10 and p90.
- **One scale per list.** Range bars on one shared scale, with the scale printed. Apple Weather's 10-day bars use one scale, but users asked what they meant: so print a key.
- **Keep it dense.** The starting 11 fits on one screen. A redesign that zoomed in and hid the roster (ESPN, 2025) angered its users.

## The look: Forecast (4 Dec 2026)
Every value is a name in `app/style.py`. The theme for Streamlit's own controls is in `.streamlit/config.toml`.
No colour value is written anywhere else in `app/` (a test checks it today; keep the test).

| Name | Value | Use |
|---|---|---|
| Ink | `#0B0F14` | Page background |
| Surface | `#121820` | Cards |
| Surface 2 | `#18202B` | Tiles and boxes inside a card; plain cells in the Plan lanes |
| Track | `#1C2531` | The empty track of a bar; grid lines |
| Line | `#243042` | Card edges, dividers, empty dashed boxes |
| Row line | `#182029` | Lines between rows |
| Text | `#ECF1F7` | Body text; the "expected" dot; selected tab (as a fill, with Ink text) |
| Muted | `#9AA8B8` | Labels, second lines, axis labels |
| Faint mark | `#62738B` | Range bars (floor to ceiling, past and future), grey outcome dots, the "out" player's bar. Marks only, never text. Was `#56657A` (too faint on Surface 2 and Track: decision 11) |
| Slate | `#8EA0B5` | Neutral bars: build-up steps, miss bars, value bars; the marks of Record's error cards (decision 9) |
| Deep slate | `#3A4A5C` | Background dots on the value map only: decoration, hidden from screen readers (decision 11) |
| Lime | `#B4F03C` | Gain, a haul (6+ points), beat the forecast, a run that comes out ahead, an arrival in the Plan. Ink text on lime |
| Lime dim | `#24331A` (text `#D3F98A`) | Plan cells after an arrival |
| Magenta | `#FF5AAE` | Loss, fell short of the forecast, a run that loses, cards and goals conceded |
| Amber | `#FFC83D` (box `#1E1A0C`) | Look here: an FPL flag, "bonus provisional", the "Check the data" banner, the header dot when the data check warns |
| Green dot | `#3DD68C` | The header dot when the data check finds nothing |
| Heat 1–5 | `#16324A`, `#1F4E70`, `#2B719C`, `#5AB0E0`, `#A8DBF7` | Projected points per gameweek: under 2, 2–3, 3–4, 4–5, 5 and more. Ink text from 4. Heat 3 was `#2E78A6` (white text 4.25:1: decision 11) |
| Fonts | Barlow Condensed 600/700 (700 italic for the name) · Inter 400/500/600 | Barlow: headings, section labels (capitals, 1.5 px letter space), big numbers. Inter: everything else. Tabular numbers everywhere. Google Fonts, SIL Open Font License |
| Shapes | Cards: radius 18 px, 1 px Line edge. Tiles: radius 14 px. Chips and pills: radius 999 px | Rows 40–48 px high. Every tap target is 44 px or more |
| Glow | Lime, 24 px, 22% | Only on "The call" card. Nowhere else |

- Lime against magenta is the gain-against-loss pair. They differ in lightness, so colour-blind readers can tell them apart. Never red against green.
- Colour never carries meaning alone. A sign (+, −), a word or a shape goes with it.
- Contrast: text 4.5:1 or more on its own background; a mark 3:1 or more.
- Dropped from the neon look: the star field, the planet, Bungee, the glows by card kind, cyan and purple.

## The visual grammar
Learn it once, read it everywhere. Each mark has one meaning on every screen.

| Mark | Meaning | Data |
|---|---|---|
| White dot ● | What the model expected | `xpts` (summed for a season or a team) |
| Diamond ◆ | What he scored | FPL's points. Lime when 6 or more; white below 6. On a season total: white |
| Line from dot to diamond | Beat the forecast (lime) or fell short (magenta). On Record's error cards: Slate, with the sign and a word (decision 9) | scored − expected |
| Range bar | Floor to ceiling. 1 match in 10 lands below the floor, 1 in 10 above the ceiling | `xpts_p10` to `xpts_p90` |
| Dashed vertical line | "Now": played weeks to its left, forecast weeks to its right | — |
| Outcome dots (20) | 20 matches like this one. Hollow: he does not play. Grey: he plays and scores under 6 (0 or less is possible: cards, goals conceded). Lime: a haul, 6 or more | Hollow = round(20 × `p_0`); lime = round(20 × `p_6plus`), cut so that hollow + lime is 20 at most; grey = the rest, so the total is 20 |
| Runs (10) | 10 simulated futures of a decision, on a gain axis with 0 marked. Lime ahead, magenta behind; the average as a dashed line | Decision 10: N lime runs, N = the margin's own "better in N of 10" (rounded down). The lime runs are spread over the draws that come out ahead, the magenta runs over the draws that come out behind. The words, the colours and the margin give the same N |
| Squares (100) | How often, for the model itself: 1 square = 1 in 100 | For example the share of real scores inside the range |
| Heat cell | Projected points in one gameweek | `xpts`, on the heat steps above |
| Outlined cell | Points scored last gameweek. Lime edge when 6 or more | FPL's points |
| Dashed cell | Points on the bench: they did not count | FPL's points |

- Every chart prints its key above it and its scale under it.
- All rows of one list share one scale: 0–15 for one gameweek, 0–90 for a season so far (raise it when a value is higher).
- A range needs `xpts_p10` and `xpts_p90`. A file saved before step 3d.1 has none: draw the dot only.

## Words
| Word | Meaning |
|---|---|
| Expected | The model's average points (`xpts`) |
| Floor, ceiling | The range's ends (`xpts_p10`, `xpts_p90`) |
| Middle outcome | `xpts_p50`. Lower than "expected" for most players, because hauls pull the average up |
| Haul | 6 points or more (`p_6plus`) |
| Scored | FPL's points |
| So far | Points scored this season, GW1 to the last played gameweek |
| Expected so far | The model's expected points for the same gameweeks (see "Data the screens need") |
| vs model | Scored so far − expected so far. "+25 vs model" |
| Runs | Simulated futures of a decision. "7 of 10 runs come out ahead" |

## Navigation and header
```mermaid
flowchart LR
    H[Header: FPL·ORBIT, data dot] --> N{Week · Players · Plan · Record}
    N --> W[Week]
    N --> PL[Players]
    N --> P[Plan]
    N --> R[Record]
    W -- tap a player --> PP[Player page]
    PL -- tap a player or a dot --> PP
    PP -- back --> PL
```
- **Header (every screen, stays at the top):** the name **FPL·ORBIT** (Barlow Condensed 700 italic, the dot lime). At its right: a dot and "Data 16 h old".
  Green dot when the data check finds nothing; amber dot when it warns. The browser tab says "FPL·ORBIT".
- **"Check the data" banner:** only when a save is missing or late (risk R12). An amber box under the header, one line per problem. The rules: `docs/how-it-works.md`, "Data age, warnings and spot check".
- **Section bar:** four equal segments under the name: **Week · Players · Plan · Record**. The selected one: Text fill, Ink text. 44 px high. It stays at the top when the page scrolls.
- **Player page:** opens from any player name or dot. A back link at the top left. No section bar on it.
- Dropped: the tagline "Projected points for every player…", the planet.

## Screen: Week
The weekly decision. In this order:

1. **Deadline.** "GW14 DEADLINE" (section label), then the date and time large, and the time left at the right in lime ("1d 3h").
   Under it a thin bar: the share of the time from the last deadline to this one that has gone. The time is in the reader's own time zone, named ("12:00 CET"); UTC when the browser gives none (decision 3).
2. **Last week · GWnn** (a card). The team's points large in lime when it beat the forecast, then "points, 31 more than the forecast".
   One line on a 0-to-max scale: the average manager (a tick, FPL's `average_entry_score`), the forecast (white dot), your points (diamond), a line between dot and diamond.
   Labels under it: "avg 39 · forecast 47.1 · you 78". One sentence names the top scorers and the bench points that did not count.
   An amber tag "bonus provisional" until FPL marks the gameweek finished and checked.
   **During a live gameweek** the card is "This week so far · GWnn": points so far against the forecast for the same finished players (step 4.5's line and step 4.5.1's rule).
   No team ID: no card.
3. **The call** (a card, lime edge and the only glow). In this order:
   - Section label "THE CALL", then one line in large type: "Make 2 transfers. Captain Haaland." Or "Save the transfer. Captain Haaland." Or "Hold: no move fits the bank."
     The words of each case come from step 6a and 6b's move line ("Words kept from Version 1"), cut to the decision.
   - **Runs:** "10 ways GW14–19 could go after these moves". The 10 runs on a gain axis (−20 to +60, 0 marked, the average dashed). Under it: "7 of 10 runs come out ahead" and "+22.0 pts avg".
     On hold: the runs of the best plan that failed, and "Below the margin, so hold".
     The runs belong to the number that decides (decision 10): with a move this week, "these moves, then hold" (step 6b's rule b); with a saved transfer or a hold, the whole plan.
   - **Each swap:** "Each swap · projected points GW14–19". Per swap, two bars on one scale: the player out (Faint mark), the player in (lime), each with his 6-week sum; the gain at the right ("+8.4").
   - **Why, in one sentence.** Use "vs model" when it explains the move: "Both players out are running hot: Evanilson is 32 points above what the model expected so far, Ajer 25."
     Then why the total is larger than the swaps, when it is (the captaincy).
   - **Captain:** "Captain Haaland 4.9", "vice Silva 4.8". Ten tiles: N filled "H", the rest outlined "S". "A coin flip: Haaland scores at least as much as Silva in 5 of 10 runs." (Say "a coin flip" only for 4, 5 or 6 of 10.)
     N is step 6a's captain share, rounded down (decision 10). A tie counts for the captain, as in step 6a.
   - **Two lines from risk R18, always shown:** "Settings not yet tested." and "Moves made since the GW13 deadline are not counted."
   - Notes in amber when needed: "The data check found a problem … Check the advice before you use it." · "Low confidence: X (new player). These numbers stand on little data."
4. **Flag strip** (amber box): one line per flagged player in your 15. "Anderson doubtful, 75%. He's on your bench, and the numbers already allow for it." No strip when no one is flagged.
5. **Your lineup** (after this week's moves). A three-way switch, 44 px: **GW14 forecast · GW13 result · Season so far**. Default: GW14 forecast.
   Eleven rows, in position order. Each row: name with C, V and IN tags; a second line; a bar on the view's scale; a number at the right.

   | View | Second line | Bar (shared scale) | Right | Under the rows |
   |---|---|---|---|---|
   | GW14 forecast | position · opponent (H/A) | range bar + white dot, 0–15 | expected | "Expected for the XI, captain counted twice: 51.0" · the bench with expected points and flags · "Every starter's floor is 0 or 1 and every ceiling is 7 or more…" (true sentences only; write them from the data) |
   | GW13 result | position · last opponent | that gameweek's saved range + dot + diamond + line, 0–15 | scored, lime if 6+ | "Inside the range the model gave before the match: 10 of 11" · the bench's points ("Bench points only count through automatic substitutions") · who beat the ceiling, who fell furthest short |
   | Season so far | "89 scored · 64 expected" | dot (expected so far) + diamond (scored so far) + line, 0–90 | vs model, lime + or magenta − | "This XI so far: 701 scored, 552 expected, +149" · the bench's gaps · the regular starters' average gap (see Record) and who leads |

   During a live gameweek the GW13 result view is "GW14 so far": points so far (provisional), the saved projection for the same players (step 4.5.1).
   A blank gameweek: 0 and "no match". A double gameweek: the sum of his matches; no range (step 3d.1 has none for a sum), "2 matches" in the second line.
6. **After this week** (a card): five tiles GW15 to GW19 with the number of moves and "N free". "Whole plan +32.9 pts, ahead in 8 of 10 runs. Only this week is fixed." A link "See the plan".
7. **Fold-outs** (rows that open in place, 52 px): **Best single moves** (step 6a/6b's table) · **Squad, bank and chips** (step 1.8's tiles and tables: bank, squad value, free transfers, chips, selling prices) · **How this was worked out** (the settings line, what "gain" and "runs" mean).
8. Small print: "Projections made 21:16 UTC · 2,000 runs per decision · so-far numbers from the back-test and the saved files".

- **No team ID:** the deadline, then a card "Your team" with step 1.8's two steps to add the ID. The other sections are hidden.
- **Messages in place of the call:** step 6a's messages ("Words kept from Version 1") stay, in a plain card.
- **Privacy (risk R13):** the app shows the squad and the plan to anyone with the link. It never shows the manager's name, team name, rank or ID.

**As built in step 11d (4 Dec 2026)** (`app/week_view.py`, `app/week_render.py`; `docs/img/step-11d-move-390.png`, `-hold-390.png`, `-live-390.png`):
Step 11.1d (5 Dec 2026) replaced the deadline card, the call, the flag strip, your lineup and "After this week" with Week lean ("Screen: Week (lean)"). They are kept below as the record of step 11d.
Still built as described: the last week card (a tap on the pill opens it), the fold-outs, the small print and the messages. `app/week_view.py` still gives the numbers.
- **Order:** deadline, last week, the call, the flag strip, your lineup, after this week, three fold-outs, small print. The deadline shows before the projections load; last week shows before the advice.
- **Deadline:** "GW13 DEADLINE", the time left large in lime ("1d 3h"), then "left · Sun 13 Dec, 11:00 GMT", and the bar of the time gone. No deadline left: "No deadline is left this season."
- **Last week · GW12:** your points large: lime when the whole points beat the forecast, magenta when they fell short, white when equal. "points, 4 more than the forecast".
  Your points count as step 4.5 counts them: no automatic substitutions (FPL's total can be higher). The forecast is step 4.5.1's, for the same players.
  Changed by step 4.6 (6 Dec 2026): a finished gameweek counts as FPL counts it. FPL's automatic substitutions (its own list, else FPL's rule on the saved results), the vice ×2 when the captain played 0 minutes.
  The card names them ("FPL's automatic substitutions: X came on for Y."; "Captain A played 0 minutes: the vice-captain B counted instead."); the bench line reads "Bench: N points, not counted." The forecast follows the same 11. A live gameweek is unchanged.
  The scale line: the average (a tick), the forecast (dot), you (diamond), with "avg 48 · forecast 34.7 · you 39". "Most points: X 12, Y (captain, ×2: 18)." The bench points, the chip.
  The average gets "(provisional)" and an amber note until FPL marks the gameweek finished and its data checked (the saved season file holds both flags).
  A Free Hit at that deadline: the Free Hit squad counts (step 4.5's rule). Your last deadline with no results yet: no card. FPL down (live): "GW14 so far: FPL did not answer. Try again later." in the card.
- **The call:** the line ("Make 2 transfers (−4). Play Bench Boost. Captain X." · "Save the transfer." / "Save your 5 free transfers." · "Hold: no plan passes the margin." · "Hold: no move fits the bank." ·
  "Play your Free Hit: 11 moves, no hit."). The runs as ten bars from 0 (lime above 0, magenta at 0 or below), 0 marked, the average dashed; the axis fits the runs in steps of 5.
  A chip that plays: its own runs against waiting, above the move's runs. A Wildcard or Free Hit: its move line in place of the swaps. Then "why", the captain tiles (the first letters; "C" and "V" when they are the same letter),
  the chip line (muted when no chip plays), R18's two lines (the deadline of your squad), and the amber notes.
- **Your lineup:** the switch (Text fill when selected, as the section bar), then a card "Your lineup · 4-4-2 · GW13 forecast". Rows of 44 px. Tags: C (Text fill), V (outlined), IN (lime), the flag ("75%", amber).
  The result view shows only when your last deadline has results (saved, or live). A player whose match has not started: "–", no diamond. Season so far: "loading" until step 11a's tables are ready.
- **After this week:** five tiles (moves or "Save", the chip tag, the hit, "N free"), the whole plan's words, step 6b.1's chip lines, "See the plan".
- **Fold-outs** are HTML `details` (no script, closed at first): Best single moves (step 6a's table) · Squad, bank and chips (step 1.8's card: the line, four tiles, the squad table with step 4.5 and 4.5.1's column and line during a live gameweek, the chips table) ·
  How this was worked out (step 6b's move line, what gain and the runs mean, the plan strip and its chip lines, the settings line).
- **Small print:** "Projections made 07:00 GMT · 2,000 runs per decision · so-far numbers from the back-test (in-sample) and the saved files · Call built in 7 s". The seconds are the advice's own, as in the settings line: the part that can take long.
- **Messages** (no squad, FPL did not answer, an unknown or bad ID, the advice did not load): a plain card. With a squad, R18's two lines go in the card too.

## Screen: Players
Who is worth the money.
Step 11.1f (5 Dec 2026) replaced this screen with Players lean ("Screen: Players (lean)"): no "All", four cards, a lighter list. The list's "so far" line, its 7 cells per player and its sentence are gone; the value map stays, in the lean look.
They are kept below as the record of step 11e. `app/players_view.py` still gives the value map and lean decision 5's rule.
1. **Position filter:** All · GK · DEF · MID · FWD (44 px); the page opens on All. A search button opens a search field; the search looks in every position (decision 4).
   With All: the list only, and "The value map needs one position. Pick one above."
2. **Value map** (a card per position): "VALUE MAP · MIDFIELDERS", "points GW14–38".
   - Each dot is a player you can pick (FPL's hidden players left out) with 20 or more points to GW38. X: price. Y: points to GW38. Background dots in Deep slate.
   - The replacement player (step 3d's rule: the best regular starter in the cheapest band that has one) is a ring, labelled with his name and "£4.9m bench option".
   - Lines from the ring to the 4 players with the most points per extra £m (lime lines, lime dots) and to the 2 players with the most points (dashed Slate lines, white dots). Names next to the dots.
   - Under it: "Each dot is a midfielder. Lines start at the cheapest good starter. The steeper the line, the more points each extra £m buys."
   - Tap a dot: the Player page.
3. **"Most points per extra £m"** (the list). Header: "GW13 scored · GW14 → GW19".
   Each row (64 px): name with tags (FPL flag in amber: "75%", "back 13 Dec"; "▲ tonight", "▼ tonight", "locked" from step 1.9); club · price · "84.9 to GW38";
   "46 so far · −5 vs model" (the gap in lime or magenta); a strip of 7 cells: last gameweek's points (outlined) and 6 heat cells; points per extra £m large in lime at the right.
   Tap a row: the Player page.
   - A sentence under the list from the data: who is behind the model, who is ahead, and "The ranking uses only the forecast from here, not points already scored."
   - "Below floor" (magenta) for a player under the replacement, as today.
   - Sort button: points per extra £m (default) · To GW38 · Owned · Price change (step 5.1, 1.9).
     Changed 4 Dec 2026 (review of step 11e): All opens on To GW38, one position on points per extra £m. Reason: on All, the value sort put £4.5m keepers first (Leno 281 per £m).
   - Under the list: "Show players FPL hides (N)" (step 5.1's switch and messages), the price forecast's source line (step 1.9), and the replacement per position with his points.
   - The key: outlined cell = scored last week, lime if 6+; the heat steps.

**As built in step 11e (4 Dec 2026)** (`app/players_view.py`, `app/players_render.py`; `docs/img/step-11e-all-390.png`, `-mid-390.png`):
- **Order:** a line ("Forecast for GW14 to GW38 · team news saved … · Tap a player to open his page."), the position filter, the search field, the value map (or the note), the sort, the list, "Show 20 more", the price line, the switch, the value note.
- **Search:** the field is always open (no search button). With a search, the list looks in every position; the value map keeps the filter's position.
- **Value map:** an SVG image (grid and lines) under HTML dots, in one tap component with the list's script. `st.html` removes inline SVG (step 11c), and the lines are slanted.
  The marked dots (lime, white, the ring) are links with their names; background dots are tap targets with no words, hidden from screen readers. The image's alt text gives the map in words.
  The scales fit the dots and the ring: prices in steps of £0.5m, £1m, £2m, £2.5m or £5m; points in steps of 10, 20, 25, 50 or 100; at most 6 steps. Names move down so that they do not overlap.
  The ring's label: "Schlager · £4.9m bench option". A position with no dot: "No midfielder you can pick has 20 or more points to GW38."
- **The list:** "pts per extra £m" large at the right, "with captain: X" and "N% owned" under it (the Owned sort needs its number). The card's title follows the sort ("Most owned").
  The flag tag is Week's rule ("75%", or "Injured" with no chance). The price marks are tags next to the name: "▲ tonight" and "▼ tonight" amber, "locked" grey.
  "so far" says "in 5 of 11 GWs" for a player with fewer counted gameweeks (edge case F42); "so far loading" while step 11a's tables load. A hidden player: "Hidden by FPL: <news>" in its place, grey cells.
  Last gameweek's cell: FPL's points from step 2's saved results; "–" with "no match" or "no result" in its title. The opponents are in each cell's title, in capitals.
  20 rows at first; "Show 20 more (239 left)" adds the next.
- **The sentence:** among the 10 best values in the list (players FPL hides have none), the player furthest ahead of the model and the one furthest behind, by whole points (half rounds up).
  Then "The ranking uses only the forecast from now, not the points already scored." Under it the back-test label of "so far" (risk R4, step 11c's words).
- **Taps:** a tap on a dot or a row opens the Player page (`?section=players&player=<id>`). A click with a modifier key opens the name's link in a new tab.

## Screen: Player
One player's past and future. In this order:
Built in step 11c (4 Dec 2026). Its 18 changes to accept (for example the address `?section=…&player=…`, one set of dots per match in a double gameweek) are in `docs/steps/step-11c-player.md`.
Step 11.1e (5 Dec 2026) replaced items 3 to 9 with Player lean ("Screen: Player (lean)") and its three Advanced screens; "Top at his position" is gone (lean decision 4). They are kept below as the record of step 11c.
Still built as described: the address, the back link, the tags of item 2, the hidden player and the unknown link. `app/player_view.py` still gives the numbers.
1. Back link ("Players" or "Week"). At the right: "Results to GW13 · bonus provisional" when it applies.
2. **Name** large; tags: "IN THIS WEEK" (lime) when the call buys him, the FPL flag (amber), price change. Second line: position · club · price · "owned by 76%". FPL's news under it, when he has a flag.
3. **Three tiles:** "So far 89" with "+25 on the model" (lime or magenta) · "GW14 at BRE 4.8 expected" · "GW14–38 112.6, 1st of 569".
   Confidence when not high, under the tiles: "Low confidence: new player. These numbers stand on little data." (step 3d.1's label and reason).
4. **His season** (a card, "running total"): a chart from GW1 to GW38.
   Scored so far (a solid Text line) and expected so far (a dashed Slate line) to the last played gameweek; the gap between them shaded lime when ahead, magenta when behind.
   A dashed vertical "now". From "now", a dotted Text line: scored so far + the forecast for each remaining gameweek, to "≈202 by GW38". End labels: "89 scored", "64 expected", "≈202 by GW38".
   One sentence: "He is 25 points ahead of what the model expected week by week. Regular starters sit about 6 ahead on average, partly because the model allows for being dropped. 25 is far beyond that."
   (The regular starters' average is computed, as on Record.)
5. **Week by week** (a card): one column per gameweek, GW1 to the next 6 forecast weeks, on a 0–15 scale. Played weeks: dot (expected), diamond (scored), the line between them.
   A dashed "now" line. Forecast weeks: the range bar and the dot. Gameweek numbers under the columns.
   The key under it. One sentence: "Last week he scored 8 against an expected 5.3. Next six: BRE (A), CHE (H), …"
   A gameweek with no match: no marks, the number only. A double gameweek: the sum, "×2" over the column.
6. **GWnn · 20 matches like this one** (a card): the outcome dots; the counts in words ("1 he doesn't play · 12 he plays and scores under 6 · 7 he hauls, 6 or more");
   floor, middle outcome, ceiling as three large numbers; one sentence on why "expected" is above the middle, and his own haul count so far ("hauled in 9 of 13 weeks").
7. **How the 4.8 builds up** (a card): one step per part, each starting where the last ended (a waterfall): appearance, goals, assists, clean sheet, saves, defensive points, bonus, then cards and goals conceded (magenta).
   Parts at 0 are left out. The total as a white bar and a large number. Then step 5's tiles in one line: fixture factor ("×0.95 at BRE"), form factor ("×1.01"), and the two-method sentence ("A second method, points per minute, gives 4.82, a difference of +0.05…").
8. **Minutes** (a card): 20 squares (full 90, 60–89, under 60, not at all) from the bucket chances; "79 expected"; the counts in words.
9. **Top at his position** (a card): the 5 players with the most points GW14–38 at his position, with "so far" in a column and a bar for GW14–38. One sentence: "From here on, Haaland leads the next forward by 29.1 points."
- **Hidden player** (status `u`): "Hidden by FPL: <FPL's news>" under the name; no forecast cards.

## Screen: Plan
Step 11.1g (5 Dec 2026) replaced this screen with Plan lean ("Screen: Plan (lean)") and Advanced › Squad lanes ("Advanced: Squad lanes"). The summary card, the lanes grid and the rows under it are gone; their numbers are on the ring, the rows and Squad lanes.
What happens to your squad.
0. **Switch:** "Your team · Model team" (44 px), at the top (decision 1). With no team ID it opens on Model team. The model team's lanes, captain, moves, free transfers and hits come from its saved files (step 6a.1).
1. **Summary:** "THE NEXT 6 GAMEWEEKS", the plan's gain large in lime ("+32.9"), "points over holding", "ahead in 8 of 10 runs", a strip of 10 bars (lime ahead, magenta behind), "Only GW14 is fixed. The rest is redrawn after every update."
2. **Squad lanes** (a card): one row per place in the squad (15), grouped GK, DEF, MID, FWD; the row's label is today's player.
   Columns: the last played gameweek ("GW13 scored"), then GW14 (solid header: fixed) and GW15 to GW19 (dashed headers: can change).
   - The played column: that player's points; outlined; lime edge when 6+; dashed and Muted when he was on the bench.
   - Forecast columns: a three-letter code. Lime cell with Ink text where a player arrives; Lime dim where he stays after arriving; Surface 2 where today's player stays.
   - Rows under the lanes: **Captain** (codes), **Moves** (number), **Free** (free transfers), and **Hit** in magenta ("−4") only when the plan takes one. Chips (step 6b.1): a **Chip** row with the chip's name in the gameweek it is played.
   - Each column is 37 px or more at 390 px. No sideways scroll.
3. The key under the lanes. One sentence: "No hits: every move fits inside the free transfers." (from the data) and "Read across a row to follow one squad place, from what it scored last week to who holds it next."

**As built in step 11f (4 Dec 2026)** (`app/plan_view.py`, `app/plan_render.py`; `docs/img/step-11f-your-team-390.png`, `-model-team-390.png`, `-chip-390.png`):
- **Switch:** a segmented control, 44 px, the section bar's look. With a team ID it opens on Your team; with none, on Model team. "Your team" with no ID shows Week's setup card.
  Model team never waits for the projections: it reads only its saved files.
- **Summary:** "THE NEXT 6 GAMEWEEKS" (the plan's horizon), the gain large ("+5.1", lime above 0), "points over holding every week" (", after hits" with a hit), "ahead in N of 10 runs" in bold.
  The 10 runs as vertical bars from 0 (lime ahead, magenta at 0 or below, the average dashed), a key above and the scale under it. The average line is the plan's gain (Week's rule, decision 10).
  A model team file saved before step 11a: step 5.2's ten tiles ("N of 10") and "Saved before step 11a: the count only, no values for the runs."
  Status lines from the data: a first squad; a hold names the margin ("No plan passes the margin (better in 7 of 10 and 1.0 points or more; with a hit 8 of 10 and 2.0 points), so this week holds.") and marks later moves as "below the margin: they can change";
  a Free Hit or Wildcard this week: "GW14 plays the Free Hit: the chip line under the lanes gives its own gain. The number above is the rest of the plan, from the squad that returns."
  Then "Only GW14 is fixed. The rest is redrawn after every update." (your team) or "… at the model team's next save." (model team). Your team: risk R18's two lines under it.
  The model team: "Plan for GW14, fixed at the deadline (…)." at the top, and "No decision was saved for GW15: …" when a later deadline passed with no file (F37).
- **Lanes:** a key ("arrives", "stays after arriving", "today's player", "scored: lime edge 6+, dashed on the bench"), then one grid per row with the same columns, so nothing scrolls sideways.
  The name column 56 px or more; each gameweek column 37 px or more (37.4 px at 390 px, measured in Chromium). The card's side padding is 10 px (16 px elsewhere) to make room.
  A place's label is today's player (your team: FPL's slots; the model team: its file's 11, then its bench, with this week's buys mapped back to the players they replace).
  A move puts the in player in the out player's place. A Free Hit this week holds its squad for that week only; the next week starts from the squad that returns. A chip planned later changes no lane: the Chip row shows it.
  Codes: the first three letters of FPL's short name after its initial, in capitals, accents dropped ("B.Fernandes" → FER, "Ødegaard" → ODE). A clash takes the first, second and last letters, then other fallbacks: unique on one screen. The full name is in each cell's label.
  The played column: the gameweek before the plan's first. "GW13 scored", or "GW13 so far" while it is being played. "–" for no match or a match not started. Dashed when he was not in the 11 (the bench; outside a Free Hit squad), with no automatic substitutions.
  No column, with a line under the lanes: the model team's first squad ("No GW13 column: the model team's first squad is for GW14."), or no results yet.
  A player FPL hides keeps his code, greyed, and his name is greyed. The headers: this gameweek solid with "fixed"; later weeks dashed ("can change" for screen readers). A plan longer than 6 weeks shows its first 6, with a line.
- **Rows under the lanes:** Captain (codes; this week the file's own captain), Moves, Free ("–" for a first squad), Hit ("−4" in magenta; the row only when a week has a hit), Chip (the WC, FH, BB, TC pill; only with a chip).
  Then the sentence: "Hits: −4 in GW17. Each move beyond the free transfers costs 4 points." · "No hits: every move fits inside the free transfers." · "No hits: the Free Hit's moves are free, and every other move fits inside the free transfers." · "No moves: the plan holds every week."
  Then the key sentence, the moves in full names week by week ("GW16: Ives → Quinn, Nash → Reed."), and step 6b.1's chip lines.
- **Small print:** your team: the chip line and the settings line. The model team: its move line, its chip line, its detail line and the rule line.
- **The model team's points card** stayed at the bottom of the Model team view until Record was rebuilt. Step 11.1c (5 Dec 2026) moved it to Record's row "Model team"; FPL's numbers team is only there.

## Screen: Record
"Checking our work". Is the model any good? In this order:
1. **Title and verdict:** "Checking our work", then one sentence from the newest live result: "In GW13 (provisional) the model missed by less than FPL's own numbers. The real test runs for six gameweeks."
2. **The bar's six gameweeks** (GW13–GW18): six boxes. Pass: lime edge, "pass". Fail: magenta edge, "fail". Being scored: amber dashed edge, "scoring". Not yet: dashed Line edge. "Pass or fail is set per gameweek once FPL locks it."
3. **How far off, per player** (a card, "shorter is better"): the newest gameweek's typical error, ours (lime) against the season average and FPL's own (Faint mark), as bars; "provisional" while it is.
   Then the back-test's three bars, thinner, labelled "Back-test · 126 past gameweeks · settings tuned on these, so flattering" (risk R4).
   Then step 4.2's picks: our top 20 and our captain against FPL's, the season average's and the best, as a line of numbers.
4. **Running hot, running cold** (a card, "GW1–13 · 600+ min"): the 5 players furthest ahead of the model and the 5 furthest behind, among players with 600 or more minutes.
   Each row: name, position · club, dot (expected so far) and diamond (scored so far) on 0–90, the gap at the right.
   A sentence from the data (example: "Whole defences move together: Brighton's is running hot, Man Utd's cold."), then: "Regular starters average about +6, partly because the model allows for being dropped, so read these gaps against that."
   The average is the mean gap of the same group (600+ minutes), computed each time (+5.9 on 4 Dec 2026). Under it: "Expected so far: the back-test for GW1–12 plus the forecast saved for GW13. Your own players are on Week, under Season so far."
5. **Luck: goals against xG** (a card): step 4's luck table and its rules, in the new look. Its own card (decision 5).
   The rules (from the old Track record, 30 Nov 2026): players sorted by how rare the gap is, rarest first; "How rare" is the chance that luck alone gives a gap this big or bigger (not "the chance of pure luck").
   A note gives both counts ("Of 78 gaps with 2+ xG or 2+ expected assists, luck alone puts about 9 under 10%. Here: 5."). The luck score shows only with 2+ xG (or 2+ expected assists).
   The note ends: "A big luck score usually does not last. Most players return toward their xG."
6. **Does the range hold?** (a card): 100 squares, the share inside the range in Slate, the rest outlined magenta; the share large ("93.4%") and "of real scores landed between floor and ceiling. The promise was about 93%." Live and back-test, each labelled.
7. **Too high or too low?** (a card): one row per projected band (0–2, 2–4, 4–6, 6–8, 8+) with its count; a dot left or right of a centre line (±2 points; "◀ too low", "too high ▶"); the difference at the right.
   A band with fewer than 50 rows: a dashed hollow dot and "too few to read". Then the four positions on the same kind of row (bias by position).
8. **Why we missed** (a card): one Slate bar per reason, largest first, with its share (step 4.1's reasons). One sentence: the top three reasons' share.
9. **Biggest misses** (a card): the 5 largest misses of recent gameweeks. Each row: name, "GW12 · goals"; dot (expected) and diamond (scored) on 0–20, the line between them.
10. **Model comparison** (a card, only with more than one active variant): step 4.2's table, in the new look.
11. **FPL's price forecast** (a card): step 1.9's card, in the new look.
12. **Spot check** (risk R7), at the end: step 5's 3 players and the button "Pick 3 other players".
- **The model team** (decision 1): a card after "How far off, per player": the three teams' points as three running-total lines and step 6a.1's table.
  The lines differ in style as well as colour: Model team solid Text, No transfers dashed Slate, FPL's numbers dotted Faint mark, each with its name at the line's end.
- Record's error cards (Biggest misses, Too high or too low, the bias by position) use Slate marks; the sign, the side and a word give the direction (decision 9).

## Where today's app goes
| Today (Version 1) | In the Forecast design |
|---|---|
| Header: name, data pill, tagline, planet | Header: name and data dot. Tagline and planet dropped. The deadline moves to Week |
| "Check the data" banner (orange) | The same banner, amber |
| Tab bar: Projections, Your team, Model team, Track record | Section bar: Week, Players, Plan, Record; and the Player page |
| Projections table (filters, sorts, columns, value column, hidden players, price marks) | Players: value map and list. Filters, sorts, the switch, search messages, price marks and the value rule carry over. Built in step 11e (4 Dec 2026): the table is gone |
| Panel "How the number is built" | Player page: 20 matches, build-up, minutes. Fixture and form factors and the two-method sentence carry over. Built in step 11c (4 Dec 2026): the panel is gone |
| Your team: flagged box | Week: flag strip |
| Your team: pitch, bench, IN/OUT tags | Week: "Your lineup" rows (three views), the formation in the card's title. The pitch is dropped (decision 2) |
| Move line, "better in" dots, captain line | Week: "The call" (runs, swaps, captain tiles) |
| Plan strip | Week: "After this week"; Plan: squad lanes. Built in step 11f (4 Dec 2026); the strip stays in Week's fold-out "How this was worked out". Step 11.1d (5 Dec 2026): "After this week" left Week (lean decision 2). Step 11.1g (5 Dec 2026): Plan's rows, and the lanes as bars on Advanced › Squad lanes |
| Best single moves, settings line, notes | Week: fold-outs and amber notes |
| Your team: tiles and tables (bank, value, free transfers, chips, selling prices) | Week: fold-out "Squad, bank and chips"; Plan: the Free row |
| This gameweek so far (step 4.5) and the projection under the points (step 4.5.1, built 4 Dec 2026) | Week: "This week so far" card and the lineup's result view. Step 4.5.1's words and rules carry over. Since step 11.1d (5 Dec 2026): the pill (a tap opens the card) and YOUR TEAM's result view |
| Model team tab | Record: the card "The model team" (points). Plan: the switch "Your team · Model team" (squad and plan). The tab goes (decision 1). Built in step 11f (4 Dec 2026): the pitch, the card and its move card are gone; the points card stayed at the bottom of Plan until step 11.1c (5 Dec 2026) moved it to Record's row "Model team" |
| Track record: Scoreboard, GW so far, key numbers, calibration, bias, why we missed, luck, biggest misses, price forecast, spot check, model comparison | Record, in the order above. Built lean in step 11.1c (5 Dec 2026): the test ring and one row per part; Spot check and Back-test by season on Advanced; the tab is gone |

## Words kept from Version 1 (built in steps 6a.1 to 6b.1)
These are the words of today's app that the lean screens still use: Week's fold-outs, Plan's small print and the lines under Squad lanes.
They were the last part of the appendix "Today's app (Version 1)"; step 11.1g (5 Dec 2026) deleted the rest of the appendix and moved them here.
Step 11f (4 Dec 2026) deleted the pitch view (`app/pitch.py`) and the Model team card. Step 11.1c (5 Dec 2026) deleted the card "Model team: points": its numbers are Record's row "Model team". These parts stay:
- **The model team's words** (Plan's small print since step 11f): the move line ("Move: X → Y, +2.4 points over 6 gameweeks, better in 8 of 10." · "Moves: X → Y, A → B (−4). These moves, then hold, gain … The whole plan gains … It makes 1 move later." ·
  "Save the transfer: the plan makes 2 moves later and gains …" · "Hold: save the transfer. The best move (X → Y) gains 0.8 points …" · "Hold: no move fits the bank." · "First squad: picked fresh for £100m. £0.0m left in the bank." · "No transfers: this team keeps its first squad all season.");
  a Wildcard or Free Hit names its moves ("Free Hit for this gameweek: A → B, … (11 moves, no hit). Your squad returns at the GW15 deadline. …"); a file of step 6a.1 keeps its old line.
  The detail line: the numbers used, the save time, the player list's time, free transfers, bank, settings, missed deadlines. The rule line: "The model team plays FPL by FPL's rules: £100m, one free transfer a gameweek (up to 5 saved), 4 points for each move beyond the free ones, and the chips. Its plan and its chips must pass the same margins as your advice; only this week's moves are made. …"
- **Your advice's move line** (Week's fold-out "How this was worked out"; the call's line is cut from it) names the players out (before each arrow):
  "This week: X → Y, A → B (−4). These moves, then hold, gain +2.2 points over 6 gameweeks (hits taken off), better in 8 of 10.
  The whole plan gains +3.1 points …, better in 9 of 10. It makes 2 more moves later." With no later move, one set of numbers: "The plan gains …".
  Or "This week: save the transfer. The plan gains … It makes 2 moves later." Or "Hold: save the transfer. No plan passes the margin. The best plan (X → Y this week) gains …" (and, when it makes later moves, "These moves, then hold, gain …": why it fails).
  Or "Hold: no move fits the bank." / "Hold: you have no free transfer, so no move is worked out."
- **The strip "Plan"** (Week's fold-out): one row per gameweek. Left: "GW15" and, below it, "fixed" (this week) or "planned, can change".
  Right: the moves ("X → Y, A → B") or "Save", the hit ("−4"), then "Captain X · 2 free transfers". The text wraps, so 390 px never scrolls sideways.
  A note: "Each move beyond the free transfers costs 4 points (a hit, shown as −4)." Step 6b.1: a chip tag before the moves of each week with a chip: WC, FH, BB, TC (amber pill, dark text; screen readers hear the chip's name).
  A Wildcard or Free Hit week says "Free Hit: 11 moves, no hit" (the move line lists them).
- **Lines under the strip and under Squad lanes' key** (step 6b.1, plain text; under Plan's lanes until step 11.1g): "Planned: Bench Boost GW17, Triple Captain GW18." · "Later, beyond the horizon: Bench Boost GW33." ·
  "On hold: Wildcard (set 2), Free Hit (set 2). A Free Hit or Wildcard waits for a week inside the horizon." ·
  "Not planned: Bench Boost. It gains no points in the weeks the advice looks at (one chip a gameweek; a Wildcard: this week only). If nothing changes, it is lost at its set's end." ·
  "Set 1 ends at the GW19 deadline (Fri 1 Jan): 3 chips left, 6 deadlines." and, with more chips than deadlines, "One chip a gameweek: 1 will be lost."
  A chip name gets "(set N)" when the same chip is left in both sets. The note: "If you already played a chip for GW14, this advice does not know it. FPL shows a chip only after the deadline."
- **The chip line** (Plan's small print; Week's call): "Play Triple Captain: Haaland scores three times. +5.2 points against waiting, better in 7 of 10." ·
  "No chip this week. The best chip now, Bench Boost, gains +1.2 points against waiting, better in 6 of 10: below the margin (7 of 10 and 2.0 points)." · "No chips left to play."
- **Best single moves** (Week's fold-out): step 6a's best three: Best single moves (X → Y) · Gain · Better in · Bank after; "(this week)" marks one when this week's plan is that one move.
  The suggestion is the best move that passes the margin (decided 2 Dec 2026), so a row above 7 of 10 can have less gain than a row below it.
- **The settings line** (Week's fold-out; Plan's small print): "For your squad at the GW13 deadline. Settings: horizon 6, 7 of 10, 1.0 point; with a hit 8 of 10, 2.0 points; up to 2 moves a week, 20 plans kept. Projections made 14:05 UTC. Built in 2 s."
  Step 6b.1 adds: "a chip 7 of 10 and 2.0 points against waiting, a Wildcard 8 of 10 and 6.0 points". The gain note: "A chip's gain: its points against waiting, on the same runs."
- **Messages in place of the advice** (Week and Plan: a plain card with R18's lines): "The advice needs the model's rows, and they did not load. The other tabs say why." ·
  "The optimizer's settings did not load (config/optimizer.json). Details: …" · "The best 11 needs 1 goalkeeper, 3 defenders, 2 midfielders and 1 forward that the player list knows."
- **"Better in N of 10" as ten tiles** (step 5.2): ten dots, N filled lime, the rest empty, and "N of 10" next to them. One label for screen readers. Since step 11f: Plan's count for a model team file saved before step 11a (since step 11.1g: in the fold-out "The whole plan's 10 runs" on Squad lanes).

## Data the screens need
| Data | Where it comes from | Status |
|---|---|---|
| Projections per player per gameweek, with range, haul chance, chance of 0 minutes, parts, minutes, confidence | Step 3d and 3d.1 (`projections`; saved files `data/projections/`) | Exists |
| Points scored per player per gameweek | `data/gameweeks/gwNN.json.gz`; the live gameweek from step 4.5 | Exists |
| Scored so far | The sum of the gameweek points, over the same gameweeks as "expected so far" (step 11a). FPL's `total_points` (daily file) is the check: equal when no gameweek is left out | Exists |
| **Expected so far** per player | The Track record's rows for this season: the back-test (`projected`) for the gameweeks before the first live file (GW1–12), the live record from GW13 (saved, or rebuilt by rule 5). Sum per player. Label the back-test part (R4). A gameweek with results but no saved or rebuilt file is left out on both sides, and counted | **New**, step 11a. The back-test of this season takes about 40 s: made in the background, once per data update; the page never waits for it |
| Gameweek forecast and scored for the team | Step 4.5.1's rule: saved projections × FPL's multipliers, the same finished players | Exists (step 4.5.1, built 4 Dec 2026) |
| Average manager's points | FPL's `average_entry_score` per gameweek (season file in `data/daily/`) | Exists |
| The 10 runs | The optimizer's gain over its draws, by decision 10's rule. Saved in the model team's files too | **New** output of step 6a/6b, built in step 11a |
| Captain against vice share | Step 6a's captain line | Exists |
| Value map | Projections, prices, the replacement (step 3d) | Exists |
| Regular starters' average gap | Mean "vs model" of players with 600+ minutes | **New**, step 11a, from "expected so far" |

```mermaid
flowchart TD
    A[Back-test this season, GW1 to the gameweek before the first live file] --> C[Expected so far per player]
    B[Live record: saved or rebuilt files from GW13] --> C
    D[Gameweek files and the live gameweek] --> E[Scored so far per player]
    C --> F[vs model = scored so far − expected so far]
    E --> F
    F --> W[Week: Season so far view]
    F --> P[Player: tiles, His season, Week by week]
    F --> L[Players: so far line]
    F --> R[Record: running hot, running cold]
```

## Decisions on the open points (PM, 4 Dec 2026)
The design had eight open points. The review of pull request #62 found three more (9 to 11). Each decision has its reason.
The build steps are 11a to 11g (`docs/steps/README.md`). A step file names the decisions it builds.

1. **Model team: a card on Record, lanes on Plan.** As proposed. The tab "Model team" goes.
   - Record: the card "The model team", after "How far off, per player": the three teams' points as three running-total lines, then step 6a.1's table (newest first).
   - Plan: a switch "Your team · Model team" at the top. The model team's lanes, captain, moves, free transfers and hits come from its saved files. With no team ID, Plan opens on Model team.
   - Reason: the model team tests the advice, so its score goes with the other tests on Record. Its squad and plan are like yours, so they use the same drawing.
2. **The pitch: dropped.** Week shows the 11 as rows. Step 11f deletes `app/pitch.py` and its tests, when the last screen that uses it is replaced (done 4 Dec 2026).
   - The lineup card's title names the formation, for example "Your lineup · 3-4-3". So the shape stays visible.
   - Reason: a row holds a range, a result and a season on one scale. A 64 px pitch card holds one number. Two drawings of the same 11 double the work of every change.
3. **Time zone: the reader's own.** Streamlit 1.67 gives the browser's time zone (`st.context.timezone`), with no component (checked 4 Dec 2026).
   Every time on the page uses it and names the zone: "Sat 5 Dec, 12:00 CET". No time zone from the browser (tests, some browsers): UTC, named "UTC".
   Saved files, the repo and the checks stay UTC. Step 11b changes every time on the page at once, through one helper.
   - Reason: the deadline is the time people act on. A UTC time is 1 hour wrong in Norway in winter, and 2 hours in summer. The design's note ("needs a component") was out of date.
4. **"All" on Players: yes, for the list.** The filter is All · GK · DEF · MID · FWD, and the page opens on All.
   With All, the list shows every position (each player's value against his own position's replacement, as today) and no value map: "The value map needs one position. Pick one above."
   The search looks in every position.
   - Reason: a search for a name must find him in any position, and today's table opens on All. Prices and points differ by position, so a value map shows one position.
5. **The luck table: its own card.** It comes after "Running hot, running cold", in the new look, with its rules (sorted by how rare, the 2+ xG rule, the note with the two counts).
   - Reason: the two cards measure different things. "Running hot" is all points against the model: minutes, clean sheets and bonus too. Luck is goals and assists against xG, with a test of how rare the gap is.
6. **Step 4.5.1 moves into Week (step 11d).** Its rules stay: the file comes from step 4's own functions (saved; else rebuilt, marked; else "–"), the same finished players on both sides, FPL's multipliers.
   Only the drawing changes: dot, diamond and line. A test gives the old function and the new card the same inputs and checks that the numbers are equal.
   - Reason: the rules were reviewed on 4 Dec 2026. A new drawing must not change the numbers.
7. **Build order: one Code session at a time, after 6b.1.**
   6b.1 chips (before the GW19 deadline) → 11a new data → 11b look, header, sections → 11c Player → 11d Week → 11e Players → 11f Plan → 11g Record → 6c.
   - The app works after every step. Step 11b puts today's tabs into the new sections (Week: Your team; Players: Projections; Plan: Model team; Record: Track record). Each later step replaces one section.
   - Each step deletes the code and the appendix part that it replaces, in the same pull request.
   - 6b.1 comes first: it has a deadline, and it changes the optimizer and the same tabs. Steps 11d and 11f show its chips: the chip in "The call", the Chip row on Plan.
   - 6c comes after 11g and uses the new screens: overrides on the Player page, the risk mode in Week's "How this was worked out", the decision journal on Record. (6 Dec 2026: 6c is not built; see "The finished version".)
   - Reason: every step changes the same page file (`app/streamlit_app.py`), so two sessions at once conflict. Player (11c) comes before Week because it uses every mark of the grammar: it proves the drawings first.
8. **Streamlit fit.**
   - **Sections:** only the open section's code runs (today `st.tabs` runs all four). The page address holds the section and the player, so a link opens the right screen and the back link works.
     Step 11b picks the way (`st.navigation` with `position="top"`, or a segmented control with `st.query_params`) and says why in its pull request.
   - **A tap on a dot or a row:** a small component made with `st.components.v2.component` (inline HTML, CSS and JS; no package), as today's projections table does (step 5).
     Every mark that opens a player also has a plain link or a list row with his name. So the page works without the script, and with a screen reader.
   - **The lineup's three views:** a segmented control. A tap reruns the page. The advice is kept (`sources.Background`), so a tap does not run the optimizer again.
   - **Charts:** HTML and CSS through `show()` (the crash fix of 4 Dec 2026). No chart package.
     Changed 4 Dec 2026 (found in step 11c): `st.html` removes inline `<svg>`. A drawing with slanted lines or curves is an SVG image (an `<img>` with an SVG data address). An image holds no links: a mark that opens a player gets its tap from the component and its plain link from the list.
   - **The section bar stays at the top:** one CSS rule in `app/style.py`. If a Streamlit update breaks it, the bar scrolls with the page, and the page stays readable.
   - Reason: these are the tools that the app already uses and tests. A new package or a second way to draw adds work and risk, and no gain.
9. **Lime and magenta: points for you, not the model's error** (from the review).
   - On Week, Players and Player, lime and magenta mean more or fewer points than expected: good or bad for the manager who owns him.
     This replaces step 4.5.1's "no good or bad colour" for your own team's points.
   - On Record's error cards (Biggest misses, Too high or too low, the bias by position), the subject is the model's error. A miss in either direction is an error.
     So the marks there are Slate, and the sign, the side of the centre line and a word ("too high", "too low") give the direction. This keeps the rule of 3 Dec 2026 (step 5.2's review).
   - "Running hot, running cold" uses lime and magenta: it describes players' points, as Players does.
   - Reason: the design uses lime for "beat the forecast" everywhere. For your team that is right: more points are good for you. For the model, a miss either way is equally wrong.
10. **The runs: one count for the words, the colours and the margin** (from the review).
    - **The count:** N = the margin's own count, rounded down: floor(10 × the share of draws with a gain above 0). This is step 6a's "better in N of 10".
    - **The runs:** N lime runs at the middles of N equal slices of the draws that come out ahead. 10 − N magenta runs at the middles of 10 − N equal slices of the draws that come out behind (a gain of 0 or less).
      So each run is on the side of 0 that its colour says. The dashed average is the mean gain of all draws.
    - **Which runs:** the runs of the number that decides. A move this week: "these moves, then hold" (step 6b's rule b). A saved transfer or a hold: the whole plan. "After this week" and Plan's summary: the whole plan.
    - **Captain tiles:** N from step 6a's captain share, by the same rule. A tie counts for the captain, so the words say "scores at least as much as", as step 6a does.
    - **FPL's numbers team** has no draws, so it has no runs.
    - Reason: the 5%, 15% … 95% points of the gain can put 7 runs ahead when the margin says 6 of 10 (a share of 0.69). The page would then say "7 of 10 runs come out ahead" and "hold" together.
      Rounding down leans to the cautious side by less than one run.
11. **Colour fixes** (from the review; measured 4 Dec 2026; a mark needs 3:1, text 4.5:1).
    - Faint mark `#56657A` → `#62738B`. The old value gave 2.76:1 on Surface 2 and 2.60:1 on Track. The new value: 3.98 on Ink, 3.69 on Surface, 3.39 on Surface 2, 3.20 on Track; the white dot on it 4.26.
    - Heat 3 `#2E78A6` → `#2B719C`. White text on the old value gave 4.25:1, Ink text 3.98:1. The new value gives white text 4.69:1. The five steps still rise in lightness.
    - Deep slate (1.97:1 on Surface) is for the value map's background dots only: decoration, hidden from screen readers. The list holds every player. A past range uses Faint mark.
    - Words: a grey outcome dot is "he plays and scores under 6", not "1 to 5 points". A player who plays can score 0 or less (cards, goals conceded).

## The finished version (decided 6 Dec 2026)
The project works like a small quant firm. Each desk has one job, and the record runs by itself.
| Desk | Job | In this repo |
|---|---|---|
| Data desk | Collects and cleans every input, and never edits a saved file | Sphere 1: the collector, the loader, `data/` |
| Quants | Build the model and try to make it better | Sphere 2: main and up to 3 challengers (`config/variants.json`) |
| Traders | Use a model to pick teams, and record every win and loss | The optimizer and the model teams (sphere 2 decides, sphere 3 scores) |
| Analysts | Show the data at a high level, with the details one tap away | The dashboard: one answer per screen, the details on Advanced |

Decisions:
1. **Your team is a view.** Week and Plan show what the model thinks of your team. Next season the model team is your team.
   Reason: the advice is tested by the model team, which runs by itself; your own picks are not part of the record.
2. **Step 6c is not built.**
   - The decision journal: the model teams' record is the journal. It saves every call before the deadline, with its gain and "better in N of 10", and real points score it.
   - Overrides (lock, ban, mark out): not needed. Your team is a view (decision 1). A "mark out" is news the model cannot see, so it belongs to the quants: team news (step 12) or a challenger.
   - Risk mode: waits for ownership by rank band (step 1.5 or another source). Overall ownership is too weak a stand-in.
   Reason: the finished version needs every desk in place, not every idea. 6c's jobs are done by the model teams or wait for data.
3. **Every model gets a trader (step 6a.2).** Each challenger gets its own model team, so models are compared on points won, not only on their error.
   Reason: next season's model is chosen by how its team does.
4. **The record must be complete before the bar's verdict** (early January 2027): the captain rule worked out by the code and each trader's bank shown (step 4.6), and steps 4.4 and 4.3 built, so their output is there when GW18 is scored.
5. **The FPL-numbers team keeps its money (risk R21).** Points are the goal, and money in the bank can still buy players later. Step 4.6 shows each team's bank next to its points, so a lead that comes from money left unspent shows.
6. **Changes to accept (risk R22).** Each pull request lists its changes to accept. The chat's review flags any it disagrees with. The owner's "merge #N" then accepts the rest; the chat writes "accepted at the merge" in the pull request.

Order: step 4.6 → 6a.2 → 4.4 → 4.3 (its step file after 4.4 is merged) → the bar's verdict → challengers. Step 1.4 (season folders) before 1 Jul 2027.

## Design for being wrong (30 Nov 2026)
No model is perfect. Every screen follows these rules. The Forecast design shows each of them (4 Dec 2026).
1. **A range and a confidence label on every number** (step 3d.1). Example: "6.2, range 2–11, high". Low confidence names its reason: new signing, back from an absence, rotation. Forecast: range bars, outcome dots, the confidence line.
2. **A margin on every move** (step 6). Show "better in N of 10 simulations". If the gain is inside the error, the advice is "hold". Forecast: the 10 runs.
3. **Decide late.** The plan runs to GW38, but only this gameweek's move is fixed. The plan is made again after each update. Forecast: Plan's solid and dashed headers.
4. **Overrides.** Lock, ban or mark a player out. The Track record scores each override against the model. Not built (6 Dec 2026): see "The finished version", decision 2.
5. **Risk mode.** Expected points (default), chase rank or protect rank (uses ownership). Waits for ownership by rank band (6 Dec 2026).
6. **Decision journal.** Each move with its gain and how sure it was, then the result: "right call, bad luck" or "wrong call". Since 6 Dec 2026: the model teams' record is the journal.
7. **Say when it does not know.** Data age on every page. Stale data or a missing deadline copy shows a warning, not a confident number. Forecast: the header dot and the amber banner.

## Later: top managers (step 1.5, 30 Nov 2026)
- **Season table:** one row per manager, one column per season (rank and percentile), sortable by any season. Two tables: a random sample, and today's top 100k.
- **Cohort view:** for each season's top 1% and top 10%, the share still there 1, 2 and 3 seasons later.
- **Proven top 100 / 1,000:** what they own and captain, against our projections.
- No names or team IDs on the page; rows get a random number.

## Later: the full vision
Build these only after the Forecast screens work and the Track record shows good projections. Each uses the Forecast look and grammar.

| Part | What it shows |
|---|---|
| Head-to-head | On Week: a transfer as out against in, with bars per part (goals, assists, clean sheets…) |
| Chips & doubles | Both chip sets (set 1 must be used before the GW19 deadline), a season strip GW1–GW38 with predicted double and blank gameweeks, and the planned chip for each. Step 6b.1 (4 Dec 2026) shows this week's chip and each chip's planned week; from step 11d your chips are in Week (the call, "After this week") and the model team's on Plan (since step 11.1g: a pill on its row and the chip lines on Squad lanes); the season strip comes later |
| Other comps | European and cup form in EPL terms: opponent strength from ClubElo, xG for and against, a signal from "Strong ++" to "Poor −−" |
| Draft a team | Build a squad. The model scores it, checks the rules (£100m, max 3 per club, 15 players), and shows the route to the model's best squad week by week, with free transfers and hits |
| Emergency fix | An amber banner when a starter has less than 75% chance to play, with the best bench swap or transfer |

## Sources (research, 4 Dec 2026)
- Kay, Kola, Hullman, Munson (2016). When(ish) is my bus? Quantile dotplots for phone screens. https://idl.uw.edu/papers/when-ish-is-my-bus
- Fernandes, Walls, Munson, Hullman, Kay (2018). Quantile dotplots or CDFs improve transit decisions. https://idl.uw.edu/papers/uncertainty-bus
- Hullman, Resnick, Adar (2015). Hypothetical outcome plots. https://idl.uw.edu/papers/hops
- FiveThirtyEight (2020). How we designed the look of our 2020 forecast. https://fivethirtyeight.com/features/how-we-designed-the-look-of-our-2020-forecast
- FiveThirtyEight. Checking our work (calibration and skill). https://projects.fivethirtyeight.com/checking-our-work
- Yahoo Fantasy: weekly ceiling and floor projections. https://help.yahoo.com/kb/SLN37135.html
- Draft Sharks: floor, projection and ceiling per player. https://www.draftsharks.com/who-should-i-start/ppr
- Apple Weather 10-day range bars, and the questions about them. https://discussions.apple.com/thread/253179820

Lean electric (research, 5 Dec 2026):
- PrizePicks: the "Last 5 games" tool on each player card. https://www.prizepicks.com/playbook-article/how-to-play-nfl-dfs-on-prizepicks
- Sleeper: projected and scored points in the matchup tab; tap a score for its breakdown. https://support.sleeper.com/en/articles/4126744-how-can-i-see-my-player-s-points-breakdown
- Oura: one Readiness Score made of contributors. https://support.ouraring.com/hc/en-us/articles/360057791533
- Withings: one Health Improvement Score made of score cards; a tap shows the detail. https://support.withings.com/hc/articles/15547200464273
- Withings app reviews: users found measurements hidden after a redesign. https://apps.apple.com/ca/app/id542701020
