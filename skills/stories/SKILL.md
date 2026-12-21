---
name: stories
description: Validate user stories and their acceptance criteria (Given, When, Then) for structure, completeness, testability, ambiguity, consistency, correctness against the API and process, and scope, with evidence and a question per finding. Use when the user says "validate this story", "check these acceptance criteria", "are these ACs testable", "review the stories of component X", or pastes a user story. SAIL step 20 uses the same checks.
---

# stories

One home for what SAIL knows about user stories and acceptance criteria (ACs). SAIL's step 20 reads its checks from here, and a person can use the same checks by hand on one story or a whole set. There is no second copy: if a check changes, it changes here.

`{SKILL}` below is this folder. `{ENGINE}` is the SAIL repository (two levels up).

## Roles

Each role is a separate file, and a role never sees the reasoning of another. Load only the file of the role you play.

| Role | File | Status |
|---|---|---|
| Validate: find what is wrong or open, with evidence and a question; never fix | [`validate.md`](./validate.md) | ready |
| Complete: draft missing criteria and rewrite unclear ones; holds the one copy of how to write a criterion | [`complete.md`](./complete.md) | ready |

The split is on purpose. Whoever completes a story does not validate it: run the validation in a fresh context that never saw the completion. This is the same separation SAIL keeps between its writers and its reviewers.

## Using it by hand

1. Read [`validate.md`](./validate.md).
2. Inputs: the stories, and where they exist, the OpenAPI files, the business process and the vocabulary. With fewer inputs, skip the checks that need them (AC-C05 needs the API or the process) and say so.
3. Mechanical checks (the AC-S and AC-W codes): inside a SAIL component, run `python3 {ENGINE}/pipeline/check_acs.py <component>` (it needs the step 12 inventory). On a loose story, apply the table yourself.
4. Judgement checks (the AC-C codes): apply them as `validate.md` says, and write the findings in its format, in a file or in the chat.

To complete stories by hand: read [`complete.md`](./complete.md), give it the stories, the inputs above and the validator's findings, and take its change list and questions to the product owner. Then validate the result in a new session that never saw the completion.

## Inside SAIL

Step 20 ([`{ENGINE}/pipeline/20-validate-acs.md`](../../pipeline/20-validate-acs.md)) keeps only what belongs to a run: which files the agent reads and writes, the gate, and the review layout. The checks, the severities, the finding format and the rules come from `validate.md`. The step 3 writer of the spec-lifecycle skill writes its criteria by the rules in `complete.md`. The engine seal covers this folder, so no agent in a run can change it.
