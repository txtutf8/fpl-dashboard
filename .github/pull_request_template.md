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

- [ ] Merge check: does this change touch what the hourly jobs run (collector, loader, model, past seasons, `config/variants.json`, `config/accepted.json`, packages, workflows)? If yes, say so: near a deadline the chat merges only after a dry run of the save job.
