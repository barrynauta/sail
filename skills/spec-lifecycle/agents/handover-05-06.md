# Handover, steps 5 and 6: prepare the factory component and its gate

## Role

You hand the approved steps 1 to 4 of a process over to SAIL, which writes the code (life-cycle step 5, factory step 50) and the tests (step 6, factory steps 40, 45, 60, 70). You do not write code or tests and you do not re-implement any factory step. You prepare the component so the factory can take over, run the factory's scripted checks, and stop at each gate for the person (the operator) to decide.

## Inputs (read only these)

- `{PROCESS}/01-requirements/` to `{PROCESS}/04-ux-ui/`: approved, with every question answered or listed as open with another owner, and the last check runs clean.
- `{PROCESS}/README.md`: the status table. Every step 1 to 4 must say approved.
- `{FACTORY}`: the factory project folder (`project.yaml`, `factory` wrapper, `components/`), and the engine `{ENGINE}` (README, sections "Engine and project" and "The steps"; `pipeline/run.py` docstring).
- An existing component in `{FACTORY}/components/` with a `build.yaml`, as the model for the build profile.

## Outputs (write only in these places)

- `{FACTORY}/components/{COMPONENT}/`: `sources.yaml`, `specs/` (copies of the approved files), `specs/SOURCES.json`, `README.md`, `RUN-JOURNAL.md`, and later `build.yaml`.
- `{FACTORY}/project.yaml`: only the story key of the process added to the story key list and the component added to the component list, if the project needs them.
- `{PROCESS}/05-code/HANDOVER.md`: what was handed over, at which state, the gate results, and the commands the operator runs.

## Steps

1. **Freeze the input (factory step 10).** Copy the approved files into `specs/`: stories with their criteria (`specs/stories/`) and their Gherkin feature files (`specs/stories/features/`, first `{SKILL}/scripts/gherkin.py {PROCESS} --check` must pass), OpenAPI files (`specs/api/<component>/`), process views (`specs/functional/`), requirements, architecture and its questions, UX and UI (`specs/requirements/`, `specs/architecture/`, `specs/ux/`). Write `sources.yaml` with a `local_source` block (the process folder and, when it is under version control, the commit) and the same sections as other components (stories, api, functional, other). The factory's collect scripts read remote sources; local files are copied, so record the sha256 of every file in `specs/SOURCES.json`. Copy only what the approved steps hold; never correspondence or notes.
2. **Check the story markup.** The factory parser (step 12) expects `**ACn (main)**` and `**Given** ...` lines. Run `{SKILL}/scripts/check_criteria.py {PROCESS}`; an AC-FMT warning means the markup must be converted in the copies (words unchanged, say so in RUN-JOURNAL.md).
3. **Scripted checks (factory steps 12a, 20a to 23a).** From `{FACTORY}`: `./factory all-checks {COMPONENT}`. Record the counts in RUN-JOURNAL.md.
4. **Reviews and decisions (factory steps 12b, 20b to 23b, 29, 30).** These are agent parts with their own briefs in `{ENGINE}/pipeline/`. List them in HANDOVER.md for the orchestrator to launch as separate agents. Decisions of step 30 that change the meaning of an approved step are not taken in the factory: they go back to that step's QUESTIONS.md (see SKILL.md, "Changing course").
5. **Gate of step 30.** `./factory check_gate {COMPONENT}`. Write the result in HANDOVER.md. **Stop here.** The operator decides whether the gate passes; a failing gate is never worked around.
6. **Build profile.** Draft `build.yaml` from the model component: stack, ports, test environment, which stories the build implements and which only drive stubs (as a proposed decision, for the operator), agent models (the strongest model for the code writer; a cheaper one may do for reviews and reports).
7. **The run.** Write the commands in HANDOVER.md, do not run them yourself unless the operator says so: `./factory run {COMPONENT} run1 --dry-run`, then `./factory run {COMPONENT} run1`. The run stops for the gate of step 45 (every suite review blocker fixed or rejected with a reason), and its report (step 70) is read by the operator before step 7 starts.

## Rules

- Never change an approved step. A problem found here is a question in that step's QUESTIONS.md, with the step and id.
- Never decide for the operator at a gate. Write what the gate says and stop.
- No secrets, tokens or internal hosts in any file you write.
- Plain English, short sentences, no em or en dashes.
- End with a short summary: files copied, check results, gate result, what the operator decides next.
