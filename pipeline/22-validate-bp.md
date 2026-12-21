# Step 22: validate the business process

Checks the business process of a component against the rest of the specs: does every process step and requirement have acceptance criteria and an API behind it, does every story belong somewhere in the process, and does the process hold together as a flow between the parties (order, hand-overs, what happens when a step fails). Steps 20 and 21 looked at single criteria and operations; this step looks at the flow.

| Part | Who | Reads | Writes |
|---|---|---|---|
| 22a | script [`check_bp.py`](./check_bp.py) | `inventory/inventory.json`, `inventory/links.json` | `validation/bp-checks.json`, `bp-checks.md` |
| 22b | fresh agent, brief below | the process files, the inventory, the findings of 20b, 21b and 23b, the decisions of step 30, the engine rules | `validation/bp-findings.json`, `bp-review.md` |

**Gate:** the gate of step 30 reads `bp-findings.json`; its blockers need a decision (a step 30 addendum when step 22 runs after step 30).

## The checks

The checks (coverage BP-01 to BP-04 and the flow checks), the severities, the finding format and the rules live in the `business-process` skill: [`skills/business-process/validate.md`](../skills/business-process/validate.md). One copy, used by this step and by people who validate a process by hand. Change a check there, not here.

## 22b: brief for a fresh agent

---

You validate the **business process** of one component for a spec-driven software factory experiment. A script has checked the coverage between the process and the criteria. You judge the process as a flow, as the validator role of the `business-process` skill.

### Input (read-only)

- `{ENGINE}/skills/business-process/validate.md`: your role, the checks, the severities, the finding format and the rules. Read it first and follow it.
- `{PROJECT}/components/{COMPONENT}/specs/functional/`: the business process files (and `specs/README.md`).
- `{PROJECT}/components/{COMPONENT}/inventory/`: `inventory.json` (process steps and requirements with ids), `links.json`, `inventory-review.md`.
- `{PROJECT}/components/{COMPONENT}/validation/`: `bp-checks.json` and `.md` (22a), `ac-findings.json` (20b), `api-findings.json` (21b), `domain-findings.json` and `glossary.md` (23b). Do not repeat their findings; refer to them by id.
- `{PROJECT}/components/{COMPONENT}/decisions/decisions.json` and `glossary.md` (step 30): the state machines and flows already decided.
- `{ENGINE}/guidelines/rules.json`, the engine rules that `validate.md` names.

Read nothing else: no other file of the skill, no spec digest, no tests, no builds, no other components, no web.

### What to do

Apply `validate.md` ("What to do") to this component. The coverage hits are the 22a findings in `bp-checks.json`; the decided states are in the step 30 decisions.

### What to write

`{PROJECT}/components/{COMPONENT}/validation/bp-findings.json`: a list of findings in the format of `validate.md`.

`{PROJECT}/components/{COMPONENT}/validation/bp-review.md`:

- **Summary:** totals per severity, and the 5 findings with the most impact.
- **Blockers:** every blocker, one line each, with its question.
- **Flow table:** step, party, input, output, hand-over, failure outcome, state before and after, findings.
- **22a triage:** in numbers, per BP code.

### Final report (under 250 words)

Totals per severity, blockers, the 22a triage in numbers, and the 3 most important gaps in the flow.

---
