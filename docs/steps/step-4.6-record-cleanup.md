# Step 4.6: The record, automatic and fair

**Result:** three small fixes, so the record reads right with no check by hand. The bar's captain rule is worked out by the code, each trader's bank shows next to its points, and last week's points include FPL's automatic substitutions.

**Status:** Built (6 Dec 2026). The first step after the lean build. Not on the hourly jobs' path: `src/fpl/record/`, `src/fpl/team/`, `config/bar.json` and `app/` only.
Done after Week's last week matches the FPL app (watch list, "Last week against the FPL app (step 4.6)"). Eleven changes to accept: `docs/how-it-works.md`, "Step 4.6".

**Depends on:** step 4.2 (the scoreboard's captain table, `config/bar.json`), step 6a.1 (`src.fpl.record.model_team`: the score and `auto_subs`), step 1.8 (your picks, read live), step 4.5.1 (the projection under the points), step 11.1c (Record lean: the ring, the Model team row), step 11.1d (Week lean: the pill and its "Last week" card). Only their Outputs.

**Decided 6 Dec 2026** (`docs/design.md`, "The finished version"): the record runs by itself. The bar's verdict on main (GW13 to GW18) must show on Record in early January with no rule checked by hand.

## Why
1. **The captain rule.** The bar has three rules per gameweek and one total rule: over GW13 to GW18, our captain total is at least FPL's. Step 4.2's reader tests only the per-gameweek rules. Today the chat checks the total rule by hand after GW18 (`config/bar.json`, `_total_rule_checked_by_hand`).
2. **The traders' banks (risk R21).** The FPL-numbers team left £12.9m in the bank at GW14; the model team left £0.0m. Decision (6 Dec 2026): no change to the FPL-numbers team. Points are the goal, and the money can still buy players later. But a lead that comes from money left unspent says little about the projections. So each team's bank shows next to its points.
3. **Automatic substitutions.** In FPL, when a starter plays 0 minutes, FPL brings on the first bench player who played, and counts his points. Week's pill ("GW14 · N pts") and its "Last week" card add up the 11 as picked. So when a starter misses a match, our number is lower than the FPL app's. The card says so today; this step makes the number equal.

## Three chunks

### 1. The captain rule in the bar (sphere 3: `src/fpl/record/scoreboard.py`; `config/bar.json`)
- `config/bar.json` gets the total rule as data. Write it exactly as below. The rule's meaning does not change (decided 30 Nov 2026, before the GW13 results); only the check by hand goes.
  ```
  "total_rules": [
    {"name": "Captain total at least FPL's", "measure": "captain", "against": "fpl", "test": "matches_or_beats",
     "over": "first_gameweek to last_gameweek"}
  ]
  ```
  Remove `_total_rule_checked_by_hand`. Add `"changed_on": "2026-12-06"` and one line in `_about`: "6 Dec 2026 (step 4.6): the captain total rule is read from total_rules; its meaning is the rule of 30 Nov 2026."
- "Our captain" and "FPL's captain" keep step 4.2's meaning: real points × 2 of the number 1 of each ranking (main's file and FPL's `ep_next`). It is not the model team's captain.
- A gameweek with results and no saved or scored rebuilt file: our captain counts 0 points (the per-gameweek rules already count it as a fail).
- **The verdict:** PASS when at least `gameweeks_needed` gameweeks pass and every total rule passes. FAIL when it can no longer pass. OPEN before that. The per-gameweek rules are unchanged.
- The step 4 check: one line per total rule ("Captain total, GW13 to GW18: ours 16, FPL's 20 after 1 of 6 gameweeks") and the verdict line. INFO, not PROBLEM (step 4.2's rule: pass or fail is a decision, not a fault).
- Record's ring (step 11.1c): one line under the ring with the captain totals so far and the verdict word. Use the ring's own words and colours; no new card.

### 2. Each trader's bank (sphere 3: `src/fpl/record/model_team.py`; Record's Model team row)
- The score gives each team's bank after its newest file (the file's `bank`; after a Free Hit, `returns_to`'s bank).
- Record's Model team row: "Bank £0.0m" next to each team's total. The open row also shows the bank per gameweek.
- The step 3d check (it lists the model team files): one INFO line per team with its bank.

### 3. Last week's points with FPL's automatic substitutions (`src/fpl/team/`, `app/`)
- Source: FPL's picks answer for the gameweek (step 1.8 reads it) has `automatic_subs` (`element_in`, `element_out`). Keep these two fields when step 1.8 cuts the answer. Nothing else is kept.
- For a finished gameweek (FPL has checked it): the 11 after FPL's own `automatic_subs`. If FPL gives none and a starter played 0 minutes, use `src.fpl.record.model_team.auto_subs` (FPL's rule: bench order, keeper for keeper, a valid formation) on the saved results.
- The multipliers follow FPL, as the model team's score does: captain × 2; the vice × 2 when the captain played 0 minutes; Triple Captain × 3; Bench Boost counts all 15.
- Step 4.5.1's projection line follows the same 11: a substitute's saved projection replaces the starter's.
- During a live gameweek: no substitutions (FPL makes them at the end), as today, with today's provisional note.
- The note "does not apply FPL's automatic substitutions" goes from the card when the subs are applied.

## Done when
- [x] `config/bar.json` holds `total_rules` exactly as above; `_total_rule_checked_by_hand` is gone.
- [x] Tests (hand-made tables): the verdict for a pass, a fail, an open bar, a gameweek with no file, and a tie on the captain total (a tie passes: "at least").
- [x] The step 4 check on real data prints the captain total line (GW13: ours 16, FPL's 20, 1 of 6 gameweeks) and an OPEN verdict.
- [x] Record shows the captain line under the ring, and each team's bank on the Model team row. A test checks both, and a test checks that the bank equals the newest file's.
- [x] Week's last week: a test with a hand-made finished gameweek where a starter played 0 minutes gives FPL's total, once from FPL's `automatic_subs` and once from the fallback rule. Fake FPL answers only (`tests/team/fake_fpl.py`); no real team ID.
- [x] Screenshots at 390 px: Record's ring with the captain line, the Model team row open, Week's "Last week" card with a substitution.
- [x] `docs/how-it-works.md` has a "Step 4.6" section; the status table and `CLAUDE.md` are updated. All tests pass (`-n auto --dist loadfile`).
- [ ] Week's "Last week" equals the FPL app's points after a finished gameweek with a substitution (watch list, "Last week against the FPL app (step 4.6)").

## How to check
- `python -m src.fpl.record.check`: the captain total line and the verdict.
- `python -m src.fpl.model.points.check`: one bank line per model team.
  Built: the bank lines are in the step 4 check, `python -m src.fpl.record.check` (change to accept 1: the step 3d check is on the hourly jobs' path, and sphere 2 cannot import sphere 3's score).
- After the next finished gameweek: Week's "Last week" against the FPL app (watch list, "Your team against the FPL app").

## What can go wrong, and how it shows
- FPL leaves `automatic_subs` empty for a finished gameweek: the fallback rule applies. A test covers it. If FPL's own rule differs from ours, the number differs from the FPL app's: the watch-list check shows it.
- A captain in a blank gameweek (his club does not play): he scores 0, as FPL counts it. The total rule uses step 4.2's captain table, which already handles it.
- The bar's six gameweeks include a rebuilt file: the captain comes from the rebuilt file, as the per-gameweek rules do.

## Risks
- R4 and R5 (the bar): the same rule, worked out by the code. The meaning does not change.
- R21: this step file says why the FPL-numbers team keeps its money, and the bank shows next to the points (R21's "Done when").
- R7: Week's last week against the FPL app after the next finished gameweek.

## Edge cases (read groups D and E of `docs/edge-cases.md`; add new ones)
- A starter and the first bench player both play 0 minutes: the next bench player who played comes on.
- The keeper plays 0 minutes: only the bench keeper can replace him.
- A substitution would break the formation (fewer than 3 defenders, 2 midfielders or 1 forward): FPL skips that bench player.
- The captain and the vice both play 0 minutes: no player gets × 2.
