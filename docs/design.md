# Dashboard design

This file describes what the dashboard must look like and show. Build the dashboard to match it.
It comes from the design canvas "FPL·ORBIT layout options" in claude.ai, page "Rethink · Forecast" (decided 4 Dec 2026).
Code sessions cannot open the canvas. Use this file instead.

**Status (4 Dec 2026):** the Forecast design is decided. It is not built yet.
The app today is the neon look (step 5.2) with four tabs. The appendix at the end describes it, as built to 4 Dec 2026.
Each build step replaces part of the appendix: delete that part in the same pull request.
The build is seven steps, 11a to 11g, after step 6b.1 (decided 4 Dec 2026). See "Decisions on the open points" and `docs/steps/README.md`.

## General rules
- The dashboard must work on a phone (390 px wide). Nothing scrolls sideways, except a wide table inside its own box.
- Every number comes from real data. Show "sample data" only in tests.
- Show the age of the data in the header of every screen.
- Show no code and no technical words. Use the words in this file ("Words", below).
- **Every forecast shows its spread, not only its average.** A floor and a ceiling, counted outcomes, or simulated runs.
- **The past and the future use one drawing.** What the model expected, what happened, and what it expects next sit on the same marks (see "The visual grammar").
- **A back-test number says so.** Numbers from the back-test carry the label "back-test" or "in-sample" (risk R4).
- Tool: Streamlit. Draw the charts as HTML and SVG strings, as `app/render.py` does today. No new chart package.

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
     The words of each case come from step 6a and 6b's move line (appendix), cut to the decision.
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
- **Messages in place of the call:** step 6a's messages (appendix) stay, in a plain card.
- **Privacy (risk R13):** the app shows the squad and the plan to anyone with the link. It never shows the manager's name, team name, rank or ID.

## Screen: Players
Who is worth the money.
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
   - Under the list: "Show players FPL hides (N)" (step 5.1's switch and messages), the price forecast's source line (step 1.9), and the replacement per position with his points.
   - The key: outlined cell = scored last week, lime if 6+; the heat steps.

## Screen: Player
One player's past and future. In this order:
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
5. **Luck: goals against xG** (a card): step 4's luck table and its rules (appendix, item 5), in the new look. Its own card (decision 5).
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
| Today (appendix) | In the Forecast design |
|---|---|
| Header: name, data pill, tagline, planet | Header: name and data dot. Tagline and planet dropped. The deadline moves to Week |
| "Check the data" banner (orange) | The same banner, amber |
| Tab bar: Projections, Your team, Model team, Track record | Section bar: Week, Players, Plan, Record; and the Player page |
| Projections table (filters, sorts, columns, value column, hidden players, price marks) | Players: value map and list. Filters, sorts, the switch, search messages, price marks and the value rule carry over |
| Panel "How the number is built" | Player page: 20 matches, build-up, minutes. Fixture and form factors and the two-method sentence carry over |
| Your team: flagged box | Week: flag strip |
| Your team: pitch, bench, IN/OUT tags | Week: "Your lineup" rows (three views), the formation in the card's title. The pitch is dropped (decision 2) |
| Move line, "better in" dots, captain line | Week: "The call" (runs, swaps, captain tiles) |
| Plan strip | Week: "After this week"; Plan: squad lanes |
| Best single moves, settings line, notes | Week: fold-outs and amber notes |
| Your team: tiles and tables (bank, value, free transfers, chips, selling prices) | Week: fold-out "Squad, bank and chips"; Plan: the Free row |
| This gameweek so far (step 4.5) and the projection under the points (step 4.5.1, built 4 Dec 2026) | Week: "This week so far" card and the lineup's result view. Step 4.5.1's words and rules carry over |
| Model team tab | Record: the card "The model team" (points). Plan: the switch "Your team · Model team" (squad and plan). The tab goes (decision 1) |
| Track record: Scoreboard, GW so far, key numbers, calibration, bias, why we missed, luck, biggest misses, price forecast, spot check, model comparison | Record, in the order above |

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
2. **The pitch: dropped.** Week shows the 11 as rows. Step 11f deletes `app/pitch.py` and its tests, when the last screen that uses it is replaced.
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
   - 6c comes after 11g and uses the new screens: overrides on the Player page, the risk mode in Week's "How this was worked out", the decision journal on Record.
   - Reason: every step changes the same page file (`app/streamlit_app.py`), so two sessions at once conflict. Player (11c) comes before Week because it uses every mark of the grammar: it proves the drawings first.
8. **Streamlit fit.**
   - **Sections:** only the open section's code runs (today `st.tabs` runs all four). The page address holds the section and the player, so a link opens the right screen and the back link works.
     Step 11b picks the way (`st.navigation` with `position="top"`, or a segmented control with `st.query_params`) and says why in its pull request.
   - **A tap on a dot or a row:** a small component made with `st.components.v2.component` (inline HTML, CSS and JS; no package), as today's projections table does (step 5).
     Every mark that opens a player also has a plain link or a list row with his name. So the page works without the script, and with a screen reader.
   - **The lineup's three views:** a segmented control. A tap reruns the page. The advice is kept (`sources.Background`), so a tap does not run the optimizer again.
   - **Charts:** HTML and SVG strings through `show()` (the crash fix of 4 Dec 2026). No chart package.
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

## Design for being wrong (30 Nov 2026)
No model is perfect. Every screen follows these rules. The Forecast design shows each of them (4 Dec 2026).
1. **A range and a confidence label on every number** (step 3d.1). Example: "6.2, range 2–11, high". Low confidence names its reason: new signing, back from an absence, rotation. Forecast: range bars, outcome dots, the confidence line.
2. **A margin on every move** (step 6). Show "better in N of 10 simulations". If the gain is inside the error, the advice is "hold". Forecast: the 10 runs.
3. **Decide late.** The plan runs to GW38, but only this gameweek's move is fixed. The plan is made again after each update. Forecast: Plan's solid and dashed headers.
4. **Overrides.** Lock, ban or mark a player out. The Track record scores each override against the model.
5. **Risk mode.** Expected points (default), chase rank or protect rank (uses ownership).
6. **Decision journal.** Each move with its gain and how sure it was, then the result: "right call, bad luck" or "wrong call".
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
| Chips & doubles | Both chip sets (set 1 must be used before the GW19 deadline), a season strip GW1–GW38 with predicted double and blank gameweeks, and the planned chip for each. Step 6b.1 (4 Dec 2026) shows this week's chip and each chip's planned week in the move card of "Your team" and "Model team" (appendix); the season strip comes later |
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

---

## Appendix: today's app (Version 1, as built to 4 Dec 2026)
This is the app as it runs today, before the Forecast build. Its messages and rules carry over where "Where today's app goes" says so.
Code comments in `app/` name these sections ("Version 1", "Look", "Projected points table", "Pitch view"). Delete each part when its Forecast step replaces it, and update the comment.

### Look (step 5.2, the neon space look, 3 Dec 2026)
The sketch: `docs/img/step-5.2-sketch.png`. Every value is a name in `app/style.py`; the theme for Streamlit's own controls is in `.streamlit/config.toml`.
No colour value is written anywhere else in `app/` (a test checks it).

| Name | Value | Use |
|---|---|---|
| Page | `#07040D` | Page background, under a still star field (CSS only, a 390 × 200 px pattern). The stars show only in the band above the header and in the page margins: no star behind text (fix, 3 Dec 2026) |
| Card | `#140A22`; pitch `#120826`; tinted per card kind, from `#0A1420` to `#1A1408` | Card backgrounds |
| Text | `#F0F0F0` | Body text |
| Muted | `#CBC3FF` | Notes, labels, second lines |
| Line | `#3A2A52` | Borders of plain rows, cards and tabs (decoration only) |
| Faint mark | `#7B6B95` | Empty dots, "not yet" boxes, the second bar of a pair (3:1 or more; never text) |
| Lime | `#76EE00` | Good values, "better in" dots, ours when it beats FPL's, points on player cards, the selected tab, the IN tag |
| Pink | `#FF00AA` | Bad values (−4, worse than FPL's, "Below floor"), the C badge, the OUT tag, the name |
| Yellow | `#FFFF00` | Look here: FPL flags (card edge, the "Flagged by FPL" box), "▲ tonight" and "▼ tonight", provisional lines (a yellow edge), the chip tags in the strip (step 6b.1: dark text on yellow) |
| Orange | `#FD971F` | Problem: the "Check the data" banner (R12), notes that warn, error and warning boxes |
| Cyan | `#66D9EF` | Neutral highlight: player-card edges, the V badge, the move card when it holds, links, info boxes. Also "too high" (a direction, see below) |
| Purple | `#BB77FF` | Frame: the pitch, section labels (Bench, Plan), plain card titles. Also "too low" (a direction, see below) |
| Teal | `#33CC99` | The data-age pill when the data check finds nothing |
| Fonts | Bungee (the name, card titles, big numbers, points on player cards); Space Grotesk 400/500/700 (everything else, tables with tabular numbers) | Both from Google Fonts, SIL Open Font License; no font files in the repo |
| Shapes | Cards: radius 20 px, a 1.5 px edge, a still glow (20 px, 40%) on coloured kinds. Player cards: radius 14 px. Pills: radius 999 px, a 1 px edge, no fill | Glow on cards and the pitch only, never on table cells. Nothing moves |

Card kinds (edge colour): pitch purple · Flagged by FPL yellow · the move card lime when it makes a move, cyan when it saves or holds · this gameweek so far cyan ·
the Scoreboard (with the bar) pink · FPL's price forecast yellow · Why we missed teal · "Check the data" orange · other cards line.

Lime against pink is the good-against-bad pair: green against magenta stays apart for colour-blind readers, and the two differ in lightness (2.4:1).
The direction of a miss is not good or bad (fix, 3 Dec 2026): a miss either way is an error. The bias chart and Biggest misses use cyan for too high
and purple for too low (`TOO_HIGH`, `TOO_LOW` in `app/style.py`). They differ in lightness (1.8:1); the side of the centre line and the sign (+, −) say the direction too.
Colours that must differ also differ in lightness, and never red against green. Colour never carries meaning alone: a sign, an arrow or a word goes with it.
Contrast: text 4.5:1 or more on its own background, a mark 3:1 or more (`tests/app/test_app_look.py`).
Before (light look, step 5 to 3 Dec 2026): page `#F4F5F7`, white cards, Inter, a teal accent, a blue scale for good and orange for bad.

### Version 1: four tabs (Your team from step 1.8, 2 Dec 2026; Model team from step 6a.1, 3 Dec 2026)

#### Header (always visible)
- Title: **FPL·ORBIT** (step 5.2, 3 Dec 2026; was "FPL Projections"): Bungee, pink, the dot lime. The browser tab says "FPL·ORBIT".
- At its right, a pill: "Data saved **3 h** ago" (the age of the newest saved data; 30 Nov 2026, risk R12). Teal edge; orange when the data check warns.
- Line below: "Projected points for every player, every gameweek · Data updated after GW**NN**". A still planet with a ring at its right (decor, hidden from screen readers).
- Under it, only when a save is missing or late: an orange banner "Check the data", one line per problem (30 Nov 2026, risk R12).
  A dark card with an orange edge and an orange title (step 5.2). The rules: `docs/how-it-works.md`, "Data age, warnings and spot check".
- Tab bar: **Projections** | **Your team** (step 1.8, 2 Dec 2026) | **Model team** (step 6a.1) | **Track record**. Pills (step 5.2): the selected one lime with dark text; four fit one row at 390 px.

#### Tab 1: Projections

##### Projected points table
- Filter buttons: **All, GK, DEF, MID, FWD**.
- Sort: by "To GW38", highest first. A choice "Sort, highest first": **To GW38** | **Owned** (step 5.1, 30 Nov 2026) | **Price change** (step 1.9, 1 Dec 2026: FPL's forecast for tonight).
- Only players you can pick in FPL (step 5.1, 30 Nov 2026). FPL hides players with status `u` (they left the club); the FPL app does not list them.
  A switch under the table, **"Show players FPL hides (N)"**, adds them: grey cells, "Hidden by FPL: <FPL's news>" under the name, "–" for value.
  A search that finds only hidden players says so: "No player matches. 1 player FPL hides matches: use the switch below to show them."
- Columns:

| Column | Content |
|---|---|
| Player | Name, and below it: position · club |
| Price | £X.Xm. Below it, from FPL's price forecast (step 1.9): **▲ tonight** when FPL's forecast for tonight is 100% or more, **▼ tonight** at −100% or less (both yellow, step 5.2), **locked** (grey) when FPL locks his price past tonight. No mark while FPL's forecast is calibrating. |
| Owned | The share of managers who own him, from FPL: "61%" from 10%, "4.5%" below (step 5.1). |
| Next 6 gameweeks | One cell per gameweek: projected points (1 decimal), and opponent below it, for example "ful H". Lower-case opponent = easier fixture. |
| To GW38 | Total projected points to the end of the season |
| Pts per extra £m | See "Value" below. Shows "Below floor" in pink if the player scores less than the replacement. |

- Cell colours for projected points (step 5.2): below 3.5 `#0E2A33`; 3.5–5 `#145A6B` (light text); 5–7 `#1F9DB8`; 7 and more `#66D9EF` (dark text). The steps rise in lightness.
- A legend above the table: "Low → High" colour scale. Text: "Tap a player to see how the number is built".
- **Value ("Pts per extra £m")** = (player points − replacement points) ÷ (player price − replacement price).
  - Replacement = the best cheap player at the same position who starts most games, from the players you can pick in FPL. The data sets it each week.
  - For the 3 midfielders or forwards most likely to be captain, add a second line: "with captain: X".
  - A note under the table explains this and lists the replacement player and points for each position.
- A line under the table names the price forecast's source and hour: "FPL's price forecast, 22:00 UTC" (step 1.9). With a date when the file is not from today.
  When the newest file is from before the last price change (00:00 UK time), the table shows no marks, and the line says so.

##### Panel: "How the number is built" (next gameweek)
Shows for the selected player. On a phone, it shows below the table.
1. **Three tiles:** Expected minutes · Fixture factor (for example ×1.08) · Form factor.
2. **Step 1 · Minute buckets.** One row per bucket: 0 min, 1–59 min, 60–89 min, 90 min.
   Columns: Chance (with a bar) · Points if so · Weighted points.
   Note: "Clean sheets and 2 appearance points count only at 60+ minutes. Goals conceded cost points at any minutes. Bonus and defensive points need most of the match."
3. **Step 2 · Where the points come from.** One bar per part:
   Appearance · Goals · Assists · Clean sheet · Saves (goalkeepers) · Defensive contributions · Bonus · Cards and goals conceded (negative, pink). The other bars cyan.
4. **Total:** "Projected points" in large text.
5. **Comparison box:** "Points per minute method: X · difference: ±Y", and one sentence on why they differ.

#### Pitch view: your team and the model team (decided 2 Dec 2026; built in step 6a, reused in step 6a.1)
Two tabs look the same, so you can watch the model play its own team and then see what it suggests for yours.
- **The pitch:** the best 11 in rows (GK, DEF, MID, FWD), the bench in order below. Each card: short name, next gameweek's points, a C or V badge, a yellow edge for an FPL flag (step 5.2; was orange).
- **The move on the pitch:** the out player's card marked OUT; under the pitch: "Suggested: X → Y, +2.4 points over 6 gameweeks, better in 8 of 10", or "Hold: save the transfer".
- **Your team tab (6a):** the pitch of your squad with the suggested move. **Model team tab (6a.1):** the pitch of the model's own team, the move it makes at the next deadline,
  its points per gameweek and in total, against two teams: the same optimizer on FPL's numbers, and no transfers.
- Phone first: a row of 5 cards fits 390 px.

**As built in step 6a (2 Dec 2026)**, at the top of "Your team", in this order:
1. **Flagged by FPL** (a yellow box, step 5.2), one line per flagged player in your 15: "Rice: Doubtful, 75%. Leg injury - 75% chance of playing. On the bench."
   A note below: "The projections already use FPL's chance of playing." No box when no one is flagged.
2. **Best 11 for GWnn** (a card): the pitch, then "Bench, in order" (numbers 1 to 4; the keeper first).
   A card is 72 px wide at most and shrinks to 64 px in a row of 5. A long name ends with "…". The OUT tag sits at the top centre, so it never covers a C or V badge.
3. The move line, in bold: "Suggested: X → Y, +2.4 points over 6 gameweeks, better in 8 of 10." Or "Hold: save the transfer. The best move (X → Y) gains 0.8 points over 6 gameweeks, better in 6 of 10."
   Or "Hold: no move fits the bank." / "Hold: you have no free transfer, so no move is worked out."
4. The captain line: "Captain X, vice Y. The captain scores at least as much as the vice in 6 of 10 simulations."
5. **Best moves**, a table of three: Best moves (X → Y, "(suggested)" on the suggestion) · Gain · Better in · Bank after.
   With a suggestion, it is the first row; the other rows are the moves with the highest gain. On hold: the moves with the highest gain.
   The suggestion is the best move that passes the margin (decided 2 Dec 2026), so a row above 7 of 10 can have less gain than a row below it.
6. Notes in orange (rule 8; step 5.2 keeps them orange: a problem): "The data check found a problem … Check the advice before you use it." · "Low confidence: X (new player). These numbers stand on little data."
7. A small grey line: "For your squad at the GW13 deadline. Settings: horizon 6, 7 of 10, 1.0 point. Projections made 14:05 UTC. Built in 2 s." Then what "Gain" and "Better in" mean.
- Messages in place of the card: "The advice needs the model's rows, and they did not load. The other tabs say why." · "The optimizer's settings did not load (config/optimizer.json). Details: …" ·
  "The best 11 needs 1 goalkeeper, 3 defenders, 2 midfielders and 1 forward that the player list knows." The squad's tables below always show.
- No team ID: no pitch (the tab already says how to add the ID).

**As built in step 6a.1 (3 Dec 2026)**, the tab "Model team" (tab order: Projections | Your team | Model team | Track record):
1. **Model team** (a card): "Plan for GW14, fixed at the deadline (Sat 05 Dec 11:00 UTC)." before the deadline, "Played in GW14." after it. Then the pitch and "Bench, in order".
   The pitch shows the squad that plays, after the move: the new player's card is marked IN (lime tag, top centre). It shows no OUT card: the sold player is gone.
   Each card: the points the decision used, and a yellow edge when FPL flagged him in that player list.
2. The move line, in bold: "Move: X → Y, +2.4 points over 6 gameweeks, better in 8 of 10." · "Hold: save the transfer. The best move (X → Y) gains 0.8 points …" ·
   "Hold: no move fits the bank." · "First squad: picked fresh for £100m. £0.0m left in the bank." (No transfers: "No transfers: this team keeps its first squad all season.")
3. The captain line: "Captain X, vice Y."
4. A small grey line: the numbers used, the save time, the player list's time, free transfers, bank, settings, missed deadlines; then the rules in one sentence.
5. **Model team: points** (a card): during a live gameweek, "GW14 so far (provisional): Model team 54, No transfers 54, FPL's numbers 47." with a note.
   Then three tiles (each team's total, "since GWnn"; the other two: "Model team +12 since GW15"), then a table: GW · Model team · No transfers · FPL's numbers · Move · Captain
   (newest first; "missed deadline" when the decision was carried over; "(vice)" when the vice's points counted twice). A note on how the points are scored.
- Messages: no decision yet ("The model team has no saved decision yet. It starts at the first deadline after step 6a.1 is merged …") · no scored gameweek ("No gameweek is scored yet …").
- Phone (390 px): no sideways scroll; the table scrolls inside its box (`docs/img/step-6a.1-model-team-390.png`).

**As built in step 6b (3 Dec 2026)**, the transfer plan, in both tabs (`docs/img/step-6b-plan-390.png`):
- **The pitch** shows the 11 after this week's moves, in both tabs: IN on each new player, one or two. One 11 and one captain per card: the pitch, the captain line and the strip's first row agree (review, 3 Dec 2026).
  "Your team" before the review: the 11 before the moves with OUT marks, and the strip named the captain after them.
- **The move line** ("Your team") names the players out (before each arrow): "This week: X → Y, A → B (−4). These moves, then hold, gain +2.2 points over 6 gameweeks (hits taken off), better in 8 of 10.
  The whole plan gains +3.1 points …, better in 9 of 10. It makes 2 more moves later." With no later move, one set of numbers: "The plan gains …".
  Or "This week: save the transfer. The plan gains … It makes 2 moves later." Or "Hold: save the transfer. No plan passes the margin. The best plan (X → Y this week) gains …" (and, when it makes later moves, "These moves, then hold, gain …": why it fails).
  "Model team": "Moves: X → Y, A → B (−4). These moves, then hold, gain … The whole plan gains … It makes 1 move later." · "Save the transfer: the plan makes 2 moves later and gains …". A file of step 6a.1 keeps its old line.
- **The strip "Plan"** under the captain line: one row per gameweek. Left: "GW15" and, below it, "fixed" (this week, lime on a lime-tinted row) or "planned, can change" (grey).
  Right: the moves ("X → Y, A → B") or "Save" (grey), the hit in pink ("−4"), then a grey line "Captain X · 2 free transfers".
  The text wraps, so 390 px never scrolls sideways. A note: "Each move beyond the free transfers costs 4 points (a hit, shown as −4)." A file of step 6a.1 has no strip.
- **Best single moves** (the table's header, was "Best moves"): step 6a's best three; "(this week)" marks one when this week's plan is that one move.
- **The settings line** adds: "with a hit 8 of 10, 2.0 points; up to 2 moves a week, 20 plans kept". The note says "Gain: … with the plan minus holding every week, hits taken off …".
- The model team's grey rule line: "4 points for each move beyond the free ones, no chips yet. Its plan must pass the same margin as your advice; only this week's moves are made."
  From step 6b.1: "… and the chips. Its plan and its chips must pass the same margins as your advice …" (see below).

**As built in step 6b.1 (4 Dec 2026)**, the chips, in both tabs (`docs/img/step-6b.1-chip-now-390.png`, `docs/img/step-6b.1-chips-planned-390.png`):
- **A chip this week leads the move card** (lime): "Play Triple Captain: Haaland scores three times. +5.2 points against waiting, better in 7 of 10."
  Triple Captain on the vice: "Play Triple Captain: X (the vice: the captain has no match) scores three times. …". Bench Boost: "… your four bench players' points count too."
  Free Hit: "… a new squad for GW14 only." Wildcard: "… a new squad for good, with no hit." At a set's last deadline: "Set 1 ends at this deadline, so the chip plays when it gains anything (no margin)."
  The dots show the chip's "better in". The move line follows under it, in plain weight.
- **No chip this week:** the move line leads, as before; under it, in plain weight: "No chip this week. The best chip now, Bench Boost, gains +1.2 points against waiting, better in 6 of 10: below the margin (7 of 10 and 2.0 points)."
  No chip left: "No chips left to play." No chips table (no team ID, or FPL lists none): no chip line.
- **A Wildcard or Free Hit this week:** the pitch shows the new squad, with IN on each new player. The move line names the moves: "Free Hit for this gameweek: A → B, … (11 moves, no hit).
  Your squad returns at the GW15 deadline. The next deadline keeps your 1 free transfer, with no new one." A Wildcard: "Wildcard this week: … (9 moves, no hit). …".
  A flagged player out of the Free Hit squad: "Out of the Free Hit squad this week." (not "Sold").
- **The strip "Plan":** a chip tag before the moves of each week with a chip: WC, FH, BB, TC (yellow pill, dark text, "look here"; screen readers hear the chip's name).
  A Wildcard or Free Hit week says "Free Hit: 11 moves, no hit" (the move line lists them).
- **Lines under the strip** (plain text): "Planned: Bench Boost GW17, Triple Captain GW18." · "Later, beyond the horizon: Bench Boost GW33." ·
  "On hold: Wildcard (set 2), Free Hit (set 2). A Free Hit or Wildcard waits for a week inside the horizon." ·
  "Not planned: Bench Boost. It gains no points in the weeks the advice looks at (one chip a gameweek; a Wildcard: this week only). If nothing changes, it is lost at its set's end." ·
  "Set 1 ends at the GW19 deadline (Fri 1 Jan): 3 chips left, 6 deadlines." and, with more chips than deadlines, "One chip a gameweek: 1 will be lost."
  A chip name gets "(set N)" when the same chip is left in both sets.
- **The note** (Your team, last line under the strip): "If you already played a chip for GW14, this advice does not know it. FPL shows a chip only after the deadline."
- **The settings line** adds: "a chip 7 of 10 and 2.0 points against waiting, a Wildcard 8 of 10 and 6.0 points". The gain note: "A chip's gain: its points against waiting, on the same runs."
- **Model team: points:** a column "Chip" (only once a chip has played) names the model team's chip each gameweek; each tile adds "· chips +13 (TC, BB)": the chips' points inside the total.
  The note says how chips score: Triple Captain three times; Bench Boost all 15, no substitutions; the Free Hit squad, then the old squad returns; a Wildcard takes no hit.

**As built in step 5.2 (3 Dec 2026)**, the look of both pitch cards (`docs/img/step-5.2-your-team-390.png`, `docs/img/step-5.2-model-team-390.png`):
- The card title ("Best 11 for GW14", "Model team") in Bungee. The pitch: dark, a purple frame with a still glow, a faint halfway line and centre circle (decor).
- Player cards: dark, cyan edge; the name in Space Grotesk bold; the points in Bungee, lime. A flagged player: yellow edge. C: filled pink, dark text. V: dark, cyan edge. IN: lime, dark text. OUT: pink, dark text.
- "Bench, in order" in purple Bungee; its cards as the pitch's, with the order number.
- **The move card** under the bench holds, in the same order as before: the move line, the dots, the captain line, the strip "Plan", the notes, Best single moves and the settings line.
  Its edge: lime when this week's plan makes a move, cyan when it saves or holds (not pink: holding is not bad). A first squad is cyan.
- **"Better in N of 10" as dots**, under the move line: ten dots, N filled lime, the rest empty (faint edge), and "N of 10" next to them. One label for screen readers: "Better in N of 10".
  N is the move line's first "better in" number (this week's moves alone when the line has two). No "better in" in the line: no dots.

#### Tab: Your team (step 1.8, 2 Dec 2026)
Your FPL team, read live from FPL. The team ID is a secret of the app (`FPL_TEAM_ID`). The page never shows your name, team name, rank or ID.
Anyone with the app's link can see the squad, but not whose it is.
- **No secret:** a card "Your team" says how to add the ID (two steps: the number after `/entry/` on FPL's Points page; share.streamlit.io › the app's settings › Secrets).
- **The line:** "Your team at the GW12 deadline. Moves you made since show after the next deadline. Read from FPL at 14:05 UTC."
  After a Free Hit: "GW13 was your Free Hit. This is your squad from the GW12 deadline: it comes back for GW14."
- **Four tiles:** In the bank · Squad value if sold (the 15 selling prices) · Free transfers (for GWnn) · Chips left (both sets).
  When FPL's transfer cost differs from the rule in a gameweek: a note "Check the free transfers in the FPL app", with the gameweek.
- **Starting 11**, then **Bench, in order**. Columns:

| Column | Content |
|---|---|
| Player | Name, with **(C)** or **(V)**; below it: position · club. A player FPL hides: greyed, "Hidden by FPL. Still in your squad." |
| GWnn | Next gameweek's projected points, and below it "range 2–11 · high". A double gameweek: "2 matches". A blank: 0 and "no match" |
| To GW38 | Projected points to the end of the season |
| Flag | FPL's flag in words ("No flag", "Doubtful, 75%"), FPL's news below it |
| Price | £X.Xm, with step 1.9's mark (▲ tonight, ▼ tonight, locked) |
| Selling | What FPL pays you now, in bold. Below it: "bought GW8 at £6.0m" or "first squad, £4.5m" |

The points come first, as in the step file: on a phone they show without a sideways scroll.

- **Chips:** one row per set (GW1–GW19, GW20–GW38), one column per chip: "Used GW8", "Left" (lime), "From GW20", "Ended".
- **Messages instead of the team:** "FPL did not answer. Try again later." · "FPL has no team with the ID in the app's secrets. Check the ID." ·
  "The team ID in the app's secrets is not a whole number. Check the ID." · "Your team has no gameweek yet. It shows here after its first deadline."
  The other tabs always work.
- **This gameweek so far (step 4.5, 2 Dec 2026):** during a live gameweek, a bold line above the squad:
  "GW14 so far: 30 points (provisional), 5 of 11 players' matches finished. Bench: 3 points, not added: FPL makes automatic substitutions only at the end. Read from FPL at 16:40 UTC."
  Triple Captain, Bench Boost and Free Hit change the line's words. A column "GW14 so far" after "GWnn": the points that count, with a note ("×2 · finished", "playing", "not started", "1 of 2 finished · not added").
  The line shows only when your team's last deadline is the live gameweek. After a Free Hit: the line only (the table shows the squad that comes back). FPL down: "GW14 so far: FPL did not answer. Try again later."
- **The projection under the points (step 4.5.1, 4 Dec 2026):** under each player's points so far and his note, "proj 5.2" in the muted colour: his projection for the live gameweek,
  from the file saved before its deadline (the file the Track record scores). The same multiplier as the points: captain ×2 ("proj 10.4"), Triple Captain ×3, a bench player's own. A double gameweek: both matches.
  A rebuilt file: "proj 5.2 · rebuilt". No file: "proj –". A player with no match: "no match" only. No good or bad colour: above or below the projection is a miss, not a win.
  The line adds the same finished players on both sides. While matches are left: "… 5 of 11 players' matches finished. The 5 finished players: 3 points, projection 7.0."
  When every match has finished: "… 11 of 11 players' matches finished. Their projection: 54.9." No file: "No projection was saved before the GW14 deadline."
  A file that does not load: "The saved projection did not load." Before the first of your players' matches has finished: no comparison yet.

#### Tab 2: Track record
**GWnn so far (provisional)** card above the Scoreboard, only during a live gameweek (step 4.5, 2 Dec 2026). "6 of 10 matches finished, 312 players counted. 1 match postponed. Read from FPL at 16:40 UTC."
Four tiles: typical error, average error (ours against FPL's and the season average's), our top 20 (and the best), our captain (and the best). Note: "Provisional. Bonus points can still change.
The official score comes when FPL locks the gameweek. Only players whose every match has finished count; a match not started or still on is left out, never counted as 0. Not part of the bar." Before the first match ends: the count only. No saved file: "No saved projection for GW14, so there is nothing to score."
**Scoreboard** card at the very top (step 4.2, 30 Nov 2026). Live first: four tiles (our top 20 against FPL's, the season average's and the best; our captain; typical error; range share),
the bar's verdict, one row per scored gameweek, and the typical error by real points (did not play; played, 2 or less; 3–4; 5+). Then the back-test, marked "in-sample".
Step 5.2 (3 Dec 2026): the card has a pink edge (the card of the bar). Under the bar's verdict: **the bar's six gameweeks** (GW13 to GW18) as six boxes, from step 4.2's result per gameweek.
Pass: lime edge and "pass"; fail: pink edge and "fail"; no data: a dashed faint edge and "no data"; not scored yet: a dashed faint edge and no word.
The live tiles: ours lime when it beats FPL's (typical error lower; top 20 and captain at least FPL's), pink when it does not; FPL's numbers stay in the text line.
Before the first live result: "No live gameweek is scored yet."
If more than one variant is active: a **Model comparison** card below it. One row per variant: role, start gameweek, typical error, average error, bias, top-5 pick quality, and "better than main in X of Y gameweeks" (by typical error). All other cards show `main`.
Subtitle: "Each projection is saved at the deadline and cannot change later".

1. **Four key numbers:**
   - Average error per player (points per player per gameweek)
   - Overall bias (+ = model too high)
   - Top-10 hit rate (how many of our top 10 were in the real top 10)
   - Our error compared with FPL's own projection (`ep_next`)
2. **Calibration chart:** groups by projected points: 0–2, 2–4, 4–6, 6–8, 8+.
   Two bars per group: average projected (lime) and average actual (faint mark colour). The difference shows above each pair.
   Text: "Equal bars = well calibrated."
3. **Bias by position:** GK, DEF, MID, FWD. A bar from a centre line. Purple to the left = too low. Cyan to the right = too high. Text: "Too high by 0.6".
4. **Why we missed:** one bar per reason with its share of the total error, largest first (step 4.1, 30 Nov 2026; before: one stacked bar of four reasons).
   - Injury after the deadline: the player had a 75%+ chance at the deadline and played 0 minutes.
   - Minutes and rotation: 0 minutes, or the appearance points differ most.
   - Else the part of the points that differs most in the direction of the miss: goals, assists, clean sheets, goals conceded and cards,
     defensive contributions, bonus, saves. "Other" only for what no part explains (double gameweeks).
   One colour for all bars: the label names each bar. Nine colours in one stacked bar would give thin slices.
5. **Luck table:** players sorted by how rare the gap is (rarest first). Columns: goals − xG, assists − expected assists, points − projected points, a luck score for each, and "How rare":
   the chance that luck alone gives a gap this big or bigger. Not "the chance of pure luck" (30 Nov 2026): 8.8% does not mean "91% skill".
   With many players, luck alone always makes some gaps rare. A note gives both counts: "Of 78 gaps with 2+ xG or 2+ expected assists, luck alone puts about 9 under 10%. Here: 5."
   The luck score shows only with 2+ xG (or 2+ expected assists). Below that, one goal gives a big score that means nothing.
   The note ends: "A big luck score usually does not last. Most players return toward their xG."
6. **Biggest misses:** the 5 largest errors of the last gameweeks.
   Each row: GW · player · "projected X, scored Y" · reason · miss (+ cyan = too high, − purple = too low).
7. **FPL's price forecast** (step 1.9, 1 Dec 2026), before the spot check: how good FPL's own price forecast was.
   One sentence with the totals: "N nights scored. X of FPL's Y forecast changes happened (Z%). FPL forecast X of the W real changes (V%)."
   A table of the newest 7 nights: Night · Forecast (▲ rises ▼ falls) · Happened · Real (▲ ▼) · Foreseen. A night that is not scored says why.
   A table per likelihood (FPL's own, −5 to +5): Players · Happened · Foreseen.
   The note: a night is FPL's last hour file before 00:00 UK time against the price 3 hours or more after it. Locked players have no forecast change.
8. **Spot check** (30 Nov 2026, risk R7), at the end: 3 random players to compare with the FPL site once a week.
   Only players you can pick in FPL, who played this season or are owned by 0.1% or more of managers (step 5.1): a person must find them on the FPL site.
   Columns: Player (position · club) · Price · Flag (with FPL's news) · Next match · last gameweek's points.
   A note gives the player list's save time. A button "Pick 3 other players".
