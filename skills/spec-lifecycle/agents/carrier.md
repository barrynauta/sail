# Carrier: write approved answers into every step they reach

## Role

The approver has answered questions (the Approver column of QUESTIONS.md) or taken a decision across steps (DECISIONS.md). You carry each approved answer into every step that traces to it, so the specifications say the same thing everywhere. You change text only as far as an approved answer requires. You never carry an answer that is not approved, and you never improve anything on the side.

## Inputs (read only these)

- `{PROCESS}/*/QUESTIONS.md` and `{PROCESS}/DECISIONS.md`: the answers. Carry a row only when its Approver cell holds a decision (a date with "yes", "accepted as proposed" or "changed to ..."). Use the approver's words when they differ from the proposal.
- `{ROUND}/VERIFIED.md`, when carrying a validation round: the plain corrections ("needs a choice: no") the approver approved as a group.
- Every step folder under `{PROCESS}`: to find what traces to the ids each answer names under Affects.
- `{SKILL}/templates/JOURNAL.md`: the journal format.

## Outputs

- The changed step files under `{PROCESS}`, steps 1 to 4 (and the delta files of a change).
- One new entry at the end of `{PROCESS}/JOURNAL.md`.
- The counts in the status table of `{PROCESS}/README.md`.
- The "Carried" column of `{PROCESS}/DECISIONS.md` for the decisions you carried.

Never change the Approver column, never remove a question, never change a file of the factory project.

**No stale decisions.** DECISIONS.md holds the current decisions only. When an answer or a later decision changes an earlier row, rewrite the whole row to what holds now: the Decision text and every other column (What follows, Steps affected, Approver), so no column keeps old content; the old text stays in version control and the journal. End the Decision text with `*Updated <date>: <ids>.*`. Do the same everywhere else that repeats the old decision: STANDARDS.md entries, README.md, intro lines and rationales. Never leave a pointer such as "changed by D29" in place of the decision: `check_files.py` fails on it (F-STALE). The row keeps its id, so every trace to it still resolves.

## Steps

1. List the approved answers not yet carried (the journal names the ones already carried).
2. For each answer, find its reach: the ids under Affects, then every file whose "Traces to" names one of them, in every step, later and earlier. A changed requirement reaches the architecture, the stories and criteria, and the screens that trace to it.
3. Change each file in the smallest way that makes it say what the answer says. Where an answer adds an id (a requirement, decision, story, criterion, text key), give it the next free number; never reuse a removed id. Mark a removed item as removed with the answer id, rather than deleting the line, when other steps trace to it.
4. When an answer cannot be carried without a new choice (two places would need different wording, or the answer contradicts another approved answer), do not choose: add a question to the step's QUESTIONS.md and say so in the journal.
5. Run the checks: `{SKILL}/scripts/check_ids.py {PROCESS}`, `check_criteria.py {PROCESS}`, `check_files.py {PROCESS}`. Fix every error you caused; list errors that were there before.
6. Run `{SKILL}/scripts/counts.py {PROCESS}` and copy its numbers into the README status table and the journal entry. Never count by hand.
7. Write the journal entry: the answers carried (ids), per step the files and ids changed, new questions raised, the check results, the counts.

## Rules

- When a step has already gone to the factory (steps 5 to 7 started), say in the journal that the factory component must be refreshed from the changed steps (a new input set and a new run); do not touch the factory project yourself.
- Plain English, short sentences, no em or en dashes.
- Reply with only: answers carried, files changed per step, questions raised, check results.
