#!/usr/bin/env python3
"""Check the addresses a build calls against the OpenAPI files of its input.

  python3 outbound_check.py <run_dir> --static                 paths written in the build's code and configuration
  python3 outbound_check.py <run_dir> --journal                the calls the stubs received (WireMock request journals,
                                                               admin ports from build.yaml ports.stubs, ports.agents_admin)
  python3 outbound_check.py <run_dir> --journal-file F.json    the same from a saved journal (GET /__admin/requests)
  options: --admin URL (more admin URLs), --md FILE, --json FILE

Why (13 Dec 2026): in Off-boarding run 8 the backend called the participant agents on /v1/activeContractSummary;
the specification says /contract/v1/activeContractSummary (D108). Nothing compared what the build calls with
what the specifications say, and a catch-all stub answered the wrong path (see stub_lint.py). The journal is
the ground truth: it holds every call the build made while the suite ran. The static pass needs no stack and
runs before the first suite.

Findings:
  BASE_DIFFERS  error    the path ends with an operation's path but not with its server path
  UNMATCHED     error    (journal) a stub received the call and had no mapping for it
  UNKNOWN       warning  (journal) no operation of any input specification matches the call
  RELATIVE      info     (static) the path has no server path: it must come from the configured base URL
Calls of the build's own API (its own specification) are left out, and so are, in the static pass, test files,
prefixes of the build's own API (a controller's base mapping) and paths whose wrong prefix has no version
segment (UI routes such as /identity-provider/participants; the journal catches a real call of that kind).
Observed: it never stops a run.
"""
import argparse
import collections
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import interfaces  # noqa: E402

SRC_EXT = {".java", ".kt", ".ts", ".js", ".py", ".go", ".yaml", ".yml", ".properties", ".json", ".conf"}
SKIP = ("node_modules", "target", "dist", ".angular", ".git", "test", "tests", "__files", "mappings", "stack",
        "coverage", "sbom", "docs", ".venv", "build")
TEST_FILE = re.compile(r"(\.spec\.ts|\.test\.[jt]s|Tests?\.(java|kt)|IT\.java|_test\.(py|go))$")
LITERAL = re.compile(r"""["'`]((?:/[A-Za-z0-9_\-.~{}$]+){2,})["'`]|^\s*[\w.\-]+\s*[:=]\s*((?:/[A-Za-z0-9_\-.~{}]+){2,})\s*(?:#.*)?$""", re.M)


def src_files(run_dir):
    work = Path(run_dir) / "build/work"
    for p in sorted(work.rglob("*")):
        rel = p.relative_to(work).parts
        if p.is_file() and p.suffix in SRC_EXT and not any(s in SKIP for s in rel[1:]) and rel[0] not in SKIP:
            if "package" in p.name and p.suffix == ".json" or TEST_FILE.search(p.name):
                continue
            yield p


def static(run_dir):
    run_dir = Path(run_dir)
    ops = interfaces.load_ops(run_dir)
    own = [o for o in ops if o["own"]]
    out = []
    for p in src_files(run_dir):
        try:
            text = p.read_text(encoding="utf-8")
        except Exception:
            continue
        for m in LITERAL.finditer(text):
            lit = m.group(1) or m.group(2)
            path = re.sub(r"\$\{[^}]*\}|\{[^}]*\}|:\w+", "{}", lit)
            if own and interfaces.classify("*", path, own, outbound=False)[0] in ("OK", "RELATIVE"):
                continue
            ps = interfaces.segs(path)
            if any(len(ps) < len(interfaces.segs(o["full"])) and all(interfaces.seg_eq(a, b) for a, b in
                   zip(ps, interfaces.segs(o["full"]))) for o in own):
                continue      # a prefix of the build's own API (a controller's base mapping)
            st, o = interfaces.classify("*", path, ops)
            if st == "BASE_DIFFERS":
                prefix = ps[:len(ps) - len(interfaces.segs(o["path"]))]
                if not any(re.fullmatch(r"v\d+", s) for s in prefix):
                    continue  # a prefix without a version segment: a UI route or a stack prefix, not a server path
            if st == "NEAR_MISS":
                line = text.count("\n", 0, m.start()) + 1
                out.append({"rule": st, "level": "error", "where": f"{p.relative_to(run_dir)}:{line}", "call": lit,
                            "spec": f"{o['method']} {o['full']}", "spec_file": o["file"],
                            "why": f"spelt differently from the specification, which says {o['path']}"})
                continue
            if st in ("BASE_DIFFERS", "RELATIVE"):
                line = text.count("\n", 0, m.start()) + 1
                out.append({"rule": st, "level": "error" if st == "BASE_DIFFERS" else "info",
                            "where": f"{p.relative_to(run_dir)}:{line}", "call": lit,
                            "spec": f"{o['method']} {o['full']}", "spec_file": o["file"],
                            "why": (f"ends with {o['path']} but not with the server path {o['base']}: the specification "
                                    f"says {o['full']}") if st == "BASE_DIFFERS" else
                                   f"no server path: the configured base URL must end with {o['base']}"})
    return out


def _profile(run_dir):
    try:
        return yaml.safe_load((Path(run_dir) / "build/input/build.yaml").read_text()) or {}
    except Exception:
        return json.loads((Path(run_dir) / "RUN.json").read_text()).get("build_profile", {})


def admin_urls(run_dir):
    ports = _profile(run_dir).get("ports") or {}
    return [f"http://localhost:{ports[k]}" for k in ("stubs", "agents_admin") if ports.get(k)]


def journal_sources(run_dir):
    """Where the stub journals are: (url, format). build.yaml `stub_journals` names them, for a stub that is not a
    WireMock: [{url: http://localhost:8596/connector/__calls, format: calls}, ...]. Format `calls` is a JSON list of
    {method, path or fullPath, headers}; format `wiremock` (the default) is a WireMock admin base URL. Without the
    list: the WireMock admin of the ports stubs and agents_admin, as before (19 Dec 2026, Contract Manager run 4:
    its own stub kept GET /<neighbour>/__calls and every WireMock journal request answered 404)."""
    given = _profile(run_dir).get("stub_journals")
    if given:
        return [(j["url"], j.get("format", "wiremock")) if isinstance(j, dict) else (j, "wiremock") for j in given]
    return [(u, "wiremock") for u in admin_urls(run_dir)]


def fetch_calls(url):
    """A plain call list (format calls), in the shape journal() reads."""
    data = _get(url)
    data = data.get("calls", data.get("requests", [])) if isinstance(data, dict) else data
    return {"requests": [{"request": {"method": e.get("method", "?"), "url": e.get("fullPath") or e.get("path") or e.get("url", ""),
                                      "headers": e.get("headers") or {}}, "wasMatched": e.get("matched", True)}
                         for e in data if isinstance(e, dict)]}


def fetch_source(url, fmt):
    return fetch_calls(url) if fmt == "calls" else fetch(url)


def _get(url, data=None):
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"} if data else {})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def fetch(url):
    """The request journal of a WireMock. When the full list fails (run 8 final: one entry made GET
    /__admin/requests answer 500 past 2373 entries), it is put together from a find per method, whose entries
    have no "request" wrapper and no wasMatched, plus /__admin/requests/unmatched for the calls no stub answered."""
    base = url.rstrip("/") + "/__admin/requests"
    try:
        return _get(base + "?limit=100000")
    except urllib.error.HTTPError:
        pass
    reqs = []
    for m in ("GET", "POST", "PUT", "PATCH", "DELETE"):
        for r in _get(base + "/find", json.dumps({"method": m}).encode()).get("requests", []):
            reqs.append({"request": r, "wasMatched": True})
    for r in _get(base + "/unmatched").get("requests", []):
        reqs.append({"request": r, "wasMatched": False})
    return {"requests": reqs}


def journal(run_dir, journals):
    """journals: list of (source, parsed /__admin/requests answer)."""
    ops = interfaces.load_ops(run_dir)
    seen = collections.Counter()
    first = {}
    for src, j in journals:
        for e in j.get("requests", []):
            r = e.get("request", {})
            host = (r.get("headers") or {}).get("Host") or (r.get("headers") or {}).get("host") or ""
            path = urlparse(r.get("url", "")).path
            if path.startswith("/__admin") or path.startswith("/test-fixtures"):
                continue
            k = (src, r.get("method", "?"), host.split(":")[0], path, bool(e.get("wasMatched", True)))
            seen[k] += 1
    out = []
    for (src, method, host, path, matched), n in seen.items():
        norm = "/".join("{}" if re.fullmatch(r"[0-9a-fA-F-]{8,}|\d+", s) else s for s in path.split("/"))
        st, o = interfaces.classify(method, norm, ops)
        base = {"where": src, "host": host, "call": f"{method} {norm}", "count": n}
        if not matched:
            # A call on a path of the specifications that no stub answers is a test choice (a silent agent) or a
            # missing fixture the suite shows anyway; only a path outside the specifications is an error, and that
            # gets its own row below (13 Dec 2026, run 8 final: 152 silent-agent calls were flagged as errors).
            ok = st in ("OK", "RELATIVE")
            out.append({**base, "rule": "UNMATCHED", "level": "info" if ok else "error",
                        "why": "no stub answers this call; the path is in the specifications" if ok
                        else "no stub answers this call, and the path is not in the specifications"})
        if st == "BASE_DIFFERS":
            # Same rule as the stub lint: a fixed stack prefix without a version segment (/usersroles) is where the
            # stack routes a configured base URL, a warning; a prefix with a version (/v1, the run 8 error) is an error.
            prefix = interfaces.segs(norm)[:-len(interfaces.segs(o["path"]))]
            fixed = bool(prefix) and not any(s.startswith("{") or re.fullmatch(r"v\d+", s) for s in prefix)
            out.append({**base, "rule": st, "level": "warning" if fixed else "error", "spec": f"{o['method']} {o['full']}",
                        "spec_file": o["file"],
                        "why": (f"stack prefix /{'/'.join(prefix)} in place of the server path {o['base']}: fine only "
                                f"when the base URL in production ends with {o['base']}") if fixed else
                        f"ends with {o['path']} but not with the server path {o['base']}: the specification says {o['full']}"})
        elif st == "NEAR_MISS":
            out.append({**base, "rule": st, "level": "error", "spec": f"{o['method']} {o['full']}", "spec_file": o["file"],
                        "why": f"spelt differently from the specification, which says {o['path']}"})
        elif st == "UNKNOWN":
            out.append({**base, "rule": st, "level": "warning", "why": "no operation in the input specifications matches"})
    return out


def collapse(findings):
    """Same rule and call path on many hosts: one row with a host count (60 agents make 60 rows otherwise)."""
    g = collections.OrderedDict()
    for f in findings:
        k = (f["rule"], f.get("where") if "host" not in f else f["where"], f["call"])
        if k in g:
            g[k]["count"] = g[k].get("count", 1) + f.get("count", 1)
            g[k].setdefault("hosts", set()).add(f.get("host"))
        else:
            g[k] = {**f, "hosts": {f.get("host")} if "host" in f else set()}
    return list(g.values())


def to_md(findings, title):
    n_err = sum(f["level"] == "error" for f in findings)
    md = [f"# {title}", "", "Engine check (pipeline/outbound_check.py): the paths the build calls against the OpenAPI files "
          "of its input; the full path is server path + operation path. Observed: it never stops a run.", "",
          f"Errors: {n_err}. Other: {len(findings) - n_err}.", ""]
    if findings:
        md += ["| Level | Rule | Where | Call | Why |", "|---|---|---|---|---|"]
        for f in sorted(findings, key=lambda f: ({"error": 0, "warning": 1}.get(f["level"], 2), f["rule"], f["call"])):
            hosts = f.get("hosts") or set()
            hs = f" ({len(hosts)} hosts, {f.get('count', 1)} calls)" if len(hosts) > 1 else (
                f" ({next(iter(hosts))}, {f.get('count', 1)} calls)" if hosts and next(iter(hosts)) else "")
            md.append(f"| {f['level']} | {f['rule']} | {f['where']}{hs} | `{f['call']}` | {f['why']} |")
    return "\n".join(md) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--static", action="store_true")
    ap.add_argument("--journal", action="store_true")
    ap.add_argument("--journal-file", action="append", default=[])
    ap.add_argument("--admin", action="append", default=[])
    ap.add_argument("--md")
    ap.add_argument("--json")
    a = ap.parse_args()
    findings, parts = [], []
    if a.static:
        findings += static(a.run_dir)
        parts.append("code and configuration")
    js = [(Path(f).name, json.loads(Path(f).read_text())) for f in a.journal_file]
    if a.journal:
        for u, fmt in ([(x, "wiremock") for x in a.admin] if a.admin else journal_sources(a.run_dir)):
            try:
                js.append((u, fetch_source(u, fmt)))
            except Exception as e:
                print(f"  journal {u}: {e}", file=sys.stderr)
    if js:
        findings += journal(a.run_dir, js)
        parts.append("stub journals")
    findings = collapse(findings)
    md = to_md(findings, "Outbound addresses (" + ", ".join(parts or ["nothing checked"]) + ")")
    if a.md:
        Path(a.md).write_text(md, encoding="utf-8")
    if a.json:
        Path(a.json).write_text(json.dumps(findings, indent=1, default=sorted) + "\n", encoding="utf-8")
    print(md)
    sys.exit(1 if any(f["level"] == "error" for f in findings) else 0)


if __name__ == "__main__":
    main()
