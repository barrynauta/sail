# Workflows

Back to the [README](../README.md).

## Workflows: more than one way in

A new build from the specifications was the factory's only path. An existing system needs other ways in: document what it does, fix a bug in it, or judge whether it should be modernised. `./factory workflow` is the entry point for all of them ([`workflow.py`](../pipeline/workflow.py), defined in [`workflows.yaml`](../pipeline/workflows.yaml)). It is a script, not an agent: it shows the plan (steps, inputs with their commits, model, whether it costs credits), checks that the inputs and the local model are there, and starts only after a person confirms. Each run gets its own folder with a record (`WORKFLOW.json`), a copy of what the steps wrote, and `SUMMARY.md`.

```
./factory workflow list
./factory workflow retro-docs <component> --code <checkout> [<checkout> ...] [--dry-run] [--yes]
```

| Workflow | Status | What it does |
|---|---|---|
| new-build | own commands | Build from the specs and verify: `./factory run`, `./factory baseline` |
| retro-docs | ready | Read the code back into stories without seeing any story (13a), compare them with the component's stories (13b), and draw the business processes as an ArchiMate model for Archi, traced to the code (13c). Runs on a local model, no credits |
| bug-fix | planned | A sealed test that fails on the current code first, then a patch by a code writer that never sees the test, judged by the same suite; two rounds, then a person decides |
| modernisation | planned | A report, no code change: stack and versions, end-of-life frameworks, vulnerabilities, guideline rules, story coverage; keep, patch or rebuild per component |

The idea of several workflows behind one confirmed entry point comes from the AI.Backbone orchestrator; the difference is that every workflow here is judged by checks its own writers cannot see.
