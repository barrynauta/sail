"""Claude Code as a runtime: `claude -p` with one JSON answer. Moved out of run.py on 1 Jan 2027.

A strict job (1 Jan 2027) also puts the shell under limits, with the sandbox of Claude Code
(code.claude.com/docs/en/sandboxing): it reads the named folders only, writes where the job allows it, has no network
and gets no key or token. The file tools get the same limits from permission rules, because the sandbox does not cover
them. Anthropic does not call the sandbox a security boundary. What holds is measured by pipeline/conformance.py.
"""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import clean_env

from . import Result, call

# No instruction files or memories reach an agent (22 Dec 2026). The CLI walks up from the working folder, so a run
# folder in the user's home picked up ~/.claude/CLAUDE.md, ~/CLAUDE.md, ~/src/CLAUDE.md and the user's saved memories
# as project files; --setting-sources does not filter those. An agent gets its brief and nothing else.
NO_INSTRUCTIONS = {"CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
# Headless Claude Code ends background subagents 10 minutes after the last turn, drops their work and still exits with
# 0 (code.claude.com/docs/en/headless, "Background tasks at exit"). Werf run 3 lost its UI steps that way. The agents'
# env can set another limit.
BG_WAIT = {"CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS": str(4 * 3600 * 1000)}
BG_CUT = "Background tasks still running"   # what the CLI then says on stderr
CHANGE = ("Edit", "Write", "NotebookEdit")
# The folder all agents and sessions of a user share for temporary files; a strict agent gets one of its own.
SHARED_TMP = f"/tmp/claude-{os.getuid()}"


def deny_rules(job):
    """The rules cover the file tools; without the sandbox of a strict job a shell command can still pass them."""
    rules = [f"{tool}(/{p}/**)" for p in job.deny for tool in ("Read", "Edit", "Write", "Glob", "Grep")]
    return rules + [f"{tool}(/{p}/**)" for p in [*job.sealed, *job.read] for tool in ("Edit", "Write")]


def real(paths):
    """Each path as given and with its links resolved: the sandbox compares real paths (/tmp is /private/tmp)."""
    return list(dict.fromkeys(str(x) for p in paths for x in (p, Path(p).expanduser().resolve())))


def sandbox(job):
    env = environment(job)
    return {"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False, "autoAllowBashIfSandboxed": True,
            "filesystem": {"denyRead": real([*job.deny, SHARED_TMP]), "denyWrite": real([*job.deny, *job.sealed, *job.read]),
                           "allowRead": real([*job.programs, *job.caches]), "allowWrite": real(job.caches)},
            "network": {"allowedDomains": list(job.domains), "strictAllowlist": True,
                        **({"allowMachLookup": list(job.services)} if job.services else {})},
            "excludedCommands": list(job.outside),
            "credentials": {"envVars": [{"name": k, "mode": "deny"} for k, v in sorted(env.items())
                                        if clean_env.is_credential(k, v)]}}


def environment(job):
    return {**job.base_env, **BG_WAIT, **job.env, **NO_INSTRUCTIONS}  # last: no project setting switches it off


def command(job, session=None):
    ag = job.settings
    # disableAllHooks: the user's own hooks (session logs, start-up context) must not run inside a factory agent.
    settings = {"disableAllHooks": True, "permissions": {"deny": deny_rules(job)}}
    tools = list(ag.get("allowed_tools", ["Bash", "Read", "Edit", "Write", "Glob", "Grep"]))
    limit = []
    if job.strict:
        settings["permissions"]["blockReadsOutsideWorkingDirectories"] = True
        settings["sandbox"] = sandbox(job)
        if not job.write:
            tools = [t for t in tools if t not in CHANGE]
        # --allowedTools says what needs no question; --tools is the real limit. Agent: helpers, under the same limits.
        limit = ["--tools", ",".join(dict.fromkeys(t.split("(")[0] for t in [*tools, "Agent"]))]
    cmd = [ag.get("command", "claude"), "-p", job.prompt, "--output-format", "json",
           "--permission-mode", ag.get("permission_mode", "acceptEdits"),
           "--allowedTools", *tools, *limit,
           "--settings", json.dumps(settings),
           # No MCP servers or claude.ai connectors of the user (mail, chat, notes, health): only the ones
           # agents.mcp_servers names, by default none.
           "--strict-mcp-config", "--mcp-config", json.dumps({"mcpServers": ag.get("mcp_servers") or {}}),
           # No skills or slash commands of the user either (18 Dec 2026): without this flag a run agent saw every
           # skill in ~/.claude/skills and every plugin, including ones that hand work to other models. A brief
           # that needs a skill of the engine names its file, and the agent reads it (skills/ is sealed).
           "--disable-slash-commands",
           # Nor the user's own settings (18 Dec 2026). Only the run folder's own settings count, and the engine
           # seal stops a run when an agent leaves any there. CLAUDE.md files and memories: NO_INSTRUCTIONS.
           "--setting-sources", "project,local"]
    for d in [*job.write, *job.read]:
        cmd += ["--add-dir", str(d)]
    if job.model:
        cmd += ["--model", job.model]
    if job.budget_usd:
        cmd += ["--max-budget-usd", str(job.budget_usd)]
    if session:
        cmd += ["--resume", session]
    return cmd


def tokens(usage):
    """The CLI counts new, cache-written and cache-read input apart; here input is the sum."""
    if not usage:
        return None
    n = {k: usage.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")}
    return {"input": n["input_tokens"] + n["cache_creation_input_tokens"] + n["cache_read_input_tokens"],
            "input_cached": n["cache_read_input_tokens"], "output": n["output_tokens"]}


def start(job):
    return _call(job)


def resume(job, session):
    return _call(job, session)


def _error(out):
    """Why the CLI gave no work: fields of its JSON answer, read from real calls on 1 Jan 2027 (limit: from the docs)."""
    status = out.get("api_error_status")
    if out.get("api_error") == "no_credential" or status in (401, 403):
        return "login"
    if status == 429:
        return "limit"
    if status == 404 and out.get("api_error_type") == "not_found_error":
        return "model"
    return "failed"


def _call(job, session=None):
    env, tmp = environment(job), None
    if job.strict:
        # Short on purpose: with a long path the CLI goes back to the shared folder.
        tmp = tempfile.mkdtemp(prefix="sail-", dir="/tmp")
        env["CLAUDE_CODE_TMPDIR"] = tmp
    try:
        r = call(command(job, session), cwd=job.cwd, env=env, timeout=job.timeout)
    except subprocess.TimeoutExpired:
        return Result(returncode=-1, error="timeout", detail=f"stopped after {job.timeout:g} s")
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
    try:
        out = json.loads(r.stdout)
    except json.JSONDecodeError:
        return Result(returncode=r.returncode, error="no_answer", detail=r.stderr[-2000:])
    res = Result(text=out.get("result", ""), session=out.get("session_id"), model_seen=sorted(out.get("modelUsage") or {}),
                 usage=tokens(out.get("usage")), usage_raw=out.get("usage"), cost_usd=out.get("total_cost_usd"),
                 turns=out.get("num_turns"), is_error=out.get("is_error"), returncode=r.returncode)
    if BG_CUT in (r.stderr or ""):
        res.error, res.detail = "incomplete", r.stderr[-1500:]
    elif res.is_error or r.returncode != 0:
        res.error, res.detail = _error(out), res.text[-1500:]
    return res


# ---------- for the conformance test ----------
def version(settings=None):
    cmd = (settings or {}).get("command", "claude")
    r = subprocess.run([cmd, "--version"], capture_output=True, text=True)
    return r.stdout.split()[0] if r.returncode == 0 and r.stdout.split() else None


def evidence(session):
    """(everything the session file holds, [(tool, its input as text)]): what the agent really did and saw."""
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude").expanduser() / "projects"
    text, used = "", []
    for f in base.glob(f"*/{session}.jsonl"):
        text += f.read_text(encoding="utf-8")
    for line in text.splitlines():
        content = (json.loads(line).get("message") or {}).get("content")
        for c in content if isinstance(content, list) else []:
            if c.get("type") == "tool_use":
                used.append((c["name"], json.dumps(c.get("input"))))
    return text, used


def no_login_env(folder):
    """An environment in which this runtime has no login: an empty settings folder."""
    return {"CLAUDE_CONFIG_DIR": str(folder)}
