#!/usr/bin/env python3
"""Start a patch run on an accepted build, instead of a new full run.

Why (10 Dec 2026): every full run writes the code again from scratch. A new build brings old bugs back and
new ones in (Onboarding run 6: the fix round fixed 16 failures and broke 2 that had passed), so the factory
never settled. Once a run is GOOD ENOUGH (acceptance.py), its build is the baseline of the cycle.
Later fixes are patches on that build: the same code, the same suite, one fix round, then the checks again.
Build from scratch only when the specification changes.

What it does:
  - copies the baseline run folder to the new run folder, without report/, logs/ and the suite results;
  - marks prepare, write and review as done (taken from the baseline), so the run starts at the stack step;
  - counts patch rounds in RUN.json `baseline.patch_round` and refuses a round above `acceptance.max_fix_rounds`
    (default 2): after that a person decides: take the build with its known issues, or escalate the blocker.

Then: fix test bugs in tests/work by hand if any, and run
  ./factory run <component> <new-run> --from stack
The fix round resumes the code writer of the baseline with the failed scenarios.

The new run uses the baseline's compose project and ports (they are in the copied build), so its stack
replaces the baseline's stack.

Run: ./factory baseline <component> <baseline-run> <new-run>
"""
import json
import shutil
import sys
from pathlib import Path

from project import CFG  # noqa: E402
import runlog  # noqa: E402
from acceptance import bar  # noqa: E402


def run_dir(comp, name):
    root = Path(CFG.get("runs", "~/src/spec-factory-runs")).expanduser()
    return root / f"{CFG.get('name', 'project').lower().replace(' ', '-')}-{comp}-{name}"


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__.strip().splitlines()[-1])
    comp, base_name, new_name = sys.argv[1:4]
    base, new = run_dir(comp, base_name), run_dir(comp, new_name)
    if not base.exists():
        sys.exit(f"no baseline run folder {base}")
    if new.exists():
        sys.exit(f"{new} exists already")
    st = json.loads((base / "RUN.json").read_text(encoding="utf-8"))
    acc = base / "report/acceptance.json"
    verdict = json.loads(acc.read_text(encoding="utf-8")).get("verdict") if acc.exists() else None
    rnd = ((st.get("baseline") or {}).get("patch_round") or 0) + 1
    limit = bar(comp)["max_fix_rounds"]
    if rnd > limit:
        sys.exit(f"patch round {rnd} would pass acceptance.max_fix_rounds ({limit}). Stop here: a person decides on "
                 f"{base.name}: take it with its known issues, or escalate the blocking check. No more rounds this cycle.")
    # Only the run's own outputs are left out, by exact place: a source folder may also be called "report".
    skip = {base: {"report", "logs"}, base / "tests/work": {"reports"}}

    def ignore(d, names):
        return [n for n in names if n in skip.get(Path(d), set())]
    shutil.copytree(base, new, symlinks=True, ignore=ignore)
    (new / "report").mkdir(exist_ok=True)
    keep = {k: v for k, v in (st.get("steps") or {}).items() if k in ("prepare", "write", "review")}
    for v in keep.values():
        v["from_baseline"] = base.name
    st.update({"run": new_name, "steps": keep,
               "baseline": {"from": base.name, "verdict_of_baseline": verdict, "patch_round": rnd}})
    (new / "RUN.json").write_text(json.dumps(st, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    runlog.RunLog(new).event("note", step="", what="baseline", base=base.name, verdict_of_baseline=verdict,
                             patch_round=rnd, limit=limit, kept_steps=list(keep))
    print(f"{new} prepared from {base.name} (verdict {verdict or 'not judged'}), patch round {rnd} of {limit}.\n"
          f"Next: fix test bugs in tests/work if any, then ./factory run {comp} {new_name} --from stack")


if __name__ == "__main__":
    main()
