#!/usr/bin/env python3
"""Check the acceptance criteria in the story files (spec-lifecycle, loop part 2: check).

What it checks, per story file <PREFIX>-<n>.md in the stories folder:
  AC-NONE   a story without criteria
  AC-NOMAIN a story without a main criterion (warning)
  AC-MARK   a criterion not marked (main) or (corner)
  AC-GIVEN  a criterion without Given
  AC-WHEN   a criterion without When
  AC-THEN   a criterion without Then
  AC-ORDER  Given, When and Then out of order (warning)
  AC-1WHEN  more than one When, or an And between When and Then: one action per criterion (warning)
  AC-NUM    criterion numbers not 1, 2, 3, ... in order, or a number used twice
  AC-TRACE  a criterion without a "Traces to" line (warning)
  AC-STRAY  Given/When/Then lines outside a numbered criterion
  AC-FMT    markup the factory parser reads twice: "**AC1** (main)" or "# GIVEN ...\\" (warning;
            write "**AC1 (main)**" and "**Given** ..." instead, see templates/03-story.md)
  ST-FORM   a story without its full sentence: As a <role>, I want <goal>, so that <benefit> (BDD-01)
  ST-PRIO   a story without "Priority: P1|P2|P3" (warning)
  ST-TEST   a story without "Independent test:" (warning)
  ST-TRACE  a story without a story-level "Traces to" line

Exit code 0 when there are no errors, 1 otherwise. Warnings never fail the check.

Examples:
  python3 check_criteria.py path/to/process
  python3 check_criteria.py path/to/process --story LOAN --stories-folder 03-stories
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lifecycle_common import Report, all_stories, base_parser, load_config, rel  # noqa: E402

ORDER = {"Given": 0, "When": 1, "Then": 2}


def main():
    ap = base_parser(__doc__)
    ap.add_argument("--all", action="store_true", help="print every finding (default: the first 200)")
    ap.add_argument("--no-story-fields", action="store_true",
                    help="skip ST-FORM, ST-PRIO and ST-TEST (for stories written before those lines existed)")
    args = ap.parse_args()
    cfg = load_config(args)
    rep = Report("check_criteria")
    stories = all_stories(cfg)
    if not stories:
        rep.error("AC-NONE", rel(cfg, cfg["root"]), f"no story files {cfg['prefixes']['story']}-<n>.md in "
                  f"{cfg['folders']['stories']}")
    main_n = corner_n = 0
    legacy_stories = set()
    for s in stories:
        f = rel(cfg, s["file"])
        if not s["traces"]:
            rep.error("ST-TRACE", f, "no story-level Traces to line")
        if not args.no_story_fields:
            missing = [w for k, w in (("as_a", "As a"), ("i_want", "I want"), ("so_that", "so that")) if not s[k]]
            if missing:
                rep.error("ST-FORM", f, f"story sentence incomplete, no {', '.join(missing)} (BDD-01)")
            if not s["priority"]:
                rep.warn("ST-PRIO", f, "no Priority: P1, P2 or P3")
            if not s["independent_test"]:
                rep.warn("ST-TEST", f, "no Independent test line")
        for ln in s["stray_clauses"]:
            rep.error("AC-STRAY", f"{f}:{ln}", "Given/When/Then line outside a numbered criterion")
        crit = s["criteria"]
        if not crit:
            rep.error("AC-NONE", f, "story has no acceptance criteria")
            continue
        nums = [c["n"] for c in crit]
        if nums != list(range(1, len(nums) + 1)):
            rep.error("AC-NUM", f, f"criteria numbered {nums[:12]}{' ...' if len(nums) > 12 else ''}, expected 1 to {len(nums)}")
        if not any(c["mark"] == "main" for c in crit):
            rep.warn("AC-NOMAIN", f, "no main criterion")
        for c in crit:
            where = f"{f}:{c['line']} AC{c['n']}"
            if c["mark"] == "main":
                main_n += 1
            elif c["mark"] == "corner":
                corner_n += 1
            else:
                rep.error("AC-MARK", where, f"marked {c['mark']!r}, expected (main) or (corner)")
            if c["legacy_markup"]:
                legacy_stories.add(f)
            if not c["traces"]:
                rep.warn("AC-TRACE", where, "no Traces to line")
            kws = [k for k, _, _ in c["clauses"]]
            for need, code in (("Given", "AC-GIVEN"), ("When", "AC-WHEN"), ("Then", "AC-THEN")):
                if need not in kws:
                    rep.error(code, where, f"no {need}")
            firsts = [kws.index(k) for k in ("Given", "When", "Then") if k in kws]
            if firsts != sorted(firsts):
                rep.warn("AC-ORDER", where, "Given, When and Then out of order")
            if "When" in kws and "Then" in kws:
                wi, ti = kws.index("When"), kws.index("Then")
                extra = [k for k in kws[wi + 1:ti] if k in ("And", "But")]
                if kws.count("When") > 1 or extra:
                    rep.warn("AC-1WHEN", where, f"{kws.count('When') + len(extra)} actions in the When part")
    for f in sorted(legacy_stories):
        rep.warn("AC-FMT", f, "criteria markup the factory parser reads twice: use **ACn (main)** and **Given** lines, "
                 "no '# GIVEN' and no line-end backslash")
    info = {"root": str(cfg["root"]), "stories": len(stories),
            "criteria": sum(len(s["criteria"]) for s in stories), "main": main_n, "corner": corner_n}
    sys.exit(rep.done(args.json, info, None if args.all else 200))


if __name__ == "__main__":
    main()
