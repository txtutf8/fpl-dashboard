# How it works

This page explains the system in plain words. It shows no code.
Each change to the code also updates this page.

## Overview
The system collects FPL data every 2 hours. It saves the data in this repo on GitHub.
Your computer does not need to be on.

| Part | File | What it does |
|---|---|---|
| Timer | `.github/workflows/collect.yml` | Starts the data collector every 2 hours. |
| Data collector | `src/fpl/collect.py` | Gets data from the FPL website and saves files. |
| Tests | `tests/test_collect.py` | Check the collector with fake data. They do not use the internet. |
| Test timer | `.github/workflows/tests.yml` | Runs the tests after each code change. |
| Data | `data/` | Holds all saved files. Only the collector writes here. |

## The data collector

### Flow
```mermaid
flowchart TD
    A[Timer starts a run<br/>every 2 hours] --> B[Get data from the FPL website]
    B --> C{Deadline in the<br/>next 3 hours?}
    C -- Yes --> D[Save deadline snapshot]
    C -- No --> E
    D --> E{Finished gameweek<br/>with no file?}
    E -- Yes --> F[Save gameweek results]
    E -- No --> G
    F --> G{First run after 03:00 UTC<br/>and no file for today?}
    G -- Yes --> H[Save daily status]
    G -- No --> I
    H --> I{New files?}
    I -- Yes --> J[Save the files to GitHub]
    I -- No --> K[Stop]
    J --> K
```

### Chunks
| Chunk | What it does | Why it is necessary |
|---|---|---|
| Settings | Sets the website address, the data folder, the 3-hour window and the 03:00 UTC time. | All rules are in one place. You change a rule in one line. |
| Get data | Asks the FPL website for data. Tries 3 times if the website does not answer. | The website sometimes fails. A second try often works. |
| Save files | Writes data as compressed files. | Compressed files are approximately 10 times smaller. |
| Deadline check | Finds the next deadline. Says "yes" only in the 3 hours before it. | The snapshot shows the data you had when you made your picks. |
| Gameweek check | Finds finished and checked gameweeks that have no file yet. | Each gameweek is saved once. The first run saved GW1 to GW11. |
| Daily table | Makes one row per player: price, status, news, ownership, FPL's projection. | Shows how prices and injuries change from day to day. |
| Run | Does the three jobs in sequence. Makes a list of what it saved. | Keeps the jobs in a fixed order. |
| Start and report | Starts the run. Writes the list in the log. Reports an error if the website fails. | You can see each result on the GitHub "Actions" page. |

### Rules that protect the data
- A deadline snapshot is saved only before the deadline. After the deadline, it never changes.
- A gameweek file is saved once. The collector never writes it again.
- A daily file is saved once per day. The collector never writes it again.

## The tests
The tests use fake data. They check 9 cases:
- The deadline check says "yes" 2 hours and 3 hours before a deadline.
- The deadline check says "no" earlier than 3 hours, at the deadline, and after it.
- The deadline check says "no" if there is no next gameweek.
- The gameweek check skips saved, unchecked and unfinished gameweeks.
- A full run saves all three file types with the correct contents.
- A second run after the deadline saves nothing new.
- The daily file waits until after 03:00 UTC.

## What can go wrong
| Problem | How you see it | What to do |
|---|---|---|
| The FPL website does not answer | A red cross on the GitHub "Actions" page. GitHub can also send you an email. | Usually nothing. The next run 2 hours later tries again. |
| The FPL website changes its data format | Red crosses on many runs in a row. | Ask Claude to read the log and fix the collector. |
| GitHub starts a run late | The deadline snapshot is missing for a gameweek. | Rare. The 3-hour window gives room for a delay. |
