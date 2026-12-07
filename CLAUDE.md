# FPL Dashboard: project brief for Claude

Read this file first in every session. It holds the goal, the decisions made so far, and the rules.

## Project and timeline
- Data-driven picks, dashboards and automation for Fantasy Premier League (FPL).
- 2026/27: build and test the system. 2027/28: use it from Gameweek 1.
- Building never stops for a deadline (30 Nov 2026). This season is for building and testing, so a breakage is a lesson. Step 5c makes the merge check automatic.
- **A finished version first (30 Nov 2026):** build every dashboard block that real data can feed now, including a first optimizer (step 6 in three parts). Then run it, and only then optimize (4.4, 4.3, challengers).
  Reason: see what matters in use before tuning. This moves step 6 before the bar (it was "after GW18, if the bar passes"). The bar still judges main. The optimizer reads the projections and does not change the model; the model teams' record scores its advice (6 Dec 2026: it is the decision journal).
  Build every part now in a simple form; tune it later, when there is data to tune on. Only two blocks wait, for data we do not have: predicted line-ups (12, no free source) and the top 10k's picks (1.5, cost).
- **The finished version (6 Dec 2026):** the project works like a small quant firm. A data desk (sphere 1), quants (main and up to 3 challengers), traders (the optimizer and a model team per model, step 6a.2) and analysts (the dashboard).
  Your team is a view: the screens show what the model thinks of it. Next season the model team is your team. Step 6c is not built: the model teams' record is the journal, overrides are not needed, risk mode waits for ownership by rank band.
  Order: 4.6 → 6a.2 → 4.4 → 4.3, all before the bar's verdict (early January 2027) → challengers. Reasons: every desk in place before the quant work; the record complete when GW18 is scored. Details: `docs/design.md`, "The finished version".
  **Challengers now (7 Dec 2026):** every desk is built, and the challengers start before the bar's verdict. A challenger does not change main; each needs 6 live gameweeks (from GW15: by GW20). The bar still judges main alone.
  First two from step 4.3's list: C1 `pen-taker` (B4), then C2 `bonus-returns` (D1); the third slot stays open. Each step file fixes its fit, its back-test gate and its live test before the first run.
  A new engine setting enters main's settings with its neutral value; this is not a change of main when a test shows main's files equal, byte for byte.
- **Words (30 Nov 2026):** *optimizing* = picking the best teams over the 38 gameweeks (the optimizer, step 6). *Tuning* = making the model and the optimizer's settings better from results
  (the Track record, 4.3, 4.4, challengers, the model teams' record). The optimizer predicts nothing: it follows FPL's rules on the model's numbers. Its settings (horizon, margin, when a −4 pays) are tuned like the model.
- Write user-facing text in plain, simple English: short sentences, active voice, one idea per sentence.

## How to explain work
Follow these rules in every explanation, pull request and summary. The reader must not need to read the code.
- Write in ASD-STE100 Simplified Technical English: active voice, simple tenses, no idioms.
- Use a maximum of 20 words per step and 25 words per description. One idea per sentence. One word, one meaning.
- Start with one sentence that gives the result.
- Do not show code, unless someone asks for it.
- Break the change into chunks. For each chunk, give its name, what it does, and why it is necessary.
- Show the flow as a flowchart. In pull requests and docs, use a Mermaid flowchart.
  In chat, use a numbered list of steps if you cannot show a diagram.
- Say how you tested the change, in plain words.
- Say what can go wrong, and how it shows.
- Keep `docs/how-it-works.md` current. Update it in the same pull request as each code change.
- Use the pull request template in `.github/pull_request_template.md`.

## How we work
- **Plan** in the claude.ai chat (Project "Fantasy Football - EPL"). Decisions from the chat go into this file and `docs/design.md`.
  Record the decision, its reason and its date, not who made it.
- **Build** in Code sessions. Do one roadmap step per session. Each step is a standalone package, described in `docs/steps/`.
- Read the step's file before you start. Build only what it describes. A step is done when its "Done when" list is true and its check reports OK.
- Update the status table in `docs/steps/README.md` in the same pull request.
- Work on a branch. Open a pull request with the template.
- Merge only in the chat, when asked there. A Code session never merges: it opens the pull request and stops.
  It ends with a summary to paste into the chat. Do not ask for a merge.
  The chat reviews the pull request, merges it, runs the step's check and reports the result.
- **Build now or later?** Build it now if (1) it cannot be fixed later, for example data that is lost if we do not save it,
  or (2) it is cheap and makes one rule for everything. Wait if (3) it is a guess about a problem we do not have yet.
  The step structure makes later changes cheap.
- Do not wait for real-world events (deadlines, double gameweeks). Build on. Check each event when it happens: see the watch list in `docs/steps/README.md`.
- **Edge cases:** `docs/edge-cases.md` lists unusual cases in six groups. Before you build a step, read the cases of its group.
  Add a test where it is cheap, and update the status. Add each new case you find.
- The chat reviews pull requests and explains them. It sees the repo, not the Code session's conversation.
  So write the reasons for each choice into the pull request.
- **Changes to accept (6 Dec 2026, risk R22):** the chat's review flags any change it disagrees with. The owner's "merge #N" accepts the rest; the chat writes "accepted at the merge" in the pull request.
- **Risks (30 Nov 2026):** `docs/risks.md` is the risk register. Read it before you start a step.
  In each pull request, fill in the "Risks" section: which items the change touches, and the evidence if it closes one.
  Do not close an item yourself. The risk review closes it before the merge.
- **Merge check (30 Nov 2026; step 5c made the dry run automatic the same day):** a change merges when the tests pass, at any time, also just before a deadline.
  The tests include the dry run (`tests/test_dry_run.py`): the collector and the save job on a copy of the real `data/`, with the clock inside the next deadline's window
  (first save, refresh, and no change to a frozen file after the deadline). No hand dry run is needed.
  A change to the collector (`src/fpl/collect/`), to `.github/workflows/` or to `.github/scripts/` also gets one real run by hand after the merge, watched by the chat: Actions › Collect FPL data, then Save projections.
  Reason: the dry run replays a saved FPL answer and starts no workflow. Only a real run tests FPL's live answer, GitHub's triggers and the push.
  The hourly jobs run `src/__init__.py`, `src/fpl/__init__.py`, `src/fpl/collect/`, `src/fpl/load/`, `src/fpl/model/`, `src/fpl/past/`, `src/fpl/accepted.py`, `src/fpl/version.py` (step 3e), `src/fpl/sanity.py` (step 5b), `src/fpl/optimizer/` and `config/optimizer.json` (step 6a.1: the save job decides the model team), `config/variants.json`, `config/accepted.json`, `requirements*.txt`, `.github/workflows/` and `.github/scripts/` (step 1.7).
  A change to these touches the save: the dry run is its main test. Say so in the pull request.
  Why the change: the hand dry run was slow and depended on someone remembering it. Building never stops for a deadline: this season is for building and testing.
  Before (30 Nov 2026): a change on the job path, less than 24 hours before a deadline, merged only after a hand dry run.

## Goal
Each gameweek, show which moves score the most FPL points from now to GW38, show why, and show how good past advice was.

## The core
One number: **projected points for each player in each remaining gameweek**. Every feature uses it.
The engine has two parts:
1. **Projection model**: minute buckets × per-90 rates × FPL scoring rules, adjusted for fixture and form.
2. **Optimizer** (step 6): picks the best teams over the 38 gameweeks. Best 11, captain, transfers and chips within FPL rules. It reads the model's numbers and changes none of them.

## Three spheres (30 Nov 2026)
The system has three parts with different jobs. Each part can change without stopping the others. The map and the flowchart: `docs/how-it-works.md`.
| Sphere | Job | Code and files |
|---|---|---|
| 1. Data | Collect and save every input. Never stop, never edit a saved file. | `src/fpl/collect/`, `src/fpl/load/`, `src/fpl/past/`, `collect.yml`, `past.yml`; `data/` except the folders below; `src/fpl/team/` (step 1.8: your team, read live, never saved; step 4.6: also FPL's automatic substitutions, two columns); `src/fpl/live/` (step 4.5: this gameweek so far, read live, never saved) |
| 2. Model and optimizer | Turn the saved data into projections, later into moves. Can be swapped or rebuilt. | `src/fpl/model/`, `src/fpl/optimizer/` (step 6a: takes your team as an argument, never reads FPL; step 6a.1: `team.py`, the model team, called by the save job; step 6a.2: also a team per challenger; step 6b: `plan.py`, the transfer plan; step 6b.1: `chips.py`, the chips, and `fresh.py`, the fresh-squad search; step 11a: `runs.py`, the 10 runs of a decision); `config/variants.json`, `config/optimizer.json` (step 6a; from step 6a.1 the save job reads it); `projections.yml`, `rebuild.yml` (step 3e); `data/projections/`, `data/rebuilt/`, `data/model_team/` (step 6a.1) |
| 3. Tracking | Judge the model honestly. | `src/fpl/record/` (with `live.py`, step 4.5: the provisional score, written nowhere; `model_team.py`, step 6a.1: the model team's score, written nowhere; step 6a.2: also each challenger's team; step 4.6: each team's bank and your final 11, `final_team`; `so_far.py`, step 11a: expected so far, written nowhere; `parts.py`, step 11.1a: season points by part, written nowhere), `src/fpl/stats/` (step 4.4: five stats per player, made when asked, written nowhere; `defence_weights.json`, the club defence factor's weights), step 4.3 (`src/fpl/record/drivers.py`: the ranked list of challenger ideas, made when asked, written nowhere); `config/bar.json`, `config/accepted.json`; the risk review |
The dashboard (`app/`) shows all three. `src/fpl/accepted.py` is shared: every check uses it. `src/fpl/version.py` is shared too: it gives the code version of a saved file (step 3e).
`src/fpl/sanity.py` is shared too: one sanity rule for new player data, used by the step 1 check and the save job (step 5b).

Rules between the spheres:
1. **Data never waits for the model.** Sphere 1 imports nothing from spheres 2 and 3. Sphere 2 imports nothing from sphere 3. A test proves it (step 3e).
2. **The model reads data only through step 2's and step 2b's tables, with `as_of`.** So it can run again for any past moment, with no look-ahead.
3. **Every saved file records its code version (step 3e) and its model clock (step 3e.1):** the commit of the job's checkout, and the one clock the model used in the run.
   The code and data of a commit, at that clock, make the file again, ranges included: a scratch save replayed with every column equal (1 Dec 2026).
   Files saved before step 3e.1 have no model clock: they replay `xpts` (GW13: largest gap 0.00000033), not the ranges. That cannot be fixed later.
4. **Tracking scores; it does not edit.** Main changes only through a challenger that passes its live test.
5. **Rebuilt files (step 3e; decided 30 Nov 2026, changed the same day after the risk review):** every passed deadline with no saved file is rebuilt, by rule.
   A rebuild runs the code and the data of the newest commit on `main` before the deadline (from git), with `as_of` = the deadline. It never replaces a saved file.
   Without a deadline copy it uses the daily files saved before the deadline; the Track record shows "rebuilt, data N h old". A gameweek that cannot be rebuilt counts as a fail in the bar.
   Every other run on old deadlines (new code, a new variant) is a back-test, marked in-sample.
   Reasons: same data and same code give the same numbers. A choice made after the results could hide a fail. Older data can only make main look worse. Old code never reads newer files.
6. **A stat that the model uses moves into sphere 2.** Step 4.4's stats stay in sphere 3 until a challenger uses one.

## Version 1 scope (build this first)
1. **Data gathering**: this repo's collector (done, see below).
2. **Projection model**: structural model only.
3. **Track record**: compare frozen deadline projections with actual results.
Out of scope for v1: pitch view, transfers, chips, emergency fix, other competitions, draft tool.
Changed by "a finished version first" (30 Nov 2026): transfers and chips come with step 6. The pitch view comes with step 6a (2 Dec 2026), for your team and the model team (6a.1). Still out: emergency fix, other competitions, draft tool.
The dashboard design (v1 and later tabs) is in `docs/design.md`. Build the dashboard to match it.
**Forecast design (decided 4 Dec 2026):** five screens (Week, Players, Player, Plan, Record), a dark look, and one set of marks for expected against scored, past and future.
Reasons: the weekly decision comes first, and every forecast shows its spread (counted outcomes, floor and ceiling). Built so far: 11a (data), 11b (look, header, sections), 11c (the Player page), 11d (Week), 11e (Players) and 11f (Plan). The PM split it into steps 11a to 11g (4 Dec 2026), after 6b.1; the decisions on its open points are in `docs/design.md` ("Decisions on the open points").
Main ones: the model team becomes a card on Record and lanes on Plan; the pitch is dropped; times in the reader's time zone; the runs' count is the margin's own "better in N of 10".
Since step 11b (4 Dec 2026) the app has the Forecast look and the four sections; each section still showed today's tab, which `docs/design.md` kept as an appendix until the lean steps replaced it (gone since step 11.1g; its words still in use: "Words kept from Version 1").
**Lean electric (decided 5 Dec 2026):** one answer per screen; the detail moves to a fifth tab, Advanced (9 screens). New colour values for the same names in `app/style.py`, and a tab bar at the bottom.
Reasons: the Forecast screens show too much at once; the new colours are brighter and still pass the contrast rules. Pictures, 1:1: `docs/design/lean-electric/`.
The PM decided its 10 open points and split it into steps 11.1a to 11.1g (5 Dec 2026; `docs/design.md`, "Lean electric: decisions on the open points"). Step 11g is never built: 11.1c builds Record lean.
Main decisions: the tab bar at the bottom; Week's fold-outs stay; Players has no "All" and a lighter list; "Top at his position" goes; the value ranking counts a price gap of £0.5m or more; the spot check stores nothing.
Since step 11.1b (5 Dec 2026) the app has the electric look, a header with the deadline pill ("GW15 · 6d 23h"), a tab bar at the bottom (Week · Players · Plan · Record · Advanced) and the Advanced index (`app/advanced.py`: a registry of 10 screens, none built yet). Step 11b's section bar is gone; the Player page's back link sits in the header.
Since step 11.1c (5 Dec 2026) Record is the lean screen: the test as a ring, then one row per part, one open at a time (How far off first). The Track record tab and the points card on Plan are gone; the model team's points are a row on Record. Spot check and Back-test by season are on Advanced.
Since step 11.1d (5 Dec 2026) Week is the lean screen: the pill (last week), the call as a ring, a card per move or chip, three status rows, YOUR TEAM, the Advanced row with R18's two lines, the fold-outs. The runs, the margin's rows, the split and the captain's tiles are on Advanced › The call: 10 runs. Step 11d's deadline card, call, flag strip, lineup and "After this week" are gone.
Since step 11.1e (5 Dec 2026) Player is the lean screen: a search and chips, the player card, NEXT 6, POINTS VS PREDICTION with R4's line, the Minutes and Form rows, the Advanced row. 20 matches like this one, How the points build up and Minutes are on Advanced. Step 11c's tiles, His season, Week by week, its three cards and "Top at his position" are gone.
Since step 11.1f (5 Dec 2026) Players is the lean screen: GK · DEF · MID · FWD (opens on MID, no "All"), the value map, a search, BEST VALUE (4 cards), a sort (Next 6 first), a lighter list, the Advanced row. Points per extra £m, Hot and cold and Price tonight are on Advanced.
Lean decision 5 (`players_view.counted`): the value ranking counts a player only at £0.5m or more above the replacement; step 3d's number does not change. Record's "Price forecast" row moved into Price tonight. Step 11e's "so far" line, 6 cells and sentence are gone.
Since step 11.1g (5 Dec 2026) Plan is the lean screen: the switch, THE NEXT 6 WEEKS as a ring (N of 10, the gain), one row per gameweek (free, moves as codes, captain, chip, hit), the fixed line, the Advanced row with R18's lines, the small print.
Advanced › Squad lanes: four tiles, the whole plan's 10 runs, one bar per player per stay (step 11f's holders), the weeks swipe inside the card (86 px, snap). Step 11f's summary, lanes grid and `app/plan_render.py` are gone. The lean build is done: all ten Advanced screens are built.
Since step 11c (4 Dec 2026) a tap on a player in the Players table (or his name's link, `?section=players&player=<id>`) opens his Player page; the panel "How the number is built" is gone.
Since step 11d (4 Dec 2026) Week is the new screen: the Your team tab's pitch and move card are gone. Step 11f deleted `app/pitch.py`.
Since step 11e (4 Dec 2026) Players is the new screen: the projections table is gone. The value map is an SVG image under tappable HTML dots (`st.html` removes inline SVG); a search looks in every position.
Since step 11f (4 Dec 2026) Plan is the new screen: a switch Your team · Model team and squad lanes. The pitch and the Model team card are gone; the card "Model team: points" stayed at the bottom of Plan until step 11.1c moved it to Record.

## Model decisions
- **Minute buckets, not points per minute.** Buckets: 0, 1–59, 60–89, 90 min. FPL scoring jumps at 60 min
  (2 appearance points, clean sheet). Compute points per bucket, then weight by bucket chance.
  Goals-conceded deductions count at any minutes (FPL's real points, all 113,888 saved matches; step 3d, 29 Nov 2026).
- **Structural model is the backbone.** Team ratings from xG with time decay, a match model for team goals and
  clean-sheet chances, player share of team xG/xA shrunk toward position averages, a separate minutes model.
- **Later, combine three approaches by part, not by total:**
  - Machine learning (e.g. LightGBM) for minute-bucket chances only.
  - Market prices (Polymarket, team-level markets only) for next 1–2 GWs: match result, total goals, team O/U 0.5
    for clean sheets. Never "anytime scorer" markets: they already include minutes, so team news would count twice.
    Starting blend for goals/clean sheets: next GW 60% market / 40% structural, 2nd GW 30/70, later 0/100.
    The Track record sets the real weights after about 10 GWs.
  - A part stays only if the Track record shows that it reduces error. Drop a part that does not help in 6 GWs.
- **Value metric:** "points per extra £m" = (player points − replacement points) ÷ (player price − replacement price),
  where replacement = best cheap regular starter at the same position. Add expected captain points for likely captains.
- **Other competitions:** use xG against opponent strength (ClubElo), not results. Non-EPL games count at half weight.
  Midweek games raise rotation risk. Player level too (29 Nov 2026): cup and European matches add data for fringe players' rates.
  Adjust for the opponent and for weaker teammates (stars rest, so a fringe player's share is too high). A cup start often means no league start next.
- **Benchmarks:** FPL's own `ep_next` (saved daily) and OpenFPL (github.com/daniegr/OpenFPL).
  The past-season source (vaastav) saved FPL's projection (`xP`) after each gameweek, so it knows the result. Back-tests use the number saved for the previous gameweek.
- **Test changes as variants:** 1 `main` + max 3 challengers, one change each, back-test first, then live for 6 GWs, then promote or drop.
  Never change a running variant. See "Testing a change" in `docs/steps/README.md`.
  Judge variants on the typical error (RMSE) and on pick quality, not on the average error (30 Nov 2026): most players score 0 or 1,
  so the average error rewards projections that are too low (step 4: a worse challenger won all 125 back-test gameweeks on it).
  The average error stays as the easy number to read.
- **Season start and clean sheets (step 3a.1, 29 Nov 2026):** each season starts from last season's final team ratings (not moved toward average, weight 10 matches).
  Promoted clubs start at the relegated clubs' average. Past seasons show no extra spread in goals, so clean sheets stay plain Poisson.
- **Minutes (step 3b, 29 Nov 2026; formula accepted):** three rules from this and past seasons (recent form,
  long-run role, last match). A formula (multinomial logistic regression, weights from past seasons) turns them into bucket chances:
  hand-set rules were too sure about rotation players. FPL's chance of playing caps the chance to play; injured and suspended players
  stay capped until the return date in the news. `starts` and price are not used: no gain in tests.
- **Absences (29 Nov 2026):** matches a player missed do not count as his role. The length of an absence shows how bad it was:
  past seasons show slower returns after longer absences. Step 3b.1 tests a return effect on minutes, step 3c on rates.
  No extra deduction for flagged players: the cap already gives a 75% player 75% of his points. Risk (bench cover, captain) belongs to the optimizer.
- **Returns and new signings (step 3b.1, built 29 Nov 2026):** an absence = 0-minute run of a regular starter (60+ in 4 of 5) or an FPL flag.
  After the return, absences of 2+ matches leave the role; one missed match stays (rest). While out, every match counts (the run's length matters).
  Formula inputs: out (length class), back (fades 30% per match), missed-before share. After a news return date he counts as back (2nd match back).
  Price bands (above the position's lowest price): <£0.5m, £0.5–0.9m, £1.0–2.4m, £2.5m+. New players' minutes start from new players at their band
  and position; new signings' xG, xA, bonus and defensive actions start from the position's average × the band's factor.
- **Luck display (30 Nov 2026):** sort the luck table by how rare the gap is (the chance that luck alone gives a gap this big), not by the luck score.
  The column says "How rare", not "Chance of pure luck": a rare gap is not proof of skill. A note compares the rare gaps with the count luck alone gives (78 gaps: about 9 under 10%, 5 seen).
  Show the luck score only with 2+ xG (or 2+ expected assists): one goal from 0.03 xG gives a score of +5.6 that means nothing.
  Assists luck uses expected assists = xA × the season's FPL assists per xA (1.36 to 1.42 in 2023/24 to 2026/27).
- **Design for being wrong (30 Nov 2026):** no model is perfect, so every number gets a range and a confidence label (step 3d.1),
  every move a margin ("better in N of 10 simulations"; below the margin: hold), and only this gameweek's move is fixed.
  Overrides (lock, ban, mark out), a risk mode and a decision journal come with the optimizer (step 6); the Track record scores them.
  Changed 6 Dec 2026: step 6c is not built. The model teams' record is the journal; risk mode waits for ownership by rank band.
  The page says when it does not know (data age, stale data). Rules: `docs/design.md`. Optimizer rules: `docs/steps/step-6-optimizer.md`.
- **Ranges and confidence (step 3d.1, built 30 Nov 2026):** each match is simulated 2,000 times, team first (team goals, then his minutes, goals,
  assists, clean sheet, saves, defensive points, bonus, cards). The mean of the draws keeps `xpts`. Bonus follows goals, assists and GK/DEF clean sheets
  (`bonus.json`, past seasons): drawn alone, the spread was 9% too small. Points are whole numbers, so the range p10–p90 holds about 93%, not 80%:
  the check compares the real share with the simulation's own share. Labels: low = new player, out or first 3 matches back, or under 450 minutes
  with a 20%+ chance to play (the plan had no play condition: 40% of rows became low, with less error than high); medium = 30–70% chance of 60+ minutes.
  Step 3b's `minute_probs` gives the label inputs (`history_matches`, `absence_len`, `match_back`).
  Accepted 30 Nov 2026 until GW20: rotation forwards' range holds 87.6% (floor 88.1%); the cause is the mean (9% too low), so the fix is a challenger variant.
- **Intangibles are drivers (30 Nov 2026):** list every driver of points (`docs/drivers.md`), mark what the model covers, and test the rest against
  the model's misses (step 4.3). A driver that explains the misses becomes a challenger variant; what is left is luck.
  Research review (`docs/literature.md`, 30 Nov 2026): most findings are covered or too small. Work from it: team news (step 12), penalty takers (1.6, 4.3),
  the error by outcome band (4.2). FBref lost its xG data in Jan 2026: not an xG source.
- **Form declining fast and noise off the pitch (5 Dec 2026):** no change now. Man Utd scored 178 points below our projection in GW1–13 (largest gap of any club); Pochettino benched Cunha and Mbeumo with no FPL flag.
  Team ratings and roles follow in a few matches; step 4.3 tests it against xG (drivers A5, B9; edge cases A9, C7). A fix is a challenger. Protests, owners and staff changes are not inputs (driver D3): weak evidence, and a real effect shows in xG. News the model cannot see belongs to team news (step 12) or a challenger (step 6c is not built, 6 Dec 2026).
- **Finishing and luck:** goals − xG is mostly luck. A player's finishing factor is pulled hard toward 1.0. The Track record shows luck per player.
  Step 3c (29 Nov 2026): the factor is 1.0 for all players. Its gain was within chance (1.1 to 1.3 standard errors; it needs 2), and only 1% of a first-half gap repeats.
- **Points engine (step 3d, 29 Nov 2026):** per bucket, goals = team goals × 0.96 (own goals score for no player) × xG share × minutes ÷ 90;
  assists = team goals × 0.90 (FPL assists per team goal, 2025/26 rules) × xA share × minutes ÷ 90; clean sheets and goals conceded on the Poisson curve
  for his minutes on the pitch; step 3c's bucket factors. Rules in `scoring.py`, from FPL's own settings. Value: replacement = the best regular starter
  (50%+ chance of 60+ minutes on average) in the cheapest price band that has one; captain share = gameweeks with the top projection.
  Back-test (past seasons): average error 0.99 points per player per gameweek (his season average: 1.05). Where FPL's number is saved: ours 0.99, FPL's 1.13.
- **Scoreboard (step 4.2, built 30 Nov 2026; nine changes to accept in the pull request):** outcome bands are OpenFPL's groups (did not play; played, 2 or less; 3–4; 5+).
  One pool per gameweek (step 4's FPL rule); a season total uses the gameweeks with FPL's number. The live expected range share comes from `range_shares.json`
  (saved files do not hold it). Pass or fail against the bar is INFO, not PROBLEM: a decision, not a fault. Back-test: our error for 5+ equals FPL's (R5).
- **Live test rules (30 Nov 2026, before the GW13 results; risks R4, R5, R6, R8):** the bar for main, GW13–GW18, is in `config/bar.json` and `docs/steps/README.md`:
  beat FPL's projection and the season-average rule on typical error, and match FPL's top 20, in 4 of 6 gameweeks; captain total over the 6 at least FPL's (by hand until step 4.6; since 6 Dec 2026 `total_rules` in `config/bar.json`, worked out by the code).
  On a fail: no new features, main stays, step 4.3 finds the cause. Max 3 accepted check lines, renewed once at most, none that changes the top 20 or the captain.
  No change to main before GW18; every model idea is a challenger (max 3).
- **Track record (step 4, built 29 Nov 2026):** two records that never mix: live (files saved before a real deadline, scored on the real schedule)
  and back-test (step 3d's back-test, one set per active variant). Each deadline's next gameweek is scored. Three changes to the plan, accepted 30 Nov 2026
  (step file): the injury reason comes before the minutes reason (else it is never true); assists luck uses xA × the season's FPL assists per xA (about 1.4);
  "better in a gameweek" uses the typical error (the average error favours low projections).
- **Own club and one keeper (step 3b.2, done 30 Nov 2026):** the regular-starter test of an absence counts only matches at the club of the 0-minute run
  (a bench run at a new club is his role, unless FPL flags him). A team's keepers share one place: the first (by his own chance before the flags) keeps his chance,
  the others share the rest. They add up to 1.0146 (1 + keeper substitutions, past seasons). Arrizabalaga 75% → 11% (accepted 30 Nov 2026: Raya's own chance is 86%, the backups share his risk).
  Tested: scaling all keepers together is better on average and for new keepers, but gives Arsenal's backup 25%. A candidate challenger variant.
- **Player rates (step 3c, 29 Nov 2026):** shares of team xG and xA while on the pitch, and per-90 rates, from matches he played only.
  A match counts half after 20 newer matches. Each rate is shrunk toward its position's average. No return effect on rates: tested, it raised the error.
  Defensive contributions: CBIT ≥ 10 for defenders, CBIRT ≥ 12 for midfielders and forwards. New column `dc_prob_60_89` (accepted 29 Nov 2026).

## Data
| Source | Use | Access |
|---|---|---|
| FPL API `fantasy.premierleague.com/api/` | players, prices, fixtures, flags, per-GW stats incl. xG, xA, CBIT, recoveries | public, no key |
| vaastav/Fantasy-Premier-League (GitHub) | past seasons per GW, for training | public CSVs |
| Understat `understat.com` | shot-level xG, top 5 leagues | scrape (e.g. `soccerdata`) |
| ClubElo `api.clubelo.com` | team strength across leagues | public CSV API |
| Polymarket `gamma-api.polymarket.com` (markets), `clob.polymarket.com` (price history) | team-level match markets | public, no key |
| FPL API: `leagues-classic/314/standings`, `entry/{id}/event/{gw}/picks` | top managers' picks after each deadline (step 1.5): saved as totals only, never one manager | public, no key |
| FPL API: `entry/{id}/history/`, `entry/{id}/event/{gw}/picks/`, `entry/{id}/transfers/` | your team (step 1.8): read live by the dashboard, never saved | public, no key; the ID is an app secret |
| FPL API: `event/{gw}/live/`, `fixtures/?event={gw}` | this gameweek so far (step 4.5): read live by the dashboard during a live gameweek, never saved | public, no key |

### What the collector saves (`python -m src.fpl.collect`, run by `.github/workflows/collect.yml` every hour)
- `data/deadlines/gwNN/`: full `bootstrap.json.gz` + `fixtures.json.gz` + `meta.json`. A safety copy up to 24 h before each
  deadline, refreshed on each run in the last 3 h (GitHub skips many timed runs, so the long window is needed). **Frozen after the deadline: never edit or regenerate these files.** They are the ground truth for the Track record.
  From step 1.7 (30 Nov 2026): each save or refresh is first kept as a capture, `data/deadlines/gwNN/captures/<YYYY-MM-DDTHHMMZ>/` (the same three files; `meta.json` adds the data check's result). A capture is never overwritten.
  A refresh replaces the deadline copy only when its capture passes step 5b's sanity rule against the copy (players fell 5% at most, 20 clubs, no model field empty in every row); else the copy stays and the run prints PROBLEM.
  The first copy of a gameweek is not checked. The copy's `meta.json` names its capture (`capture`); its files are that capture's files. Every other reader ignores `captures/` (`tests/test_capture_readers.py`).
- `data/gameweeks/gwNN.json.gz`: `event/NN/live` per-player stats, saved once the GW is finished and checked.
  The first run backfills every finished GW of the season.
- `data/daily/YYYY-MM-DD.csv.gz`: one row per player (price, status, news, ownership, ep_next, xG, xA; from step 2.1 also `code`, FPL's stable player code;
  from step 1.6 also `penalties_order`, `corners_and_indirect_freekicks_order`, `direct_freekicks_order`, FPL's order of set-piece takers),
  written once a day after 03:00 UTC. From v1.1 also `YYYY-MM-DD-fixtures.json.gz` and `YYYY-MM-DD-season.json.gz`.
- `data/prices/YYYY-MM-DD/HH.csv.gz` (step 1.9, 1 Dec 2026): FPL's own price forecast, one row per player (`player_id`, `code`, `now_cost`, `price_change_percent`,
  `price_change_hourly_rate`, `price_change_locked_until`, `price_change_calibrating`, `projected_percent_0/1/2` and `likelihood_0/1/2` for tonight and the next two nights,
  transfers in and out, `selected_by_percent`, `fetched_at`). Written by the first run in each UTC hour, once; a later run in the same hour writes nothing. A missing hour stays missing.
  About 16 KB a file, 0.39 MB a day: a full season at 24 files a day is about 114 MB, over the step's 100 MB limit (the chat decides how often to save).
  Step 2: `load.prices(as_of, hours=...)`, `load.price_files(as_of)`, `load.next_price_change` (UK midnight). The score: `src.fpl.record.prices` (step 4 check, INFO).
- Check the data: `python -m src.fpl.collect.check` (also runs at the end of each Action run).

### Projections (`python -m src.fpl.model.points.save`, run by `.github/workflows/projections.yml` after each collector run)
- `data/projections/<variant>/gwNN.csv.gz` + `gwNN.meta.json`: step 3d's `projections` table for each active variant in `config/variants.json`.
  From step 3d.1 also a range (`xpts_sd`, `xpts_p10/p50/p90`, `p_6plus`) and a confidence label per row. Files saved before it have no ranges.
  A safety copy up to 24 h before each deadline, refreshed on each run in the last 3 h. **Frozen after the deadline: never edit or regenerate these files.**
  They are what the Track record (step 4) scores.
- From step 3e (built 30 Nov 2026): both meta files (the deadline copy's and each projection's) hold `code_version`, the commit of the job's checkout (`git rev-parse HEAD`, else "unknown").
  Files saved before it have none; their commit comes from git (the newest `main` commit before their save time).
- From step 3e.1 (built 1 Dec 2026): each projection's meta holds `model_clock` (ISO time, UTC, to the second): the one clock the model used in the run.
  The save job fixes it at its start: its now (with `--now`: that time), rounded down to the whole second. The four model modules read "now" only through `src/fpl/model/clock.py`.
  The deadline guard and `saved_at` still use the real clock at write time. The checks and the dashboard keep the real clock. Files saved before step 3e.1 have none.
  `data/rebuilt/<variant>/gwNN.csv.gz` + meta: a live file made again after the deadline, for every passed deadline with no saved file (rule 5 of "Three spheres").
  `python -m src.fpl.model.points.rebuild --mode fill`, run by hand by `.github/workflows/rebuild.yml` (Actions › Rebuild projections). Written only by that job. Never overwrites `data/projections/` or a rebuilt file.
  The meta adds `rebuilt: true`, `as_of` (the deadline), `code_version` (the live commit), `model_clock` (the deadline: the model's clock in the rebuild, step 3e.1), `has_deadline_copy`, `newest_input_at`, `data_age_hours` and `rebuilt_at`.
  The Track record scores it only when its meta meets rule 5. A gameweek with results and no saved or scored rebuilt file counts as a fail in the bar.
  `--mode compare` makes a saved file again (its commit, no `as_of`, the model's clock at its meta's `model_clock`) and compares. It writes nothing.
  With a model clock every column must match (numbers within 0.000001, ranges and text equal), else PROBLEM.
  Without one (saved before step 3e.1) the clock is `saved_at`: `xpts` and the labels are judged, the ranges give INFO "saved before step 3e.1: no model clock, ranges cannot be replayed".
- The model team (step 6a.1, built 3 Dec 2026): `data/model_team/<team>/gwNN.json`, one file per team per deadline: `model` (step 6a's advice on our projections), `hold` (the model team's first squad, no transfers), `fpl` (the same rules on FPL's `ep_next`, horizon 1).
  The save job decides them after the projections, with main's inputs and the same model clock, in the same window (24 h, refreshed in the last 3 h; held when main's refresh fails the sanity rule). **Frozen after the deadline: never edit or regenerate these files.**
  Each file: the 15 (name, position, club, buy price, price, selling price, points, flag), the 11 and the bench in order, captain, vice, the move or hold, bank, free transfers, missed deadlines, settings, `code_version`, `model_clock`, `saved_at`.
  From step 6b (built 3 Dec 2026): `transfers` (this week's moves, 0 to 2), `hit` (4 points per move beyond the free ones) and `plan` (each gameweek of the horizon: moves, free transfers, hit, captain; only the first is made) replace `move`.
  The model team follows its plan; FPL's numbers team plans one gameweek (FPL gives one), so it never saves a transfer on purpose. The score takes a hit off once. Files of step 6a.1 still read.
  From step 6b.1 (built 4 Dec 2026): `chip` (this week's chip or null), `chips` (per set and chip: left, used in GWnn, ended), `chip_decision` (the model team's: gain against waiting, each chip's planned week),
  a `chip` in each plan week, and with a Free Hit `returns_to` (the squad, buy prices and bank that come back; the next file starts from it). FPL's chip windows come from the deadline copy (step 2's `load.chips`).
  FPL's numbers team plays the model team's chip in the same week, with its own picks; the no-transfers team plays none. Files without `chip` still read: no chip played.
  The state comes from the team's newest file before the deadline; a missed deadline keeps the squad and adds a free transfer (5 at most). A file counts only if `saved_at` is before its `deadline_time`.
  The score: `src.fpl.record.model_team` (FPL's automatic substitutions, captain or vice), written nowhere. From step 4.6: each team's bank after its newest file (`bank_after`: the file's `bank`, after a Free Hit `returns_to`'s), on Record's Model team row and in the step 4 check. The step 3d check lists missed and late files. `config/optimizer.json` adds `fpl_min_gain` (1.0) and `start_gameweek` (null: the first deadline the save job reaches).
  From step 6a.2 (built 6 Dec 2026): each active challenger gets a team, `model-<variant>` (`data/model_team/model-<variant>/gwNN.json`; the file adds `variant` and `start_from`). The save job decides it after main's three teams, in the same run: the same inputs, model clock, window and optimizer settings, its variant's engine settings.
  It starts at its variant's `start_gameweek` (or the optimizer's, if later) from main's model team's state there (main's newest file before that deadline; after a Free Hit the squad that returns; main's chips played stay used via `start_from.chips_played`), then follows its own files.
  A refused refresh holds only its variant's team. An inactive or promoted variant's team stops; its files stay, and the score stops at its newest file. Record's open Model team row and the step 4 check compare it with main's model team over the same gameweeks. With only main active the save job writes the same files as before (a test).
- Save-job safety (step 5b, built 30 Nov 2026; risks R2, R14): the save job saves only after a collector run whose "Collect data" step passed (`gate.py`; a red data check alone does not stop it).
  Before a refresh overwrites a saved file it must pass the sanity rule (`src/fpl/sanity.py`): players fell 5% at most, 20 clubs, no empty `xpts` or model field, newest data under 6 hours old. Else the file stays and the run is red.
  The step 1 check runs the same rule on the newest daily file (10% fall). All four data jobs have `queue: max`.
- Run groups and pushes (step 1.7): the collector has its own group (`collect`), so it never waits behind the model. The save, rebuild and past-seasons jobs share `collect-data`.
  The jobs can push at the same time, so every push goes through `.github/scripts/push.sh`: up to 3 tries, each a `git pull --rebase` and a push.
- Dry run (step 5c): `tests/test_dry_run.py` runs in every test run. It copies the folders of `data/` that the jobs read, finds the next deadline,
  and runs the collector and the save job at 2 hours and 1 hour before it and 1 minute after it. FPL's answer is replayed from the newest deadline copy (no network).
  The copy leaves out the price files from the hour of deadline − 2 h on: the dry run's collector writes them (fixed 5 Dec 2026; before, the tests failed in the last 2 hours before a deadline).
  The model's clock is the job's clock: the save job fixes it (step 3e.1), and the test checks `model_clock` in each meta. Its report: `python -m pytest -q -s tests/test_dry_run.py`. A new folder in `data/` must be named in the test (copied or not).
- Dry run by hand (step 3e), for a chosen time: `python -m src.fpl.collect --now <UTC time> --data-dir <copy>`, then `python -m src.fpl.model.points.save --now <UTC time> --data-dir <copy>`.
  `--now` sets the job's clock (what to save, the save time) and the model's clock (step 3e.1); the model still reads every file in the folder, and the collector fetches from FPL now. Use it only on a copy of `data/`.

### Past seasons (`python -m src.fpl.past.fetch`, run once by hand by `.github/workflows/past.yml`)
- `data/past/<season>/`: vaastav raw files for 2022-23 to 2025-26, gzip-compressed, with `meta.json` (source commit, save time, SHA-256 per file).
  2021-22 and 2026-27 hold only `teams.csv.gz`, to mark promoted and relegated clubs. Saved once, never written again.
- Tables: `src.fpl.past` (step 2's tables + `season`, `club`, `player_code`; also `past_players`: name, club, position, price, ownership per gameweek). Check: `python -m src.fpl.past.check`.

### Rules
- **Your team (1 Dec 2026, step 1.8):** the dashboard reads it live from FPL. The team ID is an app secret (`FPL_TEAM_ID`, Streamlit's secret settings).
  No file in the repo holds your team, name, rank or ID. Reasons: the repo is public, and FPL keeps the season's history, so nothing is lost.
  Built 2 Dec 2026: the tab "Your team" (`src.fpl.team`, `app/team_view.py`). Each FPL answer is cut to the needed fields as it arrives (no ID, rank or points); every failure is a fixed message.
  Tests use hand-made FPL answers and a team ID FPL does not have (`tests/team/fake_fpl.py`). Never put a real team ID or a real manager's answer in a test.
- **Price changes (1 Dec 2026, step 1.9):** FPL's own price forecast (new in 2026/27, in `bootstrap-static`) is saved every hour and scored against the real changes.
  Our own rule only if FPL's forecast often misses. The optimizer uses price only to break a tie inside the margin.
- Never change files under `data/` by hand. Only automated jobs (the collector, later the projection job) write there.
- Projections are saved per deadline by the projection job (step 3d), before the deadline, and never changed afterwards.
- Keep the collector dependency-light (stdlib + requests). Its job installs only `requirements-collect.txt`.
  `requirements.txt` holds everything the jobs need (it includes the collector file); the loader (step 2) and later steps use pandas.
  Exact versions (30 Nov 2026, risk R3): pandas 3.1.1, numpy 2.5.5, requests 2.34.2 and their helper packages, as GitHub installed them. Update on purpose, with the tests and the merge check.
  The dashboard adds Streamlit in `app/requirements.txt` (it includes `requirements.txt`); the tests job installs it, the hourly jobs do not. Run `python -m pytest -q` before every push.
  The tests job runs `python -m pytest -q -n auto --dist loadfile` (pytest-xdist in `requirements-dev.txt`, 5 Dec 2026): one worker per core, each test file on one worker. Add `-n auto --dist loadfile` to run the suite faster in a session.
- Streamlit Cloud reloads only `app/` after a merge. `app/fresh.py` removes the old `src/` modules when the code changes (30 Nov 2026: after step 3b.2 the old minutes code refused the new `weights.json`).
  Keep `app/fresh.py` standard-library only, and keep its call before the page's other imports. If a red box stays after a merge: reboot the app at share.streamlit.io.

## Cloud sessions
The "Default" cloud environment uses **Full** network access (set 2026-11-28), so sessions can fetch live data.
If it is ever switched to **Limited**, allow: `fantasy.premierleague.com`, `understat.com`, `api.clubelo.com`,
`gamma-api.polymarket.com`, `clob.polymarket.com` (later also `www.fotmob.com`), plus the default package-manager list.
Without network access, work against the files in `data/`.
- Keep the repo free of secrets. If an API key is ever needed, store it in GitHub Actions secrets, never in code.
- The repo is public: `txtutf8/fpl-dashboard` (since 29 Nov 2026; GitHub Actions minutes are free for public repos).
  Write every file as if anyone can read it. No personal details about anyone, no secrets.

## Roadmap
The roadmap is a list of standalone steps. See `docs/steps/README.md` for the status, the order and each step's contract.
1. ✅ Data collector (v1.3: check, daily files, save times, hourly timer, 24 h safety copy). 1.4 season folders: before 1 Jul 2027.
2. ✅ Data loader: clean tables from `data/` (`src.fpl.load`, with `as_of` to stop look-ahead).
   2b. ✅ Past seasons 2022/23–2025/26 (vaastav): `src.fpl.past`, saved in `data/past/` on 29 Nov 2026.
   2.1. ✅ (30 Nov 2026): FPL's `player_code` in the daily file and in step 2's `players` table, to join this season to past seasons. Gives training data, whole-season back-tests and season-start ratings.
3. Projection model, in four standalone parts: 3a team strength (✅; 3a.1 ✅ clean sheets and season start), 3b ✅ minutes, 3c ✅ player rates, 3b.1 ✅ players back from absence and new signings (one accepted calibration line; test again after GW15), 3b.2 ✅ role at his own club and one keeper per match, 3d points engine (built; done after the first saved projections, GW13).
4. Track record (built 29 Nov 2026; done after the first live gameweek, GW13): `src.fpl.record`, live and back-test records, eight tables.
5. ✅ Dashboard v1 (Streamlit, live since 30 Nov 2026 at https://txtutf8-fpl.streamlit.app, follows `main`): `app/`, Projections tab + Track record tab.
   On a phone, open https://txtutf8-fpl.streamlit.app/~/+/ (5 Dec 2026): the app without Streamlit Cloud's frame (white top, a button and a tag over the tab bar; edge case F55). If it is blank, the app sleeps: open the normal address once.
   Ten choices accepted 30 Nov 2026 (step file), for example the form factor and projections made now instead of the newest saved file.
   4.1 ✅ (30 Nov 2026): "Why we missed" by the part with the biggest gap in the direction of the miss ("other" 52% → 0%);
   accepted check lines in `config/accepted.json` (INFO until a re-test date, then PROBLEM again), used by every check.
   1.5 what top managers do: on hold (30 Nov 2026), find a cheaper way than scraping first.
   3d.1 (built 30 Nov 2026): a range and a confidence label for every projection. Done after the first saved file with ranges.
   1.6 (built 30 Nov 2026): set-piece takers in the daily file and in step 2's `players` table. Done after the first real daily file with orders.
   4.2 (built 30 Nov 2026): the live scoreboard in `src.fpl.record.scoreboard` (ranges, error by real points, top 20, captain; pass or fail against `config/bar.json`, which the chat writes).
   The back-test is marked in-sample. Done after the GW13 results.
   Plan item 9 (built 30 Nov 2026, #32): data age in the header, a "Check the data" banner (R12), and a spot check of 3 players (R7). The 6-hour age rule starts 2 hours before a deadline (accepted 30 Nov 2026).
   3e (built 30 Nov 2026): the spheres in code. A boundary test (`tests/test_spheres.py`), the code version in every saved meta, a rebuild for a missing live save
   (`src.fpl.model.points.rebuild`, Actions › Rebuild projections), rebuilt files in the Track record and the bar, and `--now`/`--data-dir` for the merge check's dry run.
   Compare mode replays a save with no `as_of` (one change to accept: with `as_of` = the save time, step 2 hides the last gameweek's results).
   5b (built 30 Nov 2026): save-job safety (R2, R14). No save after a failed "Collect data", a sanity rule before a refresh, `queue: max`, a field check in step 1.
   5c (built 30 Nov 2026): the dry run in the tests (`tests/test_dry_run.py`). Every test run runs the collector and the save job on a copy of the real data, inside the next deadline's window.
   The merge check is now: the tests pass. Three changes to accept (step file): FPL's gameweek flags and the model's clock follow the dry run's clock; the guard runs both jobs.
   1.7 (built 30 Nov 2026): keep every deadline capture in its own folder; only a capture that passes the data check replaces the deadline copy; the collector gets its own run queue; every push tries 3 times.
   Five changes to accept (step file), for example: a failed capture keeps the exit code at 0, and the step 1 check turns the run red.
   5.1 (built 30 Nov 2026): the dashboard hides the players FPL hides (status `u`, 106 of 675), with a switch to show them, and an "Owned" column with a sort.
   The value column's replacement and the spot check use only players you can pick. Dashboard only (`app/`). Eight choices to accept (step file).
   1.9 (built 1 Dec 2026): FPL's price forecast saved every hour (`data/prices/`), "▲ tonight", "▼ tonight" and "locked" next to the price, a sort by price change,
   and a score of the forecast against the real changes (Track record card, step 4 check). Nine changes to accept (step file), for example: the real change uses the first file 3 hours or more after midnight.
   3e.1 (built 1 Dec 2026): one model clock per save. The save job fixes the model's clock at its start; the meta records it (`model_clock`); compare mode replays at it, so the ranges replay too.
   Scratch save: every column equal. GW13's file (saved before): `xpts` OK, ranges INFO. Done 5 Dec 2026: compare on GW14's file matches every column, so 3e and 3e.1 are done. Five changes to accept (step file).
   1.8 (built 2 Dec 2026): your team, read live from FPL, in a new tab: the squad at the last deadline (before a Free Hit: the one before it), selling prices, bank,
   free transfers (Wildcard and Free Hit keep the saved ones, with no new one), chips per set. Not on the hourly jobs' path. Twelve changes to accept (step file).
   4.5 (built 2 Dec 2026): this gameweek so far, read live from FPL, nothing saved. A card "GWnn so far (provisional)" above the Scoreboard and your points so far in "Your team".
   Only players whose every match has finished count; step 4's rows and step 4.2's functions score them. Not part of the bar. Not on the hourly jobs' path. Twelve changes to accept (step file).
   6a (built 2 Dec 2026): this week. A pitch at the top of "Your team": the best 11, bench order, captain and vice, the best single move or "hold", and flag alerts.
   A move passes the margin if it is better in 7 of 10 simulations and gains 1.0 point over 6 gameweeks (`config/optimizer.json`, a guess, tuned later).
   The suggestion is the best move that passes (decided 2 Dec 2026: a higher gain that fails the margin must not hide it); no move passes: hold. Step 3d.1's team-first draws, `ranges.py` unchanged.
   `app/pitch.py` takes plain inputs (6a.1 reuses it). Hand-made squads only in the tests. Not on the hourly jobs' path. Eleven changes to accept and one open point (step file).
   6a.1 (built 3 Dec 2026): the model team. Three teams (the model team, no transfers, FPL's numbers), decided in the save job before each deadline and saved in `data/model_team/`;
   a tab "Model team" with the same pitch and the three teams' points per gameweek. On the hourly jobs' path: the dry run passes; one real run by hand after the merge. Eleven changes to accept (step file).
   6b (built 3 Dec 2026): a transfer plan over the horizon. A beam search plans 0 to 2 moves a week for 6 gameweeks, with FPL's free transfers (5 at most) and −4 hits.
   A plan with a hit needs a clear win: 8 of 10 and 2.0 points after the hit (`config/optimizer.json`, a guess). Step 6a's moves are plans too, so 6b is never worse than 6a.
   Review (3 Dec 2026): this week's moves must pass the margin alone too ("this week's moves, then hold"; the hit margin with a hit this week), so they cannot ride on later moves. A stepping stone is not made. The page shows one 11 and one captain: after this week's moves.
   Only this week is fixed. A strip "Plan" in both tabs; the model team follows its plan and saves it. About 7 s per squad on real data. On the hourly jobs' path: the dry run passes (63 to 68 s; the old code 56 s on the same machine; limit 120 s). No collector or workflow change, so no real run by hand; the watch list checks the first real file. Twenty-three changes to accept (step file).
   5.2 (built 3 Dec 2026): the neon space look. A dark theme and star field, the name FPL·ORBIT, neon cards by kind, tab pills, ten "better in" dots, the bar's six gameweek boxes.
   Lime = good, pink = bad, yellow = look here, orange = problem. Every colour, font and radius is a name in `app/style.py`; a test checks contrast (text 4.5:1, marks 3:1) and that no colour value is written elsewhere in `app/`.
   Only the look changed: two tests changed (the page name, the heat colours). Dashboard only, not on the hourly jobs' path. Eighteen changes to accept (step file).
   Review (3 Dec 2026): a miss's direction is not good or bad, so the bias chart and Biggest misses use cyan (too high) and purple (too low); no star behind text (stars only above the header and in the margins).
   4.5.1 (built 4 Dec 2026): the projection under the points. During a live gameweek, "proj 5.2" under each player's points so far in "Your team", from main's file the Track record scores
   (saved before the deadline, else rebuilt, marked; else "–"), with the same multiplier as the points. The line adds the finished players' points and projection (step 4.5's total stays).
   Dashboard only, not on the hourly jobs' path. Seven changes to accept (step file). Found, not changed: "Your team" stops with an error when no player in your 15 is flagged (since 6a).
   6b.1 (built 4 Dec 2026): the chips. Four stages on step 6b's draws: the plan without chips, each chip's value per week of its set, one chip a week (no Free Hit in a row), and chip now against wait.
   A chip plays when it beats waiting in 7 of 10 by 2.0 points (a Wildcard: 8 of 10 and 6.0; `config/optimizer.json`, a guess); at a set's last deadline it plays if it gains anything.
   Windows from FPL's data (`load.chips`), never the code. The model team plays and saves its chips; the score counts them (Triple Captain on the vice, Bench Boost all 15, the Free Hit squad returns).
   A chip line, tags (WC, FH, BB, TC) and lines under the strip in both tabs. FPL's help text quoted in the step file (R19). On the hourly jobs' path: the dry run passes (39 s; main 40 s). Thirteen changes to accept (step file).
   11a (built 4 Dec 2026): new data for the Forecast screens. "Expected so far" per player (`src.fpl.record.so_far`: the back-test of this season to GW12, labelled, then step 4's live rows; same gameweeks on both sides),
   and the 10 runs of every optimizer decision (decision 10; `runs` in the model team's files, 2 decimals). The app loads it in the background; no screen yet. Real data: 28.7 s, starters' gap +6.1, sums equal FPL's `total_points`.
   On the hourly jobs' path: the dry run passes. Eight changes to accept (step file).
   11b (built 4 Dec 2026): the Forecast look, the header (FPL·ORBIT, a green or amber dot, "Data N h old") and four sections, Week · Players · Plan · Record, with today's tabs inside, unchanged.
   The section bar is a segmented control kept in step with `?section=` (not `st.navigation`: its links sit in Streamlit's top bar, and an unknown address shows "Page not found"). Back and Forward work; an unknown section opens Week.
   Only the open section runs. Every time on the page in the reader's zone with its name (`app/times.py`; UTC if none). Dashboard only, not on the hourly jobs' path. Nine changes to accept (step file).
   11c (built 4 Dec 2026): the Player page. `?player=<id>` opens it (no section bar; a back link to `?section=`); a tap on a Players row or the name's plain link opens it.
   Nine cards: name and tags, three tiles (so far with "vs model", next gameweek, the rest with his rank), his season (running totals, an SVG image: `st.html` removes inline SVG), week by week,
   20 matches like this one, how the number builds up (step 5's panel, moved), minutes, top at his position. Judgement words only by rule ("far beyond": fewer than 10% of regular starters further out).
   Dashboard only, not on the hourly jobs' path. Eighteen changes to accept (step file).
   11d (built 4 Dec 2026): Week. The deadline, last week (step 4.5.1's numbers, FPL's average), the call (one line, the 10 runs, each swap, why, captain tiles, the chip, R18's two lines in every case with a squad),
   the flag strip, your lineup in three views (next gameweek, last gameweek or so far, season so far), after this week, three fold-outs, small print. "Running hot" only 10+ points above the regular starters (`HOT`, a guess).
   Replaces the Your team tab's pitch and move card. The team ID goes in after this merge (R18). Real data: the call 13 s on a cold start. Dashboard only, not on the hourly jobs' path. Eighteen changes to accept (step file).
   11e (built 4 Dec 2026): Players. The filter (opens on All) and a search that looks in every position; a value map per position (players you can pick with 20+ points to GW38; step 3d's replacement as a ring;
   lime lines to the 4 best values, dashed to the 2 highest totals; an SVG image under tappable HTML dots, background dots hidden from screen readers); the list (step 5's numbers unchanged, a test for every sort;
   "so far · vs model" from step 11a's row; last gameweek from step 2's saved results; 6 heat cells; the value); a sentence from a fixed rule (top 10 values); sort by value by default (All opens on To GW38: review, 4 Dec 2026); 20 rows, then "Show 20 more".
   Today's table and its tests are deleted. Taps checked in Chromium at 390 px. Dashboard only, not on the hourly jobs' path. Eighteen changes to accept (step file).
   11f (built 4 Dec 2026): Plan. A switch Your team · Model team (no team ID: Model team); the summary (the whole plan's gain, "ahead in N of 10 runs", the 10 runs as bars; files before 11a: step 5.2's ten tiles; a hold names the margin);
   squad lanes (one row per place, today's player as its label; the played gameweek outlined, then this gameweek fixed and the next 5; a three-letter code per cell; arrivals lime, then Lime dim; a Free Hit squad returns the next week);
   the rows under them (Captain, Moves, Free, Hit, Chip: the plan's own numbers, a test). Your team's plan is Week's advice; the model team's comes from its newest saved file (6a.1, 6b and 11a files all draw).
   37.4 px a column at 390 px (Chromium; a test of the arithmetic). The points card stays at the bottom until 11g. `app/pitch.py`, the Model team card and the pitch tests are deleted. Dashboard only, not on the hourly jobs' path. Fourteen changes to accept (step file).
   11.1a (built 5 Dec 2026): season points by part (`src.fpl.record.parts`). FPL's own breakdown (`explain`) per player and gameweek, in eight parts: playing, goals, assists, clean sheets, saves, defending, bonus, points lost; an unknown item goes to `other` and the check names it.
   `total` is FPL's `total_points`; the parts add up to it in every row. `as_of` from step 2's results table. The season check reads the next gameweek's deadline copy (step 11a's rule). Nothing is saved.
   Real data: 8,588 rows, GW1 to GW13, 0 rows that differ, 677 of 677 seasons equal FPL's total, 0.5 s. Not on the hourly jobs' path. Eight changes to accept (`docs/how-it-works.md`).
   11.1b (built 5 Dec 2026): the electric look, the tab bar and the Advanced tab. New values for the same names in `app/style.py`, three new names (`SURFACE_HERO`, `VIOLET`, `VIOLET_FILL`) and `INK_GLOW`; the look test reads "The look: electric", with the bad-text rule (four bad texts on Surface 2 turned white).
   The header (`app/nav.py`): FPL·ORBIT or a back link, "Data 16 h", the pill with the time left (step 11d's deadline helper; its label in the reader's zone). Five tab links at the bottom, shown with the header and the Advanced index in one small component with a tap handler (no reload; plain links without it); one CSS rule fixes the bar; it is drawn last, also after a screen fails.
   `?section=advanced` (`&screen=`, `&player=`): the index, a not-built or unknown screen gives one line. Dashboard only, not on the hourly jobs' path. Thirteen changes to accept (`docs/how-it-works.md`).
   11.1c (built 5 Dec 2026): Record lean (`app/record_lean.py`: numbers and words; `app/record_render.py`: HTML). The test as a ring (SVG image): the bar's own result per gameweek, a gameweek with no file fails,
   the live gameweek provisional at 55% (the bar's rules on step 4.5's numbers). Then rows, one open at a time (session state), How far off first: six drawn rows and five kept (this gameweek so far, Luck, Model team, Model comparison, Price forecast).
   Status words by lean decision 7; error rows in Slate; R4's five back-test lines, each with a test. Advanced: Spot check (nothing stored) and Back-test by season (R4's line on top).
   Same-numbers tests on hand-made tables (commit 1: old and new side by side), then the Track record tab, the points card on Plan and the design's appendix parts were deleted.
   Screenshots at 390 px, 2×, next to pictures 07 to 12 and 23. Dashboard only, not on the hourly jobs' path. Seven changes to accept (`docs/how-it-works.md`).
   11.1d (built 5 Dec 2026): Week lean (`app/week_lean.py`: numbers and words; `app/week_lean_render.py`: HTML). The pill (a tap opens step 11d's last week card), the call as a ring (SVG image: N of 10, the gain; lime when it passes),
   a card per move or chip, WHAT'S BEHIND IT (Transfers, Captain, Flags: lean decision 7's words, Check at 3 of 10 or fewer, E49), YOUR TEAM in three views (R4's line on Season), the Advanced row with R18's two lines, three fold-outs, small print.
   Advanced › The call: 10 runs: the runs as bars, WHY IT PASSED from `config/optimizer.json` with R18's two lines, the split (the swaps and "the armband, and the rest" add up to the gain), the captain's tiles.
   Same-numbers tests on hand-made tables (commit 1: old and new side by side), then step 11d's cards and CSS were deleted; `app/week_view.py` keeps the numbers. Screenshots at 390 px, 2×, next to pictures 01, 02, 03 and 14, a hold and a live gameweek.
   Dashboard only, not on the hourly jobs' path. Eight changes to accept (`docs/how-it-works.md`).
   11.1e (built 5 Dec 2026): Player lean (`app/player_lean.py`: numbers and words; `app/player_lean_render.py`: HTML). A search (any position) and chips (the players opened this session, at most 8, the newest first; a tap swaps in place),
   the player card (expected next match, floor and ceiling, the flag chip, step 11c's tags and the confidence line), NEXT 6 as heat cells, POINTS VS PREDICTION (step 11a's expected so far on 0–15, hauls over 15 at the top, R4's line under it), Minutes and Form (lean decision 7's words), the Advanced row.
   Advanced: 20 matches like this one (step 11c's dots and range, `SAME`; this season's hauls), How the points build up (step 5's parts next to step 11.1a's season figure per part, IN ONE LINE, FIXTURE AND FORM), Minutes (step 3b's chances, step 3d's points per bucket, this season's minutes from step 11.1a's read).
   Same-numbers tests on hand-made tables (commit 1: old and new side by side), then step 11c's tiles, His season, Week by week, its three cards and "Top at his position" (lean decision 4) were deleted. Screenshots at 390 px, 2×, next to pictures 04, 15, 16 and 17, a keeper with a flag and a hidden player.
   Dashboard only, not on the hourly jobs' path. Eight changes to accept (`docs/how-it-works.md`).
   11.1f (built 5 Dec 2026): Players lean (`app/players_lean.py`: numbers and words; `app/players_lean_render.py`: HTML). The filter (opens on MID, no "All"), step 11e's value map with decision 5's lime lines, the search (any position),
   BEST VALUE (the position's 4 best values, 2 by 2, the sort's number), the sort (Next 6 = the sum of the 6 heat cells, Pts per extra £m, To GW38, Owned, Price change), the lighter list (20 rows, "Show 20 more", step 5.1's switch, step 1.9's tags), the Advanced row.
   Lean decision 5 in `app/players_view.py`: prices compared in tenths, £0.5m or more above the replacement; under it the number is muted, ranks last and says "less than £0.5m above" (F49). A replacement with no player is "the replacement" (F54).
   Advanced: Points per extra £m (top 6, 3 premiums, the sum for the first row), Hot and cold (your 15, this week's buys and sells, the best values; 600+ minutes league; Record's club sentence; R4's line; "no matches yet": F53),
   Price tonight (FPL's figures, the gauge, the night in the reader's zone, R16's amber note at 3 hours; step 1.9's score moved from Record's row, with its "Each night" fold-out). With no team ID: one line.
   Same-numbers tests on hand-made tables (commit 1: old and new side by side), then `app/players_render.py`, the "All" filter, the list's "so far" line, its 6 cells, its sentence and Record's "Price forecast" row were deleted.
   Screenshots at 390 px, 2×, next to pictures 05, 18, 19 and 20, the value sort, Hot and cold with no team ID and the Advanced index. Dashboard only, not on the hourly jobs' path. Eight changes to accept (`docs/how-it-works.md`).
   11.1g (built 5 Dec 2026; done 6 Dec 2026: Plan opens on Your team, Squad lanes works on a phone): Plan lean (`app/plan_lean.py`: numbers and words; `app/plan_lean_render.py`: HTML). The switch (Forecast decision 1), THE NEXT 6 WEEKS as a ring (Week's SVG image: N of 10 for the whole plan, the gain, "6 moves. No hits."), one row per gameweek
   ("5 free" or "first squad", the moves as step 11f's codes, the chip pill, "−4", the captain's code; the fixed week a Violet box), the fixed line, the Advanced row with R18's two lines (your team), the small print (step 11f's words).
   Advanced › Squad lanes: the switch, four tiles, the whole plan's 10 runs as a fold-out, the lanes card (one bar per player per stay from `plan_view.holders`: this week's arrival bright, a planned arrival Lime dim, today's player Surface 2, a fade where he goes out; a Violet line in each week he is captain),
   the left column (GW13 proj · pts: step 4.5.1's file and rule), the weeks in their own sideways box (86 px a week, 3 in view at 390 px, snap; sticky names), the free moves (dots), the key, the lines (a Free Hit's or Wildcard's moves named), the chip lines, R18's two lines.
   Same-numbers tests on hand-made plans (commit 1: old and new side by side), then `app/plan_render.py`, step 11f's summary card, lanes grid and rows were deleted. `docs/design.md`'s appendix is gone (its words: "Words kept from Version 1").
   Screenshots at 390 px, 2×, next to pictures 06, 21 and 22, the model team's real GW14 file and a Free Hit that returns; the swipe checked in Chromium. Dashboard only, not on the hourly jobs' path. Eight changes to accept (`docs/how-it-works.md`).
   4.6 (built 6 Dec 2026): the record, automatic and fair. `config/bar.json` holds the captain total as `total_rules` (written as the step file gives it; its meaning is the rule of 30 Nov 2026); the code works it out:
   PASS needs 4 passed weeks and the total, a total is open while gameweeks are left, a gameweek with no file counts our captain 0 and FPL's from `ep_next`. Record: one line under the ring; the step 4 check: one line and the verdict (real data: ours 16, FPL's 20, OPEN).
   Each model team's bank after its newest file on Record's Model team row and in the step 4 check (not the step 3d check: change 1). Step 1.8 keeps FPL's `automatic_subs` (`player_out`, `player_in` only);
   Week's last week counts them (else FPL's rule, `model_team.auto_subs`) and the vice-captain's rule (`model_team.final_team`); step 4.5.1's forecast follows the same 11. A live gameweek is unchanged.
   Fake FPL answers and the fake team ID only. Screenshots at 390 px, 2×. Not on the hourly jobs' path. Eleven changes to accept (`docs/how-it-works.md`).
   6a.2 (built 6 Dec 2026): a model team for each challenger (`model-<variant>`), decided in the save job on its variant's own projections, from main's model team's state at its start; scored like main's and compared with main's model team on Record's open Model team row and in the step 4 check.
   With only main active the save job writes the same files and lines, byte for byte (a test against the old code's files). Hand-made challengers only; `config/variants.json` unchanged. Dry run: 35 s (real config), 55 s with 1 hand-made challenger, 99 s with 3 (limit 120 s; opt-in `DRY_RUN_CHALLENGERS`).
   On the hourly jobs' path: the dry run is its main test; no workflow change, so no real run by hand. Nine changes to accept (`docs/how-it-works.md`).
   4.4 (built 6 Dec 2026): our own stats (`src/fpl/stats/`, sphere 3; nothing saved). Five tables per season, for this season and the 4 past seasons, through step 2's and step 2b's tables with `as_of`: `match_stats` (deserved points), `club_defence_factor`, `player_trends`, `with_without`, `early_subs`.
   Deserved points: real points without bonus, with goals, assists, clean sheets and goals conceded replaced by xG, xA × assists per xA and xG conceded; FPL's scoring settings from a deadline copy, not step 3d's code. A double gameweek stays one row (step 2's tables); the stats that need one match leave it out.
   The club defence factor's weights: half-life 8 club matches, k 16, chosen in a grid on 2025/26, tested on 2026/27 (`src/fpl/stats/defence_weights.json`, `python -m src.fpl.stats.tune`). 2022/23 to 2024/25 have no CBIT: no factor, the check says so.
   Real data: all checks OK in 15.2 s; deserved points predict the next match better in all 5 seasons (typical error 2.436 against 2.486); real goals 0.2% to 11.8% under xG, within 3 standard errors; look-ahead 0 of 505,541 values differ. Not on the hourly jobs' path. Twelve changes to accept (`docs/how-it-works.md`).
   4.3 (built 7 Dec 2026): what explains the misses (`src/fpl/record/drivers.py`, sphere 3; nothing saved). One ranked list: 24 rows (19 ideas, 5 with two ends), each group's rule at its deadline (step 4.4's stats with `as_of`, step 3a's goal scale for deserved points; past set-piece orders marked with hindsight).
   The step file's test rules, unchanged: luck under 1% (SE clustered by player and season), the same sign in 3 past seasons, this season not the opposite. Two cannot work as written (the record has no 2022/23 rows; C2 and B3 never reach 3 seasons): kept, said in the pull request.
   Real data: all checks OK in 157 s (limit 300 s). Worth a challenger: B4 penalty taker, D1 bonus, K5 backup keepers. Clubs: Man Utd −13.70 a match, xG gap −0.55. No gameweek lost so far. Look-ahead: 0 of 27,996 rows differ.
   Advanced › What explains the misses (under Record; built in the background, about 3 minutes). Not on the hourly jobs' path. Twelve changes to accept (`docs/how-it-works.md`).
   Order: `docs/plan.md` (30 Nov 2026), build steps and risks in one list. Next (finished version first): 5.1 Players tab ✅ → 1.9 price changes ✅ built (FPL's forecast; before 1.8, decided 1 Dec 2026) → 3e.1 one model clock per save ✅ built (before 1.8, decided 1 Dec 2026: GW13's compare replayed xpts but not the ranges) → 1.8 your team (read live) ✅ built → 4.5 this gameweek so far (a provisional score, read live; before 6a, decided 2 Dec 2026) ✅ built → 6a best 11, captain, one move ✅ built → 6a.1 model team (the model plays FPL; its own tab, the same pitch; decided 2 Dec 2026) ✅ built → 6b transfer plan over the horizon (saving, several moves, hits) ✅ built → 5.2 the neon space look (dashboard only; decided 3 Dec 2026) ✅ built → 6b.1 chips (split from 6b on 3 Dec 2026; before the GW19 deadline, 1 Jan 2027) ✅ built (next to it 4.5.1, the projection under the points, dashboard only: ✅ built) → 11a to 11g the Forecast design (planned 4 Dec 2026; one Code session each: new data, look and sections, Player, Week, Players, Plan, Record; 11a ✅ built 4 Dec 2026; 11b ✅ built 4 Dec 2026; 11c ✅ built 4 Dec 2026; 11d ✅ built 4 Dec 2026; 11e ✅ built 4 Dec 2026; 11f ✅ built 4 Dec 2026; 11g replaced by 11.1c, 5 Dec 2026) → 11.1a to 11.1g lean electric (planned 5 Dec 2026; one Code session each: season points by part, look and tab bar and Advanced tab, Record lean, Week lean, Player lean, Players lean, Plan lean; none on the hourly jobs' path; 11.1a ✅ built 5 Dec 2026; 11.1b ✅ built 5 Dec 2026; 11.1c ✅ built 5 Dec 2026; 11.1d ✅ built 5 Dec 2026; 11.1e ✅ built 5 Dec 2026; 11.1f ✅ built 5 Dec 2026; 11.1g ✅ built 5 Dec 2026, done 6 Dec 2026) → 6c not built (6 Dec 2026) → 4.6 the record, automatic and fair (the bar's captain rule, each trader's bank, automatic substitutions; ✅ built 6 Dec 2026) → 6a.2 a model team per challenger (✅ built 6 Dec 2026) → 4.4 our own stats (✅ built 6 Dec 2026) → 4.3 what explains the misses (✅ built 7 Dec 2026; before the bar's verdict, early January 2027) → challengers, from 7 Dec 2026: C1 `pen-taker` (`docs/steps/step-c1-penalty-takers.md`) → C2 `bonus-returns` (`docs/steps/step-c2-bonus-returns.md`); the third slot open.
6. Later: optimizer (design rules in `docs/steps/step-6-optimizer.md`), ML minutes model, Polymarket blend, team news and predicted line-ups (step 12), the other tabs in `docs/design.md`.
