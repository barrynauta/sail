#!/usr/bin/env python3
"""Hand fixes of a run: how many, what kind, and how many the factory has taken over since.

Why (13 Dec 2026, after Off-boarding run 8): a run that needed hand fixes was labelled "factory plus operator",
a yes or no. That hides the useful part. Patching by hand is fine; what matters is that every hand fix answers
"where should this have been caught?" and moves there (the specification, the engine, a check or a prompt), so
the next run does not need it. This count shows that, run by run. It never decides the verdict.

Source: report/OPERATOR-PATCH.md of the run, written by the operator. Every markdown table in it whose header has
the columns Where and What is read; one row is one hand fix. Two optional columns:

  Kind            code, stub, stack or test (empty: guessed from Where)
  Taken over by   where the factory now catches or prevents it, e.g. "engine ff28512 (stub lint)" or
                  "spec D108"; empty, "none" or "-" means open: the next run may need the same fix

Also read: HAND-FIXES.md in the run folder (the other-model runs, 11 Dec 2026), one numbered section
"## N. title" per fix with a "- Where:" line; other sections are notes, not fixes. No file means no hand fix was
recorded: the run is factory alone.

Run: python3 operator_fixes.py <run-folder> [<run-folder> ...]   (one line per run, oldest first)
"""
import re
import sys
from pathlib import Path

OPEN = {"", "none", "-", "no", "open"}


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def guess_kind(where):
    w = where.lower()
    if "stub" in w or "mappings" in w or "wiremock" in w:
        return "stub"
    if "stack/" in w or "compose" in w or "postgres" in w:
        return "stack"
    if "tests/" in w or "features/" in w:
        return "test"
    return "code"


def rows(patch_md):
    """The hand fixes in an OPERATOR-PATCH.md, as dicts with where, what, kind, taken_over (None when open)."""
    out, head = [], None
    for ln in patch_md.read_text(encoding="utf-8").splitlines():
        if not ln.strip().startswith("|"):
            head = None
            continue
        cells = _cells(ln)
        if head is None:
            low = [c.lower() for c in cells]
            head = low if ("where" in low and "what" in low) else []
            continue
        if not head or re.fullmatch(r"[-: |]+", ln.strip()):
            continue
        get = lambda name: cells[head.index(name)] if name in head and head.index(name) < len(cells) else ""
        took = get("taken over by")
        out.append({"where": get("where"), "what": get("what"),
                    "kind": get("kind").lower() or guess_kind(get("where")),
                    "taken_over": None if took.lower() in OPEN else took})
    return out


def hand_fix_rows(md):
    """The fixes in a HAND-FIXES.md: numbered sections with a Where line."""
    out, cur = [], None
    for ln in md.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^## \d+\.\s*(.+)", ln)
        if m:
            cur = {"where": "", "what": m.group(1).strip(), "kind": "", "taken_over": None}
            out.append(cur)
        elif ln.startswith("## "):
            cur = None
        elif cur is not None and not cur["where"]:
            w = re.match(r"^- Where:\s*(.+)", ln)
            if w:
                cur["where"] = w.group(1).strip()
            t = re.match(r"^- Taken over by:\s*(.+)", ln)
            if t and t.group(1).strip().lower() not in OPEN:
                cur["taken_over"] = t.group(1).strip()
    for r in out:
        r["kind"] = guess_kind(r["where"])
    return out


def summary(run_dir):
    """{recorded, fixes, taken_over, open, by_kind, rows} for a run folder."""
    run_dir = Path(run_dir).expanduser()
    p, h = run_dir / "report" / "OPERATOR-PATCH.md", run_dir / "HAND-FIXES.md"
    if not p.exists() and not h.exists():
        return {"recorded": False, "fixes": 0, "taken_over": 0, "open": 0, "by_kind": {}, "rows": []}
    rs = (rows(p) if p.exists() else []) + (hand_fix_rows(h) if h.exists() else [])
    kinds = {}
    for r in rs:
        kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    took = sum(1 for r in rs if r["taken_over"])
    return {"recorded": True, "fixes": len(rs), "taken_over": took, "open": len(rs) - took, "by_kind": kinds,
            "rows": rs}


def made_by(s):
    """One line for the acceptance report."""
    if not s["fixes"]:
        return "factory alone (no hand fix recorded)"
    kinds = ", ".join(f"{n} {k}" for k, n in sorted(s["by_kind"].items(), key=lambda x: -x[1]))
    return (f"factory plus operator: {s['fixes']} hand fixes ({kinds}); {s['taken_over']} taken over by the factory "
            f"since, {s['open']} open")


def to_md(s):
    if not s["fixes"]:
        return []
    md = ["| Where | What | Kind | Taken over by |", "|---|---|---|---|"]
    md += [f"| {r['where']} | {r['what']} | {r['kind']} | {r['taken_over'] or 'open'} |" for r in s["rows"]]
    return md


def main(argv):
    if not argv:
        sys.exit(__doc__)
    print(f"{'run':40} {'fixes':>5} {'taken':>5} {'open':>5}  kinds")
    for d in argv:
        s = summary(d)
        name = Path(d).expanduser().name
        if not s["recorded"]:
            print(f"{name:40} {'-':>5} {'-':>5} {'-':>5}  no hand fix recorded")
            continue
        kinds = ", ".join(f"{k} {n}" for k, n in sorted(s["by_kind"].items()))
        print(f"{name:40} {s['fixes']:>5} {s['taken_over']:>5} {s['open']:>5}  {kinds}")


if __name__ == "__main__":
    main(sys.argv[1:])
