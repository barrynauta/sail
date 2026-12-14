# SDD tools and open-source repositories for AI coding agents (state 11 December 2026)

Scope: what exists and is documented, compared with the spec factory (`README.md`, `docs/related-work.md` of the engine). `related-work.md` (5 Dec 2026) already covers Spec Kit, OpenSpec (incl. Radar Assess Apr 2026 / Trial Nov 2026, telemetry), Tessl (spec-as-source, registry), BMAD (role agents), AIDE, Kiro (EARS, IDE lock-in), StrongDM-style "holdout" via MindStudio, GovInsider, Sonar, GDS, LaunchDarkly. These notes add what is new or more precise, and the tools not covered there.

Method: GitHub REST API (stars, licence, last push, latest release, READMEs) queried 11 Dec 2026; project pages and articles via web fetch/search. Star counts are a snapshot of 11 Dec 2026. "Not verified" means I did not reach a primary source.

## 1. Current state of the main SDD tools (inventory, stars, licence, activity)

### Takeaway
SDD tooling in late 2026 is large and very active (Spec Kit about 155k stars, OpenSpec about 77k, BMAD about 57k), but almost all of it covers the front half (intent, spec, plan, tasks, implement) for a developer inside one coding agent. Back-half concerns (independent tests, verification gates, regression blocking, governance) appear only in a few smaller repositories, each covering one or two of them, never the full set the spec factory has.

### Cited Findings

**Inventory table (GitHub API, 11 Dec 2026)**

| Tool | Stars | Licence | Last push | Latest release | Source |
|---|---|---|---|---|---|
| GitHub Spec Kit | 155,064 | MIT | 10 Dec 2026 | v1.5.0, 9 Dec 2026 | [repo](https://github.com/github/spec-kit) |
| OpenSpec (Fission-AI) | 76,898 | MIT | 11 Dec 2026 | v2.3.0, 2 Dec 2026 | [repo](https://github.com/Fission-AI/OpenSpec) |
| get-shit-done (GSD) | 64,061 | MIT | 31 May 2026 (archived redirect, moved to open-gsd/gsd-core, 12,198 stars) | n/a | [repo](https://github.com/gsd-build/get-shit-done), [gsd-core](https://github.com/open-gsd/gsd-core) |
| BMAD Method | 56,515 | not SPDX-detected ("NOASSERTION") | 11 Dec 2026 | v7.2.1, 7 Dec 2026 | [repo](https://github.com/bmad-code-org/BMAD-METHOD) |
| Taskmaster AI (claude-task-master) | 28,616 | not SPDX-detected (README states MIT with Commons Clause in earlier versions; not re-verified) | 2 Dec 2026 | not checked | [repo](https://github.com/eyaltoledano/claude-task-master) |
| google/elephant-goldfish-model (EGM) | 26,690 | Apache-2.0 | 11 Dec 2026 | not checked | [repo](https://github.com/google/elephant-goldfish-model) |
| JetBrains ThinkRail (agentic IDE, tagged SDD) | 8,592 | Apache-2.0 | 11 Dec 2026 | not checked | [repo](https://github.com/JetBrains/thinkrail) |
| Agent OS (Builder Methods) | 5,685 | MIT | 7 Oct 2026 | not checked | [repo](https://github.com/buildermethods/agent-os) |
| Kiro (issue tracker repo; product is closed source) | 4,533 | none | 8 Dec 2026 | n/a | [repo](https://github.com/kirodotdev/Kiro) |
| spec-workflow-mcp (Pimzino) | 4,305 | GPL-3.0 | 3 Jul 2026; README says the author "has taken a small break" | not checked | [repo](https://github.com/Pimzino/spec-workflow-mcp) |
| Conductor (Gemini CLI / Antigravity / Claude Code extension) | 3,872 | Apache-2.0 | 1 Sep 2026 | conductor-v0.4.1, 11 Mar 2026 | [repo](https://github.com/gemini-cli-extensions/conductor) |
| cc-sdd (gotalab) | 3,802 | MIT | 22 Oct 2026 | v3.1.0, 23 Sep 2026 | [repo](https://github.com/gotalab/cc-sdd) |
| zeroshot ("the meta factory") | 2,352 | MIT | 11 Dec 2026 | not checked | [repo](https://github.com/the-open-engine/zeroshot) |
| SWE-AF (Agent-Field) | 1,156 | Apache-2.0 | 10 Dec 2026 | not checked | [repo](https://github.com/Agent-Field/SWE-AF) |
| loki-mode | 1,134 | not SPDX-detected | 11 Dec 2026 | not checked | [repo](https://github.com/asklokesh/loki-mode) |
| Chainloop (agentic SDLC evidence and policy) | 623 | Apache-2.0 | 10 Dec 2026 | not checked | [repo](https://github.com/chainloop-dev/chainloop) |
| ai-native-sdlc (community plugin, Claude Code and Codex) | 16 | MIT | 25 Oct 2026 | not checked | [repo](https://github.com/ghiaog123/ai-native-sdlc) |
| edikt (ADRs compiled into Claude directives) | 15 | not SPDX-detected | 28 May 2026 (legacy repo) | not checked | [repo](https://github.com/diktahq/edikt-legacy) |
| tesslio/spec-driven-development-tile | 61 | MIT | 30 Mar 2026 | n/a | [repo](https://github.com/tesslio/spec-driven-development-tile) |

**GitHub topic leaders** (search by stars, 11 Dec 2026): topic `spec-driven-development` is led by OpenSpec, GSD, BMAD, google/elephant-goldfish-model, gsd-core, gentle-ai, ThinkRail, gsd-2, Conductor, cc-sdd ([GitHub topic search](https://github.com/topics/spec-driven-development)). Topic `software-factory` is led by Encore (12.8k), Superplane (10.4k), open-inspect/background-agents, zeroshot, dzhng/skills, SWE-AF, loki-mode, CodeAF, pullboard, Chainloop ([topic](https://github.com/topics/software-factory)). Topic `agentic-sdlc` is small: Chainloop (623) is the largest; the rest are under 200 stars ([topic](https://github.com/topics/agentic-sdlc)).

**Per tool, what is new or more precise than related-work.md**

- **Spec Kit v1.5.0 (9 Dec 2026)**: the README now lists core commands `/speckit-constitution`, `-specify`, `-plan`, `-tasks`, `-implement` and a new `/speckit-converge`, run repeatedly until it reports "Converged"; clarification, checklists and consistency analysis are described in the walkthrough. Extensions add commands, "quality gates", hooks before or after commands; presets "can enforce organizational or regulatory standards". A bug extension (`/speckit-bug-assess`, `-bug-fix`, `-bug-test`) writes to `.specify/bugs/<slug>/` with verdict `verified`, `partial` or `failed`; an idea-assessment extension ends in `go`, `needs-clarification` or `kill` with a `decision.md`: [Spec Kit README](https://github.com/github/spec-kit). Brownfield: an "existing projects" guide and a guide on "evolving existing specs" exist, details not read: same source.
- **OpenSpec v2.3.0**: default profile `/openspec-explore`, `/openspec-propose`; expanded profile adds `openspec-verify-change`, `openspec-bulk-archive-change`, `openspec-onboard`; "Stores: plan in a separate repo, shared across your team (beta)"; "built for brownfield not just greenfield"; "no rigid phase gates"; recommends "Codex 5.5 and Opus 4.7 for both planning and implementation"; 30+ tools: [OpenSpec README](https://github.com/Fission-AI/OpenSpec). It claims Kiro is "limited to Claude models": same source (vendor claim, not verified against Kiro).
- **BMAD v7**: a "BMad Agent" as "Chief of Staff" over a Fast Lane and Full Depth; "decisions stay explicit" is the stated aim. Add-on modules: **Test Architect (TEA)** ("risk-based test strategy, framework setup, automation, test review, traceability, and release-gate") and **BMad Loop**, "deterministic loop orchestrator and TUI that drives unattended epic builds, reviews, verification, and commits": [BMAD README](https://github.com/bmad-code-org/BMAD-METHOD). TEA skills: Test Design (risk, coverage, NFR evidence), Automate (red acceptance scaffolds, ATDD-style), Framework/CI, Test Review (scores test quality), NFR audit, Trace ("maps requirements to tests and decides a release gate"), Evaluate: [TEA docs](https://bmad-code-org.github.io/bmad-method-test-architecture-enterprise/).
- **Kiro**: requirements in EARS; Kiro "extracts properties" from EARS requirements and writes property-based tests (property code and generators); not every requirement maps to a property: [Kiro correctness docs](https://kiro.dev/docs/specs/correctness/), [Kiro blog on PBT](https://kiro.dev/blog/property-based-testing/). PBT shipped at GA: [Kiro GA post](https://kiro.dev/blog/general-availability/). I found no 2026 Kiro changelog entry on specs (not verified).
- **Tessl**: I found no official 2026 Tessl product launch announcement. The Tessl registry hosts community "tiles" named spec-as-source (versions 2.2.0 to 4.0.0) that add file ownership and `[@test]` verification metadata on top of OpenSpec, with skills such as spec-verify and spec-loop: [Tessl registry, spec-as-source](https://tessl.io/registry/spec-driven-development/spec-as-source/4.0.0/files/rules/spec-as-source.md). Official tile repo `tesslio/spec-driven-development-tile` has 61 stars, last push 30 Mar 2026: [repo](https://github.com/tesslio/spec-driven-development-tile).
- **Agent OS**: now positioned on "standards": discover standards from the codebase, deploy them per task, shape spec, index standards; works with Claude Code, Cursor, Antigravity. No tests, verification or decision log in the README: [Agent OS README](https://github.com/buildermethods/agent-os).
- **cc-sdd v3**: Kiro-style workflow (EARS `requirements.md`, design, tasks) as 17 Agent Skills for 8 hosts; `/kiro-impl` gives "each task a fresh implementer running TDD (RED -> GREEN) behind a feature flag, an independent reviewer, and auto-debug": [cc-sdd README](https://github.com/gotalab/cc-sdd).
- **spec-workflow-mcp**: Requirements -> Design -> Tasks with an approval workflow in a dashboard and VS Code extension, "implementation logs"; maintainer on a break: [README](https://github.com/Pimzino/spec-workflow-mcp).
- **Conductor (Google, Gemini CLI extension, also Antigravity and Claude Code)**: greenfield and brownfield; captures "selections, decision[s]" from dialogs; team workflow preferences (TDD, commit strategy); a review command that audits changes, verifies style guides and executes tests: [Conductor README](https://github.com/gemini-cli-extensions/conductor).
- **google/elephant-goldfish-model (EGM)**: an "elephant" agent drafts the design with full context; "goldfish" reviewers in fresh subagent contexts review the draft and sources "without the earlier conversation"; if fresh contexts cannot be created, the review stops; the human approves each section; drift reports (`YYYY-MM-DD_DRIFT_REPORT.md`) compare docs with code; "A review does not replace tests or human judgment": [EGM repo](https://github.com/google/elephant-goldfish-model).
- **Taskmaster AI**: PRD to task graph; main, research and fallback model roles across providers (Anthropic, OpenAI, Perplexity, xAI, OpenRouter, Claude Code CLI): [Taskmaster README](https://github.com/eyaltoledano/claude-task-master). No tests or verification in the README grep.
- **Augment Intent** (public beta desktop app): a Coordinator drafts a "living spec" that agents read and write back to; supports Claude Code, Codex, OpenCode and Auggie: [Augment Intent](https://www.augmentcode.com/intent), [docs](https://docs.augmentcode.com/intent). A third-party write-up says a reviewer agent checks divergence between spec and code: [DEV Community](https://dev.to/the-software-s-journey/santa-augmentcode-intent-ep2-n54) (secondary).
- **zeroshot**: a graph of steps per workflow, agent and model chosen per node, "enforces the routes and retry limits"; an example graph needs "two independent reviews and an adversarial test" to pass; README advises drafting acceptance criteria first for larger features: [zeroshot README](https://github.com/the-open-engine/zeroshot).
- **SWE-AF**: per-role models (`coder: opus`, `qa: haiku`), isolated git worktrees, a verifier that "checks acceptance criteria"; published run: 34/34 acceptance criteria, `claude-haiku-4-5`, total cost $19.23 with a cost breakdown per role: [SWE-AF README](https://github.com/Agent-Field/SWE-AF).
- **loki-mode**: "writes checks from the task alone before touching code", ends in one outcome (VERIFIED, PARTIAL, ALREADY_SATISFIED, SPEC_CONFLICT, FAILED, BUDGET_STOP, ...); signed receipt verifiable with `loki verify`; PR lists "what was NOT PROVEN"; prints cost per run (e.g. "$0.42 (claude, 212k tokens)"); `autonomy: propose|execute|operate` policy: [loki-mode README](https://github.com/asklokesh/loki-mode).
- **Chainloop**: deterministic Rego/WASM policies outside the agent ("approved models only, no secrets in prompts, tests pass"); signed in-toto attestations per agent session; "A verifier the agent wrote, running inside the agent's process, can be gamed. Chainloop puts the verifier outside the agent"; visibility into "which models write code in which repositories, what it costs": [Chainloop README](https://github.com/chainloop-dev/chainloop).
- **ai-native-sdlc** (community packaging of an Anthropic playbook, "not an Anthropic product"): six stages, one committed artifact each (`intent.md` -> `spec.md` -> `plan.md` -> PR -> production -> band breach -> next intent), every handoff "stops at a gate an agent cannot open by itself" enforced by hooks; review rounds "capped at three"; its own table says SDD tools are "mature for the front half of the lifecycle" and lack the back half: [ai-native-sdlc README](https://github.com/ghiaog123/ai-native-sdlc).
- **StrongDM Software Factory** (6 Feb 2026, not a repo but the reference design): "non-interactive development where specs + scenarios drive agents that write code, run harnesses, and converge without human review"; rules "Code must not be written by humans" and "must not be reviewed by humans"; benchmark of at least $1,000 tokens per engineer per day: [factory.strongdm.ai](https://factory.strongdm.ai/), commentary by [Simon Willison](https://simonwillison.net/2026/Feb/7/software-factory/).

### Inferences
- Popularity is concentrated in front-half tools; the "factory" and "agentic SDLC" repositories that address verification and governance are one to two orders of magnitude smaller.
- Spec Kit is moving towards a platform (extensions, presets, quality gates, converge), so a Spec Kit preset could in principle host parts of the spec factory (e.g. rules as a preset, gate as an extension). Not tried.

### Gaps
- Google Jules, Google Antigravity's own plan/artifact mode, OpenAI Codex (plan/spec features), Cursor plan mode, Windsurf planning mode, Amazon Q Developer specs: no primary source reached within the budget; not verified. Only indirect evidence: Agent OS and Conductor list Antigravity as a host ([Agent OS](https://github.com/buildermethods/agent-os), [Conductor](https://github.com/gemini-cli-extensions/conductor)).
- Licences shown as NOASSERTION (BMAD, Taskmaster, loki-mode) were not read from the LICENSE files.
- Claude Code plugin marketplace SDD plugins were not inventoried beyond cc-sdd, ai-native-sdlc and edikt.

## 2. Which tools generate tests separately from the code, or use holdout/hidden tests?

### Takeaway
Only StrongDM keeps tests truly hidden from the coding agent (holdout scenarios outside the codebase). Several tools write tests before code (ATDD/TDD: BMAD TEA, cc-sdd, loki-mode, Kiro PBT), but in the same agent or workflow that writes the code, so the code writer can see them. None documents the spec factory's arrangement of two isolated agents that meet only through spec and decisions, plus a second agent reviewing the suite.

### Cited Findings
- StrongDM stores end-to-end scenarios "outside the codebase (similar to a 'holdout' set in model training)", to stop agents rewriting tests to match code; success is a probabilistic "satisfaction" share of trajectories, not pass/fail; Digital Twin Universe clones of Okta, Jira, Slack, Google Docs/Drive/Sheets for volume and failure testing: [factory.strongdm.ai](https://factory.strongdm.ai/). Origin: agents had returned true to pass narrow tests: [Simon Willison](https://simonwillison.net/2026/Feb/7/software-factory/). A Stanford Law piece questions who can trust "built by agents, tested by agents": [Stanford Law](https://law.stanford.edu/?p=557739) (not read in full).
- BMAD TEA "Automate" can generate "red acceptance scaffolds" before implementation; "Test Review" audits and scores test quality: [TEA docs](https://bmad-code-org.github.io/bmad-method-test-architecture-enterprise/). Separation from the dev agent's context is not described (not verified).
- cc-sdd: per task, a fresh implementer does TDD RED -> GREEN and an independent reviewer checks it; the same implementer writes test and code: [cc-sdd README](https://github.com/gotalab/cc-sdd).
- loki-mode "writes checks from the task alone before touching code": [loki-mode README](https://github.com/asklokesh/loki-mode). Whether the implementing agent can edit those checks is not stated.
- Kiro derives property-based tests from EARS requirements: [Kiro docs](https://kiro.dev/docs/specs/correctness/).
- zeroshot example graph requires "an adversarial test" plus two independent reviews: [zeroshot README](https://github.com/the-open-engine/zeroshot).
- Chainloop argues the verifier must sit outside the agent's process and be deterministic: [Chainloop README](https://github.com/chainloop-dev/chainloop).
- Spec Kit: tests remain opt-in per related-work.md; v1.5 README describes no test policy, only `/speckit-bug-test`: [Spec Kit README](https://github.com/github/spec-kit).
- EGM uses fresh-context reviewers for designs (not tests) and says reviews do not replace tests: [EGM](https://github.com/google/elephant-goldfish-model).

### Inferences
- "Test-first" is common; "test-blind" (code writer cannot see the tests, test writer cannot see the code) is rare. The spec factory's step 40/50 isolation with deny rules is closer to StrongDM's holdout idea than to any SDD toolkit, but with pass/fail scenarios traced to criteria rather than a satisfaction score.
- The EGM "goldfish" pattern (fresh reviewer without the writer's conversation) is the design-review equivalent of the factory's step 45 suite review and the spec-lifecycle reviewers.

### Gaps
- No tool found that also blinds the test writer to the code (two-way isolation), beyond StrongDM's description, which does not say how the scenarios are written.

## 3. Which keep a decision log or ADRs that feed back into the spec?

### Takeaway
Decision capture exists in several forms (OpenSpec archive merges deltas into the source spec; Spec Kit assessment `decision.md`; Conductor captures dialog decisions; edikt compiles ADRs into agent directives; ai-native-sdlc records who approved each artifact in git), but none found records one approved decision per validation finding with a gate that blocks the build until all are closed, as the spec factory's step 30 does.

### Cited Findings
- OpenSpec: changes carry proposal, design, tasks and delta specs, merged into `openspec/specs/` on archive (already in related-work.md); v2.3 adds `openspec-verify-change` and shared "Stores": [OpenSpec README](https://github.com/Fission-AI/OpenSpec).
- Spec Kit: idea assessment ends in go / needs-clarification / kill with `decision.md`; no general decision log for SDD projects described: [Spec Kit README](https://github.com/github/spec-kit).
- BMAD: "decisions stay explicit", agents "make the important decisions explicit and preserve" them across sessions: [BMAD README](https://github.com/bmad-code-org/BMAD-METHOD). Format not verified.
- Conductor: "will automatically capture selections, decision[s]" from dialog elements: [Conductor README](https://github.com/gemini-cli-extensions/conductor).
- edikt: ADRs, "Invariant Records (hard constraints)" and guidelines in markdown, compiled by `/edikt:gov:compile` into MUST/NEVER directives and "a verification checklist": [edikt README](https://github.com/diktahq/edikt-legacy). Small and legacy (15 stars).
- ai-native-sdlc: each artifact "accepted by a named human before the next stage starts"; "Git records who asked, what the agent produced, and who approved it": [ai-native-sdlc README](https://github.com/ghiaog123/ai-native-sdlc).
- EGM: human decides which reviewer findings to address in a "Resolve" step; approved designs in `docs/designs/`; explicit ADRs not mentioned: [EGM](https://github.com/google/elephant-goldfish-model).
- spec-workflow-mcp: approval workflow with revisions in a dashboard: [README](https://github.com/Pimzino/spec-workflow-mcp).

### Inferences
- The common pattern is "approve an artifact", not "approve a decision per gap". The factory's finer grain (finding -> question to owner -> decision with status -> gate) has no direct equivalent found.

### Gaps
- BMAD's and Conductor's decision formats were not read in detail.

## 4. Which handle traceability and requirements validation?

### Takeaway
Requirement-to-test traceability is documented only in BMAD TEA (Trace) and loosely in SWE-AF/loki-mode (acceptance criteria checked by a verifier) and Tessl community tiles (`[@test]` links). Validating the requirements themselves before coding (completeness, ambiguity, API rules, process coverage, domain language) is limited to clarify/analyze-style checks in Spec Kit and fresh-context design review in EGM; no tool found validates OpenAPI, business processes and data models against each other as the factory's steps 20 to 23 do.

### Cited Findings
- BMAD TEA Trace "maps requirements to tests and decides a release gate"; NFR audit of "implemented NFR evidence": [TEA docs](https://bmad-code-org.github.io/bmad-method-test-architecture-enterprise/).
- Tessl community spec-as-source tile adds "test-verification ([@test]) metadata to every capability spec" on top of OpenSpec: [Tessl registry](https://tessl.io/registry/spec-driven-development/spec-as-source/4.0.0/files/rules/spec-as-source.md). Tessl's own early `@test` tag noted by Böckeler: [martinfowler.com](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html).
- SWE-AF verifier "checks acceptance criteria"; reports 34/34 criteria in a sample run: [SWE-AF README](https://github.com/Agent-Field/SWE-AF).
- loki-mode PR states "what was NOT PROVEN" (e.g. "full suite, app boot, security scan"): [loki-mode README](https://github.com/asklokesh/loki-mode).
- Chainloop: trace a release back through build and commit to the AI session (`chainloop referrer discover`), i.e. provenance traceability, not criterion-to-test: [Chainloop README](https://github.com/chainloop-dev/chainloop).
- Kiro: EARS requirements with acceptance criteria and properties extracted from them: [Kiro docs](https://kiro.dev/docs/specs/correctness/); cc-sdd copies EARS: [cc-sdd](https://github.com/gotalab/cc-sdd).
- EGM: five staged fresh-context review reports on the design, and drift reports docs vs code: [EGM](https://github.com/google/elephant-goldfish-model).

### Inferences
- Traceability in the field is either requirement->test (TEA) or release->session provenance (Chainloop). The factory has the first plus decision and rule ids; the second (signed provenance of agent runs) is something the factory's `RUN.json` approximates without signatures.

### Gaps
- Matrix formats of TEA Trace not seen. No tool found doing API fuzzing or load testing as a gate (Kiro PBT is closest for input-space testing).

## 5. Comparison on the factory's dimensions

### Takeaway
Each dimension of the spec factory is covered by at least one outside tool, but by different tools; no tool covers more than three or four. Cost tracking, stop rules and model-per-role are found in factory/orchestrator repos (SWE-AF, loki-mode, zeroshot, Taskmaster), not in SDD toolkits.

### Cited Findings
Matrix (Y = documented, P = partial, - = not found in README/docs read; sources as in sections 1 to 4):

| Dimension | Spec Kit | OpenSpec | BMAD (+TEA, Loop) | Kiro | cc-sdd | EGM | Conductor | zeroshot | SWE-AF | loki-mode | Chainloop | ai-native-sdlc | StrongDM |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Spec validation before coding | P (clarify/analyze, converge) | P (explore, propose) | P | P (EARS) | P | Y (fresh reviewers) | P | P | - | P (SPEC_CONFLICT outcome) | - | P (gated stages) | - |
| Human decision records | P (assessment decision.md) | P (archive) | P | - | - | P (resolve) | P | - | - | - | - | Y (git approvals) | - |
| Tests independent of code | - | - | P (ATDD red) | P (PBT) | P (TDD + reviewer) | - | - | P (adversarial test) | P (QA role) | P (checks first) | P (verifier outside agent) | - | Y (holdout) |
| Criterion-to-test traceability | - | P (tile) | Y (Trace) | P | - | - | - | - | P | P | P (provenance) | - | - |
| Fuzz / load / security gates | - | - | P (NFR audit) | P (PBT) | - | - | - | - | - | P (security scan listed) | Y (policy gates) | P | P (DTU volume) |
| Regression handling | P (bug extension) | - | - | - | - | - | - | - | - | - | P | P (band breach -> new intent) | - |
| Brownfield / delta | P | Y | Y | P | - | Y (bootstrap) | Y | - | - | - | n/a | P | - |
| Governance / AI risk | P (presets) | - | - | - | - | - | - | - | - | P (autonomy policy) | Y (approved models, secrets) | P (hooks, prod guard) | - |
| Multi-model | Y (30+ agents) | Y | Y | - (per OpenSpec) | Y (8 hosts) | Y | P | Y (per node) | Y (per role) | P | n/a | P | ? |
| Cost tracking | - | - | - | - | - | - | P (`/stats model`) | Y (benchmark cost) | Y (per role) | Y (per run) | Y | - | P ($1k/day rule) |
| Stop rule / round cap | P (converge) | - | P (Loop) | - | - | - | - | Y (retry limits) | P | Y (BUDGET_STOP) | n/a | Y (3 review rounds) | - |

- Taskmaster: main/research/fallback model roles across five-plus providers: [Taskmaster README](https://github.com/eyaltoledano/claude-task-master).
- zeroshot benchmark claim: "single-session score at a median 58% of its cost" (vendor claim): [zeroshot README](https://github.com/the-open-engine/zeroshot).

### Inferences
- Candidates to take, beyond related-work.md: StrongDM's satisfaction metric and digital twins (for stubbed dependencies); EGM's rule that review stops if no fresh context is available; loki-mode's "NOT PROVEN" section and signed receipt; Chainloop's out-of-process deterministic policy for the AI-risk gate; BMAD TEA's test-quality scoring; ai-native-sdlc's hook-enforced gates.
- The matrix is built from READMEs; a "-" means not documented there, not proven absent.

### Gaps
- Matrix cells for Kiro, BMAD and Conductor would need hands-on checks; several are inferred from short README lines.

## 6. Critiques of SDD and what they say is missing

### Takeaway
Critics agree on four points: specs are fuzzy and verbose and costly to review, agents ignore them anyway (false sense of control), workflows are one-size and heavy for small changes, and few tools say how specs stay current (spec-anchored is rare). A newer line of critique (2026) says SDD covers only the front half and lacks verification, review policy and release authority. These match where the spec factory invests, but also warn against its weight.

### Cited Findings
- Böckeler (15 Oct 2025): three levels (spec-first, spec-anchored, spec-as-source); "all SDD approaches are spec-first, but few define a clear maintenance strategy"; Kiro turned a small bug into 4 user stories with 16 acceptance criteria ("sledgehammer to crack a nut"); "I'd rather review code than all these markdown files"; agents ignored or over-applied instructions; brownfield hard for two of three tools; unclear functional vs technical split; asks whether spec-as-source gets "the downsides of both MDD and LLMs: Inflexibility and non-determinism": [martinfowler.com](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html).
- Böckeler in a Thoughtworks podcast: "spec" is "still super fuzzy", sometimes a more elaborate prompt, sometimes 50 markdown files: [Thoughtworks podcast](https://www.thoughtworks.com/en-gb/insights/podcasts/technology-podcasts/what-is-spec-driven-development) (via search snippet, not read in full).
- Thoughtworks Radar technique entry (Nov 2025) calls SDD emerging and argues handcrafting detailed rules for AI does not scale well: [Radar: spec-driven development](https://www.thoughtworks.com/en-br/radar/techniques/spec-driven-development). Spec Kit blip (April 2026, Assess per search snippet): teams used it mostly on brownfield, saw growing instruction sets (moved to skills), "unnecessary defensive checks" and verbose markdown: [Radar: GitHub Spec Kit](https://www.thoughtworks.com/radar/languages-and-frameworks/github-spec-kit) (ring and edition from search summary, not verified on the page).
- Zaninotto (marmelab, 12 Nov 2025): "Spec-Driven Development: The Waterfall Strikes Back", developers spend time reading long verbose Markdown hunting basic mistakes: [marmelab](https://marmelab.com/blog/2025/11/12/spec-driven-development-waterfall-strikes-back.html).
- Rebuttals: Marc Brooker (9 Apr 2026): SDD is "not about pulling designs up-front, it's about pulling designs up": [brooker.co.za](https://brooker.co.za/blog/2026/04/09/waterfall-vs-spec); Atomic Object: docs as working tool, not gates: [Atomic Object](https://spin.atomicobject.com/spec-driven-vs-waterfall/); Augment concedes that frozen specs handed to implementers reproduce waterfall failure modes: [Augment](https://www.augmentcode.com/guides/spec-driven-development-vs-waterfall), see also [Augment: what SDD gets wrong](https://augmentcode.com/blog/what-spec-driven-development-gets-wrong) (not read).
- Front-half critique: "Spec-driven development tools are mature for the front half of the lifecycle", the back half (verification, review policy, release authorization, production feedback) is missing: [ai-native-sdlc README](https://github.com/ghiaog123/ai-native-sdlc). Chainloop: self-written in-process verifiers "can be gamed": [Chainloop README](https://github.com/chainloop-dev/chainloop).
- OpenSpec's own critique of Spec Kit: "Thorough but heavyweight. Rigid phase gates, lots of Markdown": [OpenSpec README](https://github.com/Fission-AI/OpenSpec).
- StrongDM's no-human-review rules are questioned on trust grounds: [Stanford Law](https://law.stanford.edu/?p=557739) (not read in full).

### Inferences
- The factory answers several critiques (validation before coding, tests blind to code, gates, stop rule against endless rounds) but is exposed to the two main ones: review overload (it produces many findings, decisions and reports) and weight for small changes. Its 10 Dec 2026 "good enough" stop rule responds to the same loop problem that ai-native-sdlc (3 rounds) and loki-mode (BUDGET_STOP) cap.
- The "spec-anchored maintenance" gap is addressed in the factory by decisions flowing back as a new input set, similar to OpenSpec archive.

### Gaps
- No newer (2026) Böckeler or martinfowler.com article on SDD was found within the budget; not verified whether one exists.
- Hacker News and InfoQ discussions were not searched (budget).
