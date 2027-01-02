# Related work: other spec-driven initiatives

A first look (5 December 2026) at other spec-driven development tools and "software factory" approaches, and what this factory can take from them. Read from the project pages, not tried hands-on yet.

## In short

None of them covers the whole chain this factory runs: checked input, recorded decisions, tests written apart from the code, and verification of a build against the criteria. Most help a developer write a spec before an agent codes. This factory uses the spec to judge any build, also one made by someone else.

## Compared

| Initiative | What it is | What to take | What not |
|---|---|---|---|
| [GitHub Spec Kit](https://github.github.com/spec-kit/) | Open-source templates and commands for 30+ coding agents: constitution, specify, clarify, plan, tasks, checklist, analyze, implement | Priority (P1, P2, ...) and an "Independent Test" line per story; measurable success criteria (SC-001); accept a Spec Kit `spec.md` as input, so contractors can hand in work in a known format | Tests are optional ("only include them if explicitly requested"); no trace from criterion to test; at most five clarification questions, answered inline without an approver record |
| [OpenSpec](https://github.com/Fission-AI/OpenSpec) (MIT; [Thoughtworks Radar](https://www.thoughtworks.com/radar/tools/openspec): Assess April 2026, Trial November 2026) | `openspec/specs/` holds how the system works now; `openspec/changes/<change>/` holds proposal, design, tasks and delta specs with `ADDED`, `MODIFIED` and `REMOVED` requirements, merged into the source spec when the change is archived | Changes to existing components written as deltas (see [`authoring/README.md`](../authoring/README.md)); the archive step is how decisions flow back into the spec | Telemetry is on by default (opt out); Thoughtworks warns that agents generate spec Markdown "prolifically" and keeping it current needs discipline |
| [Tessl](https://www.martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html) | The spec is the source, the code is generated; a registry of specs on how to use libraries | The same principle as "the code is disposable"; a registry of usage specs for the components a programme reuses | Availability to check |
| [BMAD Method](https://medium.com/@visrow/comprehensive-guide-to-spec-driven-development-kiro-github-spec-kit-and-bmad-method-5d28ff61b9b1) | Agents in team roles (analyst, product manager, architect); brief, PRD and architecture before stories | Compare its role briefs with the authoring briefs for steps 1 to 4 | Agents in every role leave no human-dictated step |
| AIDE ([Spec Kit community extension](https://github.com/mnriem/spec-kit-extensions/blob/main/aide/README.md), experimental) | Seven steps: vision, roadmap, progress, queue, work item, execute, feedback loop | The feedback loop as an explicit step | See below: a delivery rhythm, not a life cycle |
| Kiro (AWS) | An IDE with requirements, design and tasks per feature | Its plain requirement sentences (EARS) as a pattern for criteria | IDE and cloud lock-in |
| [Assieme](https://github.com/MoatCast/assieme) (Apache 2.0, Mac app; seen 26 December 2026, not tried) | Runs several Claude Code and Codex agents as one team (planner, builders, reviewer, tester), each in its own git worktree; helps a stuck agent, holds back routine messages between agents, an agent cannot confirm its own finding, daily token limit | **Stuck step**: after 10 minutes without progress, ask the agent to try another way, check for 10 more minutes, then stop and ask the person (run 3 of Werf needed a resume after a helper was cut off). **Brief rule**: stop and report after two failed repairs | Interactive: a person answers agents live, while this factory runs unattended; tests run by the same team that wrote the code |

### AIDE and the eight life-cycle steps

AIDE's seven steps are not the life cycle of this factory; they plan and deliver work. Vision and roadmap come before step 1 (a roadmap item is the input of step 1). Progress and queue are project management, the governance ring. A work item compresses steps 1 to 3 into one spec, and execute covers steps 5 and 6, with tests run but not written apart from the code. Architecture, UX and UI, documentation, deployment and gates are absent, and people only review. AIDE could run around the life cycle: each queued work item goes through the eight steps. Its feedback loop matches "close the loop" (decisions written back into the spec).

## Evidence from others for the same choices

| Choice in this factory | Outside source |
|---|---|
| Tests written apart from the code and never shown to the code writer | [GovInsider](https://govinsider.asia/intl-en/article/government-coding-agents-are-coming-who-controls-the-test): an agent must never be able to change the tests that approve its own work, and changing acceptance criteria needs a separate reviewed request. [MindStudio](https://www.mindstudio.ai/blog/how-to-build-ai-software-factory/) calls these holdout scenarios |
| Checks the agent did not write decide | [Sonar](https://www.sonarsource.com/resources/library/what-is-an-agentic-software-factory/): people define intent, criteria and approval policies; static analysis, security and dependency checks the agent did not write decide |
| Most of the work before the code | UK government trial of coding assistants in 50 departments: 15% of generated code used without changes; [GDS guidance](https://www.computerweekly.com/news/366630693/GDS-publishes-guidance-on-AI-coding-assistants) warns against building and deploying a production service from one environment |
| Law and guidelines as numbered requirements, read by people | [Georgetown Beeck Center](https://beeckcenter.georgetown.edu/the-digital-benefits-network-and-massive-data-institute-experiment-with-ai-to-translate-public-benefits-policies-into-software-code/): AI helps turn benefit rules into code; complex logic needs people and iteration |
| Spec levels (spec-first, spec-anchored, spec-as-source) | [Böckeler on martinfowler.com](https://www.martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html) |
| Where the factory stops | [LaunchDarkly](https://launchdarkly.com/guides/the-ai-software-factory-doesnt-end-at-deploy/): after deploy, a feature flag per change, staged rollout and automatic rollback. Complementary: it starts where step 90 of this factory ends, after the hand-over to the real target |
