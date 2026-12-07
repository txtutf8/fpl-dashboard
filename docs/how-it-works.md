# How it works

This page explains the system in plain words. It shows no code.
Each change to the code also updates this page.

## Overview
The system collects FPL data every hour. It saves the data in this repo on GitHub.
Your computer does not need to be on.

### Three spheres (30 Nov 2026)
The system has three parts with different jobs. Each part can change without stopping the others. The rules between them are in CLAUDE.md, "Three spheres".
1. **Data** collects and saves every input. It never stops, and it never edits a saved file.
2. **Model and optimizer** turns the saved data into projections. It reads the data "as of" a moment, so it can run again for any past deadline.
3. **Tracking** compares the frozen projections with the real points. It changes the model only through challengers.

```mermaid
flowchart TD
    FPL[FPL website] --> C[Collector, 4 times an hour]
    PAST[Past seasons, saved once] --> L
    C --> D[(Saved data: daily files, results, deadline copies and captures, hourly price forecast)]
    D --> L[Loader: clean tables as of a moment]
    subgraph S1[1. Data]
        C
        D
        L
        PAST
    end
    L --> M[Model: teams, minutes, rates, points]
    V[Variants: main + max 3 challengers] --> M
    M --> S[Save job: frozen file before each deadline]
    M --> R[Rebuild: only when a save is missing]
    M --> O[Optimizer: this week, step 6a;<br/>transfer plan, step 6b; chips, step 6b.1;<br/>10 runs per decision, step 11a]
    S --> MT[Model team: three teams' decisions,<br/>frozen before each deadline, step 6a.1;<br/>one team per challenger, step 6a.2]
    O --> MT
    subgraph S2[2. Model and optimizer]
        V
        M
        S
        R
        O
        MT
    end
    S --> T[Track record: live and back-test]
    R --> T
    D --> T
    T --> B[Scoreboard against the bar]
    B --> W[Why we missed, step 4.3]
    D --> ST[Our own stats, step 4.4:<br/>five tables, never saved]
    ST --> W
    W -. challenger ideas .-> V
    MT --> MS[Model team's points, step 6a.1]
    D --> MS
    T --> SF[Expected so far per player,<br/>step 11a: never saved]
    D --> SP[Season points by part,<br/>step 11.1a: never saved]
    subgraph S3[3. Tracking]
        T
        B
        W
        MS
        SF
        SP
        ST
    end
    S1 --> APP[Dashboard: shows all three]
    S2 --> APP
    S3 --> APP
    FPL -. Your team, on Week: read live, never saved .-> APP
    FPL -. This gameweek so far: read live, never saved, step 4.5 .-> APP
```

The work is split into standalone steps. See `docs/steps/README.md`. This page explains the steps that are built:
- Step 1 saves the data.
- Step 2 turns the saved files into clean tables.
- Step 2.1 adds FPL's stable player code to the daily file and to step 2's players table. Then this season joins to past seasons.
- Step 1.6 saves FPL's order of penalty, corner and free-kick takers in the daily file and in step 2's players table. A change of taker is kept from the day it happens.
- Step 2b saves four past seasons once, and turns them into tables in the same form as step 2.
- Step 3a rates each club's attack and defence. It predicts goals and clean-sheet chances for every future match.
- Step 3a.1 starts each season from last season's ratings, so the model works from GW1. It tested a wider goals curve for clean sheets.
- Step 3b gives each player's chance of 0, 1–59, 60–89 and 90 minutes in each future gameweek. FPL's injury flags cap the chance to play.
- Step 3c gives each player's rates: his share of his team's xG and xA, his chance of defensive-contribution points, and his bonus, saves and card points per 90 minutes.
- Step 3b.1 teaches steps 3b and 3c about players back from absence and new signings. Missed matches no longer count as a player's role. New signings start from their price and position.
- Step 3b.2 fixes two minutes cases. A bench run at a new club is his role, not an injury. A team's keepers share one place in each match.
- Step 3d turns goals, clean sheets, minutes and rates into projected FPL points for every player in every remaining match. A job saves them before each deadline.
- Step 3d.1 gives each projection a range (from 2,000 simulated matches) and a confidence label (high, medium or low, with a reason). The projected points do not change.
- Step 4 compares the saved projections with the real points, and with FPL's own projection. It shows where the model was wrong, and how much was luck.
- Step 4.1 names each miss by the part of the points that differs most (goals, clean sheets, minutes, ...). Accepted check lines show as INFO until a re-test date.
- Step 4.2 adds a scoreboard per gameweek: ranges, the error by real points, our top 20 and captain against FPL's and the real best, and pass or fail against the chat's bar.
- Step 5 shows it all on a web page, also on a phone: projected points per player and gameweek, how each number is built, and the track record.
- The page says how old the saved data is. It warns when a save is missing or late. It gives 3 players to check against the FPL site (30 Nov 2026).
- Step 3e puts the three spheres into code. A test keeps the imports apart. Every saved file records its code version. A missing live save is made again from the code and data of its time.
- Step 5b keeps bad data out of the frozen files. A failed collector run starts no save. A refresh must pass a sanity rule, or the older file stays. The same rule checks each new daily file.
- Step 5c runs both hourly jobs on a copy of the real data in every test run, inside the next deadline's window. A change merges when the tests pass.
- Step 1.7 keeps every capture before a deadline in its own folder. Only a capture that passes the data check replaces the deadline copy. The collector never waits for the model.
- Step 5.1 hides the players FPL hides, and shows how many managers own each player.
- Step 1.9 saves FPL's own price forecast every hour. The table marks who rises or falls tonight. The Track record scores the forecast against the real changes (since step 11.1f: Advanced › Price tonight).
- Step 1.8 shows your FPL team in its own tab, read live from FPL: the squad, selling prices, bank, free transfers and chips. Nothing about your team is saved.
- Step 4.5 shows the gameweek being played, read live from FPL: how the saved projections do as each match ends, and your points so far. It is provisional, and nothing is saved.
- Step 4.5.1 puts each player's saved projection under his points so far in "Your team" (since step 11d: Week). The line compares the points and the projection of the same finished players.
- Step 6a shows your best 11 on a pitch, the captain, and the best single transfer or "hold". A move must win in 7 of 10 simulations. Nothing is saved. Since step 11d your 11 is a list on Week; the pitch is for the model team.
- Step 6a.1 lets the model play FPL with its own team. Its decisions are saved before each deadline and scored against two teams to beat.
- Step 11a makes two new outputs for the Forecast screens: each player's expected and scored points so far this season, and the 10 runs of every optimizer decision. No screen shows them yet.
- Step 11b gives the app the Forecast look, a new header and four sections: Week, Players, Plan and Record. Today's tabs moved into them unchanged. Every time shows in the reader's time zone.
- Step 11c adds a page for each player: his season so far against the model, his next match and his forecast to GW38. It replaces the panel "How the number is built".
- Step 11d rebuilds Week: the deadline, last week, the call with its 10 runs, flags, your lineup in three views and the plan's next weeks. It replaces the Your team tab's content.
- Step 11.1a splits every player's FPL points per gameweek into eight parts, from FPL's own breakdown. Step 11.1e's build-up and Minutes screens draw them.
- Step 11.1e makes Player one answer: a player card, his next 6 and his points against the prediction. The detail moves to three Advanced screens.
- Step 11.1f makes Players one answer: the value map, the 4 best values as cards and a lighter list. Value, form and tonight's prices move to three Advanced screens.
- Step 11.1g makes Plan one answer: a ring with the plan's gain and one row per gameweek. The squad lanes move to Advanced › Squad lanes as bars that swipe. With it the lean build is done.
- Step 4.6 makes the record run by itself. The code works out the bar's captain total. Each model team's bank shows next to its points. Last week's points include FPL's automatic substitutions.
- Step 6a.2 gives each challenger its own model team. It starts from main's model team and trades on the challenger's own projections. Record compares it with main's model team on points won.
- Step 4.4 makes five stats per player from the saved match data: deserved points, a club defence factor, threat trend, with or without a teammate, early substitutions. Step 4.3 tests them.
- Step 4.3 tests 19 ideas against the model's misses with rules fixed before the first run. One ranked list shows which ideas are worth a challenger (Advanced › What explains the misses).

## Step 1: data collector (version 1.3)

| Part | File | What it does |
|---|---|---|
| Timer | `.github/workflows/collect.yml` | Tries to start the data collector four times an hour (minutes 7, 23, 41, 53). GitHub skips many timed runs, so the collector does not depend on every run. |
| Data collector | `src/fpl/collect/collector.py` | Gets data from the FPL website and saves files. |
| Data check | `src/fpl/collect/check.py` | Checks the saved files. Writes a plain-English report. |
| Tests | `tests/collect/` | Check the collector and the data check with fake data. They do not use the internet. |
| Test timer | `.github/workflows/tests.yml` | Runs the tests after each code change. |
| Collector packages | `requirements-collect.txt` | The only package the timer installs: requests, at exact versions (30 Nov 2026). Later steps' packages cannot stop the collector. |
| Data | `data/` | Holds all saved files. Only the collector writes here. |

### Flow
```mermaid
flowchart TD
    A[Timer starts a run<br/>every hour] --> B[Get data from the FPL website]
    B --> C{No copy yet and deadline<br/>in 24 hours, or deadline<br/>in 3 hours?}
    C -- Yes --> D[Save deadline snapshot]
    C -- No --> P
    D --> P{First run in this<br/>UTC hour? Step 1.9}
    P -- Yes --> Q[Save FPL's price forecast:<br/>one file for the hour]
    P -- No --> E
    Q --> E{Finished gameweek<br/>with no file?}
    E -- Yes --> F[Save gameweek results]
    E -- No --> G
    F --> G{First run after 03:00 UTC<br/>and no file for today?}
    G -- Yes --> H[Save daily files:<br/>players, fixtures, season info]
    G -- No --> I
    H --> I{New files?}
    I -- Yes --> J[Save the files to GitHub]
    I -- No --> K
    J --> K[Check the data]
    K --> L[Write the report on<br/>the GitHub Actions page]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Settings | Sets the website address, the data folder, the 24-hour and 3-hour windows and the 03:00 UTC time. | All rules are in one place. You change a rule in one line. |
| Get data | Asks the FPL website for data. Tries 3 times if the website does not answer. | The website sometimes fails. A second try often works. |
| Save files | Writes data as compressed files. | Compressed files are approximately 10 times smaller. |
| Deadline check | Finds the next deadline. Says "yes" for a safety copy up to 24 hours before it, and for a fresh copy in the last 3 hours. Never after it. | GitHub skips many timed runs. The safety copy makes sure that a snapshot exists. The fresh copy shows the data you had when you made your picks. |
| Gameweek check | Finds finished and checked gameweeks that have no file yet. | Each gameweek is saved once. The first run saved GW1 to GW11. |
| Daily table | Makes one row per player: price, status, news, ownership, FPL's projection, FPL's player code (from step 2.1), and the order of penalty, corner and free-kick takers (from step 1.6). | Shows how prices and injuries change from day to day. The player code stays the same in every season. The orders show a new set-piece taker on the day of the change. |
| Daily fixtures and season info | Saves all fixtures, clubs and deadlines once a day. | Step 2 needs fixtures and club names. Before version 1.1, only deadline snapshots had them. |
| Price forecast (step 1.9) | The first run in each UTC hour saves FPL's own price forecast for every player: `data/prices/YYYY-MM-DD/HH.csv.gz`. | FPL gives the forecast only for now. An hour that is not saved is lost. |
| Run | Does the four jobs in sequence. Makes a list of what it saved. | Keeps the jobs in a fixed order. |
| Start and report | Starts the run. Writes the list in the log. Reports an error if the website fails. | You can see each result on the GitHub "Actions" page. |
| Data check | Checks for gaps, small files, late snapshots, old daily files, missing save times, missing player codes, missing set-piece orders and two first-choice takers at one club. From step 5b also the newest daily file: empty fields, a fall in players, missing clubs. Gives OK, PROBLEM or INFO per line. | You can see in one place that the data is complete. A PROBLEM makes the run red. A red check does not stop the save job (step 5b). |
| Save time | Writes the run's start time into each file. | Step 2 reads this time. The time is always on the file's own day. |

### Rules that protect the data
- A deadline snapshot is saved only before the deadline. After the deadline, it never changes.
- From step 1.7, each snapshot is also kept as a capture in its own folder. A capture is never overwritten. A refresh replaces the snapshot only when its capture passes the data check.
- A gameweek file is saved once. The collector never writes it again.
- Each daily file is saved once per day. The collector never writes it again.
- If a day has only some daily files, the collector adds the missing ones only.

### The tests
The tests use fake data. They check 42 cases.

Collector (17 cases):
- With no copy, the deadline check says "yes" up to 24 hours before a deadline, and "no" earlier.
- With a copy, it says "yes" only in the last 3 hours, so the copy is replaced by a fresher one.
- It says "no" at the deadline and after it.
- A run 20 hours before saves a safety copy. A run 10 hours before keeps it. A run 1 hour before replaces it.
- The deadline check says "no" if there is no next gameweek.
- The gameweek check skips saved, unchecked and unfinished gameweeks.
- A full run saves all three file types with the correct contents.
- The daily players file has the player code after the older columns. The older columns keep their place.
- The three set-piece orders come last, after the player code. A missing order stays empty. The free-text fields are not saved.
- A second run after the deadline saves nothing new.
- The daily files wait until after 03:00 UTC.
- A day with only the players file gets the two new files, and the old file stays the same.
- Each saved file holds its save time. Step 2 needs this time.
- A run writes its own start time into each daily file.

Data check (21 cases):
- A gap in gameweek results is a PROBLEM.
- A gameweek file with too few players is a PROBLEM.
- A daily file older than 2 days is a PROBLEM.
- A missing day between daily files is a PROBLEM.
- A deadline snapshot saved after the deadline is a PROBLEM.
- No deadline snapshots yet is INFO, not a PROBLEM.
- A daily file with a save time on its own day is OK.
- A daily file with no save time, or a save time on another day, is a PROBLEM.
- No daily file with player codes yet is INFO.
- Files with a code for each player are OK. Older files with no codes are INFO.
- After the first file with codes, a file with no code column, an empty code or a code twice is a PROBLEM (3 cases).
- No daily files gives no player-code line.
- No daily file with set-piece orders yet is INFO.
- Files with the three order columns are OK. Older files with no orders are INFO.
- Two first-choice takers for one kind at one club is INFO. The line names the day, the club and the kind. FPL does this at times (past seasons: corners, free kicks).
- A club with no first-choice taker in the newest file is INFO. FPL may not set one.
- After the first file with orders, a file with no order columns, or only some of them, is a PROBLEM (2 cases).
- No daily files gives no set-piece line.

Collector packages (4 cases):
- The collector uses only Python's own modules and requests.
- `requirements-collect.txt` holds only requests and the packages it needs.
- All job packages have exact versions (30 Nov 2026, risk R3): the versions GitHub installed on the last green runs. A new release cannot change a job by surprise.
  To update: change the versions on purpose, run the tests, and use the merge check (they are on the jobs' path).
- The timer installs only `requirements-collect.txt`.
- All steps of the timer run with "pipefail", so a PROBLEM in the data check makes the run red.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| The FPL website does not answer | A red cross on the GitHub "Actions" page. GitHub can also send you an email. | Usually nothing. The next run 2 hours later tries again. |
| The FPL website changes its data format | Red crosses on many runs in a row. | Ask Claude to read the log and fix the collector. |
| GitHub skips or delays timed runs | Seen on 28–29 Nov 2026: 3 timed runs in 14 hours. The data check reports "missing GW" if no copy was saved. | The timer now runs every hour, and the safety copy starts 24 hours before. If snapshots still go missing, start a run by hand before the deadline. |
| GitHub still skips most timed runs | Seen 28–30 Nov 2026: the hourly line ran 6 times in 44 hours, every 5 to 10 hours. So from 30 Nov 2026 the timer has four lines per hour. Before a deadline, check that a copy was saved. | Run Actions › Collect FPL data by hand. The projection job starts after it. |
| The collector stops | The data check reports that the newest daily file is old. The run is red. | Open the Actions page and read the error. Ask Claude to fix it. |
| A daily file has no save time | The data check reports PROBLEM and names the file. The run is red. | Ask Claude to fix the collector. At a deadline, the deadline snapshot still gives fresh news. |
| A daily file has no player codes | After the first file with codes: the data check reports PROBLEM "Player codes" and names the file. The run is red. | Ask Claude to fix the collector. Step 2 still fills the codes from the player ID. |
| A daily file has no set-piece orders | After the first file with orders: the data check reports PROBLEM "Set-piece orders" and names the file. The run is red. | Ask Claude to fix the collector. That day's orders are lost, but the next deadline copy still holds them. |
| Two first-choice takers at one club | The data check reports INFO "Set-piece orders" with the day, the club and the kind. The run stays green. | Nothing. FPL does this at times. Step 4.3 decides how to use two takers. |
| FPL renames or removes an order field | The new daily file has empty orders. The data check reports INFO: all 20 clubs have no first-choice taker for that kind. | Ask Claude to fix the collector. Until then, that kind's orders are lost each day. |
| FPL renames or removes a field the model uses | From step 5b: the data check reports PROBLEM "Player data: ... is empty in every row". The run is red. | Ask Claude to fix the collector and the loader. See step 5b. |

## Step 2: data loader

The loader reads the saved files and gives six clean tables. Every later step uses these tables, not the files.

| Part | File | What it does |
|---|---|---|
| Loader | `src/fpl/load/loader.py` | Reads the files in `data/`. Makes six tables. Never writes to `data/`. |
| Loader check | `src/fpl/load/check.py` | Loads the real data. Checks the rules. Writes a plain-English report. |
| Tests | `tests/load/` | Check the loader and the loader check with a small fake season. |

### The six tables
| Table | One row per | Example use |
|---|---|---|
| teams | club | Club names on the dashboard |
| gameweeks | gameweek | Deadlines. Which gameweeks are finished. |
| fixtures | match | Team strength (step 3a) |
| players | player in a saved list: each daily file and each deadline snapshot | Prices, injury news, FPL's own projection, at the deadline too. The player code finds the player in past seasons. The set-piece orders show who takes penalties, corners and free kicks. |
| player_gameweeks | player in a gameweek | Minutes (step 3b), per-90 rates (step 3c), the Track record (step 4) |
| deadline_snapshots | saved deadline | The Track record finds the data you had at each deadline |

### Flow
```mermaid
flowchart TD
    A[A later step asks for a table] --> B{Time limit<br/>'as of' given?}
    B -- No --> C[Use all saved files]
    B -- Yes --> D[Use only files that<br/>existed at that time]
    D --> E[Hide results that were<br/>not known at that time]
    C --> F[Clean the data:<br/>price in £m, position as a word]
    E --> F
    F --> P[Give each player row its code.<br/>Old rows: code from the player ID]
    P --> G[Find each player's club<br/>in each gameweek]
    G --> H[Give the table to the step]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Fixed columns | Gives each table the same columns and types every time. | Later steps can trust the tables. Step 2's file lists the columns. |
| File choice | Uses the newest file that existed at the "as of" time. | A test on the past must not use later data. |
| Time limit ("as of") | Hides scores, stats and lists that did not exist yet. | A model that "sees the future" looks good in tests and fails in real use. |
| Save times | Reads the real save time of each daily file (players, fixtures, season) from inside the file. | The time limit can use a file from the same morning. A guess would be too early or too late. |
| Deadline lists | Adds the players from each deadline snapshot, with their save time. | The news and prices at the deadline are the ones you had when you picked. |
| Clean-up | Gives prices in £m and positions as GK, DEF, MID or FWD. Leaves missing values empty. | FPL stores prices in £0.1 units and positions as numbers. An empty value is honest. A guess is not. |
| Player code (step 2.1) | Gives each player row FPL's stable player code. Rows from before step 2.1 (from 28 Nov 2026) have no code in their file. They get it from the player ID. | Player IDs change each season. The code does not. Later steps find a player's past seasons with it. Names are not safe: 8 of 483 changed. |
| Set-piece orders (step 1.6) | Gives each player row FPL's order of penalty, corner and free-kick takers from its own list. Rows from older lists stay empty. | A taker change is news. A row must show only what its list knew. A guess from a later list would leak the future. |
| Player's club | Finds the club from the match data. For a player who did not play, it confirms the club in two sources. | The gameweek files have no club column. Players change clubs. |
| Double gameweeks | Gives one row per player per gameweek, with the number of matches. | FPL adds the stats of both matches together. |
| Loader check | Checks the six rules in step 2's file, the two player-code rules and the set-piece rule. Gives OK, PROBLEM or INFO per line. | One report shows that the tables are complete and correct. |

### When data counts as "known"
The time limit uses these rules. They are safe: the loader never shows data too early.

| Data | Known from |
|---|---|
| A daily file: players, fixtures or season | Its real save time. Each file holds it. If a file has no save time, or a wrong one: 00:00 UTC on the next day. |
| A deadline snapshot, and its players | The time it was saved |
| A match score | 3 hours after kickoff |
| A gameweek's player stats | The next gameweek's deadline. Bonus points are final by then. For GW38: 1 day after the last kickoff. |
| A player's code | Always. It is a fixed label, not news. FPL had it from the start. A player's ID does not change within a season. |
| A set-piece order | The save time of its own list, like the price and the news. An order is news: a taker can change. |

Example: "as of the GW9 deadline" gives player stats for GW1 to GW8 only.

### The tests
The tests use a small fake season: 4 clubs, 3 gameweeks and 1 double gameweek. They check 52 cases.
Club 4 changes its penalty taker between the 12 Aug list and the deadline copy.

Loader (38 cases):
- Each table has the columns in step 2's file.
- Prices are in £m. Positions are words.
- An empty "chance of playing" stays empty. It does not become 100%.
- A missing stat stays empty.
- A double gameweek gives one row with 2 matches and summed stats.
- A player's club comes from the match data, or is confirmed in two sources. If the files do not prove it, it stays empty.
- Club names, deadlines and scores load correctly.
- "As of" a deadline gives no later stats, scores, player lists or snapshots.
- A score shows 3 hours after kickoff, not earlier.
- Gameweek stats show at the next deadline, not earlier.
- A daily players file counts from its real save time.
- A daily season file and a daily fixtures file count from their real save time.
- A daily file with no save time, or a wrong one, counts from the next day (9 cases: 3 file types, 3 bad times).
- The players table has the deadline snapshot rows, with their save time.
- Deadline rows in the players table count from the snapshot's save time.
- A time before the first file gives the fixture list with no scores.
- A deadline snapshot counts from the time it was saved.
- GW38 counts as known 1 day after its last kickoff.
- With no files, the loader gives a clear error.
- The loader never changes a file in `data/`.
- Every player row has the correct player code.
- A file with no code column (from before step 2.1) gets the codes from the player ID.
- The code fill works also with a time limit before the first file with codes.
- A player in no list with codes keeps an empty code. The loader does not guess.
- With only files that have no codes, all codes stay empty, with no error.
- Deadline rows get the code from the snapshot.
- Each row has the set-piece orders of its own list, as whole numbers. An empty order stays empty.
- A list from before step 1.6 keeps empty orders. The loader does not fill them from a later list.
- Deadline rows take the orders from the copy (the new penalty taker).
- The time limit shows the old penalty taker before the copy, and the new one after it.

Loader check (14 cases):
- The fake season gives no PROBLEM.
- The check prints row counts.
- Wrong goal totals are a PROBLEM.
- An unknown player is a PROBLEM.
- Too many minutes is a PROBLEM.
- No files is a PROBLEM, not a crash.
- A player row with no code is a PROBLEM.
- One player ID with two codes is a PROBLEM.
- One code for two player IDs is a PROBLEM.
- No codes at all (before the first file with codes) is INFO.
- The fake season's orders are OK. The older list with no orders is INFO.
- An order below 1 is a PROBLEM.
- A missing order column is a PROBLEM.
- No orders at all (before the first file with orders) is INFO.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| FPL changes its data format | The loader check reports PROBLEM, or the tests fail on GitHub. | Ask Claude to fix the loader. Later steps need no change. |
| FPL corrects a score after the gameweek | The goals check reports PROBLEM for that gameweek. | Ask Claude to look. The fixture file and the gameweek file may disagree. |
| A player has no club in a gameweek | The check reports INFO with the number of rows. Now: 19 rows in GW1 and GW2. | Nothing. These are summer transfers who did not play. Their old club is in no saved list. |
| A daily file has no save time | The loader uses 00:00 UTC on the next day for that file. The step 1 data check reports PROBLEM on the next run. A collector test also fails. | Ask Claude to fix the collector. At a deadline, the deadline snapshot still gives fresh news. |
| Player lists before 28 Nov 2026 | "As of" a date before 28 Nov gives an empty players table. | Nothing. The collector started on 28 Nov 2026. Past seasons come later, from another source. |
| No player codes yet | Both checks report INFO "no ... codes yet". | Nothing. The first collector run after 03:00 UTC saves a daily file with codes. |
| A player has no code | The loader check reports PROBLEM and names the player IDs. | Ask Claude to look. The player is only in the old files from before step 2.1. |
| One player ID has two codes | The loader check reports PROBLEM. | Ask Claude to look. Do not join that player to past seasons until it is fixed. |
| No set-piece orders yet | Both checks report INFO "no set-piece orders yet". | Nothing. The first collector run after 03:00 UTC, or the next deadline copy, saves them. |
| FPL sends an order that is not a whole number | The tables do not load. The loader check reports PROBLEM, and the later steps stop. | Ask Claude to look at the newest daily file. FPL has always sent whole numbers or nothing. |

## Step 2b: past seasons

Step 2b saves four past seasons (2022/23 to 2025/26) once. It gives them as tables in the same form as step 2.
Later steps use them to learn from many matches, and to test on whole seasons.

| Part | File | What it does |
|---|---|---|
| Save job | `.github/workflows/past.yml` | Runs once, when you start it by hand. Saves the files and checks them. |
| Saver | `src/fpl/past/fetch.py` | Downloads the files from the vaastav/Fantasy-Premier-League project on GitHub. Saves them compressed in `data/past/`. |
| Tables | `src/fpl/past/tables.py` | Reads the saved files. Makes five tables. Never writes to `data/`. |
| Check | `src/fpl/past/check.py` | Checks the files and the tables. Writes a plain-English report. |
| Tests | `tests/past/` | Check the saver, the tables and the check with two small fake seasons. They do not use the internet. |

### The five tables
| Table | One row per | Extra columns (step 2 has the others) |
|---|---|---|
| past_teams | club in a season | season, club (one name per club in all seasons), promoted, relegated |
| past_gameweeks | gameweek in a season | season |
| past_fixtures | match | season |
| past_player_gameweeks | player in a gameweek | season, player_code (one code per player in all seasons) |
| past_players | player in a gameweek | A new table: name, club, position, price (£m) and ownership (%) in that gameweek |

FPL gives a club and a player a new number each season. The club name and the player code join the seasons.

### Flow
```mermaid
flowchart TD
    A[You start the job by hand<br/>on the Actions page] --> B{Season saved<br/>already?}
    B -- Yes --> F
    B -- No --> C[Download its files from<br/>one fixed source version]
    C --> D{All downloads<br/>worked?}
    D -- No --> E[Save nothing for this season.<br/>The run is red.]
    D -- Yes --> G[Save the files compressed,<br/>with a fingerprint of each]
    G --> F[Save the new files to GitHub]
    F --> H[Check the files and tables]
    H --> I[Write the report on<br/>the Actions page]
```

When a later step asks for a table:
```mermaid
flowchart TD
    A[A step asks for a table,<br/>for one season 'as of' a time] --> B[Read the saved files]
    B --> C[Remove copies and<br/>assistant managers]
    C --> D[Mark stats that FPL<br/>did not save yet as empty]
    D --> E[Add club name, player code,<br/>promoted and relegated]
    E --> E2[Ownership % = selections ÷<br/>managers in that gameweek]
    E2 --> F[Hide results that were not<br/>known at that time]
    F --> G[Give the table to the step]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Fixed source version | Downloads every file from one version of the source. Writes the version in `meta.json`. | A second download gives the same bytes. We can always see where the data came from. |
| Save once | Skips a season that is saved. Writes a season only when all its downloads worked. | A saved season never changes. A stopped run leaves no half-saved season. |
| Fingerprints | Saves a fingerprint (SHA-256) of each file. The check compares it. | The check proves that nobody changed a file after the job saved it. |
| Club lists next to the seasons | Saves the 2021/22 and 2026/27 club lists. | They show which clubs came up in 2022/23 and went down in 2025/26. |
| Light saver | The saver needs only one package (requests). The check's packages install after the save. | A package problem cannot stop the save. |
| Copies | Removes rows that are exact copies. | 2025/26 has 10 copies. Without the fix, Kroupi's 4 goals count twice. |
| Assistant managers | Removes the "AM" rows of 2024/25. | They are not players. |
| Late stats | xG, xA, xGC and starts stay empty in 2022/23 GW1 to GW15. Defensive stats stay empty before 2025/26. | FPL saved 0 before these stats existed. A 0 would be a false value. Empty is honest. |
| Club in a match | Takes the club from the match: home or away. | The source has a club name per row, but the match is the proof. |
| Stable club name | Uses FPL's newest name for each club. | FPL renamed "Ipswich" to "Ipswich Town". The newest name matches this season's names. |
| Deadlines | Deadline = first kickoff − 90 minutes. | The source has no deadlines. All 38 deadlines of 2026/27 follow this rule. |
| Player list | Gives each player's name, club, position and price in each gameweek. | Steps 3b and 3c need positions. Prices give the value metric. |
| Ownership | % = selections ÷ managers. Managers = all selections ÷ 15, because each squad has 15 players. | The source has selections, not a percentage. At GW38 the result matches FPL's own figure to 0.03 points. |
| Ownership gaps | Ownership stays empty in a gameweek where a club has no match. | That club's players have no row, so the number of managers is unknown. A guess would be wrong. |
| Time limit ("as of") | Uses step 2's rules. Also hides which clubs go down until the season ends. A gameweek's player list shows from its deadline. | A test on a past season must not use later data. |
| Check | Prints one block per season. Gives OK, PROBLEM or INFO per rule. | One report shows that the data is complete and correct. |

### Result on the real data (29 Nov 2026, scratch run of the same job)
| Season | Matches | Gameweeks | Goals (matches = players) | xG from | Defensive stats | Promoted | Relegated |
|---|---|---|---|---|---|---|---|
| 2022/23 | 380 | 38 (GW7 has no matches) | 1084 | GW16 | none | Bournemouth, Fulham, Nott'm Forest | Leeds, Leicester, Southampton |
| 2023/24 | 380 | 38 | 1246 | GW1 | none | Burnley, Luton, Sheffield Utd | the same three |
| 2024/25 | 380 | 38 | 1115 | GW1 | none | Ipswich, Leicester, Southampton | the same three |
| 2025/26 | 380 | 38 | 1045 | GW1 | GW1 | Burnley, Leeds, Sunderland | Burnley, West Ham, Wolves |

Step 3a's model runs on each past season with no change.

Player list: 109,956 rows, one per player-gameweek. Managers grew from 7.8 million (GW1) to 11.4 million (GW38) in 2022/23,
and from 9.5 million to 13.1 million in 2025/26. Ownership is empty in 16 of 152 gameweeks, where a club has no match.

### The tests
The tests use two fake seasons: 4 clubs, 3 gameweeks, a gameweek with no matches, a double gameweek, a copied row,
an assistant manager, a renamed club and 20 squad fillers, so that ownership adds up. They check 66 cases.

Saver (10 cases):
- It saves each season and club list, compressed. The saved bytes are the downloaded bytes.
- `meta.json` holds the source version, the save time and the fingerprints.
- Each file holds its save time.
- A second run downloads nothing and changes nothing.
- A failed download saves nothing for that season. The next run saves only that season.
- A web page that is not a CSV file is refused.
- The source version must be a full version code. Without one, the job uses the newest.
- A server error gets a second try.

Tables (23 cases):
- Each table has the season, then step 2's columns in step 2's order and types, then the extra columns.
- A club has one name in all seasons. The newest name wins.
- Promoted and relegated clubs are correct.
- A deadline is the first kickoff − 90 minutes. A gameweek with no matches has no deadline and no player rows.
- A double gameweek gives one row with summed stats.
- Copies and assistant managers are removed.
- Stats that FPL did not save yet are empty. A real 0 stays 0.
- The player code stays the same when the player number changes.
- A player's club comes from the match.
- "As of" a time hides scores, player stats and relegation that were not known then.
- Two different versions of one row are kept and reported.
- The tables follow a changed file. They never change a file.

Player list (10 cases):
- The table has the columns and types in step 2b's file.
- It has one row per player-gameweek. Assistant managers have no row.
- Name, position, club and price come from the source, for that gameweek. Price is in £m.
- The club is the stable club name.
- Ownership = selections ÷ managers. Assistant managers do not count. All ownership in a gameweek adds up to 1500%.
- Ownership is empty in a gameweek where a club has no match. The other values stay.
- The ownership proof against FPL's season-end values works.
- The player code stays the same across seasons.
- "As of" a deadline shows that gameweek's player list, not later ones.

Check (18 cases):
- The fake seasons give no PROBLEM. The blocks show matches, goals, columns and clubs.
- A changed file, a missing season or a missing club list is a PROBLEM.
- Wrong goals, two versions of one row, too many minutes or too few matches is a PROBLEM.
- The player list rules give OK. Ownership far from FPL's own figure is a PROBLEM.
- A wrong position or a price out of range is a PROBLEM.
- A table or a player list that shows later data is a PROBLEM.
- No files is a PROBLEM, not a crash.
- The check prints the result and gives the correct exit code.

Saver packages (5 cases):
- The saver uses only Python's own modules and requests. It does not load pandas.
- The job runs only by hand. It saves before it installs the bigger packages.
- The job and the collector never save at the same time.
- The job passes the source version safely.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| The job has not run yet | The step 2b check reports PROBLEM: "not saved". | Start the job: Actions > Save past seasons > Run workflow. |
| The source is down or changes its folders | The job run is red. Nothing is saved for that season. | Run the job again later. If it stays red, ask Claude to read the log. |
| Someone changes a file in `data/past` | The check reports PROBLEM: "changed after the job saved them". | Ask Claude to restore the file from the git history. |
| A later step uses 2022/23 xG before GW16 | The xG column is empty there. A sum of empty values can give 0. | Step 3a.1's file says to leave out those gameweeks. |
| A step needs ownership in a gameweek where a club has no match | The ownership is empty there. The check lists these gameweeks. | Use the gameweek before or after. Their ownership is known. |
| FPL renames a club again | The check reports INFO with the old and new names. | Nothing. The club column uses the newest name. |
| A past deadline was not 90 minutes before the first kickoff | The 'as of' time is a little off for that gameweek. | Nothing. The rule never shows a result too early: each deadline is before the gameweek's first match. |

## Step 3a: team strength

Step 3a rates each club's attack and defence from xG. It predicts goals and clean-sheet chances for every future match.
Step 3d (the points engine) will use these predictions for clean sheets, goals conceded and attacking returns.

| Part | File | What it does |
|---|---|---|
| Model | `src/fpl/model/teams/model.py` | Rates the clubs. Predicts each future match. Writes nothing to `data/`. |
| Back-test | `src/fpl/model/teams/backtest.py` | Predicts each past gameweek with only the data from before its deadline. Compares with the real scores. |
| Check | `src/fpl/model/teams/check.py` | Runs the back-test. Compares the model with a simple baseline. Writes a plain-English report. |
| Tests | `tests/model/teams/` | Check the model with a small fake season. The true strengths of its clubs are known. |

### The two tables
| Table | One row per | What it shows |
|---|---|---|
| team_ratings | club | Attack: goals scored per match against an average club. Defence: goals conceded per match (lower is better). Home advantage. |
| match_predictions | future match | Expected goals for each side. Each side's chance of a clean sheet. |

Example, 28 Nov 2026: the home side scores 23% more xG than in the same match away.

### Flow
```mermaid
flowchart TD
    A[Step 3d asks for predictions<br/>'as of' a deadline] --> B[Get tables from step 2<br/>with the same time limit]
    B --> C[Add up each club's xG<br/>per gameweek]
    C --> D[Give recent matches<br/>more weight]
    D --> E[Rate attack, defence<br/>and home advantage]
    E --> F[Turn xG into goals<br/>with the goal scale]
    F --> G[Predict goals for each<br/>future match]
    G --> H[Clean-sheet chance =<br/>chance of 0 goals against]
    H --> I[Give the table to the step]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Team xG | Adds up the xG of each club's players in each finished gameweek. | Step 2 has xG per player, not per club. |
| Double gameweeks | Compares the club's summed xG with the sum of its two expected matches. | FPL adds the two matches together. The model needs no split. |
| Time decay | A match 120 days old counts half. | Clubs change: injuries, transfers, new managers. Recent form matters more. |
| Shrinkage | Each club starts with 6 matches of average play. | After 4 matches, luck is large. Without shrinkage, one lucky game gives an extreme rating. |
| Ratings | Finds the attack, defence and home advantage that fit the xG best. | xG measures chances, so it is more stable than goals. |
| Goal scale | Turns expected xG into expected goals: goals ÷ xG, shrunk toward 1. | Own goals are not in xG. In 2026/27 so far, clubs scored 8% fewer goals than their xG. |
| Clean sheets | Chance of a clean sheet = the chance that the opponent scores 0 goals. | FPL gives clean-sheet points to defenders, goalkeepers and midfielders. |
| Time limit | Uses only gameweeks finished before the time, and only matches that kicked off before it. | A test on the past must not use later data. |
| Back-test | Predicts GW5 to the latest gameweek. Each gameweek uses only earlier data. | It shows how well the model would have done in real use. |
| Baseline | Predicts league average goals and clean sheets, with home advantage. | The model must beat this simple rule. Otherwise it adds nothing. |
| Check | Prints the errors and a calibration table. Gives OK, PROBLEM or INFO per rule. | One report shows if the model works. |

### Back-test result (28 Nov 2026, GW5 to GW11, 70 matches)
| Error (lower is better) | Model | Baseline |
|---|---|---|
| Goals: typical error | 1.205 | 1.219 |
| Clean sheets: Brier score | 0.208 | 0.210 |
| Team xG: typical error | 0.822 | 0.842 |

The model wins, but by a small margin. With 70 matches the lead can still be luck.
The model was better in 3 of 7 gameweeks for goals and 4 of 7 for clean sheets.
The lead should grow as the season gives more matches. The watch list says when to look again.

Clean-sheet chances: in each group, the real rate is close to the predicted chance.
But in all three groups the real rate is a little higher (by 3 to 9 points). Watch this in the Track record.

### The tests
The tests use a fake season with 4 clubs and known strengths. They check 28 cases.

Model (13 cases):
- The fit finds the true strengths of the clubs.
- A double gameweek counts both matches. The fit still finds the true strengths.
- With few matches, ratings stay closer to average. The order of the clubs stays right.
- Recent matches count more.
- The fit ignores data from after the time limit, even if a table holds it by mistake.
- A clean-sheet chance is the Poisson chance of 0 goals against.
- The goal scale turns xG into goals.
- Both tables have the columns in step 3a's file. Chances are between 0 and 1.
- Changes to future data do not change the predictions.
- Future matches are the ones that have not kicked off. A postponed match with no date counts.
- The ratings are for the first gameweek that is not finished.
- A club-gameweek is left out if the stats and the fixture list disagree.
- With no finished match, the model gives a clear error.

Back-test (6 cases):
- One row per club per match, from GW5.
- Each gameweek uses only data from before its deadline.
- The back-test predictions are the same as the public predictions.
- The baseline uses only earlier matches.
- The real goals, clean sheets and xG are correct.
- The error and calibration numbers are correct.

Check (9 cases):
- The fake season gives no PROBLEM.
- Data from the same gameweek or later is a PROBLEM.
- A model worse than the baseline is a PROBLEM.
- Bad calibration is a PROBLEM.
- A small lead is INFO. A lead is "clear" only beyond chance.
- No back-test rows is a PROBLEM.
- Wrong current tables are a PROBLEM.
- A model that does not run is a PROBLEM, not a crash.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| Early in a season, ratings are weak | Fixed by step 3a.1: each season starts from last season's ratings. | For 2027/28, step 1.4 must let step 3a.1 read 2026/27. See the watch list. |
| The baseline wins after a strange gameweek | The check reports PROBLEM for goals or clean sheets. The Actions run stays green: this check is not in the timer. | Wait 2 to 3 gameweeks. In a fake season, the baseline beat a perfect model 1 time in 10. If it stays, ask Claude to review the method. |
| Clean-sheet chances are too low | This season: 4.1 points below the real rate. Past seasons: 1.5 points above it. See step 3a.1. | Wait. The watch list says when to look again. |
| FPL moves a match to another gameweek | The check reports INFO: club-gameweeks are left out. | Usually nothing. The other matches still give the ratings. |
| A new club ID appears in the fixtures | The check reports PROBLEM for the current tables. | Ask Claude to look. Step 2's teams table may be old. |

## Step 3a.1: clean sheets and season start

Step 3a.1 gives step 3a two new things. The tables that other steps use do not change.
1. **Season start.** Each season starts from last season's final ratings. So the model predicts GW1, and early gameweeks are better.
2. **Goals curve.** A setting for a wider goals curve (more 0-goal matches). Past seasons show that the plain curve fits best, so the setting is "plain".

| Part | File | What it does |
|---|---|---|
| Start ratings | `src/fpl/model/teams/start.py` | Fits last season at its end. Makes the start ratings for this season. |
| Model | `src/fpl/model/teams/model.py` | Pulls each club toward its start rating. Turns expected goals into clean-sheet chances. |
| Back-test | `src/fpl/model/teams/backtest.py` | Predicts every gameweek of past seasons and of this season. Compares with step 3a and the real scores. |
| Tuning | `src/fpl/model/teams/tune.py` | Tests 42 pairs of settings on past seasons. Prints the error of each pair. |
| Check | `src/fpl/model/teams/check.py` | Adds the past seasons, k and the start settings to step 3a's report. |
| Tests | `tests/model/teams/` | Check the start ratings and the new rules with small fake seasons. |

### Flow
```mermaid
flowchart TD
    A[A new season starts] --> B{Is last season<br/>in data/past?}
    B -->|yes| C[Fit last season<br/>at its end]
    B -->|no| G[Start every club<br/>at average, as in step 3a]
    C --> D[Centre the ratings:<br/>average club = 0]
    D --> E[Promoted clubs get the<br/>relegated clubs' average]
    E --> F[Start ratings count<br/>as 10 matches]
    F --> H[Each gameweek: add<br/>this season's xG]
    G --> H
    H --> I[Predict goals and<br/>clean sheets]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Season chain | Fits 2022/23, then 2023/24 with 2022/23 as its start, and so on to 2025/26. | Each season's final ratings need their own start. |
| Centre | Sets the average club to 0. The league level takes the rest. | "Toward average" needs a clear average. No prediction changes. |
| Promoted clubs | They start at the average of the clubs that went down. | Promoted clubs have no rating from last season. |
| Start weight | The start ratings count as 10 matches. They replace step 3a's 6 matches of average play. | With few matches, the start holds the ratings. Later, this season's data wins. |
| League start | The league level and home advantage start at last season's values, with the weight of 38 matches. | Before GW1 there is no data for them. |
| No xG, no row | A club-gameweek with no xG is left out. | 2022/23 has no xG before GW16. Step 3a counted that as 0 xG. |
| Goals curve | Clean-sheet chance = (1 + expected goals ÷ k) ^ (−k). k is infinite now: plain Poisson. | Past seasons set k. A wider curve made past seasons worse. |
| Tuning | Tests shares of 0% to 100% toward average and weights of 3 to 30 matches. | The step says: choose the settings with back-tests on past seasons. |

### Back-test result (29 Nov 2026)
Each gameweek is predicted with data from before its deadline. Step 3a cannot predict GW1, so the comparison uses GW2 on.

| Season | Goals error | Step 3a | GW2–10 | Step 3a GW2–10 |
|---|---|---|---|---|
| 2023/24 | 1.229 | 1.242 | 1.145 | 1.207 |
| 2024/25 | 1.163 | 1.181 | 1.075 | 1.122 |
| 2025/26 | 1.093 | 1.099 | 1.046 | 1.076 |
| 2026/27 (GW1–11) | 1.196 | 1.240 | 1.175 | 1.226 |

The model beats step 3a in every season. The lead is largest in GW2 to GW10.

Settings: last season's ratings are not moved toward average (0%), and they count as 10 matches.
More pull toward average made the early-season error bigger. The model's shrinkage already pulls the ratings toward average.

Clean sheets: the step expected that goals vary more than the plain curve allows. Past seasons say no.
- Past seasons (2,280 club-matches): predicted 24.7%, real 23.2%. The plain curve is not too low.
- This season (220 club-matches): predicted 25.0%, real 29.1%. Chance alone can give a gap of up to 8.8 points.
- So the model keeps the plain curve. Two "Done when" lines about clean sheets are not true. The step file proposes new wording.

### The tests
The tests use small fake seasons with 4 clubs, and fake past seasons. By default, a test sees no past season, so no test reads the real `data/`.
They check 22 new cases.

Start ratings and model (12 cases):
- Season names come from the season column or from the GW1 deadline.
- The start ratings are centred. "To average" moves them the right share. The league level takes the means.
- Promoted clubs start at the relegated clubs' average.
- At GW1, the fit gives the start ratings and predicts every match. Without a start, GW1 gives a clear error.
- The start ratings pull the fit toward them. A huge weight keeps them.
- The season chain uses each season's own start. It never reads this season's data.
- Clubs are matched by name. A club with a new name counts as promoted.
- The public tables use last season. Without last season, they work as in step 3a.
- A club-gameweek with no xG is left out, not counted as 0.
- The goals curve is right for k = infinite, for small k and for large k.

Back-test (5 cases):
- A past season is back-tested from GW1 with start ratings. Step 3a and the baseline have no GW1 prediction.
- This season is back-tested from GW1 with last season's start.
- Each method is judged only on its own rows.
- The k estimate finds k = 3 in gamma-Poisson data, and "plain" in Poisson data.
- The tuning grid runs.

Check (5 cases):
- With fake past seasons, the rules that do not depend on luck are OK.
- Goals must beat step 3a in the whole season and in GW2 to GW10.
- The clean-sheet rules give OK, INFO and PROBLEM in the right cases. A wrong k is a PROBLEM.
- The start rule: one promoted club per relegated club, else PROBLEM.
- The baseline rule starts at GW5.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| A club's name differs between step 2 and step 2b | The check reports PROBLEM: more promoted clubs than relegated clubs. | Ask Claude to look. The club starts at the promoted level by mistake. |
| Last season is not saved | The check reports INFO: "last season is not saved". The model starts from average, as in step 3a. | For 2027/28: step 1.4 must be merged. See the watch list. |
| This season's clean sheets stay high | The line "Clean sheets (2026-27)" changes from INFO to PROBLEM. | Ask Claude to back-test k again with this season included. |
| Someone changes k by hand | The check reports PROBLEM: the setting differs from the past seasons' k. | Set `GOALS_K` back, or test the change as a variant. |
| The check is slower | It takes about 15 seconds, because it back-tests three past seasons. | Nothing. It is not in the hourly timer. |

## Step 3b: minutes

Step 3b gives each player's chance of each minute bucket in each future gameweek: 0, 1–59, 60–89 and 90 minutes.
FPL's points jump at 60 minutes, so the chances matter more than one number of minutes.
Step 3d (the points engine) will use them for appearance points, clean sheets and each bucket's minutes.

| Part | File | What it does |
|---|---|---|
| Model | `src/fpl/model/minutes/model.py` | Reads each player's past matches. Makes three rules. A formula turns them into chances. Writes nothing to `data/`. |
| Flags | `src/fpl/model/minutes/flags.py` | Reads FPL's status, chance of playing and news. Caps the chance to play. |
| Formula weights | `src/fpl/model/minutes/weights.json` | The formula's numbers, learned from three past seasons. |
| Back-test | `src/fpl/model/minutes/backtest.py` | Predicts each past gameweek with data from before its deadline. Compares with "the same minutes as last match". |
| Tuning | `src/fpl/model/minutes/tune.py` | Learns the formula's numbers. Tests them on a season that the formula did not see. |
| Check | `src/fpl/model/minutes/check.py` | Runs the back-test. Prints calibration tables. Gives OK, PROBLEM or INFO per rule. |
| Tests | `tests/model/minutes/` | Check the model with a small fake season. Its players have known roles. |

### The table
| Table | One row per | What it shows |
|---|---|---|
| minute_probs | player and future gameweek in which his club plays | The chance of 0, 1–59, 60–89 and 90 minutes in one match. Expected minutes. His usual minutes in 1–59 and in 60–89. From step 3d.1: his matches in the history, and his absence (length, and which match back). |

Example (29 Nov 2026, GW13): a regular starter gets about 78% for 90 minutes and 8% for 0 minutes.
A player who is "Expected back 20 Dec" gets 0% to play until his club's first match on or after 20 Dec.

### Flow
```mermaid
flowchart TD
    A[Step 3d asks for minutes<br/>'as of' a deadline] --> B[Get each player's matches:<br/>this season and past seasons]
    B --> C[Join seasons by<br/>FPL's player code]
    C --> D[Three rules: recent form,<br/>long-run role, last match]
    D --> E[The formula turns the rules<br/>into four chances]
    E --> F{Gameweeks ahead?}
    F -->|next| G[Recent form counts most]
    F -->|later| H[Long-run role counts more]
    G --> I[FPL's flags cap the<br/>chance to play]
    H --> I
    I --> J[Expected minutes =<br/>chance × minutes per bucket]
    J --> K[Give the table to the step]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| History | Takes each player's club matches from this season and three past seasons. | A player's past minutes are the best guide to his next minutes. |
| Player codes | Joins this season to past seasons by FPL's player code (step 2.1). | Player IDs change each season. Names are not safe. |
| Last season counts half | A match from an earlier season counts half. | Players and roles change in the summer. Past seasons showed lower error with half. |
| Recent form | The share of each bucket. A match counts half after 1.5 newer matches. | The last two or three matches are the best guide to the next one. |
| Long-run role | The same share. A match counts half after 15 newer matches. | Further ahead, roles drift back to the player's usual role. |
| Last match | The bucket of his most recent match. | It is the simplest strong clue, for example a sub appearance. |
| Formula | A multinomial logistic regression turns the rules into chances. Past seasons set its numbers. | Hand-set rules were too sure about rotation players: "75%" happened 56% of the time. |
| Gameweeks ahead | The formula's "near" numbers fade by 30% per gameweek ahead. | The next gameweek follows recent form. Later gameweeks follow the long-run role. |
| FPL's flags | The chance to play is at most FPL's chance. Injured and suspended players stay capped until the return date in the news. | FPL knows about injuries before the minutes show them. |
| Left the club | Status "u" gives 0% in every gameweek. | Loans and transfers abroad end a player's minutes here. |
| Minutes per bucket | The player's usual minutes in 1–59 and in 60–89. | A substitute plays about 20 minutes, a starter taken off early about 55. Step 3d needs both. |
| Back-test | Predicts GW5 to the latest gameweek. Each gameweek uses only earlier data. | It shows how well the model would have done in real use. |
| Baseline | "The same minutes as last match." | The model must beat this simple rule. Otherwise it adds nothing. |
| Calibration | Groups players by predicted chance. Compares with what happened. | "70%" must happen about 70% of the time, in each bucket. |

### Why a formula, not hand-set rules
The step asked for rules. The rules alone failed the calibration line:
- Regular substitutes given 70–80% for 1–59 minutes got 1–59 only 56% of the time. They played 60+ minutes 22% of the time. The rules said 8%.
- Starters taken off early, given 70–80% for 60–89 minutes, got 60–89 only 48% of the time.
- Seven simpler fixes moved the error to another bucket, or made it larger.
- The formula uses the same rules. Past seasons set how much each rule counts. It is a regression, like step 3a's team ratings.
- On seasons it did not see, the formula had lower error at every horizon. All 43 calibration groups of the next gameweek were in range (hand-set rules: 15 outside).
- Accepted on 29 Nov 2026.

### Back-test result (29 Nov 2026)
Past seasons (2023/24 to 2025/26). Each season was predicted by a formula fitted on the other two. Lower is better.

| Gameweeks ahead | Formula | Hand-set rules | Baseline |
|---|---|---|---|
| 0 (next) | 0.086 | 0.089 | 0.120 |
| 3 | 0.114 | 0.115 | 0.175 |
| 12 | 0.133 | 0.133 | 0.214 |

This season, GW5 to GW11 (4,679 player-matches):

| Error (lower is better) | Model | Baseline |
|---|---|---|
| Buckets: ranked probability score | 0.091 | 0.126 |
| Minutes: typical error | 22.9 | 24.7 |

All 41 calibration groups were in range. Example: players given 70–80% to play 60+ minutes did so 80% of the time.
These numbers need player codes. The repo's daily files have codes from 30 Nov 2026. Before that, the check shows 2 PROBLEM lines.

### The tests
The tests use a fake season with 4 clubs. Each club has 5 players with known roles: starter, substitute, rotation, reserve, injured.
They check 63 cases. By default no test reads the real `data/`.

Model (19 cases):
- Minutes go into the right bucket at 0, 1, 59, 60, 89 and 90.
- A double gameweek counts as two matches only when the buckets are sure.
- Each role gets the right shares. Recent form reacts faster than the long-run role.
- A player with no history gets the new player's shares.
- An earlier season counts half. Past seasons join by player code. This season is never "earlier".
- The formula finds known numbers in simulated data. Its chances add up to 1.
- The weights file loads. Weights made with other settings are refused.
- The table has the contract's columns. Starters, reserves and substitutes get sensible chances.
- An injured player gets 0% until his return day. A double gameweek gives one row; a blank gameweek none.
- Changes to future data do not change the chances. With no player list, the table is empty.

Flags (25 cases):
- Return dates are read from the news, with the right year. "Unknown return date" has none.
- Each status gets the right cap in each gameweek: fit, doubtful, injured with and without a date, suspended, left the club, not eligible.
- A cap scales the three playing buckets together. A chance below the cap is kept.

Back-test (9 cases):
- One row per player per match, from GW5. Each gameweek uses only earlier gameweeks.
- The back-test chances equal the public table's chances when no player is flagged.
- The baseline and the real minutes are correct. Later gameweeks are predicted from the right deadline.
- The bucket error, the minutes error and the calibration groups are correct.
- With fake past seasons, the tuning script fits the formula and beats the baseline.

Check (10 cases):
- The fake season gives a report. Look-ahead, a model worse than the baseline and bad calibration are PROBLEM lines.
- The formula rule gives OK, INFO and PROBLEM in the right cases.
- A wrong current table is a PROBLEM: chances that do not add up to 1, a missing column, a flagged player with a chance to play.
- Missing player codes and new players give INFO lines.
- A model that does not run is a PROBLEM, not a crash. Missing weights are a PROBLEM.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| Player codes are missing | The check reports INFO "Player codes" and 2 calibration PROBLEM lines. | Wait for the first daily file with codes (30 Nov 2026). Then run the check again. |
| FPL's news has a new format | A return date is not read. An injured player stays at 0% for every gameweek. | Ask Claude to look at the news text. The rule is in `flags.py`. |
| A new signing has no history | The check reports INFO "New players". From step 3b.1, he starts from new players at his price and position. | Nothing at first. Watch the January window (watch list). |
| Someone changes a setting | The model refuses the weights: "made with other settings". The check reports PROBLEM. | Set it back, or run the tune script and test the new weights as a variant. |
| A new past season is saved | The check reports INFO: the formula's seasons differ from the saved ones. | Run the tune script. Test the new weights as a variant. |
| Calibration drifts this season | A calibration line changes to PROBLEM. | Wait 2 to 3 gameweeks. If it stays, ask Claude to review. |
| The check is slower | It takes about 30 seconds: it back-tests three past seasons. | Nothing. It is not in the hourly timer. |

## Step 3c: player rates

Step 3c gives each player's rates. Step 3d (the points engine) will multiply them by team goals (step 3a) and minutes (step 3b).
The rates come from xG and xA, not goals and assists: xG is less noisy.

| Part | File | What it does |
|---|---|---|
| Model | `src/fpl/model/rates/model.py` | Reads each player's matches. Makes weighted rates. Pulls them toward the position average. Writes nothing to `data/`. |
| Back-test | `src/fpl/model/rates/backtest.py` | Makes the rates at each past deadline. Compares the next 4 gameweeks with the model and with the season average. |
| Tuning | `src/fpl/model/rates/tune.py` | Repeats the tests that chose the settings. Saves nothing. |
| Check | `src/fpl/model/rates/check.py` | Runs the back-test and the tests. Gives OK, PROBLEM or INFO per rule. |
| Tests | `tests/model/rates/` | Check the model with a small fake season. Its players have known roles. |

### The table
| Table | One row per | What it shows |
|---|---|---|
| player_rates | player in the newest player list | Share of team xG and xA while on the pitch. Finishing factor. Chance of defensive-contribution points in 90 minutes and in 60–89 minutes. Bonus, saves and card points per 90. Minutes behind the rates. |

Example (29 Nov 2026, average values): a forward takes 0.29 of his team's xG, a midfielder 0.11, a defender 0.04.
A defender has about a 29% chance of defensive-contribution points in a full match.

### Flow
```mermaid
flowchart TD
    A[Step 3d asks for rates<br/>'as of' a deadline] --> B[Get each player's matches:<br/>this season and past seasons]
    B --> C[Join seasons by<br/>FPL's player code]
    C --> D[Keep only matches he played]
    D --> E[Weight: a match counts half<br/>after 20 newer matches]
    E --> F[Shares of team xG and xA,<br/>and rates per 90 minutes]
    F --> G[Pull each rate toward<br/>the position average]
    G --> H[Defensive actions become<br/>a chance to reach the threshold]
    H --> I[Finishing factor: 1.0<br/>the test found no clear gain]
    I --> J[Give the table to the step]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| History | Takes each player's matches from this season and the past seasons, joined by player code. | Past seasons give more data. Player IDs change each season. |
| Matches he played | Leaves out matches with 0 minutes. | A missed match says nothing about his rates. |
| Weights | A match counts half after 20 newer matches that he played. | Roles change slowly. Recent matches tell more. |
| Shares of team xG and xA | His xG divided by his team's xG while he was on the pitch. | Step 3d multiplies the share by the team's goals against each opponent. |
| Rates per 90 | Bonus, saves and card points per 90 minutes. | Step 3d multiplies them by his minutes. |
| Shrinkage | Each rate starts with a few matches at the position average. | A player with few minutes gets a sensible rate, not a lucky or unlucky one. |
| Defensive contributions | Counts CBIT for defenders and CBIRT for others. Turns the count into a chance to reach 10 or 12. | FPL gives 2 points at the threshold, not per action. |
| 60–89 minutes | A separate chance for players taken off between 60 and 89 minutes. | They reach the threshold less often than their minutes suggest. |
| Finishing test | Tests goals ÷ xG, pulled hard toward 1.0. | Used only if it lowers the error by more than chance. Now it does not: 1.0 for all. |
| Repeat test | Measures how much of a first-half gap repeats in the second half. | It shows how much of finishing is skill: 1%. |
| Return test | Compares returning players with the model, by absence length. | Question: are players weaker after an absence? Against their own rates, they are not. |
| Back-test | Makes the rates at each past deadline. Predicts the next 4 gameweeks. | It shows how well the rates would have done in real use. |
| Baseline | The player's own season average. | The model must beat this simple rule. |

### Back-test result (29 Nov 2026)
Each player's total over the next 4 gameweeks, at each deadline. Typical error, lower is better.

| Rate | This season: model | This season: season average | Past seasons: model | Past seasons: season average |
|---|---|---|---|---|
| xG | 0.252 | 0.354 | 0.299 | 0.363 |
| xA | 0.160 | 0.260 | 0.178 | 0.243 |
| Defensive actions | 5.24 | 8.21 | 5.54 | 6.60 |

- The model beats the season average for every rate, this season and in past seasons.
- With player codes (scratch run), this season's xG error is 0.243. The repo gets codes from 30 Nov 2026.
- Finishing factor: lower error in 2 of 4 seasons. The gain is 1.1 to 1.3 standard errors; it needs 2. So it is 1.0 for all players.
- Return from absence: returners' xG + xA were 0.96 to 1.10 of the model's. Within chance. A return effect raised the error in all 3 seasons.
- Defensive contributions: all calibration groups are in range. Players given 45% in a full match got it 48% of the time.

### The tests
The tests use a fake season with 4 clubs. Each club has 5 players with known roles: keeper, defender, midfielder, forward, substitute.
They check 40 cases. By default no test reads the real `data/`.

Model (19 cases):
- Team xG while on the pitch is correct, also in a double gameweek. A 0-minute match is left out.
- Card points and defensive actions are counted as FPL counts them.
- A match counts half after the half-life. An earlier season gets its weight. The season average uses this season only.
- A player with no history gets the position average. A player with 90 minutes stays close to it. A long history keeps his own rate.
- The finishing factor is 1.0 when it is off, and the right number when it is on.
- Goalkeepers have saves and no defensive chance. The chance matches the negative binomial curve, by minutes and position.
- The table has the contract's columns. Future data does not change it. Past seasons join only with player codes.

Back-test (10 cases):
- Rows are the matches played in the next 4 gameweeks. No look-ahead. The season average is correct.
- The back-test rates equal the public table's rates.
- The errors, the finishing test, the repeat test, the absences, the return test and the calibration are correct on hand-made rows.
- Past seasons are back-tested, and a return from absence is found.

Check (11 cases):
- The fake season gives a report, also with past seasons.
- Look-ahead, a model worse than the season average, bad calibration and weak shrinkage are PROBLEM lines.
- The finishing and return rules give OK, INFO or PROBLEM in the right cases.
- A wrong current table is a PROBLEM: a missing column, two rows for one player, a goalkeeper with a defensive chance.
- Missing player codes give an INFO line. A model that does not run is a PROBLEM, not a crash.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| Player codes are missing | The check reports INFO "Player codes". The rates use this season only. | Wait for the first daily file with codes (30 Nov 2026). Then run the check again. |
| A new signing has no history | The check reports INFO "New players". From step 3b.1, his rates start from his position's average times his price band's factor. | Nothing at first. Watch the January window (watch list). |
| Finishing turns out to be skill | The finishing line changes from OK to INFO: "more than chance". | Test the factor as a variant (see "Testing a change"). |
| FPL changes the defensive rules | Calibration lines for defensive contributions change to PROBLEM. | Ask Claude to update the thresholds in `model.py`. |
| A rate gets worse than the season average | A back-test line changes to PROBLEM. | Wait 2 to 3 gameweeks. If it stays, ask Claude to review. |
| The check is slow | It takes about 25 seconds: it back-tests three past seasons. | Nothing. It is not in the hourly timer. |

## Step 3b.1: players back from absence, and new signings

Step 3b.1 changes steps 3b and 3c inside. Their tables keep the same columns, so step 3d sees no difference.
Two problems are fixed:
- A player who missed matches through injury looked like a bench player. Example: Saka got 31% to 34% to play after his return date.
- A new signing got the chances and rates of an average new player, whatever his price.

| Part | File | What it changes |
|---|---|---|
| Minutes model | `src/fpl/model/minutes/model.py` | Finds absences. Leaves missed matches out of the role. Adds return inputs, the news return date and price bands. |
| Formula weights | `src/fpl/model/minutes/weights.json` | New numbers for 23 inputs (was 13), and a table of new players' minutes per price band and position. |
| Minutes back-test, tuning, check | `src/fpl/model/minutes/backtest.py`, `tune.py`, `check.py` | Test each part on a season left out. Print the returners' table with the model beside the real shares. |
| Rates model | `src/fpl/model/rates/model.py` | A new signing's rates start from his position's average times his price band's factor. |
| Rates back-test and check | `src/fpl/model/rates/backtest.py`, `check.py` | Test new signings' first 4 gameweeks. A new rule "New signings". |
| Tests | `tests/model/minutes/test_minutes_returns.py`, `tests/model/rates/test_rates_new_signings.py` | 23 new tests. The fake seasons now have prices. |

### Flow
```mermaid
flowchart TD
    A[A player's past club matches] --> B{A run of 0-minute matches?}
    B -->|no| R[Role: every match counts]
    B -->|yes| C{Regular starter before it,<br/>or an FPL flag?}
    C -->|no| R
    C -->|yes| D[An absence]
    D --> E{Is he still out?}
    E -->|yes, no return date| F[Every match still counts.<br/>Input: out for N matches]
    E -->|yes, news gives a date| G[After the date he counts as back:<br/>matches missed + matches before the date]
    E -->|no, he is back| H[Missed matches of a 2+ match absence<br/>leave the role. Input: back after N matches]
    G --> H
    F --> I[The formula gives the four chances]
    H --> I
    R --> I
    P[His price band and position] --> Q[Start of his shares:<br/>new players like him]
    Q --> I
    I --> J[FPL's flags cap the chance to play]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Find absences | A run of 0-minute matches by a regular starter (60+ minutes in 4 of his last 5 role matches) is an absence. This season, an FPL flag also makes one. | Missed matches are not his role (decided 29 Nov 2026). |
| Role without absences | When he is back, the matches of an absence of 2+ matches leave his recent form and his long-run role. | Saka's 4 missed matches made him look like a bench player. |
| One missed match stays | A single missed match still counts as role. | It can be rest or rotation. Leaving it out put one calibration group out of range. |
| While he is out | Every match still counts, as in step 3b. An "out" input gives the length so far. | The run's length says most about his next match. Without it, the error during absences rose by 70%. |
| Back inputs | After his return, an input for the absence's length. It fades by 30% per match. | Past seasons: after 4+ missed matches, half the players come back from the bench. |
| Missed before | The share of his matches that he missed through absences. | An injury-prone player is more likely to be out again. Without it, the error 8 to 20 gameweeks ahead was a little higher. |
| News return date | After "Expected back" or "Suspended until", he counts as back. The first match after the date counts as his 2nd match back. | FPL's news knows when he returns. Past seasons cannot teach the first match after a date. |
| Price bands | His price above his position's lowest price: below £0.5m, £0.5–0.9m, £1.0–2.4m, £2.5m or more. | One meaning of "price band" in minutes and rates. |
| New players' minutes | His shares start from new players at his price band and position in past seasons. The top band starts from the band below. | A cheap new goalkeeper gets 4% to play. A new midfielder at £7m+ gets 64%. Before: 28% for every new player. |
| New signings' rates | xG, xA, bonus and defensive actions start from the position's average times the band's factor. | Expensive midfielders take more of their team's xG. Forwards differ little by price. |
| Tests per part | Each part is tested on a season left out, also without that part. | A part stays only if it lowers the error where it acts. |

### Back-test result (29 Nov 2026)
Past seasons 2023/24 to 2025/26. Each season was predicted by a formula fitted on the other two. Ranked probability score, lower is better.

| Group | Step 3b | Step 3b.1 |
|---|---|---|
| All player-matches, next gameweek | 0.0867 | 0.0859 |
| All player-matches, all horizons | 0.1130 | 0.1119 |
| The 5 matches after an absence | 0.1990 | 0.1936 |
| Matches 2 to 5 after an absence | 0.1604 | 0.1555 |
| New players' first 3 matches | 0.0954 | 0.0840 |

- Returning players: all 94 calibration groups are in range. Step 3b had 5 outside.
- Example: after 4 to 7 missed matches, 70% played 60+ in their 2nd match back. Step 3b said 47%, step 3b.1 says 66%.
- Saka, "Expected back 20 Dec": 83% to play in GW16 (was 31%). Thiago, "Suspended until 5 Dec": 84% in GW14 (was 60%).
- New signings' rates, first 4 gameweeks (1,554 players): xG error 0.1738 (position average: 0.1763), xA 0.1002 (0.1010).

### The tests
The tests add 23 cases. All 321 tests pass.

Minutes (16 cases):
- Absences follow the rules: a regular starter, a rotation player, a flagged substitute, a player flagged now.
- The marks of a match use only earlier matches.
- The absence state: out, back, matches since the return, missed matches.
- The return inputs: out classes, back classes, the fade, the news date.
- Price bands, the new-player table and each player's start.
- A flag before a match marks it. A news return date makes him back; with no date, the cap stays.
- The news counts the matches he will miss.
- The labels of the matches after an absence, the returners' table, the first match given that he plays.
- The check's rules for returns and new players.

Rates (7 cases):
- The price bands are the same as in the minutes model.
- A band's factor compares the band with its position.
- A new signing starts from his price band; with no price, from his position's average.
- This season's price comes from the saved lists.
- The new-signing table and the check's rule give OK, PROBLEM and INFO in the right cases.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| One calibration group is just outside after the codes arrive | The minutes check shows "players given 80–90% for 0 minutes got it 91%". A scratch run with codes showed this. | The chat decides: accept for now, or wait 2 to 3 gameweeks. See step 3b.1's "Open point". |
| News return dates slip | Players with "Expected back" play less than predicted in the first match after the date. | After GW20, count it with the flag history (watch list). If much lower, test a lower chance as a variant. |
| A player is dropped, not injured | A regular starter who loses his place looks "out". His role still says starter when he plays again. | The "back" inputs and his new matches pull it down within a few matches. |
| FPL's news has a new format | A return date is not read. He stays "out" and capped. | Ask Claude to look at the news text. The rule is in `flags.py`. |
| A setting changes | The model refuses the weights: "made with other settings". | Set it back, or run `python -m src.fpl.model.minutes.tune --save` and test the new weights. |

## Step 3b.2: role at his own club, and one keeper per match

Step 3b.2 changes step 3b inside. The table keeps the same columns, so step 3d sees no difference.
It fixes the case that the dashboard showed on 30 Nov 2026: Arsenal's backup keeper Arrizabalaga had 75% to play, next to Raya's 86%.
- Cause 1: he started 31 matches for Bournemouth. The absence rule used those starts, so his bench runs at Arsenal counted as injuries.
- Cause 2: each player's chances were made alone. Two keepers of one team could both get a high chance.

| Part | File | What it changes |
|---|---|---|
| Minutes model | `src/fpl/model/minutes/model.py` | Each match has the player's club. The regular-starter test counts only his current club. The keeper rule. |
| Formula weights | `src/fpl/model/minutes/weights.json` | Fitted again with the club rule. Adds the keepers' limit: 1.0146 keepers play per team and match. |
| Back-test, tuning | `src/fpl/model/minutes/backtest.py`, `tune.py` | The keeper rule in the back-test. A label for movers' first 10 matches. Variants with and without each part. |
| Check | `src/fpl/model/minutes/check.py` | Two rules for keepers. A table of each club's keepers. A list of fit players with few minutes and a high chance. |
| Tests | `tests/model/minutes/test_minutes_club_keepers.py` | 17 new tests. The fake seasons now have club names. |

### Flow
```mermaid
flowchart TD
    A[A player's past matches, with his club] --> B{A run of 0-minute matches?}
    B -->|no| R[His role]
    B -->|yes| C{Regular starter at this club,<br/>in his current spell?}
    C -->|yes| D[An absence: step 3b.1's rules]
    C -->|no| E{An FPL flag?}
    E -->|yes| D
    E -->|no| R
    D --> F[The formula gives each player's own chances]
    R --> F
    F --> G[FPL's flags cap the chance to play]
    G --> H{A goalkeeper?}
    H -->|no| Z[minute_probs]
    H -->|yes| I[Order the team's keepers<br/>by their own chance before the flags]
    I --> J[The first keeps his chance]
    J --> K[The others share the rest:<br/>1.0146 minus the first's chance]
    K --> Z
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Club in the history | Each match gets the club's name. Names stay the same across seasons; team IDs do not. | The club rule must compare clubs across seasons. |
| Spells | A spell is a run of matches at one club. An unknown club continues the spell. | The regular-starter test needs "his current club". |
| Same-club test | The regular-starter test counts only matches in his current spell. A 0-minute run stops at a club change. | A former starter elsewhere is not "injured" when he sits on the bench at his new club. |
| FPL's flag still counts | A run at a new club is an absence when FPL flags him. | A new signing can arrive injured. The flag says so. |
| Keepers' limit | 1.0146 keepers play per team and match in past seasons (32 keeper substitutions in 2,194 team-matches). | One keeper plays, plus a small chance of a substitution. |
| One keeper per match | The first keeper keeps his chance. The others share the rest, in proportion to their own chances. Each keeps his split of 1–59, 60–89 and 90 minutes. | A backup cannot be as likely to play as the starter. |
| Order before the flags | The keepers are ordered by their own chance before FPL's flags. No keeper goes above his flag's cap. | A flagged-out starter stays first with 0%, so his place goes to the backups. |
| Check: keepers | No team's keepers add up to more than the limit. Keepers' calibration in past seasons. | The rule must hold in every team and gameweek. |
| Check: few minutes | Fit players with at most 25% of this season's minutes and a 50%+ chance to play, with the reason. | A person can look for other cases like Arrizabalaga. |

### Back-test result (30 Nov 2026)
Past seasons 2023/24 to 2025/26, each season predicted by a formula fitted on the other two. Ranked probability score, lower is better.

| Group | Step 3b.1 | Step 3b.2 |
|---|---|---|
| All player-matches, next gameweek | 0.0859 | 0.0859 |
| All player-matches, all horizons | 0.1119 | 0.1119 |
| Keepers, next gameweek | 0.0422 | 0.0424 |
| Movers, first 10 matches at the new club | 0.1331 | 0.1316 |

- Keepers' totals per team and match: above 110% in 9.6% of team-matches before (highest 220%). Now never (highest 102%).
- Keepers' calibration: all 32 groups in range. The largest gap falls from 10 to 6 points.
- Step 3d's points back-test: the typical error is the same (1.9036 both, past seasons).
- Arsenal, GW13: Raya 86% (the same), Arrizabalaga 11% (was 75%), Meslier 4%. Arrizabalaga's projection: 0.36 points (was 2.8).
- The step's target for Arrizabalaga was below 10%. Raya's own chance is 86%, so 15% is left for the backups.
- The club rule alone does not lower the error on past seasons. Past seasons have no FPL flags, so the back-test treats injured new signings as bench players.
- Another keeper rule was tested: all keepers scaled together. It is better on average, but gives Arsenal's backup 25%. It is a candidate variant.

### The tests
The tests add 17 cases. All 546 tests pass.
- A run at a new club is no absence; at his own club it is. A flag still makes one. An unknown club continues the spell.
- Arrizabalaga's history: no absence with the club rule, absences without it.
- The club rule uses only earlier matches.
- Spells, club names (past and this season), and the club in the observations.
- One keeper per match: the first keeps his chance; the others share the rest; the minutes split stays.
- A flagged-out first keeper: the backups share his place. A capped backup stays at his cap.
- Outfield players, a team's only keeper and rows with no team do not change. Teams and gameweeks stay separate.
- The keepers' limit from real minutes.
- The full model with two keepers per club: each club adds up to at most the limit; the starter stays above 80%.
- The check's keeper rules (OK and PROBLEM), the keeper table, and the "few minutes" list with its reasons.
- The movers' labels in the back-test, and the back-test's keeper rule.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| A new keeper signing starts | He has a low chance while the old No. 1 keeps his. His projection is too low. | Watch list: the January window and GW1 of 2027/28. Test "all keepers scaled together" as a variant. |
| A first-choice keeper is fit but the formula is unsure | His backup gets a visible share, for example 11%. | After GW13, compare fit keepers' real play with their chance (watch list). |
| A club's name changes in FPL | Past and present matches of that club look like two clubs. Players there look like movers. | Step 2b's club names follow FPL's newest name, so this is rare. Check the club names after each summer. |
| The weights are old | The model refuses them: "made with other settings". | Run `python -m src.fpl.model.minutes.tune --save`. |

## Step 3d: points engine

Step 3d gives the one number the system is built on: projected FPL points for each player in each remaining match.
It uses team goals (step 3a), minutes (step 3b) and player rates (step 3c), and FPL's own scoring rules.
A job saves the projections before each deadline. After the deadline they never change: the Track record (step 4) compares them with the real points.

| Part | File | What it does |
|---|---|---|
| Rules | `src/fpl/model/points/scoring.py` | Holds FPL's scoring rules. Scores real match stats, to test the rules. |
| Engine | `src/fpl/model/points/engine.py` | Joins the three inputs. Gives the points per minute bucket and per part. Makes the value table. |
| Variants | `src/fpl/model/points/variants.py`, `config/variants.json` | Lists the active variants and their settings. Checks the list. |
| Job | `src/fpl/model/points/save.py`, `.github/workflows/projections.yml` | Saves each variant's projections before each deadline. Writes nothing after it. |
| Hand examples | `src/fpl/model/points/examples.py` | Five examples, calculated by hand. The engine must match them. |
| Back-test | `src/fpl/model/points/backtest.py` | Makes projections at past deadlines. Compares them with the real points, FPL's number and a baseline. |
| Tuning | `src/fpl/model/points/tune.py` | Repeats the test of the settings. Saves nothing. |
| Check | `src/fpl/model/points/check.py` | Runs the tests on the real data. Gives OK, PROBLEM or INFO per rule. |
| Tests | `tests/model/points/` | Check every part with a small fake world. |

### The tables and files
| Output | One row per | What it shows |
|---|---|---|
| projections | player per remaining match | The chance of each minute bucket. The expected points of each part. The points if he plays 1–59, 60–89 or 90 minutes. The total (xpts). |
| `data/projections/<variant>/gwNN.csv.gz` | the same | The projections of one variant, saved before the GW NN deadline. Frozen after it. |
| value | player | Points to GW38. The replacement (the best cheap regular starter). Points per extra £m, also with captain points. |

Example (29 Nov 2026, GW13): Haaland 4.98 points (Leeds at home), Rogers 4.97, Wirtz 4.63.

### Flow
```mermaid
flowchart TD
    A[Team goals and clean sheets<br/>step 3a] --> D[One row per player<br/>per remaining match]
    B[Minute chances<br/>step 3b] --> D
    C[Player rates<br/>step 3c] --> D
    D --> E[Points if he plays<br/>1-59, 60-89 or 90 minutes]
    E --> F[FPL's scoring rules<br/>per position]
    F --> G[Weight each bucket<br/>by its chance]
    G --> H[Parts add up to xpts]
    H --> I{Last 24 hours<br/>before a deadline?}
    I -- yes --> J[Save one file per variant]
    I -- no --> K[Save nothing]
    J --> L[Frozen after the deadline<br/>step 4 compares it]
    H --> M[Value: points per extra £m]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Rows | Gives each player his club's matches in each remaining gameweek. | A double gameweek gives two matches. A blank gameweek gives none. |
| Minute buckets | Gives the points for 1–59, 60–89 and 90 minutes. | FPL's points jump at 60 minutes. A clean sheet needs 60 minutes. |
| Goals and assists | Team goals × his share × his minutes. | Step 3a knows the opponent. Step 3c knows the player. |
| Clean sheets and goals conceded | The chance that the opponent scores 0, 1, 2 ... while he is on the pitch. | Defenders lose a point per 2 goals conceded, at any minutes. |
| Saves, bonus, cards | Rates per 90 × his minutes. | They add or take away points. |
| Bucket factors | Substitutes get more xG and cards per minute, and half the bonus. | Step 3c measured this in past seasons. It makes each bucket right. |
| Value | Compares each player with the best cheap regular starter at his position. | It shows which expensive players are worth their price. |
| Variants | Each variant is the engine with its own settings, in one file. | A change is tested next to main. A running variant never changes. |
| Job | Saves the files in the last 24 hours, refreshes them in the last 3 hours, then stops. From step 5b: only after a good collector run, and a refresh must pass the sanity rule. | The Track record needs projections that were made before the deadline. |
| Scoring test | Scores every saved match with the rules. Compares with FPL's real points. | It proves the rules are FPL's rules. |
| Hand examples | Five players calculated by hand. | They prove the engine does the sums right. |
| Back-test | Projects each past gameweek at its deadline. | It shows how good the projections would have been. |

### What the data showed (29 Nov 2026)
- **FPL takes a point per 2 goals conceded at any minutes.** The plan said only at 60+ minutes. With that, 95 to 113 matches per past season did not match FPL. With "any minutes", all 113,888 matches match.
- **The past-season source saved FPL's projection after each gameweek.** It "knows" the result. So the back-test uses FPL's number saved for the previous gameweek: it uses only data from before the deadline.

### Back-test result (29 Nov 2026)
Each gameweek projected at its deadline, against FPL's real points in that gameweek. Average error: points per player per gameweek. Lower is better.

| Season | Engine | Baseline: his average this season | FPL's number |
|---|---|---|---|
| 2023/24 | 0.957 | 1.018 | 1.113 |
| 2024/25 | 1.000 | 1.058 | 1.142 |
| 2025/26 | 0.999 | 1.066 | 1.174 |
| 2026/27 (GW1–11) | 1.186 | 1.277 | from GW13 |

- The engine beats the baseline and FPL's number in every season. (FPL's column uses the rows where the source has a number.)
- Calibration: players projected 4–6 points scored 4.7 on average. FPL's number: players given 6–8 scored 3.5.
- This season's error is higher: the repo has no player codes yet. The next daily file adds them.

### The tests
The tests use a fake world with 4 clubs, a double gameweek, a blank gameweek and a postponed match. They check 84 cases. No test reads the real `data/`.

- Rules (15 cases): appearance, goals, clean sheets, goals conceded at any minutes, saves, cards, defensive points, the Poisson sums, the comparison with FPL's settings.
- Engine (19 cases): the five hand examples, the double gameweek, a player who does not play, the 60-minute rules, the parts add up, the settings, the next deadline, no look-ahead.
- Value (4 cases): the replacement, points per extra £m, below the floor, captain share.
- Variants (8 cases): the repo's file, two variants, max 4 active, exactly 1 main, names, missing settings.
- Job (16 cases): when to save, keep, refresh and stop; two variants save two files; nothing after the deadline, also when a run ends after it.
- Back-test (8 cases): the errors, the calibration rule, the baseline uses only earlier gameweeks, FPL's number from the right list, the previous gameweek's number.
- Check (14 cases): each rule gives OK, PROBLEM or INFO in the right cases; a broken input step is a PROBLEM line, not a crash.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| The job did not run before a deadline | No file for that gameweek. The step 3d check shows INFO or no line for it. | Before the deadline: Actions > Save projections > Run workflow. After the deadline the gameweek is lost: do not make it by hand. |
| An input step breaks | The job's run is red. The check shows PROBLEM "Current table: the engine does not run". | Ask Claude to look at the failing step. |
| FPL changes its scoring rules | The check shows PROBLEM "Scoring rules" (real points or FPL's settings). | Ask Claude to update `scoring.py`. A rule change starts a new variant only if the chat decides so. |
| A step 3a, 3b or 3c back-test changes | The check shows PROBLEM "Back-test: it does not run". The job still works. | Ask Claude to update `backtest.py` (see "Exception to the contract rule" in the step file). |
| Someone edits main's settings | The projections change without a new name. | Never edit a running variant. Add a new variant instead (`config/variants.json`). |
| FPL's `ep_next` beats the engine | From GW13: the check's line "Back-test against FPL" turns to INFO "FPL's projection is better". | Wait 3 to 6 gameweeks. Then review with the Track record (step 4). |

## Step 3d.1: ranges and confidence labels

Step 3d.1 adds a range and a confidence label to every projected match. The projected points (xpts) do not change.
No model is perfect: even a perfect model knows only the average. The range shows the luck. The label shows how much data the number stands on.

| Part | File | What it does |
|---|---|---|
| Simulation | `src/fpl/model/points/ranges.py` | Plays each match 2,000 times. Gives the spread, the 10th, 50th and 90th percentile, and the chance of 6+ points. |
| Bonus table | `src/fpl/model/points/bonus.json` | How often a player gets bonus after a goal, an assist or a clean sheet, by position. From past seasons. |
| Labels | `src/fpl/model/points/confidence.py` | Gives high, medium or low, and the reason. |
| Label inputs | `src/fpl/model/minutes/model.py` | Step 3b's table now also says: his matches in the history, and his absence. |
| Engine and job | `engine.py`, `save.py` | Add the new columns. The job saves them. Files saved before stay as they are. |
| Check | `check.py`, `backtest.py` | Test the ranges and labels on past gameweeks. |

### Flow
```mermaid
flowchart TD
    A[Projected match<br/>step 3d] --> B[Draw each club's goals<br/>one draw per club per match]
    B --> C[Draw his minutes bucket]
    C --> D[Draw his goals and assists<br/>from his team's goals]
    C --> E[Draw goals conceded<br/>while he is on the pitch]
    D --> F[Draw bonus:<br/>goals bring bonus most]
    E --> F
    F --> G[Add saves, defensive points, cards]
    G --> H[2,000 draws]
    H --> I[Spread, p10, p50, p90,<br/>chance of 6+ points]
    H --> J{Mean of draws<br/>= xpts?}
    J -- no --> K[Check: PROBLEM]
    A --> L[Label rules]
    L --> M[high, medium or low,<br/>and the reason]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Team first | Draws each club's goals once per match. All its players use the same draws. | A clean sheet helps a whole defence. The optimizer needs this for team totals. |
| Player draws | Draws minutes, goals, assists, conceded goals, saves, defensive points and cards with the engine's chances. | The mean of the draws stays the engine's number. |
| Bonus follows returns | A goal brings bonus most often. Each player's chances are fitted to his own bonus rate. | Without it, the spread was 9% too small. |
| Summary | Spread, 10th, 50th and 90th percentile, chance of 6+ points. | The dashboard and the optimizer need them. |
| Labels | Low: new player, out or just back, or few minutes. Medium: rotation. Else high. | A low number deserves less trust. |
| Old files | Files saved before this step have no ranges. They stay valid. | Saved files never change. |

### The labels
| Label | Reason | When |
|---|---|---|
| low | new player | He has no match in the history. |
| low | absence | He is out now, or this is one of his first 3 matches back. |
| low | few minutes | Fewer than 450 minutes in the history, and a 20%+ chance to play. |
| medium | rotation | A 30% to 70% chance of 60+ minutes. |
| high | – | Everything else. |

Example (30 Nov 2026, GW13): Haaland 5.2 points, range 1–13, 42% chance of 6+, high.
Saka (back on 20 Dec): GW16 4.6 points, range 0–12, low (absence).

### What the back-test showed (90,460 past player-matches)
- The mean of the draws equals xpts (gap 0.0002 points).
- Points are whole numbers, so the range holds about 93% of outcomes, not 80%. Real points fell inside it 93.4% of the time.
- 11 of 12 groups (position × label) match. Rotation forwards do not: 87.6% inside, floor 88.1%. The engine projects them 9% too low.
- The chance of 6+ points: 7.2% predicted, 7.0% real. Every group matches.
- Low has more error than high at the same projected points (1.96 against 1.87).
- Top players (3+ points) score above the range more often than the model says. That is the planned top-end challenger variant.

### The tests
New tests use fake rows. They check: the mean of many draws is xpts (four hand examples); bonus follows goals; teammates share clean sheets;
a player scores only his team's goals; a player who does not play gets 0–0; the ranges repeat with the same inputs; every label rule;
the new columns in the table and the job's files; old files stay valid; each check rule gives OK or PROBLEM in the right cases; step 3b's label columns.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| A part is drawn wrong | The check shows PROBLEM "Ranges: the mean of the draws". | Ask Claude to look at `ranges.py`. |
| The ranges are too narrow or too wide for a group | The check shows PROBLEM "Ranges (back-test), <group>". | Find the cause: often the engine's mean, not the range (as for rotation forwards). |
| The labels stop meaning anything | The check shows PROBLEM "Confidence labels". | Change the limits in `confidence.py`. |
| New past seasons are saved | The check shows INFO "Bonus table". | Run `python -m src.fpl.model.points.tune --bonus`. |
| The job is slower | The save job takes about 7 seconds more. The dashboard's first load too. | Nothing, unless the job nears its 15-minute limit. |

## Step 4: track record

Step 4 shows how good the projections were, and where they were wrong.
It compares each projection with FPL's real points, and with two benchmarks: FPL's own projection (`ep_next`) and the player's season average.
There are two records, and they never mix:
- **Live:** the projections that step 3d's job saved before a real deadline. This is the true record. It starts with GW13.
- **Back-test:** projections made afterwards for past gameweeks, with only the data from before each deadline. It fills every table now.

| Part | File | What it does |
|---|---|---|
| Rows | `src/fpl/record/rows.py` | Reads the saved files and step 3d's back-test. Joins each projection to the real points. |
| Tables | `src/fpl/record/metrics.py` | Makes the errors table, the miss reasons and the tables per gameweek and per season. |
| Luck | `src/fpl/record/luck.py` | Compares goals with xG, assists with expected assists, and points with projected points. Gives a luck score and the chance of pure luck. |
| Hand example | `src/fpl/record/examples.py` | 10 players checked by hand. The errors table must match them. |
| Record | `src/fpl/record/__init__.py` | Builds the eight tables of one record. |
| Check | `src/fpl/record/check.py` | Prints both records in plain English. Gives OK, PROBLEM or INFO per rule. |
| Tests | `tests/record/` | Check every part with a small fake world and fake saved files. |

### The tables
| Table | One row per | What it shows |
|---|---|---|
| errors | player per gameweek | Projected and real points, the error, the minute bucket (most likely and real), the reason for the miss, the luck split by part. |
| summary | gameweek, season and all seasons | Average error, typical error, bias, top-10 hit rate, FPL's error on the same rows. |
| variant_comparison | challenger per season | Its error against main's on the same rows. The number of gameweeks it was better. Its calibration. |
| calibration | projection group | Average projected and real points. 2-point groups, and 1-point groups above 3 points. |
| pick_quality | gameweek and ranking | The average real points of the top 5, 10 and 20: by our projection, by FPL's number, by the season average. |
| bias_by_position | position | Average error and bias of GK, DEF, MID and FWD. |
| biggest_misses | the 10 largest errors per gameweek | Projected, real, the reason. |
| luck | player per season | Goals − xG, assists − expected assists, points − projected, each with a luck score. |

Every table has the columns record ("live" or "backtest"), variant and season.

### Flow
```mermaid
flowchart TD
    A[Saved projection files<br/>step 3d job] --> B{Saved before<br/>the deadline?}
    B -- no --> X[Left out:<br/>PROBLEM line]
    B -- yes --> C{Results saved?}
    C -- no --> W[Wait: INFO line]
    C -- yes --> D{Same matches as<br/>the real schedule?}
    D -- no --> Y[Left out:<br/>INFO line]
    D -- yes --> E[Live rows]
    F[Step 3d back-test<br/>past gameweeks] --> G[Back-test rows,<br/>one set per variant]
    H[Real points, FPL's number,<br/>season average: step 2] --> E
    E --> I[Live tables]
    G --> J[Back-test tables]
    I --> K[Check: both records,<br/>live against back-test]
    J --> K
    K --> L[Dashboard, step 5]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Saved files | Reads each variant's files. Uses only rows for the file's own gameweek. | That is the projection made at that deadline. |
| Proof of time | Uses a file only if its save time is before the deadline. | A file made after the deadline could know the result. |
| Real schedule | Leaves out a player-gameweek whose match moved after the deadline. | The frozen file has the old schedule. A missing match is not a model error. |
| Results | Joins each projection to the real points, minutes, goals, xG, assists and xA. | These are the facts to compare with. |
| Benchmarks | Adds FPL's number from the list before the deadline, and the season average. | A model is only useful if it beats simple rules. |
| Miss reasons | Gives each row one reason: injury, minutes, or the part of the points that differs most (step 4.1). | It shows which part of the model to improve. |
| Luck split | Splits each points gap into minutes, goals, assists, clean sheets, bonus and other. | It shows where the points came from. |
| Tables | Makes the measures per gameweek, per season and overall. | The dashboard shows them. |
| Variant comparison | Compares each challenger with main on the same rows. | A fair test needs the same players and gameweeks. |
| Luck table | Gives each player's gap, luck score and how rare the gap is. | It shows which hot streaks will probably fade. |
| Repeat test | Compares the first and second half of past seasons. | Skill repeats. Luck does not. |
| Check | Prints both records and the rules. | You see in one place that the record is complete and fair. |

### Rules that keep the record fair
- A projection counts only if its file was saved before the deadline. Step 4 never changes a saved file.
- Live and back-test rows never mix. Each record makes its own tables. A record that gets the other record's rows stops with an error.
- "Better in a gameweek" uses the typical error. The average error favours low projections, because most players score 0 or 1.
- Rankings are compared on the same players in the same gameweeks.

### What the data showed (29 Nov 2026)
- **The planned order of the miss reasons had a dead rule.** A player with a 75%+ chance to play always has a playing bucket as his most likely bucket. So "minutes" caught every injury first. Injury now comes first.
- **FPL gives about 1.4 assists per xA.** It also counts rebounds and won penalties. Raw xA would make almost every creative player look lucky. The luck table uses expected assists: xA × the season's ratio.

### Back-test result (29 Nov 2026, main)
| Season | Average error | FPL's error (same rows) | Top 5 picks: ours | FPL's | Season average |
|---|---|---|---|---|---|
| 2023/24 | 0.957 | 1.113 | 5.71 | 4.65 | 4.90 |
| 2024/25 | 1.000 | 1.142 | 6.30 | 5.15 | 5.21 |
| 2025/26 | 0.999 | 1.174 | 5.70 | 4.44 | 5.22 |
| 2026/27 (GW1–11) | 1.186 | from GW13 | 5.69 | from GW13 | 3.44 |

- Our top 5 scored about 1 point more per player than FPL's top 5 and the season average's top 5.
- Top end: players projected 5–6 points scored 6.00 (projected 5.34). The top is a little low.
- Why we missed (step 4.1 rules): goals 30% of the error, minutes and rotation 21%, clean sheets 21%, assists 9%, injury after the deadline 9%, goals conceded and cards 7%, the rest 4%. Other 0%.
- Repeat test: 1% of a goals gap repeats, 13% of an assists gap, 8% of a points gap. Most of it is luck.

### The tests
The tests use a fake world: 4 clubs, saved files for GW1 to GW4, a double gameweek, a blank gameweek and a match that moved after the deadline. They check 57 cases. No test reads the real `data/`.

- Tables (24 cases): buckets, the reasons in order, double gameweeks, the luck split adds up, the hand example, the top-10 hit rate with ties, the summary rows, calibration groups, the comparison on shared rows only, pick quality on the same players, misses.
- Luck (8 cases): the Poisson sums, the step file's example (+1.8), the chance against 200,000 random replays, the count beyond ±2 against a simulation, expected assists, the luck table, the repeat test finds luck and skill.
- Live record (12 cases): only the file's own gameweek counts, a double gameweek, FPL's number and the season average, a late file, a file with no meta file, a file waiting for results, a moved match, missing results and projections, two variants fill every table, the back-test with two variants, never mix.
- Check (13 cases): each rule gives OK, PROBLEM or INFO in the right cases; the full report prints both records.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| A saved file has no proof of its save time | The check shows PROBLEM "no proof of a save before the deadline". The file is left out. | Do not edit the file. Ask Claude to look at the step 3d job. |
| GW13's results are late | The check shows INFO "saved files wait for their results". | Nothing. The record fills when step 1 saves the gameweek. |
| A match moves after a deadline | The check shows INFO "player-gameweeks are left out". | Nothing. Those players were projected for a match that did not happen then. |
| The live error is much higher than the back-test's | The check shows PROBLEM "the live path and the back-test path differ". | Ask Claude to compare the inputs of the job and of step 3d's back-test. |
| An input step changes its back-test | The check shows INFO "the projection of N players changed" for the hand example. | Ask Claude to update `examples.py` with the new projected points. The rules still hold. |
| Step 3d's back-test breaks | The check shows PROBLEM "step 3d's back-test does not run". The live record still works. | Ask Claude to look at step 3d's back-test. |

## Step 4.1: why we missed, and accepted check lines

Step 4.1 makes two small changes. Each miss now names the part of the points that went wrong. And a check can accept a known PROBLEM line until a re-test date.

| Part | File | What it does |
|---|---|---|
| Part gaps | `src/fpl/record/metrics.py` | For each part of the points, the real points − the projected points. The parts add up to the miss. |
| Miss reasons | `src/fpl/record/metrics.py` | Gives each miss one reason: injury, minutes, or the part with the largest gap. |
| Reasons rule | `src/fpl/record/check.py` | Checks that "other" holds less than 10% of the error. |
| Dashboard card | `app/record_view.py`, `app/render.py` | Shows one bar per reason, largest first. |
| Accepted lines | `config/accepted.json` | Lists the PROBLEM lines that are accepted for now, with the reason and a re-test time. |
| Helper | `src/fpl/accepted.py` | Turns an accepted line into INFO until its re-test time. Every check ends with it. |
| Tests | `tests/record/`, `tests/app/`, `tests/accepted/` | Check each reason, the card and the accepted lines. |

### Why we missed: the rules
1. The player had a 75%+ chance to play and played 0 minutes: **Injury after the deadline**.
2. He played 0 minutes: **Minutes and rotation**. All his parts are 0 because he did not play.
3. Else the part with the largest gap in the direction of the miss. If we projected too high, the part that fell most short. If too low, the part that gave most extra.
   The parts: minutes (appearance points), goals, assists, clean sheets, goals conceded and cards, defensive contributions, bonus, saves.
4. **Other:** a gap that no part explains. In a double gameweek, the appearance, saves, goals-conceded and defensive points cannot be split by match. They go to "other".

Example: Declan Rice, GW20 of 2025/26. Projected 2.68, scored 17 (two goals from 0.53 xG). His goals part gave 9.64 points more than projected. Reason: Goals.
Before step 4.1 the old rules put 52% of the error under "Cards and other".

### Accepted check lines: the rules
- An entry names the check, the exact start of the PROBLEM line, the date accepted, the reason, and a re-test date or gameweek.
- Before the re-test time, the line shows as INFO: "Accepted until ...", with the reason and the original line.
- After the re-test time, the line is a PROBLEM again. It says that the time has passed.
- A PROBLEM line that does not start with an accepted rule always shows.
- An entry whose line no longer shows gives an INFO line. Remove the entry after the re-test.
- The first entry: the minutes check's 80–90% group (91%, limit 90%). Accepted on 29 Nov 2026, until GW15's results are saved.

### Flow
```mermaid
flowchart TD
    A[A scored player-gameweek] --> B{75%+ chance<br/>and 0 minutes?}
    B -- yes --> I[Injury after the deadline]
    B -- no --> C{0 minutes?}
    C -- yes --> M[Minutes and rotation]
    C -- no --> D[Gap per part:<br/>real − projected points]
    D --> E[The largest gap in the<br/>direction of the miss]
    E --> F[Goals, clean sheets, minutes,<br/>assists, ... or other]
    I --> G[Track record tables<br/>and dashboard card]
    M --> G
    F --> G
    H[A check's rule lines] --> J{PROBLEM line that starts<br/>with an accepted rule?}
    J -- no --> K[Unchanged]
    J -- yes --> L{Re-test time passed?}
    L -- no --> N[INFO: accepted until ...]
    L -- yes --> O[PROBLEM again:<br/>re-test it]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Part gaps | Gives real − projected points for each of step 3d's eight parts. | A miss is the sum of the parts. The largest part explains most of it. |
| Direction | Uses only parts that push the same way as the miss. | If he scored more than projected, a missed clean sheet is not the reason. |
| 0 minutes | Always "minutes" (or "injury" with a 75%+ chance). | With 0 minutes, no part could score. The cause is the minutes. |
| Double gameweeks | Keeps only the parts that add up over two matches. The rest is "other". | The minutes per match are not saved, so some parts cannot be split. |
| Reasons rule | PROBLEM if "other" holds 10% or more of the error. | A large "other" means the reasons explain too little. |
| Bar list | One bar per reason, largest first, one colour. | Nine reasons in one stacked bar would give thin slices and nine colours. |
| Accepted file | One list for all checks, with a reason and a re-test time. | A check that is always red cannot show a new problem. |
| Helper | Prints the lines and the result for every check. | One rule for every check. The collector's check can use it: it needs no extra package. |

### Result (30 Nov 2026, back-test, main)
| Reason | Share of the error |
|---|---|
| Goals | 30% |
| Minutes and rotation | 21% |
| Clean sheets | 21% |
| Assists | 9% |
| Injury after the deadline | 9% |
| Goals conceded and cards | 7% |
| Defensive contributions | 2% (5% since 2025/26) |
| Bonus | 1% |
| Saves | 1% |
| Other | 0% |

- "Minutes and rotation" fell from 37% to 21%. The old rule named every change of minute bucket "minutes", also 85 minutes instead of 90.
- The minutes check now reports "all checks OK". The accepted group shows as one INFO line.

### The tests
- Reasons (19 cases): each part can be the reason, the two fact rules come first, the direction of the miss, equal gaps, no error, double gameweeks, the parts add up, the hand example adds up.
- Check (1 case): the rule for "other" gives OK and PROBLEM.
- Dashboard (1 case): the card lists the used reasons, largest first.
- Accepted lines (24 cases): INFO before the date and PROBLEM after it; the same by gameweek; a new PROBLEM still shows; another check is not touched;
  an entry whose line is gone; broken files; the exit code; the repo's file; every check ends with the helper.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| "Other" grows | The record check shows PROBLEM "'Other' holds x% of the error size". | Likely a double gameweek, or FPL changed a scoring rule. Run the step 3d check ("Scoring rules"). |
| An accepted line passes its re-test time | The check shows PROBLEM with "that time has passed. Re-test it". | Re-test it. Then fix it, or ask the chat to accept it again with a new date. |
| The text of an accepted line changes | The PROBLEM line shows again, and INFO "Accepted line not seen". | Update the rule in `config/accepted.json` to the new start of the line. |
| `config/accepted.json` is broken | Every check shows PROBLEM "Accepted lines: config/accepted.json: ...". | Fix the file. The data is safe: the collector saves its files before its check runs. |

## Step 4.2: the live scoreboard

Step 4.2 gives each scored gameweek four measures: ranges, the error by outcome band, top-20 picks and the captain.
With a bar (`config/bar.json`), it also gives pass or fail. GW13 is the first live gameweek: the first clean test (risk R4).
Since step 4.6 (6 Dec 2026) the bar's captain total rule is data (`total_rules`) and the code works it out: see "Step 4.6".

| Part | File | What it does |
|---|---|---|
| Scoreboard | `src/fpl/record/scoreboard.py` | Makes the five tables from step 4's rows and errors. Reads the bar. |
| Expected share | `src/fpl/record/shares.py`, `range_shares.json` | Gives the share of the simulation inside each range, for rows that do not have it. |
| Rows | `src/fpl/record/rows.py` | Carries each row's range, label and expected share. |
| Check | `src/fpl/record/check.py` | Six new rule lines, and the scoreboard in the report. |
| Card | `app/record_view.py`, `app/render.py`, `app/streamlit_app.py` | The Scoreboard card at the top of the Track record tab. |
| Tests | `tests/record/test_record_scoreboard.py`, `tests/app/` | Hand-made gameweeks with a known top 20, captain, range and bar. |

### The four measures
| # | Measure | What it shows | Compared with |
|---|---|---|---|
| 1 | Ranges | The share of real points between p10 and p90, by position and label. The typical error of each label against "high" at the same projected points. | The simulation's own share (about 93%) |
| 2 | Outcome bands | The typical error for players who did not play, played and scored 2 or less, scored 3–4, and 5+. | FPL's number, the season average |
| 3 | Top 20 | The average real points per player of our 20 highest projections. Also as a share of the real best 20. | FPL's top 20, the season-average top 20, the real best 20 |
| 4 | Captain | Real points × 2 of our number 1. 0 if he did not play. | FPL's number 1, the season-average number 1, the best player |

### Rules
- **One pool per gameweek.** In a gameweek where half of the players or more have FPL's number, only those players count. Else all players, and no FPL column. Every ranking and every error uses the same pool.
- **Totals.** A season total uses the gameweeks with FPL's number, if the season has any. Else all its gameweeks. So ours, FPL's and the season average are on the same gameweeks.
- **Ties.** The lower player ID comes first, as in step 4.
- **Ranges** need a range: a file saved before step 3d.1 has none, and a double gameweek's sum has none. Those rows are left out of measure 1 only.
- **Expected share.** The back-test has the exact share for each row. A saved file does not. The live record reads it from a table: the simulation's average share per position and range, made once from the back-test.
- **The bar** is the chat's decision. Pass or fail is an INFO line, not a PROBLEM: it is a decision, not a fault. A broken bar file is a PROBLEM.
- **In-sample.** Main's settings were chosen on the back-test rows. So the check and the card mark the back-test "in-sample". The live record is the clean test.

### Flow
```mermaid
flowchart TD
    A[Step 4's scored rows<br/>live or back-test] --> B[Pool per gameweek:<br/>players with FPL's number]
    A --> C{Row has a range?}
    C -- no --> X[Left out of<br/>measure 1 only]
    C -- yes --> D[Expected share:<br/>exact, or the table]
    D --> M1[1 Ranges]
    B --> M2[2 Outcome bands]
    B --> M3[3 Top 20]
    B --> M4[4 Captain]
    M2 --> T[Totals: gameweeks<br/>with FPL's number]
    M3 --> T
    M4 --> T
    F{config/bar.json?} -- no --> I[INFO: no bar yet]
    F -- yes --> G[Each rule per gameweek:<br/>pass, fail or no data]
    M2 --> G
    M3 --> G
    M4 --> G
    G --> H[Bar total:<br/>pass, fail or open]
    M1 --> K[Check and the<br/>Scoreboard card]
    T --> K
    H --> K
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Pool | One set of players per gameweek for every ranking and error. | A fair comparison needs the same players. |
| Ranges | The real share inside p10–p90 per position and label, against the expected share. | Step 3d.1's ranges are only useful if they hold on new data. |
| Expected-share table | The simulation's share per position and range, from the back-test. | A saved file has the range, but not the share inside it. Points are whole numbers, so the share is 82% to 97%, not 80%. |
| Outcome bands | The error in OpenFPL's four groups. | Then we can compare with OpenFPL's paper in its own terms. |
| Top 20 | Our top 20 against FPL's, the season average's and the real best. | FPL is decided by about 30 players. The average error is mostly players who score 0–2 (risk R5). |
| Captain | Our number 1's points × 2 against the others' and the best. | The captain is the biggest single choice each week. |
| Bar | Each rule of `config/bar.json` per gameweek, then the total. | The chat decides before the results what counts as a pass (risk R4). |
| Card | Live first, back-test below it, marked in-sample. | The phone shows the deciding numbers first. |

### Back-test result (30 Nov 2026, main, in-sample)
Totals over the 79 gameweeks with FPL's number (past seasons: FPL's number saved for the previous gameweek, a weak benchmark).

| Measure | Ours | FPL | Season average | Best |
|---|---|---|---|---|
| Top 20 (points per player) | 4.73 | 3.95 | 4.14 | 10.77 |
| Captain (points per gameweek) | 15.5 | 12.2 | 13.0 | 34.7 |
| Typical error, all players | 1.91 | 2.18 | 2.06 | – |

| Real points | Players | Ours | FPL | Season average |
|---|---|---|---|---|
| Did not play | 33,232 | 0.75 | 0.91 | 0.90 |
| Played, 2 or less | 15,923 | 1.38 | 2.12 | 1.71 |
| 3–4 | 2,076 | 1.42 | 2.22 | 1.83 |
| 5+ | 4,666 | 5.67 | 5.78 | 5.78 |

- Our lead is in the low bands. For 5+ points we are only 0.11 better, and the average error is the same as FPL's (4.91). This is the top-end problem of risk R5.
- Our top 20 gets 44% of the best 20's points. FPL's past number gets 37%.
- Ranges (all 90,460 rows): 93.4% inside, 93.3% expected. Rotation forwards: 87.6%, below their floor (accepted in step 3d's check until GW20).
- Labels at the same projected points: low 1.96 against high 1.87; medium 2.72 against 2.67.
- OpenFPL's paper (one gameweek ahead, typical error): 0.82 for did not play, 1.29 for 2 or less, 1.52 for 3–4, 5.14 for 5+. Its seasons and players differ from ours, so this is a rough guide only.

### The tests
39 new cases with hand-made gameweeks (no real data), and 4 for the card:
- Top 20 and captain: a known order, FPL's reverse order, ties by player ID, a captain who did not play, the pool rule, totals with and without FPL's number, season "all".
- Outcome bands: OpenFPL's groups (0 minutes; −1 and 2 in "2 or less"), errors by hand.
- Ranges: a known share against the expected share, step 3d.1's limits, fewer than 50 rows, rows without a range, low against high at the same points.
- Expected-share table: the look-up and its fall-backs, the saved table, making it and comparing it.
- Bar: a missing, broken or wrong file; each rule test with margins; gameweek and total results (pass, fail, open; "no data" is not a pass); the table from hand-made gameweeks.
- Records and check: GW2's file without ranges and the double gameweek are left out of ranges; the back-test has the exact share; each check rule gives OK, PROBLEM or INFO in the right cases.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| Live ranges miss their share | The record check shows PROBLEM "Ranges (live, ...), FWD medium: x% inside". | Look at the group's errors. Usually the mean is off (step 3d.1). Fix it as a challenger, or ask the chat to accept the line with a re-test date. |
| Step 3d.1's simulation changes | The check shows PROBLEM "Expected-share table: it differs from the simulation's own share". | Run `python -m src.fpl.record.shares` (about 2.5 minutes) and commit the new table. |
| `config/bar.json` is broken | The check shows PROBLEM "Bar (config/bar.json): the file cannot be used". The card says the same. | Fix the file. The format is in `docs/steps/step-4.2-scoreboard.md`. |
| The bar fails | INFO "Bar, GW13 to GW18 ... FAIL". The card shows FAIL in orange. | Follow the bar's "on_fail" text: no new features; find the cause with step 4.3. |
| FPL's number is missing for a gameweek | The bar's rules show "no data". The gameweek counts as scored, not passed. | Check the collector's daily files for that gameweek. |
| The back-test tab is slow | The card says "loading" for about 3 minutes after new data. | Nothing. The ranges add about 40 seconds per variant. |

## Step 5: dashboard (version 1)

Step 5 is a web page with two tabs: Projections and Track record. It works on a phone.
It shows the numbers of steps 3d and 4. It makes no new numbers of its own, except three explanations (see "The three explanations").

| Part | File | What it does |
|---|---|---|
| Page | `app/streamlit_app.py` | Builds the page: the header, the two tabs, the filters, the tap-able table. |
| Data age and warnings | `app/freshness.py` | Reads the save times of the saved files. Gives the header's data age and the warning lines (risk R12). |
| Spot check | `app/spot_check.py` | Picks 3 random players and gives what the FPL site also shows (risk R7). |
| Players FPL hides | `app/selectable.py` | One rule for the page: FPL hides players with status `u`. Gives the "Owned" text (step 5.1). |
| Data | `app/sources.py` | Reads the outputs of steps 2, 3b, 3d and 4. Makes slow tables in the background and keeps them. |
| Projections tab | `app/projections_view.py` | The table rows, the value labels, the captain lines. The panel "How the number is built" moved to the Player page (step 11c, 4 Dec 2026). |
| Track record tab | `app/record_view.py` | The Scoreboard card (step 4.2), the key numbers, the charts, the luck table, the misses and the model comparison. |
| Look | `app/render.py`, `app/style.py`, `.streamlit/config.toml` | Turns the numbers into cards, tables and bars, with the colours and fonts of `docs/design.md`. |
| Packages | `app/requirements.txt` | Everything the model needs, plus Streamlit. The hourly jobs do not install it. |
| Tests | `tests/app/` | Check every element with a small fake world, and run the whole page. 92 tests. |

### What the page shows
| Tab | Element | Where the number comes from |
|---|---|---|
| Header | "Data updated after GWNN" | The newest gameweek with saved results (step 2). |
| Header | "Data saved 3 h ago" | The newest file the collector saved (see "Data age, warnings and spot check"). |
| Under the header | "Check the data": an orange banner, only when a save is missing or late | The save times of the saved files (see below). |
| Projections | Table: price, owned, the next 6 gameweeks, points to GW38, points per extra £m. Only players you can pick in FPL; a switch shows the others (step 5.1) | Step 3d's projections and its value rule, made from the newest data. "Owned": step 2's newest player list. |
| Projections | "How the number is built" for one player (step 11c: now on the Player page) | Step 3d's columns for the next gameweek, and step 3b's expected minutes. |
| Track record | Live or back-test, per season | Step 4's eight tables. |
| Track record | Scoreboard (step 4.2), at the top | Live first: top 20, captain, typical error, range, the bar, one row per gameweek, the error by real points. Then the back-test, marked in-sample. |
| Track record | Model comparison (only with 2+ active variants) | Step 4's variant comparison. "Better" = a lower typical error. |
| Track record | Luck table: "How rare" and the note under it | Step 4's luck table. The note counts the gaps under 10%, and how many luck alone gives (30 Nov 2026). |
| Track record | Spot check, at the end: 3 random players | Step 2's newest player list, fixtures and last gameweek's points. No model. Only players the FPL site lists, who played or are owned (step 5.1). |

### Flow
```mermaid
flowchart TD
    A[Open the page] --> B{Projections for this<br/>state of the data?}
    B -- yes --> C[Show them at once]
    B -- no, but older ones --> D[Show the older ones<br/>make new ones in the background]
    B -- none yet --> E[Wait about 15 seconds<br/>once per server start]
    C --> F[Projections tab]
    D --> F
    E --> F
    F --> G[Tap a player]
    G --> H[Panel: minutes, buckets,<br/>parts, total, comparison]
    A --> I{Back-test ready?}
    I -- yes --> J[Track record tab]
    I -- no --> K[Show 'loading', make it<br/>in the background, about 3 minutes]
    K --> J
    L[Live record: saved files<br/>with results, fast] --> J
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Projections now | Asks step 3d for the projections and the value table with the newest data. | Before a deadline they equal the saved file. After a deadline they are for the next gameweek. |
| Background work | Makes the slow tables once per state of the data, in the background. Shows the older tables meanwhile. | The back-test takes about 3 minutes with step 4.2's ranges. A page load must not wait for it. |
| Table | One row per player you can pick: owned, 6 gameweek cells, points to GW38, value. Sorted by points to GW38 or by owned (step 5.1). | The main view: who scores the most from now to GW38. |
| Cell colours | Four blues from light (below 3.5) to dark (7 and more). | You see the good weeks at a glance. |
| Opponent case | Lower-case when the match is worth more to him than his average match. | One rule for the table and the panel's fixture factor. |
| Value labels | "Below floor" in orange, "with captain" for the top 3 likely captains. | Shows which expensive players are worth their price. |
| Tap a player | The table sends the tapped player to the page. Step 11c: the tap opens his Player page. | The design asks for "Tap a player". |
| Panel | Tiles, minute buckets, parts, total, the points-per-minute comparison. | It shows why the number is what it is. |
| Track record | Key numbers, calibration, bias, why we missed, luck, biggest misses. | It shows how good past advice was. |
| Live or back-test | A switch. The live record shows first once it has results. | Step 4 says: label the back-test as a back-test. |
| Phone layout | Columns stack. Wide tables scroll inside their white box. | The design says it must work on a phone. |

### New code after a merge (30 Nov 2026)
Streamlit Cloud pulls each commit into the running app. It reloads only the files in `app/`. The modules in `src/` stayed old.
After step 3b.2's merge, the old minutes code read the new `weights.json` and refused it. Both tabs showed a red box.
`app/fresh.py` fixes this on each page load:
1. Make a fingerprint of the code: the .py and .json files in `src/`, `app/` and `config/`. Data files do not count.
2. Compare it with the fingerprint of the last page load in this process.
3. Same, or a new process: do nothing.
4. Changed: remove the project's modules from memory. The page's imports then read the new files.
5. Clear the slow tables. The old code made them.
6. Make the table again (step 5.1, 30 Nov 2026). It keeps its CSS until then, so a CSS change showed only after a reboot.

### "How rare" in the luck table (30 Nov 2026)
The column gives the chance that luck alone gives a gap this big or bigger. It is not the chance that luck explains the gap.
Many players are checked, so luck alone always makes some gaps rare. The note gives two counts:
1. Take every gap with 2+ xG (goals) or 2+ expected assists (assists).
2. For each gap, the Poisson curve gives the share of results under 10%. Add the shares: luck alone gives this many.
3. Count the gaps in the table under 10%. Show both counts.
On 30 Nov 2026: 78 gaps, about 9 under 10% by luck alone, 5 seen. So the top rows are the biggest gaps, not the worst finishers.

### The three explanations
These numbers are not in step 3d or step 4. Step 5 makes them from step 3d's columns.
- **Fixture factor.** His points in a full match in this match ÷ his average over all his remaining matches. His rates are the same in every match, so only the fixture changes the number. Above 1 = an easier match for him.
- **Form factor.** His points in a full match now ÷ in the projection saved about 4 deadlines ago, on the same matches. It shows how his recent matches moved the model. It shows "–" until a saved file from an earlier deadline exists (from GW14).
- **Points per minute method.** His points in a full match × his expected minutes ÷ 90. It is a straight line. Ours uses minute buckets, because FPL's points jump at 60 minutes.

### What the data showed (29 Nov 2026)
- The table: 674 players. Top to GW38: Haaland 111.3, Gabriel 110.6, Tavernier 102.8.
- Replacements: GK Walton (46.2 points, £4.4m), DEF Thomas (71.2, £4.0m), MID Schlager (58.2, £4.9m), FWD Delap (68.9, £5.3m).
- 81% of players are below the floor. Most are squad players who rarely start.
- Likely captains (MID and FWD): Haaland, Tavernier, B.Fernandes.
- The points-per-minute method is close for the top 100: ours is 0.05 points higher on average (−0.06 to +0.26). Substitutes get 1 appearance point and more chances per minute.
- Back-test (all seasons, main): average error ±1.00, bias +0.01, 1.6 of our top 10 in the real top 10, ours ±0.98 against FPL's ±1.13 on the same 56,241 player-gameweeks.
- Why we missed (before step 4.1): minutes and rotation 37%, injury after the deadline 9%, finishing luck 2%, cards and other 52%. Step 4.1: goals 30%, minutes 21%, clean sheets 21%, other 0%.

### How to open it
- On a computer: `pip install -r app/requirements.txt`, then `streamlit run app/streamlit_app.py`.
- On the web: Streamlit Community Cloud (see the step file, "Hosting"). The app reads the repo, so it shows new data after each collector run.

### The tests
92 tests with a small fake world: 7 players at 4 clubs, a double and a blank gameweek, and step 4's fake records with two variants. No test reads the real `data/`.
- Projections tab (13): sort and filters, double and blank gameweeks, the opponent case, value labels, captain lines, cell colours, the panel adds up, the form factor, names are escaped.
- Track record tab (9): the comparison needs two variants and counts gameweeks by the typical error, key numbers, the luck order and the 2+ rule, reasons, misses, bias, calibration, the live record before its first result.
- Data (8): the saved-file rule for the form factor, the fingerprint, the hourly key, the variants, and the background work (no waiting, old tables while new ones are made, errors).
- Page (6): the whole page runs and shows every element of the design; the search and the back-test switch work;
  fresh data shows its age and no banner; old data shows the banner; a failed data check shows a line, and the page still runs;
  the spot check shows and picks other players.
- Data age, warnings and spot check (29): see the next section.
- New code after a merge (4): the fingerprint follows code, not data; modules go only after a change; the page reloads before its imports.
- Players FPL hides and ownership (14): see "Step 5.1".

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| The first visit after the app wakes up | The page waits about 15 seconds ("Making projections …"). The back-test shows "loading" for about 3 minutes. | Nothing. Later visits are fast. |
| The app needs too much memory | Streamlit Cloud slows the app or stops it. The back-test needs about 470 MB at its peak. | Reboot the app in Streamlit Cloud. If it repeats, ask Claude to save the back-test tables in a job. |
| A step's table breaks | A red box: "The projections did not load" or "The track record did not load", with details. The other tab still works. | Run that step's check. Ask Claude to look at it. |
| The form factor shows "–" | The tile says "shows after the first saved deadline". | Nothing before GW14. After GW14: check that the job saved files in `data/projections/main/`. |
| New data does not show | The header shows an old gameweek, or an old "Data saved" age. After 30 hours the banner warns. | Streamlit Cloud reads the repo. Check that the collector ran. Reboot the app if needed. |
| Old code after a merge | A red box after a merge, for example "weights.json was made with other settings than model.py". | `app/fresh.py` reloads the code on the next page load. If the box stays: reboot the app at share.streamlit.io (⋮ next to the app, then Reboot). |

## Data age, warnings and spot check (plan item 9, 30 Nov 2026)

**Result:** the page shows how old the saved data is. It warns when a save is missing or late. It gives 3 players to compare with the FPL site.

Why: GitHub skips some timed runs and sends no alert (risk R12). All our checks are self-graded (risk R7). The FPL site is a yardstick that we did not make.

### What the page shows
| Where | What | Rule |
|---|---|---|
| Header | "Data saved 3 h ago" | The newest file the collector saved: a daily file, a deadline copy or a results file. |
| Under the header | "Check the data": an orange banner, one line per problem | The four rules below. It shows only when a rule is true. |
| End of the Track record tab | "Spot check": 3 random players | Price, flag, next opponent and last gameweek's points. "Pick 3 other players" gives new ones. Only players the FPL site lists, who played this season or are owned by 0.1%+ of managers (step 5.1). |

### The four warning rules
1. The newest daily player file is older than 30 hours.
2. A deadline passed, and main has no saved projection file for it. This counts from main's start gameweek (GW13).
3. The next deadline is less than 24 hours away, and its deadline copy or main's projection file is missing.
4. The next deadline is less than 2 hours away, and one of the two files is older than 6 hours.

A line from rules 1, 3 or 4 ends with the fix: run Actions › Collect FPL data, then Actions › Save projections, on GitHub.
Rule 2 has no fix. The deadline file is frozen.

### Why rule 4 starts 2 hours before the deadline
The request said "older than 6 hours" in all of the last 24 hours. But both jobs save one safety copy, then refresh it only in the last 3 hours.
So a 6-hour rule over 24 hours warns for about 15 hours before every deadline, also when all runs work. A warning that is usually false teaches people to ignore it.
The first hour of the refresh is a grace, because GitHub skips runs. From 2 hours before the deadline, a file older than 6 hours was not refreshed.
The page uses the same two windows as the jobs (24 hours, 3 hours). A test checks that they agree.

### Flow
```mermaid
flowchart TD
    A[Open the page] --> B[Read the save times<br/>of the saved files]
    B --> C[Header: Data saved N h ago]
    B --> D{Daily file older<br/>than 30 h?}
    B --> E{A passed deadline with<br/>no projection file of main?}
    B --> F{Next deadline<br/>less than 24 h away?}
    F -- yes --> G{Deadline copy or<br/>projection file missing?}
    F -- yes --> H{Less than 2 h away, and<br/>a file older than 6 h?}
    D -- yes --> W[Orange banner:<br/>one line per problem]
    E -- yes --> W
    G -- yes --> W
    H -- yes --> W
    W --> X[Run the two Actions by hand]
    A --> S[Spot check: 3 random players<br/>from step 2's tables]
    S --> T[Compare with the FPL site<br/>once a week]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Save times | Reads each file's save time: the gzip header, or `saved_at` in the meta file. Daily files use step 2's rule. | The checkout time of a file tells nothing. The header holds the real save time. |
| Data age | Shows the age of the newest collector file in the header. | `docs/design.md`: "Data age on every page." |
| Warning rules | Four rules. Each true rule gives one line, with the gameweek and the times. | Risk R12: skipped runs are silent. |
| Banner | An orange box under the header. It shows before the projections load. | A warning must not wait 15 seconds for the model. |
| No model | The checks read file headers and the deadline list only. | The warning must work when the model fails. |
| Spot check | 3 random players from step 2's tables. The same players until you ask for others. | Risk R7: a check by an outside yardstick. A reload must not change the players during a check. |

### How to do the spot check (once a week, about 2 minutes)
1. Open the Track record tab. Go to "Spot check" at the end.
2. Find each player on the FPL site.
3. Compare the price, the flag, the next opponent and last gameweek's points.
4. A price or a flag can differ when FPL changed it after the save time in the note. That is not a fault.
5. Write the result in the watch list (`docs/steps/README.md`, line "Spot check").

### The tests
29 tests with fake files from step 2's fake season. The clock is set in each test. No test reads the real `data/`.
- Daily file (3): fresh data gives no warning; exactly 30 hours is fine, 30 hours and 1 minute warns; no daily file warns.
- Passed deadline (4): a missing file warns; gameweeks before main's start need no file; two misses give one line; a meta file alone does not count.
- Last 24 hours (9): missing files warn; saved files do not; an old safety copy is fine until 2 hours before; a file not refreshed warns;
  a file younger than 6 hours is fine; no save time counts as missing; an incomplete deadline copy counts as missing; no projection file is needed before main's start; no window check after the last deadline.
- Header and banner (4): the newest save of three kinds; the age in words; the header; the banner escapes the text.
- One rule (3): the daily save time equals step 2's; the windows equal the jobs'; the check writes nothing.
- Spot check (6): random but the same for a seed; the flag in words; home, away, double and blank; the next gameweek; rows from step 2's tables; the card escapes names.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| GitHub skips the runs near a deadline | The banner: "GW13: the deadline is in 20 h, and the deadline copy is missing." | Run Actions › Collect FPL data, then Actions › Save projections. |
| A deadline passed with no projection file | The banner keeps the line for the rest of the season. | Nothing saves it now. Step 3e's rebuild can make it again. Then this rule must count a rebuilt file. |
| A daily file has no time in its header | Step 2's rule gives the next day 00:00. The age looks smaller. | The collector always writes the time. Check the file if an age looks wrong. |
| FPL moves a deadline | The page uses the deadline in the newest saved season file. A move after the last save shows late. | The collector saves a season file each day and in each deadline window. |
| The page stays open for hours | The age and the banner change only when the page runs again. | Reload the page, or tap anything. |
| The deadline list does not load | The banner: "The deadline list did not load …". The daily-file rule still works. | Run the step 2 check. |
| The spot check differs from the FPL site | A price, a flag or points differ. | Compare with the save time in the note first. Else report a data fault in the chat. |

## Step 3e: the spheres in code (30 Nov 2026)

Step 3e makes a missing live save repairable: every saved file records its code, and a missing file is made again by rule.

| Part | File | What it does |
|---|---|---|
| Boundary test | `tests/test_spheres.py` | Reads the imports of every file. Fails when a sphere imports a sphere it must not use. |
| Code version | `src/fpl/version.py`, `src/fpl/collect/collector.py`, `src/fpl/model/points/save.py` | Writes `code_version` (the checkout's commit) into both meta files. |
| Rebuild | `src/fpl/model/points/rebuild.py`, `.github/workflows/rebuild.yml` | Makes a missing live file again (fill), or checks a saved file (compare). |
| Track record | `src/fpl/record/rows.py`, `scoreboard.py`, `check.py` | Scores a valid rebuilt file. Counts a gameweek with no file as a fail. |
| Dashboard | `app/freshness.py`, `app/record_view.py`, `app/render.py` | No warning for a valid rebuilt file. Shows "rebuilt, data N h old". |
| Dry run | `--now` and `--data-dir` on the collector and the save job | One command for the merge check's dry run. |

### Rule 5 in short
- A passed deadline with no saved file is rebuilt. There is no choice after the results.
- The live commit is the newest commit on `main` before the deadline (first parent, committer time).
- The rebuild runs that commit's code on that commit's data, in a separate folder, with `as_of` = the deadline.
- A rebuild needs no deadline copy. Without one, it uses that commit's daily files. The meta records the data age.
- A rebuilt file never replaces a saved file. Nothing overwrites a rebuilt file.
- A gameweek with results and no saved or valid rebuilt file counts as a fail in the bar.

### Flow
```mermaid
flowchart TD
    A[Deadline passes] --> B{Saved file in<br/>data/projections?}
    B -- yes --> T[Track record scores it:<br/>source saved]
    B -- no --> C[Banner: run Actions ›<br/>Rebuild projections]
    C --> D[Fill mode: find the live commit<br/>newest main commit before the deadline]
    D --> E[Check that commit out<br/>in a separate folder]
    E --> F[Run its own code on its own data<br/>as_of = the deadline]
    F --> G{Old code works and<br/>the table is valid?}
    G -- no --> P[PROBLEM, nothing written]
    G -- yes --> H[Write data/rebuilt/...<br/>meta: commit, as_of, data age]
    H --> I{Meta meets rule 5?<br/>rebuilt, as_of, live commit}
    I -- yes --> R[Track record scores it:<br/>rebuilt, data N h old]
    I -- no --> N[INFO: not scored, with the reason]
    P --> M[Results saved: the bar<br/>counts the gameweek as a fail]
    N --> M
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Boundary test | Fails when data code imports the model, tracking or the dashboard, or model code imports tracking or the dashboard. | Data must never wait for the model (rule 1). A test keeps it true. |
| Code version | Both meta files get `code_version`: `git rev-parse HEAD` of the job's checkout, else "unknown". | With the code and the data of that commit, the file can be made again (rule 3). Not `GITHUB_SHA`: the save job checks out a newer commit. |
| Live commit | Walks `main`'s first-parent line back to the first commit before the deadline. | One meaning for "the code that was live" (risk review, point 2). A branch commit does not count; its merge does. |
| Fill mode | Rebuilds every gap from each variant's start gameweek, with that commit's variants and settings. | A skipped run in the 24 hours no longer loses the gameweek (risks R1, R12). |
| Compare mode | Makes a saved file again and prints the largest gap per column. Writes nothing. | Proves that same code and same data give the same file. |
| Rebuild job | Started by hand. Full git history. The same run group as the collector. Commits only `data/rebuilt/`. | Only one job writes rebuilt files, and never at the same time as the save job. |
| Track record | Adds `source` and `data_age_hours`. Scores a valid rebuilt file. A gameweek with no file fails the bar. | A gap must not keep the bar open or lift the totals (risk review, point 1). |
| Banner | A valid rebuilt file is not a warning. A gap says "run Actions › Rebuild projections". | The fix after a deadline is the rebuild, not a save run. |
| Dry run | `--now` and `--data-dir` on both jobs. | The merge check needs one standard dry run (risk review of the merge check). |

### Compare mode: why no `as_of`
- The save job reads every file in its checkout. It uses no `as_of`.
- Step 2 counts a gameweek's results only from the next deadline. So `as_of` = the save time hides the last gameweek's results.
- Seen on the dry run's data: with `as_of` = 1 Dec 17:00 the newest results are GW11. With no `as_of`, GW12.
- So compare mode uses no `as_of`. It sets the model's clock to the file's save time. Team ratings decay with time, so the clock matters.
  Since step 3e.1 it uses the model clock in the meta instead (`model_clock`). See "Step 3e.1".
- Fill mode uses `as_of` = the deadline. At the deadline, the last gameweek's results count, and no later file exists in the checkout.

### The dry run (merge check)
On a copy of `data/`, with the clock inside a deadline window:
1. Copy `data/` to a scratch folder.
2. Run the collector with `--now` (a UTC time in the window) and `--data-dir` (the copy).
3. Run the save job with the same `--now` and `--data-dir`.
4. Check: a new deadline copy, a saved or refreshed projection file, and `code_version` in both metas.
`--now` sets the job's clock: what to save, the save time and the deadline guard. The model still reads every file in the folder. The data still comes from FPL now.
Since step 5c the tests run this dry run on every pull request, with no network. See "Step 5c". The commands stay for a look at a chosen time.

### Results (30 Nov 2026)
- Dry run (job packages, a copy of `data/`): at 1 Dec 17:00 UTC the collector saved a GW13 deadline copy and the save job saved main's GW13 file (17,550 rows). At 18:00 it refreshed it. Step 1 and step 3d checks on the copy: OK.
- Fill on the real history (scratch clone, clock 1 Dec 19:00): GW13 from `776369f`, 17,550 rows, no deadline copy, data 38.0 h old.
- Compare (scratch clone, a save at real time): largest `xpts` gap 0.00000028 points. Ranges and labels equal on all 17,550 rows.

### The tests
- Boundary: the real tree has no break; hand-made files with 5 kinds of break are found; allowed imports are not.
- Code version: both meta files hold the checkout's commit; "unknown" outside git; `--now` and `--data-dir` reach both jobs.
- Rebuild (a hand-made git repo with a tiny fake model): the live commit (a commit at and 1 second after the deadline, a merged branch), fill with and without a deadline copy, every gap and only gaps, never an overwrite, no change to `data/projections/`, old code that fails, a broken table, compare with its clock, an older file without a commit, the job file.
- Track record: a valid rebuilt file is scored as "rebuilt"; another commit, another `as_of` or a saved file leave it out (INFO); no git history; a missing gameweek fails the bar; the check lines; the card's text.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| No run in the 24 hours before a deadline | The banner: "the deadline passed with no saved or rebuilt projection file". | Run Actions › Rebuild projections (mode fill). |
| The rebuild job is cancelled | Before step 5b: a new timed run took its place in the run group. Since step 5b (`queue: max`) it waits instead. | If it still shows "cancelled", start it again. |
| The old code fails on its own data | The job is red: "PROBLEM: main, GWN: the code at abc1234 failed: ...". Nothing is written. | Do not patch old code. The gameweek counts as a fail once its results are saved. |
| A rebuilt file breaks rule 5 | The step 4 check: INFO "the rebuilt file ... is not scored", with the reason. | Find out who wrote it. Only the rebuild job writes `data/rebuilt/`. |
| The packages changed since the live commit | The rebuild prints INFO "requirements.txt differ". | The rebuild used today's packages. Run compare on a saved file of that time to see the effect. |
| No full git history (a shallow clone) | The step 4 check says the code version was "not checked here". | Run the check in a full checkout (Actions, or `git fetch --unshallow`). |
| Compare shows a gap | PROBLEM: "the rebuilt file differs", with the largest gap per column. | Same code and data should give the same file. Look for a new random part or a clock read in the model. |


## Step 3e.1: one model clock per save (1 Dec 2026)

Each save runs the whole model on one fixed clock and writes it in the meta file. So compare mode makes the same file again, ranges included.

### Why
- The model reads "now" in four places: team strength, player rates, minutes, and the points engine.
- Before this step, one save read the clock four times, at slightly different moments. The meta did not record any of them.
- Compare mode set the clock to `saved_at`. That is the write time, later than the model's run.
- Team ratings decay with time, so the inputs moved by about 0.0000003. The simulation's draws follow the inputs, so many draws changed.
- Found on the first real compare (GW13): `xpts` replayed (gap 0.00000033), the ranges did not (`xpts_sd` up to 0.44, p10 to p90 by 1 to 2 points).

| Part | File | What it does |
|---|---|---|
| Model clock | `src/fpl/model/clock.py` | Gives the model's "now": the fixed clock during a save, else the real clock. |
| Four readers | `teams/model.py`, `rates/model.py`, `minutes/model.py`, `points/engine.py` | Each asks the model clock when it gets no `as_of`. |
| Save job | `src/fpl/model/points/save.py` | Fixes the clock at the run's start. Writes `model_clock` in each meta. |
| Rebuild | `src/fpl/model/points/rebuild.py` | Fill: the clock is the deadline. Compare: the clock is the meta's `model_clock`. |

### Flow
```mermaid
flowchart TD
    A[Save job starts] --> B[Fix the model clock:<br/>its now, rounded down<br/>to the whole second]
    B --> C[Teams, rates, minutes, points engine<br/>all read this one clock]
    C --> D[Each variant: projections<br/>and ranges]
    D --> E{Real clock at the write:<br/>before the deadline?}
    E -- no --> F[Write nothing: frozen]
    E -- yes --> G[Write the file. Meta: saved_at,<br/>code_version, model_clock]
    G --> H[Compare mode, later]
    H --> I{model_clock<br/>in the meta?}
    I -- yes --> J[Replay at model_clock.<br/>Every column must match]
    I -- no: saved before 3e.1 --> K[Replay at saved_at.<br/>xpts and labels judged.<br/>Ranges: INFO]
    J -- match --> OK[OK]
    J -- differ --> P[PROBLEM]
    K --> OK2[OK or PROBLEM on xpts and labels,<br/>plus the INFO line]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| One clock | The save job fixes one clock at its start: its now, rounded down to the whole second (UTC). With `--now`, that time. | One run must read one clock. Four reads at four moments cannot be made again. |
| One way to read it | The four model modules ask `clock.now()`. A test scan finds any other clock read in the model, the loader or the past-season tables. | A new clock read elsewhere would break the replay without a sign. |
| Rounded down | 17:00:00.9 becomes 17:00:00. | The meta holds whole seconds. Rounded down, the clock is never later than the run. |
| Record it | Each projection's meta gets `model_clock`. A rebuilt file's meta gets it too: the deadline. | Compare mode needs the clock the run used. A save without it can never replay its ranges. |
| Compare with it | With `model_clock`: replay at it; every column must match. Without it: replay at `saved_at`; the ranges give INFO. | Old files are frozen: their missing clock cannot be added. INFO keeps their check green when `xpts` matches. |
| Real clock elsewhere | The deadline guard and `saved_at` use the real clock at the write. The checks and the dashboard use the real clock. | A slow run must still not write after the deadline. Only a save run needs a fixed clock. |

### Compare mode's rules
| The saved file | The clock of the replay | Judged | Not judged |
|---|---|---|---|
| With `model_clock` (from step 3e.1) | `model_clock` | Every column. Numbers within 0.000001 points, ranges equal, text equal. | Nothing. |
| Without it (before step 3e.1) | `saved_at` | `xpts` within 0.000001 points, labels equal, rows. | The ranges (INFO line) and the other columns (printed only). |

### Results (1 Dec 2026)
- Scratch save with this code (copy of `data/`, GW14, 16,875 rows). Model clock 09:00:07.6 → `09:00:07Z`; written 45 seconds later.
  Compare: OK, every column's largest gap is 0.
- Control: the same file without `model_clock`, so the replay ran at `saved_at` (45 seconds later): PROBLEM, `xpts` gap 0.0000011. The old way fails even on `xpts`.
- The real GW13 file (saved before this step): `xpts` gap 0.00000033 (OK), labels equal, ranges INFO, exit code 0.

### The tests
- The clock: the real clock outside a save; one value inside; back after an error; rounded down in five forms; not seen by another thread; each of the four modules reads it.
- No other clock read: a scan of the model, the loader and the past-season tables. A hand-made file with three clock reads proves the scan finds them.
- Save: two runs with the same model clock write the same file, although the real clock ticks during each run. A run one second later writes another file.
  Every read of the four modules in a save gets the one clock, for two variants. A run that starts just before a whole second is rounded down.
- Time decay (teams): a fixed clock gives the same ratings as that time as `as_of`. A clock 120 days later pulls the clubs together. A mid-season clock counts only earlier matches.
- Compare (a hand-made git repo): an old file gives INFO for its ranges; a file with a model clock replays every column; a changed range is PROBLEM; a clock read that bypasses the model clock is found; a model clock that is not a time is PROBLEM.
- The dry run: each saved meta's `model_clock` equals the job's clock.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| A new clock read in the model, outside `clock.py` | The scan test fails and names the file and function. | Read the clock through `clock.now()`, or pass `as_of`. |
| A clock read that the scan cannot see (for example inside a library) | Compare on a file with `model_clock`: PROBLEM, with gaps in the numbers or ranges. | Find the read. Same code, data and clock must give the same file. |
| A save made before step 3e.1 | Compare prints INFO "saved before step 3e.1: no model clock, ranges cannot be replayed". | Nothing. The file is frozen. Only its `xpts` and labels are judged. |
| A new random part without a fixed seed | Compare on a file with `model_clock`: PROBLEM on the ranges. | Give it a fixed seed. Record the seed in the meta. |

## Step 5b: safety for the save job (30 Nov 2026; risks R2, R14)

Step 5b stops the save job from freezing bad data. A failed collector run starts no save, and a bad refresh keeps the older file.

| Part | File | What it does |
|---|---|---|
| Gate | `src/fpl/model/points/gate.py`, `.github/workflows/projections.yml` | Reads the steps of the collector run. Lets the save start only when "Collect data" passed. |
| Sanity rule | `src/fpl/sanity.py` | One rule for new player data: player count, 20 clubs, empty fields, data age. Shared by both checks below. |
| Refresh check | `src/fpl/model/points/save.py` | Runs the rule before a refresh overwrites a saved file. On a fail, keeps the file and prints PROBLEM. |
| Field check | `src/fpl/collect/check.py` | Runs the rule on the newest daily players file, against the file before it. |
| Run queue | `queue: max` in `collect.yml`, `projections.yml`, `rebuild.yml`, `past.yml` | A new run waits in turn. It no longer cancels a waiting run. |

### The sanity rule
New data passes when all four parts pass:
1. **Players:** the count fell by at most the limit. A refresh: 5% against the saved file. A daily file: 10% against the file before it.
   A rise above the limit is a note (INFO), not a problem. A rise means the older data missed players.
2. **Clubs:** all 20 clubs have players.
3. **Fields:** no needed field is empty.
   A field that only some players have (news, a flag) is empty when no row has a value. Then FPL renamed or dropped it.
   A field that every row needs (`xpts`) is empty when one row has no value.
4. **Age:** the newest input is less than 6 hours old. Only the refresh uses this part. Daily files come once a day.

The fields: player ID, player code, club, position, price, status, chance of playing, news, and FPL's own projection (`ep_next`).
The model reads the first eight. The Track record reads FPL's projection: it is the benchmark in the bar.

### Flow
```mermaid
flowchart TD
    A[Collector run ends] --> B{Its step<br/>Collect data passed?}
    B -- no: failed or cancelled --> X[Save nothing.<br/>The next collector run tries again]
    B -- yes, also with a red data check --> C{Last 24 hours<br/>before a deadline?}
    H[Hand run of Save projections] --> C
    C -- no --> N[Save nothing]
    C -- yes, no file yet --> S[Save the safety copy.<br/>No check: no older file to keep]
    C -- yes, last 3 hours --> R[Make the refresh]
    R --> K{Sanity rule:<br/>players, 20 clubs,<br/>fields, xpts, data age}
    K -- pass --> W[Overwrite the file]
    K -- fail --> P[Keep the saved file.<br/>PROBLEM, the run turns red]
    W --> G[Push the files]
    P --> G
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Gate | Asks GitHub for the steps of the collector run. Saves only when "Collect data" passed. A hand run always saves. | A failed collector can leave partial data. The old job saved after every collector run (R2). |
| Red check is not a stop | The gate looks at "Collect data" only, not at the data check after it. | The check runs after the data is pushed, and often reports older files. A stop on it would block every save (R1). |
| Unreadable answer | If GitHub's answer has no step "Collect data", the gate step fails and nothing is saved. | A rename of the step in `collect.yml` must show as red, not as silent skips. A test keeps the two names the same. |
| Sanity rule | One function with four parts and two limits. | One rule for both uses (R2, R14). A change in one place changes both. |
| Refresh check | Runs the rule on each variant's refresh. A fail keeps that variant's file. Other variants go on. | A refresh can only make a file better. A bad refresh would overwrite a good safety copy, and then freeze. |
| Red on a kept file | The save step ends red. The commit step still pushes the other variants' new files. | You see the problem on the Actions page. A good file is not lost because of another variant. |
| Field check | Runs the rule on the newest daily file only. | A renamed field is otherwise silent: the collector saves it empty. Older files are frozen, so an old problem would stay red for ever. |
| Run queue | `queue: max` on the shared run group. | GitHub keeps one waiting run per group. A newer run cancelled the waiting one, also a waiting save (R2). Now up to 100 runs wait, in order. |

### Proof of the gate (30 Nov 2026)
The gate's real test needs a failed collector run on `main`. That costs a run and can touch the data. So a temporary workflow on the work branch did it with no data:
- Two fake collector jobs. One fails its step "Collect data". One passes it, but fails the data check.
- A third job asked GitHub for the real steps of both, and ran the real gate on each answer.
- Result (run 46485631833): after the failed "Collect data", the save step was skipped. After the red check only, the save step ran.
- GitHub also accepted `queue: max` in that file. The file was deleted in the next commit.

### Dry run (30 Nov 2026, a copy of `data/`, clock in the GW13 window)
- 1 Dec 16:00 UTC: the collector saved a GW13 deadline copy. The save job saved main's GW13 file: 17,550 rows, 675 players.
- 1 Dec 17:00 UTC: a new deadline copy, then a refresh. It passed the rule and overwrote the file.
- A second copy: a safety copy at 30 Nov 19:30, then a refresh at 1 Dec 17:00 with no new collector run.
  It failed: "the newest data is 21.5 hours old". The saved file stayed the same (same SHA-256). The job ended with code 1.
- Real daily file of 1 Dec with the chance of playing emptied: the field check gave PROBLEM. The real file: OK, 675 players from 20 clubs.

### The tests
- Sanity rule (10 cases): empty values; a field of some rows and of every row; the fall limit, the rise note, the edge of each limit; no older data; clubs; the age needs a clock; the field names exist in the daily file and in step 2's table.
- Refresh check (10 cases): a good refresh; 10% fewer players; more players (saved, with a note); a missing club; data 6.5 hours old; one empty `xpts`; a renamed field (empty chance of playing); the first save has no check; one variant kept, the other refreshed; the exit code.
- Gate (11 cases): green run; red check only; "Collect data" failed, cancelled, skipped or empty; a failed commit; a renamed step; two steps; the output for the workflow; the step name in `collect.yml`; the order and conditions in `projections.yml`.
- Field check (9 cases): OK; a renamed field; a field saved empty; a fall of 10.1% (problem) and 9.9% (OK); a rise; a missing club; only the newest file counts; no files; the full check runs it.
- Run queue (3 cases): the four data jobs share the group; each has `queue: max` and `cancel-in-progress: false`; the test sees a missing queue.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| "Collect data" failed in the window | The save run's summary: "did not pass (failure). Nothing is saved". | Usually nothing: the next collector run tries again. Near the deadline: run Actions › Collect FPL data by hand. |
| The gate cannot read the collector run | The save run is red: "PROBLEM: the gate cannot read the collector run". | Check the step name "Collect data" in `collect.yml`, and `actions: read` in `projections.yml`. Then run Actions › Save projections by hand. |
| A refresh fails the rule | The save run is red: "PROBLEM: main: the refresh fails the sanity check: ...". The safety copy stays. | Read the reason. Old data: run the collector by hand. Bad data from FPL: wait for the next run. |
| The safety copy itself is bad | Not checked: the first save has no older file to keep. | A good refresh replaces it: more players is a note, not a problem. If no refresh comes before the deadline, the bad copy freezes. |
| FPL renames a field | The step 1 check: PROBLEM "Player data: ... is empty in every row". The collector run is red, but saves go on. A refresh is refused. | Ask Claude to fix the collector and the loader. The deadline copy keeps FPL's raw answer, with the new name. |
| A real fall of more than 10% in a day | PROBLEM "the player count fell". | Check the FPL site. If real (FPL removed players), accept the line once in `config/accepted.json`. |
| The queue fills up | More than 100 waiting runs: GitHub cancels the newest. | Not expected: a run takes under a minute. Look for a stuck run. |


## Step 5c: the dry run in the tests (30 Nov 2026; risks R1, R2)

Step 5c runs both hourly jobs on a copy of the real data in every test run, inside the next deadline's window. A change merges when the tests pass.

| Part | File | What it does |
|---|---|---|
| Dry run | `tests/test_dry_run.py` | Copies the job folders of `data/`, then runs the collector and the save job before and after the next deadline. |
| Break tests | `tests/test_dry_run.py` | Break the model on purpose. The dry run must fail with a clear message. |
| Merge rule | `CLAUDE.md` ("Merge check"), `.github/pull_request_template.md` | A change merges when the tests pass. Collector and workflow changes also get one real run by hand. |

### Flow
```mermaid
flowchart TD
    A[Pull request or push] --> B[Tests start]
    B --> C[Copy the job folders of data/<br/>to a temporary folder]
    C --> D[Find the next deadline in the copy]
    D --> D2[Leave out the copy's price files<br/>from deadline − 2 h on]
    D2 --> E[Collector at deadline − 2 h.<br/>FPL answer replayed, no network]
    E --> F[Remove the gameweek's<br/>projection files from the copy]
    F --> G[Save job at deadline − 2 h:<br/>first save]
    G --> H{Deadline copy and file<br/>meet the contract?}
    H -- no --> X[Test fails: the part,<br/>the clock and the reason]
    H -- yes --> I[Collector, then save job,<br/>at deadline − 1 h: refresh]
    I --> J{Sanity rule passed and<br/>the contract met?}
    J -- no --> X
    J -- yes --> K[Both jobs at deadline + 1 min]
    K --> L{The gameweek's frozen<br/>files unchanged?}
    L -- no --> X
    L -- yes --> M{Under 2 minutes, no network call,<br/>the real data/ unchanged?}
    M -- no --> X
    M -- yes --> OK[Test passes: merge at any time]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Copy | Copies the seven folders that the jobs read: daily, deadlines, gameweeks, past, projections, prices (step 1.9), model_team (step 6a.1). | The real `data/` never changes. A small copy keeps the test fast. |
| Own price hours (5 Dec 2026) | Removes the copy's price files from the hour of deadline − 2 h on. Earlier hours stay. The report names the files it left out. | The collector writes each hour once. A real file of a dry-run hour stopped it, so the test failed with no break. |
| Folder test | Every folder in `data/` must be on one of two lists: copied, or not copied with a reason. | The loader skips a missing folder in silence. The model would change with no failure. |
| Target | Finds the next deadline in step 2's gameweeks table. After the last deadline: the last one, with INFO. | The test checks the window that comes next. |
| Saved FPL answer | Gives the collector the newest deadline copy's answer. Sets FPL's gameweek flags for the clock. Refuses any other request. | The test needs no network. The flags tell the collector which deadline is next. |
| Network guard | Blocks name lookups and connections, and records each try. | It proves that no call leaves the test. |
| Model clock | Checks that each saved meta's `model_clock` is the job's clock. Since step 3e.1 the save job sets the model's "now" itself; the test no longer does. | Team ratings decay with time. The model finds its gameweek from its own "now". |
| First save | Collector, then save job, at 2 hours before the deadline. | The safety copy is the first file of each window. |
| Contract check | Checks columns, values, ranges, labels, every player in FPL's list, and one row per match. Also the meta: save time, rows, code version. | It catches a wrong file that the save job writes without an error, for example a dropped player. |
| Refresh | Collector, then save job, at 1 hour before the deadline. The refresh must pass step 5b's sanity rule. | The last refresh is the file that freezes. |
| Guard | Both jobs at 1 minute after the deadline. The gameweek's deadline copy and projection files must not change. From step 1.7 also its captures: none may change or be added. | A frozen file must never change. |
| Capture check (step 1.7) | At 2 hours and 1 hour before the deadline: the collector adds exactly one capture folder, and the deadline copy is that capture, byte for byte. | It proves that the capture archive works before each merge. |
| Break tests | Make the points engine raise. Make the engine return an empty table. | They prove that the dry run finds a broken model. |
| Merge rule | Merge when the tests pass. A collector or workflow change gets one real run by hand after the merge. | The dry run replays a saved answer and starts no workflow. A real run tests what the copy cannot. |

### Fix: the dry run's own price hours (5 Dec 2026)
The dry run failed in the last 2 hours before a deadline, with no fault in the code. The copy now leaves out the price files of the dry run's own hours.

| Chunk | What it does | Why it is necessary |
|---|---|---|
| Find the fault | On main after #78 (5 Dec, 10:52 UTC), 4 dry-run tests failed: "no price file for the hour was written (prices/2026-12-05/09.csv.gz)". | The clock was 09:00 UTC (deadline − 2 h). The real 09:00 file was written at 09:07 by the scheduler's run. |
| Why now | Since 4 Dec the outside scheduler runs the collector twice an hour. So every hour has a real price file soon after it starts. | Before, GitHub's timer skipped many hours, and the dry run's hours were often empty. |
| `drop_later_prices` | Removes the copy's price files of the hour of deadline − 2 h and later. Refuses the real `data/`. | The dry run's collector then writes those hours itself, as the real one does. |
| Report line | "Price files of the dry run's own hours left out of the copy (N, from …)". | The reader sees what the copy left out. |

Only the collector and its check read `data/prices/`. The save job and the model do not. So the save job sees the same data as before.

Tests:
- The failing clock again (5 Dec, 09:52 UTC, real data): before the fix, part 3 fails. After it: pass in 37 s; 3 files left out (09, 10 and 11 UTC).
- A new test with hand-made files: hours before the clock stay; the clock's hour and later go; a file with another name stays; a clock inside an hour counts from that hour; the real `data/` is refused.
- All dry-run tests pass (20).

What can go wrong:
- A new reader of `data/prices/` on the jobs' path: the dry run no longer sees the real hours it leaves out. Shows as: a job reads price files for its own hour. Then copy those files back for that reader.
- A price file with another name pattern: it stays in the copy. If the collector writes it again, the dry run fails as before, with the same clear message.

### Tests on every core (5 Dec 2026)
The whole suite now runs on every core of GitHub's machine, so a test run takes about a third of the time.

| Chunk | What it does | Why it is necessary |
|---|---|---|
| `tests.yml` | Runs `python -m pytest -q -n auto --dist loadfile`: one worker per core; each test file stays on one worker. | On one core the suite took 16 to 17 minutes (#81, #83). The limit is 25 minutes (#68), and each lean step adds tests. |
| `requirements-dev.txt` | Adds `pytest-xdist==3.8.0`, an exact version (R3). | It runs the workers. Only the test job installs this file; no hourly job does. |
| `CLAUDE.md` | Names the command, for sessions too. | A session's own run takes 12 to 30 minutes on one core. |

Where the time goes (5 Dec 2026, one core, 1,842 tests, 13 min 54 s on a 2-core session machine): no single slow test.
About 200 page tests take 3 to 5 s each (Streamlit runs the whole page each time); the dry run's main test takes 44 s.
So a faster test file would save little; more cores save the most. No test changes.

Tests: the whole suite with `-n auto --dist loadfile` on the session machine (2 cores): 1,842 passed in 6 min 53 s, the same count as one core. The dry run included.

What can go wrong:
- Two tests that share a file or a folder outside their own temporary folder can clash when they run at the same time. Shows as: a test that fails only on GitHub, and passes alone. Then make it use its own temporary folder, or put both tests in one file (one file stays on one worker).
- One test file is much longer than the others. Shows as: the run time stops falling with more cores. Then split the file.

### What the dry run does not test
- FPL's live answer. The test replays the newest deadline copy. Prices, flags and results can be days old. Only the gameweek flags follow the clock.
- GitHub: the timer, the gate between the collector and the save job, the push. The workflow tests and a real run by hand cover them.
- The data's quality on deadline day. Step 5b's sanity rule and the step 1 check cover it.

### Results (30 Nov 2026)
- Real data, next deadline GW13 (Tue 1 Dec 18:30 UTC): first save at 16:30 (17,550 rows, 675 players), refresh at 17:30, guard at 18:31. 23 seconds on GitHub, 31 seconds local. FPL answers replayed: 3 + 3. Network calls: 0.
- The same data with the clock after GW13 (target GW14): pass, 30 seconds. After the last deadline (target GW38, INFO): pass, 10 seconds.
- Scratch copy with a double gameweek (one GW15 match moved into GW14): 58 players with 2 rows in GW14. The contract holds.
- Scratch break: the engine drops one player. The save job writes the file without an error. The dry run fails: "1 players do not have one row per match …".

### The tests
- The dry run on the real data: every part passes, under 2 minutes, no network call, the real `data/` unchanged (size and change time of every file).
- Two break tests: a raising engine, and an empty table. Each fails in part 4 with the clock and the reason.
- The parts: the network guard (a real request, a connection, a name lookup), the saved answer (newest copy, no other request), the gameweek flags at 5 clocks, the target and the last deadline, the folder lists, the copy, one row per match with a double and a blank gameweek.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| A change breaks a job | The tests fail: "Dry run failed in part N (clock …): …". | Fix the change. Do not merge until the tests pass. |
| A new folder in `data/` | The test "every folder of the real data is copied or named" fails, with the folder's name. | Add it to the copied list if the jobs read it. Else add it to the other list, with the reason. |
| The collector asks FPL for results | "The collector asked FPL for 'event/N/live'". A finished gameweek has no file in `data/gameweeks/`. | Run the step 1 check. The next real collector run saves the file. |
| No deadline copy in `data/` | "no complete deadline copy". Possible at a season start (step 1.4). | Wait for the first deadline copy of the season. |
| The test takes longer than 2 minutes | "The dry run took N s. The limit is 120 s." | Look for a slow part in the model. The data grows each week: check the copy's size in the report. |
| The real run by hand fails after a merge | The run is red on the Actions page. | Revert the merge, or push a fix. Then run again. If a deadline passes with no saved file, the rebuild (step 3e) makes it. |


## Step 1.7: keep every deadline capture (30 Nov 2026; risks R2, R12, R14)

Step 1.7 keeps every capture before a deadline, and only a capture that passes the data check replaces the deadline copy.

| Part | File | What it does |
|---|---|---|
| Capture archive | `src/fpl/collect/collector.py` | Writes each save or refresh to its own folder: `data/deadlines/gwNN/captures/<time>/`. Never overwrites a folder. |
| Data check before a refresh | `src/fpl/collect/collector.py`, `src/fpl/sanity.py` | Runs step 5b's sanity rule on the capture, against the deadline copy. Pass: the capture becomes the copy. Fail: the copy stays. |
| Capture line in the check | `src/fpl/collect/check.py` | Checks that each copy equals its capture. A failed capture before the deadline is a PROBLEM. |
| Own run queue | `.github/workflows/collect.yml` | The collector has its own run group, `collect`. It never waits behind a save or a rebuild. |
| Push with retries | `.github/scripts/push.sh`, all four data workflows | Commits and pushes. If another job pushed first, it pulls and tries again, up to 3 times. |

### Flow
```mermaid
flowchart TD
    A[Collector run, in the 24 hours<br/>before a deadline] --> B[Get FPL's answer]
    B --> C[Write a new capture folder:<br/>captures/time/]
    C --> D{A deadline copy<br/>exists already?}
    D -- no: first copy --> E[The capture becomes the copy.<br/>No check: old data beats no data]
    D -- yes: a refresh --> F{Data check against the copy:<br/>players fell 5% at most,<br/>20 clubs, no empty field}
    F -- pass --> G[The capture's files replace the copy.<br/>The copy names its capture]
    F -- fail --> H[The copy stays.<br/>The run prints PROBLEM]
    E --> P[Push: up to 3 tries,<br/>pull before each]
    G --> P
    H --> P
    P --> K[Step 1 check]
    K --> L{Newest capture failed,<br/>deadline still ahead?}
    L -- yes --> R[PROBLEM: the run is red.<br/>Run the collector again]
    L -- no --> OK[OK]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Capture folder | Names the folder by the save time, to the minute. A second capture in the same minute gets the seconds. The folder is made new, or the run picks the next name. | An old capture is never overwritten. Before this step, each refresh overwrote the copy, also a good one with a bad one. |
| Capture files | The same three files as the deadline copy. `meta.json` adds the data check's result and whether the capture became the copy. | Every capture can be read like a copy. You can see why a capture was kept out. |
| Data check | Step 5b's sanity rule: players fell 5% at most, 20 clubs, no model field empty in every row. It compares with the deadline copy, not with the newest capture. | One rule for the save job and the collector. A half answer must not become the base for the next check. |
| First copy | The first capture of a gameweek becomes the copy with no check. | A copy from odd data is better than no copy. A later good capture replaces it. |
| Replace | Copies the capture's two data files into the deadline copy, byte for byte. Then writes the copy's `meta.json`, with the capture's name. | Every reader of the copy stays the same. One file comparison proves which capture the copy is. |
| Exit code | A failed capture prints PROBLEM, but the collector ends with exit code 0. | The push step must still save the capture. The save job must not stop: the copy did not change. |
| Capture line | The step 1 check: each copy equals its capture. The newest capture failed and the deadline is ahead: PROBLEM. A failed capture after its deadline: INFO. | The PROBLEM makes the run red while a new run can still help. After the deadline nothing can be done. |
| Own run queue | The collector's group is `collect`. The save, rebuild and past-seasons jobs keep `collect-data`. | A capture no longer waits behind a projection run or a long rebuild. |
| Push with retries | One script for all four jobs: add, commit, then pull and push, up to 3 tries, with waits of 5 and 10 seconds. | The jobs can now push at the same time. A lost race no longer loses a run's files. |

### Rules
- A capture folder is never overwritten or deleted. After the deadline it is frozen, like the deadline copy.
- No capture is written after the deadline.
- Only the collector and the step 1 check read captures. Every other reader sees the deadline copy only.
- Files saved before this step stay as they are. GW13's first copy has no capture.

### Results (30 Nov 2026)
- Dry run (real data, GW13): captures at 2 hours and 1 hour before the deadline. Both passed (675 players against 675) and became the copy. After the deadline: no change, no new capture.
- Scratch run with FPL's real answer, clock 1 Dec 17:00 UTC: the capture passed against the copy of 30 Nov and replaced it.
- The same answer with 20% of players removed and one field emptied, at 17:30: kept out, PROBLEM, the copy unchanged. The real answer at 17:45: passed, replaced the copy.
- On that data, with three captures: the step 1 and step 2 checks report "all checks OK".

### The tests
- Collector (14 cases): three captures and the old ones unchanged; the copy equals the newest capture; the copy keeps its form; two and three captures in one minute; a bad capture kept out for 4 faults and for 2 together; a good capture after a bad one; more players (saved, with a note); the first copy unchecked; a copy from before this step; an unreadable copy; nothing after the deadline.
- Step 1 check (8 cases): no captures; a good archive; a failed newest capture before and after the deadline; an older failed capture; a changed copy; a missing capture; a missing file and a late save.
- Readers (10 cases): a scan of every file that opens `data/deadlines/`; step 2's six tables at four times; the step 1 check of the copies; the collector's check; the rebuild; the page; the dry run's replay. A loader that read captures fails the test.
- Workflows (13 cases): the two run groups; `queue: max`; every push through the script; a real race in local git repos with 1, 2 and 3 lost races; no change, no commit; only the named folder.
  Every workflow file is valid YAML: a rule with no extra package (no unquoted value with ": " in it), and a full parse where PyYAML exists.
- Dry run: one capture per collector run, the copy equals it, nothing after the deadline. A break test: a collector with no capture fails in part 3.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| FPL gives a half answer in the last 3 hours | The collector prints "PROBLEM: GWnn: capture ... fails the data check". The step 1 check is red. The deadline copy stays. | Run Actions › Collect FPL data again before the deadline. A good capture replaces the copy. |
| FPL really removed many players | Every refresh fails the check. The copy stays at the last good capture. | Check the FPL site. If the fall is real, ask the chat: the limit is in `src/fpl/sanity.py`. |
| The first copy of a gameweek is bad | Not checked. The next good refresh replaces it. With no refresh before the deadline, the bad copy freezes. | Run the collector by hand in the last 3 hours. |
| A push loses the race 3 times | The push step is red: "PROBLEM: the push failed 3 times". That run's files are lost. | Run the job again by hand. Not expected: a run pushes in seconds. |
| A copy differs from its capture | The step 1 check: PROBLEM "the deadline copy of GWnn differs from that capture". | Someone changed a saved file. Find the commit in git and revert it. |
| The fixtures in a capture are bad | Not checked: the rule checks the players only. | Open: a fixtures check is a candidate for a later step. |
| The repo grows | About 0.2 MB a capture, at most about 2.5 MB a gameweek. | Nothing this season. Watch it at the season's end. |
| A workflow file is not valid YAML | GitHub runs nothing and sends no alert. The Actions page shows a failed run named by the file path, with no jobs. Seen on this step's first push. | The test "no workflow has a value that YAML refuses" now stops it before a merge. |

## Step 5.1: hide players FPL hides, and show ownership (30 Nov 2026)

**Result:** the dashboard shows only players you can pick in FPL. A new column shows how many managers own each player.

Why: on 30 Nov 2026 the spot check showed Uche (Crystal Palace). The FPL app does not list him: he went back to Getafe.
FPL hides 106 of its 675 players. Each has status `u` ("unavailable"). FPL's own "can be selected" flag is false for exactly these 106.

### What changes on the page
| Where | Before | Now |
|---|---|---|
| Projections table | 675 players | 569 players: those you can pick. A switch under the table, "Show players FPL hides (106)", adds the others. |
| A hidden player's row | – | Grey cells, "Hidden by FPL" and FPL's news under the name, "–" for value. |
| A search that finds only hidden players | "No player matches." | "No player matches. 1 player FPL hides matches: use the switch below to show them." |
| New column "Owned" | – | The share of managers who own him, for example "61%". Next to Price. |
| Sort | To GW38 only | A choice: To GW38 or Owned, highest first. |
| Pts per extra £m | The replacement comes from every player | The replacement comes from the players you can pick. |
| Spot check | Any player | A player you can pick, who played this season or is owned by 0.1% or more. |

The model and the Track record do not change. They keep every player: a player can come back when a loan ends early.

### Flow
```mermaid
flowchart TD
    A[Newest player list<br/>step 2] --> B{Status u?}
    B -- yes --> C[Hidden by FPL]
    B -- no --> D[You can pick him]
    D --> E[Table: 569 rows]
    D --> F[Value rule of step 3d:<br/>replacement from these players]
    F --> E
    C --> G{Switch on?}
    G -- yes --> H[Add the rows, greyed,<br/>with FPL's news]
    G -- no --> I[Left out; the switch<br/>shows the count]
    H --> E
    D --> J{Played this season, or<br/>owned by 0.1%+?}
    J -- yes --> K[Spot check can pick him]
    J -- no --> L[Spot check leaves him out]
    A --> M[Owned column:<br/>selected by %]
    M --> E
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| One rule | `app/selectable.py`: status `u` = hidden. Every part of the page uses this rule. | One rule for the table, the value column and the spot check. |
| Table | Leaves out hidden players. The switch adds them, greyed, in their sort place. | The FPL app does not list them, and you cannot pick them. |
| Value | Runs step 3d's own value rule on the players you can pick. | The replacement must be a player you can pick. The model stays the same. |
| Owned | Shows `selected_by_percent` from the newest player list. | The design's Players tab shows "Owned". Price and status come from the same list. |
| Sort | A choice: To GW38 or Owned. Ties by To GW38; no number goes last. | Ownership shows which players most managers have. |
| Spot check | Picks from players you can pick who played or are owned by 0.1%+. | A person must find the player on the FPL site. |

### Result (30 Nov 2026, the repo's data)
- 569 rows; with the switch 675, 106 greyed. The replacements are the same as before (Walton, Thomas, Schlager, Delap).
- Sort by Owned: Haaland 76%, Rogers 54%, De Cuyper 51%, Groß 50%, Calafiori 47%.
- The spot check picks from 518 players. 38 hidden players are owned by 0.1% or more: ownership alone does not keep them out.
- The first page load is about 7 seconds faster: one model run less.

### The tests
14 tests (`tests/app/test_app_players.py`, two in `tests/app/test_app_page.py`). Fake world: one player has left (status `u`).
- The rule: only status `u` hides; no status column hides no one. The "Owned" text.
- Table: the hidden player is left out and counted; the switch shows him greyed, with the news escaped and no value; a player back from a loan shows again; the line under an empty search.
- Value: with the DEF replacement hidden, the next regular DEF becomes the replacement; the other positions stay the same. The model keeps every player.
- Owned: the order, the text, ties, no number last, the column in the HTML.
- Spot check: 200 seeds never pick a hidden player, or one with 0 minutes and under 0.1%. Who played comes from step 2's gameweeks.
- Whole page: the switch's label, the line under an empty search, the switch shows the player; the sort by Owned.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| FPL hides a player for another reason than status `u` | The table shows a player the FPL app does not list. The switch's number is lower than FPL's count. | Check `can_select` in the newest deadline copy (watch list). If it differs, ask the chat: the rule is in `app/selectable.py`. |
| A player comes back from a loan | He shows again after the next player list (daily file or deadline copy). Until then he stays hidden. | Nothing. The model kept his data. |
| Ownership is old | "Owned" comes from the newest list. It can be up to a day old. | Nothing. The header shows the data age. |
| Hidden players are hard to find with the switch on | They project 0 points, so they come last by To GW38. | Use the search, or sort by Owned. |
| The table keeps old CSS after a merge | Found in this build: the greyed rows' news did not wrap until the app restarted. | Fixed: after a code change the page makes the table again (see "New code after a merge"). |

## Step 1.9: FPL's price forecast (1 Dec 2026)

**Result:** the collector saves FPL's own price forecast every hour. The table marks who rises or falls tonight. A score compares the forecast with the real changes.

Since step 11.1f (5 Dec 2026) the marks are on Players lean's list and cards, and the score is on Advanced › Price tonight ("HOW GOOD IS FPL'S FORECAST"). Record's row is gone.

Why: FPL changes prices once a night, at 00:00 UK time. When you sell, you keep half of a rise and lose all of a fall.
New in 2026/27, FPL gives its own forecast for every player. FPL gives only the forecast for now, so an hour we do not save is lost.
Decision (1 Dec 2026): use FPL's forecast first, and score it. Build our own rule only if the score shows that FPL's forecast often misses.

### What FPL gives, per player
| Field | Meaning |
|---|---|
| `price_change_percent` | Progress to the next change, now. |
| `projected_percent` (tonight, and the next two nights) | FPL's forecast. 100 or more: a rise is expected. −100 or less: a fall. |
| `likelihood` (the same three nights) | FPL's own confidence, −5 to +5. |
| `price_change_locked_until` | No change before this time (18 players on 30 Nov 2026). |
| `price_change_calibrating` | True: the forecast is not ready. |

FPL's own settings agree with 00:00 UK time: `price_change_deadlines` in the GW13 deadline copy are 00:00 UTC (winter).

### Flow
```mermaid
flowchart TD
    A[Collector run] --> B{First run in this UTC hour?}
    B -- No --> Z[No price file]
    B -- Yes --> C[Save prices/YYYY-MM-DD/HH.csv.gz:<br/>one row per player]
    C --> D[Step 1 check: newest file,<br/>a field empty in every row = PROBLEM]
    C --> E[Step 2: prices table, with as_of]
    E --> F{Newest file forecasts<br/>a night still ahead?}
    F -- Yes --> G[Table: ▲ tonight, ▼ tonight or locked<br/>next to the price; sort by price change]
    F -- No --> H[No marks; the line says why]
    E --> I[Score, each night: last file before midnight<br/>against the first file 3 h or more after it]
    I --> J[Happened: forecast changes that came true<br/>Foreseen: real changes FPL forecast]
    J --> K[Step 4 check: INFO lines]
    J --> L[Track record: card<br/>FPL's price forecast]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Save (`collector.py`) | The first run in each UTC hour writes the hour's file: 17 columns, one row per player. A later run in the same hour writes nothing. The three nights are matched by FPL's offset, not by their place in FPL's list. | The hourly forecast is lost if we do not save it. One file per hour keeps each file frozen. |
| Check (`check.py`) | Reads the newest file. Every column is there, it has players, its save time is in its own hour, and no field is empty in every row. A missing hour is INFO. | A renamed or dropped field is otherwise silent (risk R14). GitHub skips timed runs, so missing hours are normal. |
| Table (`load.prices`) | One row per player per hour file, with `as_of`. Price in £m. `forecast`: rise, fall, locked, calibrating or none. `next_change`: the UK midnight that the forecast is about. | The page and the score read one table with one rule. `as_of` stops look-ahead. |
| Marks (`app/`) | "▲ tonight" (blue), "▼ tonight" (orange) or "locked" (grey) under the price. A sort "Price change". A line under the table: "FPL's price forecast, 22:00 UTC". | You see the rises and falls of tonight next to the points. Orange for a fall: it costs you more. |
| Score (`record/prices.py`) | For each night: the players that FPL's last file before midnight forecast to change, against the price in the first file 3 hours or more after midnight. Per night, in total, and per likelihood value. | After 4 weeks, the chat decides from these numbers whether we need our own rule. |
| Card (`app/`) | The Track record's card "FPL's price forecast": the totals, the newest 7 nights, the share per likelihood. | Shows the score without a terminal. |

### Rules
- A forecast change: tonight's projection 100% or more (rise) or −100% or less (fall).
- A locked player (locked until after tonight's midnight) has no forecast change. The table shows "locked".
- A player whose forecast is calibrating has no forecast change and no mark.
- No marks from a file that is from before the last price change. Else last night's forecast would show as "tonight".
- UK midnight is 00:00 UTC in winter and 23:00 UTC in summer. The table and the score use UK midnight.
- The real change uses the first file 3 hours or more after midnight. FPL's change deadline is 00:00, but the new prices may show later (in past seasons about 01:30 UK time).
  The price does not change again before the next night, so a later file costs nothing. The step 4 check says in which hour the new prices first showed.

### Size (1 Dec 2026, FPL's real answer of 30 Nov)
- One hour file: 16 KB (675 players). One full day (24 files): 0.39 MB.
- The rest of 2026/27 (1 Dec to the end of May): about 71 MB. A full season (August to May): about 114 MB.
- The step's limit is 100 MB per season. A full season at 24 files a day is over it. The chat decides how often to save.
  Options: leave out `code` (step 2 gets it from the daily file): 95 MB; one file every 2 hours: 57 MB. GitHub skips many timed runs, so the real size is lower.

### First real night (scratch run, 1 Dec 2026)
FPL's forecast from the GW13 deadline copy (30 Nov 18:50 UTC, about 5 hours before midnight) against a live hour file (1 Dec 07:51 UTC, scratch copy of `data/`).
- FPL forecast 13 changes: 6 rises, 7 falls. 12 happened (92%). The miss: King (−101.1%) did not fall.
- The real changes: 6 rises, 6 falls. FPL forecast all 12 (100%).
- Every forecast change had likelihood +5 or −5. No other likelihood had a change.
- One night, and not from the last file before midnight. Too little to decide. The live file had 675 players and every field; the step 1 check said OK.

### The tests
45 tests for the save, the check, the table and the score, 12 for the page, and one more for the dry run.
- Save: with FPL's real answer (the newest deadline copy): the first run of an hour writes one row per player; a second run in the same hour writes nothing, and the file stays byte for byte the same; the next hour writes a new file.
- Save: the save time in the file's header; the UTC hour; the three nights by offset; FPL down leaves the hour missing; an answer with no players writes nothing; a new player starts his history in his first file.
- Check: a dropped field and a renamed projection list give PROBLEM; no locked player is not a problem; missing hours are INFO; only the newest file counts; a file in the wrong hour.
- Table: the columns and types; `as_of` hides a later file; a header with no time counts from the end of its hour; the forecast rule at exactly 100% and −100%, locked, a lock that ends before tonight, calibrating; UK midnight in winter, in summer and on both clock-change nights.
- Score: three nights with known changes (only the last file before midnight counts; a file at 00:07 with the old prices is not used; the first file with new prices is named); locked and calibrating players; a new player; totals and the share per likelihood; a summer night (midnight 23:00 UTC); a night with no file before or after; `as_of`.
- Page: the three marks, no mark while calibrating, the sort, a player with no forecast sorts last, the line, no marks from a file before the last change, no file at all, the card, and the whole page (Streamlit's test runner).
- Dry run: every collector run writes the hour's file with one row per player in FPL's list, also after the deadline. A collector that writes no price file fails the dry run.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| FPL renames or drops a forecast field | The step 1 check: PROBLEM "Price forecast: ... is empty in every row". The run is red. | Ask Claude to fix the collector. The hours until the fix are lost. |
| GitHub skips the runs of an hour, or FPL does not answer ("The game is being updated") | The step 1 check: INFO "N of M hours have no file". A night with no file before or after midnight is "not scored". | Nothing. The next run saves the next hour. |
| The collector stops for a day | The line under the table: "from before the last price change, so the table shows no marks". | See step 1: the run is red, and the daily-file check fails too. |
| FPL's new prices show later than 03:00 UK time | The step 4 check: "the new prices first showed in the HH:00 UTC file". A late hour, or many forecast rises that did not happen, means the 3-hour rule is too short. | Ask the chat to change the rule (`SETTLE` in `src/fpl/record/prices.py`). |
| FPL moves its change time in summer | The deadline copy's `price_change_deadlines` are not 23:00 UTC after 28 Mar 2027 (watch list). | Ask the chat to change the rule (`load.next_price_change`). |
| The files grow past the limit | `du -sh data/prices` after a month. About 12 MB a month at 24 files a day. | The chat decides how often to save (see "Size"). |

## Step 1.8: your team, read live from FPL (2 Dec 2026)

**Result:** a new tab "Your team" shows your 15 players with their points, the bank, selling prices, free transfers and chips left.

Why: step 6 (the optimizer) needs your squad, your money and your free transfers. The tab also lets you check them against the FPL app.
Decision (1 Dec 2026): read your team live from FPL; save nothing. The repo is public, and FPL keeps your season's history.

### Where the team ID goes
- It is a secret of the app: `FPL_TEAM_ID` in Streamlit's secret settings. For a local run: the `FPL_TEAM_ID` environment variable.
- It goes only into the address of FPL's requests. It never goes into a file, a log, an error message, the memory cache or the page.
- Each FPL answer is cut to the needed fields as it arrives. Rank, points and the ID (each transfer row holds it) go at once.
- The page never calls `entry/{id}/` (your name, team name and rank) or `my-team/{id}/` (it needs your password).
- Anyone with the app's link can see the squad, but not whose it is.

### What the page shows
| Part | Content |
|---|---|
| The line | "Your team at the GW12 deadline. Moves you made since show after the next deadline. Read from FPL at 14:05 UTC." |
| Four tiles | In the bank · Squad value if sold · Free transfers (for the next gameweek) · Chips left |
| Starting 11, Bench in order | Player (C)/(V) · next gameweek's points with "range 2–11 · high" · To GW38 · Flag and news · Price with "▲ tonight"/"▼ tonight" · Selling (and the buy price) |
| Chips | One row per set (GW1–GW19, GW20–GW38): "Used GW8", "Left", "From GW20" or "Ended" |
| No ID set | How to add it, in two steps |

### The rules
- **Bank:** the history's row of the squad's gameweek (the last row, or the row before a Free Hit).
- **Buy price:** his newest transfer in. For your first squad: his price in your first gameweek's match (FPL's element-summary). With no match then: the newest earlier match, else the first later one.
  Transfers in a Free Hit gameweek never count: that squad goes back.
- **Selling price:** at or below the buy price, the price now. Above it, the buy price plus half the rise, rounded down to £0.1m (FPL's sell-on fee, 0.5, from FPL's settings).
  The price now is step 2's newest player list, the same price as in the Projections table.
- **Free transfers:** 1 after your first gameweek. One more per gameweek, at most 5 (1 + FPL's `max_extra_free_transfers`, 4). Each extra transfer costs 4 points.
  A Wildcard or Free Hit keeps the saved ones, with no new one (the Premier League's example: four saved, Free Hit in GW29, four for GW30).
  A gameweek where FPL charged points starts the next one from 1. A gameweek where FPL's cost differs from the rule's is named on the page.
- **Chips:** FPL's chip sets from its settings: two sets, GW1–GW19 and GW20–GW38. A chip is used when you played it inside its set. An unused first-set chip ends at the GW19 deadline.
- **After a Free Hit at the last deadline:** the page shows the squad from the gameweek before, and says so. That squad comes back next gameweek.
- **Public data shows the squad at the last deadline.** Moves you make in the FPL app show after the next deadline.

### Flow
```mermaid
flowchart TD
    A[Page load] --> B{Team ID in the app's secrets?}
    B -- No --> C[Card: how to add it]
    B -- Not a number --> D[Message, no value shown]
    B -- Yes --> E{FPL's answers in the 10-minute memory?}
    E -- Yes --> H
    E -- No --> F[Ask FPL: settings, history, picks, transfers,<br/>prices of the first squad]
    F -- FPL fails --> G[FPL did not answer. Try again later.<br/>Not kept: the next load tries again]
    F -- answers --> CL[Cut each answer to the needed fields:<br/>no ID, rank or points]
    CL --> H{Free Hit at the last deadline?}
    H -- Yes --> I[Squad, bank and buy prices<br/>from the gameweek before]
    H -- No --> J[Squad at the last deadline]
    I --> K[Selling prices, free transfers, chips]
    J --> K
    P[Step 2: newest player list<br/>Step 3d: projections<br/>Step 1.9: price marks] --> L
    K --> L[Your team tab: line, tiles,<br/>starting 11, bench, chips]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Read (`src/fpl/team/read.py`) | Reads the team ID, asks FPL's five public endpoints, and turns every failure into a fixed message. | The web library's errors hold the address, and so the ID. |
| Clean (`src/fpl/team/tables.py`) | Cuts each answer to the needed fields, in FPL's unit (£0.1m). | Nothing kept in memory names you or ranks you. Whole numbers round exactly. |
| Compute (`src/fpl/team/compute.py`) | Bank, buy and selling prices, free transfers, chips. Pure functions with FPL's rules and their sources. | Step 6 needs selling prices and free transfers (risk R11). |
| Show (`app/team_view.py`, `app/render.py`, `app/streamlit_app.py`) | Joins your squad to step 2's names, prices and flags, step 3d's points and step 1.9's marks. A tab "Your team". | You see your squad next to the model's numbers. |
| Boundary (`tests/test_spheres.py`) | Puts `src/fpl/team/` in sphere 1. | It must not import the model, the tracking or the dashboard. |

### The tests
71 new tests, all with hand-made FPL answers (`tests/team/fake_fpl.py`). The fake team ID is one FPL does not have. No test asks FPL.
- Clean: rank, points and the ID go; the cleaned answers hold no ID as a number or as text; FPL's settings, with FPL's values for a missing field.
- Selling price: no change, a fall, rises of £0.1m to £0.7m, the fee.
- Buy price: the newest transfer in; a player bought back in a Free Hit keeps his old price; the first squad's price with a blank first gameweek or only later matches.
- Free transfers: up to 5 and no more; FPL's maximum; extra transfers with their cost; using all of them; Wildcard and Free Hit keep them with no new one;
  Bench Boost does not; a team that started in GW7; no gameweek yet; FPL's cost that differs from the rule.
- Chips: used, left and ended per set; a chip counts once, in its own set; the names.
- A whole season by hand: a team from GW3 with a Wildcard, a hit and a Free Hit at the last deadline: 15 selling prices, the bank, the squad value, 1 free transfer, 6 chips left.
- Read: the squad before a Free Hit; only the first squad's prices are asked; never `entry/{id}/` or `my-team/`; FPL down just after a deadline; an unknown team.
- Errors: no connection, a timeout, "The game is being updated", 404 and an answer that is not JSON: a fixed message, with no address in the message or `repr`. Our code logs nothing.
- The tab: the rows in FPL's order, captain and vice, prices, points, "range 1–9 · high", "2 matches", "no match", a player FPL hides, the price marks, the tiles, the Free Hit line, the chips card.
- The whole page (Streamlit's test runner): no secret (the page works and says how to add the ID); a fake ID (the team shows, and no element of any tab holds the ID);
  the environment variable; FPL down; an unknown ID and a bad ID (no value shown); an unexpected answer. The step 5 page tests stop any real FPL call.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| FPL does not answer (just after a deadline, "The game is being updated") | The tab says "FPL did not answer. Try again later." The other tabs work. | Reload in a few minutes. |
| Wrong ID | "FPL has no team with the ID in the app's secrets." | Check the number after `/entry/` on FPL's Points page, then the app's secrets. |
| The free transfers differ from the FPL app | The tile shows another number. Maybe a note names a gameweek where FPL's cost differs from the rule. | Trust the FPL app. Tell the chat: a one-off top-up, or the Wildcard/Free Hit rule (change 2 of the step file), may be the cause. |
| A selling price differs by £0.1m | The FPL app shows another selling price. Likely a first-squad player whose price changed between your deadline and his match, or a price list a night old. | Tell the chat with the player's name. The header shows the age of the price list. |
| Moves you made this week do not show | The squad is the one at the last deadline. | Nothing: FPL shows them publicly only after the next deadline. |
| FPL changes an answer's fields | "Your team did not load: FPL's answer was not as expected." | Ask Claude to fix `src/fpl/team/tables.py`. |
| Someone learns the ID | Only the app's secret holds it. It is not in the repo, the page or the logs. | Nothing to do on the page. FPL teams are public by ID anyway. |
| Debug logging is switched on | The web library (urllib3) writes each request's address, with the ID, to its debug log. Streamlit's default level does not show it. | Leave the app's log level at its default. |

## Step 4.5: this gameweek so far (2 Dec 2026)

**Result:** while a gameweek is played, the page shows a provisional score of the saved projections and your points so far. Nothing is saved.

Why: feedback comes as each match ends, not a week later. The official score stays the locked gameweek file, and only it counts for the bar.
Decision (2 Dec 2026): the model never reads these live numbers. No decision waits on them, and FPL keeps the final numbers.

### What the page shows
| Where | Content |
|---|---|
| Track record tab, above the Scoreboard | A card "GW14 so far (provisional)": "6 of 10 matches finished, 312 players counted. 1 match postponed." Four tiles: typical error, average error, our top 20, our captain, each against FPL's projection and the season average (and the real best). A note: "Provisional. Bonus points can still change." |
| Your team tab, above the squad | "GW14 so far: 30 points (provisional), 5 of 11 players' matches finished. Bench: 3 points, not added: FPL makes automatic substitutions only at the end." |
| Your team tab, the table | A column "GW14 so far": each player's points that count, with a note ("×2 · finished", "playing", "not started", "1 of 2 finished · not added"). |
| Outside a live gameweek | Nothing. The page asks FPL nothing. |

### The rules
- **Live gameweek:** from its deadline until the collector saves its results file. The rule uses saved data only, so it needs no request.
- **Who counts:** a player whose every match of the gameweek has finished (FPL's `finished_provisional`). A match that is on or not started leaves its players out. They never count as 0.
- **A double gameweek** counts when both matches have finished. A player with no match is left out of the error.
- **One rule with the official score:** step 4's row builder and step 4.2's scoreboard functions score the counted players. Only the results differ: FPL's live answer instead of the saved file.
- **Postponed:** a match in step 2's fixture list at the deadline that FPL's live list no longer has.
- **Your points:** FPL's live points. Captain ×2, Triple Captain ×3. The bench is not added, except with Bench Boost. After a Free Hit at the live deadline, the line counts the Free Hit squad.
- **Not applied:** automatic substitutions and the vice-captain rule. FPL applies them only at the end.
- **FPL's answers stay in the page's memory for 10 minutes.** The Track record and Your team share them.

### Flow
```mermaid
flowchart TD
    A[Page load] --> B{Live gameweek?<br/>a passed deadline with<br/>no saved results file}
    B -- No --> C[No card. No request to FPL]
    B -- Yes --> D{FPL's answers in the<br/>10-minute memory?}
    D -- No --> E[Ask FPL: event/N/live/<br/>and fixtures/?event=N]
    E -- FPL fails --> F[Both places say:<br/>FPL did not answer. Try again later]
    E -- answers --> G[Clean: player points,<br/>matches, match states]
    D -- Yes --> G
    G --> H[Who counts: every match<br/>of the player has finished]
    H --> I[Step 4's rows and step 4.2's<br/>functions with the saved file]
    I --> J[Track record card:<br/>errors, top 20, captain]
    G --> K{Your team's last<br/>deadline = this gameweek?}
    K -- Yes --> L[Your points: captain x2,<br/>bench apart, chips]
    K -- No --> M[No line yet]
    L --> N[Your team: line and column]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Read live (`src/fpl/live/read.py`, `tables.py`) | Asks FPL's two public endpoints. Turns each answer into step 2's form. Every failure is a fixed message. | Sphere 1. The same form as the saved results, so step 4's rules read it. |
| Match states (`src/fpl/live/status.py`) | Finds the live gameweek from saved data. Marks each player: no match, not started, playing, finished. Counts the matches. | Only finished players count. "Before and after, fetch nothing" needs a rule with no request. |
| Your points (`src/fpl/live/score.py`) | Adds your players' live points with FPL's multipliers. Keeps the bench apart. | FPL's own rules: captain, Triple Captain, Bench Boost. |
| Score so far (`src/fpl/record/live.py`) | Runs step 4's rows and step 4.2's functions on the counted players. Writes nothing. | Sphere 3. One rule: the last provisional score equals the official one on the same data. |
| Row builder (`src/fpl/record/rows.py`) | Takes the results as an optional argument. The default is unchanged. | The provisional score runs through the same code as the record. |
| Show (`app/`) | The card above the Scoreboard. The line and the column in Your team. One fetch, kept 10 minutes, for both tabs. | You see the gameweek as it is played. |
| Boundary (`tests/test_spheres.py`) | Puts `src/fpl/live/` in sphere 1 and `src/fpl/record/live.py` in sphere 3. | Data must not import the model, the tracking or the dashboard. |

### Result on real data (2 Dec 2026, 22:37 UTC, scratch run, nothing saved)
FPL's GW13 answer, scored against the saved GW13 file: 9 of 10 matches finished, 605 players counted, about 1 second.
| | Ours | FPL's | Season average | Best |
|---|---|---|---|---|
| Typical error | 1.82 | 2.21 | 2.05 | |
| Average error | 0.97 | 1.15 | 1.17 | |
| Top 20, points per player | 4.55 | 2.95 | 4.30 | 9.70 |
| Captain | 16 | 20 | | 30 |
These numbers are provisional. The official GW13 score comes from the saved results file.

### The tests
46 new tests, all with hand-made FPL answers (`tests/live/fake_live.py`). The fake team ID is one FPL does not have. No test asks FPL.
- Read: the two requests; FPL down; an answer in the wrong form; a bad team ID. The message holds no address.
- Match states: the live gameweek before, at and after the deadline, and after the results file; finished, locked, playing, not started; a double; a blank; a postponed match; a 1-minute player.
- Your points: captain ×2, another captain, Triple Captain, Bench Boost, the bench apart, players done.
- Score so far: the last provisional score equals the official one (GW3 with 24 players; GW4 with a double and a blank). It calls step 4's and step 4.2's own functions.
  A match not started or still on leaves its players out. A double counts after both matches. A postponed match is named. No saved file says so. Nothing is written.
- The page: outside a live gameweek nothing is fetched and no card shows; both cards show, above the Scoreboard, with one fetch; the ID is nowhere on the page;
  the team line waits for the team's own deadline; FPL down shows in both places and the rest works; the Free Hit line.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| FPL does not answer (often just after a deadline) | Both places say "FPL did not answer. Try again later." The rest of the page works. | Reload in a few minutes. |
| FPL changes the live answer's fields | "FPL's answer was not as expected." | Ask Claude to fix `src/fpl/live/tables.py`. |
| Bonus points change after the match | The card's numbers move a little. | Nothing: the card says "provisional". The official score comes from the locked file. |
| Your points differ from the FPL app | The app applied automatic substitutions or the vice-captain rule at the end, or FPL's answer is up to 10 minutes old. | Compare after the gameweek. Else tell the chat, with the player. |
| The card stays after FPL locks the gameweek | The results file is not saved yet. | Nothing: the next collector run saves it, and the card goes. |
| A match moves after the deadline | "1 match postponed". Its players are left out. | Nothing: step 4's rule D2 does the same in the official score. |
| No saved projection for the gameweek | "No saved projection for GW14, so there is nothing to score." | Run Actions › Rebuild projections (step 3e). |

## Step 6a: this week: best 11, captain and one move (2 Dec 2026)

**Result:** the "Your team" tab shows your best 11 on a pitch, the captain, and the best single transfer or "hold".

Why: this is the first part of the optimizer (step 6, "a finished version first"). It reads the model's numbers and changes none of them.
Decision (2 Dec 2026): a simple form now. The season replay and the decision journal (step 6c) tune the settings later.

![The pitch view at 390 px, on real data. A random squad of real players, picked by a script: no manager's team.](img/step-6a-pitch-390.png)

### What the page shows
At the top of "Your team", above the squad's tables:
| Part | Content |
|---|---|
| Flagged by FPL | One line per flagged player in your 15: FPL's flag in words, the news, and "Starts in the best 11" or "On the bench". A note: the projections already use FPL's chance of playing. |
| The pitch | The best 11 in rows (GK, DEF, MID, FWD). Each card: short name, next gameweek's points, a C or V badge, an orange edge for an FPL flag. The out player of a suggested move is marked OUT. |
| The bench | In order: the other keeper first, then the three outfield players by next gameweek's points. |
| The move line | "Suggested: X → Y, +2.4 points over 6 gameweeks, better in 8 of 10." Or "Hold: save the transfer. The best move (X → Y) gains …". |
| The captain line | "Captain X, vice Y. The captain scores at least as much as the vice in 6 of 10 simulations." |
| Best moves | Three moves: gain, better in N of 10, bank after. With a suggestion: the suggestion first (marked), then the other moves with the highest gain. On hold: the moves with the highest gain. |
| Notes (rule 8) | A stale-data note when the header warns. A low-confidence note for a starter or the best move's in player. |
| The settings line | The squad's deadline, the settings, the time of the projections, and how long the advice took. |

### The rules
- **Best 11:** the most expected points next gameweek, the captain counted twice. FPL's limits: 1 GK, 3–5 DEF, 2–5 MID, 1–3 FWD. All 8 formations are tried.
- **A tie in points:** a player with a match goes before a player with none. Then the lower player ID. So the same data gives the same 11.
- **Captain and vice:** the two players of the 11 with the most expected points.
- **Candidates:** every out player of your 15 and every in player at the same position. The bank plus his selling price must pay the in player's price now.
  The new squad keeps 3 players per club at most. No player already in the squad. No player FPL hides.
- **Gain of a move:** for each gameweek of the horizon, the best 11 and captain, with and without the move, are picked on expected points.
  Both are scored on the same simulated points. The gain per draw is the difference, summed over the horizon.
- **Better in N of 10:** the share of draws with a gain above 0, rounded down. 6.9 of 10 shows "6 of 10".
- **Suggest or hold (decided 2 Dec 2026):** a move passes the margin if it is better in at least 7 of 10 draws and gains at least 1.0 point.
  The suggestion is the move with the highest gain among the moves that pass. A higher gain that fails the margin does not hide it.
  If no move passes: hold. The hold line names the move with the highest gain.
- **Price breaks a tie, never more:** between moves within 0.1 points, a "▼ tonight" out player or a "▲ tonight" in player goes first. Then more money in the bank.
- **One transfer, no points hit.** No move is worked out with no free transfer or an unknown bank. More moves, hits and chips: step 6b.
- **The bench scores 0.** No automatic substitutions in the gain. A move between bench players gains nothing.
- **Money counts in whole £0.1m.** So £0.1m too little never passes by a rounding error.

### The settings (`config/optimizer.json`)
| Setting | Value | Meaning |
|---|---|---|
| `horizon` | 6 | Gameweeks in a move's gain: this one and the next 5. It stops at GW38. |
| `draws` | 2000 | Simulated runs per match (step 3d.1's number) |
| `seed` | 20261130 | Step 3d.1's seed. The same data gives the same advice. |
| `min_share` | 0.7 | Suggest a move only if it is better in 7 of 10 draws or more |
| `min_gain` | 1.0 | … and it gains 1.0 point or more over the horizon |
The values are a guess, written down on 2 Dec 2026. The page shows the values it used.
Step 6a.1 (3 Dec 2026): the save job now reads this file for the model team. So the file is on the hourly jobs' path, and the dry run tests a change to it.

### Flow
```mermaid
flowchart TD
    A[Your team tab] --> B{Team ID in<br/>the app's secrets?}
    B -- No --> C[No pitch. The tab says<br/>how to add the ID]
    B -- Yes --> D[Your team from FPL, step 1.8:<br/>15 IDs, selling prices, bank, free transfers]
    D --> E[Plain inputs only:<br/>no name, rank or ID]
    P[The page's projections, step 5:<br/>the engine's rows kept] --> F
    E --> F[Candidates: same position,<br/>bank, 3 per club, not hidden]
    F --> G[Rows of the 15 and the<br/>candidates, horizon 6]
    G --> H[Step 3d.1's team-first draws:<br/>one shared set, seed fixed]
    H --> I[Best 11 and captain each gameweek,<br/>with and without each move]
    I --> J[Gain per draw, summed:<br/>mean and share]
    J --> K{Any move better in 7 of 10<br/>and 1.0 point or more?}
    K -- Yes --> L[Suggested: the highest gain<br/>among the moves that pass]
    K -- No --> M[Hold: save the transfer.<br/>Name the highest gain]
    L --> N[Pitch, move line, captain line,<br/>best three, notes, settings]
    M --> N
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Draws (`src/fpl/optimizer/draws.py`) | Runs step 3d.1's team-first simulation for the needed rows only. Adds a double's two matches. A blank is 0. | Teammates move together, as in the ranges. `ranges.py` does not change, so the hourly jobs do not change. |
| Best 11 (`lineup.py`) | Tries the 8 formations. Picks the 11, the bench order, the captain and the vice. | FPL's rules, on the model's expected points. |
| Moves (`moves.py`) | Lists the candidates. Scores every move on the same draws. Picks the best move that passes the margin, with the tie-break. | One move, judged on the whole horizon, with a margin. |
| Advice (`advice.py`, `settings.py`) | Joins the parts. Gives move, hold, or a fixed message. Checks the settings file. | One function takes your team as an argument. It never asks FPL. |
| Pitch (`app/pitch.py`) | Draws a pitch from plain inputs: cards, captain, vice, out player. | Step 6a.1's model team uses the same view. |
| Words (`app/advice_view.py`, `render.py`, `style.py`) | Turns the advice into the alerts, the lines and the table. | Plain English, rule 8's notes, phone first. |
| Page (`app/streamlit_app.py`, `sources.py`) | Shows the card in "Your team". Keeps the engine's rows from the page's projections. Builds the advice once per state, in the background. | No second model run: the advice adds about 2 seconds. |
| Boundary (`tests/test_spheres.py`) | Puts `src/fpl/optimizer/` in sphere 2. | It must not read tracking, the dashboard or FPL. |

### Result on real data (2 Dec 2026, scratch runs, nothing saved)
A random squad of real players, picked by a script, with a fake team ID. No manager's team.
- **Size:** 675 players, 106 hidden. 2,200 candidate moves (531 in players), GW14 to GW19, 2,000 draws.
- **Time:** the model's rows 6 seconds (the page already makes them), the advice 1.9 seconds. On the page: "Built in 2 s". The pitch showed 2.3 seconds after the tab click.
- **Phone:** at 390 px the page is 390 px wide: no sideways scroll. A row of 5 cards fits (64 px a card).
- **20 random squads (23:49 UTC, both rules on the same moves):** 10 moves and 10 holds. The old rule (judge only the highest gain) gave 9 moves.
  The new rule changed 1 squad: it suggests +9.6 points, better in 7 of 10, where the old rule held on +11.0 points, better in 6 of 10.
  In the 10 holds no move passes. Their best moves gained 6.4 to 12.5 points over 6 gameweeks, better in 6 of 10.
  A 6-gameweek sum of FPL points is noisy, so a share above 0.8 is rare. Random squads are weaker than real ones, so real gains are smaller.

### The tests
81 new tests (63 optimizer, 17 page, 1 boundary). Every squad is hand-made: no real team ID and no real manager's data.
- **Best 11** (`tests/optimizer/test_optimizer_lineup.py`): FPL's 8 formations; a squad by hand; the formation limits; the bench order; captain and vice;
  a blank player; blanks for several players; fewer than 11 with a match; two keepers with no match; a double.
- **Moves** (`test_optimizer_moves.py`): the bank, the position, a full club, a hidden player, no move fits, an unknown selling price, money in tenths;
  a clear move by hand; a bench move gains 0; the horizon and the captain; a blank in the horizon; hold below the margin; rounding down; the price and bank tie-breaks; the best three;
  a higher gain that fails the margin, worked out from hand-made draws, does not hide a smaller move that passes; the suggestion first in the table.
- **Draws** (`test_optimizer_draws.py`): the draws give exactly step 3d.1's ranges (1,200 rows). Teammates move together (correlation above 0.5); other clubs do not (below 0.1).
  A double adds up; a blank is 0; the same seed gives the same draws; no row changes.
- **Advice** (`test_optimizer_advice.py`): rows to advice with FPL's rules; the clear move; hold; the best move that passes is suggested; the same seed; no move fits; no bank or no free transfer; a hidden squad player; unknown players; a double; GW38.
- **Settings** (`test_optimizer_settings.py`): the start values; a bad file is refused.
- **Page** (`tests/app/test_app_advice.py`): the pitch takes plain inputs; the cards, the alerts, the lines and the table; the pitch shows above the squad;
  no ID, no pitch; no rows or a bad settings file gives a message, and the rest works; the advice is built once per state; the team ID is nowhere on the page.
- **Boundary** (`tests/test_spheres.py`): the optimizer imports no tracking, no dashboard, no FPL reader and no network module.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| You made a transfer after the last deadline | The advice is for the old squad. The settings line names the deadline. | Wait for the next deadline, or judge the move by hand. |
| The margin is too strict or too loose | Almost always "hold", or a suggestion that does not pay. | Nothing now. The season replay and the journal tune `min_share` and `min_gain`. |
| A flagged starter | The orange box names him. His points already include FPL's chance. | Check the news before the deadline. Bench cover is not built yet (edge case E4). |
| The engine's rows did not load | "The advice needs the model's rows, and they did not load." | The other tabs say why. Reload later. |
| The settings file is broken | "The optimizer's settings did not load (config/optimizer.json)." | Fix the file: every key, whole numbers, values in range. |
| A player FPL's list does not know | "The best 11 needs 1 goalkeeper, 3 defenders …". No pitch. | Wait for the next daily file. Else tell the chat. |
| The advice is slow on Streamlit Cloud | "Built in N s" shows more than 30 s. | Tell the chat. Fewer draws or fewer candidates would help. |

### Fixed after the build: a squad with no flagged player (4 Dec 2026)
- **What happened:** with no one in your 15 flagged, the flag box is empty. Streamlit 1.67 stops the page on empty HTML.
  "Your team" ended with an error, and the Model team and Track record tabs did not show.
- **Why the tests missed it:** the pitch test's squad has a flagged player. The other page tests stop before the box.
- **The fix:** every part of the page goes through one function, `show_in` (`app/streamlit_app.py`). It shows nothing for empty text.
  One rule for all 32 places, not a guard on the one that failed. Some parts are empty on purpose.
- **Tests:** the whole page with no flagged player shows every tab (`test_a_squad_with_no_flagged_player_shows_every_tab`).
  No direct HTML call comes back (`test_the_page_shows_html_only_through_show_in`). On the old page, the first test fails with Streamlit's error.
- Edge case E36.

## Step 6a.1: the model team (3 Dec 2026)

**Result:** the model plays FPL with its own team, saved before each deadline, and the page scores it against two teams to beat.

Why: a team picked after the results proves nothing. This is the most honest test of the model and the optimizer together (decided 2 Dec 2026).
The tab "Model team" uses the same pitch as "Your team". You watch the model play its own team, then see what it suggests for yours.

![The Model team tab at 390 px, on a scratch copy of the real data (GW14's plan, GW13 so far). No manager's team.](img/step-6a.1-model-team-390.png)

### The three teams
| Team | Start | Each deadline |
|---|---|---|
| Model team (`model`) | A fresh £100m squad, picked on our projections | Step 6a's advice on our projections: best 11, bench order, captain, vice, one move or hold |
| No transfers (`hold`) | The model team's first squad | No transfer. The best 11 and captain on our projections. It shows what the moves earn. |
| FPL's numbers (`fpl`) | A fresh £100m squad, picked on FPL's `ep_next` | The same rules on FPL's `ep_next`. FPL gives one gameweek, so its horizon is 1 and its margin is the gain only (1.0 point). |
All three follow FPL's rules: £100m, 15 players (2 GK, 5 DEF, 5 MID, 3 FWD), 3 per club at most, one free transfer a gameweek (5 saved at most), selling prices with FPL's 50% fee.
No points hits and no chips in step 6a.1. From step 6b (3 Dec 2026) the model team and FPL's numbers follow a transfer plan, with hits (see "Step 6b" below). Chips: from step 6b.1 (4 Dec 2026, see "Step 6b.1" below).

### What the page shows
The tab order: Projections | Your team | Model team | Track record.
| Part | Content |
|---|---|
| The when line | Before the deadline: "Plan for GW14, fixed at the deadline (Sat 05 Dec 11:00 UTC)." After it: "Played in GW14." |
| The pitch | The model team's newest decision: the best 11 and the bench in order, the captain and the vice. The squad that plays: a new player is marked IN. |
| The move line | "Move: X → Y, +2.4 points over 6 gameweeks, better in 8 of 10." Or "Hold: save the transfer. The best move (X → Y) gains …". Or "First squad: picked fresh for £100m." |
| The detail line | The numbers used, the save time, the player list's time, free transfers, bank, settings, and any missed deadline. |
| The points card | Totals per team, with "Model team +12 since GW15" against each other team. Then one row per gameweek: the three teams' points, the model team's move and captain. |
| During a live gameweek | "GW15 so far (provisional): Model team 38, No transfers 35, FPL's numbers 40." From step 4.5's live read. |

### The rules
- **When:** the save job decides in the same window as the projections: a first save up to 24 hours before the deadline, a refresh in the last 3 hours. After the deadline the file is frozen.
- **Same inputs:** the decisions use main's inputs of the same run and the same model clock (step 3e.1). There is no second model run.
- **State:** the squad, buy prices, bank and free transfers come from the team's newest file before this deadline. Prices now come from the player list of the run.
- **First squad:** start from a valid cheap squad. Then make the best single swap (same position, the budget, 3 per club) until no swap gains.
  The value of a squad: over the horizon, the best 11 with the captain twice, plus the bench at 0.1. A tie goes to the swap that leaves more money, then to the lower IDs.
- **A move:** the bank gets the out player's selling price and pays the in player's price now. The in player's buy price is today's price. One free transfer is used.
- **Free transfers:** each deadline adds one, 5 at most. A first squad has none to use, so it has 1 at the next deadline.
- **A missed deadline** (no file saved before it): the team keeps its squad, 11 and captain, and gains one free transfer. No file is made after the deadline.
- **A refused refresh:** if main's refresh fails step 5b's sanity rule, the saved decisions stay (the same data).
- **The score:** FPL's points of the final 11, after FPL's automatic substitutions. A bench player who played replaces a starter with 0 minutes, in bench order.
  Keeper for keeper. The 11 keeps a valid formation (1 GK, 3–5 DEF, 2–5 MID, 1–3 FWD). The captain counts twice; with 0 minutes, the vice; if both have 0 minutes, no one.
- **Written nowhere:** the score is computed from the saved decisions and the results, like the Track record.
- **Provisional:** during a live gameweek, step 4.5's points so far (the 11, the captain twice). Automatic substitutions come at the end.

### The files (`data/model_team/<team>/gwNN.json`)
One file per team per deadline. It holds: the 15 players (name, position, club, buy price, price, selling price, points, flag), the 11 and the bench in order,
captain, vice, formation, the move or hold (gain, "better in N of 10"), the best three moves, bank, free transfers, the missed deadlines, the settings,
`code_version`, `model_clock` and `saved_at`. A file counts only if its `saved_at` is before its `deadline_time` (both in the file).
`config/optimizer.json` adds `fpl_min_gain` (1.0) and `start_gameweek` (null: the first deadline the save job reaches; each team's first file records it).

### Flow
```mermaid
flowchart TD
    A[Save job run, inside a deadline window] --> B[Projections saved: main's inputs, one model clock]
    B --> C{main's refresh refused<br/>by the sanity rule?}
    C -- Yes --> D[Keep the saved decisions]
    C -- No --> E[For each team: the newest file<br/>before this deadline]
    E --> F{A file?}
    F -- No --> G[First squad: cheap valid squad,<br/>then best single swaps]
    F -- Yes --> H[State: squad, buy prices, bank,<br/>free transfers + missed deadlines]
    H --> I{Which team?}
    I -- Model --> J[Step 6a's advice: move<br/>if 7 of 10 and 1.0 point]
    I -- No transfers --> K[No move]
    I -- FPL's numbers --> L[Move on ep_next<br/>if it gains 1.0 point]
    G --> M[Best 11, bench, captain, vice]
    J --> M
    K --> M
    L --> M
    M --> N[Write data/model_team/team/gwNN.json<br/>with code version and model clock]
    N --> O[Push with the projections]
    O --> P[Results locked: the score,<br/>auto-subs, captain or vice]
    P --> Q[Tab: pitch, move line, points per gameweek]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Decide and save (`src/fpl/optimizer/team.py`) | Reads each team's state, picks a first squad or a move, the 11 and the captain. Writes one file per team. | The decision must exist before the deadline. Sphere 2: it reads no FPL answer and no tracking. |
| Save job (`src/fpl/model/points/save.py`) | Calls the teams after the projections, with the same inputs, model clock and window. | One model run and one clock: the same data, commit and clock give the same file. |
| Settings (`config/optimizer.json`, `settings.py`) | Adds `fpl_min_gain` and `start_gameweek`. | Every setting is in the file, so a change leaves a trace. |
| Score (`src/fpl/record/model_team.py`) | Plays each decision against the locked results: auto-subs, captain or vice. Totals and the model team against the others. | Sphere 3 judges; it changes nothing. |
| Tab (`app/model_team_view.py`, `render.py`, `pitch.py`, `streamlit_app.py`, `sources.py`) | Shows the newest decision on the pitch, the move line and the points per gameweek. | The same pitch as "Your team". Phone first. |
| Push (`.github/workflows/projections.yml`) | Pushes `data/model_team` with `data/projections`, through `push.sh`. | The files reach the repo in the same commit. |
| Checks (`tests/test_dry_run.py`, `src/fpl/model/points/check.py`) | The dry run saves, refreshes and freezes the three files. The step 3d check finds missed or late files. | The save job is on the hourly path: the dry run is its main test. |

### Result on real data (3 Dec 2026, scratch copies of `data/`, nothing pushed)
- **GW14 save at deadline − 2 h:** projections and three files in 12 seconds. The model team's first squad took 13 swaps, captain B.Fernandes, £0.0m left.
  FPL's numbers: captain Wirtz, £13.4m left. A refresh 1 hour later: main's refresh failed the sanity rule (the copy's data was 52 hours old), so the decisions stayed.
- **GW15 from GW14's files:** all three teams held. The model team's best move gained 0.07 points, better in 4 of 10.
- **GW13 on GW13's deadline copy:** three decisions in 6.6 seconds. FPL's live GW13 (3 Dec, 9 of 10 matches finished): model team 54, no transfers 54, FPL's numbers 47 so far.
- **The screenshot:** GW14 decided from GW13's files. The model team holds (best move +0.8, better in 5 of 10). FPL's numbers move Longstaff → Barnes (+2.4 on `ep_next`).
- **Phone:** at 390 px the page is 390 px wide: no sideways scroll.
- **The dry run:** all three files saved, refreshed and unchanged after the deadline; the whole dry run took 25 seconds (limit 120).

### The tests
Every world is hand-made: no real team ID and no real manager's data.
- **Decisions** (`tests/optimizer/test_optimizer_team.py`): the first squad keeps FPL's rules for each team; a budget that binds; no valid squad; no single swap gains;
  a move updates bank, buy prices and free transfers; the selling price uses the fee; a missed deadline adds a free transfer, 5 at most; the no-transfers team; FPL's numbers;
  no move fits the bank; a hidden player stays, scores 0 and goes first; a blank and a double; the same data, commit and clock give the same bytes; a failed team; frozen after the deadline.
- **Save job** (`tests/model/points/test_points_save_model_team.py`): main's inputs and the model clock; the window; a later start; a failure is a PROBLEM line; a refused refresh holds the decisions.
- **Score** (`tests/record/test_record_model_team.py`): captain twice; the vice; both with 0 minutes; keeper for keeper; a valid formation; a missed deadline; a late file; totals; step 4.5's points so far.
- **Tab** (`tests/app/test_app_model_team.py`): the cards and IN; every line; the totals and the table; the page with and without a decision; the hidden rule equals the dashboard's.
- **Job path:** the dry run checks each team's file against FPL's rules; the workflow test checks the push of both folders; the boundary test puts `team.py` in sphere 2 and the score in sphere 3.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| No valid squad from the player list | "PROBLEM: model team (model): no decision for GWnn" in the save job; the run is red. The projections are still saved. | Read the line. The next run tries again. |
| A deadline with no save | Step 3d check: "Model team (model): missed GWnn" (INFO). The team keeps its squad and gains a free transfer. | Check why the save job did not run (Actions). |
| A file saved after its deadline | Step 3d check: PROBLEM "not proven to be saved before the deadline". The file does not count. | Tell the chat. Never edit the file. |
| main's refresh failed the sanity rule | "Model team (model): main's refresh failed the sanity check, so the saved decision stays." | Nothing: the first save stands. |
| A player leaves the league | He stays in the squad with 0 points until a move sells him. | Nothing: the gain sells him when a move passes. |
| The settings file is broken | "PROBLEM: model team: the optimizer's settings cannot be read". No decision is saved. | Fix `config/optimizer.json`. |

## Step 6b: a transfer plan over the horizon (3 Dec 2026)

**Result:** the optimizer plans the next 6 gameweeks: how many moves each week, when to save a free transfer, and when a −4 hit pays.

Only this gameweek's moves are fixed. The later weeks are a plan that changes with new data.
"Your team" and the model team both use it. The step file is `docs/steps/step-6b-transfer-plan.md`.
Review fixes (3 Dec 2026): this week's moves must pass the margin alone (rule b); one 11 and one captain per card; a flaky step 1.7 test fixed.

![The "Your team" card with the plan strip at 390 px, on real data, with a squad picked by a script. No manager's team.](img/step-6b-plan-390.png)

### What the page shows
| Part | Content |
|---|---|
| The pitch | The 11 after this week's moves, in both tabs. IN on each new player (one or two). Its captain is the captain line's and the strip's first row's. |
| The move line | Names the players out: "This week: X → Y, A → B (−4). These moves, then hold, gain +2.2 points over 6 gameweeks (hits taken off), better in 8 of 10. The whole plan gains +3.1 points …, better in 9 of 10. It makes 2 more moves later." |
| | With no later move: one set of numbers, "The plan gains …". Or "This week: save the transfer. The plan gains …". Or "Hold: save the transfer. No plan passes the margin. The best plan (…) gains …". |
| The captain line | The captain and vice of the 11 after the moves, and "better in N of 10" for the captain against the vice. |
| The strip "Plan" | One row per gameweek: the moves or "Save", the hit (−4), the captain and the free transfers. This week: "fixed". Later weeks: "planned, can change". |
| Best single moves | Step 6a's best three single moves. "(this week)" marks one when this week's plan is that one move. |
| The settings line | Adds the hit margin, the moves a week and the plans kept: "with a hit 8 of 10, 2.0 points; up to 2 moves a week, 20 plans kept". |

### The rules
- **A plan:** for each gameweek of the horizon, 0, 1 or 2 moves (`max_moves`). FPL's rules: one more free transfer each week, 5 saved at most.
  Each move beyond the free ones costs 4 points. A hit leaves no free transfer, so the next week has 1.
- **The search (a beam):** start from "hold every week". Each week, extend each kept plan with: hold, the best 30 single moves, and each pair among the best 12.
  A pair must fit the bank and keep 3 players per club at most. Keep the 20 best plans. Also keep the best plan for each count of free transfers, and "hold so far".
  Why the extra plans: in a week with many small gains, a plan that saves a transfer would not survive.
- **A plan's value:** each week, the best 11 and the captain (twice), picked on the projections and scored on the mean of the draws. Hits are taken off.
  The weeks not planned yet hold the squad.
- **The score:** each plan's points per draw over the horizon, minus hits, against "hold every week" on the same draws. The mean gives the gain; the share above 0 gives "better in N of 10".
- **Step 6a is a plan too:** each of 6a's single moves (this week, then hold) joins the plans, with 6a's own numbers. So 6b never gives worse advice than 6a on the same data.
- **The margin:** no hit in the plan: 6a's margin (7 of 10 and 1.0 point). A hit in any week: a clear win, 8 of 10 and 2.0 points after the hit.
- **Rule (b), this week alone (review, 3 Dec 2026):** a plan that moves this week also needs "this week's moves, then hold" to beat "hold every week" on the same draws.
  The margin is 6a's, or the hit margin if this week's moves take a hit. A plan that holds this week needs the whole-plan test only.
  Why: real GW14 numbers, a test squad: a pair with a −4 was better in 7 of 10 alone. Later moves lifted the whole plan to 8 of 10.
  "Move now" is not compared with "wait a week": waiting nearly always looks as good, so the model would never move.
  A 6a single move is its own "alone", so its test does not change. With a horizon of 1, rule (b) is the whole-plan test.
- **This week's decision:** the first week of the best plan that passes. "Best" is the highest gain; price breaks a tie inside 0.1 points (as in 6a), then more money left.
- **No plan passes:** hold this week. The strip then shows the best plan that holds this week, if it gains; else "save" every week. The line names the best plan's numbers.
- **The model team:** follows its plan. Only this week's moves are made. Its file saves the whole plan and the hit; the score takes the hit off once, in that gameweek.
- **FPL's numbers team:** the same search on FPL's `ep_next`, one gameweek, no draws. A plan passes with a gain above 0 and at least 1.0 point (with a hit: 2.0). With a horizon of 1, it never saves a transfer on purpose (a limit).
- **A first squad:** no move this week; 1 free transfer next week. The model team's first file holds a plan too.

### The settings (`config/optimizer.json`)
| Setting | Value | Meaning |
|---|---|---|
| `beam` | 20 | Plans kept after each week |
| `singles` | 30 | Best single moves tried per week and plan |
| `pair_pool` | 12 | Pairs come from the best 12 single moves |
| `max_moves` | 2 | Moves per week (1 to 3 allowed) |
| `hit_min_share` | 0.8 | A plan with a hit must be better in 8 of 10 |
| `hit_min_gain` | 2.0 | ... and gain 2.0 points or more after the hit |
All six are a guess, written down. The season replay and the model team tune them. Each decision records the values it used.

### Limits (written down)
- **In players** come from step 6a's candidates: players one move can pay for this week. A dearer player that a later bank could pay for is not looked at.
- **Pairs** come from the best single moves. A pair that sells two players to pay for a dearer one is not searched.
- **Prices** stay as now over the horizon. A player bought in the plan sells at that price.
- **FPL's numbers** cover one gameweek only, so that team cannot plan ahead.
- **A stepping stone** (a move that pays only together with a later move) fails rule (b). It is not made this week.

### Flow
```mermaid
flowchart TD
    A[Squad, selling prices, bank, free transfers] --> B[Step 6a: draws, best 11, single moves]
    B --> C[Beam search, week by week]
    C --> D[Each kept plan: hold, best 30 singles,<br/>pairs of the best 12]
    D --> E[Free transfers and hits<br/>by FPL's rules]
    E --> F[Keep 20 best + best per free count<br/>+ hold so far]
    F --> G{Last week?}
    G -- No --> C
    G -- Yes --> H[Score each plan per draw<br/>against hold every week]
    B --> H
    H --> I{A hit in the plan?}
    I -- No --> J[Margin: 7 of 10, 1.0 point]
    I -- Yes --> K[Margin: 8 of 10, 2.0 points]
    J --> R{Moves this week?}
    K --> R
    R -- Yes --> S[Rule b: this week's moves, then hold,<br/>must pass too: hit margin with a hit now]
    R -- No --> L{Any plan passes?}
    S --> L
    L -- Yes --> M[Best plan: make this week's moves<br/>or save]
    L -- No --> N[Hold: show the best plan's numbers]
    M --> O[Your team: the 11 after the moves,<br/>move line, captain, strip]
    N --> O
    M --> P[Model team: file with plan and hit]
    N --> P
    P --> Q[Score: points minus the hit]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Plan search (`src/fpl/optimizer/plan.py`) | Plans the moves of each week, with free transfers and hits. Scores each plan against "hold every week" on the same draws. | One move a week cannot see that saving a transfer, or a −4, pays later. |
| Rule (b) (`plan.py`: `Candidate.alone`, `Margin.passes`) | Scores "this week's moves, then hold" for each plan that moves now. Both tests must pass. | This week's moves must not ride on later moves that may never happen. |
| This week's 11 (`plan.py`: `Plan.lineup`, `xpts`, `captain_share`) | Gives the 11, the captain and the card points after this week's moves, on the same draws. | One 11 and one captain per card: the pitch, the captain line and the strip agree. |
| Shared inputs (`src/fpl/optimizer/advice.py`) | Step 6a's work in two parts: prepare the inputs once, then advise. The plan reuses the draws and 6a's scored moves. | Same draws, same numbers: 6b can never be worse than 6a. One preparation saves time. |
| Settings (`config/optimizer.json`, `settings.py`) | Six new settings, checked when the file loads. | Every setting is in the file, so a change leaves a trace. |
| Model team (`src/fpl/optimizer/team.py`) | Follows the plan: makes this week's moves, saves the plan and the hit, and rule (b)'s numbers (`this_week`). FPL's numbers: horizon 1. Reads 6a.1 files too. | The model team must play FPL with the same tools as your advice. |
| Score (`src/fpl/record/model_team.py`) | Takes the hit off in the gameweek it was made. Shows two moves and the hit in the row. | A hit is part of the result. Sphere 3 judges; it changes nothing. |
| Page (`app/advice_view.py`, `model_team_view.py`, `render.py`, `pitch.py`, `style.py`, `streamlit_app.py`) | The move line with rule (b)'s numbers, the strip "Plan", one or two IN marks on the 11 after the moves. | You see the whole plan, which part is fixed, and why this week's moves pass. Phone first: the text wraps. |
| Test fix (`tests/test_capture_readers.py`) | Builds the two fake folders with one fixed save time. | A clock tick between the two builds changed the newest save and failed the test. |
| Dry run (`tests/test_dry_run.py`) | Checks that the model team's files hold the plan: this week first and fixed, the moves made, the hit by FPL's rule. Reports each team's time. | The save job is on the hourly path: the dry run is its main test. |

### Result on real data (3 Dec 2026, scratch runs, nothing saved)
Random squads of real players, picked by a script. No manager's team.
- **Time per squad:** about 7 seconds (draws 1 s, 6a's moves 2.4 s, the beam 3.5 s). Limits: 30 s on the page, 60 s per team in the save job.
- **The page:** "Built in 7 s". At 390 px the page is 390 px wide: no sideways scroll. The strip wraps.
- **The dry run:** passed in 63 to 68 seconds (limit 120). The code before step 6b took 56 seconds on the same machine, so 6b adds about 10 seconds.
  The model team's first squad and its plan took 4 seconds in each save.
- **Random squads are weak:** their plans make many moves, often with a hit. A real squad gains less.

### The tests
Every world is hand-made: no real team ID and no real manager's data.
- **Plan** (`tests/optimizer/test_optimizer_plan.py`): FPL's rules for free transfers and hits; never more than 5 saved; saving pays before a clear double move; a hit only when it passes the hit margin;
  4 points per extra move; a blank gameweek; a pair before a double; a bank that allows no pair; a player bought and sold a week later; hold shows the best plan;
  FPL's numbers; a first squad; price breaks a tie; horizon 1 and one move give 6a's decision; never worse than 6a; a 6a move stays single; the same seed gives the same plan;
  the beam keeps "hold so far"; FPL's rules on the engine world; no bank or no free transfer; unknown players; no row changes.
  Rule (b): a pair with a hit, better in 7 of 10 alone, that rides on a later move to 8 of 10 is not made this week (the old rule made it); a single move that passes alone is still made;
  a stepping stone is not made (the plan saves); with a horizon of 1, rule (b) is the whole-plan test.
- **Model team** (`test_optimizer_team.py`): free transfers and hits after the plan's moves; a hit leaves 1 free transfer next week; FPL's numbers can take a hit; the file holds rule (b)'s numbers.
- **Score** (`tests/record/test_record_model_team.py`): the hit is taken off once; a file of step 6a.1 still reads.
- **Page** (`tests/app/test_app_advice.py`, `test_app_model_team.py`): two OUT and two IN marks; every line, with rule (b)'s numbers; the strip; the card order; a 6b file and a 6a.1 file in the tab.
  One captain: in a hand-made world the in player (Star Mid) becomes the captain; the pitch, the captain line and the strip's first row all name him. The Model team strip's first row names the file's captain.
- **Step 1.7 test fix:** two builds one second apart gave different newest saves before the fix, and the same after it (a scratch run).
- **Dry run:** the model team's files hold a plan; the no-transfers team has none.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| The plan is slow on Streamlit Cloud | "Built in N s" shows more than 30 s. | Tell the chat. A smaller `beam`, `singles` or `pair_pool` helps. |
| The save job is slow | "decided in N s" in the job's line is above 60 s. | Tell the chat. The same settings help. |
| The hit margin is too loose or too strict | Many −4 moves that do not pay, or never a hit. | Nothing now. The model team's record and the season replay tune it. |
| The plan changes every week | The later weeks of the strip differ from last week's. | Expected: only this week is fixed. The watch list checks that the model team made last week's fixed moves. |
| A dearer player is never planned | The plan never saves money for a big move. | A written limit. Tell the chat if it matters. |
| An old file (step 6a.1) in the tab | The move line as before, no strip. | Nothing: old files still read. |
| Rule (b) is too strict | The model team seldom moves; the move line of a hold names a best plan whose moves pass only with later moves. | Nothing now: a written limit (stepping stones). The model team's record shows the cost. |
| The 11 on the pitch is not the one you have now | The pitch shows the in players (IN) and not the players out. | Expected: it is the 11 after this week's moves. The squad table below shows your 15 now. |

## Step 5.2: the neon space look (3 Dec 2026)

**Replaced by step 11b (4 Dec 2026):** the Forecast look. This part stays as the record of step 5.2.

**Result:** the dashboard has the look of the design sketch: a dark star-field page, neon cards and the name FPL·ORBIT. No number, label or order changed.

The step file is `docs/steps/step-5.2-neon-look.md`; the sketch is `docs/img/step-5.2-sketch.png`. Dashboard only: no model, job or saved file changed.

![The sketch (top) and the build at 390 px (below): Your team, Model team, Track record. A scratch copy of the real data and a hand-made squad of real players; no manager's team.](img/step-5.2-side-by-side.png)

### What changes on the page
| Part | Before | Now |
|---|---|---|
| Page | Light grey, white cards, Inter | Dark (`#07040D`); still stars above the header and in the margins, never behind text; dark cards with neon edges; Space Grotesk and Bungee |
| Header | "FPL Projections"; the data age at the end of the line | "FPL·ORBIT" in pink Bungee; the data age in a pill (teal; orange when the data check warns); a still planet (decor) |
| Tabs | Streamlit's underlined tabs | Pills: the selected one lime with dark text. Same names, same order |
| Cards | One look | One edge colour per kind: pitch purple, flags yellow, move card lime or cyan, so far cyan, Scoreboard pink, price forecast yellow, why we missed teal, "Check the data" orange, others line |
| Pitch | Teal stripes, white cards | Dark, purple frame, faint halfway line and circle; cyan player cards, points in lime Bungee, yellow edge for a flag |
| Move card | Lines under the bench | The same lines in the same order, inside a card: lime when it makes a move, cyan when it saves or holds |
| "Better in N of 10" | In the move line only | The line stays; ten dots under it, N filled lime, with "N of 10" |
| The bar | One line | The line stays; six boxes GW13 to GW18: pass lime, fail pink, no data or not yet dashed |
| Tiles | Plain numbers | Bungee; ours lime when it beats FPL's, pink when it does not |
| Projected-points cells | A light blue scale | Four dark-to-light cyan steps, the same edges (3.5, 5, 7) |
| Good and bad | Blue against orange | Lime against pink; orange means a problem; yellow means "look here" |
| A miss's direction (bias, Biggest misses) | Blue (too high) against orange (too low) | Cyan (too high) against purple (too low): a direction, not good or bad |

### The rules
- **Only the look changes.** Every number, label and order stays. The exceptions: the name, the dots and the six boxes (they show numbers the page already has).
- **One place for the look.** Every colour, font and radius is a name in `app/style.py`; Streamlit's own controls take theirs from `.streamlit/config.toml`. A test fails if a colour value appears elsewhere in `app/`.
- **Colour never carries meaning alone.** A sign, an arrow or a word goes with it (+2.4, −4, ▲, "pass", "fixed").
- **Contrast:** text 4.5:1 or more on its own background; a mark that carries meaning (an empty dot, a flag edge) 3:1 or more. A test checks every text colour on every background.
- **Nothing moves.** Glows and stars are still. Glow only on cards and the pitch, never on table cells (slow on phones).
- **No star behind text.** A star between two words reads like the "·" separator. The main column is solid over its content box, so stars show only in its padding: above the header, in the side margins, at the bottom.
- **A miss's direction is not good or bad.** Too high and too low are both errors: cyan and purple, not lime and pink. The sign and the side say the direction too.
- **Phone first.** At 390 px no tab scrolls sideways; wide tables scroll inside their box. The four tab pills fit one row at 390 px and wrap on a narrower phone.
- **Stable selectors.** The CSS for Streamlit's parts uses `data-testid`, `role` and `aria-selected`, never Streamlit's generated class names.

### Flow
```mermaid
flowchart TD
    A[app/style.py: colour, font and radius names] --> B[PAGE_CSS: page, header, cards, pitch, tiles]
    A --> C[TABLE_CSS: the tables, also inside the tap-able table]
    D[.streamlit/config.toml: the same colours] --> E[Streamlit's controls: tabs, buttons, search, boxes]
    F[render.py: numbers in, HTML out] --> G{Which card?}
    G --> H[card kind: its edge colour]
    G --> I[move card: lime for a move, cyan for hold]
    F --> J[ours against FPL's: lime or pink tile]
    F --> K[the move line's first better in N: ten dots]
    F --> L[step 4.2's result per gameweek: six boxes]
    B --> M[The page]
    C --> M
    E --> M
    H --> M
    I --> M
    J --> M
    K --> M
    L --> M
    F --> O[a miss's direction: cyan too high, purple too low]
    O --> M
    A --> N[tests/app/test_app_look.py: contrast, heat steps, one place for colours]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Theme (`.streamlit/config.toml`) | A dark theme with the same colours: background, cards, text, lime primary, line borders, cyan links; info boxes cyan, warnings and errors orange. | Streamlit's own controls then match the page without extra CSS. |
| Names (`app/style.py`) | Every colour, the card kinds (edge, background, title), the heat steps, the fonts, the radii, the stars, and the pairs the contrast test checks. | One place for the look. The old light names went; this file keeps a way back. |
| Header and tabs (`render.header`, `style.STREAMLIT_CSS`) | FPL·ORBIT, the data-age pill, the line under it, a planet in its own cell; the tabs as pills. | The name and the data age are the first things you see (risk R12). |
| Cards (`render.card(kind=…)`) | One edge colour per card kind. Card titles in Bungee, in the edge colour (purple on plain cards). | The kind of a card shows at a glance. |
| Pitch and move card (`render.advice_card`, `model_team_card`, `style.PITCH_CSS`) | The dark pitch, neon player cards, badges and tags; the move card around the move line and the lines under it. | The look of the sketch; lime against cyan tells a move from a hold. |
| Tones (`render.tone`, `render.tile`) | Ours lime when it beats FPL's number, pink when it does not. | The key comparison is quick to find. The numbers stay next to each other. |
| Dots (`render.better_dots`) | Ten dots for the move line's first "better in N of 10". The number comes from the line itself. | The margin at a glance; the dots can never disagree with the line. |
| The bar's boxes (`render.bar_boxes`, `record_view.bar_gameweeks`) | Six boxes from step 4.2's result per gameweek in the bar's season. | The bar's six gameweeks at a glance (risks R4, R5). |
| Direction colours (`style.TOO_HIGH`, `style.TOO_LOW`) | Bias by position and Biggest misses: too high cyan, too low purple. Their notes name them ("Purple to the left = too low", "+ cyan = too high"). | A miss either way is an error. Lime and pink would say good and bad. |
| Stars (`style.STREAMLIT_CSS`, `style.STARS`) | The stars stay on the page background. The main column is solid over its content box. Four stars sit in a phone's 16 px margins. | No star behind text: a star between two words reads like "·". |
| Tests (`tests/app/test_app_look.py`) | Contrast of every pair, the heat steps rise in lightness, no colour value outside `style.py`, the theme matches `style.py`, the header, the card kinds, the tones, the dots, the boxes, nothing moves. | The rules of the step, checked on each push. |

### The tests
- **Contrast** (WCAG 2.2): 9 text colours on 16 backgrounds, dark text on lime and pink, each heat step with its own text colour: all 4.5:1 or more. 6 mark colours on the 16 backgrounds, and the two direction colours on the bias track: 3:1 or more.
  The test found two real faults while building: on the first lime-tinted rows, pink (the −4 on this week's plan row) was 4.4:1 and the faint mark 2.9:1. Both tints are darker now.
- **The theme** uses only colours of `style.py`, and its text, link and box colours pass 4.5:1 on their backgrounds.
- **One place:** no `#hex`, `rgb()` or `hsl()` value and no named colour in any file of `app/` but `style.py`.
- **Heat steps:** the four steps rise in lightness; the edges stay 3.5, 5 and 7.
- **Direction colours:** the bias chart and Biggest misses use cyan and purple, never lime or pink; the notes name them.
- **No star behind text:** the star field sits on the page only, and the main column is solid over its content box.
  By hand at 390 px, on the four tabs: every visible text box lies inside the solid column (0 outside).
- **Two changed tests,** both about the look: the page test looks for "FPL·ORBIT" instead of "FPL Projections" (the name, the step's exception);
  the cell colour test uses the new heat names. No test about text or numbers changed.
- **By hand (scratch copy):** the four tabs at 390 px (page width 390 px: no sideways scroll), Projections at 1200 px, with a hand-made squad of real players and a team ID FPL does not have.
  The images: `docs/img/step-5.2-projections-390.png`, `-your-team-390.png`, `-model-team-390.png`, `-track-record-390.png` and `-projections-1200.png`.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| The old theme stays after the merge | The page is light. | Reboot the app at share.streamlit.io (`.streamlit/config.toml` loads at start). |
| Streamlit renames its inner parts in an update | The tabs lose their pill look, or an underline comes back. The page stays dark and readable (the theme). | Ask Claude to update `style.STREAMLIT_CSS`. It uses `data-testid`, `role` and `aria-selected` only. |
| The fonts do not load | A plain sans-serif. Names already end in "…", so nothing overflows. | Nothing: the page still works. |
| A phone narrower than 375 px | The tab pills wrap to two rows. | Expected: never a sideways scroll. |
| Glow slows an old phone | Scrolling is slow on the pitch. | Tell the chat: the glow is one name in `style.py` (`glow`). |
| A dark page in bright sunlight | Harder to read. | Accepted; the contrast rule keeps the text strong. |

## Step 4.5.1: the projection under the points (4 Dec 2026)

**Result:** during a live gameweek, "Your team" shows each player's saved projection under his points so far, and the line compares the two totals.

Why: you see at a glance who beat his projection this week, and who did not. The Track record stays the judge: this step adds no score and no check.
Dashboard only (`app/`): it reads saved files and changes none. Not on the hourly jobs' path. The step file is `docs/steps/step-4.5.1-projected-under-points.md`.

![Your team at 390 px during GW13: FPL's real live answer, the saved GW13 file and a made-up squad (team ID 999999999, which FPL does not have).](img/step-4.5.1-your-team-390.png)

### What the page shows
| Where | Content |
|---|---|
| Each player, under his points so far | "proj 5.2", muted, under step 4.5's note ("×2 · finished"). The captain's is ×2 ("proj 10.7"), ×3 with Triple Captain. A bench player's is his own. A double gameweek: both matches. |
| A player with no match | "no match" only: no projection. |
| No file | "proj –" under every player, and the line says "No projection was saved before the GW14 deadline." |
| A rebuilt file | "proj 5.2 · rebuilt", and "(rebuilt file)" in the line. |
| The line, while matches are left | "GW14 so far: 30 points (provisional), 5 of 11 players' matches finished. The 5 finished players: 3 points, projection 7.0." |
| The line, every match finished | "GW13 so far: 51 points (provisional), 11 of 11 players' matches finished. Their projection: 54.9." |
| Colour | None for good or bad. Above or below the projection is a miss, not a win (step 5.2's rule). |

### The rules
- **The file:** main's file that the Track record scores, chosen by step 4's own functions. A saved file counts if its meta proves a save before the deadline. With no saved file, a rebuilt file that meets rule 5 counts. Else "–".
- **The rows:** only the rows made for the gameweek itself. A player's projection is the sum of the rows of the matches FPL lists for him now. A match postponed after the deadline drops out with its row (edge case D15).
- **The same multiplier as the points:** FPL's multiplier from step 4.5 (captain ×2, Triple Captain ×3, Bench Boost adds the bench). A bench player not added shows his own.
- **The same players on both sides of the line:** the players who count and whose every match has finished (or who have no match). These are step 4.5's "5 of 11".
  Step 4.5's total (30 points) stays: it also holds points from matches still on. So the line adds the finished players' own points next to their projection.
- **Before the first of your players' matches has finished:** no comparison. A player with no match adds 0 on both sides.
- **A Free Hit at the live deadline:** the line counts the Free Hit squad, the projection too. The table shows the squad that comes back, with no live column.
- **The file stays in the page's memory** until a file of main changes (a rebuilt file can come after the deadline), or 10 minutes.

### Flow
```mermaid
flowchart TD
    A[Your team, live gameweek<br/>step 4.5's points so far] --> B{Main's file for<br/>this gameweek?}
    B -- saved before the deadline --> C[Saved file]
    B -- no saved file --> D{Rebuilt file that<br/>meets rule 5?}
    D -- yes --> E[Rebuilt file, marked rebuilt]
    D -- no --> F[No file: proj – and<br/>a line that says so]
    B -- saved after the deadline --> F
    C --> G[Rows made for this gameweek]
    E --> G
    G --> H[Each player: sum of the rows of<br/>his matches FPL lists now]
    H --> I[x the multiplier of his points:<br/>captain x2, bench own]
    I --> J[Cell: proj N under the points]
    I --> K[Line: the finished players'<br/>points and projection]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| The file (`app/sources.py`, `live_projection`) | Picks main's file for the live gameweek with step 4's `saved_files` and `rebuilt_files`, and keeps the rows made for it. | The number under the points is the number the Track record judges. One rule for both. |
| The numbers (`app/team_view.py`, `projected`) | Sums each player's rows for his matches now, applies his multiplier, writes the note, and adds the finished players on both sides. | Points and projection must compare like with like. |
| The line (`app/team_view.py`, `projection_text`) | Adds the comparison to step 4.5's line, or says what is missing. | The line shows the totals at a glance. |
| Show (`app/render.py`, `app/streamlit_app.py`) | Puts "proj N" under the note in the muted colour. Loads the file once and keeps it. A file that does not load: the line says so, and the rest works. | You see each player's projection next to his points. |

### The tests
20 new tests in `tests/app/test_app_projected.py`, with hand-made live answers (`tests/live/fake_live.py`) and hand-made files. The team ID is one FPL does not have. No test asks FPL.
- Each player: the projection under the points, captain ×2, Triple Captain ×3, a double gameweek's sum, a bench player's own, "no match" (also when the file had his postponed match), "–" with no file and for a player not in the file, "rebuilt".
- The line: the finished players are worked out again in the test, and both totals use them. Every match finished; Bench Boost; before the first match ends; no file; a file that does not load; a Free Hit.
- The file: a saved file before the deadline; no file; a rebuilt file only with no saved file and only when it meets rule 5 (and with no git history); a file saved after the deadline counts not and blocks a rebuilt file; the memory key changes with a new file.
- The page: the projection shows under the points, the line compares, and the ID is nowhere on the page; a file that does not load leaves the rest working.
- One old test changed: step 4.5's page line now ends its first sentence with "No projection was saved before the GW12 deadline." (its fake data has no GW12 file).
- A check that the tests can fail: with the multiplier removed, or with every player counted in the line, 5 tests fail.
- All 1,541 tests pass, the dry run included.
- **By hand:** the app on this machine with FPL's real GW13 answer (4 Dec 2026, 08:06 UTC: 11 of 11 matches finished), the saved GW13 file and a made-up squad. 51 points, projection 54.9.
  At 390 px the page has no sideways scroll (page width 390 px). The image: `docs/img/step-4.5.1-your-team-390.png`.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| No file was saved before the deadline (a missed save) | "proj –" under every player; the line: "No projection was saved before the GW14 deadline." The Track record counts that gameweek as a fail. | Run Actions › Rebuild projections (mode fill). Then "rebuilt" shows. |
| The file cannot be read | The line: "The saved projection did not load." The rest of the page works. | Tell the chat. The file is frozen: never edit it. |
| A match moves after the deadline | That match's row drops out; a player left with no match shows "no match". | Nothing: expected (edge case D15). |
| A player is not in the file | "proj –" under his points; he adds 0 to the line's projection. | Rare: the file holds every player FPL listed before the deadline. |

## Step 6b.1: chips (4 Dec 2026)

**Result:** each week the optimizer decides whether to play a chip, and plans the week of each chip left, for your team and the model team.

The four chips are Wildcard, Free Hit, Bench Boost and Triple Captain. Set 1 ends at the GW19 deadline (Fri 1 Jan 2027, 18:30 UTC, from FPL's data). A chip not played by then is lost.
The step file is `docs/steps/step-6b.1-chips.md`. Risk R19 (chip rules) is its subject.

![Your team at 390 px with a Wildcard this week: hand-made FPL answers (team ID 999999999), a random squad of real players picked by a script. No manager's team.](img/step-6b.1-chip-now-390.png)
![Your team at 390 px with chips planned: the model team's first squad as a hand-made team (team ID 999999999). No manager's team.](img/step-6b.1-chips-planned-390.png)

### FPL's rules (help text of FPL's web app, read 4 Dec 2026)
| Chip | FPL's words | What the code does |
|---|---|---|
| Triple Captain | "The points scored by your captain will be tripled instead of doubled in a Gameweek." "The triple points bonus will be passed to your vice-captain. If your vice-captain doesn't play either then the bonus is lost, the chip isn't returned." | The score: the captain three times; with 0 minutes, the vice three times; neither played: no bonus. |
| The vice-captain | "Your vice-captain comes into play if your captain plays no minutes in the Gameweek." "If both captain and vice-captain play no minutes in a Gameweek, then no player's score will be doubled." | The same rule as step 6a.1's score, now ×3 with the chip. |
| Bench Boost | "The points scored by your benched players in a Gameweek will be added to your total." | All 15 count. No automatic substitutions. |
| Free Hit | "Make unlimited free transfers for a single Gameweek. In the next Gameweek, your squad will return to how it was at the start of the last Gameweek." "The Free Hit chip cannot be played in consecutive Gameweeks." | A new squad for one week, no hit. The old squad returns at the next deadline. Never two weeks in a row, also GW19 and GW20. |
| Wildcard | "Make unlimited permanent transfers in a Gameweek without incurring the usual 4 point cost for each." | A new squad for good, no hit. |
| Saved transfers | "when playing either a Wildcard or your Free Hit chip, any saved free transfers are retained for the following Gameweek" | Kept, with no new one (step 1.8's rule). |
- **Windows:** from FPL's `chips` list in the deadline copy (step 2's new `load.chips`), never from the code. One chip per gameweek.

### What the page shows (both tabs)
| Part | Content |
|---|---|
| The chip line | A chip this week leads the move card, and the card turns lime: "Play Wildcard: a new squad for good, with no hit. +36.8 points against waiting, better in 9 of 10." |
| | No chip: under the move line, "No chip this week. The best chip now, Triple Captain, gains +0.4 points against waiting, better in 4 of 10: below the margin (7 of 10 and 2.0 points)." |
| A Wildcard or Free Hit this week | The pitch shows the new squad with IN marks. The move line lists the moves: "(15 moves, no hit)". A Free Hit adds "Your squad returns at the GW15 deadline." Both add "The next deadline keeps your N free transfers, with no new one." |
| The strip "Plan" | A yellow tag before the moves of each chip week: WC, FH, BB, TC (a screen reader hears the name). |
| Lines under the strip | "Planned: …", "Later, beyond the horizon: …", "On hold: …", "Not planned: …", and "Set 1 ends at the GW19 deadline (Fri 1 Jan): 4 chips left, 6 deadlines." |
| The note (Your team) | "If you already played a chip for GW14, this advice does not know it. FPL shows a chip only after the deadline." |
| The settings line | Adds "a chip 7 of 10 and 2.0 points against waiting, a Wildcard 8 of 10 and 6.0 points". |
| Model team: points | A "Chip" column once a chip has played. Each tile adds "· chips +N (TC, BB)". |

### The rules: four stages
1. **The plan without chips:** step 6b's plan, on draws of every player you can buy. So a Free Hit or Wildcard squad scores on the same draws.
2. **Each chip's value in each week of its set**, against that plan, per draw:
   - Triple Captain: the captain's points once more (the vice's, if the captain has no match).
   - Bench Boost: the four bench players' points.
   - Free Hit: a fresh squad's best 11 and captain for that week alone, minus the plan's. Budget: the squad's selling value plus the bank.
   - Wildcard: this week only. The best plan from a fresh squad made now, minus the plan without chips, over the horizon.
   - Beyond the horizon: Triple Captain and Bench Boost use the means on the plan's last squad. Free Hit and Wildcard count as good as their best later week inside the horizon, a hair less.
3. **Chips to weeks:** one chip a week, no Free Hit two weeks in a row, each chip in its window. Every assignment is tried; a tie goes to the later week.
4. **This week:** "chip now" against "wait", on the same draws. A chip plays if it is better in 7 of 10 and gains 2.0 points (a Wildcard: 8 of 10 and 6.0).
   At a set's last deadline the margin does not apply: the best chip plays if it gains anything. Each chip is judged alone; of those that pass, the most gain plays.
- **Effects:** a Wildcard or Free Hit replaces this week's moves, with no hit. Triple Captain and Bench Boost keep the plan's moves.
- **Model team:** plays its chips and saves them. FPL's numbers team plays the same chip in the same week, with its own picks on `ep_next`. The no-transfers team plays none.
- **Speed:** a week's Free Hit search is skipped when a quick upper bound cannot reach 2.0 points (never at its last deadline).

### Why "best *later* week" (change 1 to accept)
The plan said a far Free Hit or Wildcard counts as good as "its best week inside the horizon". With this week in, a Free Hit in a blank this week always ties with waiting.
A Wildcard is valued this week only, so it always ties too. Both would play only at the set's last deadline. Two of the step's own tests fail without the change.

### The settings (`config/optimizer.json`)
| Setting | Value | Meaning |
|---|---|---|
| `chip_min_share` | 0.7 | A chip now must beat waiting in 7 of 10 |
| `chip_min_gain` | 2.0 | ... by 2.0 points or more |
| `wildcard_min_share` | 0.8 | A Wildcard now must beat waiting in 8 of 10 |
| `wildcard_min_gain` | 6.0 | ... by 6.0 points or more over the horizon |
All four are a guess, written down on 4 Dec 2026. The model team's record and the season replay tune them. Each decision records them.

### Limits (written down)
- The plan does not change its moves to set up a chip (for example, buy a double-gameweek player before a Triple Captain).
- The chip values stand on the plan without chips. After a Wildcard now, the later chips keep their values on the old plan.
- A Wildcard is valued this week only. A Wildcard later inside the horizon is not looked at.
- In a later Free Hit week the strip shows the plan's own moves. In FPL they would go back after the week. That week is planned again when it comes.
- Inside a draw, a captain with 0 minutes scores 0. The optimizer gives the vice the Triple Captain only when the captain has no match. The score uses FPL's rule.

### Flow
```mermaid
flowchart TD
    A[Your squad, bank, free transfers,<br/>chips left] --> B[Draws of every player you can buy]
    W[FPL's chip windows:<br/>step 2's load.chips] --> A
    B --> C[Stage 1: step 6b's plan, no chips]
    C --> D[Stage 2: each chip's value<br/>in each week of its set]
    D --> E{Week beyond the horizon?}
    E -- TC, BB --> F[Means on the plan's last squad]
    E -- FH, WC --> G[Best later week inside, a hair less]
    E -- No --> H[Per draw]
    F --> I[Stage 3: chips to weeks,<br/>one a week, no FH in a row]
    G --> I
    H --> I
    I --> J[Stage 4: chip now against wait,<br/>same draws]
    J --> K{Set ends at this deadline?}
    K -- Yes --> L[Plays if it gains anything]
    K -- No --> M{7 of 10 and 2.0 points?<br/>WC: 8 of 10 and 6.0}
    M -- Yes --> N[Play the chip: most gain of those that pass]
    M -- No --> O[No chip: show each chip's week]
    L --> N
    N --> P[WC or FH: new squad, no hit,<br/>free transfers kept]
    N --> Q[TC or BB: the plan's moves]
    P --> R[Your team: card, strip, lines]
    Q --> R
    O --> R
    P --> S[Model team file: chip, chips,<br/>chip_decision, returns_to]
    Q --> S
    O --> S
    S --> T[Score: TC x3, BB all 15,<br/>FH squad, WC no hit]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Chips (`src/fpl/optimizer/chips.py`, new) | The four stages: values, the assignment, now against wait, the effects. | A chip lost at GW19 costs points. The margin against waiting stops an early chip. |
| Fresh squad (`src/fpl/optimizer/fresh.py`, new) | Step 6a.1's fresh-squad search, moved. For a Free Hit or Wildcard it also starts from your squad. | One search for the first squad and the chip squads. A chip squad is never worse than yours. |
| Plan and draws (`plan.py`, `advice.py`) | Draws every player you can buy when chips are left. A Wildcard or Free Hit week costs no hit and keeps the free transfers. | Every squad is scored on the same draws. FPL's rule for saved transfers. |
| Settings (`config/optimizer.json`, `settings.py`) | Four chip settings, checked when the file loads. | Every setting is in the file, so a change leaves a trace. |
| Chip windows (`src/fpl/load/loader.py`: `load.chips`) | FPL's chip windows from the deadline copy, with `as_of`. Never from a capture. | 2027/28 can change the windows. The model reads data only through step 2. |
| Model team (`src/fpl/optimizer/team.py`, `src/fpl/model/points/save.py`) | Plays chips; saves `chip`, `chips`, `chip_decision`, a chip in each plan week and `returns_to`. FPL's numbers play the same chip. | The model team must play FPL with the same tools as your advice. |
| Score (`src/fpl/record/model_team.py`) | Triple Captain ×3 (the vice's when the captain played 0 minutes), Bench Boost all 15, the Free Hit squad, no hit with a Wildcard. Chip points per row and in the totals. | A chip is part of the result. Sphere 3 judges; it changes nothing. |
| Page (`app/chips_view.py` new, `advice_view.py`, `model_team_view.py`, `render.py`, `style.py`, `sources.py`, `streamlit_app.py`) | The chip line, the tags, the lines under the strip, the note, the Chip column and tile. | You see this week's chip, why, and each chip's week. |
| Dry run (`tests/test_dry_run.py`) | Checks the chip fields: no hit with a Wildcard or Free Hit, the plan's first week has the file's chip, a Free Hit has `returns_to`, the no-transfers team plays none. | The save job is on the hourly path: the dry run is its main test. |

### Result on real data (4 Dec 2026, scratch runs, nothing saved)
GW14's decision, made from the GW13 data. Random squads of real players, picked by a script (seeds 1 and 2). No manager's team.
| Squad | This week | Planned (set 1) | Set 2 | Time |
|---|---|---|---|---|
| A (seed 1, bank £23.1m, 1 free transfer) | Wildcard: +51.7, better in 9 of 10 | Free Hit GW15, Triple Captain GW16, Bench Boost GW18 | Bench Boost GW22, Triple Captain GW32; Wildcard and Free Hit on hold | 7.7 s (tests ran at the same time) |
| B (seed 2) | Wildcard: +49.6, better in 9 of 10 | Free Hit GW15, Triple Captain GW16, Bench Boost GW19 | Bench Boost GW25, Triple Captain GW33; on hold as A | 5.2 s |
| The model team's first squad (save job) | No chip. Best: Triple Captain +0.43, 4 of 10. No Free Hit or Wildcard with a first squad | Bench Boost GW15, Free Hit GW16, Triple Captain GW19; Wildcard not planned | Triple Captain GW32, Bench Boost GW33 | 2.8 s |
| The same squad as your team (1 free transfer) | No chip. Triple Captain +0.43 (4 of 10), Free Hit +0.35 (5 of 10), Bench Boost +0.03 (4 of 10), Wildcard −0.44 (3 of 10) | As above | As above | 4.4 s |
- FPL's numbers team: 0.1 s. The no-transfers team: 0.0 s.
- **The page** (the screenshots, hand-made FPL answers): squad A plays the Wildcard, +36.8, 9 of 10, "Built in 6 s". Less than +51.7: after 13 deadlines with no move, the team has 5 free transfers, so waiting can move too.
  The model's first squad: no chip, "Built in 5 s". At 390 px the page is 390 px wide: no sideways scroll.
- **The dry run:** 39 s alone (limit 120); main took 40 s on the same machine. GW14 is the model team's first squad, so the dry run plays no Free Hit or Wildcard.
- **Random squads are weak:** a Wildcard gains a lot. A real squad gains less.

### The tests
41 new test cases, hand-made worlds only: no real team ID and no real manager's data.
- **Chips** (`tests/optimizer/test_optimizer_chips.py`, 24): FPL's windows; no chip after its stop; one chip a week; no Free Hit in a row, GW19 and GW20 too; a chip that fails the margin waits;
  the set's last deadline plays the best chip without the margin; Triple Captain on the vice; a double draws Triple Captain and Bench Boost; a blank draws the Free Hit;
  a weak squad plays the Wildcard and drops the planned hit; a strong squad holds it; no Free Hit or Wildcard with a first squad; a Free Hit now and the squad that returns;
  no chips left gives step 6b's plan; the engine world; a chip squad is never worse than yours; the settings recorded; the words and their order; no bank.
- **Model team** (`test_optimizer_team.py`, 5): a file records the chips; the set's last deadline plays a chip and FPL's numbers play the same; FPL's numbers play the Free Hit with their own squad;
  the free transfers are kept and the squad returns after a Wildcard or Free Hit; no Free Hit the week after a Free Hit.
- **Score** (`tests/record/test_record_model_team.py`, 6): Triple Captain ×3; the vice ×3 or no bonus; Bench Boost all 15, no substitutions; the Free Hit squad scores and the squad returns; a Wildcard takes no hit and the chips add up; the points so far pass the chip.
- **Data** (`tests/load/test_load.py`, `tests/test_capture_readers.py`): the windows come from the deadline copy, with `as_of`; a capture never changes them.
- **Settings** (`test_optimizer_settings.py`): the four chip settings must be in the file.
- **Page** (`tests/app/test_app_advice.py`, 3): your chips left reach the optimizer; the card names the chip to play; "No chip this week" under the move. Old tests take the new "chip" keys.
- **Dry run:** the chip rules above, in every file the save job writes.
- All 1,589 tests pass (the dry run included).

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| A chip plays too early | The model team's points against FPL's numbers team; the chip's gain was small. | Nothing now. The record and the season replay tune the margins. |
| A chip you set in the FPL app is not known | The card advises a chip for a week you already used one in. | Expected: FPL shows it only after the deadline. The note says so. |
| FPL changes the chip windows | The lines under the strip name other weeks. | Nothing: the code reads FPL's data. |
| The chip rules differ from what we read | The model team's first chip scores differently from the FPL app. | The watch list checks the first chip by hand (R19). Tell the chat. |
| The search is slow | "Built in N s" above 30 s, or "decided in N s" above 60 s in the save job. | Tell the chat. A smaller `beam` or `singles` helps. |
| A later Free Hit week shows permanent moves | The strip shows "FH" and moves in the same week. | A written limit: that week is planned again when it comes. |
| No chips table (no team ID, or FPL lists none) | No chip line, no lines under the strip. | Nothing: the advice works without chips. |

## Step 11a: new data for the Forecast screens (4 Dec 2026)

**Result:** two new outputs for the Forecast screens: each player's expected and scored points so far, and the 10 runs of every optimizer decision.

No screen shows them yet: steps 11c to 11g draw them. The step file is `docs/steps/step-11a-forecast-data.md`.
The rules come from `docs/design.md`: decision 10 (the runs) and "Data the screens need". Risks: R4, R7, R18; on the job path R2.

### Expected so far (`src/fpl/record/so_far.py`)
`so_far.tables()` gives three tables. Nothing is saved: tracking scores, it does not save (spheres rule 4).
| Table | One row per | Columns |
|---|---|---|
| `weeks` | player and gameweek | `player_id`, `code`, `gameweek`, `expected`, `scored`, `xpts_p10`, `xpts_p90`, `minutes`, `source`, `matches` |
| `players` | player | `player_id`, `code`, `gameweeks`, `expected`, `scored`, `vs_model` (scored − expected), `minutes`, `backtest_gameweeks`, `left_out` |
| `summary` | (one row) | `first_gameweek`, `last_gameweek`, `live_from`, `left_out` (a list of gameweeks), `starters_gap`, `starters` |

- **Sources by gameweek:** before main's first live gameweek (`start_gameweek`, GW13): step 3d's back-test of this season, with step 3d.1's ranges. `source` = "back-test".
  From GW13: step 4's live rows, the file saved before the deadline, else a rebuilt file (rule 5). `source` = "saved" or "rebuilt".
- **The back-test says so (R4):** every row of the back-test part has `source` = "back-test". The screens label it.
- **Same gameweeks on both sides:** a gameweek counts only with a projection and a result. A gameweek with results and no file is left out of both sums, and listed in `summary.left_out` (F40).
- **A player's `left_out`:** his gameweeks with minutes above 0 or points other than 0, and no projection. Only these change his scored sum.
- **A double gameweek:** the sum of his matches. No range: step 3d.1 has none for a sum.
- **A player who moved clubs (F41):** one player, one row per gameweek. FPL's player ID does not change in a season.
- **A new player (F42):** only his gameweeks with rows. `gameweeks` says how many.
- **Regular starters' average gap:** the mean `vs_model` of players with 600 or more minutes. The screens read a player's gap against it.
- **Time:** the back-test of this season, up to the gameweek before GW13 (`last_gameweek`). So the time stays the same all season.

### The 10 runs (`src/fpl/optimizer/runs.py`, decision 10)
A decision's gain is known in each draw. The page draws it as 10 runs, so the words, the colours and the margin give one count.
1. N = floor(10 × the share of draws with a gain above 0). This is step 6a's "better in N of 10".
2. N runs come from the draws ahead of 0: the middles of N equal slices of them.
3. 10 − N runs come from the draws at 0 or below: the middles of 10 − N equal slices of them.
4. The runs go low to high. Exactly N runs are above 0.
- **Why not the 5%, 15% … 95% points of all draws:** at a share of 0.69 they put 7 runs above 0, but the margin says 6 of 10 (E45).
- **Where:** every plan with draws (step 6b), every single move (step 6a), and every chip option (step 6b.1). "Hold every week" has ten runs at 0.
- **No draws, no runs:** FPL's numbers team has one number per player, so `runs` is empty (`null`).
- **The model team's files:** `runs` next to each saved `share`: 10 numbers, 2 decimals. A run above 0 saves as 0.01 at least, so the file keeps the count.
  An old file without `runs` still reads and scores. No decision reads the runs: they only describe the draws.

### The check line (step 4 check)
- INFO: "Expected so far: 675 players, GW1 to GW12, 12 gameweeks from the back-test, 0 left out. Regular starters (193 players with 600+ minutes): +6.1 points vs model on average."
- OK or PROBLEM: scored so far against FPL's `total_points`, for every player with no gameweek left out (R7: a second source).
  The source is the next gameweek's deadline copy: it is saved before any match of that gameweek, so it holds the points to the last finished gameweek exactly.
- The check uses the rows step 4 already made, so it runs no second back-test.

### The app
`app/sources.py` has a loader with its own key (`season_so_far`). The page starts it in the background (`sources.Background`) and never waits for it.
The key changes when a daily file, a deadline copy, a result, a saved or rebuilt file, or the variants file changes.

### Changes to accept
| Change | Why |
|---|---|
| The minutes back-test (step 3b) skips a gameweek that has no result to test. Same rows out. | It made the history of 26 unplayed gameweeks and then dropped it. The back-test of this season went from 65 s to under 30 s. |
| The points back-test (step 3d) takes `last_gameweek`. | "Expected so far" needs the back-test only up to GW12. The time then stays the same all season. |
| A player's `left_out` counts only gameweeks with minutes or points. | 19 player-gameweeks have a match and no back-test row, all with 0 minutes and 0 points. They change neither sum. |
| The check reads `total_points` from the next deadline copy, not the daily file. | The daily file can hold part of a gameweek being played. The deadline copy is saved before its first match. |
| The middles use the "hazen" rule. | One draw per slice gives that draw; two give the point halfway. A middle stays on its side of 0. |
| A run above 0 saves as 0.01 at least. | With 2 decimals, a run of +0.004 would save as 0 and the file would lose one count. |
| The check's back-test ranges can differ from `so_far.tables()` alone by 1 point. | Step 3d.1 simulates per batch of rows. The means, sums and counts do not change. |
| One old test changed: the model team file's key set has `runs`. | The new field. |

### Flow
```mermaid
flowchart TD
    A[Results: data/gameweeks] --> D{Gameweek before GW13?}
    D -- Yes --> E[Step 3d back-test of this season,<br/>to GW12, with ranges]
    D -- No --> F[Step 4 live rows:<br/>saved, else rebuilt]
    E --> G[source = back-test]
    F --> H[source = saved or rebuilt]
    G --> I[Weeks: expected and scored per gameweek]
    H --> I
    I --> J{Result but no projection?}
    J -- Yes --> K[Left out on both sides, counted]
    J -- No --> L[Players: sums, vs model]
    L --> M[Starters' average gap: 600+ minutes]
    L --> N[Check: scored = FPL total_points<br/>in the next deadline copy]
    M --> O[App: loaded in the background, no screen yet]
    P[Optimizer: gain per draw] --> Q[N = better in N of 10]
    Q --> R[N runs from the draws ahead,<br/>10 - N from the draws behind]
    R --> S[Plans, moves, chip options]
    S --> T[Model team file: runs next to share]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Expected so far (`src/fpl/record/so_far.py`, new) | The three tables from step 3d's back-test and step 4's live rows. | Week, Players, Player and Record show "vs model". |
| Same gameweeks on both sides | Leaves out a gameweek with a result and no file, on both sides, and counts it. | Else "vs model" compares different weeks. |
| Starters' average gap | The mean gap of players with 600+ minutes. | The screens read a player's gap against it. |
| Back-test speed (`src/fpl/model/minutes/backtest.py`, `src/fpl/model/points/backtest.py`) | Skips unplayed gameweeks; stops at `last_gameweek`. | The design measured about 40 s. Now 28.7 s from a cold start. |
| The app's loader (`app/sources.py`, `app/streamlit_app.py`) | One loader with its own key, made in the background. | Every later step reads the same result. The page never waits. |
| The runs (`src/fpl/optimizer/runs.py` new, `plan.py`, `moves.py`, `chips.py`) | 10 runs for every plan, move and chip option with draws. | The call, After this week and Plan draw them. |
| Runs in the model team's files (`src/fpl/optimizer/team.py`) | The save job writes `runs` next to `share`. | Plan's model team view draws them. |
| A check line (`src/fpl/record/check.py`) | INFO with the count and the gap; OK or PROBLEM on `total_points`. | A second source checks the sum (R7). |
| The dry run checks the runs (`tests/test_dry_run.py`) | Each model-team file must hold `runs` next to each share, `better_in` of them above 0. | The save job writes the runs: the dry run is the main test. |

### Result on real data (4 Dec 2026)
- **Time:** `so_far.tables()` took 28.7 s from a cold start (the limit is 60 s). Before the speed change, the back-test alone took 65 s.
- **Count:** 675 players, GW1 to GW12, all 12 gameweeks from the back-test (GW13 has no results yet). No gameweek left out.
- **Starters' average gap:** +6.1 points (193 players with 600+ minutes). The design saw +5.9.
- **Second source:** scored so far equals FPL's `total_points` for all 675 players (the GW13 deadline copy, saved 01 Dec 18:15 UTC). No difference.
- **No back-test row:** 19 player-gameweeks (GW1: 13, GW2: 6) have a match but no back-test row. All have 0 minutes and 0 points, so no sum changes.
- **Moved clubs (F41):** 5 players changed clubs between GW1 and GW3. Each has one row per gameweek, and his sum equals FPL's.
- **New players (F42):** 78 players have their first counted gameweek after GW1. All 78 sums equal FPL's.
- **No double gameweek** this season yet. A test covers it.
- **The runs (scratch save, a copy of `data/`, GW14, model team's first squad):** the plan gains +3.8, better in 5 of 10 (share 0.58); runs −22, −14, −9, −5, −2, 3, 8, 13, 18, 29.
  The best chip gains +0.5, share 0.497, so better in 4 of 10; runs −11, −7, −4, −3, −1, 0, 1, 3, 6, 11: four above 0. FPL's numbers team: no runs. The save took 22 s.
- **The step 4 check:** "all checks OK", with the two new lines.

### The tests
Hand-made worlds and draws only: no real team ID and no real manager's data.
- **Runs** (`tests/optimizer/test_optimizer_runs.py`, 17): the seven shares 0.0, 0.09, 0.10, 0.69, 0.70, 0.95 and 1.0 give 0, 0, 1, 6, 7, 9 and 10 runs above 0;
  the old way gives 7 at 0.69; the middles; no draws; the file's 2 decimals; plans, hold, FPL's numbers, step 6a's moves, a chip option; the model team file has runs next to each share.
- **Expected so far** (`tests/record/test_record_expected_so_far.py`, 13): the columns and types; the sources; the same numbers as step 4's rows; a double gameweek; a missing file (F40);
  a moved club (F41); a new player (F42); the left-out rule; the starters' gap; no results; totals equal, a difference, left-out players not compared.
- **Check** (`tests/record/test_record_check.py`): the INFO line on the fake world.
- **Back-test speed:** an unplayed gameweek makes no history (it fails on the old code); `last_gameweek` stops the season back-test.
- **App:** the loader has its own key; the page starts it in the background and no screen shows it.
- **Model team score:** a file with runs and one without score the same.
- **Dry run** (`tests/test_dry_run.py`): each model-team file the save job writes has `runs` next to each share, `better_in` of them above 0; FPL's numbers team has none. A break test names each fault.
  Alone: 39 s and 45 s in two runs (limit 120 s); `main` took 41 s on the same machine.
- All 1,625 tests pass (the dry run included).

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| The back-test is slow on Streamlit Cloud | Nothing yet: no screen shows it. From 11c the so-far parts show "loading" longer. | Measure it after the merge. |
| A wrong sum | The step 4 check's `total_points` line turns PROBLEM and names the players. | Find the cause (a missing result, a correction by FPL). Tell the chat. |
| FPL corrects points after the deadline copy | The same PROBLEM line, for the players FPL corrected. | Compare with the newest daily file. |
| The save job runs longer | The dry run's time rises. | The runs are a sort of numbers the optimizer has. The cost is small. |
| A file without `runs` | Old files (before step 11a) have none. | Expected: the page draws the count only. |

## Step 11b: the Forecast look, the header and the four sections (4 Dec 2026)

**Result:** the app has the Forecast look, a new header and four sections: Week · Players · Plan · Record. Today's tabs moved into the sections unchanged.

The step file is `docs/steps/step-11b-look-and-sections.md`. The rules come from `docs/design.md`: the look table, "Navigation and header", decisions 3, 7, 8, 9 and 11.
Dashboard only (`app/`, `.streamlit/config.toml`): no model, job or saved file changed. Risks: R12, R13, R4.

| Week | Players | Plan | Record |
|---|---|---|---|
| ![Week at 390 px](img/step-11b-week-390.png) | ![Players at 390 px](img/step-11b-players-390.png) | ![Plan at 390 px](img/step-11b-plan-390.png) | ![Record at 390 px](img/step-11b-record-390.png) |

The images: a scratch copy of the real data, a reader in Europe/Oslo, and a hand-made squad of real players with the fake team ID of `tests/team/fake_fpl.py`. No manager's team.

### What changes on the page
| Part | Before (step 5.2) | Now |
|---|---|---|
| Page | Near-black purple, a star field, Bungee and Space Grotesk | Ink (`#0B0F14`), no stars; Barlow Condensed for the name and big numbers, Inter for the rest |
| Header | "FPL·ORBIT" in pink; a data-age pill; a tagline and a planet | "FPL·ORBIT" (Barlow 700 italic, the dot lime); at its right a dot and "Data 16 h old". Green dot when the data check finds nothing, amber when it warns |
| "Check the data" banner | Orange | Amber box, amber edge; only when a save is missing or late (R12) |
| Navigation | Four tab pills: Projections, Your team, Model team, Track record | A section bar: Week · Players · Plan · Record. Four equal segments, 44 px, at the top when the page scrolls. The selected one: Text fill, Ink text |
| Where today's tabs are | Tabs | Week: Your team. Players: Projections. Plan: Model team. Record: Track record, FPL's price forecast and the spot check (decision 7) |
| Cards | One edge colour per kind, glows | A 1 px Line edge. Lime edge for a move, amber for provisional, the one glow only on the call card (from step 11d) |
| Projected-points cells | Four cyan steps | Five blue steps: under 2, 2–3, 3–4, 4–5, 5 and more (Heat 1–5) |
| Good and bad | Lime against pink | Lime against magenta; amber means "look here" |
| A miss's direction (bias, Biggest misses, calibration, why we missed) | Cyan against purple | Slate marks, with the sign, the side and a word ("too high", "too low") (decision 9) |
| Times | UTC ("10:00 UTC") | The reader's time zone, with its name: "Sat 5 Dec, 12:00 CET" (decision 3) |

### How you switch sections, and why
A segmented control (`st.segmented_control`), kept in step with the page address (`st.query_params`, `?section=plan`) by `section_bar` in `app/streamlit_app.py`.
1. The first run of a visit reads the address. An unknown or empty section opens Week, and the address then says `week`.
2. A tap changes the section. The page writes the new section into the address.
3. Back or Forward in the browser changes the address. The page sees an address it did not write, and the address wins.
4. Only the open section's function runs (`SECTION_VIEWS`). A closed section reads nothing and starts nothing.

Two other ways were tried and dropped:
| Way | Why not |
|---|---|
| `st.navigation(position="top")` | The links sit in Streamlit's own top bar, not under the name: not the design. An unknown address shows Streamlit's "Page not found" box, not Week. Its test runner needs one file per page. |
| `st.segmented_control(bind="query-params")` | The address gets the label ("Plan"), and Week (the default) leaves the address empty. The test runner cannot see the address after a tap. |

### The time helper (`app/times.py`)
- The page reads the reader's zone from the browser (`st.context.timezone`) at the start of each run, and gives it to the helper.
- The helper keeps the zone per thread. Two readers never see each other's zone. A thread that never set one (a test, a background job) gets UTC.
- Words: `clock` "14:05 CET", `day` "Sat 5 Dec", `day_clock` "Sat 5 Dec, 14:05 CET", `clock_or_day` (the time alone on the reader's today).
- A zone with no letters in its name gets its offset: "UTC+3", "UTC+5:30", "UTC−3".
- FPL's UK price night is a day, not a time: `calendar_day` "Mon 30 Nov", the same for every reader.
- No zone, or a zone Python does not know: UTC, named "UTC" (edge case F43).
- Saved files, the checks and the repo stay UTC. Only the words on the page change. No other file in `app/` turns a time into words (a test).

### The rules
- **One place for the look.** Every colour, font and radius is a name in `app/style.py`; Streamlit's controls take theirs from `.streamlit/config.toml`. No colour value elsewhere in `app/` (a test).
- **The design's values.** The look test reads the colour table of `docs/design.md` and compares it with `style.py`.
- **Colour never carries meaning alone.** A sign, a word or a shape goes with it: the data dot has hidden words, a miss has "too high" or "too low".
- **Contrast:** text 4.5:1 or more on Ink, Surface, Surface 2 and the amber box; a mark 3:1 or more on Ink, Surface, Surface 2 and Track; the white dot 3:1 on Faint mark.
- **The bar stays at the top with one CSS rule** (`position: sticky` on `.st-key-section`). If a Streamlit update breaks it, the bar scrolls with the page.
- **Fonts from Google Fonts** (SIL Open Font License). No font file in the repo.
- **Privacy (R13):** no manager name, team name, rank or ID in any section.

### Flow
```mermaid
flowchart TD
    A[A page run starts] --> B[Reader's zone from the browser]
    B --> C{Zone known?}
    C -- Yes --> D[Times in that zone, named]
    C -- No --> E[Times in UTC, named UTC]
    D --> F[Header: FPL·ORBIT, dot, data age]
    E --> F
    F --> G{Data check warns?}
    G -- Yes --> H[Amber dot and the Check the data banner]
    G -- No --> I[Green dot]
    H --> J[Expected so far starts in the background]
    I --> J
    J --> K{Address changed outside the bar,<br/>or first run?}
    K -- Yes --> L[The address picks the section;<br/>unknown: Week]
    K -- No --> M[The bar keeps its section]
    L --> N[Section bar: Week, Players, Plan, Record]
    M --> N
    N --> O[The address follows the bar]
    O --> P{Which section?}
    P -- Week --> Q[Projections, then Your team]
    P -- Players --> R[Projections, then the table]
    P -- Plan --> S[Model team: saved files only]
    P -- Record --> T[Track record, price forecast, spot check]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| The look (`app/style.py`, `.streamlit/config.toml`) | The Forecast colours with decision 11's fixes, Barlow Condensed and Inter, radii 18 and 14 px, one glow. | One place for every colour, font and radius. |
| Neon parts out | Deletes the star field, the planet, Bungee, Space Grotesk, the glows by card kind, cyan and purple. | The design drops them. |
| The look test (`tests/app/test_app_look.py`) | The design table equals `style.py`; decision 11's numbers; every pair; the heat steps; one place for colours; no neon word. | The rules stay checked. |
| Header (`render.header`) | FPL·ORBIT, the dot and the data age. The amber banner under it. | The design's header, on every section (R12). |
| Sections (`app/sections.py`, `section_bar`) | Four sections, the address, Back and Forward, only the open section runs. | One screen at a time, fast. A link opens the right section. |
| Today's tabs in the sections (`week`, `players`, `plan`, `record`) | Each section calls today's tab, unchanged. Plan and Record never wait for the projections. | The app works until steps 11c to 11g rebuild each section. |
| Time helper (`app/times.py`) | Every time on the page in the reader's zone, with its name. | Decision 3; one rule for every time. |
| Record in Slate (`render.bias_chart`, `misses_list`, `calibration_chart`, `reasons_bar`) | Slate marks, the sign, the side and a word. | Decision 9: a miss either way is an error. |

### The tests
Hand-made data only: no real team ID and no real manager's data.
- **Look** (`tests/app/test_app_look.py`, 88): the design table equals `style.py`; decision 11's measured numbers (old Faint 2.76, new 3.39 on Surface 2; Heat 3 4.69); 34 text pairs, 29 mark pairs; the theme; one place for colours; no star, planet, Bungee, cyan or purple in `app/` or the theme; the one glow; no font files; the header; the bar's CSS; Record in Slate.
- **Sections** (`tests/app/test_app_sections.py`, 39): the address words; each section opens from the address; unknown, empty, capital and repeated words; a tap writes the address; Back and Forward; a closed section's code does not run (one spy per section); Plan and Record do not make the projections; a reader in Oslo sees "CET" on the page; no zone and an unknown zone give "UTC".
- **Times** (`tests/app/test_app_times.py`, 15): CET and CEST; no zone; unknown zones (F43); the reader's date; offset names; no time; a calendar day; two readers in two threads; no other file in `app/` formats a time.
- **Changed tests** (today's content, in its new section): each test now opens the section that holds its tab, from the address or with a tap; the times read "Sat 15 Aug, 10:00 UTC" in place of "15 Aug 10:00 UTC"; the header reads "Data 7 h old" with the dot; five heat steps in place of four. No number or other text changed.
- **By hand (scratch copy):** the four sections at 390 px. The page is 390 px wide in each: no sideways scroll (wide tables scroll inside their box, as before). The bar stays at the top. Back and Forward switch sections.
- All 1,500 tests pass (the dry run included). There are fewer than after step 11a: the new palette has 63 pairs to check, the old one had 249.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| Streamlit Cloud keeps the old look after the merge | The stars or the pink name stay. | Reboot the app at share.streamlit.io. |
| A Streamlit update breaks the sticky rule | The bar scrolls away with the page. Everything else works. | Fix the one rule in `style.SECTION_CSS`. |
| A Streamlit update renames the bar's parts | The bar shows Streamlit's own segmented look. It still works. | Update `style.SECTION_CSS`; it uses `role` and `aria-checked` only. |
| The browser gives no time zone | Times end in "UTC". | Expected (F43). |
| A section's code runs when it is closed | The page gets slow. | The spy test fails first. |
| Filters on Players reset after a section switch | Position, search and sort go back to their defaults. | Expected for now: only the open section runs. Step 11e decides if they stay. |

## Step 11c: the Player page (4 Dec 2026)

**Result:** each player has his own page: his season so far, his next match and his forecast to GW38, on the Forecast marks.

The step file is `docs/steps/step-11c-player.md`. The rules come from `docs/design.md`: "Screen: Player", the visual grammar, decisions 8, 9 and 11.
Step 11.1e (5 Dec 2026) replaced this screen with Player lean ("Step 11.1e", below). The tiles, His season, Week by week, its three cards and "Top at his position" are gone; `app/player_view.py` still gives their numbers.
Dashboard only (`app/`): no model, job or saved file changed. Risks: R4, R7, R13.

| A forward | A keeper | A player FPL hides |
|---|---|---|
| ![Haaland at 390 px](img/step-11c-forward-390.png) | ![Raya at 390 px](img/step-11c-keeper-390.png) | ![Richarlison at 390 px](img/step-11c-hidden-390.png) |

The images: the real public FPL data of 4 Dec 2026 (GW13 played), a reader in Europe/Oslo, 390 px wide. No team ID and no manager's data.

### How you open it
- **From Players:** tap a row of the table. The table's script sends the player's ID; the page writes it into the address and opens his page.
- **From a link:** each name in the table is also a plain link, `?section=players&player=411`. It works without the script and with a screen reader (decision 8).
- **The address holds the player.** A link to `?player=411` opens his page. `section` says where the back link returns (Players when it names no section).
- **On the page:** no section bar. A back link at the top left, "‹ Players". It removes the player from the address and opens that section.
- **Top at his position:** each other name is a link to his page.
- Week, Plan and Record get their player links when steps 11d, 11f and 11g rebuild them.

### The cards, in order
| Card | What it shows | Where the numbers come from |
|---|---|---|
| Name and tags | Name; "IN THIS WEEK" when your advice buys him; FPL's flag; the price mark; position · club · price · owned. "Results to GW13" at the right | Step 2's newest player list; step 1.9's price mark; step 6a's advice, only if Week made it with the same projections |
| Three tiles | So far, with "+25 vs model"; the next gameweek's expected points; the rest of the season, with his rank among the players you can pick | Step 11a's `players` row; step 3d's projections and value table |
| Confidence line | Only when not high: the label, the reason and its numbers | Step 3d.1's label of his next match |
| His season | Running totals: scored (solid) and expected (dashed) to "now", the gap shaded, then scored + the forecast (dotted) to GW38 | Step 11a's `weeks`; step 3d's projections |
| Week by week | Played weeks: dot, diamond, line. The next 6 forecast weeks: the range bar and the dot. One 0–15 scale | Step 11a's `weeks`; step 3d.1's floor and ceiling |
| 20 matches like this one | Outcome dots; their counts in words; floor, middle outcome, ceiling; his haul count so far | Step 3d.1's `p_0`, `p_6plus`, `xpts_p10/p50/p90`; step 11a's `weeks` |
| How the number builds up | A waterfall of the parts; the fixture and form factors; the two-method sentence | Step 3d's part columns; step 5's factors and sentence, moved here |
| Minutes | 20 squares; expected minutes; the counts in words; his points per bucket | Step 3b's bucket chances and expected minutes; step 3d's bucket points |
| Top at his position | The 5 players with the most points to GW38, with "so far"; he is added under them with his rank | Step 3d's value table (players you can pick); step 11a's `players` |

### The rules
- **Numbers in every sentence.** Each sentence comes from the data with a fixed rule. A judgement word comes only from a rule below.
- **"Far beyond" and "far below" (rule FAR):** among the regular starters (600+ minutes), count those further out on his side of their average.
  Fewer than 10% of them: "far beyond" (ahead) or "far below" (behind). Else the count alone, with no judgement word. A player under 600 minutes gets his minutes, not a comparison.
- **"The two methods agree" (rule AGREE, from step 5):** the two methods differ by less than 0.05 points. Else "Ours is lower" or "Ours is higher", by the sign.
- **"Expected is above the middle outcome" (rule SAME):** expected is 0.05 points or more above the middle outcome. The reason given: his hauls pull the average up. Below: the matches he does not play pull it down. Else "both about N".
- **Outcome dots:** hollow = round(20 × `p_0`); lime = round(20 × `p_6plus`), cut so that both fit in 20; grey = the rest (decision 11's words).
- **Minutes squares:** round(20 × each bucket chance); the largest bucket takes the rounding difference, so the total is 20.
- **Rounding:** half rounds up (2.5 gives 3), in the dots, the squares and the whole numbers.
- **The waterfall** adds up to `xpts`. Parts that round to 0.00 are left out. Negative parts are magenta and come last.
- **Scales:** "Week by week" is 0–15, raised in steps of 5 above a higher value; it goes below 0 for a negative score. "His season" goes up in steps of 50.
- **A double gameweek:** the sum, "×2" over the column, no range; one set of dots per match.
- **A blank gameweek:** no marks, the number only; "No match in GW15. Expected: 0."
- **No range** (a file before step 3d.1): no dots, floor or ceiling: "No range for this match".
- **A player FPL hides** (status `u`): "Hidden by FPL: <FPL's news>"; his season so far; no forecast cards.
- **An unknown player in the address:** "No player with this link." and a link to the section.
- **The back-test label (R4):** under "His season": "Expected so far: the back-test (in-sample) for GW1–12 plus the forecast saved for GW13."
  It names the gameweeks left out (F40) and his own gameweeks with points and no forecast.
- **Loading:** step 11a's tables take about 30 seconds after new data. The forecast cards show at once. The so-far parts say "loading" and fill in by themselves (the page checks every 3 seconds).
- **Escaping:** every text from the data (names, clubs, FPL's news) is escaped.
- **Privacy (R13):** no manager name, team name, rank or ID on the page.

### Flow
```mermaid
flowchart TD
    A[A page run starts] --> B{Address has player?}
    B -- No --> C[Section bar and the open section]
    C --> D[Players: tap a row or a name]
    D --> E[Address: section and player]
    E --> A
    B -- Yes --> F[Back link to the address's section]
    F --> G[Projections made now]
    G --> H{Player in the newest list?}
    H -- No --> I[No player with this link, and a link back]
    H -- Yes --> J{Expected so far ready?}
    J -- No --> K[Forecast cards; so-far parts say loading]
    K --> L[Check every 3 seconds, then run again]
    L --> A
    J -- Yes --> M{FPL hides him?}
    M -- Yes --> N[Name, Hidden by FPL, season so far]
    M -- No --> O[All nine cards]
    F -. back .-> C
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Numbers (`app/player_view.py`) | Turns the projections and step 11a's tables into the cards' numbers and sentences. No Streamlit, no HTML. | Tests check every number with plain tables. |
| Drawings (`app/player_render.py`) | Turns the numbers into HTML. "His season" is an SVG image; the other drawings are HTML boxes. | Streamlit's `st.html` removes inline SVG; an image passes. Boxes are readable by screen readers. |
| Look (`app/style.py`) | The page's classes, the back link, the dot and square sizes. Colours only by name. | One place for the look (step 11b's rule). |
| Address and back link (`app/streamlit_app.py`) | `?player=` opens the page with no section bar; the back link returns to `?section=`. | A link to a player works; the back link returns. |
| Tap and link on Players (`app/render.py`, `app/streamlit_app.py`) | A tap on a row opens the page; the name is a plain link. | Decision 8. |
| Panel out (`app/projections_view.py`, `app/render.py`) | Deletes the panel "How the number is built". Its numbers moved to the page. | One place for one player. |
| `Background.peek` (`app/sources.py`) | Reads Week's advice if it is there, and starts nothing. | "IN THIS WEEK" without running the optimizer on the Player page. |

### The tests
Hand-made data only: step 5's fake world (7 players, made for GW13) with a range and a label added by hand, and hand-made tables of expected so far. No real team ID, no manager, no FPL answer.
- **Player page** (`tests/app/test_app_player.py`, 61): the address and the back link; dots and squares add up to 20; rounding; the waterfall adds up to `xpts`; bucket chance × points gives `xpts`; the two methods and the factors; the form factor; the tiles equal step 11a's row; his season adds up; rule FAR at its edge (1 of 20 and 2 of 20); every sentence holds a number and no free judgement word; the middle-outcome rule; the back-test label; a rebuilt gameweek; the week columns and scale; a score above 15 and below 0; a double and a blank gameweek; no range; a hidden player; an unknown player; loading; low and medium confidence; "IN THIS WEEK"; top at his position; escaping and no colour value; the whole page: the address opens it with no section bar, the back link returns to Players and to Record, an unknown link, a hidden player, a failed load of expected so far.
- **Moved tests:** the panel's tests (buckets and parts add up, the factors, double and blank, the form factor, the compare sentence) now test the page.
- **Changed tests:** the Players section's sign is "Tap a player to open his page"; the tests that read the panel's title to find the first row now read the table's rows.
- **By hand (real data):** three players at 390 px: no sideways scroll (the page is 390 px wide). Haaland's numbers: 89 so far, +25 vs model, 17 of 207 regular starters further ahead.
- All tests in `tests/app` pass (383).

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| Expected so far is slow on Streamlit Cloud | The so-far parts say "loading" for more than a minute. | Write the time in the watch list. Over 60 s: tell the chat. |
| Expected so far fails | A red box "Expected so far did not load"; the forecast cards still show. | Read the details; tell the chat. |
| A tap on a row opens nothing | The page stays on Players. | Tap the name: it is a plain link. |
| A Streamlit update keeps inline SVG out of images too | "His season" shows its words only (the image's alt text). | Draw it with HTML boxes. |
| An old link names a player FPL removed | "No player with this link." and a link back. | Expected (F44). |
| A wrong sum in a drawing | A test fails. | Fix before the merge. |

## Step 11d: Week (4 Dec 2026)

**Result:** Week answers "what do I do before the deadline": the deadline, last week, the call with its 10 runs, flags, your lineup and the plan's next weeks.

The step file is `docs/steps/step-11d-week.md`. The rules come from `docs/design.md`: "Screen: Week", the visual grammar, decisions 2, 3, 6, 8, 9 and 10.
Step 11.1d (5 Dec 2026) replaced this screen with Week lean ("Step 11.1d", below). The deadline card, the call, the flag strip, the lineup and "After this week" are gone; `app/week_view.py` still gives their numbers.
Dashboard only (`app/`): no model, job or saved file changed. Risks: R18, R13, R4, R7.

| A move week | A hold | A live gameweek |
|---|---|---|
| ![Week at 390 px: make 2 transfers](img/step-11d-move-390.png) | ![Week at 390 px: hold](img/step-11d-hold-390.png) | ![Week at 390 px: this week so far](img/step-11d-live-390.png) |

The images: the hand-made squad of the advice tests (`tests/app/fake_pitch.py`), hand-made FPL answers, the fake team ID 999999999 (FPL has no such team), a reader in Europe/London, 390 px wide.
The hold is made by raising every margin to 1,000 points. No real team, manager or ID.

### The cards, in order
| Card | What it shows | Where the numbers come from |
|---|---|---|
| Deadline | The next deadline in your time zone, the time left, a bar of the time gone since the last deadline | Step 2's deadlines; step 11b's time helper |
| Last week · GW12 (or This week so far · GW12, amber) | Your points large, against the forecast for the same players and FPL's average; the two top scorers; the bench points that did not count; the chip | Step 4.5's points (live answers, or the saved results of a finished gameweek); step 4.5.1's forecast; FPL's average from the newest saved season file |
| The call | One line; the 10 runs; each swap as two bars; one sentence on why; captain and vice with ten tiles; the chip; R18's two lines; amber notes | Step 6a, 6b and 6b.1's advice; step 11a's runs and "expected so far" |
| Flagged by FPL | One line per flagged player in your 15. No card when no one is flagged | Step 6a's alerts |
| Your lineup | A switch: next gameweek's forecast, last gameweek's result (or "so far"), the season so far. The 11 after this week's moves in rows; the formation in the title; the bench under them | Step 3d and 3d.1's projections; step 4.5's points and 4.5.1's saved file; step 11a's tables |
| After this week | Five tiles (moves or "Save", the chip, the hit, free transfers); the whole plan's gain and runs; the chip lines; a link to Plan | Step 6b's plan; step 6b.1's chips |
| Three fold-outs | Best single moves · Squad, bank and chips · How this was worked out | Step 6a's table; step 1.8's squad, tiles and chips, with step 4.5.1's column during a live gameweek; step 6b's move line, strip and settings |
| Small print | Projection time, runs per decision, the back-test label, how long the call took | The projections; the optimizer's settings; step 11a's label |

### The rules
- **The call's line** is cut from step 6a and 6b's move line: "Make 2 transfers (−4). Captain X." · "Save the transfer." · "Hold: no plan passes the margin." · "Hold: no move fits the bank." Chips: "Play your Free Hit: 11 moves, no hit." or "Play Bench Boost."
- **The runs (decision 10):** a move this week: "these moves, then hold". A saved transfer: the whole plan. A hold: the best plan, which failed the margin, and the margin in words.
  N in "N of 10 runs come out ahead" = the lime runs = the margin's "better in N of 10". A chip that plays shows its own runs against waiting, above them.
- **The captain tiles:** N filled = step 6a's captain "N of 10", rounded down. "A coin flip" only for 4, 5 or 6. The words: "scores at least as much as" (a tie counts for the captain).
- **"Running hot"** only when the player out is 10 or more points above the regular starters' average "vs model" (step 11a's `starters_gap`). The 10 is a guess in one constant (`HOT`). Else the sentence gives the swaps' gains only.
  When the decision's gain differs from the swaps' sum by half a point or more, the sentence says why: only the 11 who play count, the captain twice, and the hit.
- **Last week's forecast (decision 6):** step 4.5.1's own functions, so the card and step 4.5.1's line give the same numbers (a test). The players who count and whose matches have finished, on both sides.
  Your points have no automatic substitutions: FPL's total can be higher. The card says so.
  Changed by step 4.6 (6 Dec 2026): a finished gameweek counts FPL's automatic substitutions and the vice-captain's rule, and the card names them. A live gameweek is unchanged.
- **FPL's average** is "provisional" until FPL marks the gameweek finished and checked. During a live gameweek no average shows (it moves; the saved file is a day old).
- **Lime and magenta (decision 9):** your points against the forecast, by whole points: lime above, magenta below, white when equal.
- **The lineup's views** redraw from the kept advice. A tap never runs the optimizer again. A double gameweek: the sum, "2 matches", no range. A blank: 0, "no match".
- **R18's two lines** show on the call in every case with a squad, also in a message card: "Settings not yet tested." · "Moves made since the GW12 deadline are not counted." The gameweek is your squad's last deadline.
- **No team ID:** the deadline, then the card "Your team" with step 1.8's two steps. Nothing else: no projections are made.
- **Messages** in place of the call (no model rows, a bad settings file, the advice failed): a plain card, with R18's lines.
- **Privacy (R13):** never the manager's name, team name, rank or ID. The page shows the squad only.
- **Every sentence states numbers.** A judgement word comes only from a rule above ("running hot", "a coin flip").

### Flow
```mermaid
flowchart TD
    A[Week opens] --> B[Deadline card]
    B --> C{Team ID set?}
    C -- No --> D[Card: how to add the ID. Stop]
    C -- Yes --> E[Projections made now]
    E --> F[Your team from FPL, step 1.8]
    F --> G{Last deadline has results?}
    G -- Live --> H[This week so far: step 4.5 and 4.5.1]
    G -- Finished --> I[Last week: saved results, 4.5 and 4.5.1]
    G -- No --> J[No card]
    H --> K[The advice: step 6a, 6b, 6b.1, kept per state]
    I --> K
    J --> K
    K --> L{Advice made?}
    L -- No --> M[Message card with R18's lines]
    L -- Yes --> N[The call: line, runs, swaps, why, captain, chip, R18's lines]
    N --> O[Flags, your lineup in three views, after this week]
    M --> P[Fold-outs and small print]
    O --> P
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Numbers (`app/week_view.py`) | Turns the advice, step 4.5's points and step 11a's tables into the cards' numbers and sentences. No Streamlit, no HTML. | Tests check every number and every rule with plain inputs. |
| Drawings (`app/week_render.py`) | Turns the numbers into HTML: the runs as bars, the swaps, the tiles, the lineup rows, the fold-outs. | Streamlit removes inline SVG; HTML boxes pass and read well on a phone. |
| Look (`app/style.py`) | Week's classes and the lineup switch's colours. Colours only by name. | One place for the look (step 11b's rule). |
| Two readers (`app/sources.py`) | The saved results of a finished gameweek in step 4.5's form; FPL's average and whether it is final. | Step 4.5's functions score last week as they score a live gameweek. |
| Page (`app/streamlit_app.py`) | Week in the order above. The advice is made once per state and kept; the switch redraws only. | The deadline and last week show before the 7-second advice. |
| Old content out (`app/render.py`, `app/advice_view.py`) | Deletes your team's pitch, the move card and the old order. `app/pitch.py` stays for the model team on Plan until step 11f. | One drawing of your 11 on Week. |

### Changes to accept
The list, with the reasons, is in the step file ("Changes to accept"). Main ones: your points have no automatic substitutions; FPL's average is "provisional" until checked;
the lineup shows this week's 11 in all three views; "Call built in N s" times the advice only.

### Timing on real data (4 Dec 2026)
The real data of 4 Dec 2026 and the model team's GW14 squad as a hand-made team (fake team ID). The first load after a restart:
the page took 48 s, of which the call 13 s. The rest: the projections made now (Players waits for them too) and step 11a's tables, made in parallel. A reload: 0.5 s.
The step's bar: under 30 s for the call. Step 6b measured 6 to 7 s alone; step 11a's tables share the computer on the first load.

### The tests
Hand-made data only: step 6a's squad world (`tests/app/fake_pitch.py`), step 4.5's FPL answers (`tests/live/fake_live.py`) and the fake team ID. No real team ID, no manager, no FPL call.
- **Week** (`tests/app/test_app_week.py`, 31): the deadline and time left; "This week so far" and "Last week" equal step 4.5.1's line for the same inputs; the runs at a move, a saved transfer and a hold
  (words, lime runs and margin give the same N); the captain tiles equal step 6a's count (8, 6, 4 and 3 of 10, with "a coin flip" only for 4 to 6); the swaps and the "why" sentence; the 10-point rule at its edge; R18's two lines in every case with a squad;
  a chip in the call and in "After this week"; the lineup's three views, tags, a double and a blank gameweek; the whole page: no team ID, a fake team, the switch, a live gameweek, a broken settings file, no model rows, no flag, the advice made once.
- **Readers** (`tests/app/test_app_week_sources.py`, 4): the saved results score like step 4.5 on the real saved gameweek with a hand-made 15; FPL's average is final only when checked.
- **Changed tests:** the pitch-card tests of step 6a now test Week's lineup and call; the message tests now look for plain cards; Week without a team ID makes no projections; a Free Hit test also checks "This week so far".
- **By hand:** the three images at 390 px: no sideways scroll (the page is 390 px wide; tables scroll inside their own box). The real-data timing above.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| The call is slow on Streamlit Cloud | A spinner "Working out the call…" under last week; "Call built in N s" in the small print. | Over 30 s: tell the chat. |
| Expected so far is still loading | The season view says "loading"; "running hot" is left out. The other views work. | Wait; the page checks again by itself. |
| FPL does not answer | A plain card "Your team did not load…" or "GW14 so far: FPL did not answer." | Try again later. |
| The runs and the words disagree | A test fails. | Fix before the merge. |
| A sentence claims more than the data shows | Each sentence has a rule above, and a test. | Tell the chat; the rule changes, not the words alone. |
| Your points differ from the FPL app | FPL's automatic substitutions added bench points. | Expected: the card says so. Since step 4.6 a finished gameweek counts them: a difference there is a problem (see step 4.6). |

## Step 11e: Players (4 Dec 2026)

**Result:** Players shows who is worth the money: a value map for one position and a list with "so far", the next 6 gameweeks and points per extra £m.

Since step 11.1f (5 Dec 2026) Players is the lean screen ("Step 11.1f" below). The value map stays, in the lean look. The "All" filter, the list's "so far" line, its 6 cells and its sentence are gone. This section is the record of step 11e.

The step file is `docs/steps/step-11e-players.md`. The rules come from `docs/design.md`: "Screen: Players", decisions 4, 8, 9 and 11.
Dashboard only (`app/`): no model, job or saved file changed. Not on the hourly jobs' path. Risks: R4, R7, R13.

| All (the page opens here) | MID, with the value map |
|---|---|
| ![Players at 390 px: All](img/step-11e-all-390.png) | ![Players at 390 px: MID with the value map](img/step-11e-mid-390.png) |

The images: the real data of 4 Dec 2026 (GW13 scored, forecast GW14 to GW38), a reader in Europe/London, 390 px wide. No team ID: Players needs none.
The All image shows the first default sort (points per extra £m). Since the review (below), All opens on To GW38.

### The parts, in order
| Part | What it shows | Where the numbers come from |
|---|---|---|
| Top line | "Forecast for GW14 to GW38 · team news saved … · Tap a player to open his page." | The projections; the newest player list |
| Filter and search | All · GK · DEF · MID · FWD (opens on All); a search field | Decision 4 |
| Value map (one position) | Each player you can pick with 20+ points to GW38: price across, points up. The replacement as a ring. Lime lines to the 4 best values, dashed lines to the 2 highest totals. Names on those 6 and the ring | Step 3d's value table and replacement, on the players you can pick (step 5.1) |
| Sort | Pts per extra £m · To GW38 · Owned · Price change. All opens on To GW38, one position on Pts per extra £m (4 Dec 2026) | Step 5's table, steps 5.1 and 1.9 |
| The list | Per row: name and tags, position · club · price · points to GW38, "so far · vs model", last gameweek's points (outlined) and 6 heat cells, the value large at the right with "with captain" and "owned" | Step 5's table (unchanged numbers); step 11a's `players` row; step 2's saved results |
| Under the list | The sentence, the back-test label, the key; "Show 20 more"; the price line; the switch for hidden players; the value note | Step 11a's label (R4); steps 1.9, 5.1 and 3d |

### The rules
- **The value rule does not change** (step 3d): (his points − the replacement's points) ÷ (his price − the replacement's price), to GW38. The replacement comes from the players you can pick.
  The list's numbers are step 5's table's numbers: a test compares them for every sort.
- **With All, no map:** "The value map needs one position. Pick one above." Prices and points differ by position.
- **The search looks in every position** (decision 4), also when a position is picked. The value map keeps the position.
- **Map dots:** players you can pick with 20 or more points to GW38. Hidden players and players under 20 points have no dot. Every player is in the list.
- **Map marks:** the 4 best values (lime), then the 2 highest totals (white, dashed lines). The replacement is never one of them. A player in both: lime, both lines.
- **Background dots** are decoration (decision 11): tap targets with no words, hidden from screen readers. The image's alt text says the map in words.
- **The sentence:** among the 10 best values in the list, the player furthest ahead of the model and the one furthest behind, in whole points (half rounds up). Then: "The ranking uses only the forecast from now, not the points already scored."
- **"So far" and "vs model"** are step 11a's `players` row, as on the Player page. A player with fewer counted gameweeks: "in 5 of 11 GWs". No row yet: 0. Loading: "so far loading".
- **Lime and magenta (decision 9):** "vs model" lime above 0, magenta below. "Below floor" magenta.
- **Taps (decision 8):** a tap on a dot or a row opens the Player page. Each name is also a plain link; a click with a modifier key opens a new tab.
- **Hidden players and price marks:** step 5.1's switch and messages and step 1.9's rules, as before.

### Why the map is an image under HTML dots
- The lines to the best values are slanted, so they need SVG. Streamlit's `st.html` removes inline SVG (step 11c).
- So the grid and the lines are an SVG image. Each dot is an HTML mark on top of it, placed in % of the plot.
- The image holds no links. The dots do, so a tap works. A browser check at 390 px tapped a lime dot, a white dot, a name and a background dot.

### Flow
```mermaid
flowchart TD
    A[Players opens] --> B[Projections made now, step 3d]
    B --> C[Step 5's table: value, to GW38, owned, price marks]
    A --> D[Expected so far, step 11a, in the background]
    C --> E{Position picked?}
    E -- All --> F[Note: the map needs one position]
    E -- GK, DEF, MID or FWD --> G[Value map: dots, ring, 4 lime lines, 2 dashed lines]
    C --> H{Search text?}
    H -- Yes --> I[List: every position]
    H -- No --> J[List: the picked position]
    D --> K{Tables ready?}
    K -- No --> L[Rows say: so far loading]
    K -- Yes --> M[Rows add so far and vs model]
    I --> N[Rows, sentence, key, notes]
    J --> N
    L --> N
    M --> N
    G --> O[Tap a dot or a row]
    N --> O
    O --> P[Player page, step 11c]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Numbers (`app/players_view.py`) | Makes the list's rows from step 5's table, the value map's dots, lines and scales, the sentence and the names' places. No Streamlit, no HTML. | Tests check every number and rule with plain inputs. |
| Drawings (`app/players_render.py`) | Turns them into HTML: the map (SVG image and HTML dots), the rows, the cells, the key, the value note. | Streamlit removes inline SVG; HTML dots stay tappable. |
| Look (`app/style.py`) | The map's and the list's classes; the position filter at full width. Colours only by name. | One place for the look (step 11b's rule). |
| Last gameweek (`app/sources.py`) | Reads FPL's points of the last scored gameweek from step 2's saved results. | The outlined cell needs a real result, not a forecast. |
| Page (`app/streamlit_app.py`) | Players in the order above. One tap component for the map and the list; 20 rows at first. | One way into a player; a short first load. |
| Table numbers (`app/projections_view.py`) | Adds the sort "Pts per extra £m" (the default) and the replacement's player ID. The numbers do not change. | The design's default sort; the ring needs his ID. |
| Today's table out (`app/render.py`, `tests/app/test_app_projections.py`) | Deletes the table's HTML, its legend and its tests. Their checks that still hold moved to the new test file. | One list. |

### Changes to accept
The list, with the reasons, is in the step file ("Changes to accept"). Main ones: the search field is always open; "owned" sits under the value; the flag tag follows Week's rule;
the opponent is in each cell's title, not in the cell; the map's dots are smaller than 44 px (the names and the rows are the larger targets); 20 rows at first.

### Result on real data (4 Dec 2026)
- 571 players you can pick (106 hidden by FPL). The map: GK 20 dots, DEF 133, MID 179, FWD 39. Each map takes about 0.1 s; the list 0.1 s.
- The rings: Walton (GK, £4.4m), Robinson (DEF, £4.4m), Schlager (MID, £4.9m), Thomas-Asante (FWD, £5.0m).
- The highest totals: Raya and Verbruggen (GK), Gabriel and Virgil (DEF), Wirtz and B.Fernandes (MID), Isak and Haaland (FWD).
- Sorted by value on All, cheap keepers come first (Leno 281.2 per £m): the gap to the keepers' replacement is small. This is step 3d's rule, unchanged.

### The tests
Hand-made data only: step 5's fake world (`tests/app/fake_app.py`), step 11c's hand-made expected so far, and a hand-made midfield world of 13 players with values worked out by hand. No team ID, no FPL call.
- **Players** (`tests/app/test_app_players_screen.py`, 39): the filter and the search in every position; the value map by hand (ring, 4 lime lines, 2 dashed lines, scales, places);
  its HTML (links, hidden background dots, no inline SVG, escaped names); no names overlap; the list's numbers equal step 5's table for every sort, and a hand formula;
  "so far" equals step 11a's row and the Player page's tile; a new player (F42); loading; the sentence's cases and its top-10 rule; the cells; the flag tags; the whole page with MID, a search and "Show more".
- **Changed tests:** step 5.1's and 1.9's list tests now read the new list; the page tests find the rows in the list component; the tap test reads the new script.
- **By hand:** Chromium at 390 px on the real data: no sideways scroll for All, GK, DEF, MID and FWD; a tap on a lime dot, a white dot, a name, a background dot and a row opened the right Player page.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| Names overlap on the map | Two names on top of each other. Only the 6 marked players and the ring have names; they move down when they would touch. | The list holds every player. Tell the chat with the position. |
| A tap opens nothing | The page stays. | The name's plain link works. Tell the chat. |
| Close dots cover each other | A tap on the shared spot opens the player on top. Real data: the 4 lime midfielders sit close together. | Tap the name or the list's row. |
| Expected so far is still loading | The rows say "so far loading"; the sentence has only its second part. | Wait; the page checks again by itself. |
| Expected so far failed | A red box: "Expected so far did not load…". The rest shows. | Tell the chat with the details. |
| A position has no player with 20+ points | The map card says so, with no image. | Expected late in the season. |
| No ring and no lines on the map | Step 3d found no replacement at that position (no regular starter you can pick). The key has no "the replacement". | Tell the chat with the position. |

### Change after the review (4 Dec 2026): All opens on To GW38
**Result:** All now opens on the most points to GW38. One position still opens on points per extra £m.

| Chunk | What it does | Why it is necessary |
|---|---|---|
| The opening sort (`players_view.default_sort`) | Gives To GW38 for All, and points per extra £m for GK, DEF, MID and FWD. | A small price gap gives a huge value: Leno is £0.1m above his replacement, so 281 per £m. All opened on cheap keepers. |
| The sort follows the filter (`players_screen`) | When the filter changes, the sort changes too, until the reader picks a sort. A picked sort stays. | The reader's own choice must not jump away. |

```mermaid
flowchart TD
    A[Filter changes] --> B{Did the reader pick a sort?}
    B -- No --> C{All?}
    C -- Yes --> D[Sort: To GW38]
    C -- No --> E[Sort: Pts per extra £m]
    B -- Yes --> F[The picked sort stays]
```

Tested: All opens on To GW38 with the title "Most points to GW38"; MID moves to value; back to All moves to To GW38; a picked "Owned" stays on MID.
What can go wrong: a reader who picks the sort the filter would give anyway is treated as "not picked", so the next filter change moves it. It shows as a sort change after a filter tap.

## Step 11f: Plan (4 Dec 2026)

Since step 11.1g (5 Dec 2026) Plan is the lean screen and the lanes are bars on Advanced › Squad lanes ("Step 11.1g" below). The summary card, the lanes grid of codes and the rows under it are gone; `app/plan_render.py` is deleted. This section is the record of step 11f.

**Result:** Plan shows what happens to the squad over the next 6 gameweeks: one row per squad place, for your team or the model team.

The step file is `docs/steps/step-11f-plan.md`. The rules come from `docs/design.md`: "Screen: Plan", the visual grammar, decisions 1, 2 and 10.
Dashboard only (`app/`): no model, job or saved file changed. Not on the hourly jobs' path. Risks: R18, R19.

| Your team | The model team | A week with a chip |
|---|---|---|
| ![Plan at 390 px: your team](img/step-11f-your-team-390.png) | ![Plan at 390 px: the model team](img/step-11f-model-team-390.png) | ![Plan at 390 px: a Free Hit this week](img/step-11f-chip-390.png) |

The images: hand-made data only, a reader in Europe/London, 390 px wide. Your team: the made-up squad of the advice tests (`tests/app/fake_pitch.py`) and the fake team ID (FPL has no such team).
The model team: hand-made files of step 11a (made-up names, 10 runs): a move this week, four moves later and a −4 hit in GW17; and a Free Hit this week with a Bench Boost planned for GW18.
Review of #74 (4 Dec 2026): the first model team image showed a plan that FPL's rules do not allow (a −4 with 1 move and 1 free transfer; a captain sold that week). Its hand-made file and test now follow the rules, and a test checks them on the example. The image was taken again in Chromium at 390 px with the app's own fonts. Its points card scores the hand-made GW13 file: made-up names on real players' GW13 points.

### The parts, in order
| Part | What it shows | Where the numbers come from |
|---|---|---|
| Switch | Your team · Model team, 44 px. No team ID: it opens on Model team | Decision 1 |
| Summary | "THE NEXT 6 GAMEWEEKS", the plan's gain large, "points over holding every week", "ahead in N of 10 runs", the 10 runs as bars, the status lines, "Only GW14 is fixed." Your team: R18's two lines | Step 6b's plan (followed), step 11a's runs. Older files: step 5.2's ten tiles |
| Squad lanes | A key; the played gameweek (outlined points); this gameweek (solid header, "fixed") and the next 5 (dashed); a three-letter code per cell | The plan's weeks (moves) and the played gameweek's results |
| Rows under the lanes | Captain, Moves, Free, Hit (only with a hit), Chip (only with a chip); the sentence; the key sentence; the moves in full names; step 6b.1's chip lines | The plan's own numbers |
| Small print | Your team: the chip line and the settings line. Model team: its move line, chip line, detail line and the rule line | Step 6a.1 to 6b.1's words |
| Model team: points | The card as built in step 6a.1, at the bottom of the Model team view, until step 11g | Step 6a.1's score |

### The rules
- **A place's label is today's player.** Your team: FPL's slots (the 11, then the bench). The model team: its file's 11, then its bench; this week's buys map back to the players they replace.
- **A move puts the in player in the out player's place.** FPL's moves are like for like, so each place keeps its position.
- **A cell:** lime with dark text where a player arrives; Lime dim where he stays after arriving; plain where today's player stays. Each cell's label says which, with the full name.
- **A Free Hit this week** holds its squad for that week only. The next week starts from the squad that returns (step 6b.1's `chips.apply`). A chip planned for a later week changes no lane: the Chip row shows it.
- **The codes:** the first three letters of FPL's short name after its initial, accents dropped. A clash takes other letters; every code on one screen is different.
- **The played column** is the gameweek before the plan's first. "–" for no match or a match not started. Dashed when he was not in the 11 (the bench, or outside a Free Hit squad). Lime edge at 6+. No automatic substitutions.
  No column for the model team's first squad, or with no results yet: a line under the lanes says which.
- **A player FPL hides** keeps his code, greyed; his name is greyed too.
- **The summary is the whole plan** (decision 10): its gain against holding every week, after hits; "ahead in N of 10" is the margin's own count. A hold names the margin.
- **The sentence** comes from the data: "No hits: every move fits inside the free transfers." only when no week has a hit.
- **The width:** the name column 56 px or more and 7 columns 37 px or more, with 2 px gaps: 329 px. At 390 px the card has 336 px inside (page padding 16 px, card padding 10 px, edge 1 px).
- **FPL's numbers team** is not on Plan: it has no plan of its own. Its points stay on the points card.

### Flow
```mermaid
flowchart TD
    A[Plan opens] --> B{Team ID set?}
    B -- Yes --> C[Switch opens on Your team]
    B -- No --> D[Switch opens on Model team]
    C --> E[Projections, your squad from FPL, Week's advice: the same plan]
    E --> F[Your last gameweek's results: the played column]
    D --> G[The model team's newest saved file]
    G --> H[Its results and the file before it: the played column]
    E --> I[One squad shape: places, weeks, names]
    G --> I
    I --> J[Holders per week: a move fills the out player's place; a Free Hit squad returns]
    J --> K[Summary, lanes, rows under them, small print]
    G --> L[Model team: points, at the bottom]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Numbers (`app/plan_view.py`) | One squad shape for both teams; the holders per week; the codes; the rows under the lanes; the summary and its lines; the played column. No Streamlit, no HTML. | Tests check every holder and number with hand-made plans. |
| Drawings (`app/plan_render.py`) | The summary with the runs strip (or the ten tiles), the lanes grid with screen-reader labels, the rows under it, the small print. | Phone first: one grid with fixed minimum columns. |
| Look (`app/style.py`) | The lanes' classes, the cell kinds, the switch at full width. The width rules as named numbers. Deletes the pitch's rules and the move card's kinds. | One place for the look (step 11b's rule); the 37 px test reads these numbers. |
| Page (`app/streamlit_app.py`) | The switch, your team's plan (Week's advice, kept), the model team's file, its played column, the points card at the bottom. | Decision 1: one screen for both squads. |
| Words (`app/model_team_view.py`) | Keeps the move, chip, detail and points words; adds the rule line; deletes the pitch helpers. | The words carry over (decision 1); the pitch goes (decision 2). |
| Pitch out (`app/pitch.py`, `app/render.py`, tests) | Deletes the pitch, the Model team card, its move card and the tests that only test them. | Decision 2: no second drawing of the 11. |

### Changes to accept
The list, with the reasons, is in the step file ("Changes to accept"). Main ones: the runs are vertical bars (Week's are horizontal); a later Free Hit changes no lane;
the played column shows FPL's points with no automatic substitutions; the model team's first squad has no played column; a summary line explains a Free Hit or Wildcard this week; the lanes card has 10 px side padding.

### The tests
Hand-made data only: made-up names, the made-up squad world of the advice tests and the fake team ID. No real team ID, no manager, no FPL call.
- **Plan** (`tests/app/test_app_plan.py`, 21): a move this week, later moves and a hit; no hits; a Free Hit that returns; a Wildcard that stays; chips planned later; 5 free transfers (E31); bought then sold (E34);
  a move with no place; the codes; hidden players; the played column; the runs and the count only; a hold; a missed deadline (F37); your team's plan from Week's advice (the rows equal the plan's numbers);
  the 37 px arithmetic; the pitch is gone; the whole page: no ID opens on Model team, the fake team opens on Your team, the points card at the bottom.
- **Changed tests:** the model team's pitch tests became lane tests (`tests/app/test_app_model_team.py`); the pitch tests and the move card's look test are deleted (`test_app_advice.py`, `test_app_look.py`).
- **By hand:** Chromium at 390 px on the three images: page width 390 px, each column 37.4 px, the switch 44 px. The model team's real GW14 file: page 390 px, columns 42.6 px (no played column: a first squad), "ahead in 5 of 10" as tiles.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| A lane shows the wrong player | A code in a row of another position, or the Moves row and the lime cells disagree. | Tell the chat with the file's gameweek. The test with a Free Hit covers the hardest case. |
| A move names a player who holds no place | A line under the lanes: "A move names a player who holds no place, so it is not drawn: …". | The plan's own moves never do this. Tell the chat. |
| Too many columns for a phone | Sideways scroll at 390 px. The 37 px test fails first. | Do not merge; the column count or a padding changed. |
| Two names give the same three letters | The second takes other letters ("BAC", "BKC"). | Read the full name in the moves lines or a screen reader's label. |
| No played column | A line says why: a first squad, or no results saved yet. | Expected; it shows after the results are saved. |
| Your team's advice fails | A plain card with the message and R18's lines. The switch still opens the model team. | Tell the chat with the message. |

## Step 11.1a: season points by part (5 Dec 2026)

**Result:** every player's FPL points per gameweek, in eight parts from FPL's own breakdown. The parts add up to FPL's points.

Step 11.1e (5 Dec 2026) draws them on Advanced › How the points build up and Advanced › Minutes. The step file is `docs/steps/step-11.1a-season-parts.md`.
The rules come from `docs/design.md`: "Data the lean screens need" (first row) and lean decision 10. Risk: R7.
Not on the hourly jobs' path: the code is in `src/fpl/record/` (tracking), which the hourly jobs do not run.

### The map: FPL's items to eight parts
FPL's results file gives each player a breakdown per match (`explain`): one item per scoring rule, with its points.
| Part | FPL's items |
|---|---|
| `playing` | `minutes` |
| `goals` | `goals_scored` |
| `assists` | `assists` |
| `clean_sheets` | `clean_sheets` |
| `saves` | `saves`, `penalties_saved` |
| `defending` | `defensive_contribution` |
| `bonus` | `bonus` |
| `points_lost` (0 or less) | `goals_conceded`, `yellow_cards`, `red_cards`, `own_goals`, `penalties_missed` |
| `other` | an item that is not in the map: kept, never dropped |
The map is one table in the code (`ITEMS` in `src/fpl/record/parts.py`). A new FPL rule needs one new line there.

### The two tables (`src/fpl/record/parts.py`)
Nothing is saved: tracking scores, it does not save (spheres rule 4).
| Function | One row per | Columns |
|---|---|---|
| `parts.table(as_of, data_dir)` | player and gameweek | `player_id`, `gameweek`, `fixtures`, the eight parts, `other`, `total` (FPL's points) |
| `parts.season(as_of, data_dir)` | player | the sums of the eight parts, `other` and `total`; `weeks` (gameweeks with a row), `weeks_played` (minutes above 0) |
- **The parts add up:** in every row, the eight parts plus `other` equal `total`. `total` is FPL's own `total_points`, not our sum.
- **A double gameweek (F48):** both matches' items add into one row. `fixtures` = 2.
- **A blank gameweek:** a player with no match has no row. If FPL still gives him points, the row stays with `fixtures` = 0, so no point is lost.
- **A missing results file (F40):** that gameweek has no row. `weeks` is lower, so "a week this season" (sum ÷ `weeks`) stays a true average.
- **`as_of`:** a gameweek counts only when step 2's results table counts it at that time (from the next deadline). No look-ahead.
- **An unknown item (F47):** its points go to `other`. The check names it.
- **No total from FPL:** `total` stays empty. The loader never guesses a value. The check counts the row.

### The check line (step 4 check)
- OK: "Season points by part: 8,588 rows, GW1 to GW13; the parts equal FPL's points in every row; the season equals FPL's total for 677 of 677 players (the GW14 deadline copy, saved 04 Dec 11:06 UTC)."
- PROBLEM, one line each: rows whose parts differ from FPL's points; players whose season differs from FPL's total; an item the map does not know.
- INFO: no results yet, or no deadline copy of the next gameweek yet (the season is then not compared).
- The second source is the next gameweek's deadline copy (step 11a's rule). It is saved before any match of that gameweek, so it holds the points to the last finished gameweek exactly (R7).

### Flow
```mermaid
flowchart TD
    A[Results files: data/gameweeks] --> B{Does step 2 count<br/>the gameweek at as_of?}
    B -- No --> C[No row for that gameweek]
    B -- Yes --> D[For each player: the items of each match]
    D --> E{Item in the map?}
    E -- Yes --> F[Add its points to its part]
    E -- No --> G[Add its points to other;<br/>note its name]
    F --> H{A match in the gameweek,<br/>or points?}
    G --> H
    H -- No: a blank --> C
    H -- Yes --> I[One row: fixtures, eight parts,<br/>other, FPL's total]
    I --> J[Season: sums, weeks, weeks played]
    I --> K{Parts = FPL's points?}
    J --> L{Season = FPL's total in the<br/>next deadline copy?}
    K -- No --> P[PROBLEM: the rows]
    L -- No --> Q[PROBLEM: the players]
    G --> R[PROBLEM: the item's name]
    K -- Yes --> S[OK line]
    L -- Yes --> S
    J --> T[Step 11.1e: the build-up screen]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| The map (`ITEMS`) | Each of FPL's 13 items goes to one part. | One place to change when FPL adds a rule. |
| `parts.table` | One row per player per gameweek, from the results files. | The week-by-week source of the build-up screen. |
| `parts.season` | The sums per player, `weeks` and `weeks_played`. | The season figures and "a week this season". |
| A check line (`src/fpl/record/check.py`) | Rows against FPL's points; the season against FPL's total; unknown items. | Proof that the table is right, every run (R7). |

### Changes to accept
| Change | Why |
|---|---|
| `season` also has `other`. The step file lists the eight parts and `total`. | Else the season's parts do not add up to `total` when FPL adds an item. |
| The season check reads the next gameweek's deadline copy, not the newest copy. Today both are the GW14 copy. | After a gameweek ends, the newest copy is one gameweek behind until the next window. The check would print a false PROBLEM for days. It is step 11a's rule. |
| `total` is FPL's `total_points` (step 2's table), not the parts' sum. | The check compares the parts with a number the map did not make (R7). |
| A player with no match has no row, unless FPL gives him points. | `fixtures` is 1 or 2, as the step file says. A point is never dropped. |
| The gameweeks and the minutes come from step 2's `player_gameweeks` with `as_of`. | One rule for "a gameweek counts", not a copy of it. Both reads take 0.5 s together. |
| `season(given=...)` takes a read already made. | The check reads the files once. The app can do the same in step 11.1e. |
| A missing FPL total stays empty, and the row counts as not adding up. | The loader never guesses a value. |
| The check prints one count line and one PROBLEM line per fault. A gap in the gameweeks shows as "(none for GW5)". | Each fault gets its own line and its own fix. |

### Result on real data (5 Dec 2026)
- **Rows:** 8,588 rows, GW1 to GW13. Every row has one fixture (no double gameweek yet).
- **Rows whose parts differ from FPL's points:** 0.
- **Season against FPL's total:** equal for 677 of 677 players (the GW14 deadline copy, saved 04 Dec 11:06 UTC).
- **Items:** the 13 items of the map, no other. `other` is 0 in every row. `points_lost` is 0 or less in every row.
- **`points_modification` and `modified`:** 0 and false in every row (a new case, F51).
- **Season sums of all players:** playing 6,692; goals 1,653; assists 960; clean sheets 1,884; saves 175; defending 954; bonus 828; points lost −1,265.
- **Time:** 0.5 s for the table and the season together (the limit is 5 s).
- **The step 4 check:** the new line is OK. The check still exits 1 for one older line: "Ranges (live, main, 2026-27), DEF low: 81.7% … 60 rows" (GW13, the first live gameweek).
  `main` prints the same line without this change. It is a question for the chat, not a fault of this step.

### The tests
Hand-made files only (`tests/record/fake_parts.py`): no real data, no team ID.
- **Season points by part** (`tests/record/test_record_parts.py`): the map has the 13 items and eight parts; the hand-made season uses every item; the columns and types;
  each item goes to its part; the parts add up in every row; `points_lost` is 0 or less; a double gameweek sums both matches; a blank gameweek has no row;
  points with no match are kept; an unknown item goes to `other`; `as_of` leaves out a gameweek known later; the gameweeks equal step 2's at four times;
  a missing results file; no results; the season sums and weeks; the season equals FPL's total; no total from FPL stays empty; nothing is written.
- **The check line:** OK on the hand-made season; PROBLEM for an unknown item, for a row that does not add up, and for a season that differs; a missing file shows in the line; INFO with no deadline copy and with no results.
- `tests/test_spheres.py` passes: nothing in spheres 1 and 2 imports the new module.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| FPL adds a scoring rule | The check prints PROBLEM with the item's name. Its points sit in `other`; step 11.1e shows an "Other" row. | Add the item to `ITEMS` with its part. A new part changes the Outputs: update the step file first. |
| A results file is missing | The count line says "(none for GW5)", and the season check prints PROBLEM. | Step 1 backfills the file on its next run. If it does not, tell the chat. |
| FPL corrects points after the deadline copy | The season check prints PROBLEM for those players. | Compare with the newest daily file. Tell the chat. |
| FPL changes points through `points_modification` | The row check prints PROBLEM for that player and gameweek (F51). | Find what the field means, then add it to the parts. |

## Step 11.1b: the electric look, the tab bar and the Advanced tab (5 Dec 2026)

**Result:** the app has the electric colours, a header with the time to the deadline, a tab bar at the bottom, and an Advanced tab.

The step file is `docs/steps/step-11.1b-electric-look.md`. The rules come from `docs/design.md`: "The look: electric", "Navigation", "The Advanced tab", lean decisions 1 and 9.
Dashboard only (`app/`, `.streamlit/config.toml`): not on the hourly jobs' path. Risk: R12 (the data age and the banner stay in the header). Closes nothing.
Today's screens (steps 11b to 11f) change colour only. The lean screens come in steps 11.1c to 11.1g.

| Design | Built |
|---|---|
| ![Picture 01: Week, lean](design/lean-electric/01-week.png) | ![Week at 390 px: today's Week in the electric colours](img/step-11.1b-01-week-390.png) |
| ![Picture 07: Record, lean](design/lean-electric/07-record.png) | ![Record at 390 px: today's Track record in the electric colours](img/step-11.1b-07-record-390.png) |
| ![Picture 13: Advanced](design/lean-electric/13-advanced.png) | ![Advanced at 390 px, with a hand-made registry where all 10 screens are built](img/step-11.1b-13-advanced-390.png) |

Today's other screens in the new colours, with the same header and tab bar:

| Players | Plan | Player (the back link) |
|---|---|---|
| ![Players at 390 px](img/step-11.1b-05-players-390.png) | ![Plan at 390 px](img/step-11.1b-06-plan-390.png) | ![A Player page at 390 px with "‹ Players"](img/step-11.1b-04-player-390.png) |

The images: Chromium at 390 px, 2×, with the app's fonts from Google Fonts (Barlow Condensed, Inter), 5 Dec 2026 at 11:02 UTC, just after the GW14 deadline.
The real (public) data of the repo. The team: the fake team ID of `tests/team/fake_fpl.py` with hand-made answers that hold FPL's numbers team's GW14 squad (`data/model_team/fpl/gw14.json`, public). No manager's team.
Only Advanced uses a hand-made registry (all 10 screens built). With the real registry the index shows "The Advanced screens come with steps 11.1c to 11.1g." (a test checks it).

### Navigation
```mermaid
flowchart TD
    A[The page opens with an address] --> B{section=advanced?}
    B -- Yes --> C{screen=name?}
    C -- No --> D[The Advanced index:<br/>a card per group with a built screen]
    C -- A built screen --> E[Its frame and its view;<br/>the header: back link ‹ Advanced]
    C -- Unknown or not built --> F[The index with one line:<br/>no such screen, or the step that builds it]
    B -- No --> G{player=id?}
    G -- Yes --> H[The Player page;<br/>the header: back link ‹ Players]
    G -- No --> I[The section of the address;<br/>an unknown one opens Week]
    D & E & F & H & I --> J[Last: the tab bar, also after a screen fails]
    J --> K[A tap on a tab or a back link]
    K --> L[The tap handler puts the link's address in the page address]
    L --> A
    M[The browser's Back or Forward] --> A
```

### The parts
| Part | What it shows | Where it comes from |
|---|---|---|
| Header, left | FPL·ORBIT (its dot in good). On the Player page and an Advanced screen: a back link, "‹ Players" or "‹ Advanced" | `app/nav.py`, `header` |
| Header, right | The data dot and "Data 16 h" (green: the data check finds nothing; amber: it warns), then the pill "GW15 · 6d 23h" | Step 5's data age (R12); step 11d's deadline helper on the saved deadlines |
| The pill's label | The deadline's day and time in the reader's zone, and the time left in words, for screen readers and as a tooltip | `app/times.py` (F43: no zone gives UTC) |
| "Check the data" banner | Under the header, amber, as before | Step 5 (R12) |
| Tab bar | Week · Players · Plan · Record · Advanced at the bottom: an icon over a word, 68 px. Selected: Violet icon, white word | `app/nav.py`, `tab_bar`; one CSS rule fixes its box |
| Advanced index | "Advanced metrics", its line, then one card per group with a built screen. With none built: "The Advanced screens come with steps 11.1c to 11.1g." | `app/advanced.py`: the registry of the 10 screens |
| Two shared parts | The "Advanced metrics" row at the end of a screen, and the frame of an Advanced screen (label, title, lines) | `app/advanced.py`, `row` and `frame`. Steps 11.1c to 11.1g use them |

### The rules
- **The address decides the screen:** `?section=plan`, `?section=advanced&screen=minutes`, `?section=players&player=411`. Back and Forward change the address, and the page follows.
- **A tab is a plain link.** A small script sends a plain tap to the page, so the app does not load again. A tap with a modifier key, or no script, follows the plain link.
- **The tab bar comes last on the page.** It shows also when the open screen stops with an error.
- **Room under the last row:** 68 px, the phone's safe area and Streamlit's own margin. So no text sits under the bar.
- **If a Streamlit update breaks the fixed position (F50):** the bar sits at the end of the page. Its links still work.
- **The time left** is whole days and hours, rounded down: "1d 3h", "5h", "under 1h". "No deadline left" after the last deadline. No pill when the deadlines do not load.
- **A registry row shows only when its screen is built.** The step that builds a screen sets `built` and adds its view to the page. A test checks that both agree.
- **Bad text only on Ink, Surface and Surface hero** (lean decision 9). On Surface 2 and Track, bad is a mark only. Four texts turned white: the minus sign or the word still says "loss".
- **Only the values changed** for today's screens. The names in `app/style.py` stay. Three are new: `SURFACE_HERO`, `VIOLET`, `VIOLET_FILL`; one more, `INK_GLOW`, names the glow at the top.

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Electric values (`app/style.py`, `.streamlit/config.toml`) | New values for every name; the heat steps; Barlow Condensed 500; a selected segment in Violet fill with white text. | One place for the look; today's screens change colour with no other change. |
| Main card and page glow (`app/style.py`) | The class `hero` (Surface hero, a 2 px Violet top line, the one glow); the call card takes it; a violet glow at the top of each screen. | Each lean screen has one main card. |
| Look test (`tests/app/test_app_look.py`) | Reads the table "The look: electric"; the design's measured numbers; the bad-text rule on every CSS rule, with a planted case. | The test follows the design that is built. |
| Header (`app/nav.py`) | Name or back link, data dot and age, the deadline pill. | The time left on every screen; a way back. |
| Tab bar (`app/nav.py`, `app/streamlit_app.py`) | Five links with icons as SVG images; one nav component shows the header, the bar and the index; a tap handler. | Lean decision 1: one way to move between screens. |
| Advanced tab (`app/advanced.py`, `app/sections.py`) | The registry of 10 screens, the index, the unknown and not-built lines; the "Advanced metrics" row and the frame. | One place that later steps fill. |
| Section bar out | Deletes step 11b's segmented control, its CSS and its tests. The Player page's back button is now the header's back link. | One way to move between screens. |

### Differences from the pictures
The pictures 01 and 07 are the lean screens. Here only their top (the header) and bottom (the tab bar) are compared: the screens under the header are today's, in the new colours, until steps 11.1c to 11.1g.
| Difference | Picture | Built | Why |
|---|---|---|---|
| The header's height on the page | The name's middle 30 px from the top | 64 px from the top | Streamlit keeps a band at the top for its own menu (on Streamlit Cloud: the app's menu). In that band, the pill would sit under the menu. |
| The pill's edge | `#5A3FC0` | `FAINT` (`#6E5AC4`) | That value is not a name in "The look: electric". The rule: names from `app/style.py` only. |
| The tab bar's top line, the main card's edge | `#3B2C80` | `LINE` (`#2C2452`) | The same rule. The main card keeps its 2 px `VIOLET` top line and its glow. |
| Room under the last row | The last card ends at the bar | 67 to 86 px between the last text and the bar, at the end of each screen | The rule: no text under the bar. The page leaves 68 px and Streamlit's margin. |
| The RECORD card on Advanced | "Is our data right?", 1 screen (Spot check) | "Is our data right? How did past seasons go?", 2 screens (Spot check, Back-test by season) | The design's table and lean decision 10: Back-test by season is a screen, not drawn. The rule wins for words. |
| The Advanced page's height | 1,070 px | 1,254 px | The header's band (34 px), the extra row (52 px) and the room under the last row. |
| The words in the header | "Data 16 h", "GW14 · 1d 3h" | "Data 54 min", "GW15 · 7d 2h" | The real data at 11:02 UTC, after the GW14 deadline. |
| Under the header on Week, Players, Plan, Record | The lean screens | Today's screens of steps 11b to 11f, in the new colours | Their lean steps (11.1c to 11.1g) rebuild them. |
| The call card on Week | (the lean call: a ring) | Step 11d's call, now in the main card's look: Surface hero, the Violet top line, the glow | One main card per screen (the design's `SURFACE_HERO` row). |
| A selected segment (filters, sorts, the Plan switch) | Violet fill, white text | The same | — (listed because it changed from step 11b: Text fill, Ink text) |

### Changes to accept
| Change | Why |
|---|---|
| The tab bar, the header and the Advanced index are HTML in one small Streamlit component with a tap handler. | Plain links in `st.html` load the whole app again on each tap (a new session: every table loads again). The handler keeps the session. |
| The tab bar is drawn last, inside `finally`. | A screen that stops with an error must still show the way out. |
| On the first load, the tab bar appears when the open screen is ready. After that, the old bar stays until the new one replaces it. | Streamlit draws the page from top to bottom. The bar must be last to sit at the bottom when its fixed rule breaks. |
| The header says "Data 16 h". Screen readers hear "Data 16 h old" and the check's words. | The picture's words; the meaning stays the same for screen readers. |
| The pill's border is `FAINT`, the tab bar's top line and the hero edge are `LINE`. | The pictures use `#5A3FC0` and `#3B2C80`, which are no names in the table. The rule: names from `app/style.py` only. |
| The call card on Week takes the main card's look (Surface hero, the Violet top line, the glow). Its lime edge and lime glow (steps 11b and 11d) are gone. | One glow, on the main card (the design: "The call (Week)"). |
| Four bad texts on Surface 2 boxes are white now: a "bad" tile value and its floor, the hit in Plan's fixed week, the hit in a plan tile. The tiles keep their bad edge. | Lean decision 9: bad is 4.5:1 or more only on Ink, Surface and Surface hero. |
| A Players row under the pointer turns Ink. | Its old hover colour is gone; Ink is the darkest name and keeps every text readable. |
| Every segmented control: the selected one in Violet fill with white text (it was Text fill with Ink text). | The design: "A selected segment or chip" (`VIOLET_FILL`). |
| Streamlit's accent (`primaryColor`) is Violet. | Focus rings, the toggle and the spinner take the accent. Ink on Violet is 6.5:1. |
| Today's cards keep their radius (18 px). The new `hero`, group and row boxes use 20, 16 and 12 px. | Only the values change for today's screens; the lean screens use the pictures' sizes. |
| The RECORD card's line is "Is our data right? How did past seasons go?" (the design's table). Picture 13 shows "Is our data right?". | The rule wins for words (lean decision 10); Back-test by season is in the table, not in the picture. |
| An Advanced screen with no view yet shows only its frame. | Steps 11.1c to 11.1g add the views. No screen is built in this step. |

Found, not changed: when you leave a screen and come back, its filter starts again (for example Players' position: All). Streamlit forgets a control that a run does not show, and only the open screen runs (step 11b's rule). Not checked on step 11b's build.

### The tests
Hand-made data only: step 5's fake world, hand-made deadlines and registries. No real team ID, no call to FPL.
- **Look** (`tests/app/test_app_look.py`): the electric table's values; every colour of `app/style.py` is in the table; the design's measured contrast numbers; fonts, radii and the one glow; the page glow;
  every text pair 4.5:1 and every mark 3:1; the bad-text rule on every CSS rule (and a planted case it must find); the theme; no colour value outside `app/style.py`; the heat steps; the banner; the selected segment.
- **Tab bar and sections** (`tests/app/test_app_sections.py`): the five tab links, their words and icons, one selected tab; the fixed rule and the room under the last row; each section opens from its address; an unknown section opens Week (F44);
  a tap, Back and Forward, a plain rerun; the bar after a screen fails; the tap handler's rules; only the open section runs, and the Advanced index reads no data; the reader's time zone (F43).
- **Header and Advanced** (`tests/app/test_app_nav.py`): the pill for hand-made deadlines (1d 3h, 5h, under 1h, none left), its label in the reader's zone; the header with a name or a back link, the data age and the warning;
  the addresses; the registry against the step file's table and the design's lines; the index with none and with all built (picture 13's cards and counts); the row and the frame;
  the page: `?section=advanced`, a built screen (a hand-made registry) with "‹ Advanced", an unbuilt screen ("Minutes comes with step 11.1e."), an unknown screen, Back to the last tab, a failed deadline read.
- **Player page** (`tests/app/test_app_player.py`): the header's back link "‹ Players" and "‹ Record" return to the right tab.
- **Changed tests:** step 11b's section bar tests became tab bar tests; five files read the selected tab or the new header (`test_app_page.py`, `test_app_freshness.py`, `test_app_players_screen.py`, `test_app_model_team.py`, `test_app_advice.py`).
- **In Chromium at 390 px, 2×:** a script scrolled each screen to its end at 390 × 844 and looked at every visible text: Week, Players, Plan, Record, Advanced and a Player page.
  No text sits under the bar. The lowest text ends 67 to 86 px above it (the bar's top: 775 px). The page is 390 px wide (no sideways scroll). A tap on a tab changes the address with no reload; Back opens the tab before.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| A Streamlit update breaks the fixed position (F50) | The tab bar sits at the end of the page, not at the bottom of the screen. | The links still work. Fix the one rule in `app/style.py` (`TABBAR_CSS`). |
| Streamlit changes its components | No header, no tab bar or no Advanced index: the nav boxes are empty. | The tests fail before the merge (they read the nav boxes). Do not merge. |
| The tap handler does not run | A tap loads the whole app again: slower, and the screens' tables load again. | The links still work. Tell the chat with the browser's name. |
| The deadlines do not load | No pill in the header. The rest of the page works. | Check step 2's gameweeks table. |
| A colour fails contrast | The look test fails before the merge. | Fix the value in `app/style.py` and in the design's table. |
| An old screen looks wrong in the new colours | A screenshot shows it. | Fix the name the screen uses, not the value. |

## Step 11.1c: Record lean, Spot check and Back-test by season (5 Dec 2026)

**Result:** Record answers one question, "is the model any good?": the test as a ring, then one row per part of the answer, one open at a time.

The step file is `docs/steps/step-11.1c-record-lean.md`. The rules come from `docs/design.md`: "Screen: Record (lean)", "Advanced: Spot check", "Advanced: Back-test by season", lean decisions 6, 7, 8 and 10, Forecast decisions 1, 5 and 9.
Dashboard only (`app/`): not on the hourly jobs' path. Risks: R4, R5, R7, R12. Closes nothing.
The Track record tab and the card "Model team: points" on Plan are gone. Every number they showed is on Record or on an Advanced screen, from the same tables.

| Design | Built |
|---|---|
| ![Picture 07: Record, How far off open](design/lean-electric/07-record.png) | ![Record at 390 px: the ring, then the rows, How far off open](img/step-11.1c-07-record-390.png) |
| ![Picture 08: Floor to ceiling open](design/lean-electric/08-record-floor-to-ceiling-open.png) | ![Floor to ceiling open: 100 squares](img/step-11.1c-08-record-floor-to-ceiling-open-390.png) |
| ![Picture 09: Too high or too low open](design/lean-electric/09-record-too-high-or-low-open.png) | ![Too high or too low open: a dot per band](img/step-11.1c-09-record-too-high-or-low-open-390.png) |
| ![Picture 10: Why we missed open](design/lean-electric/10-record-why-we-missed-open.png) | ![Why we missed open: a Slate bar per reason](img/step-11.1c-10-record-why-we-missed-open-390.png) |
| ![Picture 11: Biggest misses open](design/lean-electric/11-record-biggest-misses-open.png) | ![Biggest misses open: expected to scored](img/step-11.1c-11-record-biggest-misses-open-390.png) |
| ![Picture 12: Running hot open](design/lean-electric/12-record-running-hot-open.png) | ![Running hot, running cold open](img/step-11.1c-12-record-running-hot-open-390.png) |
| ![Picture 23: Advanced, Spot check](design/lean-electric/23-advanced-spot-check.png) | ![Spot check at 390 px, 4 of 15 ticked](img/step-11.1c-23-advanced-spot-check-390.png) |
| (no picture: decision 10) | ![Back-test by season at 390 px: the R4 line on top](img/step-11.1c-back-test-by-season-390.png) |

The images: Chromium at 390 px, 2×, with the app's fonts from Google Fonts (Barlow Condensed, Inter), 5 Dec 2026. The page is 390 px wide in every image (no sideways scroll).
Hand-made data only, the same as the step file asks: step 4's fake world (GW1 to GW4 live, two variants, a back-test), a hand-made bar GW4 to GW9 (GW4 scored, GW5 provisional, GW6 to GW9 not yet), step 5's fake saved data,
hand-made numbers for GW5 so far, hand-made model team files for GW2 and a hand-made "expected so far". No team ID, no call to FPL. So the numbers differ from the pictures' (GW13 to GW18).

### Flow
```mermaid
flowchart TD
    A[Record opens] --> B[The live record: step 4's tables and the bar]
    B --> C[The ring: one part per gameweek of the bar]
    C --> D{The bar's own result for the gameweek?}
    D -- pass --> E[Good part]
    D -- fail, also no saved or rebuilt file --> F[Bad part]
    D -- no data --> G[Faint part]
    D -- not scored yet --> H{Is it the live gameweek?}
    H -- Yes --> I[The bar's rules on step 4.5's numbers:<br/>provisional pass or fail, at 55%]
    H -- No --> J[Track part: not yet]
    C --> K[Rows: title, value line, status word, chevron]
    K --> L{Open row in session state?}
    L -- Its row --> M[Draw its chart under it]
    L -- Other rows --> N[Closed: value line only]
    M --> O[A tap on a row opens it and closes the open one]
    O --> L
    K --> P[Advanced metrics row:<br/>Spot check, Back-test by season]
    P --> Q[Spot check: 3 players, 5 lines each, nothing stored]
    P --> R[Back-test by season: R4 line, season choice, the rows for that season]
    B -. back-test still loading .-> S[Rows that need it say loading;<br/>the ring and live lines show first]
```

### The parts, in order
| Part | What it shows | Where it comes from |
|---|---|---|
| The test (main card) | A ring in six parts (SVG image), our typical error in the newest scored gameweek in its centre, "THE TEST · GW13–18", "Needs 4 of 6 weeks. 1 passed so far.", the newest gameweek against FPL's, "GW14 is provisional until FPL locks it." | `config/bar.json` and step 4.2's bar result per gameweek; step 4.5 for the live gameweek |
| "What's behind it" | "Tap a row. One opens at a time." | Lean decision 7 |
| This gameweek so far | Only during a live gameweek, first: step 4.5's provisional numbers | Step 4.5 (not drawn, keep) |
| How far off | Ours, the season average's and FPL's typical error (bars). Open: the average error, our top 20 and captain against FPL's and the best (R5), the error by real points, one line per scored live gameweek, the back-test line (R4) | Step 4.2's scoreboard, step 4's key numbers |
| Floor to ceiling | "93.2% inside; 93% promised" with its row count; open: 100 squares and the back-test line (R4) | Step 3d.1's ranges, step 4.2 |
| Too high or too low | Open: a dot per projection band on a ±2 points scale, a thin band dashed; the live and the back-test blocks, labelled | Step 4's calibration and bias tables |
| Why we missed | The top three reasons and their share; open: one Slate bar per reason | Step 4.1 |
| Biggest misses | The 5 largest misses of the last 3 scored gameweeks: expected → scored, the gap with a sign | Step 4's table |
| Running hot, running cold | 3 players ahead and 3 behind the model this season; a club with 2+ players in the top 5 names the value line | Step 11a's "expected so far" |
| Luck, Model team, Model comparison, Price forecast (since step 11.1f: on Price tonight) | The old cards in the row shape. Model team: "Model team 49 · FPL's numbers 50 · No transfers 47", three running totals, step 6a.1's table. Comparison: only with 2+ variants | Steps 4, 6a.1, 4.2, 1.9 (not drawn, keep) |
| Advanced metrics row | "spot check, back-test by season", then R4's line | Step 11.1b's row (`app/advanced.py`) |
| Spot check (Advanced) | 3 players, 5 lines each, a 44 px circle per line, the count, "All match", "Something's different", "Pick 3 other players" | Step 5's spot check (R7); nothing stored (decision 6) |
| Back-test by season (Advanced) | The R4 line on top, the season choice, the back-test rows of that season | Step 4's back-test record |

### The rules
- **Every number keeps its source.** The rows read step 4's tables, as the old cards did. The record's tables do not change.
- **Live first.** The ring, How far off's value line and Floor to ceiling's value line use the live record. The back-test shows only in open rows and on Back-test by season, each time with its label (R4).
- **One row opens at a time.** How far off is open first. The open row is kept in session state, so it stays open after a rerun. A tap on the open row closes it.
- **The ring follows the bar's own result per gameweek:** pass in good, fail in bad, no data in Faint, not yet in Track. A gameweek with results and no saved or rebuilt file is a fail (rule 5).
- **The live gameweek is provisional:** the bar's own rules on step 4.5's numbers give "provisional pass" or "provisional fail". Its part is at 55%. No finished match gives "not yet".
- **The status words** follow lean decision 7. One word has one meaning. A word that no rule sets is "Info".
- **Error rows in Slate**, with a sign and a word (Forecast decision 9). Biggest misses and Running hot use good and bad for scored against expected, with a sign.
- **The back-test loads for about 3 minutes after a restart.** Its rows say "loading"; the ring and the live lines show first.
- **The spot check stores nothing** (decision 6). The ticks live in session state only. A test checks that no file changes.
- **Colours** are names from `app/style.py` only. The ring and the running-total lines are SVG images.

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Record's numbers (`app/record_lean.py`) | Turns step 4's tables into the ring, the rows, their value lines and status words. No Streamlit here. | One place for the rules; tests read it without a page. |
| Record's HTML (`app/record_render.py`) | Draws the ring, the rows, each open chart, the spot check and the back-test screen. | The look follows the pictures; the numbers stay in one place. |
| The page (`app/streamlit_app.py`, `app/advanced.py`, `app/spot_check.py`) | Record shows the lean screen; Advanced marks Spot check and Back-test by season as built and shows them. The spot check adds the club's full name ("Man City"). | Lean decisions 8 and 10; picture 23. |
| CSS (`app/style.py`) | `RECORD_CSS` for the ring, rows and charts; the old Track record rules are deleted. | Names only; no colour value outside `app/style.py`. |
| Same-numbers tests | Commit 1 gave the old cards and the new rows the same hand-made tables and checked the same numbers. Then the old code went. | No number may be lost when the old tab goes. |
| Old content out | Deletes the Track record tab's HTML (`app/render.py`), the points card on Plan, the old CSS and the old tests; the design's appendix parts. | The build for Record is complete. |

### Differences from the pictures
The rule wins for data and words; the picture wins for look and spacing (`docs/design.md`, "Pictures, 1:1").
| Difference | Picture | Built | Why |
|---|---|---|---|
| The numbers | GW13 to GW18, real-looking numbers | GW4 to GW9 of the hand-made data | Hand-made data only (the step file). |
| The ring's headline | "Beat FPL's numbers in 4 of 6 weeks" | "Needs 4 of 6 weeks. 1 passed so far." | The design's text (lean decision 7). |
| Provisional words | "provisional until FPL locks it" next to the gameweek | "GW5 is provisional until FPL locks it." as its own line | The line names the gameweek. |
| The header pill | "GW14 · 1d 3h" | "GW6 · 1d 3h" | Hand-made deadlines. |
| Bars, squares and arms | `FAINT` squares, `DEEP_SLATE` bars | `SLATE` | Forecast decision 9: error rows in Slate. |
| The misses' diamond | A glow | No glow | One glow per screen, on the main card (step 11.1b). |
| Biggest misses | 4 rows | 5 rows, "expected → scored" in the sub line, a gap with 1 decimal | Step 4's rule (5 misses of the last 3 gameweeks): the same numbers as the old card. |
| Why we missed's value line | "Goals, minutes, clean sheets: 72%" | The same form, from the data ("Goals, clean sheets, minutes: 68%") | Short words, so the line fits; the open chart keeps step 4.1's labels. |
| Floor to ceiling's value line | "93.2% inside; 93% promised" | The same, with the row count | The design's text asks for it. |
| How far off, open | Three bars | Three bars, the average error, top 20 and captain, the error by real points, one line per gameweek, the back-test line | "Not drawn, keep" and R5. |
| Too high or too low, open | The back-test dots | The back-test dots and a live block, each labelled | The old card showed both; the same numbers. |
| "No data" ring parts | (not drawn) | `FAINT` | The bar's own result; not a pass, not a fail. |
| Extra rows | Six rows | The live gameweek's row first; Luck, Model team, Comparison, Price forecast after Running hot (step 11.1f moved Price forecast to Price tonight) | "Not drawn, keep": no feature disappears. |
| A tap on the open row | (not drawn) | It closes the row | The reader can close all rows. |
| The Advanced metrics row | One screen named, one line | Two screens named, wraps to two lines | Decision 10: Back-test by season is a screen. Each tap target is 44 px. |
| Spot check: flag line | "none" | "No flag" | The line reads alone. |
| Spot check: next match | "Next match" | "Next match · GW3" | The gameweek of the hand-made data. |
| Spot check: "Last check" | A time | Not shown | Decision 6: the spot check stores nothing, so there is no last check. |
| Spot check: button | Not drawn | "Pick 3 other players" | Step 5's button (the step file). |
| Model team row | Real totals | 0 for each team | The hand-made GW2 files score 0 on the fake results. |

### Changes to accept
| Change | Why |
|---|---|
| Biggest misses shows 5 rows, not the picture's 4. | Step 4's rule; the same numbers as the old card. |
| A tap on the open row closes it. | The step file says only "opens its row". Closing lets the reader see the list. |
| "No data" parts of the ring are `FAINT`. | The bar gives "no data" when a rule has no number. It is not a pass or a fail. |
| Too high or too low shows a live block next to the back-test dots. | The old card showed the live calibration too; same numbers. |
| The spot check has no "Last check" line. | Decision 6: nothing stored. |
| Why we missed's value line uses short words ("clean sheets", "goals conceded"). | The picture's form; step 4.1's long labels stay in the open chart. |
| The old notes in `app/streamlit_app.py` stay; a new paragraph says the cards are gone. | They say what each step built. |

### The tests
Hand-made data only: step 4's fake world, step 5's fake saved data, hand-made bars, live numbers and model team files. No real team ID, no call to FPL.
- **Same numbers** (`tests/app/test_app_record_lean.py`): the scoreboard and key numbers (live, and the back-test for every season), calibration and bias, reasons, luck, misses, the comparison, this gameweek so far, the price card, the spot check and the model team.
  Commit 1 checked the old cards and the new rows with the same tables. After the old code went, the tests check the new rows against the same numbers.
- **Status words:** a test per row and per word (Better, Worse, Same; On target, Off; Watch, Fine; Watch, As expected; Info; Ahead, Behind, Level).
- **The ring:** each part follows the bar's result; a gameweek with no file is a fail; the provisional part uses the bar's rules on step 4.5's numbers, at 55%; no bar or a broken bar; the centre and the newest gameweek.
- **R4:** How far off's back-test line, Floor to ceiling's back-test line, Too high or too low's label, the line under the Advanced metrics row, and the top line of Back-test by season.
- **The page:** Record opens on the test and How far off; the open row survives a rerun; one row opens at a time; the back-test says loading first; the model team's row equals step 6a.1's score on hand-made files; the points card is gone from Plan;
  the spot check writes no file; Back-test by season opens every season; the Advanced index shows the RECORD card with two screens.
- **Changed tests:** nine test files read the new rows in place of the old cards (`test_app_record.py`, `test_app_look.py`, `test_app_live.py`, `test_app_prices.py`, `test_app_spot.py`, `test_app_model_team.py`, `test_app_page.py`, `test_app_nav.py`, `test_app_plan.py`), and five read "How far off" in place of "Scoreboard" (`test_app_advice.py`, `test_app_player.py`, `test_app_team.py`, `test_app_projected.py`, `test_app_sections.py`).
  `test_app_sections.py` also moves Plan's spy from the model team's files to Plan's own HTML (`plan_render`): Record's Model team row now reads those files too.
- **In Chromium at 390 px, 2×:** Record with each of the six drawn rows open, Spot check with 4 ticks, Back-test by season. Every page is 390 px wide.
- `python -m src.fpl.record.check`: unchanged (this step changes no table).

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| The back-test loads for about 3 minutes after a restart | Its rows say "loading"; the ring and the live lines show first. | Wait. The screen updates by itself. |
| A number differs from the old tab | The same-numbers tests fail before the merge. | Do not merge. Fix the row. |
| FPL changes points after it locks a gameweek | The ring's part changes at the next run of the record. | Nothing: the record follows FPL's newest numbers. |
| The live gameweek's numbers do not load | No provisional part: the gameweek shows "not yet". | Step 4.5's card says why. |
| A screen fails | The tab bar still shows (step 11.1b). | Report the error to the chat. |

## Step 11.1d: Week lean and The call: 10 runs (5 Dec 2026)

**Result:** Week answers "what do I do this week?": the call as a ring, one card per move, three status rows and your team; the detail moves to Advanced › The call: 10 runs.

The step file is `docs/steps/step-11.1d-week-lean.md`. The rules come from `docs/design.md`: "Screen: Week (lean)", "Advanced: The call: 10 runs", lean decisions 2 and 7, Forecast decisions 3, 6 and 10.
Dashboard only (`app/`): not on the hourly jobs' path. Risks: R18, R4, R7. Closes nothing.
Step 11d's deadline card, call, runs, swaps, captain tiles, flag strip, lineup and "After this week" are gone from Week. Every number they showed is on Week lean or on The call: 10 runs, from the same functions.

| Design | Built |
|---|---|
| ![Picture 01: Week, your team for the next gameweek](design/lean-electric/01-week.png) | ![Week at 390 px: the pill, the ring, two BUY cards, three rows, your team for GW13](img/step-11.1d-01-week-390.png) |
| ![Picture 02: Week, the last gameweek's result](design/lean-electric/02-week-gw13-result.png) | ![Week, your team: GW12 result](img/step-11.1d-02-week-gw12-result-390.png) |
| ![Picture 03: Week, the season so far](design/lean-electric/03-week-season.png) | ![Week, your team: Season, with R4's line](img/step-11.1d-03-week-season-390.png) |
| ![Picture 14: Advanced, The call: 10 runs](design/lean-electric/14-advanced-the-call-10-runs.png) | ![The call: 10 runs at 390 px: 7 of 10, WHY IT PASSED, the split, the captain](img/step-11.1d-14-advanced-the-call-10-runs-390.png) |
| (no picture) a hold week | ![Week on a hold: the ring in Faint, Transfers "Hold", no move card](img/step-11.1d-hold-390.png) |
| (no picture) a hold on The call: 10 runs | ![The call: 10 runs on a hold: WHY IT HOLDS, Failed in bad](img/step-11.1d-hold-the-call-10-runs-390.png) |
| (no picture) a live gameweek, the pill open | ![Week during a live gameweek: "GW12 so far", the amber card open](img/step-11.1d-live-390.png) |
| (no picture) the pill open | ![Week with the pill open: step 11d's last week card](img/step-11.1d-pill-open-390.png) |

The images: Chromium at 390 px, 2×, with the app's fonts from Google Fonts (Barlow Condensed, Inter), 5 Dec 2026. The page is 390 px wide in every image (no sideways scroll).
Hand-made data only: step 6a's pitch world (`tests/app/fake_pitch.py`), GW12's results by hand, a hand-made "expected so far" and the fake team ID (`tests/team/fake_fpl.py`). No real team ID, no call to FPL.
A hold uses a hand-made settings file with a margin no plan passes. So the names and numbers differ from the pictures' (GW14 to GW19).

### Flow
```mermaid
flowchart TD
    A[Week opens] --> B{Team ID in the app's secrets?}
    B -- No --> C[Step 11d's two steps to add it, then the small print]
    B -- Yes --> D[Read your team from FPL: answers cut to the needed fields]
    D --> E[The pill: last week's points against the forecast<br/>a tap opens step 11d's card]
    D --> F[The advice: steps 6a to 6b.1, made once per squad and kept]
    F --> G[The call: a ring of N of 10 and the gain<br/>lime when it passes, Faint on a hold]
    F --> H[A card per move, or one chip card]
    F --> I[WHAT'S BEHIND IT: Transfers, Captain, Flags<br/>lean decision 7's words]
    F --> J[YOUR TEAM: one of three views]
    J --> K{The view?}
    K -- GW13 --> L[Expected, floor to ceiling]
    K -- GW12 result or so far --> M[Scored against expected<br/>step 4.5.1's projection]
    K -- Season --> N[Scored against expected so far<br/>R4's line]
    J --> O[Advanced metrics row, then R18's two lines]
    O --> P[The call: 10 runs]
    P --> Q[The 10 runs as bars and one sentence]
    P --> R[WHY IT PASSED or WHY IT HOLDS:<br/>a row per rule of config/optimizer.json, R18's two lines]
    P --> S[Where the gain comes from:<br/>each swap, then the armband and the rest]
    P --> T[Captain: ten tiles and a word]
    O --> U[Three fold-outs, closed, then the small print]
```

### The parts, in order
| Part | What it shows | Where it comes from |
|---|---|---|
| The pill | "GW12 · 38 pts · 8 above the forecast ›"; live: "GW12 so far · …". A tap opens step 11d's card under it. The points in good when above, bad when below | Step 11d's `team_result` (step 4.5's points, step 4.5.1's forecast for the same players) |
| The call (main card) | A ring (SVG image) filled to N of 10, the gain in its centre, "pts · 6 GWs"; "THE CALL", step 11d's line, "7 of 10 runs come out ahead". On a hold: "Below the margin, so hold." | Step 11d's `decision` and `headline`; step 11a's runs |
| Move cards | One card per move: BUY, the gain, initials, the name, "DEF · v CHE", his points over the horizon, "for Back B 17.4". A chip that plays: one card with its line. A Wildcard or Free Hit: its move line in one card | Step 11d's `swaps`; step 6b.1's chip line |
| WHAT'S BEHIND IT | Transfers (Good, Hold), Captain (Clear, Coin flip, Check), Flags (Check, Covered, None) | Lean decision 7 (`WORDS` in `app/week_lean.py`) |
| YOUR TEAM | "4-4-2 · after the moves", the three views as a segment control (GW13 · GW12 result · Season), the key, 11 rows of 44 px, one line per view | Step 11d's `forecast_view`, `result_view`, `season_view` |
| Advanced metrics row | "the call: 10 runs", then R18's two lines | Step 11.1b's row (`app/advanced.py`), step 11d's `r18_lines` |
| Fold-outs | Best single moves · Squad, bank and chips · How this was worked out (the move line, the runs, the bench in order, the chip line, the plan strip, the settings line) | Steps 6a, 1.8, 6b and 6b.1 (not drawn, keep) |
| Small print | "GW13 deadline: Sun 6 Dec, 18:10 UTC.", then step 11d's small print ("Call built in N s") | Step 11d's `deadline` and `small_print` |
| The call: 10 runs (Advanced) | What the runs are; "7 of 10" and the gain; the 10 runs low to high with their values, the average dashed; one sentence; WHY IT PASSED; WHERE THE +20 COMES FROM; CAPTAIN | The same plan as Week; `config/optimizer.json` |

### The rules
- **Every number keeps its source.** Week lean reads step 11d's functions in `app/week_view.py`; they did not change. The advice's numbers come from steps 6a to 6b.1 and do not change here.
- **One N.** The ring, "N of 10 runs come out ahead", the lime bars and the Ahead row give the margin's own count (Forecast decision 10, edge case E45).
- **The status words** follow lean decision 7. Transfers: "Good" when the call passes the margin, "Hold" (muted) when not. Captain: "Clear" at 7 or more of 10, "Coin flip" at 4 to 6, "Check" at 3 or fewer (E49). Flags: "Check" when a flagged player starts, "Covered" when each one is on the bench or sold, "None" when nobody is flagged.
- **WHY IT PASSED** reads every threshold from `config/optimizer.json`: the share and the gain, with a hit the hit's margin, and the chip's margin. A rule that does not apply says "Not used". A hold says "WHY IT HOLDS".
- **The split adds up to the gain.** Each swap's gain is step 11d's number. "The armband, and the rest" is the gain minus the swaps, never a guess. A test checks the sum.
- **R18's two lines** show under the Advanced row on Week and under WHY IT PASSED on The call: 10 runs, in every case with a squad, also in a message card.
- **R4's line** ("Expected: back-test to GW11 (in-sample), saved forecasts after.") shows under the Season view.
- **Tap targets** are 44 px or more: the pill, the segments, each team row and each name link. Nothing scrolls sideways at 390 px.
- **One glow per screen**, on the main card. Nothing moves (no animation). Colours are names from `app/style.py` only. The ring is an SVG image.
- **The advice is made once per squad** and kept: Week and The call: 10 runs read the same plan.

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Week's numbers (`app/week_lean.py`) | Turns step 11d's numbers into the pill, the ring, the cards, the status rows and words, the team's lines and the call screen's runs, rows, split and captain. No Streamlit here. | One place for the rules; tests read it without a page. |
| Week's HTML (`app/week_lean_render.py`) | Draws the pill, the ring, the cards, the rows, the team rows, the runs, the margin rows, the split and the tiles. | The look follows the pictures; the numbers stay in one place. |
| The page (`app/streamlit_app.py`, `app/advanced.py`) | Week shows the lean screen; Advanced marks "The call: 10 runs" as built and shows it from both places. The no-chip line moves into the fold-out. | Lean decision 2; picture 14. |
| CSS (`app/style.py`) | `WEEK_LEAN_CSS` for the lean parts; step 11d's old rules are deleted. The selected segment keeps its fill under the pointer. | Names only; no colour value outside `app/style.py`. |
| Same-numbers tests | Commit 1 gave step 11d's cards and the lean parts the same hand-made tables and checked the same numbers. Then the old cards went; the tests now tie each number to `app/week_view.py`. | No number may be lost when the old cards go. |
| Old content out | Deletes step 11d's cards from `app/week_render.py` and `app/week_view.py`, their CSS and their tests. Keeps last week's card, R18's lines, the messages and the fold-outs. | The build for Week is complete. |

### Differences from the pictures
The rule wins for data and words; the picture wins for look and spacing (`docs/design.md`, "Pictures, 1:1").
| Difference | Picture | Built | Why |
|---|---|---|---|
| The numbers and names | GW14 to GW19, real names | GW13 to GW18 of the hand-made world | Hand-made data and the fake team ID only (the step file). |
| The call's line | "2 moves. Captain Haaland." | "Make 2 transfers. Captain Star Mid." | The design says "step 11d's line": its words, unchanged. |
| YOUR TEAM's label | "after the moves" | "4-4-2 · after the moves"; on a hold "4-4-2" | Step 11d's lineup named the formation. "after the moves" only when there are moves. |
| Team rows | About 38 px | 44 px | Every tap target is 44 px or more: each name opens the Player page. |
| The pill and the segments | 40 px and 38 px; the selected segment a rounded pill inside the bar | 44 px; the selected segment fills its cell | The 44 px rule; Streamlit's segment control. |
| Names | Plain | Underlined links | Step 11c's link look: a name opens the Player page. |
| Status lines | Cut with "…" | Wrap to a second line | Every word stays readable at 390 px. |
| A 6+ diamond in the result view | A glow | No glow | One glow per screen, on the main card (step 11.1b). |
| The initials' circle | `#6A43D9` | `VIOLET_FILL` | Colours only by names from `app/style.py`: the nearest name. |
| Flags | "Covered" | "Check: Back C 75%, starts" | The hand-made squad starts a flagged player. |
| Lines under the views | One line | The same line. Step 11d's floor sentence, the season's bench line and the regular starters' line are not on Week | One answer per screen. Each row shows its own floor and ceiling; each player's gap is on Players and on his Player page. |
| Under R18's lines | Nothing | Three fold-outs, closed, and the small print | "Not drawn, keep" (lean decision 2). |
| "No chip this week." | Not drawn | In the fold-out "How this was worked out" | A chip that plays gets its own card; no chip needs no card. |
| Captain tiles | H and S | C and V | Both names start with S: step 11d's rule. |
| WHY IT PASSED | Three rows | Four: "Whole plan +27.1, 8 of 10 · It must pass too" (a hold: "These moves alone") | Step 6b's rule: this week's moves and the whole plan both pass the margin. |
| Running hot | One sentence | It adds "Regular starters sit +3 on average." | Step 11d's rule measures against the regular starters; the sentence names the yardstick. |
| A hold (no picture) | — | The ring in `FAINT`, "Below the margin, so hold.", no move card, Transfers "Hold"; WHY IT HOLDS with "Failed" in bad | Lean decision 7; the margin's own result. |
| A live gameweek (no picture) | — | "GW12 so far" on the pill and the segment; the pill opens the amber card; the result view draws only finished players | Step 4.5.1's rule. |
| The live card's key | — | No "FPL's average" in the key | FPL's average moves during a live gameweek, so no tick is drawn. The key named it anyway (step 11d); fixed. |

### Changes to accept
| Change | Why |
|---|---|
| The call's line keeps step 11d's words ("Make 2 transfers."), not the picture's "2 moves.". | The design asks for step 11d's line; one sentence for each case already has tests. |
| Team rows, the pill and the segments are 44 px, not 38 or 40 px. | The 44 px tap rule. |
| YOUR TEAM's label names the formation. | Step 11d showed it; it says which 11 the rows show. |
| "No chip this week." moved into the fold-out "How this was worked out". | Week shows a card only for a chip that plays. |
| Step 11d's floor sentence, the season's bench line and the regular starters' line are not on Week. | One answer per screen; the numbers stay on the rows, on Players and on the Player page. |
| The call screen adds a "Whole plan" row (a move) or a "These moves alone" row (a hold). | Step 6b's rule needs both to pass; the reader sees which one failed. |
| The running-hot sentence adds the regular starters' average. | It says what "hot" is measured against (step 11d's rule, `HOT`). |
| The live card's key leaves out "FPL's average" (step 11d's card, opened by the pill). | No tick is drawn during a live gameweek. |

### The tests
Hand-made squads and the fake team ID only. No real team ID, no call to FPL.
- **Same numbers** (`tests/app/test_app_week_lean.py`): the gain and N of 10 (ring, runs card), each swap's points and gain (cards, split), the captain's count (tiles), last week's points and forecast (pill, card), the 11 numbers in each of the three views.
  Commit 1 checked step 11d's old cards and the lean parts with the same tables. After the old cards went, the tests check the lean parts against `app/week_view.py`.
- **Status words:** a test per word: Good and Hold (a move, a saved transfer, a hold, no move fits the bank); Clear, Coin flip and Check at 0, 3, 4, 5, 6, 7 and 8 of 10 (E49); Check, Covered and None for flags.
- **The call: 10 runs:** the runs and their sentence; the margin rows from a hand-made `config/optimizer.json` (6 of 10 and +1.5; with a hit 9 of 10 and +3.0); a hit and a hold; the split adds up to the gain; the chip's runs and row; running hot at 10 points above the starters, not at 9.9.
- **R18 and R4:** R18's two lines on Week, on the call screen, in a message card and on a hold or no-move plan; R4's line on the Season view.
- **Double and blank gameweeks** (D19): "2 matches" under the name; "no match" and 0.0.
- **The page:** Week with the fake team (the parts in order, step 11d's cards gone, the team ID nowhere); each view; no team ID (two steps and the small print only); the call screen from the Advanced row and from the Advanced tab; the WEEK card on the Advanced index; the advice made once; the live pill.
- **Changed tests:** `test_app_week.py` checks step 11d's numbers on the lean parts; `test_app_advice.py` reads the chip card and the no-chip line; `test_app_nav.py` (three built screens), `test_app_page.py`, `test_app_sections.py` and `test_app_look.py` (the selected segment) follow the new page.
- **In Chromium at 390 px, 2×:** Week in its three views, with the pill open, on a hold and during a live gameweek; The call: 10 runs on a move and on a hold. Every page is 390 px wide.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| The advice takes about 13 s on a cold start | The pill and the header show first; the call says it is working out the call. | Wait. The page updates by itself. |
| A swap and the rest do not add up to the gain | A test fails before the merge. | Do not merge. Fix the split. |
| A number differs from step 11d's | The same-numbers tests fail before the merge. | Do not merge. Fix the part. |
| The settings file does not load | A message card with R18's two lines; the pill, your team and the fold-outs still show. | Fix `config/optimizer.json`. |
| Your real squad differs from FPL's app | The watch list's check "Week with your team" finds it. | Write the difference in the watch list; tell the chat. |
| A screen fails | The tab bar still shows (step 11.1b). | Report the error to the chat. |

## Step 11.1e: Player lean, with 20 matches, How the points build up and Minutes (5 Dec 2026)

**Result:** the Player page answers "is he worth it?": a player card, his next 6, and his points against the prediction; the detail moves to three Advanced screens.

The step file is `docs/steps/step-11.1e-player-lean.md`. The rules come from `docs/design.md`: "Screen: Player (lean)", "Advanced: 20 matches like this one", "Advanced: How the points build up", "Advanced: Minutes", lean decisions 4 and 7.
Dashboard only (`app/`): not on the hourly jobs' path. Risks: R4, R7. Closes nothing.
Step 11c's three tiles, His season, Week by week, 20 matches, build-up, minutes and "Top at his position" are gone from the page. Every number they showed is on Player lean or on its three Advanced screens, from the same functions.
"Top at his position" goes for good (lean decision 4): Players gives the same list.

| Design | Built |
|---|---|
| ![Picture 04: Player](design/lean-electric/04-player.png) | ![Player at 390 px: a forward with a haul of 17 in GW7, at the top of the chart](img/step-11.1e-04-player-390.png) |
| ![Picture 15: Advanced, 20 matches like this one](design/lean-electric/15-advanced-20-matches.png) | ![20 matches like this one at 390 px: 1, 12 and 7 tiles, floor, middle and ceiling, this season so far](img/step-11.1e-15-advanced-20-matches-390.png) |
| ![Picture 16: Advanced, How the points build up](design/lean-electric/16-advanced-build-up.png) | ![How the points build up at 390 px: the waterfall with the season figure per part, IN ONE LINE, FIXTURE AND FORM](img/step-11.1e-16-advanced-build-up-390.png) |
| ![Picture 17: Advanced, Minutes](design/lean-electric/17-advanced-minutes.png) | ![Minutes at 390 px: 90% chance of 60+ minutes, four buckets, this season's minutes](img/step-11.1e-17-advanced-minutes-390.png) |
| (no picture) a keeper with an FPL flag | ![Player at 390 px: a keeper with the 75% flag chip and a double gameweek in NEXT 6](img/step-11.1e-keeper-390.png) |
| (no picture) a player FPL hides | ![Player at 390 px: "Hidden by FPL", no forecast, his points against the prediction](img/step-11.1e-hidden-390.png) |
| ![Picture 13: the Advanced index](design/lean-electric/13-advanced.png) | ![The Advanced index at 390 px: the PLAYER card with three rows](img/step-11.1e-13-advanced-index-390.png) |

The images: Chromium at 390 px, 2×, with the app's fonts from Google Fonts (Barlow Condensed, Inter), 5 Dec 2026. The page is 390 px wide in every image (no sideways scroll).
Hand-made data only: step 5's fake world (`tests/app/fake_app.py`) with a range by hand, a hand-made season (GW1 to GW12; the forward scores 17 in GW7) and season points by part that add up to it. No real team ID, no call to FPL.
So the names and numbers differ from the pictures' (GW13 against GW14).

### Flow
```mermaid
flowchart TD
    A[A tap on a player, or ?section=players&player=ID] --> B{Does the newest player list know him?}
    B -- No --> C[No player with this link, and a way back]
    B -- Yes --> D[Search any player, and the chips: the players opened, at most 8, the newest first]
    D --> E{Does FPL hide him?}
    E -- Yes --> F[The card says Hidden by FPL with FPL's news; no forecast]
    E -- No --> G[The player card: expected next match, floor and ceiling]
    G --> H[NEXT 6: six heat cells and the sum]
    F --> I[POINTS VS PREDICTION: step 11a's expected so far<br/>with R4's line under it]
    H --> I
    I --> J[WHAT'S BEHIND IT: Minutes and Form<br/>lean decision 7's words]
    J --> K[Advanced metrics: 20 matches, build-up, minutes]
    K --> L[20 matches like this one: step 3d.1's dots and range<br/>this season's hauls]
    K --> M[How the points build up: step 5's parts of next match<br/>step 11.1a's season figure per part]
    K --> N[Minutes: step 3b's chances, step 3d's points per bucket<br/>this season's minutes]
    L --> D
    M --> D
    N --> D
```

### The parts, in order
| Part | What it shows | Where it comes from |
|---|---|---|
| Search and chips | "Search any player": up to 8 names from every position, hidden players last. The chips: the players opened this session, at most 8, the newest first; the selected one in `VIOLET_FILL`. A tap swaps the player in place | Step 2's player list (`players` in the projections) |
| Player card | Initials, the name, "FWD · Man City · £15.7m · owned by 76%", tags (IN THIS WEEK, the FPL flag, the price mark); expected next match large, "expected · GW13 v LIV"; the range bar with "floor" and "ceiling"; the confidence line when it is not high | Step 3d's projections made now; step 3d.1's floor (p10) and ceiling (p90); step 11c's `head` and `confidence_line` |
| NEXT 6 | Six heat cells (the heat of step 11e's list), the gameweek over each, "LIV H" under it; a double "×2" and both opponents; a blank "–" and "no match"; the sum at the right | Step 11c's `forecast_by_gameweek` |
| POINTS VS PREDICTION | One column per played gameweek on 0–15: the dot (predicted), the diamond (scored; good at 6+), the line between them (good up, bad down). Hauls over 15 sit at the top, a score under 0 at the bottom. The scored number and the gameweek under each column. "64 scored · 55.0 predicted", the gap large, "Beat the prediction in N of M weeks." Then R4's line | Step 11a's expected so far (`season_part`, `week_columns`) |
| WHAT'S BEHIND IT | Minutes ("90% chance of 60+ minutes in GW13": Nailed, Likely, Rotation risk, Out) and Form ("9 more points than predicted. Regulars average about +4.": Hot, Cold, Normal) | Step 3b's chances in the projections; step 11a's gap and the regular starters' average |
| Advanced metrics row | "Advanced metrics · 20 matches, build-up, minutes": each name opens its screen with the same player | Step 11.1b's row (`app/advanced.py`) |
| 20 matches like this one (Advanced) | 20 tiles (dashed: doesn't play; `FAINT`: plays, under 6; good: hauls, 6 or more) and the three counts; FLOOR, MIDDLE, CEILING with step 11c's sentence rule; THIS SEASON SO FAR, one tile per counted gameweek, "Hauled in N of M weeks", "= N in 20", "More often than …" | Step 11c's `matches_like_this` (step 3d.1's p_0 and p_6plus); step 11a's weeks |
| How the points build up (Advanced) | The waterfall of next match's parts on 0–8, the season figure per part at the right with ▲ or ▼; IN ONE LINE (two bars: playing, attack, defence, bonus); the biggest gap; one small line; FIXTURE AND FORM (step 5's tiles and the two-method sentence) | Step 3d's `pts_*` columns; step 11.1a's `season` (the sum per part ÷ the weeks counted); step 11c's `build_up` |
| Minutes (Advanced) | The chance of 60+ large, with the page's word; four rows (Full 90, 60 to 89, 1 to 59, Doesn't play): the chance as a bar, the points if so; "Chance × points, added up"; "Expected minutes: 70."; THIS SEASON, one bar per gameweek, the four counts, one sentence and one small line | Step 3b's chances and step 3d's points per bucket; step 3b's expected minutes; step 11.1a's minutes per gameweek |

### The rules
- **Every number keeps its source.** Player lean reads step 11c's functions in `app/player_view.py`; they did not change. The numbers come from steps 3b, 3d, 3d.1, 11a and 11.1a and do not change here.
- **Predicted** is step 11a's expected so far, week by week. R4's line under the chart says where it comes from: "Predicted: back-test for GW1–12 (in-sample), saved forecasts from GW13." It names a gameweek left out (F40) and a gameweek made again after the deadline.
- **The status words** follow lean decision 7. Minutes: "Nailed" at 80% or more of 60+ minutes, "Likely" at 60 to 79%, "Rotation risk" under 60%, "Out" when his chance to play at all is 0.
  Form: "Hot" when his gap is 10 or more points above the regular starters' average gap, "Cold" when 10 or more below, else "Normal" (one rule with Week's "running hot", `HOT`). "Info" when no rule applies.
- **20 matches:** the tiles are step 11c's outcome dots (hollow = round(20 × p_0); good = round(20 × p_6plus), cut so both fit). The sentence keeps step 11c's rule (`SAME` = 0.05 points): above, below or close to the middle outcome.
- **The build-up's season column** is step 11.1a's sum per part ÷ the weeks counted (weeks with a match). A part at 0 both ways is left out. `other` shows as its own row when it is not 0 (F47). Points lost are left out of "gained".
- **The waterfall adds up** to the expected points, to 2 decimals (a test). Each number sits right of its bar, or left of its start when the bar ends past 75% of the scale.
- **Double and blank gameweeks** (D18): a double shows "×2" in NEXT 6, one card per match on 20 matches and on Minutes, and the build-up adds both. A blank shows "no match" and no forecast cards.
- **Any player on the Advanced screens:** the same search and chips as the page; `&player=<id>` in the address. Without one, the newest chip opens.
- **Tap targets** are 44 px or more: the search, each chip, each name in the Advanced row. Only the chips' row scrolls sideways at 390 px.
- **One glow per screen**, on the main card. Colours are names from `app/style.py` only; the heat cells use step 11e's heat colours. Slanted lines are none: the chart is HTML.

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Player's numbers (`app/player_lean.py`) | Turns step 11c's numbers into the chips, the search, the card, NEXT 6, the chart's columns, the status rows and words, and the three Advanced screens. No Streamlit here. | One place for the rules; tests read it without a page. |
| Player's HTML (`app/player_lean_render.py`) | Draws the chips, the card, the heat cells, the chart, the rows, the tiles, the waterfall, the split bars and the minute bars. | The look follows the pictures; the numbers stay in one place. |
| Season points by part (`app/sources.py`) | Reads step 11.1a's table once in the background (`season_parts`): the table, the season sums and the minutes. | The build-up and Minutes need the season; the page shows first without it. |
| The page (`app/streamlit_app.py`, `app/advanced.py`) | Player shows the lean screen; the chips live in the session; Advanced marks the three PLAYER screens as built and opens them with the same player. | Lean decision 4; pictures 04 and 13 to 17. |
| CSS (`app/style.py`) | `PLAYER_LEAN_CSS` for the lean parts and `PLAYER_SEARCH_CSS` for the search box; step 11c's old rules are deleted. | Names only; no colour value outside `app/style.py`. |
| Same-numbers tests | Commit 1 gave step 11c's cards and the lean screens the same hand-made tables and checked the same numbers. Then the old cards went; the tests now tie each number to `app/player_view.py`. | No number may be lost when the old cards go. |
| Old content out | Deletes step 11c's cards from `app/player_render.py` and `app/player_view.py`, their CSS and their tests. Keeps the links, the unknown-player message, the factor tiles and the functions the lean screens and Players use. | The page stays one answer. |

### Differences from the pictures
The rule wins for data and words; the picture wins for look and spacing (`docs/design.md`, "Pictures, 1:1").
| Difference | Picture | Built | Why |
|---|---|---|---|
| The numbers and names | Haaland, GW14, real names | Striker, Keeper, Back of the hand-made world, GW13 | Hand-made data only (the step file). |
| The middle sentence on 20 matches | "above" at 0.3 or more over the middle | Step 11c's rule: 0.05 (`SAME`) | The step file: "The sentence rules of 20 matches stay step 11c's (`SAME`)". |
| The grey count's words | "scores 1 to 5" | "plays, under 6" | Step 11c's dots: grey is every match he plays without a haul, with 0 or less too. |
| The chips | 36 px tall | A 36 px pill inside a 44 px tap area | Every tap target is 44 px or more. |
| The Advanced row | Wraps with a text line's height | Wraps to two lines of 44 px | Each name in the row is a 44 px tap target. |
| The search on the Advanced screens | Only the chips | The search and the chips | The step file: "the same chips and search as the page", so any player opens there. |
| The card's confidence line and tags | None | The confidence line when not high; IN THIS WEEK, the flag, the price mark | Not drawn, keep: step 11c's tags and step 3d.1's label. |
| R4's line | None | Under the chart, small, with a violet edge | The step file: R4's line under POINTS VS PREDICTION, with a test. |
| A 6+ diamond | A glow | No glow | One glow per screen, on the main card (step 11.1b). |
| More than 19 played gameweeks | 13 columns | Every column; the numbers under every 5th gameweek and the last | 390 px fits 19 numbered columns. |
| Floor and ceiling close together | Two labels under the ends | One line "floor 1 · ceiling 2" under the bar | The two labels would overlap. |
| Double gameweek on 20 matches and Minutes | — | One card per match | Step 11c's rule: one set of dots per match (D18). |
| Defending | "Defensive actions" | "Defending" | Step 11.1a's name for the part, and the small line's word; "Defensive actions" did not fit the 96 px label. |
| FIXTURE AND FORM on the build-up | None | Step 5's two tiles and the two-method sentence | Step 11c's build-up card had them; no other screen shows them. |
| Expected minutes on Minutes | None | "Expected minutes: 70." under the card | Step 11c's minutes card showed it; the two-method sentence uses it. |
| The word on Minutes | None | The page's Minutes word under the chance | One rule, one word: the Advanced screen says what the page says. |
| The small line on the build-up | "Season: FPL's final points, GW1 to GW13." | It adds "per week with a match (12 weeks)" | The season figure is per week counted, not per match (the step file's "What can go wrong"). |

### Changes to accept
| Change | Why |
|---|---|
| The 20 matches sentence keeps step 11c's 0.05 points, not the design's 0.3. | The step file keeps step 11c's rule; one rule for one sentence. |
| The grey tiles say "plays, under 6", not "scores 1 to 5". | A match with 0 or fewer points is grey too; "1 to 5" would be wrong. |
| The Advanced row is two lines of 44 px when it wraps. | The 44 px tap rule (step 11.1b's row). |
| The search shows on the three Advanced screens too. | The step file's rule; the chips alone cannot open a new player. |
| The card keeps the confidence line and step 11c's tags. | Step 3d.1's label tells how sure the number is (design for being wrong). |
| The build-up keeps FIXTURE AND FORM; Minutes keeps the expected minutes. | Step 11c's cards showed them; no other screen does. |
| The part "Defensive actions" is called "Defending". | Step 11.1a's word; it fits the label at 390 px. |
| An Advanced player screen with no player in the address opens the newest chip. | The chips are the player list of this session; with none, the screen says to pick one. |

### The tests
Hand-made data only. No real team ID, no call to FPL.
- **Same numbers** (`tests/app/test_app_player_lean.py`): expected next match, floor and ceiling, next 6, scored and predicted so far and the gap, the 20 tiles' counts, the minutes chances and points per bucket, the build-up's parts and factors.
  Commit 1 checked step 11c's old cards and the lean screens with the same tables. After the old cards went, the tests check the lean screens against `app/player_view.py`.
- **Season figures:** the build-up's season column equals step 11.1a's sums ÷ weeks for a hand-made player; the waterfall adds up to the expected points; ▲ and ▼; a part at 0 both ways left out; points lost; `other` (F47); the build-up while the season loads.
- **Status words:** a test per word: Nailed, Likely, Rotation risk and Out (an FPL flag at 0%); Hot, Cold and Normal at 10 points from the starters' average, and Info.
- **Chips and search:** at most 8, the newest first; a tap swaps in place; the search finds every position, lists hidden players last and escapes names.
- **R4:** the line under POINTS VS PREDICTION, with a gameweek left out and a gameweek made again.
- **Edge cases:** a double and a blank gameweek (D18); an unknown player (F44); a hidden player; the flag chip; a haul over 15 and a score under 0; more than 19 gameweeks.
- **The page:** Player in the app (the parts in order, step 11c's cards gone); a search and a chip; the three Advanced screens from the row; the newest chip on an Advanced screen; the PLAYER card on the Advanced index with three rows; a failed read of season parts and of expected so far.
- **Changed tests:** `test_app_player.py` keeps step 11c's small rules and the app tests, on the lean page; `test_app_players.py` and `test_app_players_screen.py` read `player_view.py`; `test_app_nav.py` (six built screens) and `test_app_page.py` follow the new page.
- **In Chromium at 390 px, 2×:** Player for a forward with a haul over 15, a keeper with a flag, a hidden player; the three Advanced screens; the Advanced index. Every page is 390 px wide.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| Step 11a's tables load late after a restart | POINTS VS PREDICTION and Form say "loading" for up to a minute; the card and NEXT 6 show first. | Wait. The page updates by itself. |
| Step 11.1a's table loads late | The build-up says "The season figures are loading." under next match's parts; Minutes says "Loading the season's minutes." under its card. | Wait. The page updates by itself. |
| A season figure looks too high | It is per week counted, not per match; the small line says so. | Nothing: the rule. |
| A number differs from step 11c's | The same-numbers tests fail before the merge. | Do not merge. Fix the part. |
| The waterfall does not add up | A test fails before the merge. | Do not merge. Fix the parts. |
| FPL adds a scoring item | An "Other" row on the build-up; step 11.1a's check prints PROBLEM. | Add the item to step 11.1a's map. |
| A screen fails | The tab bar still shows (step 11.1b); a message names the part that failed. | Report the error to the chat. |

## Step 11.1f: Players lean, with Points per extra £m, Hot and cold and Price tonight (5 Dec 2026)

**Result:** Players answers "who is worth the money?": the value map, the position's 4 best values as cards, and a lighter list. Three Advanced screens give the value sum, form and tonight's prices.

The step file is `docs/steps/step-11.1f-players-lean.md`. The rules come from `docs/design.md`: "Screen: Players (lean)", "Advanced: Points per extra £m", "Advanced: Hot and cold", "Advanced: Price tonight", lean decisions 3, 5 and 10.
Dashboard only (`app/`): not on the hourly jobs' path. Risks: R16, R4, R13. Closes nothing.
Step 11e's "All" filter, the list's "so far" line, its 6 cells per player and its sentence are gone. Record's row "Price forecast" moved into Price tonight (lean decision 10). Every number they showed is on Players lean, on the Player page or on an Advanced screen, from the same functions.

| Design | Built |
|---|---|
| ![Picture 05: Players](design/lean-electric/05-players.png) | ![Players at 390 px: MID, the value map, four cards sorted by next 6, the list](img/step-11.1f-05-players-390.png) |
| ![Picture 18: Advanced, Points per extra £m](design/lean-electric/18-advanced-points-per-extra-m.png) | ![Points per extra £m at 390 px: BEST VALUE, PREMIUMS, HOW IT IS WORKED OUT](img/step-11.1f-18-advanced-points-per-extra-m-390.png) |
| ![Picture 19: Advanced, Hot and cold](design/lean-electric/19-advanced-hot-and-cold.png) | ![Hot and cold at 390 px with the fake team ID: your 15, buys and sells, the whole league](img/step-11.1f-19-advanced-hot-and-cold-390.png) |
| ![Picture 20: Advanced, Price tonight](design/lean-electric/20-advanced-price-tonight.png) | ![Price tonight at 390 px with the fake team ID: this week's moves, your squad, the whole league, FPL's score](img/step-11.1f-20-advanced-price-tonight-390.png) |
| (no picture) the sort "Pts per extra £m" | ![Players at 390 px sorted by points per extra £m: Spark muted, "less than £0.5m above Starter", ranked after the counted players](img/step-11.1f-players-value-sort-390.png) |
| (no picture) Hot and cold with no team ID | ![Hot and cold at 390 px with no team ID: the best values only and one line](img/step-11.1f-hot-and-cold-no-id-390.png) |
| ![Picture 13: the Advanced index](design/lean-electric/13-advanced.png) | ![The Advanced index at 390 px: the PLAYERS card with three rows](img/step-11.1f-13-advanced-index-390.png) |

The images: Chromium at 390 px, 2×, with the app's fonts from Google Fonts (Barlow Condensed, Inter), 5 Dec 2026. The page is 390 px wide in every image (no sideways scroll).
Hand-made data only. Players and Points per extra £m: 13 hand-made midfielders in step 5's fake world (`mid_world` in `tests/app/test_app_players_screen.py`). Hot and cold and Price tonight: the pitch world (`tests/app/fake_pitch.py`), hand-made price files and the fake team ID from `tests/team/fake_fpl.py`.
No real team ID, no call to FPL. So the names, the numbers and the dates differ from the pictures'. The pill reads the fake deadline file (GW1); the map reads the fake projections (GW14–38).

### Flow
```mermaid
flowchart TD
    A[Players tab] --> B[Filter GK · DEF · MID · FWD<br/>opens on MID, no All]
    B --> C[Value map: step 11e's map<br/>lime lines to decision 5's 4 best values]
    C --> D[Search any player, every position]
    D --> E[BEST VALUE: the 4 best values as cards<br/>in the sort's order, with its number]
    E --> F[Sort: Next 6, Pts per extra £m, To GW38, Owned, Price change]
    F --> G[The lighter list: one line per player<br/>20 rows, then Show 20 more; the switch for hidden players]
    E -- a tap --> P[The Player page]
    G -- a tap --> P
    G --> H[Advanced metrics: value per £m, hot and cold, price tonight]
    H --> I[Points per extra £m: the top 6 by decision 5<br/>the 3 premiums, one worked-out sum]
    H --> J{Hot and cold: a team ID?}
    J -- No --> K[The best values of the position, and one line]
    J -- Yes --> L[Your 15, this week's buys and sells, the best values]
    K --> M[WHOLE LEAGUE: 600+ minutes, 5 ahead, 5 behind<br/>Record's club sentence]
    L --> M
    H --> N{Price tonight: the newest price file older than 3 hours?}
    N -- Yes --> O[An amber note with its time, R16]
    N -- No --> Q[THIS WEEK'S MOVES, YOUR SQUAD, WHOLE LEAGUE TONIGHT]
    O --> Q
    Q --> R[HOW GOOD IS FPL'S FORECAST: step 1.9's score<br/>moved from Record]
```

### The parts, in order
| Part | What it shows | Where it comes from |
|---|---|---|
| Filter | GK · DEF · MID · FWD, 44 px; opens on MID. The position stays when you go to Points per extra £m and back | Lean decision 3 |
| Value map | Step 11e's map in the lean look: "points GW14–38", the ring for the replacement, lime lines to the 4 best values, dashed lines to the 2 highest totals, the line under it | `app/players_view.py` (step 11e); decision 5 for the lime lines |
| Search | "Search any player": every position, hidden players last | Step 11e's search |
| BEST VALUE | The position's 4 best values (decision 5), 2 by 2, in the sort's order: initials, a flag chip or "yours", name, "ARS · £5.5m", the sort's number and unit. Fewer than 4: one line says how many | `players_view.best_values` on step 5's table |
| Sort | "Sort: next 6": Next 6 (the default), Pts per extra £m, To GW38, Owned, Price change. It orders the cards and the list and names their number | Step 5's sorts; Next 6 = the sum of the 6 heat cells |
| The list | One line per player: name and tags (flag, yours, "▲ tonight", "▼ tonight", locked), club · price, the sort's number. 20 rows, then "Show 20 more". "Below floor" in bad; under £0.5m above the replacement: muted, last, with the reason. Step 5.1's switch; the forecast's gameweeks and the team news' time; the price file's hour | Step 5's projections table; step 1.9's marks |
| Advanced metrics row | "Advanced metrics · value per £m, hot and cold, price tonight": each name opens its screen | Step 11.1b's row (`app/advanced.py`) |
| Points per extra £m (Advanced) | The filter; BEST VALUE, the top 6 by decision 5 with a bar on one scale and "+30.0 points for +£1.0m"; PREMIUMS, the 3 highest-priced, `FAINT` bars, one sentence; HOW IT IS WORKED OUT for the first row; one small line that names the players left out | Step 3d's value, points to GW38 and replacement; step 3d's captain share for "with captain" |
| Hot and cold (Advanced) | The key; PLAYERS YOU'RE LOOKING AT (your 15, YOURS; this week's buys, BUY, and sells, SELL; the position's best values), the call's sentence; WHOLE LEAGUE, 600+ minutes, the 5 furthest ahead and behind, the club sentence; WHAT IT MEANS with R4's small line | Step 11a's expected so far and the starters' average gap; Week's advice; your team (team ID); Record's club rule |
| Price tonight (Advanced) | The line with the night's time in the reader's zone; R16's amber note; THIS WEEK'S MOVES with a sentence per buy; YOUR SQUAD (a change due in 3 nights) and the line of the rest; WHOLE LEAGUE TONIGHT (every rise, the 5 surest falls); HOW GOOD IS FPL'S FORECAST: two tiles, one sentence, the fold-out "Each night", one small line | FPL's newest hour file (`projected_percent_0/1/2`, locked, calibrating); `load.next_price_change`; step 1.9's score |

### The rules
- **Every number keeps its source.** The lean screens read step 5's table (`app/projections_view.py`), step 11e's map (`app/players_view.py`), step 11a's tables and step 1.9's score. None of these changed.
- **Decision 5:** a player counts in the value ranking only when his price is £0.5m or more above the replacement's. Prices are compared in tenths of £m, so £5.4m against £4.9m counts.
  Under the gap his number shows in `MUTED`, he ranks after every counted player, and the row says "less than £0.5m above Starter". The map's lime lines, the cards, the sort and Points per extra £m name the same players.
  Step 3d's number does not change: a test compares it with the value table.
- **Next 6** is the sum of his 6 heat cells (step 11e's numbers). A blank gameweek counts 0; a double counts both matches.
- **Hot and cold:** the gap is scored minus expected so far (step 11a). The dashed line is the regular starters' average gap. "Running hot" and "running cold" only at 10 points or more from it (lean decision 7, `HOT`).
  The whole league counts players with 600+ minutes. R4's small line says where expected so far comes from. A player with no row in step 11a's table says "no matches yet" and has no bar (F53).
- **Players you're looking at** needs this week's call (Week's advice, cached) and your team (team ID). With no team ID: the best values only, and "Add your team ID to see your players and this week's call."
- **Price tonight:** the figures are FPL's. The second line: "▲ tonight" at +100% or more tonight; "▲ Sun night" for the first later night at +100% or more; "▼" the same for −100%; "no change in 3 nights"; "locked"; "no forecast yet" (FPL is calibrating; "–" at the right).
  The gauge runs from −160% to +160%, dashed at ±100%. A file older than 3 hours gets an amber note with its time (R16). A file from before the last price change hides the rows and says so.
- **The score moved, unchanged.** HOW GOOD IS FPL'S FORECAST shows step 1.9's totals, its newest 7 nights and its table per likelihood, as Record's row did. A test gives both the same score and checks the same numbers.
- **Tap targets** are 44 px or more: the filter, the search, the sort, each card and row, each name in the Advanced row. Cards and rows are plain links to the Player page.
- **One glow per screen.** Colours are names from `app/style.py` only. The map is an SVG image under HTML dots (step 11e).

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Decision 5 (`app/players_view.py`) | `counted` compares prices in tenths; `best_values` gives the position's 4 best values. The map takes its lime lines from them. A replacement with no player is "the replacement" (F54). | One rule for the map, the cards, the sort and the Advanced list. |
| Players' numbers (`app/players_lean.py`) | Turns step 5's table, step 11a's tables, Week's advice, your team and FPL's price files into the cards, the list and the three Advanced screens. No Streamlit here. | One place for the rules; tests read it without a page. |
| Players' HTML (`app/players_lean_render.py`) | Draws the map, the cards, the list, the bars, the gauges and the tiles. | The look follows the pictures; the numbers stay in one place. |
| The page (`app/streamlit_app.py`, `app/advanced.py`) | Players shows the lean screen; the filter and the sort live in the session; Advanced marks the three PLAYERS screens as built. Each name in the Advanced row keeps its comma on its line. | Lean decision 3; pictures 05, 13 and 18 to 20. |
| CSS (`app/style.py`) | `PLAYERS_LEAN_CSS`, the plain sort (`SORT_CSS`, 44 px, 220 px wide) and the 44 px search. Step 11e's list rules are deleted. | Names only; no colour value outside `app/style.py`. |
| Same-numbers tests | Commit 1 gave step 11e's list, Record's price row and the lean screens the same hand-made tables and recorded the numbers. The tests keep the recorded numbers after the old code went. | No number may be lost when the old cards go. |
| Old content out | Deletes `app/players_render.py`, the "All" filter, the list's "so far" line, the 6 cells, the sentence, Record's "Price forecast" row and the tests that tested only them. | The screen stays one answer; no feature shows twice. |

### Differences from the pictures
The rule wins for data and words; the picture wins for look and spacing (`docs/design.md`, "Pictures, 1:1").
| Difference | Picture | Built | Why |
|---|---|---|---|
| The numbers, names and dates | GW14, real names, Schlager | GW1 pill, Engine, Starter, Club 1 Def; prices in August | Hand-made data only (the step file). |
| The filter | A pill inside a track | Streamlit's segmented control: lines between the options, the picked one filled | The app's position control since step 11e; 44 px. |
| The search | Not drawn | "Search any player" between the map and BEST VALUE | Not drawn, keep (step 11e). |
| The sort | "Sort: next 6 ▾" as text | A plain box 220 px wide with a chevron | Streamlit's select box with the box's lines hidden; the width fits "Sort: pts per extra £m". |
| The list | Not drawn | The lighter list, "Show 20 more", the switch and the price file's hour | Not drawn, keep (lean decision 3). |
| The source lines | Not drawn | "Forecast for GW14 to GW38 · team news saved Fri 4 Dec, 03:10 GMT." and "FPL's price forecast, 11:00 BST." under the list | Not drawn, keep: step 11e's and step 1.9's lines say how old the numbers are, in the reader's zone (step 11b). |
| The map's dots | Many background dots | 12 dots | The hand-made world has 13 midfielders. |
| The ring's name | Under the ring | Right of the ring when it sits in the plot's lowest quarter | Under the ring, the name covered the price axis (change 8). |
| The Advanced row | Wraps with a text line's height | Two lines of 44 px | Each name is a 44 px tap target (steps 11.1b and 11.1e). |
| The card chips | A "75%" flag chip on one card | No chip in the image | No best value in the hand-made world has a flag; a test checks the chip. |
| Points per extra £m, tags | "back 13 Dec", "75%", "yours" | No tag in the image | The same: the hand-made midfielders have none; tests check the tags. |
| PREMIUMS | Three players who are not best values | Star, Second and Fifth, also in BEST VALUE | The hand-made world has 6 counted midfielders. |
| HOW IT IS WORKED OUT | Groß, the 4th row | Engine, the first row | A fixed rule: the first row is the answer (change 3). |
| "with captain" | None | "· with captain: 33.3" on Star's row | Step 3d's captain share, as on step 11e's list (change 7). |
| The small line on Points per extra £m | "Best value: the app's list, 4 Dec." | "made with the newest data", and the players left out by decision 5 | The projections are made now (step 5); decision 5 says who is not ranked. |
| Hot and cold, the list | 10 players | 19 players: your 15, the buys and sells, the best values | Your 15 all show (change 1). |
| The call's sentence | "sells Evanilson, the hottest of these (+32)" | Every buy and sell with its gap; "running hot" or "running cold" only by lean decision 7's rule | One rule, one word. |
| The club sentence | "Whole defences move together: Brighton's is running hot" | "Clubs that move together: FUL's attack hot, LIV cold." | Record's own rule and words (change 2). |
| The average | +6 | +4 | The hand-made world's starters. |
| The night's time | "01:00 Oslo time" | "00:00 BST" | The reader's zone (step 11b); the images use London. |
| THIS WEEK'S MOVES | One sentence, for one buy | One sentence per buy | The rule gives each buy its sentence. |
| YOUR SQUAD | Rises only | Rises and falls (▼ tonight in bad) | The rule: any change due in 3 nights. |
| HOW GOOD IS FPL'S FORECAST | A sentence about the first night | "3 nights scored, Sun 9 Aug to Tue 11 Aug. FPL tipped 8 changes; 5 changes happened." and the fold-out "Each night" | Step 1.9's score in a fixed sentence; the nights are in the fold-out (change 4). |

### Changes to accept
| Change | Why |
|---|---|
| 1. Hot and cold lists all of your 15 (YOURS), with the buys, the sells and the best values. | The design says "your players". To leave some out needs a rule that nobody decided. |
| 2. The club sentence is Record's own ("Clubs that move together: FUL's attack hot, LIV cold."). | Lean decision 7: one rule, one sentence. Record's rule names a club's attack or defence. |
| 3. HOW IT IS WORKED OUT shows the first row of BEST VALUE. | A fixed rule. The picture's 4th row has no rule. |
| 4. HOW GOOD IS FPL'S FORECAST keeps Record's fold-out "Each night": the newest 7 nights and the table per likelihood. | Lean decision 10 moves the score; no number may be lost. |
| 5. A player with no row in step 11a's table says "no matches yet", has no bar and sorts last (F53). | A buy or a new signing can have no matches yet; a gap of 0 would be wrong. |
| 6. A replacement that names no player is "the replacement" in every sentence (F54). | A sentence must never read "above –". His points and price still count. |
| 7. A midfielder or forward who may captain adds "· with captain: 33.3" on Points per extra £m. | Step 3d's captain share, as step 11e's list showed it. |
| 8. The map's ring puts its name right of it in the plot's lowest quarter. | Under the ring, the name covered the price axis at 390 px. |

### The tests
Hand-made data only. No real team ID, no call to FPL.
- **Same numbers** (`tests/app/test_app_players_lean.py`, 59 tests): the value, points to GW38, the heat cells, owned, the price marks, so far and vs model, and the price score.
  Commit 1 gave step 11e's list, Record's price row and the lean screens the same tables and recorded the numbers. After the old code went, the tests check the lean screens against the recorded numbers.
- **Decision 5:** players £0.1m, £0.4m, £0.5m and £0.8m above the replacement, and £5.4m against £4.9m. The map's lime lines, the cards, the sort and Points per extra £m name the same players. Step 3d's number equals the value table's.
- **Hot and cold:** the gap, the average line, the club sentence by lean decision 7's rule, the tags with and without the fake team ID, R4's small line, a player with no row (F53).
- **Price tonight:** every second-line case (tonight, a later night, a fall, no change, locked, no forecast yet), the amber note for an old file, a file from before the last change, the score on Price tonight and not on Record.
- **The page:** the filter opens on MID with no "All"; the search finds a player in each position; a card and a row open the Player page; the sort and the position stay; the three screens with and without the fake team ID; the PLAYERS card on the Advanced index with three rows; the sort and the search are 44 px.
- **Changed tests:** `test_app_players_screen.py` keeps the value map's tests and reads the lean list; `test_app_page.py`, `test_app_prices.py`, `test_app_record_lean.py`, `test_app_nav.py` and five more follow the new page.
- **In Chromium at 390 px, 2×:** Players sorted by next 6 and by points per extra £m; the three Advanced screens; Hot and cold with no team ID; the Advanced index. Every page is 390 px wide.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| A position has fewer than 4 counted players | Fewer cards, and one line says how many. | Nothing: the rule. |
| A cheap player has a huge value | He is muted, last, with "less than £0.5m above". | Nothing: decision 5. |
| The price file is old | An amber note with its time on Price tonight; the figures stay FPL's last ones. | Check the collector's runs (Actions › Collect FPL data). |
| Step 11a's tables load late after a restart | Hot and cold says "Expected so far is loading" for up to a minute. | Wait. The screen fills in by itself. |
| The advice is not ready | "This week's call is being worked out: its buys and sells come next." Your players show first. | Wait. |
| A number differs from step 11e's or Record's | The same-numbers tests fail before the merge. | Do not merge. Fix the part. |
| A screen fails | The tab bar still shows (step 11.1b); a message names the part that failed. | Report the error to the chat. |

## Step 11.1g: Plan lean, with Squad lanes (5 Dec 2026)

**Result:** Plan answers "where is this going?": a ring with the plan's gain and one row per gameweek. The squad lanes move to Advanced › Squad lanes as bars, one per player's stay.

The step file is `docs/steps/step-11.1g-plan-lean.md`. The rules come from `docs/design.md`: "Screen: Plan (lean)", "Advanced: Squad lanes", lean decision 10, Forecast decisions 1 (the switch), 2 (no pitch) and 10 (the runs).
Dashboard only (`app/`): not on the hourly jobs' path. Risks: R18, R19. Closes nothing.
Step 11f's summary card, its lanes grid of codes and its rows under the lanes are gone. Every number they showed is on Plan's ring and rows or on Squad lanes, from step 11f's own functions (`app/plan_view.py`).
With this step all ten Advanced screens are built and the lean build is done. `docs/design.md`'s appendix is gone: its words still in use are under "Words kept from Version 1".

| Design | Built |
|---|---|
| ![Picture 06: Plan](design/lean-electric/06-plan.png) | ![Plan at 390 px with the fake team ID: the switch, the ring +27.1, one row per gameweek GW13 to GW18 with TC and BB pills, R18's two lines, the small print](img/step-11.1g-06-plan-390.png) |
| ![Picture 21: Advanced, Squad lanes](design/lean-electric/21-advanced-squad-lanes.png) | ![Squad lanes at 390 px with the fake team ID: four tiles, the runs fold-out, one bar per player, GW13 fixed, the free moves, the key and the lines](img/step-11.1g-21-advanced-squad-lanes-390.png) |
| ![Picture 22: Squad lanes, swiped](design/lean-electric/22-advanced-squad-lanes-swiped.png) | ![Squad lanes at 390 px, swiped to the end: GW16 to GW18 in view, the left column and the names still in place](img/step-11.1g-22-advanced-squad-lanes-swiped-390.png) |
| (no picture) the model team's real GW14 file on Plan | ![Plan at 390 px with the model team's GW14 file: "Played in GW14.", +7.5, 6 of 10 below the margin, TC, FH and BB pills](img/step-11.1g-model-plan-390.png) |
| (no picture) the model team's real GW14 file on Squad lanes | ![Squad lanes at 390 px with the model team's GW14 file: a first squad, no left column, the chip lines under the key](img/step-11.1g-model-squad-lanes-390.png) |
| (no picture) a Free Hit this week on Plan | ![Plan at 390 px with a hand-made model team file that plays a Free Hit in GW14: four moves on the fixed row, the ring's line about the squad that returns](img/step-11.1g-free-hit-plan-390.png) |
| (no picture) a Free Hit that returns, on Squad lanes | ![Squad lanes at 390 px: the Free Hit players hold GW14 only, today's players get a second bar from GW15, the moves line names the Free Hit's moves](img/step-11.1g-free-hit-squad-lanes-390.png) |

The images: Chromium at 390 px, 2×, with the app's fonts from Google Fonts (Barlow Condensed, Inter), 5 Dec 2026. The page is 390 px wide in every image; only the weeks of Squad lanes scroll sideways, inside their card.
Your team: the pitch world (`tests/app/fake_pitch.py`) with the fake team ID from `tests/team/fake_fpl.py`. No real team ID, no call to FPL. So the names, the numbers and the dates differ from the pictures'.
The model team: its real file `data/model_team/model/gw14.json` (public data). The Free Hit: a hand-made model team file in step 5's fake world (made-up names, 10 runs).

**The swipe, checked in Chromium at 390 px:** the weeks' box is 290 px wide and holds 528 px of weeks (6 × 86 px and the padding).
A swipe of 60, 100 or 150 px snaps to 88, 88 and 174 px: a week's header always lands at the box's left edge. A trackpad swipe of 120 px snaps to 88 px.
Swiped to the end, the left column stays at 19 px from the page's edge, the names of the bars that started earlier stick at 8 px inside the box, and the page's own sideways scroll stays 0 (page width 390 px).

### Flow
```mermaid
flowchart TD
    A[Plan tab] --> B{Team ID set?}
    B -- Yes --> C[Switch opens on Your team:<br/>Week's advice, the same plan]
    B -- No --> D[Switch opens on Model team:<br/>its newest saved file]
    C --> E[Step 11f's squad shape:<br/>places, weeks, names, holders]
    D --> E
    E --> F[THE NEXT 6 WEEKS: the ring fills to N of 10,<br/>the gain, moves and hits, the status lines]
    F --> G[One row per gameweek: free transfers,<br/>moves as codes, captain, chip pill, hit]
    G --> H[Only GW14 is fixed; Advanced metrics · squad lanes;<br/>R18's two lines with your team; the small print]
    H -- a tap --> I[Advanced › Squad lanes]
    I --> J[The switch, four tiles,<br/>the whole plan's 10 runs as a fold-out]
    J --> K[The lanes card: the left column stays,<br/>the weeks swipe and snap, one bar per stay]
    K --> L[The free moves: one dot per free transfer]
    L --> M[The key, the left column's line, the hits sentence,<br/>the moves in full names, the chip lines, R18]
```

### The parts, in order
| Part | What it shows | Where it comes from |
|---|---|---|
| Switch | Your team · Model team, 44 px. No team ID: it opens on Model team. The choice stays when you open Squad lanes and come back | Forecast decision 1 (step 11f's switch) |
| THE NEXT 6 WEEKS | A ring (SVG image) that fills to N of 10, in good when the plan passes the margin, else Faint; the gain in its centre ("+27.1", "pts vs holding"); "6 moves." and "No hits." (or "1 hit, −4."); "8 of 10 runs come out ahead". Under it, step 11f's status lines | `plan_view.summary` on step 6b and 6b.1's plan; step 11a's runs |
| One row per gameweek | "GW14" large and "5 free" under it ("first squad" for a first squad); the moves as chips ("EVA → HAA"; in the fixed week the player who comes in is in Violet); a chip pill (WC, FH, BB, TC); "−4" in bad for a hit; "no moves"; the captain's code under a C badge. The fixed week is a box with a Violet edge | The plan's own weeks; step 11f's codes (E48) |
| The line and the row | "Only GW14 is fixed. The rest is redrawn after every update." ("… at the model team's next save."); "Advanced metrics · squad lanes"; R18's two lines with your team | Step 11f's line; step 11.1b's row; R18 |
| Small print | Your team: the chip line and the settings line. Model team: its move line, chip line, detail line and the rule line | Steps 6a.1 to 6b.1 ("Words kept from Version 1" in `docs/design.md`) |
| Squad lanes: the top | The frame's line names whose squad; the switch; four tiles ("+27.1 vs holding", moves, hits, "8/10 runs ahead"); "The whole plan's 10 runs" as a closed fold-out (step 11f's bars, or the ten tiles for a file saved before step 11a); the model team's when and missed lines | The same numbers as the ring |
| Squad lanes: the lanes card | One lane per squad place in GK, DEF, MID, FWD. One bar per player per stay: bright good with Ink text for this week's arrival ("Club 1 Def for Back B"); Lime dim with a good left edge for a planned arrival; Surface 2 for today's player; a bar that ends fades out. A Violet line under the bar in each week he is captain. "GW13 · fixed" in Violet fill, its column tinted | Step 11f's holders (`plan_view.holders`) |
| Squad lanes: the left column | "GW12 proj · pts": the projection saved before that deadline, ▲ or ▼, the points in a box (good edge at 6+, dashed on the bench). "–" for no projection or no points | Step 11f's played column; step 4.5.1's file and rule |
| Squad lanes: the swipe | 86 px a week; 3 weeks and a part show at 390 px; the columns snap; the right edge fades; "Swipe for GW16–18 ›". The left column and the group labels stay; the names stick to the box's left edge | Pictures 21 and 22 |
| Squad lanes: free moves | One dot per free transfer (filled: used; hollow: saved) and "2 of 5"; a hit "−4" in bad; a chip's pill; "moves free" for a Wildcard or Free Hit week; "–" for a first squad | The plan's own numbers |
| Squad lanes: under the card | The key; the left column's line ("Left: what the model projected … Only GW13 is fixed; …"); the hits sentence; the moves in full names; step 6b.1's chip lines; R18's two lines with your team | Step 11f's lines; step 6b.1's chip lines |

### The rules
- **Every number keeps its source.** The ring, the rows, the tiles, the bars, the free moves and the left column read step 11f's functions on step 6b and 6b.1's plan. None of these changed.
- **One bar per stay.** A stay is a run of weeks in which one player holds a place. It starts with today's player or with an arrival. A player who leaves and comes back gets a bar for each stay; his name is on each bar once.
- **The bar's kind:** an arrival in the fixed week is bright good; any later arrival, or a player who is not today's, is a planned bar; today's player is Surface 2. A bar that ends before the last week fades out.
- **A Free Hit this week** holds its squad for that week only (E47): the Free Hit player's bar is one week long, and today's player gets a second bar from the next week. A Wildcard's arrivals stay. A Free Hit planned later changes no lane (step 11f's rule): its pill shows it.
- **A long name in a one-week bar** is cut with "…". The full name is in the bar's label and in the moves line under the key. That line names a Wildcard's or Free Hit's moves too.
- **The left column's arrow** shows only once every match of his has finished (step 4.5.1's rule). In a live gameweek the head reads "proj · so far". No played results (a first squad, or none saved yet): no left column, and step 11f's line says why.
- **The swipe** is the only sideways scroll on Plan or Squad lanes, inside the card. Each week column is 86 px (the step file asks 64 px or more). From 700 px wide the hint and the fade go.
- **Codes stay unique on one screen** (E48): one code map for the rows, including a captain or a move that holds no place.
- **R18:** your team's two lines under Plan's Advanced row and under Squad lanes' key. **R4:** not on Plan or Squad lanes.
- **Colours** are names from `app/style.py` only. The ring is Week's SVG image. One glow per screen (the hero's).

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Plan's numbers (`app/plan_lean.py`) | Turns step 11f's squad shape into the ring, the rows, the tiles, the bars, the left column, the free moves, the key and the lines. No Streamlit, no HTML. | One place for the rules; tests read it without a page. |
| Plan's HTML (`app/plan_lean_render.py`) | Draws the ring, the rows, the tiles, the runs' fold-out, the lanes card and the lines under it, with words for screen readers. | The look follows the pictures; the numbers stay in one place. |
| Step 11f's numbers (`app/plan_view.py`) | Keeps the squad shape, the holders, the codes, the played column and the summary. Deletes the lanes' cells, the rows under them and the summary's words. | The new screens read the same functions. |
| The page (`app/streamlit_app.py`, `app/advanced.py`) | Plan shows the lean screen; Squad lanes is the tenth Advanced screen and draws its own frame; the switch stays in the session. | Pictures 06, 21 and 22; Forecast decision 1. |
| CSS (`app/style.py`) | `PLAN_LEAN_CSS`: the ring's words, the rows, the tiles, the bars, the sticky names, the snap, the fade, the free moves and the key. Step 11f's lanes rules are deleted. | Names only; no colour value outside `app/style.py`. |
| Same-numbers tests | Commit 1 gave step 11f's code and the lean screens the same hand-made plans (7 cases) and recorded the numbers. The tests keep the recorded numbers after the old code went. | No number may be lost when the old cards go. |
| Old content out | Deletes `app/plan_render.py`, step 11f's summary card, lanes grid, rows under the lanes and the tests that tested only them. | Plan stays one answer; no feature shows twice. |
| Docs | `docs/design.md`'s last appendix part moves to "Words kept from Version 1"; the status says the lean build is done. | The step file's "Done when". |

### Differences from the pictures
The rule wins for data and words; the picture wins for look and spacing (`docs/design.md`, "Pictures, 1:1").
| Difference | Picture | Built | Why |
|---|---|---|---|
| The numbers, names and dates | GW14, real names, +32.9 | GW13 fixed (your team), Keeper A, Club 1 Def; +27.1 | Hand-made data only (the step file). The model team's images use its real GW14 file. |
| The switch on Plan | None on picture 06 | Your team · Model team at the top | Not drawn, keep (Forecast decision 1; the step file). |
| Chip pills | No chip in the pictures | TC, BB (your team); TC, FH, BB (model team) before the moves | Step 6b.1's chips; the rows show the plan's own chip (R19). |
| Weeks with no move | Every week has a move | "no moves" in the row | A row must say what the plan does each week. |
| A first squad | None | "first squad" in place of "5 free"; "–" in the free moves | Step 11f's rule: a first squad has no free transfers. |
| The ring's status lines | None | Under the ring: a hold with its margin; a Free Hit or Wildcard this week; a first squad | Step 11f's summary lines, kept with the numbers they explain. |
| The model team's line | None | "Played in GW14." or "Plan for GW14, fixed at the deadline (…)." above the ring | Step 11f's line: when the plan was fixed. |
| R18 and the small print | None | R18's two lines under the Advanced row (your team), then the chip and settings lines | Not drawn, keep (the step file; R18). |
| The fixed row's fill | A dark violet value | `SURFACE` with the `VIOLET` edge | The picture's value is not a name in `app/style.py`. |
| The ring's colour | Lime | Lime when the plan passes, Faint (violet) when it holds | Week lean's rule (decision 10); the model team's GW14 file holds. |
| The runs fold-out | None on picture 21 | "The whole plan's 10 runs" under the tiles, closed | Not drawn, keep (the step file). |
| The captain line | A Violet fill line with a dark shadow | A `VIOLET` line with a 1 px `INK` outline | The look test allows one glow per screen; an outline gives the same edge. |
| The bright bar's fade | About 40 px | 24 px | Ink text on a fading lime bar loses contrast; a short fade keeps the name readable. |
| The "goes out" swatch | A fade on the card | A fade with a `LINE` edge | Without the edge the swatch is not seen on the card's colour. |
| A player bought back | Not drawn | His second stay is a planned bar | His return is a planned move (change 2). |
| The left column with no results | Always there | Gone (40 px head), with step 11f's line | The model team's first squad has no played gameweek. |
| A Free Hit week | Not drawn | One-week bright bars with "Stone for…", today's players back the next week; "moves free" | E47; the moves line names the moves (change 1). |
| "–" in the left column | None | "–" and no arrow for a place with no projection or no points | Step 4.5.1's rule. |
| The hint and the fade at 700 px or more | Not drawn | Hidden | Six weeks fit; nothing to swipe. |
| The lines under the key | The left column's line | Also the hits sentence, the moves in full names, the chip lines and R18 | Step 11f's lines and step 6b.1's chip lines moved here from under the old lanes. |

### Changes to accept
| Change | Why |
|---|---|
| 1. A Wildcard or Free Hit week names its moves in the line under the key ("GW14: Free Hit, 4 moves, no hit: Moss → Pike, …"). Step 11f gave the count only. | Its bars are one week wide and cut long names; the step file says the full name is in the moves line. |
| 2. A player bought back gets a second bar, a planned bar. Step 11f showed his return in the plain "today's player" look. | His return is a planned move: one rule for every arrival. |
| 3. The status lines (hold, Free Hit or Wildcard this week, first squad) sit under Plan's ring only; "the chip line under the lanes gives" reads "the chip line below gives". | Plan has no lanes now; the chip line is in Plan's small print. |
| 4. Step 6b.1's chip lines moved from under Plan's lanes to under Squad lanes' key. Plan's small print keeps the chip line and the settings line (your team) and the move, chip, detail and rule lines (model team). | Plan stays one answer; the detail goes to Advanced (lean decision 10). |
| 5. The left column shows the projection saved before the played gameweek's deadline. The arrow only once every match of his has finished; "–" for no projection or no points. | Step 4.5.1's file and rule: the same numbers as Week's pill. |
| 6. A first squad: "first squad" on its row and "–" in the free moves. A Wildcard or Free Hit week: "moves free", no dot used. | The plan's own numbers: a first squad has no free transfers; a squad chip uses none. |
| 7. A week with no move says "no moves" on its row. | An empty row reads as missing data. |
| 8. Each week column is 86 px: 3 whole weeks show at 390 px beside the 66 px left column. From 700 px the hint and the fade go. | Picture 21's size; the step file asks 64 px or more. |

### The tests
Hand-made plans and the fake team ID only. No real team ID, no call to FPL.
- **Same numbers** (`tests/app/test_app_plan_lean.py`, 33 test functions, 45 tests): seven plans (a move and a hit, a Free Hit this week, a Wildcard, chips later, bought then sold, bought back, a hold).
  Commit 1 gave step 11f's summary, lanes and rows and the lean screens the same plans and recorded the numbers: the gain, N of 10, the runs, moves, free transfers, hits, captain, chip, the holders per week, the sentences and the played cells.
  After the old code went, the tests check the lean screens against the recorded numbers, in the numbers and in the HTML.
- **The bars:** one bar per stay; a Free Hit player and the returning player get a bar each; a player bought back gets two bars and his name twice; a captain line in each week he is captain; a bar placed by its weeks; hidden players greyed; a move with no place named, not drawn.
- **The words:** the ring's headline, a hold's faint ring and margin, one move and one hit, a first squad, a plan longer than six weeks, E48's codes, a Free Hit's and a Wildcard's moves named under the key.
- **The left column:** the projection, the arrow only after the matches finished, the bench, "–"; the line says where the projection comes from (saved, rebuilt, none, failed).
- **The width:** 3 weeks at 390 px and each column 64 px or more (the arithmetic of the card's paddings).
- **R18 and R4:** R18's two lines under Plan's Advanced row and under Squad lanes' key (your team), not with the model team; no R4 label on Plan.
- **The page:** the Advanced index shows the PLAN card and all ten screens are built; Squad lanes with the model team's file (the switch carries back to Plan); Squad lanes with the fake team ID shows R18; no model team file gives step 6a.1's message.
- **Changed tests:** `test_app_plan.py` keeps step 11f's holders, codes, summary and page tests and checks that the old cards are gone; `test_app_model_team.py`, `test_app_sections.py`, `test_app_nav.py`, `test_app_page.py` and `test_app_record_lean.py` follow the new page.
- **In Chromium at 390 px, 2×:** the seven images above, and the swipe check (see above).

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| Sticky names break in a browser | The names scroll away with the bars; each bar still carries its name at its start. | Nothing urgent. The screenshot from Chromium is the check; tell the chat which browser. |
| A long name in a one-week bar | Cut with "…" on the bar. | Read the full name in the moves line under the key or the bar's label. |
| A Free Hit planned for a later week | Its pill shows on the row; the lanes keep its move as a normal stay (step 11f's rule). | Expected: the plan holds no squad for a later Free Hit. |
| A number differs from step 11f's | The same-numbers tests fail before the merge. | Do not merge. Fix the part. |
| The phone scrolls the page sideways | The page moves, not only the weeks. | Do not merge; a padding or the column width changed. |
| Your team's advice fails | A plain card with the message and R18's lines. The switch still opens the model team. | Tell the chat with the message. |
| A screen fails | The tab bar still shows (step 11.1b); a message names the part that failed. | Report the error to the chat. |

## Step 4.6: the record, automatic and fair (6 Dec 2026)

**Result:** the record now runs with no check by hand. The code works out the bar's captain total, each model team's bank shows next to its points, and last week's points equal FPL's.

The step file is `docs/steps/step-4.6-record-cleanup.md`. The decision is in `docs/design.md`, "The finished version" (6 Dec 2026).
Not on the hourly jobs' path: `src/fpl/record/`, `src/fpl/team/`, `config/bar.json` and `app/` only. Risks: R4, R5 (the bar), R21 (the banks), R7 (your team against the FPL app), R22 (changes to accept). Closes nothing.

| What | Image |
|---|---|
| Record's ring with the captain line (real data, 6 Dec 2026) | ![Record at 390 px: the ring, "GW13: ahead, 1.81 vs FPL's 2.18", then "Captain total: behind, 16 vs FPL's 20 after 1 of 6 weeks. The test: open."](img/step-4.6-record-ring-390.png) |
| The Model team row open (real data: no gameweek scored yet) | ![Record at 390 px, the Model team row open: GW14 so far, "No gameweek is scored yet", then "Bank after the newest file: Model team £0.0m (GW14) · FPL's numbers £12.6m (GW14) · No transfers £0.0m (GW14)."](img/step-4.6-record-model-team-open-390.png) |
| The Model team row open, with scored gameweeks (hand-made rows) | ![Record at 390 px, the Model team row open with hand-made rows: "Model team 110 · Bank £0.0m", "FPL's numbers 55 · Bank £12.6m", and a "Bank after" line under each gameweek](img/step-4.6-record-model-team-scored-390.png) |
| Week's Last week card with substitutions (the pitch world, the fake team ID) | ![Week at 390 px, the pill opened: "Last week · GW12", 40 points, "FPL's automatic substitutions: Mid E came on for Back B, Striker C came on for Striker A.", "Captain Striker A played 0 minutes: the vice-captain Mid A counted instead.", "Bench: 2 points, not counted."](img/step-4.6-week-last-week-subs-390.png) |

The images: Chromium at 390 px, 2×. Record: the repo's data, no team ID. Week: the pitch world (`tests/app/fake_pitch.py`) with the fake team ID from `tests/team/fake_fpl.py`, GW12 finished, Back B and the captain with 0 minutes. No real team ID, no call to FPL.
The scored Model team row: the hand-made rows of `tests/app/test_app_record_lean.py` (`score_rows`).

### Flow
```mermaid
flowchart TD
    A[config/bar.json:<br/>rules per gameweek + total_rules] --> B[Step 4.2's captain table:<br/>ours and FPL's captain, points x 2]
    M[A gameweek with results<br/>and no saved or rebuilt file] --> C[Ours 0; FPL's captain from<br/>FPL's ep_next on all players]
    B --> D[The captain total<br/>over GW13 to GW18]
    C --> D
    D --> E{Gameweeks left?}
    E -- Yes --> F[The total rule: open]
    E -- No --> G[The total rule: pass or fail<br/>a tie passes]
    F --> H[The verdict: PASS needs 4 passed weeks<br/>and every total rule; FAIL when it cannot pass]
    G --> H
    H --> I[Record: one line under the ring<br/>The step 4 check: INFO lines]
    J[Model team files] --> K[The bank after the newest file<br/>after a Free Hit: the bank that returns]
    K --> L[Record's Model team row and<br/>the step 4 check: one bank per team]
    N[FPL's picks answer] --> O[Step 1.8 keeps automatic_subs:<br/>player_out, player_in only]
    O --> P{Finished gameweek?}
    P -- No, live --> Q[Step 4.5's count, as before:<br/>no substitutions yet]
    P -- Yes --> R{FPL lists substitutions?}
    R -- Yes --> S[FPL's own pairs]
    R -- No, and a starter played 0 minutes --> T[FPL's rule on the saved results:<br/>bench order, keeper for keeper, formation]
    S --> U[Captain x2, else the vice x2<br/>Triple Captain x3; Bench Boost all 15]
    T --> U
    U --> V[Week's pill and Last week card;<br/>step 4.5.1's forecast follows the same 11]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| 1. The total rule as data (`config/bar.json`) | Adds `total_rules` with the captain total, exactly as the step file gives it. Adds `changed_on` and one line in `_about`. Removes `_total_rule_checked_by_hand`. | The rule is the one of 30 Nov 2026. Only the check by hand goes. |
| 2. The total rule in the code (`src/fpl/record/scoreboard.py`) | Checks `total_rules` (a known measure, the bar's gameweeks, unique names). Sums ours and FPL's captain points over the bar's gameweeks. A rule is open while gameweeks are left. The verdict needs the weeks and every total rule. | Step 4.2 tested only the per-gameweek rules. The verdict in early January must not wait for a person. |
| 3. A gameweek with no file (`src/fpl/record/rows.py`, `__init__.py`) | Our captain counts 0. FPL's captain: the player with the highest `ep_next` among all players with results that gameweek, his real points × 2. | The captain table has no row for a gameweek with no file. The step file counts ours as 0. |
| 4. The check's lines (`src/fpl/record/check.py`) | One INFO line per total rule and the rule's result in the verdict line. One INFO line per model team with its bank. | The step file's "How to check". |
| 5. Record's ring (`app/record_lean.py`, `app/record_render.py`, `app/record_view.py`) | One line under the ring: "Captain total: behind, 16 vs FPL's 20 after 1 of 6 weeks. The test: open." The headline names a fail on the captain total. | The step file: the ring's own words and colours, no new card. |
| 6. The banks (`src/fpl/record/model_team.py`) | The score gives each team's bank after its newest file (`bank_after`): the file's `bank`, after a Free Hit the bank that returns. Each scored row keeps its file's bank. | Risk R21: a lead from money left unspent says little about the projections. |
| 7. The banks on Record (`app/model_team_view.py`, `app/record_lean.py`, `app/record_render.py`) | The open Model team row: "110 · Bank £0.0m" in each team's tile, "Bank after: …" under each gameweek, and one bank line before the first scored gameweek. | The step file: the bank next to each team's total, and per gameweek. |
| 8. FPL's substitutions (`src/fpl/team/tables.py`, `read.py`) | Step 1.8 keeps `automatic_subs` from the last gameweek's picks answer: `player_out` and `player_in` only. The team ID and the gameweek of each row go at once. | The source of truth for FPL's own count. Nothing else is kept (the user's rule). |
| 9. Your final 11 (`src/fpl/record/model_team.py`: `final_team`) | For a finished gameweek: FPL's pairs, else FPL's rule (step 6a.1's `auto_subs`) when a starter played 0 minutes. Then the captain, the vice or no one counts twice (three times with Triple Captain). Bench Boost: all 15. | One rule for your team and the model team. Sphere 3 holds the score; sphere 1 (`src/fpl/live/`) is unchanged. |
| 10. Week's card (`app/week_view.py`, `app/week_render.py`, `app/streamlit_app.py`) | The pill and the Last week card use the final 11. The card names each substitution and its source, the vice-captain line and the Triple Captain words. The old "this page does not" note goes. | The step file: the number equals the FPL app's. |
| 11. Docs | This section, the status table, the watch list, edge cases E50 to E54, `docs/design.md`'s Record and Week notes, `CLAUDE.md`. | The project's rules. |

### The rules
- **Our captain and FPL's captain** keep step 4.2's meaning: the real points × 2 of the number 1 of each ranking (main's file, FPL's `ep_next`). Not the model team's captain.
- **The captain total** is the sum over the bar's gameweeks with results. "At least FPL's": a tie passes. While gameweeks are left, the rule is open.
- **The verdict:** PASS when 4 of the 6 gameweeks pass and every total rule passes. FAIL when too few weeks can still pass, or a total rule fails (or has no data) after GW18. Else OPEN.
- **A gameweek with no file** fails in the per-gameweek rules (step 3e) and counts our captain as 0.
- **The bank** is the newest file's own `bank` (after a Free Hit: `returns_to`'s bank). The page rounds to £0.1m. A file with no bank shows "Bank –".
- **FPL's pairs** count only when the starter is still in the 11 and the bench player is on the bench. So a picks answer that already shows the swap is not swapped back.
- **FPL's rule** (no pairs from FPL): each bench player who played, in bench order, replaces the first starter with 0 minutes he can replace. Keeper for keeper; the 11 keeps 1 GK, 3–5 DEF, 2–5 MID and 1–3 FWD.
- **Twice:** the captain if he is in the final 11 and played; else the vice, if he is in the final 11 and played; else no one. Triple Captain: three times, the same rule. Bench Boost: all 15, no substitution.
- **A live gameweek** keeps step 4.5's count and its note: FPL makes the substitutions only at the end.

### Changes to accept
| Change | Why |
|---|---|
| 1. The bank lines are in the step 4 check (`python -m src.fpl.record.check`), not in the step 3d check (`python -m src.fpl.model.points.check`). | The step 3d check is in `src/fpl/model/`, on the hourly jobs' path, and the step's paths exclude it. Sphere 2 cannot import sphere 3's score (`tests/test_spheres.py`). |
| 2. The bar can no longer PASS before GW18 is scored. | The captain total is open while gameweeks are left. Four passed weeks alone keep the bar open. A FAIL can still come early. |
| 3. FPL's captain in a gameweek with no file comes from FPL's `ep_next` on all players with results that gameweek. Too few FPL numbers (step 4's share): no data, and the total fails at the end. | The captain table has no row there. Ours is 0 by the step file; FPL's must be real, or the rule favours us. |
| 4. The bank shows in the open Model team row (tiles and gameweeks), not in the closed row's value line. | The value line is one line; at 390 px it is cut already ("Model team 110 · FPL's numbers 55 · No tra…"). |
| 5. Before the first scored gameweek, the open row shows one line: "Bank after the newest file: Model team £0.0m (GW14) · …". | On 6 Dec 2026 no gameweek is scored, so the tiles do not show. R21's bank must show now. |
| 6. FPL's pairs are made only where they fit (the starter in the 11, the bench player on the bench). | Not known: whether FPL's picks answer after the gameweek shows the 11 before or after the swap. This rule gives the same 11 in both cases. |
| 7. The vice counts twice only if he is in the final 11 and played. | In FPL the vice is always a starter, so the result is the same. The rule keeps a bench player from counting. |
| 8. The ring's line: "Captain total: ahead/behind/level, 16 vs FPL's 20 after 1 of 6 weeks. The test: open/passed/failed." | The ring's own words (lean decision 7) and colours: good, bad, `MUTED`. |
| 9. A new headline: "Failed on the captain total: N of 6 weeks passed." | When 4 weeks pass and the total fails, "Failed: 4 of 6 weeks passed." would not say why. |
| 10. The card's bench line in a finished gameweek: "Bench: N points, not counted." (no line at 0). The card names the source: "FPL's automatic substitutions: …" or "Automatic substitutions by FPL's rule (FPL listed none): …". | The substitutions are in the points now. The source line shows when our rule, not FPL's list, made the swap (risk R7). |
| 11. Triple Captain's words: "the vice-captain counted three times" when the vice was used; "the bonus is lost" when no one played. | FPL's help text (E39). |

### The tests
Hand-made tables and fake FPL answers only. No real team ID, no call to FPL. 42 new test functions.
- **The total rule** (`tests/record/test_record_scoreboard.py`, 13): the real bar file; an open bar (16 against 20); pass; fail on the total with every week passed; four weeks alone stay open; an early fail; a tie passes; a gameweek with no file (70 against 68 passes, 72 fails); no FPL captain gives no data and a fail; a bar without total rules; broken total rules; the check's lines; FPL's captain in a gameweek with no file.
- **The banks** (`tests/record/test_record_model_team.py`, 4; `tests/app/test_app_record_lean.py`, 5): the bank equals the newest file's; a file with no results yet; after a Free Hit, the bank that returns; one check line per team; the tiles and the gameweeks' lines; the bank before any scored gameweek; the ring's line on hand-made and real-shaped scoreboards.
- **Your final 11** (`tests/record/test_record_final_team.py`, 15 functions, 17 tests): no change when everyone played; FPL's list; the rule gives the same total with no list; FPL's list wins over the rule; a bench player with 0 minutes is skipped; the formation rule; keeper for keeper; two substitutions in bench order; the vice twice; no one twice; Triple Captain to the vice; Bench Boost; a swap already shown; the rows follow the 11; pairs FPL cannot mean.
- **Week** (`tests/app/test_app_week.py`, 3 functions, 5 tests): a finished GW12 with Back B and the captain at 0 minutes gives FPL's total, 40, once from FPL's `automatic_subs` and once from the rule; step 4.5's count gives 34; the forecast follows the same 11 (36.0 against 30.0); the words; the page shows 40, the substitutions and the vice line, and never the team ID.
- **Step 1.8** (`tests/team/`, 2, and the privacy test): `automatic_subs` keeps two columns, drops the team ID and the gameweek; the fetch keeps the last gameweek's pairs, also after a Free Hit; the privacy test checks the new table.
- **The whole suite:** `python -m pytest -q -n auto --dist loadfile`.
- **Real data** (`python -m src.fpl.record.check`, 6 Dec 2026): "Captain total, GW13 to GW18 (live, main): ours 16, FPL's 20 after 1 of 6 gameweeks. Rule "Captain total at least FPL's": OPEN."
  The verdict: "OPEN. 1 of 4 needed passes, 1 gameweeks scored, 5 left; Captain total at least FPL's: open." Banks: Model team £0.0m, No transfers £0.0m, FPL's numbers £12.6m (GW14). The exit code stays 1 from the known R6 line (DEF low range), as before.

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| FPL's picks answer has no `automatic_subs` for a finished gameweek | The card says "Automatic substitutions by FPL's rule (FPL listed none)". The total can differ from the FPL app's if FPL's rule differs from ours. | Compare with the FPL app (watch list). Tell the chat with the gameweek. |
| FPL's picks show the 11 after the swap | Nothing: a pair that already shows is not made again (a test). | None. |
| Your points differ from the FPL app after a finished gameweek | The pill and the card show a number the app does not. | Tell the chat with the gameweek and both numbers (R7). |
| A gameweek of the bar has no file and FPL's numbers are missing for it | The check's total line says "no data"; after GW18 the verdict is FAIL. | Expected by the rule. The chat decides. |
| A model team file with no `bank` | "Bank –" on the row; the check says "no bank in the file". | Tell the chat: the save job wrote a file without it. |
| `config/bar.json` gets a broken total rule | The check prints a PROBLEM line that names it; Record's ring shows no bar. | Fix the file in the chat. |

## Step 6a.2: a model team for each challenger (6 Dec 2026)

**Result:** each active challenger now gets its own model team. It trades on the challenger's own projections, and Record compares it with main's model team on points won.

The step file is `docs/steps/step-6a.2-model-team-per-variant.md`. The decision is in `docs/design.md`, "The finished version" (decision 3, 6 Dec 2026).
**On the hourly jobs' path:** the change touches the save job (`src/fpl/model/points/save.py`) and `src/fpl/optimizer/team.py`. The dry run is its main test. No workflow or collector change, so no real run by hand is due.
Risks: R2 (the sanity hold, per variant), R9 (a longer save, only in deadline windows), R21 (a challenger against main's model team), R22 (changes to accept). Closes nothing.

**Today nothing changes.** `config/variants.json` has one active variant, `main`. With only main active the save job writes the same files and the same lines as before, byte for byte (a test).
The first real challenger file comes when the first challenger goes live (watch list).

| What | Image |
|---|---|
| Record's Model team row, open, with a hand-made challenger (the hand-made files of `tests/app/test_app_record_lean.py`) | ![Record at 390 px, the Model team row open: "Model team 194 · Bank £0.0m", then "Challenger c1 98 · Bank £0.3m" with "Model team 97 in the same 1 gameweek · gap +1 · since GW4". Under By gameweek, GW4's line ends "Challenger c1 98" and "Bank after: Model team £0.0m · Challenger c1 £0.3m"; GW3's line has no challenger.](img/step-6a.2-record-model-team-challenger-390.png) |

The image: Chromium at 390 px, 2×, the Record row's own HTML and CSS. Hand-made files only: no real team ID, no call to FPL.

### Flow
```mermaid
flowchart TD
    A[The save job, in a deadline window] --> B[Projections for every active variant<br/>as before]
    B --> C[Main's three teams decide:<br/>model, hold, fpl, as before]
    C --> D{An active challenger?}
    D -- No --> E[Done: the same files<br/>and lines as before]
    D -- Yes --> F{Before its variant's<br/>start_gameweek?}
    F -- Yes --> G[One line: starts later]
    F -- No --> H{Its variant's refresh failed<br/>the sanity rule in this run?}
    H -- Yes --> I[One line: the saved decision stays]
    H -- No --> J{Its own files before<br/>this deadline?}
    J -- Yes --> K[State from its own newest file:<br/>a missed deadline adds a free transfer]
    J -- No --> L[State from main's model team's newest file<br/>before this deadline; after a Free Hit,<br/>the squad that returns]
    L --> M{Main has a file there?}
    M -- No --> N[A fresh £100m squad<br/>on the challenger's numbers]
    M -- Yes --> O[Main's squad, buy prices, bank,<br/>free transfers and chips left]
    K --> P[The same optimizer and settings,<br/>the run's model clock and inputs,<br/>the variant's own engine settings]
    N --> P
    O --> P
    P --> Q[data/model_team/model-variant/gwNN.json<br/>with variant and start_from]
    R[A challenger's folder whose variant<br/>is no longer an active challenger] --> S[One line: the team stopped;<br/>its files stay]
    Q --> T[The score: from its start,<br/>up to its newest file if it stopped]
    T --> U[Record's open Model team row: its points,<br/>main's model team in the same gameweeks, the gap, the bank]
    T --> V[The step 4 check: one INFO line per challenger]
    Q --> W[The step 3d check: a file per deadline<br/>since its variant's start, or missed]
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| 1. Names and folders (`src/fpl/optimizer/team.py`) | A challenger's team is `model-<variant>`, in `data/model_team/model-<variant>/`. It plays as the model team. Its page name is "Challenger <variant>". | Rule 2 of the step file. One name gives the folder, the file's `team` and the page's label. |
| 2. The start (`team.py`: `start_state`) | At its first deadline the team takes main's model team's state: main's newest file before this deadline. After a Free Hit, the squad that returns. No main file: a fresh £100m squad. | Rule 3: one start for both teams, so the gap comes from the models' decisions. |
| 3. Chips main used (`team.py`: `start_from`, `inherited_chips`) | The file's `start_from` keeps main's played chips. Every later file carries it, and the state adds them to the team's own. | A team's state reads chips from its own files. Without this, a challenger could play a chip main had used. |
| 4. The decision (`team.py`: `run_challengers`) | Each challenger's team decides after main's three, in the same run. Same optimizer, settings, model clock and inputs; its variant's engine settings. A failure is a PROBLEM line; the other teams go on. | Rule 4. One model run gives every variant the same player list, so main's squad is always there. |
| 5. The save job (`src/fpl/model/points/save.py`) | Plans each challenger's team: starts later, save, keep, refresh or frozen, by the projections' window rule. A refused refresh of its variant holds its team only. | Rules 4 to 6 and R2. With only main active, nothing of this runs. |
| 6. The end (`save.py`, `team.py`) | A challenger's folder whose variant is no longer an active challenger gets one line: "The team stopped; its files stay." No new file. | Rule 6: dropped or promoted, the team stops. Its files stay frozen. |
| 7. The step 3d check (`src/fpl/model/points/check.py`, `team.py`: `coverage`) | Each active challenger's team: a file per passed deadline since its variant's start, or "missed" (INFO). A stopped team: checked up to its newest file. | The step file's "Score and show". |
| 8. The score (`src/fpl/record/model_team.py`) | Scores each challenger's team as main's, from its start. A stopped team up to its newest file. `challengers()` gives one line per team: its points, main's model team's in the same gameweeks, the gap, the bank. | Rule 7: a challenger is compared with main's model team, not the FPL-numbers team (R21). |
| 9. The step 4 check (`src/fpl/record/check.py`) | One INFO line per challenger's team: bank, points since its start, main's model team in the same gameweeks, the gap. | The record without the page. |
| 10. Record (`app/model_team_view.py`, `app/record_lean.py`, `app/record_render.py`, `app/sources.py`) | The open Model team row: one line per challenger under main's teams; its points and bank in each gameweek's line. The cache key adds `config/variants.json`. | The step file: only Record's Model team row changes. |
| 11. The dry run (`tests/test_dry_run.py`) | Checks every active challenger's team like the model team: frozen files, its `variant`, its `start_from`. An opt-in run adds 1 to 3 hand-made challengers. | The dry run is the main test of the save. The real config has no challenger. |
| 12. Docs | This section, the step file, the status table, the watch list, edge cases E55 to E62, `docs/design.md`'s Record note, `CLAUDE.md`. | The project's rules. |

### The rules
- **Which variants:** every active variant with `"role": "challenger"` in `config/variants.json`. Main keeps its three teams and folders.
- **The start deadline:** the variant's `start_gameweek`, or `config/optimizer.json`'s `start_gameweek` if that is later. Before it: "starts later".
- **The start state:** main's model team's newest file before the start deadline, read as main reads it (`state_at`). Main's own decision at the same deadline does not count. So a refresh of the start deadline starts from the same state.
- **After the start:** the team's own files only, as main's (a missed deadline keeps the squad and adds a free transfer, 5 at most).
- **Chips:** main's chips played before the start stay used. The file's `start_from.chips_played` lists them.
- **Inputs:** one model run per save. Every variant gets the same players and rows; only the engine's settings differ. The team's draws use them.
- **The window:** the projections' rule: a first save up to 24 hours before the deadline, refreshes in the last 3 hours, frozen after it.
- **The sanity hold (R2):** a variant's refused refresh holds that variant's team only. Main's refused refresh holds main's three teams only.
- **The end:** a folder whose variant is not an active challenger stops. A promoted challenger stops too; main's three teams go on from their own state.
- **The score:** from the team's first file, to GW38, or to its newest file if it stopped. The gap compares only the gameweeks both teams have a score.

### The file
A challenger's file is main's model team's file, with three differences:
- `team`: `model-<variant>`; `variant`: the challenger's name.
- `start_from`: `{"team": "model", "gameweek": 13, "chips_played": [["wildcard", 13]]}`. The gameweek of main's file it started from (null for a fresh squad) and main's chips played before it. Every later file carries the same value.
- `start_gameweek`: the first deadline the team decided, as main's.

### Time
Measured on this machine (4 cores), the dry run on a copy of the real data (GW15's window):
| Config | Dry run | Each challenger's team |
|---|---|---|
| Today's (main only) | 35 s | – |
| Main + 1 hand-made challenger | 55 s | about 4 s per save run (a save and a refresh) |
| Main + 3 hand-made challengers | 99 s | about 4 s per save run each |

Each challenger adds about 20 s to the dry run: about 8 s for its team (two save runs) and about 13 s for its projections, which the save job made before this step too.
The real save job adds about 4 s per challenger's team per run in a window. The job's limit is 15 minutes.
With 3 challengers the dry run takes 99 s against its 120 s limit. A slower machine could pass it. When the third challenger goes live, check the dry run's time first (see "What can go wrong").
The opt-in run: `DRY_RUN_CHALLENGERS=3 python -m pytest -q -s tests/test_dry_run.py -k challengers` (1 to 3). It does not run in CI, and it does not change `config/variants.json`.

### Changes to accept
| Change | Why |
|---|---|
| 1. A challenger's file adds `start_from` (main's gameweek and chips played). Main's files do not change. | A team's state reads chips from its own files. A challenger that starts late needs main's chips to stay used (E55). |
| 2. The file's `team` is `model-<variant>`, not `model`. | The folder, the file and the page use one name. The code reads its kind (model) from the name. |
| 3. The start deadline is the later of the variant's `start_gameweek` and the optimizer's `start_gameweek`. | Main's teams start at the optimizer's `start_gameweek`. A challenger cannot start from a state main does not have yet. |
| 4. The step 3d check counts a challenger's team from its variant's `start_gameweek`; a missed start deadline is "missed" (INFO). Its file's `start_gameweek` is the first deadline it decided. | The check must show a missed start. The file keeps main's meaning of `start_gameweek`. |
| 5. A stopped team is scored up to its newest file only: no "missed" rows after it. A folder whose variant is not in `config/variants.json` counts as stopped. | Rule 6: its files stay, and the team does not play on. A missed row after the end would score a team that does not exist. |
| 6. Challenger lines show only in the open Model team row. The closed value line and the running chart stay main's three teams. | The value line is one line at 390 px (step 4.6, change 4). The step file: only the open row shows them. |
| 7. The step 4 check adds one INFO line per challenger's team. The step 3d check adds a note for a stopped team or a team with no file yet. | The record is readable without the page. |
| 8. The app's model team cache key adds `config/variants.json`. | A new or stopped challenger changes the score. The old key was the files only. |
| 9. The dry run checks the challengers of the real config. A run with hand-made challengers is opt-in (`DRY_RUN_CHALLENGERS`), not in CI. | The step file: measure with hand-made challengers, and do not add one to `config/variants.json`. CI tests the real config. |

### The tests
Hand-made worlds only. No real team ID, no real manager's data. `config/variants.json` is not touched: each test writes its own variants file. 39 new test functions and one opt-in dry run.
- **Main alone, byte for byte** (`tests/model/points/test_points_save_challengers.py`): the save job runs over three deadlines (first squads, a move, two chips, a refresh) in step 6a's engine world (`fake_save_world.py`).
  Main's 9 files and the report lines equal `golden_main_teams/`, written by the code before this step (commit 0161792). With two challengers active, main's files are the same bytes too.
- **The save job** (same file, 12): starts later, then starts from main's GW13 state; decides on its own projections; refreshed and frozen; a missed deadline; an inactive and a promoted variant stop; a refused refresh holds only its variant's teams, both ways; every world has main's inputs and its own settings; the lines outside the window.
- **The team** (`tests/optimizer/test_optimizer_challengers.py`, 18): names and folders; the start from main's state; main's decision at the same deadline does not count; its own projections; a fresh squad; after main's Free Hit; a chip main used stays used; two challengers start the same; a missed deadline; refresh and frozen; the other plans' lines; a failed team; main writes no `start_from`; coverage, active and stopped; every player of main's team is in the world; the step 3d check's lines.
- **The score** (`tests/record/test_record_challengers.py`, 7): scored from its start; one line against main's model team over the same gameweeks; a stopped team; the per-gameweek columns; no challenger, no new column; the step 4 check's line; a team with no scored gameweek.
- **Record** (`tests/app/test_app_record_lean.py`, 2): the challenger's line and GW4's line from hand-made files (98 against 97, gap +1); the line before any gameweek is scored.
- **The dry run** (`tests/test_dry_run.py`): passes with the real config (35 s). Opt-in with 1 and 3 hand-made challengers: passes, each team's file names its variant and starts from main's model team.
- **The whole suite:** `python -m pytest -q -n auto --dist loadfile`.
- **Real data:** the step 3d check still prints "OK: Model team: 3 files (model, hold, fpl; from GW14), one per passed deadline since the start, each saved before its deadline."

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| The dry run passes 120 s with 3 challengers | The tests fail: "The dry run took N s. The limit is 120 s." The save job's log shows "decided in N s" per team. | Tell the chat. Do not cut the draws (the step file). The chat decides on the limit. |
| A challenger's team fails to decide | A PROBLEM line "Model team (model-<variant>): …"; the run is red. Main's teams and the other challengers are saved. | Tell the chat with the line. |
| A challenger starts when main's model team has no file | The file's `start_from` has `"gameweek": null`: a fresh squad. | Expected (E60). The gap then also holds the first squads' difference. |
| A variant's name changes | A new folder starts; the old one stops. | Never change a running variant (`CLAUDE.md`): a new name is a new team. |
| A variant that changes the player list | Main's squad can hold a player the challenger's world does not know. A PROBLEM line for its team, or a squad player with no points. | A variant changes only the engine's settings today. Such a variant needs its own rule first (E59). |
| The save job misses the start deadline | The step 3d check: "Model team (model-<variant>): missed GWnn" (INFO). The team starts at the next deadline, from main's state there. | Check why the save job did not run (Actions). |

## Step 4.4: our own stats (6 Dec 2026)

**Result:** five new stats per player, from the match data we already save, for this season and the 4 past seasons. Step 4.3 tests each one against the model's misses.

The step file is `docs/steps/step-4.4-own-stats.md`. The code is `src/fpl/stats/` (sphere 3, tracking). Nothing is saved: each table is made when asked.
**Not on the hourly jobs' path.** No model change, no dashboard change, no workflow change. The model and the save job import nothing from `src/fpl/stats/` (a test).
Risks: R7 (an outside check: FPL's settings give FPL's own points in 115,240 of 115,240 rows), R22 (step 4.4 is built), R4 (the defence weights are tuned on 2025/26 and tested on 2026/27). Closes nothing.

### Flow
```mermaid
flowchart TD
    A[Step 2's tables with as_of:<br/>this season] --> R[Read: one row per player<br/>per gameweek, before as_of]
    B[Step 2b's tables with as_of:<br/>4 past seasons] --> R
    F[Saved source files: threat and creativity,<br/>only for the rows the tables hold] --> R
    R --> J[Join the match: fixture, opponent,<br/>score, kickoff. A double gameweek<br/>stays one row]
    J --> C[Current club: the newest player list<br/>at as_of; else his newest match with minutes]
    S[FPL's scoring settings:<br/>the newest deadline copy at as_of] --> M
    C --> M[1. match_stats: deserved points]
    C --> D[2. club_defence_factor]
    WF[defence_weights.json:<br/>half-life 8, k 16] --> D
    C --> T[3. player_trends]
    C --> W[4. with_without]
    C --> E[5. early_subs]
    M --> X[Step 4.3: do they explain the misses?]
    D --> X
    T --> X
    W --> X
    E --> X
    M --> BT[Back-test: the next match,<br/>deserved against real points]
    D --> G[Grid: half-life x k on 2025/26;<br/>the tune writes the weights]
    G --> WF
    BT --> CH[The check:<br/>python -m src.fpl.stats.check]
    G --> CH
    L[Look-ahead test: full data against<br/>a copy without the later matches] --> CH
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| 1. The reader (`source.py`) | Reads one season at `as_of` through step 2's or step 2b's tables. Adds the match, the opponent, the score, the current club and the defensive actions. | Rule 2 of the spheres: data only through those tables, with `as_of`. One read feeds all five tables. |
| 2. Threat and creativity (`source.py`) | Takes them from the saved source files, only for the rows the tables hold at `as_of`. The minutes must agree. | Step 2's and step 2b's tables have no threat or creativity. Stat 3 needs them. |
| 3. Scoring rules (`rules.py`) | Reads FPL's own scoring settings from a deadline copy. Four rules from FPL's rules text are named in the code. | The step file: FPL's settings, not step 3d's code. A test proves no import of the model. |
| 4. Deserved points (`rules.py`) | Real points without bonus, with goals, assists, clean sheets and goals conceded replaced by their expected values. | Stat 1. It takes the luck out of each match. |
| 5. The four other tables (`tables.py`) | The club defence factor, the threat and creativity trend, with or without a key teammate, early substitutions. | Stats 2 to 5 of the step file. |
| 6. The back-tests (`backtest.py`) | Next match: deserved against real points. The defence grid: every half-life and shrinkage pair, and no factor. | The step file's "Done when", and the rule "choose the weights in the back-test". |
| 7. The weights (`tune.py`, `defence_weights.json`) | Runs the grid on 2025/26, picks the lowest typical error, tests the pick on 2026/27 and writes both. | The step file: "record them". The check runs the grid again and compares. |
| 8. The check (`check.py`) | One line per rule: scoring, rows, fields, goals, next match, defence, trends, with or without, early subs, look-ahead, run time. | The step file's "How to check". It ends with step 4.1's accepted lines. |
| 9. Tests (`tests/stats/`) | 82 tests with hand-made matches and a hand-made data folder (`fake_stats.py`). | The step file: tests prove each rule. No real data, no team ID. |
| 10. Docs | This section, the step file, the status table, 10 edge cases, `CLAUDE.md`. | The project's rules. |

### The rules
- **Rows.** One row per player per gameweek with a match. A double gameweek stays one row (both matches summed): the stats that need one match leave it out.
- **When a row is known.** Step 2's rule: a gameweek's stats from the next deadline. Step 2b's rule for past seasons: a deadline is 90 minutes before the gameweek's first kickoff.
- **Current club.** The newest player list saved at `as_of`. With no list (this season before 28 Nov 2026), the club of his newest match with minutes.
- **1. Deserved points.** Real points without bonus, then four parts change from real to expected:
  - goals: xG × FPL's goal points for his position;
  - assists: xA × the season's FPL assists per xA (known at `as_of`) × 3;
  - clean sheet (60+ minutes): the Poisson chance of 0 goals with his xG conceded × FPL's clean-sheet points;
  - goals conceded (keeper, defender): the expected deduction, per 2 goals, with his xG conceded.
  - Appearance, saves, defensive points, cards, own goals and penalties stay real. The bonus stays in its own column.
- **2. Club defence factor.** For each match: the defensive actions of the outfield players who faced the club (CBIT for defenders, CBIRT for midfielders and forwards).
  - The expected actions: their minutes × the league's actions per minute at their position.
  - Per club: weighted actions ÷ weighted expected actions. A match counts 0.5 to the power of (newer club matches ÷ 8).
  - Shrinkage: (weight × raw factor + 16) ÷ (weight + 16). So a club with few matches stays near 1.0.
- **3. Threat and creativity trend.** His matches of 30+ minutes at his current club. Per 90 minutes: the last 5 and the season. The ratio is last 5 ÷ season. Empty with fewer than 5 matches.
- **4. With or without.** Key teammates: the club's top 3 by xG this season (a tie goes to the lower player ID). His on-pitch share = his xG ÷ (team xG × his minutes ÷ 90).
  - "Without": the teammate played 0 minutes or was not at the club. The shift = (without − with) × n ÷ (n + 5), n = matches without.
- **5. Early substitutions.** His starts in single matches with a known score and no red card. The share of starts under 60 minutes, split by the final margin: won by 2+, other.
  - Shrinkage toward his position's share: (early offs + 5 × the position's share) ÷ (starts + 5).
- **Missing fields are not filled in.** 2022/23: xG, xA, xGC and starts begin at GW16. 2022/23 to 2024/25: no CBIT, recoveries or tackles, so no defensive actions and no club defence factor.

### The results on real data (6 Dec 2026)
Deserved goals against real goals (the check, "Deserved points (goals)"). SE = the luck alone: the square root of the xG.
| Season | Real goals | Deserved goals (xG) | Real against deserved | In SE |
|---|---|---|---|---|
| 2022/23 (from GW16) | 668 | 731.5 | −8.7% | −2.3 |
| 2023/24 | 1,196 | 1,198.5 | −0.2% | −0.1 |
| 2024/25 | 1,081 | 1,100.7 | −1.8% | −0.6 |
| 2025/26 | 1,005 | 1,068.3 | −5.9% | −1.9 |
| 2026/27 (GW1–13) | 343 | 388.7 | −11.8% | −2.3 |

FPL's xG is above the real goals in every season. Each gap is within 3 SE, so the check says OK (edge case F58).

The next match (the check, "Deserved points (next match)"): the average of his earlier matches (at least 3, with minutes) predicts his next match's real points without bonus.
| Season | Matches | Typical error: deserved | Typical error: real |
|---|---|---|---|
| 2022/23 | 4,586 | 2.416 | 2.484 |
| 2023/24 | 9,079 | 2.485 | 2.524 |
| 2024/25 | 9,664 | 2.347 | 2.394 |
| 2025/26 | 9,659 | 2.468 | 2.511 |
| 2026/27 | 2,700 | 2.499 | 2.598 |
| All | 35,688 | 2.436 | 2.486 |

Deserved points are better in every season on the typical error. The average error is a little worse (1.823 against 1.818), and the bias is +0.070 (real points: −0.036).

### The club defence factor's weights, and the back-test that chose them
For each gameweek from GW2: the factors and the league rates from the earlier matches only. Each club-match predicts its opponents' actions with their real minutes. The error is real minus predicted actions.
Typical error on 2025/26 (720 club-matches). Rows: the half-life in club matches. Columns: k, the shrinkage in club matches. No factor: 14.9412.
| Half-life | k 0 | 1 | 2 | 4 | 8 | 16 | 32 | 64 |
|---|---|---|---|---|---|---|---|---|
| none | 15.5199 | 15.2246 | 15.1183 | 15.0198 | 14.9415 | 14.8929 | 14.8768 | 14.8850 |
| 4 | 15.6894 | 15.2747 | 15.1109 | 14.9694 | 14.8875 | 14.8686 | 14.8838 | 14.9050 |
| **8** | 15.5451 | 15.2097 | 15.0837 | 14.9704 | 14.8942 | **14.8666** | 14.8751 | 14.8962 |
| 16 | 15.5107 | 15.1997 | 15.0860 | 14.9826 | 14.9073 | 14.8716 | 14.8717 | 14.8899 |
| 32 | 15.5089 | 15.2066 | 15.0971 | 14.9968 | 14.9205 | 14.8790 | 14.8723 | 14.8868 |

- **Chosen:** half-life 8, k 16 (the lowest typical error). Recorded in `src/fpl/stats/defence_weights.json` on 6 Dec 2026, with the whole grid.
- **The test the choice never saw:** 2026/27, 240 club-matches: 14.6900 against 14.7569 with no factor.
- **How big:** the factor lowers the error by 0.5% on both seasons. Strong shrinkage wins: the club differences are small (2026/27: 0.976 to 1.051).
- 2022/23 to 2024/25 have no defensive actions, so 2025/26 is the only season to tune on. Step 4.3 decides if the factor is worth a challenger.

### Time
Measured on this machine (4 cores), on the real data:
| Task | Time |
|---|---|
| The check (5 seasons, both back-tests, the look-ahead test) | 15.2 s |
| One season: read and all five tables | 1.3 s (2026/27), 2.0 s (2025/26) |
| `match_stats()` alone, this season | 0.9 s |
| The tune (`python -m src.fpl.stats.tune`) | about 6 s |
| The tests in `tests/stats/` (82) | about 20 s on one core |

### Changes to accept
| Change | Why |
|---|---|
| 1. A double gameweek is one row per player, not one row per match. The stats that need one match leave it out (3,304 past rows; none this season). | Step 2's and step 2b's tables hold one row per player per gameweek. Rule 2 of the spheres: read only through them. |
| 2. Threat and creativity come from the saved source files (results files, `merged_gw.csv.gz`), only for the rows the tables hold at `as_of`. | The tables have no threat or creativity. Step 11.1a reads FPL's breakdown from the results files in the same way. Minutes must agree: 0 rows differ. |
| 3. No team ratings (step 3a). | Deserved points need FPL's own xG conceded only. The step file listed step 3a as a dependency. |
| 4. "Close" (xG against goals) = within 3 standard errors of luck. The rule was set on 6 Dec 2026, after seeing the data. | The step file gives no number. A 10% rule would flag 2026/27 (−11.8%), which luck alone explains (−2.3 SE). |
| 5. "At least as well" is judged on the typical error (RMSE), with real points without bonus as the target. The average error is a little worse. | The project's rule (30 Nov 2026): the typical error decides; most players score 0 or 1. The check prints all three numbers. |
| 6. The defence factor compares actions with the league's rate per position and minute, not a plain average per 90. | A club whose opponents field more defenders is not "forcing" more. The step file's average per 90 does not see the positions. |
| 7. With or without: k = 5 matches. Early substitutions: k = 5 starts. Not tuned. | The step file gives no number. Step 4.3 tunes them if a challenger uses the stat. |
| 8. Early substitutions use FPL's `starts`, single matches with a known score, and no red card. | A red card is not a substitution. 2022/23 has `starts` from GW16 only (the check says so). |
| 9. Current club: the newest player list at `as_of`; with no list, his newest match with minutes. A row with no proven club stays without one. Position and player code come from every saved list, with no time limit. | No list is saved before 28 Nov 2026. Step 2 cannot prove a summer mover's club in a 0-minute row: no guess (F57). FPL fixes position and code for a season; step 3c reads them the same way. |
| 10. The look-ahead test of a past season keeps the test gameweek's player-list columns. Its match stats are blank. | Step 2b's rule: the player list (club, position, price) is known at the deadline. Without it, the test reported a false leak (a January mover). |
| 11. Extra columns. `match_stats` adds the inputs of the five stats (position, opponent, starts, goals, xG, assists, xA, xGC, threat, creativity). The other tables add club, position and counts. | Step 4.3 needs the inputs. The step file's columns are all there. |
| 12. Past seasons use this season's scoring settings (the 2025/26 rules). | FPL's settings for past seasons are not saved. The check proves they give FPL's own points in every row of every season (E63). |

### The tests
Hand-made matches and a hand-made data folder only: no real data, no real team ID, no network. 82 tests in four files.
- **Rules** (`test_stats_rules.py`, 27): deserved points by hand (a lucky forward, a defender's clean sheet and assist, under 60 minutes, a keeper's goal, the bonus, a double gameweek, missing xG); FPL's points from the settings; the settings from the newest copy at `as_of`; no import of model or record code.
- **Tables** (`test_stats_tables.py`, 18): the defence factor by hand (shrinkage, decay; keepers, 0 minutes and double gameweeks left out); trends; key teammates and their ties; with or without by hand; early substitutions by hand.
- **Reading and look-ahead** (`test_stats_read.py`, 23): the join, the double gameweek, the current club before and after a list, no list at all, a row with no proven club, `as_of` hides later gameweeks, a past season reads like this season.
  No look-ahead: the five tables from a folder with later matches equal those from a folder without them, for this season and a past season. The back-tests use only what each deadline knew: a recount with the tables at each deadline. The tune writes its file.
- **The check** (`test_stats_check.py`, 14): clean on the hand-made folder; each rule can say PROBLEM (wrong settings, a broken join, xG far above goals, worse predictions, a changed or missing weights file, a table that ignores `as_of`); the copy leaves `data/` alone.
- **The whole suite:** `python -m pytest -q -n auto --dist loadfile`: all pass.
- **Real data:** `python -m src.fpl.stats.check`: "all checks OK" (6 Dec 2026).

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| FPL changes a scoring rule | The check: "Scoring rules … differ in N rows". | Find the rule. Deserved points use the wrong real values until it is fixed. |
| No deadline copy holds FPL's settings | The check: "Scoring rules: no deadline copy holds FPL's scoring settings". Deserved points are empty. | Step 1 saves a copy in each deadline window. Check the collector. |
| The defence grid picks another pair after new data | The check: PROBLEM "The grid now picks …". | Run `python -m src.fpl.stats.tune` and record why in the pull request. |
| Low minutes inflate the with-or-without shares | Very large shifts in the check's list (Carvalho: 0.67 xG in 1 minute, a share of 8.1). | Expected (edge case B8). Step 4.3 weights by minutes before a challenger uses the stat. |
| The final margin hides the score at the substitution | A player who came off at 0–0 counts as "won by 2+" after two late goals. | A known weakness (edge case B9). The check prints it on every run. |
| A later match changes an earlier stat | The check: PROBLEM "A later match changes an earlier stat". | A look-ahead fault. Do not use the stats until it is fixed. |
| A new season's files change form | Rows with no threat or creativity, or minutes that differ: PROBLEM "Source rows". | Fix the join before step 4.3 reads the stats. |

## Step 4.3: what explains the misses (7 Dec 2026)

**Result:** one ranked list of 24 rows (19 ideas; 5 have a top and a bottom end). 3 rows are worth a challenger: penalty takers, bonus, backup keepers.

The step file is `docs/steps/step-4.3-what-explains-the-misses.md`. The code is `src/fpl/record/drivers.py` (sphere 3, tracking) and one Advanced screen in `app/`. Nothing is saved.
**Not on the hourly jobs' path.** No model change, no workflow change. The model and the save job import nothing from it (step 3e's test).
Risks: R4 (the back-test rows are in-sample: the check and the screen say so), R5 (K1, the top end, is a row), R6 (K3 and K4 are rows), R7 (the rules were fixed before the first run), R22 (one step, no change to main). Closes nothing.

### Flow
```mermaid
flowchart TD
    BT[Step 3d's back-test:<br/>2023/24 to this season's GW12] --> R[The misses: main's rows,<br/>miss = real - projected,<br/>one gap per part]
    LV[Step 4's live record: from GW13] --> R
    R --> G[The groups: 15 ideas with data,<br/>each rule at its deadline]
    D[Each deadline: step 4.4's stats,<br/>step 3a's goal scale,<br/>the newest player list and orders] --> G
    TB[Step 3a's back-test:<br/>expected goals per match] --> G
    TB --> CL[Clubs: points miss and xG gap<br/>per club and match]
    R --> CL
    CL --> G
    G --> T[The test, fixed before the first run:<br/>mean, clustered SE, luck,<br/>seasons, size, gain, top end]
    R --> T
    T --> V{Verdict}
    V --> W[Worth a challenger]
    V --> N[Not shown]
    V --> F[Too few: under 200 matches]
    V --> ND[Needs data: A3, A4, A5, D3]
    LV --> BL[The bar's lost gameweeks:<br/>20 players and the reason counts]
    W --> L[The list: worth first,<br/>then the gain, largest first]
    N --> L
    F --> L
    ND --> L
    L --> CH[The check:<br/>python -m src.fpl.record.drivers]
    CL --> CH
    BL --> CH
    LA[Look-ahead: the groups again from a<br/>read at a later deadline] --> CH
    L --> APP[Advanced › What explains the misses]
    CL --> APP
    BL --> APP
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| 1. The misses (`read`, `record_rows`) | Reads main's rows of both records. Each row gets its miss, a gap per part, its club, opponent and the match's expected goals. | The step file's input. The two records never mix: each per-season number keeps them apart. |
| 2. What each deadline knew (`_read_deadlines`) | Per gameweek: step 4.4's read at the deadline, step 3a's goal scale, the newest player list and the set-piece orders. | Each group's rule must use only data known at the deadline. |
| 3. The groups (`groups`, `members`) | One rule per idea (chunk 2 of the step file). Rows of double gameweeks leave the one-match groups. | The step file's 15 ideas with data. The 4 ideas without data get no rows. |
| 4. The test (`evaluate`, `verdict`, `table`) | The mean miss, its clustered standard error, the chance of luck, the seasons, the size, the gain, the top end. Then the verdict and the order. | Chunk 3. The rules are constants at the top of the file, as the step file fixed them. |
| 5. Clubs (`clubs`, `club_match_table`) | This season's 20 clubs: points miss and xG gap per match, over the season and the last 6. | Chunk 4 (driver B9). B9's group reads the same table. |
| 6. The bar's lost gameweeks (`bar_losses`) | For each gameweek that fails a bar rule: the 20 players where FPL beat us most, and the reason counts. | Chunk 5. The bar's rule: on a fail, step 4.3 finds the cause. |
| 7. The check (`python -m src.fpl.record.drivers`) | Prints the rows, the groups, the list, the top 5, the clubs, the bar, two look-ahead tests and the run time. | The step file's "How to check". |
| 8. The screen (`app/misses_view.py`, `app/sources.py`, `app/streamlit_app.py`, `app/advanced.py`, `app/style.py`) | Advanced › What explains the misses, under Record. Made in the background, kept until the data change. | Chunk 6. The list must show in the app when GW18 is scored. |
| 9. Tests (`tests/record/test_record_drivers.py`, `tests/record/fake_drivers.py`, `tests/app/test_app_misses.py`) | 47 tests on hand-made rows and matches, 11 on the screen. | The step file's "Done when". No real data, no team ID. |
| 10. Docs | This section, the step file, `docs/drivers.md`, six edge cases, the status table, `docs/design.md`, `CLAUDE.md`. | The project's rules. |

### The rules
**The misses.** Main's rows only. Back-test: step 3d's back-test, 2023/24 to this season's GW12 (in-sample, R4). Live: step 4's live record, from GW13.
- Miss = real points − projected points (+ = he scored more). Step 4's split gives the parts: minutes, finishing, assists, bonus. Step 4.1's gaps give the defensive part.
- Each idea is tested on its part (a two-part idea: the sum of both gaps). The list also gives the mean of the total miss.

**The groups, as built.** Each rule reads only what its deadline knew. The words in brackets are the readings of the step file's rules, written before the first run.
| ID | The rule as built |
|---|---|
| B4 | The first player in FPL's penalty order at his club who is not flagged out. Two players with the same first place: both count. |
| B5 | The same, in the corner order or the direct free-kick order. |
| A6 | His club's win chance is 70% or more (Poisson on step 3a's expected goals), and his early-substitution share in matches won by 2+ is in the top 10% (step 4.4). One group: both must be true. |
| A7 | 4 yellow cards before the match in GW1 to GW19, or 9 in GW20 to GW32 (step 2's results before the deadline). |
| B6 | Step 4.4's threat or creativity ratio (last 5 ÷ season): 1.5 or more (top), 0.67 or less (bottom). |
| B3 | A key teammate (step 4.4: his club's top 3 by xG) is flagged out at the deadline. Top: his xG and xA share rises without him; bottom: it falls. Every match without needs 30+ minutes, and 3+ such matches. |
| C2 | The opponent is one of the 5 clubs with the highest (top) or lowest (bottom) club defence factor at the deadline (step 4.4). Outfield players, 2025/26 on. |
| B7 | Deserved minus real points (both without bonus) over his last 6 matches with minutes. xG and xG conceded are first multiplied by step 3a's goal scale at the deadline. Top and bottom 10%. |
| D1 | The row's own chance of a goal or an assist (Poisson), or for a keeper or defender also a clean sheet: 1 − (1 − p) × (1 − clean sheet). Top 10% of the gameweek's rows. |
| B9 | His club's last 6 matches before the deadline (all 6 needed). Top: the points miss and the xG gap per match are both above 0 (rising). Bottom: both below 0 (falling). |
| K1 | Projected 5 points or more. |
| K2 | A forward with the confidence label medium. |
| K3 | His chance of 60+ minutes is 40% to under 50%. |
| K4 | A defender with the confidence label low. |
| K5 | A keeper who is not his club's first keeper (the highest chance to play; a tie goes to the lower player ID). |
| A3, A4, A5, D3 | No rows: needs data (steps 9 and 12; manager changes are not saved). D3 is not an input (5 Dec 2026). |
- **Flagged out:** FPL's chance of playing next round is 0%, or empty with status i, s, u or n (step 3b's rule). Past seasons have no flags.
- **Set-piece orders.** This season: the newest player list at the deadline that has orders, with its flags. GW1 to GW12 had no such list (the first one is GW13's, 1 Dec 2026), so they use that first list, with no flags, marked "with hindsight". Past seasons: FPL's order at the season's end (step 2b's file), with hindsight.
- **One match per row.** A6, A7, C2, D1, B9, K3 and K5 use gameweeks with one match only. The check counts the rows left out (0 on real data).
- **A guard.** Step 4.4's rows with a kickoff at or after the deadline are left out of each deadline's read. On real data it changes nothing.

**The test (the step file's rules, unchanged).**
- The standard error is clustered by player and season: the square root of G ÷ (G − 1) × the sum of each cluster's squared residual sum ÷ n². With fewer than 2 clusters there is no standard error, and the row is not shown.
- The chance of pure luck: two-sided, normal, from the mean and its standard error.
- Matches per season = 38 × the group's matches ÷ the gameweeks of the seasons where the group has rows. Points per season = the mean miss × matches per season.
- The gain: the typical error of all rows, and of the group, with and without the group's mean total miss. An upper limit.
- The top end: the group's share of each gameweek's top 20 projected, and its mean miss there.
- **Worth a challenger:** luck under 1%, the same sign in at least 3 past seasons, and this season not the opposite sign when it has 100+ matches.
  A row with hindsight also needs this season's rows without hindsight (GW13 on) to have the same sign.
- **Too few:** under 200 matches in all seasons together. **Needs data:** no data yet. **Not shown:** every other row.
- **The order:** worth a challenger first; then the gain on all rows, largest first; the ideas that need data last.

### The results on real data (7 Dec 2026)
Rows: back-test 2023/24 27,759; 2024/25 26,555; 2025/26 28,929; 2026/27 GW1–12 7,892; live 2026/27 GW13 675. Hindsight rows: 6,058 (B4 and B5).
The mean miss is per match, in the idea's part. Luck = the chance of pure luck. Same sign = past seasons (of 3) with the sign of the mean.
| Row | Verdict | Matches | Mean miss | Luck | Same sign | Points a season | This season (matches) |
|---|---|---|---|---|---|---|---|
| B4 Penalty taker (finishing; hindsight) | **worth a challenger** | 2,448 | +0.173 | 0.18% | 3 | +127 | back-test +0.304, live +0.335 (259) |
| D1 Bonus (bonus) | **worth a challenger** | 9,237 | +0.052 | under 0.01% | 3 | +144 | +0.045, +0.042 (861) |
| K5 Backup keepers (minutes) | **worth a challenger** | 7,801 | −0.014 | 0.35% | 3 | −32 | −0.054, −0.058 (688) |
| B5 Corners and free kicks (assists; hindsight) | not shown | 3,654 | +0.037 | 8.8% | 3 | +41 | −0.031, +0.031 (337) |
| K1 The top end (total) | not shown | 423 | +0.539 | 3.4% | 2 | +68 | +0.154, −1.535 (32) |
| B6 Less threat or creativity | not shown | 9,113 | −0.033 | 3.4% | 2 | | |
| K2 Rotation forwards | not shown | 1,372 | +0.213 | 1.5% | 3 | | |
| K4 Low-confidence defenders | not shown | 7,357 | −0.058 | 1.1% | 3 | | |
| C2 The opponent forces defence: most | not shown | 7,970 | +0.014 | 0.35% | 1 | | |
| A6 Game state | not shown | 267 | −0.012 | 78% | 2 | | |
| K3 The minutes group 40–50% | not shown | 3,231 | −0.005 | 75% | 2 | | |
| B3 A key teammate is out (both ends) | too few | 21 and 15 | | | 0 | | |
The other rows (A7, B7, B9, the other ends of B6 and C2) are not shown, with luck from 2.1% to 60%. The check prints every row.
- **B4:** penalty takers score 0.17 points a match more than projected from goals. The model has no penalty-taker input. The sign holds in every season, and live (+0.335 in GW13, no hindsight).
- **D1:** players with the best chance of a return get 0.05 bonus points a match more than projected. A likely cause (`docs/drivers.md`): the bonus is per 90 minutes, not tied to the match's chance of a return.
- **K5:** backup keepers score 0.014 points a match less than projected from minutes: small, but in every season. Step 3b.2 named a candidate fix: scale all keepers together.
- **K1, K2, K4 (R5, R6):** each is close (luck 1.1% to 3.4%) but not under 1%, or not the same sign in 3 seasons. K1 has only 32 rows this season.
- **C2:** luck 0.35%, but only 2025/26 has defensive data. It cannot reach 3 past seasons (change 2).
- **Clubs:** 20 clubs. Man Utd: 13 matches, miss −13.70 a match, xG gap −0.55; last 6: −18.05 and −0.96. The xG gap falls with the points: a real fall, not only bad luck (edge cases A9, C7).
  Nott'm Forest: miss −7.52 with an xG gap of +0.30: points below the xG, so mostly luck.
- **The bar:** no gameweek lost so far (GW13 is the only scored live gameweek).
- **Look-ahead:** this season GW1 to GW12, read at the GW13 deadline: 0 of 9,276 rows differ. 2025/26 GW1 to GW19, read at the GW20 deadline: 0 of 18,720 rows differ.

### The screen
Advanced › What explains the misses (`?section=advanced&screen=misses`), under Record. Record's Advanced row and the Advanced index list it (Record: 3 screens).
- The frame: "ADVANCED · RECORD", the title, and R4's line under it: "Past seasons: tuned on these, so flattering." (a test).
- "Built in N s. Made when the screen opens; kept until the data change." The first open builds the list in the background (about 2.5 to 3 minutes); the page updates by itself every 5 s.
- The headline ("3 of 24 ideas are worth a challenger."), one line on how to read a miss, then THE LIST: one row per idea and end, in the list's order.
  Each row: the ID and name, the verdict word (Worth a challenger in `AMBER`, "look here"; the others muted), points a season, the chance of luck, and this season's mean (matches).
- A tap opens the row (an HTML fold-out, no reload): the rule in one line, the mean per past season (2022/23 shows "–"), this season's back-test and live apart, the size and the luck, the gain, the top end, and the hindsight note.
- Two fold-outs: "Clubs this season" (the 20 clubs, the furthest below their projection first; Miss, xG gap, Miss 6, xG 6) and "The bar's lost gameweeks" (per gameweek and rule: the reason counts, then the players).
- The small print: the fixed rules and "2022/23 has no rows: step 3d's back-test starts at 2023/24. So 3 past seasons count, not 4."
- The electric look: Record's classes and existing names in `app/style.py`. No new colour.

| The top of the screen | The first row open (the whole screen) | Both fold-outs open | While it builds |
|---|---|---|---|
| ![What explains the misses at 390 px: the frame with R4's line, "Built in 164 s", "3 of 24 ideas are worth a challenger.", B4, D1 and K5 worth a challenger, then B5 and K1 not shown](img/step-4.3-misses-top-390.png) | ![The whole screen at 390 px with B4 open: its rule, the per-season means, 2,448 matches, luck 0.18%, the gain and the hindsight note; the other 23 rows; the two fold-outs closed; the small print](img/step-4.3-misses-whole-390.png) | ![The whole screen at 390 px with both fold-outs open: the 20 clubs from Man Utd (−13.7, −0.55, −18.0, −0.96) to the clubs above their projection, and "No gameweek lost so far."](img/step-4.3-misses-folds-390.png) | ![The screen at 390 px while the list builds: the frame, R4's line and "Building the list: about 3 minutes after a restart. The page updates by itself."](img/step-4.3-misses-loading-390.png) |

Screenshots: the local app on the real data, Chromium at 390 px, 2×. No team ID.

### Time
Measured on this machine (4 cores), on the real data:
| Task | Time |
|---|---|
| The check | 157 s (limit 300 s): step 3d's back-test 71 s, the live record 3 s, each deadline's read 44 s, the groups and the list 16 s, the look-ahead tests 22 s. An earlier run on the same code, with fewer other tasks: 150 s |
| The screen's first build (the same work without the look-ahead tests) | 122 to 168 s; peak memory about 1.1 GB (139 s alone) |
| The tests in `tests/record/test_record_drivers.py` (47) and `tests/app/test_app_misses.py` (11) | about 25 s on one core |

### Changes to accept
The test rules of the step file are unchanged. Changes 1 and 2 are rules that cannot work as written on our data: they stay, and the chat decides.
| Change | Why |
|---|---|
| 1. "The same sign in at least 3 of the 4 past seasons" works on 3 past seasons: the record has no 2022/23 rows. So all 3 must agree. | Step 3d's back-test starts at 2023/24 (2022/23 gives history only). The rule stays as fixed; it is stricter than planned. The check and the screen say so. |
| 2. C2 and B3 can never be worth a challenger. C2 has 1 past season of data (defensive actions from 2025/26). B3 has none (flags at the deadline are saved this season only). | The rule stays. Both rows show their numbers: C2 "most" has luck 0.35%, but 1 season. A find there waits for more seasons, or a decision in the chat. |
| 3. The real-data look-ahead test reads the data at an earlier deadline (`as_of`), not a copy without the later matches. The tests use hand-made matches with and without the later ones, as the step file says. | Step 2's and step 2b's `as_of` hide every later match, as a copy would. A copy of `data/` adds time and proves the same rule. |
| 4. Readings of the group rules, written before the first run: A6 needs both the win chance and the early-substitution share; B3's ends follow the sign of his shift; B9's ends are rising and falling; K3 is 40% to under 50%; K5's first keeper has the highest chance to play. | The step file gives the idea; the code needs one exact rule. Each reading is a line in the code and in the table above. |
| 5. "Not flagged out" = FPL's chance of playing is not 0%, and not empty with status i, s, u or n. Two first takers at one club: both count. | Step 3b's 0% rule. FPL sometimes gives two players the same order (step 1.6's INFO line). |
| 6. This season's GW1 to GW12 use the first list with orders (GW13's, 1 Dec 2026), with no flags, marked with hindsight. The clean rows start at GW13. | No list before it has orders. The step file's rule: a hindsight row counts only when this season's clean rows have the same sign. |
| 7. This season's sign is the mean of both records together (back-test GW1–12 and live), and the 100 matches count both. Each record's mean is also shown alone. | The verdict needs one sign. The live record alone has 1 gameweek: no group reaches 100 matches there. |
| 8. A guard: step 4.4's rows with a kickoff at or after the deadline are left out of each deadline's read. | A rearranged match can sit in an earlier gameweek. On real data it changes nothing (the same list). |
| 9. A row with 1 player-season has no standard error: "not shown" (with 200+ matches). | The clustered error needs 2 clusters. One player repeated is one piece of evidence (the step file's test). |
| 10. The bar's top-20 rule: "scored low" = 2 points or less. | Step 4.2's band "played, 2 or less" (and 0 minutes). The step file gives no number. |
| 11. Extra columns: `clusters`, `mean_miss_total`, `se_total`, `luck_chance_total`, `this_season_mean`; clubs add the xG gap for and against; the bar's rows add the projections and the real points. | The screen and the check show them. All of the step file's columns are there. |
| 12. The screen builds the list in the background on its first open (about 3 minutes), and again after new data. Meanwhile the old list shows with "Updating the list with new data…". | The step file: made when the screen opens, then cached. A build takes 2 to 3 minutes; the page must not freeze. |

### The tests
Hand-made rows, matches and player lists only: no real data, no real team ID, no network. 58 tests in two files.
- **The groups** (`tests/record/test_record_drivers.py`): a test per group (B4, B5, A6, A7, B6, B3, C2, B7, B9, and D1 with K1 to K5) builds hand-made matches without and with later ones. The group is equal. Each test also reads at a later deadline: then the group changes, so the test can fail.
  Other rules: the next taker when the first is flagged out, the flag rule, the newest list at the deadline, the A6 win chance (Poisson), the A7 windows, B3's teammate rule (B8), B7's goal scale (xG × 2 gives 0.8 points a match more), B7 and B9 need 6 matches, D1's chance, the K5 tie, double gameweeks left out, the guard.
- **Hindsight:** past seasons' orders and this season before the first list with orders are marked.
- **The test rules:** +1 point in 500 matches is worth a challenger; no effect is not shown; one player repeated 100 times is 1 cluster; 150 matches is too few; the clustered formula by hand; the verdict table; this season's opposite sign with 100 matches; hindsight needs clean rows of the same sign; the list has 24 rows in order with the step file's columns; the gain by hand; the two records stay apart; two-part ideas.
- **Clubs and the bar:** the xG gap uses the goal scale; 20 clubs with their last 6; a failed GW14 gives 20 players sorted by the gap and the reason counts; a missing file; no lost gameweek; gameweeks outside the bar.
- **The screen** (`tests/app/test_app_misses.py`, 11): R4's line (the step file's words, and on top of the page), the words for numbers, one row per idea with its verdict, the tap's per-season numbers, one cluster, the clubs fold-out, the bar fold-out, the small print, the registry, the list built once, and the message when it fails.
- **The whole suite:** `python -m pytest -q -n auto --dist loadfile`: all pass.
- **Real data:** `python -m src.fpl.record.drivers`: "all checks OK" in 157 s (7 Dec 2026).

### What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| A false find | A row is worth a challenger by luck. About 24 tests: at 1%, a false find is unlikely but possible. | A find is an idea, not a change. Its challenger needs a back-test and 6 live gameweeks. |
| In-sample (R4) | The back-test rows flatter main. A group's miss can differ live. | R4's line on the screen and in the check. Read each row's live mean apart. |
| Hindsight | B4 and B5 use orders from a later list in past seasons and in GW1 to GW12. | Those rows are marked. The verdict needs this season's clean rows (GW13 on) with the same sign. |
| Overlap | A penalty taker is often in the top end and in D1. Each row shows its group alone. | The challenger's back-test tests the fix with the others in place. |
| The check is slow | The check's "Run time" line says PROBLEM over 300 s. | Step 3d's back-test is most of it. Look at the time per part in the same line. |
| The screen is slow on the first open | "Building the list: about 3 minutes after a restart." stays. Streamlit Cloud can be slower than this machine. | Wait: the page updates by itself. After 10 minutes, reboot the app. |
| The screen runs out of memory | The app restarts on Streamlit Cloud while the list builds. The build peaks at about 1.1 GB on this machine (measured 7 Dec 2026). Only this screen starts it. | Open the screen once after the merge and watch it. If the app restarts, report it in the chat: the build can then use less memory, or the list stays in the check only. |
| A data change breaks a group | The check: PROBLEM "Groups: … groups with data have no rows", or the list has fewer than 24 rows. | Find the group's input in the check's "Groups" table. |
| A later match changes a group | The check: PROBLEM "Look-ahead … rows differ". | A look-ahead fault. Do not use the list until it is fixed. |
| A lost gameweek | The bar's fold-out and the check list the 20 players and the reason counts. | The largest count is the first place to look. |
