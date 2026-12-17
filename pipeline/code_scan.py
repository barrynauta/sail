#!/usr/bin/env python3
"""Static analysis and secret scan of a build, and the comparison of two scans (11 Dec 2026).

Why: Trivy only checks dependencies and images. Two outside sources asked for more:
- eu-LISA, "Generative AI in Software Development" (2026): AI code needs static analysis (e.g. SonarQube)
  and a secret scan, because AI code shows typical faults such as hard-coded secrets and injection.
- Shukla et al., IEEE ISTAS 2025: five rounds of asking a model to improve its code raised the number of
  vulnerabilities by 37.6 %. The factory has a fix round and patch rounds, so it compares a scan before
  and after each of them.

  code_scan.py scan <build-dir> <out-dir>          Semgrep + gitleaks + Opengrep; writes semgrep.json, gitleaks.json, opengrep.json, counts.json
  code_scan.py compare <before-dir> <after-dir>    prints the comparison; exit 0 either way

Semgrep runs with the build folder as project root: run from inside ~/src, it took the outer git repository as
root and skipped every file under a 'build/' path (its default ignore list). Rule sets: build.yaml
security.semgrep_configs, default p/owasp-top-ten, p/java, p/typescript (fetched from the Semgrep registry,
metrics off). gitleaks uses guidelines/gitleaks.toml (the default rules, minus scanner reports).

Opengrep (17 Dec 2026): the open-source fork of Semgrep CE (LGPL 2.1, opengrep/opengrep, Aikido one of its
maintainers) runs next to Semgrep, on a local copy of the open opengrep-rules (no registry call, nothing leaves the
machine). Rules: build.yaml security.opengrep_configs, default the java, typescript and javascript folders of
$OPENGREP_RULES (default ~/src/opengrep-rules). Its findings are kept apart under "observed" and do not enter the
cycle comparison: the good enough bar is frozen per cycle, so Opengrep only reports until the next cycle decides
whether it replaces Semgrep in the gate.

A finding is compared by rule, file and the text of the line, not by line number, so moved code is not new.
Missing tools are recorded as "not run"; nothing here stops a run. The result is an observed check.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent
GITLEAKS_CONFIG = ENGINE / "guidelines" / "gitleaks.toml"
DEFAULT_CONFIGS = ["p/owasp-top-ten", "p/java", "p/typescript"]
OPENGREP_RULES = Path(os.environ.get("OPENGREP_RULES", "~/src/opengrep-rules")).expanduser()
OPENGREP_DEFAULT = ["java", "typescript", "javascript"]
# 17 Dec 2026: test coverage reports (JaCoCo, lcov) and generated API clients are not code the writer
# wrote; excluding them took Opengrep from 208 to 67 findings on the four latest builds.
EXCLUDE = ["node_modules", "target", "dist", "build", ".venv", ".angular", "coverage", "security-scan",
           "jacoco-resources", "lcov-report", "generated"]


def _fp(*parts):
    return hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()[:16]


def scan(build, out, configs=None, opengrep_configs=None):
    build, out = Path(build), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    counts = {"semgrep": None, "secrets": None, "opengrep": None, "findings": {}, "observed": {}}
    sg = shutil.which("semgrep")
    if sg and build.exists():
        cmd = [sg, "scan", "--metrics", "off", "--no-git-ignore", "--project-root", ".", "--quiet", "--json",
               "-o", str(out / "semgrep.json")]
        for c in configs or DEFAULT_CONFIGS:
            cmd += ["--config", c]
        for e in EXCLUDE:
            cmd += ["--exclude", e]
        subprocess.run(cmd + ["."], cwd=build, capture_output=True, text=True, timeout=1800)
        data = json.loads((out / "semgrep.json").read_text() or "{}") if (out / "semgrep.json").exists() else {}
        by_sev = {}
        for r in data.get("results", []):
            sev = r.get("extra", {}).get("severity", "INFO")
            by_sev[sev] = by_sev.get(sev, 0) + 1
            line = (r.get("extra", {}).get("lines") or "").strip()
            counts["findings"][_fp("semgrep", r["check_id"], r["path"], line)] = {
                "tool": "semgrep", "rule": r["check_id"].split(".")[-1], "severity": sev, "file": r["path"],
                "line": r.get("start", {}).get("line")}
        counts["semgrep"] = {"total": len(data.get("results", [])), "by_severity": by_sev,
                             "errors": len(data.get("errors", [])), "configs": configs or DEFAULT_CONFIGS}
    og = shutil.which("opengrep") or (str(Path("~/.local/bin/opengrep").expanduser())
                                      if Path("~/.local/bin/opengrep").expanduser().exists() else None)
    og_cfgs = [str(Path(c).expanduser()) if "/" in c else str(OPENGREP_RULES / c)
               for c in (opengrep_configs or OPENGREP_DEFAULT)]
    og_cfgs = [c for c in og_cfgs if Path(c).exists()]
    if og and og_cfgs and build.exists():
        cmd = [og, "scan", "--no-git-ignore", "--project-root", ".", "--quiet", "--json", "-o", str(out / "opengrep.json")]
        for c in og_cfgs:
            cmd += ["--config", c]
        for e in EXCLUDE:
            cmd += ["--exclude", e]
        subprocess.run(cmd + ["."], cwd=build, capture_output=True, text=True, timeout=1800)
        data = json.loads((out / "opengrep.json").read_text() or "{}") if (out / "opengrep.json").exists() else {}
        by_sev = {}
        for r in data.get("results", []):
            sev = r.get("extra", {}).get("severity", "INFO")
            by_sev[sev] = by_sev.get(sev, 0) + 1
            line = (r.get("extra", {}).get("lines") or "").strip()
            counts["observed"][_fp("opengrep", r["check_id"], r["path"], line)] = {
                "tool": "opengrep", "rule": r["check_id"].split(".")[-1], "severity": sev, "file": r["path"],
                "line": r.get("start", {}).get("line")}
        counts["opengrep"] = {"total": len(data.get("results", [])), "by_severity": by_sev,
                              "errors": len(data.get("errors", [])), "configs": og_cfgs}
    gl = shutil.which("gitleaks")
    if gl and build.exists():
        rep = out / "gitleaks.json"
        cmd = [gl, "dir", str(build), "--no-banner", "--redact", "--report-format", "json",
               "--report-path", str(rep), "--exit-code", "0"]
        if GITLEAKS_CONFIG.exists():
            cmd += ["--config", str(GITLEAKS_CONFIG)]
        subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        data = json.loads(rep.read_text() or "[]") if rep.exists() else []
        for x in data:
            rel = str(Path(x["File"]).resolve().relative_to(build.resolve())) if x["File"].startswith(str(build)) else x["File"]
            counts["findings"][_fp("gitleaks", x["RuleID"], rel, x.get("Match", ""))] = {
                "tool": "gitleaks", "rule": x["RuleID"], "severity": "SECRET", "file": rel, "line": x.get("StartLine")}
        counts["secrets"] = {"total": len(data)}
    (out / "counts.json").write_text(json.dumps(counts, indent=1) + "\n", encoding="utf-8")
    return counts


def load(d):
    p = Path(d) / "counts.json"
    return json.loads(p.read_text()) if p.exists() else None


def summary(c):
    if not c:
        return "no scan"
    sg = c.get("semgrep")
    if sg is None:
        s = "Semgrep not run"
    elif not sg["total"]:
        s = "Semgrep 0"
    else:
        s = f"Semgrep {sg['total']} (" + ", ".join(f"{k} {v}" for k, v in sorted(sg["by_severity"].items())) + ")"
    g = "gitleaks not run" if c.get("secrets") is None else f"secrets {c['secrets']['total']}"
    og = c.get("opengrep")
    o = "Opengrep not run" if og is None else (f"Opengrep {og['total']} (observed)" if og["total"] else "Opengrep 0 (observed)")
    return f"{s}; {g}; {o}"


def compare(before, after):
    """New and gone findings between two scans. Returns (new, gone) lists of finding dicts."""
    a, b = (before or {}).get("findings", {}), (after or {}).get("findings", {})
    new = [b[k] for k in b.keys() - a.keys()]
    gone = [a[k] for k in a.keys() - b.keys()]
    return sorted(new, key=lambda f: (f["file"], f["line"] or 0)), sorted(gone, key=lambda f: (f["file"], f["line"] or 0))


def compare_md(title, before, after, label_a, label_b):
    new, gone = compare(before, after)
    lines = [f"## {title}", "", f"- {label_a}: {summary(before)}", f"- {label_b}: {summary(after)}",
             f"- New findings: {len(new)}; findings gone: {len(gone)}", ""]
    if new:
        lines += ["| New | Tool | Rule | Severity | File | Line |", "|---|---|---|---|---|---|"]
        lines += [f"| new | {f['tool']} | {f['rule']} | {f['severity']} | {f['file']} | {f['line']} |" for f in new[:50]]
        lines.append("")
    return lines, len(new)


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "scan":
        c = scan(sys.argv[2], sys.argv[3])
        print(summary(c))
    elif len(sys.argv) == 4 and sys.argv[1] == "compare":
        lines, _ = compare_md("Comparison", load(sys.argv[2]), load(sys.argv[3]), "before", "after")
        print("\n".join(lines))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
