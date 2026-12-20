#!/usr/bin/env python3
"""One entry point for the factory's workflows (workflows.yaml).

  ./factory workflow list                                   the workflows and their status
  ./factory workflow <type> <component> --code DIR [DIR...] show the plan, confirm, run
  options: --dry-run (plan only), --yes (no question; needed when there is no terminal)

The entry point is a script, not an agent: it shows which steps will run, on which inputs (each code
directory with its commit), on which model and whether that costs credits, and starts only after the
person confirms. It stops at the first step that fails. Every run gets its own folder,
<component>/workflows/<type>-<YYYYMMDD-HHMM>/, with WORKFLOW.json (inputs, engine commit, every step
with its exit code and duration), a copy of what the steps wrote, and SUMMARY.md.

Added 18 Dec 2026: the factory had one path, a new build. Bug fix, retro-documentation and
modernisation are other ways in, each with its own steps (idea from the AI.Backbone orchestrator).
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

import yaml

from project import ENGINE, component_dir, engine_commit

FLOWS = ENGINE / "pipeline" / "workflows.yaml"
MODEL_NOTE = {"script": "script, no model", "local": "local model through Ollama, no credits",
              "agent": "agent through the Claude Code CLI, uses credits"}


def load():
    return yaml.safe_load(FLOWS.read_text(encoding="utf-8"))


def git_state(d):
    """Commit and whether the checkout has changes that are not committed."""
    def g(*a):
        return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True)
    head = g("log", "-1", "--format=%h %cs")
    if head.returncode:
        return None, None
    dirty = bool(g("status", "--porcelain", "--untracked-files=no").stdout.strip())
    return head.stdout.strip(), dirty


def stories_of(comp):
    return sorted((comp / "specs" / "stories").glob("*.md"))


def ollama_ready():
    model = os.environ.get("RETRO_MODEL", "qwen4-200k")
    url = os.environ.get("OLLAMA_URL", "http://localhost:11434").rstrip("/")
    try:
        tags = json.loads(urllib.request.urlopen(f"{url}/api/tags", timeout=5).read())
    except OSError as e:
        return f"Ollama does not answer at {url} ({e.__class__.__name__})"
    names = {m.get("name", "") for m in tags.get("models", [])}
    if model not in names and f"{model}:latest" not in names:
        return f"model {model} is not in Ollama at {url} (RETRO_MODEL)"
    return None


def plan(name, flow, comp, code, stories):
    """The steps with what each will do: run, skip (with the reason) or stop (with the reason)."""
    have = {"code": bool(code), "stories": bool(stories)}
    out = []
    for s in flow["steps"]:
        missing = [n for n in s.get("needs", []) if not have.get(n)]
        if missing and s.get("skip_without") in missing:
            out.append((s, "skip", f"no {s['skip_without']}"))
        elif missing:
            out.append((s, "stop", "needs " + ", ".join(missing)))
        else:
            out.append((s, "run", ""))
    return out


def args_for(step, comp_name, code):
    args = []
    for a in step["run"][1:]:
        if a == "{code}":
            args += [str(c) for c in code]
        else:
            args.append(a.replace("{component}", comp_name))
    return args


def show(name, flow, comp, code, states, stories, steps):
    print(f"Workflow: {name} - {flow['title']}")
    print(f"Component: {comp}")
    print("Inputs:")
    for c, (commit, dirty) in zip(code, states):
        print(f"  code    {c} @ {commit}" + ("  (uncommitted changes: the record names the commit, not what was read)" if dirty else ""))
    print(f"  stories {len(stories)} in specs/stories" if stories else "  stories none")
    print("Steps:")
    for s, what, why in steps:
        mark = {"run": "will run", "skip": f"skipped: {why}", "stop": f"cannot run: {why}"}[what]
        print(f"  {s['id']:4} {s['name']}")
        print(f"       {MODEL_NOTE.get(s.get('model', 'script'))}; {mark}")
    credits = any(w == "run" and s.get("model") == "agent" for s, w, _ in steps)
    print("Cost: " + ("uses credits (agent steps)" if credits else "no credits"))


def main():
    argv = sys.argv[1:]
    flows = load()
    if not argv or argv[0] in ("-h", "--help"):
        sys.exit(__doc__)
    if argv[0] == "list":
        for n, f in flows.items():
            print(f"{n:14} {f['status']:9} {f['title']}")
        return
    name = argv[0]
    if name not in flows:
        sys.exit(f"unknown workflow {name}; ./factory workflow list shows them")
    flow = flows[name]
    if flow["status"] != "ready":
        word = "not built yet" if flow["status"] == "planned" else "run through its own commands"
        print(f"{name}: {word}.\n{' '.join(flow['purpose'].split())}")
        sys.exit(2)
    rest = argv[1:]
    dry, yes = "--dry-run" in rest, "--yes" in rest
    rest = [a for a in rest if a not in ("--dry-run", "--yes")]
    code = []
    if "--code" in rest:
        i = rest.index("--code")
        code = [Path(c).expanduser().resolve() for c in rest[i + 1:]]
        rest = rest[:i]
    if len(rest) != 1:
        sys.exit(f"usage: ./factory workflow {name} <component> --code DIR [DIR ...]")
    comp_name = rest[0]
    import project
    project.sat()  # every project names its SAT (project.yaml sat, channels); stops with a message otherwise
    comp = component_dir(comp_name)
    if not comp.is_dir():
        sys.exit(f"no component folder {comp}")
    for c in code:
        if not c.is_dir():
            sys.exit(f"no such directory: {c}")
    states = [git_state(c) for c in code]
    for c, (commit, _) in zip(code, states):
        if commit is None:
            sys.exit(f"{c} is not a git checkout: the record must name the commit that was read")
    stories = stories_of(comp)
    steps = plan(name, flow, comp, code, stories)
    show(name, flow, comp, code, states, stories, steps)
    blocked = [s for s, w, _ in steps if w == "stop"]
    if blocked:
        sys.exit(f"\nNot started: step {blocked[0]['id']} cannot run (see above).")
    if any(w == "run" and s.get("model") == "local" for s, w, _ in steps):
        problem = ollama_ready()
        if problem:
            sys.exit(f"\nNot started: {problem}.")
    if dry:
        print("\nDry run: nothing started.")
        return
    if not yes:
        if not sys.stdin.isatty():
            sys.exit("\nNot started: no terminal to confirm; add --yes to start without the question.")
        if input("\nStart? [y/N] ").strip().lower() not in ("y", "yes"):
            print("Not started.")
            return

    run_dir = comp / "workflows" / f"{name}-{datetime.now():%Y%m%d-%H%M}"
    run_dir.mkdir(parents=True, exist_ok=False)
    rec = {"workflow": name, "component": comp_name, "engine": engine_commit(), "started": datetime.now().isoformat(timespec="seconds"),
           "inputs": {"code": [{"dir": str(c), "commit": st[0], "uncommitted_changes": st[1]} for c, st in zip(code, states)],
                      "stories": len(stories)},
           "steps": []}
    env = dict(os.environ, SPEC_FACTORY_PROJECT=str(Path(os.environ.get("SPEC_FACTORY_PROJECT", os.getcwd())).resolve()))
    ok = True
    for s, what, why in steps:
        entry = {"id": s["id"], "name": s["name"], "model": s.get("model", "script")}
        if what == "skip":
            entry |= {"result": "skipped", "why": why}
            rec["steps"].append(entry)
            print(f"\n== {s['id']} skipped: {why}")
            continue
        cmd = [sys.executable, str(ENGINE / "pipeline" / f"{s['run'][0]}.py"), *args_for(s, comp_name, code)]
        print(f"\n== {s['id']} {s['name']}", flush=True)
        t = time.time()
        with open(run_dir / f"{s['id']}.log", "w", encoding="utf-8") as log:
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
            for line in p.stdout:
                print(line, end="", flush=True)
                log.write(line)
            p.wait()
        entry |= {"exit": p.returncode, "seconds": round(time.time() - t), "result": "done" if p.returncode == 0 else "failed"}
        for w in s.get("writes", []):
            src = comp / w
            if src.exists():
                dst = run_dir / "out" / w
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
        entry["writes"] = [w for w in s.get("writes", []) if (run_dir / "out" / w).exists()]
        rec["steps"].append(entry)
        if p.returncode:
            ok = False
            print(f"\n{s['id']} failed (exit {p.returncode}); the workflow stops here. Log: {run_dir / (s['id'] + '.log')}")
            break
    rec["finished"] = datetime.now().isoformat(timespec="seconds")
    rec["result"] = "done" if ok else "stopped"
    (run_dir / "WORKFLOW.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (run_dir / "SUMMARY.md").write_text(summary(rec, flow, run_dir), encoding="utf-8")
    print(f"\nRecord: {run_dir}/SUMMARY.md")
    sys.exit(0 if ok else 1)


def summary(rec, flow, run_dir):
    md = [f"# {flow['title']}: {rec['component']}", "",
          f"Workflow `{rec['workflow']}`, engine {rec['engine']}, {rec['started']} to {rec['finished']}: **{rec['result']}**.", "",
          "## Inputs", ""]
    md += [f"- code `{c['dir']}` at {c['commit']}" + (" (with uncommitted changes)" if c["uncommitted_changes"] else "") for c in rec["inputs"]["code"]]
    md += [f"- {rec['inputs']['stories']} stories", "", "## Steps", "", "| Step | What | Model | Result | Time |", "|---|---|---|---|---|"]
    for s in rec["steps"]:
        res = s["result"] + (f" ({s['why']})" if s.get("why") else "") + (f", exit {s['exit']}" if s.get("exit") else "")
        md.append(f"| {s['id']} | {s['name']} | {s['model']} | {res} | {s.get('seconds', '')} s |".replace("|  s |", "| |"))
    outs = [w for s in rec["steps"] for w in s.get("writes", [])]
    if outs:
        md += ["", "## Output (copies in out/)", ""] + [f"- [{w}](out/{w})" for w in outs]
    diff = run_dir / "out" / "retro" / "retro-diff.json"
    if diff.exists():
        items = json.loads(diff.read_text(encoding="utf-8")).get("items", [])
        count = {k: sum(i.get("kind") == k for i in items) for k in ("conflict", "code-only", "story-only", "covered")}
        md += ["", "## Code against stories", "",
               ", ".join(f"{v} {k}" for k, v in count.items()) + ". Pointers, not findings: check each against the code and the story."]
    return "\n".join(md) + "\n"


if __name__ == "__main__":
    main()
