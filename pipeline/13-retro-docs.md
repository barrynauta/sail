# Step 13: retro-documentation (code read back into stories, compared with the stories)

The factory builds from the stories. When a component already exists upstream, its code is a second description of the same thing, often the more exact one: the code has the status codes, the limits and the state transitions that a story leaves out, and it shows what was built differently or not at all. This step reads the code back into stories and compares them with the stories of the input set, so step 20b starts from the differences instead of finding them by reading.

The idea comes from the retro-documentation workflow of the AI.Backbone orchestrator (stories and journeys reverse-engineered from code). For a replacement build it answers the question the stories cannot: what does the system we replace actually do?

| Part | Who | Reads | Writes |
|---|---|---|---|
| 13a retro | model through Ollama, [`retro_docs.py`](./retro_docs.py) `--pass=retro` | the upstream code only (`src/main`, sources and configuration; no tests, no stories, no documentation) | `<component>/retro/retro-stories.json`, `retro-stories.md` |
| 13b diff | same model, `--pass=diff`, one call per story; code-only is counted by the script (a retro criterion no story matched) | the retro stories and `<component>/specs/stories/` | `<component>/retro/retro-diff.json`, `retro-diff.md`, `<component>/validation/retro-findings.json` |
| 20b | the step 20 agent | `validation/retro-findings.json` next to the 20a checks | its own findings, for the ones it confirms |

**Not in the gate.** The retro findings are pointers, like the 20a checks: a model reading 6,000 lines of code in one pass gets things wrong. Step 20b checks each one against the code (the criterion names its `Class.method`) and the story before it becomes a finding.

**Independence.** 13a never sees the stories. If it did, it would describe the code in the stories' words and hide exactly the differences this step is for.

**Where it runs.** On a local open-weight model (`RETRO_MODEL`, default `qwen4-200k`): the code is public for Simpl-Open, but the step must also work for a programme whose code is not.

## Run

```
./factory retro_docs contract-management <code-dir> [<code-dir> ...]          # both passes
./factory retro_docs contract-management --pass=diff                         # only 13b, after a change to the stories
```

Or as a workflow of its own, with a plan to confirm and a record per run: `./factory workflow retro-docs <component> --code <dir> [<dir> ...]` (see [workflows](../README.md#workflows-more-than-one-way-in)). Second run that way, 18 Dec 2026, same code: 13a 70 s, 26 stories; 13b 151 s, 15 conflict, 42 code-only, 94 story-only, 11 covered, 12 replaced, close to the first trial below.

The code directories are local checkouts of the repositories in `sources.yaml` at the commit to compare with; the commit of each is written into the output.

## The four kinds

| Kind | Meaning | Finding for 20b |
|---|---|---|
| covered | the code and a story say the same | none |
| conflict | both describe the behaviour, a test would see a difference (status code, error, limit, field, rule, actor, order, state) | blocker: two writers would build different things |
| code-only | the code does it, no story says it | major: a story is missing, or the behaviour is not wanted |
| story-only | a story asks for it, the code does not do it | major: not built yet, or built so differently that nothing matches |

For a replacement build a conflict needs a decision in step 30: build what the story says, or what the running system does.

## First trial (Contract Management, 17 Dec 2026)

qwen4-200k on the Mac: 13a read 128 files (52k tokens) in 72 s and wrote 26 stories with 70 criteria; 13b took 36 calls. Result: 14 conflict, 45 code-only, 109 story-only, 12 covered, 15 replaced. Samples checked by hand against the code were right, among them: the status after signing is CREATED in the code and Finalized in SIMPL-19934; a 400 from the signer is swallowed (signed=false) where the story expects a 500; the verification endpoint is PUT returning 200 where SIMPL-35677 says POST returning 202. Story-only holds real gaps: the signature validations of SIMPL-19933 and SIMPL-21948 are not in this code, and SIMPL-35889 is still a new backlog item.

What did not work: one call for the whole diff. It either called different endpoints and replaced stories conflicts, or, with stricter rules, marked verified conflicts as covered. One call per story, with the points to check listed (method, path, status code, values, error handling), fixed both.

## Size

One pass reads the whole code: about 230,000 characters (70,000 tokens) for Contract Management, well inside a 200k context. A component larger than about 1 million characters needs splitting per repository; the diff then runs per part.
