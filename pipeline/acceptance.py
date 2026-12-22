#!/usr/bin/env python3
"""Step 70a: the acceptance verdict of a run, against the good enough bar.

Why (10 Dec 2026): the factory ran in circles. Every round added a check, every check found something, and
any single finding blocked the run, so every run ended with new blockers. Acceptance is now one fixed bar per
cycle and a verdict with two values:

  GOOD ENOUGH       the three measured checks hold:
                    1. no earlier bug comes back (every regression test passes, unless a person marked the bug minor);
                    2. fuzzing causes no server error;
                    3. at least 90 % of the tested criteria pass all their tests.
  NOT GOOD ENOUGH   one of the three does not hold.

Everything else goes on the known-issues list, which every run gets, and never decides.

The report also says who made the build: "factory alone", or "factory plus operator" with the number of hand
fixes in report/OPERATOR-PATCH.md and how many of them the factory has taken over since (operator_fixes.py,
13 Dec 2026). Hand fixes are allowed and never decide; the count shows whether the factory needs fewer of them.

Only the checks in `acceptance.block` can stop a run. Every other check is observed: it is reported, never
blocks. A new check enters as observed and may block from the next cycle on (the bar is frozen per cycle,
`acceptance.cycle`). Questions for the owners never block.

The bar: `acceptance` in the component's build.yaml, else in project.yaml, else the defaults below.

  acceptance:
    cycle: "2026-12-10"            # the date the bar was frozen; change it only between cycles
    block: [regressions, server_errors, criteria]
    criteria_min: 90               # percent of live criteria with a scenario whose scenarios all pass
    regression_block_severity: [blocker, major]   # no Severity column means major; only a person sets minor
    max_fix_rounds: 2              # patch rounds on a baseline per cycle (pipeline/baseline.py)

Blocking checks it knows:
  regressions    a REG id of a blocking severity failed (a bug came back) or has no scenario
  server_errors  fuzzing found a server error (report/fuzz.json)
  criteria       live criteria with a scenario, all passing, below criteria_min
  stack          the build does not follow the technology stack (report/checks.json, from check_stack.py)
  coverage       own line coverage below the target (report/checks.json, from check_coverage.py)
  size           own source lines per criterion above the target (report/checks.json, from check_size.py, PRIN-04)
  unstable       a scenario changed its result in the rerun
  security       Semgrep or gitleaks found something new since the start of the cycle (report/security.json,
                 from the scans step; 11 Dec 2026, observed in the cycle of 10 Dec 2026)
  interfaces     a stub answers what no specification has, or the build calls a path the specifications do not
                 have (report/checks.json, from stub_lint.py and outbound_check.py; 13 Dec 2026, observed in the
                 cycle of 10 Dec 2026)
  runtime_errors the services logged errors while the suites or the fuzzing ran, also when the tests passed
                 (report/checks.json, from runtime_errors.py; 22 Dec 2026, observed in the cycle of 10 Dec 2026)

The Definition of Done (engine rules DOD-01 to DOD-03, 21 Dec 2026): the report also maps the run to every
item of the project's Definition of Done (project.yaml `dod`, else its SAT's), item by item: met, NOT MET, not
measured, to confirm by a person, or not checked by SAIL. A criterion without a test counts as not met there.
The table never changes the verdict: good enough is the bar for a run, done is what the Definition of Done says.

Reads report/verification.json, report/fuzz.json, report/checks.json, report/OPERATOR-PATCH.md and the
regression register.
Writes report/acceptance.json and report/acceptance.md.
Exit 0: good enough. Exit 7: not good enough. The orchestrator goes on either way.

Run: ./factory acceptance <component> <run-folder>
"""
import json
import re
import sys
from pathlib import Path

import yaml

from project import CFG, component_dir, engine_ref  # noqa: E402
import operator_fixes  # noqa: E402

DEFAULTS = {"cycle": None, "block": ["regressions", "server_errors", "criteria"], "criteria_min": 90,
            "regression_block_severity": ["blocker", "major"], "max_fix_rounds": 2}
KNOWN = ["regressions", "server_errors", "criteria", "stack", "coverage", "unstable", "security", "interfaces", "runtime_errors"]


def bar(comp):
    prof = yaml.safe_load((component_dir(comp) / "build.yaml").read_text(encoding="utf-8")) or {}
    return {**DEFAULTS, **(CFG.get("acceptance") or {}), **(prof.get("acceptance") or {})}


def severities(reg_md):
    """REG id -> severity, from an optional `Severity` column of the register. No column: major."""
    if not reg_md.exists():
        return {}
    col, out = None, {}
    for ln in reg_md.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if ln.startswith("| Id |"):
            col = next((i for i, c in enumerate(cells) if c.lower() == "severity"), None)
            continue
        m = re.match(r"^\| (REG-\d+) \|", ln)
        if m:
            sev = cells[col].lower() if col is not None and col < len(cells) and cells[col] else "major"
            out[m.group(1)] = sev
    return out


def dod_rows(items, res, s):
    """Map each Definition of Done item to the run: (id, item, result, detail). res: check -> (met, text);
    s: the verification summary. Pure, for the tests."""
    rows = []
    live, allp = s.get("criteria_live", 0), s.get("criteria_all_passing", 0)
    untested = live - s.get("criteria_with_a_scenario", 0)
    for it in items:
        c = it.get("check", "none")
        if c == "all_criteria":
            met = None if not live else allp == live
            rows.append((it["id"], it["item"], met, f"{allp} of {live} live criteria pass all their tests; "
                         f"{untested} have no test and count as not met"))
        elif c in KNOWN:
            met, text = res.get(c, (None, "not measured"))
            rows.append((it["id"], it["item"], met, f"from check {c}: {text}"))
        elif c == "person":
            rows.append((it["id"], it["item"], "person", f"to confirm by {it.get('who', 'a person')}"))
        else:
            rows.append((it["id"], it["item"], "none", "not checked by SAIL yet"))
    return rows


def criteria_check(s, minimum):
    """(met, detail) for the criteria bar. The exact share decides, not the rounded one shown: 566 of 629 is
    89.98 %, shown as 90.0 %, and below a 90 % bar (Quadrant run 2b)."""
    withsc, allp = s.get("criteria_with_a_scenario", 0), s.get("criteria_all_passing", 0)
    share = 100 * allp / withsc if withsc else 0.0
    return (share >= minimum, f"{allp} of {withsc} live criteria with a scenario pass all their scenarios "
                              f"({round(share, 1)} %, minimum {minimum} %); {s.get('criteria_live', 0) - withsc} "
                              f"live criteria have no scenario")


def load(p):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def main():
    comp, run = sys.argv[1], Path(sys.argv[2]).expanduser()
    b = bar(comp)
    rep = run / "report"
    ver = load(rep / "verification.json")
    if not ver:
        sys.exit(f"no {rep / 'verification.json'}: run verify.py first")
    s = ver["summary"]
    fuzz = (load(rep / "fuzz.json") or {}).get("summary")
    checks = load(rep / "checks.json") or {}
    sev = severities(component_dir(comp) / "regressions" / "REGRESSIONS.md")

    res = {}  # check -> (met: bool | None, text)
    blocking_sev = set(b["regression_block_severity"])
    bad = [i for i in s.get("regressions_failed", []) + s.get("regressions_without_a_scenario", [])
           if sev.get(i, "major") in blocking_sev]
    low = [i for i in s.get("regressions_failed", []) + s.get("regressions_without_a_scenario", []) if i not in bad]
    res["regressions"] = (not bad, f"{s.get('regression_scenarios_passed', 0)} of {s.get('regression_scenarios', 0)} "
                          f"regression scenarios passed" + (f"; came back or untested: {', '.join(bad)}" if bad else "")
                          + (f"; of a lower severity: {', '.join(low)}" if low else ""))
    if fuzz is None:
        res["server_errors"] = (None, "no fuzz result")
    else:
        res["server_errors"] = (fuzz.get("server_errors", 0) == 0, f"{fuzz.get('server_errors', 0)} server errors, "
                                f"{fuzz.get('findings', 0)} other fuzz findings")
    res["criteria"] = criteria_check(s, b["criteria_min"])
    for k, label in (("stack", "technology stack"), ("coverage", "own line coverage"), ("interfaces", "interfaces"),
                     ("size", "size"), ("runtime_errors", "runtime errors")):
        c = checks.get(k)
        if c is None or "not checked" in c.get("line", ""):
            res[k] = (None, f"{label}: not checked" + (f" ({c['line']})" if c else ""))
        else:
            res[k] = (c.get("ok"), f"{label}: {c.get('line', '')}")
    fl = s.get("unstable_scenarios", [])
    res["unstable"] = (not fl, f"{len(fl)} unstable scenarios") if s.get("rerun") else (None, "no rerun")

    sec = load(rep / "security.json")
    if not sec:
        res["security"] = (None, "no Semgrep or gitleaks scan")
    elif sec.get("new_findings") is None:
        res["security"] = (None, f"{sec.get('final')}; nothing to compare with")
    else:
        res["security"] = (sec["new_findings"] == 0, f"{sec.get('final')}; {sec['new_findings']} new since the start of the cycle")

    block = [k for k in b["block"] if k in KNOWN]
    failed_block = [k for k in block if res[k][0] is False]
    failed_scen = ver.get("failed", [])
    observed_issues = [k for k in KNOWN if k not in block and res[k][0] is False]
    if failed_block:
        verdict = "NOT GOOD ENOUGH"
    else:
        verdict = "GOOD ENOUGH"

    try:
        from project import dod
        dod_items = dod()
    except Exception:  # a project without a SAT still gets its verdict
        dod_items = []
    drows = dod_rows(dod_items, res, s)

    ops = operator_fixes.summary(run)
    out = {"verdict": verdict, "made_by": operator_fixes.made_by(ops),
           "operator": {k: v for k, v in ops.items() if k != "rows"}, "bar": b, "checks": {k: {"blocking": k in block, "met": v[0], "detail": v[1]}
                                                    for k, v in res.items()},
           "known_issues": {"failed_scenarios": len(failed_scen), "observed_checks_not_met": observed_issues,
                            "regressions_of_lower_severity": low},
           "dod": [{"id": i, "item": it, "result": {True: "met", False: "not met", None: "not measured"}.get(m, m),
                    "detail": d} for i, it, m, d in drows]}
    (rep / "acceptance.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    mark = {True: "met", False: "NOT MET", None: "not measured"}
    md = [f"# Acceptance: {comp}, {run.name}", "",
          f"Generated by {engine_ref('acceptance.py')} against the good enough bar"
          + (f" frozen on {b['cycle']}" if b.get("cycle") else "") + ".", "",
          f"**Verdict: {verdict}.**", "",
          f"Made by: {operator_fixes.made_by(ops)}.", "",
          "Good enough means three measured checks hold: no earlier bug comes back, fuzzing causes no server error, "
          "and at least the minimum share of tested criteria pass all their tests. Everything else is a known issue and never decides. "
          "Questions for the owners never decide.", "",
          "| Check | Blocking | Result | Detail |", "|---|---|---|---|"]
    md += [f"| {k} | {'yes' if k in block else 'observed'} | {mark[v[0]]} | {v[1]} |" for k, v in res.items()]
    if drows:
        dmark = {True: "met", False: "NOT MET", None: "not measured", "person": "to confirm", "none": "not checked"}
        md += ["", "## Definition of Done", "",
               "Each item of the project's Definition of Done (rules DOD-01 to DOD-03). This table never changes the "
               "verdict: good enough is the bar for a run, done is what the Definition of Done says.", "",
               "| Item | Result | Detail |", "|---|---|---|"]
        md += [f"| {it} | {dmark[m]} | {d} |" for _, it, m, d in drows]
    md += ["", "## Known issues", ""]
    if failed_scen:
        md += [f"Failed scenarios ({len(failed_scen)}), to sort into build bug, test bug, spec gap or environment "
               "in the report. A test bug is fixed in the suite, a spec gap goes to the owners; neither needs a new build.", ""]
        md += [f"- {x['feature']}: {x['name']}" for x in failed_scen] + [""]
    if observed_issues:
        md += ["Observed checks not met: " + ", ".join(observed_issues), ""]
    if low:
        md += ["Regressions of a lower severity that failed: " + ", ".join(low), ""]
    if not (failed_scen or observed_issues or low):
        md += ["None.", ""]
    if ops["fixes"]:
        md += ["## Hand fixes", "",
               "From report/OPERATOR-PATCH.md. A fix is taken over when the specification, the engine, a check or a "
               "prompt now catches or prevents it; an open one may be needed again in the next run.", ""]
        md += operator_fixes.to_md(ops) + [""]
    md += ["## Next step", ""]
    if verdict == "NOT GOOD ENOUGH":
        md += [f"Fix the blocking checks as a patch on this build (`./factory baseline {comp} {run} <next-run>`), "
               f"not by a new full run. At most {b['max_fix_rounds']} patch rounds per cycle; after that a person "
               "decides: take it with its known issues, or escalate.", ""]
    else:
        md += ["This build is the baseline of the cycle. Later fixes are patches on it (`./factory baseline`); "
               "build again from scratch only when the specification changes.", ""]
    (rep / "acceptance.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{verdict}" + (f": blocking checks not met: {', '.join(failed_block)}" if failed_block else ""))
    return 7 if failed_block else 0


if __name__ == "__main__":
    sys.exit(main())
