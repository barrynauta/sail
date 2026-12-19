"""Code that cites a replaced decision (19 Dec 2026).

CM run 7: the fix round moved 403 behind 415 and cited D28 in a code comment, although D60 had replaced D28.
The decision was in the input, marked replaced; nothing told the code writer it had built to the old one.
This check lists every place in the build's own sources that names a decision whose status is 'replaced'.

  python3 replaced_refs.py <decisions.json> <source folder>
"""
import json
import re
import sys
from pathlib import Path

SOURCE_SUFFIXES = {".java", ".kt", ".ts", ".tsx", ".js", ".py", ".go", ".cs", ".yaml", ".yml", ".properties", ".md", ".sql"}
SKIP_DIRS = {"target", "build", "node_modules", ".git", "dist", ".venv", "input"}


def replaced(decisions):
    """{replaced id: the id that replaced it} for decisions marked replaced."""
    out = {}
    for d in decisions:
        if d.get("status") == "replaced" or d.get("replaced_by"):
            out[d["id"]] = d.get("replaced_by") or "?"
    return out


def find(decisions, root):
    """(path, line number, replaced id, replacing id, line) for every citation of a replaced decision."""
    gone = replaced(decisions)
    if not gone:
        return []
    pat = re.compile(r"\b(" + "|".join(re.escape(k) for k in sorted(gone, key=len, reverse=True)) + r")\b")
    hits = []
    root = Path(root)
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.suffix not in SOURCE_SUFFIXES or SKIP_DIRS & set(p.relative_to(root).parts[:-1]):
            continue
        try:
            lines = p.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for n, line in enumerate(lines, 1):
            for m in pat.finditer(line):
                # "D28 (replaced by D60)" or a line that also names the replacing decision is a correct citation
                if gone[m.group(1)] in line or "replaced" in line.lower():
                    continue
                hits.append((str(p.relative_to(root)), n, m.group(1), gone[m.group(1)], line.strip()[:160]))
    return hits


def to_md(hits):
    if not hits:
        return ""
    md = ["", f"## Replaced decisions cited in the build: {len(hits)}", "",
          "These places name a decision that a later one replaced. A replaced decision is no longer an input: "
          "make the code follow the decision that replaced it, and cite that one.", "",
          "| File | Line | Cites | Replaced by | Text |", "|---|---|---|---|---|"]
    md += [f"| {f} | {n} | {old} | {new} | `{t.replace('|', '/')}` |" for f, n, old, new, t in hits]
    return "\n".join(md) + "\n"


def main(argv):
    decisions = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    hits = find(decisions, argv[2])
    print(to_md(hits) or "no replaced decision cited")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
