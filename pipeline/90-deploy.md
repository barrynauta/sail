# Step 90: deployment (life-cycle step 8)

Packages a finished build, proves that it installs in a clean place with only its own guide, and hands it to the real target. It comes last because the trial install also tests the documentation of step 80: what a fresh reader cannot do with the guide is a gap in the guide.

Status (2 January 2027): a brief, like step 80. `./factory run` stops after step 70. No run has used this step yet. Decision: [ADR-002](../docs/adr/ADR-002-deployment-step.md).

| Part | Who | Writes |
|---|---|---|
| 90a package | a script or the operator | `{RUN}/release/`: the versioned package and `MANIFEST.json` (version, commit, SHA-256 per file, list of dependencies) |
| 90b trial install | fresh agent in a throwaway environment, brief below | `{RUN}/deploy/INSTALL-LOG.md`, `DEPLOY-CHECK.md` |
| 90c approve | a person (the release owner) | the table at the end of DEPLOY-CHECK.md: name, date and the SHA-256 of the manifest |
| 90d deploy and check | a script, or the programme's own pipeline | `{RUN}/deploy/RESULT.md`: what was deployed, the health check, and the rollback if there was one |

Run it after step 80. It does not change the build, the tests, the documentation or the specifications.

## Gates

- 90a and 90b may run on any build. A failed install is useful feedback.
- 90c needs the verdict GOOD ENOUGH of step 70, the approved documentation of 80b, and a 90b without a failed check.
- 90d deploys only the files named in the approved manifest. A new package needs a new approval.
- No agent takes part in 90d, and no agent holds a credential of a real target.
- In the cycle of 10 December 2026 the result of 90b is observed. It never changes the verdict of step 70.

## What the SAT sets

The package, the trial environment, the checks, the real target and the level of approval differ per type of solution: `deploy` in `sats/<id>/sat.yaml`. SAT.md shows it. For the Data Space Component SAT the step ends with a release candidate and a merge request; the programme's own pipeline deploys.

## 90b: brief for a fresh agent

---
You install a finished build in a clean, throwaway environment, as an operator who has never seen it. You report what happens; you do not repair the build.

Inputs (read only these):
- `{RUN}/release/`: the package and its manifest.
- `{RUN}/docs/`: `README.md` and `operator-guide.md`, or `user-guide.md` for an app that has no operator guide.
- The previous release with its guide, when there is one.
- The `deploy` section of SAT.md: the environment and the smoke test.

You may not read the source code, the specifications, the decisions, the tests or the reports. When the guide is not enough, that is a finding.

Work only inside the throwaway environment. Write only in `{RUN}/deploy/`:
1. `INSTALL-LOG.md`: every command in order, its result, and the section of the guide it came from. Mark each command that the guide did not give.
2. `DEPLOY-CHECK.md`: one row each for digests, install, configuration, smoke test, restart, upgrade, rollback and uninstall, with passed, failed, not applicable or cannot verify, and the evidence. Then the findings.

Rules:
- Check the digests before you install.
- Follow the guide literally first. Try something else only when that fails, and write down both.
- Without a previous release, upgrade and rollback are not applicable.
- For upgrade and rollback, put data in first and check that it is still there afterwards.
- Number the findings Y1, Y2, ... and give each a cause: guide, package, build, environment or unknown.
- A fault of the environment is "cannot verify", never "failed".
- Use made-up values for passwords and keys. No secrets in what you write.
- Leave the approval table empty.
- Plain English, short sentences, no em or en dashes.
- End your answer with a short summary: installed or not, commands missing from the guide, checks per result, findings.
---

## After 90b

- A gap in the guide goes back to step 80, a fault in the package to 90a.
- A fault in the build becomes a finding for the next round of step 30, or a fix round.
- The environment is deleted, also after an error.
