# SAIL

<img src="media/sail-logo.jpg" width="512" alt="SAIL: Specification-based AI Lab">

**SAIL** (Specification-based AI Lab), formerly called the spec factory. Images for the README and the presentations live in [`media/`](./media).


A pipeline that reads a set of software specifications (user stories with acceptance criteria, API definitions, data models, business processes) the way a builder would, before anything is built. It finds where the specs are incomplete, ambiguous or contradict each other, writes that down as findings with questions for the spec owners, and closes every gap with a recorded decision, so that a separate test writer and code writer build and test the same thing.

**Personal project**, for learning and experiment. It was first applied to the Simpl-Open programme of the European Commission (`simpl-local/simpl-spec-factory`); that instance is a personal test, not commissioned by or speaking for the Commission or its contractors.

## Presentation

A short introduction in four slides, without technical details: the seven steps around the spec, how much AI does in the governance ring, how much AI writes per step, and what the experiment shows so far. [PowerPoint](./presentations/spec-factory.pptx) · [PDF](./presentations/spec-factory.pdf). A plain-words explainer and a Simpl-specific deck are in [simpl-local](https://github.com/barrynauta/simpl-local/tree/main/simpl-spec-factory).

## Engine and project

This repository is the **engine**: the steps, their scripts and the briefs for the agents. A **project** is a folder with the data of one programme:

```
<project>/
  project.yaml        issue key prefix, Jira and GitLab addresses, CDM paths, reuse catalogue, API conventions, engine path and pinned commit, skills pinned from other repositories
  factory             wrapper: ./factory <script> <component> runs the engine script for this project
  guidelines/         the programme's guideline sources, and rules.json from step 11
  cdm/                a frozen snapshot of the data models (step 10) and their inventory (step 12)
  components/<name>/  sources.yaml, build.yaml, specs/, inventory/, validation/, decisions/
```

The scripts find the project through `SPEC_FACTORY_PROJECT` (the wrapper sets it) or the current directory, and read everything programme-specific from `project.yaml` ([`pipeline/project.py`](./pipeline/project.py)). Generated files name the engine commit that made them.

## The pipeline at a glance

```mermaid
flowchart LR
  subgraph IN["Input (per project)"]
    direction TB
    J["Stories and<br/>acceptance criteria<br/>(Jira)"]
    O["API definitions<br/>(OpenAPI)"]
    B["Business processes"]
    C["Data models<br/>(CDM)"]
    G["Guidelines"]
  end

  subgraph PREP["Prepare"]
    direction TB
    S10["10 Collect<br/>frozen, pinned input set"]
    S11["11 Rules<br/>project rules + engine rules"]
    S12["12 Inventory<br/>stable ids and links"]
  end

  subgraph VAL["Validate (a: script, b: agent)"]
    direction TB
    S20["20 Acceptance criteria"]
    S21["21 API definitions"]
    S22["22 Business process"]
    S23["23 Domain language<br/>and glossary"]
  end

  subgraph DEC["Decide"]
    direction TB
    S29["29 Spec feedback<br/>for the spec owners"]
    S30["30 Decisions"]
    GATE{"Gate: every blocker<br/>closed, every term chosen"}
  end

  subgraph BUILD["Build"]
    direction TB
    S40["40 Test writer"]
    S45["45 Suite review<br/>second reader, no build"]
    S50["50 Code writer"]
    S60["60 UI test writer"]
    S70["70 Verify: suite, fuzzing, scans,<br/>load test, design review, report"]
  end

  J & O & B & C --> S10
  G --> S11
  S10 --> S12
  S11 --> VAL
  S12 --> VAL
  S20 & S21 & S22 & S23 --> S29
  S20 & S21 & S22 & S23 --> S30
  S30 --> GATE
  GATE -->|passes| S40 & S50
  S40 -.-|never see each other| S50
  S50 --> S60 --> S70
  S40 --> S45 --> S70
  S29 -.->|questions| OWN(["Spec owners"])
  OWN -.->|answers: a new input set| S10
```

Each box in *Validate* has a script part that finds candidates (structure, names, coverage) and an agent part that judges them, triages the script's hits and writes findings with a severity and a question. The test writer and the code writer never see each other's work: they meet only through the specs and the decisions.

## The steps

Each step has a fixed input, a fixed output and, where needed, a gate. Two digits: the phase in the tens, gaps for steps added later. Parts marked *a* are scripts; parts marked *b* run in a fresh agent that knows only its brief and the files it may read.

| No. | Step | Files |
|---|---|---|
| 10 | Collect the input set of a component from its manifest (`sources.yaml`): API and process files at pinned commits, user stories with their acceptance criteria (public, see [Requirements](#requirements)); a frozen snapshot of the data models | [`collect_specs.py`](./pipeline/collect_specs.py), [`collect_stories.py`](./pipeline/collect_stories.py), [`collect_cdms.py`](./pipeline/collect_cdms.py), [`scan_cdms.py`](./pipeline/scan_cdms.py) |
| 10a, 10b | Scan the frozen input set and our own briefs for prompt injection (instructions to an AI, hidden characters and markup, encoded text, role tokens), encoding tricks and licences or markings; blockers go to the gate (10a script, 10b agent on a local model) | [`10-input-scan.md`](./pipeline/10-input-scan.md), [`check_input.py`](./pipeline/check_input.py) |
| 11 | Guidelines to numbered, checkable rules | [`11-guideline-rules.md`](./pipeline/11-guideline-rules.md) |
| 12 | Inventory: a stable id for every story, criterion, operation, process requirement and data model class; links between them | [`12-spec-inventory.md`](./pipeline/12-spec-inventory.md), [`extract_inventory.py`](./pipeline/extract_inventory.py), [`extract_cdm.py`](./pipeline/extract_cdm.py), [`remap_ids.py`](./pipeline/remap_ids.py) |
| 13 | Retro-documentation: the upstream code read back into stories by a local model (13a, code only), then compared with the stories per story (13b): conflicts, code-only, story-only; pointers for 20b, not in the gate | [`13-retro-docs.md`](./pipeline/13-retro-docs.md), [`retro_docs.py`](./pipeline/retro_docs.py) |
| 20 | Validate the acceptance criteria: structure and wording (20a); completeness, testability, ambiguity, consistency, correctness, scope and cross-cutting questions (20b) | [`20-validate-acs.md`](./pipeline/20-validate-acs.md), [`check_acs.py`](./pipeline/check_acs.py), checks in the [`stories`](./skills/stories/SKILL.md) skill |
| 21 | Validate the API definitions against the API rules, and the coverage between operations and stories | [`21-validate-api.md`](./pipeline/21-validate-api.md), [`check_api.py`](./pipeline/check_api.py) |
| 22 | Validate the business process: coverage between process, criteria and operations (22a); order against the decided states, hand-overs between parties, failure paths (22b) | [`22-validate-bp.md`](./pipeline/22-validate-bp.md), [`check_bp.py`](./pipeline/check_bp.py), checks in the [`business-process`](./skills/business-process/SKILL.md) skill |
| 23 | Validate the domain language: API against data model against stories, by the DDD, MACH and microservices rules; draft glossary | [`23-validate-domain.md`](./pipeline/23-validate-domain.md), [`check_domain.py`](./pipeline/check_domain.py) |
| 29 | Spec feedback report for the spec owners | [`29-spec-feedback.md`](./pipeline/29-spec-feedback.md), [`build_feedback.py`](./pipeline/build_feedback.py) |
| 30 | Decisions for what 20 to 23 leave open, the gate, and a comparison with an earlier run | [`30-decisions.md`](./pipeline/30-decisions.md), [`check_gate.py`](./pipeline/check_gate.py) |
| 40-60 | Build run in two isolated workspaces: test writer (API) from the specs and decisions, code writer from the same input, then UI browser steps against the running build | [`prepare_run.py`](./pipeline/prepare_run.py), [`40-test-writer.md`](./pipeline/40-test-writer.md), [`50-code-writer.md`](./pipeline/50-code-writer.md), [`60-test-writer-ui.md`](./pipeline/60-test-writer-ui.md) |
| 45 | Suite review: a second reader checks every scenario against the decisions (over- and under-assertion, misreadings, fragile checks) before the suite judges a build; the test writer fixes or rejects each finding | [`45-suite-review.md`](./pipeline/45-suite-review.md) |
| 70 | Verify: results traced to criteria, decisions and rules; API fuzzing from the OpenAPI; load test of the quality targets; independent design review (70c); final report | [`70-verify.md`](./pipeline/70-verify.md), [`verify.py`](./pipeline/verify.py), [`fuzz_api.py`](./pipeline/fuzz_api.py) |

**One command for a build run:** `./factory run <component> <run>` ([`run.py`](./pipeline/run.py)) runs steps 40 to 70 in order: the agents headless through the Claude Code CLI (40 and 50 in parallel), the suites through the suite's `run.sh`, the stack through the build's `stack.sh`, the scans, fuzzing, load test, verification, design review and report, and a safe export into the project. It keeps the state per step in `RUN.json` (with model, cost and duration per agent), so `--from <step>` resumes after a failure; `--dry-run` prints the plan. Each agent gets deny rules for what its brief says it may not read. Once the test side is done (after steps 45 and 60) the engine seals the suite: a SHA-256 per file of `tests/work`, kept in `RUN.json`. Before every later step, and right after the code writer's fix round, it compares, and a changed test stops the run, because the code writer has a shell and agents do edit the tests that judge them (ImpossibleBench, METR). A person who fixes a test bug takes a new seal with `--reseal "why"`. The scans step also runs Semgrep (OWASP, Java and TypeScript rule sets) and gitleaks on the build ([`code_scan.py`](./pipeline/code_scan.py)), and the fix round runs them before and after the code writer: asking a model to improve its code can add vulnerabilities (Shukla et al. 2025 measured +37.6 % after five rounds), and eu-LISA's 2026 report on generative AI in software development asks for static analysis and a secret scan of AI code. New findings since the start of the cycle are an observed check (`security` in `report/acceptance.md`), never a blocker in this cycle.

**Interface checks (13 December 2026).** Off-boarding run 8 called a neighbour on the wrong path, and a catch-all test stub answered it anyway, so all tests looked at the same wrong picture. Now `prepare` writes `input/INTERFACES.md`, the full path of every operation in the input specifications ([`interfaces.py`](./pipeline/interfaces.py)); the stub lint flags stubs that answer what no specification has ([`stub_lint.py`](./pipeline/stub_lint.py)); the outbound check compares the paths the build calls, in its code and in the stub journals, with the specifications ([`outbound_check.py`](./pipeline/outbound_check.py)); and the fix round first gets the failures grouped by cause ([`failure_groups.py`](./pipeline/failure_groups.py)) and these findings. The result is the observed check `interfaces`. A path that matches a neighbour operation only after ignoring case, `-` and `_` (`identity-attributes` for `identityAttributes`) is an error of its own, `NEAR_MISS`: Schema Manager run 2 made exactly that mistake without being flagged, because a path with no neighbour contract was set aside as unknown. **Nested services, other stubs, honest scope (19 December 2026).** Contract Manager run 4 reported 0 interface errors while it had read nothing: its services sat in `backend/contract-manager` (the specification folder is `contract-manager-be`), so every operation counted as a neighbour's; its own stub kept a call list per neighbour (`GET /connector/__calls`) instead of a WireMock journal, so every journal request answered 404; and its input had no neighbour contract. Now a specification is own when a build folder up to three levels deep has its name, also without a `-be` / `-fe` / `-service` suffix; `stub_journals` in `build.yaml` names journals that are not WireMock (`{url, format: calls}`, a JSON list of method and path); and the verify step records what the check read (WireMock mappings, journals read, neighbour operations) and reports `interfaces` as not measured when that is nothing. A component whose neighbours have no published contract still gets only UNKNOWN warnings for their calls: the fix for that is a contract in `specs/reference/published`, not the engine.

**Neighbour contracts and seed data (13 December 2026).** A component's input set can carry the published contracts of the services it calls (`specs/reference/published/`) and the fixed data their stubs serve (`specs/reference/seed/`), so every run starts from the same state and the interface checks have something to compare with. Three kinds of starting data, three rules: neighbour data goes in the seed; settings the build and the tests must share go in `build.yaml`, so no test is skipped for an unknown value; the component's own store starts empty and every test makes its own data. Schema Manager was the first: with the Identity Provider, Authentication Provider and Vocabulary Manager contracts its run 3 called every neighbour as published, and the internal vocabulary namespace in `build.yaml` let five skipped scenarios run. The export step no longer stops on its own files: byte-identical copies of input contracts (public example keys) and the seal hashes in `RUN.json` are reported, not blocking; any other secret still stops it.

**SonarQube Community Edition (18 December 2026).** A Directorate-General expects Sonar results next to open tools (AI.Backbone comparison of 14 December 2026; Simpl keeps Sonar as the free edition). The scans step now also runs SonarQube Community Edition on the final build ([`sonar_scan.py`](./pipeline/sonar_scan.py)): the official `sonarqube:community` image in a local container (port 9000 on 127.0.0.1 only, telemetry off) and the scanner image with the build mounted read-only, so nothing leaves the machine. It reports the quality gate, bugs, vulnerabilities, security hotspots, code smells and duplication in `report/security/sonar/` and a line in `report/security.md`; an observed check like the other scans, never a blocker. First try, Off-boarding run 8: 11 thousand lines, quality gate OK, 1 bug, 10 vulnerabilities (mostly chart and Dockerfile hardening), 9 code smells, under two minutes. `SONAR_URL` and `SONAR_TOKEN` point it at another server (a Commission one); `security.sonar: false` in `build.yaml` or `project.yaml` switches it off.

**Held-out check (12 December 2026).** [`verify_build.py`](./pipeline/verify_build.py) runs black-box checks that live outside the project and the runs, so no agent can read them: `./factory verify_build <component> <run> --checks <folder>` writes `report/heldout.md` (PASS, FAIL, INCONCLUSIVE when the environment is at fault).

**Engine seal (18 December 2026).** The suite seal stops a code writer from changing the tests; nothing stopped an agent from changing what directs the next agent. Now `./factory run` takes a SHA-256 of the briefs and scripts (`pipeline/`), the skills (`skills/`), the rules (`guidelines/` of the engine and the project) and `project.yaml` when it starts, keeps it in `RUN.json` as `engine_seal` with the engine commit, and compares after every agent call and before every step. It also stops when an agent leaves configuration for the next one in the run folder (`.claude/` with agents, skills, commands, hooks or settings, `CLAUDE.md`, `.mcp.json`). The agents get Edit and Write deny rules on the engine as a second line. Taken from the AI.Backbone hardening rule "an agent cannot create another agent or change a skill". A person who changes the engine between two invocations needs nothing: the seal is taken again at each start. The agents also run without the user's own skills and slash commands (`--disable-slash-commands`, 18 December 2026), as they already ran without the user's MCP servers: before, a run agent saw every skill and plugin of the person who started it, including ones that hand work to other models. For the same reason they load no user settings and no global CLAUDE.md (`--setting-sources project,local`): a test agent quoted the personal instructions of the person who started it.

**Extended rules (19 December 2026).** The frozen guidelines of step 11 leave some questions open, and each component decided them again: four components decided the order of checks four times, in two contradicting ways. A project can now add `guidelines/rules-extended-<date>.json` next to the frozen copy, in the format of `rules.json` plus `sources`, `why`, `status` and `approver`. `load_rules()` reads the rules with status `approved` (origin `project-extended`), so they reach the build input, the checks and the verification like any other rule. An extended rule never replaces a frozen rule with the same id. A component that differs needs a decision naming the rule. The first set, API-X01 to API-X04 for Simpl-Open (order of checks, no Content-Type, unreadable request, no 5xx from client input), came from the decisions of Off-boarding, Vocabulary Manager, Schema Manager and Contract Manager.

**Run log (19 December 2026).** `RUN.json` holds the state per step, but the story of a run was spread over a free-text console log and some 25 result files; following Contract Manager run 4 meant stitching them together by hand. Now every run writes `report/RUNLOG.jsonl` ([`runlog.py`](./pipeline/runlog.py)): append-only, one event per line, for every invocation (steps, reseal reason, AI risk and independence warnings), every step (start, end, duration, error), a health look before and after it (compose services and their health, free disk, engine seal), every agent (model, provider, turns, tokens, cost, transcript), every command (exit code, duration, the last lines when it failed), every seal, every result file the step wrote with a short summary of the known ones (scenarios passed and failed, checks met, not met or not measured, the verdict, fuzz, load, security), and every console line. `report/RUNLOG.md` is the readable version, written at each step end; `./factory runlog <component> <run>` prints it, with `--step <name>`, `--failures` or `--json`. `./factory baseline` notes where a patch run came from. It lives in `report/`, which the build and test agents may not read.

**Pause points for the experts (18 December 2026).** A run goes through in one command by default. To let an expert read along, name the steps to stop after: `run.pause_after` in `project.yaml`, per component in `build.yaml`, or `--pause-after review,verify` for one invocation (`--pause-after none` switches them off). After such a step the run stops cleanly, says what to read (after `review`: the sealed suite and the suite review, before any code is judged) and how to continue (`--from <next step>`); `RUN.json` keeps each pause.

**Effort next to cost (18 December 2026).** A run records the machine's time and cost; [`effort.py`](./pipeline/effort.py) adds the people's. Experts log their own hours per component: `./factory effort <component> add 2 "answered the step 29 questions"` (specification work, shared by every run) or `... --run <run>` (reading the suite at a pause, a hand fix). With an estimate of what a team would spend without SAIL in `build.yaml` (`effort_baseline: {person_days: 40, source: "..."}`, the source is required), the report gets an `Effort` section from the engine: people's hours, machine time and cost, the baseline and the ratio. Without a baseline or logged hours it says so rather than guess.

In the briefs, `{ENGINE}` is this repository, `{PROJECT}` the project folder and `{COMPONENT}` the component name.

## Principle: the code is disposable

In spec-driven development the specifications, the decisions, the rules and the tests are what people maintain. The code is generated from them and can be thrown away and generated again. A change starts in a specification or a decision, never in the code.

What this means for the factory:

- **The assets to keep healthy** are the specifications, decisions, glossary, rules and the test suite. Their quality decides the quality of every future build.
- **The build is judged at its boundaries**: the API, the UI, the events, and the quality targets (performance, limits, security, resources). Its internal structure is not judged for its own sake (see [`guidelines/excluded.md`](./guidelines/excluded.md) for why there are no design pattern rules).
- **Regenerating must be cheap and safe**, as cheap as patching. That needs one command for a whole run, a strong suite as the safety net, and repeatable results.

What is not disposable:

- **Stored data** and the way it moves from one version to the next. A new build must read the data of the old one.
- **Published contracts.** A regenerated build keeps the contract, or the change follows the versioning rules (MACH-05, MSV-11).
- **Urgent security fixes.** Until regenerating is as fast as patching, a fix may go into the build first; the specification or decision follows, so the next build keeps it.
- **An accepted build within a cycle.** Generating again is not yet repeatable: a new build brings old bugs back and new ones in. So within a cycle, an accepted build is the baseline and fixes are patches on it. Generate again when the specification changes (next section).

## Good enough: when a run is done (10 December 2026)

The factory ran in circles. Every round added a check, every check found something, and any single finding blocked the run, so every run ended with new blockers. Off-boarding run 6 passed 306 of 306 scenarios; run 7 added coverage and "failed" on new findings. Onboarding runs 4, 5 and 6 each ended on a different blocker. The fix is one fixed definition and a stop rule, as in a normal release with release notes.

**Definition.** A run is good enough when three measured checks hold:

1. No earlier bug comes back: every regression test passes, unless a person marked that bug as minor.
2. Fuzzing causes no server error.
3. At least 90 % of the tested criteria pass all their tests.

Everything else goes on the known-issues list, which every run gets, and never decides: technology stack, coverage, accessibility, scans, design review, unstable scenarios, failed scenarios below the 90 % line, and questions for the owners. The verdict has two values, GOOD ENOUGH or NOT GOOD ENOUGH, written by `pipeline/acceptance.py` to `report/acceptance.md`. The report also says who made the build: "factory alone", or "factory plus operator" with the number of hand fixes, their kind and how many the factory has taken over since (a specification, the engine, a check or a prompt now catches them). Hand fixes are allowed and never decide; the count shows whether the factory needs fewer of them run after run. They are listed in `report/OPERATOR-PATCH.md` (or `HAND-FIXES.md`) and counted by [`operator_fixes.py`](./pipeline/operator_fixes.py).

**Rules around it.**

- **One bar per cycle.** The definition and its numbers are frozen when a cycle starts (`acceptance` in build.yaml). A new check is reported only, for the whole cycle; it can join the three in the next cycle, by a person's decision.
- **When a cycle starts.** A new cycle starts with a new release of the specifications, or by a decision of the AI team, for example to make an observed check blocking. Not by the calendar. `acceptance.cycle` records the date the current bar was frozen; the cycle of 10 December 2026 is still running.
- **Four kinds of failure, four routes.** A build bug is fixed and becomes a regression (column `Severity` in REGRESSIONS.md: blocker, major or minor; none means major; only a person sets minor). A test bug is fixed in the suite, with no new build. A spec gap goes to the owners. An environment fault is noted.
- **Patch, do not regenerate.** A good enough build is the baseline of the cycle. `./factory baseline <component> <baseline-run> <new-run>` copies it, and `./factory run <component> <new-run> --from stack` runs one fix round and the checks again. Generate from scratch only when the specification changes.
- **Extend an accepted build (22 December 2026).** When the scope grows but the accepted part stays (Quadrant: the app on top of a frozen core and CLI), `./factory extend <component> <base-run> <new-run>` prepares a new run from the current specs, decisions and build profile, and copies the GOOD ENOUGH build and its suite into it (without the suite results). The writers keep what is there, add the new scope, change a part named in `build.yaml` `scope.frozen` only where a story in scope needs it, and list those changes in `EXTEND-NOTES.md`. Then `./factory run <component> <new-run> --from write`; the old scenarios run again, so a regression shows.
- **Native macOS apps in step 60 (22 December 2026).** With `tests.ui_driver: macos-ax` in `build.yaml`, the UI test writer drives the app through the macOS accessibility interface instead of a browser: [`pipeline/support/macax.py`](./pipeline/support/macax.py) starts the app with the scenario's settings, finds controls by their visible names, presses, types, waits for text and checks that every control has a label. The terminal that runs the suite needs Accessibility permission, granted once by a person.
- **Stop rule.** At most 2 patch rounds per cycle. After that a person decides: take the build with its known issues, or escalate the blocker. There is no third round.
- **Good enough is not done.** Good enough is the bar for a run. Done is what the project's Definition of Done says (next section); the report maps every run to it.
- **For a replacement, compare with upstream too:** the same tests on both. Onboarding run 6 passes 431 of 436 API scenarios, upstream 3.0.4 passes 217.

## Principles are an input (21 and 22 December 2026)

Patterns say how to solve a recurring problem; principles say which way to decide. Since 21 December 2026 principles are an input of SAIL in the inner ring, next to the patterns, the guidelines and the Definition of Done, in two layers, both in the TOGAF format (The Open Group, "Architecture Principles": name, statement, rationale, implications):

- **Architecture principles (22 December 2026), owned by the organisation.** `PRINCIPLES.md` in the process or the programme (template `skills/spec-lifecycle/templates/PRINCIPLES.md`, `principles:` in `lifecycle.yaml`): business, data, application and technology principles, or an adopted set such as the twelve underlying principles of the European Interoperability Framework (EIF). Step 2 names in every architecture decision the principles it applies; the architecture reviewer checks each decision against them, and a decision against a principle needs an approved ADR. `check_ids.py` reports a cited principle that does not exist (PR-UNRES) and a principle no decision applies (PR-UNUSED, warning). Optional: a process without the file is checked as before.
- **Design principles of the build (21 December 2026), owned by SAIL.** Engine rules PRIN-01 to PRIN-06 in the core pack, so every SAT takes them: keep it simple, build only what is asked (YAGNI), an abstraction needs a second use, size is measured (`pipeline/check_size.py`, own lines per criterion in scope; Quadrant run 1 is the first baseline at 19.3), configure what varies, convention over configuration. The code writer (step 50) builds by them, the design review (step 70c) checks them; a project changes or excludes one with an ADR.

## The Definition of Done is an input (21 December 2026)

A programme already has a Definition of Done, and a build is only done when it meets it. Since 21 December 2026 it is an input of SAIL, in the inner ring of the life cycle next to the guidelines, patterns, principles and standards (engine rules DOD-01 to DOD-03 in the `core` pack, after a PSO review of the SAIL deck):

- **Stated per project.** `dod` in project.yaml or lifecycle.yaml: one item per line, each with how it is verified: `all_criteria`, one of the acceptance checks (regressions, server_errors, criteria, stack, coverage, unstable, security, interfaces), `person` with `who`, or `none` (not checked by SAIL yet). Without a project list, the default list of the project's SAT applies (`dod` in `sats/<id>/sat.yaml`); SAT.md shows the list that applies.
- **Mapped every run.** `pipeline/acceptance.py` adds a Definition of Done table to `report/acceptance.md` (and `dod` to `acceptance.json`): met, not met, not measured, to confirm by a person, or not checked. The table never changes the verdict, so the bar of the cycle stays frozen; it shows the distance between good enough and done.
- **Untested is not met.** For the Definition of Done a criterion without a test counts as not met (DOD-03). A run can pass 100 % of its tested criteria and still not meet this item.

First baselines, judged on 10 December 2026: Off-boarding run 7, Onboarding run 6 and Schema Manager run 2 are GOOD ENOUGH. Schema Manager is close to the line (91.0 % of the tested criteria). Off-boarding run 8 (13 December 2026) meets every check, blocking and observed (208 of 208 criteria, 0 unstable, stack 46 of 46, held-out 54 of 54), as factory plus operator: 13 hand fixes, 2 of them taken over by the factory. Schema Manager run 3 (13 December 2026) passes 183 of 183 tested criteria, 0 unstable, stack 43 of 43, interfaces 0 errors, as factory plus operator: 5 hand fixes, 1 taken over. Its fix round first lowered the criteria from 161 to 148 (an `aria-label` broke the suite's row lookup), and nothing in the engine stopped that yet: a fix round that lowers the passing criteria should be flagged or rolled back.

## Workflows: more than one way in

A new build from the specifications was the factory's only path. An existing system needs other ways in: document what it does, fix a bug in it, or judge whether it should be modernised. `./factory workflow` is the entry point for all of them ([`workflow.py`](./pipeline/workflow.py), defined in [`workflows.yaml`](./pipeline/workflows.yaml)). It is a script, not an agent: it shows the plan (steps, inputs with their commits, model, whether it costs credits), checks that the inputs and the local model are there, and starts only after a person confirms. Each run gets its own folder with a record (`WORKFLOW.json`), a copy of what the steps wrote, and `SUMMARY.md`.

```
./factory workflow list
./factory workflow retro-docs <component> --code <checkout> [<checkout> ...] [--dry-run] [--yes]
```

| Workflow | Status | What it does |
|---|---|---|
| new-build | own commands | Build from the specs and verify: `./factory run`, `./factory baseline` |
| retro-docs | ready | Read the code back into stories without seeing any story (13a), compare them with the component's stories (13b), and draw the business processes as an ArchiMate model for Archi, traced to the code (13c). Runs on a local model, no credits |
| bug-fix | planned | A sealed test that fails on the current code first, then a patch by a code writer that never sees the test, judged by the same suite; two rounds, then a person decides |
| modernisation | planned | A report, no code change: stack and versions, end-of-life frameworks, vulnerabilities, guideline rules, story coverage; keep, patch or rebuild per component |

The idea of several workflows behind one confirmed entry point comes from the AI.Backbone orchestrator; the difference is that every workflow here is judged by checks its own writers cannot see.

## Where the factory fits in the life cycle

![The software life cycle as seven numbered steps around the spec, inside a ring of guidelines and a ring of governance](./docs/lifecycle.svg)

The factory is one way to work on the spec in the centre of the software life cycle. Steps 1 to 4 are its input, steps 5 and 6 its output, and what a run learns goes back into the spec as decisions. The inner ring holds the approved baseline every step follows: guidelines (API, coding, data modelling with the conceptual data model, CDM), patterns, principles (architecture and design), standards, methods and policies, and the Definition of Done every result is checked against, kept as one list and changed only through an architecture decision record (ADR); the `spec-lifecycle` skill has templates for both (`STANDARDS.md`, `ADR.md`). In the factory the guidelines become numbered rules (step 11). The outer ring is the governance around all of it: contracting, sovereignty, security, research and project management. The factory does not cover the outer ring; an organisation that uses it does.

User stories and acceptance criteria are one step: a story is not ready without its criteria, and both have the same owner. Earlier versions counted them as two steps, eight in all.

The factory numbers its own steps in tens (10 to 70). This table maps them onto the life-cycle steps 1 to 7. Figures are from run 13 on the first component (Simpl-Open Vocabulary Manager).

| Life-cycle step | Where AI can help | Factory steps | What the factory showed |
|---|---|---|---|
| 1 Requirements | Finding gaps and contradictions | 20 to 23, 30 | 94 points found, 14 of them blocking; one decision per gap |
| 2 Architecture | Checking against patterns and API rules | 11, 21, 70c | Guidelines as 405 checkable rules; a design review each run |
| 3 User stories and acceptance criteria | Collecting and checking them, adding corner cases, flagging untestable criteria | 10, 12, 20 | Fetched at a fixed version from the public requirements; criteria checked, every test traced to a criterion or a decision |
| 4 UX and UI | Drafting and testing screens | 50, 60 | UI built and tested in the browser |
| 5 Code | Writing code that follows the rules | 50 | Built from the specs and 221 decisions |
| 6 Testing | Writing tests blind to the code | 40, 45, 60, 70 | 551 of 552 tests passed; fuzzing, load test, scans |
| 7 Documentation | Writing and updating documentation | none yet | Little evidence yet |

Code is one step of seven. Most of the factory's work happens before the code: checking the input and writing decisions. In every step a person still decides: the operator approves each decision, and the owners of the specifications have the final word.

### How much AI does in the governance ring

![Inner ring of guidelines, patterns, principles and the Definition of Done, set up once by people; outer ring of governance with the share of AI per dimension: contracting none, sovereignty none, project management still to assess, security partly (evidence and triage), research mostly (people validate)](./docs/ai-share-governance.svg)

The inner ring, the guidelines, patterns, principles and the Definition of Done, is set up once by people and upgraded now and then; AI uses it as input to check every step, so there is little AI work in the ring itself. In the outer ring the share differs per dimension: contracting and sovereignty stay with people (people choose the level of sovereignty per type of data), project management is still to assess because no personal or contract data may go in, AI gathers evidence and triages findings for security, and AI does most of the research while people validate. All of it stays a human responsibility: AI gathers and drafts, a person decides and signs.

### How much AI writes, per step

![Share of the work written down by people and by AI in each of the seven steps: steps 1 to 3 people dictate and AI helps write and checks, step 4 together, steps 5 to 7 AI writes and people check](./docs/ai-share-steps.svg)

What moves along the steps is who writes the first version, not who decides. In the early steps people hold the intent; in the later steps AI writes from the specification and people check through tests, reviews and gates. The shares are indicative, based on the runs so far, not measured.

**"People write" means human-dictated.** A person decides what the text says. AI may help to write it down, word it and check it, but the content is the person's. Blue in both diagrams means exactly that.

### Another model for one step (11 December 2026)

Every agent step runs through the Claude Code CLI, so a step can run on another model by pointing that CLI elsewhere. `./factory run <component> <run> --agents F.yaml` lays an agents section over `build.yaml` for one run: the model per step, the provider and the environment for the CLI. Three providers are known to the AI risk check (`guidelines/ai-risk.yaml`): Anthropic, `ollama-local` (a model on this machine, nothing leaves it) and `ollama-cloud` (open-weight models on Ollama Cloud, called as `ollama-cloud/<model>:cloud` through the local Ollama daemon). Ollama Cloud runs outside the EU, so it gets **public material only**: Simpl's stories and specs are public, internal mails and documents are not. Its cost is left to Ollama's billing; the run records the tokens per step.

The test is a swap of one student, not of the exam: in an off-boarding run, DeepSeek V4 Pro writes the code and the tests stay those of run 7, unchanged and sealed, so the score compares with Claude's directly. Anything a person changes in that code is written down in the run's `HAND-FIXES.md` and counts against the model. Results: DeepSeek V4 Pro is NOT GOOD ENOUGH after two fix rounds (156 of 208 criteria pass, 75 %; held-out 53 of 54; one hand fix); Mistral stopped after its first fix round (37 of 208).

### Model benchmark as a routine (18 December 2026)

[`benchmark.py`](./pipeline/benchmark.py) turns the swap above into a repeatable run with a table. The project's `benchmark.yaml` names the exam (a GOOD ENOUGH run whose sealed suite never changes, today Off-boarding run 7), the role that is swapped (the code writer) and the contenders (an agents overlay each). `./factory benchmark run <contender>` copies the exam's suite into a new run `bench-<contender>-<date>`, checks that it is identical to the exam, seals it, and lets only the code writer work: no test writer, no suite review, no UI writer. It then runs the steps that decide the score (stack, suites, one fix round, verify) and the held-out checks, and stops a contender that runs longer than `max_hours`. `./factory benchmark table` writes `benchmark.md` in the project: code by, verdict, criteria passed, held-out, hours, cost and hand fixes per run, with the exam as the reference row and the earlier hand-made swaps included. `local_only: true` (the default) refuses any contender that is not a local model, so a benchmark costs no credits and nothing leaves the machine. `./factory benchmark run --due --yes` picks the contender whose last run is oldest, once `every_days` have passed; [`benchmark.plist.example`](./pipeline/benchmark.plist.example) is a schedule for it, not installed.

The table today:

| Run | Code by | Verdict | Criteria passed | Held-out | Hours | Cost USD |
|---|---|---|---|---|---|---|
| run7 (exam) | Claude (default) | GOOD ENOUGH | 208 of 208 | 54 of 54 | 3.3 | 24.63 |
| deepseek-b1 | DeepSeek V4 Pro, Ollama Cloud | NOT GOOD ENOUGH | 156 of 208 | 53 of 54 | 5.4 | billed by Ollama |
| mistral-b1 | Mistral Large 4, Ollama Cloud | NOT GOOD ENOUGH | 37 of 208 | 7 of 54 (auth broken) | 10.7 | billed by Ollama |

### Other spec-driven initiatives

GitHub Spec Kit, OpenSpec, Tessl, BMAD, the AIDE extension, Kiro and release-side factories such as LaunchDarkly are compared in [`docs/related-work.md`](./docs/related-work.md), with what this factory takes from each and outside evidence for its main choices.

### Running the seven steps: the spec-lifecycle skill

[`skills/spec-lifecycle/`](./skills/spec-lifecycle/SKILL.md) is a Claude Code skill that takes a new process through all seven steps. Steps 1 to 4 run the same loop: a writer agent drafts from a template and the approved earlier steps (in steps 1 and 3 from what people dictate), scripts check ids, traces, coverage and formats, two to eight reviewer agents look through one lens each without seeing the writer's reasoning, a verifier keeps only the findings that hold, the approver decides in `QUESTIONS.md`, and a carrier writes every approved answer into each step that traces to it. Steps 5 to 7 hand over to this factory (`./factory run`, then step 80), with a person deciding at the gates. It also covers changing course and delta specs for changes to existing components. The authoring briefs of steps 2 to 4 now live there.

To install, copy or symlink the folder into Claude Code's skills: `ln -s <path>/spec-factory/skills/spec-lifecycle ~/.claude/skills/spec-lifecycle` (or into a project's `.claude/skills/`).

### Checking stories and criteria: the stories skill

[`skills/stories/`](./skills/stories/SKILL.md) holds the checks for user stories and acceptance criteria: the mechanical ones (AC-S, AC-W), the judgement ones (AC-C), the severities, the finding format and the rules. Step 20 reads them from there, and a person can use the same skill by hand on one story or a set, so there is one copy. Each role is its own file and sees only its own part: `validate.md` and `complete.md` (drafting missing criteria and rewriting unclear ones; it also holds the one copy of how to write a criterion, which the step 3 writer of the spec-lifecycle skill follows). A completion is always validated in a fresh context. Inside a run, the brief names the file and the agent reads it; run agents get no skills of their own. For use by hand, install it like the skill above: `ln -s <path>/spec-factory/skills/stories ~/.claude/skills/stories`.

### Checking a business process: the business-process skill

[`skills/business-process/`](./skills/business-process/SKILL.md) holds the checks for a textual business process: the coverage ones (BP-01 to BP-04), the flow checks (order against the decided states, parties and hand-overs, failure paths, abuse), the severities, the finding format and the rules. Step 22 reads them from there, and a person can use the same skill by hand on one process, the same pattern as the stories skill. For use by hand: `ln -s <path>/spec-factory/skills/business-process ~/.claude/skills/business-process`.

### Skills from other repositories: pinned at a commit

A skill that is not part of the engine can still direct a step, so a project can swap it: the ArchiMate notation for BPMN, for example (`STD-07`). `project.yaml` names it with its repository, its folder there and a full commit (a branch, tag or short id is refused, so the pin cannot move):

```yaml
skills:
  archimate:
    repo: https://github.com/barrynauta/claude-code-skills.git
    path: archimate
    commit: f16b9f0a0e96f46c8e5d0a6cbdd468f42a62648f
```

[`skills_pin.py`](./pipeline/skills_pin.py) fetches exactly that commit into `<project>/.skills/<name>/` with a `PIN.json` (repository, folder, commit, a SHA-256 per file) and checks the copy at every use: a changed file stops the step. `./factory run` fetches and checks the pinned skills before it takes the engine seal, and the seal covers the copies, so no agent can change one during a run (agents may not write in the project folder at all). To take a newer version, change the commit: the next use fetches it. `./factory skills_pin` fetches and lists them, `--check` only checks. The copies can be rebuilt from the pin, so a project can leave `.skills/` out of its own repository. Step 13c uses the archimate skill when it is pinned: its `check_model.py` runs on the generated model and writes `retro/process-model-check.json`.

## Running it beyond an experiment

Today the factory runs on one laptop, with one AI vendor for both writers. To run it for a programme, it needs:

| Layer | What | Why |
|---|---|---|
| Sandbox | A machine of its own: command line, admin rights inside the sandbox only, installs through a package mirror or allowlist, Docker | The agents install, build and test by themselves |
| Model per role | A small model for extraction (a local one only for input that is not public), the strongest coding model for the code writer, a different model family for the test writer | Each role needs a different model; checks stay independent |
| Model access | An API, not a chat page; EU-located at least, EU-managed for production | Runs repeat without a person copying input and answers |
| Gateway | One entry point in front of all models | Keys, budgets, logs and routing in one place |
| Computing power | Sandbox: about 8 to 16 cores, 32 to 64 GB memory, 200 GB disk, no GPU. Own models: about one GPU for a small model, 2 to 4 for a large coding model, a full 8-GPU server for the largest open models | Rough sizes, to check with the host |
| Records | Every run logged: inputs, model, settings, cost, results (`RUN.json`, and every step in detail in `report/RUNLOG.jsonl`) | Repeatable and auditable |

The sandbox is thrown away and rebuilt from a script, holds no secrets, and reaches only the model API, the Git platform and the package mirror.

### Team size: why a few experts, not a big team

SAIL is run by a small team of experts, with AI doing the volume work. Two well-known findings support the small-team half of that model. Brooks (*The Mythical Man-Month*, 1975) showed that communication paths grow as n(n-1)/2, so every extra person adds coordination work. Putnam's software equation (*IEEE Transactions on Software Engineering*, 1978; the SLIM model of QSM) shows that compressing a schedule with more people raises the effort by roughly the fourth power, and that below a minimum time no number of people delivers. QSM's team-size studies of completed projects found that large teams finish only slightly sooner than small ones, at several times the effort and with more defects; teams of about 3 to 7 people did best.

This data comes from development before AI. It supports keeping the team small; it proves nothing yet about how much AI adds. SAIL can measure that itself: `RUN.json` records the cost and duration of every run, and over time these records form a reference class to compare against the traditional figures.

### AI risk, set in the governance layer and checked per run

The AI risk classification belongs to the governance ring, not to a component: it is set once by the people who own governance, in the project's `governance/ai-risk.yaml`, and every component inherits it. A component may only make it stricter in its `build.yaml` (`ai_risk`, for example a higher `data_level` for a run fed with Jira content); a looser value is refused. `project.yaml` `ai_risk` is read as the governance value when the file is absent.

```yaml
# governance/ai-risk.yaml
ai_risk:
  ai_act_tier: minimal   # the EU AI Act tier of the system built: prohibited, high-risk, limited, minimal
  data_level: 1          # what the run feeds to AI: 1 PA, 2 Commission use, 3 SNC, 4 EU classified
  rationale: why these two values
  confirmed_by: the person who checked it
  account: corporate     # corporate accounts, not personal ones
```

The gate of step 30b ([`pipeline/ai_risk.py`](./pipeline/ai_risk.py), called by [`check_gate.py`](./pipeline/check_gate.py)) and `run.py`, before any step, refuse the run when the governance declaration is missing or a component loosens it, the tier is prohibited, the data level is 4, a high-risk tier or level 3 has no `confirmed_by`, the account is personal, or a model, provider or tool in `build.yaml` is not allowed at the declared level. The allow-list is [`guidelines/ai-risk.yaml`](./guidelines/ai-risk.yaml); a project can override it.

| Data level | Examples | Providers allowed |
|---|---|---|
| 1 Publicly available (PA) | published specs and code (EUPL), published pages | external with a corporate account, cleared corporate services, Commission internal, local |
| 2 Commission use (CU) | Jira, Confluence, minutes, drafts | corporate services cleared for CU, Commission internal (GPT@EC, Mistral on AI@EC), local; no web tools |
| 3 Sensitive non-classified (SNC) | personal data, unfixed security findings, offers | Commission internal cleared for SNC only (Mistral on AI@EC); no web tools; needs `confirmed_by` |
| 4 EU classified | RESTREINT UE and higher | none: the run is refused |

The four data levels are **provisional, to confirm against the AI@EC risk-level guidance**: they follow the Commission's information markings as the AI@EC Platform documentation uses them (each provider has a `max_level`: GPT@EC up to CU, the Mistral models also SNC), with the Commission's guide for staff on generative AI and CNECT's conditions for a contractor's use of AI (no non-public data in external tools, corporate accounts, a last human eye, an acknowledgement line). A data space component such as a Simpl-Open service is most likely `minimal` under the AI Act: it takes no decisions about natural persons, is not an Annex III use and does not talk to people as an AI. That is a working assumption, not legal advice.

**To do:** obtain the official AI@EC risk-level guidance and which corporate services are cleared for Commission use, then confirm or correct the four data levels and the allow-list in `guidelines/ai-risk.yaml`; until then every gate report marks the classification provisional.

The final report gets an "AI use" section from the engine (not from an agent): the tier, the level, the providers and models, who confirmed it, the last-human-eye note and the acknowledgement line, for example `© European Union 2026. Some content was created using Claude Code (Anthropic, models sonnet).` Tests: [`pipeline/test_ai_risk.py`](./pipeline/test_ai_risk.py).

## Plain questions (beginner's mind review, 9 December 2026)

The questions a newcomer to testing would ask on the first day, answered honestly, with Barry's decisions of 9 December 2026. The line between the experiment and later is deliberate: in the experiment agents may check agents where the code is disposable; beyond it a person reads the tests and all of the code. Spec gaps are fixed in the specification first; a coding bug is fixed and keeps its test.

| # | Question | Answer today | Proposed fix | Status |
|---|---|---|---|---|
| 1 | Does every bug get a test? | Yes for coding bugs, since 9 Dec 2026: the component's `regressions/` register, taken into every suite (steps 40, 45, 70). Spec gaps go to a decision. | Done | done |
| 2 | Does an old bug that comes back stop the release? | Yes, since 9 Dec 2026: `verify.py` lists a failing regression, or a live one without a scenario (exit 3), and `acceptance.py` decides by its severity: blocker and major stop the run, minor does not (since 10 Dec 2026). The run still gets its report. | Only a person lifts it: a decision with status `approved` or `confirmed`, named in `Retired by` of the register | done |
| 3 | Does someone check the tests themselves, not only whether they pass? | In the experiment: a second agent reviews the suite (step 45), which is enough for now (Barry, 9 Dec 2026). | Beyond the experiment: a person reads the tests (human in the loop, always) | decided: agent now, person later |
| 4 | Does the generated code run anywhere outside the factory? | Only off-boarding, on the full Simpl stack (49 of 49 smoke). Vocabulary Manager and Onboarding ran only against their stubs, and Onboarding's suite against upstream. | Every accepted build runs once on a real stack before it is called done, with the smoke results in the run report (agreed 9 Dec 2026) | agreed, to build |
| 5 | Are the results stable, or do some tests pass one time and fail the next? | Since 9 Dec 2026: step `rerun` runs the API and UI suites a second time on the same build (`reports/rerun/`); `verify.py` counts a scenario whose result changed as unstable and failed, and lists it. Off with `tests.rerun: false` in build.yaml. | Done | done |
| 6 | Can someone else repeat a run and get the same result? | The inputs are frozen and recorded (`SOURCES.json`, `RUN.json`). The code differs per run, and that is the point: the code is disposable; the specifications, the tests and the output are what matter (Barry, 9 Dec 2026). | The claim is "same inputs, same tests pass", not "same code" | decided |
| 7 | Who reads the generated code? | In the experiment nobody needs to: the code is disposable (question 6); an agent reviews the design (70c). | Beyond the experiment: a person reads all of the code, and a dedicated security scan runs on it. Human in the loop, always (Barry, 9 Dec 2026) | decided: not in the experiment, always later |

## Model routing: which model does which job

Since 17 Dec 2026 every agent call belongs to a role ([`guidelines/model-routing.yaml`](./guidelines/model-routing.yaml), [`pipeline/routing.py`](./pipeline/routing.py)): extract, validate_specs, author, augment, decisions, code_backend, code_ui, tests_api, tests_ui, review_suite, review_design, security, documentation, report. Each role has a tier (light, standard, heavy). The model of a call is, first match wins: `agents.models.<label>` (the old per-step setting), `agents.roles.<role>.model`, `agents.tiers.<tier>`, `agents.model`. The routing file names no model, so a run without a routing choice behaves as before.

The provider follows from the model name (`models` in `guidelines/ai-risk.yaml`), so one run can mix providers; the AI risk check covers every model a role resolves to, and `agents.runtimes.<provider>.env` holds what the command line needs to reach a provider other than the run's. `RUN.json` records per role the model, who set it and the model family; each agent record names its role and provider.

Independence: tests and reviews must run on another model family than the code they judge (`independent_of`). The check warns this cycle (`independence: warn`) and stops the run from the next cycle on (`enforce`). Today every role runs on the same family, so it lists five pairs. `python3 pipeline/routing.py <component>` prints the role table and the check. Roles without an engine agent yet (extract, author, security, documentation, ...) are listed so a project can already choose their model; the agents follow. Agents run through the Claude Code command line, so a model outside Anthropic and Ollama needs another runtime first. Tests: [`pipeline/test_routing.py`](./pipeline/test_routing.py).

Split code writer (`agents.split_code: true`, off by default, for the next cycle): step 50 becomes two agents in the same workspace. The backend writer builds everything but the UI and leaves `work/UI-HANDOVER.md`; then the UI writer builds `work/ui/` on the running backend and may touch the compose file and `stack.sh images` only. The test writer still runs next to them. In the fix round the backend writer goes first; the UI writer then gets the failed UI scenarios and the backend writer's answer, in its own session. Roles `code_backend` (labels `write_code`, `fix_55`) and `code_ui` (`write_ui`, `fix_55_ui`), so each can get its own model. Brief sections: the `split` headings in [`pipeline/50-code-writer.md`](./pipeline/50-code-writer.md).

## Technology stack, part of the specifications

The libraries, their versions and the repository layout are part of the specifications: the outer layer, next to the API, coding and security guidelines (Barry, 9 Dec 2026). Each component names the stack of its upstream domain in `build.yaml` (`technology_stack: guidelines/technology-stack-<domain>.yaml`; `project.yaml` may give a default), taken from the upstream components of that domain and frozen with a date. Domains differ upstream: participant management is Angular with EUI, the data domain Vue. `prepare_run.py` gives it to the code writer and the test writers; the code writer builds on exactly that stack. `check_stack.py` (step 70a) compares every `pom.xml` and `package.json` of the build with it, and checks the repository layout; a mismatch is an observed check since the good enough bar (10 Dec 2026): reported, not blocking. A decision a person approved can allow a deviation: with a field `stack_deviation` (`items`, optionally `runs`) in `decisions.json`, the row shows "approved" with the decision id. Decisions about the stack have the level `guidelines`. Tested 9 Dec 2026: the upstream Identity Provider passes 46 of 46 checks, Off-boarding run 5 (built on a stack of its own choosing) 6 of 46. **Other build systems (19 Dec 2026).** The stack file may name its build systems, `build_systems: [maven, npm, swiftpm]`; without the list the check reads Maven for a `backend` section and npm for a `frontend` section, as before. Maven and npm keep their detailed checks; any other build system is read by a small reader in [`build_readers.py`](./pipeline/build_readers.py) (one function from manifest to facts) and checked against the stack's section of the same name: language version, platforms, required packages with an exact or prefix version, and `not_used`. Swift Package Manager is the first (`Package.swift` and `Package.resolved`), for a native macOS app. A build system the stack names without a reader is reported "not checked", never failed; adding one is a function and a line in `READERS`. Checked against Schema Manager run 3 (43 of 43) and Off-boarding run 8 (46 of 46): the same rows before and after.

## Solution architecture templates (SATs)

Every project names its **solution architecture template**: `sat` and `channels` in `project.yaml` (factory) or `lifecycle.yaml` (spec-lifecycle); without them a run stops with a message. A SAT ([`sats/`](./sats/README.md)) describes one type of solution along the life cycle: per step what is written, with which brief, templates and inputs; the UI channels and their step 4; the NFRs that need a measurable target, with defaults; the rule packs; the reviewer lenses; and the factory steps, tests and build. It is the EIRA way of working applied to SAIL: the type of solution decides which reference architecture and guidelines apply. The first, `dsc` (Data Space Component SAT, channel `web`), is what SAIL did before SATs existed, so Simpl-Open and DOME Bridge see no change apart from naming it. The Personal App SAT (`pna`, channels `macos` and `cli`) is for personal apps such as Focus app v2: user flows instead of business processes, an architecture of a shared core with front ends, a storage protocol, CLI and file format instead of OpenAPI, the core engine rules plus 18 native app rules (NAT-), desktop NFRs, and step 4 per channel. The factory follows each SAT's `factory` section (20 Dec 2026): `steps` (the scripts of steps 21, 22 and 23 stop quietly when the SAT has no such step), `briefs` (the SAT's own briefs for steps 40, 50, 60 and 70c, with the engine's headings; a heading the SAT's file lacks comes from the engine) and `run_skip` (orchestrator steps it does not run, with the reason, marked done in RUN.json). For `pna`: tests through the CLI and the data files with behave, XCUITest for the screens converted to behave JSON, `stack.sh up` builds with Swift and Xcode and places the CLI and the app, no images, no store-down and no fuzzing. `dsc` names none of these, so Simpl-Open runs exactly as before (checked: the same briefs, and the same step 21 output for Contract Manager). Design and decisions: [`docs/solution-architecture-templates.md`](./docs/solution-architecture-templates.md).

## Engine rules

Next to its own guidelines, each project takes the engine rules it chooses ([`guidelines/rules.md`](./guidelines/rules.md), 178 rules, built by [`guidelines/build_rules.py`](./guidelines/build_rules.py)).

**Rule packs (20 Dec 2026).** The engine rules assumed that every solution is a set of services: a native app was checked against health endpoints, containers and the Belgif REST guide. Each engine rule now belongs to one pack ([`guidelines/packs.yaml`](./guidelines/packs.yaml)): `core` (42 rules: DDD, OWASP Top 10, reuse, measurable NFRs) for any kind of solution, `services` (136 rules: MACH, microservices, OWASP API Security, SOA, Belgif, and the NFR and OWASP rules that only a running service can meet) for service-based ones. A factory project names its packs in `project.yaml` (`rule_packs: [core]`) and may leave out single engine rules with a reason (`rules_excluded: {NFR-09: "..."}`); a spec-lifecycle process does the same in the `rules` section of `lifecycle.yaml`, and `skills/spec-lifecycle/scripts/rules.py` writes its `RULES.md`, the only rules its writers and reviewers read. The project's own rules are never filtered. Without `rule_packs` a project takes the packs of its SAT. `load_rules()` applies the choice, so the build input, the checks and the verification only hold the chosen rules; a step brief that names a rule the project did not take finds nothing to check. Unknown packs, unknown rule ids and exclusions without a reason stop the run.

| Prefix | What | Source |
|---|---|---|
| DDD | Domain-driven design: one ubiquitous language, entities in the APIs, boundaries | [`guidelines/ddd.md`](./guidelines/ddd.md) |
| MACH | Microservices, API-first, Cloud-native, Headless | the factory's reading of the MACH Alliance principles |
| MSV | Microservices: boundaries, data ownership, events, resilience, sagas, observability | Lewis and Fowler, Newman, Richardson |
| OWT | OWASP Top 10:2025 as checks on specifications | OWASP (CC BY 3.0); wording the factory's |
| OWA | OWASP API Security Top 10 2023 as checks on specifications | OWASP; wording the factory's |
| REUSE | Reuse first: frameworks, products, standard protocols, named patterns, the project's reuse catalogue | the factory's own; ISO/IEC 25010, Erl, EIF |
| NFR | Quality attributes with measurable targets, tested or measured in step 70; which NFRs exist is the fixed catalogue `guidelines/nfr-catalogue.yaml`, how far each applies is the SAT's choice | ISO/IEC 25010:2023 characteristics; Bass, Clements, Kazman; wording the factory's |
| PRIN | Design principles of the build in the TOGAF format: keep it simple, build only what is asked, an abstraction needs a second use, size measured, configure what varies, convention over configuration | the factory's own (21 Dec 2026); KISS, YAGNI (Beck, Jeffries), rule of three (Fowler), twelve-factor III, convention over configuration |
| SOA | Service design principles and patterns not covered by MACH and MSV: abstraction, consumer-agnostic contracts, discoverability, composability, autonomy, one contract, canonical data per domain, published policy | Erl (2007, 2009); wording the factory's |
| BLG | Belgif REST API guide, every rule with its own id | [belgif/rest-guide](https://github.com/belgif/rest-guide), Apache 2.0, copy in [`guidelines/sources/belgif/`](./guidelines/sources/belgif/NOTICE.md) |

Steps 20b (cross-cutting questions), 21b (API review), 23b (domain language) and 30a (decisions) use them, the code writer (50) gets every rule tagged for building, and 70c reviews the build against every review rule tagged 70; the briefs name which. Rule sets considered and left out on purpose, such as the Gang of Four patterns, are in [`guidelines/excluded.md`](./guidelines/excluded.md).

## Requirements

Python 3.11 or later with PyYAML. Step 70 also uses Schemathesis 4.x for API fuzzing and Trivy for the scans, when installed. Two open-source tools from Aikido, added 17 Dec 2026, both report only until the next cycle:

- **Opengrep** (open fork of Semgrep CE, LGPL 2.1) scans the build next to Semgrep, with a local copy of the open [opengrep-rules](https://github.com/opengrep/opengrep-rules) (`$OPENGREP_RULES`, default `~/src/opengrep-rules`; folders in `security.opengrep_configs`). No registry call, nothing leaves the machine. Its findings are listed as observed and do not enter the cycle comparison. First try on Schema Manager run 3: 18 warnings, none blocking.
- **Safe Chain** (`npm i -g @aikidosec/safe-chain`, then `safe-chain setup-ci`) puts its shims first on the agents' PATH, so every npm, npx, yarn, pnpm and pip install goes through a local proxy that blocks known malware before install scripts run. Tokenless, no build data sent; it downloads the public Aikido malware list, which can be mirrored (`SAFE_CHAIN_MALWARE_LIST_BASE_URL`). Maven is not covered. Off with `security.safe_chain: false`; the log is `report/security/safe-chain-<agent>.log`.

The Aikido cloud platform itself is not used: it runs on AWS in Ireland, EU-located but not EU-managed. Step 10 reads public GitLab projects without a token. The user stories and their acceptance criteria are public too: the Simpl-Open requirements are published on code.europa.eu under [`simpl-open/foundations/requirements`](https://code.europa.eu/simpl/simpl-open/foundations/requirements). `collect_stories.py` reads them from there (`--from-requirements`), without a token or a model. Before they were published, the first runs fetched the stories from the programme's Jira with a personal access token (`JIRA_PAT`) and converted them on a local model through Ollama, so the text did not leave the machine; that mode is kept for a project whose stories are not public (`stories.source: jira` in the manifest). A Jira token is still needed when a manifest lists its stories by a Jira query instead of by key. The *b* parts were written for Claude Code agents; `run.py` calls them through the Claude Code CLI (`claude -p`).

## Writing rules

Everything the factory writes uses plain English and short sentences. Findings cite ids and judge the specification, never the people who wrote it.
