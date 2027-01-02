# ADR-002: deployment as life-cycle step 8

Adapted from the Simpl-Open architecture decision template through `skills/spec-lifecycle/templates/ADR.md`.

## 1. Context and scope

### 1.1 Metadata

| Field | Value |
|---|---|
| Id | ADR-002 |
| Title | Deployment as life-cycle step 8 (factory step 90) |
| Author(s) | AI, as the architect's drafting hand |
| Date | 2027-01-02 |
| Status | Proposed. The owner asked for the step and its documentation on 2 January 2027; the table of section 8 is still to be filled in by hand |
| Baseline entries affected | none in a STANDARDS.md; in the engine: `pipeline/90-deploy.md` (new), `sats/*/sat.yaml`, `guidelines/model-routing.yaml`, `pipeline/status.py`, `skills/spec-lifecycle/` |
| Scope | the whole engine |
| Related process steps and requirements | life-cycle steps 7 and 8, factory steps 70 to 90 |
| Related non-functional requirements | operability, portability, recovery |

### 1.2 Problem statement and context

The life cycle ends with documentation (step 7, factory step 80). Nothing shows that a build can be installed outside the stack it was tested in, or that the operator guide is enough to do it. Packaging, upgrade and rollback belong to no step.

### 1.3 Scope and non-scope

Covered: the package, a trial install, the approval, and the hand-over to the real target.

Not covered: running the product in production, monitoring, staged rollout, and the clusters and pipelines of a programme.

## 2. Capability context

| Capability | Description | Related process steps | Importance | Domains affected |
|---|---|---|---|---|
| Package a build | one versioned set of files with digests | 90a | high | operations, security |
| Prove that it installs | a clean environment and the guide only | 90b | high | operations |
| Approve a release | a person approves one exact package | 90c | critical | governance |
| Hand over to the target | by script or by the programme's pipeline | 90d | high | operations, security |

## 3. Decision drivers

| Driver | What is assessed | Evidence |
|---|---|---|
| Functional coverage | does a build install, upgrade and roll back in a clean place | no step checks it today |
| Maintainability | is the operator guide enough | DOC-CHECK.md samples claims against a stack that already runs |
| Security | who holds credentials of a real target | agents hold none today, and that should stay |
| Architectural fit | services and apps differ in package, target and approval | the SAT already holds what differs per type of solution |
| Regulatory alignment | the programme's own release process | Simpl-Open has its own pipeline and stages |
| Cost | time per run, one more environment to maintain | not measured |

### 3.1 Governance check

The owner of the engine decides. A real deployment for a programme is the programme's decision, not SAIL's.

## 4. Considered options

| Option | What it is | For | Against |
|---|---|---|---|
| A. Keep today's situation | the life cycle ends with documentation | no work | nobody knows whether a build installs |
| B. An install test inside step 70 | no new life-cycle step | small | it runs before the documentation exists, so it cannot test the guide |
| C. A step that deploys everywhere itself | SAIL brings every build to its real target | one way for all | needs credentials of a programme and goes around its release process |
| D. A step with the target set by the SAT | package and trial install for all; the real target per type of solution | evidence without new access; follows the SAT design | a trial environment per SAT |

## 5. Comparison

B costs least, but misses half of the value. C fails on security and on the programme's own process. D gives the same evidence as C up to the release candidate, and leaves the last part where it belongs.

## 6. Outcome

### 6.1 Decision

**Proposed: option D**, as life-cycle step 8 and factory step 90, in four parts: package (90a), trial install (90b), approve (90c), deploy and check (90d).

### 6.2 Justification

Deployment comes after documentation, so a fresh agent can install the build with the guide alone. That tests both at once. The SAT sets the target and the level of approval: every part for a Data Space Component, as little as possible for a personal app.

### 6.3 Consequences

- The life cycle has eight steps. The diagrams, the skill, the status command, the Mac app and the slides follow.
- A process folder gets `08-deployment`. Existing processes without it keep working; the status shows the step as not started.
- `dsc` needs a throwaway Linux machine with Kubernetes. The same machine could later hold a code writer that needs Docker, which the sandbox of today does not allow. That is a separate decision.
- `pna` needs a clean macOS image next to the one for the UI tests. That one has system protections switched off for the test tools, so an install there could hide a permission problem.
- The verdict of step 70 does not change, and the bar of the current cycle stays frozen.
- Runs get longer. How much is not known.

### 6.4 Risks

| Risk | Measure |
|---|---|
| The trial differs from the real cluster | DEPLOY-CHECK.md names the version used and the known differences |
| The agent repairs instead of reports | it cannot read the source, and each command outside the guide is marked |
| Another package is deployed than the approved one | the approval names the digest of the manifest; 90d checks it |

### 6.5 Build plan

| # | Step | Done when |
|---|---|---|
| 1 | The brief, the SAT sections, the skill and the documentation (this change) | merged |
| 2 | 90a and 90b by hand on one finished run per SAT | the owner has read both DEPLOY-CHECK.md files |
| 3 | 90a and the environments as scripts | a second run needs no work by hand |
| 4 | 90c and 90d | one release has gone through them |

### 6.6 Open questions

| # | Question | Proposed answer |
|---|---|---|
| 1 | May a failed 90b block a run in the next cycle? | decide after step 2 of the build plan |
| 2 | Who is the release owner of a programme component? | the product owner, until the programme says otherwise |
| 3 | Which Kubernetes version does the trial use? | the one of the programme's clusters |
| 4 | A DMG without notarisation gives a warning on other Macs. Accept it? | yes, and say so in the guide |

## 7. Related initiatives

- [pipeline/80-documentation.md](../../pipeline/80-documentation.md): the guides that 90b follows.
- [docs/ui-vm.md](../ui-vm.md): throwaway Macs.
- [docs/solution-architecture-templates.md](../solution-architecture-templates.md): what a SAT sets per step.

## 8. Approval

| Role | Decision | Date |
|---|---|---|
| owner of the engine | | |
| architect | | |

Only the people named here approve. AI may draft every section; it never fills this table.
