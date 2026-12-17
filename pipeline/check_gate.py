#!/usr/bin/env python3
"""Step 30b: the gate before the writers start.

Passes when every blocker of steps 10a, 20b, 21b, 22b and 23b is closed by a decision in
<component>/decisions/decisions.json (or marked as an accepted risk), and every
glossary term with status proposed or open in validation/glossary.md appears in
decisions/glossary.md. Lists majors without a default (warning, not a failure).

Level of each decision (field "level"): the lowest specification level that holds it, so a
decision fed back into the specifications changes only that level. A business process changes
only when someone reading it would draw it differently (a step, actor, handover or failure exit).
Levels: bp-overview, bp-detailed, epic, l0, l1, story, contract, nfr, guidelines, design, glossary,
environment, method (see LEVELS). Field "bp_effect": none, confirms (matches a business process
step, changes nothing) or failure-path (a candidate for the detailed business process view, for
its owner to decide). Once any decision has a level, every decision needs a valid one; a
bp-overview or bp-detailed decision needs "bp_owner_approval", else the gate fails.

AI risk (pipeline/ai_risk.py): the governance layer declares the EU AI Act tier of the system and the
data level of what runs feed to AI (governance/ai-risk.yaml; a component may only make it stricter in
build.yaml ai_risk); the gate fails when the declaration is missing or loosened, the
data level is 4, or a model, provider or tool of build.yaml is not allowed at that level
(guidelines/ai-risk.yaml, provisional, to confirm against the AI@EC risk-level guidance).

Writes <component>/decisions/gate.md. Exit code 0 when the gate passes, 1 when not.

Run: python3 pipeline/check_gate.py contract-management
"""
import json
import re
import sys
from pathlib import Path

from project import ROOT as FACTORY, component_dir, engine_ref  # noqa: E402
import ai_risk  # noqa: E402
import yaml  # noqa: E402


def load(p, default):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def terms(md, statuses):
    out = []
    for r in md.splitlines():
        if not r.startswith("| ") or r.count("|") < 7 or r.startswith("| Term"):
            continue
        last = r.rstrip(" |").rsplit("|", 1)[-1].strip().lower()
        if any(last.startswith(s) for s in statuses):
            out.append(re.sub(r"[`*]", "", r.split("|")[1]).strip())
    return out


LEVELS = {
    "bp-overview": "Business process, overview: actors, steps and handovers on the happy path",
    "bp-detailed": "Business process, detailed: failure exits, where the flow ends and who is told",
    "epic": "Epic: capability and scope, what is in and out",
    "l0": "L0: functional description per feature, screens per role",
    "l1": "L1: rules, states, validations, messages",
    "story": "Story criteria: concrete examples, labels and texts",
    "contract": "OpenAPI: fields, status codes, limits, error format",
    "nfr": "Non-functional requirements: quality targets",
    "guidelines": "Outer layer, project-wide: API, coding and security guidelines and the technology stack (libraries, versions, repository layout)",
    "design": "Technical design: security, resilience, logging, integration mechanics",
    "glossary": "Glossary: terms and names",
    "environment": "Build and test environment only, not a specification",
    "method": "How the spec factory reads the sources, not a specification",
}
BP_EFFECTS = ("none", "confirms", "failure-path")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    name = sys.argv[1]
    comp = component_dir(name)
    v, d = comp / "validation", comp / "decisions"
    findings = [f | {"src": "20b"} for f in load(v / "ac-findings.json", [])] + \
               [f | {"src": "23b"} for f in load(v / "domain-findings.json", [])] + \
               [f | {"src": "21b"} for f in load(v / "api-findings.json", [])] + \
               [f | {"src": "22b"} for f in load(v / "bp-findings.json", [])] + \
               [f | {"src": "70"} for f in load(v / "run-findings.json", [])] + \
               [f | {"src": "10a"} for f in load(v / "input-scan.json", []) if f["severity"] != "info"]
    decisions = load(d / "decisions.json", [])
    closed = {}
    for dec in decisions:
        for fid in dec.get("closes", []):
            closed.setdefault(fid, []).append(dec)
    # 20b, 21b, 22b and 23b number with their own prefixes (F-, P-, B-, D-), the run feedback of step 70 with R- and the input scan of step 10a with I-, so ids are unique across them.
    blockers = [f for f in findings if f["severity"] == "blocker"]
    majors = [f for f in findings if f["severity"] == "major"]
    open_blockers = [f for f in blockers if f["id"] not in closed]
    risk = [f for f in blockers if f["id"] in closed and all(x.get("status") == "accepted risk" for x in closed[f["id"]])]
    majors_open = [f for f in majors if f["id"] not in closed]
    draft = (v / "glossary.md").read_text(encoding="utf-8") if (v / "glossary.md").exists() else ""
    final = (d / "glossary.md").read_text(encoding="utf-8") if (d / "glossary.md").exists() else ""
    to_decide = terms(draft, ("proposed", "open"))
    final_low = final.lower()
    undecided = [t for t in to_decide if t.split(",")[0].split("(")[0].strip().lower() not in final_low]
    unknown = sorted({fid for dec in decisions for fid in dec.get("closes", [])} - {f["id"] for f in findings})
    # Consistency warnings: error body formats, and findings closed by more than one decision.
    # A decision another one overrides (field overridden_by) no longer counts for consistency.
    text = " ".join(json.dumps(x, ensure_ascii=False) for x in decisions if not x.get("overridden_by"))
    formats = [f for f, rx in (("problem+json (RFC 7807/9457)", r"(?i)problem\+json|problem details|problem type|rfc ?(7807|9457)|\bProblem\b"),
                               ("error object with code and message", r"errorCode|errorMessage|\bError body\b|\{\s*\\?\"code\\?\"\s*:"))
               if re.search(rx, text)]
    multi = {fid: [x["id"] for x in decs] for fid, decs in closed.items() if len(decs) > 1}
    leveled = any("level" in x for x in decisions)
    bad_level = [x["id"] for x in decisions if leveled and (x.get("level") not in LEVELS or x.get("bp_effect", "none") not in BP_EFFECTS)]
    bp_unapproved = [x["id"] for x in decisions if str(x.get("level", "")).startswith("bp-") and not x.get("bp_owner_approval")]
    prof = yaml.safe_load((comp / "build.yaml").read_text(encoding="utf-8")) if (comp / "build.yaml").exists() else {}
    ai_ok, ai_err, ai_warn, ai_sum = ai_risk.check(prof)
    passed = not open_blockers and not undecided and bool(decisions) and not bad_level and not bp_unapproved and ai_ok

    md = [f"# Gate (step 30b): {name}", "",
          f"**{'PASSED' if passed else 'NOT PASSED'}.** Generated by " + engine_ref("check_gate.py") + ".", "",
          "| Check | Result |", "|---|---|",
          f"| Decisions | {len(decisions)} ({', '.join(f'{k} {v}' for k, v in sorted(__import__('collections').Counter(x.get('status', '?') for x in decisions).items()))}) |",
          f"| Blockers closed | {len(blockers) - len(open_blockers)} of {len(blockers)} ({len(risk)} only as accepted risk) |",
          f"| Majors with a default | {len(majors) - len(majors_open)} of {len(majors)} |",
          f"| Glossary terms decided | {len(to_decide) - len(undecided)} of {len(to_decide)} |",
          f"| Decisions citing unknown finding ids | {len(unknown)} |",
          f"| AI risk (tier, data level, providers) | {'passed' if ai_ok else 'NOT passed'}"
          + (f": {ai_sum['ai_act_tier']}, level {ai_sum['data_level']}, {', '.join(ai_sum['providers']) or 'none'}" if ai_sum else "") + " |", ""]
    md += ai_risk.markdown(ai_ok, ai_err, ai_warn, ai_sum)
    if open_blockers:
        md += ["## Blockers without a decision", ""] + [f"- {f['id']} ({f['src']}): {f['finding'][:160]}" for f in open_blockers] + [""]
    if undecided:
        md += ["## Glossary terms not in the final glossary", ""] + [f"- {t}" for t in undecided] + [""]
    if risk:
        md += ["## Blockers closed only as accepted risk", ""] + [f"- {f['id']}: {f['finding'][:160]}" for f in risk] + [""]
    if majors_open:
        md += ["## Majors without a default (warning)", ""] + [f"- {f['id']} ({f['src']}): {f['finding'][:160]}" for f in majors_open] + [""]
    if len(formats) > 1:
        md += ["## Warning: more than one error body format", "",
               "The decisions mention " + " and ".join(formats) + ". Check that one format applies to the whole component.", ""]
    if multi:
        md += ["## Warning: findings closed by more than one decision", "",
               "Check that these decisions agree.", ""] + [f"- {fid}: {', '.join(ids)}" for fid, ids in sorted(multi.items())] + [""]
    if unknown:
        md += ["## Unknown ids in `closes`", "", ", ".join(unknown), ""]
    if leveled:
        from collections import Counter
        per = Counter(x.get("level") for x in decisions)
        md += ["## Decisions by specification level", "",
               "Each decision lands at the lowest level that can hold it. A business process changes only when its picture would.", "",
               "| Level | Decisions | Ids |", "|---|---|---|"]
        md += [f"| {LEVELS[lv]} | {per.get(lv, 0)} | {', '.join(x['id'] for x in decisions if x.get('level') == lv)} |" for lv in LEVELS]
        eff = {e: [x["id"] for x in decisions if x.get("bp_effect", "none") == e] for e in BP_EFFECTS}
        md += ["", f"Effect on the business process: changes it {sum(per.get(l, 0) for l in ('bp-overview', 'bp-detailed'))}, "
               f"confirms a step {len(eff['confirms'])} ({', '.join(eff['confirms']) or 'none'}), "
               f"failure-path candidates for its owner {len(eff['failure-path'])} ({', '.join(eff['failure-path']) or 'none'}).", ""]
        if bad_level:
            md += ["## Decisions without a valid level or bp_effect", "", ", ".join(bad_level), ""]
        if bp_unapproved:
            md += ["## Business process decisions without the business process owner's approval", "", ", ".join(bp_unapproved), ""]
    else:
        md += ["## Warning: the decisions carry no level", "", "Add a field level to each decision (check_gate.py LEVELS).", ""]
    d.mkdir(exist_ok=True)
    (d / "gate.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{name}: gate {'passed' if passed else 'NOT passed'}; blockers open {len(open_blockers)}, "
          f"terms undecided {len(undecided)}, majors without default {len(majors_open)}; "
          f"error body formats seen {len(formats)} (warning if 2), findings with several decisions {len(multi)}; "
          f"levels {'missing' if not leveled else f'invalid {len(bad_level)}, business process without owner approval {len(bp_unapproved)}'}; "
          f"AI risk {'passed' if ai_ok else 'NOT passed: ' + '; '.join(ai_err)}")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
