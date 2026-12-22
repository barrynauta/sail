#!/usr/bin/env python3
"""Start a run that extends an accepted build with new scope, instead of building everything again.

Why (22 Dec 2026, Quadrant): phase 1 (core and CLI) was GOOD ENOUGH and frozen by the owner (D49); phase 2
adds the app. A full run would write the frozen part again from scratch and bring old bugs back
(the reason for baseline.py). A patch run (baseline.py) cannot take new scope: it keeps the old inputs and
allows one fix round. An extension takes the current specs, decisions and build profile, like a new run,
and the accepted build and suite as its starting point.

What it does:
  - prepares the new run as prepare_run.py does (the gate of step 30 must pass; fresh input/ from the project);
  - copies the base run's build/work and tests/work into it, without the suite results (tests/work/reports);
  - records RUN.json `extend`: the base run, its verdict, and the frozen parts from build.yaml `scope.frozen`;
  - marks prepare as done, so the run starts at the write step.

The writers then get a note in their brief (run.py, extend_note): keep what is there, add the new scope,
change a frozen part only where a story in scope needs it and list each such change in EXTEND-NOTES.md.
Every other step runs as in a new run: the review, the stack, the whole suite (old and new scenarios),
the fix rounds and the checks. So a regression in the frozen part shows as a failing old scenario.

Then: ./factory run <component> <new-run> --from write

Run: ./factory extend <component> <base-run> <new-run>
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

from project import CFG, ENGINE  # noqa: E402
import runlog  # noqa: E402


def run_dir(root, comp, name):
    return Path(root).expanduser() / f"{CFG.get('name', 'project').lower().replace(' ', '-')}-{comp}-{name}"


def copy_work(base, new):
    """The base run's code and suite into the new run's empty work folders. The suite results stay behind:
    they belong to the base run, and a stale report must never count for the new one."""
    for part in ("build", "tests"):
        src, dst = base / part / "work", new / part / "work"
        if not src.is_dir():
            sys.exit(f"the base run has no {part}/work: {src}")
        if dst.exists() and any(dst.iterdir()):
            sys.exit(f"{dst} is not empty")
        if dst.exists():
            dst.rmdir()
        skip = {src: {"reports"}} if part == "tests" else {}

        def ignore(d, names, skip=skip):
            return [n for n in names if n in skip.get(Path(d), set())]
        shutil.copytree(src, dst, symlinks=True, ignore=ignore)


def frozen_parts(profile):
    f = ((profile or {}).get("scope") or {}).get("frozen")
    return [f] if isinstance(f, str) else list(f or [])


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__.strip().splitlines()[-1])
    comp, base_name, new_name = sys.argv[1:4]
    root = CFG.get("runs", "~/src/spec-factory-runs")
    base, new = run_dir(root, comp, base_name), run_dir(root, comp, new_name)
    if not base.exists():
        sys.exit(f"no base run folder {base}")
    acc = base / "report/acceptance.json"
    verdict = json.loads(acc.read_text(encoding="utf-8")).get("verdict") if acc.exists() else None
    if verdict != "GOOD ENOUGH":
        sys.exit(f"{base.name} has verdict {verdict or 'none'}: only a GOOD ENOUGH build is extended. "
                 "Patch it first (./factory baseline) or build from scratch.")
    r = subprocess.run([sys.executable, str(ENGINE / "pipeline/prepare_run.py"), comp, new_name, "--runs", str(root)])
    if r.returncode != 0:
        sys.exit(r.returncode)
    copy_work(base, new)
    st = json.loads((new / "RUN.json").read_text(encoding="utf-8"))
    frozen = frozen_parts(st.get("build_profile"))
    st["extend"] = {"from": base.name, "verdict_of_base": verdict, "frozen": frozen}
    st["steps"] = {"prepare": {"status": "done", "by": "extend.py"}}
    (new / "RUN.json").write_text(json.dumps(st, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (new / "report").mkdir(exist_ok=True)
    runlog.RunLog(new).event("note", step="", what="extend", base=base.name, verdict_of_base=verdict, frozen=frozen)
    print(f"{new} extends {base.name} ({verdict}); frozen: {', '.join(frozen) or 'nothing named'}.\n"
          f"Next: ./factory run {comp} {new_name} --from write")


if __name__ == "__main__":
    main()
