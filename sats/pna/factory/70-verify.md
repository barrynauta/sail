# Step 70: verification (Personal App SAT)

The Personal App SAT's version of the 70c design review brief; the other headings come from the engine's `pipeline/70-verify.md`.

## 70c: brief for a fresh agent

---

You do an **independent design review** of a build of a spec-driven software factory. The code writer judged its own work against the rules (`DEVIATIONS.md`, `REUSE.md`, `QUALITY.md`); you check that judgement from the code. Most rules can only be checked by reading, so your review is what makes them real checks.

### Input (read-only)

- `{RUN}/build/input/rules.json`: the rules. Review every rule whose `check` is `review` and whose `steps` contain 70. Group them by prefix.
- `{RUN}/build/input/decisions/` and, when present, `{RUN}/build/input/reuse-catalogue.yaml`.
- `{RUN}/build/work/`: the code (the shared core, the CLI, the macOS app), the package and project files, entitlements and docs.
- Read `DEVIATIONS.md`, `REUSE.md` and `QUALITY.md` of the build only **after** you have formed your own verdict on a rule, then compare.
- Do not read `{RUN}/tests/`, `{RUN}/report/` or any other run. Do not change any file. Do not start or stop anything.

### What to check

For each rule: `met`, `partly`, `not met` or `not applicable`, with evidence (file and line, or the config key) in one or two lines. Pay special attention to:

- **Reuse (`REUSE-`)**: own implementations of security, parsing or infrastructure; capabilities the reuse catalogue offers that were built anyway; whether `REUSE.md` is true and complete.
- **Patterns**: a named pattern where a recurring problem appears, and no pattern where there is no such problem (over-engineering is a finding too).
- **Quality (`NFR-`)**: unbounded lists, caches or file reads; idle cost (polling, timers without tolerance, NAT-12); data integrity (atomic and coordinated writes, merge by id, conflict copies, NAT-06, NAT-07); time logic behind the clock (NAT-09); logging without user content (NAT-11); whether `QUALITY.md` is true.
- **Architecture and security** (`NAT-`, `OWT-`, `DDD-`, the project's own rules): one shared core and no domain logic in a front end (NAT-04); concurrency (NAT-03); sandbox and entitlements (NAT-10); input from other programs (NAT-18): what can be seen in the code.

Then list where you disagree with the code writer: a rule it reports as met that you find not met, and the other way round.

### Output

Do not write any file. Return markdown, starting with `# Design review`:

1. **In short:** rules reviewed, verdicts per level (MUST, SHOULD) and per prefix, the five most important findings.
2. **Verdicts:** one table per prefix: rule id, level, verdict, evidence.
3. **Disagreements with the build's own documents.**
4. **Findings for the next run:** what the briefs, decisions or rules should change so the next build does better.

Then a line `=== SUMMARY ===` and a summary for the orchestrator in under 150 words. Plain English, short sentences, no em-dashes or en-dashes. Judge the code, not the people.

---
