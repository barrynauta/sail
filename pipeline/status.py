#!/usr/bin/env python3
"""Where a run is, how long it took and what it cost, at a glance (24 Dec 2026).

A run already records everything in RUN.json: status, start and end per step, and per agent the model, seconds and
cost. Reading it meant opening the JSON or asking which processes still run. This script only reads; it never
changes a run.

  ./factory status                    the runs that are running now, then the latest runs, one line each
  ./factory status <run>              one run in detail: steps, agents, cost, finish line
  ./factory status <run> --watch [S]  the same, again every S seconds (default 5) until Ctrl-C
  ./factory status ... --json         the same data as JSON, for other tools (a menu bar view, a report)
  ./factory status --all              every run, not only the latest

<run> is a run folder name (werf-werf-run2b), a unique part of one (run2b), or a path to a run folder.
The runs folder is project.yaml `runs`, else ~/src/spec-factory-runs.

What it shows:
  state      running (the run lock is held; its pid), paused (the run stopped at a pause point and waits for an
             expert), failed (a step failed), stopped (a step is marked running but no process holds the lock:
             it was killed or crashed), finished (export done) or idle (stopped between steps)
  steps      done, running (with the time so far), failed, from base (copied from the run this one extends, its
             cost was spent there), still to come (the steps of run.py not in RUN.json yet)
  cost       this run's agent cost; the cost carried from a base run is shown apart and not added
  warnings   an agent at 80 % or more of max_budget_usd (a limit per agent call), and a step whose record says
             "at most N USD" while it cost more
  finish     the acceptance verdict, the criteria with all their scenarios passing, and the scenarios
"""
import argparse
import datetime
import fcntl
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

try:
    from project import CFG  # noqa: E402
except Exception:  # the script also works without a project folder
    CFG = {}

STEPS = ["prepare", "write", "review", "bug_test", "reproduce", "bug_fix", "stack", "suite", "ui", "fix", "rerun", "store_down", "scans", "fuzz", "load",
         "verify", "design", "report", "export"]  # the order of run.py; test_status checks they stay equal
STEP_TEXT = {  # one line each, from the step list in run.py's docstring
    "prepare": "two isolated workspaces from the frozen specs",
    "write": "the test writer and the code writer build, in parallel",
    "review": "a second agent reviews the test suite; the test writer fixes it",
    "repair": "an operator repair, approved by the owner",
    "bug_test": "bug-fix run: the test writer turns the bug report into a sealed regression test",
    "reproduce": "bug-fix run: the new test must fail on the build with the bug",
    "bug_fix": "bug-fix run: the code writer patches the build, without seeing the test",
    "stack": "start the build",
    "suite": "the black-box test suite against the build",
    "ui": "an agent writes the UI tests, then the UI suite runs",
    "fix": "one fix round: the code writer gets the failed scenarios",
    "rerun": "the suites again, after the fix",
    "store_down": "the suite with the data store down",
    "scans": "security scans of the build (Trivy, Semgrep, gitleaks, Sonar)",
    "fuzz": "fuzzing of the API",
    "load": "the load test, when the suite has one",
    "verify": "count criteria, decisions and scenarios that pass",
    "design": "an independent agent reviews the design",
    "report": "an agent writes the final report",
    "export": "copy the run into the project, secrets stripped",
}
WARN_SHARE = 0.8
AT_MOST = re.compile(r"at most\s+(?:USD\s*)?(\d+(?:\.\d+)?)\s*(?:USD)?", re.I)


BUG_STEPS = ("bug_test", "reproduce", "bug_fix")


def steps_of(data):
    """The steps a run goes through: the bug-fix steps only in a bug-fix run (RUN.json `bugfix`)."""
    return [x for x in STEPS if x not in BUG_STEPS or data.get("bugfix")]


def runs_root():
    return Path(os.environ.get("SAIL_RUNS") or CFG.get("runs", "~/src/spec-factory-runs")).expanduser()


def parse_time(s):
    try:
        return datetime.datetime.fromisoformat(s) if s else None
    except (TypeError, ValueError):
        return None


def lock_state(run_dir):
    """(held, text): held is True when a process holds the run lock (run.py takes an flock on <run dir>.lock)."""
    lock = Path(f"{run_dir}.lock")
    if not lock.exists():
        return False, ""
    try:
        with open(lock) as f:
            text = f.read().strip()
            try:
                fcntl.flock(f, fcntl.LOCK_SH | fcntl.LOCK_NB)
                fcntl.flock(f, fcntl.LOCK_UN)
                return False, text
            except BlockingIOError:
                return True, text
    except OSError:
        return False, ""


def agents_of(step):
    return {k: v for k, v in step.items() if isinstance(v, dict) and "cost_usd" in v}


LIFECYCLE = [("01", "Requirements", "01-requirements"), ("02", "Architecture", "02-architecture"),
             ("03", "User stories and criteria", "03-stories"), ("04", "UX and UI", "04-ux-ui"),
             ("05", "Code", "05-code"), ("06", "Testing", "06-testing"), ("07", "Documentation", "07-documentation"),
             ("08", "Deployment", "08-deployment")]
RUN_STEP_LIFECYCLE = {"prepare": "05", "write": "05", "repair": "05", "fix": "05", "review": "06", "stack": "06",
                      "suite": "06", "ui": "06", "rerun": "06", "store_down": "06", "scans": "06", "fuzz": "06",
                      "load": "06", "verify": "06", "design": "06", "report": "07", "export": "07"}


def build_phases(root):
    """The build order of the architecture (a table under a heading with 'Build order'): number, name, done when."""
    arch = Path(root) / "02-architecture" / "ARCHITECTURE.md"
    if not arch.exists():
        return []
    phases, inside = [], False
    for line in arch.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            inside = "build order" in line.lower()
            continue
        if not inside or not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        m = re.match(r"(\d+)\s*(.*)", cells[0]) if cells else None
        if not m or len(cells) < 2:
            continue
        name = m.group(2) or re.split(r"[:;(,]", cells[1])[0].strip()
        phases.append({"n": int(m.group(1)), "name": name[:60], "done_when": cells[-1]})
    return phases


def lifecycle(data, run_dir, steps_in):
    """Where the project stands in SAIL's eight steps, and which build phase this run builds. None without a
    lifecycle folder (a project whose steps 1 to 4 live elsewhere)."""
    pr = data.get("project_root")
    root = Path(pr).parent if pr else None
    if not root or not (root / "lifecycle.yaml").exists():
        return None
    try:
        approvals = json.loads((root / "validation" / "approvals.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        approvals = {}
    val = root / "validation"
    current = next((n for n, st in steps_in.items() if isinstance(st, dict) and st.get("status") in ("running", "failed")),
                   None)
    if current is None:
        current = next((n for n in steps_of(data) if n not in steps_in), None)
    run_step = RUN_STEP_LIFECYCLE.get(current or "", "")
    steps = []
    for num, name, folder in LIFECYCLE:
        if num in approvals:
            a = approvals[num]
            status, detail = "approved", f"{a.get('date', '')}, {a.get('by', '')}".strip(", ")
        elif num in ("05", "06", "07") and run_step and num <= run_step:
            status = "in progress" if num == run_step else "in a run"
            detail = f"{run_dir.name}" + (f", step {current}" if num == run_step and current else "")
        elif num in ("05", "06") and run_step == "":
            status, detail = "built", f"{run_dir.name}"
        elif val.is_dir() and any(d.name.startswith(num + "-r") for d in val.iterdir()):
            status, detail = "in validation", ""
        elif (root / folder).is_dir() and any(p.suffix == ".md" for p in (root / folder).iterdir()):
            status, detail = "draft", ""
        else:
            status, detail = "not started", ""
        steps.append({"n": int(num), "name": name, "status": status, "detail": detail})
    phases = build_phases(root)
    scope = ((data.get("build_profile") or {}).get("scope") or {}).get("run") or ""
    m = re.search(r"phase\s+(\d+)", scope, re.I)
    ph = int(m.group(1)) if m else None
    this = next((p for p in phases if p["n"] == ph), None)
    return {"root": str(root), "steps": steps, "phases": phases, "phase": this,
            "phase_count": max((p["n"] for p in phases), default=None)}


def project_spend(run_dir, component):
    """All runs of this component so far: count, agent cost and wall time (the cost of getting here)."""
    runs = n = 0
    cost = secs = 0.0
    for d in Path(run_dir).parent.iterdir():
        rj = d / "RUN.json"
        if not d.is_dir() or not rj.exists():
            continue
        try:
            data = json.loads(rj.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if data.get("component") != component:
            continue
        runs += 1
        for st in (data.get("steps") or {}).values():
            if isinstance(st, dict) and not st.get("from_baseline"):
                for a in agents_of(st).values():
                    cost += a.get("cost_usd") or 0
                    secs += a.get("seconds") or 0
    return {"runs": runs, "cost_usd": round(cost, 2), "agent_seconds": round(secs)}


def read_steps(run_dir):
    """The steps of a run from its RUN.json, or {}."""
    try:
        steps = json.loads((Path(run_dir) / "RUN.json").read_text(encoding="utf-8")).get("steps")
    except (OSError, ValueError):
        return {}
    return steps if isinstance(steps, dict) else {}


def writes_itself(steps):
    """True when the run writes code itself: its write step is not taken over from another run."""
    w = steps.get("write")
    return isinstance(w, dict) and not w.get("from_baseline")


def full_build_before(run_dir, data):
    """The latest earlier run of the same component that wrote its own code and was exported, or None. A repair run
    takes over the write step and often the UI step, so its times say little about a build."""
    def began(steps):
        return parse_time((steps.get("write") or {}).get("start"))
    mine, best = began(data.get("steps") or {}), None
    for rj in sorted(run_dir.parent.glob("*/RUN.json")):
        if rj.parent == run_dir:
            continue
        try:
            other = json.loads(rj.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        steps = other.get("steps") or {}
        if (other.get("project"), other.get("component")) != (data.get("project"), data.get("component")) \
                or not writes_itself(steps) or (steps.get("export") or {}).get("status") != "done":
            continue
        at = began(steps)
        if at and (mine is None or at < mine) and (best is None or at > best[0]):
            best = (at, rj.parent.name)
    return best[1] if best else None


def summarise(run_dir, now=None, held=None):
    """Everything this script shows, as one dict (also the --json output)."""
    now = now or datetime.datetime.now()
    run_dir = Path(run_dir)
    rj = run_dir / "RUN.json"
    data = json.loads(rj.read_text(encoding="utf-8")) if rj.exists() else {}
    if held is None:
        held, lock_text = lock_state(run_dir)
    else:
        lock_text = ""
    cap = ((data.get("build_profile") or {}).get("agents") or {}).get("max_budget_usd") or 0
    steps_in = data.get("steps") or {}
    steps, warnings = [], []
    cost_run = cost_base = 0.0
    starts, ends = [], []
    for name, st in steps_in.items():
        if not isinstance(st, dict):
            continue
        base = bool(st.get("from_baseline"))
        status = "from base" if base and st.get("status") == "done" else st.get("status", "?")
        start, end = parse_time(st.get("start")), parse_time(st.get("end"))
        secs = st.get("seconds")
        if status == "running" and start:
            secs = (now - start).total_seconds()
        agents = []
        step_cost = 0.0
        for an, ag in agents_of(st).items():
            c = ag.get("cost_usd") or 0.0
            step_cost += c
            share = (c / cap) if cap else None
            agents.append({"name": an, "model": ag.get("model"), "cost_usd": round(c, 2),
                           "seconds": ag.get("seconds"), "error": bool(ag.get("is_error")),
                           "share_of_cap": round(share, 2) if share is not None else None})
            if share is not None and share >= WARN_SHARE and not base:
                warnings.append(f"{name}/{an}: {c:.2f} USD is {share:.0%} of the {cap} USD limit per agent")
        m = AT_MOST.search(str(st.get("by", "")))
        if m and step_cost > float(m.group(1)) and not base:
            warnings.append(f"{name}: {step_cost:.2f} USD, approved at most {m.group(1)} USD")
        if secs is None and agents:  # a step without its own times (an operator step): the agents' time
            secs = sum((a["seconds"] or 0) for a in agents)
        if base:
            cost_base += step_cost
        else:
            cost_run += step_cost
            if start:
                starts.append(start)
            if end:
                ends.append(end)
        steps.append({"name": name, "status": status, "seconds": round(secs) if secs is not None else None,
                      "cost_usd": round(step_cost, 2), "agents": agents})
    done_names = {s["name"] for s in steps}
    todo = [s for s in steps_of(data) if s not in done_names]
    last_known = max((STEPS.index(s) for s in done_names if s in STEPS), default=-1)
    todo = [s for s in todo if STEPS.index(s) > last_known]
    base_name = next((st.get("from_baseline") for st in steps_in.values()
                      if isinstance(st, dict) and isinstance(st.get("from_baseline"), str)), None) \
        or (data.get("baseline") or {}).get("from") or (data.get("extend") or {}).get("from")
    # A build is judged by an earlier build, not by the small repair run it often starts from.
    judge = base_name
    if writes_itself(steps_in):
        judge = full_build_before(run_dir, data) or base_name
    base_steps = read_steps(run_dir.parent / judge) if judge else {}
    est_secs = est_cost = 0.0
    for s in steps:  # what the running step still needs, if it takes as long as it did then
        if s["status"] == "running" and isinstance(base_steps.get(s["name"]), dict):
            est_secs += max(0, (base_steps[s["name"]].get("seconds") or 0) - (s["seconds"] or 0))
    for s in todo:
        b = base_steps.get(s) if isinstance(base_steps.get(s), dict) else None
        e_secs = b.get("seconds") if b and b.get("status") == "done" else None
        e_cost = sum((a.get("cost_usd") or 0) for a in agents_of(b).values()) if b else None
        est_secs += e_secs or 0
        est_cost += e_cost or 0
        steps.append({"name": s, "status": "to come", "seconds": None, "cost_usd": 0.0, "agents": [],
                      "expected_seconds": e_secs, "expected_cost_usd": round(e_cost, 2) if e_cost is not None else None})
    for st in steps:
        st["what"] = STEP_TEXT.get(st["name"], "")

    statuses = [s["status"] for s in steps]
    pauses = data.get("pauses") or []
    if held:
        state = "running"
    elif "failed" in statuses:
        state = "failed"
    elif "running" in statuses:
        state = "stopped"
    elif "export" in done_names and steps_in.get("export", {}).get("status") == "done":
        state = "finished"
    elif pauses and pauses[-1].get("after") in done_names and \
            all(s["status"] in ("done", "from base") for s in steps if s["name"] in done_names):
        state = "paused"
    else:
        state = "idle" if data else "not started"
    began = min(starts) if starts else None
    last = max(ends) if ends else None
    wall_end = now if state == "running" else last
    out = {
        "run": run_dir.name, "dir": str(run_dir), "component": data.get("component"), "project": data.get("project"),
        "state": state, "lock": lock_text if held else "", "began": began.isoformat() if began else None,
        "wall_seconds": round((wall_end - began).total_seconds()) if began and wall_end else None,
        "agent_seconds": round(sum((a.get("seconds") or 0) for s in steps if s["status"] != "from base"
                                   for a in s["agents"])),
        "cost_usd": round(cost_run, 2), "cost_from_base_usd": round(cost_base, 2), "cap_per_agent_usd": cap,
        "extends": base_name,
        "purpose": ((data.get("build_profile") or {}).get("scope") or {}).get("run"),
        "operator_notes": [f"{n}: {st['by']}" for n, st in steps_in.items() if isinstance(st, dict)
                           and not st.get("from_baseline") and str(st.get("by", "")).startswith("operator")],
        "still_to_come": {"steps": len(todo), "expected_seconds": round(est_secs) if base_steps else None,
                          "expected_cost_usd": round(est_cost, 2) if base_steps else None, "judged_by": judge
                          if base_steps else None},
        "continue_with": (f"./factory run {data.get('component')} {data.get('run')} --from {todo[0]}"
                          if todo and data.get("component") and data.get("run") else None),
        "paused_after": pauses[-1].get("after") if state == "paused" else None,
        "steps": steps, "warnings": warnings, "finish": finish_line(run_dir),
        "lifecycle": lifecycle(data, run_dir, steps_in),
        "component_so_far": project_spend(run_dir, data.get("component")) if data.get("component") else None,
    }
    return out


def finish_line(run_dir):
    rep = Path(run_dir) / "report"
    out = {}
    try:
        out["verdict"] = json.loads((rep / "acceptance.json").read_text(encoding="utf-8")).get("verdict")
    except (OSError, ValueError):
        pass
    try:
        s = json.loads((rep / "verification.json").read_text(encoding="utf-8")).get("summary") or {}
        for k in ("criteria_all_passing", "criteria_with_a_scenario", "scenarios", "passed", "failed", "skipped",
                  "regressions"):
            if k in s:
                out[k] = s[k]
    except (OSError, ValueError):
        pass
    return out


def find_run(arg, root=None):
    p = Path(arg).expanduser()
    if p.is_dir() and (p / "RUN.json").exists() or (p.is_dir() and p.parent == (root or runs_root())):
        return p
    root = root or runs_root()
    if (root / arg).is_dir():
        return root / arg
    hits = [d for d in root.iterdir() if d.is_dir() and arg in d.name and (d / "RUN.json").exists()]
    exact_end = [d for d in hits if d.name.endswith("-" + arg) or d.name.endswith(arg)]
    hits = exact_end if len(exact_end) == 1 else hits
    if len(hits) == 1:
        return hits[0]
    if not hits:
        sys.exit(f"no run matches '{arg}' in {root}")
    sys.exit(f"'{arg}' matches {len(hits)} runs: " + ", ".join(sorted(d.name for d in hits)[:8]))


def all_runs(root=None):
    root = root or runs_root()
    if not root.is_dir():
        return []
    runs = [d for d in root.iterdir() if d.is_dir() and (d / "RUN.json").exists()]
    return sorted(runs, key=lambda d: (d / "RUN.json").stat().st_mtime, reverse=True)


# ---------- rendering ----------

def dur(s):
    if s is None:
        return ""
    s = int(s)
    if s < 60:
        return f"{s}s"
    m, s = divmod(s, 60)
    if m < 60:
        return f"{m}m{s:02d}s" if m < 10 else f"{m}m"
    h, m = divmod(m, 60)
    return f"{h}h{m:02d}m"


def colour_on():
    return sys.stdout.isatty() and not os.environ.get("NO_COLOR")


def paint(text, code):
    return f"\033[{code}m{text}\033[0m" if colour_on() else text


MARK = {"done": ("✓", "32"), "from base": ("↺", "90"), "running": ("●", "33;1"), "failed": ("✗", "31;1"),
        "to come": ("○", "90")}
STATE_COLOUR = {"running": "33;1", "paused": "36;1", "failed": "31;1", "stopped": "31", "finished": "32;1"}


def render(s):
    lines = []
    head = f"{s['run']}   {paint(s['state'], STATE_COLOUR.get(s['state'], '0'))}"
    if s["wall_seconds"] is not None:
        head += f"   {dur(s['wall_seconds'])} wall, {dur(s['agent_seconds'])} agents"
    head += f"   {s['cost_usd']:.2f} USD"
    if s["cost_from_base_usd"]:
        head += paint(f" (+{s['cost_from_base_usd']:.2f} from {s['extends'] or 'base'})", "90")
    lines.append(head)
    if s.get("purpose"):
        lines.append(f"  {s['purpose']}")
    for note in s.get("operator_notes") or []:
        lines.append(f"  This run: {note}")
    lc = s.get("lifecycle")
    if lc:
        lines.append("")
        lines.append("  SAIL steps:")
        lmark = {"approved": ("✓", "32"), "built": ("✓", "32"), "in progress": ("●", "33;1"), "in a run": ("●", "33"),
                 "in validation": ("◐", "36"), "draft": ("◐", "36"), "not started": ("○", "90")}
        for st in lc["steps"]:
            sym, col = lmark.get(st["status"], ("?", "0"))
            detail = f"  ({st['detail']})" if st["detail"] else ""
            lines.append(f"    {paint(sym, col)} {st['n']} {st['name']:<26} {st['status']}{detail}")
        if lc.get("phase"):
            p = lc["phase"]
            lines.append(f"  Build phase {p['n']} of {lc['phase_count']}: {p['name']}. Done when: {p['done_when']}")
            left = s.get("still_to_come") or {}
            parts = []
            if left.get("steps"):
                est = (f", about {dur(left['expected_seconds'])} and {left['expected_cost_usd']:.2f} USD"
                       if left.get("judged_by") else "")
                parts.append(f"the rest of this run ({left['steps']} steps{est})")
            for x in lc["steps"]:
                if x["n"] in (7, 8) and x["status"] != "approved":
                    parts.append(f"step {x['n']} {x['name']} (no earlier run to judge its time by)")
            parts.append("your check that it is done")
            lines.append(f"  To finish phase {p['n']}: " + ", then ".join(parts) + ".")
            later = [q for q in lc["phases"] if q["n"] > p["n"]]
            if later:
                lines.append(paint(f"  Phases {later[0]['n']} to {later[-1]['n']} have no runs yet, so no estimate.", "90"))
    so_far = s.get("component_so_far")
    if so_far and so_far["runs"]:
        lines.append(f"  {s['component']} so far: {so_far['runs']} runs, {dur(so_far['agent_seconds'])} of agents,"
                     f" {so_far['cost_usd']:.2f} USD")
    lines.append("")
    done = [x for x in s["steps"] if x["status"] in ("done", "from base")]
    nxt = next((x for x in s["steps"] if x["status"] == "to come"), None)
    cur = next((x for x in s["steps"] if x["status"] in ("running", "failed")), None)
    if s["state"] == "running" and cur:
        say = f"Running {cur['name']} for {dur(cur['seconds'])}: {cur['what']}."
    elif s["state"] == "running":
        say = "Running, between steps."
    elif s["state"] == "paused":
        say = f"Paused after {s['paused_after']}: waiting for you to read it."
    elif s["state"] == "failed" and cur:
        say = f"Failed at {cur['name']}: {cur['what']}."
    elif s["state"] == "stopped" and cur:
        say = f"Stopped in {cur['name']}: marked running, but no process holds the run lock (killed or crashed)."
    elif s["state"] == "finished":
        say = "Finished."
    elif done:
        say = f"Nothing is running. It stopped after {done[-1]['name']}."
    else:
        say = "Not started."
    if nxt and s["state"] != "running":
        say += f" Next: {nxt['name']}, {nxt['what']}."
    lines.append(paint(f"  {say}", STATE_COLOUR.get(s["state"], "0")))
    if s["state"] == "running" and s["lock"]:
        lines.append(paint(f"  {s['lock']}", "90"))
    lines.append("")
    w = max(len(x["name"]) for x in s["steps"]) if s["steps"] else 8
    for st in s["steps"]:
        sym, col = MARK.get(st["status"], ("?", "0"))
        if st["status"] == "to come":
            exp = ""
            if st.get("expected_seconds") is not None:
                exp = f"~{dur(st['expected_seconds'])}"
            if st.get("expected_cost_usd"):
                exp += f" ~{st['expected_cost_usd']:.2f} USD"
            lines.append(paint(f"  {sym} {st['name']:<{w}}  {exp:<20} {st['what']}", "90"))
            continue
        cost = f"{st['cost_usd']:>7.2f} USD" if st["cost_usd"] else " " * 11
        extra = "" if st["status"] == "done" else st["status"]
        line = f"  {paint(sym, col)} {st['name']:<{w}}  {dur(st['seconds']):>7}  {cost}  {extra}"
        lines.append(paint(line, "90") if st["status"] == "from base" else line)
        for a in st["agents"]:
            share = f"  {a['share_of_cap']:.0%} of limit" if a["share_of_cap"] is not None else ""
            alin = f"      {a['name']:<14} {a['model'] or '':<8} {dur(a['seconds']):>7}  {a['cost_usd']:>7.2f} USD{share}"
            if a["error"]:
                alin += "  error"
            lines.append(paint(alin, "90"))
    left = s.get("still_to_come") or {}
    if left.get("steps"):
        lines.append("")
        txt = f"  Still to come: {left['steps']} steps"
        if left.get("judged_by"):
            txt += (f", about {dur(left['expected_seconds'])} and {left['expected_cost_usd']:.2f} USD"
                    f" (as they took in {left['judged_by']})")
        lines.append(txt + ".")
        if s.get("continue_with") and s["state"] in ("idle", "paused", "failed", "stopped"):
            lines.append(f"  Continue with: {s['continue_with']}")
    f = s["finish"]
    if f:
        lines.append("")
        parts = []
        if f.get("verdict"):
            parts.append(f"verdict {f['verdict']}")
        if "criteria_with_a_scenario" in f:
            parts.append(f"criteria {f.get('criteria_all_passing')} of {f['criteria_with_a_scenario']} passing")
        if "scenarios" in f:
            parts.append(f"scenarios {f.get('passed')} passed, {f.get('failed')} failed, {f.get('skipped')} skipped")
        lines.append("  Finish: " + "; ".join(parts))
    for wmsg in s["warnings"]:
        lines.append(paint(f"  ⚠ {wmsg}", "33"))
    return "\n".join(lines)


def render_list(summaries):
    if not summaries:
        return "no runs found in " + str(runs_root())
    w = max(len(s["run"]) for s in summaries)
    out = []
    for s in summaries:
        cur = next((x["name"] for x in s["steps"] if x["status"] in ("running", "failed")), None)
        nxt = next((x["name"] for x in s["steps"] if x["status"] == "to come"), None)
        where = cur or (f"next {nxt}" if nxt and s["state"] not in ("finished",) else "")
        warn = paint(" ⚠", "33") if s["warnings"] else ""
        state = paint(f"{s['state']:<9}", STATE_COLOUR.get(s["state"], "0"))
        out.append(f"{s['run']:<{w}}  {state} {where:<14} {dur(s['wall_seconds']):>7}  {s['cost_usd']:>7.2f} USD"
                   f"{warn}")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", nargs="?")
    ap.add_argument("--watch", nargs="?", const=5.0, type=float, metavar="S")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("-n", type=int, default=8, help="latest runs in the list (default 8)")
    a = ap.parse_args(argv)

    def once():
        if a.run:
            s = summarise(find_run(a.run))
            return json.dumps(s, indent=1, ensure_ascii=False) if a.json else render(s)
        runs = [summarise(d) for d in all_runs()]
        running = [s for s in runs if s["state"] == "running"]
        rest = [s for s in runs if s["state"] != "running"]
        shown = running + (rest if a.all else rest[:max(a.n - len(running), 0)])
        return json.dumps(shown, indent=1, ensure_ascii=False) if a.json else render_list(shown)

    if not a.watch:
        print(once())
        return 0
    try:
        while True:
            text = once()
            sys.stdout.write("\033[H\033[2J" + text + "\n" +
                             paint(f"\n{datetime.datetime.now():%H:%M:%S}, every {a.watch:g}s, Ctrl-C to stop", "90")
                             + "\n")
            sys.stdout.flush()
            time.sleep(a.watch)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
