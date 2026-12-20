"""Rule packs: which engine rules a project takes (20 Dec 2026).

The engine rules (rules.json, built by build_rules.py) are grouped in packs (packs.yaml): `core` for any
kind of solution, `services` for service-based ones. A project chooses its packs and may exclude single
engine rules with a reason. Without a choice a project takes every pack, so existing projects see no change.

Used by pipeline/project.py (factory projects, project.yaml) and by the spec-lifecycle skill
(skills/spec-lifecycle/scripts/rules.py, lifecycle.yaml). Python 3 with PyYAML.
"""
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent


def load_packs(path=HERE / "packs.yaml"):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def pack_of(rule_id, cfg):
    """The pack of one engine rule: its own entry under `rules`, else the pack of its prefix, else None."""
    if rule_id in (cfg.get("rules") or {}):
        return cfg["rules"][rule_id]
    prefix = rule_id.split("-")[0]
    for name, pack in cfg["packs"].items():
        if prefix in pack.get("prefixes", []):
            return name
    return None


def select(rules, packs=None, exclude=None, cfg=None):
    """Keep the engine rules of the chosen packs, minus the excluded ones.

    rules: a list of engine rules (dicts with id). packs: names, or None for every pack.
    exclude: {rule id: reason}; every reason must be given and every id must be an engine rule.
    Returns (kept, report). Raises ValueError on an unknown pack, an unknown id or a missing reason,
    so a mistake in the project's choice stops the run instead of silently checking the wrong rules.
    """
    cfg = cfg or load_packs()
    known = set(cfg["packs"])
    wanted = set(known if packs is None else packs)
    if wanted - known:
        raise ValueError(f"unknown rule pack(s) {sorted(wanted - known)}; known: {sorted(known)}")
    exclude = exclude or {}
    ids = {r["id"] for r in rules}
    bad = sorted(k for k in exclude if k not in ids)
    if bad:
        raise ValueError(f"excluded rule(s) {bad} are not engine rules")
    empty = sorted(k for k, v in exclude.items() if not str(v or "").strip())
    if empty:
        raise ValueError(f"excluded rule(s) {empty} need a reason")
    kept, by_pack, outside = [], {}, []
    for r in rules:
        p = pack_of(r["id"], cfg)
        if p is None:
            outside.append(r["id"])
            p = "core"  # a rule no pack claims is never dropped silently
        if p in wanted and r["id"] not in exclude:
            kept.append(dict(r, pack=p))
            by_pack[p] = by_pack.get(p, 0) + 1
    report = {"packs": sorted(wanted), "kept": len(kept), "by_pack": by_pack,
              "excluded": dict(sorted(exclude.items())), "unassigned": outside}
    return kept, report
