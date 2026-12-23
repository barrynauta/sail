#!/usr/bin/env python3
"""Check ids and traces across the steps of one process (spec-lifecycle, loop part 2: check).

What it checks:
  ID-DUP   an id is defined twice in its owning step (requirements and process steps in step 1,
           decisions and interfaces in step 2, story keys in step 3)
  ID-STORY a story file whose first heading names another key than its file name
  TR-UNRES a "Traces to" id with a known prefix that is not defined anywhere
  TR-OPID  a "Traces to" word that looks like an operationId but is in no OpenAPI file (warning)
  TR-Q     a "Traces to" question id (A1, S2, ...) that is in no question table (warning): QUESTIONS.md,
           or any table with a Question or Approver column
  COV-REQ  a requirement that no story or criterion traces to
  COV-BP   a process step that no story or criterion traces to (warning)
  COV-OP   an OpenAPI operation that no criterion covers
  COV-CODE a response code of an operation that no criterion covering that operation names
  COV-EXC  an exception in lifecycle.yaml (coverage_exceptions) that is not needed any more (warning)
  PR-UNRES a principle id (PRI-..) cited in the steps that is not in the principles file (lifecycle.yaml
           `principles`, default PRINCIPLES.md; only when that file exists)
  FLOW-SIT a user flow of step 1 that names no day situation (only when step 1 has a SITUATIONS.md)
  SIT-UNRES a situation (SIT-1) that is not in SITUATIONS.md; SIT-UNUSED one that no flow serves (warning);
           SIT-NONE the SAT starts from situations and there is no SITUATIONS.md (warning)
  PR-UNUSED a principle of the principles file that no architecture decision of step 2 cites (warning)

A criterion covers an operation when its "Traces to" names the operationId, when its story's
"Traces to" names it, or when its text names the method and path (POST /loans/{loanId}/returns).
It covers a response code when, in addition, its text names the code (409). Codes listed under
api.generic_codes in lifecycle.yaml (for example 500, 503) need no criterion per operation.

Where ids are defined: the first cell of a table row, the start of a heading, or the start of a list
item, in the owning step folder. Story keys: the file names <PREFIX>-<n>.md in the stories folder.

Exit code 0 when there are no errors, 1 otherwise. Warnings never fail the check.

Examples:
  python3 check_ids.py path/to/process                       # reads path/to/process/lifecycle.yaml
  python3 check_ids.py path/to/process --req LIB-R --step BP-LIB --decision AD --story LOAN
  python3 check_ids.py --config path/to/lifecycle.yaml --json
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lifecycle_common import (CAMEL, TRACES, Report, all_stories, base_parser, definition_id, find_ids, folder,  # noqa: E402
                              load_config, openapi_files, operations, path_key, read, rel, tables, walk)
import walkthrough  # noqa: E402

OWNERS = {"requirement": "requirements", "process_step": "requirements", "decision": "architecture",
          "interface": "architecture"}


def coverage_sections(cfg):
    """Line ranges of sections named coverage or trace, where tables repeat ids on purpose."""
    return re.compile(r"^#{1,6}\s.*\b(coverage|covered|covers|trace|traces|traceability|index)\b", re.I)


PRI = re.compile(r"\bPRI-\d+\b")


def check_principles(cfg, rep):
    """Architecture principles (22 Dec 2026): cited ids must exist; every principle should be applied in step 2."""
    f = cfg["root"] / (cfg.get("principles") or "PRINCIPLES.md")
    if not f.exists():
        return 0
    defined = set()
    for ln in read(f).splitlines():
        m = re.match(r"^\|\s*(PRI-\d+)\s*\|", ln) or re.match(r"^#+\s*(PRI-\d+)\b", ln)
        if m:
            defined.add(m.group(1))
    cited_arch = set()
    for path in walk(cfg["root"], cfg, (".md",)):
        if path.resolve() == f.resolve():
            continue
        text = read(path)
        for i in sorted(set(PRI.findall(text))):
            if i not in defined:
                rep.error("PR-UNRES", rel(cfg, path), f"{i} is not in {f.name}")
        if folder(cfg, "architecture") in path.parents:
            cited_arch |= set(PRI.findall(text))
    for i in sorted(defined - cited_arch):
        rep.warn("PR-UNUSED", f.name, f"{i}: no architecture decision of step 2 cites it")
    return len(defined)


def main():
    ap = base_parser(__doc__)
    ap.add_argument("--all", action="store_true", help="print every finding (default: the first 200)")
    args = ap.parse_args()
    cfg = load_config(args)
    rep = Report("check_ids")
    pre = cfg["prefixes"]

    defs = {k: definitions_skip_coverage(cfg, k, rep) for k in OWNERS}
    stories = all_stories(cfg)
    story_keys = {}
    for s in stories:
        story_keys.setdefault(s["key"], []).append(s["file"])
        m = re.match(r"^" + re.escape(pre["story"]) + r"-(\d+)\b", s["title"] or "")
        if s["title"] and m and int(m.group(1)) != int(s["key"].rsplit("-", 1)[1]):
            rep.error("ID-STORY", rel(cfg, s["file"]), f"heading names {m.group(0)}, file name says {s['key']}")
    for k, files in story_keys.items():
        if len(files) > 1:
            rep.error("ID-DUP", rel(cfg, files[1]), f"story {k} in {len(files)} files")

    # question ids defined in any QUESTIONS.md (first column)
    qletters = set(cfg.get("question_letters") or [])
    qdefs = set()
    for p in walk(cfg["root"], cfg, {".md"}):
        for header, rows in tables(read(p) or ""):
            if p.name.upper() != "QUESTIONS.MD" and not any(
                    re.search(r"question|approver", h, re.I) for h in header):
                continue
            for _, cells in rows:
                c = cells[0].strip("*` ") if cells else ""
                if re.fullmatch(r"[A-Z]\d+", c):
                    qdefs.add(c)

    # OpenAPI operations
    specs = openapi_files(cfg)
    ops = []
    for p, spec in specs:
        for path, method, op in operations(spec):
            codes = [str(c) for c in (op.get("responses") or {}) if str(c) != "default"]
            ops.append({"file": rel(cfg, p), "path": path, "method": method, "opid": op.get("operationId"),
                        "codes": codes})
    opids = {o["opid"] for o in ops if o["opid"]}

    # traces everywhere (all markdown under root, outside the validation folder)
    vfolder = folder(cfg, "validation")
    known = {k: set(v) for k, v in defs.items()}
    known["story"] = {f"{pre['story']}#{int(k.rsplit('-', 1)[1])}" for k in story_keys}
    kinds = ["requirement", "process_step", "decision", "interface", "story"]
    traced = {k: set() for k in kinds}
    for p in walk(cfg["root"], cfg, {".md"}):
        if vfolder in p.parents:
            continue
        for i, ln in enumerate((read(p) or "").splitlines(), 1):
            m = TRACES.match(ln)
            if not m:
                continue
            where = f"{rel(cfg, p)}:{i}"
            body = m.group(1)
            for kind in kinds:
                for key, shown in find_ids(body, pre.get(kind)):
                    traced[kind].add(key)
                    if key not in known[kind]:
                        rep.error("TR-UNRES", where, f"{shown} is not defined")
            if opids:
                for w in CAMEL.findall(body):
                    if w not in opids:
                        rep.warn("TR-OPID", where, f"{w} looks like an operationId but no OpenAPI file has it")
            if qletters:
                for q in re.findall(r"(?<![\w-])([A-Z]\d+)(?![\w-])", body):
                    if q[0] in qletters and q not in qdefs and not (pre.get("interface") and q.startswith(pre["interface"])):
                        rep.warn("TR-Q", where, f"question {q} is in no question table")

    exceptions = cfg.get("coverage_exceptions") or {}
    generic = {str(c) for c in (cfg.get("api") or {}).get("generic_codes") or []}
    used_exc = set()

    def excepted(shown):
        if shown in exceptions:
            used_exc.add(shown)
            return True
        return False

    # requirements and process steps covered by stories
    story_traced = {k: set() for k in kinds}
    for s in stories:
        for t in s["traces"] + [t for c in s["criteria"] for t in c["traces"]]:
            for kind in kinds:
                story_traced[kind].update(k for k, _ in find_ids(t, pre.get(kind)))
    for kind, code, level in (("requirement", "COV-REQ", rep.error), ("process_step", "COV-BP", rep.warn)):
        for key, locs in sorted(defs[kind].items(), key=lambda kv: kv[1][0][1]):
            shown, where = locs[0]
            if key not in story_traced[kind] and not excepted(shown):
                level(code, where, f"{shown}: no story or criterion traces to it")

    # operations and response codes covered by criteria
    crit = []
    for s in stories:
        story_ops = {w for t in s["traces"] for w in CAMEL.findall(t)}
        for c in s["criteria"]:
            c_ops = {w for t in c["traces"] for w in CAMEL.findall(t)} | story_ops
            paths = {(m.group(1).upper(), path_key(m.group(2)))
                     for m in re.finditer(r"\b(GET|PUT|POST|DELETE|PATCH|HEAD|OPTIONS)\s+(/[^\s`'\")]*)", c["text"])}
            crit.append((c, c_ops, paths))
    for o in ops:
        label = o["opid"] or f"{o['method']} {o['path']}"
        pk = path_key(o["path"])
        cover = [c for c, c_ops, paths in crit
                 if (o["opid"] and o["opid"] in c_ops) or any(m == o["method"] and p.endswith(pk) for m, p in paths)]
        where = f"{o['file']} {o['method']} {o['path']}"
        if not cover:
            if not excepted(label):
                rep.error("COV-OP", where, f"{label}: no criterion covers it")
            continue
        for code in o["codes"]:
            if code in generic:
                continue
            if not any(re.search(r"(?<!\d)" + re.escape(code) + r"(?!\d)", c["text"]) for c in cover):
                if not excepted(f"{label} {code}"):
                    rep.error("COV-CODE", where, f"{label} response {code}: no criterion covering the operation names it")

    for k in exceptions:
        if k not in used_exc:
            rep.warn("COV-EXC", "lifecycle.yaml", f"coverage exception {k} is not needed")

    n_pri = check_principles(cfg, rep)
    n_sit = walkthrough.check_situations(cfg, rep)

    info = {
        "principles": n_pri, "situations": n_sit,
        "root": str(cfg["root"]),
        "requirements": len(defs["requirement"]), "process steps": len(defs["process_step"]),
        "decisions": len(defs["decision"]), "interfaces": len(defs["interface"]),
        "stories": len(stories), "criteria": sum(len(s["criteria"]) for s in stories),
        "OpenAPI files": len(specs), "operations": len(ops),
    }
    sys.exit(rep.done(args.json, info, None if args.all else 200))


def definitions_skip_coverage(cfg, kind, rep):
    """definitions(), but ids in tables under a coverage, trace or index heading do not count."""
    prefix = cfg["prefixes"].get(kind)
    found = {}
    if not prefix:
        return found
    cov = coverage_sections(cfg)
    for p in walk(folder(cfg, OWNERS[kind]), cfg, {".md"}):
        if p.name.upper() == "QUESTIONS.MD":
            continue
        in_code, in_cov, cov_level = False, False, 0
        for i, ln in enumerate((read(p) or "").splitlines(), 1):
            s = ln.strip()
            if s.startswith("```"):
                in_code = not in_code
            if in_code:
                continue
            h = re.match(r"^(#{1,6})\s", s)
            if h:
                lvl = len(h.group(1))
                if cov.match(s):
                    in_cov, cov_level = True, lvl
                elif in_cov and lvl <= cov_level:
                    in_cov = False
            if in_cov and s.startswith("|"):
                continue
            d = definition_id(ln, prefix)
            if d:
                found.setdefault(d[0], []).append((d[1], f"{rel(cfg, p)}:{i}"))
    for key, locs in found.items():
        if len(locs) > 1:
            rep.error("ID-DUP", locs[1][1], f"{locs[0][0]} defined {len(locs)} times: " + ", ".join(w for _, w in locs))
    return found


if __name__ == "__main__":
    main()
