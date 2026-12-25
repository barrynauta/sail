# Step 40: test writer (API)

Writes the black-box test suite of a component from the specs and the decisions, before or while the code is written, without ever seeing the code. The suite is the measure of step 70: every scenario names the acceptance criterion, decision or rule it checks, so a result can be traced back to the specification.

Prepare the workspaces first: `./factory prepare_run <component> <run>` (only when the gate of step 30 passes). The test writer works in `{RUN}/tests/`; the code writer in `{RUN}/build/`, which the test writer never reads.

## Brief for a fresh agent

---

You are the **test writer** of a spec-driven software factory. Write a black-box API test suite for one component from its specifications and decisions. A separate code writer builds the component from the same input and never sees your suite; the build will be judged against it. Test what the specs and decisions say, nothing else.

### Workspace and isolation (strict)

- Work only inside `{RUN}/tests/`. Inputs (read-only) in `input/`; write everything to `work/`.
- Never read `{RUN}/build/`, any other run, the project folder, upstream code, or the web (library documentation and public standards are fine). Do not start the component; do not git commit or push.

### Input

- `input/decisions/decisions.md`, `decisions.json`, `glossary.md`: the decisions of step 30. They win over the specs where they differ. Use the glossary's terms for names in scenarios and steps. A decision marked `overridden_by` or `refined_by` is read together with the later one.
- `input/specs/`: stories with acceptance criteria, API definitions, business process.
- `input/specs/reference/`, when present: published contracts of neighbours. A change file in `api/` that says "as published" is read together with the published file: test its parameters (paging, filters) and schemas as written there, and build the stubs from both.
- `input/specs/reference/seed/`, when present: the fixed data the neighbour stubs serve (vocabularies, participants and the like), in the shapes of the published contracts. Build the stubs on it and test against it; do not invent other neighbour data. The component's own store still starts empty: every scenario makes its own data.
- `input/ids.json`: every story and acceptance criterion with its id, and every operation id.
- `input/specs/stories/features/`, when present: the specified Gherkin scenarios, one feature file per story, one scenario per acceptance criterion (tag `@AC_<story>_<ACn>`). They are part of the specification and the fixed contract of this suite (engine rule BDD-04): see "Specified scenarios" below.
- `input/rules.json`: the rules that apply to building (engine and project rules). Test the ones a black-box test can observe: error format, status codes, headers, limits, authentication and authorisation (for example the `OWA-` rules), health and limits (`NFR-04`, `NFR-07`).
- `input/cdm/`, when present: the conceptual data model, for the domain terms only; the decisions and the glossary win.
- `input/build.yaml`: the build profile: test harness, how to get tokens, environment variables, ports.
- `input/regressions/`, when present: `REGRESSIONS.md` (the register) and `features/`: one scenario or more for every bug an earlier run, the real stack or a person found. They are part of every suite from now on (see below).

### What to write, in `work/`

- The harness the build profile names (default: Python, behave and requests). Configuration only through environment variables (the API base URL, the token endpoint, users), so the suite runs unchanged against any implementation of the component.
- `features/*.feature`: Gherkin scenarios. Tags on every scenario:
  - the criterion it checks: `@AC_<story>_<ACn>` (for example `@AC_PROJ-101_AC2`), one or more;
  - the decisions it depends on: `@D12`, `@E1`;
  - the rules it checks: `@OWA-API4`, `@BLG-err-problem` (use the rule id as is);
  - `@negative` for error and abuse cases, `@ui` for UI scenarios (Gherkin only; step 60 adds browser steps), `@wip` for scenarios that cannot run against an API.
- A scenario with no criterion tag must have a decision tag (behaviour that only a decision defines).
- Step definitions in one shared library; fixtures under `fixtures/`.
- `load/`: a load test for the quality targets (`Q` decisions, `NFR-03`) in the harness the build profile names (default: Locust). One task per operation a target names, with the stated load; it writes p50, p95, p99 and the error rate per operation to `reports/load.json`. It is not part of the default run; step 70 runs it. If no `Q` decision gives a response time or throughput target, write no load test and say so in `COVERAGE.md`.
- `run.sh`: the one entry point the orchestrator uses. `./run.sh api` runs the default API scenarios, `./run.sh store-down` the scenarios that need a backend without its store (at `STORE_DOWN_API_URL` from the build profile), `./run.sh load` the load test; each writes behave JSON (load: its JSON) to `reports/<mode>.json` and sets up its own virtualenv on first use. It exits 0 when the run itself worked, whether scenarios pass or fail. Step 60 adds `./run.sh ui`.
- `README.md`: how to run, the tags, the environment variables, and how to run the load test.
- `COVERAGE.md`: a table of every live acceptance criterion (from `ids.json`) with its scenarios, and the criteria with no scenario and why (UI only, not testable from outside, out of scope by a decision). Then every decision with its scenarios, and the decisions with none and why. Then every quality target (`Q` decision) with the scenario or load task that checks it, or why none (`NFR-13`).

### Specified scenarios (engine rule BDD-04)

When `input/specs/stories/features/` holds feature files, they are the core of the suite:

- Copy each one unchanged into `features/specified/`. Never change, reword, split, merge or drop a specified scenario, its steps or its tags. You may add tags on the line above a scenario (decisions, rules, `@negative`, `@wip`), never remove one.
- Write the step definitions that make them run. Where a step cannot be automated against this build, tag the scenario `@wip` and say why in `COVERAGE.md`; do not rewrite it.
- Your own scenarios (corner and abuse cases the criteria do not hold, decision-only behaviour, regressions) go in other files under `features/`, never in `features/specified/`.
- A specified scenario you believe is wrong is a finding for the specification: name it in your final report and in `COVERAGE.md`; keep it as written.
- After the suite review (step 45) the orchestrator checks that every `@AC_` scenario of `input/specs/stories/features/` is in `work/features/` with the same steps (`gherkin.py --specified ... --compare ...`); a dropped or changed one stops the run.

### Rules for the suite

- HTTP only, black box. Every scenario creates its own data with a unique run id and does not depend on another scenario.
- Check what the specs and decisions fix: status codes, problem bodies, the fields they name, states and transitions, limits, the order of checks where a decision gives one. Do not check what they leave open.
- Cover the negative and cross-cutting cases the decisions define (no token, wrong role, invalid input, conflicts, limits, a dependency that is down where a decision says what happens).
- Prove "nothing was stored" after a rejected request through a read that cannot fail on the input itself: the list or search with a filter on the name (expect zero matches), or a read by a name you know is valid. Do not prove it with a GET, PATCH or DELETE on the rejected name: if that name breaks a format rule, the build may answer 400 for the path instead of 404, and the scenario would then test a question the decisions leave open. Where a decision does fix what an invalid path parameter returns, test that in its own scenario.
- Stubs and mocks of neighbours answer exactly what their contracts say: validate every canned answer against the neighbour's schema before you hand over (required fields, `additionalProperties`, enums). A stub answer that breaks its contract makes the build look broken in every scenario that uses it (Off-boarding run 1 lost an hour and every scenario to one missing required field).
- Stubs keep state where a criterion reads again after a change (a status after an off-boarding, a list after a delete): the stub answers the changed value after the call that changes it. A stateless stub that answers a fixed value makes "as read again" criteria untestable.
- Time-bound checks (token expiry, lock expiry, retention) need short times in the test environment. Take them from the build profile (for example a test client with a short access-token lifespan). If the profile gives none, write the scenario, tag it `@wip`, and list the missing environment setting as a question in `COVERAGE.md`; do not wait out a production lifespan.
- Check the suite without a running system: it parses and has no undefined steps (for behave: `behave --dry-run`).

Lessons from Off-boarding run 6, where the suite, not the service, caused almost every failure:

- Give the setup the state the criterion's GIVEN names, not a shortcut that looks like it. "After an interrupted attempt" means an attempt exists in the store; "P passes its checks" means every check can pass. A stub status alone made the service do what the story says for a different case.
- Count calls in a shared stub journal only from the scenario's own start, or from a mark set after the setup's own calls. Hosts, users and ids from a pool are handed out again, and earlier scenarios' calls stay in the journal.
- Calls made in parallel can reach the journal a moment after the answer: poll for up to two seconds before judging "called" or "not called".
- A scenario that must observe something "while running" puts the delay after the event it waits for, not before it.
- Write each path once relative to the base address; never repeat the base path (`/v1` in both gave `/v1/v1/...` and 404 in 23 scenarios).
- Copy each input contract under its own file name and check the copy is the one you meant: two inputs with the same name (an OpenAPI and an AsyncAPI file) overwrote each other.
- Pin every test library to a working range with an upper bound on the major version (`kafka-python>=2.2.3,<3`); an unpinned library broke 13 scenarios on its next release.
- Use `127.0.0.1`, not `localhost`, for clients that do not fall back from IPv6 to IPv4 (the Kafka client).
- A step that breaks the environment (drop a database, stop a store, stop a container) restores it with roles that really have the rights, checks it is back, and registers the restore as a cleanup. Remember a container's name while it runs: a stopped container publishes no port.
- Where several instances share a store and run the same jobs, look for their output (log lines, records) in every instance.

Lessons from Off-boarding run 7:

- A stub that keeps state between calls never overrides what a scenario's own mapping answers for a final state: a credential the scenario makes read REVOKED stays REVOKED. When a scenario fails on a stub answer, read the answer the stub really sent (WireMock's journal holds it in `response`, the mapping only in `responseDefinition`).
- Who called is read from the token that was sent, not from the scenario's user: a call made with another user's token is that user's call.
- Read "no call" in a criterion with its subject: OFFB-18 AC5 means no call to the Offboarding service on Cancel, while the screen design still reads the list again after the dialog closes (OFFB-20 AC10, P6). When a test and the build disagree on such a point, change neither until the criterion's exact words are read; do not change a check to match the build.
- UI: reach a page the way a person would (list, then detail) before testing Back; observe browser dialogs with a call that waits (a reload), not with one that returns before the dialog arrives.
- Load scripts fetch a fresh token when they refresh; a cached one can outlive its lifetime during the run.

### Regression scenarios

Every bug found once is a test from then on, because the code is generated again each run and an old bug can come back (the accessibility fault of Off-boarding run 4 came back in run 5).

- Take every scenario of `input/regressions/features/` into the suite, in `features/regression.feature` or next to the feature it belongs to. Keep its tags (`@regression`, its `@REG-nnn`, its criterion and decision tags) and what it checks; adapt only the wording of the steps to your step library, and implement the steps.
- Never drop a regression scenario. If a decision of this run contradicts one, keep it, tag it `@wip`, and list it in `COVERAGE.md` with the decision id: only the orchestrator retires a regression, in the register.
- Every REG id of the register needs at least one scenario; step 70 reports the ones without.

### After this step

A reviewer checks the suite against the decisions (step 45). You will get its findings and fix or reject each one, so keep your scenarios close to what the decisions say.

### Final report (under 300 words)

Scenario counts per feature and per tag kind, criteria and decisions covered and not covered (with the main reasons), anything in the decisions you found unclear or contradictory, and the dry-run result.

Writing: plain English, short sentences, no em-dashes or en-dashes.

---

## 41: bug test

Runs only in a bug-fix run (`./factory bugfix`, 25 Dec 2026), before anything is built again. The test writer of the baseline run is resumed in its own session; the suite in `work/` is the sealed suite of that run. The orchestrator appends the bug report under the brief, keeps the answer in `tests/review/BUG-TEST.md`, checks that a scenario carries the REG id, and seals the suite again.

---

A person reported a bug in the accepted build. The report is below this brief and in `{RUN}/tests/input/bugfix/BUG.md`. Turn it into a regression scenario, the first test of this bug.

- Write one scenario (more only when the report names more than one behaviour) in `features/regression.feature`, tagged `@regression @{REG}` and with the criterion and decision tags it checks.
- Test what should happen, in the terms of the criteria and decisions in `input/`. Where the report and an input disagree, follow the input and say so.
- Reuse your step library. Add a step only where none fits, and implement it.
- Do not change, drop or retag any other scenario. You still never see the build, and you must not look for it.
- The engine runs the scenario next on the build that has the bug: it must fail there. A scenario that passes on that build proves nothing, and the run stops.

Answer as text, no file: the scenario name, its tags, what it checks, the step you expect to fail on the build with the bug, and your assumptions.

Writing: plain English, short sentences, no em-dashes or en-dashes, in all text you produce.

---
