"""Day situations and the walkthrough that closes step 1, for a SAT that asks for them (23 Dec 2026).

Used by check_ids.py (every user flow names its situation) and health.py (no approval of the step before the
walkthrough is done). A SAT asks for it with `closes_with` under a lifecycle step in its sat.yaml; today that is
the Personal App SAT, step 1.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "sats"))
from lifecycle_common import definition_id, folder, read, rel, tables, walk  # noqa: E402

SIT = re.compile(r"\bSIT-\d+\b")
SECOND = re.compile(r"^\W*second look\W*:\W*(.*\d.*)$", re.I | re.M)  # a date, not the template's <date>


def required(cfg, step="01"):
    """True when the process's SAT closes this step with a walkthrough."""
    if not cfg.get("sat"):
        return False
    import yaml
    f = Path(__file__).resolve().parents[3] / "sats" / str(cfg["sat"]) / "sat.yaml"
    if not f.exists():
        return False
    steps = (yaml.safe_load(f.read_text(encoding="utf-8")).get("lifecycle") or {}).get("steps") or {}
    return bool((steps.get(int(step)) or {}).get("closes_with"))


def check_situations(cfg, rep):
    """SIT-UNRES, FLOW-SIT, SIT-UNUSED and SIT-NONE. A process without SITUATIONS.md gets one warning at most."""
    base = folder(cfg, "requirements")
    f = base / "SITUATIONS.md"
    if not f.exists():
        if required(cfg) and (base / "REQUIREMENTS.md").exists() and not cfg.get("walkthrough_skipped"):
            rep.warn("SIT-NONE", rel(cfg, base), "no SITUATIONS.md: the SAT starts step 1 from the user's day")
        return 0
    defined = {c[0].strip("*` ") for _, rows in tables(read(f) or "") for _, c in rows
               if c and SIT.fullmatch(c[0].strip("*` "))}
    used = set()
    for p in walk(base, cfg, {".md"}):
        if p.name in ("SITUATIONS.md", "WALKTHROUGH.md", "QUESTIONS.md"):
            continue
        for i, ln in enumerate((read(p) or "").splitlines(), 1):
            named = set(SIT.findall(ln))
            used |= named
            for s in sorted(named - defined):
                rep.error("SIT-UNRES", f"{rel(cfg, p)}:{i}", f"{s} is not in SITUATIONS.md")
            d = definition_id(ln, cfg["prefixes"].get("process_step"))
            if d and not named and "no situation:" not in ln.lower():
                rep.error("FLOW-SIT", f"{rel(cfg, p)}:{i}", f"{d[1]} names no situation (SIT-n, or 'no situation: <reason>')")
    for s in sorted(defined - used):
        rep.warn("SIT-UNUSED", rel(cfg, f), f"{s}: no user flow serves it")
    return len(defined)


def missing(cfg, step="01"):
    """What still stands between this step and its approval; empty when nothing does."""
    if not required(cfg, step) or str(cfg.get("walkthrough_skipped") or "").strip():
        return []
    f = folder(cfg, "requirements") / "WALKTHROUGH.md"
    if not f.exists():
        return ["the walkthrough is not done: no 01-requirements/WALKTHROUGH.md"]
    text = read(f) or ""
    out = [] if SECOND.search(text) else ["the walkthrough has no date for the second look"]
    for header, rows in tables(text):
        if not header or header[-1].strip().lower() != "decision":
            continue
        out += [f"finding {c[0]} has no decision" for _, c in rows
                if re.fullmatch(r"H\d+", c[0].strip("*` ")) and (len(c) < len(header) or not c[-1].strip())]
    return out
