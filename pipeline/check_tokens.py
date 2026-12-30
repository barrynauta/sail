#!/usr/bin/env python3
"""Step 70a: find literal look values in the UI code (rule NAT-19, standard STD-14).

The look of a front end comes from one approved tokens file (step 4, `tokens.json`); UI code names a token and
holds no literal colour, font size, spacing or corner radius. This script reads the build's own Swift files and
lists every line that holds one. The file that defines the tokens (Token.swift, Tokens.swift, DesignTokens.swift)
is left out: there the literals belong. Tests, test programs (a folder that ends in Test or Tests) and the build's
own tools (tools/, scripts/) are left out too. Zero is no look value (`spacing: 0`).

It reads lines, not the syntax tree: a value kept in a constant of another name is not seen, so 70c still looks.

Writes <run>/report/tokens.md and tokens.json. Exit 0: nothing found, or the specs have no tokens.json (then it
says "not checked"). Exit 9: literals found. The orchestrator goes on; acceptance.py reports it as an observed
check unless the cycle's `acceptance.block` lists `tokens`.

Run: python3 pipeline/check_tokens.py <component> <run-folder>
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from check_size import is_test, source_files

TOKEN_FILE = re.compile(r"^(design)?tokens?\.swift$", re.I)
NOT_UI = re.compile(r"Tests?$|^(tools|scripts)$")
UI_IMPORT = re.compile(r"^\s*(?:@\w+\s+)?import\s+(SwiftUI|AppKit|UIKit|WidgetKit)\b", re.M)
NUM = r"(?!0+(?:\.0+)?\s*[,)\s])\d+(?:\.\d+)?"      # a number that is not zero
NAMES = r"(?:red|orange|yellow|green|mint|teal|cyan|blue|indigo|purple|pink|brown|white|black|gray|grey)"
KINDS = [
    ("colour", re.compile(r"\b(?:Color|NSColor|UIColor)\(\s*(?:\.sRGB|\.displayP3|(?:srgb|device|calibrated|display\w*)?"
                          r"(?:red|white|hue)\s*:)", re.I)),
    ("colour", re.compile(r"#colorLiteral|\b0x(?:[0-9A-Fa-f]{8}|[0-9A-Fa-f]{6})\b|\"#[0-9A-Fa-f]{6}(?:[0-9A-Fa-f]{2})?\"")),
    ("colour", re.compile(rf"\b(?:Color|NSColor|UIColor)\.(?:system)?{NAMES}\b", re.I)),
    ("colour", re.compile(rf"\.(?:foregroundStyle|foregroundColor|fill|stroke|strokeBorder|background|tint)\(\s*\.{NAMES}\b")),
    ("font size", re.compile(rf"\.system\(\s*size:\s*{NUM}|\bofSize:\s*{NUM}|\.custom\([^)]*size:\s*{NUM}")),
    ("spacing", re.compile(rf"\bspacing:\s*{NUM}|\.padding\(\s*(?:(?:\.\w+|\[[^\]]*\])\s*,\s*)?{NUM}")),
    ("corner radius", re.compile(rf"\bcornerRadius(?::|\(|\s*=)\s*{NUM}")),
]


def strip_comment(line, in_block):
    """The code of a line without comments, and whether a /* block */ goes on. `//` inside a string stays."""
    out, i, in_str = [], 0, False
    while i < len(line):
        two = line[i:i + 2]
        if in_block:
            if two == "*/":
                in_block, i = False, i + 2
            else:
                i += 1
            continue
        if in_str and line[i] == "\\":
            out.append(two)
            i += 2
            continue
        if line[i] == '"':
            in_str = not in_str
        elif not in_str and two == "//":
            break
        elif not in_str and two == "/*":
            in_block, i = True, i + 2
            continue
        out.append(line[i])
        i += 1
    return "".join(out), in_block


def scan(text):
    """[(line number, kind, code)] of the literal look values in one Swift file; one row per kind and line."""
    if not UI_IMPORT.search(text):
        return []
    rows, block = [], False
    for n, line in enumerate(text.splitlines(), 1):
        code, block = strip_comment(line, block)
        for kind in dict.fromkeys(k for k, rx in KINDS if rx.search(code)):
            rows.append((n, kind, code.strip()))
    return rows


def tokens_files(run):
    return sorted((run / "build/input/specs/ux").rglob("tokens.json"))


def measure(run):
    hits, files = [], 0
    for rel, f in source_files(run / "build/work"):
        if f.suffix != ".swift" or TOKEN_FILE.match(rel.name) or is_test(rel) \
                or any(NOT_UI.search(p) for p in rel.parts[:-1]):
            continue
        files += 1
        hits += [{"file": str(rel), "line": n, "kind": k, "code": c[:160]}
                 for n, k, c in scan(f.read_text(encoding="utf-8", errors="replace"))]
    return {"swift_files": files, "literals": len(hits), "per_kind": dict(Counter(h["kind"] for h in hits)), "hits": hits}


def main():
    run = Path(sys.argv[2])
    out = run / "report"
    out.mkdir(parents=True, exist_ok=True)
    toks = tokens_files(run)
    m = measure(run)
    why = None if toks else "the specifications have no tokens.json"
    if toks and not m["swift_files"]:
        why = "the build has no Swift code"
    m["checked"], m["ok"] = why is None, why is not None or not m["hits"]
    if why:
        line = f"not checked: {why}"
    else:
        line = f"{m['literals']} literal look values in {len({h['file'] for h in m['hits']})} of {m['swift_files']} Swift files"
        if m["hits"]:
            line += " (" + ", ".join(f"{n} {k}" for k, n in m["per_kind"].items()) + ")"
    m["line"] = line
    md = ["# Look values in the UI code (NAT-19)", "", line[0].upper() + line[1:] + ".", ""]
    if not why and m["hits"]:
        md += ["UI code names a token of `tokens.json`; it holds no literal colour, font size, spacing or corner radius. "
               "Each line below either uses an existing token, or needs a new token that the designer approves in step 4.",
               "", "| File | Line | Kind | Code |", "|---|---|---|---|"]
        md += [f"| {h['file']} | {h['line']} | {h['kind']} | `{h['code'].replace('|', chr(92) + '|')}` |" for h in m["hits"]]
    (out / "tokens.md").write_text("\n".join(md).rstrip() + "\n", encoding="utf-8")
    (out / "tokens.json").write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(line)
    return 0 if m["ok"] else 9


if __name__ == "__main__":
    sys.exit(main())
