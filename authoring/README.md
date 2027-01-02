# Authoring steps 1 to 4

The pipeline (`pipeline/`) checks and builds from specifications that already exist. Authoring **writes** the specifications of a new process, one life-cycle step at a time, in the same formats the pipeline reads, so that steps 10 to 90 can take over afterwards.

**The briefs now live in the `spec-lifecycle` skill** ([`skills/spec-lifecycle/SKILL.md`](../skills/spec-lifecycle/SKILL.md)), which runs all eight steps with templates, writer agents, script checks, reviewer agents, a verifier and a carrier, and hands steps 5 to 8 over to the factory. The files in this folder only point there.

| Brief | Life-cycle step | Writes | Approved by |
|---|---|---|---|
| [writer-01-requirements.md](../skills/spec-lifecycle/agents/writer-01-requirements.md) | 1 Requirements | numbered requirements, dictated by people; an AI check lists open questions with proposed answers | the business owner |
| [writer-02-architecture.md](../skills/spec-lifecycle/agents/writer-02-architecture.md) | 2 Architecture | architecture description, business process views, OpenAPI, open questions | the architect |
| [writer-03-stories-and-criteria.md](../skills/spec-lifecycle/agents/writer-03-stories-and-criteria.md) | 3 User stories and acceptance criteria | stories in the pipeline's story format, each with its criteria: main (dictated by people) and corner cases (AI), each marked | the product owner |
| [writer-04-ux-ui.md](../skills/spec-lifecycle/agents/writer-04-ux-ui.md) | 4 UX and UI | screens, text catalogue, navigation, patterns, wireframes | the designer |

"People write" always means human-dictated: a person decides what the text says, and AI may help to write it down, word it and check it. User stories and acceptance criteria are one step (since 5 Dec 2026): a story is not ready without its criteria, and both have the same owner.

**Changes to existing components** are written as a delta (ADDED, MODIFIED with the old text, REMOVED), after OpenSpec (`docs/related-work.md`): see "Changes to existing components" in the skill and its template [`CHANGE.md`](../skills/spec-lifecycle/templates/CHANGE.md). The Off-boarding experiment did this by hand with its `*-offboarding-changes.yaml` files.
