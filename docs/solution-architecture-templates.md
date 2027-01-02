# Solution architecture templates (SATs) in SAIL

Status: **proposed**, 20 Dec 2026; structure, default and split decided the same day (see the end); names decided the same day. Approver: Barry (architect). Follows the rule packs of the same day (`guidelines/packs.yaml`), which are the first, smallest part of this design.

## Problem

SAIL was built for Simpl-Open: services with REST APIs and web user interfaces. That shape is not only in the rules. It is in every step:

- step 1 writes business processes (BP);
- step 2 writes OpenAPI files and business process views, against a style OpenAPI and a reuse catalogue of services;
- step 3 writes criteria about status codes and error formats;
- step 4 designs web screens for roles, with ARIA labels, e-mails and the API operation behind each action;
- the factory validates APIs, business processes and a CDM (steps 20 to 23), tests over HTTP and in a browser (40, 60), fuzzes and load-tests a server, and checks Maven, npm and containers (70).

A native desktop app such as Focus app v2 has none of these. It has user flows, a storage protocol, a CLI and a file format, criteria about a clock and sleep and wake, a menu bar popover and widgets, and tests through a CLI and XCUITest. The PREP gaps E2 to E5 are symptoms: each one is an "if not a service" in a script.

## Idea

A **solution architecture template (SAT)** describes one type of solution for every step of the life cycle: what each step writes, in which format, against which rules and references, which reviewer lenses look at it, and how the factory builds, tests and checks it. A project names its SAT; the engine has no default shape of its own.

This is the EIRA way of working applied to SAIL: the type of solution decides which reference architecture, building blocks and guidelines apply.

## Two levels: the solution type and its user interfaces

The UX and the UI tests differ more between channels than the architecture does (Simpl's web screens against a Mac menu bar app), and one solution can have several channels (Focus: the Mac app and a CLI on the same core). So a SAT has two levels:

- **Solution type** (Data Space Component SAT `dsc`, Personal App SAT `pna`): steps 1 to 3, the architecture rules, the build, the checks.
- **UI channels** (`web`, `macos`, `cli`, later `ios`, `widget`): step 4, the UI criteria of step 3, the UI tests of step 60, the UX lens.

A project names one solution type and one or more channels:

| Project | Solution type | Channels |
|---|---|---|
| Simpl-Open components, DOME Bridge | Data Space Component SAT (`dsc`) | web |
| Focus app v2 | Personal App SAT (`pna`) | macos, cli |

## What a SAT holds, per step

| Step | Data Space Component SAT (`dsc`) + `web` (Simpl) | Personal App SAT (`pna`) + `macos`, `cli` (Focus) |
|---|---|---|
| 1 Requirements | business processes (BP), actors as roles | user flows (FLOW), one user |
| 2 Architecture | rule packs `core` + `services`; OpenAPI per interface, BP overview and detailed views; inputs: style OpenAPI, reuse catalogue, programme architecture | rule pack `core` + native-app rules; interfaces as a Swift protocol, CLI commands with JSON output and a file format grammar; inputs: interface style, landscape of local tools that share the data, reuse catalogue of frameworks |
| 3 Stories | criteria on status codes, error format, roles | criteria on states, a fake clock, sleep and wake, outside file changes |
| 4 UX and UI (per channel) | web: screens per role, ARIA and WCAG 2.1 AA, e-mails, the API operation per action, wireframes | macos: Apple HIG, menu bar popover and window, widgets per family, VoiceOver and Dynamic Type, notifications, light and dark; cli: commands, flags, output (plain and JSON), exit codes, help texts |
| NFRs | the quality attributes and default measures of a service: availability, RTO and RPO with a tested restore, p95 per operation under a stated load, throughput, health and graceful shutdown, structured logs with a correlation id | the quality attributes of a desktop app: launch time, memory at rest, energy use (a timer runs all day), crash-free use, data integrity (no lost item, atomic writes, conflict copies), timers right after sleep and wake, time zones and DST, minimum OS version |
| Definition of Done | default items of a service release: every criterion met (untested is not met), no known bug back, no server error under fuzzing, no critical or high vulnerability, the quality gate, coverage, the stack, the NFRs (person), known bugs fixed or accepted, documentation, the product owner accepts, code and documentation pushed | default items of a personal app: every criterion met, no known bug back, no critical or high finding, coverage of the shared core, the stack, the NFRs, bugs fixed or accepted, acceptance right after delivery and code and documentation committed (all four by the user) |
| Reviewer lenses | requirements, architecture, api, security, testability, ux, consistency, operations | the same without api; ux per channel |
| Factory 20 to 23 | ACs, API, BP, domain (CDM) | ACs, user flows, data model; no API or CDM checks |
| Tests 40, 60 | HTTP suites, Playwright, Schemathesis fuzzing, load per operation | through the CLI and the storage folder, XCUITest for the screens, a large-board test |
| Checks 70 | Maven, npm, containers, Trivy images | Swift Package Manager, signing, gitleaks, Semgrep |
| Documentation 80 | API and operator guides | user guide, CLI reference |
| Deployment 90 | container images and a Helm chart; trial on Kubernetes in a throwaway Linux machine; ends with a release candidate for the programme's pipeline; a person approves every part | app bundle, CLI and DMG; trial on a clean, throwaway Mac; the user's own Mac or a published DMG; approval only before something is published |

## Shape in the engine

```
sats/
  solution-types/
    dsc/sat.yaml             # Data Space Component SAT: rule packs, step templates, lenses, factory steps and test kinds
    pna/sat.yaml             # Personal App SAT
  channels/
    web/channel.yaml         # step 4 brief and templates, UI criteria checks, UI test kind
    macos/channel.yaml
    cli/channel.yaml
```

- `sat.yaml` names, per step: the writer brief and templates, the required inputs, the rule packs, the id prefixes (BP or FLOW), the lenses, and per factory step whether it runs and with which brief.
- A step that is the same for every SAT keeps its one brief; a SAT only names what differs. The briefs in `skills/spec-lifecycle/agents/` and `pipeline/` stay the shared base; SAT-specific briefs live next to their `sat.yaml`.
- `lifecycle.yaml` and `project.yaml` must name `sat` (`dsc`, `pna`) and `channels`; without them a run stops and says so. Everything a SAT sets can still be overridden per project (as the rules section does now), and each override is visible in the resolved settings.
- A script resolves the SAT into the process folder (as `rules.py` does for the rules): `RULES.md`, and a `SAT.md` that lists the briefs, templates, lenses and factory steps that apply, so writers, reviewers and the factory read one resolved file.

## Steps to build it

1. Rule packs (done, branch `feat/project-rule-packs`).
2. (done, 20 Dec 2026, branch `feat/sat-dsc`) The Data Space Component SAT (`dsc`) + `web` from what SAIL has today, with no change in behaviour: Simpl-Open must give the same results.
3. (done, 20 Dec 2026, branch `feat/sat-pna`) The Personal App SAT (`pna`) + `macos` + `cli` for Focus app v2: FLOW in step 1, the step 2 template for protocols, CLI and file formats, the step 4 briefs per channel, the native-app rules (NAT-01 to NAT-18).
4. (done, 20 Dec 2026, branch `feat/sat-factory`) The factory follows the SAT: `steps`, `briefs` and `run_skip` in `sat.yaml` (PREP gaps E2 to E5 of Focus app v2).
5. Later channels as needed: `ios`, `widget` (a Claude artifact widget, for which the iphone-widget-builder skill already sets the rules).

NFRs: the set is fixed, the use is the type's (22 Dec 2026). The engine holds one NFR catalogue, [`guidelines/nfr-catalogue.yaml`](../guidelines/nfr-catalogue.yaml): 17 kinds after ISO/IEC 25010:2023 (performance, capacity, resource use, availability, recovery, fault tolerance, data integrity, time correctness, security, privacy, interoperability, compatibility, usability, accessibility, maintainability, operability, portability). Each SAT states every item: `required` or `optional` with a default target and how it is measured (test, load, measurement, review, person), or `n/a` with the reason; a project's requirements set the target and may change a default. A channel adds to an item for its own surface (web: WCAG 2.1 AA and page load; macos: VoiceOver and popover time; cli: exit codes, `--json` and command time) but cannot turn on what the SAT ruled out. `sats/nfr.py` checks it, and resolving a SAT fails when an item is missing or an `n/a` has no reason; SAT.md shows the applied table. The engine rules NFR-01 to NFR-13 still say how an NFR is written and tested.

Deployment: each SAT has a `deploy` section (2 Jan 2027, [ADR-002](./adr/ADR-002-deployment-step.md)): package, trial environment, smoke test, upgrade and rollback, target and approval. `sats/sat.py` refuses a SAT that runs step 90 without it, and SAT.md shows it. The step itself is [`pipeline/90-deploy.md`](../pipeline/90-deploy.md).

## Decisions

| # | Question | Decision (Barry, 20 Dec 2026) |
|---|---|---|
| 1 | Two levels (solution type and channels), or one SAT per combination? | Two levels |
| 2 | Names of the solution types and channels | EIRA style: **Data Space Component SAT** (id `dsc`, Simpl-Open, DOME Bridge) and **Personal App SAT** (id `pna`, Focus app v2 and Barry's other personal apps); channels `web`, `macos`, `cli` |
| 3 | A default SAT when a project names none, or every project must name one? | Every project must name one; Simpl-Open's projects get theirs in the same pull request |
| 4 | One pull request or two? | Two: the Simpl SAT first with a regression run, then the native one |

## The Definition of Done (21 December 2026)

Each SAT has a `dod` list: the default Definition of Done of its solution type, a check right after delivery, before the product is used. A project replaces it with its own list (`dod` in project.yaml or lifecycle.yaml); the programme's Definition of Done wins over the SAT's. Each item says how it is verified: `all_criteria`, one of the acceptance checks, `person` with `who`, or `none`. SAT.md shows the list that applies, and every run's acceptance report maps the run to it item by item (engine rules DOD-01 to DOD-03, core pack). The mapping never changes the good enough verdict.
