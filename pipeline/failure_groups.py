#!/usr/bin/env python3
"""Group the failed scenarios of a suite run by their likely cause.

  python3 failure_groups.py REPORT.json [REPORT.json ...] [--md FILE] [--top N]

Why (13 Dec 2026): before the fix round of Off-boarding run 8, 245 API scenarios failed with
"no credentialId fixture for agent-19.example: 404", "... agent-20.example: 404" and so on: one cause, spread
over 245 rows of a bug list. The fix agent read them as many bugs. Grouped, it is one row: 245 times the same
message, in these steps. The fix agent gets the groups first, largest first, and the list after them.

The message of the first failed step is normalised: UUIDs, host numbers (agent-19.example), long hex ids,
timestamps and other numbers become placeholders; HTTP status codes stay (a 404 and a 409 are different causes).
Behave/Cucumber JSON reports (tests/work/reports/*.json). A helper for the fix round, not a check.
"""
import argparse
import collections
import json
import re
import sys
from pathlib import Path

RULES = [
    (re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"), "<uuid>"),
    (re.compile(r"\d{4}-\d{2}-\d{2}[T ][\d:.]+Z?"), "<time>"),
    (re.compile(r"\b([a-z][a-z-]*)-\d+(\.[a-z.]+)"), r"\1-<n>\2"),          # agent-19.example
    (re.compile(r"\b[0-9a-f]{16,}\b"), "<hex>"),
    (re.compile(r"(?<![\w.])(?!(?:[1-5]\d\d)\b)\d+(\.\d+)?\b"), "<n>"),     # numbers, not HTTP status codes
    (re.compile(r"0x[0-9a-fA-F]+"), "<addr>"),
]


def normalise(msg):
    lines = [l.strip() for l in msg.strip().splitlines() if l.strip()]
    # the assertion line, not the traceback: the last line that is not a frame
    keep = [l for l in lines if not l.startswith(("File ", "Traceback", "^", "~"))] or lines or ["(no message)"]
    m = keep[-1][:300]
    for rx, rep in RULES:
        m = rx.sub(rep, m)
    return m


def behave_features(text):
    """The features of a behave JSON report. A harness may write an object instead of a list when a suite
    has nothing to run (CM run 7: {"note": "no front end ...", "features": []}); read its "features" then."""
    data = json.loads(text or "[]")
    if isinstance(data, dict):
        data = data.get("features") or []
    return [f for f in data if isinstance(f, dict)] if isinstance(data, list) else []


def failures(reports):
    for rp in reports:
        mode = Path(rp).stem
        for feature in behave_features(Path(rp).read_text()):
            for el in feature.get("elements", []):
                if el.get("type") == "background" or el.get("status") not in ("failed", "error"):
                    continue
                step, msg = "", ""
                for st in el.get("steps", []):
                    res = st.get("result") or {}
                    if res.get("status") in ("failed", "error", "undefined"):
                        m = res.get("error_message", "")
                        msg = "\n".join(m) if isinstance(m, list) else str(m)
                        step = f"{st.get('keyword', '').strip()} {st.get('name', '')}"
                        if res.get("status") == "undefined":
                            msg = msg or "step not implemented (undefined)"
                        break
                yield {"mode": mode, "feature": feature.get("name", ""), "scenario": el.get("name", ""),
                       "step": step, "message": msg}


def groups(reports):
    g = collections.OrderedDict()
    for f in failures(reports):
        k = normalise(f["message"])
        g.setdefault(k, []).append(f)
    return sorted(g.items(), key=lambda kv: -len(kv[1]))


def to_md(gs, top=15):
    total = sum(len(v) for _, v in gs)
    md = [f"## Failure groups ({total} failed scenarios, {len(gs)} distinct causes)", "",
          "Grouped by the normalised message of the first failed step (pipeline/failure_groups.py). Scenarios in one "
          "group most likely share one cause: look for that cause first, in the build or the stack, before fixing "
          "scenarios one by one.", ""]
    for i, (msg, rows) in enumerate(gs[:top], 1):
        steps = collections.Counter(r["step"] for r in rows).most_common(3)
        feats = collections.Counter(r["feature"] for r in rows)
        md.append(f"{i}. **{len(rows)} scenarios**: `{msg}`")
        md.append(f"   - failed step: " + "; ".join(f"{s} ({n})" for s, n in steps))
        md.append(f"   - in {len(feats)} features, for example: " + "; ".join(r["scenario"] for r in rows[:2]))
    if len(gs) > top:
        md.append(f"\n{len(gs) - top} smaller groups ({sum(len(v) for _, v in gs[top:])} scenarios) are in the list below.")
    return "\n".join(md) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("reports", nargs="+")
    ap.add_argument("--md")
    ap.add_argument("--top", type=int, default=15)
    a = ap.parse_args()
    md = to_md(groups(a.reports), a.top)
    if a.md:
        Path(a.md).write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
