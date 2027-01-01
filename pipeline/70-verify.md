# Step 70: verify and report

Runs the test writer's suite against the build and turns the results into the reports a programme needs: what passes, traced back to the criteria, decisions and rules; how well the build's own tests cover the code; where the build deviates from the rules; and what is still open.

| Part | Who | Writes |
|---|---|---|
| 70a | script [`verify.py`](./verify.py): runs nothing, reads the behave JSON results of the suite and the inventory, decisions and rules | `{RUN}/report/verification.json`, `verification.md`: results per criterion, decision and rule; the traceability matrix |
| 70c | fresh agent, brief below | an independent design review of the build against the review rules, as text; the orchestrator saves it as `{RUN}/report/design-review.md` |
| 70b | fresh agent, brief below | the final report as text; the orchestrator saves it as `{RUN}/report/REPORT.md` |

The orchestrator (the session that runs the factory) does the following before 70a, itself, not through an agent:

1. Check the gate of step 45: no blocker of `{RUN}/tests/review/SUITE-REVIEW.md` is left without a fix or a reason.
2. Run the suite against the running build (the commands are in the suite's README) with JSON output to `{RUN}/tests/work/reports/`.
3. Run the dependency and image scan, whatever step 50 reported, so the report rests on a scan the build did not run itself. With Trivy: `trivy fs --scanners vuln --severity HIGH,CRITICAL --format json -o {RUN}/report/trivy-deps.json {RUN}/build/work`, and per image of the stack `trivy image --severity HIGH,CRITICAL --format json -o {RUN}/report/trivy-<image>.json <image>`. Add a short `{RUN}/report/scan-summary.md` with HIGH and CRITICAL counts per target. If the tool is missing, write that in the summary.
4. Fuzz the API: `./factory fuzz_api <component> {RUN}` (Schemathesis from the OpenAPI, settings in the `fuzz` section of `build.yaml`). Failures that a decision explains are listed with their decision in `<component>/fuzz-known.yaml`; the rest are findings. Output: `{RUN}/report/fuzz-summary.md`, `fuzz.json` and `fuzz/`. A new entry in `fuzz-known.yaml` needs a decision id; a failure without one is a finding, not a reason to add it. For a new component the file starts empty: after the first fuzz run, the orchestrator goes through the failures, matches each one against the contract changes decision of step 30, adds the matches with their decision id, and leaves every other failure as a finding. Then it runs the fuzzing again.
5. Run the load test of the suite (`{RUN}/tests/work/load/`, see its README) against the running build, when the suite has one. Keep `reports/load.json` and copy it to `{RUN}/report/load.json`. Run it after the functional suites, never at the same time.
6. Measure the size of the build against its criteria (PRIN-04): `python3 pipeline/check_size.py <component> {RUN}` writes `{RUN}/report/size.md` and `size.json` (own source lines per criterion with a scenario; a finding above `quality.loc_per_criterion_max`, else only reported). 70c uses it as evidence for PRIN-01 to PRIN-03.
6a. Check the look (observed, neither decides). `./factory check_tokens <component> {RUN}` lists literal colours, font sizes, spacing and corner radii in UI code in `{RUN}/report/tokens.md` (NAT-19; Swift code, only when the specifications have a `tokens.json`); 70c uses it as evidence. `./factory look <component> {RUN}` compares the pictures of the UI suite with the approved ones in `{RUN}/report/look.md` (NAT-20). A changed picture is a build bug, or a change the designer approves: `./factory look <component> {RUN} approve --by "<name>" <picture ...>`. Only the designer approves, never an agent on its own.
7. Optional, where the tools are installed: mutation testing on the build's own tests (for Java: PIT), a static scan (for example Semgrep with an OWASP rule set). Outputs in `{RUN}/report/`.
8. Read what the services logged while the suites and the fuzzing ran: `run.py` does this after each of them ([`runtime_errors.py`](./runtime_errors.py)) and writes `{RUN}/report/runtime-errors.md` at verify. It shows errors that no test sees, such as an exception behind a fallback or a retry that never succeeds. Observed: it never decides. By hand, on a stack that runs or has stopped: `python3 pipeline/runtime_errors.py <compose-project> --since <time>`.

Then 70c, then 70b. After 70b, the orchestrator turns every build bug the run found into a regression before the next run is prepared: a row in `<component>/regressions/REGRESSIONS.md` (id `REG-nnn`, found in, what went wrong, the right behaviour, the criteria and decisions) and a scenario in `<component>/regressions/features/`, tagged `@regression @REG-nnn` with its criterion and decision tags, usually the failing scenario itself. The same holds for a bug found outside the suite: on the real stack, in a review by people, in use. A regression is never deleted; it is retired only by a decision that changes the behaviour, named in `Retired by` of the register. **Acceptance: good enough (10 Dec 2026, replaces the rule of 9 Dec).** `verify.py`, `check_stack.py` and `check_coverage.py` only measure. `acceptance.py` gives the verdict in `{RUN}/report/acceptance.md`: GOOD ENOUGH when three measured checks hold, NOT GOOD ENOUGH otherwise. From the cycle that sets `acceptance.cannot_verify: true`, CANNOT VERIFY when no blocking check failed but one has no result (a step the SAT skips on purpose does not count), or too few live criteria have a scenario (`acceptance.tested_min`); until then the report names it as an observation. The three: (1) no earlier bug comes back: every regression test passes, unless a person marked that bug as minor; (2) fuzzing causes no server error; (3) at least 90 % of the tested criteria pass all their tests (`acceptance.criteria_min`). Everything else goes on the known-issues list and never decides. The definition is frozen per cycle (`acceptance.cycle`). A good enough build is the baseline of the cycle: later fixes are patches on it (`./factory baseline <component> <baseline-run> <new-run>`, then `--from stack`), at most 2 per cycle; after that a person decides. A failed scenario is sorted as a build bug (fixed, and becomes a REG id with a severity), a test bug (fixed in the suite, no new build), a spec gap (to the owners) or environment. Only a decision a person set (status `approved` or `confirmed`) can retire a REG id; an agent never retires one, and a provisional decision does not count. After 70c, the orchestrator saves the agent's answer, up to the line `=== SUMMARY ===`, as `{RUN}/report/design-review.md`. After 70b, the orchestrator saves the agent's answer, up to the line `=== SUMMARY ===`, as `{RUN}/report/REPORT.md`. Subagents may not be able to write files (some harnesses block it), so 70b returns the report as text.

## 70c: brief for a fresh agent

---

You do an **independent design review** of a build of a spec-driven software factory. The code writer judged its own work against the rules (`DEVIATIONS.md`, `REUSE.md`, `QUALITY.md`); you check that judgement from the code. Most rules can only be checked by reading, so your review is what makes them real checks.

### Input (read-only)

- `{RUN}/build/input/rules.json`: the rules. Review every rule whose `check` is `review` and whose `steps` contain 70. Group them by prefix.
- `{RUN}/build/input/decisions/` and, when present, `{RUN}/build/input/reuse-catalogue.yaml`.
- `{RUN}/build/work/`: the code, configuration, Dockerfiles, compose file and docs.
- Read `DEVIATIONS.md`, `REUSE.md` and `QUALITY.md` of the build only **after** you have formed your own verdict on a rule, then compare.
- Do not read `{RUN}/tests/`, `{RUN}/report/` or any other run. Do not change any file. Do not start or stop anything.

### What to check

For each rule: `met`, `partly`, `not met` or `not applicable`, with evidence (file and line, or the config key) in one or two lines. Pay special attention to:

- **Reuse (`REUSE-`)**: own implementations of security, parsing or infrastructure; capabilities the reuse catalogue offers that were built anyway; whether `REUSE.md` is true and complete.
- **Patterns**: a named pattern where a recurring problem appears, and no pattern where there is no such problem (over-engineering is a finding too).
- **Quality (`NFR-`)**: unbounded queries, lists, caches or pools; missing container limits; health and graceful shutdown; logs, metrics and traces; whether `QUALITY.md` is true.
- **Architecture and security** (`MACH-`, `MSV-`, `OWT-`, `OWA-`, the project's `ARCH-`, `CODE-`, `SEC-`): what can be seen in the code.

Then list where you disagree with the code writer: a rule it reports as met that you find not met, and the other way round.

### Output

Do not write any file. Return markdown, starting with `# Design review`:

1. **In short:** rules reviewed, verdicts per level (MUST, SHOULD) and per prefix, the five most important findings.
2. **Verdicts:** one table per prefix: rule id, level, verdict, evidence.
3. **Disagreements with the build's own documents.**
4. **Findings for the next run:** what the briefs, decisions or rules should change so the next build does better.

Then a line `=== SUMMARY ===` and a summary for the orchestrator in under 150 words. Plain English, short sentences, no em-dashes or en-dashes. Judge the code, not the people.

---

## 70b: brief for a fresh agent

---

You write the **final report** of a build run of a spec-driven software factory, for the programme's spec owners and architects. Read `{RUN}/report/RUN.json` (the state of the run), `{RUN}/report/` (the verification of 70a, `scan-summary.md` and the other scan outputs, `load.json` when present, `fuzz-summary.md`, `runtime-errors.md` when present, and `design-review.md` of 70c), `{RUN}/tests/work/COVERAGE.md` and its reports, `{RUN}/tests/review/SUITE-REVIEW.md` (the suite review of step 45 and the test writer's answers), `{RUN}/build/feedback/FIX-ROUND.md` and `{RUN}/tests/work/reports/before-fix/` when a fix round ran (say how many failures it fixed, which it left and why, and whether a fix broke a scenario that passed before), and from the build: `{RUN}/build/work/TRACEABILITY.md`, `DEVIATIONS.md`, `REUSE.md`, `QUALITY.md`, `BUILD-LOG.md` and its coverage report. Read no code beyond what you need to explain a failure.

Do not write any file. Return the full report as markdown in your answer, starting with a `# ` title line; the orchestrator saves it as `{RUN}/report/REPORT.md`. The report has these sections:

1. **In short:** what was built, how it scored, what it means.
2. **Results:** scenarios passed and failed, per feature and per tag kind; criteria covered and passing; decisions covered and passing. Always give three numbers: passed, failed, not run, out of the total (for example "212 passed, 3 failed, 10 not run, of 225"). Never write "N of M" for scenarios that did not fail: a reader takes it as passed (Off-boarding run 1 was quoted as 222 of 225 API scenarios passing, while 212 passed).
3. **Failures:** each failing scenario with its cause; then each fuzz finding (`fuzz-summary.md`) with its cause: a build bug, a contract problem in the OpenAPI, or a decision the fuzz list misses (say when step 45 flagged the scenario and the test writer kept it): the build differs from a decision (a build bug), the suite misreads a decision (a test bug), or the decision is ambiguous (a spec gap: name the question for the owner). A failure the build could have avoided by reading an input it had (a published contract under `specs/reference/`, a decision) is a reading gap, not a spec gap: say so. Then the runtime errors (`runtime-errors.md`), one line per error and per repeated warning: caused by a test on purpose (name the scenario), a build bug that no test caught (a candidate regression), or unknown. Never call one harmless without the scenario or the code that explains it. Say it when a log was only partly read.
4. **Traceability:** the share of live criteria with a passing scenario, with a scenario at all, and with code according to the build's traceability; the criteria with nothing.
5. **Quality of the build:** a table of the quality targets (`Q` decisions) with target, measured value (from `load.json` and the other reports) and verdict, or why not measured (`NFR-13`); reuse (`REUSE.md` and the 70c verdicts on `REUSE-`); the main 70c findings and disagreements; own test coverage, mutation score if measured, deviations from the rules (with the rule ids), scan results: HIGH and CRITICAL counts per target from `scan-summary.md`, set against what the build's `SECURITY-SCAN.md` says it fixed or accepted.
6. **Technology stack:** the result of `report/stack.md` (from `check_stack.py`, against the project's technology stack): matches, or each check that does not, with the decision that allows it if there is one. Whether a mismatch blocks is in `acceptance.md` (by default the stack check is observed, not blocking). **Stability:** name every unstable scenario from `verification.md` (its result changed in the second run; it counts as failed) and say per scenario whether the test or the build is the likely cause. **Acceptance:** start with the verdict of `acceptance.md` as it stands (GOOD ENOUGH, NOT GOOD ENOUGH or CANNOT VERIFY) and its table, and repeat its "cannot verify" line when it has one; never soften it, never make it stricter. Then the known issues, each sorted as build bug, test bug, spec gap or environment, with a severity for each build bug. **Regressions:** Then, from the verification, the regression scenarios passed, failed and not run; name every REG id that failed (a bug that came back) and every REG id without a scenario. Then list the build bugs of section 3 that are not yet in the register, each with the failing scenario and the right behaviour, as candidate regressions.
7. **New spec gaps:** from the build log and the failures, the questions for the owners that steps 20 to 30 did not raise. Number them; they go back into step 30 as findings `R-nnn` (see the brief of step 30).
8. **Compared with earlier runs,** if `RUN.json` or the project names one.

Cite scenario names, criterion ids, decision ids and rule ids. Do not judge the people who wrote the specs. Plain English, short sentences, no em-dashes or en-dashes. After the report, add a line `=== SUMMARY ===` and a summary for the orchestrator in under 200 words.

---
