"""Solution architecture templates (SATs): load and resolve one (20 Dec 2026).

A project names its SAT and its UI channels (project.yaml or lifecycle.yaml: `sat`, `channels`). Every
project must name one: SAIL has no default shape. Design: docs/solution-architecture-templates.md.
Python 3 with PyYAML.
"""
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
DEPLOY_KEYS = ("package", "trial", "smoke", "upgrade", "target", "approval")   # what step 90 needs to know


def known():
    return sorted(p.parent.name for p in HERE.glob("*/sat.yaml"))


def known_channels():
    return sorted(p.parent.name for p in (HERE / "channels").glob("*/channel.yaml"))


def resolve(sat_id, channels=None, where="project.yaml"):
    """The SAT with its channels, checked. Raises ValueError with a message for the person."""
    if not sat_id:
        raise ValueError(f"{where} names no SAT. Every project must name one: sat: <id> and channels: [...]. "
                         f"Known SATs: {', '.join(known())}; channels: {', '.join(known_channels())}. "
                         "See docs/solution-architecture-templates.md.")
    f = HERE / sat_id / "sat.yaml"
    if not f.exists():
        raise ValueError(f"{where}: unknown SAT {sat_id!r}; known: {', '.join(known())}")
    sat = yaml.safe_load(f.read_text(encoding="utf-8"))
    channels = list(channels if channels is not None else sat.get("channels", []))
    allowed = set(sat.get("channels", []))
    wrong = [c for c in channels if c not in allowed]
    if wrong:
        raise ValueError(f"{where}: channel(s) {wrong} are not part of SAT {sat_id}; it allows {sorted(allowed)}")
    sat["channel_defs"] = {}
    for c in channels:
        cf = HERE / "channels" / c / "channel.yaml"
        if not cf.exists():
            raise ValueError(f"SAT {sat_id} names channel {c!r}, which has no channels/{c}/channel.yaml")
        sat["channel_defs"][c] = yaml.safe_load(cf.read_text(encoding="utf-8"))
    sat["channels"] = channels
    missing = [p for p in _paths(sat) if not _expand(p).exists()]
    if missing:
        raise ValueError(f"SAT {sat_id} names files that do not exist: {missing}")
    if 90 in (sat.get("factory") or {}).get("steps", []):
        gaps = [k for k in DEPLOY_KEYS if not (sat.get("deploy") or {}).get(k)]
        if gaps:
            raise ValueError(f"SAT {sat_id} runs step 90 but its deploy section misses: {', '.join(gaps)}")
    import nfr  # noqa: E402 (sats/nfr.py, next to this file)
    sat.setdefault("id", sat_id)
    bad = nfr.check(sat, sat["channel_defs"])
    if bad:
        raise ValueError(f"SAT {sat_id}: its NFRs do not follow guidelines/nfr-catalogue.yaml: " + "; ".join(bad))
    return sat


ENGINE = HERE.parent
SKILL = ENGINE / "skills" / "spec-lifecycle"


def _expand(p):
    return Path(p.replace("{ENGINE}", str(ENGINE)).replace("{SKILL}", str(SKILL)))


def _paths(node):
    """Every brief and template path ({ENGINE}/... or {SKILL}/...) the SAT and its channels name."""
    if isinstance(node, dict):
        for v in node.values():
            yield from _paths(v)
    elif isinstance(node, list):
        for v in node:
            yield from _paths(v)
    elif isinstance(node, str) and node.startswith(("{ENGINE}/", "{SKILL}/")):
        yield node


def sat_rules(sat):
    """The SAT's own rules (rules_file, relative to sats/), or an empty list."""
    import json
    f = sat.get("rules_file")
    if not f:
        return []
    return [dict(r, origin=f"sat ({sat['id']})") for r in json.loads((HERE / f).read_text(encoding="utf-8"))]
