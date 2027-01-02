# Models: routing, swaps and the benchmark

Back to the [README](../README.md).

## Model routing: which model does which job

Since 17 Dec 2026 every agent call belongs to a role ([`guidelines/model-routing.yaml`](../guidelines/model-routing.yaml), [`pipeline/routing.py`](../pipeline/routing.py)): extract, validate_specs, author, augment, decisions, code_backend, code_ui, tests_api, tests_ui, review_suite, review_design, security, documentation, trial_install, report. Each role has a tier (light, standard, heavy). The model of a call is, first match wins: `agents.models.<label>` (the old per-step setting), `agents.roles.<role>.model`, `agents.tiers.<tier>`, `agents.model`. The routing file names no model, so a run without a routing choice behaves as before.

The provider follows from the model name (`models` in `guidelines/ai-risk.yaml`), so one run can mix providers; the AI risk check covers every model a role resolves to, and `agents.runtimes.<provider>.env` holds what the command line needs to reach a provider other than the run's. `RUN.json` records per role the model, who set it and the model family; each agent record names its role and provider.

Independence: tests and reviews must run on another model family than the code they judge (`independent_of`). The check warns this cycle (`independence: warn`) and stops the run from the next cycle on (`enforce`). Today every role runs on the same family, so it lists five pairs. `python3 pipeline/routing.py <component>` prints the role table and the check. Roles without an engine agent yet (extract, author, security, documentation, trial_install, ...) are listed so a project can already choose their model; the agents follow. Agents run through the Claude Code command line, so a model outside Anthropic and Ollama needs another runtime first. Tests: [`pipeline/test_routing.py`](../pipeline/test_routing.py).

Split code writer (`agents.split_code: true`, off by default, for the next cycle): step 50 becomes two agents in the same workspace. The backend writer builds everything but the UI and leaves `work/UI-HANDOVER.md`; then the UI writer builds `work/ui/` on the running backend and may touch the compose file and `stack.sh images` only. The test writer still runs next to them. In the fix round the backend writer goes first; the UI writer then gets the failed UI scenarios and the backend writer's answer, in its own session. Roles `code_backend` (labels `write_code`, `fix_55`) and `code_ui` (`write_ui`, `fix_55_ui`), so each can get its own model. Brief sections: the `split` headings in [`pipeline/50-code-writer.md`](../pipeline/50-code-writer.md).

### Another model for one step (11 December 2026)

Every agent step runs through the Claude Code CLI, so a step can run on another model by pointing that CLI elsewhere. `./factory run <component> <run> --agents F.yaml` lays an agents section over `build.yaml` for one run: the model per step, the provider and the environment for the CLI. Three providers are known to the AI risk check (`guidelines/ai-risk.yaml`): Anthropic, `ollama-local` (a model on this machine, nothing leaves it) and `ollama-cloud` (open-weight models on Ollama Cloud, called as `ollama-cloud/<model>:cloud` through the local Ollama daemon). Ollama Cloud runs outside the EU, so it gets **public material only**: Simpl's stories and specs are public, internal mails and documents are not. Its cost is left to Ollama's billing; the run records the tokens per step.

The test is a swap of one student, not of the exam: in an off-boarding run, DeepSeek V4 Pro writes the code and the tests stay those of run 7, unchanged and sealed, so the score compares with Claude's directly. Anything a person changes in that code is written down in the run's `HAND-FIXES.md` and counts against the model. Results: DeepSeek V4 Pro is NOT GOOD ENOUGH after two fix rounds (156 of 208 criteria pass, 75 %; held-out 53 of 54; one hand fix); Mistral stopped after its first fix round (37 of 208).

### Model benchmark as a routine (18 December 2026)

[`benchmark.py`](../pipeline/benchmark.py) turns the swap above into a repeatable run with a table. The project's `benchmark.yaml` names the exam (a GOOD ENOUGH run whose sealed suite never changes, today Off-boarding run 7), the role that is swapped (the code writer) and the contenders (an agents overlay each). `./factory benchmark run <contender>` copies the exam's suite into a new run `bench-<contender>-<date>`, checks that it is identical to the exam, seals it, and lets only the code writer work: no test writer, no suite review, no UI writer. It then runs the steps that decide the score (stack, suites, one fix round, verify) and the held-out checks, and stops a contender that runs longer than `max_hours`. `./factory benchmark table` writes `benchmark.md` in the project: code by, verdict, criteria passed, held-out, hours, cost and hand fixes per run, with the exam as the reference row and the earlier hand-made swaps included. `local_only: true` (the default) refuses any contender that is not a local model, so a benchmark costs no credits and nothing leaves the machine. `./factory benchmark run --due --yes` picks the contender whose last run is oldest, once `every_days` have passed; [`benchmark.plist.example`](../pipeline/benchmark.plist.example) is a schedule for it, not installed.

The table today:

| Run | Code by | Verdict | Criteria passed | Held-out | Hours | Cost USD |
|---|---|---|---|---|---|---|
| run7 (exam) | Claude (default) | GOOD ENOUGH | 208 of 208 | 54 of 54 | 3.3 | 24.63 |
| deepseek-b1 | DeepSeek V4 Pro, Ollama Cloud | NOT GOOD ENOUGH | 156 of 208 | 53 of 54 | 5.4 | billed by Ollama |
| mistral-b1 | Mistral Large 4, Ollama Cloud | NOT GOOD ENOUGH | 37 of 208 | 7 of 54 (auth broken) | 10.7 | billed by Ollama |
