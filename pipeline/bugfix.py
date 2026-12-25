#!/usr/bin/env python3
"""The bug-fix workflow: a bug report becomes a sealed test that must fail first, then a patch (25 Dec 2026).

Why: a fix is only proven when a test reproduced the bug on the build that had it, and the same test passes
after the fix. A test written after the fix may pass for the wrong reason, and a fix that no test reproduced
first is a guess. The idea is from Meta's ACH (a new test must catch a fault no existing test catches) and
QA.tech's "Past the Bottleneck" (second edition, December 2026): reproduce the bug before the change, confirm
the fix after it, and call the fix unproven when the bug could not be reproduced.

How it runs:

  ./factory bugfix <component> <baseline-run> <new-run> --bug <file or text> [--id REG-nnn]

  1. prepares <new-run> as a patch run on <baseline-run> (baseline.py: same code, same sealed suite, patch
     rounds counted against acceptance.max_fix_rounds), and puts the bug report in tests/input/bugfix/BUG.md
     and build/input/bugfix/BUG.md, with its REG id (the next free one in the register unless --id names one);
  2. then: ./factory run <component> <new-run> --from bug_test
     bug_test   the test writer of the baseline, resumed, writes a regression scenario tagged @regression and
                @REG-nnn from the report, the specs and the decisions; it never sees the code. The suite is
                sealed again after it.
     reproduce  the stack starts on the build with the bug, the suites run, and the new scenario must FAIL.
                When it passes the run stops: the fix would be unproven (the test misses the bug, or the bug
                is not in this build). A person decides.
     bug_fix    the code writer of the baseline, resumed, gets the bug report and how the test fails (name,
                tags, failed step, error), never the test, and patches the build.
     then the usual steps from stack on: suites, fix round, scans, verify, acceptance, reports.
  3. at verify, judge() writes report/bugfix.md and bugfix.json: FIX PROVEN when the new scenario failed
     before and passes now and no scenario that passed before fails now; otherwise FIX NOT PROVEN, with why.
     report/bugfix.patch is the change against the baseline build. Output is a patch with its evidence, never a
     merge request: a person takes it from there. After FIX PROVEN, add the REG row and scenario to the
     component's regressions/ folder so every later run keeps the test.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from project import component_dir  # noqa: E402
import failure_groups  # noqa: E402

PIPE = Path(__file__).resolve().parent
# Build output and tool folders left out of the patch.
PATCH_SKIP = ("node_modules", ".git", ".venv", "venv", "__pycache__", "target", "dist", ".gradle", ".m2", ".build",
              "DerivedData", ".swiftpm")


def next_reg_id(*texts):
    """The next free REG id after every REG-nnn in the given texts (the register, the regression features)."""
    nums = [int(n) for t in texts for n in re.findall(r"REG-(\d+)", t or "")]
    return f"REG-{(max(nums) + 1 if nums else 1):03d}"


def statuses(report_text):
    """{(feature, scenario): (status, tags)} from a behave JSON report. Tags without '@'."""
    out = {}
    for f in failure_groups.behave_features(report_text):
        for el in f.get("elements", []):
            if el.get("type") == "background":
                continue
            tags = [(t if isinstance(t, str) else t.get("name", "")).lstrip("@") for t in el.get("tags", [])]
            key = (f.get("name", ""), el.get("name", ""))
            # an outline gives one element per example row: one failing row makes the scenario fail
            old = out.get(key, ("passed", tags))[0]
            st = el.get("status", "")
            out[key] = ("failed" if "failed" in (old, st) or st == "error" else st, tags)
    return out


def merged(*report_texts):
    out = {}
    for t in report_texts:
        out.update(statuses(t))
    return out


def reg_status(st, reg_id):
    """'failed', 'passed' or 'missing' for the scenarios tagged with reg_id in a statuses() map."""
    mine = [s for s, tags in st.values() if reg_id in tags]
    if not mine:
        return "missing"
    return "failed" if any(s != "passed" for s in mine) else "passed"


def judge_maps(before, after, reg_id):
    """The verdict of a bug-fix run from the scenario statuses before the fix (on the build with the bug) and
    after. Pure, for the tests."""
    rb, ra = reg_status(before, reg_id), reg_status(after, reg_id)
    broke = sorted(f"{f}: {n}" for (f, n), (s, tags) in after.items()
                   if s != "passed" and reg_id not in tags and before.get((f, n), ("",))[0] == "passed")
    why = []
    if rb != "failed":
        why.append(f"the new test did not fail on the build with the bug ({rb})")
    if ra != "passed":
        why.append(f"the new test does not pass after the fix ({ra})")
    if broke:
        why.append(f"{len(broke)} scenarios that passed before fail now")
    return {"reg": reg_id, "verdict": "FIX PROVEN" if not why else "FIX NOT PROVEN", "before": rb, "after": ra,
            "broke": broke, "why": why}


def read_reports(folder):
    return [p.read_text(encoding="utf-8") for p in (folder / "api.json", folder / "ui.json") if p.exists()]


def patch(base_work, new_work, out):
    """The change against the baseline build as a unified diff, without build output. Returns the changed lines."""
    cmd = ["diff", "-ruN"] + [x for s in PATCH_SKIP for x in ("-x", s)] + [str(base_work), str(new_work)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    out.write_text(r.stdout, encoding="utf-8")
    return sum(1 for ln in r.stdout.splitlines() if ln[:1] in "+-" and not ln.startswith(("+++", "---")))


def judge(run, base_run):
    """Write report/bugfix.json, bugfix.md and bugfix.patch for a bug-fix run. Returns the result dict."""
    st = json.loads((run / "RUN.json").read_text(encoding="utf-8"))
    bf = st["bugfix"]
    rep = run / "tests/work/reports"
    res = judge_maps(merged(*read_reports(rep / "before-bugfix")), merged(*read_reports(rep)), bf["id"])
    res["changed_lines"] = patch(base_run / "build/work", run / "build/work", run / "report/bugfix.patch")
    (run / "report/bugfix.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    md = [f"# Bug fix {bf['id']}: {res['verdict']}", "",
          f"On {bf['from']}. Bug report: `tests/input/bugfix/BUG.md`.", "",
          f"- The new test on the build with the bug: {res['before']} (it must fail).",
          f"- The new test after the fix: {res['after']} (it must pass).",
          f"- Scenarios that passed before and fail now: {len(res['broke'])}.",
          f"- The patch: `report/bugfix.patch`, {res['changed_lines']} changed lines.", ""]
    if res["why"]:
        md += ["Not proven, because: " + "; ".join(res["why"]) + ".", ""]
    md += [f"- {b}" for b in res["broke"]] + ([""] if res["broke"] else [])
    md += ["## Next step", "",
           ("Add the REG row to the component's regressions/REGRESSIONS.md and the scenario to regressions/features/, "
            "so every later run keeps the test. Then a person takes the patch; SAIL opens no merge request."
            if res["verdict"] == "FIX PROVEN" else
            "A person decides: another patch round (`./factory bugfix` on this run, within acceptance.max_fix_rounds), "
            "a test bug in the new scenario, or escalate."), ""]
    (run / "report/bugfix.md").write_text("\n".join(md), encoding="utf-8")
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("component")
    ap.add_argument("baseline")
    ap.add_argument("new")
    ap.add_argument("--bug", required=True, help="the bug report: a file, or the text itself")
    ap.add_argument("--id", help="the REG id; default: the next free one in the register")
    a = ap.parse_args()
    from baseline import run_dir
    comp = component_dir(a.component)
    p = Path(a.bug).expanduser()
    text = p.read_text(encoding="utf-8") if p.is_file() else a.bug
    if len(text.strip()) < 20:
        sys.exit("the bug report is too short: say what happens, what should happen, and how to get there")
    reg = comp / "regressions"
    known = [(reg / "REGRESSIONS.md").read_text(encoding="utf-8")] if (reg / "REGRESSIONS.md").exists() else []
    known += [f.read_text(encoding="utf-8") for f in reg.rglob("*.feature")] if reg.is_dir() else []
    rid = a.id or next_reg_id(*known)
    if not re.fullmatch(r"REG-\d{3,}", rid):
        sys.exit(f"--id {rid}: use REG-nnn")
    r = subprocess.run([sys.executable, str(PIPE / "baseline.py"), a.component, a.baseline, a.new])
    if r.returncode:
        sys.exit(r.returncode)
    new = run_dir(a.component, a.new)
    body = f"# Bug report {rid}\n\n{text.strip()}\n"
    for side in ("tests", "build"):
        d = new / side / "input" / "bugfix"
        d.mkdir(parents=True, exist_ok=True)
        (d / "BUG.md").write_text(body, encoding="utf-8")
    st = json.loads((new / "RUN.json").read_text(encoding="utf-8"))
    st["bugfix"] = {"id": rid, "from": a.baseline, "report": body}
    (new / "RUN.json").write_text(json.dumps(st, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"bug-fix run {new.name} for {rid}. Next: ./factory run {a.component} {a.new} --from bug_test")


if __name__ == "__main__":
    main()
