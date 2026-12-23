#!/usr/bin/env python3
"""Health of each step of a process folder: five separate signals, never one score (spec-lifecycle, carry).

"All checks pass" said nothing about the DOME Bridge specs of 19 Dec 2026: the form was right, but no step was
approved, no question answered and 14 of 26 requirements rested on internal sources only. This script shows
those signals side by side, per step, and says "not measured" where it has nothing to read.

  form       the check scripts (check_files, check_ids, check_criteria, gherkin --check): errors and warnings in this step's folder
  decided    the Status cell of the step in the process README, and the open questions of the step's
             QUESTIONS.md; blocking ones are those in lifecycle.yaml `blocking_questions` (not marked otherwise)
  grounded   step 1 only: requirements per value of the Class column (public, internal, dictated, ...)
  validated  validation rounds of the step (validation/<NN>-r<n>/), whether the last one has a VERIFIED.md,
             and the open V questions it left in QUESTIONS.md
  current    from the approvals recorded with --approve: has the step, or an earlier step, changed since its
             approval? Without a recorded approval: not measured

Recording an approval (the approver decides; this only writes down what they said):
  python3 health.py path/to/process --approve 02 --by "architect (name)"
It writes validation/approvals.json with the date, the hash of the step folder and the hash of the earlier steps.
When the SAT closes the step with a walkthrough (pna, step 1), it refuses (exit code 3) until that is done:
WALKTHROUGH.md with a second look and a decision on every finding, or `walkthrough_skipped` in lifecycle.yaml.

Never fails on a process that is unhealthy: exit code 0. Exit code 2 when the folder does not exist.

Examples:
  python3 health.py path/to/process            # a markdown table
  python3 health.py path/to/process --json
"""
import datetime
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from lifecycle_common import base_parser, folder, load_config, read, rel, tables, walk  # noqa: E402
from counts import questions  # noqa: E402
import walkthrough  # noqa: E402

STEPS = [("01", "requirements", "1 Requirements"), ("02", "architecture", "2 Architecture"),
         ("03", "stories", "3 Stories"), ("04", "ux", "4 UX and UI")]
CHECKS = ("check_files", "check_ids", "check_criteria", "gherkin")
NOT = "not measured"


def run_checks(cfg, config_arg):
    """Findings of the check scripts, each with its 'where' path."""
    out = []
    for c in CHECKS:
        cmd = [sys.executable, str(HERE / f"{c}.py"), str(cfg["root"]), "--json"] + (["--check"] if c == "gherkin" else [])
        if config_arg:
            cmd += ["--config", config_arg]
        p = subprocess.run(cmd, capture_output=True, text=True)
        try:
            data = json.loads(p.stdout)
        except json.JSONDecodeError:
            out.append({"level": "ERROR", "code": "RUN", "where": ".", "msg": f"{c} did not run: {p.stderr[-200:]}"})
            continue
        out += data.get("findings", [])
    return out


def step_of(where, cfg):
    w = str(where).replace(str(cfg["root"]) + "/", "")
    for nn, key, _ in STEPS:
        f = cfg["folders"].get(key, "")
        if f and (w == f or w.startswith(f + "/") or w.startswith(f + " ")):
            return nn
    return None


def readme_status(cfg):
    """Status cell per step folder from the process README table (columns Folder ... Status)."""
    res = {}
    text = read(cfg["root"] / "README.md") or ""
    for header, rows in tables(text):
        col = next((i for i, h in enumerate(header) if h.strip().lower() == "status"), None)
        if col is None:
            continue
        for _, cells in rows:
            m = re.search(r"\b(0\d)-", cells[0]) if cells else None
            if m and col < len(cells):
                res[m.group(1)] = cells[col].strip()
    return res


def classes(cfg):
    """Requirements per Class value, from step 1 tables whose first column holds a requirement id."""
    prefix = cfg["prefixes"].get("requirement")
    count = {}
    if not prefix:
        return count
    rx = re.compile(r"^" + re.escape(prefix) + r"[-.]?\d+$")
    seen = set()
    for p in walk(folder(cfg, "requirements"), cfg, {".md"}):
        if p.name.upper() == "QUESTIONS.MD":
            continue
        for header, rows in tables(read(p) or ""):
            col = next((i for i, h in enumerate(header) if h.strip().lower() == "class"), None)
            if col is None:
                continue
            for _, cells in rows:
                rid = cells[0].strip().strip("*") if cells else ""
                if rx.match(rid) and rid not in seen and col < len(cells):
                    seen.add(rid)
                    val = (cells[col].strip().lower().split() or ["empty"])[0].strip(",;.")
                    count[val] = count.get(val, 0) + 1
    return count


def generated_dirs(cfg):
    """Folders written by scripts from approved files (gherkin.py's feature files): they never count as a change."""
    return [folder(cfg, "stories") / "features"]


def tree_hash(paths, cfg):
    h = hashlib.sha256()
    skip = [g.resolve() for g in generated_dirs(cfg)]
    for base in paths:
        if not base.exists():
            continue
        for p in sorted(walk(base, cfg)):
            if any(g == p.resolve() or g in p.resolve().parents for g in skip):
                continue
            h.update(str(p.relative_to(cfg["root"])).encode())
            h.update(p.read_bytes())
    return h.hexdigest()[:12]


def step_dir(cfg, nn):
    key = next(k for n, k, _ in STEPS if n == nn)
    return folder(cfg, key)


def approvals_file(cfg):
    return folder(cfg, "validation") / "approvals.json"


def approve(cfg, nn, by):
    f = approvals_file(cfg)
    data = json.loads(f.read_text()) if f.exists() else {}
    earlier = [step_dir(cfg, n) for n, _, _ in STEPS if n < nn]
    data[nn] = {"by": by, "date": datetime.date.today().isoformat(), "hash": tree_hash([step_dir(cfg, nn)], cfg),
                "inputs": tree_hash(earlier, cfg)}
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    return data[nn]


def health(cfg, config_arg=None):
    findings = run_checks(cfg, config_arg)
    status = readme_status(cfg)
    blocking = set(cfg.get("blocking_questions") or [])
    letters = set(cfg.get("question_letters") or [])
    appr_f = approvals_file(cfg)
    appr = json.loads(appr_f.read_text()) if appr_f.exists() else {}
    vroot = folder(cfg, "validation")
    res = {"process": [x for x in findings if step_of(x["where"], cfg) is None], "steps": []}
    for nn, key, label in STEPS:
        d = step_dir(cfg, nn)
        exists = d.exists() and any(not f.name.startswith(".") for f in d.rglob("*") if f.is_file())
        row = {"step": label, "folder": rel(cfg, d), "exists": exists}
        if not exists:
            row.update(form="empty" if d.exists() else NOT, decided=status.get(nn, NOT), grounded=NOT,
                       validated=NOT, current=NOT)
            res["steps"].append(row)
            continue
        mine = [x for x in findings if step_of(x["where"], cfg) == nn]
        e = sum(x["level"] == "ERROR" for x in mine)
        row["form"] = {"ok": e == 0, "errors": e, "warnings": len(mine) - e}
        qf = d / "QUESTIONS.md"
        a = o = 0
        oid = []
        if qf.exists():
            a, o, oid = questions(qf, letters)
        row["decided"] = {"status": status.get(nn, NOT), "answered": a, "open": o,
                          "blocking open": sorted(set(oid) & blocking, key=oid.index) if blocking else NOT}
        if nn == "01":
            c = classes(cfg)
            row["grounded"] = c if c else NOT
        else:
            row["grounded"] = "step 1 only"
        rounds = sorted(p for p in vroot.glob(f"{nn}-r*") if p.is_dir()) if vroot.exists() else []
        if rounds:
            last = rounds[-1]
            row["validated"] = {"rounds": len(rounds), "last": last.name, "verified": (last / "VERIFIED.md").exists(),
                                "open V questions": sum(1 for q in oid if q.startswith("V"))}
        else:
            row["validated"] = {"rounds": 0}
        if nn in appr:
            ap = appr[nn]
            own = tree_hash([d], cfg)
            earlier = tree_hash([step_dir(cfg, n) for n, _, _ in STEPS if n < nn], cfg)
            row["current"] = {"approved": f"{ap['date']} by {ap['by']}", "changed since approval": own != ap["hash"],
                              "earlier step changed": earlier != ap.get("inputs")}
        else:
            row["current"] = NOT + " (no approval recorded)"
        res["steps"].append(row)
    return res


def cell(v, kind):
    if isinstance(v, str):
        return v
    if kind == "form":
        return ("✅ pass" if v["ok"] else f"❌ {v['errors']} errors") + (f", {v['warnings']} warnings" if v["warnings"] else "")
    if kind == "decided":
        b = v["blocking open"]
        bl = "blocking not marked" if b == NOT else (f"blocking open: {', '.join(b)}" if b else "no blocking open")
        mark = "✅" if v["status"].lower().startswith("approved") and not v["open"] else "⚠️"
        return f"{mark} {v['status']}; {v['answered']} answered, {v['open']} open; {bl}"
    if kind == "grounded":
        weak = sum(n for k, n in v.items() if k not in ("public", "dictated"))
        return ("✅ " if not weak else "⚠️ ") + ", ".join(f"{n} {k}" for k, n in v.items())
    if kind == "validated":
        if not v["rounds"]:
            return "❌ no round"
        return ("✅ " if v["verified"] and not v["open V questions"] else "⚠️ ") + \
            f"{v['rounds']} round(s), last {v['last']} {'verified' if v['verified'] else 'not verified'}, " \
            f"{v['open V questions']} open V questions"
    if kind == "current":
        stale = v["changed since approval"] or v["earlier step changed"]
        why = [w for w, f in (("changed since approval", v["changed since approval"]),
                              ("an earlier step changed", v["earlier step changed"])) if f]
        return ("❌ stale: " + ", ".join(why) if stale else "✅ unchanged") + f" (approved {v['approved']})"
    return str(v)


def main():
    ap = base_parser(__doc__)
    ap.add_argument("--approve", metavar="NN", help="record the approval of step NN (01 to 04)")
    ap.add_argument("--by", help="who approved, with --approve")
    args = ap.parse_args()
    cfg = load_config(args)
    if not Path(cfg["root"]).is_dir():
        print(f"no such folder: {cfg['root']}", file=sys.stderr)
        sys.exit(2)
    if args.approve:
        if not args.by:
            ap.error("--approve needs --by")
        todo = walkthrough.missing(cfg, args.approve.zfill(2))
        if todo:
            print("not recorded: " + "; ".join(todo) + ". See SAT.md, or give the reason in lifecycle.yaml "
                  "(walkthrough_skipped).", file=sys.stderr)
            sys.exit(3)
        print(json.dumps(approve(cfg, args.approve.zfill(2), args.by), indent=1))
        return
    res = health(cfg, args.config)
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return
    print(f"Health of {cfg['root']} (five signals per step, no overall score)\n")
    print("| Step | Form | Decided | Grounded | Validated | Current |\n|---|---|---|---|---|---|")
    for r in res["steps"]:
        print(f"| {r['step']} | " + " | ".join(cell(r[k], k) for k in ("form", "decided", "grounded", "validated", "current")) + " |")
    if res["process"]:
        e = sum(x["level"] == "ERROR" for x in res["process"])
        print(f"\nProcess-wide check findings (not in a step folder): {e} errors, {len(res['process']) - e} warnings")


if __name__ == "__main__":
    main()
