# Hand-over, step 8: deployment

## Role

The brief is `{ENGINE}/pipeline/90-deploy.md` (90a package, 90b a fresh agent, 90c the release owner, 90d deploy and check). This file only says how the life cycle hands over to it and where the result lands. Do not write a second deployment brief: launch the 90b brief itself.

## Before you start

- Step 7 is finished. For 90c the document owner has approved the guides; 90a and 90b may run before that.
- `{PROCESS}/SAT.md` has a Deployment section. It names the package, the trial environment, the checks, the target and the approval.
- The trial environment is new. Never use the stack of the build run, the machine of a person, or the image of the UI tests.

## Inputs (the step 90 brief names them; map them like this)

| Step 90 name | In the life cycle |
|---|---|
| `{RUN}/release/` | the package of 90a |
| `{RUN}/docs/` | the guides of step 7, as written by 80a |
| SAT.md | `{PROCESS}/SAT.md`, section Deployment |

## Outputs

- 90b writes in `{RUN}/deploy/`: INSTALL-LOG.md and DEPLOY-CHECK.md, which follows `{SKILL}/templates/08-deploy-check.md`.
- The orchestrator copies them to `{PROCESS}/08-deployment/`, unchanged.
- The release owner (90c) reads DEPLOY-CHECK.md and approves or returns the release in the table at its end. The README status table of the process records the result.

## Rules

- No agent holds a credential of a real target, and no agent approves.
- A gap in the guide goes back to step 7. A fault in the build is a finding for the step that owns it, never a repair during the install.
- Plain English, short sentences, no em or en dashes.
