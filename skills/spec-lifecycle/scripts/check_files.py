#!/usr/bin/env python3
"""Check that the files of a process parse and follow the writing rules (spec-lifecycle, loop part 2: check).

What it checks, in every file under the process folder:
  F-DASH   an em dash (U+2014) or en dash (U+2013) anywhere in a text file
  F-YAML   a YAML file that does not parse (needs PyYAML; without it YAML files are skipped with a note)
  F-JSON   a JSON file that does not parse
  F-TEXTS  a texts.json whose values are not all strings (nested objects are fine)
  F-ARIA   a texts.json accessible name (key ending in .aria) that does not contain the visible label of the
           same control (key without .aria, or .label): fails WCAG 2.5.3 Label in Name
  F-OAS    an OpenAPI file without openapi, info.title, info.version or paths
  F-OP     an OpenAPI operation without operationId or responses, or an operationId used twice
  F-REF    a local $ref (#/components/...) that does not resolve
  F-STALE  a row of DECISIONS.md (any column) or STANDARDS.md that only points to a later decision ("changed by", "extended by",
           "overruled by", "replaced by", "superseded by") instead of saying the current decision: rewrite it
  F-ERR    a 4xx or 5xx response without the error media type of lifecycle.yaml api.error_media_type
           (default application/problem+json) (warning)

Exit code 0 when there are no errors, 1 otherwise. Warnings never fail the check.

Examples:
  python3 check_files.py path/to/process
  python3 check_files.py path/to/process --json
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lifecycle_common import (TEXT_SUFFIXES, Report, base_parser, load_config, load_structured, operations,  # noqa: E402
                              read, rel, walk, yaml)

DASHES = {"\u2013": "en dash", "\u2014": "em dash"}


def resolve(spec, ref):
    node = spec
    for part in ref[2:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        if not isinstance(node, dict) or part not in node:
            return False
        node = node[part]
    return True


def refs(node):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "$ref" and isinstance(v, str):
                yield v
            else:
                yield from refs(v)
    elif isinstance(node, list):
        for v in node:
            yield from refs(v)


def flat(node, prefix=""):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from flat(v, f"{prefix}.{k}" if prefix else k)
    else:
        yield prefix, node


def label_in_name(texts):
    """(key, accessible name, visible label) for every .aria text that does not contain its visible label."""
    import re
    f = {k: v for k, v in flat(texts) if isinstance(v, str)}
    norm = lambda t: re.sub(r"\s+", " ", re.sub(r"\{[^}]*\}", "", t)).strip().lower()  # noqa: E731
    for key, aria in f.items():
        if not key.endswith(".aria"):
            continue
        base = key[: -len(".aria")]
        label = f.get(base) or f.get(base + ".label")
        if label and norm(label) and norm(label) not in norm(aria):
            yield key, aria, label


def leaves(node):
    if isinstance(node, dict):
        for v in node.values():
            yield from leaves(v)
    elif isinstance(node, list):
        for v in node:
            yield from leaves(v)
    else:
        yield node


def check_openapi(cfg, rep, p, spec):
    f = rel(cfg, p)
    info = spec.get("info") or {}
    for need, ok in (("openapi", isinstance(spec.get("openapi"), str)), ("info.title", bool(info.get("title"))),
                     ("info.version", bool(info.get("version"))), ("paths", isinstance(spec.get("paths"), dict))):
        if not ok:
            rep.error("F-OAS", f, f"missing or wrong {need}")
    seen = {}
    media = (cfg.get("api") or {}).get("error_media_type")
    n = 0
    for path, method, op in operations(spec):
        n += 1
        where = f"{f} {method} {path}"
        oid = op.get("operationId")
        if not oid:
            rep.error("F-OP", where, "no operationId")
        elif oid in seen:
            rep.error("F-OP", where, f"operationId {oid} also on {seen[oid]}")
        else:
            seen[oid] = f"{method} {path}"
        resp = op.get("responses")
        if not isinstance(resp, dict) or not resp:
            rep.error("F-OP", where, "no responses")
            continue
        if media:
            for code, r in resp.items():
                if str(code)[:1] in "45" and isinstance(r, dict):
                    if "$ref" in r:
                        r = follow(spec, r["$ref"]) or {}
                    content = r.get("content") or {}
                    if media not in content:
                        rep.warn("F-ERR", where, f"response {code} has no {media} content")
    for ref in refs(spec):
        if ref.startswith("#/") and not resolve(spec, ref):
            rep.error("F-REF", f, f"$ref {ref} does not resolve")
    return n


def follow(spec, ref):
    if not ref.startswith("#/"):
        return None
    node = spec
    for part in ref[2:].split("/"):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node if isinstance(node, dict) else None


STALE = re.compile(r"\b(changed|extended|overruled|replaced|superseded|amended)\s+by\b", re.I)


def check_decisions(rep, f, text):
    """F-STALE: a decision row is the current decision, never a pointer to a later one (Barry, 21 Dec 2026)."""
    for i, ln in enumerate(text.splitlines(), 1):
        if ln.startswith("|") and re.match(r"^\|\s*(D\d+|STD-\d+)\s*\|", ln) and STALE.search(ln):
            m = STALE.search(ln)
            rep.error("F-STALE", f"{f}:{i}", f"decision {ln.split('|')[1].strip()} says '{m.group(0)}': rewrite it to the "
                      "current decision and end it with '*Updated <date>: <ids>.*'")


def main():
    ap = base_parser(__doc__)
    ap.add_argument("--all", action="store_true", help="print every finding (default: the first 200)")
    args = ap.parse_args()
    cfg = load_config(args)
    rep = Report("check_files")
    counts = {"text files": 0, "YAML": 0, "JSON": 0, "OpenAPI": 0, "operations": 0}
    skipped_yaml = 0
    for p in walk(cfg["root"], cfg):
        suf = p.suffix.lower()
        if suf not in TEXT_SUFFIXES:
            continue
        text = read(p)
        if text is None:
            continue
        counts["text files"] += 1
        f = rel(cfg, p)
        if p.name in ("DECISIONS.md", "STANDARDS.md"):
            check_decisions(rep, f, text)
        for i, ln in enumerate(text.splitlines(), 1):
            for ch, name in DASHES.items():
                if ch in ln:
                    col = ln.index(ch)
                    rep.error("F-DASH", f"{f}:{i}", f"{name}: ...{ln[max(0, col - 30):col + 30].strip()}...")
        if suf in (".yaml", ".yml", ".json"):
            if suf != ".json" and yaml is None:
                skipped_yaml += 1
                continue
            data, err = load_structured(p)
            counts["JSON" if suf == ".json" else "YAML"] += 1
            if err:
                rep.error("F-JSON" if suf == ".json" else "F-YAML", f, err)
                continue
            if p.name == "texts.json":
                bad = [v for v in leaves(data) if not isinstance(v, str)]
                if bad:
                    rep.error("F-TEXTS", f, f"{len(bad)} values are not strings, for example {bad[0]!r}")
                for key, aria, label in label_in_name(data):
                    rep.error("F-ARIA", f, f"{key} = {aria!r} does not contain the visible label {label!r} (WCAG 2.5.3)")
            if isinstance(data, dict) and "openapi" in data:
                counts["OpenAPI"] += 1
                counts["operations"] += check_openapi(cfg, rep, p, data)
    info = {"root": str(cfg["root"]), **counts}
    if skipped_yaml:
        info["note"] = f"{skipped_yaml} YAML files skipped: PyYAML not installed"
    sys.exit(rep.done(args.json, info, None if args.all else 200))


if __name__ == "__main__":
    main()
