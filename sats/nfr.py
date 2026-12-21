"""The NFR catalogue and how a SAT applies it (22 Dec 2026).

The catalogue (guidelines/nfr-catalogue.yaml) is the one fixed set of NFR kinds. A SAT states every item:
required or optional with a default target and a measure, or n/a with a reason. A UI channel may add to an
item (it makes it required for that channel). `check(sat, channels)` returns the problems; `applied(...)`
the merged list for SAT.md and the requirements writer.
Run: python3 sats/nfr.py   (checks every SAT and channel; exit 1 on a problem)
"""
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
CATALOGUE = HERE.parent / "guidelines/nfr-catalogue.yaml"
APPLIES = {"required", "optional", "n/a"}
MEASURES = {"test", "load", "measurement", "review", "person"}


def catalogue():
    return yaml.safe_load(CATALOGUE.read_text(encoding="utf-8"))["items"]


def _entry_problems(e, where, cat):
    p = []
    i = e.get("id")
    if i not in cat:
        p.append(f"{where}: unknown NFR id {i!r} (not in guidelines/nfr-catalogue.yaml)")
    if e.get("applies") not in APPLIES:
        p.append(f"{where} {i}: applies must be one of {sorted(APPLIES)}")
    elif e["applies"] == "n/a":
        if not str(e.get("reason") or "").strip():
            p.append(f"{where} {i}: n/a needs a reason")
    else:
        if not str(e.get("default") or "").strip():
            p.append(f"{where} {i}: {e['applies']} needs a default target")
        if e.get("measure") not in MEASURES:
            p.append(f"{where} {i}: measure must be one of {sorted(MEASURES)}")
    return p


def check(sat, channel_defs=None):
    """Problems of a SAT (dict from sat.yaml) and its channels: every catalogue item stated once, entries well formed."""
    cat = catalogue()
    sid = sat.get("id", "?")
    p, seen = [], {}
    for e in sat.get("nfr") or []:
        p += _entry_problems(e, f"SAT {sid}", cat)
        if e.get("id") in seen:
            p.append(f"SAT {sid}: {e['id']} stated twice")
        seen[e.get("id")] = e
    p += [f"SAT {sid}: catalogue item {i} not stated (required, optional or n/a with a reason)"
          for i in cat if i not in seen]
    for c, d in (channel_defs or {}).items():
        for e in d.get("nfr") or []:
            p += _entry_problems(e, f"channel {c}", cat)
            if e.get("applies") == "n/a":
                p.append(f"channel {c} {e.get('id')}: a channel can add to an item, not set it n/a")
            if seen.get(e.get("id"), {}).get("applies") == "n/a":
                p.append(f"channel {c} {e.get('id')}: the SAT says n/a, the channel says {e.get('applies')}")
    return p


def applied(sat, channel_defs=None):
    """Rows (id, applies, default or reason, measure, from) in catalogue order; a channel entry comes after the SAT's."""
    rows = []
    by = {e["id"]: e for e in sat.get("nfr") or []}
    for i in catalogue():
        e = by.get(i)
        if e:
            rows.append((i, e["applies"], e.get("default") or e.get("reason", ""), e.get("measure", ""), "SAT"))
        for c, d in (channel_defs or {}).items():
            for ce in d.get("nfr") or []:
                if ce.get("id") == i:
                    rows.append((i, ce["applies"], ce.get("default", ""), ce.get("measure", ""), f"channel {c}"))
    return rows


def main():
    probs = []
    chans = {p.parent.name: yaml.safe_load(p.read_text(encoding="utf-8")) for p in (HERE / "channels").glob("*/channel.yaml")}
    for f in sorted(HERE.glob("*/sat.yaml")):
        s = yaml.safe_load(f.read_text(encoding="utf-8"))
        s.setdefault("id", f.parent.name)
        probs += check(s, {c: chans[c] for c in s.get("channels", []) if c in chans})
    print("\n".join(probs) if probs else f"NFR catalogue: {len(catalogue())} items, every SAT states each: PASS")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
