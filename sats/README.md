# Solution architecture templates (SATs)

One SAT per type of solution, with its UI channels. Each describes every life-cycle step: what is written,
in which format, against which rules, by which reviewer lenses, and how the factory builds and tests it.
A SAT may bring its own rules next to the engine packs (`rules_file`; the Personal App SAT has NAT-01 to NAT-21 for native apps) and its own briefs and templates (`sats/<id>/agents`, `templates`; each channel's in `sats/channels/<id>/`). `sat.py` refuses a SAT that names a file that does not exist.

Every project names its SAT (`sat`) and channels (`channels`) in `project.yaml` (factory) or `lifecycle.yaml`
(spec-lifecycle); without them the run stops. Design and decisions: [`docs/solution-architecture-templates.md`](../docs/solution-architecture-templates.md).

| Id | SAT | For | Channels |
|---|---|---|---|
| `dsc` | Data Space Component SAT | Simpl-Open components, DOME Bridge | `web` |
| `pna` | Personal App SAT | Focus app v2 and other personal apps | `macos`, `cli` |

## Start from the user's day (Personal App SAT, 23 Dec 2026)

For an app that people use themselves, step 1 starts with three to five **day situations** the user dictates, and closes with a **walkthrough**: the user plays them in a rough clickable mock-up before the architecture starts. A SAT asks for this with `closes_with` under the step. The Data Space Component SAT does not. Tried first on Werf: it found basic actions that nobody had written down, and a build order that put the main use third ([the trial](https://github.com/barrynauta/werf/blob/main/docs/proposal-start-from-the-day.md)).

## Definition of Done

Every `sat.yaml` has a `dod` list with the default Definition of Done of its type (rules DOD-01 to DOD-03). Fill it in per project: `dod` in project.yaml or lifecycle.yaml replaces the SAT's list. Check values: `all_criteria`, an acceptance check (regressions, server_errors, criteria, stack, coverage, unstable, security, interfaces), `person` with `who`, or `none`.

## Deployment

Every SAT that runs factory step 90 has a `deploy` section: `package`, `trial` (the clean environment), `smoke`, `upgrade`, `target` and `approval`. `sat.py` refuses a SAT that misses one. The step: [`pipeline/90-deploy.md`](../pipeline/90-deploy.md).
