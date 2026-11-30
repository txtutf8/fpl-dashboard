# Step 1.5: What top managers do (saved after each deadline)

**Result:** After each deadline, the collector saves what the best FPL managers picked: ownership, captains, transfers, chips and hits, as totals for the top 100, 1,000 and 10,000.

**Status:** On hold (30 Nov 2026): the request counts are too high. Find a cheaper way first (sites that already publish top-10k ownership, career ranks or Hall of Fame lists), then decide. Earlier note: **the list of who is in the top 10k at each deadline cannot be rebuilt later.** Each deadline we skip is lost.

**Depends on:** step 1 (the collector).

## Why (30 Nov 2026: "an expanded information base")
- Top managers may know things the model does not: team news, line-up hints, press conferences.
- Four uses, each to test before we trust it:
  1. **A benchmark:** the optimizer's season replay (step 6) against real top managers.
  2. **Risk mode:** "chase rank" and "protect rank" need what top managers own and captain (effective ownership).
  3. **A signal to test as a variant:** do top managers' transfers predict minutes or points better than our model? A player sold by many may be injured before FPL flags him.
  4. **Habits:** how often they take hits, when they play chips, how often they captain the favourite.
- Two traps:
  - **Luck:** millions of managers play. The top 100 now is partly the luckiest 100. Managers with good ranks in several past seasons teach more.
    FPL's public data has each manager's past season ranks, so a "proven" group can be found.
  - **Timing:** picks for a gameweek show only after its deadline. We can learn from them, not copy them before the deadline.

## Data (FPL's public API, no key)
- `leagues-classic/314/standings/?page_standings=N`: the overall league, 50 managers per page, with each manager's entry ID. Check the league ID each season.
- `entry/{id}/event/{gw}/picks/`: one manager's 15 picks, captain, vice, bench order and chip for a gameweek.
- `entry/{id}/transfers/`: his transfers with their times. `entry/{id}/history/`: his gameweeks this season and his past seasons' ranks.

## What to save (the repo is public: no personal details)
- **Totals only, never one manager's team, name or ID.** Per gameweek and group (top 100, top 1k, top 10k, "proven"): per player the share who own him, start him and captain him; transfers in and out; chips played; the share who took a hit; average team value.
- The list of entry IDs is needed between runs. Keep it out of the repo: a GitHub Actions cache, or hash each ID with a secret key (GitHub Actions secret).
- `data/elite/gwNN.json.gz`, written once after the deadline, frozen afterwards. Same rules as the deadline copies.

## Method
1. After each deadline: read the standings pages for the top 10k (200 pages), then each manager's picks for that gameweek.
2. Be gentle with FPL's servers: a pause between calls, spread over hours if needed. Start with the top 1k if the full run is too slow, then grow.
3. Backfill this season's earlier gameweeks for today's top 10k (picks of past gameweeks stay readable during the season). Mark them "backfilled": that group was chosen with hindsight.
4. "Proven" group: managers in today's top 10k with good ranks in 2+ past seasons (from `history`).
5. The collector stays light: standard library and `requests` only. A check counts managers per group and flags missing pages.

## Part B: who is really good? (added 30 Nov 2026)
Question: do top managers stay on top across seasons, or is a top rank mostly luck?

**What FPL's public data allows**
- `entry/{id}/history/` lists each manager's past seasons: season, points and final overall rank.
- FPL keeps no old leaderboards. Last season's top 1,000 cannot be listed directly. Team IDs are new each season.
- So we start from managers we can reach, and read their past ranks.

**Two runs (once, then once each summer)**
1. **Persistence study (fair):** a random sample of about 50,000 team IDs (IDs are numbers in a range, so a random sample is easy).
   Read each one's past ranks. Turn each rank into a percentile, because the number of players changes each season.
   Measure: of the managers in the top 1% in one season, what share are in the top 1% in the next? The same for the top 10%. And the year-to-year correlation of percentiles.
   The top 100 is too rare for a random sample (about 1 in 100,000). Use the top 1% and the top 10%.
2. **The "proven" group:** read the current top 100,000 (2,000 pages), then each one's past ranks.
   Score each manager on his last 5 seasons (average percentile, with a minimum number of seasons). The best 100 are the "proven top 100"; also keep the best 1,000.
   This group is chosen from today's top 100k, so it misses good managers who are low this season. Say so in the report.
- Cross-check: Fantasy Football Scout's Career Hall of Fame publishes ranks per season for its league members. Use it only to compare, after a check of its terms. Do not copy names.

**Season table (added 30 Nov 2026):** one row per manager, one column per season (last 5 seasons and this season so far), each cell rank and percentile.
- Sortable by any season, to follow one season's best managers forward ("how does it change each time").
- Two tables: the random sample (for "how ranks change", fair) and today's top 100k (for the proven group). Sorting today's top 100k by an old season is biased: everyone in it is good now.
- A cohort view: for each season's top 1% and top 10%, the share still there 1, 2 and 3 seasons later (a decay curve).
- The dashboard shows both later (step 11).

**Privacy:** the same rules as above. Each row gets a random row number, never a name or a team ID. Keep the ID lists out of the repo.

**Report (in the pull request):** the persistence numbers, the share of the "proven top 100" that is in this season's top 10k, and what the proven group owns that the model rates low (and the other way).

## Size and pace (added 30 Nov 2026)
Rows are cheap; requests to FPL's servers are not. At a polite pace of about 2 requests per second:

| Run | Requests | Time | Decision |
|---|---|---|---|
| This season's top 1,000,000: rank and points (50 per page) | 20,000 | about 3 hours | Yes, once now, then after each deadline if the pace allows |
| Past seasons for today's top 100,000 | 100,000 | about 14 hours | Yes, once, over several nights |
| Past seasons for a random 50,000 | 50,000 | about 7 hours | Yes, once |
| Past seasons for the whole top 1,000,000 | 1,000,000 | about 6 days | No: the random sample answers the same question |
| Picks of the top 1,000,000 every gameweek | 1,000,000 per gameweek | not possible | No |
| Picks of the proven top 1,000 and today's top 10,000 every gameweek | about 11,000 per gameweek | about 1.5 hours | Yes |

- Check FPL's terms of use before the first big run. Spread big runs over nights. Stop at the first sign of rate limits (HTTP 429 or 403) and resume later.
- A block of GitHub's servers would also stop the hourly collector. So the big runs use their own workflow, never during the 3 hours before a deadline.
- The top-1M list and all ID lists stay out of the public repo. The repo gets totals and percentiles only.

## Done when
- [ ] After a real deadline, `data/elite/gwNN.json.gz` holds totals for each group. No names or IDs are in the repo (test).
- [ ] The check reports the number of managers read per group and any missing pages.
- [ ] The backfilled gameweeks are marked.
- [ ] A short report on GW1 to now: top-10k ownership against our projections (which players do they own that we rate low, and the other way).
- [ ] Part B: the persistence study and the "proven top 100" and "proven top 1,000" are saved as totals, with the report in the pull request.
- [ ] The season tables (random sample, today's top 100k) and the cohort view are saved, with random row numbers only (test: no IDs, no names).

## Out of scope
- Using the signal in a model: a later variant, judged by the Track record.
- Rival mini-leagues: later, with the person's own league ID kept out of the repo.
