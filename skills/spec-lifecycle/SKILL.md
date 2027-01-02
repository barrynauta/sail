---
name: spec-lifecycle
description: Run a new process or component through the eight steps of the software life cycle (requirements, architecture, user stories and acceptance criteria, UX and UI, code, testing, documentation, deployment) with templates, writer agents, script checks, independent reviewer agents, a verifier, approver decisions and a carrier that writes approved answers into every step. Steps 5 to 8 hand over to SAIL. Use when the user says "write a spec for a new process", "run the life cycle", "spec-lifecycle", "validate step N", "carry the decisions", or wants a new process specified step by step with people approving each step.
---

# spec-lifecycle

Takes a new process from dictated requirements to a built, tested, documented and deployable component, one life-cycle step at a time. People decide in every step; AI drafts, checks and reviews. Steps 1 to 4 are written here. Steps 5 to 8 are run by SAIL (this repository's `pipeline/`); this skill hands over to it and does not re-implement it.

`{SKILL}` below is this folder. `{ENGINE}` is the spec-factory repository (two levels up). `{PROCESS}` is the folder of one process. `{PRINCIPLES}` is the architecture principles file (`principles:` in `lifecycle.yaml`, default `PRINCIPLES.md`, optional). `{STANDARDS}` is the approved baseline (`standards:` in `lifecycle.yaml`, default `{PROCESS}/STANDARDS.md`). `{SAT}` is `{PROCESS}/SAT.md`, the process's solution architecture template, and `{RULES}` is `{PROCESS}/RULES.md`, its guideline rules (both from step 4 of the set-up). `{FACTORY}` is a factory project folder (see the engine README, "Engine and project").

## When to use

- A new process or component must be specified from scratch, with an approver per step.
- An existing step must be validated again ("validate step 3"), or approved answers must be carried ("carry the decisions").
- A change to a component that already has specifications: write it as a delta (see "Changes to existing components").

Not for: a quick code change, a single review of one file, or running a factory build on specifications that already exist (use `./factory run` directly).

## Setting up a process

1. Make `{PROCESS}` with the step folders `01-requirements`, `02-architecture`, `03-stories`, `04-ux-ui`, `05-code`, `06-testing`, `07-documentation`, `08-deployment`, `validation`.
2. Copy from `{SKILL}/templates/`: `lifecycle.yaml` (set the id prefixes), `README-step.md` as `README.md`, `JOURNAL.md`, `DECISIONS.md`. Clear the examples.
3. Point to the approved baseline: copy `STANDARDS.md` and `PRINCIPLES.md` and fill them in, or set `standards:` in `lifecycle.yaml` to the programme's list. Make an `adr/` folder for the ADRs (template `ADR.md`). See "The approved baseline" below.
4. Name the solution architecture template: `sat` and `channels` in `lifecycle.yaml` (the SATs are in `{ENGINE}/sats/`: `dsc`, the Data Space Component SAT, with channel `web`; `pna`, the Personal App SAT, with channels `macos` and `cli`). Every process must name one. The SAT is laid out along the life cycle: per step the writer brief, templates and inputs, the UI channels for step 4, the NFRs that need a target, the reviewer lenses and the factory steps. Adjust the rules if needed: the `rules` section of `lifecycle.yaml` names the engine rule packs the process takes (default: the SAT's) (`core` for any solution, `services` for service-based ones; `{ENGINE}/guidelines/packs.yaml`), single engine rules it leaves out, each with a reason, and its own rules files. Run `scripts/sat.py {PROCESS}`: it writes `SAT.md` and `RULES.md`; run it again after every change. Each step uses the writer, templates and inputs `SAT.md` names for it, and each validation uses the UX lens of each channel; with several channels, step 4 writes one subfolder per channel. Writers and reviewers apply and cite only the rules in `RULES.md`; a rule that is not there is never a finding. 5. Name the approver of each step in README.md by role. Write the first journal entry: purpose, scope, inputs allowed.

Inputs are limited to what people dictate, approved earlier steps, the approved baseline (STANDARDS.md and its ADRs), the programme's public architecture and component notes. Never correspondence, meeting notes or contract material.

## The approved baseline: standards, methods and ADRs

Before step 1, the process has an approved list of what every step must follow: architecture principles (`PRINCIPLES.md`, TOGAF format: name, statement, rationale, implications; for example an adopted EIF set), guidelines (API, coding, data modelling with the conceptual data model, CDM), patterns and the reuse catalogue, standards (interoperability, accessibility, notation, error format), methods (criteria in Given, When, Then), approaches (specification levels, delta specs) and policies (licences, which data goes to which model). It is the inner ring of the life cycle. Template: `templates/STANDARDS.md`.

- **Set up once, by people.** The owner of each entry approves it. The list is shared by all processes of a programme; a process points to it in `lifecycle.yaml` (`standards:`).
- **Used in every step.** Writers cite the entries (`STD-..`) they apply. Reviewers check against them: a departure without an approved ADR is a blocker, a cited entry that does not exist is a major.
- **Changed only through an ADR.** Adopting, changing, deviating from or retiring an entry is an architecture decision record in `adr/`, written with `templates/ADR.md` (adapted from the Simpl-Open ADR template, MADR based): capabilities first, drivers including data model fit, at least two options, the change to the list, and approval by the entry's owner. A writer that needs something the list does not hold proposes an ADR in its QUESTIONS.md; it never uses it silently.
- **Step 2 is where most ADRs start**, but any step can raise one. An approved ADR is carried like any decision: into STANDARDS.md and into every step it reaches.

## The eight steps

| Step | Who writes | Approver | Writer brief | Output | Template |
|---|---|---|---|---|---|
| 1 Requirements | people dictate, AI helps write down and checks | business owner | `agents/writer-01-requirements.md` | `01-requirements/` REQUIREMENTS.md, QUESTIONS.md (Q) | `01-requirements.md` |
| 2 Architecture | AI drafts against patterns and API rules | architect | `agents/writer-02-architecture.md` | `02-architecture/` ARCHITECTURE.md, bp views, `openapi/`, QUESTIONS.md (A) | `02-architecture.md`, `openapi-skeleton.yaml` |
| 3 User stories and acceptance criteria | people dictate stories and main criteria, AI adds corner cases | product owner | `agents/writer-03-stories-and-criteria.md` | `03-stories/` one file per story with its criteria, README.md, QUESTIONS.md (S, C) | `03-story.md` |
| 4 UX and UI | AI and the designer together | designer | `agents/writer-04-ux-ui.md` | `04-ux-ui/` SCREENS, TEXTS, texts.json, NAVIGATION, PATTERNS, wireframes, QUESTIONS.md (U) | `04-screens.md`, `texts.json` |
| 5 Code | AI (factory step 50) | operator at the gates | `agents/handover-05-06.md`, then `{ENGINE}/pipeline/50-code-writer.md` | factory component and run; `05-code/HANDOVER.md` | |
| 6 Testing | AI (factory steps 40, 45, 60, 70) | operator at the gates | `agents/handover-05-06.md`, then the factory briefs | the run's report; `06-testing/README.md` | |
| 7 Documentation | AI (factory step 80) | document owner | `agents/writer-07-documentation.md`, which launches `{ENGINE}/pipeline/80-documentation.md` | `07-documentation/` guides and DOC-CHECK.md | `07-docs-check.md` |
| 8 Deployment | AI tries the install (factory step 90b); scripts or the programme deploy | release owner | `agents/writer-08-deployment.md`, which launches `{ENGINE}/pipeline/90-deploy.md` | `08-deployment/` INSTALL-LOG.md and DEPLOY-CHECK.md | `08-deploy-check.md` |

User stories and acceptance criteria are one step: a story is not ready without its criteria, and both have the same owner.

**"People write" means human-dictated.** A person decides what the text says. AI may help to write it down, word it and check it, but the content is the person's. In steps 1 and 3 the writer agent works from the person's dictation (`{DICTATION}`: notes, a transcript, or text in the prompt) and never adds content of its own; what is missing becomes a question.

**Who approves what.** Each step's approver answers that step's QUESTIONS.md (the Approver column) and approves the step in the README status table. Nobody else fills the Approver column: not the writer, not a reviewer, not the carrier, and not the session that runs this skill. A decision that changes more than one step goes into DECISIONS.md with the approver of each step it reaches.

**The governance ring stays with people.** Around the eight steps sit contracting, sovereignty, security, research and project management. This skill does not cover them. AI may gather evidence and triage security findings and do research that people validate; contracting and sovereignty choices, and every signature, stay with people. No personal or contract data goes into any step.

## The loop in each of steps 1 to 4

Every step runs the same six parts. Parts 1, 3, 4 and 6 are separate agents; part 2 is scripts; part 5 is a person.

1. **Generate.** A writer agent with the step's brief writes the step from its template and the approved earlier steps only (and, in steps 1 and 3, the dictation). It writes only in the step folder and puts every open point in QUESTIONS.md with a proposed answer. When that answer rules something out, it says what a person then cannot do ("Rules out: ...").
2. **Check.** Run the scripts, no AI. They must pass (no errors) before review; warnings are read, not ignored.
   ```
   python3 {SKILL}/scripts/check_files.py {PROCESS}      # parse YAML and JSON, OpenAPI structure, error format, no em or en dashes
   python3 {SKILL}/scripts/check_ids.py {PROCESS}        # ids unique, traces resolve, coverage of requirements, operations and response codes
   python3 {SKILL}/scripts/check_criteria.py {PROCESS}   # As a / I want / so that, Given/When/Then, main or corner, one action per criterion (step 3 on)
   python3 {SKILL}/scripts/gherkin.py {PROCESS} --check  # the Gherkin feature files of step 3 exist, match their stories and parse (BDD-01 to BDD-03)
   python3 {SKILL}/scripts/counts.py {PROCESS}           # numbers for the README status table
   python3 {SKILL}/scripts/health.py {PROCESS}           # per step: form, decided, grounded, validated, current
   ```
   Errors go back to the writer (resume it with the script output) until the scripts pass. Coverage gaps the approver accepts go into `coverage_exceptions` in lifecycle.yaml, each with its reason.
3. **Validate.** Two to eight reviewer agents, one lens each, in parallel. Each sees only the text (the file paths), never the writer's prompt, reasoning or summary, and never another reviewer's output. Each writes `{PROCESS}/validation/<step>-r<n>/<PREFIX>.md` (for example `validation/03-r1/TST.md`) in the format of `templates/FINDINGS.md`.

   | Lens | Brief | Prefix | Default for |
   |---|---|---|---|
   | requirements: gaps, contradictions, law and guidelines | `agents/reviewer-requirements.md` | REQ | step 1 |
   | architecture: boundaries, reuse, state model, decisions | `agents/reviewer-architecture.md` | ARC | step 2 |
   | API: operations, codes, error format, API rules | `agents/reviewer-api.md` | API | step 2 |
   | security and privacy | `agents/reviewer-security.md` | SEC | full validation |
   | testability: criteria testable, coverage | `agents/reviewer-testability.md` | TST | step 3 |
   | UX and UI: screens, states, texts, accessibility | `agents/reviewer-ux.md` | UX | step 4 |
   | consistency: traces, terms, counts across steps | `agents/reviewer-consistency.md` | CON | steps 1, 3, 4 |
   | operations: quality targets, failure modes, observability | `agents/reviewer-operations.md` | OPS | full validation |

   Two lenses by default (the "Default for" column). A full validation runs all eight, once steps 1 to 4 are drafted and before the handover to the factory. The user may name the lenses; lifecycle.yaml `validation` holds the project's defaults.
4. **Verify.** One verifier agent (`agents/verifier.md`) checks every finding against the text with its own quote, keeps what holds, merges duplicates, refutes the rest, and writes `validation/<step>-r<n>/VERIFIED.md`. It appends the findings that need a choice to the step's QUESTIONS.md as V1, V2, ... with a proposed answer.
5. **Decide.** The approver (a person) reads QUESTIONS.md and fills the Approver column: "<date>: accepted as proposed", "<date>: yes", "<date>: changed to ...", or leaves it open. Plain corrections in VERIFIED.md are approved as a group. Questions that belong to another owner move to the "Open with other owners" table (O ids) with the default the step follows until they answer. The session that runs this skill presents the questions, each with what its answer rules out, and records the answers the person gives, in the person's words; it never answers them itself.
6. **Carry.** A carrier agent (`agents/carrier.md`) writes every approved answer into every step that traces to it, runs the checks and `counts.py`, updates the README status table and adds a JOURNAL entry with the counts. Then the step is approved in README.md by its approver, the carrier records it with `health.py --approve <NN> --by "<approver>"` (so a later change to this step or an earlier one shows as stale), and the next step starts.

**A step can close with a walkthrough.** When `SAT.md` says so (the Personal App SAT does, for step 1), the user plays the day situations in a clickable mock-up before the step is approved, following the brief `SAT.md` names. `health.py --approve` refuses the approval until it is done and every finding has a decision. A project that skips it gives the reason in lifecycle.yaml (`walkthrough_skipped`).

A step may loop more than once (round r2, r3) when the approver asks for it, or when the carried answers changed a lot.

## Steps 5 to 8: handover to the factory

The factory runs them; the person decides at its gates.

1. **Prepare** (`agents/handover-05-06.md`): copy the approved steps 1 to 4 into a factory component (`sources.yaml`, `specs/`, `specs/SOURCES.json` with sha256), with the Gherkin feature files of step 3 (`specs/stories/features/`), check the story markup, run `./factory all-checks <component>`.
2. **Review and decide** (factory steps 12b, 20b to 23b, 29, 30): separate agents with the factory's own briefs in `{ENGINE}/pipeline/`. A factory decision that changes the meaning of an approved step goes back to that step's QUESTIONS.md (see "Changing course").
3. **Gate**: `./factory check_gate <component>`. The operator decides; nothing runs past a failing gate.
4. **Build and test**: `./factory run <component> <run> --dry-run`, then `./factory run <component> <run>` (steps 40 to 70: test writer and code writer apart, suite review with its own gate, UI tests, scans, fuzzing, load test, verification, design review, report). The operator reads the report.
5. **Document** (`agents/writer-07-documentation.md`): the step 80 brief against the running build; the document owner approves DOC-CHECK.md.
6. **Deploy** (`agents/writer-08-deployment.md`): package the build, then the step 90b brief in a clean, throwaway environment; the release owner approves DEPLOY-CHECK.md. The Deployment section of `SAT.md` names the environment, the target and the approval. No agent deploys to a real target.

Record each gate decision in the README status table and the journal.

## Changing course

A later step often shows that an earlier one is wrong: a criterion needs a status code the OpenAPI lacks, a screen shows a requirement is missing, a build run shows a decision does not work. Then:

1. The later step does not work around it. It raises a question in its own QUESTIONS.md that names the earlier step and id.
2. The approver of the earlier step decides. When the answer reaches more than one step, it goes into DECISIONS.md as well, with every step it reaches.
3. The carrier changes the earlier step and every step that traces to it, runs the checks, and journals it. If the factory already took the steps, the journal says the component needs a new input set and a new run: the code is disposable, the specifications are not.

The "Traces to" lines make the reach of a change findable. That is why every story, criterion, decision and screen names the ids it traces to.

## Changes to existing components

When a new process changes a component that already has approved specifications, write the change as a delta, not as a new full specification (after OpenSpec, see `{ENGINE}/docs/related-work.md`): `{PROCESS}/changes/<change-id>/CHANGE.md` from `templates/CHANGE.md`, with ADDED, MODIFIED (old and new text) and REMOVED items per step, and changed OpenAPI operations in `<component>-changes.yaml`. The loop runs on the delta. When the change is approved and built, the carrier merges the delta into the component's specifications and journals it.

## Cost control

- **Scripts first.** Part 2 is free and catches most structural errors; never send a step to reviewers before the scripts pass.
- **Model per role.** The strongest model for the writers of steps 2 and 3 and for the code writer (factory step 50, set in `build.yaml`). A cheaper model for reviewer lenses, the carrier and step 4 drafts. The verifier on a strong model, because it decides what reaches the approver.
- **Lens count.** Two lenses by default; eight only for a full validation before the handover, or when the user asks.
- **Narrow inputs.** Each brief names the files to read. Give paths, not pasted content, and only the steps the brief needs.
- **Rounds.** Only rerun the lenses whose area changed.

## Launching the agents in Claude Code

Use the Agent tool, one call per agent, `subagent_type: general-purpose`, with a short prompt that points to the brief and fills its placeholders:

```
Read {SKILL}/agents/reviewer-testability.md and follow it exactly.
PROCESS = /path/to/process
SKILL = /path/to/spec-factory/skills/spec-lifecycle
ENGINE = /path/to/spec-factory
OUT = /path/to/process/validation/03-r1/TST.md
Read only the inputs the brief names.
```

- **Separate agents, always.** The writer, each reviewer, the verifier and the carrier are different agents. Never ask the agent that wrote a step to review it, and never pass the writer's summary or reasoning to a reviewer: give the paths only.
- **Parallel reviewers.** Launch all lenses of a round in one message, so they run at the same time and cannot see each other.
- **Model.** Pass `model` per the cost rules above (for example `opus` for the step 2 and 3 writers and the verifier, `sonnet` for reviewers and the carrier).
- **Resume, do not restart, a writer** to fix script errors: send it the script output with SendMessage.
- **Headless** runs (no interactive session): `claude -p "<the same prompt>" --model <model>`, as the factory's `pipeline/run.py` does. Set `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1` and `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, so your own CLAUDE.md files and memories stay out.
- The session that runs this skill is the orchestrator: it launches agents, runs the scripts, presents questions to the person and records their answers. It does not write steps or findings itself.
- **One orchestrating session per process.** Before part 1 or part 3 of a step, take the lock: `python3 {SKILL}/scripts/lock.py take {PROCESS} --holder "<session id>" --what "step <n> round <r>"`. Exit 3 means another session holds it: stop and tell the person who holds it and since when; never run the loop in parallel (two sessions overwrite each other's reviews, verifications and questions). Keep the lock through the carry and release it at the end of the step (`lock.py release`). Agents you launch do not take it. Keep `.lifecycle.lock` out of version control.

## Rules for everything this skill writes

- Plain English, short sentences. No em or en dashes anywhere (`check_files.py` fails on them).
- Never decide for an approver. Every open point is a question with a proposed answer.
- Findings judge the specification, never the people who wrote it.
- Counts come from `counts.py`, never from memory.
- Health comes from `health.py`: five signals per step, side by side, never one score. "All checks pass" is only the form signal; report the other four with it, and "not measured" where there is nothing to read.
- No secrets, tokens, personal data or internal host names in any step.

## Installing

Copy or symlink this folder into a skills folder of Claude Code:

```
ln -s /path/to/spec-factory/skills/spec-lifecycle ~/.claude/skills/spec-lifecycle
# or, for one project only:
ln -s /path/to/spec-factory/skills/spec-lifecycle <project>/.claude/skills/spec-lifecycle
```

The scripts need Python 3; PyYAML is needed for lifecycle.yaml and YAML files (without it they read JSON only and say so). Every script has `--help`.
