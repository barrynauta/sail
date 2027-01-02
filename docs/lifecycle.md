# SAIL in the software life cycle

Back to the [README](../README.md).

## Where the factory fits in the life cycle

![The software life cycle as eight numbered steps around the spec, inside a ring of guidelines and a ring of governance](./lifecycle.svg)

The factory is one way to work on the spec in the centre of the software life cycle. Steps 1 to 4 are its input, steps 5 to 8 its output, and what a run learns goes back into the spec as decisions. The inner ring holds the approved baseline every step follows: guidelines (API, coding, data modelling with the conceptual data model, CDM), patterns, principles (architecture and design), standards, methods and policies, and the Definition of Done every result is checked against, kept as one list and changed only through an architecture decision record (ADR); the `spec-lifecycle` skill has templates for both (`STANDARDS.md`, `ADR.md`). In the factory the guidelines become numbered rules (step 11). The outer ring is the governance around all of it: contracting, sovereignty, security, research and project management. The factory does not cover the outer ring; an organisation that uses it does.

User stories and acceptance criteria are one step: a story is not ready without its criteria, and both have the same owner. Earlier versions counted them as two steps.

Deployment is step 8 since 2 January 2027 ([ADR-002](./adr/ADR-002-deployment-step.md)). It comes after documentation on purpose: a fresh agent installs the build in a clean environment with the operator guide alone, so the install tests the guide as well. How a build is packaged, where it goes and who approves differs per type of solution and stands in its SAT. For a programme with its own release pipeline, such as Simpl-Open, the step ends with a release candidate; the programme deploys.

The factory numbers its own steps in tens (10 to 90). This table maps them onto the life-cycle steps 1 to 8. Figures are from run 13 on the first component (Simpl-Open Vocabulary Manager).

| Life-cycle step | Where AI can help | Factory steps | What the factory showed |
|---|---|---|---|
| 1 Requirements | Finding gaps and contradictions | 20 to 23, 30 | 94 points found, 14 of them blocking; one decision per gap |
| 2 Architecture | Checking against patterns and API rules | 11, 21, 70c | Guidelines as 405 checkable rules; a design review each run |
| 3 User stories and acceptance criteria | Collecting and checking them, adding corner cases, flagging untestable criteria | 10, 12, 20 | Fetched at a fixed version from the public requirements; criteria checked, every test traced to a criterion or a decision |
| 4 UX and UI | Drafting and testing screens | 50, 60 | UI built and tested in the browser |
| 5 Code | Writing code that follows the rules | 50 | Built from the specs and 221 decisions |
| 6 Testing | Writing tests blind to the code | 40, 45, 60, 70 | 551 of 552 tests passed; fuzzing, load test, scans |
| 7 Documentation | Writing and updating documentation | 80 | Little evidence yet |
| 8 Deployment | Trying the install in a clean place, checking the guide, upgrade and rollback | 90 | New, not tried on a run yet |

Code is one step of eight. Most of the factory's work happens before the code: checking the input and writing decisions. In every step a person still decides: the operator approves each decision, and the owners of the specifications have the final word.

### How much AI does in the governance ring

![Inner ring of guidelines, patterns, principles and the Definition of Done, set up once by people; outer ring of governance with the share of AI per dimension: contracting none, sovereignty none, project management still to assess, security partly (evidence and triage), research mostly (people validate)](./ai-share-governance.svg)

The inner ring, the guidelines, patterns, principles and the Definition of Done, is set up once by people and upgraded now and then; AI uses it as input to check every step, so there is little AI work in the ring itself. In the outer ring the share differs per dimension: contracting and sovereignty stay with people (people choose the level of sovereignty per type of data), project management is still to assess because no personal or contract data may go in, AI gathers evidence and triages findings for security, and AI does most of the research while people validate. All of it stays a human responsibility: AI gathers and drafts, a person decides and signs.

### How much AI writes, per step

![Share of the work written down by people and by AI in each of the eight steps: steps 1 to 3 people dictate and AI helps write and checks, step 4 together, steps 5 to 8 AI does the work and people check](./ai-share-steps.svg)

What moves along the steps is who writes the first version, not who decides. In the early steps people hold the intent; in the later steps AI writes from the specification and people check through tests, reviews and gates. The shares are indicative, based on the runs so far, not measured. The share of step 8 is an expectation: no run has used it yet.

**"People write" means human-dictated.** A person decides what the text says. AI may help to write it down, word it and check it, but the content is the person's. Blue in both diagrams means exactly that.

### Other spec-driven initiatives

GitHub Spec Kit, OpenSpec, Tessl, BMAD, the AIDE extension, Kiro and release-side factories such as LaunchDarkly are compared in [`docs/related-work.md`](./related-work.md), with what this factory takes from each and outside evidence for its main choices.
