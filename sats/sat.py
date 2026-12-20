"""Solution architecture templates (SATs): load and resolve one (20 Dec 2026).

A project names its SAT and its UI channels (project.yaml or lifecycle.yaml: `sat`, `channels`). Every
project must name one: SAIL has no default shape. Design: docs/solution-architecture-templates.md.
Python 3 with PyYAML.
"""
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent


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
    return sat
