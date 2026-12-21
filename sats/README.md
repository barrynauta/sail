# Solution architecture templates (SATs)

One SAT per type of solution, with its UI channels. Each describes every life-cycle step: what is written,
in which format, against which rules, by which reviewer lenses, and how the factory builds and tests it.
A SAT may bring its own rules next to the engine packs (`rules_file`; the Personal App SAT has NAT-01 to NAT-18 for native apps) and its own briefs and templates (`sats/<id>/agents`, `templates`; each channel's in `sats/channels/<id>/`). `sat.py` refuses a SAT that names a file that does not exist.

Every project names its SAT (`sat`) and channels (`channels`) in `project.yaml` (factory) or `lifecycle.yaml`
(spec-lifecycle); without them the run stops. Design and decisions: [`docs/solution-architecture-templates.md`](../docs/solution-architecture-templates.md).

| Id | SAT | For | Channels |
|---|---|---|---|
| `dsc` | Data Space Component SAT | Simpl-Open components, DOME Bridge | `web` |
| `pna` | Personal App SAT | Focus app v2 and other personal apps | `macos`, `cli` |

## Definition of Done

Every `sat.yaml` has a `dod` list with the default Definition of Done of its type (rules DOD-01 to DOD-03). Fill it in per project: `dod` in project.yaml or lifecycle.yaml replaces the SAT's list. Check values: `all_criteria`, an acceptance check (regressions, server_errors, criteria, stack, coverage, unstable, security, interfaces), `person` with `who`, or `none`.
