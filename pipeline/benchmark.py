#!/usr/bin/env python3
"""Model benchmark as a routine (18 Dec 2026, from the AI.Backbone model governance: tiers per role, benchmarked
every few weeks).

The method was already there: swap one student, keep the exam. On 11 Dec 2026 DeepSeek V4 Pro and Mistral wrote
the Off-boarding code against run 7's suite, unchanged and sealed, so their scores compare with Claude's directly
(156 and 37 of 208 criteria). This script makes that a repeatable run with a table, instead of a hand-made one.

The exam and the contenders are in the project's benchmark.yaml:

  exam:
    component: offboarding
    tests_from: run7            # a GOOD ENOUGH run: its sealed suite is the exam and is never changed
  role: write_code              # the role that is swapped (this cycle: the code writer)
  every_days: 30                # how often a contender is due
  max_hours: 12                 # a contender that runs longer is stopped and recorded as such
  local_only: true              # refuse a contender that is not provider ollama-local (no credits, nothing leaves)
  contenders:
    qwen4: components/offboarding/agents/local-qwen4.yaml       # an agents overlay, as for ./factory run --agents
    devstral: components/offboarding/agents/local-devstral.yaml

  ./factory benchmark plan                  the exam, the contenders, their last result and which one is due
  ./factory benchmark run <contender>       prepare the run and start it (asks first; --yes for a schedule)
  ./factory benchmark run --due             the contender whose last run is oldest, if it is due; else nothing
  ./factory benchmark table                 write benchmark.md and benchmark.json in the project

A benchmark run is named bench-<contender>-<YYYYMMDD>. Prepare copies the exam's tests/work (without results and
virtualenvs), seals it, and marks the test side as taken over, so run.py writes only the code: no test writer,
no suite review, no UI writer (only the UI suite). Then it runs write, stack, suite, ui, fix, rerun, store_down and
verify; scans, fuzzing, the design review and the report are left out to save hours, since they do not change the
score. The held-out checks run after, when the component has them. The table also picks up the earlier hand-made
swap runs (deepseek-b1, mistral-b1) and the exam itself as the reference.
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project import CFG, ROOT  # noqa: E402

PIPE = Path(__file__).resolve().parent
STEPS = "write,stack,suite,ui,fix,rerun,store_down,verify"
COPY_SKIP = {"reports", "node_modules", "__pycache__"}
CODE_LABELS = ("write_code", "write_ui", "fix_5")
LEGACY = {"deepseek_b": "code_by", "mistral_b": "code_by"}  # the hand-made swap runs of 11 Dec 2026


def load_cfg():
    p = ROOT / "benchmark.yaml"
    if not p.exists():
        sys.exit(f"no {p}: see the docstring of pipeline/benchmark.py for its format")
    c = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    for k in ("exam", "contenders"):
        if not c.get(k):
            sys.exit(f"benchmark.yaml needs {k}")
    return c


def runs_root():
    return Path(CFG.get("runs", "~/src/spec-factory-runs")).expanduser()


def run_dir(comp, name):
    return runs_root() / f"{CFG.get('name', 'project').lower().replace(' ', '-')}-{comp}-{name}"


def read_json(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def overlay(cfg, contender):
    f = cfg["contenders"].get(contender)
    if not f:
        sys.exit(f"unknown contender {contender}; known: {', '.join(cfg['contenders'])}")
    p = (ROOT / f) if not Path(f).is_absolute() else Path(f)
    if not p.exists():
        sys.exit(f"agents overlay {p} not found")
    ov = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    ov = ov.get("agents", ov)
    return p, ov


def check_local(cfg, contender, ov):
    if cfg.get("local_only", True) and ov.get("provider") != "ollama-local":
        sys.exit(f"{contender}: provider {ov.get('provider')!r}, but benchmark.yaml has local_only: a benchmark runs on "
                 "local models only (no credits, nothing leaves the machine)")


def copy_suite(src, dst):
    """The exam's tests/work without results, virtualenvs, node_modules and caches."""
    def ignore(d, names):
        return [n for n in names if n in COPY_SKIP or n.startswith(".venv")]
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, symlinks=True, ignore=ignore)


def prepare(cfg, contender, name):
    comp, ref = cfg["exam"]["component"], cfg["exam"]["tests_from"]
    ref_dir, new = run_dir(comp, ref), run_dir(comp, name)
    if not (ref_dir / "tests/work").exists():
        sys.exit(f"the exam {ref_dir}/tests/work does not exist")
    if new.exists():
        sys.exit(f"{new} exists already")
    ov_file, ov = overlay(cfg, contender)
    check_local(cfg, contender, ov)
    r = subprocess.run([sys.executable, PIPE / "run.py", comp, name, "--only", "prepare", "--agents", str(ov_file)])
    if r.returncode != 0:
        sys.exit("prepare failed")
    copy_suite(ref_dir / "tests/work", new / "tests/work")
    if (ref_dir / "tests/review").exists():
        shutil.copytree(ref_dir / "tests/review", new / "tests/review", dirs_exist_ok=True)
    st = read_json(new / "RUN.json") or {}
    ref_st = read_json(ref_dir / "RUN.json") or {}
    ref_seal = (ref_st.get("suite_seal") or {}).get("digest")
    st["benchmark"] = {"contender": contender, "agents": str(ov_file), "role": cfg.get("role", "write_code"),
                       "tests_from": ref, "exam_seal": ref_seal, "started": datetime.datetime.now().isoformat(timespec="minutes")}
    steps = st.setdefault("steps", {})
    steps.setdefault("write", {})["write_tests"] = {"model": "taken over", "from_reference": ref, "is_error": False}
    (new / "RUN.json").write_text(json.dumps(st, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    # Seal the copied suite the way run.py does; the code writer must not change it.
    sys.path.insert(0, str(PIPE))
    import run as runmod  # noqa: E402
    rr = runmod.Run(comp, name, False, str(ov_file))
    rr.seal("benchmark: suite copied from the exam", reason=f"exam {ref}, unchanged")
    sealed = (rr.state().get("suite_seal") or {}).get("files") or {}
    # The exam as it is on disk, hashed the same way (a run older than 11 Dec 2026 has no seal of its own).
    ref_files = runmod.Run(comp, ref, True).suite_files()
    if ref_files != sealed:
        diff = sorted(set(ref_files.items()) ^ set(sealed.items()))[:5]
        sys.exit(f"the copied suite differs from the exam's seal: {diff}; the exam is not the same, stopped")
    print(f"{new} prepared: code by {contender} ({ov.get('model')}), exam {comp} {ref}: {len(sealed)} suite files, "
          f"identical to the exam")
    return comp, ov_file


def run_contender(cfg, contender, yes=False):
    name = f"bench-{contender}-{datetime.date.today():%Y%m%d}"
    ov_file, ov = overlay(cfg, contender)
    check_local(cfg, contender, ov)
    comp = cfg["exam"]["component"]
    hours = float(cfg.get("max_hours", 12))
    cmd = [sys.executable, str(PIPE / "run.py"), comp, name, "--only", STEPS, "--agents", str(ov_file)]
    print(f"benchmark {name}: {contender} ({ov.get('model')}) writes the {comp} code against the sealed suite of "
          f"{cfg['exam']['tests_from']}; local model, no credits; stopped after {hours:g} h.\nThen: {' '.join(cmd[1:])}")
    if not yes and input("Start? [y/N] ").strip().lower() != "y":
        print("not started")
        return
    prepare(cfg, contender, name)
    t0 = datetime.datetime.now()
    try:
        r = subprocess.run(cmd, timeout=hours * 3600)
        outcome = "finished" if r.returncode == 0 else f"stopped with exit {r.returncode}"
    except subprocess.TimeoutExpired:
        outcome = f"stopped after {hours:g} h (max_hours)"
    d = run_dir(comp, name)
    checks = Path(os.environ.get("SPEC_FACTORY_HELDOUT", "~/src/spec-factory-heldout")).expanduser() / comp
    if checks.exists() and (d / "report/acceptance.json").exists():
        subprocess.run([sys.executable, str(PIPE / "verify_build.py"), comp, name, "--checks", str(checks)])
    st = read_json(d / "RUN.json") or {}
    st.setdefault("benchmark", {}).update(outcome=outcome, hours=round((datetime.datetime.now() - t0).seconds / 3600, 1))
    (d / "RUN.json").write_text(json.dumps(st, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{name}: {outcome}")
    write_table(cfg)


def criteria(acc):
    c = ((acc or {}).get("checks") or {}).get("criteria") or {}
    det = c.get("detail", "")
    return det.split(" live criteria")[0] if " of " in det else "?"


def row_for(d, comp, ref):
    st = read_json(d / "RUN.json") or {}
    b = st.get("benchmark")
    legacy = next((st[k] for k in LEGACY if k in st), None)
    is_ref = d.name.endswith(f"-{comp}-{ref}")
    if not (b or legacy or is_ref):
        return None
    if legacy and legacy.get("tests_from") != ref:
        return None
    if b and b.get("tests_from") != ref:
        return None
    acc = read_json(d / "report/acceptance.json")
    held = read_json(d / "report/heldout.json") or {}
    steps = st.get("steps") or {}
    model = (legacy or {}).get("code_by") or ((steps.get("write") or {}).get("write_code") or {}).get("model")
    secs = sum((v.get("seconds") or 0) for k, v in steps.items() if k in STEPS.split(","))
    # The code writer's calls only: write_code, write_ui and its fix rounds (fix_55...), not the test side.
    cost = sum((x.get("cost_usd") or 0) for v in steps.values() for lab, x in v.items()
               if isinstance(x, dict) and lab.startswith(CODE_LABELS))
    billed_elsewhere = any(isinstance(x, dict) and lab.startswith(CODE_LABELS) and x.get("cost_usd") is None
                           for v in steps.values() for lab, x in v.items())
    hand = d / "HAND-FIXES.md"
    n_hand = sum(1 for ln in hand.read_text(encoding="utf-8").splitlines() if ln.startswith("## ") and ln[3:4].isdigit()) \
        if hand.exists() else 0
    hs = held.get("summary") or {}
    h_pass, h_tot = hs.get("PASS"), hs.get("total")
    if not h_tot:   # an earlier held-out run under another name (heldout-*.json)
        alt = sorted(d.glob("report/heldout*.json"))
        hs = ((read_json(alt[-1]) or {}).get("summary") or {}) if alt else {}
        h_pass, h_tot = hs.get("PASS"), hs.get("total")
        h_note = f" ({alt[-1].stem})" if h_tot else ""
    else:
        h_note = ""
    return {"run": d.name.split(f"-{comp}-", 1)[-1], "role": "reference (exam)" if is_ref else (b or {}).get("role", "write_code"),
            "code_by": model or "?", "verdict": (acc or {}).get("verdict", (b or {}).get("outcome", "not judged")),
            "criteria": criteria(acc), "heldout": f"{h_pass} of {h_tot}{h_note}" if h_tot else "-",
            "hours": round(secs / 3600, 1), "cost_usd": "Ollama" if billed_elsewhere else round(cost, 2), "hand_fixes": n_hand,
            "outcome": (b or {}).get("outcome", "")}


def write_table(cfg):
    comp, ref = cfg["exam"]["component"], cfg["exam"]["tests_from"]
    rows = [r for d in sorted(runs_root().glob(f"*-{comp}-*")) if d.is_dir()
            for r in [row_for(d, comp, ref)] if r]
    md = ["# Model benchmark", "", f"Written by `pipeline/benchmark.py` on {datetime.date.today()}. The exam: the sealed "
          f"suite of {comp} {ref}, unchanged for every contender, so the scores compare. Only the code writer is "
          "swapped. Hours are step time (write to verify); cost is the code writer's in USD (0 for a local model, "
          "empty for Ollama Cloud, billed by Ollama). A hand fix counts against the model.", "",
          "| Run | Code by | Verdict | Criteria passed | Held-out | Hours | Cost USD | Hand fixes | Note |",
          "|---|---|---|---|---|---|---|---|---|"]
    md += [f"| {r['run']} | {r['code_by']} | {r['verdict']} | {r['criteria']} | {r['heldout']} | {r['hours']:g} | "
           f"{r['cost_usd'] if isinstance(r['cost_usd'], str) else format(r['cost_usd'], 'g')} | {r['hand_fixes']} | {r['role'] if r['role'].startswith('reference') else r['outcome']} |"
           for r in rows]
    (ROOT / "benchmark.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (ROOT / "benchmark.json").write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    print(f"{ROOT / 'benchmark.md'}: {len(rows)} rows")
    return rows


def last_runs(cfg):
    comp = cfg["exam"]["component"]
    out = {c: None for c in cfg["contenders"]}
    for d in runs_root().glob(f"*-{comp}-bench-*"):
        b = (read_json(d / "RUN.json") or {}).get("benchmark") or {}
        c, at = b.get("contender"), b.get("started", "")
        if c in out and (out[c] is None or at > out[c]):
            out[c] = at
    return out


def due(cfg):
    """The contender whose last run is oldest (never run first), when it is older than every_days."""
    last = last_runs(cfg)
    limit = datetime.datetime.now() - datetime.timedelta(days=float(cfg.get("every_days", 30)))
    order = sorted(last.items(), key=lambda kv: kv[1] or "")
    for c, at in order:
        if not at or datetime.datetime.fromisoformat(at) < limit:
            return c
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["plan", "run", "table"])
    ap.add_argument("contender", nargs="?")
    ap.add_argument("--due", action="store_true", help="with run: the contender that is due, if any")
    ap.add_argument("--yes", action="store_true", help="with run: do not ask (for a schedule)")
    a = ap.parse_args()
    cfg = load_cfg()
    if a.action == "table":
        write_table(cfg)
    elif a.action == "plan":
        e = cfg["exam"]
        print(f"exam: {e['component']} {e['tests_from']}; role {cfg.get('role', 'write_code')}; every "
              f"{cfg.get('every_days', 30)} days; max {cfg.get('max_hours', 12)} h; local only: {cfg.get('local_only', True)}")
        for c, at in last_runs(cfg).items():
            print(f"  {c:12} last run {at or 'never'}  ({cfg['contenders'][c]})")
        print(f"due: {due(cfg) or 'none'}")
    else:
        c = due(cfg) if a.due else a.contender
        if not c:
            print("no contender due" if a.due else "name a contender or use --due")
            return
        run_contender(cfg, c, a.yes)


if __name__ == "__main__":
    main()
