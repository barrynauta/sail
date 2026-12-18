#!/usr/bin/env python3
"""People's effort next to the machine's: the effort baseline (18 Dec 2026, from the AI.Backbone proof of value).

A run already records what the machine spent: seconds per step and cost in USD per agent (RUN.json). What the
experts spent was not recorded, so "how much faster than a team?" had no answer. This script keeps both.

People log their own hours, per component, in <component>/effort.json (in the project, next to build.yaml):

  ./factory effort <component> add <hours> "<what>" [--run <run>] [--who <name>] [--phase spec|run]
  ./factory effort <component>                    list the entries and the totals
  ./factory effort <component> --run <run>        the effort section for one run (what the report adds)

phase spec: work on the specifications (steps 10 to 30: reading findings, answering questions, decisions), shared
by every run of the component. phase run (the default when --run is given): work on one run, such as reading the
suite at a pause point, a hand fix, reading the report.

The baseline, what a team would have spent without the factory, comes from build.yaml:

  effort_baseline:
    person_days: 40               # the estimate
    hours_per_day: 8              # optional, default 8
    source: "SC-1 estimate in the 2026 offer, line 4.2"   # where the number comes from: required

No baseline, no ratio: the report then says so. The numbers are as good as the logging; they never decide the
acceptance verdict.
"""
import argparse
import datetime
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project import CFG, component_dir  # noqa: E402

PHASES = ("spec", "run")


def log_path(comp):
    return Path(comp) / "effort.json"


def load(comp):
    p = log_path(comp)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def add(comp, hours, what, run=None, who=None, phase=None):
    if hours <= 0:
        raise ValueError("hours must be more than 0")
    if not what.strip():
        raise ValueError("say what the time was spent on")
    phase = phase or ("run" if run else "spec")
    if phase not in PHASES:
        raise ValueError(f"phase is one of {PHASES}")
    if phase == "run" and not run:
        raise ValueError("phase run needs --run")
    entries = load(comp)
    entries.append({"at": datetime.datetime.now().isoformat(timespec="minutes"), "hours": round(float(hours), 2),
                    "what": " ".join(what.split()), "phase": phase, **({"run": run} if run else {}),
                    **({"who": who} if who else {})})
    log_path(comp).write_text(json.dumps(entries, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return entries[-1]


def baseline(prof):
    b = (prof or {}).get("effort_baseline") or {}
    if not b.get("person_days"):
        return None
    if not str(b.get("source", "")).strip():
        raise ValueError("effort_baseline in build.yaml needs a source: where the estimate comes from")
    return {"hours": float(b["person_days"]) * float(b.get("hours_per_day", 8)), "person_days": float(b["person_days"]),
            "source": b["source"]}


def machine(run_state):
    """Seconds of the steps and agent cost in USD from a run's RUN.json state."""
    steps = run_state.get("steps") or {}
    secs = sum((s.get("seconds") or 0) for s in steps.values())
    cost = sum((v.get("cost_usd") or 0) for s in steps.values() for v in s.values() if isinstance(v, dict))
    unknown = any(isinstance(v, dict) and "cost_usd" in v and v["cost_usd"] is None for s in steps.values() for v in s.values())
    return secs, cost, unknown


def section(comp, run, prof, run_state):
    """The '## Effort' section of a run's report, written by the engine, not by an agent."""
    entries = load(comp)
    spec = [e for e in entries if e["phase"] == "spec"]
    mine = [e for e in entries if e["phase"] == "run" and e.get("run") == run]
    h_spec, h_run = sum(e["hours"] for e in spec), sum(e["hours"] for e in mine)
    secs, cost, unknown = machine(run_state)
    lines = ["## Effort", "", "Added by the engine (pipeline/effort.py), not by an agent. People log their own hours "
             "(`./factory effort`); the machine's time and cost come from RUN.json.", "",
             f"- People, specifications (shared by every run of the component): {h_spec:g} h in {len(spec)} entries",
             f"- People, this run: {h_run:g} h in {len(mine)} entries",
             f"- Machine, this run: {secs / 3600:.1f} h of step time, agent cost {cost:.2f} USD"
             + (" (plus Ollama Cloud tokens, billed by Ollama)" if unknown else "")]
    try:
        b = baseline(prof)
    except ValueError as e:
        b, lines = None, lines + [f"- Baseline: not used, {e}"]
    total = h_spec + h_run
    if b:
        lines.append(f"- Baseline without the factory: {b['person_days']:g} person days ({b['hours']:g} h), source: {b['source']}")
        if total:
            lines.append(f"- People's hours against the baseline: {total:g} of {b['hours']:g} h ({100 * total / b['hours']:.0f} %)")
        else:
            lines.append("- People's hours against the baseline: no hours logged, so no ratio")
    elif not any(x.startswith("- Baseline") for x in lines):
        lines.append("- Baseline without the factory: none in build.yaml (effort_baseline), so no ratio")
    if not entries:
        lines.append("- Note: nobody logged hours for this component; the people lines read 0 for that reason, not because "
                     "nobody worked")
    if mine or spec:
        lines += ["", "| When | Phase | Hours | What |", "|---|---|---|---|"]
        lines += [f"| {e['at'][:10]} | {e['phase']} | {e['hours']:g} | {e['what'].replace('|', '/')} |" for e in spec + mine]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("component")
    ap.add_argument("action", nargs="?", choices=["add"])
    ap.add_argument("hours", nargs="?", type=float)
    ap.add_argument("what", nargs="?")
    ap.add_argument("--run")
    ap.add_argument("--who")
    ap.add_argument("--phase", choices=PHASES)
    a = ap.parse_args()
    comp = component_dir(a.component)
    if a.action == "add":
        if a.hours is None or not a.what:
            sys.exit('usage: ./factory effort <component> add <hours> "<what>" [--run R] [--who N] [--phase spec|run]')
        try:
            e = add(comp, a.hours, a.what, a.run, a.who, a.phase)
        except ValueError as err:
            sys.exit(str(err))
        print(f"logged {e['hours']:g} h ({e['phase']}{', run ' + e['run'] if e.get('run') else ''}): {e['what']}")
        return
    prof = yaml.safe_load((comp / "build.yaml").read_text(encoding="utf-8")) if (comp / "build.yaml").exists() else {}
    if a.run:
        runs_root = Path(CFG.get("runs", "~/src/spec-factory-runs")).expanduser()
        rj = runs_root / f"{CFG.get('name', 'project').lower().replace(' ', '-')}-{a.component}-{a.run}" / "RUN.json"
        st = json.loads(rj.read_text(encoding="utf-8")) if rj.exists() else {}
        print(section(comp, a.run, prof, st))
        return
    entries = load(comp)
    for e in entries:
        print(f"{e['at']}  {e['phase']:4}  {e['hours']:>6g} h  {e.get('run', '-'):10}  {e['what']}")
    print(f"total {sum(e['hours'] for e in entries):g} h in {len(entries)} entries")


if __name__ == "__main__":
    main()
