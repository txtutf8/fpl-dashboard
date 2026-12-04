# Dashboard design

This file describes what the dashboard must look like and show.
It comes from the design sketch on the "FPL Dashboard – Sketch" canvas in claude.ai.
Code sessions cannot open the canvas. Use this file instead.

## General rules
- The dashboard must work on a phone. Wide tables scroll sideways inside their box.
- Every number comes from real data. Show "sample data" only in tests.
- Show when the data was last updated, at the top of each page.
- Show no code and no technical words. Use the labels in this file.
- Tool: Streamlit (see roadmap in CLAUDE.md).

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
| Yellow | `#FFFF00` | Look here: FPL flags (card edge, the "Flagged by FPL" box), "▲ tonight" and "▼ tonight", provisional lines (a yellow edge) |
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

---

## Version 1: four tabs (Your team from step 1.8, 2 Dec 2026; Model team from step 6a.1, 3 Dec 2026)

### Header (always visible)
- Title: **FPL·ORBIT** (step 5.2, 3 Dec 2026; was "FPL Projections"): Bungee, pink, the dot lime. The browser tab says "FPL·ORBIT".
- At its right, a pill: "Data saved **3 h** ago" (the age of the newest saved data; 30 Nov 2026, risk R12). Teal edge; orange when the data check warns.
- Line below: "Projected points for every player, every gameweek · Data updated after GW**NN**". A still planet with a ring at its right (decor, hidden from screen readers).
- Under it, only when a save is missing or late: an orange banner "Check the data", one line per problem (30 Nov 2026, risk R12).
  A dark card with an orange edge and an orange title (step 5.2). The rules: `docs/how-it-works.md`, "Data age, warnings and spot check".
- Tab bar: **Projections** | **Your team** (step 1.8, 2 Dec 2026) | **Model team** (step 6a.1) | **Track record**. Pills (step 5.2): the selected one lime with dark text; four fit one row at 390 px.

### Tab 1: Projections

#### Projected points table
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

#### Panel: "How the number is built" (next gameweek)
Shows for the selected player. On a phone, it shows below the table.
1. **Three tiles:** Expected minutes · Fixture factor (for example ×1.08) · Form factor.
2. **Step 1 · Minute buckets.** One row per bucket: 0 min, 1–59 min, 60–89 min, 90 min.
   Columns: Chance (with a bar) · Points if so · Weighted points.
   Note: "Clean sheets and 2 appearance points count only at 60+ minutes. Goals conceded cost points at any minutes. Bonus and defensive points need most of the match."
3. **Step 2 · Where the points come from.** One bar per part:
   Appearance · Goals · Assists · Clean sheet · Saves (goalkeepers) · Defensive contributions · Bonus · Cards and goals conceded (negative, pink). The other bars cyan.
4. **Total:** "Projected points" in large text.
5. **Comparison box:** "Points per minute method: X · difference: ±Y", and one sentence on why they differ.

### Pitch view: your team and the model team (decided 2 Dec 2026; built in step 6a, reused in step 6a.1)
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

**As built in step 5.2 (3 Dec 2026)**, the look of both pitch cards (`docs/img/step-5.2-your-team-390.png`, `docs/img/step-5.2-model-team-390.png`):
- The card title ("Best 11 for GW14", "Model team") in Bungee. The pitch: dark, a purple frame with a still glow, a faint halfway line and centre circle (decor).
- Player cards: dark, cyan edge; the name in Space Grotesk bold; the points in Bungee, lime. A flagged player: yellow edge. C: filled pink, dark text. V: dark, cyan edge. IN: lime, dark text. OUT: pink, dark text.
- "Bench, in order" in purple Bungee; its cards as the pitch's, with the order number.
- **The move card** under the bench holds, in the same order as before: the move line, the dots, the captain line, the strip "Plan", the notes, Best single moves and the settings line.
  Its edge: lime when this week's plan makes a move, cyan when it saves or holds (not pink: holding is not bad). A first squad is cyan.
- **"Better in N of 10" as dots**, under the move line: ten dots, N filled lime, the rest empty (faint edge), and "N of 10" next to them. One label for screen readers: "Better in N of 10".
  N is the move line's first "better in" number (this week's moves alone when the line has two). No "better in" in the line: no dots.

### Tab: Your team (step 1.8, 2 Dec 2026)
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

### Tab 2: Track record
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

---

## Design for being wrong (30 Nov 2026)
No model is perfect. Every later tab follows these rules. Sketch: the "Finished · phone" artboard on the design canvas.
1. **A range and a confidence label on every number** (step 3d.1). Example: "6.2, range 2–11, high". Low confidence names its reason: new signing, back from an absence, rotation.
2. **A margin on every move** (step 6). Show "better in N of 10 simulations". If the gain is inside the error, the advice is "hold".
3. **Decide late.** The plan runs to GW38, but only this gameweek's move is fixed. The plan is made again after each update.
4. **Overrides.** Lock, ban or mark a player out. The Track record scores each override against the model.
5. **Risk mode.** Expected points (default), chase rank or protect rank (uses ownership).
6. **Decision journal.** Each move with its gain and how sure it was, then the result: "right call, bad luck" or "wrong call".
7. **Say when it does not know.** Data age on every page. Stale data or a missing deadline copy shows a warning, not a confident number.
   Version 1 has it since 30 Nov 2026: the header's data age and the "Check the data" banner.

## Later: top managers (step 1.5, 30 Nov 2026)
- **Season table:** one row per manager, one column per season (rank and percentile), sortable by any season. Two tables: a random sample, and today's top 100k.
- **Cohort view:** for each season's top 1% and top 10%, the share still there 1, 2 and 3 seasons later.
- **Proven top 100 / 1,000:** what they own and captain, against our projections.
- No names or team IDs on the page; rows get a random number.

## Later: the full vision (not in version 1)
Build these only after version 1 works and the Track record shows good projections.

| Tab | What it shows |
|---|---|
| My team | The team on a pitch, the bench, and suggested transfers as head-to-head cards (out vs in, with bars per metric). Players flagged out have an orange ring. Step 1.8 (2 Dec 2026) shows the squad as two tables, with selling prices, free transfers and chips. Step 6a (2 Dec 2026) adds the pitch, the best move and the flag alerts; the head-to-head cards come later. |
| Transfer plan | A 6-gameweek plan: transfers, free transfers, captain, chips, and a lineup grid (start, bench, sold, bought, buy back). Includes "sell and buy back" moves, with the cost of 2 transfers and the price change. |
| Chips & doubles | Both chip sets (set 1 must be used before the GW19 deadline), a season strip GW1–GW38 with predicted double and blank gameweeks, and the planned chip for each. |
| Other comps | European and cup form in EPL terms: opponent strength from ClubElo, xG for and against, a signal from "Strong ++" to "Poor −−". |
| Draft a team | Build a squad. The model scores it, checks the rules (£100m, max 3 per club, 15 players), and shows the route to the model's best squad week by week, with free transfers and hits. |
| Emergency fix | A red banner when a starter has less than 75% chance to play, with the best bench swap or transfer. |
