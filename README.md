# SAIL

[![License](https://img.shields.io/github/license/barrynauta/sail)](LICENSE) ![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white) [![Release](https://img.shields.io/github/v/release/barrynauta/sail)](https://github.com/barrynauta/sail/releases) [![Claude Code](https://img.shields.io/badge/Claude_Code-D97757?logo=claude&logoColor=white)](https://claude.com/claude-code)

<img src="media/sail-logo.jpg" width="512" alt="SAIL: Specification-based AI Lab">

**SAIL** (Specification-based AI Lab), formerly the spec factory, orchestrates AI agents and human experts to turn software specifications into a tested build.

It reads the specs (user stories with acceptance criteria, API definitions, data models, business processes) the way a builder would, before anything is built. It finds where they are incomplete, ambiguous or contradictory, asks the spec owners, and closes every gap with a recorded decision. Then a test writer and a code writer, who never see each other's work, build and test the same thing, and the engine checks the result.

**Personal project**, for learning and experiment. It was first applied to the Simpl-Open programme of the European Commission; that instance is a personal test, not commissioned by or speaking for the Commission or its contractors.

## Why

AI writes code fast, but from unclear specs it writes the wrong thing fast. SAIL puts the effort before the code: the specifications, the decisions, the rules and the tests are what people keep healthy. The code can be thrown away and generated again. A change starts in a specification or a decision, never in the code.

## Where SAIL fits in the life cycle

![The software life cycle as eight numbered steps around the spec, inside a ring of guidelines and a ring of governance](./docs/lifecycle.svg)

The spec sits in the centre of the software life cycle. Steps 1 to 4 (requirements, architecture, user stories with acceptance criteria, UX and UI) are SAIL's input, steps 5 to 8 (code, testing, documentation, deployment) its output, and what a run learns goes back into the spec as decisions. The inner ring is the approved baseline every step follows: guidelines, patterns, principles, standards and the Definition of Done, changed only through an architecture decision record (ADR). The outer ring is the governance around it: contracting, sovereignty, security, research and project management. SAIL does not cover the outer ring; an organisation that uses it does. More, with how much AI does per step: [docs/lifecycle.md](./docs/lifecycle.md).

## One life cycle, a template per type of solution

A service in a data space and an app on your own Mac go through the same eight steps, but not in the same way. A **solution architecture template** (SAT) describes one type of solution along those steps: what each step writes and in which format, the rules it follows, the quality targets it needs, who reviews it, and how it is built, tested and deployed. Every project names its SAT and its user interface channels; without them a run stops.

| SAT | For | Channels | What is typical |
|---|---|---|---|
| Data Space Component (`dsc`) | services with an API, such as the Simpl-Open components | `web` | business processes, OpenAPI definitions, a common data model |
| Personal App (`pna`) | apps for one user with local data, such as [Quadrant](https://github.com/barrynauta/quadrant) and [Werf](https://github.com/barrynauta/werf) | `macos`, `cli` | starts from situations in the user's day, and a walkthrough of a clickable mock-up before the architecture |

A new type of solution gets its own SAT; the engine stays the same. More: [sats/README.md](./sats/README.md) and [docs/solution-architecture-templates.md](./docs/solution-architecture-templates.md).

## How it works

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

  subgraph REL["Release (by hand for now)"]
    direction TB
    S80["80 Documentation"]
    S90["90 Deployment: package,<br/>trial install, approval"]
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
  S70 --> S80 --> S90
  S90 -.->|gaps in the guide| S80
  S29 -.->|questions| OWN(["Spec owners"])
  OWN -.->|answers: a new input set| S10
```

1. **Prepare (10 to 13).** Collect a frozen, pinned input set, scan it for prompt injection, turn the guidelines into numbered rules, give every story, criterion and operation a stable id.
2. **Validate (20 to 23).** Scripts find candidates, agents judge them: acceptance criteria, APIs, business processes, domain language.
3. **Decide (29, 30).** Questions go to the spec owners; every gap gets a decision a person approves. A gate stops the build until every blocker is closed.
4. **Build (40 to 60).** A test writer and a code writer in isolated workspaces, a second reader for the suite, UI tests against the running build.
5. **Verify (70).** The suite, a rerun for unstable tests, fuzzing, scans, a load test, an independent design review and a report with one verdict: GOOD ENOUGH or NOT GOOD ENOUGH (CANNOT VERIFY from the next cycle, when a deciding check has no result).
6. **Document (80).** A fresh agent writes the guides from the specs, the decisions and the build, and checks them against the running build. A person approves them. Started by hand.
7. **Deploy (90).** The build is packaged, and a fresh agent installs it in a clean, throwaway environment with the guide alone. A person approves the release. New on 2 January 2027, a brief only, not tried on a run yet.

Each step in detail, with its files: [docs/pipeline.md](./docs/pipeline.md).

## Quick start

The engine (this repository) holds the steps, scripts and agent briefs. A **project** is a folder with one programme's data:

```
<project>/
  project.yaml        engine path and pinned commit, conventions, rule packs, SAT and channels
  factory             wrapper: ./factory <script> <args> runs the engine script for this project
  guidelines/         the programme's guidelines, and rules.json from step 11
  components/<name>/  sources.yaml, build.yaml, specs/, inventory/, validation/, decisions/
```

The commands you use most:

| Command | What it does |
|---|---|
| `./factory check_gate <component>` | Is the component ready to build? |
| `./factory run <component> <run>` | A whole build run, steps 40 to 70, in one command (`--from <step>` resumes, `--dry-run` shows the plan) |
| `./factory baseline <component> <base> <new>` | Patch an accepted build: one more fix round and the checks |
| `./factory extend <component> <base> <new>` | Add new scope on top of an accepted build, with frozen parts |
| `./factory runlog <component> <run>` | What happened in a run, step by step |
| `./factory status [run] [--watch] [--json]` | Where a run is, its time and cost per step and agent, warnings near a cost limit |
| [`apps/sail-status`](apps/sail-status/README.md) | The same in the macOS menu bar: the running run, its step and time, notifications when a run ends, pauses or fails |
| `./factory workflow list` | Other ways in: retro-documentation of existing code, and more planned |
| `./factory benchmark table` | How other models do as code writer on a fixed exam |

Requirements: Python 3.11 or later with PyYAML, Claude Code (agents run through `claude -p`), Docker for service builds. Optional tools (Schemathesis, Trivy, Semgrep, Opengrep, SonarQube CE): [docs/requirements.md](./docs/requirements.md).

## When is a run done?

A run is **good enough** when three checks hold: no earlier bug comes back, fuzzing causes no server error, and at least 90 % of the tested criteria pass. Everything else goes on a known-issues list. The bar is frozen per cycle, and after two patch rounds a person decides. Good enough is not done: the project's Definition of Done is mapped in every report. Details: [docs/good-enough.md](./docs/good-enough.md).

## What keeps the agents honest

- The test writer and the code writer never see each other's work; they meet only through the specs and decisions.
- The test suite is sealed with a hash; a code writer that changes a test stops the run.
- The engine itself (briefs, scripts, rules) is sealed too, and agents run without the user's own settings, skills or tools.
- Held-out checks live outside the run, where no agent can read them.
- Tests and reviews should run on another model family than the code they judge (a warning in this cycle).
- Every run is recorded: inputs, models, cost, every step and every command (`RUN.json`, `report/RUNLOG.jsonl`).
- An AI risk declaration in the project's governance is checked before any step.

## Read more

| Topic | Where |
|---|---|
| A short introduction in four slides | [PowerPoint](./presentations/spec-factory.pptx), [PDF](./presentations/spec-factory.pdf) |
| The steps, the run and its safeguards | [docs/pipeline.md](./docs/pipeline.md) |
| UI tests of a native app in a throwaway VM | [docs/ui-vm.md](./docs/ui-vm.md) |
| Good enough, patch and extend | [docs/good-enough.md](./docs/good-enough.md) |
| Principles and the Definition of Done as inputs | [docs/inputs.md](./docs/inputs.md) |
| Engine rules, technology stack, solution architecture templates | [docs/rules-stack-sats.md](./docs/rules-stack-sats.md), [docs/solution-architecture-templates.md](./docs/solution-architecture-templates.md) |
| Where SAIL fits in the life cycle, how much AI does | [docs/lifecycle.md](./docs/lifecycle.md) |
| Models: routing, swaps, benchmark | [docs/models.md](./docs/models.md) |
| The skills (spec lifecycle, stories, business process) | [docs/skills.md](./docs/skills.md) |
| Workflows for existing systems | [docs/workflows.md](./docs/workflows.md) |
| Beyond an experiment, team size, AI risk | [docs/governance.md](./docs/governance.md) |
| Plain questions a newcomer would ask | [docs/plain-questions.md](./docs/plain-questions.md) |
| Other spec-driven initiatives | [docs/related-work.md](./docs/related-work.md) |

## Requirements

Python 3.11 or later with PyYAML. Details and optional tools: [docs/requirements.md](./docs/requirements.md).

## Writing rules

Everything the factory writes uses plain English and short sentences. Findings cite ids and judge the specification, never the people who wrote it.
