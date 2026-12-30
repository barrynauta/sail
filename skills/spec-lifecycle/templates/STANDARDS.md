# Approved baseline: standards, methods and approaches

The inner ring of the life cycle: everything a step must follow, approved once by people and changed only through an architecture decision record (ADR, see `ADR.md`). Every writer cites the entries it applies; every reviewer checks against them. A step that departs from an entry without an approved ADR has a blocker finding.

Copy this file to the process folder (or keep one per programme and point `lifecycle.yaml` at it). Fill in your own entries; the rows below are examples of the kinds to list, not a recommendation.

| Id | Kind | Name and version | Applies to steps | Scope and how it is checked | Status | Owner | ADR |
|---|---|---|---|---|---|---|---|
| STD-01 | Guideline | API guidelines (programme version x.y) | 2, 5, 6 | Every OpenAPI file; rules with ids, checked by step 21 of the factory and the API reviewer | approved | architect | |
| STD-02 | Guideline | Data modelling guidelines: conceptual data model (CDM), logical and physical models | 1, 2, 5 | Every entity in the architecture and the API has a place in the conceptual data model; names and relations follow the CDM; checked by the architecture and consistency reviewers and by the factory's CDM inventory (steps 10 and 12) | approved | data architect | |
| STD-03 | Guideline | Coding guidelines, including the security rules | 5 | Code writer and design review (factory steps 50 and 70c) | approved | architect | |
| STD-04 | Pattern | Architecture patterns and the reuse catalogue (what already exists per capability) | 2, 5 | Reuse first: a new component needs a reason; checked by the architecture reviewer | approved | architect | |
| STD-05 | Standard | Interoperability framework (for example the European Interoperability Framework) | 1, 2 | Technical, semantic, organisational and legal interoperability named per interface | approved | architect | |
| STD-06 | Standard | Accessibility (for example WCAG 2.1 AA) | 4, 6 | Every screen; checked by the UX reviewer and the UI tests | approved | designer | |
| STD-07 | Notation | Process and architecture notation (for example ArchiMate 3.1 for views, a fixed BPMN subset for process steps) | 1, 2 | Views validate against the notation's schema | approved | architect | |
| STD-08 | Method | Acceptance criteria in Given, When, Then; one behaviour per criterion; main and corner marked | 3, 6 | `scripts/check_criteria.py` | approved | product owner | |
| STD-09 | Method | Error answers in one problem format (for example RFC 9457 problem details) | 2, 5 | `scripts/check_files.py` (F-ERR) and the API reviewer | approved | architect | |
| STD-10 | Approach | Specification levels: business process, epic, L0, L1, story criteria, OpenAPI, non-functional, technical design; each decision lands at the lowest level that can hold it | 1 to 4 | Each decision names its level; the gate checks it | approved | architect | |
| STD-11 | Approach | Changes to existing components as deltas (added, modified, removed), merged when built | 1 to 4 | `CHANGE.md` per changed component | approved | architect | |
| STD-12 | Policy | Licences allowed for dependencies (for example compatible with EUPL 1.2) | 5 | Dependency scan in the factory (step 70) | approved | architect | |
| STD-13 | Policy | Which data may go to which model (sovereignty level per data class) | all | Set per process in the journal; no personal or contract data in any step | approved | governance | |
| STD-14 | Standard | Design tokens: one approved file per front end (`04-ux-ui/<channel>/tokens.json`) with colours per appearance, type styles, spacing, corner radii and icon names; the code uses only token names, never a literal colour, size or font | 4, 5, 6 | Approved with step 4; the code writer reads only the tokens file; the verify step reports a literal colour, font size or spacing value in UI code | approved | designer | |
| STD-15 | Method | Approved reference screenshots: every surface in every state of step 4, in light and dark, rendered with the fake clock and the stand-in data at a fixed window size; stored with the component (`components/<name>/look/`); a later build must match within a small tolerance, and a changed image needs the designer's approval like any other approval | 6 | Created after the first build whose look the designer approves (before that the pictures are taken, not compared); the UI test step takes the pictures and the verify step compares them (`look.py`); a change lists the surfaces it touches, and every other surface must still match | approved | designer | |

Status values: `approved` (in force), `proposed` (an ADR is open), `deprecated` (still allowed, replaced for new work; name the successor), `retired` (no longer allowed).

## How the list changes

- **Adopt, change, deviate or retire:** write an ADR with `ADR.md`, status Proposed, and link it in the ADR column. The entry changes only when the ADR is Approved by the owner named in the row.
- **A deviation for one process** is also an ADR, scoped to that process; the entry keeps its status, the ADR column names the exception.
- **A writer that needs something the list does not hold** (a new standard, pattern or tool) proposes an ADR in its QUESTIONS.md instead of using it silently.
- **Reviewers** report a departure without an approved ADR as a blocker, and a cited entry that does not exist as a major.
