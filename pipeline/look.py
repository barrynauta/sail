#!/usr/bin/env python3
"""Approved reference pictures of the look (rule NAT-20, standard STD-15): compare a run with them, and approve.

The UI suite (step 60) saves one picture per surface and state of step 4, in light and dark, in
`tests/work/reports/look/`, named `<surface>.<state>.<light|dark>.png` (SF1.idle.dark.png). The approved pictures
live with the component, next to its regressions: `components/<name>/look/`, with `approvals.json` (who approved
which picture, when, from which run, and its hash).

  python3 pipeline/look.py <component> <run>                         compare; step 70a does this
  python3 pipeline/look.py <component> <run> approve --by "<name>" <picture ...>    approve these pictures
  python3 pipeline/look.py <component> <run> approve --by "<name>" --all            approve all pictures of the run

Approving is the designer's act: no agent runs it on its own. Without any approved picture the look is "not
checked": the first set comes from the first build whose look the designer approves.

Compare gives each picture one result:
  same        within the tolerance
  changed     differs, or has another size; a picture of the difference is in report/look/
  new         no approved picture yet
  missing     approved before, not taken in this run
  unapproved  the file in components/<name>/look/ is not the one that was approved

Tolerance: a pixel differs when a colour channel is more than 16 of 255 off; a picture differs when more than
`tests.look_tolerance` percent of its pixels do (build.yaml, default 0.1).

Writes report/look.md and report/look.json. Exit 0: all same, or not checked. Exit 10: anything else. Observed:
the orchestrator goes on, and acceptance.py never blocks on it unless the cycle's `acceptance.block` lists `look`.
Needs Pillow; without it the look is "not checked".
"""
import argparse
import datetime
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

NAME = re.compile(r"^[\w-]+\.[\w-]+\.(light|dark)\.png$")
CHANNEL = 16
TOLERANCE = 0.1


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pictures(folder):
    """name -> path of the pictures in a folder; a file with another name is no picture of the look."""
    return {p.name: p for p in sorted(folder.glob("*.png")) if NAME.match(p.name)} if folder.is_dir() else {}


def approvals(ref):
    f = ref / "approvals.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def difference(a, b, out=None):
    """Percent of pixels that differ, None when the sizes differ. Writes the difference (red on a faded copy) to out."""
    from PIL import Image, ImageChops
    x, y = Image.open(a).convert("RGBA"), Image.open(b).convert("RGBA")
    if x.size != y.size:
        return None
    # The largest channel difference per pixel, then 255 where it is above the limit.
    bands = ImageChops.difference(x, y).split()
    top = bands[0]
    for band in bands[1:]:
        top = ImageChops.lighter(top, band)
    mask = top.point(lambda v: 255 if v > CHANNEL else 0)
    share = 100 * mask.histogram()[255] / (x.width * x.height)
    if out and share:
        pale = Image.blend(y.convert("RGB"), Image.new("RGB", y.size, "white"), 0.7)
        pale.paste((220, 0, 0), mask=mask)
        out.parent.mkdir(parents=True, exist_ok=True)
        pale.save(out)
    return share


def compare(ref, taken, out, tolerance=TOLERANCE):
    """[{name, result, detail}] for every picture that is approved or taken."""
    old, new, ok = pictures(ref), pictures(taken), approvals(ref)
    rows = []
    for name in sorted(set(old) | set(new) | set(ok)):
        if name not in ok and name not in old:
            rows.append((name, "new", "waits for the designer"))
        elif name not in old or name not in ok or ok[name].get("sha256") != sha(old[name]):
            rows.append((name, "unapproved", "the approved picture is gone, or is not the file that was approved"))
        elif name not in new:
            rows.append((name, "missing", "approved before, not taken in this run"))
        else:
            share = difference(old[name], new[name], out / f"{name[:-4]}.diff.png")
            if share is None:
                rows.append((name, "changed", "another size"))
            else:
                (rows.append((name, "same" if share <= tolerance else "changed", f"{share:.2f} % of the pixels differ")))
                if share <= tolerance:
                    (out / f"{name[:-4]}.diff.png").unlink(missing_ok=True)
    return [{"name": n, "result": r, "detail": d} for n, r, d in rows]


def approve(ref, taken, names, by, run_name, today=None):
    """Copy the named pictures of the run to the component and record who approved them."""
    have = pictures(taken)
    unknown = [n for n in names if n not in have]
    if unknown:
        raise SystemExit(f"not taken in this run: {', '.join(unknown)}")
    ref.mkdir(parents=True, exist_ok=True)
    rec = approvals(ref)
    for n in names:
        shutil.copyfile(have[n], ref / n)
        rec[n] = {"sha256": sha(ref / n), "by": by, "date": today or datetime.date.today().isoformat(), "run": run_name}
    (ref / "approvals.json").write_text(json.dumps(rec, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return len(names)


def report(rows, why, ref, taken, rep):
    """(line, markdown) of a comparison."""
    n = {r: sum(1 for x in rows if x["result"] == r) for r in ("same", "changed", "new", "missing", "unapproved")}
    line = f"not checked: {why}" if why else \
        f"{n['same']} of {len(rows)} pictures as approved" + "".join(f", {n[k]} {k}" for k in list(n)[1:] if n[k])
    md = ["# Look compared with the approved pictures (NAT-20)", "", line[0].upper() + line[1:] + ".", ""]
    todo = [x for x in rows if x["result"] != "same"]
    if todo:
        md += ["The designer looks at each picture below: a wanted change is approved with `./factory look <component> "
               "<run> approve --by \"<name>\" <picture>`, an unwanted one is a build bug.", ""]
    for x in todo:
        md += [f"## {x['name']}: {x['result']}", "", x["detail"][0].upper() + x["detail"][1:] + ".", ""]
        shots = [("approved", ref / x["name"]), ("this run", taken / x["name"]),
                 ("difference", rep / "look" / f"{x['name'][:-4]}.diff.png")]
        shots = [(t, p) for t, p in shots if p.exists()]
        if shots:
            md += ["| " + " | ".join(t for t, _ in shots) + " |", "|" + "---|" * len(shots),
                   "| " + " | ".join(f"![{t}]({p.resolve().as_uri()})" for t, p in shots) + " |", ""]
    return line, "\n".join(md).rstrip() + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="compare the look of a run with the approved pictures, or approve them")
    ap.add_argument("component")
    ap.add_argument("run", type=Path)
    sub = ap.add_subparsers(dest="cmd")
    a = sub.add_parser("approve")
    a.add_argument("--by", required=True, help="the designer who approves")
    a.add_argument("--all", action="store_true")
    a.add_argument("pictures", nargs="*")
    args = ap.parse_args(argv)

    from project import component_dir
    import yaml
    comp = component_dir(args.component)
    ref, taken, rep = comp / "look", args.run / "tests/work/reports/look", args.run / "report"
    if args.cmd == "approve":
        names = sorted(pictures(taken)) if args.all else args.pictures
        if not names:
            raise SystemExit("name the pictures to approve, or --all; this run took "
                             + (", ".join(sorted(pictures(taken))) or "none"))
        n = approve(ref, taken, names, args.by, args.run.resolve().name)
        print(f"{n} pictures approved by {args.by}, in {ref}")
        return 0

    prof = yaml.safe_load((comp / "build.yaml").read_text(encoding="utf-8")) or {}
    tol = (prof.get("tests") or {}).get("look_tolerance", TOLERANCE)
    why, rows = None, []
    out = rep / "look"
    shutil.rmtree(out, ignore_errors=True)
    if not approvals(ref) and not pictures(ref):
        n = len(pictures(taken))
        why = f"{n} pictures taken, none approved yet" if n else "no pictures taken and none approved"
    else:
        try:
            import PIL  # noqa: F401
            rows = compare(ref, taken, out, tol)
        except ImportError:
            why = "Pillow is not installed (pip install pillow)"
    line, md = report(rows, why, ref, taken, rep)
    ok = all(x["result"] == "same" for x in rows)
    rep.mkdir(parents=True, exist_ok=True)
    (rep / "look.md").write_text(md, encoding="utf-8")
    (rep / "look.json").write_text(json.dumps({"checked": why is None, "ok": ok, "line": line, "tolerance": tol,
                                               "pictures": rows}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(line)
    return 0 if ok else 10


if __name__ == "__main__":
    sys.exit(main())
