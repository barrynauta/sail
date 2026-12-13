#!/usr/bin/env python3
"""Lint the WireMock stubs of a build against the OpenAPI files of its input.

  python3 stub_lint.py <run_dir> [--md FILE] [--json FILE]

Why (13 Dec 2026): in Off-boarding run 8 the code writer called the agents on a wrong path, and its own agent
stub answered that wrong path for every host (a catch-all on /v1, priority 10). The build's own tests stayed
green; the held-out and the suite failed 101 API scenarios. A stub that answers what no specification has
hides a wrong call instead of refusing it.

Findings (one per mapping; a file may hold one mapping or {"mappings": [...]}):
  CATCH_ALL     error    the mapping has no URL matcher, or its pattern ends in a wildcard over several
                         segments (.* or .+ outside a [class]): it answers paths nobody specified
  BASE_DIFFERS  error    the mapping's path ends with an operation's path but not with its server path
                         (the run 8 error, now on the stub side); warning when the stub has a fixed stack
                         prefix (/usersroles) in place of the server path: then the build reads its base URL
                         from configuration, and only production configuration shows whether it is right
  NO_SPEC       warning  no operation of any input specification matches the mapping's method and path
  HOST_BLIND    warning  other mappings in the same folder match on the Host header (one WireMock for many
                         hosts) and this one does not: it answers for every host

Mappings under a folder named __files, or with a name starting with 'admin', are not stubs of a service.
An observed check: it reports, it never stops a run.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import interfaces  # noqa: E402

SKIP_DIRS = ("node_modules", ".git", "__files", "target", "dist", ".venv")


def mapping_files(run_dir):
    work = Path(run_dir) / "build/work"
    for p in sorted(work.rglob("*.json")):
        if any(s in p.parts for s in SKIP_DIRS) or "mappings" not in p.parts:
            continue
        yield p


def mappings_of(path):
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []
    ms = d.get("mappings") if isinstance(d, dict) and "mappings" in d else [d]
    return [m for m in ms if isinstance(m, dict) and isinstance(m.get("request"), dict)]


WILD_TAIL = re.compile(r"(\.\*|\.\+)\)?\$?$")


def pattern_to_template(pat):
    """A WireMock path regex as a path with '{}' for each segment that is a pattern. None when a wildcard
    spans segments (.* or .+ outside a [class])."""
    pat = pat.lstrip("^").rstrip("$")
    out = []
    for s in re.split(r"/(?![^\[]*\])", pat):
        if not s:
            continue
        bare = re.sub(r"\[[^\]]*\]", "", s)
        if ".*" in bare or ".+" in bare:
            return None
        out.append(s if re.fullmatch(r"[A-Za-z0-9_\-.~]+", s) else "{}")
    return "/" + "/".join(out)


def url_of(req):
    for k in ("urlPath", "url", "urlPathTemplate"):
        if req.get(k):
            return req[k].split("?")[0], False
    for k in ("urlPathPattern", "urlPattern"):
        if req.get(k):
            return req[k], True
    return None, None


def lint(run_dir):
    run_dir = Path(run_dir)
    ops = interfaces.load_ops(run_dir)
    files = list(mapping_files(run_dir))
    host_dirs = {p.parent for p in files for m in mappings_of(p)
                 if any(h.lower() == "host" for h in (m["request"].get("headers") or {}))}
    out = []
    for p in files:
        for i, m in enumerate(mappings_of(p)):
            req = m["request"]
            where = str(p.relative_to(run_dir)) + (f"#{i}" if i else "")
            name = m.get("name", "")
            method = (req.get("method") or "ANY").upper()
            url, is_pat = url_of(req)
            base = {"file": where, "name": name, "method": method, "url": url, "priority": m.get("priority")}
            if url is None:
                out.append({**base, "rule": "CATCH_ALL", "level": "error", "why": "no URL matcher: answers every path"})
                continue
            tpl = pattern_to_template(url) if is_pat else url
            if tpl is None:
                out.append({**base, "rule": "CATCH_ALL", "level": "error",
                            "why": f"pattern {url} matches across path segments: answers paths nobody specified"})
                continue
            st, o = interfaces.classify(method if method != "ANY" else "*", tpl, ops)
            if st == "BASE_DIFFERS":
                prefix = interfaces.segs(tpl)[:-len(interfaces.segs(o["path"]))]
                fixed = not any(s.startswith("{") for s in prefix) and prefix and not any(
                    re.fullmatch(r"v\d+", s) for s in prefix)
                out.append({**base, "rule": "BASE_DIFFERS", "level": "warning" if fixed else "error",
                            "spec": f"{o['method']} {o['full']}", "spec_file": o["file"],
                            "why": (f"stack prefix /{'/'.join(prefix)} in place of the server path {o['base']}: "
                                    "right only if production configures the base URL with it") if fixed else
                                   f"ends with {o['path']} but not with the server path {o['base']}: the specification "
                                   f"says {o['full']}"})
            elif st == "NEAR_MISS":
                out.append({**base, "rule": "NEAR_MISS", "level": "error", "spec": f"{o['method']} {o['full']}",
                            "spec_file": o["file"],
                            "why": f"spelt differently from the specification, which says {o['path']}"})
            elif st == "UNKNOWN":
                out.append({**base, "rule": "NO_SPEC", "level": "warning",
                            "why": f"no operation in the input specifications matches {method} {tpl}"})
            if p.parent in host_dirs and not any(h.lower() == "host" for h in (req.get("headers") or {})):
                out.append({**base, "rule": "HOST_BLIND", "level": "warning",
                            "why": "other stubs in this folder match on Host; this one answers for every host"})
    return out


def to_md(findings, title="Stub lint"):
    n_err = sum(f["level"] == "error" for f in findings)
    md = [f"# {title}", "", "Engine check (pipeline/stub_lint.py): the WireMock stubs of the build against the OpenAPI "
          "files of its input. A stub that answers what no specification has hides a wrong call. Observed: it never "
          "stops a run.", "", f"Errors: {n_err}. Warnings: {len(findings) - n_err}.", ""]
    if findings:
        md += ["| Level | Rule | Stub | Method and path | Why |", "|---|---|---|---|---|"]
        for f in sorted(findings, key=lambda f: (f["level"] != "error", f["rule"], f["file"])):
            md.append(f"| {f['level']} | {f['rule']} | {f['file']} | {f['method']} `{f['url']}` | {f['why']} |")
    return "\n".join(md) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--md")
    ap.add_argument("--json")
    a = ap.parse_args()
    f = lint(a.run_dir)
    md = to_md(f)
    if a.md:
        Path(a.md).write_text(md, encoding="utf-8")
    if a.json:
        Path(a.json).write_text(json.dumps(f, indent=1) + "\n", encoding="utf-8")
    print(md)
    sys.exit(1 if any(x["level"] == "error" for x in f) else 0)


if __name__ == "__main__":
    main()
