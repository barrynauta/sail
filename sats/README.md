# Solution architecture templates (SATs)

One SAT per type of solution, with its UI channels. Each describes every life-cycle step: what is written,
in which format, against which rules, by which reviewer lenses, and how the factory builds and tests it.
Every project names its SAT (`sat`) and channels (`channels`) in `project.yaml` (factory) or `lifecycle.yaml`
(spec-lifecycle); without them the run stops. Design and decisions: [`docs/solution-architecture-templates.md`](../docs/solution-architecture-templates.md).

| Id | SAT | For | Channels |
|---|---|---|---|
| `dsc` | Data Space Component SAT | Simpl-Open components, DOME Bridge | `web` |
| `pna` | Personal App SAT (next pull request) | Focus app v2 and other personal apps | `macos`, `cli` |
