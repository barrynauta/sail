#!/usr/bin/env python3
"""Step 70a: trace the test results of a build run back to the specification.

Reads the behave JSON results in <run>/tests/work/reports/*.json (or the files given with
--results), the component's inventory and decisions, and the rules. Every scenario carries
tags naming what it checks: @AC_<story>_<ACn>, @Dnn / @Enn and rule ids. The script counts,
per acceptance criterion, decision and rule, the scenarios and how many passed, and writes
the traceability matrix.

Writes <run>/report/verification.json and verification.md.

Run: ./factory verify <component> <run-folder> [--results file.json ...]
"""
import argparse
import json

import yaml
import re
import sys
from collections import defaultdict
from pathlib import Path

from project import component_dir, engine_ref, load_rules  # noqa: E402


def scenarios(paths):
    out = []
    for p in paths:
        src = [p]
        data = json.loads(Path(p).read_text(encoding="utf-8"))
        # Only behave JSON (a list of features); skip other reports in the folder, such as axe results.
        if not isinstance(data, list) or not all(isinstance(f, dict) and f.get("keyword") == "Feature" for f in data):
            print(f"skipped {p}: not behave JSON", file=sys.stderr)
            continue
        for feat in data:
            ftags = [t.lstrip("@") for t in feat.get("tags", [])]
            for el in feat.get("elements", []):
                if el.get("type") == "background":
                    continue
                tags = ftags + [t.lstrip("@") for t in el.get("tags", [])]
                steps = el.get("steps", [])
                statuses = [s.get("result", {}).get("status", "skipped") for s in steps]
                status = el.get("status") or ("failed" if "failed" in statuses or "error" in statuses
                                              else "passed" if statuses and all(x == "passed" for x in statuses)
                                              else "skipped")
                out.append({"feature": feat.get("name", ""), "name": el.get("name", ""), "tags": tags,
                            "status": status, "file": el.get("location", feat.get("location", "")), "_src": src})
    # Several result files (for example API, store-down and UI runs) each list the other scenarios as skipped.
    # Keep one record per scenario: a failed or passed result wins over skipped; the last real result wins.
    # Key by feature file without the line number, name and occurrence: a suite step may edit a feature file
    # between two runs, which shifts lines, so file:line would count one scenario twice (run 6 of the first project).
    merged, seen = {}, {}
    for s in out:
        base = (s["file"].rsplit(":", 1)[0], s["name"])
        n = seen.get((id(s["_src"]),) + base, 0)
        seen[(id(s["_src"]),) + base] = n + 1
        key = base + (n,)
        if s["status"] not in ("passed", "failed"):
            s["status"] = "skipped"      # untested, undefined and the like are no result
        if key not in merged or s["status"] != "skipped":
            merged[key] = {**s, "key": "|".join(map(str, key))}
    return [{k: v for k, v in s.items() if k != "_src"} for s in merged.values()]


# Decision statuses that only a person sets. A regression can be retired only by such a decision.
PERSON_STATUSES = ("approved", "confirmed")


def regressions(reg_md, decisions):
    """REG id -> {retired_by, retired}, from the register table (last column: Retired by)."""
    if not reg_md.exists():
        return {}
    status = {d["id"]: str(d.get("status", "")).lower() for d in decisions}
    out = {}
    for ln in reg_md.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| (REG-\d+) \|", ln)
        if not m:
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        by = cells[-1] if len(cells) >= 6 else ""
        ids = re.findall(r"\b[DEQ]\d+\b", by)
        ok = bool(ids) and all(status.get(i, "").startswith(PERSON_STATUSES) for i in ids)
        out[m.group(1)] = {"retired_by": by, "retired": ok}
    return out


def run_scope(comp):
    """(story ids, criterion ids) of build.yaml `scope`: `stories` (a list, or text with the ids up to the first
    semicolon; empty: the whole spec) and `left_out` (criteria of those stories a person left out of this run,
    for example criteria that need a later phase, each with its reason in the build profile)."""
    f = comp / "build.yaml"
    prof = (yaml.safe_load(f.read_text(encoding="utf-8")) if f.exists() else {}) or {}
    sc = prof.get("scope") if isinstance(prof.get("scope"), dict) else {}
    st = sc.get("stories")
    text = " ".join(map(str, st)) if isinstance(st, list) else str(st or "")
    stories = set(re.findall(r"\b[A-Z][A-Z0-9]*-\d+\b", text.split(";")[0]))
    left = set()
    for item in sc.get("left_out") or []:
        ids = item.get("criteria") if isinstance(item, dict) else item
        for c in (ids if isinstance(ids, list) else [ids]):
            left.add(str(c).replace(" ", "/"))
    return stories, left


SUITE_RESULTS = ("api.json", "ui.json", "load.json")


def own_results(folder):
    """The result files run.sh writes (api, ui, load), in that order, as far as they exist."""
    return [folder / n for n in SUITE_RESULTS if (folder / n).is_file()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("component")
    ap.add_argument("run")
    ap.add_argument("--results", nargs="*")
    a = ap.parse_args()
    comp = component_dir(a.component)
    run = Path(a.run).expanduser()
    # Only the suite's own result files, one per run.sh mode. Any other JSON in reports/ is not a result of this
    # build: dry-run.json (a behave dry run, run 8 of the first project), a writer's tries (ui-try.json) or copies
    # kept by hand (Quadrant run 2b counted 8 scenarios of an older build as unstable that way).
    results = a.results or own_results(run / "tests/work/reports")
    sc = scenarios(results)
    # Stability (9 Dec 2026): the rerun step runs the suite a second time on the same build, into
    # reports/rerun/. A scenario whose result differs between the two runs is unstable: it counts as
    # failed, never as a pass, and is listed for review.
    rerun = own_results(run / "tests/work/reports/rerun") if not a.results else []
    second = {s["key"]: s["status"] for s in scenarios(rerun)} if rerun else {}
    flaky = []
    for s in sc:
        r2 = second.get(s["key"])
        if r2 in ("passed", "failed") and s["status"] in ("passed", "failed") and r2 != s["status"]:
            flaky.append(f"{s['feature']}: {s['name']} ({s['status']}, then {r2})")
            s["status"], s["flaky"] = "failed", True
    inv = json.loads((comp / "inventory/inventory.json").read_text(encoding="utf-8"))
    decisions = json.loads((comp / "decisions/decisions.json").read_text(encoding="utf-8"))
    rules = load_rules()
    # A decision may retire criteria (field "retires": criterion id -> decision id, added 3 Dec 2026 for
    # Onboarding R-023); they leave the live count like criteria struck through in Jira.
    retired = {i: d["id"] for d in decisions for i in (d.get("retires") or {})}
    live = [a_["id"] for s in inv["stories"] for a_ in s["acs"] if not a_["struck"] and a_["id"] not in retired]
    # Run scope (21 Dec 2026, Quadrant run 1): build.yaml `scope.stories` may name the stories a run builds (a list,
    # or text holding their ids). Criteria of other stories are out of scope: not live for this run, counted apart,
    # so a phased build is judged on its own phase (run 1 scored 41 % only because the app's 348 criteria counted).
    in_scope, left_out = run_scope(comp)
    out_of_scope = [i for i in live if (in_scope and i.split("/")[0] not in in_scope) or i in left_out]
    live = [i for i in live if i not in set(out_of_scope)]

    by = {"ac": defaultdict(list), "decision": defaultdict(list), "rule": defaultdict(list)}
    for s in sc:
        for t in s["tags"]:
            m = re.match(r"AC_(.+)_(AC[\d.]+)$", t)
            if m:
                by["ac"][f"{m.group(1)}/{m.group(2)}"].append(s)
            elif re.match(r"^[DEQ]\d+$", t):
                by["decision"][t].append(s)
            elif t in rules:
                by["rule"][t].append(s)

    def stat(lst):
        return {"scenarios": len(lst), "passed": sum(x["status"] == "passed" for x in lst),
                "failed": sum(x["status"] == "failed" for x in lst)}

    ac_rows = {i: stat(by["ac"].get(i, [])) for i in live}
    dec_rows = {d["id"]: stat(by["decision"].get(d["id"], [])) for d in decisions}
    rule_rows = {r: stat(lst) for r, lst in sorted(by["rule"].items())}
    unknown_ac = sorted(set(by["ac"]) - set(live))
    tot = stat(sc)
    # Regressions: scenarios tagged @regression, one REG- id each; every REG id in the register needs one.
    reg_sc = [s for s in sc if "regression" in s["tags"]]
    reg_md = comp / "regressions" / "REGRESSIONS.md"
    reg_rows = regressions(reg_md, decisions)
    reg_ids = sorted(reg_rows)
    reg_retired = {i: r["retired_by"] for i, r in reg_rows.items() if r["retired"]}
    reg_bad_retire = {i: r["retired_by"] for i, r in reg_rows.items() if r["retired_by"] and not r["retired"]}
    reg_live = [i for i in reg_ids if i not in reg_retired]
    reg_tested = {t for s in reg_sc for t in s["tags"] if t.startswith("REG-")}
    reg_failed = sorted({t for s in reg_sc if s["status"] == "failed" for t in s["tags"] if t in reg_live})
    reg_missing = [i for i in reg_live if i not in reg_tested]
    # A bug that came back, or a live regression with no scenario. Whether it blocks the run is decided by
    # acceptance.py from the REG id's severity and the good enough bar (10 Dec 2026). Only a person retires a REG id.
    blocked = bool(reg_failed or reg_missing)
    summary = {
        "component": a.component, "run": run.name, "result_files": [str(p) for p in results],
        "scenarios": tot["scenarios"], "passed": tot["passed"], "failed": tot["failed"],
        "skipped": tot["scenarios"] - tot["passed"] - tot["failed"],
        "criteria_live": len(live),
        "criteria_retired_by_decision": len(retired),
        "criteria_out_of_scope": len(out_of_scope),
        "criteria_with_a_scenario": sum(1 for v in ac_rows.values() if v["scenarios"]),
        "criteria_all_passing": sum(1 for v in ac_rows.values() if v["scenarios"] and v["passed"] == v["scenarios"]),
        "decisions": len(decisions),
        "decisions_with_a_scenario": sum(1 for v in dec_rows.values() if v["scenarios"]),
        "decisions_all_passing": sum(1 for v in dec_rows.values() if v["scenarios"] and v["passed"] == v["scenarios"]),
        "rules_tested": len(rule_rows),
        "tags_naming_unknown_criteria": unknown_ac,
        "regressions": len(reg_ids), "regression_scenarios": len(reg_sc),
        "regression_scenarios_passed": sum(s["status"] == "passed" for s in reg_sc),
        "regressions_failed": reg_failed, "regressions_without_a_scenario": reg_missing,
        "regressions_retired": reg_retired, "regressions_retired_without_a_valid_decision": reg_bad_retire,
        "regressions_ok": not blocked,
        "rerun": bool(rerun), "unstable_scenarios": flaky,
    }
    out = run / "report"
    out.mkdir(exist_ok=True)
    (out / "verification.json").write_text(json.dumps({"summary": summary, "criteria": ac_rows, "decisions": dec_rows,
                                                       "rules": rule_rows,
                                                       "failed": [s for s in sc if s["status"] == "failed"]},
                                                      indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    pct = lambda n, d: f"{n} of {d} ({round(100 * n / d) if d else 0}%)"  # noqa: E731
    md = [f"# Verification (step 70a): {a.component}, {run.name}", "",
          "Generated by " + engine_ref("verify.py") + " from the suite's results and the step 12 and 30 ids.", ""]
    if blocked:
        md += ["**Regressions: not all passed.** " + "; ".join(x for x in [
            ("a bug came back: " + ", ".join(reg_failed)) if reg_failed else "",
            ("regressions without a scenario: " + ", ".join(reg_missing)) if reg_missing else ""] if x)
            + ". Whether this blocks the run depends on the REG id's severity: see `acceptance.md`. "
              "Only a person retires a REG id, with an approved or confirmed decision named in `Retired by`.", ""]
    else:
        md += ["**Regressions: all passed.** Every live regression has a scenario and passed. The verdict of the run is in `acceptance.md`.", ""]
    md += ["| Measure | Result |", "|---|---|",
          f"| Scenarios passed | {pct(tot['passed'], tot['scenarios'])}; failed {tot['failed']}, skipped {summary['skipped']} |",
          f"| Criteria retired by a decision | {len(retired)} |",
          f"| Criteria out of the run's scope (build.yaml scope.stories and scope.left_out) | {len(out_of_scope)} |",
          f"| Live criteria with a scenario | {pct(summary['criteria_with_a_scenario'], len(live))} |",
          f"| Live criteria with all scenarios passing | {pct(summary['criteria_all_passing'], len(live))} |",
          f"| Decisions with a scenario | {pct(summary['decisions_with_a_scenario'], len(decisions))} |",
          f"| Decisions with all scenarios passing | {pct(summary['decisions_all_passing'], len(decisions))} |",
          f"| Rules tested | {len(rule_rows)} |",
          f"| Unstable scenarios (result changed in the second run) | " + (f"{len(flaky)}, counted as failed |" if rerun else "not measured: no second run |"),
          f"| Regression scenarios passed | {pct(summary['regression_scenarios_passed'], len(reg_sc))}; regressions in the register {len(reg_ids)} |", ""]
    if reg_failed:
        md += ["A bug came back (regressions failing): " + ", ".join(reg_failed), ""]
    if reg_missing:
        md += ["Regressions without a scenario in this suite: " + ", ".join(reg_missing), ""]
    if reg_retired:
        md += ["Regressions retired by a decision: " + ", ".join(f"{i} ({d})" for i, d in reg_retired.items()), ""]
    if reg_bad_retire:
        md += ["Retired by a decision that does not exist or is not approved or confirmed by a person, so still live: "
               + ", ".join(f"{i} ({d})" for i, d in reg_bad_retire.items()), ""]
    if flaky:
        md += ["Unstable scenarios, counted as failed until reviewed: "] + [f"- {x}" for x in flaky] + [""]
    if unknown_ac:
        md += ["Tags naming criteria that are not live: " + ", ".join(unknown_ac), ""]
    md += ["## Failed scenarios", "", "| Feature | Scenario | Tags |", "|---|---|---|"]
    md += [f"| {s['feature']} | {s['name']} | {' '.join(s['tags'])} |" for s in sc if s["status"] == "failed"] or ["| none | | |"]
    md += ["", "## Traceability: criteria", "", "| Criterion | Scenarios | Passed | Failed |", "|---|---|---|---|"]
    md += [f"| `{i}` | {v['scenarios']} | {v['passed']} | {v['failed']} |" for i, v in ac_rows.items()]
    md += ["", "## Traceability: decisions", "", "| Decision | Scenarios | Passed | Failed |", "|---|---|---|---|"]
    md += [f"| {i} | {v['scenarios']} | {v['passed']} | {v['failed']} |" for i, v in dec_rows.items()]
    md += ["", "## Rules tested", "", "| Rule | Scenarios | Passed | Failed |", "|---|---|---|---|"]
    md += [f"| {i} | {v['scenarios']} | {v['passed']} | {v['failed']} |" for i, v in rule_rows.items()]
    (out / "verification.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=1))
    if blocked:
        print(f"REGRESSIONS: came back {reg_failed or 'none'}, without a scenario {reg_missing or 'none'}",
              file=sys.stderr)
        sys.exit(3)


if __name__ == "__main__":
    main()
