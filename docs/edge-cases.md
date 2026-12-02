# Edge cases: the register

**Result:** one list of unusual cases, what the model does in each, and how we test it. Started 29 Nov 2026.

## How to use this file
- Add each new unusual case here. It can come from the chat, a review, the watch list or the Track record's biggest misses.
- Each case goes into one of six groups. Every event in football or FPL reaches the model through one of them.
- A Code session that builds a step reads the cases of its group. It adds a test where the test is cheap, and it updates the status.
- When a case happens in real life, write the date and the result in its row.

**Status:**
- ✅ handled, and tested on real or past data
- 🟡 handled in the code, but not tested on real data yet
- 🔴 known gap: the model does not handle it
- ⏳ belongs to a later step

```mermaid
flowchart LR
    E[Real-world event] --> A[A Who plays]
    E --> B[B What he does on the pitch]
    E --> C[C Team strength]
    E --> D[D Fixtures]
    E --> R[E FPL rules]
    E --> F[F Data]
    A --> P[Projected points]
    B --> P
    C --> P
    D --> P
    R --> P
    F --> P
```

## A. Who plays (minutes: steps 3b and 3b.1)

| # | Case | What the model does now | Status | Test |
|---|---|---|---|---|
| A1 | New signing injured from his first day, and FPL flags him | 0% until the return date in the news. The flagged matches are an absence, not his role. After the date, he starts from his price band and position, with the long-absence effect: often a return from the bench. | 🟡 | January window, and GW1 of 2027/28: his first 3 matches against the model. |
| A2 | New signing injured, and FPL does not flag him | His 0-minute matches count as his role. He looks like a reserve until he plays. Correct if the manager does not pick him; wrong for a hidden injury. | 🔴 | When it happens: the Track record's biggest misses. |
| A3 | Return date slips: the news still says "Expected back 20 Dec" after 20 Dec | The cap stops at the date, so his chance goes up although he is still out. FPL usually updates the news. | 🟡 | Watch list: return dates after GW20. First real case: Saka (20 Dec 2026). |
| A4 | Long injury with no return date ("Unknown return date") | 0% in every gameweek until FPL changes the flag. | 🟡 | The first long injury of the season. |
| A5 | Suspension (red card, or 5 or 10 yellow cards) | FPL's news gives "Suspended until" a date: 0% until then. | 🟡 | First real case: Thiago, suspended until 5 Dec 2026 (GW13 at 0%, GW14 at 84%). |
| A6 | Player one yellow card from a ban | Not in the model. A ban can follow, and some managers rest such players. | 🔴 | Only if the Track record shows a pattern. |
| A7 | Player leaves the league (sold abroad, or on loan; FPL status "u") | 0% in every gameweek. Step 5.1 (30 Nov 2026): the dashboard hides him, as the FPL app does; a switch shows him, greyed, with FPL's news. The value column's replacement and the spot check leave him out. The model and the Track record keep him. | 🟡 | January window. Step 5.1: on 30 Nov 2026 the 106 players with status "u" are exactly FPL's 106 that cannot be selected; tests with fake data. |
| A22 | A loan ends early: his status goes from "u" back to available | The model kept his history, so FPL's flag sets his chance again. Step 5.1: the dashboard shows him again from the next player list. | 🟡 | Tested with fake data (step 5.1). The first early loan return (watch list: "Players FPL hides"). |
| A8 | Player moves to another Premier League club mid-season | His history carries over (same player code). His role and his share of team xG come from the old club at first. Step 3b.2 (absence part): a 0-minute run at the new club is his role, not an injury, unless FPL flags him. The regular-starter test counts only matches at his current club. | 🟡 | Past seasons: movers' first 10 matches, error 0.1316 (step 3b.1: 0.1331). January window: movers' first 4 gameweeks against the model. The rates part is still open. |
| A18 | Backup keeper who was a regular starter at a former club | Found 30 Nov 2026: Arrizabalaga (31 starts for Bournemouth in 2024/25, then 46 matches on Arsenal's bench) got 75% to play; Arsenal's keepers added up to 161%. The absence rule took his Arsenal bench runs as injuries. Step 3b.2: the same-club rule and one keeper per match. | ✅ | 30 Nov 2026: Arrizabalaga 75% → 11% (GW13), Arsenal's keepers 166% → 101.5%. The target was below 10%: Raya's own chance is 86%, so 15% is left for the backups. |
| A19 | A new keeper signing becomes the No. 1 | Step 3b.2: the old No. 1 has the higher own chance, so he keeps it. The new keeper shares only the rest. Past seasons: new keepers' error is 11% higher with the rule (next gameweek). | 🔴 | The January window, and GW1 of 2027/28. A variant: "all keepers scaled together" (better on average in past seasons). |
| A9 | New manager at a club | Roles change. The model follows in a few matches (recent form). | 🔴 | Track record, after each change. |
| A10 | Double gameweek | Step 3d gives one row per match, each with step 3b's chances. More rotation in the second match is not in the model. Step 4 scores one row per player with the summed points: no minute buckets (step 2 sums the minutes), and no minutes part in the luck split. Miss reasons (step 4.1): 0 minutes in both matches is "minutes"; else goals, assists, clean sheets and bonus can win, and the parts that cannot be summed over two matches (appearance, saves, goals conceded, defensive) are "other". Step 5: one cell with the summed points and both opponents; the panel sums both matches ("points if so" for each match together) and says "Double gameweek". Step 3d.1: each match has its own range; the gameweek's sum has none yet (step 6 simulates sums). | 🟡 | Tested with fake data and a hand example (step 3d), and fake files (step 4) and a fake world (step 5). Watch list: the first double gameweek. |
| A11 | Blank gameweek | No match: no row, 0 points (step 3d). Step 5: a grey cell "no match"; the panel says "no match in this gameweek". | 🟡 | Tested with fake data (steps 3d and 5). Watch list: the first blank gameweek. |
| A12 | Winter tournament (players away for weeks) | While away: it depends on FPL's flag. After the return: a regular starter's 0-minute run is an absence, so it does not count as his role. | 🟡 | Asian Cup: the AFC's schedule (Oct 2026) says 7 Jan to 5 Feb 2027; one source says it moved, so check in December. AFCON 2027 is 19 Jun to 17 Jul 2027: no clash with the league. |
| A13 | Early red card | The match counts as 1–59 minutes. It is not a role change. The ban is case A5. | 🟡 | The first red card after 29 Nov 2026. |
| A14 | Youth player gets a sudden run of starts | No history: a low start from his price band. Recent form takes over after 1 or 2 matches. | 🟡 | Track record. |
| A16 | Cup or European match in midweek before a league match | Not in the model. Cup starters often rest at the weekend; regulars can rest in the cup instead. | ⏳ 9 | Step 9: cup line-ups against the next league line-up. |
| A17 | International break (travel, injuries on duty) | Injuries reach the model through FPL's flags. Travel and fatigue are not in the model. | 🔴 | Track record: the first gameweek after each break. |
| A20 | A player is injured with no return date ("Unknown return date") | Step 3d.1: every gameweek's row is "low, absence", with 0 points and a range of 0–0. We know he is out now, not when he plays again. | 🟡 | Tested with a rule test (step 3d.1). The first long injury: when does he return, against his rows? |
| A21 | First-choice set-piece taker is injured | FPL may not change the order at once, so order 1 can be a player who is out. Step 1.6 saves the order and the flag in the same daily row. The model does not use the order yet. | ⏳ 4.3 | Step 4.3 decides how to use the second choice. |
| A15 | Goalkeeper change after an injury to the first-choice keeper | Step 3b.2: the keepers share one place. The flagged keeper stays first (his own chance before the flag) and keeps his capped chance; the backups share the rest. Recent form takes over after 1 or 2 matches. The injured keeper is case A1 or A4. | 🟡 | Tested with fake data. The first keeper change (watch list). |

## B. What he does on the pitch (rates: step 3c)

| # | Case | What the model does now | Status | Test |
|---|---|---|---|---|
| B1 | New penalty taker | FPL's xG includes penalties. His share goes up only as he takes them. Step 1.6 (30 Nov 2026) saves FPL's order of takers each day, so the change shows on the day it happens. The model does not use the order yet. | 🔴 | Step 4.3: do penalty takers explain the misses? Then a penalty-taker variant. Watch list: the first taker change. |
| B2 | Player back from injury | Rates do not change. Tested in step 3c: returning players match their own rates (0.96 to 1.10). | ✅ | Done (step 3c, 29 Nov 2026). |
| B3 | Player gets a new role (a full-back moved to the wing) | Rates follow his matches, but slowly: a match counts half after 20 newer matches. | 🔴 | Track record. |
| B4 | FPL changes a player's position between seasons | The position average and the defensive-points threshold change with it. | ⏳ 1.4 | Summer 2027: step 1.4 must use the new season's position. |
| B5 | Expensive new signing | Rates start from the position's average times his price band's factor. Better on past seasons; this season's xG error was a little worse (132 players). | 🟡 | January window, and GW1 of 2027/28. |
| B7 | Fringe player who is strong in cup matches | Rates use league matches only. With few league minutes, he gets close to the position average. When the starter is injured, he can be better than the model knows. | ⏳ 9 | Step 9: do cup rates (opponent-adjusted, with weaker teammates in mind) lower the error of his later league rates? |
| B6 | Finishing streak (goals far above xG) | Ignored: the finishing factor is 1.0. Only 1% of a first-half gap repeats. | ✅ | Re-test after each season (watch list). |

## C. Team strength (step 3a)

| # | Case | What the model does now | Status | Test |
|---|---|---|---|---|
| C1 | Promoted club | Starts at the relegated clubs' average. | ✅ | Done (step 3a.1). |
| C2 | Manager sacked, or a new-manager effect | Ratings follow xG with a 120-day half-life: slow. | 🔴 | Track record, after each change. |
| C3 | A team's star is out for a long time | Not in the model: team ratings do not know who plays. | 🔴 | Later step: team strength from the expected line-up. |
| C4 | Points deduction for a club | No effect on matches or on FPL points. Nothing to do. | ✅ | — |
| C6 | Club with many European or cup matches | Fixture load is not in the team ratings or the minutes. | ⏳ 9 | Step 9. |
| C5 | More clean sheets this season than the model expects (29% against 25%) | Within chance. | 🟡 | Watch list: re-test after GW20 and GW38. |

## D. Fixtures

| # | Case | What the model does now | Status | Test |
|---|---|---|---|---|
| D1 | Postponed match (weather, a cup match) | It moves to another gameweek: a blank, then a double. The daily fixture file records the change. A match with no new date has no gameweek: step 3d gives it no projection until FPL gives it one. The check shows an INFO line. | 🟡 | Tested with fake data (step 3d). Watch list: double and blank gameweeks. |
| D2 | A match moves after a deadline | The frozen copy has the old schedule. Step 4 scores against the real schedule: a player-gameweek counts only if its projected matches are the matches he really played then. Otherwise it is left out, and the check counts it (INFO). Step 4.2's measures use the same rows, so they leave it out too. | 🟡 | Tested with fake files (step 4, 29 Nov 2026). Watch list: the first postponed match after a saved file. |
| D3 | Match abandoned (replayed, or the result stands) | FPL's handling is not known to us. | 🔴 | When it happens: read FPL's rule, then add the case. |
| D4 | League Cup final weekend | The two finalists have a blank gameweek: no row, 0 points (step 3d). | 🟡 | Watch list: blank gameweeks. |
| D5 | A double or blank gameweek at the next deadline: the saved file | Step 3d gives one row per match. From step 5c, every test run checks the saved file: one row per match of the player's club in FPL's fixtures. | 🟡 | Test with a double and a blank. Scratch dry run with a GW15 match moved into GW14: 58 players with 2 rows, contract OK (30 Nov 2026). Watch list: the first real double gameweek. |
| D6 | A match is postponed during a live gameweek (step 4.5) | The provisional card compares FPL's live list with step 2's list as of the deadline and says "1 match postponed". Its players have no match now: left out of the error, 0 in your team. A double-gameweek club that lost one match is left out by D2's rule (one match where the file projected two). | 🟡 | Tests: `test_a_postponed_match_is_named_and_its_players_left_out`, `test_progress_counts_matches_and_names_the_postponed_one`. Watch list: the first postponed match. |
| D7 | A match is on, or not started, during a live gameweek (step 4.5) | Its players are left out of the provisional score, never counted as 0. A double gameweek counts when both matches have finished. Your team's points so far still include FPL's live points of a match that is on. | 🟡 | Tests (hand-made answers): not started, still on, a double half played. |

## E. FPL rules

| # | Case | What the model does now | Status | Test |
|---|---|---|---|---|
| E1 | FPL changes the scoring rules between seasons (as with defensive points in 2025/26) | Step 3d holds the rules in `scoring.py`, from FPL's own settings (29 Nov 2026). The full FPL data in the deadline copy holds FPL's settings (`game_config.scoring`). The step 3d check compares them, and also compares the rules with FPL's real points in every saved match. | 🟡 | Real points: all 113,888 matches agree (29 Nov 2026). FPL's settings: the first deadline copy (GW13). Each summer before GW1: the same check line. |
| E2 | Defensive points | 10+ CBIT for defenders, 12+ CBIRT for midfielders and forwards, keepers none. | ✅ | Every match this season matched the rule (29 Nov 2026). |
| E3 | Bonus points (ties, changes to the bonus system) | Bonus per 90 minutes from history. | 🟡 | Track record. |
| E4 | Auto-subs, captain, vice-captain, chips | Not in version 1. | ⏳ 6 | Optimizer step. |
| E5 | Price changes | Saved every day. From step 1.9 (1 Dec 2026): FPL's own forecast every hour, scored against the real changes. | 🟡 | The value metric uses the price at the deadline. Step 1.9's score (Track record). |
| E6 | A substitute (or a player taken off early) sees 2+ goals conceded | FPL deducts 1 point per 2 goals conceded while on the pitch, at any minutes. Step 3d counts it in every playing bucket. The plan said 60+ minutes only: FPL's real points showed it is wrong. | ✅ | Step 3d's scoring test: all 113,888 saved matches (29 Nov 2026). |
| E7 | Penalties saved and missed, own goals | Not projected. In past seasons they are −0.002 points per player-match (0.2% of matches). | 🔴 | Only if the Track record shows a pattern. Later: a penalty-taker input (B1). |
| E8 | FPL counts more assists than xA predicts (1.36 to 1.42 per xA, 2023/24 to 2026/27): rebounds, deflections, won penalties | Step 3d scales team goals by FPL assists per goal. Step 4's luck table compares assists with xA × the season's ratio, not with raw xA. | ✅ | Step 4 (29 Nov 2026): the ratio per season. |
| E9 | UK midnight, FPL's price change time, is 00:00 UTC in winter and 23:00 UTC in summer | Step 1.9: `load.next_price_change` uses the UK time zone. The marks and the score use it. FPL's `price_change_deadlines` were 00:00 UTC on 30 Nov 2026. | 🟡 | Tests: winter, summer, both clock-change nights, a summer night in the score. Watch list: FPL's summer time after 28 Mar 2027. |
| E10 | A locked player (`price_change_locked_until`) cannot change before that time | Step 1.9: locked until after tonight's midnight = "locked" on the page and no forecast change in the score. A lock that ends before midnight does not count. | 🟡 | Tests (step 1.9). 18 players locked on 30 Nov 2026. |
| E11 | FPL's forecast is calibrating (`price_change_calibrating` true) | Step 1.9: no mark on the page, no forecast change in the score. The sort still uses FPL's number. | 🟡 | Tests (step 1.9). None calibrating on 30 Nov 2026. |
| E12 | Your team started after GW1 | Step 1.8: its first gameweek (the first row of FPL's history) is the start. Free transfers: 1 after it. First-squad buy prices: the price in that gameweek. | 🟡 | Tests: a team from GW3 and one from GW7 (hand-made answers). |
| E13 | A Free Hit at the last deadline | Step 1.8: the page shows the squad, bank and buy prices from the gameweek before, and says so: that squad comes back. Free Hit transfers never count for a buy price, also a player sold and bought back in it. | 🟡 | Test: a Free Hit in GW12 with a player bought back at a higher price. Watch list: your team against the FPL app. |
| E14 | FPL gives everyone extra free transfers once (GW16 of 2025/26: up to 5, for AFCON) | Step 1.8's rule cannot know it. A gameweek where FPL's transfer cost differs from the rule's is listed, and the page says "Check the free transfers in the FPL app". It shows only when you made more transfers than the rule allowed. | 🟡 | Test: 4 transfers with 2 free by the rule and no cost from FPL. Watch FPL's news for a top-up (the Asian Cup, January 2027). |
| E15 | Free transfers after a Wildcard or Free Hit | Step 1.8: kept, with no new one (the Premier League's example: four saved, Free Hit in GW29, four for GW30). | 🟡 | Tests. Watch list: your team against the FPL app after your next Wildcard or Free Hit. |
| E16 | A first-squad player's price changed between your first deadline and his first match | Step 1.8 takes his price in the match (FPL's element-summary). With no match in your first gameweek: the newest earlier match, else the first later one. | 🟡 | Tests: a blank first gameweek, and only later matches. Watch list: the selling prices against the FPL app. |
| E17 | A player in your squad whom FPL now hides (status `u`) | Step 1.8: he stays in the squad, greyed, with "Hidden by FPL. Still in your squad." and FPL's news. | 🟡 | Test with a hidden player in the fake squad. |
| E18 | The start of a season: your team has no gameweek yet | Step 1.8: "Your team has no gameweek yet. It shows here after its first deadline." No free transfers; every chip left. | 🟡 | Test with an empty history. GW1 of 2027/28. |
| E19 | A match finished but not locked by FPL (`finished_provisional` true, `finished` false; step 4.5) | Its players count in the provisional score. The card says "Provisional. Bonus points can still change." The official score waits for the results file, saved after FPL's check. | 🟡 | Test: the final provisional score equals the official one on the same data (GW3 and GW4 of step 4's fake world). Watch list: GW14, provisional against official. |
| E20 | A player came on for 1 minute (step 4.5) | His match has finished, so he counts, with his real points. | 🟡 | Test: player 301 in `tests/live/fake_live.py`. |
| E21 | Chips and the captain during a live gameweek (step 4.5) | Your points so far: captain ×2, Triple Captain ×3, Bench Boost adds the bench; else the bench is not added. A captain with 0 minutes keeps ×2 until the end: FPL moves it to the vice-captain only then, as with automatic substitutions. After a Free Hit at the live deadline, the line counts the Free Hit squad. | 🟡 | Tests: captain, another captain, Triple Captain, Bench Boost, Free Hit (page test). Watch list: your points against the FPL app during GW14. |

## F. Data

| # | Case | What the model does now | Status | Test |
|---|---|---|---|---|
| F1 | FPL's site is down near a deadline | A safety copy up to 24 h before each deadline. The dashboard warns while the copy is missing in the last 24 h (30 Nov 2026). | 🟡 | Watch list: the first deadline copy (GW13, 1 Dec 2026). The warning: tested with fake files (`tests/app/test_app_freshness.py`). |
| F2 | GitHub skips timed runs | Four tries per hour and the 24 h safety copy. The dashboard warns (30 Nov 2026, risk R12): the daily file is older than 30 h; a deadline file is missing in the last 24 h, or not refreshed in the last 2 h; a deadline passed with no projection file. | ✅ | Seen and fixed (step 1.3). The warnings: tested with old and fresh fake files. Watch list: the stale-data warning. |
| F3 | FPL corrects stats after a gameweek is "checked" | We save each gameweek once. A later correction is not in our file. | 🔴 | Compare a saved gameweek with FPL's live data now and then. |
| F4 | New season: player and club IDs restart | Step 1.4, before 1 Jul 2027. | ⏳ 1.4 | Step 1.4's check. |
| F5 | A club's name changes | The step 3a check reports PROBLEM. | 🟡 | Summer 2027. |
| F6 | Missing xG in some matches | Left out, not read as 0 (2022/23 before GW16). | ✅ | Done (step 3a.1). |
| F8 | A new package version changes behaviour (the jobs install fresh on each run) | pandas is capped below 4. pandas 3.1 with pyarrow broke one comparison in step 3c's calibration on an empty group; fixed 30 Nov 2026. | ✅ | GitHub's test run installs the newest allowed versions on each push. |
| F7 | Duplicate or wrong rows in past data | Removed in step 2b (10 duplicates, 322 assistant-manager rows). | ✅ | Done (step 2b). |
| F8 | The past-season source saved FPL's projection (xP) after each gameweek | Its number for a gameweek knows that gameweek's result. The step 3d back-test uses the number saved for the previous gameweek instead. The source also saved 0 for every player in gameweeks it missed (2025/26: 27 of 38): those are ignored. | ✅ | Step 3d check: INFO line with the evidence (29 Nov 2026). |
| F9 | A saved projection file with no proof of a save before its deadline (no meta file, or a later save time) | Step 4 leaves the file out of the live record. The check shows PROBLEM. | 🟡 | Tested with fake files (step 4). |
| F10 | A projected player has no result row (he left the game), or a player with minutes has no projection (a new player, a match added after the deadline) | Step 4 leaves the row out and counts it (INFO). | 🟡 | Tested with fake files (step 4). |
| F11 | The dashboard opens while new data arrives, or right after the app wakes up | Step 5 makes the slow tables once per state of the data, in the background. Meanwhile it shows the older tables and "Updating …". With no older tables: projections wait about 15 seconds; the back-test shows "loading". | 🟡 | Tested with slow fake work (step 5). Watch list: the dashboard on the web. |
| F13 | A saved projection file from before step 3d.1 has no range and label columns | It stays as it is (frozen). The step 3d check accepts it and names it in an INFO line. Step 4 reads the columns it has. Step 4.2 leaves its rows out of the range measure only, and the check counts them in the line "Ranges (live)". | 🟡 | Tested with a table without the columns (step 3d.1), and with a fake GW2 file without them (step 4.2, 30 Nov 2026). The first GW13 safety copy (30 Nov 2026) is such a file if it is saved before the merge. |
| F14 | FPL lists two first-choice takers (order 1) for one kind at one club, or a club with none | Step 1.6: two is INFO in the step 1 check (review, 30 Nov 2026: past seasons had it for corners at 2 clubs in 2023/24 and direct free kicks at 2 clubs in 2024/25). None is INFO: FPL may not set one. | 🟡 | Tested with fake files (step 1.6). Live data on 30 Nov 2026: each of the 20 clubs has exactly one for each kind. |
| F12 | A projection file of main is missing for a gameweek (the job did not run) | Step 5's form factor compares with the newest saved file at least 4 deadlines back, else the oldest older file. With none, it shows "–". The dashboard's banner names the gameweek for the rest of the season (30 Nov 2026). | 🟡 | Tested (step 5, and the warning tests). |
| F15 | The page shows old data as if it were new (a stopped job, a skipped refresh, a moved deadline) | The header shows the age of the newest save. The banner's four rules (`docs/how-it-works.md`). The deadline comes from the newest saved season file, so a move after the last save shows late. | 🟡 | Tested with fake files and a set clock (30 Nov 2026). Watch list: the stale-data warning in the GW13 window. |
| F16 | Our saved data differs from the FPL site (a parse or join fault that no check catches, risk R7) | The Track record's spot check: 3 random players with price, flag, next opponent and last points, from step 2's tables. A person compares them with the FPL site each week. | 🟡 | Watch list: "Spot check", each gameweek. |
| F17 | FPL renames or drops a field the model reads (risk R14) | The collector saves it empty. From step 5b: the step 1 check gives PROBLEM "is empty in every row", and a refresh with it is refused (the safety copy stays). | 🟡 | Tests with a renamed and with an emptied field (step 5b). Real copy of 1 Dec 2026 with the chance of playing emptied: PROBLEM. |
| F18 | The collector fails part-way in a deadline window (partial data) | From step 5b: the save job reads the collector run's steps and saves nothing when "Collect data" did not pass. A red data check alone does not stop it. | 🟡 | Tests with GitHub's answer; a run on GitHub with a fake failed step (30 Nov 2026). Watch list: the first real failure. |
| F19 | A refresh from bad or old data would overwrite a good safety copy | From step 5b: the refresh must pass the sanity rule (players fell 5% at most, 20 clubs, no empty field or `xpts`, data under 6 hours old), or the old file stays. A rise in players is saved, with a note. | 🟡 | Tests for each part; dry run with 21.5-hour-old data (30 Nov 2026). |
| F20 | A new run cancels a waiting save (GitHub keeps one waiting run per group) | From step 5b: `queue: max` on the shared group. Up to 100 runs wait in order. From step 1.7 the collector has its own group (`collect`), also with `queue: max`. | 🟡 | A test keeps the key in all four data jobs and the two group names. GitHub accepted it (run 46485631833). |
| F21 | A code change breaks the collector or the save job, also just before a deadline | From step 5c: every test run runs both jobs on a copy of the real data, inside the next deadline's window: first save, refresh, and no change to a frozen file after the deadline. A break fails the tests before the merge. Collector and workflow changes also get one real run by hand after the merge. | 🟡 | `tests/test_dry_run.py` (30 Nov 2026): real data, a raising engine, an empty table. Scratch: a dropped player is found. |
| F22 | The dry run replays an old FPL answer (the newest deadline copy can be days old) | Step 5c sets only FPL's gameweek flags for the clock. Prices, flags and results stay as saved: the dry run tests the jobs, not the data's age. | 🟡 | Flags at 5 clocks; the real data with the clock after GW13 (target GW14) and after GW38. |
| F23 | A bad last capture (a half answer from FPL, a renamed field) would replace a good earlier copy and freeze at the deadline | From step 1.7: every capture is kept in `captures/`. A refresh replaces the copy only when its capture passes step 5b's sanity rule against the copy. Else the copy stays, the run prints PROBLEM and the step 1 check is red until the deadline. | 🟡 | Tests: a field emptied, 20% of players gone, both, a club missing, no players. Scratch run on FPL's real answer with 20% removed (30 Nov 2026): kept out. Watch list: the first real failed capture. |
| F24 | Two jobs push at the same time (the collector no longer waits for the save job) | From step 1.7: every push goes through `.github/scripts/push.sh`: up to 3 tries, each a `git pull --rebase` and a push. After 3 lost races the step is red. The jobs write different files, so the rebase has no conflict. | 🟡 | A real race in local git repos: 1, 2 and 3 lost races. Watch list: the first real run by hand after the merge. |
| F25 | Two captures in the same minute (two runs back to back, or the dry run) | From step 1.7: the second gets the seconds in its name, a third in the same second `-2`. An old capture is never overwritten. Names then do not sort in time order: readers sort by `saved_at`. | 🟡 | Tested (three runs in one minute). |
| F26 | A reader takes a capture for a deadline copy | From step 1.7: captures sit one level deeper (`gwNN/captures/<time>/`). Every reader looks only at `gwNN/` itself. | ✅ | `tests/test_capture_readers.py`: a scan finds every file that opens `data/deadlines/`; each gives the same answer with newer, different captures. A loader that read them fails the test (tried, 30 Nov 2026). |
| F27 | A workflow file is not valid YAML (for example `run: x "data: y"` on one line) | GitHub refuses the whole file and runs nothing: no timer, no save. The only sign is a failed run named by the file path, with no jobs. | ✅ | Seen on step 1.7's first push (30 Nov 2026), all four data workflows. Fixed before the merge. `tests/test_workflows.py`: a rule with no extra package, and a full parse where PyYAML exists. |
| F28 | FPL does not answer for some minutes around a deadline ("The game is being updated") | The run fails and saves nothing. Step 1.9: that hour's price file stays missing, unless a later run in the same hour works. The step 1 check counts missing hours as INFO. Step 1.8: the Your team tab shows "FPL did not answer. Try again later."; a failed read is not kept, so the next page load tries again. The other tabs work. | 🟡 | Test: FPL down leaves the hour missing (step 1.9). Tests: FPL down on the picks just after a deadline, and on the history, in the whole page (step 1.8). |
| F29 | A new player mid-season | Step 1.9: his first hour file starts his price history. The score uses players in both files of a night. | 🟡 | Tests (step 1.9). |
| F30 | FPL renames or drops a price forecast field | Step 1.9: the hour file saves it empty; the step 1 check gives PROBLEM "is empty in every row" (the newest file). `price_change_locked_until` may be empty: no one locked. | 🟡 | Tests: a dropped field and a renamed projection list (step 1.9). |
| F31 | FPL writes times with and without microseconds in one list (`price_change_locked_until`) | Step 1.9: the loader reads each as ISO 8601. Found in the build: pandas guessed one format and stopped. | ✅ | Test with both forms (step 1.9). |
| F32 | FPL's new prices show some time after the change deadline (00:00 UK) | Step 1.9: the score's real change uses the first file 3 hours or more after midnight. It names the first file with a new price. | 🟡 | Test: a 00:07 file with the old prices is not used. Watch list: the first night. |
| F33 | A save run starts just before a whole second (for example 17:00:00.9) | From step 3e.1: the model clock is rounded down to the whole second (17:00:00), so it is never later than the run. The meta records that value; compare replays it. | 🟡 | Tests: a run at 0.999999 s past a second (`test_each_model_module_reads_the_one_fixed_clock_during_a_save`); the rounding in five forms (`tests/model/test_model_clock.py`). Scratch save at 09:00:07.6: `model_clock` 09:00:07, compare OK on every column. |
| F34 | A save run starts before a deadline and writes after it | From step 3e.1: the model clock is the run's start, but the deadline guard still reads the real clock at write time (as before). Nothing is written; the file stays frozen. | 🟡 | `test_nothing_is_written_once_the_deadline_has_passed` (the run starts 30 minutes before, the write comes after). |
| F35 | Two variants in one save run | From step 3e.1: one model clock for the whole run. Both metas record the same `model_clock`; both use the same inputs. | 🟡 | `test_each_model_module_reads_the_one_fixed_clock_during_a_save` (main and a challenger). |
| F36 | The team ID leaks: the web library's error holds the request's address, and FPL's transfer rows hold the ID | Step 1.8: every failure is a fixed message (`TeamError`), with the library's error hidden. Each answer is cut to the needed fields as it arrives, so the ID is never kept. No file is written. | 🟡 | Tests: five kinds of failure with the ID in the address (message and `repr`; our code logs nothing); the cleaned answers have no ID; every element of the whole page is searched for a fake ID. |

## Can we map every case?
- **FPL's rules: yes.** They are a finite list. Step 3d tests them with hand-calculated examples.
- **Football events: no.** The list is open. But each event reaches the model through one of the six groups above, and that list is complete.
- So we keep the groups fixed and let the cases grow. The Track record's biggest misses show the cases we did not think of.
