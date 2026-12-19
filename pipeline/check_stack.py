#!/usr/bin/env python3
"""Step 70a (part): check a build against the project's technology stack.

The stack is part of the specifications (the outer layer, next to the API and coding guidelines):
the component's build.yaml (or project.yaml as default) `technology_stack` names a YAML file with the parent, framework, libraries and versions,
the frontend packages and the repository layout (added 9 Dec 2026, after Off-boarding run 5 chose
its own Spring Boot version, router and UI framework).

Reads every pom.xml and package.json of <run>/build/work (not under node_modules or target) and
compares them with the stack. A version given in the stack must match exactly when the build
declares it; a version the build leaves to the parent is managed and passes. A library the stack
lists under not_used fails when present. Each repository root (the folder of a pom.xml or of a
package.json) must hold the files of repository.required.

Writes <run>/report/stack.json and stack.md. Exit 4 when anything does not match: the run goes on
but is not accepted until the build matches or a person-approved decision records the deviation.

Build systems (19 Dec 2026): the stack may name its build systems, `build_systems: [maven, npm, swiftpm]`.
Without that list the check reads Maven when the stack has a `backend` section and npm when it has a
`frontend` section, as before. Maven and npm keep their detailed checks here; every other build system is
read through build_readers.py and checked against the stack's section of the same name (language
version, platforms, required packages, not_used). A build system the stack names but no reader knows is
reported "not checked" and does not count as a mismatch.

Approved deviations (13 Dec 2026): a decision in <component>/decisions/decisions.json with status approved and
a field stack_deviation, {"items": ["spring-boot-starter-data-jpa"], "runs": ["simpl-open-offboarding-run8"]},
turns each not matching row whose check names one of the items into "approved (D<id>)"; it no longer counts as
a mismatch. "runs" is optional: without it the deviation holds for every run of the component.

Run: python3 check_stack.py <component> <run-folder> [--out <folder>]   (default <run>/report; the fix round
uses report/checks/before-fix)
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

import build_readers
from project import CFG, ROOT, component_dir, engine_ref  # noqa: E402

NS = {"m": "http://maven.apache.org/POM/4.0.0"}


def approved_deviations(comp, run):
    """Approved decisions with a stack_deviation that holds for this run: [{id, items}]."""
    f = component_dir(comp) / "decisions" / "decisions.json"
    if not f.exists():
        return []
    out = []
    for d in json.loads(f.read_text(encoding="utf-8")):
        sd = d.get("stack_deviation")
        if not sd or d.get("status") != "approved":
            continue
        if sd.get("runs") and Path(run).name not in sd["runs"]:
            continue
        out.append({"id": d["id"], "items": sd.get("items") or []})
    return out


def text(el, path):
    x = el.find(path, NS)
    return x.text.strip() if x is not None and x.text else ""


def _own_props(root):
    el = root.find("m:properties", NS)
    return {c.tag.split("}")[1]: (c.text or "").strip() for c in (list(el) if el is not None else [])}


def _inherited_props(root, depth=0):
    """Properties of the parent chain, read from the local Maven repository (~/.m2); the nearest wins.
    A build that takes a version from the parent (${shedlock-spring}) then resolves as Maven would."""
    par = root.find("m:parent", NS)
    if par is None or depth > 8:
        return {}
    g, a, v = text(par, "m:groupId"), text(par, "m:artifactId"), text(par, "m:version")
    f = Path.home() / ".m2/repository" / g.replace(".", "/") / a / v / f"{a}-{v}.pom"
    if not f.is_file():
        return {}
    proot = ET.parse(f).getroot()
    out = _inherited_props(proot, depth + 1)
    out.update(_own_props(proot))
    return out


def pom_facts(p):
    root = ET.parse(p).getroot()
    props = _inherited_props(root)
    props.update(_own_props(root))
    deps = {}
    for d in root.iter("{http://maven.apache.org/POM/4.0.0}dependency"):
        a = text(d, "m:artifactId")
        v = text(d, "m:version")
        m = re.fullmatch(r"\$\{(.+)\}", v)
        deps[a] = props.get(m.group(1), v) if m else v
    plugins = {text(x, "m:artifactId"): text(x, "m:version") for x in root.iter("{http://maven.apache.org/POM/4.0.0}plugin")}
    par = root.find("m:parent", NS)
    parent = (text(par, "m:groupId"), text(par, "m:artifactId"), text(par, "m:version")) if par is not None else ("", "", "")
    java = props.get("java.version") or props.get("maven.compiler.release") or ""
    return {"parent": parent, "deps": deps, "plugins": plugins, "java": java}


def item(x):
    return (x, None) if isinstance(x, str) else (x["artifact"], str(x["version"]) if x.get("version") else None)


def main():
    comp, run = sys.argv[1], Path(sys.argv[2]).expanduser()
    # The component's build.yaml names its domain's stack; project.yaml may give a default.
    rel = (yaml.safe_load((component_dir(comp) / "build.yaml").read_text(encoding="utf-8")) or {}).get("technology_stack") \
        or CFG.get("technology_stack")
    out = Path(sys.argv[sys.argv.index("--out") + 1]).expanduser() if "--out" in sys.argv else run / "report"
    out.mkdir(parents=True, exist_ok=True)
    if not rel or not (ROOT / rel).exists():
        (out / "stack.md").write_text("# Technology stack check\n\nNo `technology_stack` in build.yaml or project.yaml: not checked.\n")
        print("no technology_stack in project.yaml: not checked")
        return
    st = yaml.safe_load((ROOT / rel).read_text(encoding="utf-8"))
    work = run / "build/work"
    # stubs/ hold the test doubles of other components (the run's stack), not the component itself.
    skip = lambda p: any(x in p.parts for x in ("node_modules", "target", "dist", ".git", "stubs"))  # noqa: E731
    systems = [str(x).lower() for x in (st.get("build_systems") or
                                        (["maven"] if st.get("backend") else []) + (["npm"] if st.get("frontend") else []))]
    poms = [p for p in work.rglob("pom.xml") if not skip(p)] if "maven" in systems else []
    pkgs = [p for p in work.rglob("package.json") if not skip(p)] if "npm" in systems else []
    rows = []  # (area, check, expected, found, ok)

    def add(area, check, exp, found, ok, note=None):
        rows.append({"area": area, "check": check, "expected": exp, "found": found, "ok": bool(ok), **({"note": note} if note else {})})

    be = (st.get("backend") or {}) if "maven" in systems else {}
    if be and not poms:
        add("backend", "pom.xml", "a Maven build", "none", False)
    for p in poms:
        f = pom_facts(p)
        where = str(p.relative_to(work))
        par = be.get("parent") or {}
        if par:
            exp = f"{par['group']}:{par['artifact']}:{par['version']}"
            add("backend", f"parent ({where})", exp, ":".join(f["parent"]), ":".join(f["parent"]) == exp)
        jv = str((be.get("language") or {}).get("version") or "")
        if jv:
            add("backend", "Java version", jv, f["java"] or "not set (parent default)", f["java"] in (jv, ""))
        for lst, label in ((be.get("simpl_libraries") or [], "Simpl library"), (be.get("required") or [], "required"),
                           (be.get("test") or [], "test library")):
            for x in lst:
                a, v = item(x)
                found = f["deps"].get(a)
                ok = found is not None and (not v or not found or found == v)
                add("backend", f"{label} {a}", v or "present", "missing" if found is None else (found or "managed"), ok)
        fm = be.get("formatting") or {}
        if fm and fm.get("via") == (be.get("parent") or {}).get("artifact"):
            add("backend", f"formatter {fm['tool']}", f"from {fm['via']}", "inherited" if f["parent"][1] == fm["via"] else "no such parent",
                f["parent"][1] == fm["via"] and fm["tool"] not in f["plugins"] or f["plugins"].get(fm["tool"]) in ("", None))
        elif fm:
            found = f["plugins"].get(fm["tool"])
            add("backend", f"formatter {fm['tool']}", str(fm.get("version") or "present"),
                "missing" if found is None else (found or "managed"),
                found is not None and (not found or found == str(fm.get("version"))))
        for bad in be.get("not_used") or []:
            hit = [a for a in f["deps"] if bad.split()[0].lower() in a.lower()]
            if bad.split()[0].lower() in ("flyway",):
                add("backend", f"not used: {bad}", "absent", ", ".join(hit) or "absent", not hit)

    fe = (st.get("frontend") or {}) if "npm" in systems else {}
    ui_pkgs = [p for p in pkgs if (json.loads(p.read_text(encoding="utf-8")).get("dependencies"))]
    if fe and not ui_pkgs:
        add("frontend", "package.json", "a frontend build", "none", False)
    for p in ui_pkgs:
        j = json.loads(p.read_text(encoding="utf-8"))
        d = {**j.get("dependencies", {}), **j.get("devDependencies", {})}
        where = str(p.relative_to(work))
        for a, v in (fe.get("packages") or {}).items():
            found = d.get(a)
            add("frontend", f"{a} ({where})", str(v), found or "missing", found is not None and found.lstrip("^~=") == str(v).lstrip("^~="))
        for a, v in {**(fe.get("test") or {}), **(fe.get("build") or {})}.items():
            found = d.get(a)
            add("frontend", f"{a}", str(v), found or "missing", found is not None and found.lstrip("^~=") == str(v).lstrip("^~="))
        for bad in fe.get("not_used") or []:
            k = bad.split()[0].lower()
            if k in ("vue",):
                hit = [a for a in d if a.lower() == k or a.lower().startswith(k + "-") or a.lower().startswith("@" + k)]
                add("frontend", f"not used: {bad}", "absent", ", ".join(hit) or "absent", not hit)
        if fe.get("package_manager") == "yarn":
            add("frontend", "yarn.lock", "present", "present" if (p.parent / "yarn.lock").exists() else "missing",
                (p.parent / "yarn.lock").exists())

    other_roots = set()
    for sysname in systems:
        if sysname in ("maven", "npm"):
            continue
        reader = build_readers.READERS.get(sysname)
        if not reader or not reader["read"]:
            add(sysname, "build system", "a reader", "none", True,
                note=f"not checked: no reader for {sysname} (pipeline/build_readers.py)")
            continue
        found = build_readers.manifests(work, sysname)
        if not found:
            add(sysname, reader["manifest"], f"a {sysname} build", "none", False)
        for m in found:
            other_roots.add(m.parent)
            for r in build_readers.generic_rows(sysname, st.get(sysname) or {}, reader["read"](m), str(m.relative_to(work))):
                add(*r)

    manifest_names = {r["manifest"] for r in build_readers.READERS.values()}
    req = (st.get("repository") or {}).get("required") or []
    for root in sorted({p.parent for p in poms} | {p.parent for p in ui_pkgs} | other_roots):
        for r in req:
            names = [n.strip() for n in re.sub(r"\(.*?\)", "", r).split(" or ")]
            if any(n in manifest_names for n in names):
                continue
            if r.startswith("openapi/") and not (root / "pom.xml").exists():
                continue
            ok = any((root / n.rstrip("/")).exists() for n in names)
            add("repository", f"{r.split(' (')[0]} in {root.relative_to(work) or '.'}", "present",
                "present" if ok else "missing", ok)

    for r in rows:
        if r["ok"]:
            continue
        for d in approved_deviations(comp, run):
            if any(re.search(r"\b" + re.escape(i) + r"\b", r["check"]) for i in d["items"]):
                r["ok"], r["approved"] = True, d["id"]
                r["found"] += f" (approved deviation {d['id']})"
                break
    bad = [r for r in rows if not r["ok"]]
    (out / "stack.json").write_text(json.dumps({"stack": rel, "checks": len(rows), "failed": len(bad), "rows": rows},
                                               indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    md = [f"# Technology stack check: {comp}, {run.name}", "",
          f"Generated by {engine_ref('check_stack.py')} against `{rel}` (collected {st.get('collected', '?')}).", "",
          f"**{'Stack: matches.' if not bad else f'Stack: {len(bad)} of {len(rows)} checks do not match. The run is not accepted until the build matches, or a person-approved decision records each deviation.'}**",
          "", "| Area | Check | Expected | Found | OK |", "|---|---|---|---|---|"]
    md += [f"| {r['area']} | {r['check']} | {r['expected']} | {r['found']} | "
           f"{('approved ' + r['approved']) if r.get('approved') else (r['note'] if r.get('note') else ('yes' if r['ok'] else 'NO'))} |"
           for r in rows]
    (out / "stack.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"stack: {len(rows) - len(bad)} of {len(rows)} checks match")
    if bad:
        sys.exit(4)


if __name__ == "__main__":
    main()
