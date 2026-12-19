#!/usr/bin/env python3
"""The interfaces of a build: every operation of the OpenAPI files in its input, with the FULL path.

  python3 interfaces.py table <run_dir> [--out FILE]     write the interface table (default build/input/INTERFACES.md)
  python3 interfaces.py match <run_dir> METHOD PATH      how one outbound call matches the specifications

Why (13 Dec 2026): in Off-boarding run 8 the code writer called the participant agents on
/v1/activeContractSummary. The specification has server /contract/v1 and path /activeContractSummary, so the
right path is /contract/v1/activeContractSummary (D108). The split between server and path is easy to lose;
a table with the full path is not. The same matcher serves stub_lint.py and outbound_check.py.

A specification is "own" when the build has a folder with the same name, also nested and without a -be / -fe
suffix (offboarding-be under build/work; contract-manager-be as backend/contract-manager),
or when it is the only service with operations in specs/api (Schema Manager's flat api/schema_openapi.yaml,
Onboarding's api/onboarding-be built into backend/): its operations are what the build serves, not what it calls.

Matching a call path against an operation (segments; a template segment {x} matches any one segment):
  OK          the path ends with the operation's full path (server path + path). A stack may put a prefix
              in front (the stubs serve /idp/tier1/v2/...), so only the end has to match.
  BASE_DIFFERS the path ends with the operation's path but not with its server path: the run 8 error.
  RELATIVE    the path is exactly the operation's path: the server path must come from a configured base URL.
  NEAR_MISS   no operation ends the path, but one does when case, hyphens and underscores are ignored:
              /participants/{id}/identity-attributes against identityAttributes (Schema Manager run 2, which had
              no contract for the Authentication Provider and invented the spelling). An error.
  UNKNOWN     no operation of any specification ends the path.
"""
import argparse
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import yaml

METHODS = ("get", "put", "post", "delete", "patch", "head", "options")


def spec_files(run_dir):
    """OpenAPI files of the build input: specs/api and specs/reference/published (AsyncAPI files are left out)."""
    base = Path(run_dir) / "build/input/specs"
    out = []
    for sub in ("api", "reference/published"):
        d = base / sub
        if d.exists():
            out += sorted(p for p in d.rglob("*") if p.suffix in (".yaml", ".yml", ".json"))
    return out


SKIP_DIRS = {"stubs", "node_modules", "target", "dist", ".git", ".build", "build-output", "docs", "tests"}
SUFFIX = re.compile(r"-(be|fe|backend|frontend|service|api)$")


def base_name(name):
    """contract-manager-be -> contract-manager: the build may drop the suffix of the specification's folder."""
    return SUFFIX.sub("", name.lower())


def own_names(run_dir, depth=3):
    """Folder names of the build, up to three levels deep (backend/contract-manager), with and without the
    -be / -fe / -service suffix. Contract Manager run 4 (19 Dec 2026) put contract-manager-be into
    backend/contract-manager; the old rule only looked at build/work itself and took every operation for a
    neighbour's."""
    work = Path(run_dir) / "build/work"
    out = set()
    if not work.exists():
        return out

    def walk(d, level):
        for c in d.iterdir():
            if c.is_dir() and c.name not in SKIP_DIRS and not c.name.startswith("."):
                out.update({c.name, base_name(c.name)})
                if level < depth:
                    walk(c, level + 1)
    walk(work, 1)
    return out


def load_ops(run_dir):
    """One dict per operation: service, method, server path, path, full path, operationId, file, own.
    When the same method and full path come from two files (a published file and its changed copy), the
    first one (specs/api) is kept."""
    run_dir = Path(run_dir)
    own = own_names(run_dir)
    ops, seen = [], set()
    for f in spec_files(run_dir):
        try:
            d = yaml.safe_load(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(d, dict) or "openapi" not in d and "swagger" not in d:
            continue
        servers = [s.get("url", "") for s in d.get("servers") or [] if isinstance(s, dict)] or [""]
        base = urlparse(servers[0]).path.rstrip("/") if "://" in servers[0] else servers[0].rstrip("/")
        service = f.parent.name if f.parent.name not in ("api", "published") else f.stem
        for path, item in (d.get("paths") or {}).items():
            if not isinstance(item, dict):
                continue
            for m in METHODS:
                if m not in item:
                    continue
                full = base + path
                key = (m.upper(), full)
                if key in seen:
                    continue
                seen.add(key)
                ops.append({"service": service, "method": m.upper(), "base": base, "path": path, "full": full,
                            "operation": (item[m] or {}).get("operationId", ""),
                            "file": str(f.relative_to(run_dir)),
                            "own": service in own or base_name(service) in own})
    in_api = {o["service"] for o in ops if o["file"].startswith("build/input/specs/api/")}
    if len(in_api) == 1 and not any(o["own"] for o in ops):
        for o in ops:
            o["own"] = o["service"] in in_api
    return ops


def segs(path):
    return [s for s in path.split("?")[0].split("/") if s]


def seg_eq(a, b):
    """Segment a of a call or stub against segment b of an operation. A template {x} in the operation matches
    any segment; a pattern segment '{}' of a stub matches only a template, never a fixed segment (a stub
    pattern that also answers a fixed word is broader than the specification)."""
    if b.startswith("{") and b.endswith("}"):
        return True
    return a == b


def ends_with(path_segs, tail_segs):
    if not tail_segs or len(tail_segs) > len(path_segs):
        return False
    return all(seg_eq(a, b) for a, b in zip(path_segs[-len(tail_segs):], tail_segs))


def classify(method, path, ops, outbound=True):
    """(status, operation or None). Status OK, BASE_DIFFERS, RELATIVE, NEAR_MISS or UNKNOWN; see the module text."""
    ps = segs(path)
    cand = [o for o in ops if (o["method"] == method.upper() or method in ("ANY", "*", None)) and (not outbound or not o["own"])]
    best = None
    for o in cand:
        if ends_with(ps, segs(o["full"])):
            return "OK", o
    for o in cand:
        # the operation's own path must carry at least one fixed segment, or every path would 'differ'
        if any(not s.startswith("{") for s in segs(o["path"])) and ends_with(ps, segs(o["path"])):
            best = best or o
    if best and len(ps) == len(segs(best["path"])):
        return "RELATIVE", best   # the path without any server path: the base URL comes from configuration
    if best:
        return "BASE_DIFFERS", best
    loose = [fold(s) for s in ps]
    for o in cand:
        tail = [fold(s) for s in segs(o["path"])]
        if any(not s.startswith("{") for s in tail) and ends_with(loose, tail):
            return "NEAR_MISS", o
    return "UNKNOWN", None


def fold(seg):
    """A segment without case, hyphens and underscores; a template stays a template."""
    return seg if seg.startswith("{") else re.sub(r"[-_]", "", seg).lower()


def table_md(ops):
    out = ["# Interfaces of this build", "",
           "Generated by the engine (pipeline/interfaces.py) from the OpenAPI files in build/input/specs. "
           "**Full path** = the server path of the file + the operation's path: this is the path on the wire, "
           "behind the host the build is configured with. Use it as it stands; do not drop the server path.", ""]
    for title, own in (("Calls this build makes (other services)", False), ("What this build serves", True)):
        rows = [o for o in ops if o["own"] == own]
        if not rows:
            continue
        out += [f"## {title}", "", "| Service | Method | Full path | Server path | operationId | File |",
                "|---|---|---|---|---|---|"]
        for o in sorted(rows, key=lambda o: (o["service"], o["full"], o["method"])):
            out.append(f"| {o['service']} | {o['method']} | `{o['full']}` | `{o['base'] or '/'}` | {o['operation']} | {o['file']} |")
        out.append("")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("table")
    t.add_argument("run_dir")
    t.add_argument("--out")
    m = sub.add_parser("match")
    m.add_argument("run_dir")
    m.add_argument("method")
    m.add_argument("path")
    a = ap.parse_args()
    ops = load_ops(a.run_dir)
    if a.cmd == "table":
        out = Path(a.out) if a.out else Path(a.run_dir) / "build/input/INTERFACES.md"
        out.write_text(table_md(ops), encoding="utf-8")
        print(f"{out}: {len(ops)} operations, {sum(not o['own'] for o in ops)} outbound")
    else:
        st, o = classify(a.method, a.path, ops)
        print(st, o and f"{o['method']} {o['full']} ({o['file']})")
        sys.exit(0 if st == "OK" else 1)


if __name__ == "__main__":
    main()
