# Step 11.1d: Week lean, with The call: 10 runs

**Result:** Week answers "what do I do this week?": the call as a ring, one card per move, three status rows and your team. The runs, the swaps and the captain tiles move to an Advanced screen.

**Status:** Built (5 Dec 2026). Done after Week with your team on a phone (watch list in `docs/steps/README.md`). Dashboard only (`app/`): not on the hourly jobs' path.
What was built, the differences from the pictures and the changes to accept: `docs/how-it-works.md`, "Step 11.1d".

**Depends on:** step 11d (Week's views: the call, last week, flags, lineup, fold-outs), 6a, 6b and 6b.1 (the advice, the plan, chips), 11a (the runs), 4.5 and 4.5.1 (this week so far), 1.8 (your team), 11.1b (look, tab bar, Advanced). Only their Outputs.

**Decisions it builds** (`docs/design.md`): "Screen: Week (lean)", "Advanced: The call: 10 runs"; lean decisions 2 and 7 (Week's words); Forecast decisions 3, 6 and 10.

In this file "decision N" is a lean decision (`docs/design.md`, "Lean electric: decisions on the open points", 5 Dec 2026); "Forecast decision N" is one of "Decisions on the open points (PM, 4 Dec 2026)".

**Pictures:** `01-week`, `02-week-gw13-result`, `03-week-season` (the three views of your team), `14-advanced-the-call-10-runs`.

## Why
- Step 11d's Week is about three phone screens. Lean Week gives the call first; the reasons are one tap away.

## What it builds
| Chunk | What it does | Why it is necessary |
|---|---|---|
| 1. Last week pill | "GW13 · 78 pts · 31 above the forecast ›" (points in good above, bad below). Live gameweek: "GW14 so far · 23 pts · 4 above the forecast". A tap opens step 11d's last week card (or "This week so far") under it | Step 4.5.1's numbers, in one line |
| 2. The call (`SURFACE_HERO`) | A ring (SVG image) that fills to N of 10 (Forecast decision 10), the gain in its centre ("+22", "pts · 6 GWs"); "THE CALL", step 11d's line large, "7 of 10 runs come out ahead". Ring and gain in good when the call passes the margin | The answer |
| 3. Move cards | One card per move this week, two side by side: BUY tag, the gain, initials, name, "FWD · at BRE", his points GW14–19 large, "for Evanilson 20.3". A Wildcard or Free Hit: step 11d's move line in one card. A hold: no cards | What to do, player by player |
| 4. Three status rows | Transfers, Captain, Flags: a title, a second line, a dot and a word (decision 7: Good/Hold; Clear/Coin flip/Check; Covered/Check/None) | Why, in three lines |
| 5. Your team | "YOUR TEAM", "after the moves"; the three views as one segment control (GW14 · GW13 result · Season; `VIOLET_FILL`); the key; 11 rows (name with C and IN tags, step 11d's marks, one number); the line per view | Step 11d's lineup, lighter |
| 6. Advanced metrics row, R18, fold-outs | "Advanced metrics · the call: 10 runs", then R18's two lines (always, with a squad), then step 11d's three fold-outs, closed (decision 2) | R18; the check against the FPL app |
| 7. The call: 10 runs (Advanced) | Picture 14: the runs card (N of 10, the average, 10 bars from worst to best, the dashed average, the sentence), WHY IT PASSED (one row per margin rule of `config/optimizer.json`: Passed or Not used), R18's two lines, WHERE THE +22 COMES FROM (one split bar and a row per swap, "the armband, and the rest"; step 11d's running-hot sentence), CAPTAIN (the ten tiles, decision 7's word) | The detail of the call, moved |
| 8. Old content out | Deletes step 11d's deadline card, the runs, swap bars and captain tiles on Week, the flag strip, "After this week", and the tests that test only them (after the same-numbers tests pass) | Week stays one answer |
## Every lean step (decision 10 of "Lean electric: decisions on the open points", 5 Dec 2026)
- **Pictures, 1:1:** build each screen to its picture in `docs/design/lean-electric/`. Read the matching `.html` file for sizes, spacing and radii; never copy its colour values or its inline `<svg>` into `app/`.
- **Screenshots:** each picture this step builds, at 390 px, 2×, with the app's fonts (Barlow Condensed, Inter; if Google Fonts is blocked, the same families from npm's `@fontsource` packages, as #75 did).
  Save them as `docs/img/step-11.1x-NN-name-390.png`. Show each next to its design picture in the pull request and in `docs/how-it-works.md`: a two-column table, design | built.
- **Differences:** list every difference from the picture, with its reason. The rule wins for data and words, the picture for look and spacing (`docs/design.md`, "Pictures, 1:1").
- **Not drawn, keep:** build the items this file lists under that name. They are features the pictures do not show.
- **Same numbers:** before you delete an old card, write a test that gives it hand-made tables and records its numbers. The same test gives the new screen the same tables and checks the same numbers.
- **Labels:** R4's back-test label and R18's two lines where this file puts them. A test checks each one.
- **Data:** hand-made data and the fake team ID only (`tests/team/fake_fpl.py`). No real team ID anywhere: not in tests, screenshots or the pull request. Public data (deadline copies, FPL's numbers team) is fine for screenshots.
- **Colours:** names from `app/style.py` only. Rings, icons and slanted lines are SVG images (`<img>` with an SVG data address), because `st.html` removes inline `<svg>`.
- **No sideways scroll at 390 px**, except the two boxes the design allows (the player chips, the weeks in Squad lanes). Each tap target is 44 px or more.
- **Not on the hourly jobs' path:** `app/`, tests and docs only. One Code session; it opens the pull request and stops.

## Rules
- **The runs** follow Forecast decision 10: N lime runs from the draws that come out ahead, 10 − N bad runs from those behind; the words, the ring and the bars give the same N. The call's runs are "these moves, then hold" (step 6b's rule b); a hold uses the whole plan.
- **Why it passed** reads `config/optimizer.json` (never numbers in the code): the move margin (7 of 10, +1.0), the hit margin (8 of 10, +2.0), the chip margins when a chip plays. A rule that did not decide says "Not used".
- **The sentence under the runs** comes from the runs: the worst and the best, how many lose points, the smallest win of the others.
- **"Running hot"** uses step 11d's rule (`HOT` = 10 points above the regular starters' average gap), the same rule as Player's "Hot" (decision 7).
- **The ring** is an SVG image; its fill and the count are the same N.
- **No team ID:** Week shows step 11d's two steps to add it, and nothing else (as today).

## Not drawn, keep
- Step 11d's three fold-outs, closed, under R18's lines (decision 2): Best single moves · Squad, bank and chips (with step 4.5 and 4.5.1's column and line in a live gameweek) · How this was worked out (the settings line; the bench line moves here).
- The deadline's day and time in the reader's zone, as the first line of the small print (the header pill holds the time left). The small print's "Call built in N s".
- On the Season view, under its line: "Expected: back-test to GW12 (in-sample), saved forecasts after." (R4).
- The chip: step 11d's chip in the call's line ("Wildcard. Captain Haaland.") and in the move card; 6b.1's chip lines in "How this was worked out".
- A Free Hit in the scored gameweek: step 11d's rule (edge case E46).

## R4 and R18 on this screen
- R18: the two lines ("Settings not yet tested. Moves made since the GWnn deadline are not counted.") under the Advanced metrics row on Week, and under WHY IT PASSED on The call: 10 runs. In every case with a squad, message cards too. A test checks both places.
- R4: the Season view's line (above).

## Done when
- [ ] Pictures 01, 02, 03 and 14 next to the screenshots (hand-made squad and fake team ID), with every difference and its reason. Also a hold week and a live gameweek (no picture: list them as differences).
- [ ] Same numbers: the gain, N of 10, each swap's gain, the captain's count, last week's points and forecast, the lineup's numbers equal step 11d's for the same tables.
- [ ] The status words follow decision 7 (a test per word, Hold and Check included).
- [ ] The call: 10 runs: the runs, the margin rows from a hand-made `config/optimizer.json`, the split bar adds up to the gain, the captain tiles.
- [ ] R18's two lines in both places; R4's line on the Season view.
- [ ] Step 11d's deadline card, runs, swaps, captain tiles, flag strip and "After this week" are gone from Week; Plan still shows every planned week.
- [ ] The Advanced index shows the WEEK card.
- [ ] `docs/how-it-works.md` (flowchart), `docs/edge-cases.md` and the status table are updated. The watch-list rows of step 11d (Week with your team) name the new places.

## How to check
- `python -m pytest -q tests/app tests/team tests/optimizer`
- Open Week at 390 px with the fake team; open The call: 10 runs from the Advanced metrics row and from the Advanced tab.

## Edge cases (groups D and E of `docs/edge-cases.md`)
D19 (a double or blank gameweek in Week's lineup), E45 (the runs' count), E46 (a Free Hit in the scored gameweek), E49 (the captain wins 3 runs or fewer).

## What can go wrong, and how it shows
- **The advice takes 13 s on a cold start:** the pill and the header show first; the call says "working out the call" as today.
- **A swap and the rest do not add up to the gain:** a test fails; "the armband, and the rest" is the gain minus the swaps, never a guess.

## Out of scope
- Plan's rows (step 11.1g). Overrides and risk mode (6c).

## Risks
R18 (both lines, two places), R4 (the Season view's label), R7 (the fold-outs keep the check against the FPL app). Closes nothing.

## How to revise
The rows and cards can change order. The advice's numbers come from steps 6a to 6b.1 and do not change here.
