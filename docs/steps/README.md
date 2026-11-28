# Roadmap steps

Each step is a standalone package. You can build it, check it and revise it alone.

## Rules for every step
- **One step = one package.** Each step has its own code folder, its own test folder and its own check.
- **One step = one pull request.** A revision gets a version number, for example step 1.1.
- **Contracts.** A step uses only the **Outputs** of earlier steps, as its file describes them.
  It never uses their inner files or code. So you can rebuild a step and the other steps keep working.
- **Change of outputs.** If a step must change its Outputs, update its file first. Then check each later step that uses them.
- **Done means checked.** A step is done when every line in its "Done when" list is true and its check reports OK.
- **Automated writers only.** Only automated jobs write to `data/`. People and Code sessions never edit it.

## Status
| Step | Name | Status | Package | Check |
|---|---|---|---|---|
| 1 | [Data collector](step-1-collector.md) | Done (v1.1 in review) | `src/fpl/collect/` | `python -m src.fpl.collect.check` |
| 2 | [Data loader](step-2-loader.md) | Next | `src/fpl/load/` | `python -m src.fpl.load.check` |
| 3a | [Team strength](step-3a-teams.md) | Planned | `src/fpl/model/teams/` | `python -m src.fpl.model.teams.check` |
| 3b | [Minutes](step-3b-minutes.md) | Planned | `src/fpl/model/minutes/` | `python -m src.fpl.model.minutes.check` |
| 3c | [Player rates](step-3c-rates.md) | Planned | `src/fpl/model/rates/` | `python -m src.fpl.model.rates.check` |
| 3d | [Points engine](step-3d-points.md) | Planned | `src/fpl/model/points/` | `python -m src.fpl.model.points.check` |
| 4 | [Track record](step-4-record.md) | Planned | `src/fpl/record/` | `python -m src.fpl.record.check` |
| 5 | [Dashboard v1](step-5-dashboard.md) | Planned | `app/` | Open the app; see the step file |

## How the steps connect
```mermaid
flowchart TD
    S1[1 Data collector] --> S2[2 Data loader]
    S2 --> S3a[3a Team strength]
    S2 --> S3b[3b Minutes]
    S2 --> S3c[3c Player rates]
    S3a --> S3d[3d Points engine]
    S3b --> S3d
    S3c --> S3d
    S3d --> S4[4 Track record]
    S2 --> S4
    S3d --> S5[5 Dashboard v1]
    S4 --> S5
```

Steps 3a, 3b and 3c do not depend on each other. You can build them in any order.

## Later steps (after version 1)
Build these only when the Track record shows that version 1 works.
Each one gets its own step file before work starts.

| Step | Name | What it adds | Uses |
|---|---|---|---|
| 6 | Optimizer | Best 11, captain, transfers and chips within FPL rules | 3d |
| 7 | Machine-learning minutes | A better method for step 3b. Same Outputs as 3b. | 2 |
| 8 | Market blend | Polymarket team markets for the next 1–2 gameweeks, blended into step 3a. Weights come from step 4. | 3a, 4 |
| 9 | Other competitions | European and cup xG in EPL terms (ClubElo, FotMob). Adjusts rotation risk (3b) and form (3c). | 2 |
| 10 | Double and blank gameweeks | Predicts double and blank gameweeks from cup schedules | 2 |
| 11 | Dashboard v2 | The later tabs in `docs/design.md`: My team, Transfer plan, Chips & doubles, Other comps, Draft a team, Emergency fix | 6, 9, 10 |

A later step stays only if step 4 shows that it reduces the error. If it does not help within 6 gameweeks, remove it.

## Template for a step file
- **Result:** one sentence.
- **Depends on:** earlier steps.
- **Inputs:** which Outputs of earlier steps it uses.
- **Outputs:** the contract. Tables, columns, files.
- **Package:** folders and files.
- **Done when:** a checklist. Each line is true or false.
- **How to check:** the check command, and what you see.
- **Out of scope:** what this step does not do.
- **How to revise:** what can change without an effect on other steps.
