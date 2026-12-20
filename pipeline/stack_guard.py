"""Keep a suite run honest about its stack (CM run 8, 20 Dec 2026).

The stub service of Contract Manager run 8 keeps its call journal in memory with a 128 MB limit. After 16 hours
and three suite runs without a restart Docker killed it for memory in the middle of a suite, and 240 scenarios
failed against a stack without neighbours; the run log noted "stubs exited" and the run went on to a verdict.

Two guards, used by run.py around every suite run (api, ui, store-down, the rerun):
- before: restart the stub services, so each suite starts with an empty journal and default modes. Stub services
  are build.yaml tests.restart_before_suite, or by default every compose service whose name holds "stub" or
  "wiremock".
- after: a service that ran before the suite and does not run after it makes the results void: the step stops.

  python3 stack_guard.py <compose-project>   prints the services and their state (reads only)
"""
import json
import subprocess
import sys

RUNNING = "running"


def services(project):
    """{service: {"state": ..., "health": ..., "exit_code": ...}} of a compose project; {} when docker cannot say."""
    try:
        p = subprocess.run(["docker", "compose", "-p", project, "ps", "--all", "--format", "json"],
                           capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return {}
    rows = []
    for ln in p.stdout.strip().splitlines():
        try:
            j = json.loads(ln)
        except json.JSONDecodeError:
            continue
        rows += j if isinstance(j, list) else [j]
    return {r.get("Service", r.get("Name", "?")): {"state": r.get("State", "?"), "health": r.get("Health", ""),
                                                   "exit_code": r.get("ExitCode")} for r in rows}


def stub_services(names, configured=None):
    """The services to restart before a suite: the configured list as given, else the names holding stub or wiremock."""
    if configured is not None:
        return [n for n in configured if n in names]
    return sorted(n for n in names if "stub" in n.lower() or "wiremock" in n.lower())


def stopped(before, after):
    """Services that ran before and do not run after, as 'name (state, exit N)' lines."""
    out = []
    for name, b in before.items():
        if b.get("state") != RUNNING:
            continue
        a = after.get(name) or {"state": "gone"}
        if a.get("state") != RUNNING:
            code = a.get("exit_code")
            hint = ": killed, often for memory" if code == 137 else ""
            out.append(f"{name} ({a.get('state')}" + (f", exit {code}{hint}" if code not in (None, "") else "") + ")")
    return out


def ready(state):
    """Running, and healthy when the service has a health check."""
    return bool(state) and state.get("state") == RUNNING and state.get("health") in ("", None, "healthy")


if __name__ == "__main__":
    for k, v in services(sys.argv[1]).items():
        print(k, v)
