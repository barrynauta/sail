#!/usr/bin/env python3
"""Run steps 40 to 70 of one build run with one command: the orchestrator.

  ./factory run <component> <run>                 every step, in order
  ./factory run <component> <run> --from fuzz     resume from a step (earlier steps must be done)
  ./factory run <component> <run> --only scans    one step (or a comma-separated list)
  ./factory run <component> <run> --dry-run       print the plan and the commands, change nothing
  ./factory run <component> <run> --reseal "why"  take a new suite seal after a person changed the suite
                                                  (a test bug fixed in the suite), then run the steps asked
  ./factory run <component> <run> --agents F.yaml  lay an agents section over build.yaml for this run
                                                  (a local model: provider ollama-local, model ollama/<name>,
                                                  env ANTHROPIC_BASE_URL=http://localhost:11434)

Steps (agents run headless through a runtime of pipeline/runtimes/, now the Claude Code CLI, `claude -p`):

  prepare      prepare_run.py: the two isolated workspaces (gate of step 30 must pass); then
               build/input/INTERFACES.md, every operation with its full path (interfaces.py, 13 Dec 2026)
  write        agents 40 (test writer) and 50 (code writer), in parallel
  review       agent 45a (suite review, saved as tests/review/SUITE-REVIEW.md), then 45b (the test writer
               of step 40, resumed, fixes or rejects each finding; its answer is appended)
  bug_test     only in a bug-fix run (bugfix.py, 25 Dec 2026): the test writer, resumed, turns the bug report
               into a regression scenario tagged @REG-nnn, never seeing the code; the suite is sealed again
  reproduce    only in a bug-fix run: stack.sh up on the build with the bug, the suites, and the new scenario
               must fail; when it passes the run stops (the fix would be unproven). Results in
               tests/work/reports/before-bugfix/
  bug_fix      only in a bug-fix run: the code writer, resumed, gets the bug report and how the test fails
               (never the test) and patches the build. At verify, bugfix.py judges FIX PROVEN or NOT PROVEN
               and writes report/bugfix.md and bugfix.patch
  stack        build/work/stack.sh up (the build's own start command, idempotent)
  suite        tests/work/run.sh api. Every suite run (here, ui, rerun, store_down) first restarts the stub
               services and stops when a service that ran before it stopped during it (stack_guard.py)
  ui           agent 60 (UI test writer), then tests/work/run.sh ui
  fix          one fix round when scenarios failed: agent 50 (the code writer, resumed) gets the failed
               scenarios as a bug list (name, tags, failed step, error; never the feature files), fixes the
               build or says why not, then stack.sh up and the API and UI suites again. The first results
               stay in tests/work/reports/before-fix/. Before the bug list the code writer gets the engine
               findings (13 Dec 2026, after Off-boarding run 8): the failures grouped by cause (failure_groups.py),
               the stub lint (stub_lint.py) and the outbound addresses from the code and the stub journals
               (outbound_check.py); also in report/checks/before-fix/. Semgrep and gitleaks run before and after the code
               writer (report/security/before-fix, after-fix): fix rounds can add vulnerabilities (Shukla 2025).
               Off with build.yaml tests.fix_round: false
  store_down   build/work/stack.sh store-down-up, tests/work/run.sh store-down, stack.sh store-down-down
  scans        Trivy on the build folder and on every image that stack.sh images lists; Semgrep and gitleaks on
               the build (code_scan.py); SonarQube Community Edition in a local container (sonar_scan.py, observed,
               off with security.sonar: false), compared with the scan before the fix round and with the baseline run:
               report/security.md and security.json (an observed check: new findings never block)
  fuzz         fuzz_api.py (Schemathesis against the OpenAPI, fuzz section of build.yaml)
               After suite, ui, fix, rerun and fuzz the engine reads the container logs of that time window
               (runtime_errors.py): report/runtime/<window>.json, merged at verify into report/runtime-errors.md
  load         tests/work/run.sh load, when the suite has a load test
  verify       verify.py (70a); stub lint and outbound addresses again (report/checks/final/), the observed
               check 'interfaces' in report/checks.json
  design       agent 70c (independent design review), saved as report/design-review.md
  report       agent 70b (final report), saved as report/REPORT.md
  export       copy the run into <component>/runs/<run>: no .env, keys, virtualenvs, node_modules or
               build output; home paths replaced by ~, tokens of the local test realm by [REDACTED:jwt]; stops if a secret scanner (gitleaks) finds anything

AI risk: before any step, also with --from or --only, the run checks the governance ai_risk declaration
(pipeline/ai_risk.py, guidelines/ai-risk.yaml, provisional) and stops when it does not pass; RUN.json
keeps the classification, and the report step adds an 'AI use' section with the acknowledgement line.

State: RUN.json gets a "steps" entry per step (status, start, end, seconds) and, for agents, the model,
cost in USD, turns and session id. Agent transcripts' final answers are kept in <run>/logs/.

Agent settings in project.yaml (all optional; an agents section in the component's build.yaml overrides them
per key, and its models per step):

  agents:
    command: claude                   # the Claude Code CLI
    model: ""                         # empty: the CLI default; or a model name per step under models:
    models: {write_code: "", write_tests: ""}
    split_code: false                 # true: step 50 as a backend writer, then a UI writer (roles
                                      # code_backend and code_ui), each with its own fix round
    permission_mode: acceptEdits      # the agents need to write files and run commands (build, docker)
    allowed_tools: [Bash, Read, Edit, Write, Glob, Grep]
    max_budget_usd: 0                 # per agent call; 0 = no limit
    deny_paths: []                    # extra paths no agent may read, for example upstream source code
    sandbox: true                     # reviewers and the report writer: their shell reaches their own folders
                                      # only, without network; false: as before, only the file tools are limited
    writer_sandbox: {}                # the same for the writers, e.g. {kits: [swift, python]}; default: none
    read_paths: []                    # programs under your home folder that a reviewer's shell needs (a Python, say)
    timeout_hours: 8                  # per agent call; then it is stopped with everything it started
    mcp_servers: {}                   # MCP servers an agent may use (an mcpServers map); default none: the
                                      # user's own servers and connectors are never loaded (--strict-mcp-config)

Isolation: each agent gets deny rules for the other workspace, the other runs, the project folder and
the deny_paths. For the writers these rules cover the file tools only; a shell command could still read a
denied path, so the briefs' isolation rules stay the main line, and the deny rules are a second one. The
suite review, the design review and the report change nothing, so their shell runs in a sandbox that reaches
their own folders only (1 Jan 2027). agents.writer_sandbox does the same for the writers. What a runtime really stops: ./factory conformance (conformance.py).

Suite seal (11 Dec 2026): the code writer could change the tests through its shell, and agents do edit the
tests that judge them (ImpossibleBench, METR, EvilGenie). So the engine takes a SHA-256 of every file of
tests/work after the test side is done (end of review, end of ui) and keeps it in RUN.json "suite_seal".
Before every later step, and right after the code writer's fix round, it compares: a changed, added or
removed file stops the run. Not sealed: reports*/, dot folders (.venv, .state, .ui-state, caches),
node_modules, __pycache__. A person who fixes a test bug in the suite takes a new seal with
--reseal "why"; RUN.json keeps the history. Not covered: the write step, where both writers run at the
same time; the suite review of step 45 reads the suite after it.

Engine seal (18 Dec 2026, from the AI.Backbone hardening rule "an agent cannot create another agent or change a
skill"): when the process starts, the engine takes a SHA-256 of every file that directs the agents: the briefs and
scripts (pipeline/), the skills (skills/), the rules (guidelines/ of the engine and of the project) and project.yaml.
RUN.json keeps it as "engine_seal". After every agent call and before every step it compares, and it also looks in
the run folder for agent configuration an agent could have written for the next agent (.claude/ with agents,
skills, commands or settings, CLAUDE.md, CLAUDE.local.md, .mcp.json). Either stops the run. The agents also get
Edit and Write deny rules on the engine. An engine changed by a person between two invocations (a new commit) is
fine: the seal is taken again at each start, and RUN.json keeps the history with the engine commit.

Pause points (18 Dec 2026): run.pause_after in project.yaml, overridden by run.pause_after in build.yaml, or
--pause-after STEP[,STEP] for one invocation (--pause-after none: no pauses). After such a step the run stops
cleanly, says what the expert should read, and is continued with --from <next step>. RUN.json "pauses" keeps
each pause with its time. Default: no pauses, the run goes through in one command as before.
"""
import argparse
import contextlib
import datetime
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project import CFG, ENGINE, ROOT, component_dir  # noqa: E402
import ai_risk  # noqa: E402
import routing  # noqa: E402
import code_scan  # noqa: E402
import sonar_scan  # noqa: E402
import effort  # noqa: E402
import skills_pin  # noqa: E402
import failure_groups  # noqa: E402
import replaced_refs  # noqa: E402
import local_jwts  # noqa: E402
import stack_guard  # noqa: E402
import interfaces  # noqa: E402
import runlog  # noqa: E402
import outbound_check  # noqa: E402
import runtime_errors  # noqa: E402
import runtimes  # noqa: E402
import conformance  # noqa: E402
import ui_tries  # noqa: E402
import ui_vm  # noqa: E402
import clean_env  # noqa: E402
import stub_lint  # noqa: E402

PIPE = ENGINE / "pipeline"
STEPS = ["prepare", "write", "review", "bug_test", "reproduce", "bug_fix", "stack", "suite", "ui", "fix", "rerun", "store_down", "scans", "fuzz", "load",
         "verify", "design", "report", "export"]
SEAL_AFTER = ("review", "bug_test", "ui")         # the test side is done: take the suite seal
BUG_STEPS = ("bug_test", "reproduce", "bug_fix")  # only in a bug-fix run (bugfix.py); no-ops otherwise
SEAL_CHECKED = STEPS[STEPS.index("review") + 1:]  # compare the seal before each of these
SEAL_SKIP_DIRS = ("node_modules", "__pycache__")
REVIEW_AGAIN = ("Your last answer did not contain the review itself. The orchestrator keeps only your final "
                "answer; earlier messages and sub-agent reports are lost. Return the complete review now, as the brief "
                "asks: starting with '# Suite review', the findings table with every SR-nn row, the questions, then "
                "'=== SUMMARY ===' and the summary. Do not write any file.")
# What directs the agents, sealed for the length of one process (engine seal).
ENGINE_SEALED = ("pipeline", "skills", "guidelines")
# Agent configuration that a later agent call would load from its working folder.
AGENT_CONFIG_FILES = ("CLAUDE.md", "CLAUDE.local.md", ".mcp.json")
AGENT_CONFIG_IN_DOT_CLAUDE = ("agents", "skills", "commands", "settings.json", "settings.local.json", "hooks")
WALK_SKIP = ("node_modules", ".git", ".venv", "venv", "__pycache__", "target", "dist", ".gradle", ".m2")
# Pause points: what the expert reads after each step.
PAUSE_READ = {
    "prepare": "build/input/ and tests/input/: what each writer gets",
    "write": "tests/work/ (the suite) and build/work/ (the code), before the review",
    "review": "tests/review/SUITE-REVIEW.md and tests/work/: the sealed suite, before the stack and the code are judged",
    "stack": "build/work/: the running stack",
    "suite": "tests/work/reports/: the API results before the UI tests and the fix round",
    "ui": "tests/work/reports/: API and UI results before the fix round",
    "fix": "logs/ and build/work/: what the code writer changed in its fix round",
    "rerun": "tests/work/reports/: the results after the fix round",
    "scans": "report/security.md",
    "verify": "report/: the checks and the acceptance verdict, before the design review and the report",
    "design": "report/design-review.md",
    "report": "report/REPORT.md, before the export",
}
HEADLESS = ("You run headless as one step of an automated pipeline. Nobody can answer questions: decide, "
            "note your assumptions where the brief asks for them, and finish the task. ")


def python_homes(folders):
    """The Python installations that the virtual environments of these folders (work/.venv*) were made from: a reviewer's
    dry run needs them, and they often stand under the home folder. An agent can write pyvenv.cfg, so only a folder that
    is a Python installation counts; what an agent may not read stays closed inside it too."""
    out = []
    for cfg in (c for f in folders for c in sorted(Path(f).glob("work/.venv*/pyvenv.cfg"))):
        m = re.search(r"(?m)^home\s*=\s*(.+)$", cfg.read_text(encoding="utf-8", errors="replace"))
        base = Path(m.group(1).strip()).resolve() if m else None
        if base and base.name == "bin" and any(base.glob("python3*")) and any(base.parent.glob("lib/python3*")):
            out.append(base.parent)
    return out


def writer_kit(ag):
    """What the shell of a writer may reach besides its own folders: agents.writer_sandbox, with the kits of
    guidelines/sandbox-kits.yaml filled in. None without that setting: the writers then have no sandbox."""
    want = ag.get("writer_sandbox")
    if not want:
        return None
    kits = yaml.safe_load((ENGINE / "guidelines/sandbox-kits.yaml").read_text(encoding="utf-8"))["kits"]
    unknown = [k for k in want.get("kits") or [] if k not in kits] + [
        k for k in want if k not in ("kits", "programs", "caches", "domains", "services", "outside", "env")]
    if unknown:
        raise ValueError(f"agents.writer_sandbox: unknown {', '.join(unknown)} (kits: {', '.join(kits)})")
    out = {"programs": [], "caches": [], "domains": [], "services": [], "outside": [], "env": {}}
    for part in [*(kits[k] for k in want.get("kits") or []), want]:
        for k in ("programs", "caches", "domains", "services", "outside"):
            out[k] += part.get(k) or []
        out["env"].update({k: str(v) for k, v in (part.get("env") or {}).items()})
        if part.get("shims"):
            out["programs"].append(str(PIPE / "shims"))
            out["shims"] = True
    temp = tempfile.gettempdir()
    if any("{MAC_TEMP}" in x for x in out["caches"]):
        temp = subprocess.run(["getconf", "DARWIN_USER_TEMP_DIR"], capture_output=True, text=True).stdout.strip() or temp
    for k in ("programs", "caches"):
        paths = [Path(x.replace("{MAC_TEMP}", temp)).expanduser() for x in out[k]]
        out[k] = [x for x in dict.fromkeys(paths) if x.exists()]
    return out


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def interface_line(n_err, scope):
    """The interfaces line of checks.json. 'not checked' when the check had nothing to read: no WireMock mappings,
    no stub journal and no neighbour contract (acceptance.py then reports it as not measured)."""
    if scope and not scope["wiremock_mappings"] and not scope["journals_read"] and not scope["neighbour_operations"]:
        return ("not checked: no WireMock mappings, no stub journal read "
                f"({scope['journals_tried']} tried) and no neighbour contract in the input")
    s = (f" (stub mappings {scope['wiremock_mappings']}, journals read {scope['journals_read']} of {scope['journals_tried']}, "
         f"neighbour operations {scope['neighbour_operations']})") if scope else ""
    return f"{n_err} errors in the stub lint and the outbound addresses (report/checks/final){s}"


# The SAT may replace a step's brief (sat.yaml factory.briefs, 20 Dec 2026): the same file name and headings,
# written for that type of solution (the Personal App SAT tests through a CLI, not over HTTP). Filled in main().
BRIEF_OVERRIDES = {}


def brief(md_file, heading):
    """The brief text under a heading: between the first two lines that are exactly '---'. The SAT's own brief
    for this file wins when it has the heading; otherwise the engine's."""
    text = None
    if md_file in BRIEF_OVERRIDES:
        own = Path(BRIEF_OVERRIDES[md_file]).read_text(encoding="utf-8")
        if ("\n" + heading) in ("\n" + own):  # a heading line, not the words in a sentence
            text = own
    if text is None:
        text = (PIPE / md_file).read_text(encoding="utf-8")
    i = ("\n" + text).index("\n" + heading)
    parts = text[i:].split("\n---\n")
    return parts[1].strip() + "\n"


class Run:
    def __init__(self, comp_name, run_name, dry, agents_file=None):
        self.comp_name, self.comp, self.dry = comp_name, component_dir(comp_name), dry
        self.prof = yaml.safe_load((self.comp / "build.yaml").read_text(encoding="utf-8"))
        if agents_file:
            # --agents FILE: an agents section laid over the component's, for one run (a local model, say),
            # without changing build.yaml. The AI risk check sees the result.
            ov = yaml.safe_load(Path(agents_file).expanduser().read_text(encoding="utf-8")) or {}
            ov = ov.get("agents", ov)
            ca = self.prof.get("agents") or {}
            self.prof["agents"] = {**ca, **ov, "models": {**(ca.get("models") or {}), **(ov.get("models") or {})}}
        runs_root = Path(CFG.get("runs", "~/src/spec-factory-runs")).expanduser()
        self.runs_root = runs_root
        self.dir = runs_root / f"{CFG.get('name', 'project').lower().replace(' ', '-')}-{comp_name}-{run_name}"
        self.name = run_name
        # Agent settings: project.yaml agents, overridden per component by an agents section in build.yaml
        # (models per step and max_budget_usd, for example a cheaper model for some steps of one run).
        pa, ca = CFG.get("agents") or {}, self.prof.get("agents") or {}
        self.ag = {**pa, **ca, "models": {**(pa.get("models") or {}), **(ca.get("models") or {})}}
        self.logs = self.dir / "logs"
        # The run log (19 Dec 2026): every step in detail in report/RUNLOG.jsonl and .md (pipeline/runlog.py).

    # ---------- state ----------
    def state(self):
        p = self.dir / "RUN.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

    def mark(self, step, **kw):
        if kw.get("status") == "running":
            self.log_step_start(step)
        if not (self.dry or not self.dir.exists()):
            st = self.state()
            st.setdefault("steps", {}).setdefault(step, {}).update(kw)
            (self.dir / "RUN.json").write_text(json.dumps(st, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        if kw.get("status") in ("done", "failed"):
            self.log_step_end(step, kw)

    # ---------- run log ----------
    @property
    def rl(self):
        if getattr(self, "_rl", None) is None:
            self._rl = runlog.RunLog(self.dir, enabled=not self.dry)
        return self._rl

    def health_now(self, when):
        seal = (self.state().get("engine_seal") or {}).get("digest") if self.dir.exists() else None
        self.rl.event("health", when=when, **runlog.health(self.dir, self.prof.get("compose_project"), seal))

    def log_step_start(self, step):
        self.rl.step = step
        self.__dict__.setdefault("_step_t0", {})[step] = time.time()
        self.rl.event("step", status="running")
        self.health_now("before")

    def log_step_end(self, step, kw):
        t0 = self.__dict__.get("_step_t0", {}).get(step, time.time())
        for item in runlog.changed_results(self.dir, t0 - 1):
            self.rl.event("result", step=step, **item)
        self.health_now("after")
        self.rl.event("step", step=step, status=kw["status"], seconds=round(time.time() - t0),
                      error=kw.get("error"))
        self.rl.render()

    def done(self, step):
        return (self.state().get("steps") or {}).get(step, {}).get("status") == "done"

    # ---------- helpers ----------
    def base_env(self, agent=False):
        """This shell's environment without the person's keys and tokens (clean_env.py, 23 Dec 2026)."""
        return clean_env.clean(keep=(self.prof.get("security") or {}).get("keep_env") or (), agent=agent)

    def sh(self, cmd, cwd=None, env=None, check=True, timeout=None):
        print(f"  $ {' '.join(map(str, cmd)) if isinstance(cmd, list) else cmd}" + (f"   (in {cwd})" if cwd else ""))
        if self.dry:
            return subprocess.CompletedProcess(cmd, 0, "", "")
        t0 = time.time()
        try:
            r = subprocess.run(cmd, cwd=cwd, env={**self.base_env(), **(env or {})}, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            self.rl.event("command", cmd=" ".join(map(str, cmd)) if isinstance(cmd, list) else str(cmd), cwd=str(cwd or ""),
                          rc="timeout", seconds=round(time.time() - t0), check=check)
            raise
        self.rl.event("command", cmd=" ".join(map(str, cmd)) if isinstance(cmd, list) else str(cmd), cwd=str(cwd or ""),
                      rc=r.returncode, seconds=round(time.time() - t0), check=check,
                      tail=((r.stdout or "")[-800:] + "\n" + (r.stderr or "")[-700:]).strip() if r.returncode else None)
        if check and r.returncode != 0:
            raise RuntimeError(f"command failed ({r.returncode}): {cmd}\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")
        return r

    def deny_paths(self, own, project_ok=False):
        """What an agent may not read or change: everything of the run except its own part, other runs, project."""
        paths = [p for p in (self.dir / "tests", self.dir / "build", self.dir / "report", self.logs) if p not in own]
        if self.runs_root.exists():
            paths += [p for p in self.runs_root.iterdir() if p.is_dir() and p != self.dir and not p.name.startswith("_")]
        paths += ([] if project_ok else [ROOT]) + [Path(x).expanduser() for x in self.ag.get("deny_paths", [])]
        # The held-out checks of verify_build.py (12 Dec 2026): no agent may read them, the report agent included.
        heldout = Path(os.environ.get("SPEC_FACTORY_HELDOUT", "~/src/spec-factory-heldout")).expanduser()
        if heldout.exists():
            paths.append(heldout)
        return paths

    def kit_env(self, kit, label):
        """The settings of a kit; its shims come first on the PATH, before those of Safe Chain."""
        env = dict(kit.get("env") or {})
        if kit.get("shims"):
            path = self.safe_chain_env(label).get("PATH") or os.environ.get("PATH", "")
            env["PATH"] = f"{PIPE / 'shims'}{os.pathsep}{path}"
        return env

    def safe_chain_env(self, label):
        """Aikido Safe Chain (17 Dec 2026): put its shims first on PATH, so every npm, npx, yarn, pnpm and pip install
        an agent runs goes through a local proxy that blocks known malware (checked against the public Aikido Intel
        list; tokenless, no build data sent). Trivy only finds known vulnerabilities after the install; this stops a
        malicious package before its install scripts run. Maven is not covered. Off with security.safe_chain: false in
        build.yaml; missing shims (safe-chain setup-ci not run) are noted, nothing stops. A mirror of the malware list
        can be set with SAFE_CHAIN_MALWARE_LIST_BASE_URL. The log goes to report/security/safe-chain-<label>.log."""
        if (self.prof.get("security") or {}).get("safe_chain") is False:
            return {}
        shims = Path(os.environ.get("SAFE_CHAIN_SHIMS", "~/.safe-chain/shims")).expanduser()
        if not (shims / "npm").exists():
            print("  Safe Chain shims not found (run: safe-chain setup-ci); installs are not checked for malware")
            return {}
        log = self.dir / "report/security" / f"safe-chain-{label}.log"
        if not self.dry:  # a dry run makes no run folder
            log.parent.mkdir(parents=True, exist_ok=True)
        return {"PATH": f"{shims}{os.pathsep}{os.environ.get('PATH', '')}", "SAFE_CHAIN_LOG_FILE": str(log)}

    def agent(self, step, label, prompt, own, resume=None, model_key=None, project_ok=False, reads_only=False):
        """One headless agent call. own: the folders it may use. reads_only: a reviewer or the report writer; it may
        change nothing, and its shell runs in a sandbox that reaches own only. Returns (text, record)."""
        # The model comes from the routing (guidelines/model-routing.yaml): label, role, tier, run default.
        role, model, source = routing.resolve(label, self.ag, routing.load_rules(), model_key)
        # A local model is named ollama/<name> for the AI risk allow-list; the CLI gets <name>. agents.env
        # points the CLI at the local server (ANTHROPIC_BASE_URL). The CLI's cost figure for a model it does
        # not know is made up: a local run records 0 and sets no budget cap. Ollama Cloud (11 Dec 2026): the
        # model is named ollama-cloud/<name>:cloud and runs through the same local daemon on Ollama's servers;
        # its cost is billed per token by Ollama (ollama.com/settings), so the record says None, not 0.
        # The provider follows from the model name, so one run can mix providers (17 Dec 2026); a model the
        # allow-list does not know keeps the run's provider (the AI risk check has refused it already).
        prov = ai_risk.model_provider(model, self.ag) or self.ag.get("provider")
        local = prov in ("ollama-local", "ollama-cloud")
        cli_model = model.split("/", 1)[1] if model.startswith(("ollama/", "ollama-cloud/")) else model
        # agents.env for the run; agents.runtimes.<provider>.env for a provider that differs from the run's.
        rt_env = (((self.ag.get("runtimes") or {}).get(prov) or {}).get("env") or {}) if prov != self.ag.get("provider") else {}
        # How a command line is told all this: pipeline/runtimes/ (1 Jan 2027).
        runtime = runtimes.DEFAULT
        # agents.sandbox: false runs them as before 1 Jan 2027, for a machine where the sandbox does not work.
        kit = None if reads_only else writer_kit(self.ag)
        strict = (reads_only or bool(kit)) and self.ag.get("sandbox") is not False
        kit = (kit if strict else None) or {}
        reads = strict and reads_only
        # A test writer in the sandbox has no virtual Mac: the engine runs its UI tries (ui_tries.py, 1 Jan 2027).
        vm = ui_vm.settings(self.prof) if strict and not reads_only and self.dir / "tests" in map(Path, own) else None
        tries = ui_tries.Tries(self.dir, self.suite_env(), vm, self.logs / "ui-tries", log=lambda s: print(s, flush=True),
                               event=lambda **kw: self.rl.event("ui_try", label=label, **kw)) if vm and not self.dry else None
        job = runtimes.Job(
            prompt=HEADLESS + prompt, write=[] if reads else list(own), strict=strict,
            read=[*own, *([ROOT] if project_ok else [])] if reads else [],
            programs=[sys.base_prefix, *python_homes(own), *self.ag.get("read_paths", []),
                      *kit.get("programs", []), *([ui_tries.CLIENT.parent] if tries else [])] if strict else [],
            caches=kit.get("caches", []), domains=kit.get("domains", []), services=kit.get("services", []),
            outside=kit.get("outside", []), timeout=float(self.ag.get("timeout_hours") or 8) * 3600,
            model=cli_model, deny=self.deny_paths(own, project_ok),
            sealed=[ENGINE],  # engine seal: no agent changes the briefs, skills, rules or scripts (it may read them)
            base_env=self.base_env(agent=True),
            env={**{k: str(v) for k, v in (self.ag.get("env") or {}).items()}, **{k: str(v) for k, v in rt_env.items()},
                 **self.safe_chain_env(label), **self.kit_env(kit, label)},
            budget_usd=0 if local else self.ag.get("max_budget_usd") or 0, settings=self.ag)
        print(f"  agent {label} in {own[0]}" + (f" (resumes {resume})" if resume else "") + (f", model {model}" if model else "")
              + (f", role {role}" if role else ""))
        if self.dry:
            return "", {}
        self.logs.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        rt = runtimes.get(runtime)
        with tries or contextlib.nullcontext():
            res = rt.resume(job, resume) if resume else rt.start(job)
        if res.error == "no_answer":
            raise RuntimeError(f"agent {label}: no JSON answer (exit {res.returncode})\n{res.detail}")
        text = res.text
        (self.logs / f"{label}.md").write_text(text, encoding="utf-8")
        rec = {"model": model or "default", "role": role, "model_set_by": source, "provider": prov,
               "cost_usd": (None if prov == "ollama-cloud" else 0.0) if local else res.cost_usd,
               "usage": res.usage_raw, "turns": res.turns,
               "seconds": round(time.time() - t0), "session_id": res.session, "is_error": res.is_error,
               # The same for every runtime: what ran, not only what was asked for.
               "runtime": runtime, "model_seen": res.model_seen, "tokens": res.usage,
               "sandbox": strict, "conformance": conformance.status(runtime, "reader" if reads else "writer-sandbox" if strict else "writer", self.ag.get("command", "claude")),
               "cost_basis": ("unknown" if prov == "ollama-cloud" else "local") if local
               else "unknown" if res.cost_usd is None else "estimate at API prices"}
        self.rl.event("agent", label=label, transcript=str((self.logs / f"{label}.md").relative_to(self.dir)), rc=res.returncode,
                      **rec)
        if res.error == "incomplete":
            raise RuntimeError(f"agent {label} ended while its helpers were still at work, their work is lost:\n{res.detail}")
        if res.error:
            kind = "" if res.error == "failed" else f" ({res.error})"
            raise RuntimeError(f"agent {label} ended with an error{kind}: {res.detail}")
        self.check_engine(f"after agent {label}")
        return text, rec

    @staticmethod
    def has_review(text):
        """A suite review answer: the title and either finding ids or an explicit 'no findings'."""
        return "# Suite review" in text and (re.search(r"\bSR-\d+", text) or re.search(r"(?i)no findings", text))

    @staticmethod
    def before_summary(text, title):
        """The document part of an agent answer: from its title line up to '=== SUMMARY ==='."""
        body = text[text.index(title):] if title in text else text
        return body.split("=== SUMMARY ===")[0].rstrip() + "\n"

    def fill(self, text):
        return text.replace("{RUN}", str(self.dir))

    # ---------- steps ----------
    def s_prepare(self):
        left = clean_env.removed(keep=(self.prof.get("security") or {}).get("keep_env") or ())
        if left:
            print(f"  not passed on to agents and builds, unless an agent's CLI needs it: {', '.join(left)} (clean_env.py)")
        self.sh([sys.executable, PIPE / "prepare_run.py", self.comp_name, self.name, "--runs", str(self.runs_root)])
        if not self.dry:
            ops = interfaces.load_ops(self.dir)
            (self.dir / "build/input/INTERFACES.md").write_text(interfaces.table_md(ops), encoding="utf-8")
            print(f"  build/input/INTERFACES.md: {len(ops)} operations, {sum(not o['own'] for o in ops)} of other services")

    def interface_checks(self, tag):
        """Stub lint and outbound addresses (static, and the stub journals when the stack is up) into
        report/checks/<tag>/. Returns (markdown for a brief, number of errors). Observed: never stops a run."""
        if self.dry:
            print(f"  stub_lint.py and outbound_check.py into report/checks/{tag}")
            return "", 0
        out = self.dir / "report/checks" / tag
        out.mkdir(parents=True, exist_ok=True)
        lint = stub_lint.lint(self.dir)
        js, tried = [], outbound_check.journal_sources(self.dir)
        for u, fmt in tried:
            try:
                js.append((u, outbound_check.fetch_source(u, fmt)))
            except Exception as e:
                print(f"  stub journal {u}: {e}", flush=True)
        ob = outbound_check.collapse(outbound_check.static(self.dir) + outbound_check.journal(self.dir, js))
        md_l = stub_lint.to_md(lint)
        md_o = outbound_check.to_md(ob, "Outbound addresses (code and configuration" + (", stub journals)" if js else ")"))
        (out / "stub-lint.md").write_text(md_l, encoding="utf-8")
        (out / "outbound.md").write_text(md_o, encoding="utf-8")
        errs = sum(f["level"] == "error" for f in lint) + sum(f["level"] == "error" for f in ob)
        # What was measured (19 Dec 2026): "0 errors" from a check that read nothing is not a result. Contract Manager
        # run 4 had no WireMock mappings, every journal request answered 404 and no neighbour had a contract.
        ops = interfaces.load_ops(self.dir)
        scope = {"wiremock_mappings": len(list(stub_lint.mapping_files(self.dir))),
                 "journals_read": len(js), "journals_tried": len(tried),
                 "neighbour_operations": sum(not o["own"] for o in ops), "own_operations": sum(o["own"] for o in ops)}
        self.if_scope = scope
        (out / "interfaces.json").write_text(json.dumps({"stub_lint": lint, "outbound": ob, "scope": scope}, indent=1, default=sorted)
                                             + "\n", encoding="utf-8")
        print(f"  interfaces ({tag}): stub lint {sum(f['level'] == 'error' for f in lint)} errors, outbound "
              f"{sum(f['level'] == 'error' for f in ob)} errors (report/checks/{tag})", flush=True)
        return md_l.replace("# Stub lint", "## Stub lint", 1) + "\n" + md_o.replace("# Outbound", "## Outbound", 1), errs

    def s_write(self):
        """Steps 40 and 50, in parallel unless agents.parallel is 1."""
        code = brief("50-code-writer.md", "## Brief for a fresh agent")
        split = self.split_code()
        if split:
            code += brief("50-code-writer.md", "## 50 split: backend writer")
        jobs = {"write_tests": (brief("40-test-writer.md", "## Brief for a fresh agent"), [self.dir / "tests"]),
                "write_code": (code, [self.dir / "build"])}
        if split:
            jobs["write_ui"] = (brief("50-code-writer.md", "## Brief for a fresh agent")
                                + brief("50-code-writer.md", "## 50 split: UI writer"), [self.dir / "build"])
        if self.suite_reused():
            print(f"  suite reused from {self.suite_reused()} (benchmark): only the code writer")
            jobs.pop("write_tests")
        if self.dry:
            for k, (b, own) in jobs.items():
                self.agent("write", k, self.fill(b), own)
            return
        import concurrent.futures as cf
        prev = (self.state().get("steps") or {}).get("write", {})
        for k in [k for k in jobs if (prev.get(k) or {}).get("is_error") is False]:
            print(f"  agent {k} finished in an earlier attempt: skipped")
            jobs.pop(k)
        ext = self.extending()
        for k, (b, own) in list(jobs.items()):
            if k == "write_ui" and "write_code" in jobs:
                continue   # the backend writer is not done: whatever is in work/ is its own
            if ext and not prev.get(k):
                jobs[k] = (b + self.extend_note(k, ext), own)   # extend.py: work/ holds the accepted build, not a partial one
            elif any((own[0] / "work").iterdir()):
                jobs[k] = (b + "\nNote: `work/` already holds a partial result of an earlier attempt of this step that was "
                               "interrupted. Check what is there, keep what is sound, and finish the task.\n", own)
        # agents.parallel: 1 runs the two writers one after the other. A local server with one slot would
        # otherwise switch between two long conversations and lose its prompt cache on every turn.
        # agents.split_code (17 Dec 2026): the UI writer starts after the backend writer, in the same workspace,
        # and builds on the backend as it stands (served OpenAPI, compose file, stack.sh, UI-HANDOVER.md).
        # The test writer still runs next to them.
        def code_chain(names):
            out = {}
            for k in names:
                b, own = jobs[k]
                _, rec = self.agent("write", k, self.fill(b), own)
                self.mark("write", **{k: rec})
                out[k] = rec
                if rec.get("is_error"):
                    break   # no UI on a backend that failed
            return out
        chain = [k for k in ("write_code", "write_ui") if k in jobs]
        with cf.ThreadPoolExecutor(int(self.ag.get("parallel", 2))) as ex:
            fut = {ex.submit(self.agent, "write", k, self.fill(b), own): k for k, (b, own) in jobs.items()
                   if k not in chain}
            if chain:
                fut[ex.submit(code_chain, chain)] = None
            for f in cf.as_completed(fut):
                if fut[f] is None:
                    f.result()
                    continue
                _, rec = f.result()
                self.mark("write", **{fut[f]: rec})

    def split_code(self):
        """agents.split_code: step 50 as a backend writer and a UI writer (off by default; next cycle)."""
        return bool(self.ag.get("split_code"))

    def bugfix(self):
        """A bug-fix run (bugfix.py): RUN.json `bugfix` with the REG id, the baseline and the report, or None."""
        return self.state().get("bugfix")

    def s_bug_test(self):
        bf = self.bugfix()
        if not bf:
            print("  not a bug-fix run: skipped")
            return
        session = ((self.state().get("steps") or {}).get("write", {}).get("write_tests") or {}).get("session_id")
        prompt = (self.fill(brief("40-test-writer.md", "## 41: bug test")).replace("{REG}", bf["id"])
                  + "\n## The bug report\n\n" + bf["report"])
        ans, rec = self.agent("bug_test", "bug_test_41", prompt, [self.dir / "tests"], resume=session,
                              model_key="write_tests")
        if self.dry:
            return
        (self.dir / "tests/review").mkdir(parents=True, exist_ok=True)
        (self.dir / "tests/review/BUG-TEST.md").write_text("# Bug test (step 41)\n\n" + ans.strip() + "\n", encoding="utf-8")
        self.mark("bug_test", bug_test_41=rec)
        tag = re.compile(r"@" + re.escape(bf["id"]) + r"\b")
        if not any(tag.search(f.read_text(encoding="utf-8")) for f in (self.dir / "tests/work").rglob("*.feature")):
            raise RuntimeError(f"no scenario tagged @{bf['id']} in tests/work after the bug test; see "
                               "tests/review/BUG-TEST.md. Resume with --from bug_test")

    def s_reproduce(self):
        bf = self.bugfix()
        if not bf:
            print("  not a bug-fix run: skipped")
            return
        import bugfix
        self.s_stack()
        rep = self.dir / "tests/work/reports"
        self.suite("api")
        st = bugfix.merged(*bugfix.read_reports(rep)) if not self.dry else {}
        if not self.dry and bugfix.reg_status(st, bf["id"]) == "missing":
            self.suite("ui")
            st = bugfix.merged(*bugfix.read_reports(rep))
        if self.dry:
            return
        keep = rep / "before-bugfix"
        if keep.exists():
            shutil.rmtree(keep)
        keep.mkdir(parents=True)
        for f in rep.glob("*.json"):
            shutil.copy(f, keep / f.name)
        found = bugfix.reg_status(st, bf["id"])
        rows = [r for r in self.failed_scenarios() if re.search(r"@" + re.escape(bf["id"]) + r"\b", r)]
        self.mark("reproduce", reg=bf["id"], result=found, failure="\n".join(rows))
        if found != "failed":
            raise RuntimeError(f"{bf['id']}: the new scenario is {found} on the build with the bug, so a fix would be "
                               "unproven. A person decides: the scenario misses the bug (fix it in the suite, then "
                               "--reseal and --from reproduce), or the bug is not in this build.")
        print(f"  {bf['id']} reproduced: the new scenario fails on the build with the bug")

    def s_bug_fix(self):
        bf = self.bugfix()
        if not bf:
            print("  not a bug-fix run: skipped")
            return
        how = (self.state().get("steps") or {}).get("reproduce", {}).get("failure") or "(dry run)"
        prompt = (self.fill(brief("50-code-writer.md", "## 56: bug fix")) + "\n## The bug report\n\n" + bf["report"]
                  + "\n## How the sealed test fails on your build\n\n" + how + "\n")
        session = ((self.state().get("steps") or {}).get("write", {}).get("write_code") or {}).get("session_id")
        ans, rec = self.agent("bug_fix", "bug_fix_56", prompt, [self.dir / "build"], resume=session,
                              model_key="write_code")
        if not self.dry:
            fb = self.dir / "build/feedback"
            fb.mkdir(parents=True, exist_ok=True)
            (fb / "BUG-FIX.md").write_text(f"# Bug fix {bf['id']} (step 56)\n\n## Given to the code writer\n\n{how}\n\n"
                                          f"## Answer of the code writer\n\n{ans.strip()}\n", encoding="utf-8")
            self.mark("bug_fix", bug_fix_56=rec)
        self.check_seal("the bug fix")

    def extending(self):
        """An extension run (extend.py) starts from an accepted build: RUN.json `extend`, or None."""
        return self.state().get("extend")

    def extend_note(self, job, ext):
        frozen = "; ".join(ext.get("frozen") or []) or "none named in build.yaml scope.frozen"
        if job == "write_tests":
            return (f"\n\n### This run extends {ext['from']} ({ext.get('verdict_of_base')})\n\n"
                    "`work/` holds the suite of that run, which passed. Keep its scenarios and steps as they are. "
                    "Add steps for the scenarios that come into scope now (input/build.yaml `scope`). Change an "
                    "existing scenario only where a decision in input/decisions changed it, and say which in COVERAGE.md.\n")
        return (f"\n\n### This run extends {ext['from']} ({ext.get('verdict_of_base')})\n\n"
                "`work/` holds the accepted build of that run. It is not a partial result: keep it, and add what the new "
                f"scope in input/build.yaml needs. Frozen parts: {frozen}. Change a frozen part only where a story in "
                "scope needs it, keep its behaviour, and list each change with the story that needs it in "
                "`work/EXTEND-NOTES.md`. Do not rewrite what works; the old scenarios run again and a regression fails them.\n")

    def suite_reused(self):
        """A benchmark run (benchmark.py) reuses a sealed suite of another run: the test side is not written again."""
        return (self.state().get("benchmark") or {}).get("tests_from")

    def s_review(self):
        if self.suite_reused():
            print(f"  suite reused from {self.suite_reused()} (benchmark): no review")
            return
        rev_dir = self.dir / "tests/review"
        if not self.dry:
            rev_dir.mkdir(parents=True, exist_ok=True)
            self.keep_suite()
        text, rec = self.agent("review", "review_45a", self.fill(brief("45-suite-review.md", "## 45a: brief")), [self.dir / "tests"],
                               reads_only=True)
        # Onboarding run 5 (10 Dec 2026): the reviewer split the work over sub-agents and answered with a closing
        # note only ("the full review is in my previous message"); 47 findings, 4 blockers, reached nobody.
        # The orchestrator keeps only the final answer, so ask once more in the same session, then stop.
        if not self.dry and not self.has_review(text):
            print("  the review answer holds no findings table: asking the reviewer for the full review", flush=True)
            text, rec2 = self.agent("review", "review_45a_again", REVIEW_AGAIN, [self.dir / "tests"],
                                    resume=rec.get("session_id"), model_key="review_45a", reads_only=True)
            rec = {**rec2, "cost_usd": (rec.get("cost_usd") or 0) + (rec2.get("cost_usd") or 0), "asked_twice": True}
            if not self.has_review(text):
                self.mark("review", review_45a=rec)
                raise RuntimeError("agent review_45a returned no review twice (no '# Suite review' with SR-nn rows "
                                   "or 'no findings'); see logs/review_45a_again.md. Resume with --from review")
        if not self.dry:
            (rev_dir / "SUITE-REVIEW.md").write_text(self.before_summary(text, "# Suite review"), encoding="utf-8")
            self.mark("review", review_45a=rec)
        session = ((self.state().get("steps") or {}).get("write", {}).get("write_tests") or {}).get("session_id")
        ans, rec = self.agent("review", "fix_45b", self.fill(brief("45-suite-review.md", "## 45b: brief")),
                              [self.dir / "tests"], resume=session, model_key="write_tests")
        if not self.dry:
            with open(rev_dir / "SUITE-REVIEW.md", "a", encoding="utf-8") as f:
                f.write("\n## Answers of the test writer (45b)\n\n" + ans.strip() + "\n")
            self.mark("review", fix_45b=rec)
            self.check_specified()

    def check_specified(self):
        """BDD-04: the suite holds every specified Gherkin scenario of the specification unchanged."""
        spec = self.dir / "tests/input/specs/stories/features"
        if not spec.is_dir() or not any(spec.rglob("*.feature")):
            return
        c = self.sh([sys.executable, ENGINE / "skills/spec-lifecycle/scripts/gherkin.py", "--specified", str(spec),
                     "--compare", str(self.dir / "tests/work/features")], check=False)
        if c.returncode != 0:
            raise RuntimeError("the suite dropped or changed specified Gherkin scenarios (BDD-04):\n"
                               f"{c.stdout[-2000:]}\nResume with --from review after the test writer restored them")

    def s_stack(self):
        self.sh(["bash", "stack.sh", "up"], cwd=self.dir / "build/work", timeout=1800)

    def suite_env(self):
        return {k: str(v) for k, v in ((self.prof.get("tests") or {}).get("environment") or {}).items()}

    def suite(self, mode, extra_env=None):
        # build.yaml tests.environment reaches the suite as real variables, not only through what the writer copied
        env = self.suite_env()
        before = self.restart_stubs(mode)
        since = runtime_errors.utc_now()
        vm = ui_vm.settings(self.prof) if mode == "ui" else None
        if mode == "ui" and not self.dry:    # a picture of an earlier try would hide one that is no longer taken
            shutil.rmtree(self.dir / "tests/work/reports/look", ignore_errors=True)
        if vm and not self.dry:
            # tests.ui_isolation: target vm (pna SAT): the UI suite drives mouse and keyboard, so it runs in a
            # throwaway VM where no person clicks in between (Quadrant run 2: 3 UI failures became 29).
            r = ui_vm.run_ui(self.dir, {**env, **(extra_env or {})}, vm, log=lambda s: print(s, flush=True))
        else:
            r = self.sh(["bash", "run.sh", mode], cwd=self.dir / "tests/work", env={**env, **(extra_env or {})},
                        check=False, timeout=3600)
        self.runtime_window(mode, since)
        self.check_stack_held(mode, before)
        return r

    def runtime_window(self, window, since):
        """Errors the services logged since `since`, also when the tests passed (runtime_errors.py, 22 Dec 2026).
        Observed: whatever goes wrong here, the run goes on."""
        proj = self.prof.get("compose_project")
        if not proj or self.dry or window not in runtime_errors.WINDOWS:
            return
        try:
            data = runtime_errors.collect(proj, since, runtime_errors.utc_now(),
                                          (self.prof.get("tests") or {}).get("restart_before_suite"))
            runtime_errors.save_window(self.dir / "report", window, data)
        except Exception as e:  # noqa: BLE001
            # An old window would describe an earlier build: better none than a wrong one.
            (self.dir / "report/runtime" / f"{window}.json").unlink(missing_ok=True)
            print(f"  runtime errors during {window}: not read ({str(e)[:200]})", flush=True)

    def restart_stubs(self, mode):
        """Restart the stub services before a suite run (stack_guard.py, CM run 8, 20 Dec 2026): an empty call
        journal and default modes each time. Returns the services as they are after the restart."""
        proj = self.prof.get("compose_project")
        if not proj or self.dry:
            return {}
        now = stack_guard.services(proj)
        stubs = stack_guard.stub_services(list(now), (self.prof.get("tests") or {}).get("restart_before_suite"))
        if stubs:
            self.sh(["docker", "compose", "-p", proj, "restart", *stubs], timeout=300)
            t0 = time.time()
            while time.time() - t0 < 120:
                now = stack_guard.services(proj)
                if all(stack_guard.ready(now.get(s)) for s in stubs):
                    break
                time.sleep(2)
            else:
                raise RuntimeError(f"stub services not ready 120 s after the restart before the {mode} suite: "
                                   + ", ".join(f"{s} {now.get(s)}" for s in stubs))
            print(f"  restarted before the {mode} suite: {', '.join(stubs)}", flush=True)
            self.rl.event("stubs_restarted", mode=mode, services=stubs)
        return now

    def check_stack_held(self, mode, before):
        """A service that ran before the suite and stopped during it makes the results void (stack_guard.py)."""
        proj = self.prof.get("compose_project")
        if not proj or self.dry or not before:
            return
        lost = stack_guard.stopped(before, stack_guard.services(proj))
        if lost:
            self.rl.event("stack_lost", mode=mode, services=lost)
            raise RuntimeError(f"stopped during the {mode} suite: {'; '.join(lost)}. The results of this suite are "
                               "void. Bring the stack up again (stack.sh up) and resume with --from suite.")

    def harness_state(self):
        """Hash of the files that decide how the suite runs: run.sh, support code, step code, environment."""
        w = self.dir / "tests/work"
        files = [w / "run.sh", *sorted((w / "support").rglob("*.py")), *sorted((w / "features").rglob("*.py"))]
        return {str(f.relative_to(w)): hashlib.sha256(f.read_bytes()).hexdigest() for f in files if f.is_file()}

    def suite_files(self):
        """SHA-256 per file of tests/work, without results, dot folders and caches."""
        w = self.dir / "tests/work"
        out = {}
        if not w.exists():
            return out
        for f in sorted(w.rglob("*")):
            rel = f.relative_to(w)
            parts = rel.parts
            if not f.is_file() or parts[0].startswith("reports") or any(
                    q.startswith(".") or q in SEAL_SKIP_DIRS for q in parts[:-1]) or f.suffix == ".pyc":
                continue
            out[str(rel)] = hashlib.sha256(f.read_bytes()).hexdigest()
        return out

    def keep_suite(self):
        """The suite as the reviewer sees it, before the repairs of 45b (1 Jan 2027): tests/suite-as-reviewed-<digest>.tar.gz.
        Without it, no second reviewer can be compared with the first. One file, outside tests/work, so it is not part
        of the seal or the export; in tests/, so the code writer may not read it. A review that starts again on a
        changed suite keeps both."""
        files = self.suite_files()
        if not files:
            return
        digest = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
        dest = self.dir / "tests" / f"suite-as-reviewed-{digest[:12]}.tar.gz"
        if not dest.exists():
            part = dest.with_name(dest.name + ".part")
            with tarfile.open(part, "w:gz") as t:
                for rel in files:
                    t.add(self.dir / "tests/work" / rel, arcname=rel)
            part.rename(dest)
        self.mark("review", suite_reviewed=dest.name)

    def seal(self, after, reason=None):
        """Record the suite seal in RUN.json; earlier seals go to its history."""
        if self.dry or not self.dir.exists():
            return
        files = self.suite_files()
        digest = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
        st = self.state()
        old = st.get("suite_seal")
        hist = (old or {}).pop("history", []) if old else []
        if old:
            old.pop("files", None)
            hist.append(old)
        st["suite_seal"] = {"after": after, "at": now(), "digest": digest, "file_count": len(files),
                            **({"reason": reason} if reason else {}), "files": files, "history": hist}
        (self.dir / "RUN.json").write_text(json.dumps(st, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"  suite sealed after {after}: {len(files)} files, {digest[:12]}", flush=True)
        self.rl.event("seal", what="suite", detail=f"after {after}: {len(files)} files, {digest[:12]}" + (f"; reason: {reason}" if reason else ""))

    def check_seal(self, before):
        """Stop when tests/work differs from the seal: only the test side and a person may change the suite."""
        if self.dry:
            return
        sealed = (self.state().get("suite_seal") or {})
        if not sealed.get("files"):
            print(f"  no suite seal yet (run older than 11 Dec 2026): sealing now, before {before}", flush=True)
            self.seal(f"first check, before {before}")
            return
        now_files = self.suite_files()
        old = sealed["files"]
        changed = sorted(k for k in old.keys() & now_files.keys() if old[k] != now_files[k])
        added = sorted(now_files.keys() - old.keys())
        removed = sorted(old.keys() - now_files.keys())
        if changed or added or removed:
            lines = [f"changed: {x}" for x in changed] + [f"added: {x}" for x in added] + [f"removed: {x}" for x in removed]
            raise RuntimeError(
                f"the suite changed after it was sealed ({sealed.get('after')}, {sealed.get('at')}), before {before}:\n  "
                + "\n  ".join(lines[:40]) + ("\n  ..." if len(lines) > 40 else "")
                + "\nOnly the test side and a person may change the suite. If a person made this change, resume with "
                  "--reseal \"why\"; otherwise treat the build as untrusted.")

    # ---------- engine seal ----------
    @staticmethod
    def engine_files():
        """SHA-256 per file that directs the agents: engine pipeline/, skills/, guidelines/; project guidelines/ and
        project.yaml. Caches are left out."""
        out = {}
        bases = [(ENGINE / d, f"engine/{d}") for d in ENGINE_SEALED] + [(ROOT / "guidelines", "project/guidelines")]
        # Skills pinned from other repositories (project.yaml skills, skills_pin.py, 21 Dec 2026): sealed like the engine's.
        bases += skills_pin.seal_bases(ROOT)
        for base, label in bases:
            if not base.is_dir():
                continue
            for f in sorted(base.rglob("*")):
                rel = f.relative_to(base)
                if not f.is_file() or f.suffix == ".pyc" or any(q in WALK_SKIP or q.startswith(".") for q in rel.parts[:-1]):
                    continue
                out[f"{label}/{rel}"] = hashlib.sha256(f.read_bytes()).hexdigest()
        if (ROOT / "project.yaml").is_file():
            out["project/project.yaml"] = hashlib.sha256((ROOT / "project.yaml").read_bytes()).hexdigest()
        return out

    def seal_engine(self):
        """Take the engine seal for this process; the seal of an earlier invocation goes to the history."""
        files = self.engine_files()
        self._engine_seal = files
        if self.dry or not self.dir.exists():
            return
        from project import engine_commit
        digest = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
        st = self.state()
        old = st.get("engine_seal")
        hist = old.pop("history", []) if old else []
        if old:
            old.pop("files", None)
            hist.append(old)
        st["engine_seal"] = {"at": now(), "engine": engine_commit(), "digest": digest, "file_count": len(files),
                             "files": files, "history": hist}
        (self.dir / "RUN.json").write_text(json.dumps(st, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"  engine sealed: {len(files)} files, {digest[:12]}", flush=True)
        self.rl.event("seal", what="engine", detail=f"{len(files)} files, {digest[:12]}, engine {engine_commit()}")

    def agent_config_found(self):
        """Agent configuration in the run folder that a later agent call would load."""
        found = []
        if not self.dir.exists():
            return found
        for dirpath, dirnames, filenames in os.walk(self.dir):
            dirnames[:] = [d for d in dirnames if d not in WALK_SKIP]
            here = Path(dirpath)
            found += [here / f for f in filenames if f in AGENT_CONFIG_FILES]
            if here.name == ".claude":
                found += [here / x for x in sorted(set(dirnames) | set(filenames)) if x in AGENT_CONFIG_IN_DOT_CLAUDE]
        return [p for p in found if not self.config_reviewed(p)]

    def config_reviewed(self, p):
        """A file a person looked at and listed in build.yaml security.reviewed_agent_config (path in the run folder,
        sha256, why): a product or a library may need such a file. Only a regular file at that path with exactly that
        content passes. build.yaml is read once, at the start of the process, so no agent can add a line for itself."""
        rows = ((getattr(self, "prof", None) or {}).get("security") or {}).get("reviewed_agent_config") or []
        rel = p.relative_to(self.dir).as_posix()
        want = {str(x.get("sha256")) for x in rows if isinstance(x, dict) and x.get("path") == rel and x.get("why")}
        return bool(want) and p.is_file() and not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest() in want

    def check_engine(self, when):
        """Stop when a sealed engine file changed, or an agent left configuration for the next agent."""
        if self.dry:
            return
        sealed = getattr(self, "_engine_seal", None)
        lines = []
        if sealed is not None:
            cur = self.engine_files()
            lines += [f"changed: {k}" for k in sorted(sealed.keys() & cur.keys()) if sealed[k] != cur[k]]
            lines += [f"added: {k}" for k in sorted(cur.keys() - sealed.keys())]
            lines += [f"removed: {k}" for k in sorted(sealed.keys() - cur.keys())]
        lines += [f"agent configuration in the run: {p.relative_to(self.dir)}" for p in self.agent_config_found()]
        if lines:
            raise RuntimeError(
                f"engine seal broken {when}:\n  " + "\n  ".join(lines[:40]) + ("\n  ..." if len(lines) > 40 else "")
                + "\nNo agent may change a brief, skill, rule or script, or leave configuration for the next agent. "
                  "Treat the run as untrusted. If a person made the change, look at it, remove agent configuration from "
                  "the run folder, and resume with --from the failed step (the seal is taken again at start). "
                  "A file that the product or a library needs: list its path, sha256 and why in build.yaml "
                  "security.reviewed_agent_config.")

    def pause_points(self, cli=None):
        """Steps after which the run stops for an expert: --pause-after, else build.yaml run.pause_after, else
        project.yaml run.pause_after."""
        if cli is not None:
            val = [] if cli.strip().lower() in ("none", "") else [x.strip() for x in cli.split(",") if x.strip()]
        else:
            val = ((self.prof.get("run") or {}).get("pause_after"))
            if val is None:
                val = (CFG.get("run") or {}).get("pause_after") or []
        val = [val] if isinstance(val, str) else list(val)
        bad = [x for x in val if x not in STEPS]
        if bad:
            raise SystemExit(f"pause_after: unknown steps {bad}; steps are {STEPS}")
        return val

    def security_scan(self, tag):
        """Semgrep and gitleaks on build/work into report/security/<tag>/ (code_scan.py). Returns the counts."""
        if self.dry:
            print(f"  code_scan.py scan build/work report/security/{tag}")
            return None
        sec = self.prof.get("security") or {}
        c = code_scan.scan(self.dir / "build/work", self.dir / "report/security" / tag, sec.get("semgrep_configs"),
                           sec.get("opengrep_configs"))
        print(f"  security scan {tag}: {code_scan.summary(c)}", flush=True)
        return c

    def check_api_ran(self):
        """Stop when the API report holds no passed or failed scenario (runs 10 and 11 lost the API results)."""
        if self.dry:
            return
        rep = self.dir / "tests/work/reports/api.json"
        ran = 0
        if rep.exists():
            for feature in failure_groups.behave_features(rep.read_text()):
                ran += sum(1 for e in feature.get("elements", []) if e.get("status") in ("passed", "failed"))
        if not ran:
            raise RuntimeError(f"{rep} holds no passed or failed scenario: the API suite did not run. "
                               "Check run.sh and the support code, then resume with --from suite")

    def s_suite(self):
        self.suite("api")
        self.check_api_ran()

    def s_ui(self):
        # The UI writer may rerun parts of the API suite while it works; that must not replace the suite step's
        # results (run 10 of the first project lost 457 API results that way). Restore them after the agent.
        # When the agent changed the harness (run.sh, support or step code, as in run 11), the restored results
        # are stale: run the API suite again instead.
        if self.suite_reused() or self.bugfix():
            why = f"suite reused from {self.suite_reused()} (benchmark)" if self.suite_reused() else "bug-fix run, sealed suite"
            print(f"  {why}: no UI writer, only the UI suite")
            self.suite("ui")
            return
        rep = self.dir / "tests/work/reports"
        keep = {p.name: p.read_bytes() for p in rep.glob("*.json")} if rep.exists() and not self.dry else {}
        before = self.harness_state() if not self.dry else {}
        _, rec = self.agent("ui", "ui_60", self.fill(self.ui_brief()), [self.dir / "tests"], model_key="write_tests")
        if not self.dry:
            self.mark("ui", ui_60=rec)   # keep its model, cost and session like the other agent steps
        for name, data in keep.items():
            (rep / name).write_bytes(data)
        if not self.dry and self.harness_state() != before:
            print("  the UI writer changed the suite harness: running the API suite again", flush=True)
            self.suite("api")
        self.check_api_ran()
        self.suite("ui")

    def ui_brief(self):
        """Step 60 brief: browser steps (Playwright) by default; a native macOS app with tests.ui_driver: macos-ax
        (22 Dec 2026), which also puts the accessibility driver support/macax.py into the suite."""
        if ((self.prof.get("tests") or {}).get("ui_driver") or "").lower() != "macos-ax":
            return brief("60-test-writer-ui.md", "## Brief for a fresh agent")
        if not self.dry:
            dst = self.dir / "tests/work/support"
            dst.mkdir(parents=True, exist_ok=True)
            # Only when the suite has none: a later round keeps the writer's own additions (run 2b of Quadrant
            # found its helpers gone after the copy replaced the extended driver).
            if not (dst / "macax.py").exists():
                shutil.copy(PIPE / "support/macax.py", dst / "macax.py")
            elif "def picture(" not in (dst / "macax.py").read_text(encoding="utf-8"):
                # A driver from before the pictures of the look (NAT-20): the writer takes picture() over from this copy.
                shutil.copy(PIPE / "support/macax.py", dst / "macax_engine.py")
        text = brief("60-test-writer-ui.md", "## Brief for a fresh agent (macOS app)")
        if ui_vm.settings(self.prof):
            boxed = writer_kit(self.ag) and self.ag.get("sandbox") is not False
            text += "\n\n" + brief("60-test-writer-ui.md", "## Addition: UI suite in a VM").replace(
                "{TRY}", ui_tries.command(self.dir) if boxed else f"{sys.executable} {PIPE / 'ui_vm.py'} {self.dir}")
        return text

    def failed_scenarios(self):
        """The failed API and UI scenarios of the last suite runs, as a bug list for the code writer."""
        rows = []
        for mode in ("api", "ui"):
            rep = self.dir / f"tests/work/reports/{mode}.json"
            if not rep.exists():
                continue
            for feature in failure_groups.behave_features(rep.read_text()):
                for el in feature.get("elements", []):
                    if el.get("type") == "background" or el.get("status") not in ("failed", "error"):
                        continue
                    tags = [t if isinstance(t, str) else t.get("name", "") for t in el.get("tags", [])]
                    step, err = "", ""
                    for st in el.get("steps", []):
                        res = st.get("result") or {}
                        if res.get("status") in ("failed", "error", "undefined"):
                            m = res.get("error_message", "")
                            err = "\n".join(m) if isinstance(m, list) else str(m)
                            step = f"{st.get('keyword', '').strip()} {st.get('name', '')}"
                            break
                    err = re.sub(r"\s+", " ", err).strip()[:700]
                    rows.append(f"- [{mode}] {el.get('name', '')}\n  tags: {' '.join('@' + t.lstrip('@') for t in tags)}\n"
                                f"  failed step: {step}\n  error: {err}")
        return rows

    def s_fix(self):
        """One fix round (10 Dec 2026). Onboarding run 5 ended with 18 build bugs, most of them answers the build
        could have read in its own inputs, and no step gave them back to the code writer. The code writer is
        resumed with a bug list as a tester would file it: scenario name, tags, the failed step and the error.
        It never gets the feature files. Then the suites run again; verify.py judges the second results."""
        if (self.prof.get("tests") or {}).get("fix_round") is False:
            print("  build.yaml tests.fix_round: false: skipped")
            return
        rows = [] if self.dry else self.failed_scenarios()
        if not self.dry and not rows:
            print("  no scenario failed: no fix round")
            return
        rep = self.dir / "tests/work/reports"
        if not self.dry:
            keep = rep / "before-fix"
            if keep.exists():
                shutil.rmtree(keep)
            keep.mkdir(parents=True)
            for f in rep.glob("*.json"):
                shutil.copy(f, keep / f.name)
            print(f"  {len(rows)} failed scenarios go to the code writer", flush=True)
        before = self.security_scan("before-fix")
        bugs = "\n".join(rows)
        found = ""
        if not self.dry:
            reports = [p for p in (rep / "api.json", rep / "ui.json") if p.exists()]
            groups_md = failure_groups.to_md(failure_groups.groups(reports))
            checks_md, _ = self.interface_checks("before-fix")
            (self.dir / "report/checks/before-fix/failure-groups.md").write_text(groups_md, encoding="utf-8")
            found = ("\n# Engine findings\n\n" + groups_md + "\n" + checks_md + self.stack_findings()
                     + self.replaced_findings("before the fix round"))
        prompt = (self.fill(brief("50-code-writer.md", "## 55: fix round")) + found
                  + "\n## Failed scenarios\n\n" + bugs + "\n")
        written = (self.state().get("steps") or {}).get("write", {})
        session = (written.get("write_code") or {}).get("session_id")
        ans, rec = self.agent("fix", "fix_55", prompt, [self.dir / "build"], resume=session, model_key="write_code")
        # Split code writers: the UI writer gets the failed UI scenarios after the backend writer has fixed its
        # part, in its own session. Every UI failure goes to it; it says "not a UI bug" where the backend is wrong.
        ui_rows = [r for r in rows if r.startswith("- [ui]")]
        if self.split_code() and (ui_rows or self.dry):
            ui_prompt = (self.fill(brief("50-code-writer.md", "## 55: fix round"))
                         + brief("50-code-writer.md", "## 55 split: UI writer") + found
                         + "\n## Backend writer's answer\n\n" + (ans.strip() or "(none)")
                         + "\n\n## Failed UI scenarios\n\n" + "\n".join(ui_rows) + "\n")
            ans_ui, rec_ui = self.agent("fix", "fix_55_ui", ui_prompt, [self.dir / "build"],
                                        resume=(written.get("write_ui") or {}).get("session_id"), model_key="write_ui")
            if not self.dry:
                self.mark("fix", fix_55_ui=rec_ui)
                ans += "\n\n## Answer of the UI writer\n\n" + ans_ui.strip()
        if not self.dry:
            fb = self.dir / "build/feedback"
            fb.mkdir(parents=True, exist_ok=True)
            (fb / "FIX-ROUND.md").write_text("# Fix round (step 55)\n" + found + "\n## Failed scenarios given to the code writer\n\n"
                                             + bugs + "\n\n## Answer of the code writer\n\n" + ans.strip() + "\n",
                                             encoding="utf-8")
            self.mark("fix", fix_55=rec, failed_before=len(rows))
            after = self.replaced_findings("after the fix round")
            if after:
                (self.dir / "report/checks").mkdir(parents=True, exist_ok=True)
                (self.dir / "report/checks/replaced-decisions.md").write_text(after, encoding="utf-8")
            self.mark("fix", replaced_cited_after=after.count("\n| ") - 1 if after else 0)
        self.check_seal("the suites of the fix round")
        after = self.security_scan("after-fix")
        if not self.dry:
            lines, n_new = code_scan.compare_md("Fix round (step 55)", before, after, "before the fix round", "after it")
            (self.dir / "report/security/fix-round.md").write_text("# Security scan around the fix round\n\n"
                                                                    + "\n".join(lines) + "\n", encoding="utf-8")
            self.mark("fix", security_new_findings=n_new)
            if n_new:
                print(f"  the fix round added {n_new} security findings (report/security/fix-round.md)", flush=True)
        self.s_stack()
        self.suite("api")
        self.check_api_ran()
        self.suite("ui")

    def replaced_findings(self, when):
        """Places in the build that cite a replaced decision (replaced_refs.py, 19 Dec 2026), as markdown."""
        dec = self.dir / "build/input/decisions/decisions.json"
        if not dec.exists():
            return ""
        try:
            hits = replaced_refs.find(json.loads(dec.read_text(encoding="utf-8")), self.dir / "build/work")
        except (OSError, ValueError):
            return ""
        if hits:
            print(f"  {when}: {len(hits)} places in the build cite a replaced decision", flush=True)
        return replaced_refs.to_md(hits)

    def stack_findings(self):
        """The technology stack check before the fix round (13 Dec 2026): Off-boarding run 8 missed six standard
        repository files and a required library; the stack check found them only at verify, after the fix round, so
        a person added them by hand. Now the code writer gets the mismatches with the failed scenarios."""
        out = self.dir / "report/checks/before-fix"
        self.sh([sys.executable, PIPE / "check_stack.py", self.comp_name, str(self.dir), "--out", str(out)], check=False)
        try:
            rows = json.loads((out / "stack.json").read_text(encoding="utf-8")).get("rows", [])
        except (OSError, ValueError):
            return ""
        bad = [r for r in rows if not r.get("ok")]
        if not bad:
            return ""
        md = ["", f"## Technology stack: {len(bad)} of {len(rows)} checks do not match", "",
              "The stack is part of the specifications (input/technology-stack.yaml). Make the build follow it, or say in "
              "DEVIATIONS.md why it cannot; only a person can approve a deviation.", "",
              "| Area | Check | Expected | Found |", "|---|---|---|---|"]
        md += [f"| {r['area']} | {r['check']} | {r['expected']} | {r['found']} |" for r in bad]
        print(f"  stack before the fix round: {len(bad)} of {len(rows)} checks do not match", flush=True)
        return "\n".join(md) + "\n"

    def s_rerun(self):
        """Run the API and UI suites a second time on the same build (9 Dec 2026). The second results go to
        reports/rerun/; the first stay where they are. verify.py counts a scenario whose result changed as
        unstable and failed. Off with build.yaml tests.rerun: false."""
        if (self.prof.get("tests") or {}).get("rerun") is False or self.dry:
            return
        rep = self.dir / "tests/work/reports"
        first = {p.name: p.read_bytes() for p in rep.glob("*.json")}
        keep = self.dir / "tests/work/reports-first-dirs"     # screenshots and axe results of the first run
        if keep.exists():
            shutil.rmtree(keep)
        for d in [p for p in rep.iterdir() if p.is_dir() and p.name != "rerun"]:
            shutil.copytree(d, keep / d.name)
        out = rep / "rerun"
        if out.exists():
            shutil.rmtree(out)
        out.mkdir(parents=True)
        try:
            for mode in ("api", "ui"):
                self.suite(mode)
                src = rep / f"{mode}.json"
                if src.exists() and (mode + ".json") in first:
                    shutil.copy(src, out / src.name)
        finally:
            for name, data in first.items():
                (rep / name).write_bytes(data)
            if keep.exists():
                for d in keep.iterdir():
                    shutil.rmtree(rep / d.name, ignore_errors=True)
                    shutil.move(str(d), rep / d.name)
                shutil.rmtree(keep)

    def s_store_down(self):
        w = self.dir / "build/work"
        self.sh(["bash", "stack.sh", "store-down-up"], cwd=w, timeout=600)
        try:
            self.suite("store-down")
        finally:
            self.sh(["bash", "stack.sh", "store-down-down"], cwd=w, check=False)

    def s_scans(self):
        rep = self.dir / "report"
        trivy = shutil.which("trivy")
        if not trivy:
            if not self.dry:
                rep.mkdir(exist_ok=True)
                (rep / "scan-summary.md").write_text("# Scan summary\n\nTrivy is not installed; no image or dependency scan was run.\n", encoding="utf-8")
            self.code_scans()
            return
        if not self.dry:
            rep.mkdir(exist_ok=True)
        # --offline-scan: no lookups on the public Maven site. Without it Trivy fetched missing pom files there and
        # got blocked for 30 minutes (429, off-boarding run 6, 9 Dec 2026). The image scan below still reads the jars.
        self.sh([trivy, "fs", "--quiet", "--offline-scan", "--scanners", "vuln", "--severity", "HIGH,CRITICAL",
                 "--format", "json", "-o", rep / "trivy-deps.json", self.dir / "build/work"])
        # stack.sh images is written for people ("name:tag  digest", "(local build)", a heading): keep only the
        # words that are image references (Onboarding run 4 passed "(local" to Trivy and stopped, 9 Dec 2026).
        words = self.sh(["bash", "stack.sh", "images"], cwd=self.dir / "build/work").stdout.split()
        imgs = []
        # Platform words ("linux/arm64") look like image references too: Mistral's stack.sh listed them and Trivy
        # stopped the run (Off-boarding mistral-b1, 12 Dec 2026).
        platform = re.compile(r"(linux|windows|darwin|freebsd)/[a-z0-9_]+(/v\d+)?")
        for w in words:
            if platform.fullmatch(w):
                continue
            if re.fullmatch(r"[a-z0-9][\w.\-/:@]*", w) and (":" in w or "/" in w) and w not in imgs:
                imgs.append(w)
        # Also every image the stack actually runs: a stack.sh that is not updated after a later pass (the UI in
        # Off-boarding run 1) must not keep an image out of the independent scan.
        proj = self.prof.get("compose_project")
        if proj and not self.dry:
            running = self.sh(["docker", "ps", "--filter", f"label=com.docker.compose.project={proj}",
                               "--format", "{{.Image}}"], check=False).stdout.split()
            imgs += [i for i in running if i not in imgs]
        rows, failed = [], []
        for img in imgs:
            safe = re.sub(r"[^A-Za-z0-9_.-]+", "-", img.split("@")[0])[:60]
            # One image that Trivy cannot scan is reported, it does not stop the run.
            r = self.sh([trivy, "image", "--quiet", "--severity", "HIGH,CRITICAL", "--format", "json", "-o", rep / f"trivy-{safe}.json", img],
                        check=False)
            if r.returncode != 0:
                failed.append((img, (r.stderr or r.stdout or "").strip().splitlines()[-1:] or [""]))
                (rep / f"trivy-{safe}.json").unlink(missing_ok=True)
        if self.dry:
            self.code_scans()
            return
        for f in sorted(rep.glob("trivy-*.json")):
            c = {"CRITICAL": 0, "HIGH": 0}
            for res in json.loads(f.read_text()).get("Results") or []:
                for v in res.get("Vulnerabilities") or []:
                    c[v["Severity"]] = c.get(v["Severity"], 0) + 1
            rows.append(f"| {f.stem[6:]} | {c['CRITICAL']} | {c['HIGH']} |")
        md = ["# Scan summary (step 70, orchestrator)", "", f"Trivy, HIGH and CRITICAL only, {now()}, independent of the build's own scan.", "",
              "| Target | CRITICAL | HIGH |", "|---|---|---|"] + rows
        if failed:
            md += ["", "Not scanned (Trivy failed on the image; the run went on):", ""]
            md += [f"- `{img}`: {msg[0][:200]}" for img, msg in failed]
        (rep / "scan-summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
        self.code_scans()

    def code_scans(self):
        """Semgrep and gitleaks on the final build, compared with the start of this run's cycle: the scan before
        the fix round, and the baseline run's final scan when this run patches a baseline."""
        final = self.security_scan("final")
        if self.dry:
            return
        rep = self.dir / "report"
        md = ["# Security scan (Semgrep, gitleaks)", "", f"Engine scan of build/work, {now()}. An observed check: "
              "new findings are reported and never decide. Rule sets: " + ", ".join(
                  (final or {}).get("semgrep", {}).get("configs", []) if (final or {}).get("semgrep") else ["none"]), "",
              f"Final build: {code_scan.summary(final)}", ""]
        out = {"final": code_scan.summary(final), "comparisons": {}}
        starts = []
        bf = code_scan.load(rep / "security/before-fix")
        if bf:
            starts.append(("before the fix round of this run", bf))
        base_name = (self.state().get("baseline") or {}).get("from")
        if base_name:
            bb = code_scan.load(self.dir.parent / base_name / "report/security/final")
            starts.append((f"the baseline run {base_name}", bb))
        for label, start in starts:
            if start is None:
                md += [f"No scan of {label} to compare with.", ""]
                out["comparisons"][label] = None
                continue
            lines, n_new = code_scan.compare_md(f"Compared with {label}", start, final, label, "final build")
            md += lines
            out["comparisons"][label] = n_new
        known = [v for v in out["comparisons"].values() if v is not None]
        out["new_findings"] = max(known) if known else None
        sonar = self.sonar()
        if sonar is not None:
            md += ["## SonarQube Community Edition", "", sonar_scan.summary(sonar) + ". Details: report/security/sonar/sonar.md", ""]
            out["sonar"] = {k: sonar.get(k) for k in ("status", "reason", "quality_gate", "measures", "hotspots", "issues_total")}
        (rep / "security.md").write_text("\n".join(md) + "\n", encoding="utf-8")
        (rep / "security.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
        with open(rep / "scan-summary.md", "a", encoding="utf-8") as f:
            f.write(f"\nSemgrep and gitleaks (report/security.md): {code_scan.summary(final)}" + (
                f"; {out['new_findings']} new since the start of the cycle" if out["new_findings"] is not None else "") + "\n")
            if sonar is not None:
                f.write(f"\n{sonar_scan.summary(sonar)} (report/security/sonar/sonar.md)\n")

    def sonar(self):
        """SonarQube Community Edition on the final build (18 Dec 2026), an observed check. On unless security.sonar
        is false in build.yaml or project.yaml. Local container unless SONAR_URL and SONAR_TOKEN are set."""
        on = (self.prof.get("security") or {}).get("sonar")
        if on is None:
            on = (CFG.get("security") or {}).get("sonar", True)
        if not on:
            print("  security.sonar: false: no Sonar scan")
            return None
        key = f"{CFG.get('name', 'project').lower().replace(' ', '-')}-{self.comp_name}-{self.name}"
        res = sonar_scan.scan(self.dir / "build/work", self.dir / "report/security/sonar", key)
        print(f"  {sonar_scan.summary(res)}", flush=True)
        return res

    def s_fuzz(self):
        if not self.prof.get("fuzz"):
            print("  no fuzz section in build.yaml: skipped")
            return
        since = runtime_errors.utc_now()
        self.sh([sys.executable, PIPE / "fuzz_api.py", self.comp_name, str(self.dir)], timeout=1800)
        self.runtime_window("fuzz", since)

    def s_load(self):
        if not (self.dir / "tests/work/load").exists() and not self.dry:
            print("  the suite has no load test: skipped")
            return
        r = self.suite("load")
        src = self.dir / "tests/work/reports/load.json"
        if self.dry:
            return
        if not src.exists():  # run 2 of Onboarding: the seed failed, the step lasted 0 s and still counted as done
            raise RuntimeError(f"the load test wrote no reports/load.json (run.sh exit {r.returncode})\n"
                               f"{r.stdout[-2000:]}\n{r.stderr[-2000:]}")
        shutil.copy(src, self.dir / "report/load.json")

    def s_verify(self):
        # The checks below only measure. Whether a finding blocks the run is decided once, by acceptance.py,
        # against the good enough bar of the cycle (10 Dec 2026: every new check used to block on its own, and
        # the factory ran in circles). The run goes on either way, so 70c and 70b still write their reports.
        # check_stack.py exit 4: the build does not follow the technology stack.
        s = self.sh([sys.executable, PIPE / "check_stack.py", self.comp_name, str(self.dir)], check=False)
        if s.returncode not in (0, 4):
            raise RuntimeError(f"check_stack.py failed ({s.returncode})\n{s.stdout[-2000:]}\n{s.stderr[-2000:]}")
        # verify.py exit 3: a bug came back or a regression has no scenario.
        r = self.sh([sys.executable, PIPE / "verify.py", self.comp_name, str(self.dir)], check=False)
        if r.returncode not in (0, 3):
            raise RuntimeError(f"verify.py failed ({r.returncode})\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")
        # check_coverage.py exit 5: own line coverage below build.yaml quality.line_coverage_min.
        c = self.sh([sys.executable, PIPE / "check_coverage.py", self.comp_name, str(self.dir)], check=False)
        if c.returncode not in (0, 5):
            raise RuntimeError(f"check_coverage.py failed ({c.returncode})\n{c.stdout[-2000:]}\n{c.stderr[-2000:]}")
        # check_size.py exit 6: own source lines per criterion above build.yaml quality.loc_per_criterion_max (PRIN-04).
        z = self.sh([sys.executable, PIPE / "check_size.py", self.comp_name, str(self.dir)], check=False)
        if z.returncode not in (0, 6):
            raise RuntimeError(f"check_size.py failed ({z.returncode})\n{z.stdout[-2000:]}\n{z.stderr[-2000:]}")
        # check_tokens.py exit 9: literal look values in UI code (NAT-19). look.py exit 10: the look differs from the
        # approved pictures (NAT-20).
        t = self.sh([sys.executable, PIPE / "check_tokens.py", self.comp_name, str(self.dir)], check=False)
        if t.returncode not in (0, 9):
            raise RuntimeError(f"check_tokens.py failed ({t.returncode})\n{t.stdout[-2000:]}\n{t.stderr[-2000:]}")
        k = self.sh([sys.executable, PIPE / "look.py", self.comp_name, str(self.dir)], check=False)
        if k.returncode not in (0, 10):
            raise RuntimeError(f"look.py failed ({k.returncode})\n{k.stdout[-2000:]}\n{k.stderr[-2000:]}")
        if self.dry:
            return
        last = lambda p: (p.stdout.strip().splitlines() or [""])[-1]  # noqa: E731
        _, n_if = self.interface_checks("final")
        rt = runtime_errors.write_report(self.dir / "report")
        checks = {"stack": {"ok": s.returncode == 0, "line": last(s)},
                  "coverage": {"ok": c.returncode == 0, "line": last(c)},
                  "size": {"ok": z.returncode == 0, "line": last(z)},
                  "tokens": {"ok": t.returncode == 0, "line": last(t)},
                  "look": {"ok": k.returncode == 0, "line": last(k)},
                  "interfaces": {"ok": n_if == 0, "line": interface_line(n_if, getattr(self, "if_scope", None))},
                  "runtime_errors": {"ok": bool(rt) and not rt["summary"]["errors"], "line": runtime_errors.line(rt)}}
        (self.dir / "report/checks.json").write_text(json.dumps(checks, indent=1) + "\n", encoding="utf-8")
        v = self.sh([sys.executable, PIPE / "acceptance.py", self.comp_name, str(self.dir)], check=False)
        if v.returncode not in (0, 7, 8):
            raise RuntimeError(f"acceptance.py failed ({v.returncode})\n{v.stdout[-2000:]}\n{v.stderr[-2000:]}")
        print("  " + last(v))
        self.mark("verify", verdict=last(v).split(":")[0])
        if self.bugfix() and not self.dry:
            import bugfix
            from baseline import run_dir
            res = bugfix.judge(self.dir, run_dir(self.comp_name, self.bugfix()["from"]))
            print(f"  bug fix {res['reg']}: {res['verdict']}" + (f" ({'; '.join(res['why'])})" if res["why"] else ""))
            self.mark("verify", bugfix=res["verdict"])

    def s_design(self):
        text, rec = self.agent("design", "design_70c", self.fill(brief("70-verify.md", "## 70c: brief")), [self.dir / "build"], reads_only=True)
        if not self.dry:
            (self.dir / "report/design-review.md").write_text(self.before_summary(text, "# Design review"), encoding="utf-8")
            self.mark("design", design_70c=rec)

    @staticmethod
    def looks_like_report(text, min_sections=5, min_chars=3000):
        """True when an agent answer holds a document: a title line, several sections and some length.
        Off-boarding run 4: 70b answered a note about its report instead of the report, and the note was saved."""
        return bool(re.search(r"^# ", text, re.M)) and len(re.findall(r"^## ", text, re.M)) >= min_sections and len(text) >= min_chars

    def s_report(self):
        own = [self.dir / "report", self.dir / "tests", self.dir / "build"]
        # A copy of RUN.json where 70b can read it: its sandbox reaches report/, tests/ and build/, not the run folder.
        copy = self.dir / "report/RUN.json"
        if not self.dry:
            shutil.copy(self.dir / "RUN.json", copy)
        try:
            # 70b may read the project folder: it compares with earlier runs kept there.
            text, rec = self.agent("report", "report_70b", self.fill(brief("70-verify.md", "## 70b: brief")), own, project_ok=True, reads_only=True)
            if not self.dry and not self.looks_like_report(text) and rec.get("session_id"):
                print("  the 70b answer is not a report: asking once more in the same session")
                text, rec2 = self.agent("report", "report_70b", "Your last answer was not the report. Answer now with the complete report itself, "
                                        "from its title line to the end, in the format of the brief. Write no file.", own,
                                        resume=rec["session_id"], project_ok=True, reads_only=True)
                rec = {**rec2, "cost_usd": (rec.get("cost_usd") or 0) + (rec2.get("cost_usd") or 0), "retried": True}
        finally:
            copy.unlink(missing_ok=True)
        if not self.dry and not self.looks_like_report(text):
            raise RuntimeError("step 70b gave no report (no title line, too few sections or too short); REPORT.md is left as it was")
        if not self.dry:
            m = re.search(r"^# .*$", text, re.M)
            body = (self.before_summary(text, m.group(0) if m else "").rstrip() + "\n\n" + self.ai_use_section()
                    + "\n" + effort.section(self.comp, self.name, self.prof, self.state()))
            (self.dir / "report/REPORT.md").write_text(body, encoding="utf-8")
            self.mark("report", report_70b=rec)

    def ai_use_section(self):
        """Added by the engine, not by 70b: the AI risk classification of this run and the acknowledgement line of its type of work."""
        ok, errors, warnings, s = ai_risk.check(self.prof)
        models = sorted({v.get("model") for st in (self.state().get("steps") or {}).values()
                         for v in st.values() if isinstance(v, dict) and v.get("model")})
        lines = ["## AI use", "",
                 f"Added by the engine (pipeline/run.py), not by an agent."
                 + ("" if s.get("work") == "personal" else f" Classification {ai_risk.NOTE}."), "",
                 f"- Type of work: {s.get('work', '?')}",
                 f"- EU AI Act tier of the system built: {s.get('ai_act_tier', '?')}",
                 f"- Data level fed to AI: {s.get('data_level', '?')} ({s.get('data_level_name', '?')})",
                 f"- Providers: {', '.join(f'{p} ({c})' for p, c in (s.get('providers') or {}).items()) or 'none'}",
                 f"- Models used by the agent steps: {', '.join(models) or 'default'}",
                 f"- Confirmed by: {s.get('confirmed_by') or 'nobody yet'}",
                 "- Last human eye: this report and the build are AI output until a person has checked them"
                 + (" (CNECT condition 6)." if s.get("work") != "personal" else "."),
                 "", ai_risk.acknowledgement(models, work=s.get("work", "commission")), ""]
        return "\n".join(lines)

    def s_export(self):
        dest = self.comp / "runs" / self.name
        if dest.exists() and not self.dry:
            raise RuntimeError(f"{dest} exists: an export is never overwritten")
        skip = shutil.ignore_patterns(".venv", ".venv-*", "venv", ".schemathesis", "node_modules", "target", "dist", ".build", ".swiftpm", "__pycache__", ".pytest_cache", ".hypothesis",
                                      ".env", ".env.*", "*.pem", "*.key", "*.p12", "*.jks", ".ui-state")
        print(f"  copy to {dest}")
        if self.dry:
            return
        for src, name in ((self.dir / "tests/work", "tests"), (self.dir / "tests/review", "tests-review"),
                          (self.dir / "build/work", "build"), (self.dir / "report", "report")):
            if src.exists():
                shutil.copytree(src, dest / name, ignore=skip)
        shutil.copy(self.dir / "RUN.json", dest / "RUN.json")
        home = str(Path.home())
        tokens = 0
        for f in dest.rglob("*"):
            if f.is_file() and f.stat().st_size < 20_000_000:
                try:
                    t = f.read_text(encoding="utf-8")
                except (UnicodeDecodeError, OSError):
                    continue
                # Bearer tokens of the local test realm (CM run 8, 20 Dec 2026: 13 in safe-chain-write_code.log,
                # which the allowlist hid from gitleaks). Tokens of any other issuer stay and stop the export.
                new, n = local_jwts.redact(t.replace(home, "~"))
                tokens += n
                if new != t:
                    f.write_text(new, encoding="utf-8")
        if tokens:
            print(f"  {tokens} tokens of the local test stack replaced by [REDACTED:jwt]")
        leaks = [str(f) for f in dest.rglob("*") if f.name.startswith(".env") or f.suffix in (".pem", ".key")]
        gl = shutil.which("gitleaks")
        if gl:
            rep = dest.parent / f".{dest.name}-gitleaks.json"
            r = subprocess.run([gl, "dir", str(dest), "--no-banner", "--redact", "--exit-code", "3",
                                "--config", str(code_scan.GITLEAKS_CONFIG), "--report-format", "json",
                                "--report-path", str(rep)], capture_output=True, text=True)
            found = json.loads(rep.read_text() or "[]") if rep.exists() else []
            rep.unlink(missing_ok=True)
            # Not a leak (13 Dec 2026, Schema Manager run 3): a byte-identical copy of an input file (the published
            # Authentication Provider contract carries example keys and JWTs, public on code.europa.eu), and the
            # SHA-256 seal values in RUN.json. Reported, never blocking; anything else stops the export.
            inputs = {hashlib.sha256(f.read_bytes()).hexdigest() for f in (self.dir / "build/input/specs").rglob("*")
                      if f.is_file()}
            def benign(x):
                f = Path(x.get("File", ""))
                if f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest() in inputs:
                    return True
                if f.name != "RUN.json" or not f.is_file():
                    return False
                lines = f.read_text(encoding="utf-8").splitlines()
                n = int(x.get("StartLine") or 0)
                return 0 < n <= len(lines) and re.fullmatch(r'\s*"[^"]+": "[0-9a-f]{64}",?', lines[n - 1]) is not None
            real = [x for x in found if not benign(x)]
            if found and len(real) < len(found):
                print(f"  gitleaks: {len(found) - len(real)} findings set aside (copies of input contracts, seal hashes)")
            if real:
                leaks += [f"gitleaks {x.get('RuleID')}: {x.get('File')}:{x.get('StartLine')}" for x in real[:20]]
            elif r.returncode == 3 and not found:
                leaks.append("gitleaks: " + (r.stdout or r.stderr)[-1500:])
        if leaks:
            raise RuntimeError("export stopped, possible secrets:\n" + "\n".join(leaks))
        # Written after the leak checks (13 Dec 2026, Schema Manager run 3): the file is the engine's own, with fresh
        # random test values, and the checks stopped on it (its name starts with .env, gitleaks flags the values).
        env = self.dir / "build/work/.env"
        if env.exists() and (dest / "build").exists():
            (dest / "build/.env.example").write_text(env_example(env.read_text(encoding="utf-8")), encoding="utf-8")
            print("  build/.env.example written: names from .env, new random test values for passwords and secrets")
        files = sum(1 for f in dest.rglob("*") if f.is_file())
        print(f"  {files} files exported" + ("" if gl else " (gitleaks not installed: only file names were checked)"))


def env_example(text):
    """A .env.example for an exported build (11 Dec 2026): the export leaves .env out, so a fresh clone could not
    start a stack that reads its test passwords from .env (Off-boarding run 7). Same names and comments; values of
    passwords, secrets, keys and tokens replaced by new random ones, other values (subnets, ports, names) kept."""
    import secrets as _s
    out = ["# Copy to .env before 'docker compose up': cp .env.example .env",
           "# Test-only values for a local stack, generated by the factory export. Never use them anywhere else.", ""]
    for ln in text.splitlines():
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", ln)
        if m and re.search(r"PASS|SECRET|TOKEN|PWD|(^|_)KEY($|_)", m.group(1), re.I):
            out.append(f"{m.group(1)}=test-{_s.token_hex(12)}")
        else:
            out.append(ln)
    return "\n".join(out) + "\n"


_RUN_LOCK = None  # kept open for the life of the process; the OS frees the lock when it ends, also on a crash


def hold_run_lock(run_dir):
    """One process per run. Several sessions (desktop, phone, another agent) may resume the same run;
    two at once would share the workspace and the Docker stack. The lock is an flock on <run dir>.lock
    beside the run folder, so it exists before prepare and needs no clean-up after a crash."""
    global _RUN_LOCK
    lock = Path(f"{run_dir}.lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    f = open(lock, "a+")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        f.seek(0)
        held = f.read().strip() or "another process"
        sys.exit(f"run {run_dir.name} is already running ({held}); not started. "
                 f"Check with: pgrep -fl 'run.py' and wait for it to end.")
    f.seek(0)
    f.truncate()
    f.write(f"pid {os.getpid()}, started {datetime.datetime.now().isoformat(timespec='seconds')}\n")
    f.flush()
    _RUN_LOCK = f


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("component")
    ap.add_argument("run")
    ap.add_argument("--from", dest="start", choices=STEPS)
    ap.add_argument("--only")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--reseal", metavar="WHY", help="take a new suite seal first: a person changed the suite on purpose")
    ap.add_argument("--agents", help="a YAML agents section laid over build.yaml for this run (for example a local model)")
    ap.add_argument("--pause-after", metavar="STEPS", help="stop after these steps for an expert to read (comma-separated "
                    "step names, or none); default: run.pause_after in build.yaml or project.yaml")
    a = ap.parse_args()
    import project
    the_sat = project.sat()  # every project names its SAT (project.yaml sat, channels); stops with a message otherwise
    BRIEF_OVERRIDES.update(project.sat_briefs(the_sat))
    off = (the_sat.get("factory") or {}).get("run_skip") or {}
    unknown = [s for s in off if s not in STEPS]
    if unknown:
        sys.exit(f"SAT {the_sat['id']}: factory.run_skip names unknown steps {unknown}; steps are {STEPS}")
    r = Run(a.component, a.run, a.dry_run, a.agents)
    pauses = r.pause_points(a.pause_after)
    if not a.dry_run:
        hold_run_lock(r.dir)
    steps = a.only.split(",") if a.only else STEPS[STEPS.index(a.start):] if a.start else STEPS
    bad = [s for s in steps if s not in STEPS]
    if bad:
        sys.exit(f"unknown steps: {bad}; steps are {STEPS}")
    if a.start and not a.dry_run:
        missing = [s for s in STEPS[:STEPS.index(a.start)] if not r.done(s) and not (s in BUG_STEPS and not r.bugfix())]
        if missing:
            sys.exit(f"--from {a.start}: these earlier steps are not done: {missing}")
    if not a.dry_run:
        sys.stdout = runlog.Tee(sys.stdout, r.rl)   # every console line of the run also goes to the run log
    print(f"run {r.dir}{' (dry run)' if a.dry_run else ''}")
    ok, errors, warnings, summary = ai_risk.check(r.prof)
    for w in warnings:
        print(f"  AI risk warning: {w}")
    if not ok:
        sys.exit("AI risk check not passed (pipeline/ai_risk.py):\n  " + "\n  ".join(errors))
    # Independence of roles (guidelines/model-routing.yaml): tests, reviews and the code they judge on other
    # model families. warn this cycle; enforce stops the run.
    rules = routing.load_rules()
    ind_mode, ind_problems = routing.independence(r.ag, rules)
    for p in ind_problems:
        print(f"  independence ({ind_mode}): {p}")
    if ind_problems and ind_mode == "enforce":
        sys.exit("Independence check not passed (guidelines/model-routing.yaml, independence: enforce)")
    summary = {**summary, "routing": {role: {"model": m or "default", "set_by": src, "family": routing.family(m, rules)}
                                      for role, (m, src) in routing.role_models(r.ag, rules).items()},
               "independence": {"mode": ind_mode, "problems": ind_problems}}
    if r.dir.exists() and not a.dry_run:
        st = r.state()
        st["ai_risk"] = summary
        if a.agents:
            st["agents_overlay"] = {"file": a.agents, "agents": {k: v for k, v in r.ag.items() if k != "env"}}
        (r.dir / "RUN.json").write_text(json.dumps(st, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    r.rl.event("run", step="", component=a.component, run=a.run, steps=steps, dry_run=bool(a.dry_run),
               reseal=a.reseal, engine=__import__("project").engine_commit(),
               warnings=[f"AI risk: {w}" for w in warnings] + [f"independence ({ind_mode}): {p}" for p in ind_problems])
    if a.reseal and not a.dry_run:
        r.seal("reseal by a person", reason=a.reseal)
    if pauses:
        print(f"  pause points: after {', '.join(pauses)}")
    if not a.dry_run:
        # A pinned skill is fetched and checked against its pin before the seal is taken; a changed copy stops here.
        try:
            for n, d in skills_pin.ensure_all().items():
                print(f"  pinned skill {n}: {d.relative_to(ROOT)}")
        except skills_pin.PinError as e:
            sys.exit(f"pinned skills: {e}")
    r.seal_engine()
    for s in steps:
        if s == "prepare" and r.dir.exists() and not a.dry_run:
            print("prepare: workspace exists, skipped")
            continue
        print(f"{s}:")
        t0 = time.time()
        if s in off:
            # The SAT switches this step off (sat.yaml factory.run_skip, with its reason): marked done, so --from works.
            print(f"  SAT {the_sat['id']}: skipped ({off[s]})")
            r.mark(s, status="done", start=now(), end=now(), seconds=0, skipped_by_sat=off[s])
            continue
        r.mark(s, status="running", start=now())
        try:
            r.check_engine(f"before {s}")
            if s in SEAL_CHECKED:
                r.check_seal(s)
            getattr(r, f"s_{s}")()
            if s in SEAL_AFTER:
                r.seal(s)
            r.check_engine(f"after {s}")
        except Exception as e:  # noqa: BLE001
            r.mark(s, status="failed", end=now(), error=str(e)[:2000])
            sys.exit(f"step {s} failed: {e}\nResume with: ./factory run {a.component} {a.run} --from {s}")
        if s == "prepare":
            r.mark(s, start=datetime.datetime.fromtimestamp(t0).isoformat(timespec="seconds"))
            r.mark(s, ai_risk=summary)
            if a.agents:
                r.mark(s, agents_overlay={"file": a.agents, "agents": {k: v for k, v in r.ag.items() if k != "env"}})
        r.mark(s, status="done", end=now(), seconds=round(time.time() - t0))
        if s == "prepare" and not a.dry_run:
            r.seal_engine()  # RUN.json exists only now: record the seal taken at start
        nxt = steps[steps.index(s) + 1] if steps.index(s) + 1 < len(steps) else None
        if s in pauses and nxt and a.dry_run:
            print(f"  (would pause here; continue with --from {nxt})")
        elif s in pauses and nxt:
            if not a.dry_run:
                st = r.state()
                st.setdefault("pauses", []).append({"after": s, "at": now()})
                (r.dir / "RUN.json").write_text(json.dumps(st, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"paused after {s} for an expert. Read: {PAUSE_READ.get(s, r.dir)}\n"
                  f"Log the reading time: ./factory effort {a.component} add <hours> \"what\" --run {a.run}\n"
                  f"Continue with: ./factory run {a.component} {a.run} --from {nxt}")
            return
    if not a.dry_run:
        st = r.state().get("steps", {})
        cost = sum((v.get("cost_usd") or 0) for s in st.values() for v in s.values() if isinstance(v, dict))
        print(f"finished; agent cost about {cost:.2f} USD; state in {r.dir / 'RUN.json'}")
        print(f"run log: {r.dir / runlog.MD}")
        r.rl.render()


if __name__ == "__main__":
    main()
