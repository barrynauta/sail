# Skills

Back to the [README](../README.md).

### Running the eight steps: the spec-lifecycle skill

[`skills/spec-lifecycle/`](../skills/spec-lifecycle/SKILL.md) is a Claude Code skill that takes a new process through all eight steps. Steps 1 to 4 run the same loop: a writer agent drafts from a template and the approved earlier steps (in steps 1 and 3 from what people dictate), scripts check ids, traces, coverage and formats, two to eight reviewer agents look through one lens each without seeing the writer's reasoning, a verifier keeps only the findings that hold, the approver decides in `QUESTIONS.md`, and a carrier writes every approved answer into each step that traces to it. Steps 5 to 8 hand over to this factory (`./factory run`, then steps 80 and 90), with a person deciding at the gates. It also covers changing course and delta specs for changes to existing components. The authoring briefs of steps 2 to 4 now live there.

To install, copy or symlink the folder into Claude Code's skills: `ln -s <path>/spec-factory/skills/spec-lifecycle ~/.claude/skills/spec-lifecycle` (or into a project's `.claude/skills/`).

### Checking stories and criteria: the stories skill

[`skills/stories/`](../skills/stories/SKILL.md) holds the checks for user stories and acceptance criteria: the mechanical ones (AC-S, AC-W), the judgement ones (AC-C), the severities, the finding format and the rules. Step 20 reads them from there, and a person can use the same skill by hand on one story or a set, so there is one copy. Each role is its own file and sees only its own part: `validate.md` and `complete.md` (drafting missing criteria and rewriting unclear ones; it also holds the one copy of how to write a criterion, which the step 3 writer of the spec-lifecycle skill follows). A completion is always validated in a fresh context. Inside a run, the brief names the file and the agent reads it; run agents get no skills of their own. For use by hand, install it like the skill above: `ln -s <path>/spec-factory/skills/stories ~/.claude/skills/stories`.

### Checking a business process: the business-process skill

[`skills/business-process/`](../skills/business-process/SKILL.md) holds the checks for a textual business process: the coverage ones (BP-01 to BP-04), the flow checks (order against the decided states, parties and hand-overs, failure paths, abuse), the severities, the finding format and the rules. Step 22 reads them from there, and a person can use the same skill by hand on one process, the same pattern as the stories skill. For use by hand: `ln -s <path>/spec-factory/skills/business-process ~/.claude/skills/business-process`.

### Skills from other repositories: pinned at a commit

A skill that is not part of the engine can still direct a step, so a project can swap it: the ArchiMate notation for BPMN, for example (`STD-07`). `project.yaml` names it with its repository, its folder there and a full commit (a branch, tag or short id is refused, so the pin cannot move):

```yaml
skills:
  archimate:
    repo: https://github.com/barrynauta/claude-code-skills.git
    path: archimate
    commit: f16b9f0a0e96f46c8e5d0a6cbdd468f42a62648f
```

[`skills_pin.py`](../pipeline/skills_pin.py) fetches exactly that commit into `<project>/.skills/<name>/` with a `PIN.json` (repository, folder, commit, a SHA-256 per file) and checks the copy at every use: a changed file stops the step. `./factory run` fetches and checks the pinned skills before it takes the engine seal, and the seal covers the copies, so no agent can change one during a run (agents may not write in the project folder at all). To take a newer version, change the commit: the next use fetches it. `./factory skills_pin` fetches and lists them, `--check` only checks. The copies can be rebuilt from the pin, so a project can leave `.skills/` out of its own repository. Step 13c uses the archimate skill when it is pinned: its `check_model.py` runs on the generated model and writes `retro/process-model-check.json`.
