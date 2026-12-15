# Diagrams

The diagrams of the Virtual API Service Builder. They are the abstraction level of the product: the build follows them.

They trace to the requirements, which are inside `virtual-api-service-build-kit.zip` at the top of this repository and are now at v0.91. Each diagram names the version and the sections it was drawn from.

## The list

Drawn one at a time, in this order. A diagram is binding once it is accepted.

| # | Id | Diagram | Status |
|---|---|---|---|
| 1 | DFD-0 | Context diagram | Accepted 2026-12-03 |
| 2 | DFD-1 | Level 1 | Accepted 2026-12-03 |
| 3 | DFD-2.1 | Level 2 of process 1: design the spec | Accepted 2026-12-03 |
| 4 | DFD-2.5 | Level 2 of process 5: validate against the challenges | Accepted 2026-12-03 |
| 5 | DFD-2.6 | Level 2 of process 6: steer the instruction | Accepted 2026-12-03 |
| 6 | FC-1 | Flowchart: can this call go ahead? | Accepted 2026-12-04, as draft 2. Draft 3 of 2026-12-15: stop-steering goes ahead like a read. Not yet accepted |
| 7 | FC-2 | Flowchart: one validation | Accepted 2026-12-15, as draft 3: the first batch goes to its reviewer alone |
| 8 | FC-3 | Flowchart: one prompt-steering run | Accepted 2026-12-03. Draft 2 of 2026-12-15: a run can be stopped. Not yet accepted |
| 9 | UC-1 | Use cases | Accepted 2026-12-03. Draft 2 of 2026-12-15: the use case "Stop the run". Not yet accepted |
| 10 | CD-1 | Class diagram: domain classes | Accepted 2026-12-04, as draft 2. Draft 3 of 2026-12-15: a sixth ending, "Stopped". Not yet accepted |
| 11 | CD-2 | Class diagram: the server's parts | Accepted 2026-12-09, as draft 2. Draft 3 of 2026-12-15: 16 tools, and a run can be stopped. Not yet accepted |
| 12 | ER-1 | Entity-relationship diagram: data model | Accepted 2026-12-04, as draft 3. Draft 4 of 2026-12-15: a sixth ending, "Stopped". Not yet accepted |
| 13 | SD-01 | Sequence: propose and save a spec | Accepted 2026-12-08, as draft 2: the calls carry the order of the fields |
| 14 | SD-02 | Sequence: type in the view, then ask Claude | Accepted 2026-12-03 |
| 15 | SD-03 | Sequence: import challenges | Accepted 2026-12-09, as draft 2: the challenges can come in any form |
| 16 | SD-04 | Sequence: call a service | Accepted 2026-12-09, as draft 2: a note on step 10 |
| 17 | SD-05 | Sequence: validate | Accepted 2026-12-15, as draft 2: the first batch goes to its reviewer alone |
| 18 | SD-06 | Sequence: a validation that runs long | Accepted 2026-12-03 |
| 19 | SD-07 | Sequence: the trainer writes a review standard | Accepted 2026-12-03 |
| 20 | SD-08 | Sequence: start and watch a steering run | Accepted 2026-12-08, as draft 2. Draft 3 of 2026-12-15: a note on stopping a run. Not yet accepted |
| 21 | SD-09 | Sequence: one steering round | Accepted 2026-12-03 |
| 22 | SD-10 | Sequence: release, retire, delete, and a refusal | Accepted 2026-12-08, as draft 2: one note, on a view that a host opens for a refused call |
| 23 | DD-1 | Deployment: what runs where | Accepted 2026-12-15, as draft 4: the worker's keeper, and the graphics card |
| 24 | ST-1 | State diagram: a service | Not drawn |
| 25 | ST-2 | State diagram: a proposal | Not drawn |
| 26 | ST-3 | State diagram: a validation | Not drawn |
| 27 | ST-4 | State diagram: a steering run | Not drawn |
| 28 | FC-4 | Flowchart: where the worker runs | Accepted 2026-12-15 |

**The four state diagrams wait.** The user chose on 2026-12-03 to build first. Until they are drawn, the states and what moves between them are in the requirements: section 6.2 for a service, 7.5 for a proposal, 8.3 for a validation, and 9.7 for a steering run. Diagrams FC-1, FC-2 and FC-3 show the same rules as steps.

## DFD-0: context diagram

![DFD-0, context diagram](DFD-0-context.svg)

## DFD-1: level 1

![DFD-1, level 1](DFD-1-level-1.svg)

## DFD-2.1: level 2 of process 1, design the spec

![DFD-2.1, design the spec](DFD-2.1-design-the-spec.svg)

## DFD-2.5: level 2 of process 5, validate against the challenges

![DFD-2.5, validate against the challenges](DFD-2.5-validate.svg)

## DFD-2.6: level 2 of process 6, steer the instruction

![DFD-2.6, steer the instruction](DFD-2.6-steer.svg)

## FC-1: can this call go ahead?

![FC-1, can this call go ahead?](FC-1-can-this-call-go-ahead.svg)

## FC-2: one validation

![FC-2, one validation](FC-2-one-validation.svg)

## FC-3: one prompt-steering run

![FC-3, one prompt-steering run](FC-3-one-steering-run.svg)

## FC-4: where the worker runs

![FC-4, where the worker runs](FC-4-where-the-worker-runs.svg)

## UC-1: use cases

![UC-1, use cases](UC-1-use-cases.svg)

## CD-1: domain classes

![CD-1, domain classes](CD-1-domain-classes.svg)

## CD-2: the server's parts

![CD-2, the server's parts](CD-2-the-servers-parts.svg)

## ER-1: the data model

![ER-1, the data model](ER-1-data-model.svg)

## SD-01: propose and save a spec

![SD-01, propose and save a spec](SD-01-propose-and-save-a-spec.svg)

## SD-02: type in the view, then ask Claude

![SD-02, type in the view, then ask Claude](SD-02-type-in-the-view-then-ask-claude.svg)

## SD-03: import challenges

![SD-03, import challenges](SD-03-import-challenges.svg)

## SD-04: call a service

![SD-04, call a service](SD-04-call-a-service.svg)

## SD-05: validate

![SD-05, validate](SD-05-validate.svg)

## SD-06: a validation that runs long

![SD-06, a validation that runs long](SD-06-a-validation-that-runs-long.svg)

## SD-07: the trainer writes a review standard

![SD-07, the trainer writes a review standard](SD-07-the-trainer-writes-a-review-standard.svg)

## SD-08: start and watch a steering run

![SD-08, start and watch a steering run](SD-08-start-and-watch-a-steering-run.svg)

## SD-09: one steering round

![SD-09, one steering round](SD-09-one-steering-round.svg)

## SD-10: release, retire, delete, and a refusal

![SD-10, release, retire, delete, and a refusal](SD-10-release-retire-delete-and-a-refusal.svg)

## DD-1: deployment, what runs where

![DD-1, deployment, what runs where](DD-1-deployment.svg)

## How the diagrams are made

Each diagram is a short Python file that places the symbols and writes an SVG picture beside itself. `gane_sarson.py` draws the Gane & Sarson symbols, `flowchart.py` adds the flowchart symbols, `usecase.py` adds the UML use case symbols, `classdiagram.py` adds the UML class symbols, `er.py` adds the tables and the crow's foot marks, `sequence.py` adds the UML sequence symbols, and `deployment.py` adds the UML deployment symbols. To redraw one after a change:

```bash
python3 DFD-0-context.py
```
