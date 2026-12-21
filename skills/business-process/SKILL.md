---
name: business-process
description: Validate a business process as a flow against its user stories, acceptance criteria, API and decided states: coverage, step order, parties and hand-overs, failure paths and abuse of flows that cost another party, with evidence and a question per finding. Use when the user says "validate this business process", "check this process flow", "does the process match the stories", "review the BP of component X", or pastes a textual business process. SAIL step 22 uses the same checks.
---

# business-process

One home for what SAIL knows about checking a textual business process. SAIL's step 22 reads its checks from here, and a person can use the same checks by hand on one process. There is no second copy: if a check changes, it changes here.

`{SKILL}` below is this folder. `{ENGINE}` is the SAIL repository (two levels up).

## Roles

Each role is a separate file, and a role never sees the reasoning of another. Load only the file of the role you play.

| Role | File | Status |
|---|---|---|
| Validate: find what is wrong or open in the flow, with evidence and a question; never fix | [`validate.md`](./validate.md) | ready |

Whoever writes or rewrites a process does not validate it: run the validation in a fresh context that never saw the writing. This is the same separation SAIL keeps between its writers and its reviewers.

## Using it by hand

1. Read [`validate.md`](./validate.md).
2. Inputs: the process, and where they exist, the stories with their criteria, the OpenAPI files, the decided states (a state machine or decision log) and findings of earlier checks on the same specs. With fewer inputs, skip the checks that need them (order against states needs the decided states; BP-02 needs the API) and say so.
3. Coverage checks (BP-01 to BP-04): inside a SAIL component, run `python3 {ENGINE}/pipeline/check_bp.py <component>` (it needs the step 12 inventory and links). On a loose process, apply the table yourself.
4. Flow checks: apply them as `validate.md` says, and write the findings in its format, in a file or in the chat.

## Inside SAIL

Step 22 ([`{ENGINE}/pipeline/22-validate-bp.md`](../../pipeline/22-validate-bp.md)) keeps only what belongs to a run: which files the agent reads and writes, the gate, and the review layout. The checks, the severities, the finding format and the rules come from `validate.md`. The engine seal covers this folder, so no agent in a run can change it.
