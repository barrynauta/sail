# Requirements engineering and verification practices for a spec-driven AI software factory (state late 2026)

Scope: what the RE and software-verification literature and tools offer that the spec factory (`/Users/barrynauta/src/spec-factory`, steps 20-23 validation, 29 feedback, 30 decisions, 40/45/50/60/70 build and verify, regression register, "good enough" bar of 10 Dec 2026) could adopt or is missing. Research done 11 Dec 2026 with about 16 web searches and fetches; most papers were read from abstracts or search snippets, not in full. Numbers marked "(snippet)" were not checked against the full text.

Factory baseline used for comparison (from its README): step 70 already runs Schemathesis 4.x fuzzing and Trivy scans; the good-enough verdict rests on three measured checks (no regression comes back, fuzzing causes no server error, a 90 % line on tested criteria); coverage, accessibility, scans and design review go to a known-issues list and never decide; step 7 (documentation) has "none yet".

## 1. LLMs for requirements quality (smells, ISO 29148 / INCOSE, EARS and Gherkin, NL-to-formal, requirements-to-test)

### Takeaway
Rule-based smell detectors (Smella, Paska) are the mature, measurable baseline; LLM work since 2024 mostly scores requirements against ISO/IEC/IEEE 29148 or INCOSE characteristics and rewrites them, with "project context reduces false positives" as the recurring finding. The factory's steps 20-23 already do LLM checks; what it lacks is a deterministic smell/template pass before the agent, a fixed published rule set to score against (29148's nine characteristics or INCOSE GtWR rules), and an explicit negative-path check, which the Gherkin generation papers show LLMs miss.

### Cited Findings
**Rule-based smell detection (deterministic baseline)**
- Smella (Femmer et al., "Rapid Quality Assurance with Requirements Smells", JSS 2017) defines nine requirements smells and detects eight using POS tagging, dictionaries and lemmatization; reported average precision about 59 % (snippet, varies by paper version) — [arXiv 1611.08847](https://arxiv.org/abs/1611.08847)
- Paska (Veizaga, Shin, Briand) is rule-based NLP (tokenization, lemmatization, POS tagging, constituency parsing, glossary search), detects nine smells in financial-domain functional requirements and recommends a requirement pattern (Rimay); on 13 SRSs it reports 89 % precision and recall. Not an LLM tool — [arXiv 2305.07097](https://arxiv.org/abs/2305.07097)
- Requirement smells have been used to measure testability of NL requirements — [arXiv 2403.17479](https://arxiv.org/html/2403.17479v1)
- Smells in requirements also degrade LLM-based tracing (Llama 3.1, GPT-4o) when used as prompts: lexical, syntactic and semantic smell categories were studied — [arXiv 2501.04810](https://arxiv.org/html/2501.04810v1)

**LLM quality assessment against standards**
- Early study: an LLM judges each requirement against ISO/IEC/IEEE 29148 quality characteristics, explains its verdict and proposes a corrected version; compared with software engineers — [arXiv 2408.10886](https://arxiv.org/abs/2408.10886)
- ImReq: checks each requirement against all nine ISO 29148 characteristics with a rationale per characteristic, rewrites failing ones following ISO 29148 or EARS; evaluated with ten industry practitioners — [arXiv 2611.36969](https://arxiv.org/pdf/2611.36969)
- LLM-as-a-judge on three 29148:2018 attributes (unambiguity, verifiability, singularity) on a Likert scale with rationale, human-validated, REJ 2026 — [Springer s00766-026-00462-z](https://link.springer.com/article/10.1007/s00766-026-00462-z)
- AI vs expert evaluation using seven INCOSE-aligned attributes drawn from the INCOSE Guide to Writing Requirements — [arXiv 2604.15222](https://arxiv.org/pdf/2604.15222)
- DeepQuali: GPT-4o assesses user story quality in agile projects against expert judgement in two small companies — [arXiv 2602.08887](https://arxiv.org/pdf/2602.08887)
- Context-aware LLM ambiguity detection on 246 JWST requirements plus 246 variants with induced ambiguity: adding project context substantially reduces false positives (snippet) — [Cambridge, DESIGN 2026](https://www.cambridge.org/core/product/E3685BED3A8F7EC801E42CA699D392A7/core-reader)
- Human-LLM collaboration for requirements defect prediction, evaluated on the weak-word smell using QuRE (1,266 annotated Mercedes-Benz requirements) — [arXiv 2601.01952](https://arxiv.org/html/2601.01952v1)

**EARS and templates**
- EARS (Mavin et al., Rolls-Royce, RE'09): generic form of zero or more preconditions, zero or one trigger, one system name, one or more responses; five patterns (ubiquitous, event-driven, state-driven, unwanted behaviour, optional feature) — [Wikipedia: EARS](https://en.wikipedia.org/wiki/Easy_Approach_to_Requirements_Syntax); [Manchester research record](https://research.manchester.ac.uk/en/publications/easy-approach-to-requirements-syntax-ears/)
- earsyntax: open-source deterministic EARS validator, "no LLM inside the validator", profiles including strict EARS and Spec Kit, machine-readable output for CI — [github.com/suites-dev/earsyntax](https://github.com/suites-dev/earsyntax)
- KIT work converts free-form requirements to the MASTeR template with an LLM plus a reflection loop of validators; converted requirements rated similar to human rephrasings, especially short ones (snippet) — [KIT publication](https://publikationen.bibliothek.kit.edu/1000194588/183886163)
- No published benchmark found that measures how reliably LLMs produce EARS-conformant requirements (see Gaps).

**Requirements-to-test generation (Gherkin, acceptance tests)**
- Industrial case study (automotive): user stories to Gherkin scenarios to Cypress scripts; 95 % of scenarios and 92 % of scripts judged helpful, but only about 60 % of scripts usable as generated — [arXiv 2504.07244](https://arxiv.org/abs/2504.07244)
- Private-GPT study: acceptance criteria to tests directly or via Gherkin; the Gherkin route yielded test files in 97 % of cases vs 73 % for plain prompts and more structurally complete tests, similar coverage, but often unresolved external dependencies — [arXiv 2506.06509](https://arxiv.org/html/2506.06509v2)
- Epic-organized vs requirement-aligned Gherkin generation (2026); cites Karpurapu et al.: GPT-4 had the highest syntactic validity but all models struggled with negative-path scenarios — [arXiv 2607.01980](https://arxiv.org/pdf/2607.01980)
- Comparison of GPT-4, Claude 3, Gemini on BDD scenarios with similarity metrics, LLM judge and human experts — [arXiv 2603.04729](https://arxiv.org/html/2603.04729)
- Legal text (food safety regulations) to Gherkin with Llama and Claude, a human-subject quasi-experiment — [arXiv 2508.20744](https://arxiv.org/html/2508.20744)

**NL to formal specifications**
- nl2spec (CAV 2023): LLM translates NL to LTL, splits into sub-translations mapped back to NL fragments that a user edits to fix errors — [arXiv 2303.04864](https://arxiv.org/abs/2303.04864)
- NL2TL (EMNLP 2023) — [arXiv 2305.07766](https://arxiv.org/abs/2305.07766); follow-up LLM + model checker for hardware specs (FMCAD 2024) — [Mendoza et al.](https://cs.stanford.edu/people/trippel/pubs/mendoza_FMCAD24.pdf)

### Inferences
- The factory's step 20a (script) could run a Smella/Paska-style lexicon pass (weak words, vague pronouns, comparatives, open-ended terms like "etc.", "as appropriate") before the 20b agent: cheap, repeatable across runs, and it reduces the agent's false positives in the same way project context does in the JWST study.
- Scoring criteria against the nine ISO 29148 characteristics (or a subset of INCOSE GtWR rules) would give step 29 feedback a citable vocabulary for spec owners instead of factory-specific wording.
- Because LLMs systematically under-generate negative paths, step 20/22 should count, per story, whether failure and unwanted-behaviour criteria exist (EARS "If ... then" pattern), and step 45 should check the suite has negative scenarios per criterion.
- NL-to-temporal-logic is relevant for business process order (step 22): ordering rules ("X only after Y") could be stated as simple LTL-style properties and checked against traces from the running system. This is research-grade, not a ready tool.

### Gaps
- No benchmark on LLM EARS conformance found.
- Full-text precision/recall figures for the 2026 LLM papers (ImReq, INCOSE evaluation) were not read.
- No REFSQ 2025/2026 proceedings were examined directly; the INCOSE Guide to Writing Requirements rule list itself was not fetched (it is sold by INCOSE).

## 2. Traceability with LLMs and requirements coverage

### Takeaway
LLM trace link recovery (requirements to code, docs to code) is active research with promising but not production-grade numbers; the factory's approach of writing the trace at creation time (every test names its criterion) is stronger than recovering links afterwards, so recovery is useful mainly as a cross-check on code written by others.

### Cited Findings
- LiSSA (KIT): retrieval-augmented generation for generic trace link recovery, outperforms the state of the art on code-related tasks but "further research is required" before practical use (snippet) — [KIT publication](https://publikationen.bibliothek.kit.edu/1000179816/164563088)
- TVR: RAG for automotive requirement traceability validation (98.87 % accuracy) and recovery (85.50 % correctness) (snippet) — [arXiv 2504.15427](https://arxiv.org/html/2504.15427v1)
- Documentation-to-code links with LLMs: F1 79.4 % and 80.4 % on two projects, beating TF-IDF, BM25 and CodeBERT (snippet) — [arXiv 2506.16440](https://arxiv.org/abs/2506.16440)
- LLM data augmentation to address scarce labeled requirement-to-code links — [arXiv 2509.20149](https://arxiv.org/abs/2509.20149)
- Single-agent vs multi-agent LLM requirement-to-code tracing compared with retrieval baselines (2026) — [arXiv 2611.09162](https://arxiv.org/pdf/2611.09162)
- Requirement smells reduce LLM tracing quality — [arXiv 2501.04810](https://arxiv.org/html/2501.04810v1)

### Inferences
- For the factory, a cheap addition is a reverse trace in step 70: for each API operation and each code module, which criteria or decisions point to it. Code with no inbound trace is either gold-plating or a missing criterion; this matches the factory's "replicate upstream, no new features" rule.
- Coverage metric beyond "tested criteria %": criterion coverage split by EARS type (normal, unwanted behaviour, state) and by API operation x response code (Schemathesis reports per-operation coverage).

### Gaps
- No standard requirements-coverage metric beyond criterion counts was found in this pass.

## 3. Formal methods, property-based, contract, model-based and mutation testing; mutation score as an AI test-suite gate

### Takeaway
Mutation testing is the accepted way to judge whether a test suite actually checks behaviour, and Meta's ACH uses mutants to drive and assure LLM-written tests in production; tools (Stryker `thresholds.break`, PIT `mutationThreshold`) make a mutation-score gate a one-line config. Using it as a formal gate for AI suites is recommended widely in practitioner writing, but I found no peer-reviewed study of a mutation-score merge gate for agent-written code. Verified code generation (Dafny, Verus, Lean) jumped in 2025 but does not compose well yet.

### Cited Findings
**Mutation testing**
- Meta ACH (FSE Companion 2025): generates few, targeted mutants, then LLM-written tests that kill them; each test comes with assurances (builds, passes, not flaky, catches a fault no existing test catches). On 10,795 Android Kotlin classes engineers accepted 73 % of tests; 277 of 571 tests would have been discarded under a line-coverage criterion. An LLM equivalent-mutant detector: precision 0.79, recall 0.47 (0.95/0.96 with pre-processing) — [arXiv 2501.12862](https://arxiv.org/abs/2501.12862); [Meta engineering blog](https://engineering.fb.com/2025/02/05/security/revolutionizing-software-testing-llm-powered-bug-catchers-meta-ach/)
- Meta follow-up on LLMs for mutation testing and compliance — [Meta engineering blog, Sep 2025](https://engineering.fb.com/2025/09/30/security/llms-are-the-key-to-mutation-testing-and-better-compliance/); Just-in-Time test challenge — [InfoQ, Jan 2026](https://www.infoq.com/news/2026/01/meta-llm-mutation-testing)
- Stryker: `thresholds` default `{high: 80, low: 60, break: null}`; a score under `break` makes Stryker exit with code 1 (build failure); `incremental` mode stores results (`reports/stryker-incremental.json`) to only re-test changed code — [Stryker configuration docs](https://stryker-mutator.io/docs/stryker-js/configuration/)
- PIT (Java) has a mutation threshold option that fails the build below a score — [pitest.org quickstart](https://pitest.org/quickstart/maven/); a practitioner analysis says the PIT threshold defaults to 0, rounds half-up (79.9 % passes an 80 floor) and counts timeouts as killed, inflating the score (not verified against PIT docs) — [Particula](https://particula.tech/blog/mutation-testing-ai-generated-tests)
- Practitioner reports: an AI-generated suite with 93.1 % line coverage had 58.6 % mutation score; ~80 % mutation score on changed/critical code is the commonly suggested gate; feeding surviving mutants back to the agent raised the score over three rounds. These are blogs, not controlled studies — [Botmonster](https://botmonster.com/ai/80-percent-coverage-trap-ai-generated-tests-false-security/); [DEV](https://dev.to/rsri/mutation-testing-the-missing-safety-net-for-ai-generated-code-54kn); [Augment Code guide](https://www.augmentcode.com/guides/mutation-testing-ai-generated-code)
- Research on blind spots of LLM-generated unit tests beyond coverage and mutation (2026) — [arXiv 2610.32548](https://arxiv.org/pdf/2610.32548)

**Property-based testing with LLMs**
- PBT-GPT (2023): GPT-4 writes Hypothesis property tests from API docs — [arXiv 2307.04346](https://arxiv.org/abs/2307.04346)
- Agentic PBT (Anthropic, Oct 2025): agent reads Python modules, infers properties, writes and runs Hypothesis tests, triages failures; reports diverse real bugs with few false alarms — [arXiv 2510.09907](https://arxiv.org/abs/2510.09907)
- PBT-Bench (2026): 100 problems over 40 Python libraries, deriving invariants from documentation — [arXiv 2605.15229](https://arxiv.org/html/2605.15229v3); ChekProp for cyber-physical systems — [arXiv 2505.23549](https://arxiv.org/abs/2505.23549); PROBE filters weak generated properties with an adversarial validator — [ACL Findings 2026](https://aclanthology.org/2026.findings-acl.683.pdf)

**API fuzzing and contract testing**
- Schemathesis: property-based test generation from OpenAPI 2.0 to 3.2, GraphQL and gRPC; detects server errors and schema violations, negative testing, stateful testing chaining operations via OpenAPI links with real identifiers, adaptive generation, minimal curl reproducers, CI/pytest integration — [Schemathesis docs](https://schemathesis.readthedocs.io/en/stable/)
- Pact: consumer-driven contract tests; `pact-broker can-i-deploy --pacticipant ... --version ... --to-environment` checks the broker matrix that the version is verified against what is deployed, used as a pre-deploy or pre-merge gate — [Pact Nirvana step 6](https://docs.pact.io/pact_nirvana/step_6); [PactFlow blog](https://pactflow.io/blog/deploying-your-microservices-with-confidence-using-can-i-deploy/)

**Verified code generation**
- DafnyBench (2024): 750+ programs, best LLM 68 % verification success — [arXiv 2406.08467](https://arxiv.org/abs/2406.08467)
- Vericoding benchmark (2025): 12,504 specs (3,029 Dafny, 2,334 Verus/Rust, 7,141 Lean); pure Dafny verification rose from 68 % to 96 % in a year (snippet) — [arXiv 2509.22908](https://arxiv.org/abs/2509.22908)
- DafnyComp: 300 programs composing 2-5 functions; "local success does not compose" — [arXiv 2509.23061](https://arxiv.org/abs/2509.23061); Verina benchmarks code, spec and proof generation — [arXiv 2505.23135](https://arxiv.org/abs/2505.23135)

### Inferences
- The factory measures suite quality by pass rate against criteria and a second-reader review (45). A mutation-score check in step 70 (PIT for the Java components, Stryker for JS/TS UIs) would answer "do the blind tests actually constrain the code?" Given the factory's rule that only measured checks decide, it fits as a known-issues entry first, then perhaps a fourth good-enough check once baselines exist. Note: tests are written blind to code, so surviving mutants must go back to the test writer as "criterion X not pinned", never as code hints, to keep the separation.
- ACH's "a new test must catch a fault no existing test catches" is a good rule for the regression register: each regression test should be shown to fail on the buggy build.
- Pact adds value only where the factory builds both consumer and provider (e.g. component-to-component calls in Simpl); for a single-provider API, Schemathesis plus oasdiff covers more.
- Dafny/Verus are not a fit for Java/Spring Simpl components; property-based tests (jqwik for Java, Hypothesis) are the practical bridge from criteria that state invariants ("a schema version is never changed after publish") to executable checks.

### Gaps
- No peer-reviewed evidence found of a mutation score used as a formal release gate for AI-written suites; only practitioner recommendations and Meta's per-test assurance.
- Model-based testing (e.g. GraphWalker, from BPMN/state models) was not researched in this pass; it would map to step 22 business processes.

## 4. Non-functional requirements as checkable criteria; LLM threat modelling

### Takeaway
Accessibility and security have published, checkable criterion sets (WCAG via axe-core, OWASP ASVS 5.0 with three levels) that the factory could reference by id, as it does ISO/IEC 25010 for quality attributes. Automated accessibility tools find only part of the issues (vendor figure 57 %), and LLM threat modelling is still weak (max 72 % STRIDE classification accuracy in one study), so both stay advisory.

### Cited Findings
- Deque's own study of 2,000+ audits, 13,000+ pages, ~300,000 issues: axe automated testing found 57.38 % of issues by volume (vendor research, counts issues not WCAG success criteria) — [Deque blog](https://www.deque.com/blog/automated-testing-study-identifies-57-percent-of-digital-accessibility-issues); with guided semi-automated tests, 80.39 % — [Deque semi-automated report](https://accessibility.deque.com/hubfs/Semi-Automated-Accessibility-Testing-Coverage-Report.pdf)
- OWASP ASVS 5.0.0 released 30 May 2025; three cumulative levels L1-L3; roughly 350 requirements in 17 chapters (count from secondary source) — [OWASP ASVS](https://owasp.org/ASVS/); [GitHub OWASP/ASVS](https://github.com/OWASP/ASVS); [SoftwareMill summary](https://softwaremill.com/whats-new-in-asvs-5-0/)
- STRIDE classification of six 5G threats by five LLMs with four prompting techniques: max 72 % accuracy; authors say fine-tuning is needed — [arXiv 2505.04101](https://arxiv.org/abs/2505.04101); domain-adapted models for STRIDE (2026) — [arXiv 2605.10808](https://arxiv.org/abs/2605.10808); registered report on DFDs plus LLM advice for threat validation — [arXiv 2408.07537](https://arxiv.org/html/2408.07537v2)

### Inferences
- Security criteria could cite ASVS ids (e.g. a level-1 or level-2 target per component) so step 21 checks API definitions for auth, input validation and error handling against named requirements, and step 70 reports pass/fail per ASVS id rather than "scans".
- Accessibility stays on the known-issues list (the factory's current choice) is consistent with the 57 % ceiling of automation; a WCAG level target (AA) per UI component would make the known-issues entry measurable.
- LLM threat modelling could be a step-23-like advisory agent producing a STRIDE table per data flow, reviewed by a person; evidence does not support using it as a gate.

### Gaps
- Exact ASVS 5.0 requirement count per level not confirmed from the primary CSV.
- No study found on LLM-checked performance NFRs (e.g. turning "p95 under 300 ms" criteria into k6/Gatling thresholds automatically).

## 5. Schema evolution and API contract versioning for regenerated code

### Takeaway
Breaking-change detection is a solved, deterministic problem for OpenAPI (oasdiff) and database migrations (Atlas lint and similar); because the factory regenerates or patches code per cycle, diffing each run's API and schema against the baseline run is a cheap missing check.

### Cited Findings
- oasdiff compares two OpenAPI specs, "detects 813 distinct changes, breaking and non-breaking"; breaking means a previously valid request can now be rejected or a response can carry something clients do not handle; `oasdiff changelog base.yaml revision.yaml`; free CLI and GitHub Action, merge-blocking approval workflow is the paid Pro tier — [oasdiff.com](https://www.oasdiff.com/)
- Atlas `atlas migrate lint` runs locally or in CI on pull requests; the destructive analyzer (e.g. DS103 "Dropping non-virtual column") exits with code 1; some options (force over nolint, allow-lists) are Pro — [Atlas: verifying migration safety](https://www.atlasgo.io/versioned/lint); [Atlas analyzers](https://atlasgo.io/lint/analyzers); [destructive change policy](https://atlasgo.io/guides/destructive-change-policy). A secondary source says migrate lint left the free plan in Oct 2025 (unverified) — [DEV](https://dev.to/mickelsamuel/atlas-paywalled-their-migration-linter-here-are-your-free-alternatives-4god)

### Inferences
- Step 70 could run oasdiff between the baseline run's OpenAPI (or the upstream published spec) and the built service's served spec: any breaking change not backed by a step-30 decision is a finding. This also catches code writers that drift from the given API definition.
- For components with a database, a migration lint (Atlas, or free alternatives) between baseline and new run guards the "patch, do not regenerate" rule against silent data loss.

### Gaps
- Free alternatives to Atlas lint (e.g. squawk for Postgres) were not checked in this pass.

## 6. Documentation generation from specs and code (factory step 7)

### Takeaway
Repository-level LLM documentation tools exist (RepoAgent, DocAgent, CodeWiki benchmark), but none generates documentation from specifications and decisions; the factory's distinctive asset (criteria, decisions, traces) is exactly what these tools lack, so a step 7 that renders docs from specs plus code is open ground.

### Cited Findings
- RepoAgent: open-source LLM framework for repository-level documentation in three stages (global structure analysis, generation, update), uses caller/callee relations as context and Git change tracking to keep docs in sync — [arXiv 2402.16667](https://arxiv.org/abs/2402.16667)
- CodeWiki benchmark (2025): holistic documentation for large codebases; whole-repository prompting degrades on larger codebases — [arXiv 2510.24428](https://arxiv.org/abs/2510.24428)
- Memory-guided hierarchical repository documentation agent (2026), baselines RepoAgent, DocAgent, CodeWiki — [arXiv 2605.14563](https://arxiv.org/abs/2605.14563)

### Inferences
- A step 7 could be mostly deterministic: API reference rendered from the OpenAPI (e.g. Redoc-style renderers), a "what it does" page per story from criteria, a decisions log from step 30, and an LLM-written narrative only where specs are silent, with every paragraph traced to a criterion, decision or code file (same rule as tests).
- RepoAgent's Git-driven update fits the patch-not-regenerate cycle: regenerate only docs whose traced inputs changed.

### Gaps
- DocAgent's original paper was not found; no paper on spec-to-documentation generation found; no measured quality metric for generated docs beyond the CodeWiki benchmark.
