## Result
<!-- One sentence. What does this change do? -->

## What changed
| Chunk | What it does | Why it is necessary |
|---|---|---|
|  |  |  |

## Flow
```mermaid
flowchart TD
    A[Start] --> B[Step]
```

## How we tested it
<!-- Plain words. Which tests ran? What did they check? Did they pass? -->

## What can go wrong
<!-- What can fail? How does it show? What should be done then? -->

## Risks
<!-- Which items in docs/risks.md does this change touch (R1, R2 ...)? Write "None" if none.
     Does it close one? Give the evidence. The risk review closes it, not this pull request. -->

- [ ] Merge check (step 5c): the tests pass, the dry run included (`tests/test_dry_run.py`). Then the change can merge at any time, also just before a deadline.
      Does it touch what the hourly jobs run (collector, loader, model, past seasons, `config/variants.json`, `config/accepted.json`, packages, workflows)? If yes, say so: the dry run is its main test.
- [ ] Does it touch the collector (`src/fpl/collect/`), `.github/workflows/` or `.github/scripts/`? If yes, say so: after the merge the chat starts one real run by hand (Actions › Collect FPL data, then Save projections) and watches it.
