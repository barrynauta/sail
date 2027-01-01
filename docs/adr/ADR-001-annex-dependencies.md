# Annex to ADR-001: what depends on Claude Code

Read in the engine at commit 6da20cf on 1 January 2027. `run.py` is `pipeline/run.py`. Found by reading; no run was started. Facts about Codex come from its documentation, its source at 0.180.0, and a few local checks with an older version (0.133.0-alpha.1) without a login or a model call.

## 1. What was assumed, and what the code says

| Assumed | Result |
|---|---|
| Roles and tiers already choose a model | **Right.** `routing.py:31-46`, `model-routing.yaml:23-37`. No field chooses a runtime; `agents.command` (`run.py:369`) holds for the whole run |
| Every agent starts through `claude -p`, so only Anthropic and Ollama work | **Partly.** True for steps 40 to 70 (`run.py:349-414`). Bedrock and Vertex work too (`ai_risk.py:120-129`). A second path calls Ollama directly: `collect_stories.py:132-140`, `retro_docs.py:77-85`, `retro_model.py:49`. It uses neither the routing nor the AI risk check |
| Some roles have no engine agent | **Right.** Without: extract, validate_specs, author, augment, decisions, security, documentation. With: code_backend, code_ui, tests_api, tests_ui, review_suite, review_design, report |
| `run.py` is a plain script that relies on Claude Code | **Right.** All of it sits in `agent()` (349-414), `deny_rules()` (312-329) and the constants at 157-185 |
| `spec-lifecycle` is a skill in which an LLM leads | **Right.** `SKILL.md:147`. Its scripts, agent briefs and templates name no runtime; only lines 129-148 and 159-167 do |
| Independence goes from warn to enforce next cycle | **Right as a plan.** `model-routing.yaml:18-21`. No date, and no code that changes it |
| Five pairs share one family | **Wrong: 8.** tests_api and tests_ui, each with code_backend and code_ui; review_suite with tests_api and tests_ui; review_design with code_backend and code_ui. Without `split_code` five are real, but the check counts 8 |

## 2. Flags (`run.py`)

| Flag | Line | For |
|---|---|---|
| `-p`, `--output-format json` | 369 | no person, one JSON object |
| `--permission-mode acceptEdits`, `--allowedTools` | 370-371 | no questions. A list of what needs no question, not a limit |
| `--settings` with `disableAllHooks` and `permissions.deny` | 368, 372 | no hooks of the user; the deny rules |
| `--strict-mcp-config`, `--mcp-config` | 375 | no MCP servers of the user |
| `--disable-slash-commands`, `--setting-sources project,local` | 379, 382 | no skills or settings of the user |
| `--add-dir`, `--model`, `--max-budget-usd`, `--resume` | 383-390 | folders, model, cost limit, second round |

## 3. Environment

| Variable | Where | For |
|---|---|---|
| `CLAUDE_CODE_DISABLE_CLAUDE_MDS`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY` | `run.py:183` | no personal instructions or memories |
| `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` | `run.py:181` | helpers in the background are not cut off |
| `ANTHROPIC_*`, `CLAUDE_CODE_OAUTH_TOKEN`, cloud keys with Bedrock or Vertex | `clean_env.py:35-37` | kept for agents, removed for the rest |
| `CLAUDE_CODE_USE_BEDROCK`, `CLAUDE_CODE_USE_VERTEX` | `ai_risk.py:124-127` | decide the provider |
| `agents.env`, `agents.runtimes.<provider>.env` | `run.py:363-366` | point Claude Code at another server |

## 4. Permissions and isolation

- Deny rules in the form `Read(//path/**)`, also for Edit, Write, Glob and Grep: the other workspaces, other runs, the project folder, `deny_paths` and the held-out checks. The engine folder may be read, not changed (`run.py:312-329`).
- There is no sandbox. A shell command can read a denied path (`run.py:81-83`).
- Run folders that start with `_` are not denied (`run.py:316`).
- `forbid_tools` names Claude Code's web tools and is compared only with `allowed_tools` (`ai_risk.py:223-226`). A `curl` in the shell passes.
- The suite reviewer has the rights of a writer (`run.py:640`). Only its brief says that it changes nothing.

## 5. Sessions

Resumed: `bug_test_41`, `bug_fix_56`, `review_45a_again`, `fix_45b`, `fix_55`, `fix_55_ui` and the second try of `report_70b`. A missing id silently starts a fresh session (`run.py:389`). Patch runs take up the session of the base run from another folder (`baseline.py:18, 62`).

## 6. Output, usage and errors

- Read from the JSON: `result`, `total_cost_usd`, `usage`, `num_turns`, `session_id`, `is_error` (`run.py:402-406`).
- The model in `RUN.json` is the one that was asked for, or `default` (`run.py:404`). What ran is not recorded.
- Tokens are added up by Anthropic's names, with cached input next to input (`runlog.py`). Codex counts cached tokens inside the input, so the same sum would count twice.
- A missing cost is shown as a bill of Ollama (`effort.py:99`, `benchmark.py:200-219`).
- Helpers that were cut off are found by an English sentence on stderr (`run.py:182, 409`).
- There is no time limit on an agent, no retry, and nothing that knows a rate limit (`run.py:397`).

## 7. Seals

| Seal | Depends on Claude Code |
|---|---|
| Suite: a checksum per file (`run.py:753-806`) | no |
| Engine: briefs, scripts, skills, rules (`run.py:809-890`) | no |
| Agent configuration left in a run folder (`run.py:157-158, 849-860`) | **yes.** Knows `CLAUDE.md`, `CLAUDE.local.md`, `.mcp.json` and `.claude/`. Not `AGENTS.md`, `.codex/`, `.agents/` or `.vibe/` |

## 8. Skills, briefs, hooks

- `skills/spec-lifecycle/SKILL.md:129-148`: the Agent tool, `subagent_type`, SendMessage, model names. Lines 159-167: the folder for skills.
- The factory briefs are neutral in their words. They assume a shell, editing of files, one complete final answer, and for steps 60 and 70c a model that can read pictures.
- `check_input.py:43-47` looks for text that addresses "claude", "gpt", "gemini" or "mistral". Not "codex".
- No hooks in the repository.

## 9. Tests

- No made-up `claude` program. Tests replace `subprocess.run` and return JSON in Claude Code's form: `test_run_controls.py:120-189`, `test_clean_env.py:47-67`.
- Names of Claude Code in `test_routing.py`, `test_ai_risk.py`, `test_run_controls.py`, `test_benchmark.py`, `test_status.py`.
- **No test shows that an agent cannot read a forbidden file or change a sealed one.** There is no test of `deny_rules`, `seal` or `check_seal`, and none that starts a real agent.

## 10. Names in text and programs

- `ai-risk.yaml:90` and `model-routing.yaml:41`: an empty model name counts as Anthropic.
- `ai-risk.yaml:94`: each `mistral*` or `devstral*` name counts as the Commission's own service.
- `ai_risk.py:120-129`: a command that is not named `claude` has no provider, so the gate refuses it. `ai_risk.py:259`: the acknowledgement always names Claude Code.
- `workflow.py:32-33`, `workflows.yaml`: "agent" means Claude Code.
- `status.py`, `effort.py`, `benchmark.py` and `apps/sail-status`: cost in USD.
- `README.md`, `docs/models.md` (with the old number of five pairs), `docs/pipeline.md`, `docs/requirements.md`, `docs/skills.md`, `docs/governance.md`.

## 11. Codex: what was asked, and what is known

| Question | Answer | Sure? |
|---|---|---|
| `codex exec` | prompt as argument or on stdin; final answer on stdout and with `-o`; exit code 0 or 1; no time limit of its own; wants a git repository unless `--skip-git-repo-check` | documentation and source |
| `--json` | one event per line: `thread.started` with the id, `turn.completed` with usage, `turn.failed`, `error` | source |
| Tokens and cost | input, cached input, output and reasoning. No cost | source |
| Model that answered | not stated. Only a mismatch is reported | source |
| `--sandbox` | `read-only` and `workspace-write` limit writing and the network, and let the agent read the whole disk | documentation, tried locally |
| Blocking files | a permission profile with `deny`, enforced by macOS, also for commands. Called beta in the documentation | documentation; tried locally on the old version |
| Is the block safe? | not in the old version: a renamed folder opened a denied file, and below `/tmp` the rules did not hold. The release notes name fixes in 0.149.0 and 0.156.0 | **fixes not tried** |
| `--ignore-user-config` | leaves out `config.toml` only. The global `AGENTS.md` and personal skills still load | source, skills tried locally |
| `--ignore-rules` | leaves out the rules for commands, nothing else | documentation |
| `AGENTS.md` | the global one, and from the git root down to the working folder. `project_doc_max_bytes=0` stops the project files, not the global one. `CLAUDE.md` is not loaded | documentation, tried locally |
| `resume` | `codex exec resume <id>`. Folder, permissions and model carry over in recent versions | documentation, releases |
| `--output-schema` | a strict JSON schema for the final answer; also with resume | source. **With tools: not verified** |
| Login | a ChatGPT login works for `codex exec`. A key in `CODEX_API_KEY` wins over it, so it must be removed. Each `CODEX_HOME` needs its own login | documentation, source |
| A retired model | Codex may switch to a newer one by itself | documentation. **The exact message: not verified** |

Not verified, and settled by the conformance test: that the block holds in a real run, for the built-in tools, and after a resume; and that a profile given on the command line works together with `--ignore-user-config`.
