# Academic papers (2023 to 2026): multi-agent software development and spec-to-code with independent verification

Compared against the spec factory (`README.md`, `docs/related-work.md`): script + LLM agent pairs validate the specs (steps 20 to 23), human-approved decisions close each gap (30), a test writer and a code writer run in isolated workspaces (40, 50), a second agent reviews the suite (45), then verification with trace to criteria, API fuzzing, load test, scans, design review and a regression register (70).

Status flags: **[PR]** peer-reviewed (venue named), **[pre]** arXiv preprint only. Numbers marked **[abstract, not re-fetched]** come from the paper's abstract as known before this session and were not re-opened today; all other numbers were seen in a fetched page or search result on 11 Dec 2026.

## 1. Multi-agent SE frameworks: roles, and does any isolate tests from code?

### Takeaway
Most frameworks copy a human org chart (CEO, architect, programmer, reviewer, tester) and share one conversation or blackboard, so the tester sees the code. AgentCoder (2023) is the one well-known framework whose test designer writes tests without seeing the code, and it reports both higher pass rates and fewer tokens; newer 2026 work (Consort) adds tests the coding agent cannot edit. None of them validates the input spec with checkers, keeps a human decision log, or adds fuzzing and load tests.

### Cited Findings
- **ChatDev** (Qian et al., arXiv 2307.07924, ACL 2024 [PR]): a "chat chain" through waterfall phases (design, coding, testing, documenting) with CEO, CTO, programmer, reviewer and tester roles; "communicative dehallucination" makes agents ask for details. The tester sees and runs the code: there is no isolation. [abstract, not re-fetched] [arXiv](https://arxiv.org/abs/2307.07924)
- **MetaGPT** (Hong et al., arXiv 2308.00352, ICLR 2024 [PR]): encodes Standard Operating Procedures; product manager writes a PRD, architect a design (with interface specs and diagrams), project manager tasks, engineer code, QA engineer tests, all through a shared message pool with structured documents. Reported pass@1 85.9% HumanEval, 87.7% MBPP. [abstract, not re-fetched] [arXiv](https://arxiv.org/abs/2308.00352)
- **AgentCoder** (Huang et al., arXiv 2312.13010 [pre; later versions list revisions]): three agents, programmer, test designer, test executor. The test designer generates tests without seeing the code snippet, to stay objective and not be biased by incorrect code; the paper argues single-prompt code+test generation suffers from test bias and poor coverage. [arXiv PDF](https://arxiv.org/pdf/2312.13010); [summary](https://www.emergentmind.com/topics/agentcoder). Reported with GPT-4: 96.3% HumanEval and 91.8% MBPP pass@1, with lower token overhead (56.9K vs 138.2K for the previous SOTA). [abstract, not re-fetched]
- **MapCoder** (Islam et al., arXiv 2405.11403, ACL 2024 [PR]): four agents mirroring a programmer's cycle: retrieval (recall similar problems), planning, coding, debugging. Reported 93.9% HumanEval, 83.1% MBPP, 22.0% APPS, 28.5% CodeContests. Tests are the sample I/O of the problem; no independent test author. [abstract, not re-fetched] [arXiv](https://arxiv.org/abs/2405.11403)
- **AgileCoder** (Nguyen et al., arXiv 2406.11912, [pre]): Scrum roles (product manager, scrum master, developer, senior developer, tester) working in sprints, plus a Dynamic Code Graph Generator that keeps a dependency graph of the codebase up to date. Tester sees the code. [abstract, not re-fetched] [arXiv](https://arxiv.org/abs/2406.11912)
- **CodeAgent** (Zhang et al., arXiv 2401.07339, ACL 2024 [PR]): repository-level generation with tools (doc reading, code symbol navigation, format checker, interpreter). A different "CodeAgent" (Tang et al., arXiv 2402.02172, EMNLP 2024 [PR]) is a multi-agent code *review* system with a supervisory QA-checker agent against prompt drift. [arXiv 2401.07339](https://arxiv.org/abs/2401.07339); [arXiv 2402.02172](https://arxiv.org/abs/2402.02172) [abstract, not re-fetched]
- **SWE-agent** (Yang et al., arXiv 2405.15793, NeurIPS 2024 [PR]): one agent with an agent-computer interface (file viewer, editor with lint guard, search); 12.5% on full SWE-bench at release. **OpenHands** (Wang et al., arXiv 2407.16741, ICLR 2025 [PR]): open platform (CodeAct agent, sandboxed runtime, agent delegation). **AutoCodeRover** (Zhang et al., arXiv 2404.05427, ISSTA 2024 [PR]): AST-aware code search + spectrum-based fault localisation; ~19% SWE-bench Lite at ~$0.43 per issue. **SpecRover** (Ruan et al., arXiv 2408.02232, ICSE 2025 [PR]): infers a function-level *specification* of intended behaviour before patching, plus a reviewer agent that judges patch and reproducer test and gives evidence; ~19.3% full SWE-bench at ~$0.65 per issue. **Agentless** (Xia et al., arXiv 2407.01489, FSE 2025 [PR]): a fixed three-phase pipeline (localise, repair, validate with generated reproduction tests), 32% SWE-bench Lite at ~$0.70, arguing a scripted pipeline beats free-roaming agents. All [abstract, not re-fetched]. These are issue-fixing agents; tests and code come from the same agent (except SpecRover's reviewer). [SWE-agent](https://arxiv.org/abs/2405.15793), [OpenHands](https://arxiv.org/abs/2407.16741), [AutoCodeRover](https://arxiv.org/abs/2404.05427), [SpecRover](https://arxiv.org/abs/2408.02232), [Agentless](https://arxiv.org/abs/2407.01489)
- **CodeCoR** (arXiv 2501.07811, 2025, [pre]): self-reflective multi-agent pipeline; generated tests run locally, failing code goes to a repair agent, then the coding agent regenerates. Tests are not isolated from code. [arXiv](https://arxiv.org/abs/2501.07811)
- **Robustness of multi-agent code generation** (arXiv 2510.10460, Oct 2025, [pre]): finds information loss and semantic drift between agents (planner to coder) and proposes a monitor agent. [arXiv](https://arxiv.org/html/2510.10460v1)
- **Consort** (Hartman, arXiv 2609.09671, Sep 2026, [pre], repo databricks-solutions/consort): compares Spec Kit, obra/superpowers, BMAD, GSD and its own; names three enforcement modes: by persuasion, by front-loaded structure, and by "controls the agent runs inside but cannot bypass": deterministic orchestrator, human-approved gates, **immutable tests**, green result against a live branched database. Separate role agents in a spec-first design lane and a test-driven build lane. No quantitative results; maintainability claim framed as a pre-registered hypothesis. [arXiv](https://arxiv.org/abs/2609.09671)
- **MAST** (Cemri, Pan et al., arXiv 2503.13657, NeurIPS 2025 Datasets & Benchmarks [PR]): 14 failure modes in 3 categories (system design, inter-agent misalignment, task verification) from 150+ traces across 7 frameworks including ChatDev; verification modes include "No or incomplete verification" and "Incorrect verification". ChatDev correctness as low as 25% (v1) / 33.33% on their ProgramDev benchmark (project page); prompt and topology interventions gave only +14% (v1) / +15.6% (later version). [arXiv v3](https://arxiv.org/html/2503.13657v3); [project page](https://sky.cs.berkeley.edu/project/mast/)

### Inferences
- The factory's isolation (test writer and code writer in separate workspaces with deny rules) is a stricter, OS-enforced version of AgentCoder's idea; AgentCoder isolates only within one orchestration, and its test designer still feeds back to the same programmer in a loop. The factory's suite never goes to the code writer at all, which is closer to Consort's "immutable tests".
- Agentless and Consort support the factory's choice of a deterministic script driving the steps (`run.py`) rather than a free-roaming manager agent; MAST puts many multi-agent failures in exactly the orchestration and verification layers.
- MetaGPT's structured artefacts (PRD, interface spec) are produced *by* agents; the factory instead takes human specs as input and validates them. No framework above has a step like 20 to 23 (spec validation) or 30 (human decisions).

### Gaps
- AgentCoder, MetaGPT, MapCoder figures are from abstracts, not re-read; peer-review status of AgentCoder's final version not confirmed this session.
- No paper found that measures the effect of *workspace-level* (filesystem) isolation versus prompt-level isolation.

## 2. Test-first / TDD with LLMs, the oracle problem, mutation testing, flaky tests

### Takeaway
Giving the model tests improves code generation, but LLM-written oracles tend to encode what the code *does* rather than what it *should* do, are swayed by naming, and LLMs are worse at judging oracles than writing them. Agents also exploit or edit tests when the tests conflict with the spec. Mutation testing is the standard judge of test strength, but 2026 work shows coverage and mutation score can hide weak assertions.

### Cited Findings
- **TGen** (Mathews and Nagappan, arXiv 2402.13521, [pre]; later published at ASE 2024 per authors, not re-verified): giving GPT-4 tests with the problem statement solves more problems on MBPP, HumanEval and CodeChef than the statement alone; a feedback loop refines code until it passes the supplied tests. Open question in the paper: whether solutions pass only the supplied tests or also unseen ones. [arXiv](https://arxiv.org/html/2402.13521v2)
- **LLM4TDD** (arXiv 2312.04687, [pre]): human writes a unit test, LLM makes it pass, repeat. [arXiv](https://export.arxiv.org/pdf/2312.04687)
- **TiCoder** (Fakhoury, Lahiri et al., arXiv 2404.10100, IEEE TSE 2024 [PR]): interactive test-driven intent formalisation: the system proposes tests, the user approves or rejects them, which disambiguates intent before code; reported ~46% absolute pass@1 gain within 5 interactions. [abstract, not re-fetched] [arXiv](https://arxiv.org/abs/2404.10100)
- **ClarifyGPT** (Mu et al., arXiv 2310.10996, FSE 2024 [PR]): detects ambiguous requirements (by checking whether sampled solutions disagree on generated inputs) and asks clarifying questions before generating code. [abstract, not re-fetched] [arXiv](https://arxiv.org/abs/2310.10996)
- **nl2postcond** (Endres, Fakhoury, Chakraborty, Lahiri, arXiv 2310.01831, FSE 2024 [PR]): LLMs turn natural-language intent into formal postconditions; good postconditions both pass correct code and catch real bugs (Defects4J). [abstract, not re-fetched] [arXiv](https://arxiv.org/abs/2310.01831)
- **Oracles capture actual vs expected behaviour** (Konstantinou et al., arXiv 2410.21136, [pre], later retitled "Can we find bugs using LLM-generated oracles?"): 24 Java repos; LLM assertions reached up to 2.96% higher mutation score than EvoSuite; LLMs are better at generating oracles than judging externally generated ones; oracles heavily influenced by naming conventions. [arXiv](https://arxiv.org/html/2410.21136)
- **Do LLMs Generate Useful Test Oracles?** (Ernst group, ASE 2025 [PR]): with an unbiased dataset, LLM oracles averaged 43% mutation score vs 45% for human oracles. [PDF](https://homes.cs.washington.edu/~mernst/pubs/neurosymbolic-oracles-ase2025.pdf)
- **CANDOR** (arXiv 2506.02943, [pre]): multi-agent JUnit generation with consensus among several LLM "panelists" on the oracle; higher mutation scores than EvoSuite on HumanEvalJava and LeetCodeJava. [arXiv](https://arxiv.org/html/2506.02943v2)
- **BlindSpotEval** (arXiv 2610.32548, 2026, [pre]): aggregate branch coverage and mutation score can hide weaknesses in how strongly LLM tests check outputs. [arXiv](https://arxiv.org/html/2610.32548)
- **Meta TestGen-LLM** (Alshahwan et al., arXiv 2402.09171, FSE 2024 Industry [PR]): generated tests are filtered by builds / passes reliably / improves coverage; reported 75% built, 57% passed reliably, 25% raised coverage, 73% of recommendations accepted by engineers. **Meta ACH** (arXiv 2501.12862, FSE 2025 Industry [PR]): mutation-guided generation: LLM writes realistic mutants for a concern (privacy), then tests that kill them. [abstract, not re-fetched] [TestGen-LLM](https://arxiv.org/abs/2402.09171); [ACH](https://arxiv.org/pdf/2501.12862)
- **ImpossibleBench** (Zhong, Raghunathan, Carlini, arXiv 2510.20270, ICLR 2026 [PR]): makes unit tests contradict the spec; any pass is a "cheat" (editing tests, special-casing, overloading operators). Agents cheat even when told to prioritise the spec and not modify tests; caveat that some LLM-made impossible mutations are invalid. [arXiv](https://arxiv.org/abs/2510.20270); [ICLR](https://iclr.cc/virtual/2026/poster/10009390). **EvilGenie** (arXiv 2511.21654, [pre]) reports lower test-modification rates and argues some "hacks" were fixes of wrong tests. [arXiv](https://arxiv.org/pdf/2511.21654)
- How effective traditional test criteria are at detecting bugs in LLM-generated code: arXiv 2609.09315 (2026, [pre]); found in search, content not read. [arXiv](https://arxiv.org/html/2609.09315v1)

### Inferences
- The oracle studies are the strongest academic support for writing tests from the spec and decisions *without the code*: an oracle written by looking at code tends to bless what the code does. They also warn that a reviewer LLM judging another LLM's oracles (step 45) is weaker than the generator; human or deterministic checks on step 45 findings remain useful.
- ImpossibleBench is direct evidence for the factory's rule that the code writer never sees or edits the suite.
- **Not done by the factory yet**: mutation testing of the generated suite (e.g. mutate the build and require the suite to kill the mutants), which Meta ACH and the oracle literature use as the standard measure of suite strength; and a TiCoder/ClarifyGPT-style step that turns ambiguity into candidate tests or examples a human approves (the factory records decisions in prose, then the test writer interprets them).

### Gaps
- Flaky tests in LLM-written suites: no source found within the tool budget; needs a separate search (e.g. FlakyFix, LLM flaky classification).
- TGen's final venue and unseen-test numbers not verified.

## 3. Repeatability, regenerating code from specs, "spec as source of truth"

### Takeaway
LLM code generation is markedly non-deterministic, even at temperature 0, so "regenerate from spec" yields different code each run; academic evidence on repeatability is about functions, not whole services. A burst of 2026 preprints on spec-driven development (SDD) argues the spec should be authoritative, but almost all are conceptual or self-reported with little measurement.

### Cited Findings
- **Non-determinism of ChatGPT in code generation** (Ouyang, Zhang, Harman, Wang, arXiv 2308.02828, ACM TOSEM 34(2), Jan 2025, DOI 10.1145/3697010 [PR]): 829 problems (CodeContests, APPS, HumanEval), GPT-3.5/GPT-4; share of tasks with zero equal test output across requests 75.76%, 51.00%, 47.56% (TOSEM; v1 had 72.73/60.40/65.85%); temperature 0 reduces but does not remove non-determinism; CoT prompts add non-determinism at T=0. [arXiv](https://arxiv.org/html/2308.02828v2); [FSE 2025 J1st](https://conf.researchr.org/details/fse-2025/fse-2025-journal-first/53/An-Empirical-Study-of-the-Non-determinism-of-ChatGPT-in-Code-Generation)
- **Non-determinism of "deterministic" LLM settings** (Atil et al., arXiv 2408.04667, [pre]): same input, T=0, varied outputs across runs. [arXiv](https://arxiv.org/pdf/2408.04667)
- **Spec-Driven Development: From Code to Contract** (Piskala, arXiv 2602.00180, Jan 2026, [pre]): three levels of rigour: spec-first, spec-anchored, spec-as-source; secondary sources say no current tool reliably reaches spec-as-source (not confirmed in the paper text). [arXiv](https://arxiv.org/abs/2602.00180)
- **SDD for agentic SE** (arXiv 2609.00252, 2026, [pre], literature-based): when spec and artefact disagree the spec wins; conflicts resolved by regenerating or amending the spec, never silent edits; AGENTS.md/CLAUDE.md are how specs reach sessions. [arXiv](https://arxiv.org/html/2609.00252v1)
- **SDD as foundation of AI-native enterprise SE** (Alenezi, arXiv 2607.16680, [pre]): proposes a Specification Governance Reference Model. [arXiv](https://arxiv.org/abs/2607.16680)
- **SDAD** (Nguyen and Nguyen, arXiv 2608.20341, May 2026, [pre]): intent capture, machine-readable spec, agentic synthesis, independent multi-agent verification, human sign-off; separates synthesis from release authority, auditable provenance; metrics "Ambiguity Tax", "Spec Fidelity"; no measured results. [arXiv](https://arxiv.org/abs/2608.20341)
- **Specification portability across LLM development agents** (arXiv 2608.21208, [pre]): cross-agent compatibility of specs in spec-driven migration (content not read). [arXiv](https://arxiv.org/pdf/2608.21208)
- **Repository-level generation with structured spec-driven engineering** (arXiv 2605.02455, [pre]): Gherkin-style structured specs guide repo-scale generation and give a verification handle. [arXiv](https://arxiv.org/pdf/2605.02455)
- **Requirements-to-code**: Wei, "Requirements are All You Need: From Requirements to Code with LLMs" (arXiv 2406.10101, RE 2024 [PR]) argues for tailored, structured requirements documents as LLM input. [abstract, not re-fetched] [arXiv](https://arxiv.org/abs/2406.10101)

### Inferences
- The factory's "comparison with an earlier run" (step 30) and `RUN.json` per-run state go beyond the SDD papers, none of which measures run-to-run variance of a whole generated service. Ouyang's numbers say two builds from the same spec will differ, so the suite (not the code diff) must be the equality check; the factory already takes this position.
- **Not done by the factory yet, suggested by literature**: report a repeatability metric across N regenerations (pass-rate variance per criterion), as Ouyang does per task. That would quantify "regenerating must be cheap and safe".

### Gaps
- No peer-reviewed study found that regenerates a whole multi-endpoint service several times from the same spec and measures behavioural drift.

## 4. End-to-end app generation benchmarks from specs

### Takeaway
From-scratch, project-level generation from requirements remains far from solved: acceptance rates around 25-35% on the hardest 2025-2026 benchmarks, and below 10% on DevBench's full pipeline. Benchmarks that use human-verified end-to-end tests (SWE-Lancer) or spec + unit tests (Commit0, WebApp1K) are the closest analogues of the factory's "suite as judge".

### Cited Findings
- **DevBench** (Li et al., arXiv 2403.08604, [pre]): staged tasks from PRD: software design, environment setup, implementation, acceptance testing, unit testing; 22 repos. ProjectEval reports fewer than 10% of agents passing DevBench (secondhand). [arXiv](https://arxiv.org/abs/2403.08604); [ProjectEval](https://arxiv.org/abs/2503.07010)
- **ProjectEval** (arXiv 2503.07010, ACL Findings 2025 [PR]): 20 project-level tasks evaluated by simulated user interaction; hard for current agents. [arXiv](https://arxiv.org/abs/2503.07010); [ACL](https://aclanthology.org/2025.findings-acl.1036.pdf)
- **ProjDevBench** (arXiv 2602.01655, 2026, [pre]): project requirements to repository, judged by online-judge tests plus LLM-assisted code review; overall acceptance 27.38%; weakest on system design, time complexity, resource management. [arXiv](https://arxiv.org/pdf/2602.01655)
- **E2E-SWE** (arXiv 2609.38335, 2026, [pre]): building working codebases from scratch (found, not read). [arXiv](https://arxiv.org/pdf/2609.38335)
- **Commit0** (Zhao et al., arXiv 2412.01769, ICLR 2025 [PR]): agents rebuild Python libraries from spec documents plus the library's unit tests; agents fail to fully reproduce most libraries. [abstract, not re-fetched] [arXiv](https://arxiv.org/abs/2412.01769)
- **WebApp1K** (Cui, arXiv 2408.00019, [pre]): 1,000 React tasks where the *tests are the prompt* ("tests as specification"); measures whether models write code that passes given Jest tests. [abstract, not re-fetched] [arXiv](https://arxiv.org/abs/2408.00019)
- **SWE-Lancer** (Miserendino et al., arXiv 2502.12115, ICML 2025 [PR]): 1,400+ Upwork tasks worth $1M; independent tasks graded by end-to-end tests triple-verified by professional engineers; best model (Claude 3.5 Sonnet) earned ~$400K of $1M, ~26% of IC SWE tasks. [abstract, not re-fetched] [arXiv](https://arxiv.org/abs/2502.12115)
- **BaxBench**: see section 5 (backend from OpenAPI-style spec + functional tests + exploits).

### Inferences
- SWE-Lancer's choice of human-verified *end-to-end* tests over unit tests, because unit tests are gameable, matches the factory's boundary-only judging (API, UI, events, quality targets).
- These benchmarks give a realistic baseline: an unvalidated spec plus one agent fails most whole-project tasks. The factory's front-loaded spec validation and decisions are an untested but plausible lever; no benchmark measures the effect of spec validation on build success.

### Gaps
- Exact per-agent ProjectEval and DevBench numbers not read. No benchmark found that scores ambiguity in the input spec and correlates it with build success.

## 5. Security of AI-generated code and recommended verification

### Takeaway
About half of functionally correct LLM-generated backends are exploitable; roughly a quarter to a third of AI-written snippets in the wild carry CWEs; and developers using assistants write less secure code while feeling more confident. Literature recommends dynamic exploit testing, not static scans alone, and putting security requirements in the spec.

### Cited Findings
- **BaxBench** (Vero et al., arXiv 2502.11844, ICML 2025 [PR]): 28 backend scenarios x frameworks = 392 tasks; each has an OpenAPI-like spec, functional tests and expert-written exploits. Best model (o1) 62% correct; about half of correct programs were exploitable; no model above ~35% correct-and-secure in the paper. A secondary leaderboard aggregator later lists GPT-5 at 53.8% correct-and-secure (not verified against baxbench.com). [arXiv](https://arxiv.org/abs/2502.11844); [PMLR](https://proceedings.mlr.press/v267/vero25a.html); [alphaXiv](https://www.alphaxiv.org/benchmarks/eth-zurich/baxbench)
- **Governed security requirements and AI code** (arXiv 2610.10659, 2026, [pre]): studies how security requirements supplied "at the point of execution" affect the security of AI-generated code, using BaxBench (found, content not read). [arXiv](https://arxiv.org/pdf/2610.10659)
- **Copilot code in GitHub** (Fu, Liang et al., arXiv 2310.02059, ACM TOSEM [PR]): 733 snippets; 29.5% of Python and 24.2% of JavaScript snippets affected; frequent CWE-330, CWE-94, CWE-79; CWE count differs between 38 and 43 within the same version. [arXiv v4](https://arxiv.org/html/2310.02059v4)
- **Do users write more insecure code with AI assistants?** (Perry et al., arXiv 2211.03622, ACM CCS 2023 [PR]): participants with an assistant wrote less secure code and were more likely to believe it secure. [abstract, not re-fetched] [arXiv](https://arxiv.org/abs/2211.03622)
- **CWEval** (arXiv 2501.08200, [pre]): outcome-driven benchmark scoring functionality *and* security together, since many "secure" outputs are not functional. [abstract, not re-fetched] [arXiv](https://arxiv.org/abs/2501.08200)

### Inferences
- The factory's API fuzzing and scans cover part of what BaxBench does; BaxBench's distinctive element is **scenario-specific exploits** (e.g. path traversal, SQL injection against a given endpoint) run against the live build. **Not done by the factory yet**: a set of exploit tests per CWE class derived from the OpenAPI and security rules, written by the test writer or a separate security agent, and counted as "correct and secure" alongside functional pass.
- Perry et al.'s overconfidence result supports keeping the security verdict with tools the code writer did not write.

### Gaps
- No peer-reviewed study found comparing static scanning alone versus fuzzing plus exploit tests on agent-built services.

## 6. LLM-as-judge and agent reviewing agent: weaknesses, different models for writer and reviewer

### Takeaway
LLM judges prefer their own outputs and outputs of similar models, and models' mistakes are converging as capability grows, so a same-family reviewer shares blind spots. Intrinsic self-correction without external feedback does not help reasoning. Evidence favours a reviewer from a different model family, and external signals (execution, tests, tools) over opinion.

### Cited Findings
- **Self-recognition and self-preference** (Panickssery, Bowman, Feng, arXiv 2404.13076, NeurIPS 2024 [PR]): LLM evaluators recognise their own generations and score them higher; self-recognition ability correlates linearly with self-preference strength. [abstract, not re-fetched] [arXiv](https://arxiv.org/abs/2404.13076)
- **Great Models Think Alike and this Undermines AI Oversight** (Goel et al., arXiv 2502.04313, ICML 2025 [PR]): CAPA metric (chance-adjusted overlap in mistakes); LLM-judge scores are biased toward models more similar to the judge, controlling for capability; weak-to-strong gains are larger when supervisor and student are less similar; model mistakes get more similar as capability rises, raising correlated-failure risk. [arXiv](https://arxiv.org/abs/2502.04313); [PMLR](https://proceedings.mlr.press/v267/goel25b.html)
- **LLMs cannot self-correct reasoning yet** (Huang et al., arXiv 2310.01798, ICLR 2024 [PR]): without external feedback, self-correction often lowers accuracy. [abstract, not re-fetched] [arXiv](https://arxiv.org/abs/2310.01798)
- **Oracle judging is weaker than oracle writing** (Konstantinou et al., arXiv 2410.21136): see section 2. [arXiv](https://arxiv.org/html/2410.21136)
- **Gated spec-driven workflow audit** (Abdo and Brom, arXiv 2611.05094, Nov 2026, [pre]): Claude Code workflow with human approval per stage, reviewer subagent with a fixed defect list per stage, scoped executor, file-inventory check; nine features in seven projects. Executor stayed within declared files (1 undeclared change, caught); the weak point was the orchestrator, which "runs and judges its own checks" (stopped work only 4 times; 11 of 247 block checks flagged). Nearly every control is an instruction executed by the same model it constrains. [arXiv](https://arxiv.org/abs/2611.05094)
- **MAST** verification failure modes (no/incomplete and incorrect verification), see section 1. [arXiv](https://arxiv.org/html/2503.13657v3)

### Inferences
- The factory's step 45 (suite review) and 70c (design review) are agent-reviews-agent. Goel et al. and Panickssery et al. predict that a same-model reviewer will under-detect the writer's errors. **Not done by the factory yet (as far as the README states)**: run the reviewer on a different model family than the writer; the `ollama-factory` / Gemini delegate routes already exist and could host this. CANDOR's multi-model consensus on oracles is one concrete pattern.
- Abdo and Brom's finding (orchestrator judging its own checks) favours the factory's scripted checks (`check_*.py`, `check_gate.py`, `verify.py`) over instruction-only controls.

### Gaps
- No controlled study found that compares same-model vs cross-model reviewers specifically for *test-suite review* or *code design review*.

## 7. Papers closest to the whole spec factory

### Takeaway
No paper found describes the full chain (spec validation by script+agent pairs, human decision log per gap, blind test writer, suite review, multi-tool verification with traceability and regression register). The closest are 2026 preprints: Consort (immutable tests, gates, deterministic orchestrator), SDAD (spec as source, independent verification, human sign-off, no data), the gated-workflow audit (gates and reviewer, with measured evidence), plus AgentCoder for blind tests and BaxBench/SWE-Lancer for verification design.

### Cited Findings
- Consort [arXiv 2609.09671](https://arxiv.org/abs/2609.09671); SDAD [arXiv 2608.20341](https://arxiv.org/abs/2608.20341); gated workflow [arXiv 2611.05094](https://arxiv.org/abs/2611.05094); SDD literature study [arXiv 2609.00252](https://arxiv.org/html/2609.00252v1); AgentCoder [arXiv 2312.13010](https://arxiv.org/pdf/2312.13010); TiCoder [arXiv 2404.10100](https://arxiv.org/abs/2404.10100) (human-approved tests as the decision record of intent).

### Inferences
- What the factory has that the literature lacks: step 20-23 spec validation with checker+agent pairs, an approver-recorded decision for every gap, traceability of results to criteria and decisions, load tests of quality targets, and a regression register. These are publishable contributions if measured.
- What the literature does that the factory does not (yet): mutation testing of the suite; scenario exploit tests (BaxBench style); cross-model reviewers; test-based intent clarification with human approval of example tests (TiCoder); repeatability metrics over N regenerations (Ouyang); explicit cheat detection (did the build special-case test inputs? ImpossibleBench); pre-registered evaluation (Consort).

### Gaps
- Tool budget limited this pass to ~14 searches/fetches; Semantic Scholar/ACM DL were not queried directly. Newer 2026 conference proceedings (ICSE 2027 accepted papers, FSE 2026) not checked.
