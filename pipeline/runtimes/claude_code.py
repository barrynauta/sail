"""Claude Code as a runtime: `claude -p` with one JSON answer. Moved out of run.py on 1 Jan 2027, unchanged."""
import json
import subprocess

from . import Result

# No instruction files or memories reach an agent (22 Dec 2026). The CLI walks up from the working folder, so a run
# folder in the user's home picked up ~/.claude/CLAUDE.md, ~/CLAUDE.md, ~/src/CLAUDE.md and the user's saved memories
# as project files; --setting-sources does not filter those. An agent gets its brief and nothing else.
NO_INSTRUCTIONS = {"CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
# Headless Claude Code ends background subagents 10 minutes after the last turn, drops their work and still exits with
# 0 (code.claude.com/docs/en/headless, "Background tasks at exit"). Werf run 3 lost its UI steps that way. The agents'
# env can set another limit.
BG_WAIT = {"CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS": str(4 * 3600 * 1000)}
BG_CUT = "Background tasks still running"   # what the CLI then says on stderr


def deny_rules(job):
    """The rules cover the file tools; a shell command can still pass them."""
    rules = [f"{tool}(/{p}/**)" for p in job.deny for tool in ("Read", "Edit", "Write", "Glob", "Grep")]
    return rules + [f"{tool}(/{p}/**)" for p in job.sealed for tool in ("Edit", "Write")]


def environment(job):
    return {**job.base_env, **BG_WAIT, **job.env, **NO_INSTRUCTIONS}  # last: no project setting switches it off


def command(job, session=None):
    ag = job.settings
    # disableAllHooks: the user's own hooks (session logs, start-up context) must not run inside a factory agent.
    settings = {"disableAllHooks": True, "permissions": {"deny": deny_rules(job)}}
    cmd = [ag.get("command", "claude"), "-p", job.prompt, "--output-format", "json",
           "--permission-mode", ag.get("permission_mode", "acceptEdits"),
           "--allowedTools", *ag.get("allowed_tools", ["Bash", "Read", "Edit", "Write", "Glob", "Grep"]),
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
    for d in job.write:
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


def _call(job, session=None):
    r = subprocess.run(command(job, session), cwd=job.write[0], env=environment(job), capture_output=True, text=True)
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
        res.error, res.detail = "failed", res.text[-1500:]
    return res
