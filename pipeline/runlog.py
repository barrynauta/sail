#!/usr/bin/env python3
"""The run log: every step of a factory run in detail, in one place (19 Dec 2026).

Before, a run left its story in pieces: RUN.json (status, start and end per step, agent cost), a free-text console
log, and some 25 result files in report/. Following what happened in Contract Manager run 4 meant stitching them
together by hand. The run log puts it in one append-only file, one event per line:

  report/RUNLOG.jsonl   for scripts: {"at", "kind", "step", ...}
  report/RUNLOG.md      for people: rendered from it, one section per step (written at every step end)

It lives in report/, so the agents that build and test cannot read it (the deny rules keep report/ from them).

Event kinds:
  run        start of an invocation: which steps, dry run, reseal reason, AI risk summary, independence problems
  step       start and end of a step: status, seconds, error
  health     before and after a step: compose services (state, health), free disk, engine seal digest
  agent      one headless agent call: model, provider, role, turns, tokens, cost, seconds, session, transcript
  command    one command: what, where, exit code, seconds, the last lines when it failed
  seal       engine or suite seal taken or checked
  result     the result files a step wrote or changed, with a short summary of the ones it knows
  say        a console line of the step (warnings and notes included)
  note       anything else a script wants on record (a gate result, an operator action)

Commands:
  python3 runlog.py <run folder>                 the Markdown log
  python3 runlog.py <component> <run>            the same, the run folder from project.yaml
  ... --step suite                               one step only
  ... --failures                                 only failed steps, failed commands and results not met
  ... --json                                     the events as JSON lines
"""
import datetime
import io
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

LOG = "report/RUNLOG.jsonl"
MD = "report/RUNLOG.md"
TAIL = 1500


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


class RunLog:
    def __init__(self, run_dir, enabled=True):
        self.dir = Path(run_dir)
        self.enabled = enabled
        self.step = None
        self.pending = []   # events from before the run folder exists (the start of a fresh run)

    @property
    def path(self):
        return self.dir / LOG

    def event(self, kind, step=None, **data):
        if not self.enabled:
            return
        rec = {"at": now(), "kind": kind, "step": step if step is not None else self.step, **data}
        if not self.dir.exists():
            self.pending.append(rec)
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            for r in self.pending + [rec]:
                f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
        self.pending = []

    def render(self):
        if self.enabled and self.path.exists():
            (self.dir / MD).write_text(to_md(load(self.dir)), encoding="utf-8")


class Tee(io.TextIOBase):
    """stdout that also writes each complete line to the run log as a 'say' event of the current step."""

    def __init__(self, stream, log):
        self.stream, self.log, self.buf = stream, log, ""

    def write(self, s):
        self.stream.write(s)
        self.buf += s
        while "\n" in self.buf:
            line, self.buf = self.buf.split("\n", 1)
            if line.strip() and not line.lstrip().startswith("$ "):   # commands are logged as command events
                self.log.event("say", text=line.rstrip())
        return len(s)

    def flush(self):
        self.stream.flush()


# ---------------------------------------------------------------- health

def health(run_dir, compose_project=None, engine_digest=None):
    """A quick look at the environment: compose services, free disk, engine seal. Never raises."""
    out = {}
    try:
        out["disk_free_gb"] = round(shutil.disk_usage(run_dir if Path(run_dir).exists() else "/").free / 1e9, 1)
    except OSError:
        out["disk_free_gb"] = None
    if engine_digest:
        out["engine_seal"] = engine_digest[:12]
    if compose_project:
        try:
            p = subprocess.run(["docker", "compose", "-p", compose_project, "ps", "--all", "--format", "json"],
                               capture_output=True, text=True, timeout=15)
            rows = []
            for ln in p.stdout.strip().splitlines():
                try:
                    j = json.loads(ln)
                except json.JSONDecodeError:
                    continue
                rows += j if isinstance(j, list) else [j]
            out["services"] = {r.get("Service", r.get("Name", "?")): (r.get("State", "?") + (f"/{r['Health']}" if r.get("Health") else ""))
                               for r in rows}
        except (OSError, subprocess.TimeoutExpired) as e:
            out["services"] = f"not measured ({type(e).__name__})"
    return out


# ---------------------------------------------------------------- results

def _j(p):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def behave_summary(d):
    sc = [e for f in d or [] for e in f.get("elements", []) if e.get("type") == "scenario"]
    st = {}
    for s in sc:
        k = s.get("status", "?")
        st[k] = st.get(k, 0) + 1
    return {"scenarios": len(sc), **st}


def summarize(rel, p):
    """A short summary of a result file the engine knows; None for others."""
    d = _j(p) if p.suffix == ".json" else None
    if d is None:
        return None
    name = p.name
    try:
        if rel.startswith("tests/work/reports/"):
            return behave_summary(d)
        if name == "checks.json":
            return {k: ("not measured" if "not checked" in v.get("line", "") else ("met" if v.get("ok") else "NOT met"))
                    + ": " + v.get("line", "") for k, v in d.items()}
        if name == "acceptance.json":
            return {"verdict": d.get("verdict"),
                    "not met": [k for k, v in (d.get("checks") or {}).items() if v.get("met") is False],
                    "not measured": [k for k, v in (d.get("checks") or {}).items() if v.get("met") is None]}
        if name == "fuzz.json":
            return d.get("summary")
        if name == "runtime-errors.json":
            return d.get("summary")
        if name == "load.json":
            return {"rps": round(d.get("requestsPerSecond") or 0, 1), **(d.get("overall") or {})}
        if name == "security.json":
            return {"final": d.get("final"), "new_findings": d.get("new_findings"),
                    "sonar_gate": (d.get("sonar") or {}).get("quality_gate")}
        if name == "verification.json":
            c = d.get("criteria") or {}
            return {"criteria": len(c), "criteria all passing": sum(1 for v in c.values() if not v.get("failed")),
                    "failed scenarios": len(d.get("failed") or [])}
        if name == "interfaces.json":
            return {"scope": d.get("scope"), "errors": sum(f.get("level") == "error" for k in ("stub_lint", "outbound")
                                                           for f in d.get(k) or [])}
    except (AttributeError, TypeError):
        return None
    return None


def changed_results(run_dir, since):
    """Result files written or changed since the epoch time `since`, with a summary where known."""
    run_dir = Path(run_dir)
    out = []
    for base in ("report", "tests/work/reports"):
        b = run_dir / base
        if not b.exists():
            continue
        for p in sorted(b.rglob("*")):
            if not p.is_file() or p.name.startswith("RUNLOG") or p.stat().st_mtime < since:
                continue
            rel = str(p.relative_to(run_dir))
            item = {"file": rel, "bytes": p.stat().st_size}
            s = summarize(rel, p)
            if s is not None:
                item["summary"] = s
            out.append(item)
    return out


# ---------------------------------------------------------------- reading and rendering

def load(run_dir):
    p = Path(run_dir) / LOG
    if not p.exists():
        return []
    ev = []
    for ln in p.read_text(encoding="utf-8").splitlines():
        try:
            ev.append(json.loads(ln))
        except ValueError:
            continue
    return ev


def tokens(u):
    if not isinstance(u, dict):
        return ""
    i = (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)
    return f"{i:,} in, {u.get('output_tokens') or 0:,} out"


def short(cmd):
    """A command as people read it: the interpreter as python3, engine scripts as pipeline/<name>, run paths short."""
    cmd = re.sub(r"\S*/bin/python3?(\.\d+)?\b", "python3", cmd)
    cmd = re.sub(r"\S*/pipeline/(\w+\.py)", r"pipeline/\1", cmd)
    return re.sub(r"\S*/spec-factory-runs/([^/\s]+)", r"<runs>/\1", cmd)


def usd(c):
    return "" if c is None else f"{c:.2f} USD, "


def failed(e):
    k = e["kind"]
    if k == "step":
        return e.get("status") == "failed"
    if k == "command":
        return e.get("rc") not in (0, None)   # also check=False commands (the suite): a non-zero exit is worth seeing
    if k == "result":
        s = json.dumps(e.get("summary", ""))
        return "NOT met" in s or '"failed"' in s or "NOT GOOD" in s
    if k == "say":
        return bool(re.search(r"\b(fail|failed|error)\b", e.get("text", ""), re.I))
    return False


def to_md(events, only_step=None, failures=False):
    lines = []
    runs = [e for e in events if e["kind"] == "run"]
    head = runs[0] if runs else {}
    lines.append(f"# Run log: {head.get('component', '?')} {head.get('run', '')}\n")
    lines.append(f"{len(events)} events, {len(runs)} invocation(s), first {events[0]['at'] if events else '-'}, "
                 f"last {events[-1]['at'] if events else '-'}. Source: {LOG} (append-only).\n")
    steps_end = [e for e in events if e["kind"] == "step" and e.get("status") in ("done", "failed")]
    if steps_end and not only_step:
        lines.append("| Step | Status | Seconds | Ended |\n|---|---|---|---|")
        for e in steps_end:
            lines.append(f"| {e['step']} | {'❌ ' if e['status'] == 'failed' else ''}{e['status']} | {e.get('seconds', '')} | {e['at']} |")
        lines.append("")
    cost = sum((e.get("cost_usd") or 0) for e in events if e["kind"] == "agent")
    if cost:
        lines.append(f"Agent cost, estimated at API prices: {cost:.2f} USD.\n")
    for r in runs:
        if not only_step:
            lines.append(f"- {r['at']}: invocation, steps {', '.join(r.get('steps') or [])}"
                         + (" (dry run)" if r.get("dry_run") else "") + (f", reseal: {r['reseal']}" if r.get("reseal") else ""))
            for w in r.get("warnings") or []:
                lines.append(f"  - warning: {w}")
    lines.append("")
    order = []
    for e in events:
        s = e.get("step")
        if s and s not in order:
            order.append(s)
    for s in order:
        if only_step and s != only_step:
            continue
        ev = [e for e in events if e.get("step") == s and e["kind"] != "run"]
        if failures:
            ev = [e for e in ev if failed(e)]
            if not ev:
                continue
        lines.append(f"## {s}\n")
        for e in ev:
            t = e["at"][11:]
            k = e["kind"]
            if k == "step":
                lines.append(f"- {t} **step {e.get('status')}**" + (f" after {e['seconds']} s" if e.get("seconds") is not None else "")
                             + (f": {e['error'][:400]}" if e.get("error") else ""))
            elif k == "health":
                sv = e.get("services")
                svs = ", ".join(f"{a} {b}" for a, b in sv.items()) if isinstance(sv, dict) else (sv or "no compose project")
                lines.append(f"- {t} health {e.get('when', '')}: {svs}; disk free {e.get('disk_free_gb')} GB"
                             + (f"; engine seal {e['engine_seal']}" if e.get("engine_seal") else ""))
            elif k == "agent":
                lines.append(f"- {t} **agent {e.get('label')}**: {e.get('model')} ({e.get('provider') or 'default'}), "
                             f"{e.get('turns')} turns, {tokens(e.get('usage'))}, "
                             f"{usd(e.get('cost_usd'))}"
                             f"{e.get('seconds')} s, transcript {e.get('transcript')}")
            elif k == "command":
                mark = ("❌ " if e.get("check", True) else "⚠️ ") if failed(e) else ""
                lines.append(f"- {t} {mark}`{short(e.get('cmd', ''))[:200]}` exit {e.get('rc')} in {e.get('seconds')} s"
                             + (f" (in {e['cwd']})" if e.get("cwd") else ""))
                if e.get("tail"):
                    lines.append("  ```\n  " + e["tail"].replace("\n", "\n  ")[-TAIL:] + "\n  ```")
            elif k == "result":
                lines.append(f"- {t} result `{e.get('file')}` ({e.get('bytes')} bytes)"
                             + (f": {json.dumps(e['summary'], ensure_ascii=False)[:500]}" if "summary" in e else ""))
            elif k == "seal":
                lines.append(f"- {t} seal {e.get('what')}: {e.get('detail', '')}")
            elif k == "say":
                lines.append(f"- {t} {e.get('text')}")
            else:
                rest = {a: b for a, b in e.items() if a not in ("at", "kind", "step")}
                lines.append(f"- {t} {k}: {json.dumps(rest, ensure_ascii=False)[:500]}")
        lines.append("")
    return "\n".join(lines) + "\n"


def run_dir_of(args):
    if len(args) == 1:
        return Path(args[0]).expanduser()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from project import CFG
    root = Path(CFG.get("runs", "~/src/spec-factory-runs")).expanduser()
    return root / f"{CFG.get('name', 'project').lower().replace(' ', '-')}-{args[0]}-{args[1]}"


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", nargs="+", help="a run folder, or a component and a run name")
    ap.add_argument("--step")
    ap.add_argument("--failures", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    d = run_dir_of(a.target)
    ev = load(d)
    if not ev:
        sys.exit(f"no run log in {d / LOG}")
    if a.json:
        for e in ev:
            if (not a.step or e.get("step") == a.step) and (not a.failures or failed(e)):
                print(json.dumps(e, ensure_ascii=False))
        return
    print(to_md(ev, a.step, a.failures), end="")


if __name__ == "__main__":
    main()
