#!/usr/bin/env python3
"""Step 70a: measure the size of the build against the criteria it implements (rule PRIN-04).

Counts the build's own source lines (non-blank, not a comment line) and files under <run>/build/work, without
tests, generated output and dot folders, and sets them against the number of acceptance criteria the run implements
(report/verification.json `criteria_with_a_scenario`, else the @AC_ tags of build/input/specs/stories/features).
Writes <run>/report/size.md and size.json.

The target is `quality.loc_per_criterion_max` in the component's build.yaml, or in project.yaml as default.
Exit 0: within the target, or no target set (then the numbers are only reported). Exit 6: above the target.
The orchestrator goes on after exit 6; acceptance.py reports it as an observed check unless the cycle's
`acceptance.block` lists `size`.

Why: a build that is much larger than its criteria need is over-engineered or holds features nobody asked
for (PRIN-01 to PRIN-03); the design review of 70c judges that, this script gives it a number that can be
compared across runs (Barry, 21 Dec 2026).

Run: python3 pipeline/check_size.py <component> <run-folder>
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

CODE = {".swift", ".java", ".kt", ".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".cs", ".c", ".h", ".m",
        ".cpp", ".rb", ".php", ".scala", ".sh"}
SKIP_DIRS = {"node_modules", "target", "build", "dist", "out", "vendor", "reports", "__pycache__"}
TEST_DIRS = {"test", "tests", "Tests", "spec", "specs", "__tests__", "testdata", "fixtures"}
COMMENT = re.compile(r"^\s*(//|#|/\*|\*|\*/|--)")


def target(comp):
    from project import CFG, component_dir  # noqa: E402 (needs the project config; kept out of the counting)
    prof = yaml.safe_load((component_dir(comp) / "build.yaml").read_text(encoding="utf-8")) or {}
    q = prof.get("quality") or CFG.get("quality") or {}
    return q.get("loc_per_criterion_max")


def is_test(rel):
    parts = rel.parts[:-1]
    name = rel.name
    return (any(p in TEST_DIRS for p in parts) or re.search(r"(Tests?|_test|\.test|\.spec)\.[a-z]+$", name)
            or name.startswith("test_"))


def source_files(work):
    for f in sorted(work.rglob("*")):
        rel = f.relative_to(work)
        if not f.is_file() or f.suffix not in CODE:
            continue
        if any(p.startswith(".") or p in SKIP_DIRS for p in rel.parts[:-1]):
            continue
        yield rel, f


def count_lines(path):
    n = 0
    for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.strip() and not COMMENT.match(ln):
            n += 1
    return n


def criteria(run):
    """The criteria the run implements: those with a scenario (the run's scope), else every @AC_ tag."""
    v = run / "report/verification.json"
    if v.exists():
        n = (json.loads(v.read_text(encoding="utf-8")).get("summary") or {}).get("criteria_with_a_scenario")
        if n:
            return n, "criteria with a scenario (report/verification.json)"
    tags = set()
    for f in (run / "build/input/specs/stories/features").glob("*.feature"):
        tags |= set(re.findall(r"@AC_[\w-]+", f.read_text(encoding="utf-8")))
    return len(tags), "criteria in the specs (build/input, @AC_ tags; no verification.json yet)"


def measure(run):
    work = run / "build/work"
    own, tests = Counter(), Counter()
    files = {"own": 0, "tests": 0}
    for rel, f in source_files(work):
        kind = "tests" if is_test(rel) else "own"
        files[kind] += 1
        (tests if kind == "tests" else own)[f.suffix] += count_lines(f)
    n, basis = criteria(run)
    loc = sum(own.values())
    return {"own_lines": loc, "own_files": files["own"], "test_lines": sum(tests.values()),
            "test_files": files["tests"], "per_language": dict(own), "criteria": n, "criteria_basis": basis,
            "lines_per_criterion": round(loc / n, 1) if n else None}


def main():
    comp, run = sys.argv[1], Path(sys.argv[2])
    out = run / "report"
    out.mkdir(parents=True, exist_ok=True)
    m = measure(run)
    want = target(comp)
    m["target"] = want
    per = m["lines_per_criterion"]
    over = want is not None and per is not None and per > want
    m["ok"] = not over
    md = ["# Size of the build (PRIN-04)", "",
          f"Own code: {m['own_lines']} lines in {m['own_files']} files; tests: {m['test_lines']} lines in "
          f"{m['test_files']} files (non-blank lines that are not a comment line).",
          f"Criteria: {m['criteria']} {m['criteria_basis']}.",
          f"**Own lines per criterion: {per}" + (f", target at most {want}: {'NOT MET' if over else 'met'}.**"
                                                  if want is not None else ", no target set: reported only.**"),
          "", "| language | own lines |", "|---|---|"]
    md += [f"| {k} | {v} |" for k, v in sorted(m["per_language"].items(), key=lambda kv: -kv[1])]
    (out / "size.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (out / "size.json").write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    line = f"{m['own_lines']} own lines, {m['criteria']} criteria, {per} lines per criterion"
    if over:
        print(f"SIZE ABOVE TARGET: {line} (target at most {want})")
        return 6
    print(line + (f" (target at most {want})" if want is not None else " (no target: not checked, reported only)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
