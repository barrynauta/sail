# Principles and the Definition of Done as inputs

Back to the [README](../README.md).

## Principles are an input (21 and 22 December 2026)

Patterns say how to solve a recurring problem; principles say which way to decide. Since 21 December 2026 principles are an input of SAIL in the inner ring, next to the patterns, the guidelines and the Definition of Done, in two layers, both in the TOGAF format (The Open Group, "Architecture Principles": name, statement, rationale, implications):

- **Architecture principles (22 December 2026), owned by the organisation.** `PRINCIPLES.md` in the process or the programme (template `skills/spec-lifecycle/templates/PRINCIPLES.md`, `principles:` in `lifecycle.yaml`): business, data, application and technology principles, or an adopted set such as the twelve underlying principles of the European Interoperability Framework (EIF). Step 2 names in every architecture decision the principles it applies; the architecture reviewer checks each decision against them, and a decision against a principle needs an approved ADR. `check_ids.py` reports a cited principle that does not exist (PR-UNRES) and a principle no decision applies (PR-UNUSED, warning). Optional: a process without the file is checked as before.
- **Design principles of the build (21 December 2026), owned by SAIL.** Engine rules PRIN-01 to PRIN-06 in the core pack, so every SAT takes them: keep it simple, build only what is asked (YAGNI), an abstraction needs a second use, size is measured (`pipeline/check_size.py`, own lines per criterion in scope; Quadrant run 1 is the first baseline at 19.3), configure what varies, convention over configuration. The code writer (step 50) builds by them, the design review (step 70c) checks them; a project changes or excludes one with an ADR.

## The Definition of Done is an input (21 December 2026)

A programme already has a Definition of Done, and a build is only done when it meets it. Since 21 December 2026 it is an input of SAIL, in the inner ring of the life cycle next to the guidelines, patterns, principles and standards (engine rules DOD-01 to DOD-03 in the `core` pack, after a PSO review of the SAIL deck):

- **Stated per project.** `dod` in project.yaml or lifecycle.yaml: one item per line, each with how it is verified: `all_criteria`, one of the acceptance checks (regressions, server_errors, criteria, stack, coverage, unstable, security, interfaces), `person` with `who`, or `none` (not checked by SAIL yet). Without a project list, the default list of the project's SAT applies (`dod` in `sats/<id>/sat.yaml`); SAT.md shows the list that applies.
- **Mapped every run.** `pipeline/acceptance.py` adds a Definition of Done table to `report/acceptance.md` (and `dod` to `acceptance.json`): met, not met, not measured, to confirm by a person, or not checked. The table never changes the verdict, so the bar of the cycle stays frozen; it shows the distance between good enough and done.
- **Untested is not met.** For the Definition of Done a criterion without a test counts as not met (DOD-03). A run can pass 100 % of its tested criteria and still not meet this item.
