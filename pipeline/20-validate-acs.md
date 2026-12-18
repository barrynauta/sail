# Step 20: validate the acceptance criteria

Checks every live acceptance criterion from the step 12 inventory, per AC id. The output is two things: findings for the spec owners (collected in step 29), and the list of **blockers** that step 30 must decide before anything is built. A blocker left open is a guess by the test writer and the code writer, and two writers guess differently.

Two parts:

| Part | Who | Reads | Writes |
|---|---|---|---|
| 20a | script [`check_acs.py`](./check_acs.py) | `<component>/inventory/inventory.json` | `<component>/validation/ac-checks.json`, `ac-checks.md` |
| 20b | fresh agent, brief below | `<component>/specs/`, `<component>/inventory/`, `<component>/validation/ac-checks.*` | `<component>/validation/ac-findings.json`, `ac-review.md` |

**Gate:** step 30 starts only when every blocker of 20b has a decision row or is marked as accepted risk.

## The checks

The checks, their codes, the severities, the finding format and the rules live in the `stories` skill: [`skills/stories/validate.md`](../skills/stories/validate.md). One copy, used by this step and by people who validate stories by hand. Change a check there, not here.

## 20b: brief for a fresh agent

---

You validate the **acceptance criteria** of one component for a spec-driven software factory experiment. A script has already done the mechanical checks. You do the checks that need judgement, as the validator role of the `stories` skill.

### Input (read-only)

- `{ENGINE}/skills/stories/validate.md`: your role, the checks, the severities, the finding format and the rules. Read it first and follow it.
- `{PROJECT}/components/{COMPONENT}/specs/`: stories, OpenAPI files, business processes, `README.md`.
- `{PROJECT}/components/{COMPONENT}/inventory/`: `inventory.json` (every AC with its id and clauses), `links.json` (AC to operation and to process requirement), `inventory-review.md` (coverage lists and the vocabulary with word pairs).
- `{PROJECT}/components/{COMPONENT}/validation/ac-checks.json` and `ac-checks.md`: the mechanical findings of step 20a.
- `{ENGINE}/guidelines/rules.json`, the engine rules, for AC-C07.

Read nothing else: no other file of the skill, no spec digest, no tests, no builds, no findings of earlier runs, no other repositories, no web.

### What to do

Apply `validate.md` ("What to do") to this component. The mechanical hits are the 20a findings in `ac-checks.json`.

### What to write

`{PROJECT}/components/{COMPONENT}/validation/ac-findings.json`: a list of findings in the format of `validate.md`.

`{PROJECT}/components/{COMPONENT}/validation/ac-review.md`:

- **Summary:** totals per check and severity, and the 5 findings with the most impact on a build.
- **Blockers:** every blocker, one line each, with its question. This is the list step 30 has to close.
- **Per story:** a short table per story: AC id, findings (ids), severity.
- **Cross-story:** consistency findings (AC-C04) together.
- **20a triage:** per 20a code, how many hits were real and how many harmless, with one example of a harmless one.
- **Coverage:** the stories with the most and the fewest findings, and the operations or process requirements that no AC covers (from the links), as a reminder, without repeating step 12b.

### Final report (under 300 words)

Totals per check and severity, the number of blockers, the top 5 findings, and the 20a triage in numbers.
