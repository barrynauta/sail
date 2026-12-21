#!/usr/bin/env python3
"""Gherkin feature files from the stories (spec-lifecycle step 3; engine rules BDD-01 to BDD-04).

The Gherkin scenarios are part of the specification. They are generated from the story files, never
written by hand, so the story with its criteria stays the one source and the feature file can never
drift from it. One feature file per story, in <stories folder>/features/<KEY>-<n>.feature:

  # Generated from US-1.md by gherkin.py. Do not edit: change the story and run gherkin.py again.
  @US-1 @P1
  Feature: US-1 Member borrows an available item
    As a member,
    I want to borrow an item that is available,
    so that I can take it home for the loan period.

    @AC_US-1_AC1 @main @LIB-R01
    Scenario: US-1 AC1 (main)
      Given I am an authenticated member with 0 items on loan
      ...

Modes:
  (default)        write the feature files (and remove those of stories that no longer exist)
  --check          write nothing; report what is missing, out of date or does not parse
  --specified DIR  with --compare: read the specified scenarios from the feature files in DIR (the factory's
                   copy, input/specs/stories/features) instead of from a process folder's stories
  --compare DIR    write nothing; check that a test suite's features folder DIR holds every specified
                   scenario unchanged (same tag @AC_<story>_<ACn>, same steps). The factory's test step
                   (40) may add scenarios, never change or drop a specified one (BDD-04).

What it reports:
  GH-FORM    a story without its As a / I want / so that sentence: no feature can be written (BDD-01)
  GH-NOCRIT  a story without criteria: a feature without scenarios
  GH-MISSING a feature file that is not there
  GH-STALE   a feature file that differs from what its story gives (edited by hand, or the story changed)
  GH-PARSE   a feature file that is not valid Gherkin (structure check; the official parser when installed)
  GH-ORPHAN  a feature file without a story (warning)
  GH-DROPPED (--compare) a specified scenario the suite does not hold
  GH-CHANGED (--compare) a specified scenario whose steps the suite changed

Exit code 0 when there are no errors, 1 otherwise.

Examples:
  python3 gherkin.py path/to/process
  python3 gherkin.py path/to/process --check
  python3 gherkin.py path/to/process --compare path/to/suite/features
  python3 gherkin.py --specified tests/input/specs/stories/features --compare tests/work/features
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lifecycle_common import Report, all_stories, base_parser, folder, load_config, rel  # noqa: E402

HEADER = "# Generated from {src} by gherkin.py. Do not edit: change the story and run gherkin.py again."
STEP_KW = ("Given", "When", "Then", "And", "But")
TAG_TOKEN = re.compile(r"[A-Za-z][\w.:-]*")


def plain(text):
    """Step text without markdown emphasis or a hard-break backslash."""
    t = re.sub(r"\*\*(.*?)\*\*", r"\1", text or "")
    t = re.sub(r"(?<![\w*])\*(?!\s)(.*?)(?<!\s)\*(?![\w*])", r"\1", t)
    return t.rstrip("\\").strip()


def tags(traces):
    out = []
    for line in traces:
        for tok in re.split(r"[,;\s]+", plain(line)):
            tok = tok.strip("()[]`.")
            if tok and TAG_TOKEN.fullmatch(tok) and f"@{tok}" not in out:
                out.append(f"@{tok}")
    return out


def title_of(story):
    t = re.sub(r"^\S+?:\s*", "", story["title"], count=1)  # drop "US-1:"
    return plain(t)


def feature_text(story):
    """The feature file of one story, or None when the story sentence is incomplete."""
    if not (story["as_a"] and story["i_want"] and story["so_that"]):
        return None
    lines = [HEADER.format(src=story["file"].name)]
    head = [f"@{story['key']}"] + ([f"@{story['priority']}"] if story["priority"] else [])
    lines += [" ".join(head), f"Feature: {story['key']} {title_of(story)}",
              f"  As a {plain(story['as_a'])},", f"  I want {plain(story['i_want'])},",
              f"  so that {plain(story['so_that'])}."]
    for c in story["criteria"]:
        ctags = [f"@AC_{story['key']}_AC{c['n']}"] + ([f"@{c['mark']}"] if c["mark"] else []) + tags(c["traces"])
        ctags += [f"@needs_{k}" for k in c.get("needs", [])]  # skipped until that story is built
        lines += ["", "  " + " ".join(ctags), f"  Scenario: {story['key']} AC{c['n']} ({c['mark'] or 'unmarked'})"]
        lines += [f"    {kw} {plain(txt)}" for kw, txt, _ in c["clauses"]]
    return "\n".join(lines) + "\n"


def scenarios(text):
    """{tag @AC_..: [step lines]} of a feature file, plus structure errors."""
    out, errs, cur, cur_tag, seen_feature = {}, [], None, None, 0
    kinds = {}
    for n, raw in enumerate(text.splitlines(), 1):
        ln = raw.strip()
        if not ln or ln.startswith("#"):
            continue
        if ln.startswith("@"):
            pending = [t for t in ln.split() if t.startswith("@AC_")]
            cur_tag = pending[0] if pending else None
            continue
        if ln.startswith("Feature:"):
            seen_feature += 1
            continue
        if ln.startswith(("Scenario:", "Scenario Outline:", "Example:")):
            cur = cur_tag or f"line {n}"
            if cur in out:
                errs.append(f"line {n}: scenario {cur} twice")
            out[cur], kinds[cur] = [], []
            cur_tag = None
            continue
        kw = ln.split(" ", 1)[0]
        if kw in STEP_KW:
            if cur is None:
                errs.append(f"line {n}: step outside a scenario")
                continue
            if len(ln.split(" ", 1)) < 2 or not ln.split(" ", 1)[1].strip():
                errs.append(f"line {n}: empty step")
            out[cur].append(ln)
            kinds[cur].append(kw)
        elif cur is None or not out.get(cur):
            continue  # description lines under Feature or Scenario
        else:
            errs.append(f"line {n}: not a Gherkin line: {ln[:60]}")
    if seen_feature != 1:
        errs.append(f"{seen_feature} Feature lines, expected 1")
    for tag, ks in kinds.items():
        main = [k for k in ks if k in ("Given", "When", "Then")]
        for need in ("Given", "When", "Then"):
            if need not in main:
                errs.append(f"scenario {tag}: no {need}")
        if ks and ks[0] in ("And", "But"):
            errs.append(f"scenario {tag}: starts with {ks[0]}")
    return out, errs


def compare(rep, spec, args):
    """Every specified scenario is in the suite at args.compare, with the same steps (BDD-04)."""
    suite = {}
    for p in sorted(Path(args.compare).rglob("*.feature")):
        suite.update(scenarios(p.read_text(encoding="utf-8"))[0])
    norm = lambda steps: [" ".join(x.split()) for x in steps]  # noqa: E731
    for tag, steps in spec.items():
        if tag not in suite:
            rep.error("GH-DROPPED", tag, "specified scenario not in the suite (BDD-04)")
        elif norm(suite[tag]) != norm(steps):
            rep.error("GH-CHANGED", tag, "the suite changed the steps of a specified scenario (BDD-04)")
    return rep.done(args.json, {"specified_scenarios": len(spec), "suite": args.compare})


def official_parse(text):
    """The official Gherkin parser's error, when the package is installed; None otherwise."""
    try:
        from gherkin.parser import Parser  # pip install gherkin-official
    except ImportError:
        return None
    try:
        Parser().parse(text)
        return None
    except Exception as e:  # noqa: BLE001 - any parse error is a finding
        return str(e).splitlines()[0][:200]


def main():
    ap = base_parser(__doc__)
    ap.add_argument("--check", action="store_true", help="write nothing; report missing, stale or invalid files")
    ap.add_argument("--compare", metavar="DIR", help="check a test suite's features folder against the specified scenarios")
    ap.add_argument("--specified", metavar="DIR", help="with --compare: the specified feature files, instead of a process")
    args = ap.parse_args()
    rep = Report("gherkin")
    if args.specified:
        if not args.compare:
            raise SystemExit("--specified needs --compare")
        spec = {}
        for p in sorted(Path(args.specified).rglob("*.feature")):
            sc, errs = scenarios(p.read_text(encoding="utf-8"))
            spec.update(sc)
            for e in errs:
                rep.error("GH-PARSE", p.name, e)
        sys.exit(compare(rep, spec, args))
    cfg = load_config(args)
    stories = all_stories(cfg)
    out_dir = folder(cfg, "stories") / "features"
    want, written = {}, 0
    for s in stories:
        f = rel(cfg, s["file"])
        if not s["criteria"]:
            rep.error("GH-NOCRIT", f, "story has no criteria, so no scenarios")
        text = feature_text(s)
        if text is None:
            missing = [w for k, w in (("as_a", "As a"), ("i_want", "I want"), ("so_that", "so that")) if not s[k]]
            rep.error("GH-FORM", f, f"story sentence incomplete, no {', '.join(missing)}: no feature file (BDD-01)")
            continue
        want[out_dir / f"{s['key']}.feature"] = (s, text)

    if args.compare:
        spec = {}
        for _, (s, text) in want.items():
            spec.update(scenarios(text)[0])
        sys.exit(compare(rep, spec, args))

    for path, (s, text) in want.items():
        where = rel(cfg, path)
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if args.check:
            if current is None:
                rep.error("GH-MISSING", where, f"no feature file for {s['key']}: run gherkin.py")
                continue
            if current != text:
                rep.error("GH-STALE", where, f"differs from {s['file'].name}: change the story, not the feature, and run gherkin.py")
        elif current != text:
            out_dir.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            written += 1
        _, errs = scenarios(text if not args.check else (current or text))
        for e in errs:
            rep.error("GH-PARSE", where, e)
        perr = official_parse(text)
        if perr:
            rep.error("GH-PARSE", where, perr)
    removed = 0
    if out_dir.exists():
        for p in sorted(out_dir.glob("*.feature")):
            if p not in want:
                if args.check or not p.read_text(encoding="utf-8").startswith("# Generated from "):
                    rep.warn("GH-ORPHAN", rel(cfg, p), "feature file without a story")
                else:
                    p.unlink()
                    removed += 1
    info = {"root": str(cfg["root"]), "stories": len(stories), "features": len(want),
            "scenarios": sum(len(s["criteria"]) for s, _ in want.values())}
    if not args.check:
        info.update(written=written, removed=removed)
    sys.exit(rep.done(args.json, info))


if __name__ == "__main__":
    main()
