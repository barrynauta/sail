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
| bug-fix | own commands | A sealed test that fails on the current code first, then a patch by a code writer that never sees the test, judged by the same suite; two rounds, then a person decides. `./factory bugfix <component> <baseline-run> <new-run> --bug <file or text>`, then `./factory run <component> <new-run> --from bug_test`. See below |
| modernisation | planned | A report, no code change: stack and versions, end-of-life frameworks, vulnerabilities, guideline rules, story coverage; keep, patch or rebuild per component |

The idea of several workflows behind one confirmed entry point comes from the AI.Backbone orchestrator; the difference is that every workflow here is judged by checks its own writers cannot see.

## Bug fix, test first

Added 25 Dec 2026. A fix counts only when a test reproduced the bug on the build that had it and the same test passes after the fix. A test written after the fix can pass for the wrong reason, and a fix no test reproduced first is a guess. The idea comes from Meta's ACH (a new test must catch a fault no existing test catches) and from QA.tech's "Past the Bottleneck" (second edition, December 2026), which reproduces a bug before the change and calls a fix unproven when it could not.

```
./factory bugfix <component> <baseline-run> <new-run> --bug BUG.md [--id REG-nnn]
./factory run <component> <new-run> --from bug_test
```

1. `bugfix.py` prepares the new run as a patch run on the baseline (`baseline.py`: the same code and sealed suite, patch rounds counted) and gives both writers the bug report, with the next free REG id.
2. **bug_test (41).** The test writer of the baseline, resumed, writes a regression scenario tagged `@regression @REG-nnn`. It never sees the code. The suite is sealed again.
3. **reproduce.** The stack starts on the build with the bug and the suites run. The new scenario must fail. When it passes, the run stops: the scenario misses the bug, or the bug is not in this build, and a person decides.
4. **bug_fix (56).** The code writer of the baseline, resumed, gets the bug report and how the test fails (name, tags, failed step, error), never the test, and patches the build.
5. The usual steps from `stack` on: suites, fix round, scans, verify, acceptance and the reports. The UI writer does not run again: the suite stays sealed.
6. At verify, `report/bugfix.md` says **FIX PROVEN** (the new scenario failed before and passes now, and nothing that passed before fails now) or **FIX NOT PROVEN** with why. `report/bugfix.patch` is the change against the baseline build. SAIL opens no merge request: a person takes the patch. After FIX PROVEN, add the REG row and the scenario to the component's `regressions/` folder, so every later run keeps the test.

At most `acceptance.max_fix_rounds` patch rounds per cycle (default 2); after that a person decides. Outside a bug-fix run the three steps do nothing.

