# Step 1.5: What top managers do (saved after each deadline)

**Result:** After each deadline, the collector saves what the best FPL managers picked: ownership, captains, transfers, chips and hits, as totals for the top 100, 1,000 and 10,000.

**Status:** Planned (30 Nov 2026). Build soon: **the list of who is in the top 10k at each deadline cannot be rebuilt later.** Each deadline we skip is lost.

**Depends on:** step 1 (the collector).

## Why (30 Nov 2026: "an expanded information base")
- Top managers may know things the model does not: team news, line-up hints, press conferences.
- Four uses, each to test before we trust it:
  1. **A benchmark:** the optimizer's season replay (step 6) against real top managers.
  2. **Risk mode:** "chase rank" and "protect rank" need what top managers own and captain (effective ownership).
  3. **A signal to test as a variant:** do top managers' transfers predict minutes or points better than our model? A player sold by many may be injured before FPL flags him.
  4. **Habits:** how often they take hits, when they play chips, how often they captain the favourite.
- Two traps:
  - **Luck:** about 11 million managers play. The top 100 now is partly the luckiest 100. Managers with good ranks in several past seasons teach more.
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

## Done when
- [ ] After a real deadline, `data/elite/gwNN.json.gz` holds totals for each group. No names or IDs are in the repo (test).
- [ ] The check reports the number of managers read per group and any missing pages.
- [ ] The backfilled gameweeks are marked.
- [ ] A short report on GW1 to now: top-10k ownership against our projections (which players do they own that we rate low, and the other way).

## Out of scope
- Using the signal in a model: a later variant, judged by the Track record.
- Rival mini-leagues: later, with the person's own league ID kept out of the repo.
