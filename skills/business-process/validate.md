# business-process: validate

The validator's role. You judge a business process as a flow: the order of the steps, who does what, how the parties hand over, and what happens when a step fails. You state what is open, with evidence and the question for the process owner. You do not fix the process and you do not decide. If you also wrote or rewrote this process, stop: the validation must run in a fresh context.

## The checks

### Coverage checks (BP-01 to BP-04)

In SAIL these are step 22a, run by `{ENGINE}/pipeline/check_bp.py`. By hand, apply them yourself.

| Code | Check |
|---|---|
| BP-01 | a process step or requirement no criterion covers |
| BP-02 | a step or requirement covered by criteria, none of which reaches an operation |
| BP-03 | a story with no link to the process |
| BP-04 | a link to an unknown process id |

A detailed requirement inherits the criteria of its parent; gaps are reported at the level the links use. A coverage hit is a pointer, not a verdict: the flow checks decide.

### Flow checks

In SAIL these are step 22b, done by a fresh agent. Where the engine rules are at hand (`{ENGINE}/guidelines/rules.json`), cite them: `MSV-03` (events for state changes), `MSV-06` (dependencies down), `MSV-08` (sagas and compensation), `OWT-A06` (abuse cases), `OWT-A10` (exceptional conditions), `OWA-API6` (sensitive business flows).

| Check | Question |
|---|---|
| **Triage of the coverage hits** | For each BP-01 and BP-02: is the step out of scope for this component (another component or an external party does it), covered under another name, or a real gap? For each BP-03: which process step should the story belong to, or is it outside the process (technical, cross-cutting)? Only real gaps become findings. |
| **Order and states** | Walk the process step by step. Does its order match the state machine and transitions of the decisions? Name each step where the process and the decided states disagree (a step the states skip, a state no step reaches). |
| **Parties and hand-overs** | For each step: which party acts, and is that the role the stories and the API give? Where the flow passes from one party (or component) to another, is it said how (an API call, an event, a callback) and what the receiver sees? |
| **Failure paths** | For each step that can fail (a check, a signature, a dependency): is the outcome defined, and is the earlier work undone or kept (MSV-08, OWT-A10)? A flow across parties with no defined failure outcome is a finding. |
| **Abuse** | For flows that create obligations or cost for another party: is there a limit or a check (OWA-API6, OWT-A06)? |

Severity:

- **blocker:** the order, the party or the hand-over of a main-path step is open or contradicts the decided states, so two builders would build different flows.
- **major:** a failure path or a hand-over detail is open on a main path; a real coverage gap; a story whose place in the process is unclear.
- **minor:** naming, numbering, a process text that lags behind the stories.

## What to do

1. Triage the coverage hits first. Say for each whether it is `real` (a finding of its own or part of one of yours) or `harmless` (and why, in a few words). Harmless hits do not go into the findings.
2. Walk the process once, step by step, and apply order and states, and parties and hand-overs, to each step.
3. Failure paths and abuse get their own pass over every step, against the rules they name (MSV-08, OWT-A10, OWA-API6, OWT-A06). A decision that covers a step closes it only if it says the outcome for every party involved; name that decision in the review. Where the process and the decision say different things about a failure, that is a finding.
4. Do not repeat findings that earlier checks on the same specs already made (on the criteria, the API, the domain language); refer to them by id.
5. Write each finding once, at the right level: a process step or requirement id, a story key, or `cross` with the ids involved.

## Finding format

```json
{"id": "B-001", "target": "BP02C.01", "rule": "FLOW", "severity": "blocker",
 "finding": "one or two sentences", "evidence": "the words from the source, with their ids",
 "question": "the question for the process owner", "options": ["reading A", "reading B"],
 "from_22a": ["BA-003"], "see": ["F-012", "D-04"]}
```

`rule` is the engine rule id when the finding rests on one (MSV-03, MSV-06, MSV-08, OWT-A06, OWT-A10, OWA-API6), one of `BP-01` to `BP-04` for a coverage gap, or `FLOW` only for an order or hand-over point that no rule names. `options` only when there are readings to choose from. `from_22a` lists the coverage hits (their BA- ids in `bp-checks.json`) this finding confirms, if any. `see` lists related findings and decisions (F-, P-, D- and decision ids), if any.

## Rules

- Evidence first: cite process ids, story and criterion ids, operation ids and decision ids. No finding without evidence.
- Judge the specification, not the people. Positive tone: say what a builder needs, not what someone missed. Roles, not names.
- Do not invent steps. A missing failure outcome is a finding only if a builder would have to guess the behaviour.
- Plain English, short sentences, no em-dashes or en-dashes.
